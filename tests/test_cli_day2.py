"""Day 2 CLI: truth, record, websnap and race, as a user runs them. All offline; synthetic data in temp dirs."""
import json
import tempfile
import unittest
from pathlib import Path

try:
    from tests.test_cli import cli
    from tests.synthetic import synthetic_labels_csv, synthetic_rows, to_csv
except ImportError:
    from test_cli import cli
    from synthetic import synthetic_labels_csv, synthetic_rows, to_csv


class Day2Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_help(self):
        for sub in (["truth"], ["truth", "template"], ["truth", "validate"], ["truth", "split"],
                    ["truth", "import"], ["record"], ["websnap"], ["websnap", "record"], ["race"]):
            code, out, _ = cli(*sub, "--help")
            self.assertEqual(code, 0, sub)
            self.assertIn("usage", out.lower())

    def test_race(self):
        code, out, err = cli("race")
        self.assertEqual(code, 0, err)
        self.assertIn("396x", out)
        self.assertIn("firecrawl_agent", out)
        self.assertIn("derived", out.lower())
        self.assertIn("nimble_standard", out)        # excluded, with its reason shown

    def test_template_validate_split(self):
        tpl = self.tmp / "tpl.csv"
        code, out, err = cli("truth", "template", "--out", str(tpl))
        self.assertEqual(code, 0, err)
        self.assertTrue(tpl.exists())
        code, _, err = cli("truth", "template", "--out", str(tpl))
        self.assertEqual(code, 2)                     # never overwrites without --force
        self.assertIn("exists", err)

        labels = self.tmp / "labels.csv"
        labels.write_bytes(synthetic_labels_csv())
        code, out, err = cli("truth", "validate", "--in", str(labels), "--reference-date", "2026-11-17")
        self.assertEqual(code, 0, err + out)
        self.assertIn("VALID", out)
        self.assertNotIn("Austin", out)               # counts and hashes only, never label values

        rows = synthetic_rows()
        rows[0]["hq_country"] = "USA"
        bad = self.tmp / "bad.csv"
        bad.write_bytes(to_csv(rows))
        code, out, err = cli("truth", "validate", "--in", str(bad), "--reference-date", "2026-11-17")
        self.assertEqual(code, 3)
        self.assertIn("hq_country", out + err)

        split = self.tmp / "split.json"
        code, out, err = cli("truth", "split", "--in", str(labels), "--seed", "1729",
                             "--reference-date", "2026-11-17", "--out", str(split))
        self.assertEqual(code, 0, err)
        manifest = json.loads(split.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["roster"]), 60)

        code, out, err = cli("record", "--vendor", "apollo", "--split", "dev", "--dry-run", "--roster", str(split))
        self.assertEqual(code, 0, err)
        self.assertIn("20 companies", out)
        self.assertIn("0 calls", out)

    def test_missing_labels_and_reference_date(self):
        code, _, err = cli("truth", "validate", "--in", str(self.tmp / "nope.csv"), "--reference-date", "2026-11-17")
        self.assertEqual(code, 2)
        self.assertIn("not found", err)
        # Without --reference-date the CLI falls back to data/study.json, which Teja has now filled (D24). The
        # refusal when neither is set is checked in-process with the study config patched to have no date.
        from argparse import Namespace
        from datetime import date
        from unittest import mock
        from substitute import __main__ as entry
        with mock.patch.object(entry, "load_study_config", return_value={"reference_date": None}):
            with self.assertRaisesRegex(entry.ParameterError, "no reference date"):
                entry._reference_date(Namespace(reference_date=None))
        with mock.patch.object(entry, "load_study_config", return_value={"reference_date": "2026-06-30"}):
            self.assertEqual(entry._reference_date(Namespace(reference_date=None)), date(2026, 6, 30))
        with mock.patch.object(entry, "load_study_config", return_value={"reference_date": "30/06/2026"}):
            with self.assertRaisesRegex(entry.ParameterError, "YYYY-MM-DD"):
                entry._reference_date(Namespace(reference_date=None))

    def test_record_dry_run_without_roster_and_live_guards(self):
        code, out, err = cli("record", "--vendor", "companyenrich", "--split", "dev", "--dry-run",
                             "--roster", str(self.tmp / "none.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("planned size", out)
        code, _, err = cli("record", "--vendor", "apollo", "--split", "dev", "--roster", str(self.tmp / "none.json"))
        self.assertEqual(code, 2)
        self.assertIn("--allow-paid", err)
        code, _, err = cli("record", "--vendor", "sim_vendor", "--split", "dev", "--dry-run")
        self.assertEqual(code, 2)

    def test_live_record_without_key_exits_4_before_any_request(self):
        labels = self.tmp / "labels.csv"
        labels.write_bytes(synthetic_labels_csv())
        split = self.tmp / "split.json"
        code, _, err = cli("truth", "split", "--in", str(labels), "--reference-date", "2026-11-17", "--out", str(split))
        self.assertEqual(code, 0, err)
        live = ("record", "--vendor", "apollo", "--split", "dev", "--roster", str(split), "--allow-paid",
                "--max-calls", "1", "--max-usd", "0.05")
        code, _, err = cli(*live, "--terms-checked", env_extra={"APOLLO_API_KEY": ""})
        self.assertEqual(code, 4, err)
        self.assertIn("APOLLO_API_KEY", err)
        code, _, err = cli(*live, env_extra={"APOLLO_API_KEY": ""})          # terms unchecked
        self.assertEqual(code, 2)
        self.assertIn("--terms-checked", err)
        code, _, err = cli(*live[:-4], "--max-calls", "0", "--max-usd", "0", "--terms-checked",
                           env_extra={"APOLLO_API_KEY": ""})                  # zero caps
        self.assertEqual(code, 2)
        self.assertIn("caps are zero", err)

    def test_websnap_dry_run(self):
        code, out, err = cli("websnap", "record", "--split", "dev", "--dry-run", "--roster", str(self.tmp / "none.json"))
        self.assertEqual(code, 0, err)
        self.assertIn("80 searches", out)
        self.assertIn("unknown", out)

    def test_import_dry_run(self):
        p = self.tmp / "ob.json"
        p.write_text(json.dumps([{"input_domain": "a.example", "input_name": "A", "hq_city": "X",
                                  "hq_country": "US", "linkedin_url": "https://www.linkedin.com/company/a",
                                  "slice": "long_tail"}]), encoding="utf-8")
        code, out, err = cli("truth", "import", "--in", str(p), "--dry-run", "--reference-date", "2026-11-17")
        self.assertEqual(code, 0, err)
        self.assertIn("NOT USABLE", out)
        code, _, err = cli("truth", "import", "--in", str(p), "--reference-date", "2026-11-17")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
