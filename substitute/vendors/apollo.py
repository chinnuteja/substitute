"""Apollo organization enrichment (docs read 2026-12-17: docs.apollo.io/reference/organization-enrichment).

GET https://api.apollo.io/api/v1/organizations/enrich?domain=...  header x-api-key.
Response {"organization": {"city", "state", "country" (full name), "linkedin_url", ...}}.
The docs do not state the not-found shape; an absent or empty organization is mapped to not_found
(an assumption to confirm by hand on the dev recording).
"""
from __future__ import annotations

import urllib.parse

from ..netsafe import HttpRequest, HttpResponse
from .base import AbortRecording, VendorAdapter, mapped, normalize_domain, parse_json, per_call_price_micro_usd

ENDPOINT = "https://api.apollo.io/api/v1/organizations/enrich"
ABORT_STATUSES = {401: "invalid API key", 403: "endpoint access denied", 422: "identifier missing",
                  429: "rate limited"}


class ApolloAdapter(VendorAdapter):
    def __init__(self):
        super().__init__(
            vendor_id="apollo", endpoint=ENDPOINT, api_version="v1", key_env="APOLLO_API_KEY",
            price_micro_usd=per_call_price_micro_usd("apollo"),
            price_basis="derived list price: ceil(batch_cents x 10000 / 873) from the Openbenchmarks V2 "
                        "snapshot (docs: 1 credit per company); an estimate, not an invoice",
            not_found_billed=True)

    def build_request(self, domain: str, api_key: str) -> HttpRequest:
        query = urllib.parse.urlencode({"domain": normalize_domain(domain)})
        return HttpRequest("GET", f"{ENDPOINT}?{query}",
                           {"x-api-key": api_key, "accept": "application/json", "cache-control": "no-cache"}, 20)

    def map_response(self, resp: HttpResponse) -> dict:
        if resp.error == "timeout":
            return mapped("timeout")
        if resp.error:
            return mapped("error")
        if resp.status in ABORT_STATUSES:
            raise AbortRecording(f"Apollo HTTP {resp.status} ({ABORT_STATUSES[resp.status]})")
        if resp.status == 404:
            return mapped("not_found")
        if resp.status != 200:
            return mapped("error")
        body = parse_json(resp)
        if not isinstance(body, dict):
            return mapped("error")
        org = body.get("organization")
        if not isinstance(org, dict) or not org:
            return mapped("not_found")
        return mapped("ok", org.get("city"), org.get("country"), org.get("linkedin_url"))
