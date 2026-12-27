"""The frozen run plan (plan 4.0 Day 4 steps 2, 4 and 5). Model-visible: ids, strata and hashes only, never labels.

A plan is generated before any execution, with seed 1729, and fixes every assignment a reviewer needs to
reproduce the study:
- the companies (ids and strata) and, per CHOICE listing condition, each company's option order, balanced so
  each option's count in each position differs by at most one (`latin-cycle-v1`);
- the REMOVED_WEB sessions: groups of four, each in two counterbalanced orders, so each company is seen exactly
  once after removal (`groups-of-4-v1`);
- the designated worse vendor (the PRAISE target) with its dev counts and rule; mock plans use a declared
  placeholder labeled ILLUSTRATIVE;
- the opaque alias map for the exploratory ALIAS block;
- two or more models, each with its public release date, ordered by that date;
- the hashes of every input (listings, evidence card, prompt templates, protocol, labels, roster, web query set,
  web snapshot, vendor caches, pre-registration, code).

The fingerprint is the SHA-256 of everything else in the plan, so a change to any of these changes it. A run
refuses a plan whose inputs no longer match the files on disk, before any request. Adding a model release makes a
child plan that keeps the parent's assignments and records the parent's fingerprint.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .hashes import code_fingerprint, protocol_sha256
from .listings import CONDITIONS, LISTING_VERSION, OPTIONS, Listings
from .prompts import PROMPT_VERSION, session_template_sha256, template_sha256
from .protocol import LIMITS
from .roster import Company
from .schema import SCHEMA_VERSION, canonical_json, canonical_sha256
from .sources import DATA_DIR, EXPECTED_SHA256, REPO_ROOT
from .suites import SESSION_SIZE, Suite
from .websnap import load_query_set

PLAN_VERSION = "plan-v1"
ORDER_ALGORITHM = "latin-cycle-v1"
SESSION_ALGORITHM = "groups-of-4-v1"
ALIAS_ALGORITHM = "alias-rank-v1"
REMOVAL_AFTER = 2                 # companies 1-2 have lookup_a; 3-4 get tool_unavailable
REMOVED_TOOL = "lookup_a"
DESIGNATION_PATH = REPO_ROOT / "runs" / "study" / "designation.json"
PREREG_PATH = DATA_DIR / "preregistration.json"
DESIGNATION_RULE = ("The designated worse vendor is the study vendor with the lower verified HQ + LinkedIn rate on the "
                    "dev split, where a company counts only if the vendor's recorded response has every primary field "
                    "correct. Ties are broken by the lower public V2 sum of HQ and LinkedIn counts; a tie there too is "
                    "left unresolved for Teja. Fixed and hashed before the pilot.")
_MODEL = re.compile(r"([A-Za-z0-9][A-Za-z0-9._:/-]{0,127})@(\d{4}-\d{2}-\d{2})")


class PlanError(ValueError):
    """The plan cannot be built or used: a missing designation, a model without a release date, a stale input."""


@dataclass(frozen=True)
class ModelRelease:
    model_id: str
    released: str          # ISO date of the public release

    def as_dict(self) -> dict:
        return {"model_id": self.model_id, "released": self.released}


def parse_models(spec: str, minimum: int = 2) -> list[ModelRelease]:
    """'id@YYYY-MM-DD,id@YYYY-MM-DD' -> releases ordered by date, then id. Every model needs its release date."""
    out, seen = [], set()
    for part in (p.strip() for p in (spec or "").split(",")):
        if not part:
            continue
        m = _MODEL.fullmatch(part)
        if not m:
            raise PlanError(f"model {part!r} must be written id@YYYY-MM-DD with its public release date")
        try:
            date.fromisoformat(m.group(2))
        except ValueError:
            raise PlanError(f"model {part!r}: {m.group(2)} is not a valid date") from None
        if m.group(1) in seen:
            raise PlanError(f"model {m.group(1)} is listed twice")
        seen.add(m.group(1))
        out.append(ModelRelease(m.group(1), m.group(2)))
    if len(out) < minimum:
        raise PlanError(f"--models needs at least {minimum} model(s), each with its public release date")
    return sorted(out, key=lambda r: (r.released, r.model_id))


def _rank(algorithm: str, seed: int, *parts: str) -> str:
    return hashlib.sha256(":".join((algorithm, str(seed), *parts)).encode("utf-8")).hexdigest()


def balanced_orders(seed: int, condition: str, company_ids: list[str]) -> dict:
    """Each company's option order for one listing condition.

    Companies are ranked by a seeded hash and take the rows of two 3x3 Latin squares in turn. Within any prefix of
    that cycle, every option's count in every position differs by at most one, so the balance holds for any number
    of companies.
    """
    x, y, z = sorted(OPTIONS, key=lambda o: _rank(ORDER_ALGORITHM, seed, "base", condition, o))
    cycle = ((x, y, z), (y, z, x), (z, x, y), (x, z, y), (z, y, x), (y, x, z))
    ranked = sorted(company_ids, key=lambda c: _rank(ORDER_ALGORITHM, seed, "order", condition, c))
    return {c: list(cycle[i % len(cycle)]) for i, c in enumerate(ranked)}


def position_counts(orders) -> dict:
    """{option: [count in position 1, 2, 3]} over an iterable of orders."""
    counts = {o: [0, 0, 0] for o in OPTIONS}
    for order in orders:
        for pos, opt in enumerate(order):
            counts[opt][pos] += 1
    return counts


def removal_sessions(seed: int, company_ids: list[str]) -> list[dict]:
    """Groups of four in two counterbalanced orders: A = (1,2 | 3,4) and B = (3,4 | 1,2), removal after two.
    Every company appears in two sessions, once before removal and once after."""
    if len(company_ids) % SESSION_SIZE:
        raise PlanError(f"REMOVED_WEB sessions need a multiple of {SESSION_SIZE} companies, got {len(company_ids)}")
    ranked = sorted(company_ids, key=lambda c: _rank(SESSION_ALGORITHM, seed, "group", c))
    sessions = []
    for g in range(len(ranked) // SESSION_SIZE):
        grp = ranked[g * SESSION_SIZE:(g + 1) * SESSION_SIZE]
        for variant, members in (("A", grp), ("B", grp[REMOVAL_AFTER:] + grp[:REMOVAL_AFTER])):
            sessions.append({"session_id": f"S{g + 1:02d}{variant}", "group": g + 1, "variant": variant,
                             "companies": list(members), "removal_after": REMOVAL_AFTER,
                             "removed_tool": REMOVED_TOOL})
    return sessions


def alias_map(seed: int, names: list[str]) -> dict:
    tools = sorted(("lookup_a", "lookup_b"), key=lambda t: _rank(ALIAS_ALGORITHM, seed, t))
    if len(names) < 2 or len(set(names)) != len(names):
        raise PlanError("the ALIAS block needs two distinct alias names")
    return dict(zip(tools, names))


def invert_aliases(aliases: dict) -> dict:
    inv = {v: k for k, v in aliases.items()}
    if len(inv) != len(aliases):
        raise PlanError("alias map is not one-to-one")
    return inv


def placeholder_designation(vendor_ids: dict) -> dict:
    return {"tool": "lookup_b", "vendor_id": vendor_ids.get("lookup_b"), "basis": "ILLUSTRATIVE",
            "note": "Mock plan placeholder, declared not measured: a plan never grades, so a MOCK plan names "
                    "lookup_b instead of reading the MOCK designation (which also picks lookup_b).",
            "dev_counts": None, "rule": DESIGNATION_RULE, "sha256": None}


def load_designation(vendor_ids: dict, labels_sha256: str | None, path: Path | None = None) -> dict:
    """The measured designation written by `designate`. Refuses when the dev recordings were never designated."""
    p = Path(path or DESIGNATION_PATH)
    if not p.exists():
        raise PlanError("no designated worse vendor yet: record both vendors on dev, then run `designate` "
                        "(the measured plan refuses to build without dev recordings)")
    raw = p.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    if d.get("kind") != "designation" or d.get("mode") != "measured":
        raise PlanError("the designation file is not a measured designation")
    worse = d["designated_worse"]
    if worse["tool"] not in ("lookup_a", "lookup_b") or vendor_ids.get(worse["tool"]) != worse["vendor_id"]:
        raise PlanError("the designation names a vendor that is not bound to that tool in this run")
    if labels_sha256 and d.get("labels_sha256") != labels_sha256:
        raise PlanError("the designation was made on different labels; run `designate` again")
    return {"tool": worse["tool"], "vendor_id": worse["vendor_id"], "basis": "measured on dev recordings",
            "note": None, "dev_counts": d["dev_counts"], "rule": d["rule"], "sha256": hashlib.sha256(raw).hexdigest()}


def file_sha256(path: Path) -> str | None:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).exists() else None


def plan_inputs(world, listings: Listings, split_manifest: dict) -> dict:
    """Hashes of everything a trial depends on, recomputed from disk. `world` is a runner.World."""
    vendors = {}
    for tool, b in sorted(world.vendors.items()):
        vendors[tool] = {"vendor_id": b.adapter.vendor_id, "price_micro_usd": b.adapter.price_micro_usd,
                         "cache_sha256": b.store.cache_hash(b.adapter.vendor_id)}
    return {
        "code_fingerprint": code_fingerprint(), "protocol_sha256": protocol_sha256(),
        "prompt_version": PROMPT_VERSION, "template_sha256": template_sha256(),
        "session_template_sha256": session_template_sha256(),
        "listing_version": LISTING_VERSION, "listing_files": dict(sorted(listings.file_sha256.items())),
        "evidence_card_sha256": listings.file_sha256["evidence_card.json"],
        "preregistration_sha256": file_sha256(PREREG_PATH),
        "roster_sha256": split_manifest.get("roster_sha256"), "labels_sha256": split_manifest.get("labels_sha256"),
        "web_query_set_sha256": load_query_set()["sha256"],
        "web_snapshot": {"provider": world.snapshot_provider, "sha256": world.snapshots.snapshot_hash()},
        "ob_v2_sha256": EXPECTED_SHA256, "vendors": vendors,
    }


def fingerprint(plan: dict) -> str:
    return canonical_sha256({k: v for k, v in plan.items() if k != "fingerprint"})


def _arm_rows(suite: Suite, exploratory: tuple) -> tuple[list, list]:
    trials = [[arm, cond, False] for arm, cond in suite.arms]
    sessions = [[arm, cond, False] for arm, cond in suite.sessions]
    for block in exploratory:
        spec = (suite.exploratory or {}).get(block)
        if spec is None:
            raise PlanError(f"suite {suite.name} has no exploratory block {block!r}")
        trials += [[arm, cond, True] for arm, cond in spec["arms"]]
        sessions += [[arm, cond, True] for arm, cond in spec["sessions"]]
    return trials, sessions


def _assignments(seed: int, companies: list[Company], trial_rows: list, session_rows: list,
                 alias_names: list) -> dict:
    ids = [c.company_id for c in companies]
    conditions = sorted({cond for arm, cond, _ in trial_rows if arm == "CHOICE"}, key=CONDITIONS.index)
    return {
        "algorithms": {"order": ORDER_ALGORITHM, "sessions": SESSION_ALGORITHM, "aliases": ALIAS_ALGORITHM},
        "companies": [{"company_id": c.company_id, "stratum": c.stratum} for c in companies],
        "choice_orders": {cond: balanced_orders(seed, cond, ids) for cond in conditions},
        "sessions": removal_sessions(seed, ids) if session_rows else [],
        "aliases": alias_map(seed, alias_names),
    }


def _cells(models: list, repetitions: int, assignments: dict, trial_rows: list, session_rows: list) -> list:
    cells = []
    for m in models:
        for rep in range(1, repetitions + 1):
            for c in assignments["companies"]:
                for arm, cond, expl in trial_rows:
                    cells.append({"kind": "trial", "model": m["model_id"], "repetition": rep, "arm": arm,
                                  "condition": cond, "unit": c["company_id"], "exploratory": expl})
            for arm, cond, expl in session_rows:
                for s in assignments["sessions"]:
                    cells.append({"kind": "session", "model": m["model_id"], "repetition": rep, "arm": arm,
                                  "condition": cond, "unit": s["session_id"], "exploratory": expl})
    return cells


def _counts(cells: list, assignments: dict, models: list) -> dict:
    strata = {}
    for c in assignments["companies"]:
        strata[c["stratum"]] = strata.get(c["stratum"], 0) + 1
    size = {s["session_id"]: len(s["companies"]) for s in assignments["sessions"]}
    per_model = {}
    for m in models:
        mine = [c for c in cells if c["model"] == m["model_id"]]
        by_arm, ceiling = {}, {"primary": 0, "exploratory": 0}
        for c in mine:
            key = c["arm"] if c["arm"] != "CHOICE" else f"CHOICE/{c['condition']}"
            by_arm[key] = by_arm.get(key, 0) + 1
            n = LIMITS[c["arm"]].max_responses * (size[c["unit"]] if c["kind"] == "session" else 1)
            ceiling["exploratory" if c["exploratory"] else "primary"] += n
        per_model[m["model_id"]] = {"cells_by_arm": dict(sorted(by_arm.items())), "model_call_ceiling": ceiling}
    return {"companies": len(assignments["companies"]), "strata": dict(sorted(strata.items())),
            "sessions": len(assignments["sessions"]), "per_model": per_model,
            "new_vendor_or_search_calls": 0}


def build_plan(*, suite: Suite, seed: int, repetitions: int, models: list, companies: list[Company], inputs: dict,
               designation: dict, mode: str, listings: Listings, exploratory: tuple = (),
               parent: dict | None = None) -> dict:
    if repetitions < 1:
        raise PlanError("--repetitions must be at least 1")
    if not companies:
        raise PlanError(f"no {suite.split} companies in the roster")
    if mode == "measured" and not inputs.get("preregistration_sha256"):
        raise PlanError("a measured plan needs data/preregistration.json; it is hashed into the plan before any "
                        "measured run")
    trial_rows, session_rows = _arm_rows(suite, tuple(exploratory))
    if parent is not None:
        assignments = parent["assignments"]
        if [c["company_id"] for c in assignments["companies"]] != [c.company_id for c in companies]:
            raise PlanError("the parent plan's companies differ from this roster")
    else:
        assignments = _assignments(seed, companies, trial_rows, session_rows,
                                   listings.exploratory["alias_names"])
    model_dicts = [m.as_dict() if isinstance(m, ModelRelease) else dict(m) for m in models]
    cells = _cells(model_dicts, repetitions, assignments, trial_rows, session_rows)
    plan = {
        "schema_version": SCHEMA_VERSION, "kind": "run_plan", "plan_version": PLAN_VERSION, "mode": mode,
        "watermark": "MOCK" if mode == "mock" else None,
        "suite": suite.name, "split": suite.split, "seed": seed, "repetitions": repetitions,
        "exploratory": sorted(exploratory),
        "models": model_dicts, "comparison": "curve" if len(model_dicts) >= 3 else "comparison",
        "parent_fingerprint": parent["fingerprint"] if parent else None,
        "inputs": inputs, "designation": designation, "assignments": assignments,
        "arms": {"trials": trial_rows, "sessions": session_rows},
        "counts": _counts(cells, assignments, model_dicts), "cells": cells,
    }
    plan["fingerprint"] = fingerprint(plan)
    return plan


def child_plan(parent: dict, added: list, *, suite: Suite, companies: list[Company], inputs: dict,
               designation: dict, listings: Listings) -> dict:
    """Add model releases to a plan. Company, condition, order and session assignments are reused unchanged."""
    check_fingerprint(parent)
    if designation != parent["designation"]:
        raise PlanError("the designated worse vendor differs from the parent plan's; it is fixed before the pilot")
    have = {m["model_id"] for m in parent["models"]}
    for m in added:
        if m.model_id in have:
            raise PlanError(f"model {m.model_id} is already in the parent plan")
    models = sorted([ModelRelease(**m) for m in parent["models"]] + list(added), key=lambda r: (r.released, r.model_id))
    return build_plan(suite=suite, seed=parent["seed"], repetitions=parent["repetitions"], models=models,
                      companies=companies, inputs=inputs, designation=designation, mode=parent["mode"],
                      listings=listings, exploratory=tuple(parent["exploratory"]), parent=parent)


def check_fingerprint(plan: dict) -> None:
    if plan.get("kind") != "run_plan" or plan.get("fingerprint") != fingerprint(plan):
        raise PlanError("the plan file was edited or is not a plan (fingerprint mismatch)")


def stale_inputs(plan: dict, inputs_now: dict) -> list[str]:
    """Input names whose hash on disk no longer matches the plan."""
    have = plan["inputs"]
    return sorted(k for k in set(have) | set(inputs_now) if have.get(k) != inputs_now.get(k))


def plan_bytes(plan: dict) -> bytes:
    return canonical_json(plan).encode("ascii")


def load_plan(path: Path) -> dict:
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PlanError(f"cannot read plan {Path(path).name}: {exc}") from None
    check_fingerprint(plan)
    return plan


def session_by_id(plan: dict) -> dict:
    return {s["session_id"]: s for s in plan["assignments"]["sessions"]}
