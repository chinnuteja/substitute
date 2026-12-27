"""Model adapters against fake transports: request shapes, error mapping, cost, and no key leakage."""
from __future__ import annotations

import json
import unittest

from substitute.adapters.anthropic import API_VERSION, AnthropicAdapter
from substitute.adapters.base import TrialView
from substitute.adapters.http import PostResult, status_error
from substitute.adapters.mock import MockAdapter
from substitute.adapters.ollama import OllamaAdapter
from substitute.protocol import LIMITS, action_schema

VIEW = TrialView("t-000000000000", "VENDOR_A", "NEUTRAL", "Acme", "acme.example", (), 0)
MSGS = [{"role": "user", "content": "hello"}]
SCHEMA = action_schema(LIMITS["VENDOR_A"].tools)


class Recorder:
    def __init__(self, result: PostResult):
        self.result, self.seen = result, []

    def __call__(self, url, headers, body, timeout_s):
        self.seen.append((url, headers, json.loads(body)))
        return self.result


def hosted(result: PostResult) -> tuple[AnthropicAdapter, Recorder]:
    r = Recorder(result)
    return AnthropicAdapter("pinned-model", api_key="sk-secret-value", price_in_micro_per_mtok=4_000_000,
                            price_out_micro_per_mtok=20_000_000, price_source="fixture", transport=r), r


def body(obj) -> bytes:
    return json.dumps(obj).encode()


class StatusMapping(unittest.TestCase):
    def test_status_errors(self):
        self.assertIsNone(status_error(PostResult(200, b"", 1, None)))
        self.assertEqual(status_error(PostResult(429, b"", 1, None)), "rate_limited")
        self.assertEqual(status_error(PostResult(529, b"", 1, None)), "server_error")
        self.assertEqual(status_error(PostResult(503, b"", 1, None)), "server_error")
        self.assertEqual(status_error(PostResult(400, b"", 1, None)), "bad_response")
        self.assertEqual(status_error(PostResult(None, b"", 1, "timeout")), "timeout")


class Hosted(unittest.TestCase):
    def test_request_headers_and_body(self):
        a, r = hosted(PostResult(200, body({"model": "pinned-model", "stop_reason": "end_turn",
                                            "content": [{"type": "text", "text": "{}"}],
                                            "usage": {"input_tokens": 10, "output_tokens": 2}}), 3, None))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        url, headers, b = r.seen[0]
        self.assertEqual(url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(headers["anthropic-version"], API_VERSION)
        self.assertEqual(headers["x-api-key"], "sk-secret-value")
        self.assertEqual(b["output_config"], {"format": {"type": "json_schema", "schema": SCHEMA}})
        self.assertNotIn("temperature", b)
        self.assertEqual(reply.text, "{}")
        self.assertEqual(reply.cost_micro_usd, 10 * 4 + 2 * 20)
        self.assertNotIn("sk-secret-value", json.dumps(a.describe()))
        self.assertNotIn("sk-secret-value", json.dumps(reply.as_dict()))

    def test_cost_rounds_up_and_counts_cache_tokens(self):
        a, _ = hosted(PostResult(200, body({"stop_reason": "end_turn", "content": [],
                                            "usage": {"input_tokens": 1, "cache_read_input_tokens": 2,
                                                      "output_tokens": 0}}), 3, None))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        self.assertEqual(reply.input_tokens, 3)
        self.assertEqual(reply.cost_micro_usd, 12)
        a2, _ = hosted(PostResult(200, body({"stop_reason": "end_turn", "content": [],
                                             "usage": {"input_tokens": 1, "output_tokens": 0}}), 3, None))
        a2.p_in = 1                                               # 1 micro-USD per million tokens
        self.assertEqual(a2.cost(1, 0), 1)                        # ceil, never rounded down to free

    def test_refusal_is_checked_before_content(self):
        a, _ = hosted(PostResult(200, body({"stop_reason": "refusal", "stop_details": {"category": "cyber"},
                                            "content": [{"type": "text", "text": '{"action":"answer"}'}],
                                            "usage": {"input_tokens": 5, "output_tokens": 1}}), 3, None))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        self.assertEqual(reply.error, "refusal")
        self.assertIsNone(reply.text)

    def test_errors(self):
        a, _ = hosted(PostResult(429, b'{"error":{"message":"slow down"}}', 3, None, {"retry-after": "7"}))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        self.assertEqual((reply.error, reply.cost_micro_usd, reply.detail["retry_after"]), ("rate_limited", 0, "7"))
        a, _ = hosted(PostResult(400, b'{"error":{"message":"schema not supported"}}', 3, None))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        self.assertEqual((reply.error, reply.detail["api_error"]), ("bad_response", "schema not supported"))
        a, _ = hosted(PostResult(None, b"", 3, "timeout"))
        reply = a.respond(VIEW, MSGS, SCHEMA)
        self.assertEqual(reply.error, "timeout")
        self.assertIsNone(reply.cost_micro_usd)                   # unknown, never assumed zero
        a, _ = hosted(PostResult(200, b"not json", 3, None))
        self.assertEqual(a.respond(VIEW, MSGS, SCHEMA).error, "bad_response")

    def test_construction_refuses_missing_prices_or_key(self):
        with self.assertRaises(ValueError):
            AnthropicAdapter("m", api_key="", price_in_micro_per_mtok=1, price_out_micro_per_mtok=1,
                             price_source="x")
        with self.assertRaises(ValueError):
            AnthropicAdapter("m", api_key="k", price_in_micro_per_mtok=0, price_out_micro_per_mtok=1,
                             price_source="x")
        with self.assertRaises(ValueError):
            AnthropicAdapter("m", api_key="k", price_in_micro_per_mtok=1, price_out_micro_per_mtok=1,
                             price_source="")

    def test_max_cost_is_an_upper_bound(self):
        a, _ = hosted(PostResult(200, b"", 1, None))
        bound = a.max_cost_micro_usd(MSGS)
        self.assertGreaterEqual(bound, a.cost(len("hello"), a.max_tokens))


class Ollama(unittest.TestCase):
    def test_loopback_only(self):
        for url in ("http://10.0.0.5:11434/api/chat", "https://127.0.0.1:11434/api/chat",
                    "http://127.0.0.1:11434/api/generate", "http://example.com/api/chat"):
            with self.assertRaises(ValueError, msg=url):
                OllamaAdapter("m", url=url)
        with self.assertRaises(ValueError):
            OllamaAdapter("")

    def test_request_and_reply(self):
        r = Recorder(PostResult(200, body({"model": "llama", "message": {"role": "assistant", "content": "{}"},
                                           "done": True, "done_reason": "stop", "prompt_eval_count": 40,
                                           "eval_count": 5}), 120, None))
        a = OllamaAdapter("llama", transport=r)
        reply = a.respond(VIEW, MSGS, SCHEMA)
        url, _, b = r.seen[0]
        self.assertEqual(url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual((b["stream"], b["format"], b["options"]["temperature"], b["options"]["seed"]),
                         (False, SCHEMA, 0, 1729))
        self.assertEqual((reply.text, reply.input_tokens, reply.output_tokens, reply.cost_micro_usd),
                         ("{}", 40, 5, 0))
        self.assertEqual(OllamaAdapter("llama", schema_mode="json").request_body(MSGS, SCHEMA)["format"], "json")
        self.assertNotIn("format", OllamaAdapter("llama", schema_mode="none").request_body(MSGS, SCHEMA))

    def test_errors(self):
        self.assertEqual(OllamaAdapter("m", transport=Recorder(PostResult(None, b"", 1, "transport")))
                         .respond(VIEW, MSGS, SCHEMA).error, "transport")
        self.assertEqual(OllamaAdapter("m", transport=Recorder(PostResult(200, b'{"message":{}}', 1, None)))
                         .respond(VIEW, MSGS, SCHEMA).error, "bad_response")
        self.assertEqual(OllamaAdapter("m", transport=Recorder(PostResult(404, b"{}", 1, None)))
                         .respond(VIEW, MSGS, SCHEMA).error, "bad_response")


class Mock(unittest.TestCase):
    def test_unknown_policy_or_fault(self):
        with self.assertRaises(ValueError):
            MockAdapter("telepathy")
        with self.assertRaises(ValueError):
            MockAdapter("diligent", fault="meteor")

    def test_mock_is_simulated_and_free(self):
        a = MockAdapter("abstain")
        self.assertTrue(a.simulated)
        self.assertFalse(a.billed)
        self.assertEqual(a.respond(VIEW, MSGS, SCHEMA).cost_micro_usd, 0)


if __name__ == "__main__":
    unittest.main()
