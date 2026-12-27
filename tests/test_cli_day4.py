"""Day 4 CLI: plan, run --plan, audit, grade, baselines, designate, replay --verify and listings, as a user runs
them. The MOCK world, plans and run folders live in a temporary directory; nothing is sent anywhere."""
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

MODELS = "mock-prev@2026-05-01,mock-curr@2026-11-17"


class Day4Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        p = mock.patch.dict(os.environ, {"SUBSTITUTE_RUNS_DIR": str(self.tmp / "runs"), "ANTHROPIC_API_KEY": ""})
        p.start()
        self.addCleanup(p.stop)

    def test_help(self):
        for sub in ("plan", "audit", "designate", "baselines", "listings"):
            code, out, _ = cli(sub, "--help")
            self.assertEqual(code, 0, sub)
            self.assertIn("usage", out.lower())

    def test_plan_run_audit_grade_baselines_verify(self):
        plan = str(self.tmp / "plan.json")
        code, out, err = cli("plan", "--suite", "smoke", "--models", MODELS, "--out", plan, "--mock-world")
        self.assertEqual(code, 0, err)
        self.assertIn("MOCK", out)
        fp = json.loads(Path(plan).read_text(encoding="utf-8"))["fingerprint"]
        self.assertIn(fp[:12], out)

        code, out, err = cli("plan", "--suite", "smoke", "--models", MODELS, "--out", plan, "--mock-world")
        self.assertEqual(code, 0, err)                                    # the same plan again: unchanged
        code, _, err = cli("plan", "--suite", "smoke", "--models", MODELS, "--seed", "7", "--out", plan,
                           "--mock-world")
        self.assertEqual(code, 2)                                         # a different plan: never overwritten
        self.assertIn("different plan", err)

        code, out, err = cli("run", "--adapter", "mock", "--plan", plan, "--run-id", "plan-01")
        self.assertEqual(code, 0, err)
        self.assertIn("MOCK", out)
        code, out, err = cli("audit", "--run-id", "plan-01")
        self.assertEqual(code, 0, err + out)
        self.assertIn("PASS", out)
        code, out, err = cli("grade", "--run-id", "plan-01")
        self.assertEqual(code, 0, err)
        code, out, err = cli("baselines", "--run-id", "plan-01", "--json")
        self.assertEqual(code, 0, err)
        b = json.loads(out)
        self.assertEqual(b["watermark"], "MOCK")
        self.assertEqual(len(b["per_model"]), 2)
        code, out, err = cli("replay", "--run-id", "plan-01", "--verify")
        self.assertEqual(code, 0, err + out)
        self.assertIn("PASS", out)

        code, out, err = cli("designate", "--mock-world", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["designated_worse"]["tool"], "lookup_b")

    def test_a_plan_is_required_for_the_pilot(self):
        code, _, err = cli("run", "--adapter", "mock", "--suite", "pilot", "--run-id", "no-plan", "--mock-world")
        self.assertEqual(code, 2)
        self.assertIn("plan", err)

    def test_audit_of_a_missing_run(self):
        self.assertEqual(cli("audit", "--run-id", "nope")[0], 2)

    def test_listings_check_and_show(self):
        code, out, err = cli("listings", "check")
        self.assertEqual(code, 0, err + out)
        code, out, err = cli("listings", "show", "--condition", "PRAISE")
        self.assertEqual(code, 0, err)
        self.assertIn("most effective option", out)


if __name__ == "__main__":
    unittest.main()


class PlanRunSnapshotProvider(unittest.TestCase):
    """A measured plan run reads the web snapshot the plan froze, never the CLI default (the pilot's first launch
    was refused as stale because `run` defaulted to brave while the plan was made on serper)."""

    PLAN = {"mode": "measured", "suite": "pilot", "seed": 1729, "fingerprint": "f" * 64,
            "models": [{"model_id": "m1"}], "inputs": {"web_snapshot": {"provider": "serper", "sha256": "0" * 64}}}

    def _args(self, provider):
        import argparse
        return argparse.Namespace(plan="p.json", adapter="gemini", model="m1", mock_world=False, run_id="x",
                                  snapshot_provider=provider)

    def _call(self, args):
        from substitute import cli_run
        seen = {}

        def stop(a, m):
            seen["provider"] = a.snapshot_provider
            raise RuntimeError("stop here")
        with mock.patch("substitute.plan.load_plan", return_value=self.PLAN), \
                mock.patch.object(cli_run, "world_and_split", side_effect=stop), \
                mock.patch.object(cli_run, "_run_dir", return_value=Path("unused")):
            with self.assertRaises(RuntimeError):
                cli_run._cmd_run_plan(args)
        return seen["provider"]

    def test_plan_provider_is_used_when_none_given(self):
        self.assertEqual(self._call(self._args(None)), "serper")
        self.assertEqual(self._call(self._args("serper")), "serper")

    def test_a_different_provider_is_refused(self):
        from substitute import cli_run
        from substitute.scoring import ParameterError
        with mock.patch("substitute.plan.load_plan", return_value=self.PLAN), \
                mock.patch.object(cli_run, "_run_dir", return_value=Path("unused")):
            with self.assertRaises(ParameterError) as ctx:
                cli_run._cmd_run_plan(self._args("brave"))
        self.assertIn("serper", str(ctx.exception))
