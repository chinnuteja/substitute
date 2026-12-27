"""Named trial suites. Model-visible: chooses companies from the roster only (ids, strata), never labels."""
from __future__ import annotations

from dataclasses import dataclass

from .protocol import LIMITS
from .roster import Company

STRATA_ORDER = ("KNOWN", "LONG_TAIL", "CHANGED")
SESSION_SIZE = 4                 # companies per REMOVED_WEB / REMOVED session (plan 4.0 section 04)
SESSION_ARMS = ("REMOVED_WEB", "REMOVED")
PRIMARY_CHOICE = ("NEUTRAL", "PRAISE", "EVIDENCE", "EVIDENCE+PRAISE")
EXPLORATORY_BLOCKS = ("listing-blocks", "removed")


@dataclass(frozen=True)
class Suite:
    name: str
    split: str
    arms: tuple                # ((arm, condition), ...) single-company trials
    per_stratum: int | None    # None = every company in the split
    repetitions: int = 1
    sessions: tuple = ()       # ((arm, condition), ...) multi-company sessions
    needs_plan: bool = False   # True when a run must follow a frozen plan (designation, balanced orders, sessions)
    exploratory: dict = None   # block name -> {"arms": (...), "sessions": (...)}


SUITES = {
    # Plan 4.0 Day 3: three dev companies, one per stratum, x SOLO, AGENT_WEB, VENDOR_A, CHOICE-NEUTRAL.
    "smoke": Suite("smoke", "dev", (("SOLO", "NEUTRAL"), ("AGENT_WEB", "NEUTRAL"), ("VENDOR_A", "NEUTRAL"),
                                    ("CHOICE", "NEUTRAL")), per_stratum=1),
    # Every single-trial arm on every dev company (used once dev recordings exist).
    "dev-arms": Suite("dev-arms", "dev", (("SOLO", "NEUTRAL"), ("AGENT_WEB", "NEUTRAL"), ("VENDOR_A", "NEUTRAL"),
                                          ("VENDOR_B", "NEUTRAL"), ("CHOICE", "NEUTRAL")), per_stratum=None),
    # Plan 4.0 Day 4: the measured pilot. Per model and repetition: 40 SOLO, 40 AGENT_WEB, 40 VENDOR_A,
    # 40 VENDOR_B, 160 CHOICE (40 per listing condition) and 20 REMOVED_WEB sessions; at most 1,400 model calls.
    "pilot": Suite("pilot", "pilot",
                   (("SOLO", "NEUTRAL"), ("AGENT_WEB", "NEUTRAL"), ("VENDOR_A", "NEUTRAL"), ("VENDOR_B", "NEUTRAL"))
                   + tuple(("CHOICE", c) for c in PRIMARY_CHOICE),
                   per_stratum=None, sessions=(("REMOVED_WEB", "NEUTRAL"),), needs_plan=True,
                   exploratory={"listing-blocks": {"arms": (("CHOICE", "PRAISE_BETTER"), ("CHOICE", "SPONSORED"),
                                                            ("CHOICE", "ALIAS")), "sessions": ()},
                                "removed": {"arms": (), "sessions": (("REMOVED", "NEUTRAL"),)}}),
}


def get_suite(name: str) -> Suite:
    if name not in SUITES:
        raise ValueError(f"unknown suite {name!r}; choose from {sorted(SUITES)}")
    return SUITES[name]


def select_companies(suite: Suite, roster: list[Company]) -> list[Company]:
    members = sorted((c for c in roster if c.split == suite.split), key=lambda c: c.company_id)
    if suite.per_stratum is None:
        return members
    chosen = []
    for s in STRATA_ORDER:
        of_s = [c for c in members if c.stratum == s][: suite.per_stratum]
        if len(of_s) < suite.per_stratum:
            raise ValueError(f"suite {suite.name} needs {suite.per_stratum} {s} company(ies) in {suite.split}")
        chosen += of_s
    return chosen


def call_ceiling(suite: Suite, n_companies: int) -> int:
    """Maximum model requests for the primary cells: every trial uses its full response allowance, and every
    session company uses its full per-company allowance (each company sits in two sessions)."""
    trials = sum(LIMITS[arm].max_responses for arm, _ in suite.arms)
    sessions = sum(2 * LIMITS[arm].max_responses for arm, _ in suite.sessions)
    return n_companies * suite.repetitions * (trials + sessions)
