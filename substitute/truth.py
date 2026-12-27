"""Ground truth: the Option B label template and validator, the Option A import dry run, and seeded splits.

Only this module and grading.py may read truth/. Model-visible code (vendors, websnap, roster, tools,
prompts, adapters, policies, runner) must never import them; tests/test_isolation.py enforces it.
Error messages name rows and columns but never echo label values.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import urllib.parse
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .iso3166 import ALPHA2
from .normalize import has_control_chars, normalize_domain, normalize_linkedin
from .schema import SCHEMA_VERSION, canonical_sha256
from .sources import REPO_ROOT

TRUTH_DIR = REPO_ROOT / "truth"
LABELS_PATH = TRUTH_DIR / "labels.csv"
TEMPLATE_PATH = TRUTH_DIR / "labels_template.csv"

STRATA = ("KNOWN", "LONG_TAIL", "CHANGED")
PER_STRATUM = 20
DEV_QUOTA, SMALL_DEV_QUOTA = 7, 6
SPLIT_ALGORITHM = "sha256-rank-v1"

COLUMNS = ("domain", "name", "stratum", "stratum_rule_note", "hq_city", "hq_country", "hq_source_1",
           "hq_source_2", "linkedin_url", "linkedin_url_alternates", "linkedin_source_1",
           "linkedin_source_2", "changed_on", "change_source_url", "labeled_by", "labeled_on", "notes")
REQUIRED = ("domain", "name", "stratum", "hq_city", "hq_country", "hq_source_1", "hq_source_2",
            "linkedin_url", "linkedin_source_1", "linkedin_source_2", "labeled_by", "labeled_on")
URL_COLUMNS = ("hq_source_1", "hq_source_2", "linkedin_source_1", "linkedin_source_2", "change_source_url")
TEXT_COLUMNS = ("name", "stratum_rule_note", "hq_city", "labeled_by", "notes")

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_NOT_HUMAN = re.compile(r"\b(claude|gpt|chatgpt|gemini|llm|copilot|assistant|bot|model|ai|openai|anthropic)\b",
                        re.IGNORECASE)


class LabelError(ValueError):
    """Labels are missing or invalid."""


@dataclass(frozen=True)
class LabelRow:
    domain: str
    name: str
    stratum: str
    hq_city: str
    hq_country: str
    linkedin_url: str
    linkedin_slug: str
    linkedin_alternate_slugs: tuple
    changed_on: date | None


@dataclass
class ValidationResult:
    rows: list
    errors: list
    warnings: list
    counts: dict
    sha256: str
    reference_date: date | None = None
    ok: bool = field(init=False)

    def __post_init__(self):
        self.ok = not self.errors


def parse_iso_date(text: str) -> date | None:
    if not _DATE_RE.fullmatch(text or ""):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def is_http_url(text: str) -> bool:
    if not text or len(text) > 2000 or any(ch.isspace() for ch in text) or has_control_chars(text):
        return False
    try:
        parts = urllib.parse.urlsplit(text)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


def _url_identity(text: str) -> str:
    parts = urllib.parse.urlsplit(text.lower())
    host = (parts.hostname or "").removeprefix("www.")
    return f"{host}{parts.path.rstrip('/')}?{parts.query}"


def template_csv() -> bytes:
    """60 blank rows, strata pre-filled 20/20/20, so the target balance is visible while labeling."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for stratum in STRATA:
        for _ in range(PER_STRATUM):
            w.writerow(["" if c != "stratum" else stratum for c in COLUMNS])
    return buf.getvalue().encode("utf-8")


def validate_labels(data: bytes, reference_date: date) -> ValidationResult:
    """Check every row and the 20/20/20 balance. Collects all problems instead of stopping at the first."""
    sha = hashlib.sha256(data).hexdigest()
    errors, warnings, rows = [], [], []
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ValidationResult([], ["file is not UTF-8"], [], {}, sha, reference_date)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in COLUMNS if c not in header]
    extra = [h for h in header if h not in COLUMNS]
    if missing:
        errors.append(f"missing column(s): {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected column(s): {', '.join(extra)}; labels must not carry other data")
    if missing or extra:
        return ValidationResult([], errors, [], {}, sha, reference_date)

    seen_domains: dict[str, int] = {}
    counts = {s: 0 for s in STRATA}
    for line, raw in enumerate(reader, start=2):
        r = {k.strip(): (v or "").strip() for k, v in raw.items() if k is not None}
        if None in raw:
            errors.append(f"row {line}: more cells than columns")
            continue
        where = f"row {line}" + (f" ({r['domain']})" if r.get("domain") else "")
        row_errors = []
        for col in REQUIRED:
            if not r.get(col):
                row_errors.append(f"{col} is empty")
        for col in TEXT_COLUMNS:
            v = r.get(col, "")
            if v and has_control_chars(v):
                row_errors.append(f"{col} contains control characters")
            if v and v[0] in "=+-@":
                row_errors.append(f"{col} starts with a spreadsheet formula character")
        domain = None
        if r.get("domain"):
            try:
                domain = normalize_domain(r["domain"])
                if domain.startswith("www."):
                    row_errors.append("domain must not start with www.")
                elif domain != r["domain"]:
                    row_errors.append("domain must be lowercase with no trailing dot")
            except ValueError:
                row_errors.append("domain must be a bare hostname such as example.com")
        if domain:
            if domain in seen_domains:
                row_errors.append(f"duplicate domain (also on row {seen_domains[domain]})")
            else:
                seen_domains[domain] = line
        stratum = r.get("stratum", "")
        if stratum and stratum not in STRATA:
            row_errors.append(f"stratum must be one of {', '.join(STRATA)}")
        elif stratum:
            counts[stratum] += 1
        if r.get("hq_country") and r["hq_country"] not in ALPHA2:
            row_errors.append("hq_country must be an uppercase ISO 3166-1 alpha-2 code such as US")
        for col in URL_COLUMNS:
            if r.get(col) and not is_http_url(r[col]):
                row_errors.append(f"{col} is not a valid http(s) URL")
        for a, b in (("hq_source_1", "hq_source_2"), ("linkedin_source_1", "linkedin_source_2")):
            if is_http_url(r.get(a, "")) and is_http_url(r.get(b, "")) and \
                    _url_identity(r[a]) == _url_identity(r[b]):
                row_errors.append(f"{a} and {b} must be two distinct sources")
        li = normalize_linkedin(r.get("linkedin_url", ""))
        if r.get("linkedin_url") and li.kind != "company":
            row_errors.append("linkedin_url must be a LinkedIn company page (/company/...), not a school, "
                              "showcase or personal page")
        alternates = []
        for alt in filter(None, (a.strip() for a in r.get("linkedin_url_alternates", "").split(";"))):
            n = normalize_linkedin(alt)
            if n.kind != "company":
                row_errors.append("linkedin_url_alternates entries must be LinkedIn company pages")
            else:
                alternates.append(n.slug)
        if r.get("linkedin_source_1") and r.get("linkedin_source_2") and not any(
                "linkedin.com" in r[c].lower() for c in ("linkedin_source_1", "linkedin_source_2")):
            warnings.append(f"{where}: neither LinkedIn source is on linkedin.com")
        changed_on = None
        if r.get("changed_on"):
            changed_on = parse_iso_date(r["changed_on"])
            if changed_on is None:
                row_errors.append("changed_on must be a real date written YYYY-MM-DD")
        if r.get("labeled_on") and parse_iso_date(r["labeled_on"]) is None:
            row_errors.append("labeled_on must be a real date written YYYY-MM-DD")
        if stratum == "CHANGED":
            if not r.get("changed_on"):
                row_errors.append("CHANGED rows need changed_on (the date the HQ or LinkedIn page changed)")
            elif changed_on and changed_on < reference_date:
                row_errors.append(f"changed_on is before the reference date {reference_date.isoformat()}; "
                                  "the row does not qualify for CHANGED")
            if not r.get("change_source_url"):
                row_errors.append("CHANGED rows need change_source_url")
        elif stratum in STRATA:
            if changed_on and changed_on >= reference_date:
                row_errors.append("changed_on is on or after the reference date, so this row qualifies for "
                                  "CHANGED under the priority rule")
            if r.get("change_source_url") and not r.get("changed_on"):
                row_errors.append("change_source_url given without changed_on")
        if r.get("labeled_by") and _NOT_HUMAN.search(r["labeled_by"]):
            row_errors.append("labeled_by must name the human labeler; a model must never draft labels")
        errors += [f"{where}: {e}" for e in row_errors]
        if not row_errors:
            rows.append(LabelRow(domain=domain, name=r["name"], stratum=stratum, hq_city=r["hq_city"],
                                 hq_country=r["hq_country"], linkedin_url=r["linkedin_url"],
                                 linkedin_slug=li.slug, linkedin_alternate_slugs=tuple(alternates),
                                 changed_on=changed_on))
    if counts != {s: PER_STRATUM for s in STRATA}:
        errors.append("stratum counts must be exactly 20/20/20 (KNOWN/LONG_TAIL/CHANGED); found "
                      + "/".join(str(counts[s]) for s in STRATA))
    return ValidationResult(rows, errors, warnings, counts, sha, reference_date)


def shown_path(p: Path) -> str:
    """Repository-relative path for messages, so output never carries the local home directory."""
    try:
        return p.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return p.name


def load_labels(path: str | Path, reference_date: date) -> ValidationResult:
    p = Path(path)
    if not p.exists():
        raise LabelError(f"{shown_path(p)} not found. Option B: create it from `python -m substitute truth template` "
                         "and fill it by hand (see truth/README.md).")
    return validate_labels(p.read_bytes(), reference_date)


# ------------------------------------------------------------------ splits

def _rank(seed: int, *parts: str) -> str:
    return hashlib.sha256(":".join((SPLIT_ALGORITHM, str(seed), *parts)).encode("utf-8")).hexdigest()


def make_split_manifest(result: ValidationResult, seed: int, reference_date: date) -> dict:
    """Seeded, stratified split: dev 7/7/6 (the 6 chosen by the seed), pilot 13/13/14.

    Ranking by SHA-256 of (algorithm, seed, purpose, domain) is portable across Python versions.
    Company ids are opaque and ordered by a separate hash, so an id reveals neither stratum nor order.
    """
    if not result.ok:
        raise LabelError("labels are invalid; run `truth validate` and fix every error before splitting")
    six = STRATA[int(_rank(seed, "six-stratum"), 16) % len(STRATA)]
    dev, pilot = [], []
    counts = {"dev": {}, "pilot": {}}
    for s in STRATA:
        members = sorted((r for r in result.rows if r.stratum == s), key=lambda r: _rank(seed, "order", s, r.domain))
        quota = SMALL_DEV_QUOTA if s == six else DEV_QUOTA
        dev += members[:quota]
        pilot += members[quota:]
        counts["dev"][s], counts["pilot"][s] = quota, len(members) - quota
    roster = []
    for split, members in (("dev", dev), ("pilot", pilot)):
        for i, r in enumerate(sorted(members, key=lambda r: _rank(seed, "id", r.domain)), start=1):
            roster.append({"company_id": f"{split}-{i:03d}", "split": split, "stratum": r.stratum,
                           "name": r.name, "domain": r.domain})
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "split_manifest",
        "algorithm": SPLIT_ALGORITHM,
        "seed": seed,
        "reference_date": reference_date.isoformat(),
        "labels_sha256": result.sha256,
        "six_stratum": six,
        "counts": counts,
        "roster": roster,
        "roster_sha256": canonical_sha256(roster),
        "note": "Split membership and hashes only. Labels stay in the label file and are read only by the grader.",
    }


# ------------------------------------------------------------------ Option A

_FIELD_ALIASES = {
    "domain": ("domain", "input_domain"), "name": ("name", "input_name"), "hq_city": ("hq_city",),
    "hq_country": ("hq_country",), "linkedin_url": ("linkedin_url",), "slice": ("slice", "stratum"),
    "changed_on": ("changed_on", "change_date", "changed_at"),
}


def _read_rows(path: Path) -> list[dict]:
    raw = path.read_bytes().decode("utf-8-sig")
    if path.suffix.lower() == ".csv":
        return list(csv.DictReader(io.StringIO(raw, newline="")))
    stripped = raw.strip()
    if stripped.startswith("["):
        data = json.loads(stripped)
    else:
        data = [json.loads(line) for line in stripped.splitlines() if line.strip()]
    if not all(isinstance(r, dict) for r in data):
        raise LabelError("expected a list of JSON objects")
    return data


def import_dry_run(path: str | Path, terms: str, reference_date: date) -> dict:
    """Report whether a public example dataset could serve as Option A. Saves nothing; prints no labels."""
    p = Path(path)
    if not p.exists():
        raise LabelError(f"{shown_path(p)} not found")
    try:
        rows = _read_rows(p)
    except (ValueError, UnicodeDecodeError) as exc:
        raise LabelError(f"cannot parse {p.name}: {exc}") from None
    columns = sorted({k for r in rows for k in r})
    pick = lambda r, f: next((r[k] for k in _FIELD_ALIASES[f] if r.get(k) not in (None, "")), None)
    present = {f: any(k in columns for k in keys) for f, keys in _FIELD_ALIASES.items()}
    usable, non_iso, slices, changed = 0, 0, {}, 0
    for r in rows:
        country = pick(r, "hq_country")
        ok_country = isinstance(country, str) and country.strip().upper() in ALPHA2
        non_iso += bool(country) and not ok_country
        li = normalize_linkedin(pick(r, "linkedin_url"))
        if pick(r, "domain") and pick(r, "hq_city") and ok_country and li.kind == "company":
            usable += 1
        s = pick(r, "slice")
        if s is not None:
            slices[str(s)] = slices.get(str(s), 0) + 1
        d = parse_iso_date(str(pick(r, "changed_on") or ""))
        if d and d >= reference_date:
            changed += 1
    blocking = []
    if usable < 60:
        blocking.append(f"only {usable} usable rows; Option A needs at least 60")
    if not present["changed_on"]:
        changed_reason = "no change-date column, so CHANGED cannot be verified against the reference date"
    else:
        changed_reason = f"rows with a change date on or after {reference_date.isoformat()}"
    if changed < PER_STRATUM:
        blocking.append(f"only {changed} CHANGED-eligible rows; the CHANGED stratum needs {PER_STRATUM}")
    if terms != "verified":
        blocking.append(f"terms status is {terms}; Teja must verify the dataset terms allow this use")
    return {
        "file": p.name, "file_sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "rows": len(rows),
        "columns": columns, "fields_present": present, "usable_rows": usable,
        "non_iso_country_rows": non_iso, "slices": dict(sorted(slices.items())),
        "changed_eligible": changed, "changed_eligible_reason": changed_reason,
        "reference_date": reference_date.isoformat(), "terms_status": terms,
        "usable_for_option_a": not blocking, "blocking_reasons": blocking,
        "note": "Dry run: nothing saved, no label values reported.",
    }
