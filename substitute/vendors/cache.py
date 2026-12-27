"""Record once, replay forever: one canonical JSON file per (vendor, endpoint, API version, domain).

An entry is never overwritten, so a response is never re-recorded to obtain a better answer. Failures
are stored and replayed as failures. A pending marker is written before a request and removed after the
response is persisted; a leftover marker means the request may have been billed and needs manual
reconciliation before anything else is sent for that company.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..fsutil import write_atomic
from ..schema import canonical_json
from ..sources import REPO_ROOT
from .base import validate_mapped

MODES = ("mock", "measured")
DEFAULT_ROOT = REPO_ROOT / "runs" / "vendor_cache"
DEFAULT_RAW_ROOT = REPO_ROOT / "runs" / "vendor_raw"
_KEY = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"[a-z0-9_]{1,64}")


class AlreadyRecorded(RuntimeError):
    """This response exists. Recording again could only fish for a better answer."""


class SimulationGuardError(RuntimeError):
    """Simulated data may only be used in mock mode."""


def check_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")


class VendorStore:
    def __init__(self, root: Path | None = None, raw_root: Path | None = None):
        self.root = Path(root or DEFAULT_ROOT)
        self.raw_root = Path(raw_root or DEFAULT_RAW_ROOT)

    def _check(self, vendor_id: str, key: str) -> None:
        if not _ID.fullmatch(vendor_id) or not _KEY.fullmatch(key):
            raise ValueError("bad vendor id or cache key")

    def entry_path(self, vendor_id: str, key: str) -> Path:
        self._check(vendor_id, key)
        return self.root / vendor_id / f"{key}.json"

    def _pending_path(self, vendor_id: str, key: str) -> Path:
        self._check(vendor_id, key)
        return self.root / vendor_id / f"{key}.pending"

    def has(self, vendor_id: str, key: str) -> bool:
        return self.entry_path(vendor_id, key).exists()

    def put(self, entry: dict, raw: bytes) -> None:
        vendor_id, key = entry["vendor_id"], entry["key"]
        path = self.entry_path(vendor_id, key)
        if path.exists():
            raise AlreadyRecorded(f"{vendor_id}/{key[:12]} is already recorded")
        validate_mapped(entry["mapped"])
        write_atomic(self.raw_root / vendor_id / f"{key}.json", raw)
        write_atomic(path, canonical_json(entry).encode("ascii"))

    def load(self, vendor_id: str, key: str) -> dict:
        return json.loads(self.entry_path(vendor_id, key).read_text(encoding="ascii"))

    def replay(self, vendor_id: str, key: str, mode: str) -> dict:
        check_mode(mode)
        entry = self.load(vendor_id, key)
        if entry.get("provenance") != "recorded" and mode != "mock":
            raise SimulationGuardError(f"{vendor_id} entry is {entry.get('provenance')!r}; only mock runs may use it")
        return validate_mapped(entry["mapped"])

    def mark_pending(self, vendor_id: str, key: str, info: dict) -> None:
        write_atomic(self._pending_path(vendor_id, key), canonical_json(info).encode("ascii"))

    def clear_pending(self, vendor_id: str, key: str) -> None:
        self._pending_path(vendor_id, key).unlink(missing_ok=True)

    def pending_keys(self, vendor_id: str) -> list[str]:
        d = self.root / vendor_id
        return sorted(p.stem for p in d.glob("*.pending")) if d.exists() else []

    def count(self, vendor_id: str) -> int:
        d = self.root / vendor_id
        return sum(1 for p in d.glob("*.json") if _KEY.fullmatch(p.stem)) if d.exists() else 0

    def cache_hash(self, vendor_id: str) -> str:
        d = self.root / vendor_id
        lines = []
        if d.exists():
            for p in sorted(d.glob("*.json")):
                if _KEY.fullmatch(p.stem):
                    lines.append(f"{p.stem} {hashlib.sha256(p.read_bytes()).hexdigest()}")
        return hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()
