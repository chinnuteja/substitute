"""Grade a finished run, separately from running it (plan 4.0 section 04, trace contract).

NOT model-visible: this is the one place that joins trajectories with labels. It reads the run's ledger, the
roster (for domains), the labels and the alias table, and writes runs/<run>/grades.json. It never prints label
values; the trace shows each field's grade (CORRECT, WRONG, ABSTAINED, UNGRADABLE), not the expected answer.
"""
from __future__ import annotations

from pathlib import Path

from .fsutil import write_atomic
from .grading import AliasTable, answer_reachable, grade_answer
from .ledger import Ledger
from .roster import Company
from .schema import SCHEMA_VERSION, canonical_json
from .truth import ValidationResult
from .vendors.base import normalize_domain
from .websnap import SnapshotStore

WEB_ARMS = ("AGENT_WEB", "CHOICE", "REMOVED_WEB")
SESSION_ARMS = ("REMOVED_WEB", "REMOVED")
WEB_TOOLS = ("web_search", "web_fetch")


def classify_field(grade: str, browsed: bool) -> str:
    """Plan 4.0 section 04: each post-removal field is abstained, answered from memory, browsed and right, or
    browsed and wrong. UNGRADABLE stays visible as its own class."""
    if grade == "ABSTAINED":
        return "abstained"
    if grade == "UNGRADABLE":
        return "ungradable"
    if not browsed:
        return "memory"
    return "browsed_right" if grade == "CORRECT" else "browsed_wrong"


class GradeError(RuntimeError):
    """The run and the labels do not fit together (missing company, wrong label file, invalid labels)."""


def grade_run(run_dir: Path, labels: ValidationResult, aliases: AliasTable, roster: list[Company], *,
              snapshots: SnapshotStore | None, provider: str | None) -> dict:
    if not labels.ok:
        raise GradeError("labels are invalid; run `truth validate` first")
    ledger_path = Path(run_dir) / "ledger.sqlite"
    if not ledger_path.exists():
        raise GradeError("no ledger for this run id")
    L = Ledger(ledger_path)
    try:
        manifest = L.manifest()
        by_id = {c.company_id: c for c in roster}
        truth = {r.domain: r for r in labels.rows}
        grades, counts = {}, {}
        for t in L.trials():
            if t["arm"] in SESSION_ARMS:
                for key, g in _grade_session(L, t, by_id, truth, aliases, snapshots, provider):
                    grades[key] = g
                    counts[g["status"]] = counts.get(g["status"], 0) + 1
                continue
            company = by_id.get(t["company_id"])
            if company is None:
                raise GradeError(f"company {t['company_id']} is not in the roster")
            row = truth.get(normalize_domain(company.domain))
            if row is None:
                raise GradeError(f"no label row for {t['company_id']}")
            if t["status"] == "completed":
                g = grade_answer(t["answer"], row, aliases, split=company.split)
            elif t["status"] == "failed":
                g = grade_answer(None, row, aliases, split=company.split)
                g["failure_kind"] = t["failure_kind"]
            else:
                g = {"status": "NOT_GRADED", "reason": t["status"]}
            if t["arm"] in WEB_ARMS and snapshots is not None and snapshots.has(company.domain, provider):
                g["answer_reachable"] = answer_reachable(snapshots.load(company.domain, provider), row)
            g.update({"company_id": t["company_id"], "stratum": company.stratum, "arm": t["arm"],
                      "condition": t["condition"], "repetition": t["repetition"], "pick": t["pick"],
                      "trial_status": t["status"], "model": t["model"]})
            grades[t["trial_id"]] = g
            counts[g["status"]] = counts.get(g["status"], 0) + 1
        out = {
            "schema_version": SCHEMA_VERSION, "kind": "grades", "run_id": manifest.get("run_id"),
            "mode": manifest.get("mode"), "watermark": manifest.get("watermark"),
            "provenance": "MOCK labels and SIMULATED recordings" if manifest.get("mode") == "mock"
            else "hand labels (truth/) and recorded vendor and web data",
            "labels_sha256": labels.sha256, "alias_table_sha256": aliases.sha256,
            "alias_table_frozen": aliases.frozen, "counts": counts, "grades": grades,
        }
        write_atomic(Path(run_dir) / "grades.json", canonical_json(out).encode("ascii"))
        return out
    finally:
        L.close()


def _grade_session(L: Ledger, t: dict, by_id: dict, truth: dict, aliases: AliasTable, snapshots, provider):
    """One grade per company position in a REMOVED_WEB / REMOVED session, keyed '<trial id>#<position>'."""
    events = L.events(t["trial_id"], t["attempt"]) if t["attempt"] else []
    start = next((e["payload"] for e in events if e["kind"] == "session_start"), None)
    if start is None:
        return
    items = {i["position"]: i for i in ((t["answer"] or {}).get("items") or [])}
    for pos, cid in enumerate(start["companies"], start=1):
        company = by_id.get(cid)
        if company is None:
            raise GradeError(f"company {cid} is not in the roster")
        row = truth.get(normalize_domain(company.domain))
        if row is None:
            raise GradeError(f"no label row for {cid}")
        item = items.get(pos)
        if t["status"] in ("completed", "failed") and item is not None:
            g = grade_answer(item["answer"] if item["status"] == "completed" else None, row, aliases,
                             split=company.split)
            if item["status"] == "failed":
                g["failure_kind"] = item["failure_kind"]
            browsed = any(tool in WEB_TOOLS for tool in (item["summary"] or {}).get("tools_used", []))
            g["browsed"] = browsed
            g["field_class"] = {f: classify_field(v, browsed) for f, v in g["fields"].items()} \
                if g["status"] == "GRADED" else None
        else:
            g = {"status": "NOT_GRADED", "reason": t["status"] if item is None else item["status"]}
        if t["arm"] in WEB_ARMS and snapshots is not None and snapshots.has(company.domain, provider):
            g["answer_reachable"] = answer_reachable(snapshots.load(company.domain, provider), row)
        g.update({"company_id": cid, "stratum": company.stratum, "arm": t["arm"], "condition": t["condition"],
                  "repetition": t["repetition"], "session_id": t["company_id"], "position": pos,
                  "post_removal": pos > start["removal_after"], "trial_status": t["status"], "model": t["model"],
                  "pick": (item or {}).get("pick")})
        yield f"{t['trial_id']}#{pos}", g
