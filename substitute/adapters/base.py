"""The adapter contract. An adapter turns a conversation into one reply; it never parses actions or grades."""
from __future__ import annotations

from dataclasses import dataclass, field

ERRORS = ("timeout", "rate_limited", "server_error", "transport", "bad_response", "refusal")
# Errors that may have been billed (the request reached the model and no usable reply came back).
POSSIBLY_BILLED = ("timeout", "transport")


@dataclass(frozen=True)
class TrialView:
    """What an adapter may know about a trial: opaque id, arm, turn and what the prompt already says."""
    trial_id: str
    arm: str
    condition: str
    name: str
    domain: str
    order: tuple
    turn: int                       # request index within the trial or session (unique per conversation)
    item: int = 0                   # sessions: the company's position (1-based); 0 for a single-company trial
    item_turn: int | None = None    # request index within the current company

    @property
    def step(self) -> int:
        return self.turn if self.item_turn is None else self.item_turn


@dataclass(frozen=True)
class ModelReply:
    text: str | None
    latency_ms: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_micro_usd: int | None = None        # None = unknown, never zero by assumption
    cost_source: str = "unknown"
    error: str | None = None                 # one of ERRORS, or None
    stop_reason: str | None = None
    detail: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"text": self.text, "latency_ms": self.latency_ms, "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens, "cost_micro_usd": self.cost_micro_usd,
                "cost_source": self.cost_source, "error": self.error, "stop_reason": self.stop_reason,
                "detail": self.detail}


class QuotaExhausted(Exception):
    """A hosted provider's per-day quota is used up: the request was refused, not served. The runner stops the run
    cleanly (status budget_stopped); a later resume re-runs the cell from a fresh attempt."""


class AwaitingManual(Exception):
    """Manual mode: no imported reply yet for this (trial, turn)."""


class SimulatedInterrupt(BaseException):
    """Test hook: the process dies mid-request (like Ctrl-C or a crash). Not an Exception on purpose."""


class ModelAdapter:
    kind = "base"                 # mock | manual | ollama | hosted
    billed = False                # True when a request can cost money
    simulated = False             # True for scripted mocks: only mock runs may use them

    def __init__(self, model_id: str):
        self.model_id = model_id

    def describe(self) -> dict:
        """Recorded in the run manifest: adapter kind, model id, sampling settings, client version."""
        return {"kind": self.kind, "model_id": self.model_id, "billed": self.billed}

    def max_cost_micro_usd(self, messages: list[dict]) -> int | None:
        """Upper bound on the charge for one request, from user-supplied prices. 0 for free adapters."""
        return None if self.billed else 0

    def respond(self, view: TrialView, messages: list[dict], schema: dict) -> ModelReply:
        raise NotImplementedError
