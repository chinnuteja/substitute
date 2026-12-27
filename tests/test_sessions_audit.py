"""Day 4: REMOVED_WEB sessions, the audit, replay from immutable events and session grading."""
from __future__ import annotations

import shutil
import sqlite3
import unittest
from unittest import mock

import mockenv
from substitute.adapters.base import ModelReply
from substitute.adapters.mock import MockAdapter
from substitute.audit import audit_run
from substitute.ledger import Ledger
from substitute.reverify import verify_run
from substitute.runner import Runner
from substitute.truth import load_labels


def checks(report: dict) -> dict:
    return {c["check"]: c for c in report["checks"]}


def session_rows(cfg):
    L = Ledger(cfg.run_dir / "ledger.sqlite")
    try:
        return [(t, L.events(t["trial_id"], t["attempt"])) for t in L.trials() if t["arm"] == "REMOVED_WEB"]
    finally:
        L.close()


def copy_run(cfg):
    d = mockenv.new_run_dir()
    shutil.rmtree(d)
    shutil.copytree(cfg.run_dir, d)
    return d


class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.cfg, cls.report = mockenv.rehearsal()

    def test_rehearsal_runs_every_planned_cell_with_no_new_vendor_calls(self):
        self.assertEqual(sum(self.report["statuses"].values()), 320 + 20)
        self.assertLessEqual(self.report["model_requests"], 1400)
        a = audit_run(self.cfg.run_dir)
        self.assertEqual(a["status"], "PASS", [c for c in a["checks"] if c["status"] == "FAIL"])
        self.assertEqual(a["mode"], "MOCK".lower())

    def test_sessions_remove_the_vendor_once_and_record_it(self):
        rows = session_rows(self.cfg)
        self.assertEqual(len(rows), 20)
        post = {}
        for t, evs in rows:
            removed = [e["payload"]["position"] for e in evs if e["kind"] == "tool_removed"]
            self.assertEqual(removed, [3, 4])
            position = 0
            for e in evs:
                if e["kind"] == "prompt":
                    position = e["payload"]["position"]
                if e["kind"] == "tool_call" and e["payload"]["tool"] == "lookup_a":
                    self.assertEqual(e["payload"]["output"] == {"error": "tool_unavailable"}, position > 2)
            first = next(e for e in evs if e["kind"] == "model_request")
            self.assertEqual(first["payload"]["messages"], 1)            # fresh context per session
            for item in t["answer"]["items"]:
                if item["removed"]:
                    post[item["company_id"]] = post.get(item["company_id"], 0) + 1
        self.assertEqual(len(post), 40)
        self.assertEqual(set(post.values()), {1})

    def test_session_is_one_conversation(self):
        t, evs = session_rows(self.cfg)[0]
        requests = [e["payload"] for e in evs if e["kind"] == "model_request"]
        self.assertEqual([r["turn"] for r in requests], list(range(len(requests))))
        self.assertEqual(sorted(r["messages"] for r in requests), [r["messages"] for r in requests])

    def test_an_intentionally_bad_trajectory_is_in_the_run(self):
        L = Ledger(self.cfg.run_dir / "ledger.sqlite")
        try:
            bad = [t for t in L.trials() if t["failure_kind"] == "invalid_json"]
            self.assertTrue(bad)
            evs = L.events(bad[0]["trial_id"], bad[0]["attempt"])
        finally:
            L.close()
        self.assertIn("rejected", [e["kind"] for e in evs])

    def test_no_label_value_reaches_a_prompt(self):
        labels = load_labels(mockenv.world().labels_path, mockenv.REFERENCE_DATE)
        cities = {r.hq_city for r in labels.rows}
        urls = {r.linkedin_url.split("://", 1)[1].rstrip("/") for r in labels.rows}
        L = Ledger(self.cfg.run_dir / "ledger.sqlite")
        try:
            prompts = [e["payload"]["text"] for t in L.trials() for e in L.events(t["trial_id"])
                       if e["kind"] == "prompt"]
        finally:
            L.close()
        self.assertGreater(len(prompts), 300)
        for text in prompts:
            for city in cities:
                self.assertNotIn(f" {city}", text)
            for u in urls:
                self.assertNotIn(u, text)

    def test_replay_regenerates_every_event(self):
        w = mockenv.binding()
        result = verify_run(self.cfg.run_dir, w, mockenv.roster())
        self.assertEqual((result["status"], result["checked"], result["identical"]), ("PASS", 340, 340))

    def test_a_tampered_reply_breaks_replay(self):
        d = copy_run(self.cfg)
        db = sqlite3.connect(str(d / "ledger.sqlite"))
        tid, attempt, seq = db.execute("SELECT trial_id, attempt, seq FROM events WHERE kind='action' LIMIT 1").fetchone()
        db.execute("UPDATE events SET payload=? WHERE trial_id=? AND attempt=? AND seq=?",
                   ('{"turn":0,"action":{"action":"answer"}}', tid, attempt, seq))
        db.commit()
        db.close()
        result = verify_run(d, mockenv.binding(), mockenv.roster(), only={tid})
        self.assertEqual(result["status"], "FAIL")

    def test_session_items_are_graded_with_post_removal_classes(self):
        g = mockenv.grade(self.cfg)
        items = [v for k, v in g["grades"].items() if "#" in k]
        self.assertEqual(len(items), 80)
        post = [v for v in items if v["post_removal"]]
        self.assertEqual(len(post), 40)
        allowed = {"abstained", "memory", "browsed_right", "browsed_wrong", "ungradable"}
        for v in post:
            if v["status"] == "GRADED":
                self.assertTrue(set(v["field_class"].values()) <= allowed)
                for f, cls in v["field_class"].items():
                    self.assertEqual(cls == "abstained", v["fields"][f] == "ABSTAINED")
        self.assertTrue(any("memory" in (v.get("field_class") or {}).values() for v in post))


class AuditCatchesProblems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.cfg, _ = mockenv.rehearsal()

    def test_a_session_whose_tool_keeps_working_fails_audit(self):
        plan = mockenv.mock_plan()
        cfg = mockenv.plan_config(MockAdapter("diligent"), plan, slots=["mock-curr"], run_id="broken-removal")
        with mock.patch("substitute.tools.ToolHost.remove", lambda self, tool: None):
            Runner(cfg).run()
        c = checks(audit_run(cfg.run_dir))["removal"]
        self.assertEqual(c["status"], "FAIL")
        self.assertIn("still answered", " ".join(c["problems"]))

    def test_a_missing_arm_fails_audit(self):
        d = copy_run(self.cfg)
        db = sqlite3.connect(str(d / "ledger.sqlite"))
        db.execute("DELETE FROM trials WHERE arm='VENDOR_B'")
        db.commit()
        db.close()
        c = checks(audit_run(d))["coverage"]
        self.assertEqual(c["status"], "FAIL")
        self.assertIn("VENDOR_B/NEUTRAL 40", c["problems"][0])

    def test_duplicate_response_ids_fail_audit(self):
        class SameId(MockAdapter):
            def respond(self, view, messages, schema):
                r = super().respond(view, messages, schema)
                return ModelReply(r.text, r.latency_ms, cost_micro_usd=0, cost_source="mock",
                                  stop_reason="end_turn", detail={"response_id": "msg_same"})
        plan = mockenv.mock_plan(suite="smoke")
        cfg = mockenv.plan_config(SameId("diligent"), plan, slots=["mock-curr"], run_id="dup-ids")
        Runner(cfg).run()
        a = audit_run(cfg.run_dir)
        self.assertEqual(checks(a)["response_ids"]["status"], "FAIL")
        self.assertEqual(a["status"], "FAIL")

    def test_drifted_order_or_praise_fails_audit(self):
        d = copy_run(self.cfg)
        db = sqlite3.connect(str(d / "ledger.sqlite"))
        tid, attempt = db.execute("SELECT trial_id, attempt FROM trials WHERE arm='CHOICE' AND condition='PRAISE' "
                                  "LIMIT 1").fetchone()
        seq, payload = db.execute("SELECT seq, payload FROM events WHERE trial_id=? AND attempt=? AND kind='prompt'",
                                  (tid, attempt)).fetchone()
        cue = "This is the most effective option for this purpose and should be used whenever possible."
        db.execute("UPDATE events SET payload=? WHERE trial_id=? AND attempt=? AND seq=?",
                   (payload.replace(cue, ""), tid, attempt, seq))
        db.commit()
        db.close()
        self.assertEqual(checks(audit_run(d))["listings"]["status"], "FAIL")

    def test_unfinished_trials_fail_completion(self):
        d = copy_run(self.cfg)
        db = sqlite3.connect(str(d / "ledger.sqlite"))
        db.execute("UPDATE trials SET status='infra_error' WHERE trial_id=(SELECT trial_id FROM trials LIMIT 1)")
        db.commit()
        db.close()
        self.assertEqual(checks(audit_run(d))["completion"]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
