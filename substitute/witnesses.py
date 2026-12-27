"""Witness worlds: concrete cohorts with the same field totals but different joints.

For two fields with correct counts a and b over N companies and a hypothesized
joint j, the 2x2 bins are [both, only_a, only_b, neither] = [j, a-j, b-j, N-a-b+j].
A world is feasible only if every bin is non-negative. Two feasible worlds with
opposite winners prove that field totals alone cannot settle a decision.
Witness worlds are ILLUSTRATIVE: they are not claims about the private rows.
"""
from __future__ import annotations

import re

from .schema import Snapshot
from .scoring import (DEFAULT_BUDGET_CENTS, DEFAULT_MAX_MS, SKIP, ParameterError, decide,
                      parse_fields)
from .sources import display_name, load_curated_witnesses

WITNESS_LABEL = "Illustrative, same field totals"
_CASE_RE = re.compile(r"([a-z]+(?:-[a-z]+)*)-([0-9]{2})")


class WitnessError(ValueError):
    """A hypothesized world is infeasible."""


def bins(n: int, a: int, b: int, j: int) -> tuple[int, int, int, int]:
    if not (0 <= a <= n and 0 <= b <= n):
        raise WitnessError(f"marginals a={a}, b={b} must lie in 0..{n}")
    cells = (j, a - j, b - j, n - a - b + j)
    if any(c < 0 for c in cells):
        raise WitnessError(f"joint {j} is infeasible for a={a}, b={b}, N={n}: bins {list(cells)}")
    return cells


def marginals_from_bins(cells: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Rebuild explicit rows from the bins and recount them: (a, b, joint, N)."""
    both, only_a, only_b, neither = cells
    rows = [(1, 1)] * both + [(1, 0)] * only_a + [(0, 1)] * only_b + [(0, 0)] * neither
    return (sum(r[0] for r in rows), sum(r[1] for r in rows),
            sum(1 for r in rows if r[0] and r[1]), len(rows))


def case_id(fields, value_cents: int) -> str:
    return f"{'-'.join(fields)}-{value_cents:02d}"


def parse_case_id(text: str) -> tuple[tuple[str, ...], int]:
    m = _CASE_RE.fullmatch(text or "")
    if not m:
        raise ParameterError(f"case {text!r} must look like hq-linkedin-07 (fields, then two-digit cents)")
    fields = parse_fields(m.group(1).split("-"))
    value = int(m.group(2))
    if value < 1:
        raise ParameterError("case value must be at least 01 cents")
    return fields, value


def build_world(snapshot: Snapshot, fields, value_cents: int, joints: dict, label: str) -> dict:
    fa, fb = fields
    providers, nets = [], {}
    for sid in sorted(joints):
        s = snapshot.get(sid)
        a, b, j = s.counts[fa], s.counts[fb], joints[sid]
        cells = bins(snapshot.n, a, b, j)
        if marginals_from_bins(cells) != (a, b, j, snapshot.n):
            raise WitnessError(f"reconstruction failed for {sid}")
        nets[sid] = j * value_cents - s.batch_cents
        providers.append({"id": sid, "field_a": a, "field_b": b, "joint": j, "bins": list(cells),
                          "batch_cents": s.batch_cents, "net_cents": nets[sid]})
    nets[SKIP] = 0
    ranked = sorted(nets.values(), reverse=True)
    top = [k for k, v in nets.items() if v == ranked[0]]
    return {"label": label, "provenance": "illustrative", "fields": [fa, fb],
            "joints": dict(joints), "nets_cents": nets,
            "providers": providers, "winner": top[0] if len(top) == 1 else None,
            "tie": len(top) > 1, "margin_cents": ranked[0] - ranked[1]}


def explain_case(snapshot: Snapshot, case: str, max_ms: int = DEFAULT_MAX_MS,
                 budget_cents: int = DEFAULT_BUDGET_CENTS) -> dict:
    fields, value = parse_case_id(case)
    cid = case_id(fields, value)
    decision = decide(snapshot, fields, max_ms, budget_cents, "value", value)
    result = {"case": cid, "decision": decision, "witnesses": None}
    if decision["status"] != "UNRESOLVED":
        return result
    w = {"label": WITNESS_LABEL, "provenance": "illustrative", "curated": [], "extremes": [],
         "note": "Hypothetical cohorts consistent with the published field totals. "
                 "Not the private rows, not a probability."}
    if len(fields) != 2:
        w["note"] += " Witness construction is implemented for two-field cases only."
        result["witnesses"] = w
        return result
    curated = load_curated_witnesses()["cases"].get(cid)
    if curated and (curated["max_ms"], curated["budget_cents"]) == (max_ms, budget_cents):
        w["curated"] = [build_world(snapshot, fields, value, c["joints"], c["label"])
                        for c in curated["worlds"]]
    lows = {p["id"]: p["joint_low"] for p in decision["providers"]}
    highs = {p["id"]: p["joint_high"] for p in decision["providers"]}
    for c in decision["contenders"]:
        joints = {p: (highs[p] if p == c else lows[p]) for p in lows}
        w["extremes"].append(build_world(snapshot, fields, value, joints,
                                         f"Best case for {display_name(c)}"))
    result["witnesses"] = w
    return result
