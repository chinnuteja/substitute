"""Load study API keys from a local `.env` file into the process environment (standard library only).

Keys still reach the code only through environment variables: this fills os.environ before a command runs.
- Only the names in KEY_NAMES are read; any other line is ignored.
- A variable already set in the environment is never overridden.
- Values are never printed, logged or recorded. `.env` is gitignored.
- SUBSTITUTE_NO_DOTENV=1 turns it off (the CLI tests set it so a developer's keys never change a test).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from .sources import REPO_ROOT

KEY_NAMES = ("APOLLO_API_KEY", "COMPANYENRICH_API_KEY", "SERPER_API_KEY", "GEMINI_API_KEY", "BRAVE_SEARCH_API_KEY",
             "ANTHROPIC_API_KEY")
_LINE = re.compile(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


def load_dotenv(path: Path | None = None, environ=None) -> list[str]:
    """Returns the names loaded (never the values)."""
    env = os.environ if environ is None else environ
    if env.get("SUBSTITUTE_NO_DOTENV") == "1":
        return []
    p = Path(path or REPO_ROOT / ".env")
    if not p.is_file():
        return []
    loaded = []
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _LINE.match(line)
        if not m or m.group(1) not in KEY_NAMES:
            continue
        name, value = m.group(1), m.group(2)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value and not env.get(name):
            env[name] = value
            loaded.append(name)
    return loaded
