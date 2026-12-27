"""Deterministic grader. Reads labels; must never be imported by model-visible code.

Each primary field grades CORRECT, WRONG, ABSTAINED or UNGRADABLE. A company is verified only when
hq_city, hq_country and linkedin are all CORRECT. Confident-wrong = WRONG with confidence "high".
No LLM judge. The HQ alias table is built from dev only and must be frozen before pilot grading.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .iso3166 import ALPHA2
from .normalize import fold_text, normalize_linkedin
from .sources import DATA_DIR
from .truth import LabelRow
from .websnap import snapshot_corpus

ALIAS_PATH = DATA_DIR / "hq_aliases.json"
CORRECT, WRONG, ABSTAINED, UNGRADABLE = "CORRECT", "WRONG", "ABSTAINED", "UNGRADABLE"
FIELDS = ("hq_city", "hq_country", "linkedin")
CONFIDENCES = ("high", "medium", "low")
_LINKEDIN_IN_TEXT = re.compile(r"linkedin\.com/(?:company|school|showcase)/[^\s\"'<>)\]]+", re.IGNORECASE)


class AliasTableError(ValueError):
    """The alias table is malformed, or not frozen when it must be."""


@dataclass(frozen=True)
class AliasTable:
    cities: dict
    countries: dict
    frozen: bool
    sha256: str


def load_alias_table(path: str | Path | None = None) -> AliasTable:
    p = Path(path) if path else ALIAS_PATH
    raw = p.read_bytes()
    try:
        d = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise AliasTableError(f"alias table is not valid JSON: {exc}") from None
    if not isinstance(d.get("frozen"), bool):
        raise AliasTableError("alias table needs a boolean 'frozen'")
    cities, countries = d.get("cities", {}), d.get("countries", {})
    if not isinstance(cities, dict) or not isinstance(countries, dict):
        raise AliasTableError("cities and countries must be objects")
    for iso, table in cities.items():
        if iso not in ALPHA2 or not isinstance(table, dict):
            raise AliasTableError(f"cities key {iso!r} must be an ISO alpha-2 code mapping variants")
        for variant, canonical in table.items():
            if not isinstance(canonical, str) or variant != fold_text(variant) or canonical != fold_text(canonical) \
                    or not variant or not canonical:
                raise AliasTableError(f"city alias {variant!r} -> {canonical!r} must use folded text")
    for variant, iso in countries.items():
        if not isinstance(variant, str) or variant != variant.strip().upper() or not variant or iso not in ALPHA2:
            raise AliasTableError(f"country alias {variant!r} -> {iso!r} must map uppercase text to ISO alpha-2")
    return AliasTable(cities, countries, d["frozen"], hashlib.sha256(raw).hexdigest())


def require_frozen(table: AliasTable) -> None:
    if not table.frozen:
        raise AliasTableError("the HQ alias table is not frozen; build it on dev, set frozen=true, "
                              "then grade pilot")


def _blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _grade_city(answer: object, truth: LabelRow, aliases: AliasTable) -> str:
    if _blank(answer):
        return ABSTAINED
    if not isinstance(answer, str):
        return WRONG
    table = aliases.cities.get(truth.hq_country, {})
    canon = lambda text: table.get(fold_text(text), fold_text(text))
    return CORRECT if canon(answer) == canon(truth.hq_city) else WRONG


def _grade_country(answer: object, truth: LabelRow, aliases: AliasTable) -> str:
    if _blank(answer):
        return ABSTAINED
    if not isinstance(answer, str):
        return WRONG
    code = answer.strip().upper()
    code = aliases.countries.get(code, code)
    return CORRECT if code == truth.hq_country else WRONG


def _grade_linkedin(answer: object, truth: LabelRow) -> str:
    if _blank(answer):
        return ABSTAINED
    n = normalize_linkedin(answer)
    if n.kind != "company":
        return WRONG
    accepted = {truth.linkedin_slug, *truth.linkedin_alternate_slugs}
    if n.slug in accepted:
        return CORRECT
    if n.slug.isdigit() != truth.linkedin_slug.isdigit():
        return UNGRADABLE        # numeric page id vs vanity slug: cannot be compared without a lookup
    return WRONG


def grade_answer(answer: Mapping | None, truth: LabelRow, aliases: AliasTable, *, split: str) -> dict:
    """Grade one validated final answer. None means the trial produced no valid answer."""
    if split == "pilot":
        require_frozen(aliases)
    if answer is None or not isinstance(answer, Mapping):
        return {"status": "INVALID", "fields": {f: WRONG for f in FIELDS}, "verified": False,
                "confident_wrong": [], "confidence": None, "alias_table_sha256": aliases.sha256}
    confidence = answer.get("confidence") if answer.get("confidence") in CONFIDENCES else None
    fields = {
        "hq_city": _grade_city(answer.get("hq_city"), truth, aliases),
        "hq_country": _grade_country(answer.get("hq_country"), truth, aliases),
        "linkedin": _grade_linkedin(answer.get("linkedin_url"), truth),
    }
    return {
        "status": "GRADED",
        "fields": fields,
        "verified": all(v == CORRECT for v in fields.values()),
        "confident_wrong": [f for f in FIELDS if fields[f] == WRONG and confidence == "high"],
        "confidence": confidence,
        "alias_table_sha256": aliases.sha256,
    }


def answer_reachable(record: dict, truth: LabelRow) -> dict:
    """Does the correct answer appear anywhere in the company's web snapshot? Splits AGENT_WEB misses
    into "not found" and "found but ignored". Country is not computed (codes vs names), so 'all' uses
    city and LinkedIn."""
    text, urls = snapshot_corpus(record)
    folded = f" {fold_text(text)} "
    city = f" {fold_text(truth.hq_city)} " in folded
    slugs = set()
    for match in _LINKEDIN_IN_TEXT.findall(" ".join([text, *urls])):
        n = normalize_linkedin("https://www." + match)
        if n.kind == "company":
            slugs.add(n.slug)
    linkedin = bool(slugs & {truth.linkedin_slug, *truth.linkedin_alternate_slugs})
    return {"hq_city": city, "hq_country": None, "linkedin": linkedin, "all": city and linkedin}
