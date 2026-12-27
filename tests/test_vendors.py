"""Vendor adapters, mappers, record/replay cache, recording loop and simulated-vendor guard.

No test touches the network: every transport is a FakeTransport that counts calls.
Sample payloads follow the shapes documented by each vendor (read 2026-12-17).
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from substitute.netsafe import HttpResponse
from substitute.roster import Company
from substitute.schema import canonical_json
from substitute.vendors import get_adapter
from substitute.vendors.base import AbortRecording, cache_key, normalize_domain
from substitute.vendors.cache import AlreadyRecorded, SimulationGuardError, VendorStore
from substitute.vendors.record import plan_recording, record

try:
    from tests.synthetic import FakeTransport, SimulatedVendor, json_response
except ImportError:
    from synthetic import FakeTransport, SimulatedVendor, json_response

APOLLO_OK = json.dumps({"organization": {
    "name": "Apollo.io", "website_url": "http://www.apollo.io", "primary_domain": "apollo.io",
    "city": "San Francisco", "state": "California", "country": "United States",
    "linkedin_url": "https://www.linkedin.com/company/apolloio",
    "raw_address": "415 Mission St, Floor 37, San Francisco, California 94105, US"}})
CE_OK = json.dumps({"name": "Acme Analytics", "domain": "acme-analytics.example",
                    "location": {"country": {"code": "US", "name": "United States"},
                                 "state": {"id": 1416, "name": "California", "code": "US-CA"},
                                 "city": {"id": 125634, "name": "San Francisco"}},
                    "socials": {"linkedinUrl": "https://www.linkedin.com/company/acme-analytics-example"}})
TIMEOUT = HttpResponse(status=None, body=b"", latency_ms=10000, error="timeout", headers={}, final_url=None)


def companies(n):
    return [Company(f"dev-{i:03d}", "dev", "KNOWN", f"Synthetic {i}", f"synth-{i:02d}.example") for i in range(1, n + 1)]


class Mappers(unittest.TestCase):
    def test_apollo(self):
        a = get_adapter("apollo")
        m = a.map_response(json_response(200, APOLLO_OK))
        self.assertEqual(m, {"status": "ok", "hq_city": "San Francisco", "hq_country": "United States",
                             "linkedin_url": "https://www.linkedin.com/company/apolloio"})
        self.assertEqual(a.map_response(json_response(200, '{"organization": null}'))["status"], "not_found")
        self.assertEqual(a.map_response(json_response(200, '{}'))["status"], "not_found")
        self.assertEqual(a.map_response(json_response(404, '{}'))["status"], "not_found")
        self.assertEqual(a.map_response(json_response(500, 'oops'))["status"], "error")
        self.assertEqual(a.map_response(json_response(200, 'not json'))["status"], "error")
        self.assertEqual(a.map_response(TIMEOUT)["status"], "timeout")
        for status in (401, 403, 422, 429):
            with self.assertRaises(AbortRecording):
                a.map_response(json_response(status, '{}'))

    def test_companyenrich(self):
        c = get_adapter("companyenrich")
        m = c.map_response(json_response(200, CE_OK))
        self.assertEqual(m, {"status": "ok", "hq_city": "San Francisco", "hq_country": "US",
                             "linkedin_url": "https://www.linkedin.com/company/acme-analytics-example"})
        sparse = c.map_response(json_response(200, '{"domain": "x.example", "location": null}'))
        self.assertEqual(sparse, {"status": "ok", "hq_city": None, "hq_country": None, "linkedin_url": None})
        self.assertEqual(c.map_response(json_response(404, '{"title": "Not Found"}'))["status"], "not_found")
        for status in (401, 402, 429):
            with self.assertRaises(AbortRecording):
                c.map_response(json_response(status, '{}'))

    def test_untrusted_strings_are_sanitized(self):
        evil = json.dumps({"organization": {"city": "Austin\u0000\u001b[31m" + "x" * 500, "country": 42,
                                            "linkedin_url": ["not", "a", "string"]}})
        m = get_adapter("apollo").map_response(json_response(200, evil))
        self.assertNotIn("\u0000", m["hq_city"])
        self.assertNotIn("\u001b", m["hq_city"])
        self.assertLessEqual(len(m["hq_city"]), 200)
        self.assertEqual(m["hq_country"], "42")
        self.assertIsNone(m["linkedin_url"])

    def test_requests_keep_keys_out_of_urls(self):
        req = get_adapter("apollo").build_request("Apollo.IO", "KEY123")
        self.assertEqual(req.url, "https://api.apollo.io/api/v1/organizations/enrich?domain=apollo.io")
        self.assertEqual(req.headers["x-api-key"], "KEY123")
        req = get_adapter("companyenrich").build_request("stripe.com", "TOK")
        self.assertEqual(req.url, "https://api.companyenrich.com/v2/companies/enrich?domain=stripe.com")
        self.assertEqual(req.headers["authorization"], "Bearer TOK")
        self.assertNotIn("TOK", req.url)

    def test_prices_derived_from_snapshot(self):
        self.assertEqual(get_adapter("apollo").price_micro_usd, 19462)        # ceil(16_990_000 / 873)
        self.assertEqual(get_adapter("companyenrich").price_micro_usd, 9794)  # ceil(8_550_000 / 873)

    def test_cache_key(self):
        a, c = get_adapter("apollo"), get_adapter("companyenrich")
        self.assertEqual(cache_key(a, "Apollo.io"), cache_key(a, "apollo.io"))
        self.assertNotEqual(cache_key(a, "apollo.io"), cache_key(c, "apollo.io"))
        self.assertNotEqual(cache_key(a, "apollo.io"), cache_key(a, "apollo.com"))
        self.assertEqual(normalize_domain(" WWW.Example.COM "), "www.example.com")
        with self.assertRaises(ValueError):
            normalize_domain("https://example.com/path")


class StoreAndRecording(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.store = VendorStore(self.root / "vendor_cache", self.root / "vendor_raw")
        self.apollo = get_adapter("apollo")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def rec(self, adapter, comps, transport, **kw):
        args = dict(api_key="KEY", max_calls=100, max_micro_usd=10_000_000, mode="measured", terms_checked=True)
        args.update(kw)
        return record(adapter, comps, self.store, transport, **args)

    def test_zero_cap_sends_zero_requests(self):
        t = FakeTransport(lambda r: json_response(200, APOLLO_OK))
        for kw in ({"max_calls": 0}, {"max_micro_usd": 0}, {"max_micro_usd": 19461}):
            report = self.rec(self.apollo, companies(5), t, **kw)
            self.assertEqual(report["calls_made"], 0, kw)
        self.assertEqual(t.calls, [])

    def test_replay_is_byte_identical_and_no_rerecord(self):
        t = FakeTransport(lambda r: json_response(200, APOLLO_OK))
        report = self.rec(self.apollo, companies(3), t)
        self.assertEqual((report["calls_made"], len(t.calls)), (3, 3))
        key = cache_key(self.apollo, "synth-01.example")
        path = self.store.entry_path("apollo", key)
        stored = json.loads(path.read_bytes())
        self.assertEqual(path.read_bytes().decode("ascii"), canonical_json(stored))
        replayed = self.store.replay("apollo", key, mode="measured")
        self.assertEqual(canonical_json(replayed), canonical_json(stored["mapped"]))
        self.assertEqual(stored["provenance"], "recorded")
        self.assertEqual(stored["price_micro_usd"], 19462)
        self.assertTrue((self.root / "vendor_raw" / "apollo" / f"{key}.json").exists())
        with self.assertRaises(AlreadyRecorded):
            self.store.put(stored, b"{}")
        again = self.rec(self.apollo, companies(3), t)          # resume: nothing new to call
        self.assertEqual((again["calls_made"], again["already_recorded"], len(t.calls)), (0, 3, 3))

    def test_cap_and_resume(self):
        t = FakeTransport(lambda r: json_response(200, APOLLO_OK))
        first = self.rec(self.apollo, companies(5), t, max_calls=2)
        self.assertEqual((first["calls_made"], first["remaining"]), (2, 3))
        second = self.rec(self.apollo, companies(5), t, max_calls=10)
        self.assertEqual((second["calls_made"], second["already_recorded"]), (3, 2))
        self.assertEqual(len(t.calls), 5)

    def test_failures_replay_as_failures(self):
        t = FakeTransport(lambda r: TIMEOUT if "synth-01" in r.url else json_response(404, "{}"))
        self.rec(self.apollo, companies(2), t)
        k1, k2 = cache_key(self.apollo, "synth-01.example"), cache_key(self.apollo, "synth-02.example")
        self.assertEqual(self.store.replay("apollo", k1, mode="measured")["status"], "timeout")
        self.assertEqual(self.store.replay("apollo", k2, mode="measured")["status"], "not_found")

    def test_abort_status_stops_without_recording(self):
        t = FakeTransport(lambda r: json_response(429, "{}"))
        report = self.rec(self.apollo, companies(3), t)
        self.assertEqual((report["calls_made"], len(t.calls)), (0, 1))
        self.assertIn("429", report["stopped_reason"])
        self.assertEqual(self.store.pending_keys("apollo"), [])
        self.assertFalse(self.store.has("apollo", cache_key(self.apollo, "synth-01.example")))

    def test_interrupted_call_is_uncertain_and_never_retried(self):
        def boom(req):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.rec(self.apollo, companies(2), FakeTransport(boom))
        self.assertEqual(len(self.store.pending_keys("apollo")), 1)
        t = FakeTransport(lambda r: json_response(200, APOLLO_OK))
        report = self.rec(self.apollo, companies(2), t)
        self.assertEqual(report["uncertain"], 1)
        self.assertEqual(len(t.calls), 1)                         # only synth-02; synth-01 left for reconciliation
        self.assertNotIn("synth-01", t.calls[0].url)

    def test_measured_recording_requires_terms_and_key(self):
        t = FakeTransport(lambda r: json_response(200, APOLLO_OK))
        with self.assertRaises(ValueError):
            self.rec(self.apollo, companies(1), t, terms_checked=False)
        with self.assertRaises(ValueError):
            self.rec(self.apollo, companies(1), t, api_key="")
        self.assertEqual(t.calls, [])


class SimulatedGuard(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.store = VendorStore(self.root / "c", self.root / "r")
        self.sim = SimulatedVendor()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_simulated_vendor_cannot_record_or_replay_outside_mock(self):
        t = FakeTransport(lambda r: json_response(200, json.dumps(self.sim.simulated_answer("synth-01.example"))))
        with self.assertRaises(SimulationGuardError):
            record(self.sim, companies(1), self.store, t, api_key="k", max_calls=5, max_micro_usd=10**6,
                   mode="measured", terms_checked=True)
        self.assertEqual(t.calls, [])
        record(self.sim, companies(1), self.store, t, api_key="k", max_calls=5, max_micro_usd=10**6,
               mode="mock", terms_checked=False)
        key = cache_key(self.sim, "synth-01.example")
        entry = json.loads(self.store.entry_path("sim_vendor", key).read_text())
        self.assertEqual(entry["provenance"], "simulated")
        self.assertEqual(self.store.replay("sim_vendor", key, mode="mock")["status"], "ok")
        with self.assertRaises(SimulationGuardError):
            self.store.replay("sim_vendor", key, mode="measured")

    def test_simulated_vendor_is_not_in_the_registry(self):
        with self.assertRaises(KeyError):
            get_adapter("sim_vendor")


class DryRun(unittest.TestCase):
    def test_plan_without_roster_uses_planned_size(self):
        root = Path(tempfile.mkdtemp())
        try:
            store = VendorStore(root / "c", root / "r")
            p = plan_recording(get_adapter("apollo"), None, "dev", store, max_calls=0, max_micro_usd=0)
            self.assertEqual(p["companies"], 20)
            self.assertEqual(p["companies_source"], "planned size (no roster yet)")
            self.assertEqual(p["to_call"], 20)
            self.assertEqual(p["price_micro_usd"], 19462)
            self.assertEqual(p["ceiling_micro_usd"], 20 * 19462)
            self.assertEqual(p["effective_cap_calls"], 0)
            self.assertEqual(p["would_call"], 0)
            p2 = plan_recording(get_adapter("companyenrich"), companies(20), "dev", store,
                                max_calls=50, max_micro_usd=100_000)
            self.assertEqual((p2["effective_cap_calls"], p2["would_call"]), (10, 10))   # 100000 // 9794
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
