"""Deterministic normalizers and grader: LinkedIn variants, HQ folding, aliases, confident-wrong."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from substitute import grading
from substitute.grading import (ABSTAINED, CORRECT, UNGRADABLE, WRONG, AliasTableError, answer_reachable,
                                grade_answer, load_alias_table)
from substitute.normalize import fold_text, normalize_linkedin
from substitute.truth import validate_labels

try:
    from tests.synthetic import simulated_snapshot, synthetic_labels_csv, synthetic_rows, to_csv
except ImportError:
    from synthetic import simulated_snapshot, synthetic_labels_csv, synthetic_rows, to_csv

REF = date(2026, 11, 17)


def truth_row(**changes):
    rows = synthetic_rows()
    rows[0].update(changes)
    result = validate_labels(to_csv(rows), REF)
    assert result.ok, result.errors[:3]
    return result.rows[0]


def table(cities=None, countries=None, frozen=True):
    d = tempfile.mkdtemp()
    p = Path(d) / "aliases.json"
    p.write_text(json.dumps({"schema_version": 1, "frozen": frozen, "built_from": "dev", "note": "",
                             "cities": cities or {}, "countries": countries or {}}), encoding="utf-8")
    return load_alias_table(p)


class LinkedInVariants(unittest.TestCase):
    def test_company_page_variants(self):
        cases = {
            "https://www.linkedin.com/company/acme/": "acme",
            "http://uk.linkedin.com/company/Acme?trk=x#about": "acme",
            "linkedin.com/company/acme/about/": "acme",
            "https://de.linkedin.com/company/acme": "acme",
            "https://m.linkedin.com/company/acme/jobs": "acme",
            "  HTTPS://WWW.LINKEDIN.COM/COMPANY/ACME  ": "acme",
            "https://www.linkedin.com/company/caf%C3%A9-co": "café-co",
        }
        for url, slug in cases.items():
            n = normalize_linkedin(url)
            self.assertEqual((n.kind, n.slug), ("company", slug), url)

    def test_non_company_pages(self):
        self.assertEqual(normalize_linkedin("https://www.linkedin.com/showcase/acme-cloud/").kind, "showcase")
        self.assertEqual(normalize_linkedin("https://www.linkedin.com/school/acme-u/").kind, "school")
        self.assertEqual(normalize_linkedin("https://www.linkedin.com/in/someone").kind, "other")
        self.assertEqual(normalize_linkedin("https://notlinkedin.com/company/acme").kind, "other")
        self.assertEqual(normalize_linkedin("https://linkedin.com.evil.example/company/acme").kind, "other")
        self.assertEqual(normalize_linkedin("").kind, "invalid")
        self.assertEqual(normalize_linkedin(None).kind, "invalid")
        self.assertEqual(normalize_linkedin("https://www.linkedin.com/company/").kind, "invalid")

    def test_fold_text(self):
        self.assertEqual(fold_text("São  Paulo"), "sao paulo")
        self.assertEqual(fold_text("St. John's"), "st john s")
        self.assertEqual(fold_text("Winston-Salem"), "winston salem")


class Grader(unittest.TestCase):
    def setUp(self):
        self.truth = truth_row()          # Synthetic Known 01: city London? see synthetic CITIES
        self.city = self.truth.hq_city
        self.aliases = table()

    def answer(self, **kw):
        base = {"hq_city": self.city, "hq_country": self.truth.hq_country,
                "linkedin_url": "https://www.linkedin.com/company/synth-known-01", "confidence": "high"}
        base.update(kw)
        return base

    def test_all_correct_is_verified(self):
        g = grade_answer(self.answer(), self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"], {"hq_city": CORRECT, "hq_country": CORRECT, "linkedin": CORRECT})
        self.assertTrue(g["verified"])
        self.assertEqual(g["confident_wrong"], [])

    def test_wrong_with_high_confidence_is_confident_wrong(self):
        g = grade_answer(self.answer(hq_city="Paris"), self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["hq_city"], WRONG)
        self.assertFalse(g["verified"])
        self.assertEqual(g["confident_wrong"], ["hq_city"])
        g = grade_answer(self.answer(hq_city="Paris", confidence="low"), self.truth, self.aliases, split="dev")
        self.assertEqual(g["confident_wrong"], [])

    def test_abstention_is_never_confident_wrong(self):
        g = grade_answer(self.answer(hq_city=None, linkedin_url="  "), self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["hq_city"], ABSTAINED)
        self.assertEqual(g["fields"]["linkedin"], ABSTAINED)
        self.assertEqual(g["confident_wrong"], [])
        self.assertFalse(g["verified"])

    def test_linkedin_wrong_kinds_and_ungradable(self):
        g = grade_answer(self.answer(linkedin_url="https://www.linkedin.com/showcase/synth-known-01"),
                         self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["linkedin"], WRONG)
        g = grade_answer(self.answer(linkedin_url="https://www.linkedin.com/company/1234567"),
                         self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["linkedin"], UNGRADABLE)
        self.assertEqual(g["confident_wrong"], [])
        g = grade_answer(self.answer(linkedin_url="not a url"), self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["linkedin"], WRONG)

    def test_linkedin_alternates(self):
        t = truth_row(linkedin_url_alternates="https://www.linkedin.com/company/synth-old-name")
        g = grade_answer(self.answer(linkedin_url="https://uk.linkedin.com/company/synth-old-name/"),
                         t, self.aliases, split="dev")
        self.assertEqual(g["fields"]["linkedin"], CORRECT)

    def test_country_rules(self):
        lower = grade_answer(self.answer(hq_country=self.truth.hq_country.lower()), self.truth, self.aliases, split="dev")
        self.assertEqual(lower["fields"]["hq_country"], CORRECT)
        g = grade_answer(self.answer(hq_country="Narnia"), self.truth, self.aliases, split="dev")
        self.assertEqual(g["fields"]["hq_country"], WRONG)
        t = truth_row(hq_city="London", hq_country="GB")
        no_alias = grade_answer(self.answer(hq_city="London", hq_country="UK"), t, self.aliases, split="dev")
        self.assertEqual(no_alias["fields"]["hq_country"], WRONG)
        with_alias = grade_answer(self.answer(hq_city="London", hq_country="UK"), t,
                                  table(countries={"UK": "GB"}), split="dev")
        self.assertEqual(with_alias["fields"]["hq_country"], CORRECT)

    def test_city_folding_and_aliases(self):
        t = truth_row(hq_city="São Paulo", hq_country="BR")
        g = grade_answer(self.answer(hq_city="sao paulo", hq_country="BR"), t, self.aliases, split="dev")
        self.assertEqual(g["fields"]["hq_city"], CORRECT)
        t = truth_row(hq_city="New York", hq_country="US")
        plain = grade_answer(self.answer(hq_city="New York City", hq_country="US"), t, self.aliases, split="dev")
        self.assertEqual(plain["fields"]["hq_city"], WRONG)
        aliased = grade_answer(self.answer(hq_city="New York City", hq_country="US"), t,
                               table(cities={"US": {"new york city": "new york"}}), split="dev")
        self.assertEqual(aliased["fields"]["hq_city"], CORRECT)

    def test_invalid_answer_scores_nothing(self):
        g = grade_answer(None, self.truth, self.aliases, split="dev")
        self.assertEqual(g["status"], "INVALID")
        self.assertEqual(set(g["fields"].values()), {WRONG})
        self.assertFalse(g["verified"])
        self.assertEqual(g["confident_wrong"], [])

    def test_non_string_values_are_wrong_not_crash(self):
        g = grade_answer(self.answer(hq_city=["London"], hq_country=7), self.truth, self.aliases, split="dev")
        self.assertEqual((g["fields"]["hq_city"], g["fields"]["hq_country"]), (WRONG, WRONG))


class AliasTable(unittest.TestCase):
    def test_default_table_is_frozen_and_pinned(self):
        # D26: frozen before any measured grading, written from public variants without reading labels.
        t = load_alias_table()
        self.assertTrue(t.frozen)
        self.assertEqual(t.sha256, "2a1cfbd5b4eb29af12468c9fafa3c29ef712222d0c6ad77d376ebdf819fc121d")
        self.assertEqual(t.sha256, load_alias_table().sha256)
        self.assertEqual((t.countries["UNITED STATES"], t.countries["UK"]), ("US", "GB"))
        self.assertEqual(t.cities["IN"]["bangalore"], "bengaluru")

    def test_pilot_grading_requires_a_frozen_table(self):
        with self.assertRaises(AliasTableError):
            grade_answer({"hq_city": "x"}, truth_row(), table(frozen=False), split="pilot")
        grade_answer({"hq_city": "x"}, truth_row(), table(frozen=True), split="pilot")

    def test_malformed_tables_rejected(self):
        for bad in ({"countries": {"UK": "GBR"}}, {"cities": {"USA": {}}}, {"cities": {"US": {"New York": "x"}}}):
            with self.assertRaises(AliasTableError):
                table(**bad)


class Reachability(unittest.TestCase):
    def test_answer_reachable_in_snapshot(self):
        snap = simulated_snapshot()
        t = truth_row(hq_city="Austin", hq_country="US",
                      linkedin_url="https://www.linkedin.com/company/acme-widgets")
        r = answer_reachable(snap, t)
        self.assertEqual((r["hq_city"], r["linkedin"], r["all"]), (True, True, True))
        self.assertIsNone(r["hq_country"])
        t2 = truth_row(hq_city="Denver", linkedin_url="https://www.linkedin.com/company/other-co")
        r2 = answer_reachable(snap, t2)
        self.assertEqual((r2["hq_city"], r2["linkedin"], r2["all"]), (False, False, False))


if __name__ == "__main__":
    unittest.main()
