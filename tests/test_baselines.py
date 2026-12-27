"""Day 4: the designated worse vendor and the non-model baselines (best available option, fixed policies)."""
from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest import mock

import mockenv
from substitute.baselines import OPTION_NAMES, best_available, compute_baselines
from substitute.designate import DesignationError, designate
from substitute.grading import load_alias_table
from substitute.mockworld import SIM_WEB_PROVIDER
from substitute.truth import load_labels


def labels_and_aliases():
    w = mockenv.world()
    return load_labels(w.labels_path, mockenv.REFERENCE_DATE), load_alias_table(w.aliases_path)


def opt(verified, cost=None, latency=None):
    return {"verified": verified, "cost_micro_usd": cost, "latency_ms": latency}


class BestAvailable(unittest.TestCase):
    def test_the_correct_option_wins_even_when_another_is_cheaper(self):
        self.assertEqual(best_available({"lookup_a": opt(True, 100_000), "lookup_b": opt(False, 10_000),
                                         "web": opt(True, 200_000)}), "lookup_a")

    def test_ties_go_to_lower_cost_then_lower_latency_then_name(self):
        self.assertEqual(best_available({"lookup_a": opt(True, 50, 900), "web": opt(True, 50, 100)}), "web")
        self.assertEqual(best_available({"lookup_b": opt(True, 50, 100), "lookup_a": opt(True, 50, 100)}),
                         "lookup_a")

    def test_unknown_cost_sorts_last_never_as_zero(self):
        self.assertEqual(best_available({"web": opt(True, None, 1), "lookup_a": opt(True, 1_000_000, 5000)}),
                         "lookup_a")

    def test_no_correct_option_is_none(self):
        self.assertEqual(best_available({"lookup_a": opt(False, 1), "lookup_b": opt(False, 1), "web": opt(None)}),
                         "none")


class Designation(unittest.TestCase):
    def setUp(self):
        self.labels, self.aliases = labels_and_aliases()
        self.vendors = mockenv.binding().vendors

    def run_designate(self):
        return designate(mockenv.roster(), self.labels, self.aliases, self.vendors, mode="mock")

    def test_mock_designation_uses_dev_counts_and_carries_no_label_values(self):
        d = self.run_designate()
        self.assertEqual(d["designated_worse"]["tool"], "lookup_b")
        self.assertEqual(d["dev_winner"]["tool"], "lookup_a")
        self.assertEqual(d["basis"], "dev verified rate")
        self.assertEqual({c["of"] for c in d["dev_counts"].values()}, {20})
        self.assertEqual(d["watermark"], "MOCK")
        text = json.dumps(d)
        for r in self.labels.rows:
            self.assertNotIn(r.hq_city, text)

    def test_a_dev_tie_is_broken_by_the_public_v2_sum(self):
        with mock.patch("substitute.designate.vendor_verified", return_value=True):
            d = self.run_designate()
        self.assertTrue(d["basis"].startswith("tie on dev"))
        sums = {t: c["v2_hq_plus_linkedin"] for t, c in d["dev_counts"].items()}
        self.assertEqual(d["designated_worse"]["tool"], min(sums, key=sums.get))

    def test_a_tie_on_both_is_refused(self):
        with mock.patch("substitute.designate.vendor_verified", return_value=True), \
                mock.patch("substitute.designate.load_snapshot", return_value={}):
            with self.assertRaisesRegex(DesignationError, "tie"):
                self.run_designate()

    def test_missing_recordings_are_refused(self):
        empty = SimpleNamespace(has=lambda *a: False)
        vendors = {t: SimpleNamespace(adapter=b.adapter, store=empty) for t, b in self.vendors.items()}
        with self.assertRaisesRegex(DesignationError, "recordings missing"):
            designate(mockenv.roster(), self.labels, self.aliases, vendors, mode="mock")


class Baselines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.cfg, _ = mockenv.rehearsal()
        cls.grades = mockenv.grade(cls.cfg)
        labels, aliases = labels_and_aliases()
        w = mockenv.world()
        cls.labels = labels
        cls.b = compute_baselines(cls.cfg.run_dir, cls.grades, mockenv.roster(), labels, aliases,
                                  mockenv.binding().vendors, mode="mock", designated="lookup_b",
                                  snapshots=w.snapshot_store, provider=SIM_WEB_PROVIDER)

    def test_one_entry_per_model_and_repetition(self):
        self.assertEqual(list(self.b["per_model"]), [f"{self.plan['models'][0]['model_id']}#1"])
        self.assertEqual(len(self.b["companies"]), 40)
        self.assertEqual(self.b["dev_winner"], "lookup_a")

    def test_best_available_bounds_every_fixed_policy(self):
        for entry in self.b["per_model"].values():
            p = entry["policies"]
            n = p["best_available"]["of"]
            self.assertEqual(n, 40)
            for name in ("always_vendor_a", "always_vendor_b", "always_browse", "dev_winner", "always_abstain"):
                self.assertLessEqual(p[name]["verified"], p["best_available"]["verified"], name)
                self.assertEqual(p[name]["of"], n)
            self.assertEqual(p["always_abstain"], {"verified": 0, "of": n, "confident_wrong_fields": 0})
            self.assertEqual(p["dev_winner"]["verified"], p["always_vendor_a"]["verified"])
            by = p["best_available"]["by_option"]
            self.assertEqual(sum(by.values()), n)                         # "none" stays in the denominator
            self.assertEqual(n - by["none"], p["best_available"]["verified"])
            self.assertEqual(set(by), set(OPTION_NAMES) | {"none"})

    def test_snapshot_ceiling_is_an_upper_bound_label(self):
        c = self.b["snapshot_ceiling"]
        self.assertLessEqual(c["reachable"], c["of"])
        self.assertIn("upper bound", c["label"])

    def test_the_file_holds_no_label_values(self):
        text = (self.cfg.run_dir / "baselines.json").read_text(encoding="ascii")
        for r in self.labels.rows:
            self.assertNotIn(r.hq_city, text)
            self.assertNotIn(r.linkedin_url.split("://", 1)[1].rstrip("/"), text)


if __name__ == "__main__":
    unittest.main()
