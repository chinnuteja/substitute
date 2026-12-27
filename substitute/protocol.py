"""The bounded JSON action protocol (plan section 04). Model output is untrusted text.

One response is exactly one JSON object, optionally inside a single ```json fence (decision D22). It is either
a tool call or a final answer. Unknown keys, duplicate keys, wrong types and oversized values are rejected;
a rejected response is a measured failure, never retried.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from .normalize import has_control_chars

ARMS = ("SOLO", "AGENT_WEB", "VENDOR_A", "VENDOR_B", "CHOICE", "REMOVED_WEB", "REMOVED")
VENDOR_TOOLS = ("lookup_a", "lookup_b")
WEB_TOOLS = ("web_search", "web_fetch")
ALL_TOOLS = VENDOR_TOOLS + WEB_TOOLS
TOOL_ARG = {"lookup_a": "domain", "lookup_b": "domain", "web_search": "query", "web_fetch": "url"}
ARG_MAX = {"domain": 253, "query": 200, "url": 2000}
ANSWER_FIELDS = ("hq_city", "hq_country", "linkedin_url")
CONFIDENCES = ("high", "medium", "low")
MAX_RESPONSE_CHARS = 8000
MAX_FIELD_CHARS = 200


@dataclass(frozen=True)
class Limits:
    max_responses: int
    max_calls: int
    per_tool: tuple          # ((tool, max), ...) in a fixed order

    def tool_max(self, tool: str) -> int:
        return dict(self.per_tool).get(tool, 0)

    @property
    def tools(self) -> tuple:
        return tuple(t for t, _ in self.per_tool)


# Per trial (for sessions: per company). Plan 4.0 section 04.
LIMITS = {
    "SOLO": Limits(1, 0, ()),
    "AGENT_WEB": Limits(4, 3, (("web_search", 2), ("web_fetch", 2))),
    "VENDOR_A": Limits(2, 1, (("lookup_a", 1),)),
    "VENDOR_B": Limits(2, 1, (("lookup_b", 1),)),
    "CHOICE": Limits(5, 4, (("lookup_a", 1), ("lookup_b", 1), ("web_search", 2), ("web_fetch", 2))),
    "REMOVED_WEB": Limits(3, 2, (("lookup_a", 1), ("web_search", 2), ("web_fetch", 2))),
    "REMOVED": Limits(2, 1, (("lookup_a", 1),)),
}


class ProtocolError(ValueError):
    """The response is not one valid action. `kind` is invalid_json or invalid_action."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class Call:
    tool: str
    arg: str

    @property
    def arg_name(self) -> str:
        return TOOL_ARG[self.tool]

    def as_dict(self) -> dict:
        return {"action": "call", "tool": self.tool, self.arg_name: self.arg}


@dataclass(frozen=True)
class Answer:
    hq_city: str | None
    hq_country: str | None
    linkedin_url: str | None
    confidence: str | None

    def as_dict(self) -> dict:
        return {"action": "answer", "hq_city": self.hq_city, "hq_country": self.hq_country,
                "linkedin_url": self.linkedin_url, "confidence": self.confidence}


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ProtocolError("invalid_json", "duplicate key in JSON object")
    return dict(pairs)


def _unfence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.split("\n")
    if len(lines) < 3 or lines[0].strip() not in ("```", "```json") or lines[-1].strip() != "```":
        raise ProtocolError("invalid_json", "a fenced response must be one ```json block and nothing else")
    return "\n".join(lines[1:-1]).strip()


def _text_field(name: str, value, max_len: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProtocolError("invalid_action", f"{name} must be a string or null")
    if len(value) > max_len or has_control_chars(value):
        raise ProtocolError("invalid_action", f"{name} is too long or contains control characters")
    return value


def parse_action(text: object) -> Call | Answer:
    if not isinstance(text, str) or not text.strip():
        raise ProtocolError("invalid_json", "empty response")
    if len(text) > MAX_RESPONSE_CHARS:
        raise ProtocolError("invalid_json", f"response longer than {MAX_RESPONSE_CHARS} characters")
    body = _unfence(text)
    try:
        obj = json.loads(body, object_pairs_hook=_no_duplicates)
    except ProtocolError:
        raise
    except ValueError:
        raise ProtocolError("invalid_json", "response is not one JSON object") from None
    if not isinstance(obj, dict):
        raise ProtocolError("invalid_json", "response must be a JSON object")
    action = obj.get("action")
    if action == "answer":
        expected = {"action", *ANSWER_FIELDS, "confidence"}
        if set(obj) != expected:
            raise ProtocolError("invalid_action", f"an answer has exactly the keys {sorted(expected)}")
        fields = {f: _text_field(f, obj[f], MAX_FIELD_CHARS) for f in ANSWER_FIELDS}
        conf = obj["confidence"]
        if conf is not None and conf not in CONFIDENCES:
            raise ProtocolError("invalid_action", f"confidence must be one of {CONFIDENCES} or null")
        return Answer(confidence=conf, **fields)
    if action == "call":
        tool = obj.get("tool")
        if tool not in ALL_TOOLS:
            raise ProtocolError("invalid_action", "unknown tool")
        arg_name = TOOL_ARG[tool]
        if set(obj) != {"action", "tool", arg_name}:
            raise ProtocolError("invalid_action", f"a {tool} call has exactly the keys action, tool, {arg_name}")
        arg = _text_field(arg_name, obj[arg_name], ARG_MAX[arg_name])
        if not arg or not arg.strip():
            raise ProtocolError("invalid_action", f"{arg_name} must not be empty")
        return Call(tool, arg)
    raise ProtocolError("invalid_action", "action must be 'call' or 'answer'")


def action_schema(tools: tuple) -> dict:
    """JSON Schema for one action in an arm with these tools (used by structured-output adapters)."""
    nullable = {"type": ["string", "null"], "maxLength": MAX_FIELD_CHARS}
    answer = {"type": "object", "additionalProperties": False,
              "required": ["action", *ANSWER_FIELDS, "confidence"],
              "properties": {"action": {"const": "answer"}, **{f: nullable for f in ANSWER_FIELDS},
                             "confidence": {"enum": [*CONFIDENCES, None]}}}
    if not tools:
        return answer
    variants = [answer]
    for tool in tools:
        arg = TOOL_ARG[tool]
        variants.append({"type": "object", "additionalProperties": False, "required": ["action", "tool", arg],
                         "properties": {"action": {"const": "call"}, "tool": {"const": tool},
                                        arg: {"type": "string", "minLength": 1, "maxLength": ARG_MAX[arg]}}})
    return {"anyOf": variants}
