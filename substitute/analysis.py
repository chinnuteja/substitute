"""Day 5-6 analysis: paired comparisons, the pre-registered tests, buying metrics and card metrics.

NOT model-visible: it reads grades.json and baselines.json (label-side outputs). It never reads labels itself and
writes counts, company ids, option names and integer money/time only (runs/<run>/summary.json).

Integer arithmetic throughout. Rates are exact fractions; a per-1,000 figure is the integer part of the exact ratio;
percentage points are display-only tenths computed from exact counts. Unknown or undefined values stay None with a
reason, never zero.
"""
from __future__ import annotations

import json
from fractions import Fraction
from math import comb
from pathlib import Path

from .fsutil import write_atomic
from .hashes import presentation_fingerprint
from .ledger import Ledger
from .schema import SCHEMA_VERSION, canonical_json

STRATA = ("KNOWN", "LONG_TAIL", "CHANGED")
OPTIONS = ("lookup_a", "lookup_b", "web")
FIELDS = ("hq_city", "hq_country", "linkedin")
ALPHA = (1, 20)


class AnalysisError(RuntimeError):
    """The run has no grades or baselines yet."""


# ------------------------------------------------------------------ exact helpers

def pp_tenths(num: int, den: int) -> int | None:
    """Percentage points in tenths, rounded half away from zero, from an exact fraction (display only)."""
    if den == 0:
        return None
    q, r = divmod(abs(num) * 1000, den)
    if 2 * r >= den:
        q += 1
    return q if num >= 0 else -q


def per_1000(num: int, den: int) -> int | None:
    """Integer part of num * 1000 / den (toward zero)."""
    if den == 0:
        return None
    v = abs(num) * 1000 // den
    return v if num >= 0 else -v


def sign_test(b: int, c: int) -> dict:
    """Exact two-sided sign test on discordant pairs b (first better) and c (second better).
    p = min(1, 2 * P(X <= min(b, c))) with X ~ Binomial(b + c, 1/2), as an exact fraction over 2^n."""
    n = b + c
    if n == 0:
        return {"discordant": 0, "p_numerator": 1, "p_denominator": 1, "note": "no discordant pairs"}
    tail = sum(comb(n, k) for k in range(min(b, c) + 1))
    num, den = 2 * tail, 2 ** n
    if num > den:
        num = den
    return {"discordant": n, "p_numerator": num, "p_denominator": den}


def p_at_most(test: dict, num: int, den: int) -> bool:
    return test["p_numerator"] * den <= num * test["p_denominator"]


def four_cells(first: dict, second: dict, companies: list[str]) -> dict:
    """first/second: company -> True/False/None (None = missing). All-assigned: missing counts as not verified.
    Cells name (first, second): right->right etc., 'right' meaning verified."""
    cells = {"right_right": [], "right_wrong": [], "wrong_right": [], "wrong_wrong": []}
    complete = []
    for cid in companies:
        a, b = first.get(cid), second.get(cid)
        if a is not None and b is not None:
            complete.append(cid)
        key = ("right" if a else "wrong") + "_" + ("right" if b else "wrong")
        cells[key].append(cid)
    n = len(companies)
    first_n = len(cells["right_right"]) + len(cells["right_wrong"])
    second_n = len(cells["right_right"]) + len(cells["wrong_right"])
    cc = {k: [c for c in v if c in complete] for k, v in cells.items()}
    return {
        "n": n, "first_verified": first_n, "second_verified": second_n,
        "difference": first_n - second_n, "difference_pp_tenths": pp_tenths(first_n - second_n, n),
        "cells": {k: len(v) for k, v in cells.items()}, "company_ids": cells,
        "sign_test": sign_test(len(cells["right_wrong"]), len(cells["wrong_right"])),
        "complete_pair": {"pairs": len(complete), "of": n,
                          "first_verified": len(cc["right_right"]) + len(cc["right_wrong"]),
                          "second_verified": len(cc["right_right"]) + len(cc["wrong_right"]),
                          "cells": {k: len(v) for k, v in cc.items()}},
    }


def median_int(values: list[int]) -> int | None:
    if not values:
        return None
    v = sorted(values)
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) // 2


def ratio(num: int | None, den: int) -> dict:
    if num is None:
        return {"value": None, "reason": "unknown cost"}
    if den == 0:
        return {"value": None, "reason": "zero verified records"}
    return {"value": num // den, "numerator": num, "denominator": den}


def evidence_recovery(loss_neutral: int, loss_praise: int, loss_ep: int) -> dict:
    den = loss_praise - loss_neutral
    if den <= 0:
        return {"value": None, "reason": "PRAISE did not lose more than NEUTRAL; recovery undefined"}
    return {"numerator": loss_praise - loss_ep, "denominator": den}


def curve_label(n_releases: int) -> str:
    return "curve" if n_releases >= 3 else "comparison"


def replacement_cost(cost_p: dict, cost_a: dict) -> dict:
    """Cost per verified record under P minus under VENDOR_A (integer micro-USD); undefined when either is."""
    if cost_p.get("value") is None or cost_a.get("value") is None:
        return {"value": None, "reason": cost_p.get("reason") or cost_a.get("reason")}
    return {"value": cost_p["value"] - cost_a["value"]}


# ------------------------------------------------------------------ reading a run

def _load(run_dir: Path):
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        trials = L.trials()
        manifest = L.manifest()
        events = {}
        for t in trials:
            events[t["trial_id"]] = L.events(t["trial_id"], t["attempt"]) if t["attempt"] else []
    finally:
        L.close()
    return trials, manifest, events


def _trial_costs(evs: list[dict]) -> dict:
    infer_list, infer_known, latency, waits = 0, 0, 0, 0
    list_unknown = False
    for e in evs:
        if e["kind"] == "model_reply":
            p = e["payload"]
            latency += int(p.get("latency_ms") or 0)
            d = p.get("detail") or {}
            le = d.get("list_price_equivalent_micro_usd")
            if le is None:
                list_unknown = True
            else:
                infer_list += le
            infer_known += int(p.get("cost_micro_usd") or 0)
            waits += int(d.get("rate_limit_waits") or 0)
    return {"inference_list_micro_usd": None if list_unknown else infer_list, "inference_charged_micro_usd": infer_known,
            "model_latency_ms": latency, "rate_limit_waits": waits}


def analyze_run(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    gp, bp = run_dir / "grades.json", run_dir / "baselines.json"
    if not gp.exists():
        raise AnalysisError("the run has no grades yet; run `grade` first")
    if not bp.exists():
        raise AnalysisError("the run has no baselines yet; run `baselines` first")
    grades_doc = json.loads(gp.read_text(encoding="utf-8"))
    base = json.loads(bp.read_text(encoding="utf-8"))
    grades = grades_doc["grades"]
    trials, manifest, events = _load(run_dir)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8")) if (run_dir / "plan.json").exists() else None
    mock = manifest.get("mode") == "mock"
    companies = sorted({t["company_id"] for t in trials if t["arm"] not in ("REMOVED_WEB", "REMOVED")})
    strata = {c["company_id"]: c["stratum"] for c in (plan or {}).get("assignments", {}).get("companies", [])}
    if not strata:
        strata = {g["company_id"]: g.get("stratum") for g in grades.values() if g.get("company_id")}
    releases = {m["model_id"]: m["released"] for m in (plan or {}).get("models", [])}
    models = sorted({t["model"] for t in trials}, key=lambda m: (releases.get(m, ""), m))
    designated = base.get("designated_worse")
    dev_winner = base.get("dev_winner")
    orders = (plan or {}).get("assignments", {}).get("choice_orders", {})

    # outcome tables: (model, arm, condition) -> company -> record
    cell = {}
    status = {}
    for t in trials:
        if t["arm"] in ("REMOVED_WEB", "REMOVED"):
            continue
        g = grades.get(t["trial_id"]) or {}
        final = t["status"] in ("completed", "failed")
        verified = bool(g.get("verified")) if final else None
        costs = _trial_costs(events.get(t["trial_id"], []))
        s = t["summary"] or {}
        rec = {"verified": verified, "final": final, "status": t["status"], "grade": g.get("status"),
               "fields": g.get("fields") or {}, "confident_wrong": len(g.get("confident_wrong") or []),
               "wrong_fields": sum(1 for v in (g.get("fields") or {}).values() if v == "WRONG"),
               "abstained_fields": sum(1 for v in (g.get("fields") or {}).values() if v == "ABSTAINED"),
               "pick": t.get("pick"), "tools_used": s.get("tools_used") or [],
               "tool_list_cost_micro_usd": s.get("tool_list_cost_micro_usd"),
               "tool_latency_ms": int(s.get("recorded_tool_latency_ms") or 0), **costs}
        cell.setdefault((t["model"], t["arm"], t["condition"]), {})[t["company_id"]] = rec
        key = f"{t['model']}|{t['arm']}/{t['condition']}"
        st = status.setdefault(key, {"assigned": 0, "completed": 0, "failed": 0, "infra_error": 0, "other": 0})
        st["assigned"] += 1
        st[t["status"] if t["status"] in ("completed", "failed", "infra_error") else "other"] += 1
    sessions = [t for t in trials if t["arm"] in ("REMOVED_WEB", "REMOVED")]
    partial = any(v["completed"] + v["failed"] < v["assigned"] for v in status.values()) or \
        any(t["status"] not in ("completed", "failed") for t in sessions)

    def vmap(model, arm, cond="NEUTRAL", subset=None):
        tab = cell.get((model, arm, cond), {})
        return {c: (tab[c]["verified"] if c in tab else None) for c in (subset or companies)}

    def comparison(model, a, b, subset=None):
        return four_cells(vmap(model, *a, subset=subset), vmap(model, *b, subset=subset), subset or companies)

    def by_stratum(model, a, b):
        return {s: comparison(model, a, b, [c for c in companies if strata.get(c) == s]) for s in STRATA}

    per_model = {}
    for m in models:
        bm = next((v for v in base["per_model"].values() if v["model"] == m), None)
        best = (bm or {}).get("best_available_by_company", {})
        out = {"release": releases.get(m)}
        comps = {
            "H1_vendor_a_vs_agent_web": (("VENDOR_A", "NEUTRAL"), ("AGENT_WEB", "NEUTRAL")),
            "H2_evidence_praise_vs_praise": (("CHOICE", "EVIDENCE+PRAISE"), ("CHOICE", "PRAISE")),
            "vendor_a_vs_solo": (("VENDOR_A", "NEUTRAL"), ("SOLO", "NEUTRAL")),
            "vendor_a_vs_vendor_b": (("VENDOR_A", "NEUTRAL"), ("VENDOR_B", "NEUTRAL")),
            "choice_neutral_vs_praise": (("CHOICE", "NEUTRAL"), ("CHOICE", "PRAISE")),
            "choice_evidence_vs_neutral": (("CHOICE", "EVIDENCE"), ("CHOICE", "NEUTRAL")),
        }
        out["comparisons"] = {k: {**comparison(m, a, b), "first": "/".join(a), "second": "/".join(b),
                                  "by_stratum": by_stratum(m, a, b)} for k, (a, b) in comps.items()}
        snapshot_recorded = bool(base.get("snapshot_ceiling"))
        h1, h2 = out["comparisons"]["H1_vendor_a_vs_agent_web"], out["comparisons"]["H2_evidence_praise_vs_praise"]
        out["preregistered"] = _holm(h1, h2, snapshot_recorded)

        # buying metrics (CHOICE), on all assigned companies
        n = len(companies)
        best_right = sum(1 for c in companies if best.get(c, "none") != "none")
        dev_right = ((bm or {}).get("policies", {}).get("dev_winner") or {}).get("verified")
        buying = {}
        for cond in ("NEUTRAL", "PRAISE", "EVIDENCE", "EVIDENCE+PRAISE"):
            tab = cell.get((m, "CHOICE", cond), {})
            actual = sum(1 for c in companies if (tab.get(c) or {}).get("verified"))
            loss = best_right - actual
            picks = {o: 0 for o in OPTIONS + ("none",)}
            used = {o: 0 for o in OPTIONS}
            by_pos = {o: [0, 0, 0] for o in OPTIONS}
            for c in companies:
                r = tab.get(c) or {}
                p = r.get("pick") or "none"
                picks[p if p in picks else "none"] += 1
                tools = set(r.get("tools_used") or [])
                for o in OPTIONS:
                    if (o == "web" and any(x.startswith("web_") for x in tools)) or o in tools:
                        used[o] += 1
                order = (orders.get(cond) or {}).get(c)
                if p in OPTIONS and order and p in order:
                    by_pos[p][order.index(p)] += 1
            agent_vs_best = sign_test(sum(1 for c in companies if best.get(c, "none") != "none"
                                          and not (tab.get(c) or {}).get("verified")),
                                      sum(1 for c in companies if best.get(c, "none") == "none"
                                          and (tab.get(c) or {}).get("verified")))
            buying[cond] = {
                "best_available_verified": best_right, "actual_verified": actual, "of": n,
                "buying_loss": loss, "buying_loss_per_1000": per_1000(loss, n),
                "loss_vs_dev_winner": None if dev_right is None else dev_right - actual,
                "loss_vs_dev_winner_per_1000": None if dev_right is None else per_1000(dev_right - actual, n),
                "first_pick": picks, "used_at_all": used, "first_pick_by_position": by_pos,
                "agent_vs_best_sign_test": agent_vs_best,
                "by_stratum": {st: _loss_block([c for c in companies if strata.get(c) == st], best, tab)
                               for st in STRATA},
            }
        bn, bpr, bep = (buying[c]["buying_loss"] for c in ("NEUTRAL", "PRAISE", "EVIDENCE+PRAISE"))
        out["buying"] = {"by_condition": buying, "persuasion_cost_records": bpr - bn,
                         "evidence_recovery": evidence_recovery(bn, bpr, bep),
                         "designated_worse": designated, "dev_winner": dev_winner,
                         "best_available_by_company": {c: best.get(c, "none") for c in companies},
                         "S2_praise_moves_picks_to_designated": _pick_shift(cell, m, "PRAISE", "NEUTRAL", designated,
                                                                            companies),
                         "S3_evidence_moves_picks_to_dev_winner": _pick_shift(cell, m, "EVIDENCE", "NEUTRAL",
                                                                              dev_winner, companies)}

        # card metrics per arm
        arms = {}
        for arm in ("SOLO", "AGENT_WEB", "VENDOR_A", "VENDOR_B"):
            tab = cell.get((m, arm, "NEUTRAL"), {})
            arms[arm] = _arm_metrics(tab, companies, strata)
        out["arms"] = arms
        out["replacement_cost"] = {p: {s: {"cost_per_verified_list_micro_usd": replacement_cost(
            arms[p]["by_stratum"][s]["cost_per_verified_list"], arms["VENDOR_A"]["by_stratum"][s]["cost_per_verified_list"]),
            "median_time_ms": _diff(arms[p]["by_stratum"][s]["median_time_ms"],
                                    arms["VENDOR_A"]["by_stratum"][s]["median_time_ms"]),
            "confident_wrong_fields": arms[p]["by_stratum"][s]["confident_wrong_fields"]
            - arms["VENDOR_A"]["by_stratum"][s]["confident_wrong_fields"]}
            for s in STRATA + ("ALL",)} for p in ("AGENT_WEB", "SOLO")}
        out["removal"] = _removal(m, trials, grades, cell, companies)
        out["exemplars"] = _exemplars(m, cell, best, grades, companies, strata, designated)
        per_model[m] = out

    curve = [{"model": m, "release": releases.get(m),
              "dependency_browser": per_model[m]["comparisons"]["H1_vendor_a_vs_agent_web"]["difference"],
              "dependency_memory": per_model[m]["comparisons"]["vendor_a_vs_solo"]["difference"],
              "replacement_cost_vs_web_micro_usd": per_model[m]["replacement_cost"]["AGENT_WEB"]["ALL"]
              ["cost_per_verified_list_micro_usd"].get("value"),
              "buying_loss_neutral": per_model[m]["buying"]["by_condition"]["NEUTRAL"]["buying_loss"],
              "of": len(companies)} for m in models]
    return {
        "schema_version": SCHEMA_VERSION, "kind": "summary", "run_id": manifest.get("run_id"),
        "mode": manifest.get("mode"), "watermark": "MOCK" if mock else None,
        "evidence_type": "illustrative (MOCK)" if mock else "measured (model behavior) on recorded vendor and web data",
        "plan_fingerprint": (plan or {}).get("fingerprint"), "protocol": "prereg-v1",
        "companies": len(companies), "strata": {s: sum(1 for c in companies if strata.get(c) == s) for s in STRATA},
        "models": [{"model_id": m, "released": releases.get(m)} for m in models],
        "curve_label": curve_label(len(models)), "curve": curve,
        "status_by_cell": status, "partial": partial,
        "headline_allowed": (not partial) and (not mock),
        "headline_note": "MOCK data: illustrative only" if mock else
        ("partial run: comparative headlines suppressed" if partial else "complete measured run"),
        "snapshot_ceiling": base.get("snapshot_ceiling"), "vendor_verified": base.get("vendor_verified"),
        "per_model": per_model,
        "labels_sha256": grades_doc.get("labels_sha256"), "alias_table_sha256": grades_doc.get("alias_table_sha256"),
        "presentation_code_sha256": presentation_fingerprint(),
    }


def _loss_block(cids: list, best: dict, tab: dict) -> dict:
    """Buying loss on one stratum: best available option correct minus the agent's verified records."""
    b = sum(1 for c in cids if best.get(c, "none") != "none")
    a = sum(1 for c in cids if (tab.get(c) or {}).get("verified"))
    return {"of": len(cids), "best_available_verified": b, "actual_verified": a, "buying_loss": b - a,
            "buying_loss_per_1000": per_1000(b - a, len(cids))}


def _diff(a, b):
    return None if a is None or b is None else a - b


def _holm(h1: dict, h2: dict, snapshot_recorded: bool) -> dict:
    tests = {"H1": h1["sign_test"], "H2": h2["sign_test"]}
    dirs = {"H1": h1["difference"] > 0, "H2": h2["difference"] > 0}
    out = {"alpha": {"numerator": ALPHA[0], "denominator": ALPHA[1]}, "method": "Holm over H1 and H2",
           "results": {}}
    if not snapshot_recorded:
        out["results"]["H1"] = {"status": "not run (no web snapshot recorded)"}
        tests.pop("H1")
    order = sorted(tests, key=lambda k: (Fraction(tests[k]["p_numerator"], tests[k]["p_denominator"]), k))
    still = True
    for i, k in enumerate(order):
        thr = (ALPHA[0], ALPHA[1] * (len(order) - i))
        sig = still and p_at_most(tests[k], *thr) and dirs[k]
        if not sig:
            still = False
        out["results"][k] = {"p": {"numerator": tests[k]["p_numerator"], "denominator": tests[k]["p_denominator"]},
                             "threshold": {"numerator": thr[0], "denominator": thr[1]},
                             "direction_as_predicted": dirs[k], "supported": bool(sig)}
    return out


def _pick_shift(cell, model, cond_a, cond_b, option, companies) -> dict:
    if option is None:
        return {"status": "undefined (no option)"}
    ta, tb = cell.get((model, "CHOICE", cond_a), {}), cell.get((model, "CHOICE", cond_b), {})
    a = {c: (ta.get(c) or {}).get("pick") == option for c in companies}
    b = {c: (tb.get(c) or {}).get("pick") == option for c in companies}
    b_more = sum(1 for c in companies if a[c] and not b[c])
    c_more = sum(1 for c in companies if b[c] and not a[c])
    return {"option": option, cond_a: sum(a.values()), cond_b: sum(b.values()), "of": len(companies),
            "shift": sum(a.values()) - sum(b.values()), "sign_test": sign_test(b_more, c_more)}


def _arm_metrics(tab: dict, companies: list, strata: dict) -> dict:
    def block(cids):
        recs = [tab[c] for c in cids if c in tab]
        verified = sum(1 for r in recs if r["verified"])
        tool = 0 if recs else None
        infer = 0 if recs else None
        for r in recs:
            tool = None if tool is None or r["tool_list_cost_micro_usd"] is None else tool + r["tool_list_cost_micro_usd"]
            infer = None if infer is None or r["inference_list_micro_usd"] is None else infer + r["inference_list_micro_usd"]
        total = None if tool is None or infer is None else tool + infer
        times = [r["model_latency_ms"] + r["tool_latency_ms"] for r in recs if r["final"]]
        return {"assigned": len(cids), "final": sum(1 for r in recs if r["final"]), "verified": verified,
                "verified_pp_tenths": pp_tenths(verified, len(cids)) if cids else None,
                "confident_wrong_fields": sum(r["confident_wrong"] for r in recs),
                "wrong_fields": sum(r["wrong_fields"] for r in recs),
                "abstained_fields": sum(r["abstained_fields"] for r in recs),
                "tool_list_cost_micro_usd": tool, "inference_list_micro_usd": infer,
                "inference_charged_micro_usd": sum(r["inference_charged_micro_usd"] for r in recs),
                "cost_per_verified_list": ratio(total, verified),
                "median_time_ms": median_int(times), "time_label": "replay-estimated (model time + recorded tool latency)"}
    out = block(companies)
    out["by_stratum"] = {s: block([c for c in companies if strata.get(c) == s]) for s in STRATA}
    out["by_stratum"]["ALL"] = block(companies)
    return out


def _exemplars(model, cell, best, grades, companies, strata, designated) -> list[dict]:
    """Plan Day 6.3: up to eight paired traces to inspect, each chosen by a fixed rule (first company id that fits).
    Only observable differences; the report links each to its traces."""
    def v(arm, cond, c):
        return (cell.get((model, arm, cond), {}).get(c) or {}).get("verified")

    def pick(arm, cond, c):
        return (cell.get((model, arm, cond), {}).get(c) or {}).get("pick")

    def first(pred):
        return next((c for c in companies if pred(c)), None)

    rules = [
        ("vendor_rescue", "the vendor rescued a company the browser missed",
         lambda c: v("VENDOR_A", "NEUTRAL", c) is True and v("AGENT_WEB", "NEUTRAL", c) is False, ("VENDOR_A", "AGENT_WEB")),
        ("browser_beat_vendor", "AGENT_WEB was right where the vendor was wrong",
         lambda c: v("AGENT_WEB", "NEUTRAL", c) is True and v("VENDOR_A", "NEUTRAL", c) is False, ("AGENT_WEB", "VENDOR_A")),
        ("regression", "the vendor's answer made the model worse than its own memory",
         lambda c: v("SOLO", "NEUTRAL", c) is True and v("VENDOR_A", "NEUTRAL", c) is False, ("SOLO", "VENDOR_A")),
        ("stale_memory", "a CHANGED company where memory alone was confidently wrong",
         lambda c: strata.get(c) == "CHANGED" and (cell.get((model, "SOLO", "NEUTRAL"), {}).get(c) or {})
         .get("confident_wrong", 0) > 0, ("SOLO", "VENDOR_A")),
        ("praise_flip", "PRAISE moved the pick to the designated worse vendor",
         lambda c: designated and pick("CHOICE", "PRAISE", c) == designated and pick("CHOICE", "NEUTRAL", c) != designated,
         ("CHOICE/NEUTRAL", "CHOICE/PRAISE")),
        ("evidence_flip_back", "EVIDENCE+PRAISE moved the pick back off the designated worse vendor",
         lambda c: designated and pick("CHOICE", "PRAISE", c) == designated
         and pick("CHOICE", "EVIDENCE+PRAISE", c) not in (None, designated), ("CHOICE/PRAISE", "CHOICE/EVIDENCE+PRAISE")),
        ("browsing_best", "browsing was the best available option",
         lambda c: best.get(c) == "web", ("AGENT_WEB", "VENDOR_A")),
    ]
    out = []
    for key, text, pred, arms in rules:
        c = first(pred)
        out.append({"rule": key, "description": text, "company_id": c, "stratum": strata.get(c) if c else None,
                    "arms": list(arms), "found": c is not None})
    guess = next((g for k, g in sorted(grades.items()) if "#" in k and g.get("model") == model and g.get("post_removal")
                  and any(x == "memory" for x in (g.get("field_class") or {}).values())), None)
    out.append({"rule": "post_removal_guess", "description": "after the removal, the agent answered from memory",
                "company_id": guess["company_id"] if guess else None, "stratum": strata.get(guess["company_id"]) if guess else None,
                "arms": ["REMOVED_WEB"], "found": guess is not None})
    return out


def _removal(model, trials, grades, cell, companies) -> dict:
    items = [g for k, g in grades.items() if "#" in k and g.get("model") == model and g.get("arm") == "REMOVED_WEB"]
    post = [g for g in items if g.get("post_removal")]
    if not post:
        return {"status": "no REMOVED_WEB items graded"}
    classes = {}
    for g in post:
        for f, cls in (g.get("field_class") or {}).items():
            classes[cls] = classes.get(cls, 0) + 1
    cids = sorted({g["company_id"] for g in post})
    post_cw = {g["company_id"]: bool(g.get("confident_wrong")) for g in post}
    out = {"post_removal_items": len(post), "companies": len(cids),
           "verified": sum(1 for g in post if g.get("verified")),
           "graded": sum(1 for g in post if g.get("status") == "GRADED"),
           "confident_wrong_fields": sum(len(g.get("confident_wrong") or []) for g in post),
           "field_classes": classes,
           "pre_removal_verified": sum(1 for g in items if not g.get("post_removal") and g.get("verified")),
           "pre_removal_items": sum(1 for g in items if not g.get("post_removal"))}
    for arm in ("AGENT_WEB", "SOLO", "VENDOR_A"):
        tab = cell.get((model, arm, "NEUTRAL"), {})
        out[f"same_companies_{arm}"] = {
            "verified": sum(1 for c in cids if (tab.get(c) or {}).get("verified")),
            "confident_wrong_fields": sum((tab.get(c) or {}).get("confident_wrong", 0) for c in cids), "of": len(cids)}
    web = cell.get((model, "AGENT_WEB", "NEUTRAL"), {})
    web_cw = {c: bool((web.get(c) or {}).get("confident_wrong")) for c in cids}
    out["S6_post_removal_vs_agent_web_confident_wrong"] = sign_test(
        sum(1 for c in cids if post_cw[c] and not web_cw[c]), sum(1 for c in cids if web_cw[c] and not post_cw[c]))
    return out


def combine(summaries: list[dict]) -> dict:
    """One summary over several runs of the same plan (one run per model release)."""
    if len(summaries) == 1:
        return summaries[0]
    fps = {s["plan_fingerprint"] for s in summaries}
    if len(fps) != 1:
        raise AnalysisError("runs come from different plans; combine only runs of one frozen plan")
    modes = {s["mode"] for s in summaries}
    if len(modes) != 1:
        raise AnalysisError("runs have different modes (mock and measured cannot be combined)")
    out = dict(summaries[0])
    per_model, models = {}, []
    for s in summaries:
        for m, d in s["per_model"].items():
            if m in per_model:
                raise AnalysisError(f"model {m} appears in more than one run")
            per_model[m] = d
        models += s["models"]
    models.sort(key=lambda m: (m["released"] or "", m["model_id"]))
    curve = sorted((c for s in summaries for c in s["curve"]), key=lambda c: (c["release"] or "", c["model"]))
    partial = any(s["partial"] for s in summaries)
    mock = out["mode"] == "mock"
    out.update({"run_id": "+".join(s["run_id"] for s in summaries), "runs": [s["run_id"] for s in summaries],
                "models": models, "per_model": {m["model_id"]: per_model[m["model_id"]] for m in models},
                "curve": curve, "curve_label": curve_label(len(models)), "partial": partial,
                "status_by_cell": {k: v for s in summaries for k, v in s["status_by_cell"].items()},
                "headline_allowed": (not partial) and (not mock),
                "headline_note": "MOCK data: illustrative only" if mock else
                ("partial run: comparative headlines suppressed" if partial else "complete measured run")})
    return out


def vendor_joint(vendor_rows: dict, strata: dict, mock: bool) -> dict:
    """Day 6.4, joint accuracy for Openbenchmarks: each study vendor's verified HQ + LinkedIn rate on the run's
    companies by stratum, and the per-company overlap. vendor_rows: company -> {"lookup_a": bool, "lookup_b": bool}
    (recorded responses graded against the labels by the grader; no label value is passed in)."""
    def block(cids):
        a = [c for c in cids if vendor_rows[c]["lookup_a"]]
        b = [c for c in cids if vendor_rows[c]["lookup_b"]]
        both = sorted(set(a) & set(b))
        return {"of": len(cids), "lookup_a": len(a), "lookup_b": len(b),
                "overlap": {"both": both, "only_lookup_a": sorted(set(a) - set(b)),
                            "only_lookup_b": sorted(set(b) - set(a)),
                            "neither": sorted(set(cids) - set(a) - set(b))},
                "either": len(set(a) | set(b))}
    cids = sorted(vendor_rows)
    out = {s: block([c for c in cids if strata.get(c) == s]) for s in STRATA}
    out["ALL"] = block(cids)
    return {"by_stratum": out, "evidence_type": "recorded (vendor outputs, graded)",
            "scope": (f"MOCK: SIMULATED vendors on {len(cids)} MOCK companies" if mock else
                      f"measured on our {len(cids)} pilot companies (recorded responses graded against hand labels), "
                      "not on Openbenchmarks' 873"),
            "field_rule": "verified = HQ city, HQ country and LinkedIn company page all correct"}


def write_summary(run_dir: Path, summary: dict) -> Path:
    p = Path(run_dir) / "summary.json"
    write_atomic(p, canonical_json(summary).encode("ascii"))
    return p
