"""D26: the Gemini adapter, the Serper search adapter and `.env` loading. Offline: fake transports only."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from substitute.adapters.base import QuotaExhausted, TrialView
from substitute.adapters.gemini import GeminiAdapter
from substitute.adapters.http import PostResult
from substitute.dotenv import load_dotenv
from substitute.netsafe import HttpResponse
from substitute.protocol import action_schema
from substitute.vendors.base import AbortRecording
from substitute.websnap import SerperSearchAdapter

VIEW = TrialView("t-1", "SOLO", "NEUTRAL", "Acme", "acme.example", (), 0)
MSGS = [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "{}"}, {"role": "user", "content": "go"}]


def ok_body(text='{"action":"answer"}', finish="STOP", **extra):
    body = {"candidates": [{"content": {"parts": [{"text": "thinking", "thought": True}, {"text": text}]},
                            "finishReason": finish}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 50, "thoughtsTokenCount": 10},
            "modelVersion": "gemini-test", "responseId": "r-1"}
    body.update(extra)
    return json.dumps(body).encode()


def err_body(code, retry=None, per_day=False):
    details = []
    if retry:
        details.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": retry})
    if per_day:
        details.append({"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                        "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]})
    return json.dumps({"error": {"code": code, "message": "quota", "details": details}}).encode()


class Script:
    def __init__(self, *results):
        self.results, self.calls = list(results), []

    def __call__(self, url, headers, body, timeout_s):
        self.calls.append((url, headers, json.loads(body)))
        return self.results.pop(0)


def adapter(transport, **kw):
    sleeps = []
    a = GeminiAdapter("gemini-test-lite", api_key="k-secret", list_price_in_micro_per_mtok=250_000,
                      list_price_out_micro_per_mtok=1_500_000, price_source="test", transport=transport,
                      sleep=sleeps.append, clock=lambda: 0.0, rpm=60, **kw)
    return a, sleeps


class Gemini(unittest.TestCase):
    def test_request_shape_and_reply(self):
        t = Script(PostResult(200, ok_body(), 120, None))
        a, _ = adapter(t)
        r = a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        url, headers, body = t.calls[0]
        self.assertTrue(url.endswith("/models/gemini-test-lite:generateContent"))
        self.assertEqual(headers["x-goog-api-key"], "k-secret")
        self.assertNotIn("k-secret", url)
        self.assertEqual([c["role"] for c in body["contents"]], ["user", "model", "user"])
        g = body["generationConfig"]
        self.assertEqual((g["temperature"], g["seed"], g["responseMimeType"]), (1.0, 1729, "application/json"))
        self.assertIn("responseJsonSchema", g)
        self.assertEqual(r.text, '{"action":"answer"}')                 # thought parts are dropped
        self.assertEqual((r.input_tokens, r.output_tokens, r.cost_micro_usd), (1000, 60, 0))
        self.assertEqual(r.detail["list_price_equivalent_micro_usd"], 340)  # 1000*0.25 + 60*1.5 = 340
        self.assertEqual(r.detail["response_id"], "r-1")
        self.assertFalse(a.billed)
        self.assertNotIn("k-secret", json.dumps(a.describe()))

    def test_json_mode_drops_the_schema(self):
        t = Script(PostResult(200, ok_body(), 1, None))
        a, _ = adapter(t, schema_mode="json")
        a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        self.assertNotIn("responseJsonSchema", t.calls[0][2]["generationConfig"])

    def test_rate_limits_are_waited_out_and_resent(self):
        t = Script(PostResult(429, err_body(429, retry="7s"), 1, None), PostResult(503, b"", 1, None),
                   PostResult(200, ok_body(), 1, None))
        a, sleeps = adapter(t)
        r = a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        self.assertIsNone(r.error)
        self.assertEqual(len(t.calls), 3)
        self.assertEqual(r.detail["rate_limit_waits"], 2)
        self.assertIn(7.0, sleeps)

    def test_daily_quota_stops_the_run(self):
        a, _ = adapter(Script(PostResult(429, err_body(429, per_day=True), 1, None)))
        with self.assertRaises(QuotaExhausted):
            a.respond(VIEW, MSGS, action_schema(("lookup_a",)))

    def test_retries_are_bounded(self):
        a, _ = adapter(Script(*[PostResult(503, b"", 1, None)] * 3), max_retries=2)
        r = a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        self.assertEqual(r.error, "server_error")

    def test_safety_stops_and_blocked_prompts_are_refusals(self):
        a, _ = adapter(Script(PostResult(200, ok_body(finish="SAFETY"), 1, None)))
        self.assertEqual(a.respond(VIEW, MSGS, action_schema(("lookup_a",))).error, "refusal")
        blocked = json.dumps({"promptFeedback": {"blockReason": "OTHER"}, "usageMetadata": {}}).encode()
        a, _ = adapter(Script(PostResult(200, blocked, 1, None)))
        self.assertEqual(a.respond(VIEW, MSGS, action_schema(("lookup_a",))).error, "refusal")

    def test_bad_request_is_reported_not_retried(self):
        t = Script(PostResult(400, err_body(400), 1, None))
        a, _ = adapter(t)
        r = a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        self.assertEqual((r.error, len(t.calls)), ("bad_response", 1))

    def test_pacing(self):
        now = [0.0]
        sleeps = []
        t = Script(PostResult(200, ok_body(), 1, None), PostResult(200, ok_body(), 1, None))
        a = GeminiAdapter("gemini-test-lite", api_key="k", transport=t, sleep=sleeps.append, clock=lambda: now[0],
                          rpm=6)
        a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        now[0] = 4.0
        a.respond(VIEW, MSGS, action_schema(("lookup_a",)))
        self.assertEqual(sleeps, [6.0])                                  # 10 s gap at 6 rpm, 4 s already passed

    def test_bad_model_ids_are_refused(self):
        for bad in ("", "../x", "Gemini Pro", "a" * 100):
            with self.assertRaises(ValueError):
                GeminiAdapter(bad, api_key="k")


class Serper(unittest.TestCase):
    def test_request_and_parse(self):
        req = SerperSearchAdapter().build_request("acme headquarters", "s-key", 10)
        self.assertEqual((req.method, req.url), ("POST", "https://google.serper.dev/search"))
        self.assertEqual(req.headers["x-api-key"], "s-key")
        self.assertNotIn("s-key", req.url)
        self.assertEqual(json.loads(req.body), {"q": "acme headquarters", "num": 10})
        body = json.dumps({"organic": [{"title": "Acme <b>HQ</b>", "link": "https://acme.example/about",
                                        "snippet": "Based in <b>Springfield</b>"},
                                       {"title": "bad", "link": "javascript:alert(1)"},
                                       {"title": "x", "link": "ftp://x"}],
                           "knowledgeGraph": {"attributes": {"Headquarters": "Springfield"}}}).encode()
        results, err = SerperSearchAdapter().parse(HttpResponse(200, body, 10, None, {}, None))
        self.assertIsNone(err)
        self.assertEqual([r["url"] for r in results], ["https://acme.example/about"])
        self.assertEqual(results[0]["rank"], 1)
        self.assertNotIn("<b>", results[0]["snippet"])
        self.assertNotIn("knowledge", json.dumps(results).lower())       # organic results only (D26)

    def test_auth_and_credit_errors_abort(self):
        for status in (401, 403, 429):
            with self.assertRaises(AbortRecording):
                SerperSearchAdapter().parse(HttpResponse(status, b"", 1, None, {}, None))
        self.assertEqual(SerperSearchAdapter().parse(HttpResponse(500, b"", 1, None, {}, None)), ([], "http_500"))


class DotEnv(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def write(self, text):
        p = self.dir / ".env"
        p.write_text(text, encoding="utf-8")
        return p

    def test_loads_only_known_names_without_overriding(self):
        p = self.write('# c\nGEMINI_API_KEY="g-1"\nexport SERPER_API_KEY=s-1\nAPOLLO_API_KEY=\nOTHER=x\n'
                       "COMPANYENRICH_API_KEY='c-1'\n")
        env = {"SERPER_API_KEY": "already"}
        loaded = load_dotenv(p, env)
        self.assertEqual(sorted(loaded), ["COMPANYENRICH_API_KEY", "GEMINI_API_KEY"])
        self.assertEqual(env, {"SERPER_API_KEY": "already", "GEMINI_API_KEY": "g-1", "COMPANYENRICH_API_KEY": "c-1"})

    def test_switch_and_missing_file(self):
        p = self.write("GEMINI_API_KEY=g\n")
        self.assertEqual(load_dotenv(p, {"SUBSTITUTE_NO_DOTENV": "1"}), [])
        self.assertEqual(load_dotenv(self.dir / "none", {}), [])


if __name__ == "__main__":
    unittest.main()
