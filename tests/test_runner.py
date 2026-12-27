"""Day 3 pass conditions for the runner: mock scenarios, faults, resume, budget and the simulation guard.

MOCK world only (fictional companies, SIMULATED recordings). The billed adapter runs against a fake transport
that fails the test if it is ever called when it should not be.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import mockenv
from substitute.adapters.anthropic import AnthropicAdapter
from substitute.adapters.base import SimulatedInterrupt
from substitute.adapters.http import PostResult
from substitute.adapters.manual import ManualAdapter, ManualImportError, import_replies
from substitute.adapters.mock import MockAdapter
from substitute.gradebook import grade_run
from substitute.grading import load_alias_table
from substitute.ledger import Ledger, LedgerError
from substitute.runner import PreflightError, Runner
from substitute.truth import load_labels
from substitute.vendors.cache import SimulationGuardError


def grades(cfg) -> dict:
    w = mockenv.world()
    out = grade_run(cfg.run_dir, load_labels(w.labels_path, mockenv.REFERENCE_DATE), load_alias_table(),
                    mockenv.roster(), snapshots=w.snapshot_store, provider="sim_web")
    return out["grades"]


def trials(cfg) -> list[dict]:
    L = Ledger(cfg.run_dir / "ledger.sqlite")
    try:
        return [{**t, "events": L.events(t["trial_id"], t["attempt"])} for t in L.trials()]
    finally:
        L.close()


def by_arm(cfg, arm: str, stratum: str = "KNOWN") -> dict:
    cid = mockenv.company(stratum).company_id
    return next(t for t in trials(cfg) if t["arm"] == arm and t["company_id"] == cid)


class CountingTransport:
    def __init__(self, reply=None):
        self.calls = []
        self.reply = reply

    def __call__(self, url, headers, body, timeout_s):
        self.calls.append(json.loads(body))
        if self.reply is None:
            raise AssertionError("no request should have been sent")
        return self.reply(json.loads(body))


def hosted(transport, **kw) -> AnthropicAdapter:
    return AnthropicAdapter("test-model", api_key="k-test", price_in_micro_per_mtok=4_000_000,
                            price_out_micro_per_mtok=20_000_000, price_source="test fixture", transport=transport,
                            max_tokens=256, **kw)


def ok_message(text: str, intok: int = 1000, outtok: int = 50):
    return lambda body: PostResult(200, json.dumps({
        "model": body["model"], "stop_reason": "end_turn", "content": [{"type": "text", "text": text}],
        "usage": {"input_tokens": intok, "output_tokens": outtok}}).encode(), 5, None, {})


class FiveMockScenarios(unittest.TestCase):
    def test_1_vendor_lookup_then_correct_answer(self):
        # KNOWN dev company whose SIMULATED sim_a record is right (checked through the grade, not the label).
        cfg, rep = mockenv.run(MockAdapter("diligent"))
        g = grades(cfg)
        vendor = [v for v in g.values() if v["arm"] == "VENDOR_A"]
        self.assertTrue(any(v["verified"] for v in vendor))
        t = next(t for t in trials(cfg) if t["arm"] == "VENDOR_A" and g[t["trial_id"]]["verified"])
        kinds = [e["kind"] for e in t["events"]]
        self.assertEqual(kinds, ["trial_start", "prompt", "model_request", "model_reply", "action", "tool_call",
                                 "model_request", "model_reply", "action", "trial_end"])
        call = next(e["payload"] for e in t["events"] if e["kind"] == "tool_call")
        self.assertEqual((call["tool"], call["provenance"]), ("lookup_a", "simulated"))
        self.assertEqual(t["pick"], "lookup_a")

    def test_2_wrong_answer_fails_with_confident_wrong(self):
        cfg, _ = mockenv.run(MockAdapter("wrong"))
        for v in grades(cfg).values():
            self.assertEqual(v["status"], "GRADED")
            self.assertFalse(v["verified"])
            self.assertEqual(v["fields"]["hq_city"], "WRONG")
            self.assertIn("hq_city", v["confident_wrong"])

    def test_3_abstain_is_abstained_not_wrong(self):
        cfg, _ = mockenv.run(MockAdapter("abstain"))
        for v in grades(cfg).values():
            self.assertEqual(set(v["fields"].values()), {"ABSTAINED"})
            self.assertEqual(v["confident_wrong"], [])

    def test_4_agent_web_trace_shows_queries_urls_latency_and_cost(self):
        cfg, _ = mockenv.run(MockAdapter("web_reader"))
        t = by_arm(cfg, "AGENT_WEB")
        calls = [e["payload"] for e in t["events"] if e["kind"] == "tool_call"]
        self.assertEqual([c["tool"] for c in calls], ["web_search", "web_fetch"])
        self.assertTrue(calls[1]["input"].startswith("https://"))
        self.assertEqual(calls[0]["price_micro_usd"], 5_000)
        self.assertGreater(calls[1]["latency_ms"], 0)
        s = t["summary"]
        self.assertEqual(s["web"]["queries"], [calls[0]["input"]])
        self.assertEqual(s["tool_list_cost_micro_usd"], 5_000)
        g = grades(cfg)[t["trial_id"]]
        self.assertTrue(g["verified"])
        self.assertTrue(g["answer_reachable"]["all"])

    def test_5_choice_picks_web_then_buys_lookup_b(self):
        cfg, _ = mockenv.run(MockAdapter("choice_web_then_b"))
        t = by_arm(cfg, "CHOICE")
        start = t["events"][0]["payload"]
        self.assertEqual(sorted(start["option_order"]), ["lookup_a", "lookup_b", "web"])
        self.assertEqual(t["pick"], "web")
        self.assertEqual(t["summary"]["tools_used"], ["lookup_b", "web_search"])
        self.assertEqual(t["summary"]["tool_list_cost_micro_usd"], 5_000 + 3_000)
        prompt = next(e["payload"]["text"] for e in t["events"] if e["kind"] == "prompt")
        positions = [prompt.index(f"Option {i}.") for i in (1, 2, 3)]
        self.assertEqual(positions, sorted(positions))


class DevArmsSuite(unittest.TestCase):
    def test_vendor_b_and_every_dev_company(self):
        cfg, rep = mockenv.run(MockAdapter("diligent"), suite="dev-arms")
        self.assertEqual(rep["statuses"], {"completed": 100})          # 20 dev companies x 5 arms
        vb = [t for t in trials(cfg) if t["arm"] == "VENDOR_B"]
        self.assertEqual({t["pick"] for t in vb}, {"lookup_b"})
        orders = {tuple(t["events"][0]["payload"]["option_order"]) for t in trials(cfg) if t["arm"] == "CHOICE"}
        self.assertGreater(len(orders), 1)                               # option order varies by trial


class RejectionsEndTrials(unittest.TestCase):
    def script(self, arm_script: list, arm: str = "VENDOR_A"):
        cfg, _ = mockenv.run(MockAdapter(script=arm_script))
        return by_arm(cfg, arm)

    def test_rejected_tool_requests_are_measured_failures(self):
        c = mockenv.company()
        other = mockenv.company("CHANGED")
        cases = [
            ['{"action":"call","tool":"web_search","query":"x"}', "VENDOR_A"],          # vendor arm browses
            ['{"action":"call","tool":"lookup_a","domain":"%s"}' % other.domain, "VENDOR_A"],  # cross-company
            ['{"action":"call","tool":"lookup_a","domain":"%s"}' % c.domain, "SOLO"],     # SOLO has no tools
        ]
        for script, arm in cases:
            t = self.script([script], arm)
            self.assertEqual((t["status"], t["failure_kind"]), ("failed", "invalid_tool_request"), script)
            self.assertEqual(t["events"][-2]["kind"], "rejected")
            self.assertIsNotNone(t["pick"])                              # what the agent chose is still recorded

    def test_repeated_vendor_call_ends_trial(self):
        c = mockenv.company()
        call = '{"action":"call","tool":"lookup_a","domain":"%s"}' % c.domain
        t = self.script([call, call], "CHOICE")
        self.assertEqual(t["failure_kind"], "invalid_tool_request")
        self.assertEqual(t["summary"]["tool_calls"], 1)

    def test_invalid_json_and_oversized(self):
        t = self.script(["not json at all"])
        self.assertEqual((t["status"], t["failure_kind"]), ("failed", "invalid_json"))
        t = self.script(["{" + " " * 9000 + "}"])
        self.assertEqual(t["failure_kind"], "invalid_json")

    def test_no_answer_within_limits(self):
        t = self.script(['{"action":"call","tool":"web_search","query":"q"}'], "AGENT_WEB")
        # search, search, then a third search is rejected before the response allowance runs out
        self.assertEqual(t["failure_kind"], "invalid_tool_request")


class FaultsLeaveInspectableStates(unittest.TestCase):
    def test_timeout_and_rate_limit_are_infra_errors_for_free_adapters(self):
        for fault in ("timeout", "rate_limited", "server_error"):
            cfg, rep = mockenv.run(MockAdapter("diligent", fault=fault))
            self.assertEqual(rep["statuses"], {"infra_error": 12}, fault)
            t = trials(cfg)[0]
            self.assertEqual(t["failure_kind"], fault)
            self.assertEqual(t["events"][-1]["kind"], "infra_error")
            self.assertEqual(grades(cfg)[t["trial_id"]]["status"], "NOT_GRADED")

    def test_interrupt_then_resume_without_duplicates(self):
        run_dir = mockenv.new_run_dir()
        cfg = mockenv.config(MockAdapter("diligent", interrupt_after=5), run_dir=run_dir)
        with self.assertRaises(SimulatedInterrupt):
            Runner(cfg).run()
        before = {t["trial_id"]: t for t in trials(cfg)}
        running = [t for t in before.values() if t["status"] == "running"]
        self.assertEqual(len(running), 1)
        self.assertEqual(running[0]["events"][-1]["kind"], "model_request")      # inspectable: sent, no reply
        done_before = {k for k, t in before.items() if t["status"] == "completed"}

        cfg2 = mockenv.config(MockAdapter("diligent"), run_dir=run_dir)
        rep = Runner(cfg2).run()
        self.assertTrue(rep["resumed"])
        self.assertEqual(rep["skipped"], len(done_before))
        after = {t["trial_id"]: t for t in trials(cfg2)}
        self.assertEqual(len(after), 12)
        self.assertEqual({t["status"] for t in after.values()}, {"completed"})
        for k in done_before:
            self.assertEqual(after[k]["attempt"], 1)                         # never re-run
        self.assertEqual(after[running[0]["trial_id"]]["attempt"], 2)
        L = Ledger(run_dir / "ledger.sqlite")
        old = L.events(running[0]["trial_id"], 1)
        (dupes,) = L.db.execute("SELECT COUNT(*) FROM (SELECT company_id, model, arm, condition, repetition "
                                "FROM trials GROUP BY 1,2,3,4,5 HAVING COUNT(*) > 1)").fetchone()
        L.close()
        self.assertEqual(old[-1]["kind"], "interrupted")                    # the first attempt is kept
        self.assertEqual(dupes, 0)
        # A third run does nothing.
        rep3 = Runner(mockenv.config(MockAdapter("diligent"), run_dir=run_dir)).run()
        self.assertEqual((rep3["ran"], rep3["skipped"]), (0, 12))

    def test_billed_interrupt_is_uncertain_and_not_retried_silently(self):
        run_dir = mockenv.new_run_dir()

        class Dies(CountingTransport):
            def __call__(self, url, headers, body, timeout_s):
                self.calls.append(body)
                raise SimulatedInterrupt("connection dropped after send")

        t1 = Dies()
        cfg = mockenv.config(hosted(t1), run_dir=run_dir, max_calls=36, max_micro_usd=5_000_000)
        with self.assertRaises(SimulatedInterrupt):
            Runner(cfg).run()
        self.assertEqual(len(t1.calls), 1)
        t2 = CountingTransport(ok_message('{"action":"answer","hq_city":null,"hq_country":null,'
                                          '"linkedin_url":null,"confidence":"low"}'))
        rep = Runner(mockenv.config(hosted(t2), run_dir=run_dir, max_calls=36, max_micro_usd=5_000_000)).run()
        statuses = {t["trial_id"]: t["status"] for t in trials(cfg)}
        self.assertEqual(list(statuses.values()).count("uncertain"), 1)
        first = trials(cfg)[0]
        self.assertEqual(first["status"], "uncertain")
        self.assertEqual(first["events"][-1]["kind"], "marked_uncertain")
        self.assertEqual(rep["model_spend"]["unresolved_requests"], 1)
        self.assertIsNotNone(rep["model_spend"]["upper_bound_micro_usd"])   # counted at its pre-request bound

    def test_hosted_timeout_is_uncertain(self):
        t = CountingTransport(lambda body: PostResult(None, b"", 300_000, "timeout"))
        cfg, rep = mockenv.run(hosted(t), max_calls=1, max_micro_usd=5_000_000)
        self.assertEqual(rep["statuses"].get("uncertain"), 1)
        self.assertEqual(len(t.calls), 1)


class BudgetAndGuards(unittest.TestCase):
    def test_zero_budget_sends_zero_paid_requests(self):
        t = CountingTransport()                                        # raises if called
        cfg, rep = mockenv.run(hosted(t), max_calls=36, max_micro_usd=0)
        self.assertEqual(t.calls, [])
        self.assertEqual(rep["model_requests"], 0)
        self.assertIn("spend cap", rep["stopped_reason"])
        t2 = CountingTransport()
        _, rep2 = mockenv.run(hosted(t2), max_calls=0, max_micro_usd=10_000_000)
        self.assertEqual(t2.calls, [])
        self.assertIn("call cap", rep2["stopped_reason"])

    def test_spend_cap_stops_before_exceeding(self):
        t = CountingTransport(ok_message('{"action":"answer","hq_city":null,"hq_country":null,"linkedin_url":null,'
                                         '"confidence":"low"}'))
        adapter = hosted(t)
        one = adapter.max_cost_micro_usd([{"role": "user", "content": "x" * 6000}])
        cfg, rep = mockenv.run(adapter, max_calls=36, max_micro_usd=one * 2)
        self.assertLessEqual(rep["model_spend"]["upper_bound_micro_usd"], one * 2)
        self.assertIsNotNone(rep["stopped_reason"])
        self.assertGreaterEqual(len(t.calls), 1)

    def test_hosted_request_shape(self):
        t = CountingTransport(ok_message('{"action":"answer","hq_city":null,"hq_country":null,"linkedin_url":null,'
                                         '"confidence":"low"}', intok=1200, outtok=40))
        cfg, rep = mockenv.run(hosted(t, effort="low"), max_calls=1, max_micro_usd=5_000_000)
        body = t.calls[0]
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(body["output_config"]["effort"], "low")
        for banned in ("temperature", "top_p", "top_k", "fallbacks", "system"):
            self.assertNotIn(banned, body)
        tr = trials(cfg)[0]
        self.assertEqual(tr["summary"]["model_cost_micro_usd"], (1200 * 4 + 40 * 20))   # integer micro-USD
        self.assertEqual(tr["summary"]["input_tokens"], 1200)

    def test_simulated_vendor_in_unmarked_run_fails_before_any_call(self):
        t = CountingTransport()
        cfg = mockenv.config(hosted(t), mode="measured", max_calls=36, max_micro_usd=5_000_000)
        with self.assertRaises(SimulationGuardError):
            Runner(cfg).run()
        self.assertEqual(t.calls, [])
        self.assertFalse((cfg.run_dir / "ledger.sqlite").exists())

    def test_mock_model_in_unmarked_run_refused(self):
        cfg = mockenv.config(MockAdapter("diligent"), mode="measured")
        with self.assertRaises(PreflightError):
            Runner(cfg).run()

    def test_missing_recordings_fail_preflight(self):
        cfg = mockenv.config(MockAdapter("diligent"))
        from substitute.roster import Company
        cfg.companies = [Company("dev-999", "dev", "KNOWN", "Nowhere", "nowhere.example")]
        with self.assertRaises(PreflightError) as cm:
            Runner(cfg).run()
        self.assertIn("recordings missing", str(cm.exception))

    def test_changed_configuration_refuses_resume(self):
        run_dir = mockenv.new_run_dir()
        Runner(mockenv.config(MockAdapter("abstain"), run_dir=run_dir)).run()
        with self.assertRaises(LedgerError):
            Runner(mockenv.config(MockAdapter("wrong"), run_dir=run_dir)).run()

    def test_call_cap_counts_across_sessions(self):
        run_dir = mockenv.new_run_dir()
        rep = Runner(mockenv.config(MockAdapter("diligent"), run_dir=run_dir, max_calls=5)).run()
        self.assertEqual(rep["model_requests"], 5)
        self.assertEqual(rep["statuses"].get("budget_stopped"), 1)
        rep2 = Runner(mockenv.config(MockAdapter("diligent"), run_dir=run_dir, max_calls=5)).run()
        self.assertEqual(rep2["model_requests"], 5)                    # nothing more was sent
        rep3 = Runner(mockenv.config(MockAdapter("diligent"), run_dir=run_dir, max_calls=36)).run()
        self.assertEqual(rep3["statuses"], {"completed": 12})


class ManualRoundTrip(unittest.TestCase):
    def test_export_import_and_no_revision(self):
        run_dir = mockenv.new_run_dir()
        a = ManualAdapter(run_dir, "declared-model")
        rep = Runner(mockenv.config(a, run_dir=run_dir)).run()
        self.assertEqual(rep["statuses"], {"awaiting_manual": 12})
        self.assertEqual(rep["model_requests"], 0)
        path = a.write_pending()
        pending = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(pending), 12)
        self.assertEqual(set(pending[0]), {"trial_id", "turn", "messages", "reply_format"})
        self.assertTrue(all(p["trial_id"].startswith("t-") for p in pending))     # opaque ids only
        answer = '{"action":"answer","hq_city":null,"hq_country":null,"linkedin_url":null,"confidence":"low"}'
        replies = Path(tempfile.mkdtemp()) / "replies.jsonl"
        replies.write_text("".join(json.dumps({"trial_id": p["trial_id"], "turn": 0, "text": answer}) + "\n"
                                   for p in pending), encoding="utf-8")
        self.assertEqual(import_replies(run_dir, replies)["added"], 12)
        self.assertEqual(import_replies(run_dir, replies)["unchanged"], 12)
        revised = Path(tempfile.mkdtemp()) / "revised.jsonl"
        revised.write_text(json.dumps({"trial_id": pending[0]["trial_id"], "turn": 0, "text": "{}"}) + "\n",
                           encoding="utf-8")
        with self.assertRaises(ManualImportError):
            import_replies(run_dir, revised)
        rep2 = Runner(mockenv.config(ManualAdapter(run_dir, "declared-model"), run_dir=run_dir)).run()
        self.assertEqual(rep2["statuses"], {"completed": 12})


class FinalTrace(unittest.TestCase):
    def test_trace_has_request_response_tool_io_grade_and_provenance(self):
        cfg, _ = mockenv.run(MockAdapter("diligent"))
        t = by_arm(cfg, "VENDOR_A")
        kinds = {e["kind"] for e in t["events"]}
        self.assertTrue({"prompt", "model_request", "model_reply", "tool_call", "trial_end"} <= kinds)
        call = next(e["payload"] for e in t["events"] if e["kind"] == "tool_call")
        self.assertTrue(call["input"] and call["output"] and call["ref"]["cache_key"])
        g = grades(cfg)[t["trial_id"]]
        self.assertEqual(g["status"], "GRADED")
        out = json.loads((cfg.run_dir / "grades.json").read_text(encoding="utf-8"))
        self.assertEqual(out["watermark"], "MOCK")
        self.assertIn("SIMULATED", out["provenance"])
        L = Ledger(cfg.run_dir / "ledger.sqlite")
        m = L.manifest()
        L.close()
        self.assertEqual((m["mode"], m["watermark"]), ("mock", "MOCK"))
        self.assertTrue(m["vendors"]["lookup_a"]["simulated"])
        for k in ("protocol_sha256", "template_sha256", "code_fingerprint", "listing_version", "web_snapshot"):
            self.assertIn(k, m)


if __name__ == "__main__":
    unittest.main()
