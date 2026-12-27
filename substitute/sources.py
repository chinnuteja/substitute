"""Where the frozen inputs live, their pinned hashes, and attribution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .schema import Snapshot, SnapshotError, parse_snapshot

REPO_ROOT = Path(__file__).resolve().parent.parent


def runs_root() -> Path:
    """Where run folders, recordings and the MOCK world live. SUBSTITUTE_RUNS_DIR overrides it (tests use a
    temporary folder so they never touch the real runs/)."""
    import os
    override = os.environ.get("SUBSTITUTE_RUNS_DIR")
    return Path(override) if override else REPO_ROOT / "runs"
DATA_DIR = REPO_ROOT / "data"
SNAPSHOT_PATH = DATA_DIR / "ob_v2.csv"
WITNESSES_PATH = DATA_DIR / "witnesses.json"

SNAPSHOT_ID = "openbenchmarks-company-enrichment-v2@2026-12-15"
EXPECTED_SHA256 = "14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f"
SOURCE_URL = "https://openbenchmarks.com/company-enrichment"
LICENSE = "CC BY 4.0"
ATTRIBUTION = ("Aggregates from Openbenchmarks company enrichment V2 (released 2026-12-15), "
               "CC BY 4.0, renamed and reduced to a compact selection. Not an endorsement.")

DISPLAY_NAMES = {
    "apollo": "Apollo",
    "companyenrich": "CompanyEnrich",
    "exa_deep": "Exa Deep",
    "firecrawl_agent": "Firecrawl Agent",
    "nimble_agents_medium": "Nimble Agents (medium)",
    "nimble_standard": "Nimble Standard",
    "parallel_core": "Parallel Core",
    "parallel_pro": "Parallel Pro",
    "people_data_labs": "People Data Labs",
    "predictleads": "PredictLeads",
    "seltz_companies": "Seltz Companies",
    "seltz_web": "Seltz Web",
    "zoominfo": "ZoomInfo",
    "SKIP": "SKIP (buy nothing)",
}


STUDY_PATH = DATA_DIR / "study.json"

# Context only (data/SOURCE.md): read from the live V2 page on 2026-12-17. Not a study arm.
MODEL_ONLY_BASELINE = {
    "model": "GPT-6.3 Astra",
    "overall_pct_tenths": 490,
    "scope": "share of checked fields correct on the same 873 companies, no search, not ranked on the board",
    "source_url": SOURCE_URL,
    "read_on": "2026-12-17",
}


def load_study_config() -> dict:
    with open(STUDY_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def display_name(setup_id: str) -> str:
    return DISPLAY_NAMES.get(setup_id, setup_id)


def load_snapshot(path: str | Path | None = None,
                  expected_sha256: str | None = EXPECTED_SHA256) -> Snapshot:
    p = Path(path) if path is not None else SNAPSHOT_PATH
    try:
        data = p.read_bytes()
    except OSError as exc:
        raise SnapshotError(f"cannot read snapshot {p.name}: {exc.strerror}") from None
    digest = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise SnapshotError(
            f"snapshot SHA-256 {digest} does not match the frozen value {expected_sha256}. "
            "Compare the file bytes with the CSV block in SUBSTITUTE_7_DAY_BUILD.md section 03 "
            "(UTF-8, no BOM, LF, one trailing newline) before touching any expectation.")
    return parse_snapshot(data)


def load_curated_witnesses() -> dict:
    with open(WITNESSES_PATH, encoding="utf-8") as fh:
        return json.load(fh)
