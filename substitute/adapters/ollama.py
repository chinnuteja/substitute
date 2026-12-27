"""Local Ollama adapter: POST http://127.0.0.1:11434/api/chat on loopback only. Free: cost is known zero."""
from __future__ import annotations

import json
import urllib.parse

from .base import ModelAdapter, ModelReply, TrialView
from .http import JsonPoster, status_error

DEFAULT_URL = "http://127.0.0.1:11434/api/chat"
SCHEMA_MODES = ("schema", "json", "none")


class OllamaAdapter(ModelAdapter):
    kind = "ollama"

    def __init__(self, model_id: str, *, url: str = DEFAULT_URL, transport=None, seed: int = 1729,
                 num_predict: int = 512, timeout_s: int = 300, schema_mode: str = "schema"):
        if not model_id:
            raise ValueError("pass --model with the local model name (for example from `ollama list`)")
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "http" or parts.hostname not in ("127.0.0.1", "localhost", "::1") \
                or parts.path != "/api/chat":
            raise ValueError("the Ollama adapter only talks to http://127.0.0.1:<port>/api/chat (loopback)")
        if schema_mode not in SCHEMA_MODES:
            raise ValueError(f"schema mode must be one of {SCHEMA_MODES}")
        super().__init__(model_id=model_id)
        self.url, self.transport = url, transport or JsonPoster()
        self.seed, self.num_predict, self.timeout_s, self.schema_mode = seed, num_predict, timeout_s, schema_mode

    def describe(self) -> dict:
        return {**super().describe(), "endpoint": self.url, "schema_mode": self.schema_mode,
                "sampling": {"temperature": 0, "seed": self.seed, "num_predict": self.num_predict}}

    def request_body(self, messages: list[dict], schema: dict) -> dict:
        body = {"model": self.model_id, "messages": messages, "stream": False,
                "options": {"temperature": 0, "seed": self.seed, "num_predict": self.num_predict}}
        if self.schema_mode == "schema":
            body["format"] = schema
        elif self.schema_mode == "json":
            body["format"] = "json"
        return body

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        body = json.dumps(self.request_body(messages, schema)).encode("utf-8")
        r = self.transport(self.url, {"content-type": "application/json"}, body, self.timeout_s)
        err = status_error(r)
        if err:
            return ModelReply(None, r.latency_ms, cost_micro_usd=0, cost_source="local", error=err,
                              detail={"http_status": r.status})
        try:
            data = json.loads(r.body.decode("utf-8"))
            text = data["message"]["content"]
            if not isinstance(text, str):
                raise TypeError
        except (ValueError, KeyError, TypeError, UnicodeDecodeError):
            return ModelReply(None, r.latency_ms, cost_micro_usd=0, cost_source="local", error="bad_response")
        intok, outtok = data.get("prompt_eval_count"), data.get("eval_count")
        return ModelReply(text, r.latency_ms,
                          input_tokens=intok if isinstance(intok, int) else None,
                          output_tokens=outtok if isinstance(outtok, int) else None,
                          cost_micro_usd=0, cost_source="local", stop_reason=data.get("done_reason"),
                          detail={"model_digest_reported": data.get("model")})
