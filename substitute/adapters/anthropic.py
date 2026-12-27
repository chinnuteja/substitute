"""Optional hosted adapter for the Anthropic Messages API (POST /v1/messages), standard library only.

Raw HTTP rather than the official SDK because the project is standard-library only (decision D22). Shape per the
current API reference (checked 2026-12-18): headers x-api-key and anthropic-version 2026-10-21; JSON output via
output_config.format = {"type": "json_schema", "schema": ...}; no sampling parameters (this API version rejects
temperature/top_p/top_k); stop_reason "refusal" is checked before content is read.

Deliberate choices for measurement:
- No server-side model fallback: a fallback would silently swap the evaluated model. A refusal is recorded as a
  measured failure of the pinned model.
- No retries. A 429/5xx is an infrastructure error; a timeout or dropped connection may have been billed and is
  marked uncertain by the runner.
- Prices are never hard-coded: the caller passes input and output prices (micro-USD per million tokens) read
  from the vendor's pricing page, with their source. The key is read from the environment by the CLI, passed in,
  and never recorded or printed.
"""
from __future__ import annotations

import json

from ..budget import ceil_div
from .base import ModelAdapter, ModelReply, TrialView
from .http import JsonPoster, status_error

ENDPOINT = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
KEY_ENV = "ANTHROPIC_API_KEY"
EFFORTS = ("low", "medium", "high", "xhigh", "max")


class AnthropicAdapter(ModelAdapter):
    kind = "hosted"
    billed = True

    def __init__(self, model_id: str, *, api_key: str, price_in_micro_per_mtok: int,
                 price_out_micro_per_mtok: int, price_source: str, max_tokens: int = 2048,
                 effort: str | None = None, structured: bool = True, transport=None, timeout_s: int = 300):
        if not model_id:
            raise ValueError("pass --model with the pinned model id")
        if not api_key:
            raise ValueError("no API key")
        if price_in_micro_per_mtok <= 0 or price_out_micro_per_mtok <= 0 or not price_source:
            raise ValueError("hosted runs need input and output prices and their source")
        if effort is not None and effort not in EFFORTS:
            raise ValueError(f"effort must be one of {EFFORTS}")
        super().__init__(model_id=model_id)
        self._key = api_key
        self.p_in, self.p_out, self.price_source = price_in_micro_per_mtok, price_out_micro_per_mtok, price_source
        self.max_tokens, self.effort, self.structured = max_tokens, effort, structured
        self.transport, self.timeout_s = transport or JsonPoster(), timeout_s

    def describe(self) -> dict:
        return {**super().describe(), "endpoint": ENDPOINT, "api_version": API_VERSION, "client": "urllib",
                "max_tokens": self.max_tokens, "effort": self.effort, "structured_output": self.structured,
                "sampling": "API defaults (this API version accepts no sampling parameters)",
                "price_in_micro_usd_per_mtok": self.p_in, "price_out_micro_usd_per_mtok": self.p_out,
                "price_source": self.price_source}

    def cost(self, input_tokens: int, output_tokens: int) -> int:
        return ceil_div(input_tokens * self.p_in + output_tokens * self.p_out, 1_000_000)

    def max_cost_micro_usd(self, messages: list[dict]) -> int:
        # A token is at least one byte of text, so bytes bound input tokens; max_tokens bounds output
        # (thinking included). 1024 tokens of slack cover the schema and message framing.
        in_bound = sum(len(m["content"].encode("utf-8")) for m in messages) + 1024
        return self.cost(in_bound, self.max_tokens)

    def request_body(self, messages: list[dict], schema: dict) -> dict:
        body = {"model": self.model_id, "max_tokens": self.max_tokens, "messages": messages}
        oc = {}
        if self.structured:
            oc["format"] = {"type": "json_schema", "schema": schema}
        if self.effort:
            oc["effort"] = self.effort
        if oc:
            body["output_config"] = oc
        return body

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        headers = {"content-type": "application/json", "x-api-key": self._key, "anthropic-version": API_VERSION}
        body = json.dumps(self.request_body(messages, schema)).encode("utf-8")
        r = self.transport(ENDPOINT, headers, body, self.timeout_s)
        err = status_error(r)
        detail = {"http_status": r.status, "request_id": r.headers.get("request-id"),
                  "retry_after": r.headers.get("retry-after")}
        if err:
            if err == "bad_response":
                detail["api_error"] = _api_error_message(r.body)
            return ModelReply(None, r.latency_ms, error=err, detail=detail,
                              cost_micro_usd=0 if err in ("rate_limited", "bad_response") else None,
                              cost_source="not billed: request rejected" if err in ("rate_limited", "bad_response")
                              else "unknown")
        try:
            data = json.loads(r.body.decode("utf-8"))
            usage = data["usage"]
            intok = int(usage.get("input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0) \
                + int(usage.get("cache_read_input_tokens") or 0)
            outtok = int(usage["output_tokens"])
            stop = data.get("stop_reason")
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeDecodeError):
            return ModelReply(None, r.latency_ms, error="bad_response", detail=detail, cost_source="unknown")
        detail["served_model"] = data.get("model")
        detail["response_id"] = data.get("id")
        cost = self.cost(intok, outtok)
        if stop == "refusal":
            return ModelReply(None, r.latency_ms, intok, outtok, cost, "usage x user-supplied prices",
                              error="refusal", stop_reason=stop, detail={**detail,
                                                                         "stop_details": data.get("stop_details")})
        return ModelReply(text, r.latency_ms, intok, outtok, cost, "usage x user-supplied prices",
                          stop_reason=stop, detail=detail)


def _api_error_message(body: bytes) -> str | None:
    try:
        msg = json.loads(body.decode("utf-8")).get("error", {}).get("message")
        return msg[:300] if isinstance(msg, str) else None
    except (ValueError, AttributeError, UnicodeDecodeError):
        return None
