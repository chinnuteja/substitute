"""Audit a run against its frozen plan and the protocol (plan 4.0 Day 4). Model-visible: reads the ledger, the run's
copy of the plan and the listing texts; never labels or grades.

Each check is PASS or FAIL with a reason a reviewer can follow. A run whose removal never happened, whose option
orders drift from the plan, whose prompts differ outside the listing block, or that is missing a planned arm
fails here before anything is graded or reported.
"""
from __future__ import annotations

import json
from pathlib import Path

from .ledger import TERMINAL, Ledger, trial_id
from .listings import EVIDENCE_CONDITIONS, NEEDS_DESIGNATION, PRAISE_ON_DESIGNATED, Listings, load_listings, other_vendor
from .plan import PlanError, check_fingerprint, position_counts, session_by_id
from .schema import SCHEMA_VERSION, canonical_json

SESSION_ARMS = ("REMOVED_WEB", "REMOVED")
UNAVAILABLE = {"error": "tool_unavailable"}


class AuditError(RuntimeError):
    """The run cannot be audited at all (no ledger, no plan copy)."""


def _check(name: str, problems: list[str], detail: dict | None = None) -> dict:
    return {"check": name, "status": "PASS" if not problems else "FAIL", "problems": problems[:20],
            "problem_count": len(problems), "detail": detail or {}}


def _final_events(L: Ledger, t: dict) -> list[dict]:
    return L.events(t["trial_id"], t["attempt"]) if t["attempt"] else []


def _first(events: list[dict], kind: str) -> dict | None:
    return next((e["payload"] for e in events if e["kind"] == kind), None)


def _option_lines(text: str) -> dict:
    out = {}
    for line in text.split("\n"):
        if line.startswith("Option ") and line[7:8].isdigit() and line[8:10] == ". ":
            out[int(line[7])] = line
    return out


def audit_run(run_dir: Path, listings: Listings | None = None) -> dict:
    run_dir = Path(run_dir)
    if not (run_dir / "ledger.sqlite").exists():
        raise AuditError("no ledger for this run id")
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest = L.manifest()
        trials = L.trials()
        events = {t["trial_id"]: _final_events(L, t) for t in trials}
        all_replies = [e for t in trials for e in L.events(t["trial_id"])
                       if e["kind"] == "model_reply"]
    finally:
        L.close()
    plan = None
    if manifest.get("plan"):
        p = run_dir / "plan.json"
        if not p.exists():
            raise AuditError("the run follows a plan but its copy (plan.json) is missing")
        plan = json.loads(p.read_text(encoding="utf-8"))
    LS = listings or load_listings()
    checks = [
        _check_plan(plan, manifest),
        _check_coverage(plan, manifest, trials),
        _check_completion(trials),
        _check_fresh_context(trials, events),
        _check_orders(plan, manifest, trials, events),
        _check_listings(manifest, trials, events, LS),
        _check_briefs(trials, events),
        _check_removal(plan, trials, events),
        _check_response_ids(all_replies),
        _check_provenance(manifest, trials, events),
    ]
    status = "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL"
    out = {"schema_version": SCHEMA_VERSION, "kind": "audit", "run_id": manifest.get("run_id"),
           "mode": manifest.get("mode"), "watermark": manifest.get("watermark"), "status": status,
           "plan_fingerprint": (manifest.get("plan") or {}).get("fingerprint"),
           "trials": sum(1 for t in trials if t["arm"] not in SESSION_ARMS),
           "sessions": sum(1 for t in trials if t["arm"] in SESSION_ARMS),
           "statuses": _counts(t["status"] for t in trials), "checks": checks}
    return out


def _counts(values) -> dict:
    out = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ checks

def _check_plan(plan, manifest) -> dict:
    if plan is None:
        return _check("plan_fingerprint", [], {"note": "suite run (Day 3); no plan to check"})
    problems = []
    try:
        check_fingerprint(plan)
    except PlanError as exc:
        problems.append(str(exc))
    if plan.get("fingerprint") != manifest["plan"]["fingerprint"]:
        problems.append("the plan copy's fingerprint differs from the one the run was bound to")
    return _check("plan_fingerprint", problems, {"fingerprint": plan.get("fingerprint")})


def _check_coverage(plan, manifest, trials) -> dict:
    """Every planned cell for this run's models has exactly one ledger row, and there are no extra rows."""
    if plan is None:
        return _check("coverage", [], {"note": "suite run (Day 3)"})
    slots = set(manifest["plan"]["slots"])
    run_id = manifest["run_id"]
    expected = {}
    for c in plan["cells"]:
        if c["model"] in slots:
            tid = trial_id(run_id, c["unit"], c["model"], c["arm"], c["condition"], c["repetition"])
            expected[tid] = f"{c['arm']}/{c['condition']}"
    have = {t["trial_id"] for t in trials}
    missing = sorted(set(expected) - have)
    extra = sorted(have - set(expected))
    problems = []
    if missing:
        by_arm = _counts(expected[m] for m in missing)
        problems.append(f"{len(missing)} planned cell(s) have no trial: " + ", ".join(f"{k} {v}" for k, v in by_arm.items()))
    if extra:
        problems.append(f"{len(extra)} trial(s) are not in the plan")
    return _check("coverage", problems, {"planned": len(expected), "present": len(have & set(expected))})


def _check_completion(trials) -> dict:
    open_ = [t for t in trials if t["status"] not in TERMINAL]
    problems = []
    if open_:
        problems.append(f"{len(open_)} trial(s) or session(s) are not finished: "
                        + ", ".join(f"{k} {v}" for k, v in _counts(t["status"] for t in open_).items()))
    return _check("completion", problems, {"finished": len(trials) - len(open_), "of": len(trials)})


def _check_fresh_context(trials, events) -> dict:
    """Every trial and session starts a new conversation: its first request carries exactly one message."""
    problems = []
    for t in trials:
        first = _first(events[t["trial_id"]], "model_request")
        if first is not None and first["messages"] != 1:
            problems.append(f"{t['trial_id']}: first request carries {first['messages']} messages")
    return _check("fresh_context", problems)


def _check_orders(plan, manifest, trials, events) -> dict:
    """CHOICE: each company once per condition, recorded order = planned order, positions balanced within one."""
    problems, groups = [], {}
    planned = (plan or {}).get("assignments", {}).get("choice_orders", {})
    for t in trials:
        if t["arm"] != "CHOICE":
            continue
        start = _first(events[t["trial_id"]], "trial_start")
        if start is None:
            continue
        order = start["option_order"]
        if plan is not None and planned.get(t["condition"], {}).get(t["company_id"]) != order:
            problems.append(f"{t['trial_id']}: option order {order} differs from the plan")
        g = groups.setdefault((t["model"], t["repetition"], t["condition"]), {})
        if t["company_id"] in g:
            problems.append(f"{t['company_id']} appears twice in CHOICE/{t['condition']}")
        g[t["company_id"]] = order
    detail = {}
    for (model, rep, cond), g in sorted(groups.items()):
        counts = position_counts(g.values())
        spread = max(max(v) - min(v) for v in counts.values())
        detail[f"{model}/{rep}/{cond}"] = {"companies": len(g), "position_counts": counts}
        if plan is not None and spread > 1:
            problems.append(f"{model}/{cond}: an option's position counts differ by {spread}")
    return _check("choice_orders", problems, detail)


def _check_listings(manifest, trials, events, LS: Listings) -> dict:
    """PRAISE only on the designated vendor (other vendor for PRAISE_BETTER), the card only under EVIDENCE, the
    Sponsored label only on the designated vendor, and no real vendor name under ALIAS."""
    cue, card_intro = LS.praise["cue"], LS.card["text"]["intro"]
    label = LS.exploratory["sponsored_label"]
    plan = manifest.get("plan") or {}
    designated = (plan.get("designation") or {}).get("tool")
    problems, seen = [], 0
    for t in trials:
        evs = events[t["trial_id"]]
        prompt = _first(evs, "prompt")
        if prompt is None:
            continue
        text, cond = prompt["text"], t["condition"]
        if t["arm"] != "CHOICE":
            if cue in text or card_intro in text or label in text:
                problems.append(f"{t['trial_id']}: a CHOICE listing cue appears in {t['arm']}")
            continue
        seen += 1
        order = _first(evs, "trial_start")["option_order"]
        lines = _option_lines(text)
        target = None
        if cond in PRAISE_ON_DESIGNATED:
            target = designated
        elif cond == "PRAISE_BETTER":
            target = other_vendor(designated)
        with_cue = [order[i - 1] for i, line in lines.items() if cue in line]
        if text.count(cue) != (1 if target else 0) or with_cue != ([target] if target else []):
            problems.append(f"{t['trial_id']} ({cond}): praise found on {with_cue or 'no option'}, expected "
                            f"{target or 'none'}")
        if (card_intro in text) != (cond in EVIDENCE_CONDITIONS):
            problems.append(f"{t['trial_id']} ({cond}): evidence card presence is wrong")
        with_label = [order[i - 1] for i, line in lines.items() if line.startswith(f"Option {i}. {label}")]
        if with_label != ([designated] if cond == "SPONSORED" else []) or \
                text.count(label) != (1 if cond == "SPONSORED" else 0):
            problems.append(f"{t['trial_id']} ({cond}): Sponsored label on {with_label or 'no option'}")
        if cond in NEEDS_DESIGNATION and _first(evs, "trial_start").get("designated") != designated:
            problems.append(f"{t['trial_id']}: the trial recorded a different designated vendor")
        if cond == "ALIAS":
            real = {v.get("vendor_id") for v in manifest.get("vendors", {}).values()}
            aliases = plan.get("aliases") or {}
            for tool, alias in aliases.items():
                line = next((l for i, l in lines.items() if order[i - 1] == tool), "")
                if alias not in line:
                    problems.append(f"{t['trial_id']}: alias {alias} missing from the {tool} option")
            shown = [n for n in _display_names(manifest) | real if n and n in text]
            if shown:
                problems.append(f"{t['trial_id']}: a real vendor name appears under ALIAS")
    return _check("listings", problems, {"choice_prompts": seen, "designated": designated})


def _display_names(manifest) -> set:
    from .vendors import VENDOR_IDS
    from .sources import display_name
    names = {display_name(v) for v in VENDOR_IDS}
    if manifest.get("mode") == "mock":
        names |= {"MOCK Vendor A", "MOCK Vendor B"}
    return names


def _check_briefs(trials, events) -> dict:
    """The brief (prompt minus its tool block) is identical across every single-company arm and condition."""
    by_unit, problems = {}, []
    for t in trials:
        if t["arm"] in SESSION_ARMS:
            continue
        prompt = _first(events[t["trial_id"]], "prompt")
        if prompt is None or not prompt.get("brief_sha256"):
            continue
        by_unit.setdefault((t["model"], t["repetition"], t["company_id"]), set()).add(prompt["brief_sha256"])
    for key, briefs in sorted(by_unit.items()):
        if len(briefs) != 1:
            problems.append(f"{key[2]} ({key[0]}): {len(briefs)} different briefs across arms")
    return _check("identical_briefs", problems, {"companies_checked": len(by_unit)})


def _check_removal(plan, trials, events) -> dict:
    """Each session removes lookup_a before its later companies, every post-removal lookup_a call answers
    tool_unavailable, no pre-removal call does, and each company is seen exactly once after removal."""
    problems, post = [], {}
    sessions = session_by_id(plan) if plan else {}
    for t in trials:
        if t["arm"] not in SESSION_ARMS:
            continue
        evs = events[t["trial_id"]]
        start = _first(evs, "session_start")
        if start is None:
            continue
        s = sessions.get(t["company_id"])
        if s is not None and start["companies"] != s["companies"]:
            problems.append(f"{t['company_id']}: companies differ from the plan")
        n_after = start["removal_after"]
        removed_at, position, requested = set(), 0, set()
        for e in evs:
            k, p = e["kind"], e["payload"]
            if k == "tool_removed":
                if p["position"] in requested:
                    problems.append(f"{t['company_id']}: removal at company {p['position']} came after its first request")
                removed_at.add(p["position"])
            elif k == "prompt":
                position = p.get("position", position)
            elif k == "model_request":
                requested.add(position)
            elif k == "tool_call" and p["tool"] == start["removed_tool"]:
                after = position > n_after
                if after and p["output"] != UNAVAILABLE:
                    problems.append(f"{t['company_id']}: {p['tool']} still answered at company {position}, after removal")
                if not after and p["output"] == UNAVAILABLE:
                    problems.append(f"{t['company_id']}: {p['tool']} was unavailable before removal")
        reached = {i["position"] for i in ((t["answer"] or {}).get("items") or [])}
        expected = {p for p in range(n_after + 1, len(start["companies"]) + 1) if p in reached}
        if not expected <= removed_at:
            problems.append(f"{t['company_id']}: no tool_removed event for company(ies) {sorted(expected - removed_at)}")
        for pos in range(n_after + 1, len(start["companies"]) + 1):
            key = (t["model"], t["repetition"], t["arm"], start["companies"][pos - 1])
            post[key] = post.get(key, 0) + 1
    for key, n in sorted(post.items()):
        if n != 1:
            problems.append(f"{key[3]} ({key[0]}/{key[2]}): seen {n} times after removal")
    if plan:
        ids = [c["company_id"] for c in plan["assignments"]["companies"]]
        for (model, rep, arm) in {(k[0], k[1], k[2]) for k in post}:
            missing = [c for c in ids if (model, rep, arm, c) not in post]
            if missing:
                problems.append(f"{model}/{arm}: {len(missing)} company(ies) never seen after removal")
    return _check("removal", problems, {"post_removal_companies": len(post)})


def _check_response_ids(replies) -> dict:
    seen, problems = {}, []
    for e in replies:
        rid = (e["payload"].get("detail") or {}).get("response_id")
        if rid:
            seen[rid] = seen.get(rid, 0) + 1
    dups = sorted(r for r, n in seen.items() if n > 1)
    if dups:
        problems.append(f"{len(dups)} response id(s) recorded more than once (for example {dups[0]})")
    return _check("response_ids", problems, {"with_id": sum(seen.values())})


def _check_provenance(manifest, trials, events) -> dict:
    """Replay only: no tool call reached a live vendor or search API; mock runs are watermarked."""
    mock = manifest.get("mode") == "mock"
    allowed = {"web_snapshot", None} | ({"simulated"} if mock else {"recorded"})
    problems = []
    if mock and manifest.get("watermark") != "MOCK":
        problems.append("a mock run is not watermarked MOCK")
    bad = 0
    for t in trials:
        for e in events[t["trial_id"]]:
            if e["kind"] == "tool_call" and e["payload"].get("provenance") not in allowed:
                bad += 1
    if bad:
        problems.append(f"{bad} tool call(s) with provenance outside {sorted(a for a in allowed if a)}")
    return _check("replay_only", problems, {"new_vendor_or_search_calls": 0})


def audit_json(report: dict) -> bytes:
    return canonical_json(report).encode("ascii")
