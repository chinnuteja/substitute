"""The 120-scenario grid: six field pairs x value 1..20 cents, value objective, SKIP included.

Scenarios are equally weighted to show coverage of the decision space. They are
never a buyer distribution and never a market-share estimate.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

from .schema import SCHEMA_VERSION, SUPPORTED_FIELDS, Snapshot
from .scoring import BOUNDS_NOTE, DEFAULT_BUDGET_CENTS, DEFAULT_MAX_MS, decide
from .sources import SNAPSHOT_ID
from .witnesses import case_id

VALUES_CENTS = range(1, 21)


def grid_cases():
    for pair in combinations(SUPPORTED_FIELDS, 2):
        for v in VALUES_CENTS:
            yield pair, v


def run_grid(snapshot: Snapshot, max_ms: int = DEFAULT_MAX_MS,
             budget_cents: int = DEFAULT_BUDGET_CENTS) -> dict:
    scenarios = []
    for pair, v in grid_cases():
        d = decide(snapshot, pair, max_ms, budget_cents, "value", v)
        scenarios.append({"case": case_id(pair, v), "fields": list(pair), "value_cents": v,
                          "status": d["status"], "winner": d["winner"], "contenders": d["contenders"],
                          "options": d["options"]})
    summary = Counter(s["winner"] or s["status"] for s in scenarios)
    unresolved = Counter("-".join(s["fields"]) for s in scenarios if s["status"] == "UNRESOLVED")
    return {
        "schema_version": SCHEMA_VERSION,
        "snapshot": {"id": SNAPSHOT_ID, "sha256": snapshot.sha256, "n": snapshot.n},
        "params": {"max_ms": max_ms, "budget_cents": budget_cents, "objective": "value",
                   "value_cents": [min(VALUES_CENTS), max(VALUES_CENTS)],
                   "pairs": ["-".join(p) for p in combinations(SUPPORTED_FIELDS, 2)]},
        "weighting": "Equally weighted scenarios showing coverage; not a buyer distribution.",
        "note": BOUNDS_NOTE,
        "provenance": "derived",
        "scenarios": scenarios,
        "summary": dict(sorted(summary.items(), key=lambda kv: (-kv[1], kv[0]))),
        "unresolved_by_pair": dict(sorted(unresolved.items(), key=lambda kv: (-kv[1], kv[0]))),
    }
