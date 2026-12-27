"""Web snapshot: query set, HTML extraction, bounded replay, recording with a fake transport, URL safety."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from substitute.netsafe import UnsafeURL, check_public_url
from substitute.roster import Company
from substitute.schema import canonical_json
from substitute.vendors.cache import SimulationGuardError
from substitute.websnap import (BraveSearchAdapter, SnapshotStore, WebSnapshot, html_to_text, load_query_set,
                                plan_snapshots, record_snapshots, render_queries, url_key)

try:
    from tests.synthetic import FakeTransport, json_response, simulated_snapshot
except ImportError:
    from synthetic import FakeTransport, json_response, simulated_snapshot

from substitute.netsafe import HttpResponse


def public_resolver(host):
    if host in ("localhost",):
        return ["127.0.0.1"]
    return ["93.184.216.34"]


class QuerySet(unittest.TestCase):
    def test_query_set_and_rendering(self):
        qs = load_query_set()
        self.assertEqual(qs["version"], "q1")
        self.assertEqual(len(qs["sha256"]), 64)
        self.assertEqual(render_queries(qs, "Acme Widgets", "acme.example"),
                         ["Acme Widgets headquarters", "Acme Widgets linkedin", "acme.example", "Acme Widgets company"])
        # untrusted names cannot smuggle control characters or unbounded length into queries
        q = render_queries(qs, "Evil\u0000\nCo" + "x" * 300, "evil.example")[0]
        self.assertNotIn("\u0000", q)
        self.assertNotIn("\n", q)
        self.assertLessEqual(len(q), 200)


class HtmlAndUrls(unittest.TestCase):
    def test_html_to_text(self):
        html = (b"<html><head><title>Acme</title><style>.x{}</style><script>var s='secret';</script></head>"
                b"<body><h1>About&nbsp;Acme</h1><p>HQ: Austin &amp; more</p><a href='/about'>About</a>"
                b"<a href='https://other.example/contact'>c</a></body></html>")
        text, links = html_to_text(html, "text/html; charset=utf-8")
        self.assertIn("About Acme", text)
        self.assertIn("HQ: Austin & more", text)
        self.assertNotIn("secret", text)
        self.assertNotIn(".x{}", text)
        self.assertEqual(links, ["/about", "https://other.example/contact"])

    def test_url_key(self):
        self.assertEqual(url_key("https://WWW.Example.com/About/#team"), url_key("http://example.com/about"))
        self.assertNotEqual(url_key("https://example.com/about"), url_key("https://example.com/about?x=1"))
        self.assertEqual(url_key("https://example.com"), url_key("https://example.com/"))

    def test_check_public_url(self):
        for bad in ("file:///etc/passwd", "ftp://example.com/", "http://localhost/", "http://127.0.0.1/",
                    "http://10.1.2.3/", "http://[::1]/", "http://example.com:8080/", "http://169.254.169.254/",
                    "javascript:alert(1)", "http://user:pass@example.com/"):
            with self.assertRaises(UnsafeURL, msg=bad):
                check_public_url(bad, resolver=public_resolver)
        check_public_url("https://example.com/about", resolver=public_resolver)
        with self.assertRaises(UnsafeURL):
            check_public_url("https://sneaky.example/", resolver=lambda h: ["10.0.0.5"])


class Replay(unittest.TestCase):
    def setUp(self):
        self.record = simulated_snapshot()

    def test_search_is_deterministic_and_bounded(self):
        snap = WebSnapshot(self.record, mode="mock")
        a = snap.web_search("Acme Widgets headquarters")
        b = snap.web_search("Acme Widgets headquarters")
        self.assertEqual(a, b)
        self.assertEqual(a["source"], "web_snapshot")
        self.assertEqual(a["recorded_at"], "2026-12-17T00:00:00Z")
        urls = [r["url"] for r in a["results"]]
        self.assertEqual(urls[0], "https://acme.example/about")      # highest token overlap, then first seen
        self.assertLessEqual(len(urls), 10)
        self.assertEqual(len(urls), len(set(urls)))

    def test_no_match_and_not_in_snapshot_are_counted(self):
        snap = WebSnapshot(self.record, mode="mock")
        self.assertEqual(snap.web_search("zzz qqq")["results"], [])
        self.assertEqual(snap.web_fetch("https://elsewhere.example/"), {"error": "not_in_snapshot"})
        self.assertEqual(snap.web_fetch("https://acme.example/contact")["error"], "fetch_failed_at_recording")
        stats = snap.stats()
        self.assertEqual((stats["no_match"], stats["not_in_snapshot"]), (1, 1))
        self.assertEqual(stats["queries"], ["zzz qqq"])

    def test_fetch_returns_stored_text_for_url_variants(self):
        snap = WebSnapshot(self.record, mode="mock")
        page = snap.web_fetch("http://www.acme.example/about/")
        stored = [p for p in self.record["pages"] if p["reason"] == "about"][0]
        self.assertEqual(page["text"].encode("utf-8"), stored["text"].encode("utf-8"))
        self.assertEqual(page["url"], stored["url"])

    def test_bad_queries_rejected(self):
        snap = WebSnapshot(self.record, mode="mock")
        for bad in ("x" * 201, "", "  ", 42, "a\u0000b"):
            with self.assertRaises(ValueError):
                snap.web_search(bad)
        with self.assertRaises(ValueError):
            snap.web_fetch("not a url")

    def test_simulated_snapshot_refused_in_measured_mode(self):
        with self.assertRaises(SimulationGuardError):
            WebSnapshot(self.record, mode="measured")


class Recording(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.store = SnapshotStore(self.root / "websnap", self.root / "web_raw")
        self.adapter = BraveSearchAdapter()
        self.company = Company("dev-001", "dev", "KNOWN", "Acme Widgets", "acme.example")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def respond(self, req):
        u = req.url
        if u.startswith(self.adapter.endpoint):
            return json_response(200, json.dumps({"web": {"results": [
                {"title": "Acme about", "url": "https://acme.example/about", "description": "HQ Austin"},
                {"title": "Local", "url": "http://127.0.0.1/admin", "description": "should never be fetched"},
                {"title": "Acme profile", "url": "https://directory.example/acme", "description": "profile"},
                {"title": "Acme LinkedIn", "url": "https://www.linkedin.com/company/acme-widgets/",
                 "description": "Acme on LinkedIn"}]}}))
        if u.endswith("/robots.txt"):
            return HttpResponse(404, b"", 5, None, {}, u)
        html = {"https://acme.example/": b"<a href='/about'>About</a><a href='/contact-us'>Contact</a>Welcome",
                "https://acme.example/about": b"<p>" + b"Austin " * 4000 + b"</p>",
                "https://directory.example/acme": b"<p>Acme Widgets, Austin, US</p>"}.get(u)
        if html is None:
            return HttpResponse(404, b"", 7, None, {"content-type": "text/html"}, u)
        return HttpResponse(200, html, 30, None, {"content-type": "text/html; charset=utf-8"}, u)

    def run_record(self, transport, **kw):
        args = dict(api_key="KEY", max_calls=100, max_micro_usd=1_000_000, price_micro_usd=5000,
                    price_source="test price", mode="measured", terms_checked=True, resolver=public_resolver)
        args.update(kw)
        return record_snapshots(self.adapter, [self.company], self.store, transport, **args)

    def test_zero_cap_sends_zero_requests(self):
        t = FakeTransport(self.respond)
        for kw in ({"max_calls": 0}, {"max_micro_usd": 0}, {"max_micro_usd": 4999}):
            self.assertEqual(self.run_record(t, **kw)["requests_made"], 0, kw)
        self.assertEqual(t.calls, [])

    def test_full_snapshot_record_and_replay(self):
        t = FakeTransport(self.respond)
        report = self.run_record(t)
        self.assertEqual(report["completed"], 1)
        self.assertEqual(report["searches_made"], 4)
        self.assertEqual(report["search_spend_micro_usd"], 20000)
        self.assertFalse(any("127.0.0.1" in c.url for c in t.calls))
        self.assertTrue(all("KEY" not in c.url for c in t.calls))
        rec = self.store.load(self.company.domain, self.adapter.provider_id)
        path = self.store.path_for(self.company.domain, self.adapter.provider_id)
        self.assertEqual(path.read_bytes().decode("ascii"), canonical_json(rec))
        self.assertEqual(rec["provenance"], "recorded")
        self.assertEqual(len(rec["searches"]), 4)
        reasons = sorted(p["reason"] for p in rec["pages"])
        # top 3 results per query = about (already fetched as "about"), the unsafe local URL, the directory
        self.assertEqual(reasons, ["about", "contact", "homepage", "result", "result"])
        self.assertEqual(len(rec["searches"][0]["results"]), 4)
        local = [p for p in rec["pages"] if "127.0.0.1" in p["url"]]
        self.assertEqual(local[0]["error"], "unsafe_url")
        about = [p for p in rec["pages"] if p["reason"] == "about"][0]
        self.assertEqual(len(about["text"]), 20000)
        self.assertTrue(about["truncated"])
        snap = WebSnapshot(rec, mode="measured")
        self.assertEqual(snap.web_fetch("https://acme.example/about")["text"], about["text"])
        self.assertEqual(len(self.store.snapshot_hash()), 64)

    def test_resume_never_repeats_a_search(self):
        t = FakeTransport(self.respond)
        first = self.run_record(t, max_calls=2)                      # two searches, then out of calls
        self.assertEqual((first["requests_made"], first["completed"]), (2, 0))
        second = self.run_record(t)
        self.assertEqual(second["searches_made"], 2)
        self.assertEqual(sum(1 for c in t.calls if c.url.startswith(self.adapter.endpoint)), 4)
        self.assertEqual(second["completed"], 1)

    def test_measured_recording_requires_price_terms_and_key(self):
        t = FakeTransport(self.respond)
        for kw in ({"price_micro_usd": None}, {"terms_checked": False}, {"api_key": ""}):
            with self.assertRaises(ValueError, msg=kw):
                self.run_record(t, **kw)
        self.assertEqual(t.calls, [])


class DryRun(unittest.TestCase):
    def test_plan_counts(self):
        root = Path(tempfile.mkdtemp())
        try:
            store = SnapshotStore(root / "w", root / "r")
            p = plan_snapshots(BraveSearchAdapter(), None, "dev", store, max_calls=0, max_micro_usd=0,
                               price_micro_usd=None)
            self.assertEqual(p["companies"], 20)
            self.assertEqual(p["searches"], 80)
            self.assertEqual(p["page_fetch_ceiling"], 300)
            self.assertIsNone(p["search_price_ceiling_micro_usd"])
            self.assertIn("unknown", p["price_status"])
            self.assertEqual(p["effective_cap_requests"], 0)
            p2 = plan_snapshots(BraveSearchAdapter(), None, "pilot", store, max_calls=10, max_micro_usd=0,
                                price_micro_usd=5000)
            self.assertEqual(p2["search_price_ceiling_micro_usd"], 160 * 5000)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
