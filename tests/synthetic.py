"""SYNTHETIC fixtures for tests only: fake labels, a SIMULATED vendor and a SIMULATED web snapshot.

Nothing here is a real company, a real label or a real vendor response. Domains use the reserved
.example TLD. Simulated objects carry simulated=True / provenance "simulated", and the guards in
substitute/ refuse them outside mock mode.
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field

from substitute.netsafe import HttpRequest, HttpResponse
from substitute.vendors.base import VendorAdapter

COLUMNS = ("domain", "name", "stratum", "stratum_rule_note", "hq_city", "hq_country", "hq_source_1",
           "hq_source_2", "linkedin_url", "linkedin_url_alternates", "linkedin_source_1",
           "linkedin_source_2", "changed_on", "change_source_url", "labeled_by", "labeled_on", "notes")
CITIES = [("Austin", "US"), ("London", "GB"), ("Berlin", "DE"), ("Sao Paulo", "BR"), ("Toronto", "CA")]


def synthetic_rows() -> list[dict]:
    rows = []
    for stratum, tag in (("KNOWN", "known"), ("LONG_TAIL", "tail"), ("CHANGED", "changed")):
        for i in range(1, 21):
            slug = f"synth-{tag}-{i:02d}"
            city, country = CITIES[i % len(CITIES)]
            rows.append({
                "domain": f"{slug}.example",
                "name": f"Synthetic {tag.title()} {i:02d}",
                "stratum": stratum,
                "stratum_rule_note": "synthetic fixture",
                "hq_city": city,
                "hq_country": country,
                "hq_source_1": f"https://{slug}.example/about",
                "hq_source_2": f"https://registry.example/{slug}",
                "linkedin_url": f"https://www.linkedin.com/company/{slug}/",
                "linkedin_url_alternates": "",
                "linkedin_source_1": f"https://www.linkedin.com/company/{slug}/about/",
                "linkedin_source_2": f"https://{slug}.example/",
                "changed_on": "2026-12-01" if stratum == "CHANGED" else "",
                "change_source_url": f"https://news.example/{slug}" if stratum == "CHANGED" else "",
                "labeled_by": "Synthetic Fixture",
                "labeled_on": "2026-12-17",
                "notes": "",
            })
    return rows


def to_csv(rows: list[dict], columns=COLUMNS) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(columns), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in columns})
    return buf.getvalue().encode("utf-8")


def synthetic_labels_csv() -> bytes:
    return to_csv(synthetic_rows())


# ------------------------------------------------------------------ transports

@dataclass
class FakeTransport:
    """Counts requests and answers from a function. Never touches the network."""
    respond: callable = None
    calls: list = field(default_factory=list)

    def __call__(self, req: HttpRequest) -> HttpResponse:
        self.calls.append(req)
        if self.respond is None:
            raise AssertionError("FakeTransport was called but no response was configured")
        return self.respond(req)


def json_response(status: int, body: str, latency_ms: int = 42) -> HttpResponse:
    return HttpResponse(status=status, body=body.encode("utf-8"), latency_ms=latency_ms, error=None,
                        headers={"content-type": "application/json"}, final_url=None)


# ------------------------------------------------------------------ simulated vendor

class SimulatedVendor(VendorAdapter):
    """SIMULATED vendor: deterministic answers from a configured error rate (per mille)."""

    def __init__(self, error_per_mille: int = 300):
        super().__init__(vendor_id="sim_vendor", endpoint="https://sim.example/enrich", api_version="sim1",
                         key_env="SIM_VENDOR_KEY", price_micro_usd=1000,
                         price_basis="SIMULATED price for pipeline tests", simulated=True)
        self.error_per_mille = error_per_mille

    def build_request(self, domain: str, api_key: str) -> HttpRequest:
        return HttpRequest("GET", f"{self.endpoint}?domain={domain}", {"x-sim-key": api_key}, 5)

    def map_response(self, resp: HttpResponse) -> dict:
        if resp.status != 200:
            return {"status": "error", "hq_city": None, "hq_country": None, "linkedin_url": None}
        import json
        return json.loads(resp.body.decode("utf-8"))

    def simulated_answer(self, domain: str) -> dict:
        roll = int(hashlib.sha256(domain.encode()).hexdigest(), 16) % 1000
        slug = domain.split(".")[0]
        if roll < self.error_per_mille:
            return {"status": "ok", "hq_city": "Wrongville", "hq_country": "US",
                    "linkedin_url": f"https://www.linkedin.com/company/{slug}-wrong"}
        return {"status": "ok", "hq_city": "Austin", "hq_country": "US",
                "linkedin_url": f"https://www.linkedin.com/company/{slug}"}


# ------------------------------------------------------------------ simulated web snapshot

def simulated_snapshot(domain: str = "acme.example", name: str = "Acme Widgets") -> dict:
    """A SIMULATED snapshot record in the websnap schema, small enough to reason about by hand."""
    from substitute.websnap import load_query_set, render_queries, url_key
    qs = load_query_set()
    queries = render_queries(qs, name, domain)
    results = [
        [{"rank": 1, "title": "Acme Widgets headquarters in Austin, Texas", "url": f"https://{domain}/about",
          "snippet": "Acme Widgets is headquartered in Austin, US."},
         {"rank": 2, "title": "Acme Widgets - Crunchbase", "url": "https://directory.example/acme",
          "snippet": "Company profile and headquarters."}],
        [{"rank": 1, "title": "Acme Widgets | LinkedIn", "url": "https://www.linkedin.com/company/acme-widgets/",
          "snippet": "Acme Widgets on LinkedIn. 51-200 employees."}],
        [{"rank": 1, "title": "Acme Widgets", "url": f"https://{domain}/", "snippet": "Widgets for everyone."}],
        [],
    ]
    pages = [
        {"url": f"https://{domain}/", "reason": "homepage", "http_status": 200, "latency_ms": 120, "error": None,
         "text": "Acme Widgets. Widgets for everyone. About us. Contact.", "truncated": False},
        {"url": f"https://{domain}/about", "reason": "about", "http_status": 200, "latency_ms": 130, "error": None,
         "text": "About Acme Widgets. Our headquarters are in Austin, Texas, US. "
                 "Follow us: https://www.linkedin.com/company/acme-widgets", "truncated": False},
        {"url": f"https://{domain}/contact", "reason": "contact", "http_status": 404, "latency_ms": 90,
         "error": None, "text": None, "truncated": False},
    ]
    for p in pages:
        p["url_key"] = url_key(p["url"])
        p["text_sha256"] = hashlib.sha256(p["text"].encode()).hexdigest() if p["text"] is not None else None
    return {
        "schema_version": 1, "kind": "web_snapshot", "provenance": "simulated", "provider_id": "sim_search",
        "query_set_version": qs["version"], "query_set_sha256": qs["sha256"],
        "company": {"domain": domain, "name": name}, "recorded_at": "2026-12-17T00:00:00Z",
        "searches": [{"template_index": i, "query": q, "http_status": 200, "latency_ms": 300 + i,
                      "price_micro_usd": 0, "price_basis": "SIMULATED", "error": None, "results": results[i]}
                     for i, q in enumerate(queries)],
        "pages": pages,
    }
