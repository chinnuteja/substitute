"""CompanyEnrich V2 enrichment (docs read 2026-12-17: docs.companyenrich.com, GET /v2/companies/enrich).

GET https://api.companyenrich.com/v2/companies/enrich?domain=...  header Authorization: Bearer TOKEN.
Response is the company object: location.city.name, location.country.code (ISO) / .name,
socials.linkedinUrl. 404 = not found and is not charged. 402 = insufficient credits.
"""
from __future__ import annotations

import urllib.parse

from ..netsafe import HttpRequest, HttpResponse
from .base import AbortRecording, VendorAdapter, mapped, normalize_domain, parse_json, per_call_price_micro_usd

ENDPOINT = "https://api.companyenrich.com/v2/companies/enrich"
ABORT_STATUSES = {400: "bad request", 401: "invalid token", 402: "insufficient credits", 403: "forbidden",
                  422: "unprocessable request", 429: "rate limited"}


def _get(obj, *path):
    for key in path:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


class CompanyEnrichAdapter(VendorAdapter):
    def __init__(self):
        super().__init__(
            vendor_id="companyenrich", endpoint=ENDPOINT, api_version="v2", key_env="COMPANYENRICH_API_KEY",
            price_micro_usd=per_call_price_micro_usd("companyenrich"),
            price_basis="derived list price: ceil(batch_cents x 10000 / 873) from the Openbenchmarks V2 "
                        "snapshot (docs: 1 credit per successful enrichment, 404 not charged); an estimate",
            not_found_billed=False)

    def build_request(self, domain: str, api_key: str) -> HttpRequest:
        query = urllib.parse.urlencode({"domain": normalize_domain(domain)})
        return HttpRequest("GET", f"{ENDPOINT}?{query}",
                           {"authorization": f"Bearer {api_key}", "accept": "application/json"}, 30)

    def map_response(self, resp: HttpResponse) -> dict:
        if resp.error == "timeout":
            return mapped("timeout")
        if resp.error:
            return mapped("error")
        if resp.status in ABORT_STATUSES:
            raise AbortRecording(f"CompanyEnrich HTTP {resp.status} ({ABORT_STATUSES[resp.status]})")
        if resp.status == 404:
            return mapped("not_found")
        if resp.status != 200:
            return mapped("error")
        body = parse_json(resp)
        if not isinstance(body, dict):
            return mapped("error")
        country = _get(body, "location", "country", "code") or _get(body, "location", "country", "name")
        return mapped("ok", _get(body, "location", "city", "name"), country, _get(body, "socials", "linkedinUrl"))
