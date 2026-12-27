"""Day 3 CLI: run, replay and grade as a user runs them. MOCK world and run folders live in a temp dir."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from tests.test_cli import cli
except ImportError:
    from test_cli import cli


class Day3Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        # cli() runs a subprocess: the environment is the only way in.
        p = mock.patch.dict(os.environ, {"SUBSTITUTE_RUNS_DIR": str(self.tmp / "runs"), "ANTHROPIC_API_KEY": ""})
        p.start()
        self.addCleanup(p.stop)

    def test_help(self):
        for sub in (["run"], ["replay"], ["grade"]):
            code, out, _ = cli(*sub, "--help")
            self.assertEqual(code, 0, sub)
            self.assertIn("usage", out.lower())

    def test_mock_run_replay_grade(self):
        code, out, err = cli("run", "--adapter", "mock", "--suite", "smoke", "--run-id", "mock-01")
        self.assertEqual(code, 0, err)
        self.assertIn("MOCK", out)
        self.assertIn("completed 12", out)
        code, out, err = cli("replay", "--run-id", "mock-01", "--company", "dev-001")
        self.assertEqual(code, 0, err)
        self.assertIn("not graded yet", out)
        code, out, err = cli("grade", "--run-id", "mock-01")
        self.assertEqual(code, 0, err)
        self.assertIn("GRADED 12", out)
        self.assertIn("never printed", out)
        code, out, err = cli("replay", "--run-id", "mock-01", "--company", "dev-001", "--json")
        self.assertEqual(code, 0, err)
        o = json.loads(out)
        self.assertEqual(o["watermark"], "MOCK")
        self.assertTrue(all(t["grade"]["status"] == "GRADED" for t in o["trials"]))
        code, out, _ = cli("run", "--adapter", "mock", "--suite", "smoke", "--run-id", "mock-01")
        self.assertEqual(code, 0)
        self.assertIn("skipped 12", out)                          # resume: nothing re-run
        code, _, err = cli("run", "--adapter", "mock", "--policy", "wrong", "--run-id", "mock-01")
        self.assertEqual(code, 2)
        self.assertIn("fingerprint", err)

    def test_bad_inputs(self):
        self.assertEqual(cli("run", "--adapter", "mock", "--run-id", "../escape")[0], 2)
        self.assertEqual(cli("run", "--adapter", "mock", "--run-id", "study")[0], 2)
        self.assertEqual(cli("replay", "--run-id", "nope", "--company", "dev-001")[0], 2)
        self.assertEqual(cli("run", "--adapter", "mock", "--export-only")[0], 2)
        self.assertEqual(cli("run", "--adapter", "ollama", "--suite", "smoke", "--mock-world")[0], 2)  # no --model

    def test_manual_export_only(self):
        code, out, err = cli("run", "--adapter", "manual", "--suite", "smoke", "--export-only", "--mock-world")
        self.assertEqual(code, 0, err)
        self.assertIn("12 prompt(s) waiting", out)
        lines = (self.tmp / "runs" / "manual-smoke" / "manual" / "pending.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 12)
        # Without a roster (no labels yet) a measured manual run is refused, not guessed.
        code, _, err = cli("run", "--adapter", "manual", "--suite", "smoke", "--run-id", "m2", "--roster",
                           str(self.tmp / "missing.json"))
        self.assertEqual(code, 2)
        self.assertIn("split manifest", err)

    def test_dry_runs_send_nothing(self):
        code, out, err = cli("run", "--adapter", "ollama", "--model", "local-model", "--suite", "smoke", "--dry-run",
                             "--roster", str(self.tmp / "missing.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("ceiling 36", out)
        code, out, err = cli("run", "--adapter", "anthropic", "--model", "pinned", "--suite", "smoke", "--dry-run",
                             "--roster", str(self.tmp / "missing.json"), "--json")
        self.assertEqual(code, 0, err)
        plan = json.loads(out)
        self.assertEqual(plan["model_call_ceiling"], 36)
        self.assertIsNone(plan["max_charge_micro_usd"])            # unknown prices: unknown, never zero
        self.assertTrue(any("prices unknown" in b for b in plan["blocked"]))
        code, out, err = cli("run", "--adapter", "anthropic", "--model", "pinned", "--suite", "smoke", "--dry-run",
                             "--mock-world", "--price-in", "4", "--price-out", "20", "--price-source", "fixture",
                             "--json")
        self.assertEqual(code, 0, err)
        self.assertGreater(json.loads(out)["max_charge_micro_usd"], 0)

    def test_hosted_live_guards(self):
        base = ["run", "--adapter", "anthropic", "--model", "pinned", "--suite", "smoke", "--mock-world",
                "--price-in", "4", "--price-out", "20", "--price-source", "fixture"]
        code, _, err = cli(*base)
        self.assertEqual(code, 4)                                  # key missing: checked first, nothing sent
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test-not-real"}):
            code, _, err = cli(*base)
            self.assertEqual(code, 2)                              # no --allow-paid
            self.assertIn("--allow-paid", err)
            code, _, err = cli(*base, "--allow-paid")
            self.assertEqual(code, 2)                              # caps default to zero
            self.assertIn("caps are zero", err)
            self.assertNotIn("sk-test-not-real", err)
        code, _, err = cli("run", "--adapter", "anthropic", "--model", "pinned", "--suite", "smoke", "--mock-world")
        self.assertEqual(code, 2)
        self.assertIn("prices", err)


if __name__ == "__main__":
    unittest.main()
