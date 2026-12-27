"""The v1 decision scorer: eligibility, conservative joint bounds and the strict rule.

For correct-field counts c[1..k] over the same N companies, the number of
companies with every requested field correct lies in

    lower = max(0, sum(c) - (k - 1) * N)      upper = min(c)

These are overlap bounds from field totals alone, not confidence intervals.
A provider is selected only when its lower bound strictly exceeds every
competing upper bound. Anything else is UNRESOLVED with the missing comparison.
"""
from __future__ import annotations

from itertools import combinations
from typing import Iterable, Sequence

from .schema import FIELD_LABELS, SCHEMA_VERSION, SUPPORTED_FIELDS, Setup, Snapshot
from .sources import SNAPSHOT_ID, display_name

OBJECTIVES = ("accuracy", "value")
SKIP = "SKIP"
DEFAULT_MAX_MS = 200
DEFAULT_BUDGET_CENTS = 1700
BOUNDS_NOTE = "Conservative overlap bounds from field totals alone, not confidence intervals."


class ParameterError(ValueError):
    """A user-supplied parameter is invalid. The message is shown as-is."""


# ---------------------------------------------------------------- parameters

def parse_fields(spec: str | Sequence[str]) -> tuple[str, ...]:
    """Validate a field list and return it in canonical (supported) order."""
    if isinstance(spec, str):
        if not spec.strip():
            raise ParameterError("--fields is empty; give one or more of: " + ", ".join(SUPPORTED_FIELDS))
        parts = [p.strip() for p in spec.split(",")]
    else:
        parts = [str(p).strip() for p in spec]
    if not parts:
        raise ParameterError("at least one field is required: " + ", ".join(SUPPORTED_FIELDS))
    if any(p == "" for p in parts):
        raise ParameterError("--fields contains an empty entry; use a list such as hq,linkedin")
    for p in parts:
        if p == "founded":
            raise ParameterError("founded is excluded from decisions: it was checked for 871 companies, "
                                 "not the 873-company cohort, so it cannot share joint bounds")
        if p not in SUPPORTED_FIELDS:
            raise ParameterError(f"unknown field {p!r}; supported: {', '.join(SUPPORTED_FIELDS)}")
    dupes = sorted({p for p in parts if parts.count(p) > 1})
    if dupes:
        raise ParameterError(f"duplicate field(s): {', '.join(dupes)}")
    return tuple(f for f in SUPPORTED_FIELDS if f in parts)


def check_int(name: str, value: object, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParameterError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ParameterError(f"{name} must be at least {minimum}, got {value}")
    return value


# ---------------------------------------------------------------- arithmetic

def joint_bounds(counts: Iterable[int], n: int) -> tuple[int, int]:
    counts = list(counts)
    if not counts:
        raise ParameterError("at least one field is required")
    for c in counts:
        if isinstance(c, bool) or not isinstance(c, int) or not 0 <= c <= n:
            raise ValueError(f"count {c!r} is outside 0..{n}")
    return max(0, sum(counts) - (len(counts) - 1) * n), min(counts)


def premium_threshold(premium_cents: int, value_cents: int) -> tuple[int, bool]:
    """Smallest extra complete-record count that strictly repays a premium.

    Returns (minimum, exact_division) where exact_division means one fewer
    record would be an exact tie, which the strict rule does not count.
    """
    q, r = divmod(premium_cents, value_cents)
    return q + 1, r == 0


def resolve(options: Sequence[tuple[str, int, int]]) -> dict:
    """Apply the strict rule to (id, low, high) intervals given in canonical order."""
    maximal = [o for o in options if not any(p[1] > o[2] for p in options if p[0] != o[0])]
    if len(maximal) == 1:
        w = maximal[0]
        rivals = [o[2] for o in options if o[0] != w[0]]
        return {"status": "WINNER", "winner": w[0], "contenders": [w[0]],
                "margin": (w[1] - max(rivals)) if rivals else None,
                "missing_comparisons": [], "unresolved_reason": None}
    missing = []
    for a, b in combinations(maximal, 2):
        overlap = min(a[2], b[2]) - max(a[1], b[1])          # >= 0 for two maximal intervals
        missing.append({"a": a[0], "b": b[0], "a_interval": [a[1], a[2]], "b_interval": [b[1], b[2]],
                        "overlap": overlap, "kind": "tie" if overlap == 0 else "overlap"})
    reason = "tie" if all(m["kind"] == "tie" for m in missing) else "overlap"
    return {"status": "UNRESOLVED", "winner": None, "contenders": [o[0] for o in maximal],
            "margin": None, "missing_comparisons": missing, "unresolved_reason": reason}


# ---------------------------------------------------------------- decisions

def eligibility(snapshot: Snapshot, max_ms: int, budget_cents: int) -> tuple[list[Setup], list[dict]]:
    """Inclusive caps and complete pricing. Returns (eligible, exclusion ledger), sorted by id."""
    eligible: list[Setup] = []
    excluded: list[dict] = []
    for s in sorted(snapshot.setups, key=lambda s: s.id):
        reasons = []
        if s.partial_price:
            reasons.append({"code": "incomplete_price",
                            "detail": "published list price is incomplete for this cohort"})
        if s.median_ms > max_ms:
            reasons.append({"code": "median_ms", "detail": f"median {s.median_ms} ms > cap {max_ms} ms"})
        if s.batch_cents > budget_cents:
            reasons.append({"code": "budget",
                            "detail": f"batch cost {s.batch_cents} cents > budget {budget_cents} cents"})
        if reasons:
            excluded.append({"id": s.id, "reasons": reasons})
        else:
            eligible.append(s)
    return eligible, excluded


def fields_phrase(fields: Sequence[str]) -> str:
    k = len(fields)
    if k == 1:
        return f"{FIELD_LABELS[fields[0]]} correct"
    return {2: "both fields", 3: "all three fields", 4: "all four fields"}[k] + " correct"


def _threshold(decision: dict) -> dict | None:
    """The single question that would settle a two-provider unresolved decision."""
    contenders = decision["contenders"]
    if decision["status"] != "UNRESOLVED" or len(contenders) != 2 or SKIP in contenders:
        return None
    p = {e["id"]: e for e in decision["providers"]}
    x, y = sorted((p[c] for c in contenders),
                  key=lambda e: (-e["batch_cents"], -e["joint_high"], e["id"]))
    phrase = fields_phrase(decision["params"]["fields"])
    base = {"premium_provider": x["id"], "other_provider": y["id"],
            "difference_low": x["joint_low"] - y["joint_high"],
            "difference_high": x["joint_high"] - y["joint_low"],
            "skip_ruled_out": True}
    if decision["params"]["objective"] == "value":
        v = decision["params"]["value_cents"]
        premium = x["batch_cents"] - y["batch_cents"]
        need, exact = premium_threshold(premium, v)
        q, r = divmod(premium, v)
        explanation = (f"{display_name(x['id'])} costs {premium} cents more. At {v} cents per complete "
                       f"record ({premium} / {v} = {q} remainder {r}) that premium is repaid only by "
                       f"at least {need} extra complete records.")
        if exact:
            explanation += f" Exactly {need - 1} more would be an exact tie, which is not a win."
        base.update(premium_cents=premium, min_more_records=need, exact_division_tie=exact,
                    question=f"Did {display_name(x['id'])} return at least {need} more companies "
                             f"with {phrase}?",
                    explanation=explanation)
    else:
        base.update(premium_cents=x["batch_cents"] - y["batch_cents"], min_more_records=1,
                    exact_division_tie=False,
                    question=f"Did {display_name(x['id'])} return more companies with {phrase} "
                             f"than {display_name(y['id'])}?",
                    explanation="Equal counts would be an exact tie, which is not a win.")
    base["explanation"] += " SKIP is already ruled out." if decision["params"]["objective"] == "value" else ""
    return base


def decide(snapshot: Snapshot, fields: str | Sequence[str], max_ms: int = DEFAULT_MAX_MS,
           budget_cents: int = DEFAULT_BUDGET_CENTS, objective: str = "accuracy",
           value_cents: int | None = None) -> dict:
    fields = parse_fields(fields)
    check_int("--ms", max_ms)
    check_int("--budget-cents", budget_cents)
    if objective not in OBJECTIVES:
        raise ParameterError(f"--objective must be one of {', '.join(OBJECTIVES)}, got {objective!r}")
    if objective == "value":
        if value_cents is None:
            raise ParameterError("--objective value requires --value-cents (value of one complete record)")
        check_int("--value-cents", value_cents, minimum=1)
    elif value_cents is not None:
        raise ParameterError("--value-cents is only used with --objective value")

    eligible, excluded = eligibility(snapshot, max_ms, budget_cents)
    providers = []
    for s in eligible:
        lo, hi = joint_bounds((s.counts[f] for f in fields), snapshot.n)
        entry = {"id": s.id, "joint_low": lo, "joint_high": hi,
                 "batch_cents": s.batch_cents, "median_ms": s.median_ms}
        if objective == "value":
            entry["net_low_cents"] = lo * value_cents - s.batch_cents
            entry["net_high_cents"] = hi * value_cents - s.batch_cents
        providers.append(entry)

    decision = {
        "schema_version": SCHEMA_VERSION,
        "snapshot": {"id": SNAPSHOT_ID, "sha256": snapshot.sha256, "n": snapshot.n},
        "params": {"fields": list(fields), "max_ms": max_ms, "budget_cents": budget_cents,
                   "objective": objective, "value_cents": value_cents},
        "eligible": [s.id for s in eligible],
        "excluded": excluded,
        "providers": providers,
        "unit": "companies" if objective == "accuracy" else "cents",
        "note": BOUNDS_NOTE,
        "options": [], "status": None, "winner": None, "basis": None, "margin": None,
        "contenders": [], "missing_comparisons": [], "unresolved_reason": None, "threshold": None,
    }
    if not eligible:
        decision["status"] = "NO_ELIGIBLE"
        return decision

    if objective == "accuracy":
        options = [(p["id"], p["joint_low"], p["joint_high"]) for p in providers]
    else:
        options = [(p["id"], p["net_low_cents"], p["net_high_cents"]) for p in providers] + [(SKIP, 0, 0)]
    decision["options"] = [{"id": i, "low": lo, "high": hi} for i, lo, hi in options]

    if objective == "accuracy" and len(options) == 1:
        decision.update(status="WINNER", winner=options[0][0], basis="sole_eligible",
                        contenders=[options[0][0]])
        return decision

    r = resolve(options)
    decision.update(status=r["status"], winner=r["winner"], margin=r["margin"],
                    contenders=r["contenders"], missing_comparisons=r["missing_comparisons"],
                    unresolved_reason=r["unresolved_reason"],
                    basis="strict_dominance" if r["status"] == "WINNER" else None)
    decision["threshold"] = _threshold(decision)
    return decision
