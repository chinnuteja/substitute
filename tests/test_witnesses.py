"""Witness worlds: same field totals, opposite winners."""
import itertools
import unittest

from substitute import witnesses
from substitute.scoring import joint_bounds
from substitute.sources import load_snapshot
from substitute.witnesses import WitnessError, bins, explain_case, marginals_from_bins


class Bins(unittest.TestCase):
    def test_bins_and_reconstructed_marginals(self):
        cells = bins(873, 795, 790, 730)
        self.assertEqual(cells, (730, 65, 60, 18))
        self.assertEqual(sum(cells), 873)
        self.assertEqual(marginals_from_bins(cells), (795, 790, 730, 873))
        self.assertEqual(bins(873, 637, 818, 630), (630, 7, 188, 48))

    def test_infeasible_joint_rejected(self):
        with self.assertRaises(WitnessError):
            bins(873, 795, 790, 791)        # above min(a, b)
        with self.assertRaises(WitnessError):
            bins(873, 795, 790, 711)        # below a + b - N
        with self.assertRaises(WitnessError):
            bins(873, 874, 790, 790)        # marginal above N

    def test_feasible_range_matches_bounds_exhaustively_small(self):
        for n in range(0, 9):
            for a, b in itertools.product(range(n + 1), repeat=2):
                feasible = []
                for j in range(0, n + 1):
                    try:
                        cells = bins(n, a, b, j)
                    except WitnessError:
                        continue
                    self.assertEqual(marginals_from_bins(cells), (a, b, j, n))
                    feasible.append(j)
                self.assertEqual((min(feasible), max(feasible)), joint_bounds([a, b], n))
                self.assertEqual(feasible, list(range(min(feasible), max(feasible) + 1)))


class HeadlineCase(unittest.TestCase):
    def test_hq_linkedin_07_curated_worlds(self):
        e = explain_case(load_snapshot(), "hq-linkedin-07")
        self.assertEqual(e["decision"]["status"], "UNRESOLVED")
        w = e["witnesses"]
        self.assertEqual(w["label"], "Illustrative, same field totals")
        self.assertEqual(w["provenance"], "illustrative")
        world1, world2 = w["curated"]
        self.assertEqual(world1["joints"], {"apollo": 730, "companyenrich": 630})
        self.assertEqual(world1["nets_cents"], {"apollo": 3411, "companyenrich": 3555, "SKIP": 0})
        self.assertEqual((world1["winner"], world1["margin_cents"]), ("companyenrich", 144))
        self.assertEqual(world2["joints"], {"apollo": 780, "companyenrich": 620})
        self.assertEqual(world2["nets_cents"], {"apollo": 3761, "companyenrich": 3485, "SKIP": 0})
        self.assertEqual((world2["winner"], world2["margin_cents"]), ("apollo", 276))
        # same field totals in both worlds
        for world in (world1, world2):
            for p in world["providers"]:
                self.assertEqual(sum(p["bins"]), 873)
        totals = lambda world: {p["id"]: (p["field_a"], p["field_b"]) for p in world["providers"]}
        self.assertEqual(totals(world1), totals(world2))
        self.assertEqual(totals(world1), {"apollo": (795, 790), "companyenrich": (637, 818)})

    def test_generic_extreme_worlds_have_opposite_winners(self):
        e = explain_case(load_snapshot(), "hq-linkedin-07")
        winners = sorted(w["winner"] for w in e["witnesses"]["extremes"])
        self.assertEqual(winners, ["apollo", "companyenrich"])

    def test_curated_world_is_ignored_off_default_caps(self):
        e = explain_case(load_snapshot(), "hq-linkedin-07", max_ms=200, budget_cents=1699)
        self.assertEqual(e["witnesses"]["curated"], [])

    def test_resolved_case_has_no_witnesses(self):
        e = explain_case(load_snapshot(), "hq-linkedin-15")
        self.assertEqual(e["decision"]["winner"], "apollo")
        self.assertIsNone(e["witnesses"])

    def test_bad_case_ids(self):
        from substitute.scoring import ParameterError
        for bad in ("hq-linkedin", "hq-linkedin-7", "hq-hq-07", "hq-founded-07", "x", "hq-linkedin-00"):
            with self.assertRaises(ParameterError):
                witnesses.parse_case_id(bad)


if __name__ == "__main__":
    unittest.main()
