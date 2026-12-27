"""Shared MOCK world for Day 3 tests: built once per test process in a temporary directory.

Everything is fictional (.example domains) and SIMULATED; nothing touches the network or the real runs/ folder.
"""
from __future__ import annotations

import atexit
import shutil
import tempfile
from pathlib import Path

from substitute.mockworld import MOCK_REFERENCE_DATE, SIM_WEB_PROVIDER, build_mock_world
from substitute.roster import load_roster
from substitute.runner import RunConfig, Runner, World
from substitute.suites import call_ceiling, get_suite, select_companies
from substitute.tools import VendorBinding

_STATE: dict = {}


def world():
    if "world" not in _STATE:
        tmp = Path(tempfile.mkdtemp(prefix="substitute-mock-"))
        atexit.register(shutil.rmtree, tmp, True)
        _STATE["tmp"] = tmp
        _STATE["world"] = build_mock_world(tmp / "mock_world")
        _STATE["roster"] = load_roster(_STATE["world"].split_path)
    return _STATE["world"]


def roster():
    world()
    return _STATE["roster"]


def binding(mode: str = "mock") -> World:
    w = world()
    return World(mode, {t: VendorBinding(t, a, w.vendor_store) for t, a in w.vendors.items()}, w.snapshot_store,
                 SIM_WEB_PROVIDER)


def company(stratum: str = "KNOWN"):
    return next(c for c in sorted(roster(), key=lambda c: c.company_id) if c.split == "dev" and c.stratum == stratum)


def new_run_dir() -> Path:
    world()
    return Path(tempfile.mkdtemp(dir=_STATE["tmp"], prefix="run-"))


def config(adapter, *, run_dir: Path | None = None, suite: str = "smoke", mode: str = "mock", max_calls=None,
           max_micro_usd: int = 0, run_id: str = "test-run", retry_uncertain: bool = False) -> RunConfig:
    s = get_suite(suite)
    comps = select_companies(s, roster())
    return RunConfig(run_id, run_dir or new_run_dir(), s, comps, adapter, binding(mode),
                     max_model_calls=call_ceiling(s, len(comps)) if max_calls is None else max_calls,
                     max_micro_usd=max_micro_usd, retry_uncertain=retry_uncertain)


def run(adapter, **kw):
    cfg = config(adapter, **kw)
    return cfg, Runner(cfg).run()


REFERENCE_DATE = MOCK_REFERENCE_DATE


# ------------------------------------------------------------------ Day 4: plans and a shared rehearsal

MODELS = "mock-prev@2026-05-01,mock-curr@2026-11-17"


def split_manifest() -> dict:
    import json
    return json.loads(world().split_path.read_text(encoding="utf-8"))


def mock_plan(models: str = MODELS, suite: str = "pilot", exploratory: tuple = (), listings=None,
              inputs: dict | None = None, designation: dict | None = None) -> dict:
    from substitute.listings import load_listings
    from substitute.plan import build_plan, parse_models, placeholder_designation, plan_inputs
    L = listings or load_listings()
    b = binding()
    s = get_suite(suite)
    return build_plan(suite=s, seed=1729, repetitions=1, models=parse_models(models),
                      companies=select_companies(s, roster()),
                      inputs=inputs or plan_inputs(b, L, split_manifest()),
                      designation=designation or placeholder_designation(
                          {t: v.adapter.vendor_id for t, v in b.vendors.items()}),
                      mode="mock", listings=L, exploratory=exploratory)


def plan_config(adapter, plan: dict, *, slots=None, run_dir: Path | None = None, run_id: str = "plan-run",
                listings=None) -> RunConfig:
    from substitute.listings import load_listings
    s = get_suite(plan["suite"])
    return RunConfig(run_id, run_dir or new_run_dir(), s, [c for c in roster() if c.split == s.split], adapter,
                     binding(), seed=plan["seed"], max_model_calls=10**6, plan=plan,
                     slots=tuple(slots or [m["model_id"] for m in plan["models"]]), split_manifest=split_manifest(),
                     listings=listings or load_listings())


def rehearsal():
    """One rehearsal of the mock pilot plan on its first model (rehearsal policy), shared by the Day 4 tests."""
    if "rehearsal" not in _STATE:
        from substitute.adapters.mock import MockAdapter
        plan = mock_plan()
        cfg = plan_config(MockAdapter("rehearsal"), plan, slots=[plan["models"][0]["model_id"]],
                          run_id="rehearsal-test")
        report = Runner(cfg).run()
        _STATE["rehearsal"] = (plan, cfg, report)
    return _STATE["rehearsal"]


def grade(cfg):
    from substitute.gradebook import grade_run
    from substitute.grading import load_alias_table
    from substitute.truth import load_labels
    w = world()
    return grade_run(cfg.run_dir, load_labels(w.labels_path, REFERENCE_DATE), load_alias_table(w.aliases_path),
                     roster(), snapshots=w.snapshot_store, provider=SIM_WEB_PROVIDER)
