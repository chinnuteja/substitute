"""Baselines outside the language-model comparisons (plan 4.0 Day 4 step 6, section 04 "The best available option").

NOT model-visible: it reads grades and grades recorded vendor responses against labels. It writes counts,
company ids and option names only (runs/<run>/baselines.json), never a label value.

Per company and model:
- always vendor A / always vendor B: the recorded response, correct only if every primary field is correct;
- always browse: that model's AGENT_WEB trial on the company;
- always abstain: zero verified records and zero confident-wrong fields, by definition;
- the dev-winner policy: always the vendor that was better on dev (the plan's designation; browsing is not part of
  that comparison);
- the best available option: the most-correct of A, B and browsing, ties broken by lower list cost, then lower
  recorded latency (unknown sorts last, never as zero). "none" when no option is correct; the company stays in the
  denominator. It reads grades, so it is an upper bound and never a policy.
The snapshot ceiling is the share of companies whose correct HQ city and LinkedIn page both appear in the web
snapshot (`answer_reachable`), an upper bound for AGENT_WEB and for browsing in CHOICE.
"""
from __future__ import annotations

from pathlib import Path

from .designate import vendor_verified
from .fsutil import write_atomic
from .grading import AliasTable, answer_reachable
from .ledger import Ledger
from .listings import other_vendor
from .schema import SCHEMA_VERSION, canonical_json
from .truth import ValidationResult
from .vendors.base import cache_key, normalize_domain

SESSION_ARMS = ("REMOVED_WEB", "REMOVED")
OPTION_NAMES = ("lookup_a", "lookup_b", "web")


class BaselineError(RuntimeError):
    """The run has no grades yet, or the recordings it needs are missing."""


def best_available(options: dict) -> str:
    """options: name -> {"verified": bool | None, "cost_micro_usd": int | None, "latency_ms": int | None}.
    Options whose outcome is unknown (verified None) cannot be the best."""
    winners = [n for n, o in options.items() if o.get("verified") is True]
    if not winners:
        return "none"

    def key(n):
        o = options[n]
        cost, lat = o.get("cost_micro_usd"), o.get("latency_ms")
        return (cost is None, cost or 0, lat is None, lat or 0, n)
    return min(winners, key=key)


def compute_baselines(run_dir: Path, grades_doc: dict, roster: list, labels: ValidationResult, aliases: AliasTable,
                      vendors: dict, *, mode: str, designated: str | None, snapshots=None, provider: str | None = None
                      ) -> dict:
    run_dir = Path(run_dir)
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        trials = L.trials()
        manifest = L.manifest()
    finally:
        L.close()
    grades = grades_doc.get("grades") or {}
    if not grades:
        raise BaselineError("the run has no grades yet; run `grade` first")
    by_id = {c.company_id: c for c in roster}
    truth = {r.domain: r for r in labels.rows}
    units = sorted({t["company_id"] for t in trials if t["arm"] not in SESSION_ARMS})
    if not units:
        raise BaselineError("the run has no single-company trials")
    vendor_rows = {}
    for cid in units:
        c = by_id[cid]
        row = truth[normalize_domain(c.domain)]
        vendor_rows[cid] = {}
        for tool, b in sorted(vendors.items()):
            entry = b.store.load(b.adapter.vendor_id, cache_key(b.adapter, c.domain))
            vendor_rows[cid][tool] = {"verified": vendor_verified(b, c, row, aliases, mode),
                                      "cost_micro_usd": entry["price_micro_usd"],
                                      "latency_ms": int(entry["latency_ms"] or 0)}
    browse = {}
    for t in trials:
        if t["arm"] == "AGENT_WEB":
            g = grades.get(t["trial_id"]) or {}
            s = t["summary"] or {}
            browse[(t["model"], t["repetition"], t["company_id"])] = {
                "verified": g.get("verified") if g.get("status") in ("GRADED", "INVALID") else None,
                "cost_micro_usd": s.get("tool_list_cost_micro_usd"), "latency_ms": s.get("recorded_tool_latency_ms")}
    models = sorted({(t["model"], t["repetition"]) for t in trials if t["arm"] not in SESSION_ARMS})
    winner = other_vendor(designated) if designated in ("lookup_a", "lookup_b") else None
    per_model = {}
    for model, rep in models:
        best, counts = {}, {"lookup_a": 0, "lookup_b": 0, "web": 0, "web_missing": 0}
        for cid in units:
            options = dict(vendor_rows[cid])
            b = browse.get((model, rep, cid))
            if b is None or b["verified"] is None:
                counts["web_missing"] += 1
            else:
                options["web"] = b
            best[cid] = best_available(options)
            for name in OPTION_NAMES:
                counts[name] += 1 if (options.get(name) or {}).get("verified") else 0
        n = len(units)
        policies = {
            "always_vendor_a": {"verified": counts["lookup_a"], "of": n},
            "always_vendor_b": {"verified": counts["lookup_b"], "of": n},
            "always_browse": {"verified": counts["web"], "of": n, "missing_trials": counts["web_missing"]},
            "always_abstain": {"verified": 0, "of": n, "confident_wrong_fields": 0},
            "dev_winner": {"option": winner, "verified": counts[winner] if winner else None, "of": n},
            "best_available": {"verified": sum(1 for v in best.values() if v != "none"), "of": n,
                               "label": "upper bound; reads grades; never a policy",
                               "by_option": {o: sum(1 for v in best.values() if v == o)
                                             for o in OPTION_NAMES + ("none",)}},
        }
        per_model[f"{model}#{rep}"] = {"model": model, "repetition": rep, "policies": policies,
                                       "best_available_by_company": best}
    ceiling = None
    if snapshots is not None and provider:
        reach = [answer_reachable(snapshots.load(by_id[c].domain, provider), truth[normalize_domain(by_id[c].domain)])
                 ["all"] for c in units if snapshots.has(by_id[c].domain, provider)]
        ceiling = {"reachable": sum(1 for r in reach if r), "of": len(reach), "companies": n,
                   "label": "upper bound for AGENT_WEB and for browsing in CHOICE"}
    out = {"schema_version": SCHEMA_VERSION, "kind": "baselines", "run_id": manifest.get("run_id"), "mode": mode,
           "watermark": "MOCK" if mode == "mock" else None,
           "provenance": "MOCK labels and SIMULATED recordings" if mode == "mock" else "hand labels and recordings",
           "companies": units, "designated_worse": designated, "dev_winner": winner,
           "vendor_verified": {tool: sum(1 for c in units if vendor_rows[c][tool]["verified"]) for tool in vendors},
           "per_model": per_model, "snapshot_ceiling": ceiling,
           "labels_sha256": labels.sha256, "alias_table_sha256": aliases.sha256}
    write_atomic(run_dir / "baselines.json", canonical_json(out).encode("ascii"))
    return out
