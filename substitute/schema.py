"""Typed records and strict validation for the frozen aggregate snapshot.

Every number used in a decision is an integer: counts, milliseconds, cents.
The published overall percentage is kept as integer tenths, for display only;
counts are never derived from percentages.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

SCHEMA_VERSION = 1
COHORT_N = 873
FOUNDED_CHECKED_N = 871

HEADER = ("id", "median_ms", "batch_cents", "partial_price", "overall_pct",
          "hq", "industry", "employees", "founded", "linkedin")
COUNT_FIELDS = ("hq", "industry", "employees", "founded", "linkedin")
SUPPORTED_FIELDS = ("hq", "industry", "employees", "linkedin")   # founded: different denominator
FIELD_LABELS = {
    "hq": "HQ (city and country)",
    "industry": "industry",
    "employees": "employee band",
    "linkedin": "LinkedIn company page",
    "founded": "founding year",
}

_ID_RE = re.compile(r"[a-z0-9][a-z0-9_]{0,63}")
_UINT_RE = re.compile(r"0|[1-9][0-9]{0,9}")
_PCT_RE = re.compile(r"(0|[1-9][0-9]{0,2})\.([0-9])")


class SnapshotError(ValueError):
    """The snapshot bytes do not match the frozen contract."""


@dataclass(frozen=True)
class Setup:
    id: str
    median_ms: int
    batch_cents: int
    partial_price: bool
    overall_pct_tenths: int
    counts: Mapping[str, int]


@dataclass(frozen=True)
class Snapshot:
    setups: tuple[Setup, ...]
    n: int
    sha256: str

    def get(self, setup_id: str) -> Setup:
        for s in self.setups:
            if s.id == setup_id:
                return s
        raise KeyError(setup_id)

    def reversed(self) -> "Snapshot":
        return Snapshot(tuple(reversed(self.setups)), self.n, self.sha256)


def _uint(value: str, line: int, column: str, maximum: int | None = None) -> int:
    if not _UINT_RE.fullmatch(value):
        raise SnapshotError(f"line {line}: {column} must be a non-negative integer without "
                            f"sign, decimals or padding, got {value!r}")
    number = int(value)
    if maximum is not None and number > maximum:
        raise SnapshotError(f"line {line}: {column}={number} exceeds its checked denominator {maximum}")
    return number


def parse_snapshot(data: bytes, n: int = COHORT_N) -> Snapshot:
    """Parse and validate snapshot bytes. Raises SnapshotError with a readable message."""
    if not data:
        raise SnapshotError("snapshot is empty")
    if data.startswith(b"\xef\xbb\xbf"):
        raise SnapshotError("snapshot starts with a UTF-8 BOM; the frozen file has none")
    if b"\r" in data:
        raise SnapshotError("snapshot contains CR characters; the frozen file uses LF line endings")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SnapshotError(f"snapshot is not valid UTF-8 ({exc.reason})") from None
    if not text.endswith("\n") or text.endswith("\n\n"):
        raise SnapshotError("snapshot must end with exactly one trailing newline")

    rows = list(csv.reader(text[:-1].split("\n"), strict=True))
    if tuple(rows[0]) != HEADER:
        raise SnapshotError(f"header mismatch: expected {','.join(HEADER)}")
    if len(rows) < 2:
        raise SnapshotError("snapshot has a header but no setups")

    setups: list[Setup] = []
    seen: set[str] = set()
    for line, row in enumerate(rows[1:], start=2):
        if len(row) != len(HEADER):
            raise SnapshotError(f"line {line}: expected {len(HEADER)} columns, got {len(row)}")
        rec = dict(zip(HEADER, row))
        sid = rec["id"]
        if not _ID_RE.fullmatch(sid):
            raise SnapshotError(f"line {line}: id {sid!r} must be lowercase letters, digits or _")
        if sid in seen:
            raise SnapshotError(f"line {line}: duplicate setup id {sid!r}")
        seen.add(sid)
        if rec["partial_price"] not in ("0", "1"):
            raise SnapshotError(f"line {line}: partial_price must be 0 or 1, got {rec['partial_price']!r}")
        pct = _PCT_RE.fullmatch(rec["overall_pct"])
        if not pct:
            raise SnapshotError(f"line {line}: overall_pct must look like 88.5, got {rec['overall_pct']!r}")
        tenths = int(pct.group(1)) * 10 + int(pct.group(2))
        if tenths > 1000:
            raise SnapshotError(f"line {line}: overall_pct {rec['overall_pct']} exceeds 100.0")
        counts = {f: _uint(rec[f], line, f, FOUNDED_CHECKED_N if f == "founded" else n)
                  for f in COUNT_FIELDS}
        setups.append(Setup(
            id=sid,
            median_ms=_uint(rec["median_ms"], line, "median_ms"),
            batch_cents=_uint(rec["batch_cents"], line, "batch_cents"),
            partial_price=rec["partial_price"] == "1",
            overall_pct_tenths=tenths,
            counts=MappingProxyType(counts),
        ))
    return Snapshot(tuple(setups), n, hashlib.sha256(data).hexdigest())


def canonical_json(obj: Any) -> str:
    """Sorted keys, ASCII, two-space indent, one trailing newline. Stable bytes for hashing."""
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def canonical_sha256(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("ascii")).hexdigest()
