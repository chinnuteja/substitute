"""The CLI as a user runs it: exit statuses, help, readable errors, no secret leakage."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def cli(*args, env_extra=None):
    env = dict(os.environ)
    env.update(env_extra or {})
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("SUBSTITUTE_NO_DOTENV", "1")
    proc = subprocess.run([sys.executable, "-m", "substitute", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


class Commands(unittest.TestCase):
    def test_help_everywhere(self):
        for sub in ([], ["doctor"], ["decide"], ["explain"], ["grid"]):
            code, out, _ = cli(*sub, "--help")
            self.assertEqual(code, 0, sub)
            self.assertIn("usage", out.lower())

    def test_doctor_reports_presence_never_values(self):
        secret = "sk-test-DO-NOT-PRINT-0123456789"
        code, out, err = cli("doctor", "--offline", env_extra={"ANTHROPIC_API_KEY": secret})
        self.assertEqual(code, 0, err)
        self.assertNotIn(secret, out + err)
        self.assertIn("ANTHROPIC_API_KEY", out)
        self.assertIn("present", out)
        self.assertIn("14acf2ef", out)
        code, out, _ = cli("doctor", "--offline", "--json", env_extra={"ANTHROPIC_API_KEY": secret})
        report = json.loads(out)
        self.assertEqual(report["credentials"]["ANTHROPIC_API_KEY"], "present")
        self.assertNotIn(secret, out)

    def test_decide_accuracy_text(self):
        code, out, err = cli("decide", "--fields", "hq,linkedin", "--ms", "200",
                             "--budget-cents", "1700", "--objective", "accuracy")
        self.assertEqual(code, 0, err)
        self.assertIn("WINNER: apollo", out)
        self.assertIn("712", out)

    def test_decide_value_json(self):
        code, out, err = cli("decide", "--fields", "hq,linkedin", "--ms", "200", "--budget-cents",
                             "1700", "--objective", "value", "--value-cents", "7", "--json")
        self.assertEqual(code, 0, err)
        d = json.loads(out)
        self.assertEqual(d["status"], "UNRESOLVED")
        self.assertEqual(d["threshold"]["min_more_records"], 121)

    def test_explain(self):
        code, out, err = cli("explain", "--case", "hq-linkedin-07")
        self.assertEqual(code, 0, err)
        self.assertIn("Did Apollo return at least 121 more companies with both fields correct?", out)
        self.assertIn("Illustrative, same field totals", out)
        self.assertIn("$1.44", out)
        self.assertIn("$2.76", out)

    def test_grid_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "nested" / "grid.json"
            code, out, err = cli("grid", "--out", str(target))
            self.assertEqual(code, 0, err)
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(data["summary"]["UNRESOLVED"], 25)
            self.assertIn("UNRESOLVED 25", out)

    def test_bad_inputs_exit_2_with_readable_error(self):
        bad = [
            ["decide", "--fields", ""],
            ["decide", "--fields", "hq,hq"],
            ["decide", "--fields", "hq,founded"],
            ["decide", "--fields", "hq", "--budget-cents", "-1"],
            ["decide", "--fields", "hq", "--ms", "abc"],
            ["decide", "--fields", "hq", "--ms", "1.5"],
            ["decide", "--fields", "hq", "--objective", "value"],
            ["explain", "--case", "nonsense"],
        ]
        for args in bad:
            code, out, err = cli(*args)
            self.assertEqual(code, 2, args)
            self.assertIn("error", err.lower(), args)
            self.assertNotIn("Traceback", err, args)


if __name__ == "__main__":
    unittest.main()
