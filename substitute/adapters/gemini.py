"""Hosted adapter for the Gemini API (POST .../v1beta/models/{model}:generateContent), standard library only.

Used on the Gemini API free tier (decision D26): requests are free of charge, so the adapter is not `billed` and
every reply records cost 0 with that source. It also records a list-price equivalent (tokens x the paid list price
supplied with its source), which the analysis uses for cost per verified record, so a free tier never makes
inference look free to a buyer.

Deliberate choices for measurement:
- Sampling pinned: temperature 1.0 (Google's recommended value for Gemini 3-generation models; lower values can
  loop) and seed 1729, recorded in the manifest. Thinking settings are left at the model default and the
  thinking-token count is recorded.
- Structured output: responseMimeType application/json plus the action schema as responseJsonSchema
  (`schema_mode="schema"`), or JSON mode only (`"json"`), or neither (`"none"`). The parser is the same either way.
- No model fallback. A blocked prompt or a safety stop is recorded as a refusal of the pinned model.
- Rate limits: a 429 or 503 means the request was rejected or never served, so it is not a model outcome. The adapter
  waits (the server's retry delay, else exponential backoff) and resends the same request, up to `max_retries`
  times, and records how many waits it took. A per-day quota raises QuotaExhausted, which stops the run cleanly;
  the run resumes from the next unfinished cell on a later day.
- Pacing: at most `rpm` requests per minute from this process.
- The key is read from the environment by the CLI, sent only in the x-goog-api-key header, never recorded.
"""
from __future__ import annotations

import json
import re
import time

from ..budget import ceil_div
from .base import ModelAdapter, ModelReply, QuotaExhausted, TrialView
from .http import JsonPoster

BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
KEY_ENV = "GEMINI_API_KEY"
SCHEMA_MODES = ("schema", "json", "none")
REFUSAL_FINISH = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION", "IMAGE_SAFETY"}
_MODEL = re.compile(r"^[a-z0-9][a-z0-9.\-]{1,80}$")
_DELAY = re.compile(r"^(\d+(?:\.\d+)?)s$")


class GeminiAdapter(ModelAdapter):
    kind = "hosted"
    billed = False

    def __init__(self, model_id: str, *, api_key: str, list_price_in_micro_per_mtok: int | None = None,
                 list_price_out_micro_per_mtok: int | None = None, price_source: str | None = None,
                 max_tokens: int = 4096, schema_mode: str = "schema", rpm: int = 10, max_retries: int = 8,
                 transport=None, timeout_s: int = 180, sleep=time.sleep, clock=time.monotonic):
        if not model_id or not _MODEL.match(model_id):
            raise ValueError("pass --model with a Gemini model id such as gemini-3.1-flash-lite")
        if not api_key:
            raise ValueError("no API key")
        if schema_mode not in SCHEMA_MODES:
            raise ValueError(f"schema mode must be one of {SCHEMA_MODES}")
        if rpm < 1:
            raise ValueError("--rpm must be at least 1")
        super().__init__(model_id=model_id)
        self._key = api_key
        self.p_in, self.p_out, self.price_source = list_price_in_micro_per_mtok, list_price_out_micro_per_mtok, \
            price_source
        self.max_tokens, self.schema_mode, self.rpm, self.max_retries = max_tokens, schema_mode, rpm, max_retries
        self.transport, self.timeout_s = transport or JsonPoster(), timeout_s
        self._sleep, self._clock, self._last = sleep, clock, None

    @property
    def endpoint(self) -> str:
        return f"{BASE}{self.model_id}:generateContent"

    def describe(self) -> dict:
        return {**super().describe(), "endpoint": self.endpoint, "client": "urllib", "tier": "free",
                "max_output_tokens": self.max_tokens, "schema_mode": self.schema_mode,
                "sampling": {"temperature": 1.0, "seed": 1729, "thinking": "model default (thought tokens recorded)"},
                "rate_limit": {"rpm": self.rpm, "max_retries": self.max_retries},
                "list_price_in_micro_usd_per_mtok": self.p_in, "list_price_out_micro_usd_per_mtok": self.p_out,
                "list_price_source": self.price_source}

    def list_cost(self, input_tokens: int, output_tokens: int) -> int | None:
        if self.p_in is None or self.p_out is None:
            return None
        return ceil_div(input_tokens * self.p_in + output_tokens * self.p_out, 1_000_000)

    def request_body(self, messages: list[dict], schema: dict) -> dict:
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages]
        gen = {"temperature": 1.0, "seed": 1729, "maxOutputTokens": self.max_tokens, "candidateCount": 1}
        if self.schema_mode in ("schema", "json"):
            gen["responseMimeType"] = "application/json"
        if self.schema_mode == "schema":
            gen["responseJsonSchema"] = schema
        return {"contents": contents, "generationConfig": gen}

    def _pace(self) -> None:
        gap = 60.0 / self.rpm
        if self._last is not None:
            wait = self._last + gap - self._clock()
            if wait > 0:
                self._sleep(wait)
        self._last = self._clock()

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        headers = {"content-type": "application/json", "x-goog-api-key": self._key}
        body = json.dumps(self.request_body(messages, schema)).encode("utf-8")
        waits, waited_s = 0, 0.0
        while True:
            self._pace()
            r = self.transport(self.endpoint, headers, body, self.timeout_s)
            retryable = r.error == "timeout" or r.error == "transport" or r.status in (429, 500, 503, 504)
            if not retryable:
                break
            info = _error_info(r.body)
            if r.status == 429 and info["per_day"]:
                raise QuotaExhausted(f"Gemini daily quota reached for {self.model_id} ({info['quota_id']}); "
                                     "resume the run after the quota resets (midnight Pacific)")
            if waits >= self.max_retries:
                break
            delay = info["retry_s"] if info["retry_s"] is not None else min(120.0, 5.0 * (2 ** waits))
            delay = min(max(delay, 1.0), 300.0)
            self._sleep(delay)
            waits += 1
            waited_s += delay
        detail = {"http_status": r.status, "rate_limit_waits": waits, "rate_limit_wait_ms": int(waited_s * 1000)}
        if r.error:
            return ModelReply(None, r.latency_ms, error=r.error, detail=detail, cost_micro_usd=0,
                              cost_source="Gemini API free tier: no charge")
        if r.status != 200:
            detail["api_error"] = _error_info(r.body)["message"]
            err = "rate_limited" if r.status == 429 else "server_error" if r.status and r.status >= 500 \
                else "bad_response"
            return ModelReply(None, r.latency_ms, error=err, detail=detail, cost_micro_usd=0,
                              cost_source="not billed: request rejected")
        try:
            data = json.loads(r.body.decode("utf-8"))
            usage = data.get("usageMetadata") or {}
            intok = int(usage.get("promptTokenCount") or 0)
            thoughts = int(usage.get("thoughtsTokenCount") or 0)
            outtok = int(usage.get("candidatesTokenCount") or 0) + thoughts
            block = (data.get("promptFeedback") or {}).get("blockReason")
            cands = data.get("candidates") or []
            cand = cands[0] if cands else {}
            finish = cand.get("finishReason")
            parts = (cand.get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought"))
        except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
            return ModelReply(None, r.latency_ms, error="bad_response", detail=detail, cost_micro_usd=0,
                              cost_source="Gemini API free tier: no charge")
        detail.update({"served_model": data.get("modelVersion"), "response_id": data.get("responseId"),
                       "thought_tokens": thoughts, "list_price_equivalent_micro_usd": self.list_cost(intok, outtok),
                       "list_price_source": self.price_source})
        source = "Gemini API free tier: no charge (pricing page, read 2026-12-20)"
        if block or finish in REFUSAL_FINISH or (not cands):
            detail["block_reason"] = block or finish or "no candidates"
            return ModelReply(None, r.latency_ms, intok, outtok, 0, source, error="refusal",
                              stop_reason=block or finish, detail=detail)
        return ModelReply(text, r.latency_ms, intok, outtok, 0, source, stop_reason=finish, detail=detail)


def _error_info(body: bytes) -> dict:
    out = {"message": None, "retry_s": None, "per_day": False, "quota_id": None}
    try:
        err = json.loads(body.decode("utf-8")).get("error") or {}
    except (ValueError, AttributeError, UnicodeDecodeError):
        return out
    msg = err.get("message")
    out["message"] = msg[:300] if isinstance(msg, str) else None
    for d in err.get("details") or []:
        if not isinstance(d, dict):
            continue
        if str(d.get("@type", "")).endswith("RetryInfo"):
            m = _DELAY.match(str(d.get("retryDelay", "")))
            if m:
                out["retry_s"] = float(m.group(1))
        if str(d.get("@type", "")).endswith("QuotaFailure"):
            for v in d.get("violations") or []:
                qid = str((v or {}).get("quotaId", ""))
                if "PerDay" in qid:
                    out["per_day"], out["quota_id"] = True, qid
    return out
