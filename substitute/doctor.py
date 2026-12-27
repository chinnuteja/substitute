"""Environment report: versions, available modes, credential presence (never values)."""
from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request

from . import __version__
from .schema import SnapshotError
from .sources import EXPECTED_SHA256, REPO_ROOT, load_snapshot

# Names only. Values are never read beyond a truthiness check and never printed.
CREDENTIAL_NAMES = ("ANTHROPIC_API_KEY", "APOLLO_API_KEY", "COMPANYENRICH_API_KEY", "BRAVE_SEARCH_API_KEY",
                    "SERPER_API_KEY", "GEMINI_API_KEY")
MODEL_SETTING_NAMES = ("LOCAL_MODEL", "STUDY_MODEL", "MODEL_PREV", "MODEL_CURR")
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"   # loopback only, never a remote host


def _git() -> dict:
    exe = shutil.which("git")
    if not exe:
        return {"available": False, "repository": False}
    try:
        version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        version = "unknown"
    return {"available": True, "version": version, "repository": (REPO_ROOT / ".git").exists()}


def _ollama(offline: bool) -> dict:
    info = {"binary_on_path": bool(shutil.which("ollama")), "loopback": "not checked (--offline)",
            "models": []}
    if offline:
        return info
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=1.5) as resp:   # noqa: S310 (fixed loopback URL)
            body = json.loads(resp.read(1_000_000).decode("utf-8"))
        info["loopback"] = "reachable"
        info["models"] = sorted(str(m.get("name", ""))[:120] for m in body.get("models", []))[:50]
    except Exception:  # unreachable, refused, timeout or junk: all mean "not available"
        info["loopback"] = "unreachable"
    return info


def run_doctor(offline: bool = False) -> dict:
    py_ok = sys.version_info >= (3, 11)
    try:
        snap = load_snapshot()
        snapshot = {"status": "OK", "sha256": snap.sha256, "setups": len(snap.setups), "n": snap.n}
    except SnapshotError as exc:
        snapshot = {"status": "PROBLEM", "sha256_expected": EXPECTED_SHA256, "error": str(exc)}
    creds = {name: ("present" if os.environ.get(name) else "absent") for name in CREDENTIAL_NAMES}
    settings = {name: ("set" if os.environ.get(name) else "unset") for name in MODEL_SETTING_NAMES}
    ollama = _ollama(offline)
    labels = (REPO_ROOT / "truth" / "labels.csv").exists()     # existence only; doctor never opens it
    report = {
        "substitute": __version__,
        "python": {"version": platform.python_version(), "ok": py_ok, "required": ">=3.11"},
        "platform": f"{platform.system()} {platform.release()}",
        "snapshot": snapshot,
        "git": _git(),
        "browser_automation": {"playwright_installed": importlib.util.find_spec("playwright") is not None,
                               "node_on_path": bool(shutil.which("node")),
                               "note": "optional; manual browser checks remain valid"},
        "ollama": ollama,
        "credentials": creds,
        "model_settings": settings,
        "commands_implemented": ["doctor", "decide", "explain", "grid", "race", "truth", "record", "websnap", "run",
                                 "replay", "grade", "plan", "audit", "designate", "baselines", "listings", "analyze",
                                 "export", "reproduce"],
        "modes": {
            "offline_decision_engine": "available",
            "race_table": "available (derived from the public snapshot)",
            "labels": "Option B, human-labeled; truth/labels.csv " + ("present" if labels else "absent")
                      + " (contents never read by doctor)",
            "vendor_recording": "dry run available; live blocked until --allow-paid with approved caps; "
                                + ", ".join(f"{k}={creds[k]}" for k in ("APOLLO_API_KEY", "COMPANYENRICH_API_KEY")),
            "web_snapshot": "dry run available; live blocked until --allow-paid with approved caps; provider serper "
                            "(D26), SERPER_API_KEY=" + creds["SERPER_API_KEY"] + "; brave also supported, "
                            "BRAVE_SEARCH_API_KEY=" + creds["BRAVE_SEARCH_API_KEY"],
            "mock_agent": "available on the MOCK world (SIMULATED data, watermarked; never a measurement)",
            "manual_agent": "available (export prompts, import replies; needs a split manifest or --mock-world)",
            "ollama_agent": "available (loopback only, free); local server " + ollama["loopback"],
            "gemini_agent": "available on the Gemini API free tier (no charge; list-price equivalent recorded); "
                            "GEMINI_API_KEY=" + creds["GEMINI_API_KEY"],
            "hosted_agent": "dry run available; live blocked until --allow-paid, prices with a source and approved "
                            "caps; ANTHROPIC_API_KEY=" + creds["ANTHROPIC_API_KEY"],
        },
        "spend_caps_micro_usd": {"vendor_recording": 0, "web_snapshot": 0, "inference": 0},
    }
    report["status"] = "OK" if py_ok and snapshot["status"] == "OK" else "PROBLEM"
    return report
