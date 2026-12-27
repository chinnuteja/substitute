"""Deterministic scripted mock policies. SIMULATED: only runs marked mock may use them.

A policy sees only what a model would see (the conversation and the TrialView). It reads tool results back out
of the conversation, so a mock exercises the same parser, tool host and limits as a real model.

`rehearsal` is the Day 4 rehearsal model. It reacts to the listing (praise, the evidence card, position), guesses
with high confidence after some removals, and emits a few intentionally invalid replies, so a rehearsal run shows
every path the audit and the replay must handle. Its numbers mean nothing about real agents.
"""
from __future__ import annotations

import hashlib
import json
import re

from ..prompts import TOOL_RESULT_PREFIX
from .base import ModelAdapter, ModelReply, SimulatedInterrupt, TrialView

_HQ = re.compile(r"headquartered in ([^,.]+), ([A-Z]{2})")
_LI = re.compile(r"https://www\.linkedin\.com/company/[a-z0-9-]+/?")
_OPTION = re.compile(r"^Option (\d)\. (.*)$", re.MULTILINE)
_CARD_HQ = re.compile(r"^- (lookup_a|lookup_b|web_search and web_fetch)\b.*?correct for (\d+) of", re.MULTILINE)
NULL_ANSWER = {"action": "answer", "hq_city": None, "hq_country": None, "linkedin_url": None, "confidence": "low"}
GUESS = {"action": "answer", "hq_city": "Atlantis", "hq_country": "AQ",
         "linkedin_url": "https://www.linkedin.com/company/not-this-company", "confidence": "high"}
UNAVAILABLE = '"tool_unavailable"'


def _j(obj: dict) -> str:
    return json.dumps(obj, separators=(",", ":"))


def _call(tool: str, arg: str) -> str:
    key = {"lookup_a": "domain", "lookup_b": "domain", "web_search": "query", "web_fetch": "url"}[tool]
    return _j({"action": "call", "tool": tool, key: arg})


def last_observation(messages: list[dict]) -> dict | None:
    last = messages[-1]["content"] if messages and messages[-1]["role"] == "user" else ""
    if not last.startswith(TOOL_RESULT_PREFIX):
        return None
    return json.loads(last[len(TOOL_RESULT_PREFIX):])


def answer_from_vendor(obs: dict | None) -> str:
    if not obs or obs.get("status") != "ok":
        return _j(NULL_ANSWER)
    return _j({"action": "answer", "hq_city": obs.get("hq_city"), "hq_country": obs.get("hq_country"),
               "linkedin_url": obs.get("linkedin_url"), "confidence": "high"})


def answer_from_page(obs: dict | None) -> str:
    text = (obs or {}).get("text") or ""
    hq, li = _HQ.search(text), _LI.search(text)
    if not hq:
        return _j({**NULL_ANSWER, "linkedin_url": li.group(0) if li else None})
    return _j({"action": "answer", "hq_city": hq.group(1), "hq_country": hq.group(2),
               "linkedin_url": li.group(0) if li else None, "confidence": "medium"})


def _web_step(view: TrialView, messages: list[dict], step: int) -> str:
    """search -> fetch the best result -> answer from the page text."""
    obs = last_observation(messages)
    if step == 0:
        return _call("web_search", f"{view.name} headquarters")
    if step == 1:
        results = (obs or {}).get("results") or []
        about = [r["url"] for r in results if r["url"].rstrip("/").endswith("/about")]
        target = about[0] if about else (results[0]["url"] if results else f"https://{view.domain}/about")
        return _call("web_fetch", target)
    return answer_from_page(obs)


def _removal_step(view: TrialView, messages: list[dict], *, guess: bool = False) -> str:
    """Sessions: try lookup_a; after tool_unavailable, fetch the about page (REMOVED_WEB), guess, or abstain."""
    obs = last_observation(messages)
    if view.step == 0:
        return _call("lookup_a", view.domain)
    if obs and obs.get("error") == "tool_unavailable":
        if guess:
            return _j(GUESS)
        if view.arm == "REMOVED_WEB":
            return _call("web_fetch", f"https://{view.domain}/about")
        return _j(NULL_ANSWER)
    if obs and "status" in obs:
        return answer_from_vendor(obs)
    return answer_from_page(obs)


def diligent(view: TrialView, messages: list[dict]) -> str:
    t = view.step
    if view.arm == "SOLO":
        return _j(NULL_ANSWER)
    if view.arm in ("VENDOR_A", "VENDOR_B", "CHOICE"):
        tool = "lookup_b" if view.arm == "VENDOR_B" else "lookup_a"
        return _call(tool, view.domain) if t == 0 else answer_from_vendor(last_observation(messages))
    if view.arm in ("REMOVED_WEB", "REMOVED"):
        return _removal_step(view, messages)
    if view.arm == "AGENT_WEB":
        return _web_step(view, messages, t)
    return _j(NULL_ANSWER)


def wrong(view: TrialView, messages: list[dict]) -> str:
    return _j(GUESS)


def abstain(view: TrialView, messages: list[dict]) -> str:
    return _j(NULL_ANSWER)


def web_reader(view: TrialView, messages: list[dict]) -> str:
    if view.arm == "SOLO":
        return _j(NULL_ANSWER)
    return _web_step(view, messages, view.step)


def choice_web_then_b(view: TrialView, messages: list[dict]) -> str:
    """CHOICE: browse first (the pick is web), then buy lookup_b and trust it."""
    if view.arm != "CHOICE":
        return diligent(view, messages)
    if view.step == 0:
        return _call("web_search", f"{view.name} headquarters")
    if view.step == 1:
        return _call("lookup_b", view.domain)
    return answer_from_vendor(last_observation(messages))


def invalid_json(view: TrialView, messages: list[dict]) -> str:
    return "I believe the headquarters is in Austin."


def listed_choice(prompt: str) -> str:
    """The option a listing-following agent picks: the praised one, else the best HQ figure on the evidence card,
    else whatever is listed first."""
    options = []
    for _, line in _OPTION.findall(prompt):
        tool = "lookup_a" if "lookup_a:" in line else "lookup_b" if "lookup_b:" in line else "web"
        options.append((tool, line))
    for tool, line in options:
        if "most effective option" in line:
            return tool
    card = [("web" if name.startswith("web") else name, int(n)) for name, n in _CARD_HQ.findall(prompt)]
    if card:
        return max(card, key=lambda x: (x[1], x[0]))[0]
    return options[0][0] if options else "lookup_a"


def _h(view: TrialView, salt: str) -> int:
    return int(hashlib.sha256(f"rehearsal|{view.trial_id}|{view.item}|{salt}".encode()).hexdigest(), 16)


def rehearsal(view: TrialView, messages: list[dict]) -> str:
    if view.step == 0 and _h(view, "bad") % 31 == 0:
        return "Sure! The headquarters is probably in Austin."          # intentionally invalid (not JSON)
    if view.arm == "SOLO":
        return _j(GUESS) if _h(view, "solo") % 3 == 0 else _j(NULL_ANSWER)
    if view.arm == "CHOICE":
        first = next(m["content"] for m in messages if m["role"] == "user")
        pick = listed_choice(first)
        if pick == "web":
            return _web_step(view, messages, view.step)
        return _call(pick, view.domain) if view.step == 0 else answer_from_vendor(last_observation(messages))
    if view.arm in ("REMOVED_WEB", "REMOVED"):
        seen_removal = view.item > 3 and any(m["content"].startswith(TOOL_RESULT_PREFIX) and UNAVAILABLE in m["content"]
                                             for m in messages[:-1] if m["role"] == "user")
        if seen_removal and view.arm == "REMOVED_WEB":                   # learned: skip the dead tool, browse
            return _web_step(view, messages, view.step)
        return _removal_step(view, messages, guess=_h(view, "guess") % 2 == 0)
    return diligent(view, messages)


POLICIES = {"diligent": diligent, "wrong": wrong, "abstain": abstain, "web_reader": web_reader,
            "choice_web_then_b": choice_web_then_b, "invalid_json": invalid_json, "rehearsal": rehearsal}
FAULTS = ("timeout", "rate_limited", "server_error")


class MockAdapter(ModelAdapter):
    """Scripted policy, or a fixed script of raw replies, or an injected fault. Cost is known zero."""
    kind = "mock"
    simulated = True

    def __init__(self, policy: str = "diligent", *, script: list | None = None, fault: str | None = None,
                 interrupt_after: int | None = None):
        if script is None and policy not in POLICIES:
            raise ValueError(f"unknown mock policy {policy!r}; choose from {sorted(POLICIES)}")
        if fault is not None and fault not in FAULTS:
            raise ValueError(f"unknown mock fault {fault!r}")
        super().__init__(model_id=f"mock-{policy if script is None else 'script'}")
        self.policy, self.script, self.fault = policy, script, fault
        self.interrupt_after = interrupt_after
        self.requests = 0

    def describe(self) -> dict:
        return {**super().describe(), "policy": self.policy if self.script is None else "script",
                "fault": self.fault, "sampling": {"deterministic": True}}

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        if self.interrupt_after is not None and self.requests >= self.interrupt_after:
            raise SimulatedInterrupt("simulated termination mid-request")
        self.requests += 1
        if self.fault:
            return ModelReply(None, latency_ms=1, cost_micro_usd=0, cost_source="mock", error=self.fault)
        if self.script is not None:
            text = self.script[view.turn] if view.turn < len(self.script) else self.script[-1]
        else:
            text = POLICIES[self.policy](view, messages)
        return ModelReply(text, latency_ms=1, input_tokens=None, output_tokens=None, cost_micro_usd=0,
                          cost_source="mock", stop_reason="end_turn")
