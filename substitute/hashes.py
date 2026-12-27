"""Fingerprints shared by the runner and the plan. Model-visible; reads code files and protocol constants only."""
from __future__ import annotations

import hashlib
from pathlib import Path

from .prompts import TOOL_RESULT_PREFIX
from .protocol import LIMITS, action_schema
from .schema import canonical_sha256


# Post-run presentation only: they read finished events, grades and summaries and never shape a trial, so editing
# them must not make a frozen plan stale (D28). Each summary and report records its own hash of these files.
PRESENTATION_MODULES = ("analysis.py", "render.py", "report.py", "card.py", "export.py", "cli_plan.py", "doctor.py")


def _hash_files(paths, pkg: Path) -> str:
    lines = [f"{p.relative_to(pkg).as_posix()} {hashlib.sha256(p.read_bytes()).hexdigest()}" for p in paths]
    return hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()


def code_fingerprint() -> str:
    """SHA-256 over every substitute/**/*.py file that can shape a trial (path and content hash): everything except
    the top-level presentation modules in PRESENTATION_MODULES."""
    pkg = Path(__file__).resolve().parent
    return _hash_files([p for p in sorted(pkg.rglob("*.py")) if p.relative_to(pkg).as_posix() not in PRESENTATION_MODULES],
                       pkg)


def presentation_fingerprint() -> str:
    pkg = Path(__file__).resolve().parent
    return _hash_files([pkg / n for n in PRESENTATION_MODULES if (pkg / n).exists()], pkg)


def protocol_sha256() -> str:
    return canonical_sha256({"limits": {a: [l.max_responses, l.max_calls, [list(t) for t in l.per_tool]]
                                        for a, l in LIMITS.items()},
                             "schemas": {a: action_schema(l.tools) for a, l in LIMITS.items()},
                             "tool_result_prefix": TOOL_RESULT_PREFIX})
