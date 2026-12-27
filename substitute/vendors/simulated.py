"""SIMULATED vendors and web snapshots for mock runs only.

They exist so the runner, tool host and reports can be exercised without any recording. Every entry carries
provenance "simulated"; VendorStore.replay, WebSnapshot and the runner refuse them outside mock mode, and
they are never registered in get_adapter, so the record CLI cannot select them. The caller supplies every
answer value; this module never reads labels.
"""
from __future__ import annotations

import hashlib

from ..netsafe import HttpRequest, HttpResponse
from ..schema import SCHEMA_VERSION
from .base import VendorAdapter, cache_key, normalize_domain, validate_mapped

SIM_RECORDED_AT = "2026-12-18T00:00:00Z"


class SimulatedVendor(VendorAdapter):
    """A SIMULATED vendor identity for cache keys and listings. It cannot make requests."""

    def __init__(self, vendor_id: str, display: str, price_micro_usd: int, latency_ms: int,
                 stands_in_for: str | None = None):
        if not vendor_id.startswith("sim_"):
            raise ValueError("simulated vendor ids start with sim_")
        super().__init__(vendor_id=vendor_id, endpoint=f"https://{vendor_id}.simulated.invalid/enrich",
                         api_version="sim1", key_env="", price_micro_usd=price_micro_usd,
                         price_basis="SIMULATED price for mock runs", simulated=True)
        self.display = display
        self.latency_ms = latency_ms
        self.stands_in_for = stands_in_for      # V2 setup whose public figures an EVIDENCE card shows (ILLUSTRATIVE)

    def build_request(self, domain: str, api_key: str) -> HttpRequest:
        raise RuntimeError("a SIMULATED vendor never sends requests")

    def map_response(self, resp: HttpResponse) -> dict:
        raise RuntimeError("a SIMULATED vendor never maps live responses")


def simulated_entry(adapter: SimulatedVendor, domain: str, mapped_response: dict) -> tuple[dict, bytes]:
    """A cache entry in the recorded schema, marked simulated. Returns (entry, raw bytes)."""
    if not adapter.simulated:
        raise ValueError("simulated_entry only builds entries for simulated vendors")
    d = normalize_domain(domain)
    m = validate_mapped(dict(mapped_response))
    raw = b'{"simulated": true}'
    entry = {
        "schema_version": SCHEMA_VERSION, "kind": "vendor_response", "provenance": "simulated",
        "vendor_id": adapter.vendor_id, "endpoint": adapter.endpoint, "api_version": adapter.api_version,
        "key": cache_key(adapter, d), "input": {"domain": d}, "recorded_at": SIM_RECORDED_AT,
        "http_status": 200 if m["status"] == "ok" else 404, "transport_error": None,
        "latency_ms": adapter.latency_ms, "price_micro_usd": adapter.price_for(m),
        "price_basis": adapter.price_basis, "mapped": m, "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "terms_checked": False, "mode": "mock",
    }
    return entry, raw
