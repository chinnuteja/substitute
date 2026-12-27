"""Local replay of any trial or session from its immutable events (plan 4.0 Day 4 step 7). Model-visible.

The recorded model replies are fed back through the same prompt builder, parser, tool host and recordings in a
temporary ledger, and every regenerated event must equal the stored one. Nothing is sent anywhere: the replay
adapter can only return what was recorded.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .adapters.base import ModelAdapter, ModelReply, TrialView
from .ledger import TERMINAL, Ledger
from .listings import load_listings
from .runner import RunConfig, Runner, SessionSpec, TrialSpec, World
from .suites import get_suite

SESSION_ARMS = ("REMOVED_WEB", "REMOVED")


class ReplayAdapter(ModelAdapter):
    """Returns the recorded reply for each turn and the recorded pre-request bound. Never sends anything."""
    billed = False

    def __init__(self, kind: str, model_id: str, replies: dict, bounds: list):
        super().__init__(model_id)
        self.kind = kind
        self._replies, self._bounds = replies, list(bounds)

    def max_cost_micro_usd(self, messages: list[dict]) -> int | None:
        return self._bounds.pop(0) if self._bounds else None

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        if view.turn not in self._replies:
            raise LookupError(f"no recorded reply for turn {view.turn}")
        return self._replies[view.turn]


def _reply(payload: dict) -> ModelReply:
    return ModelReply(**{k: v for k, v in payload.items() if k != "turn"})


def verify_run(run_dir: Path, world: World, roster: list, *, only: set | None = None) -> dict:
    run_dir = Path(run_dir)
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest = L.manifest()
        trials = [t for t in L.trials() if t["status"] in TERMINAL and (only is None or t["trial_id"] in only)]
        stored = {t["trial_id"]: L.events(t["trial_id"], t["attempt"]) for t in trials}
    finally:
        L.close()
    plan = None
    if manifest.get("plan"):
        from .plan import load_plan
        plan = load_plan(run_dir / "plan.json")
    by_id = {c.company_id: c for c in roster}
    sessions = {s["session_id"]: s for s in (plan or {}).get("assignments", {}).get("sessions", [])}
    tmp = Path(tempfile.mkdtemp(prefix="substitute-verify-"))
    results = {"checked": 0, "identical": 0, "mismatched": [], "run_id": manifest.get("run_id"),
               "mode": manifest.get("mode"), "watermark": manifest.get("watermark")}
    try:
        for t in trials:
            evs = stored[t["trial_id"]]
            replies = {e["payload"]["turn"]: _reply(e["payload"]) for e in evs if e["kind"] == "model_reply"}
            bounds = [e["payload"]["max_cost_micro_usd"] for e in evs if e["kind"] == "model_request"]
            adapter = ReplayAdapter(manifest["adapter"]["kind"], manifest["adapter"]["model_id"], replies, bounds)
            cfg = RunConfig(manifest["run_id"], tmp, get_suite(manifest["suite"]["name"]), list(roster), adapter,
                            world, seed=manifest["seed"], max_model_calls=10**9, plan=plan, slots=(),
                            listings=load_listings())
            runner = Runner(cfg)
            ledger = Ledger(tmp / f"{t['trial_id']}.sqlite")
            runner.ledger = ledger
            try:
                ledger.ensure_trial(t["trial_id"], t["run_id"], t["company_id"], t["model"], t["arm"], t["condition"],
                                    t["repetition"], t["ord"])
                start = evs[0]["payload"] if evs else {}
                if t["arm"] in SESSION_ARMS:
                    s = sessions.get(t["company_id"]) or {
                        "session_id": t["company_id"], "group": start["group"], "variant": start["variant"],
                        "companies": start["companies"], "removal_after": start["removal_after"],
                        "removed_tool": start["removed_tool"]}
                    runner.run_session(SessionSpec(t["trial_id"], t["ord"], s,
                                                   tuple(by_id[c] for c in s["companies"]), t["arm"],
                                                   t["condition"], t["repetition"], t["model"],
                                                   start.get("exploratory", False)))
                else:
                    runner.run_trial(TrialSpec(t["trial_id"], t["ord"], by_id[t["company_id"]], t["arm"],
                                               t["condition"], t["repetition"], tuple(start.get("option_order", [])),
                                               t["model"], start.get("exploratory", False)))
                again = ledger.events(t["trial_id"], 1)
            finally:
                ledger.close()
            results["checked"] += 1
            if [(e["kind"], e["payload"]) for e in again] == [(e["kind"], e["payload"]) for e in evs]:
                results["identical"] += 1
            else:
                first = next((i for i, (a, b) in enumerate(zip(again, evs))
                              if (a["kind"], a["payload"]) != (b["kind"], b["payload"])), min(len(again), len(evs)))
                results["mismatched"].append({"trial_id": t["trial_id"], "first_difference_at_event": first + 1})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    results["status"] = "PASS" if not results["mismatched"] and results["checked"] else "FAIL"
    return results
