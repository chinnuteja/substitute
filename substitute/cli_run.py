"""CLI for Day 3: run, replay and grade. Wired into __main__.py.

`run --adapter mock` uses the MOCK world (runs/mock_world/, fictional companies, SIMULATED recordings) and sends
nothing. Other adapters use the study roster and recorded data unless --mock-world is given. Only the anthropic
adapter can cost money, and only with --allow-paid, positive caps, prices with a source, and a key in the
environment.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .schema import canonical_json
from .scoring import ParameterError

ADAPTERS = ("mock", "manual", "ollama", "anthropic", "gemini")
_RUN_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


class RunEnvironmentProblem(RuntimeError):
    """A credential or local prerequisite is missing (exit 4)."""


def add_parsers(sub, uint) -> None:
    from .adapters.mock import FAULTS, POLICIES
    from .suites import SUITES
    from .vendors import VENDOR_IDS
    p = sub.add_parser("run", help="run a trial suite through a model adapter (mock sends nothing)",
                       description="Run SOLO / AGENT_WEB / VENDOR / CHOICE trials, persist every event, resume "
                                   "safely. Grades are written separately by `grade`.")
    p.add_argument("--adapter", required=True, choices=ADAPTERS)
    p.add_argument("--suite", default="smoke", choices=sorted(SUITES))
    p.add_argument("--plan", metavar="FILE", help="run a frozen plan (from `plan`) instead of a suite")
    p.add_argument("--rerun-of", metavar="RUN_ID", help="link this run to a parent run of the same plan or suite")
    p.add_argument("--run-id", help="run id (default <adapter>-<suite>); reuse it to resume")
    p.add_argument("--model", help="model id (ollama: local model name; anthropic: pinned model id; "
                                   "manual: the model the person will use)")
    p.add_argument("--policy", default="diligent", choices=sorted(POLICIES), help="mock policy")
    p.add_argument("--fault", choices=FAULTS, help="mock: simulate a model-side fault on every request")
    p.add_argument("--mock-world", action="store_true",
                   help="use the MOCK world even with a non-mock adapter (run marked mock)")
    p.add_argument("--dry-run", action="store_true", help="report trial and call ceilings and maximum charge")
    p.add_argument("--export-only", action="store_true", help="manual: write pending prompts and stop")
    p.add_argument("--import", dest="import_file", metavar="FILE", help="manual: import replies (JSONL) first")
    p.add_argument("--max-calls", type=uint, metavar="N",
                   help="model request cap (default: the suite ceiling for free adapters, 0 for paid)")
    p.add_argument("--max-usd", default="0", metavar="USD", help="model spend cap in dollars (default 0)")
    p.add_argument("--allow-paid", action="store_true", help="required for any request that can cost money")
    p.add_argument("--price-in", metavar="USD", help="anthropic: input price, USD per million tokens")
    p.add_argument("--price-out", metavar="USD", help="anthropic: output price, USD per million tokens")
    p.add_argument("--price-source", help="anthropic: where and when the prices were read")
    p.add_argument("--max-tokens", type=uint, default=2048, metavar="N", help="anthropic: max_tokens per reply")
    p.add_argument("--effort", choices=("low", "medium", "high", "xhigh", "max"), help="anthropic: effort")
    p.add_argument("--no-structured", action="store_true", help="anthropic: do not send output_config.format")
    p.add_argument("--schema-mode", default="schema", choices=("schema", "json", "none"), help="ollama format")
    p.add_argument("--ollama-url", default="http://127.0.0.1:11434/api/chat", help="loopback Ollama endpoint")
    p.add_argument("--rpm", type=uint, default=10, metavar="N",
                   help="gemini: at most N requests per minute (free-tier pacing)")
    p.add_argument("--retry-uncertain", action="store_true",
                   help="re-run trials marked uncertain (only after reconciling them with the provider's usage)")
    p.add_argument("--vendor-a", default="apollo", choices=VENDOR_IDS, help="vendor behind lookup_a")
    p.add_argument("--vendor-b", default="companyenrich", choices=VENDOR_IDS, help="vendor behind lookup_b")
    p.add_argument("--snapshot-provider", default=None,
                   help="web snapshot provider id (default brave; a plan run uses the plan's)")
    p.add_argument("--roster", help="split manifest (default runs/study/split.json)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("replay", help="print one company's trajectories (and grades, when graded)",
                       description="Show the recorded events of every trial for one company in a run.")
    p.add_argument("--run-id", required=True)
    p.add_argument("--company", help="company id, for example dev-001 (also shows sessions that include it)")
    p.add_argument("--trial", help="one trial or session id (t-...)")
    p.add_argument("--verify", action="store_true",
                   help="re-run every finished trial and session from its recorded replies and check that every "
                        "event regenerates exactly (sends nothing)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("grade", help="grade a run against the labels (MOCK labels for mock runs)",
                       description="Writes runs/<run>/grades.json. Prints counts only, never label values.")
    p.add_argument("--run-id", required=True)
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (measured runs)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")


# ------------------------------------------------------------------ helpers

def _run_dir(run_id: str) -> Path:
    from .sources import runs_root
    if not _RUN_ID.fullmatch(run_id) or run_id in ("study", "mock_world", "vendor_cache", "vendor_raw", "websnap",
                                                    "web_raw"):
        raise ParameterError("run id must be 1-64 of a-z, 0-9, - and _, and not a reserved folder name")
    return runs_root() / run_id


def _usd(text: str | None, flag: str) -> int | None:
    from .budget import parse_usd
    if text is None:
        return None
    try:
        return parse_usd(text)
    except ValueError as exc:
        raise ParameterError(f"{flag}: {exc}") from None


def _world(args, mock: bool | None = None):
    """(World, roster, roster_sha256). Mock when the adapter is mock or --mock-world is given (or `mock` says so)."""
    world, roster, manifest = world_and_split(args, mock)
    return world, roster, (manifest or {}).get("roster_sha256")


def world_and_split(args, mock: bool | None = None):
    """(World, roster or None, split manifest dict or None)."""
    from .runner import World
    from .tools import VendorBinding
    if mock is None:
        mock = getattr(args, "adapter", None) == "mock" or getattr(args, "mock_world", False)
    if mock:
        from .mockworld import SIM_WEB_PROVIDER, build_mock_world
        from .roster import load_roster
        w = build_mock_world()
        roster = load_roster(w.split_path)
        world = World("mock", {t: VendorBinding(t, a, w.vendor_store) for t, a in w.vendors.items()},
                      w.snapshot_store, SIM_WEB_PROVIDER)
        return world, roster, json.loads(w.split_path.read_text(encoding="utf-8"))
    from .roster import SPLIT_MANIFEST_PATH, load_roster
    from .vendors import get_adapter
    from .vendors.cache import VendorStore
    from .websnap import SnapshotStore
    va, vb = getattr(args, "vendor_a", "apollo"), getattr(args, "vendor_b", "companyenrich")
    if va == vb:
        raise ParameterError("--vendor-a and --vendor-b must differ")
    store = VendorStore()
    world = World("measured", {"lookup_a": VendorBinding("lookup_a", get_adapter(va), store),
                               "lookup_b": VendorBinding("lookup_b", get_adapter(vb), store)},
                  SnapshotStore(), getattr(args, "snapshot_provider", None) or "brave")
    path = Path(args.roster) if getattr(args, "roster", None) else SPLIT_MANIFEST_PATH
    roster = load_roster(path)
    manifest = json.loads(path.read_text(encoding="utf-8")) if roster else None
    return world, roster, manifest


def _adapter(args, run_dir: Path, dry: bool):
    if args.adapter == "mock":
        from .adapters.mock import MockAdapter
        return MockAdapter(args.policy, fault=args.fault)
    if args.adapter == "manual":
        from .adapters.manual import ManualAdapter
        return ManualAdapter(run_dir, model_id=args.model or "undeclared")
    if args.adapter == "ollama":
        from .adapters.ollama import OllamaAdapter
        if not args.model:
            raise ParameterError("--model is required for ollama (the local model name)")
        try:
            return OllamaAdapter(args.model, url=args.ollama_url, schema_mode=args.schema_mode)
        except ValueError as exc:
            raise ParameterError(str(exc)) from None
    if args.adapter == "gemini":
        from .adapters.gemini import KEY_ENV as GKEY, GeminiAdapter
        if not args.model:
            raise ParameterError("--model is required for gemini (a model id such as gemini-3.1-flash-lite)")
        p_in, p_out = _usd(args.price_in, "--price-in"), _usd(args.price_out, "--price-out")
        if (p_in or p_out) and not args.price_source:
            raise ParameterError("--price-in/--price-out need --price-source (the paid list price, for the "
                                 "list-price equivalent)")
        key = "dry-run" if dry else os.environ.get(GKEY, "")
        if not key:
            raise RunEnvironmentProblem(f"{GKEY} is not set in the environment or .env (never pass keys on the "
                                        "command line)")
        try:
            return GeminiAdapter(args.model, api_key=key, list_price_in_micro_per_mtok=p_in or None,
                                 list_price_out_micro_per_mtok=p_out or None, price_source=args.price_source,
                                 max_tokens=args.max_tokens, schema_mode=args.schema_mode, rpm=args.rpm,
                                 transport=_no_send if dry else None)
        except ValueError as exc:
            raise ParameterError(str(exc)) from None
    from .adapters.anthropic import KEY_ENV, AnthropicAdapter
    if not args.model:
        raise ParameterError("--model is required for anthropic (a pinned model id)")
    p_in, p_out = _usd(args.price_in, "--price-in"), _usd(args.price_out, "--price-out")
    if not p_in or not p_out or not args.price_source:
        if dry:
            return None
        raise ParameterError("hosted runs are blocked until prices are given: --price-in, --price-out (USD per "
                             "million tokens, from the provider's pricing page) and --price-source")
    if dry:
        key = "dry-run"
        transport = _no_send
    else:
        key = os.environ.get(KEY_ENV, "")
        transport = None
        if not key:
            raise RunEnvironmentProblem(f"{KEY_ENV} is not set in the environment (never pass keys on the "
                                        "command line)")
    return AnthropicAdapter(args.model, api_key=key, price_in_micro_per_mtok=p_in, price_out_micro_per_mtok=p_out,
                            price_source=args.price_source, max_tokens=args.max_tokens, effort=args.effort,
                            structured=not args.no_structured, transport=transport)


def _no_send(*_a, **_k):
    raise AssertionError("a dry run never sends requests")


def _paid_guard(args, adapter, max_calls: int, max_micro: int) -> None:
    if not adapter.billed:
        return
    if not args.allow_paid:
        raise ParameterError("this adapter sends paid requests: pass --allow-paid with a positive --max-calls and "
                             "--max-usd approved by Teja (or use --dry-run)")
    if max_calls == 0 or max_micro == 0:
        raise ParameterError("caps are zero: pass a positive --max-calls and --max-usd approved by Teja")


# ------------------------------------------------------------------ commands

def cmd_run(args) -> int:
    from .adapters.manual import ManualImportError, import_replies
    from .ledger import LedgerError
    from .runner import PreflightError, RunConfig, Runner, plan_trials
    from .render import render_run_plan, render_run_report
    from .suites import call_ceiling, get_suite, select_companies
    from .vendors.cache import SimulationGuardError
    if args.adapter != "manual" and (args.export_only or args.import_file):
        raise ParameterError("--export-only and --import apply to --adapter manual only")
    if args.adapter == "mock" and args.model:
        raise ParameterError("the mock adapter has no --model; it records mock-<policy>")
    if args.plan:
        return _cmd_run_plan(args)
    suite = get_suite(args.suite)
    if suite.needs_plan:
        raise ParameterError(f"suite {suite.name} must follow a frozen plan: run `plan --suite {suite.name} ...` "
                             "first, then `run --plan FILE`")
    run_id = args.run_id or f"{args.adapter}-{args.suite}"
    run_dir = _run_dir(run_id)
    world, roster, roster_sha = _world(args)
    adapter = _adapter(args, run_dir, args.dry_run)
    max_micro = _usd(args.max_usd, "--max-usd")
    if roster is None:
        if not args.dry_run:
            raise ParameterError("no split manifest: run `truth split` on validated labels first, or pass "
                                 "--mock-world to run on the MOCK world")
        companies = None
    else:
        try:
            companies = select_companies(suite, roster)
        except ValueError as exc:
            raise ParameterError(str(exc)) from None
    n_comp = len(companies) if companies is not None else (3 * suite.per_stratum if suite.per_stratum else None)
    ceiling = call_ceiling(suite, n_comp) if n_comp is not None else None
    billed = adapter.billed if adapter is not None else True
    max_calls = args.max_calls if args.max_calls is not None else (0 if billed else (ceiling or 0))

    if args.dry_run:
        plan = {"run_id": run_id, "mode": world.mode, "suite": suite.name, "adapter": args.adapter,
                "model": args.model or (adapter.model_id if adapter else None),
                "companies": n_comp, "trials": n_comp * len(suite.arms) * suite.repetitions if n_comp else None,
                "model_call_ceiling": ceiling, "max_calls": max_calls, "max_micro_usd": max_micro,
                "billed": billed, "roster": "present" if roster else "missing (no split manifest yet)",
                "max_tokens_per_reply": args.max_tokens if args.adapter == "anthropic" else None,
                "max_charge_micro_usd": 0 if not billed else None, "blocked": [], "sends": "nothing"}
        if args.adapter == "anthropic":
            if adapter is None:
                plan["blocked"].append("prices unknown: pass --price-in, --price-out and --price-source")
            elif companies is not None:
                plan["max_charge_micro_usd"] = _max_charge(adapter, world, suite, companies, run_id)
            if not args.allow_paid:
                plan["blocked"].append("--allow-paid not given")
            if max_calls == 0 or not max_micro:
                plan["blocked"].append("caps are zero (default): approval needed for --max-calls and --max-usd")
            if not os.environ.get("ANTHROPIC_API_KEY"):
                plan["blocked"].append("ANTHROPIC_API_KEY not set (checked for presence only)")
        sys_out(canonical_json(plan) if args.json else render_run_plan(plan))
        return 0

    _paid_guard(args, adapter, max_calls, max_micro)
    imported = None
    if args.import_file:
        try:
            imported = import_replies(run_dir, Path(args.import_file))
        except ManualImportError as exc:
            raise ParameterError(str(exc)) from None
        adapter = _adapter(args, run_dir, False)          # reload with the merged replies
    parent = _parent_run(args.rerun_of, None, suite.name)
    cfg = RunConfig(run_id, run_dir, suite, companies, adapter, world, max_model_calls=max_calls,
                    max_micro_usd=max_micro, retry_uncertain=args.retry_uncertain, roster_sha256=roster_sha,
                    parent_run_id=parent)
    try:
        report = Runner(cfg).run()
    except (PreflightError, SimulationGuardError) as exc:
        raise RunDataProblem(str(exc)) from None
    except LedgerError as exc:
        raise ParameterError(str(exc)) from None
    report["imported"] = imported
    if args.adapter == "manual":
        report["pending_file"] = _rel(adapter.write_pending())
        report["pending"] = len(adapter.pending)
    sys_out(canonical_json(report) if args.json else render_run_report(report))
    return 0


class RunDataProblem(RuntimeError):
    """Recordings are missing, or simulated data was offered to a run not marked mock (exit 3)."""


def _max_charge(adapter, world, suite, companies, run_id, cfg=None) -> int:
    """Upper bound on hosted spend: every trial uses every response, and every tool observation is as large as
    the biggest one the protocol allows. A session's conversation grows across its companies."""
    from .prompts import build_prompt
    from .protocol import LIMITS, MAX_RESPONSE_CHARS
    from .runner import RunConfig, SessionSpec, plan_trials, vendor_options
    from .tools import search_latency, search_price
    from .websnap import load_query_set
    page_obs = load_query_set()["max_page_chars"] * 6 + 2_000     # a page, every character escaped to 6 bytes
    other_obs = 4_000                                              # vendor record or search result list
    cfg = cfg or RunConfig(run_id, Path("."), suite, companies, adapter, world)
    options, total = vendor_options(world), 0
    plan = cfg.plan or {}
    designated = (plan.get("designation") or {}).get("tool")
    aliases = (plan.get("assignments") or {}).get("aliases")
    for s in plan_trials(cfg):
        first = s.companies[0] if isinstance(s, SessionSpec) else s.company
        rec = world.snapshots.load(first.domain, world.snapshot_provider) \
            if any(t.startswith("web_") for t in LIMITS[s.arm].tools) and \
            world.snapshots.has(first.domain, world.snapshot_provider) else None
        order = () if isinstance(s, SessionSpec) else s.order
        prompt = build_prompt(s.arm, first.name, first.domain, options, search_price(rec) if rec else None, order,
                              s.condition, search_latency(rec) if rec else None, designated=designated,
                              aliases=aliases)
        obs_max = page_obs if "web_fetch" in LIMITS[s.arm].tools else other_obs
        n = len(s.companies) if isinstance(s, SessionSpec) else 1
        for turn in range(LIMITS[s.arm].max_responses * n):
            filler = "x" * (turn * (MAX_RESPONSE_CHARS + obs_max + 400))
            total += adapter.max_cost_micro_usd([{"role": "user", "content": prompt.text + filler}])
    return total


def _parent_run(parent_id: str | None, plan_fingerprint: str | None, suite_name: str) -> str | None:
    """Reruns are new run ids linked to the parent; the parent must be the same plan (or suite)."""
    if not parent_id:
        return None
    from .ledger import Ledger
    d = _run_dir(parent_id)
    if not (d / "ledger.sqlite").exists():
        raise ParameterError(f"--rerun-of: no run {parent_id}")
    L = Ledger(d / "ledger.sqlite")
    try:
        m = L.manifest()
    finally:
        L.close()
    if plan_fingerprint is not None and (m.get("plan") or {}).get("fingerprint") != plan_fingerprint:
        raise ParameterError("--rerun-of: the parent run followed a different plan")
    if plan_fingerprint is None and (m.get("suite") or {}).get("name") != suite_name:
        raise ParameterError("--rerun-of: the parent run used a different suite")
    return parent_id


def _cmd_run_plan(args) -> int:
    from .ledger import LedgerError
    from .listings import load_listings
    from .plan import PlanError, load_plan
    from .render import render_run_plan, render_run_report
    from .runner import PreflightError, RunConfig, Runner
    from .suites import get_suite
    from .vendors.cache import SimulationGuardError
    try:
        plan = load_plan(Path(args.plan))
    except PlanError as exc:
        raise RunDataProblem(str(exc)) from None
    mock = plan["mode"] == "mock"
    if args.adapter == "mock" and not mock:
        raise ParameterError("the mock adapter runs mock plans only (make one with `plan --mock-world`)")
    if args.mock_world and not mock:
        raise ParameterError("--mock-world needs a mock plan")
    if args.adapter == "mock" and args.model:
        raise ParameterError("the mock adapter has no --model; it stands in for every model in the plan")
    suite = get_suite(plan["suite"])
    ids = [m["model_id"] for m in plan["models"]]
    if args.adapter == "mock":
        slots = tuple(ids)
    else:
        if not args.model or args.model not in ids:
            raise ParameterError(f"--model must be one of the plan's models: {', '.join(ids)}")
        slots = (args.model,)
    run_id = args.run_id or f"{args.adapter}-{plan['suite']}"
    run_dir = _run_dir(run_id)
    if not mock:
        # The plan froze one web snapshot; the run reads that provider's snapshot, never the CLI default.
        planned = plan["inputs"]["web_snapshot"]["provider"]
        given = getattr(args, "snapshot_provider", None)
        if given not in (None, planned):
            raise ParameterError(f"--snapshot-provider {given} differs from the plan's {planned}; omit it")
        args.snapshot_provider = planned
    world, roster, split_manifest = world_and_split(args, mock)
    if roster is None:
        raise ParameterError("no split manifest: run `truth split` on validated labels first")
    companies = [c for c in roster if c.split == suite.split]
    adapter = _adapter(args, run_dir, args.dry_run)
    max_micro = _usd(args.max_usd, "--max-usd")
    cfg = RunConfig(run_id, run_dir, suite, companies, adapter, world, seed=plan["seed"], plan=plan, slots=slots,
                    split_manifest=split_manifest, roster_sha256=split_manifest.get("roster_sha256"),
                    listings=load_listings(), retry_uncertain=args.retry_uncertain,
                    parent_run_id=_parent_run(args.rerun_of, plan["fingerprint"], suite.name))
    ceil = {"primary": 0, "exploratory": 0}
    for m in slots:
        for k, v in plan["counts"]["per_model"][m]["model_call_ceiling"].items():
            ceil[k] += v
    ceiling = ceil["primary"] + ceil["exploratory"]
    billed = adapter.billed if adapter is not None else True
    max_calls = args.max_calls if args.max_calls is not None else (0 if billed else ceiling)
    if args.dry_run:
        out = {"run_id": run_id, "mode": world.mode, "suite": suite.name, "adapter": args.adapter,
               "model": args.model or (adapter.model_id if adapter else None), "plan": plan["fingerprint"],
               "slots": list(slots), "companies": plan["counts"]["companies"],
               "trials": sum(1 for c in plan["cells"] if c["model"] in slots and c["kind"] == "trial"),
               "sessions": sum(1 for c in plan["cells"] if c["model"] in slots and c["kind"] == "session"),
               "model_call_ceiling": ceiling, "model_call_ceiling_split": ceil, "max_calls": max_calls,
               "max_micro_usd": max_micro, "billed": billed, "roster": "present",
               "max_tokens_per_reply": args.max_tokens if args.adapter == "anthropic" else None,
               "max_charge_micro_usd": 0 if not billed else None, "blocked": [], "sends": "nothing"}
        if args.adapter == "anthropic":
            if adapter is None:
                out["blocked"].append("prices unknown: pass --price-in, --price-out and --price-source")
            else:
                out["max_charge_micro_usd"] = _max_charge(adapter, world, suite, companies, run_id, cfg)
            if not args.allow_paid:
                out["blocked"].append("--allow-paid not given")
            if max_calls == 0 or not max_micro:
                out["blocked"].append("caps are zero (default): approval needed for --max-calls and --max-usd")
            if not os.environ.get("ANTHROPIC_API_KEY"):
                out["blocked"].append("ANTHROPIC_API_KEY not set (checked for presence only)")
        sys_out(canonical_json(out) if args.json else render_run_plan(out))
        return 0
    _paid_guard(args, adapter, max_calls, max_micro)
    cfg.max_model_calls, cfg.max_micro_usd = max_calls, max_micro
    try:
        report = Runner(cfg).run()
    except (PreflightError, SimulationGuardError, PlanError) as exc:
        raise RunDataProblem(str(exc)) from None
    except LedgerError as exc:
        raise ParameterError(str(exc)) from None
    report["imported"] = None
    if args.adapter == "manual":
        report["pending_file"] = _rel(adapter.write_pending())
        report["pending"] = len(adapter.pending)
    sys_out(canonical_json(report) if args.json else render_run_report(report))
    return 0


def _rel(path: Path) -> str:
    from .sources import REPO_ROOT
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.name


def sys_out(text: str) -> None:
    import sys
    sys.stdout.write(text)


def cmd_replay(args) -> int:
    from .ledger import Ledger
    from .render import render_replay, render_verify
    run_dir = _run_dir(args.run_id)
    if not (run_dir / "ledger.sqlite").exists():
        raise ParameterError(f"no run {args.run_id}")
    if args.verify:
        return _replay_verify(args, run_dir, render_verify)
    if not args.company and not args.trial:
        raise ParameterError("pass --company, --trial or --verify")
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest = L.manifest()
        trials = []
        for t in L.trials():
            if args.trial:
                if t["trial_id"] == args.trial:
                    trials.append(t)
            elif t["company_id"] == args.company:
                trials.append(t)
            elif t["arm"] in ("REMOVED_WEB", "REMOVED") and t["attempt"]:
                start = L.events(t["trial_id"], t["attempt"])[0]["payload"]
                if args.company in start.get("companies", []):
                    trials.append(t)
        if not trials:
            what = f"trial {args.trial}" if args.trial else f"company {args.company}"
            raise ParameterError(f"{what} has no trials in run {args.run_id}")
        grades = {}
        gp = run_dir / "grades.json"
        if gp.exists():
            grades = json.loads(gp.read_text(encoding="utf-8"))["grades"]
        out = {"run_id": args.run_id, "mode": manifest.get("mode"), "watermark": manifest.get("watermark"),
               "adapter": manifest.get("adapter"), "company_id": args.company or args.trial, "trials": []}
        for t in trials:
            session_grades = {k.split("#")[1]: v for k, v in grades.items() if k.startswith(t["trial_id"] + "#")}
            out["trials"].append({**{k: t[k] for k in ("trial_id", "arm", "condition", "repetition", "status",
                                                        "attempt", "failure_kind", "pick", "answer", "summary",
                                                        "model")},
                                  "events": L.events(t["trial_id"], t["attempt"]),
                                  "earlier_attempts": max(0, t["attempt"] - 1),
                                  "grade": grades.get(t["trial_id"]),
                                  "item_grades": session_grades or None})
    finally:
        L.close()
    sys_out(canonical_json(out) if args.json else render_replay(out))
    return 0


def _replay_verify(args, run_dir: Path, render_verify) -> int:
    from .ledger import Ledger
    from .reverify import verify_run
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest = L.manifest()
    finally:
        L.close()
    mock = manifest.get("mode") == "mock"
    shim = argparse_namespace(vendor_a=manifest["vendors"]["lookup_a"]["vendor_id"],
                              vendor_b=manifest["vendors"]["lookup_b"]["vendor_id"],
                              snapshot_provider=manifest["web_snapshot"]["provider"], roster=None, mock_world=mock)
    world, roster, _ = world_and_split(shim, mock)
    only = {args.trial} if args.trial else None
    result = verify_run(run_dir, world, roster, only=only)
    sys_out(canonical_json(result) if args.json else render_verify(result))
    return 0 if result["status"] == "PASS" else 3


def argparse_namespace(**kw):
    import argparse
    return argparse.Namespace(**kw)


def cmd_grade(args) -> int:
    from datetime import date
    from .gradebook import GradeError, grade_run
    from .grading import load_alias_table
    from .ledger import Ledger
    from .render import render_grades
    from .roster import load_roster
    from .truth import LABELS_PATH, load_labels
    from .websnap import SnapshotStore
    run_dir = _run_dir(args.run_id)
    if not (run_dir / "ledger.sqlite").exists():
        raise ParameterError(f"no run {args.run_id}")
    L = Ledger(run_dir / "ledger.sqlite")
    manifest = L.manifest()
    L.close()
    if manifest.get("mode") == "mock":
        from .mockworld import MOCK_REFERENCE_DATE, open_mock_world
        w = open_mock_world()
        labels = load_labels(w.labels_path, MOCK_REFERENCE_DATE)
        roster, snapshots, aliases = load_roster(w.split_path), w.snapshot_store, load_alias_table(w.aliases_path)
    else:
        if not args.reference_date:
            raise ParameterError("pass --reference-date YYYY-MM-DD for measured runs (decision 3)")
        try:
            ref = date.fromisoformat(args.reference_date)
        except ValueError:
            raise ParameterError("--reference-date must be YYYY-MM-DD") from None
        labels = load_labels(LABELS_PATH, ref)
        roster, snapshots, aliases = load_roster(), SnapshotStore(), load_alias_table()
    if roster is None:
        raise ParameterError("no split manifest")
    try:
        g = grade_run(run_dir, labels, aliases, roster, snapshots=snapshots,
                      provider=manifest.get("web_snapshot", {}).get("provider"))
    except GradeError as exc:
        raise ParameterError(str(exc)) from None
    summary = {k: g[k] for k in ("run_id", "mode", "watermark", "provenance", "labels_sha256", "alias_table_sha256",
                                 "counts")}
    by_arm = {}
    for v in g["grades"].values():
        a = by_arm.setdefault(f"{v['arm']}/{v['condition']}", {"trials": 0, "verified": 0, "invalid": 0,
                                                                "not_graded": 0, "confident_wrong_fields": 0})
        a["trials"] += 1
        a["verified"] += 1 if v.get("verified") else 0
        a["invalid"] += 1 if v["status"] == "INVALID" else 0
        a["not_graded"] += 1 if v["status"] == "NOT_GRADED" else 0
        a["confident_wrong_fields"] += len(v.get("confident_wrong", []))
    summary["by_arm"] = by_arm
    summary["grades_file"] = _rel(run_dir / "grades.json")
    sys_out(canonical_json(summary) if args.json else render_grades(summary))
    return 0
