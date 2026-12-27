"""Restricted tool host for one trial. Model-visible: it never sees labels.

The host binds one company, its recorded vendor responses and its recorded web snapshot. It accepts only the
arm's tools, only the trial's own domain for vendor lookups, and only snapshot URLs for web_fetch (anything
else returns not_in_snapshot, which is counted, not a crash). Every limit is enforced here in code, whatever
the prompt said. A rejected call ends the trial as a measured failure (decision D22).
"""
from __future__ import annotations

from dataclasses import dataclass

from .protocol import LIMITS, VENDOR_TOOLS, Call, Limits
from .roster import Company
from .vendors.base import VendorAdapter, cache_key, normalize_domain
from .vendors.cache import VendorStore
from .websnap import WebSnapshot, url_key


class Rejected(Exception):
    """The model asked for something the protocol forbids. Terminal for the trial."""


class InfraError(Exception):
    """A recording the trial needs is missing or unreadable. Not the model's fault; logged separately."""


@dataclass(frozen=True)
class VendorBinding:
    tool: str
    adapter: VendorAdapter
    store: VendorStore


def search_price(record: dict) -> int | None:
    """List price per replayed search: the highest recorded price, unknown if any is unknown."""
    prices = [s.get("price_micro_usd") for s in record.get("searches", [])]
    if not prices or any(p is None for p in prices):
        return None
    return max(prices)


def search_latency(record: dict) -> int:
    lat = sorted(int(s.get("latency_ms") or 0) for s in record.get("searches", []))
    return lat[(len(lat) - 1) // 2] if lat else 0


class ToolHost:
    def __init__(self, arm: str, company: Company, *, vendors: dict[str, VendorBinding],
                 snapshot_record: dict | None, mode: str, limits: Limits | None = None):
        self.arm = arm
        self.company = company
        self.domain = normalize_domain(company.domain)
        self.limits = limits or LIMITS[arm]
        self.mode = mode
        self.vendors = {}
        for tool in self.limits.tools:
            if tool in VENDOR_TOOLS:
                if tool not in vendors:
                    raise InfraError(f"{tool} is not bound to a vendor")
                self.vendors[tool] = vendors[tool]
        self.snapshot = None
        self._record = None
        if any(t.startswith("web_") for t in self.limits.tools):
            if snapshot_record is None:
                raise InfraError("no web snapshot recorded for this company")
            if normalize_domain(snapshot_record["company"]["domain"]) != self.domain:
                raise InfraError("web snapshot belongs to another company")
            self.snapshot = WebSnapshot(snapshot_record, mode)
            self._record = snapshot_record
            self._page_latency = {p["url_key"]: int(p.get("latency_ms") or 0) for p in snapshot_record["pages"]}
        self.removed: set[str] = set()
        self.calls: list[dict] = []

    def remove(self, tool: str) -> None:
        """From now on this tool answers {"error":"tool_unavailable"} (the REMOVED event)."""
        self.removed.add(tool)

    def count(self, tool: str) -> int:
        return sum(1 for c in self.calls if c["tool"] == tool)

    def execute(self, call: Call) -> dict:
        if call.tool not in self.limits.tools:
            raise Rejected(f"{call.tool} is not available in this arm")
        if len(self.calls) >= self.limits.max_calls:
            raise Rejected(f"call limit reached: at most {self.limits.max_calls} tool calls")
        if self.count(call.tool) >= self.limits.tool_max(call.tool):
            raise Rejected(f"at most {self.limits.tool_max(call.tool)} {call.tool} call(s)")
        price, latency, provenance, ref = 0, 0, None, None
        if call.tool in VENDOR_TOOLS:
            try:
                d = normalize_domain(call.arg)
            except ValueError:
                raise Rejected("domain must be a bare hostname") from None
            if d != self.domain:
                raise Rejected("domain does not match this trial's company")
            if call.tool in self.removed:
                obs = {"error": "tool_unavailable"}
            else:
                b = self.vendors[call.tool]
                key = cache_key(b.adapter, d)
                if not b.store.has(b.adapter.vendor_id, key):
                    raise InfraError(f"no recorded response from {b.adapter.vendor_id} for this company")
                mapped = b.store.replay(b.adapter.vendor_id, key, self.mode)       # simulation guard
                entry = b.store.load(b.adapter.vendor_id, key)
                provenance = entry["provenance"]
                obs = {**mapped, "source": provenance, "recorded_at": entry["recorded_at"][:10]}
                price, latency = entry["price_micro_usd"], int(entry["latency_ms"] or 0)
                ref = {"vendor_id": b.adapter.vendor_id, "cache_key": key}
        elif call.tool in self.removed:
            obs = {"error": "tool_unavailable"}
        elif call.tool == "web_search":
            try:
                obs = self.snapshot.web_search(call.arg)
            except ValueError as exc:
                raise Rejected(str(exc)) from None
            price, latency, provenance = search_price(self._record), search_latency(self._record), "web_snapshot"
            ref = {"snapshot_provider": self._record["provider_id"], "snapshot_provenance": self._record["provenance"]}
        else:
            try:
                obs = self.snapshot.web_fetch(call.arg)
            except ValueError as exc:
                raise Rejected(str(exc)) from None
            latency = self._page_latency.get(url_key(call.arg.strip()), 0) if "error" not in obs else 0
            provenance = "web_snapshot"
            ref = {"snapshot_provider": self._record["provider_id"], "snapshot_provenance": self._record["provenance"]}
        self.calls.append({"tool": call.tool, "input": call.arg, "output": obs, "price_micro_usd": price,
                           "latency_ms": latency, "provenance": provenance, "ref": ref})
        return obs

    def web_stats(self) -> dict | None:
        return self.snapshot.stats() if self.snapshot else None
