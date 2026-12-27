"""CLI for Day 4: plan, audit, designate, baselines and listings. Wired into __main__.py. Nothing here sends a request.

- `plan` writes the frozen run matrix (seed 1729) before any execution. A mock plan (--mock-world) uses the MOCK
  world and a declared ILLUSTRATIVE designation; a measured plan needs the split manifest and `designate`.
- `audit` checks a run against its plan and the protocol (exit 3 when a check fails).
- `designate` fixes the designated worse vendor from the dev recordings (reads labels through the grader).
- `baselines` computes the non-model policies, the best available option and the snapshot ceiling (reads grades).
- `listings` checks the evidence card against the frozen snapshot, rebuilds it, or shows a condition's block.
"""
from __future__ import annotations

import json
from pathlib import Path

from .schema import canonical_json
from .scoring import ParameterError


def add_parsers(sub, uint) -> None:
    from .listings import CONDITIONS
    from .suites import EXPLORATORY_BLOCKS, SUITES
    from .vendors import VENDOR_IDS

    def world_flags(sp):
        sp.add_argument("--mock-world", action="store_true", help="use the MOCK world (fictional, SIMULATED)")
        sp.add_argument("--vendor-a", default="apollo", choices=VENDOR_IDS, help="vendor behind lookup_a")
        sp.add_argument("--vendor-b", default="companyenrich", choices=VENDOR_IDS, help="vendor behind lookup_b")
        sp.add_argument("--snapshot-provider", default="brave", help="web snapshot provider id")
        sp.add_argument("--roster", help="split manifest (default runs/study/split.json)")

    p = sub.add_parser("plan", help="generate the frozen run matrix before any execution (sends nothing)",
                       description="Fix companies, listing conditions, balanced option orders, REMOVED_WEB sessions, "
                                   "the designated worse vendor and the models (each with its public release date). "
                                   "Writes the plan and its fingerprint.")
    p.add_argument("--suite", default="pilot", choices=sorted(SUITES))
    p.add_argument("--seed", type=uint, default=1729)
    p.add_argument("--repetitions", type=uint, default=1)
    p.add_argument("--models", required=True,
                   help="comma-separated id@YYYY-MM-DD (public release date); two or more, or one or more with "
                        "--parent")
    p.add_argument("--exploratory", default="", help=f"comma-separated blocks to add: {', '.join(EXPLORATORY_BLOCKS)}")
    p.add_argument("--parent", metavar="FILE", help="add model releases to this plan, reusing its assignments")
    p.add_argument("--out", required=True, metavar="FILE", help="where to write the plan (never overwritten)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")
    world_flags(p)

    p = sub.add_parser("audit", help="check a run against its frozen plan and the protocol",
                       description="Coverage, completion, fresh context, option-order balance, listing integrity, "
                                   "identical briefs, removal, duplicate response ids and replay-only provenance. "
                                   "Exit 3 when a check fails.")
    p.add_argument("--run-id", required=True)
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("designate", help="fix the designated worse vendor from the dev recordings",
                       description="Grades each vendor's recorded dev responses and writes runs/study/designation.json "
                                   "(counts and vendor ids only). --mock-world shows the computation on the MOCK "
                                   "world and writes nothing.")
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (measured; decision 3)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")
    world_flags(p)

    p = sub.add_parser("baselines", help="non-model baselines, best available option and snapshot ceiling",
                       description="Reads a graded run. Writes runs/<run>/baselines.json; prints counts only.")
    p.add_argument("--run-id", required=True)
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (measured runs)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("export", help="write the offline interactive report (Buying Audit, Substitution Card) to a folder",
                       description="Reads graded runs (grades, baselines) of one frozen plan and writes index.html, app.js, "
                                   "style.css, data.js and data/report.json. No labels, raw vendor payloads, credentials "
                                   "or local paths are exported; mock and measured runs are never mixed.")
    p.add_argument("--run-id", required=True, action="append", help="a graded run; repeat for one run per release")
    p.add_argument("--out", required=True, metavar="DIR", help="output folder, e.g. dist (mock runs: use a separate folder)")
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (measured runs)")
    p.add_argument("--include-values", action="store_true",
                   help="LOCAL REVIEW ONLY: keep answer values, vendor fields, web snippets and model text in the "
                        "traces. A correct answer next to its grade reveals the label, and vendor fields need "
                        "redistribution permission, so the default (shareable) report withholds them")

    p = sub.add_parser("listings", help="check or rebuild the evidence card, or show a listing block",
                       description="check: the card equals a fresh build from the frozen snapshot and every number "
                                   "is a snapshot figure. build-card: rewrite data/listings/evidence_card.json. "
                                   "show: print a CHOICE block on the MOCK world.")
    p.add_argument("action", choices=("check", "build-card", "show"))
    p.add_argument("--condition", default="NEUTRAL", choices=CONDITIONS)
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("analyze", help="paired comparisons, pre-registered tests, buying and card metrics",
                       description="Reads grades.json and baselines.json; writes runs/<run>/summary.json. Counts, "
                                   "company ids and integer money/time only.")
    p.add_argument("--run-id", required=True, action="append",
                   help="a graded run; repeat to combine one run per model release of the same plan")
    p.add_argument("--out", metavar="FILE", help="where to write the combined summary (default: in the first run)")
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (measured runs)")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("reproduce", help="regenerate every offline result from scratch and check the known answers",
                       description="Offline. Checks the frozen snapshot hash, the Day 1 decisions, grid and witnesses, the "
                                   "evidence card and provider removal against their known answers; reruns the MOCK "
                                   "pilot end to end in a fresh temporary runs folder (plan, run, audit, grade, baselines, "
                                   "replay --verify, analyze) and writes its report to --out. With --verify-run, also "
                                   "replays a measured run from its ledger and recomputes its summary. Sends nothing.")
    p.add_argument("--offline", action="store_true", help="accepted for clarity; reproduce never uses the network")
    p.add_argument("--out", required=True, metavar="DIR", help="where the MOCK report goes, e.g. dist-mock")
    p.add_argument("--verify-run", action="append", default=[], metavar="RUN_ID",
                   help="a graded measured run to replay and re-analyze (repeatable)")
    p.add_argument("--reference-date", help="labels reference date YYYY-MM-DD (for --verify-run)")


def _out(text: str) -> None:
    import sys
    sys.stdout.write(text)


def _rel(path: Path) -> str:
    from .sources import REPO_ROOT
    try:
        return Path(path).resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return Path(path).name


# ------------------------------------------------------------------ plan

def cmd_plan(args) -> int:
    from .cli_run import RunDataProblem, world_and_split
    from .listings import load_listings
    from .plan import (PlanError, build_plan, child_plan, load_designation, load_plan, parse_models,
                       placeholder_designation, plan_bytes, plan_inputs)
    from .render import render_plan
    from .suites import get_suite, select_companies
    suite = get_suite(args.suite)
    blocks = tuple(b for b in (x.strip() for x in args.exploratory.split(",")) if b)
    try:
        models = parse_models(args.models, minimum=1 if args.parent else 2)
    except PlanError as exc:
        raise ParameterError(str(exc)) from None
    world, roster, split_manifest = world_and_split(args, args.mock_world)
    if roster is None:
        raise ParameterError("no split manifest: run `truth split` on validated labels first, or pass --mock-world")
    try:
        companies = select_companies(suite, roster)
    except ValueError as exc:
        raise ParameterError(str(exc)) from None
    listings = load_listings()
    vendor_ids = {t: b.adapter.vendor_id for t, b in world.vendors.items()}
    try:
        designation = placeholder_designation(vendor_ids) if args.mock_world else \
            load_designation(vendor_ids, split_manifest.get("labels_sha256"))
        inputs = plan_inputs(world, listings, split_manifest)
        if args.parent:
            parent = load_plan(Path(args.parent))
            if parent["suite"] != suite.name or parent["mode"] != world.mode:
                raise PlanError("the parent plan has a different suite or mode")
            if blocks and sorted(blocks) != parent["exploratory"]:
                raise PlanError("exploratory blocks are fixed by the parent plan")
            plan = child_plan(parent, models, suite=suite, companies=companies, inputs=inputs,
                              designation=designation, listings=listings)
        else:
            plan = build_plan(suite=suite, seed=args.seed, repetitions=args.repetitions, models=models,
                              companies=companies, inputs=inputs, designation=designation, mode=world.mode,
                              listings=listings, exploratory=blocks)
    except PlanError as exc:
        raise RunDataProblem(str(exc)) from None
    out = Path(args.out)
    data = plan_bytes(plan)
    if out.exists() and out.read_bytes() != data:
        raise ParameterError(f"{args.out} already holds a different plan; plans are never overwritten (choose a new "
                             "--out, or pass the old one as --parent to add models)")
    if not out.exists():
        from .fsutil import write_atomic
        write_atomic(out, data)
    _out(canonical_json({"fingerprint": plan["fingerprint"], "out": _rel(out), "counts": plan["counts"]})
         if args.json else render_plan(plan, _rel(out)))
    return 0


# ------------------------------------------------------------------ audit

def cmd_audit(args) -> int:
    from .audit import AuditError, audit_json, audit_run
    from .cli_run import _run_dir
    from .fsutil import write_atomic
    from .render import render_audit
    run_dir = _run_dir(args.run_id)
    try:
        report = audit_run(run_dir)
    except AuditError as exc:
        raise ParameterError(str(exc)) from None
    write_atomic(run_dir / "audit.json", audit_json(report))
    _out(canonical_json(report) if args.json else render_audit(report))
    return 0 if report["status"] == "PASS" else 3


# ------------------------------------------------------------------ designate

def _labels(mock_world, reference_date: str | None):
    from datetime import date
    from .grading import load_alias_table
    from .truth import LABELS_PATH, load_labels
    if mock_world is not None:
        from .mockworld import MOCK_REFERENCE_DATE
        return load_labels(mock_world.labels_path, MOCK_REFERENCE_DATE), load_alias_table(mock_world.aliases_path)
    ref = reference_date
    if not ref:
        from .sources import load_study_config
        ref = load_study_config().get("reference_date")
    if not ref:
        raise ParameterError("pass --reference-date YYYY-MM-DD (or set reference_date in data/study.json; "
                             "decision 3)")
    try:
        d = date.fromisoformat(ref)
    except ValueError:
        raise ParameterError("--reference-date must be YYYY-MM-DD") from None
    return load_labels(LABELS_PATH, d), load_alias_table()


def cmd_designate(args) -> int:
    from .cli_run import RunDataProblem, world_and_split
    from .designate import DesignationError, designate
    from .fsutil import write_atomic
    from .plan import DESIGNATION_PATH
    from .render import render_designation
    from .vendors.cache import SimulationGuardError
    world, roster, _ = world_and_split(args, args.mock_world)
    if roster is None:
        raise ParameterError("no split manifest: run `truth split` first")
    mw = None
    if args.mock_world:
        from .mockworld import open_mock_world
        mw = open_mock_world()
    labels, aliases = _labels(mw, args.reference_date)
    try:
        d = designate(roster, labels, aliases, world.vendors, mode=world.mode)
    except (DesignationError, SimulationGuardError) as exc:
        raise RunDataProblem(str(exc)) from None
    written = None
    if world.mode == "measured":
        if DESIGNATION_PATH.exists() and DESIGNATION_PATH.read_bytes() != canonical_json(d).encode("ascii"):
            raise ParameterError("a different designation already exists; it is fixed before the pilot. Remove it "
                                 "only with Teja's approval and log why in docs/decisions.md")
        write_atomic(DESIGNATION_PATH, canonical_json(d).encode("ascii"))
        written = _rel(DESIGNATION_PATH)
    _out(canonical_json(d) if args.json else render_designation(d, written))
    return 0


# ------------------------------------------------------------------ baselines

def cmd_baselines(args) -> int:
    from .baselines import BaselineError, compute_baselines
    from .cli_run import RunDataProblem, _run_dir, argparse_namespace, world_and_split
    from .ledger import Ledger
    from .render import render_baselines
    run_dir = _run_dir(args.run_id)
    if not (run_dir / "ledger.sqlite").exists():
        raise ParameterError(f"no run {args.run_id}")
    gp = run_dir / "grades.json"
    if not gp.exists():
        raise ParameterError("the run has no grades yet; run `grade` first")
    L = Ledger(run_dir / "ledger.sqlite")
    manifest = L.manifest()
    L.close()
    mock = manifest.get("mode") == "mock"
    shim = argparse_namespace(vendor_a=manifest["vendors"]["lookup_a"]["vendor_id"],
                              vendor_b=manifest["vendors"]["lookup_b"]["vendor_id"],
                              snapshot_provider=manifest["web_snapshot"]["provider"], roster=None, mock_world=mock)
    world, roster, _ = world_and_split(shim, mock)
    mw = None
    if mock:
        from .mockworld import open_mock_world
        mw = open_mock_world()
    labels, aliases = _labels(mw, args.reference_date)
    designated = ((manifest.get("plan") or {}).get("designation") or {}).get("tool")
    try:
        b = compute_baselines(run_dir, json.loads(gp.read_text(encoding="utf-8")), roster, labels, aliases,
                              world.vendors, mode=world.mode, designated=designated, snapshots=world.snapshots,
                              provider=world.snapshot_provider)
    except BaselineError as exc:
        raise RunDataProblem(str(exc)) from None
    _out(canonical_json({k: b[k] for k in b if k != "per_model"} | {"per_model": {
        k: {kk: vv for kk, vv in v.items() if kk != "best_available_by_company"} for k, v in b["per_model"].items()}})
         if args.json else render_baselines(b))
    return 0


# ------------------------------------------------------------------ listings

def cmd_listings(args) -> int:
    from .cli_run import RunDataProblem
    from .evidence import CARD_PATH, build_card, card_bytes, load_card, verify_card
    if args.action == "build-card":
        from .fsutil import write_atomic
        write_atomic(CARD_PATH, card_bytes(build_card()))
        _out(f"wrote {_rel(CARD_PATH)} (derived from the frozen V2 snapshot)\n")
        return 0
    if args.action == "check":
        problems = verify_card(load_card())
        if args.json:
            _out(canonical_json({"status": "PASS" if not problems else "FAIL", "problems": problems}))
        else:
            _out("EVIDENCE CARD: " + ("PASS (equals a fresh build; every number is a snapshot figure)\n"
                                      if not problems else "FAIL\n" + "".join(f"  - {p}\n" for p in problems)))
        if problems:
            raise RunDataProblem("the evidence card does not match the frozen snapshot")
        return 0
    from .cli_run import world_and_split, argparse_namespace
    from .listings import load_listings, tool_block
    from .plan import alias_map
    from .runner import vendor_options
    world, _, _ = world_and_split(argparse_namespace(mock_world=True), True)
    L = load_listings()
    block = tool_block("CHOICE", vendor_options(world), 5_000, ("lookup_a", "web", "lookup_b"), args.condition, 900,
                       designated="lookup_b", aliases=alias_map(1729, L.exploratory["alias_names"]), listings=L)
    _out(f"[MOCK world; designated worse vendor lookup_b (ILLUSTRATIVE); condition {args.condition}; "
         f"listing sha256 {L.condition_sha256(args.condition)[:16]}]\n{block}\n")
    return 0


# ------------------------------------------------------------------ analyze

def cmd_analyze(args) -> int:
    from .analysis import AnalysisError, analyze_run, combine
    from .cli_run import RunDataProblem, _run_dir
    from .fsutil import write_atomic
    from .render import render_summary
    dirs = []
    for rid in args.run_id:
        d = _run_dir(rid)
        if not (d / "ledger.sqlite").exists():
            raise ParameterError(f"no run {rid}")
        dirs.append(d)
    try:
        s = combine([analyze_run(d) for d in dirs])
    except AnalysisError as exc:
        raise RunDataProblem(str(exc)) from None
    s["vendor_joint"] = _vendor_joint(dirs[0], args.reference_date)
    path = Path(args.out) if args.out else dirs[0] / "summary.json"
    write_atomic(path, canonical_json(s).encode("ascii"))
    _out(canonical_json(s) if args.json else render_summary(s, _rel(path)))
    return 0


def _vendor_joint(run_dir: Path, reference_date: str | None) -> dict:
    """Grade each study vendor's recorded response per company (grader side, like `baselines`)."""
    from .analysis import vendor_joint
    from .cli_run import argparse_namespace, world_and_split
    from .designate import vendor_verified
    from .ledger import Ledger
    from .vendors.base import normalize_domain
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest, trials = L.manifest(), L.trials()
    finally:
        L.close()
    mock = manifest.get("mode") == "mock"
    shim = argparse_namespace(vendor_a=manifest["vendors"]["lookup_a"]["vendor_id"],
                              vendor_b=manifest["vendors"]["lookup_b"]["vendor_id"],
                              snapshot_provider=manifest["web_snapshot"]["provider"], roster=None, mock_world=mock)
    world, roster, _ = world_and_split(shim, mock)
    mw = None
    if mock:
        from .mockworld import open_mock_world
        mw = open_mock_world()
    labels, aliases = _labels(mw, reference_date)
    truth = {r.domain: r for r in labels.rows}
    units = {t["company_id"] for t in trials if t["arm"] not in ("REMOVED_WEB", "REMOVED")}
    rows, strata = {}, {}
    for c in roster:
        if c.company_id in units:
            row = truth[normalize_domain(c.domain)]
            rows[c.company_id] = {tool: vendor_verified(b, c, row, aliases, world.mode)
                                  for tool, b in sorted(world.vendors.items())}
            strata[c.company_id] = c.stratum
    return vendor_joint(rows, strata, mock)


def cmd_export(args) -> int:
    from .analysis import AnalysisError, analyze_run, combine
    from .cli_run import RunDataProblem, _run_dir, argparse_namespace, world_and_split
    from .export import ExportError, build_export, write_dist
    from .ledger import Ledger
    dirs = []
    for rid in args.run_id:
        d = _run_dir(rid)
        if not (d / "ledger.sqlite").exists():
            raise ParameterError(f"no run {rid}")
        dirs.append(d)
    try:
        summary = combine([analyze_run(d) for d in dirs])
        summary["vendor_joint"] = _vendor_joint(dirs[0], args.reference_date)
        L = Ledger(dirs[0] / "ledger.sqlite")
        try:
            manifest = L.manifest()
        finally:
            L.close()
        mock = manifest.get("mode") == "mock"
        _, roster, _ = world_and_split(argparse_namespace(roster=None, mock_world=mock,
                                                          snapshot_provider=manifest["web_snapshot"]["provider"]), mock)
        data = build_export(dirs, summary, roster, include_values=getattr(args, "include_values", False))
    except (AnalysisError, ExportError) as exc:
        raise RunDataProblem(str(exc)) from None
    out = Path(args.out)
    written = write_dist(data, out)
    wm = "  [MOCK - SIMULATED data, not a measurement]" if mock else ""
    vals = ("  values INCLUDED: local review only, do not share (answers next to grades reveal labels)"
            if data["values"] == "included" else "  values withheld: shareable (grades, picks, tools, spend, latency)")
    _out(f"EXPORT {'+'.join(args.run_id)}{wm}\n{vals}\n  wrote {len(written)} files to {_rel(out)}\n"
         f"  open: python -m http.server 4173 --bind 127.0.0.1 --directory {_rel(out)}\n")
    return 0


def cmd_reproduce(args) -> int:
    """Every offline result regenerated and checked; exits 3 if any check fails."""
    import contextlib
    import io
    import os
    import sys
    import tempfile
    from .cli_run import RunDataProblem
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    def quiet(argv):
        from .__main__ import build_parser, main
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            if argv[0] in COMMANDS:       # presentation commands run here directly (they need no __main__ wiring)
                try:
                    code = COMMANDS[argv[0]](build_parser().parse_args(argv))
                except (ParameterError, RunDataProblem) as exc:
                    print(f"substitute: error: {exc}", file=sys.stderr)
                    code = 3
            else:
                code = main(argv)
        return code, buf.getvalue(), err.getvalue()

    # derived results: snapshot, Day 1, grid, witnesses, evidence card, provider removal
    from .card import remove_provider
    from .evidence import load_card, verify_card
    from .grid import run_grid
    from .schema import SnapshotError
    from .scoring import decide
    from .sources import load_snapshot
    from .witnesses import explain_case
    try:
        snap = load_snapshot()
        check("snapshot sha256 (data/ob_v2.csv)", True, snap.sha256[:16])
    except SnapshotError as exc:
        check("snapshot sha256 (data/ob_v2.csv)", False, str(exc))
        snap = None
    if snap is not None:
        acc = decide(snap, ("hq", "linkedin"))
        lo = {p["id"]: (p["joint_low"], p["joint_high"]) for p in acc["providers"]}
        check("accuracy HQ + LinkedIn: Apollo 712-790, CompanyEnrich 582-637, Apollo wins",
              acc["winner"] == "apollo" and lo.get("apollo") == (712, 790) and lo.get("companyenrich") == (582, 637))
        flips = [decide(snap, ("hq", "linkedin"), objective="value", value_cents=v) for v in (1, 3, 7, 15)]
        check("value flip 1/3/7/15 cents: SKIP, CompanyEnrich, UNRESOLVED, Apollo",
              [f["winner"] or f["status"] for f in flips] == ["SKIP", "companyenrich", "UNRESOLVED", "apollo"])
        thr = flips[2]["threshold"] or {}
        check("the 121-record question at 7 cents", thr.get("min_more_records") == 121 and thr.get("premium_cents") == 844)
        g = run_grid(snap)
        check("grid 120: CompanyEnrich 67, UNRESOLVED 25, Apollo 22, SKIP 6; unresolved 15/7/3",
              g["summary"] == {"companyenrich": 67, "UNRESOLVED": 25, "apollo": 22, "SKIP": 6}
              and sorted(g["unresolved_by_pair"].values(), reverse=True) == [15, 7, 3])
        w = explain_case(snap, "hq-linkedin-07")["witnesses"]["curated"]
        check("witnesses: CompanyEnrich by $1.44, Apollo by $2.76",
              [(x["winner"], x["margin_cents"]) for x in w] == [("companyenrich", 144), ("apollo", 276)])
        r = {x["case"]: x for x in remove_provider(snap, "apollo")["scenarios"]}
        lc = r["hq-linkedin-15"]["loss_cents"] or {}
        check("remove Apollo at 15 cents: loss $2.81-$22.76; no proven loss at 7 cents",
              (lc.get("low"), lc.get("high")) == (281, 2276) and not r["hq-linkedin-07"]["lost_proven_winner"])
        check("evidence card equals a fresh build", not verify_card(load_card()))

    # MOCK pilot from scratch in a fresh runs folder (the user's runs are never touched)
    tmp = Path(tempfile.mkdtemp(prefix="substitute-reproduce-"))
    old = os.environ.get("SUBSTITUTE_RUNS_DIR")
    os.environ["SUBSTITUTE_RUNS_DIR"] = str(tmp / "runs")
    try:
        plan = str(tmp / "plan-mock.json")
        steps = [("plan", ["plan", "--suite", "pilot", "--models", "mock-prev@2026-05-01,mock-curr@2026-11-17",
                           "--out", plan, "--mock-world"]),
                 ("run", ["run", "--adapter", "mock", "--plan", plan, "--run-id", "rehearsal"]),
                 ("audit", ["audit", "--run-id", "rehearsal"]),
                 ("grade", ["grade", "--run-id", "rehearsal"]),
                 ("baselines", ["baselines", "--run-id", "rehearsal"]),
                 ("replay --verify", ["replay", "--run-id", "rehearsal", "--verify"]),
                 ("analyze", ["analyze", "--run-id", "rehearsal"]),
                 ("export (MOCK report)", ["export", "--run-id", "rehearsal", "--out", str(Path(args.out).resolve())])]
        report = Path(args.out).resolve() / "data" / "report.json"
        if report.exists():
            report.unlink()
        ok_all = True
        for name, argv in steps:
            code, out, err = quiet(argv)
            check(f"MOCK pilot: {name}", code == 0, (err or out).strip().splitlines()[-1] if code else "")
            if code:
                ok_all = False
                break
        if report.exists():
            doc = json.loads(report.read_text(encoding="ascii"))
            check("MOCK report written and watermarked", doc.get("mode") == "mock" and doc.get("watermark") == "MOCK")
        else:
            check("MOCK report written and watermarked", False, "no data/report.json")
        if ok_all:
            g1 = (tmp / "runs" / "rehearsal" / "grades.json").read_bytes()
            again = quiet(["run", "--adapter", "mock", "--plan", plan, "--run-id", "rehearsal"])
            quiet(["grade", "--run-id", "rehearsal"])
            check("a second run and grade leave the first unchanged",
                  again[0] == 0 and (tmp / "runs" / "rehearsal" / "grades.json").read_bytes() == g1)
    finally:
        if old is None:
            os.environ.pop("SUBSTITUTE_RUNS_DIR", None)
        else:
            os.environ["SUBSTITUTE_RUNS_DIR"] = old

    # measured runs: replay from the ledger and recompute the summary
    for rid in args.verify_run:
        code, out, err = quiet(["replay", "--run-id", rid, "--verify"])
        check(f"{rid}: replay --verify", code == 0, (err or out).strip().splitlines()[-1] if (err or out).strip() else "")
        from .analysis import analyze_run
        from .cli_run import _run_dir
        d = _run_dir(rid)
        try:
            a, b = analyze_run(d), analyze_run(d)
            check(f"{rid}: summary regenerates identically", canonical_json(a) == canonical_json(b))
        except Exception as exc:  # noqa: BLE001 - reported as a failed check
            check(f"{rid}: summary regenerates identically", False, str(exc))

    failed = [c for c in checks if not c[1]]
    lines = ["REPRODUCE (offline; nothing sent)"]
    for name, ok, detail in checks:
        lines.append(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    lines.append(f"  {len(checks) - len(failed)}/{len(checks)} checks passed; MOCK report in {_rel(Path(args.out))}")
    _out("\n".join(lines) + "\n")
    if failed:
        raise RunDataProblem(f"{len(failed)} reproduce check(s) failed")
    return 0


# Presentation commands (outside the code fingerprint, D28). __main__ dispatches through this table, so a new report
# command never changes trial-shaping code.
COMMANDS = {"plan": cmd_plan, "audit": cmd_audit, "designate": cmd_designate, "baselines": cmd_baselines,
            "listings": cmd_listings, "analyze": cmd_analyze, "export": cmd_export, "reproduce": cmd_reproduce}
