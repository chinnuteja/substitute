"""Public race table: derived from the frozen snapshot, integer arithmetic, hand-checked values."""
import unittest

from substitute.race import race_table
from substitute.schema import canonical_json
from substitute.sources import load_snapshot


class Race(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = load_snapshot()
        cls.race = race_table(cls.snap)
        cls.rows = {r["id"]: r for r in cls.race["rows"]}

    def test_base_is_fastest_complete_database(self):
        self.assertEqual(self.race["base"], "apollo")

    def test_hand_checked_multiples(self):
        f = self.rows["firecrawl_agent"]
        self.assertEqual((f["latency_multiple"], f["latency_ratio"]), (396, "39617/100"))
        self.assertEqual((f["cost_multiple"], f["cost_ratio"]), (2, "3445/1699"))
        self.assertEqual(f["type"], "web_agent")
        self.assertEqual(f["overall_pct_tenths"], 959)
        self.assertEqual(self.rows["zoominfo"]["cost_multiple"], 17)        # 29050 // 1699
        self.assertEqual(self.rows["companyenrich"]["cost_multiple"], 0)    # cheaper than the base
        self.assertEqual(self.rows["companyenrich"]["cost_ratio"], "855/1699")
        self.assertEqual(self.rows["apollo"]["latency_multiple"], 1)

    def test_incomplete_prices_excluded_with_reason(self):
        excluded = {e["id"]: e["reason"] for e in self.race["excluded"]}
        self.assertEqual(sorted(excluded), ["nimble_standard", "seltz_companies", "seltz_web"])
        self.assertTrue(all("incomplete" in r for r in excluded.values()))
        self.assertEqual(len(self.race["rows"]), 10)

    def test_labels_and_context(self):
        self.assertEqual(self.race["provenance"], "derived")
        self.assertIn("not a claim about the study companies", self.race["note"])
        self.assertEqual(self.race["context"]["model"], "GPT-6.3 Astra")
        self.assertEqual(self.race["context"]["overall_pct_tenths"], 490)
        for r in self.race["rows"]:
            for k in ("median_ms", "batch_cents", "latency_multiple", "cost_multiple", "overall_pct_tenths"):
                self.assertIsInstance(r[k], int)
            self.assertTrue(r["type_source_url"].startswith("https://"))

    def test_order_invariant(self):
        self.assertEqual(canonical_json(race_table(self.snap.reversed())), canonical_json(self.race))


if __name__ == "__main__":
    unittest.main()
