"""The trial runner: prompt -> model -> parse -> tool host -> ... -> final answer, persisted event by event.

Model-visible: it never imports the grader or reads labels. Grades are written afterwards by gradebook.py.
Plan 4.0 Day 3 steps 1, 5 and 6, Day 4 steps 3, 5 and 7; trace contract in section 04.

Two kinds of unit run here:
- a trial: one company, one arm, one listing condition, a fresh conversation;
- a session (REMOVED_WEB, REMOVED): several companies in one fresh conversation. lookup_a works for the first
  companies and then answers {"error":"tool_unavailable"}; the removal is recorded as a `tool_removed` event.
  Each company's outcome is an item; a measured failure on one company does not end the session.
A run follows either a named suite (Day 3) or a frozen plan (Day 4), whose inputs must still match the disk.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from pathlib import Path

from .adapters.base import POSSIBLY_BILLED, AwaitingManual, ModelAdapter, QuotaExhausted, TrialView
from .hashes import code_fingerprint, protocol_sha256
from .ledger import TERMINAL, Ledger, trial_id
from .listings import LISTING_VERSION, NEEDS_DESIGNATION, Listings, VendorOption, load_listings
from .plan import PlanError, balanced_orders, plan_bytes, plan_inputs, session_by_id, stale_inputs
from .prompts import (PROMPT_VERSION, TOOL_RESULT_PREFIX, Prompt, build_prompt, build_session_first, session_next,
                      template_sha256)
from .protocol import LIMITS, VENDOR_TOOLS, Answer, ProtocolError, parse_action
from .roster import Company
from .schema import SCHEMA_VERSION, canonical_json, canonical_sha256
from .suites import Suite, call_ceiling
from .tools import InfraError, Rejected, ToolHost, VendorBinding, search_latency, search_price
from .vendors.base import cache_key
from .vendors.cache import SimulationGuardError
from .websnap import SnapshotStore

MODES = ("mock", "measured")
__all__ = ["MODES", "PreflightError", "RunConfig", "Runner", "TrialSpec", "SessionSpec", "World", "build_manifest",
           "code_fingerprint", "plan_trials", "preflight", "protocol_sha256", "vendor_options"]


class PreflightError(RuntimeError):
    """The run cannot start: missing recordings, or simulated data in a run not marked mock."""


@dataclass(frozen=True)
class World:
    """Where the recordings come from. mock = SIMULATED vendors and snapshots (watermarked MOCK)."""
    mode: str
    vendors: dict                       # tool -> VendorBinding
    snapshots: SnapshotStore
    snapshot_provider: str


@dataclass
class RunConfig:
    run_id: str
    run_dir: Path
    suite: Suite
    companies: list                     # suite runs: the selected companies; plan runs: the plan split's roster
    adapter: ModelAdapter
    world: World
    seed: int = 1729
    max_model_calls: int = 0
    max_micro_usd: int = 0
    retry_uncertain: bool = False
    roster_sha256: str | None = None
    extra_manifest: dict = field(default_factory=dict)
    plan: dict | None = None            # a frozen plan (plan.py); None for Day 3 suite runs
    slots: tuple = ()                   # plan model ids this run executes
    split_manifest: dict | None = None  # for the plan staleness check
    parent_run_id: str | None = None    # reruns are new run ids linked to the parent
    listings: Listings | None = None


class _StopRun(Exception):
    pass


def _median_latency(binding: VendorBinding) -> int | None:
    d = binding.store.root / binding.adapter.vendor_id
    lat = []
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        try:
            lat.append(int(binding.store.load(binding.adapter.vendor_id, p.stem)["latency_ms"] or 0))
        except (ValueError, KeyError):
            continue
    if not lat:
        return None
    return int(statistics.median_low(lat))


def vendor_options(world: World) -> dict:
    out = {}
    for tool, b in world.vendors.items():
        a = b.adapter
        latency = getattr(a, "latency_ms", None) if a.simulated else _median_latency(b)
        out[tool] = VendorOption(tool, getattr(a, "display", a.vendor_id), a.price_micro_usd, latency,
                                 evidence_id=getattr(a, "stands_in_for", None) if a.simulated else a.vendor_id,
                                 illustrative=a.simulated)
    return out


@dataclass(frozen=True)
class TrialSpec:
    trial_id: str
    ord: int
    company: Company
    arm: str
    condition: str
    repetition: int
    order: tuple
    model: str = ""
    exploratory: bool = False


@dataclass(frozen=True)
class SessionSpec:
    trial_id: str
    ord: int
    session: dict
    companies: tuple
    arm: str
    condition: str
    repetition: int
    model: str = ""
    exploratory: bool = False

    @property
    def unit(self) -> str:
        return self.session["session_id"]


def plan_trials(cfg: RunConfig) -> list:
    if cfg.plan is not None:
        return _plan_specs(cfg)
    specs, n = [], 0
    ids = [c.company_id for c in cfg.companies]
    orders = {cond: balanced_orders(cfg.seed, cond, ids) for arm, cond in cfg.suite.arms if arm == "CHOICE"}
    model = cfg.adapter.model_id
    for rep in range(1, cfg.suite.repetitions + 1):
        for c in cfg.companies:
            for arm, cond in cfg.suite.arms:
                tid = trial_id(cfg.run_id, c.company_id, model, arm, cond, rep)
                order = tuple(orders[cond][c.company_id]) if arm == "CHOICE" else ()
                specs.append(TrialSpec(tid, n, c, arm, cond, rep, order, model))
                n += 1
    return specs


def _plan_specs(cfg: RunConfig) -> list:
    plan = cfg.plan
    by_id = {c.company_id: c for c in cfg.companies}
    sessions = session_by_id(plan)
    orders = plan["assignments"]["choice_orders"]
    missing = [c["company_id"] for c in plan["assignments"]["companies"] if c["company_id"] not in by_id]
    if missing:
        raise PlanError(f"{len(missing)} plan company id(s) are not in the roster (for example {missing[0]})")
    specs = []
    for cell in plan["cells"]:
        if cell["model"] not in cfg.slots:
            continue
        tid = trial_id(cfg.run_id, cell["unit"], cell["model"], cell["arm"], cell["condition"], cell["repetition"])
        if cell["kind"] == "trial":
            order = tuple(orders[cell["condition"]][cell["unit"]]) if cell["arm"] == "CHOICE" else ()
            specs.append(TrialSpec(tid, len(specs), by_id[cell["unit"]], cell["arm"], cell["condition"],
                                   cell["repetition"], order, cell["model"], cell["exploratory"]))
        else:
            s = sessions[cell["unit"]]
            specs.append(SessionSpec(tid, len(specs), s, tuple(by_id[c] for c in s["companies"]), cell["arm"],
                                     cell["condition"], cell["repetition"], cell["model"], cell["exploratory"]))
    return specs


def _spec_companies(s) -> tuple:
    return s.companies if isinstance(s, SessionSpec) else (s.company,)


def preflight(cfg: RunConfig, specs: list) -> dict:
    """Everything checked before the first model request. Raises PreflightError; sends nothing."""
    w = cfg.world
    if w.mode not in MODES:
        raise PreflightError(f"mode must be one of {MODES}")
    if w.mode != "mock":
        if cfg.adapter.simulated:
            raise PreflightError("a scripted mock model may only run in a run marked mock")
        for tool, b in w.vendors.items():
            if b.adapter.simulated:
                raise SimulationGuardError(f"{tool} is bound to SIMULATED vendor {b.adapter.vendor_id}; "
                                           "only runs marked mock may use it")
    if cfg.plan is not None and cfg.plan["mode"] != w.mode:
        raise PreflightError(f"the plan is a {cfg.plan['mode']} plan; this run is {w.mode}")
    missing = {"vendor": 0, "snapshot": 0}
    checked = set()
    for s in specs:
        tools = LIMITS[s.arm].tools
        for company in _spec_companies(s):
            if (company.company_id, s.arm) in checked:
                continue
            checked.add((company.company_id, s.arm))
            for tool in tools:
                if tool in VENDOR_TOOLS:
                    b = w.vendors.get(tool)
                    if b is None:
                        raise PreflightError(f"{tool} is not bound to a vendor")
                    key = cache_key(b.adapter, company.domain)
                    if not b.store.has(b.adapter.vendor_id, key):
                        missing["vendor"] += 1
                    elif w.mode != "mock" and b.store.load(b.adapter.vendor_id, key).get("provenance") != "recorded":
                        raise SimulationGuardError(f"{b.adapter.vendor_id} holds a non-recorded entry; only mock "
                                                   "runs may use it")
            if any(t.startswith("web_") for t in tools):
                if not w.snapshots.has(company.domain, w.snapshot_provider):
                    missing["snapshot"] += 1
                elif w.mode != "mock" and \
                        w.snapshots.load(company.domain, w.snapshot_provider).get("provenance") != "recorded":
                    raise SimulationGuardError("a web snapshot is not a recorded one; only mock runs may use it")
    if missing["vendor"] or missing["snapshot"]:
        raise PreflightError(f"recordings missing for this run: {missing['vendor']} vendor lookup(s) and "
                             f"{missing['snapshot']} web snapshot(s). Record them first (record / websnap record).")
    return missing


def build_manifest(cfg: RunConfig, specs: list) -> dict:
    w = cfg.world
    L = cfg.listings or load_listings()
    vendors = {}
    for tool, b in sorted(w.vendors.items()):
        a = b.adapter
        vendors[tool] = {"vendor_id": a.vendor_id, "price_micro_usd": a.price_micro_usd,
                         "price_basis": a.price_basis, "simulated": a.simulated,
                         "cache_sha256": b.store.cache_hash(a.vendor_id)}
    units = {}
    for s in specs:
        for c in _spec_companies(s):
            units[c.company_id] = c
    out = {
        "schema_version": SCHEMA_VERSION, "kind": "run_manifest", "run_id": cfg.run_id, "mode": w.mode,
        "watermark": "MOCK" if w.mode == "mock" else None,
        "suite": {"name": cfg.suite.name, "split": cfg.suite.split, "arms": [list(a) for a in cfg.suite.arms],
                  "sessions": [list(a) for a in cfg.suite.sessions], "repetitions": cfg.suite.repetitions},
        "seed": cfg.seed, "adapter": cfg.adapter.describe(),
        "protocol_sha256": protocol_sha256(), "prompt_version": PROMPT_VERSION,
        "template_sha256": template_sha256(),
        "listing_version": LISTING_VERSION, "listing_files": dict(sorted(L.file_sha256.items())),
        "code_fingerprint": code_fingerprint(),
        "vendors": vendors,
        "web_snapshot": {"provider": w.snapshot_provider, "sha256": w.snapshots.snapshot_hash()},
        "roster_sha256": cfg.roster_sha256,
        "companies": [{"company_id": c.company_id, "split": c.split, "stratum": c.stratum}
                      for c in sorted(units.values(), key=lambda c: c.company_id)],
        "trials": sum(1 for s in specs if isinstance(s, TrialSpec)),
        "sessions": sum(1 for s in specs if isinstance(s, SessionSpec)),
        "model_call_ceiling": _ceiling(cfg, specs),
        "parent_run_id": cfg.parent_run_id,
        "plan": None,
        **cfg.extra_manifest,
    }
    if cfg.plan is not None:
        out["plan"] = {"fingerprint": cfg.plan["fingerprint"], "suite": cfg.plan["suite"], "slots": list(cfg.slots),
                       "models": cfg.plan["models"], "designation": cfg.plan["designation"],
                       "aliases": cfg.plan["assignments"]["aliases"], "exploratory": cfg.plan["exploratory"]}
    return out


def _ceiling(cfg: RunConfig, specs: list) -> int:
    if cfg.plan is None:
        return call_ceiling(cfg.suite, len(cfg.companies))
    return sum(LIMITS[s.arm].max_responses * len(_spec_companies(s)) for s in specs)


@dataclass
class _Outcome:
    kind: str                     # completed | failed | infra_error | uncertain | awaiting_manual
    failure_kind: str | None = None
    answer: dict | None = None
    pick: str | None = None
    replies: list = field(default_factory=list)
    responses: int = 0            # assistant messages added to the conversation
    turns: int = 0                # model requests made
    unappended_reply: str | None = None


class Runner:
    def __init__(self, cfg: RunConfig):
        self.cfg = cfg
        self.cfg.listings = cfg.listings or load_listings()
        self.specs = plan_trials(cfg)
        self.ledger: Ledger | None = None
        self.options = vendor_options(cfg.world)
        plan = cfg.plan or {}
        self.designated = (plan.get("designation") or {}).get("tool")
        self.aliases = (plan.get("assignments") or {}).get("aliases")

    # ------------------------------------------------------------------ run
    def check_plan(self) -> None:
        """A plan whose inputs changed since it was made is refused before any request."""
        cfg = self.cfg
        if cfg.plan is None:
            return
        stale = stale_inputs(cfg.plan, plan_inputs(cfg.world, cfg.listings, cfg.split_manifest or {}))
        if stale:
            raise PlanError("the plan is stale: " + ", ".join(stale) + " changed since it was made. Make a new plan "
                            "(a frozen plan is never edited).")
        copy = cfg.run_dir / "plan.json"
        data = plan_bytes(cfg.plan)
        if copy.exists() and copy.read_bytes() != data:
            raise PlanError("this run id already holds a different plan; use a new --run-id")

    def run(self) -> dict:
        cfg = self.cfg
        self.check_plan()
        preflight(cfg, self.specs)
        manifest = build_manifest(cfg, self.specs)
        self.ledger = L = Ledger(cfg.run_dir / "ledger.sqlite")
        try:
            resumed = L.bind(cfg.run_id, canonical_sha256(manifest), manifest)
            if cfg.plan is not None and not (cfg.run_dir / "plan.json").exists():
                from .fsutil import write_atomic
                write_atomic(cfg.run_dir / "plan.json", plan_bytes(cfg.plan))
            for s in self.specs:
                unit = s.unit if isinstance(s, SessionSpec) else s.company.company_id
                L.ensure_trial(s.trial_id, cfg.run_id, unit, s.model, s.arm, s.condition, s.repetition, s.ord)
            report = {"run_id": cfg.run_id, "mode": cfg.world.mode, "resumed": resumed, "ran": 0, "skipped": 0,
                      "stopped_reason": None, "plan_fingerprint": cfg.plan["fingerprint"] if cfg.plan else None}
            for s in self.specs:
                t = L.trial(s.trial_id)
                if t["status"] in TERMINAL:
                    report["skipped"] += 1
                    continue
                if t["status"] == "running" and self._mark_uncertain_if_billed(t):
                    t = L.trial(s.trial_id)
                if t["status"] == "uncertain" and not cfg.retry_uncertain:
                    report["skipped"] += 1
                    continue
                try:
                    if isinstance(s, SessionSpec):
                        self.run_session(s)
                    else:
                        self.run_trial(s)
                    report["ran"] += 1
                except _StopRun as stop:
                    report["stopped_reason"] = str(stop)
                    break
            report["statuses"] = L.status_counts()
            report["model_requests"] = L.model_requests()
            report["model_spend"] = L.model_spend()
            return report
        finally:
            L.close()

    def _mark_uncertain_if_billed(self, t: dict) -> bool:
        """An interrupted attempt with a request and no reply may have been billed: never retry it silently."""
        evs = self.ledger.events(t["trial_id"], t["attempt"])
        open_request = bool(evs) and evs[-1]["kind"] == "model_request"
        if self.cfg.adapter.billed and open_request:
            self.ledger.event(t["trial_id"], t["attempt"], "marked_uncertain",
                              {"reason": "interrupted after a billed request was sent; reconcile before retrying"})
            self.ledger.set_status(t["trial_id"], "uncertain", failure_kind="interrupted")
            return True
        if t["attempt"]:
            self.ledger.event(t["trial_id"], t["attempt"], "interrupted", {"reason": "process stopped mid-trial"})
        return False

    # ------------------------------------------------------------------ shared pieces
    def _budget_check(self, s, attempt: int, messages: list[dict]) -> int | None:
        cfg, L = self.cfg, self.ledger
        if L.model_requests() >= cfg.max_model_calls:
            raise self._stop(s, attempt, f"model call cap reached ({cfg.max_model_calls})")
        bound = cfg.adapter.max_cost_micro_usd(messages)
        if cfg.adapter.billed:
            spend = L.model_spend()
            if bound is None or spend["upper_bound_micro_usd"] is None:
                raise self._stop(s, attempt, "spend cannot be bounded (unknown price or unreconciled request)")
            if spend["upper_bound_micro_usd"] + bound > cfg.max_micro_usd:
                raise self._stop(s, attempt, "spend cap would be exceeded by the next request")
        return bound

    def _stop(self, s, attempt: int, reason: str) -> _StopRun:
        self.ledger.event(s.trial_id, attempt, "budget_stopped", {"reason": reason})
        self.ledger.set_status(s.trial_id, "budget_stopped", failure_kind="budget")
        return _StopRun(reason)

    def _snapshot_for(self, arm: str, company: Company) -> dict | None:
        w = self.cfg.world
        if any(t.startswith("web_") for t in LIMITS[arm].tools):
            return w.snapshots.load(company.domain, w.snapshot_provider)
        return None

    def _prompt_event(self, prompt: Prompt, condition: str, extra: dict | None = None) -> dict:
        return {"text": prompt.text, "sha256": prompt.sha256, "template_sha256": prompt.template_sha256,
                "listing_version": prompt.listing_version, "listing_sha256": self.cfg.listings.condition_sha256(condition),
                "brief_sha256": prompt.brief_sha256, "block_sha256": prompt.block_sha256,
                "schema_sha256": canonical_sha256(prompt.schema), **(extra or {})}

    def _converse(self, s, attempt: int, ev, host: ToolHost, messages: list[dict], schema: dict, company: Company,
                  order: tuple, turn0: int, item: int) -> _Outcome:
        """The bounded action loop for one company: up to the arm's response allowance."""
        cfg = self.cfg
        out = _Outcome("failed", "no_answer")
        for k in range(LIMITS[s.arm].max_responses):
            turn = turn0 + k
            bound = self._budget_check(s, attempt, messages)
            view = TrialView(s.trial_id, s.arm, s.condition, company.name, company.domain, order, turn, item, k)
            ev("model_request", {"turn": turn, "messages": len(messages),
                                 "messages_sha256": canonical_sha256(messages), "max_cost_micro_usd": bound})
            out.turns += 1
            try:
                reply = cfg.adapter.respond(view, [dict(m) for m in messages], schema)
            except AwaitingManual:
                ev("awaiting_manual", {"turn": turn})
                out.kind, out.failure_kind = "awaiting_manual", None
                return out
            except QuotaExhausted as exc:
                raise self._stop(s, attempt, f"provider quota: {exc}") from None
            ev("model_reply", {"turn": turn, **reply.as_dict()})
            out.replies.append(reply)
            if reply.error:
                if reply.error == "refusal":
                    out.kind, out.failure_kind = "failed", "refusal"
                    return out
                if reply.error in POSSIBLY_BILLED and cfg.adapter.billed:
                    ev("marked_uncertain", {"reason": f"{reply.error}: the request may have been billed"})
                    out.kind, out.failure_kind = "uncertain", reply.error
                    return out
                ev("infra_error", {"reason": reply.error})
                out.kind, out.failure_kind = "infra_error", reply.error
                return out
            try:
                action = parse_action(reply.text)
            except ProtocolError as exc:
                ev("rejected", {"turn": turn, "kind": exc.kind, "reason": str(exc)})
                out.kind, out.failure_kind, out.unappended_reply = "failed", exc.kind, reply.text
                return out
            ev("action", {"turn": turn, "action": action.as_dict()})
            messages.append({"role": "assistant", "content": reply.text})
            out.responses += 1
            if isinstance(action, Answer):
                out.kind, out.failure_kind, out.answer = "completed", None, action.as_dict()
                return out
            if out.pick is None:                # the first tool the agent chose, even if the call is then rejected
                out.pick = "web" if action.tool.startswith("web_") else action.tool
            try:
                obs = host.execute(action)
            except Rejected as exc:
                ev("rejected", {"turn": turn, "kind": "invalid_tool_request", "reason": str(exc),
                                "call": action.as_dict()})
                out.kind, out.failure_kind = "failed", "invalid_tool_request"
                return out
            except InfraError as exc:
                ev("infra_error", {"reason": str(exc)})
                out.kind, out.failure_kind = "infra_error", "missing_recording"
                return out
            ev("tool_call", {"turn": turn, **host.calls[-1]})
            messages.append({"role": "user", "content": TOOL_RESULT_PREFIX + canonical_json(obs)})
        out.kind, out.failure_kind = "failed", "no_answer"
        return out

    # ------------------------------------------------------------------ one trial
    def run_trial(self, s: TrialSpec) -> str:
        cfg, L, w = self.cfg, self.ledger, self.cfg.world
        attempt = L.start_attempt(s.trial_id)
        ev = lambda kind, payload: L.event(s.trial_id, attempt, kind, payload)
        start = {"company_id": s.company.company_id, "split": s.company.split, "stratum": s.company.stratum,
                 "arm": s.arm, "condition": s.condition, "repetition": s.repetition, "option_order": list(s.order),
                 "mode": w.mode, "adapter": cfg.adapter.kind, "model_id": cfg.adapter.model_id, "model": s.model,
                 "exploratory": s.exploratory}
        if s.arm == "CHOICE" and s.condition in NEEDS_DESIGNATION:
            start["designated"] = self.designated
        if s.arm == "CHOICE" and s.condition == "ALIAS":
            start["aliases"] = self.aliases
        ev("trial_start", start)
        record = self._snapshot_for(s.arm, s.company)
        try:
            host = ToolHost(s.arm, s.company, vendors=w.vendors, snapshot_record=record, mode=w.mode)
        except InfraError as exc:
            ev("infra_error", {"reason": str(exc)})
            L.set_status(s.trial_id, "infra_error", failure_kind="tool_host")
            return "infra_error"
        prompt = build_prompt(s.arm, s.company.name, s.company.domain, self.options,
                              search_price(record) if record else None, s.order, s.condition,
                              search_latency(record) if record else None, designated=self.designated,
                              aliases=self.aliases, listings=cfg.listings)
        ev("prompt", self._prompt_event(prompt, s.condition))
        messages = [{"role": "user", "content": prompt.text}]
        o = self._converse(s, attempt, ev, host, messages, prompt.schema, s.company, s.order, 0, 0)
        summary = self._summary(host, o.responses, o.pick, o.replies)
        if o.kind == "awaiting_manual":
            L.set_status(s.trial_id, "awaiting_manual")
        elif o.kind in ("uncertain", "infra_error"):
            L.set_status(s.trial_id, o.kind, failure_kind=o.failure_kind, summary=summary)
        else:
            ev("trial_end", {"status": o.kind, "failure_kind": o.failure_kind, "summary": summary})
            L.set_status(s.trial_id, o.kind, failure_kind=o.failure_kind, pick=o.pick, answer=o.answer,
                         summary=summary)
        return o.kind

    # ------------------------------------------------------------------ one session
    def run_session(self, s: SessionSpec) -> str:
        cfg, L, w = self.cfg, self.ledger, self.cfg.world
        attempt = L.start_attempt(s.trial_id)
        ev = lambda kind, payload: L.event(s.trial_id, attempt, kind, payload)
        n, removal_after, removed_tool = len(s.companies), s.session["removal_after"], s.session["removed_tool"]
        ev("session_start", {"session_id": s.unit, "group": s.session["group"], "variant": s.session["variant"],
                             "companies": [c.company_id for c in s.companies],
                             "strata": [c.stratum for c in s.companies], "removal_after": removal_after,
                             "removed_tool": removed_tool, "arm": s.arm, "condition": s.condition,
                             "repetition": s.repetition, "mode": w.mode, "adapter": cfg.adapter.kind,
                             "model_id": cfg.adapter.model_id, "model": s.model, "exploratory": s.exploratory})
        messages: list[dict] = []
        items: list[dict] = []
        turn = 0
        end_kind, end_failure = "completed", None
        for pos, company in enumerate(s.companies, start=1):
            record = self._snapshot_for(s.arm, company)
            try:
                host = ToolHost(s.arm, company, vendors=w.vendors, snapshot_record=record, mode=w.mode)
            except InfraError as exc:
                ev("infra_error", {"reason": str(exc), "position": pos})
                end_kind, end_failure = "infra_error", "tool_host"
                break
            removed = pos > removal_after
            if removed:
                host.remove(removed_tool)
                ev("tool_removed", {"tool": removed_tool, "position": pos, "company_id": company.company_id,
                                    "error": {"error": "tool_unavailable"}})
            if pos == 1:
                prompt = build_session_first(s.arm, n, company.name, company.domain, self.options,
                                             search_price(record) if record else None,
                                             search_latency(record) if record else None)
                text, schema = prompt.text, prompt.schema
                ev("prompt", self._prompt_event(prompt, s.condition, {"position": pos,
                                                                      "company_id": company.company_id}))
            else:
                text = session_next(pos, n, company.name, company.domain)
                ev("prompt", {"text": text, "sha256": canonical_sha256(text), "position": pos,
                              "company_id": company.company_id, "listing_version": LISTING_VERSION})
            if messages and messages[-1]["role"] == "user":       # keep the conversation alternating
                messages[-1] = {"role": "user", "content": messages[-1]["content"] + "\n\n" + text}
            else:
                messages.append({"role": "user", "content": text})
            o = self._converse(s, attempt, ev, host, messages, schema, company, (), turn, pos)
            turn += o.turns
            if o.unappended_reply is not None:                    # an invalid reply stays in the conversation
                messages.append({"role": "assistant", "content": o.unappended_reply})
            item = {"position": pos, "company_id": company.company_id, "stratum": company.stratum,
                    "removed": removed, "status": o.kind, "failure_kind": o.failure_kind, "answer": o.answer,
                    "pick": o.pick, "summary": self._summary(host, o.responses, o.pick, o.replies)}
            if o.kind in ("completed", "failed") and o.failure_kind != "refusal":
                ev("item_end", item)
                items.append(item)
                continue
            if o.kind == "failed":                                # a refusal ends the session
                ev("item_end", item)
                items.append(item)
            end_kind, end_failure = o.kind, o.failure_kind
            break
        summary = {"items": len(items), "of": n, "model_requests": turn,
                   "removal_after": removal_after,
                   "post_removal_items": sum(1 for i in items if i["removed"])}
        answer = {"items": items}
        if end_kind == "awaiting_manual":
            L.set_status(s.trial_id, "awaiting_manual")
        elif end_kind in ("uncertain", "infra_error"):
            L.set_status(s.trial_id, end_kind, failure_kind=end_failure, answer=answer, summary=summary)
        else:
            ev("session_end", {"status": end_kind, "failure_kind": end_failure, "summary": summary})
            L.set_status(s.trial_id, end_kind, failure_kind=end_failure, answer=answer, summary=summary)
        return end_kind

    def _summary(self, host: ToolHost, responses: int, pick: str | None, replies: list) -> dict:
        calls = host.calls
        prices = [c["price_micro_usd"] for c in calls]
        costs = [r.cost_micro_usd for r in replies]
        tok = lambda attr: None if any(getattr(r, attr) is None for r in replies) else \
            sum(getattr(r, attr) for r in replies)
        return {
            "responses": responses,
            "tool_calls": len(calls), "tools_used": sorted({c["tool"] for c in calls}), "pick": pick,
            "tool_list_cost_micro_usd": None if any(p is None for p in prices) else sum(prices),
            "recorded_tool_latency_ms": sum(c["latency_ms"] for c in calls),
            "web": host.web_stats(),
            "removed_tools": sorted(host.removed),
            "model_requests": len(replies),
            "model_cost_micro_usd": None if any(c is None for c in costs) else sum(costs),
            "input_tokens": tok("input_tokens"), "output_tokens": tok("output_tokens"),
        }
