"""SUBSTITUTE command line. One entry point: python -m substitute <command>.

Exit statuses: 0 success (UNRESOLVED and NO_ELIGIBLE are valid results),
1 unexpected internal error, 2 invalid parameters, 3 snapshot or data invalid (also a failing
`audit` or `replay --verify`), 4 environment problem (doctor, or a missing credential for a live run).

Nothing here sends a request unless --allow-paid, both caps and --terms-checked are given.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .doctor import run_doctor
from .grid import run_grid
from .render import (render_decision, render_doctor, render_explain, render_grid, render_import, render_race,
                     render_record_plan, render_record_report, render_split, render_validation,
                     render_websnap_plan, render_websnap_report)
from .schema import SnapshotError, canonical_json
from .scoring import DEFAULT_BUDGET_CENTS, DEFAULT_MAX_MS, OBJECTIVES, ParameterError, decide
from .sources import load_snapshot, load_study_config
from .witnesses import explain_case

EXIT_OK, EXIT_INTERNAL, EXIT_PARAMS, EXIT_DATA, EXIT_ENV = 0, 1, 2, 3, 4
_UINT = re.compile(r"0|[1-9][0-9]{0,9}")


def uint(text: str) -> int:
    if not _UINT.fullmatch(text):
        raise argparse.ArgumentTypeError(f"expected a non-negative whole number, got {text!r}")
    return int(text)


def iso_date(text: str) -> date:
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            raise ValueError
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected a date as YYYY-MM-DD, got {text!r}") from None


SPLITS = ("dev", "pilot")
IMPORT_TERMS = ("unknown", "verified", "not_permitted")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m substitute",
        description="SUBSTITUTE: which enrichment vendor to buy from public aggregates, and where "
                    "aggregates stop being enough. Offline; no network or credentials needed.",
        epilog="Exit statuses: 0 ok, 2 invalid parameters, 3 snapshot or data invalid (or a failing audit or replay --verify), 4 environment problem.")
    parser.add_argument("--version", action="version", version=f"substitute {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="command", required=True)

    p = sub.add_parser("doctor", help="report versions, available modes and credential presence",
                       description="Report interpreter, snapshot hash, git, browser tooling, local "
                                   "Ollama and whether credentials are present. Never prints values.")
    p.add_argument("--offline", action="store_true", help="skip the loopback Ollama check")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    def caps(sp):
        sp.add_argument("--ms", type=uint, default=DEFAULT_MAX_MS, metavar="MS",
                        help=f"inclusive cap on median latency in ms (default {DEFAULT_MAX_MS})")
        sp.add_argument("--budget-cents", type=uint, default=DEFAULT_BUDGET_CENTS, metavar="CENTS",
                        help=f"inclusive cap on batch list cost in US cents (default {DEFAULT_BUDGET_CENTS})")

    p = sub.add_parser("decide", help="pick a provider, or say why the aggregates cannot",
                       description="Apply eligibility caps, conservative joint bounds and the strict rule.")
    p.add_argument("--fields", required=True,
                   help="comma-separated fields that must all be correct: hq, industry, employees, linkedin")
    caps(p)
    p.add_argument("--objective", choices=OBJECTIVES, default="accuracy",
                   help="accuracy (most complete records) or value (net cents); default accuracy")
    p.add_argument("--value-cents", type=uint, default=None, metavar="CENTS",
                   help="value of one complete correct record, required for --objective value")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("explain", help="explain one grid case with the settling question and witnesses",
                       description="Explain a value-objective case such as hq-linkedin-07.")
    p.add_argument("--case", required=True, help="case id: fields joined by '-', then two-digit cents")
    caps(p)
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("grid", help="run the 120-scenario grid",
                       description="Six field pairs x 1-20 cents, value objective, SKIP included. "
                                   "Equally weighted; never a buyer distribution.")
    caps(p)
    p.add_argument("--out", help="write canonical JSON to this path (e.g. runs/grid.json)")
    p.add_argument("--json", action="store_true", help="print canonical JSON instead of the summary")

    # ---------------------------------------------------------------- Day 2
    from .vendors import VENDOR_IDS
    from .websnap import SEARCH_ADAPTERS

    def refdate(sp):
        sp.add_argument("--reference-date", type=iso_date, metavar="YYYY-MM-DD",
                        help="public release date of the earliest study model (default: data/study.json)")

    p = sub.add_parser("race", help="databases vs agents with a browser, from the public aggregates",
                       description="Latency and cost multiples against the fastest database, derived from the "
                                   "frozen snapshot. Not a claim about the study companies.")
    p.add_argument("--json", action="store_true", help="print canonical JSON")

    truth = sub.add_parser("truth", help="ground-truth labels: template, validate, split, import dry run",
                           description="Labels are written by a human (Option B). Commands print counts and "
                                       "hashes, never label values.")
    tsub = truth.add_subparsers(dest="truth_command", metavar="truth_command", required=True)
    tp = tsub.add_parser("template", help="write the blank 60-row label template",
                         description="Write the blank label template (20 KNOWN, 20 LONG_TAIL, 20 CHANGED).")
    tp.add_argument("--out", help="output path (default truth/labels_template.csv)")
    tp.add_argument("--force", action="store_true", help="overwrite an existing file")
    tp = tsub.add_parser("validate", help="check the label file without printing label values",
                         description="Validate truth/labels.csv: columns, two sources per field, ISO country, "
                                     "company page, strata and change dates.")
    tp.add_argument("--in", dest="input", help="label file (default truth/labels.csv)")
    refdate(tp)
    tp.add_argument("--json", action="store_true", help="print canonical JSON (counts and hashes only)")
    tp = tsub.add_parser("split", help="seeded dev/pilot split; writes the roster without labels",
                         description="Stratified split: dev 7/7/6 (the 6 chosen by the seed), pilot 13/13/14.")
    tp.add_argument("--in", dest="input", help="label file (default truth/labels.csv)")
    tp.add_argument("--seed", type=uint, default=1729, help="split seed (default 1729)")
    refdate(tp)
    tp.add_argument("--out", help="manifest path (default runs/study/split.json)")
    tp.add_argument("--force", action="store_true", help="overwrite an existing manifest")
    tp = tsub.add_parser("import", help="Option A dry run on a public example dataset (never saves labels)",
                         description="Report whether a public dataset could replace hand labels. Dry run only.")
    tp.add_argument("--in", dest="input", required=True, help="CSV, JSON array or JSONL file")
    tp.add_argument("--dry-run", action="store_true", help="required: report only, save nothing")
    tp.add_argument("--terms", choices=IMPORT_TERMS, default="unknown",
                    help="whether a human verified the dataset terms allow this use (default unknown)")
    refdate(tp)
    tp.add_argument("--json", action="store_true", help="print canonical JSON")

    def live_flags(sp, what):
        sp.add_argument("--roster", help="split manifest (default runs/study/split.json)")
        sp.add_argument("--dry-run", action="store_true", help="plan and price only; send nothing")
        sp.add_argument("--allow-paid", action="store_true", help=f"required to send any {what} request")
        sp.add_argument("--max-calls", type=uint, default=0, metavar="N", help="request cap (default 0)")
        sp.add_argument("--max-usd", default="0", metavar="USD", help="spend cap in dollars (default 0)")
        sp.add_argument("--terms-checked", action="store_true",
                        help=f"a human confirmed the {what} terms allow this study")
        sp.add_argument("--json", action="store_true", help="print canonical JSON")

    p = sub.add_parser("record", help="record vendor answers once for replay (dry run by default needs no key)",
                       description="Record each company once per vendor; replay forever. Resumable, capped, "
                                   "no automatic retries.")
    p.add_argument("--vendor", required=True, choices=VENDOR_IDS, help="vendor to record")
    p.add_argument("--split", required=True, choices=SPLITS, help="dev or pilot")
    live_flags(p, "vendor")

    ws = sub.add_parser("websnap", help="the recorded web snapshot the AGENT_WEB arm searches",
                        description="Record a fixed web snapshot per company for bounded replay.")
    wsub = ws.add_subparsers(dest="websnap_command", metavar="websnap_command", required=True)
    wp = wsub.add_parser("record", help="record search results and pages for a split",
                         description="Fixed query set q1, top 10 results, homepage/about/contact and the top 3 "
                                     "results per query; robots.txt respected.")
    wp.add_argument("--split", required=True, choices=SPLITS, help="dev or pilot")
    wp.add_argument("--provider", choices=sorted(SEARCH_ADAPTERS), default="brave",
                    help="search provider (candidate; decision 2)")
    wp.add_argument("--price-micro-usd", type=uint, default=None, metavar="N",
                    help="price per search in micro-USD (unknown until given)")
    wp.add_argument("--price-source", help="where the search price was read (URL and date)")
    live_flags(wp, "search provider")

    from .cli_run import add_parsers
    add_parsers(sub, uint)
    from .cli_plan import add_parsers as add_plan_parsers
    add_plan_parsers(sub, uint)
    return parser


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="ascii", newline="\n")
    os.replace(tmp, path)


class EnvironmentProblem(RuntimeError):
    """A credential or local prerequisite is missing (exit 4)."""


def _reference_date(args) -> date:
    if getattr(args, "reference_date", None):
        return args.reference_date
    text = load_study_config().get("reference_date")
    if not text:
        raise ParameterError("no reference date: pass --reference-date YYYY-MM-DD or set reference_date in "
                             "data/study.json (the public release date of the earliest study model; decision 3)")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ParameterError(f"data/study.json reference_date must be YYYY-MM-DD, got {text!r}") from None


def _shown(path: Path) -> str:
    """Repository-relative when possible, so messages never carry the local home directory."""
    from .sources import REPO_ROOT
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _refuse_existing(path: Path, force: bool) -> None:
    if path.exists() and not force:
        raise ParameterError(f"{_shown(path)} exists; pass --force to overwrite")


def _validation_dict(v) -> dict:
    return {"ok": v.ok, "rows": len(v.rows), "counts": v.counts, "sha256": v.sha256,
            "reference_date": v.reference_date.isoformat() if v.reference_date else None,
            "errors": v.errors, "warnings": v.warnings}


def _run_truth(args) -> int:
    from . import truth
    if args.truth_command == "template":
        path = Path(args.out) if args.out else truth.TEMPLATE_PATH
        _refuse_existing(path, args.force)
        path.parent.mkdir(parents=True, exist_ok=True)
        from .fsutil import write_atomic
        write_atomic(path, truth.template_csv())
        print(f"Wrote {_shown(path)}: 60 blank rows (20 KNOWN, 20 LONG_TAIL, 20 CHANGED). Copy it to truth/labels.csv and "
              "fill it by hand; see truth/README.md.")
        return EXIT_OK
    if args.truth_command == "import":
        if not args.dry_run:
            raise ParameterError("truth import is a dry run only: pass --dry-run. Labels are never imported "
                                 "automatically; Option A needs Teja's decision first.")
        report = truth.import_dry_run(args.input, args.terms, _reference_date(args))
        sys.stdout.write(canonical_json(report) if args.json else render_import(report))
        return EXIT_OK
    ref = _reference_date(args)
    result = truth.load_labels(args.input or truth.LABELS_PATH, ref)
    if args.truth_command == "validate":
        v = _validation_dict(result)
        sys.stdout.write(canonical_json(v) if args.json else render_validation(v))
        return EXIT_OK if result.ok else EXIT_DATA
    if args.truth_command == "split":
        if not result.ok:
            sys.stdout.write(render_validation(_validation_dict(result)))
            return EXIT_DATA
        from .roster import SPLIT_MANIFEST_PATH
        path = Path(args.out) if args.out else SPLIT_MANIFEST_PATH
        _refuse_existing(path, args.force)
        manifest = truth.make_split_manifest(result, args.seed, ref)
        _write_atomic(path, canonical_json(manifest))
        sys.stdout.write(render_split(manifest, _shown(path)))
        return EXIT_OK
    raise ParameterError(f"unknown truth command {args.truth_command}")


def _caps(args) -> tuple[int, int]:
    from .budget import parse_usd
    try:
        return args.max_calls, parse_usd(args.max_usd)
    except ValueError as exc:
        raise ParameterError(f"--max-usd: {exc}") from None


def _live_guard(args, key_env: str, companies) -> str:
    """Every condition for sending a request. Returns the key; never prints it."""
    if not args.allow_paid:
        raise ParameterError("live recording sends paid requests: pass --allow-paid with --max-calls, --max-usd and "
                             "--terms-checked (or use --dry-run to plan and price only)")
    max_calls, max_micro = _caps(args)
    if max_calls == 0 or max_micro == 0:
        raise ParameterError("caps are zero: pass a positive --max-calls and --max-usd approved by Teja")
    if not args.terms_checked:
        raise ParameterError("pass --terms-checked once a human has confirmed the terms allow this study")
    if companies is None:
        raise ParameterError("no split manifest: run `truth split` on validated labels first")
    key = os.environ.get(key_env, "")
    if not key:
        raise EnvironmentProblem(f"{key_env} is not set in the environment (never pass keys on the command line)")
    return key


def _run_record(args) -> int:
    from .roster import companies_for
    from .vendors import get_adapter
    from .vendors.cache import VendorStore
    from .vendors.record import plan_recording, record
    adapter = get_adapter(args.vendor)
    companies = companies_for(args.split, args.roster)
    max_calls, max_micro = _caps(args)
    store = VendorStore()
    if args.dry_run:
        plan = plan_recording(adapter, companies, args.split, store, max_calls, max_micro)
        sys.stdout.write(canonical_json(plan) if args.json else render_record_plan(plan))
        return EXIT_OK
    key = _live_guard(args, adapter.key_env, companies)
    from .netsafe import UrllibTransport
    report = record(adapter, companies, store, UrllibTransport(), api_key=key, max_calls=max_calls,
                    max_micro_usd=max_micro, mode="measured", terms_checked=args.terms_checked)
    sys.stdout.write(canonical_json(report) if args.json else render_record_report(report))
    return EXIT_OK


def _run_websnap(args) -> int:
    from .roster import companies_for
    from .websnap import SEARCH_ADAPTERS, SnapshotStore, plan_snapshots, record_snapshots
    adapter = SEARCH_ADAPTERS[args.provider]()
    companies = companies_for(args.split, args.roster)
    max_calls, max_micro = _caps(args)
    store = SnapshotStore()
    if args.dry_run:
        plan = plan_snapshots(adapter, companies, args.split, store, max_calls, max_micro, args.price_micro_usd)
        sys.stdout.write(canonical_json(plan) if args.json else render_websnap_plan(plan))
        return EXIT_OK
    if args.price_micro_usd is None or not args.price_source:
        raise ParameterError("search price unknown: pass --price-micro-usd and --price-source (decision 2)")
    key = _live_guard(args, adapter.key_env, companies)
    from .netsafe import UrllibTransport
    report = record_snapshots(adapter, companies, store, UrllibTransport(), api_key=key, max_calls=max_calls,
                              max_micro_usd=max_micro, price_micro_usd=args.price_micro_usd,
                              price_source=args.price_source, mode="measured", terms_checked=args.terms_checked)
    sys.stdout.write(canonical_json(report) if args.json else render_websnap_report(report))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    from .dotenv import load_dotenv
    load_dotenv()
    from .cli_run import RunDataProblem, RunEnvironmentProblem
    from .roster import RosterError
    from .truth import LabelError
    try:
        if args.command == "doctor":
            report = run_doctor(offline=args.offline)
            sys.stdout.write(canonical_json(report) if args.json else render_doctor(report))
            return EXIT_OK if report["status"] == "OK" else EXIT_ENV
        if args.command == "truth":
            return _run_truth(args)
        if args.command == "record":
            return _run_record(args)
        if args.command == "websnap":
            return _run_websnap(args)
        if args.command in ("run", "replay", "grade"):
            from . import cli_run
            commands = {"run": cli_run.cmd_run, "replay": cli_run.cmd_replay, "grade": cli_run.cmd_grade}
            return commands[args.command](args)
        from . import cli_plan
        if args.command in cli_plan.COMMANDS:
            return cli_plan.COMMANDS[args.command](args)
        snapshot = load_snapshot()
        if args.command == "race":
            from .race import race_table
            r = race_table(snapshot)
            sys.stdout.write(canonical_json(r) if args.json else render_race(r))
            return EXIT_OK
        if args.command == "decide":
            d = decide(snapshot, args.fields, args.ms, args.budget_cents, args.objective, args.value_cents)
            sys.stdout.write(canonical_json(d) if args.json else render_decision(d))
        elif args.command == "explain":
            e = explain_case(snapshot, args.case, args.ms, args.budget_cents)
            sys.stdout.write(canonical_json(e) if args.json else render_explain(e))
        elif args.command == "grid":
            g = run_grid(snapshot, args.ms, args.budget_cents)
            if args.out:
                _write_atomic(Path(args.out), canonical_json(g))
            sys.stdout.write(canonical_json(g) if args.json else render_grid(g, args.out))
        return EXIT_OK
    except (ParameterError, LabelError) as exc:
        print(f"substitute: error: {exc}", file=sys.stderr)
        return EXIT_PARAMS
    except SnapshotError as exc:
        print(f"substitute: error: snapshot invalid: {exc}", file=sys.stderr)
        return EXIT_DATA
    except RosterError as exc:
        print(f"substitute: error: split manifest invalid: {exc}", file=sys.stderr)
        return EXIT_DATA
    except (EnvironmentProblem, RunEnvironmentProblem) as exc:
        print(f"substitute: error: {exc}", file=sys.stderr)
        return EXIT_ENV
    except RunDataProblem as exc:
        print(f"substitute: error: {exc}", file=sys.stderr)
        return EXIT_DATA


if __name__ == "__main__":
    sys.exit(main())
