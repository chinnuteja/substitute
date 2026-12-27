"""Ground truth: template, validator (each seeded defect), Option A dry run and seeded splits."""
import csv
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from substitute import truth
from substitute.truth import (COLUMNS, STRATA, import_dry_run, make_split_manifest, template_csv,
                              validate_labels)

try:
    from tests.synthetic import synthetic_labels_csv, synthetic_rows, to_csv
except ImportError:
    from synthetic import synthetic_labels_csv, synthetic_rows, to_csv

REF = date(2026, 11, 17)


def with_change(index: int, **changes) -> bytes:
    rows = synthetic_rows()
    rows[index].update(changes)
    return to_csv(rows)


class Template(unittest.TestCase):
    def test_template_shape(self):
        rows = list(csv.DictReader(io.StringIO(template_csv().decode("utf-8"))))
        self.assertEqual(len(rows), 60)
        self.assertEqual(tuple(rows[0].keys()), COLUMNS)
        self.assertEqual({s: sum(r["stratum"] == s for r in rows) for s in STRATA},
                         {"KNOWN": 20, "LONG_TAIL": 20, "CHANGED": 20})
        self.assertTrue(all(r["hq_city"] == "" for r in rows))

    def test_blank_template_is_not_valid(self):
        result = validate_labels(template_csv(), REF)
        self.assertFalse(result.ok)
        self.assertTrue(any("domain" in e for e in result.errors))


class Validator(unittest.TestCase):
    def test_valid_synthetic_file_passes(self):
        result = validate_labels(synthetic_labels_csv(), REF)
        self.assertTrue(result.ok, result.errors[:5])
        self.assertEqual(len(result.rows), 60)
        self.assertEqual(result.counts, {"KNOWN": 20, "LONG_TAIL": 20, "CHANGED": 20})
        self.assertEqual(len(result.sha256), 64)
        row = result.rows[0]
        self.assertEqual(row.linkedin_slug, "synth-known-01")

    def test_excel_bom_and_crlf_are_accepted(self):
        data = b"\xef\xbb\xbf" + synthetic_labels_csv().replace(b"\n", b"\r\n")
        self.assertTrue(validate_labels(data, REF).ok)

    def assertDefect(self, data: bytes, fragment: str):
        result = validate_labels(data, REF)
        self.assertFalse(result.ok, f"defect not caught: {fragment}")
        self.assertTrue(any(fragment in e for e in result.errors), (fragment, result.errors[:6]))

    def test_seeded_defects(self):
        self.assertDefect(with_change(0, hq_source_2=""), "hq_source_2")
        self.assertDefect(with_change(1, domain="synth-known-01.example"), "duplicate domain")
        self.assertDefect(with_change(2, hq_country="USA"), "hq_country")
        self.assertDefect(with_change(3, linkedin_source_1="not a url"), "linkedin_source_1")
        self.assertDefect(with_change(4, domain="https://synth-known-05.example/"), "domain")
        self.assertDefect(with_change(5, hq_source_1="https://registry.example/synth-known-06"), "distinct")
        self.assertDefect(with_change(45, changed_on="2026-13-01"), "changed_on")
        self.assertDefect(with_change(46, changed_on=""), "changed_on")
        self.assertDefect(with_change(47, changed_on="2026-10-01"), "before the reference date")
        self.assertDefect(with_change(48, change_source_url=""), "change_source_url")
        self.assertDefect(with_change(6, linkedin_url="https://www.linkedin.com/school/synth-u/"), "company page")
        self.assertDefect(with_change(7, linkedin_url="https://www.linkedin.com/showcase/x/"), "company page")
        self.assertDefect(with_change(8, labeled_by="Claude"), "human")
        self.assertDefect(with_change(9, name="=HYPERLINK(\"x\")"), "formula")
        self.assertDefect(with_change(10, changed_on="2026-12-02"), "qualifies for CHANGED")
        self.assertDefect(with_change(11, stratum="FAMOUS"), "stratum")
        self.assertDefect(with_change(12, hq_city=""), "hq_city")
        self.assertDefect(with_change(13, labeled_on="17/12/2026"), "labeled_on")

    def test_stratum_imbalance_21_20_19(self):
        rows = synthetic_rows()
        rows[59].update(stratum="KNOWN", changed_on="", change_source_url="")   # CHANGED -> KNOWN
        self.assertDefect(to_csv(rows), "stratum counts")

    def test_missing_and_extra_columns(self):
        cols = [c for c in synthetic_rows()[0] if c != "notes"]
        self.assertDefect(to_csv(synthetic_rows(), cols), "missing column")
        rows = synthetic_rows()
        for r in rows:
            r["secret_answer"] = "x"
        self.assertDefect(to_csv(rows, list(rows[0].keys())), "unexpected column")


class Splits(unittest.TestCase):
    def setUp(self):
        self.result = validate_labels(synthetic_labels_csv(), REF)

    def test_same_seed_identical_and_different_seed_differs(self):
        a = make_split_manifest(self.result, 1729, REF)
        b = make_split_manifest(self.result, 1729, REF)
        c = make_split_manifest(self.result, 1730, REF)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        members = lambda m: sorted((r["domain"], r["split"]) for r in m["roster"])
        self.assertNotEqual((members(a), a["roster"]), (members(c), c["roster"]))

    def test_quotas_7_7_6_and_13_13_14(self):
        m = make_split_manifest(self.result, 1729, REF)
        dev = m["counts"]["dev"]
        pilot = m["counts"]["pilot"]
        self.assertEqual(sorted(dev.values()), [6, 7, 7])
        self.assertEqual(sorted(pilot.values()), [13, 13, 14])
        self.assertEqual(dev[m["six_stratum"]], 6)
        self.assertEqual(pilot[m["six_stratum"]], 14)
        ids = [r["company_id"] for r in m["roster"]]
        self.assertEqual(sorted(ids), [f"dev-{i:03d}" for i in range(1, 21)] + [f"pilot-{i:03d}" for i in range(1, 41)])

    def test_seed_chooses_the_six_stratum(self):
        seen = {make_split_manifest(self.result, s, REF)["six_stratum"] for s in range(1, 40)}
        self.assertGreater(len(seen), 1)

    def test_manifest_contains_no_labels(self):
        m = make_split_manifest(self.result, 1729, REF)
        for r in m["roster"]:
            self.assertEqual(set(r), {"company_id", "split", "stratum", "name", "domain"})
        text = json.dumps(m)
        for label in ("Austin", "Berlin", "linkedin.com/company", "registry.example"):
            self.assertNotIn(label, text)
        self.assertEqual(m["labels_sha256"], self.result.sha256)
        self.assertEqual(len(m["roster_sha256"]), 64)


class OptionADryRun(unittest.TestCase):
    OB_ROWS = [{"case_id": f"c{i}", "slice": s, "input_domain": f"ob{i}.example", "input_name": f"OB {i}",
                "hq_country": "US", "hq_city": "Austin", "founded_year": 2010, "industry": "x", "industries": [],
                "linkedin_url": f"https://www.linkedin.com/company/ob{i}", "linkedin_url_alternates": [],
                "headcount_min": 1, "headcount_max": 10, "headcount_exact": None}
               for i, s in enumerate(["long_tail"] * 5 + ["rebranded_or_domain_changed"] * 5)]

    def run_dry(self, payload: bytes):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ob.json"
            p.write_bytes(payload)
            before = sorted(Path(d).iterdir())
            report = import_dry_run(p, terms="unverified", reference_date=REF)
            self.assertEqual(sorted(Path(d).iterdir()), before)    # wrote nothing
            return report

    def test_ten_row_public_sample_is_not_usable(self):
        report = self.run_dry(json.dumps(self.OB_ROWS).encode())
        self.assertEqual(report["rows"], 10)
        self.assertEqual(report["usable_rows"], 10)
        self.assertEqual(report["changed_eligible"], 0)
        self.assertIn("no change-date column", report["changed_eligible_reason"])
        self.assertEqual(report["terms_status"], "unverified")
        self.assertFalse(report["usable_for_option_a"])
        self.assertTrue(any("60" in r for r in report["blocking_reasons"]))
        self.assertEqual(report["slices"], {"long_tail": 5, "rebranded_or_domain_changed": 5})
        self.assertNotIn("Austin", json.dumps(report))     # reports counts, never labels

    def test_jsonl_is_read_too(self):
        payload = "\n".join(json.dumps(r) for r in self.OB_ROWS).encode()
        self.assertEqual(self.run_dry(payload)["rows"], 10)


class PublishedContract(unittest.TestCase):
    """truth/schema.json is what Teja reads; it must say exactly what the validator enforces."""

    def test_schema_matches_validator(self):
        schema = json.loads((truth.TRUTH_DIR / "schema.json").read_text(encoding="utf-8"))
        self.assertEqual(tuple(c["name"] for c in schema["columns"]), COLUMNS)
        self.assertEqual(tuple(c["name"] for c in schema["columns"] if c["required"]), truth.REQUIRED)
        self.assertEqual(schema["rows"]["per_stratum"], {s: truth.PER_STRATUM for s in STRATA})


if __name__ == "__main__":
    unittest.main()
