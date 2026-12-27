"""The 120-scenario grid and the bounds formula, each confirmed independently."""
import itertools
import unittest

from substitute.grid import run_grid
from substitute.scoring import joint_bounds
from substitute.sources import load_snapshot

try:
    from tests import bruteforce
except ImportError:  # run as `discover -s tests`, where tests/ itself is on sys.path
    import bruteforce


class Grid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = run_grid(load_snapshot())

    def test_shape(self):
        cases = [s["case"] for s in self.grid["scenarios"]]
        self.assertEqual(len(cases), 120)
        self.assertEqual(len(set(cases)), 120)
        self.assertIn("hq-linkedin-07", cases)
        self.assertIn("not a buyer distribution", self.grid["weighting"])

    def test_plan_counts(self):
        self.assertEqual(self.grid["summary"],
                         {"apollo": 22, "companyenrich": 67, "SKIP": 6, "UNRESOLVED": 25})
        self.assertEqual(self.grid["unresolved_by_pair"],
                         {"hq-employees": 15, "hq-linkedin": 7, "hq-industry": 3})

    def test_bruteforce_agrees_scenario_by_scenario(self):
        brute = bruteforce.grid()
        mine = {s["case"]: (s["winner"] or s["status"]) for s in self.grid["scenarios"]}
        self.assertEqual(mine, brute)


class BoundsFormulaByEnumeration(unittest.TestCase):
    def test_binary_masks_cohorts_1_to_4_fields_1_to_3(self):
        for n in range(1, 5):
            for k in range(1, 4):
                observed = {}
                for bits in itertools.product((0, 1), repeat=n * k):
                    rows = [bits[i * k:(i + 1) * k] for i in range(n)]
                    sums = tuple(sum(r[f] for r in rows) for f in range(k))
                    joint = sum(all(r) for r in rows)
                    lo, hi = observed.get(sums, (joint, joint))
                    observed[sums] = (min(lo, joint), max(hi, joint))
                for sums, (lo, hi) in observed.items():
                    self.assertEqual(joint_bounds(sums, n), (lo, hi), (n, k, sums))


if __name__ == "__main__":
    unittest.main()
