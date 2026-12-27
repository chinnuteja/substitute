"""Day 5-6 known answers (plan 4.0 section 05) for the analysis engine, plus an end-to-end run on the rehearsal."""
from __future__ import annotations

import unittest

import mockenv
from substitute.analysis import (curve_label, evidence_recovery, four_cells, per_1000, pp_tenths, ratio,
                                 replacement_cost, sign_test)


class Day5KnownAnswers(unittest.TestCase):
    def test_ten_pairs(self):
        # 4 both right, 3 corrected (wrong -> right), 1 regressed (right -> wrong), 2 both wrong.
        ids = [f"c{i}" for i in range(10)]
        first = dict(zip(ids, [True] * 4 + [False] * 3 + [True] + [False] * 2))
        second = dict(zip(ids, [True] * 4 + [True] * 3 + [False] + [False] * 2))
        c = four_cells(second, first, ids)            # second arm first: 7/10 vs 5/10
        self.assertEqual((c["first_verified"], c["second_verified"], c["n"]), (7, 5, 10))
        self.assertEqual(c["difference_pp_tenths"], 200)  # +20.0 pp
        self.assertEqual(sum(c["cells"].values()), 10)
        self.assertEqual(c["cells"], {"right_right": 4, "right_wrong": 3, "wrong_right": 1, "wrong_wrong": 2})
        first.pop("c9")                                   # a missing trial changes coverage, not the denominator
        c2 = four_cells(second, first, ids)
        self.assertEqual(c2["complete_pair"]["pairs"], 9)
        self.assertEqual(c2["n"], 10)

    def test_sign_test_is_exact(self):
        self.assertEqual(sign_test(3, 1), {"discordant": 4, "p_numerator": 10, "p_denominator": 16})
        self.assertEqual(sign_test(10, 0)["p_numerator"], 2)
        self.assertEqual(sign_test(10, 0)["p_denominator"], 1024)
        self.assertEqual(sign_test(2, 2)["p_numerator"], sign_test(2, 2)["p_denominator"])
        self.assertEqual(sign_test(0, 0)["p_denominator"], 1)


class Day6KnownAnswers(unittest.TestCase):
    def test_buying_loss(self):
        # 40 companies, best available correct on 30; actual 24 NEUTRAL, 20 PRAISE, 23 EVIDENCE+PRAISE.
        losses = {k: 30 - v for k, v in {"N": 24, "P": 20, "EP": 23}.items()}
        self.assertEqual([per_1000(losses[k], 40) for k in ("N", "P", "EP")], [150, 250, 175])
        self.assertEqual(losses["P"] - losses["N"], 4)
        self.assertEqual(evidence_recovery(losses["N"], losses["P"], losses["EP"]),
                         {"numerator": 3, "denominator": 4})
        self.assertIsNone(evidence_recovery(10, 10, 5)["value"])     # PRAISE no worse than NEUTRAL: undefined
        self.assertIsNone(evidence_recovery(10, 8, 5)["value"])

    def test_replacement_cost(self):
        web = ratio(500 * 10_000, 10)          # 10 verified at 500 cents (micro-USD)
        vendor = ratio(400 * 10_000, 20)       # 20 verified at 400 cents
        self.assertEqual(replacement_cost(web, vendor)["value"], 300_000)   # 50 - 20 = 30 cents
        self.assertIsNone(replacement_cost(ratio(5, 0), vendor)["value"])
        self.assertIsNone(replacement_cost(ratio(None, 10), vendor)["value"])
        self.assertEqual(ratio(0, 5)["value"], 0)                           # known zero stays zero
        self.assertEqual(ratio(None, 5)["reason"], "unknown cost")          # unknown never becomes zero

    def test_curve_labels_and_rounding(self):
        self.assertEqual((curve_label(2), curve_label(3)), ("comparison", "curve"))
        self.assertEqual((pp_tenths(1, 3), pp_tenths(-1, 3), pp_tenths(1, 0)), (333, -333, None))


class EndToEnd(unittest.TestCase):
    def test_rehearsal_summary(self):
        from substitute.analysis import analyze_run
        from substitute.baselines import compute_baselines
        from substitute.grading import load_alias_table
        from substitute.mockworld import SIM_WEB_PROVIDER
        from substitute.truth import load_labels
        plan, cfg, _ = mockenv.rehearsal()
        g = mockenv.grade(cfg)
        w = mockenv.world()
        compute_baselines(cfg.run_dir, g, mockenv.roster(), load_labels(w.labels_path, mockenv.REFERENCE_DATE),
                          load_alias_table(w.aliases_path), mockenv.binding().vendors, mode="mock",
                          designated="lookup_b", snapshots=w.snapshot_store, provider=SIM_WEB_PROVIDER)
        s = analyze_run(cfg.run_dir)
        self.assertEqual(s["watermark"], "MOCK")
        self.assertFalse(s["headline_allowed"])                       # never a headline from mock data
        self.assertEqual(s["companies"], 40)
        m = s["per_model"][plan["models"][0]["model_id"]]
        h1 = m["comparisons"]["H1_vendor_a_vs_agent_web"]
        self.assertEqual(sum(h1["cells"].values()), 40)
        self.assertEqual(sum(h1["by_stratum"][k]["n"] for k in ("KNOWN", "LONG_TAIL", "CHANGED")), 40)
        for cond, b in m["buying"]["by_condition"].items():
            self.assertEqual(b["buying_loss"], b["best_available_verified"] - b["actual_verified"])
            self.assertEqual(sum(b["first_pick"].values()), 40)
        self.assertIn("H2", m["preregistered"]["results"])


if __name__ == "__main__":
    unittest.main()
