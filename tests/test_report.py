"""Day 6-7: zero-inference provider removal (known answer), joint accuracy, buying loss by stratum, and the offline
report export on the MOCK world (no labels, no raw payloads, inert text, local assets only). Sends nothing."""
from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from tests.test_cli import cli
except ImportError:
    from test_cli import cli

from substitute.analysis import _loss_block, vendor_joint
from substitute.card import market_removal, remove_provider
from substitute.export import ASSETS, clip
from substitute.sources import load_snapshot

MODELS = "mock-prev@2026-05-01,mock-curr@2026-11-17"


class ProviderRemoval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = load_snapshot()
        cls.apollo = {r["case"]: r for r in remove_provider(cls.snap, "apollo")["scenarios"]}

    def test_known_case_15_cents(self):
        # Plan Day 6.5: at 15c for HQ + LinkedIn, removing Apollo leaves CompanyEnrich; loss $2.81-$22.76.
        r = self.apollo["hq-linkedin-15"]
        self.assertTrue(r["lost_proven_winner"])
        self.assertEqual(r["loss_cents"], {"low": 281, "high": 2276, "best_alternative": "companyenrich"})

    def test_no_proven_loss_at_7_cents(self):
        r = self.apollo["hq-linkedin-07"]
        self.assertEqual(r["before"]["status"], "UNRESOLVED")
        self.assertFalse(r["lost_proven_winner"])
        self.assertIsNone(r["loss_cents"])
        self.assertTrue(r["resolved"])                       # one contender gone resolves it

    def test_counts_match_the_grid(self):
        m = market_removal(self.snap)["providers"]
        self.assertEqual(m["apollo"]["lost_proven_winners"], 22)    # Apollo wins 22 grid scenarios
        self.assertEqual(m["companyenrich"]["lost_proven_winners"], 67)
        self.assertFalse(m["zoominfo"]["eligible"])
        self.assertEqual(m["zoominfo"]["lost_proven_winners"], 0)
        for r in remove_provider(self.snap, "companyenrich")["scenarios"]:
            if r["lost_proven_winner"]:
                self.assertLessEqual(r["loss_cents"]["low"], r["loss_cents"]["high"])

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            remove_provider(self.snap, "nobody")


class JointAndStrata(unittest.TestCase):
    def test_vendor_joint_overlap(self):
        rows = {"a": {"lookup_a": True, "lookup_b": True}, "b": {"lookup_a": True, "lookup_b": False},
                "c": {"lookup_a": False, "lookup_b": True}, "d": {"lookup_a": False, "lookup_b": False}}
        strata = {"a": "KNOWN", "b": "KNOWN", "c": "CHANGED", "d": "LONG_TAIL"}
        j = vendor_joint(rows, strata, mock=False)
        all_ = j["by_stratum"]["ALL"]
        self.assertEqual((all_["of"], all_["lookup_a"], all_["lookup_b"], all_["either"]), (4, 2, 2, 3))
        self.assertEqual(all_["overlap"], {"both": ["a"], "only_lookup_a": ["b"], "only_lookup_b": ["c"], "neither": ["d"]})
        self.assertEqual(j["by_stratum"]["KNOWN"]["lookup_a"], 2)
        self.assertIn("not on Openbenchmarks' 873", j["scope"])

    def test_loss_block(self):
        best = {f"c{i}": ("lookup_a" if i < 30 else "none") for i in range(40)}
        tab = {f"c{i}": {"verified": i < 24} for i in range(40)}
        b = _loss_block(list(best), best, tab)
        self.assertEqual((b["best_available_verified"], b["actual_verified"], b["buying_loss"], b["buying_loss_per_1000"]),
                         (30, 24, 6, 150))
        self.assertEqual(_loss_block([], best, tab)["of"], 0)


class ExportedReport(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        p = mock.patch.dict(os.environ, {"SUBSTITUTE_RUNS_DIR": str(self.tmp / "runs"), "ANTHROPIC_API_KEY": ""})
        p.start()
        self.addCleanup(p.stop)

    def _mock_run(self):
        plan = str(self.tmp / "plan.json")
        for args in (("plan", "--suite", "smoke", "--models", MODELS, "--out", plan, "--mock-world"),
                     ("run", "--adapter", "mock", "--plan", plan, "--run-id", "r1"),
                     ("grade", "--run-id", "r1"), ("baselines", "--run-id", "r1")):
            code, out, err = cli(*args)
            self.assertEqual(code, 0, f"{args[0]}: {err}{out}")

    def test_export_is_local_sanitized_and_inert(self):
        self._mock_run()
        from substitute import cli_plan
        from substitute.__main__ import build_parser
        out = self.tmp / "dist-mock"
        args = build_parser().parse_args(["export", "--run-id", "r1", "--out", str(out)])
        with mock.patch("sys.stdout"):
            self.assertEqual(cli_plan.cmd_export(args), 0)
        for name in ("index.html", "app.js", "style.css", "data.js", "data/report.json"):
            self.assertTrue((out / name).exists(), name)
        js = (out / "data.js").read_text(encoding="ascii")
        self.assertTrue(js.startswith("window.SUBSTITUTE_DATA = "))
        body = js[len("window.SUBSTITUTE_DATA = "):].rstrip().rstrip(";")
        self.assertNotIn("<", body)                          # inert even if inlined into HTML
        data = json.loads(body)
        self.assertEqual(data["mode"], "mock")
        self.assertEqual(data["watermark"], "MOCK")
        text = (out / "data" / "report.json").read_text(encoding="ascii")
        for bad in ("truth/", "labels.csv", "API_KEY", "x-goog-api-key", "X-API-KEY", str(Path.home()), "\\\\Users\\\\"):
            self.assertNotIn(bad, text, bad)
        keys = set()

        def walk(x):
            if isinstance(x, dict):
                keys.update(x)
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(data)
        for k in ("reference", "reference_answer", "labels", "truth", "raw", "raw_payload", "messages", "headers", "api_key"):
            self.assertNotIn(k, keys, k)
        # every grade carries verdicts only
        for model in data["traces"].values():
            for arms in model.values():
                for t in arms.values():
                    if t["grade"]:
                        self.assertLessEqual(set(t["grade"]), {"status", "fields", "verified", "confidence",
                                                               "confident_wrong", "field_class", "post_removal",
                                                               "company_id"})
                        self.assertLessEqual(set(t["grade"]["fields"].values()),
                                             {"CORRECT", "WRONG", "ABSTAINED", "UNGRADABLE"})
        self.assertIn("vendor_joint", data["summary"])
        self.assertEqual(data["openbenchmarks"]["provider_removal"]["providers"]["apollo"]["lost_proven_winners"], 22)
        # the default (shareable) export withholds values: a correct answer beside its grade is the label
        self.assertEqual(data["values"], "withheld")
        seen = {"answer": 0, "model": 0, "tool": 0}

        def check_trial(t):
            for k, v in (t.get("answer") or {}).items():
                if k not in ("action", "confidence") and v is not None:
                    self.assertEqual(v, "[withheld]", k)
                    seen["answer"] += 1
            for s in t.get("steps") or []:
                if s["kind"] == "model" and s.get("text") is not None:
                    self.assertEqual(s["text"], "[withheld]")
                    seen["model"] += 1
                if s["kind"] == "tool":
                    for f in ("input", "output"):
                        if s.get(f) is not None:
                            self.assertEqual(s[f], "[withheld]", f)
                            seen["tool"] += 1
        for model in data["traces"].values():
            for arms in model.values():
                for t in arms.values():
                    check_trial(t)
        for sessions in data["sessions"].values():
            for s in sessions:
                check_trial(s)
                for it in s.get("items") or []:
                    check_trial(it)
        self.assertTrue(all(seen.values()), seen)           # the walk reached answers, model text and tool I/O

    def test_include_values_keeps_values_and_says_so(self):
        self._mock_run()
        from substitute import cli_plan
        from substitute.__main__ import build_parser
        out = self.tmp / "dist-local"
        args = build_parser().parse_args(["export", "--run-id", "r1", "--out", str(out), "--include-values"])
        with mock.patch("sys.stdout"):
            self.assertEqual(cli_plan.cmd_export(args), 0)
        data = json.loads((out / "data" / "report.json").read_text(encoding="ascii"))
        self.assertEqual(data["values"], "included")
        self.assertIn("do not share", data["values_note"])
        self.assertNotIn('"[withheld]"', (out / "data" / "report.json").read_text(encoding="ascii"))

    def test_mock_and_measured_never_mix(self):
        from substitute.export import ExportError, build_export
        with mock.patch("substitute.export.run_traces", side_effect=[{"mode": "mock", "traces": {}, "sessions": {}},
                                                                      {"mode": "measured", "traces": {}, "sessions": {}}]):
            with self.assertRaises(ExportError):
                build_export([Path("a"), Path("b")], {}, [])


class StaticAssets(unittest.TestCase):
    def test_page_is_local_and_renders_text_only(self):
        js = (ASSETS / "app.js").read_text(encoding="utf-8")
        html = (ASSETS / "index.html").read_text(encoding="utf-8")
        css = (ASSETS / "style.css").read_text(encoding="utf-8")
        for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function",
                    "fetch(", "XMLHttpRequest", "WebSocket", "localStorage"):
            self.assertNotIn(bad, js, bad)
        self.assertIn("Content-Security-Policy", html)
        self.assertIn("connect-src 'none'", html)
        for src in re.findall(r'(?:src|href)="([^"]+)"', html):
            self.assertFalse(src.startswith(("http:", "https:", "//")), src)
        self.assertNotIn("@import", css)
        self.assertNotIn("url(http", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(":focus-visible", css)

    def test_clip(self):
        self.assertEqual(clip("abc", 5), "abc")
        self.assertTrue(clip("x" * 20, 5).startswith("xxxxx [... clipped, 15 more"))
        self.assertIsNone(clip(None))
        self.assertEqual(clip({"b": 1, "a": 2}), '{"a": 2, "b": 1}')


if __name__ == "__main__":
    unittest.main()
