"""Manual mode: export prompts for a person to run elsewhere, import replies verbatim.

The export carries opaque trial ids, turns and the conversation only; no scoring material. Replies are imported
as written: a reply for a (trial, turn) can be added once and never revised (plan 4.0 Day 3 step 4).
"""
from __future__ import annotations

import json
from pathlib import Path

from ..fsutil import write_atomic
from ..protocol import MAX_RESPONSE_CHARS
from ..schema import canonical_json
from .base import AwaitingManual, ModelAdapter, ModelReply, TrialView


class ManualImportError(ValueError):
    """The reply file is malformed or tries to revise an imported reply."""


def _key(trial_id: str, turn: int) -> str:
    return f"{trial_id}#{turn}"


class ManualAdapter(ModelAdapter):
    kind = "manual"

    def __init__(self, run_dir: Path, model_id: str = "undeclared"):
        super().__init__(model_id=model_id)
        self.dir = Path(run_dir) / "manual"
        self.replies = load_replies(self.dir)
        self.pending: list[dict] = []

    def describe(self) -> dict:
        return {**super().describe(), "sampling": "set by the person running the model; not recorded"}

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        text = self.replies.get(_key(view.trial_id, view.turn))
        if text is None:
            self.pending.append({"trial_id": view.trial_id, "turn": view.turn, "messages": messages,
                                 "reply_format": "one JSON action, as the conversation describes"})
            raise AwaitingManual(view.trial_id)
        return ModelReply(text, latency_ms=0, cost_micro_usd=None, cost_source="manual: not metered",
                          stop_reason="manual")

    def write_pending(self) -> Path:
        path = self.dir / "pending.jsonl"
        lines = "".join(json.dumps(p, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
                        for p in self.pending)
        write_atomic(path, lines.encode("utf-8"))
        return path


def load_replies(manual_dir: Path) -> dict:
    p = Path(manual_dir) / "replies.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def import_replies(run_dir: Path, source: Path) -> dict:
    """Merge a JSONL file of {"trial_id","turn","text"} lines. Returns counts. Never revises a stored reply."""
    manual_dir = Path(run_dir) / "manual"
    stored = load_replies(manual_dir)
    added = unchanged = 0
    try:
        lines = Path(source).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise ManualImportError(f"cannot read reply file: {exc}") from None
    for n, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            raise ManualImportError(f"line {n}: not JSON") from None
        if not isinstance(obj, dict) or set(obj) != {"trial_id", "turn", "text"} \
                or not isinstance(obj["trial_id"], str) or not isinstance(obj["turn"], int) \
                or isinstance(obj["turn"], bool) or not isinstance(obj["text"], str):
            raise ManualImportError(f"line {n}: needs exactly trial_id (string), turn (integer) and text (string)")
        if len(obj["text"]) > MAX_RESPONSE_CHARS * 2:
            raise ManualImportError(f"line {n}: reply is implausibly long")
        k = _key(obj["trial_id"], obj["turn"])
        if k in stored:
            if stored[k] != obj["text"]:
                raise ManualImportError(f"line {n}: a reply for {k} was already imported; replies are never revised")
            unchanged += 1
            continue
        stored[k] = obj["text"]
        added += 1
    write_atomic(manual_dir / "replies.json", canonical_json(stored).encode("utf-8"))
    return {"added": added, "unchanged": unchanged, "total": len(stored)}
