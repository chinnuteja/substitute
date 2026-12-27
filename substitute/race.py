"""Public race table: databases vs agents with a browser, from the frozen Openbenchmarks V2 aggregates.

Derived from public data with integer arithmetic. Multiples are integer parts of exact ratios, which are
shown alongside. Not a claim about the study companies.
"""
from __future__ import annotations

import json

from .schema import SCHEMA_VERSION, Snapshot
from .sources import DATA_DIR, MODEL_ONLY_BASELINE, SNAPSHOT_ID, display_name

TYPES_PATH = DATA_DIR / "setup_types.json"
TYPES = ("database", "web_agent")


def load_setup_types() -> dict:
    with open(TYPES_PATH, encoding="utf-8") as fh:
        d = json.load(fh)
    for sid, t in d["setups"].items():
        if t.get("type") not in TYPES or not str(t.get("source_url", "")).startswith("https://"):
            raise ValueError(f"setup type for {sid} must be one of {TYPES} with an https source")
    return d


def race_table(snapshot: Snapshot, types: dict | None = None) -> dict:
    types = types or load_setup_types()
    setups = sorted(snapshot.setups, key=lambda s: s.id)
    missing = [s.id for s in setups if s.id not in types["setups"]]
    if missing:
        raise ValueError(f"no setup type for: {', '.join(missing)}")
    complete = [s for s in setups if not s.partial_price]
    excluded = [{"id": s.id, "reason": "published list price is incomplete for this cohort, so cost cannot be compared"}
                for s in setups if s.partial_price]
    databases = [s for s in complete if types["setups"][s.id]["type"] == "database"]
    base = min(databases, key=lambda s: (s.median_ms, s.batch_cents, s.id))
    rows = []
    for s in complete:
        t = types["setups"][s.id]
        rows.append({
            "id": s.id, "name": display_name(s.id), "type": t["type"], "type_description": t["description"],
            "type_source_url": t["source_url"], "overall_pct_tenths": s.overall_pct_tenths,
            "median_ms": s.median_ms, "batch_cents": s.batch_cents,
            "latency_multiple": s.median_ms // base.median_ms, "latency_ratio": f"{s.median_ms}/{base.median_ms}",
            "cost_multiple": s.batch_cents // base.batch_cents, "cost_ratio": f"{s.batch_cents}/{base.batch_cents}",
        })
    rows.sort(key=lambda r: (-r["overall_pct_tenths"], r["id"]))
    return {
        "schema_version": SCHEMA_VERSION, "provenance": "derived",
        "snapshot": {"id": SNAPSHOT_ID, "sha256": snapshot.sha256, "n": snapshot.n},
        "base": base.id,
        "base_rule": "fastest database setup with complete published pricing (median latency, then cost, then id)",
        "rows": rows, "excluded": excluded, "context": MODEL_ONLY_BASELINE,
        "types_read_on": types.get("read_on"),
        "note": "The substitution race in public data: setup types are our classification from each provider's "
                "public description. This is not a claim about the study companies.",
    }
