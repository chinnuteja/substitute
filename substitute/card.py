"""Zero-inference result (plan Day 6.5): remove one provider at a time from the eligible market across the 120 grid
scenarios and report what the buyer loses. Derived from public aggregates only; no model, vendor or label is read.

For each scenario where the removed provider was the proven winner, the loss is bounded by two exact differences in
net cents:
    low  = removed provider's low net  - best remaining option's high net
    high = removed provider's high net - best remaining option's low net
where the remaining options include SKIP (0, 0) and "best" is the highest high (for low) and the highest low (for
high). Bounds come from field totals alone; they are not confidence intervals. A scenario where the provider was not
a proven winner shows no proven loss, even if it was a contender.

This is "Remove provider from comparison": a buyer's decision with one provider gone. It is distinct from "Remove the
vendor" in agent traces, which is measured behavior.
"""
from __future__ import annotations

import dataclasses
from collections import Counter

from .grid import grid_cases
from .schema import SCHEMA_VERSION, Snapshot
from .scoring import BOUNDS_NOTE, DEFAULT_BUDGET_CENTS, DEFAULT_MAX_MS, decide
from .sources import SNAPSHOT_ID
from .witnesses import case_id


def _without(snapshot: Snapshot, provider_id: str) -> Snapshot:
    return dataclasses.replace(snapshot, setups=tuple(s for s in snapshot.setups if s.id != provider_id))


def remove_provider(snapshot: Snapshot, provider_id: str, max_ms: int = DEFAULT_MAX_MS,
                    budget_cents: int = DEFAULT_BUDGET_CENTS) -> dict:
    if provider_id not in {s.id for s in snapshot.setups}:
        raise ValueError(f"unknown provider {provider_id!r}")
    reduced = _without(snapshot, provider_id)
    rows = []
    for pair, v in grid_cases():
        before = decide(snapshot, pair, max_ms, budget_cents, "value", v)
        after = decide(reduced, pair, max_ms, budget_cents, "value", v)
        row = {"case": case_id(pair, v), "fields": list(pair), "value_cents": v,
               "before": {"status": before["status"], "winner": before["winner"], "contenders": before["contenders"]},
               "after": {"status": after["status"], "winner": after["winner"], "contenders": after["contenders"]},
               "eligible": provider_id in before["eligible"], "lost_proven_winner": False, "loss_cents": None,
               "new_uncertainty": before["status"] == "WINNER" and after["status"] != "WINNER",
               "resolved": before["status"] == "UNRESOLVED" and after["status"] == "WINNER"}
        if before["status"] == "WINNER" and before["winner"] == provider_id:
            mine = next(o for o in before["options"] if o["id"] == provider_id)
            rest = after["options"]
            row["lost_proven_winner"] = True
            row["loss_cents"] = {"low": mine["low"] - max(o["high"] for o in rest),
                                 "high": mine["high"] - max(o["low"] for o in rest),
                                 "best_alternative": after["winner"] or "UNRESOLVED"}
        rows.append(row)
    lost = [r for r in rows if r["lost_proven_winner"]]
    return {
        "schema_version": SCHEMA_VERSION, "kind": "provider_removal", "provenance": "derived",
        "snapshot": {"id": SNAPSHOT_ID, "sha256": snapshot.sha256, "n": snapshot.n},
        "removed": provider_id, "params": {"max_ms": max_ms, "budget_cents": budget_cents, "objective": "value"},
        "eligible": any(r["eligible"] for r in rows),
        "scenarios": rows, "of": len(rows),
        "lost_proven_winners": len(lost),
        "surviving_alternatives": dict(sorted(Counter(r["loss_cents"]["best_alternative"] for r in lost).items())),
        "new_uncertainty": sum(1 for r in rows if r["new_uncertainty"]),
        "resolved_by_removal": sum(1 for r in rows if r["resolved"]),
        "note": BOUNDS_NOTE + " Remove provider from comparison is a buyer's decision with one provider gone, derived "
                              "from public aggregates; it is not agent behavior.",
        "weighting": "Equally weighted scenarios showing coverage; not a buyer distribution.",
    }


def market_removal(snapshot: Snapshot, max_ms: int = DEFAULT_MAX_MS, budget_cents: int = DEFAULT_BUDGET_CENTS) -> dict:
    """remove_provider for every provider that is eligible under the caps (removing an ineligible one changes
    nothing, so it is listed without scenarios)."""
    out = {}
    for s in sorted(snapshot.setups, key=lambda s: s.id):
        r = remove_provider(snapshot, s.id, max_ms, budget_cents)
        if not r["eligible"]:
            out[s.id] = {"removed": s.id, "eligible": False, "lost_proven_winners": 0, "new_uncertainty": 0,
                         "note": "not eligible under the caps; removing it changes no decision"}
        else:
            out[s.id] = r
    return {"schema_version": SCHEMA_VERSION, "kind": "market_removal", "provenance": "derived",
            "params": {"max_ms": max_ms, "budget_cents": budget_cents}, "providers": out}
