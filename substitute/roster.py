"""The study roster: company ids, names, domains, strata and splits. Never labels.

`truth split` writes the split manifest; everything model-visible reads companies from here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .schema import canonical_sha256
from .sources import REPO_ROOT

SPLIT_MANIFEST_PATH = REPO_ROOT / "runs" / "study" / "split.json"
PLANNED_SIZES = {"dev": 20, "pilot": 40}
ROSTER_KEYS = {"company_id", "split", "stratum", "name", "domain"}


class RosterError(ValueError):
    """The split manifest is missing pieces or has been edited."""


@dataclass(frozen=True)
class Company:
    company_id: str
    split: str
    stratum: str
    name: str
    domain: str


def load_roster(path: str | Path | None = None) -> list[Company] | None:
    """All companies from the split manifest, or None when no manifest exists yet."""
    p = Path(path) if path else SPLIT_MANIFEST_PATH
    if not p.exists():
        return None
    try:
        manifest = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RosterError(f"cannot read split manifest {p.name}: {exc}") from None
    if manifest.get("kind") != "split_manifest" or not isinstance(manifest.get("roster"), list):
        raise RosterError("not a split manifest")
    if canonical_sha256(manifest["roster"]) != manifest.get("roster_sha256"):
        raise RosterError("roster hash mismatch: the split manifest was edited; rerun the split")
    companies = []
    for r in manifest["roster"]:
        if set(r) != ROSTER_KEYS:
            raise RosterError("roster rows must have exactly company_id, split, stratum, name, domain")
        companies.append(Company(**r))
    return companies


def companies_for(split: str, path: str | Path | None = None) -> list[Company] | None:
    roster = load_roster(path)
    if roster is None:
        return None
    return [c for c in roster if c.split == split]
