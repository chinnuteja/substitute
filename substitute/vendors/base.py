"""Vendor adapter interface, the fixed tool schema and the cache key.

Every vendor response is mapped to exactly {hq_city, hq_country, linkedin_url, status}. Vendor strings
are untrusted: they are coerced to text, stripped of control characters and bounded. Values are passed
through as the vendor returned them (for example "United States" or "US"); the agent interprets them.
"""
from __future__ import annotations

import hashlib
import json

from ..budget import ceil_div
from ..netsafe import HttpRequest, HttpResponse
from ..normalize import clean_text, normalize_domain
from ..schema import canonical_sha256
from ..sources import load_snapshot

MAPPED_KEYS = ("hq_city", "hq_country", "linkedin_url", "status")
STATUSES = ("ok", "not_found", "error", "timeout")
MAX_FIELD_CHARS = 200

__all__ = ["AbortRecording", "VendorAdapter", "cache_key", "mapped", "normalize_domain", "parse_json",
           "per_call_price_micro_usd", "validate_mapped"]


class AbortRecording(RuntimeError):
    """An answer that says nothing about the vendor (auth, credits, bad request, rate limit).
    The run stops; nothing is recorded; nothing is retried automatically."""


def per_call_price_micro_usd(setup_id: str) -> int:
    """List price per call derived from the frozen snapshot: ceil(batch_cents * 10_000 / N)."""
    snap = load_snapshot()
    return ceil_div(snap.get(setup_id).batch_cents * 10_000, snap.n)


def mapped(status: str, city=None, country=None, linkedin=None) -> dict:
    return {"status": status, "hq_city": clean_text(city, MAX_FIELD_CHARS),
            "hq_country": clean_text(country, MAX_FIELD_CHARS),
            "linkedin_url": clean_text(linkedin, MAX_FIELD_CHARS)}


def validate_mapped(d: dict) -> dict:
    if not isinstance(d, dict) or set(d) != set(MAPPED_KEYS):
        raise ValueError(f"mapped response must have exactly {MAPPED_KEYS}")
    if d["status"] not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    for k in ("hq_city", "hq_country", "linkedin_url"):
        if d[k] is not None and (not isinstance(d[k], str) or len(d[k]) > MAX_FIELD_CHARS):
            raise ValueError(f"{k} must be a short string or null")
    return d


def parse_json(resp: HttpResponse):
    try:
        return json.loads(resp.body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None


class VendorAdapter:
    def __init__(self, vendor_id: str, endpoint: str, api_version: str, key_env: str, price_micro_usd: int,
                 price_basis: str, simulated: bool = False, not_found_billed: bool = True):
        self.vendor_id = vendor_id
        self.endpoint = endpoint
        self.api_version = api_version
        self.key_env = key_env
        self.price_micro_usd = price_micro_usd
        self.price_basis = price_basis
        self.simulated = simulated
        self.not_found_billed = not_found_billed

    def build_request(self, domain: str, api_key: str) -> HttpRequest:
        raise NotImplementedError

    def map_response(self, resp: HttpResponse) -> dict:
        raise NotImplementedError

    def price_for(self, mapped_response: dict) -> int:
        if mapped_response["status"] == "not_found" and not self.not_found_billed:
            return 0
        return self.price_micro_usd


def cache_key(adapter: VendorAdapter, domain: str) -> str:
    d = normalize_domain(domain)
    return canonical_sha256({"vendor_id": adapter.vendor_id, "endpoint": adapter.endpoint,
                             "api_version": adapter.api_version,
                             "input_sha256": hashlib.sha256(d.encode("utf-8")).hexdigest()})
