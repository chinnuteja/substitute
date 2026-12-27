"""Known-answer tests for the Day 1 decision engine.

Every expected number below was hand-checked from the frozen CSV in
SUBSTITUTE_7_DAY_BUILD.md section 03 before the engine was written:

  lower = max(0, sum(c) - (k - 1) * 873), upper = min(c)
  net   = joint * value_cents - batch_cents

Never weaken an expectation to make a test pass (rule 9).
"""
import json
import unittest

from substitute import scoring
from substitute.schema import canonical_json
from substitute.scoring import ParameterError, decide
from substitute.sources import load_snapshot


def interval(decision, setup_id, kind="joint"):
    for p in decision["providers"]:
        if p["id"] == setup_id:
            if kind == "joint":
                return (p["joint_low"], p["joint_high"])
            return (p["net_low_cents"], p["net_high_cents"])
    raise AssertionError(f"{setup_id} not among eligible providers")


class SnapshotEligibility(unittest.TestCase):
    def setUp(self):
        self.snap = load_snapshot()

    def test_default_caps_two_eligible_eleven_excluded_three_partial(self):
        eligible, excluded = scoring.eligibility(self.snap, 200, 1700)
        self.assertEqual([s.id for s in eligible], ["apollo", "companyenrich"])
        self.assertEqual(len(excluded), 11)
        partial = [e["id"] for e in excluded
                   if any(r["code"] == "incomplete_price" for r in e["reasons"])]
        self.assertEqual(sorted(partial), ["nimble_standard", "seltz_companies", "seltz_web"])
        # every exclusion carries at least one readable reason
        for e in excluded:
            self.assertTrue(e["reasons"])
            for r in e["reasons"]:
                self.assertTrue(r["detail"])

    def test_median_cap_99_vs_100(self):
        for objective, value in (("accuracy", None), ("value", 7)):
            d = decide(self.snap, "hq,linkedin", 99, 1700, objective, value)
            self.assertEqual(d["status"], "NO_ELIGIBLE")
            self.assertIsNone(d["winner"])
        d = decide(self.snap, "hq,linkedin", 100, 1700, "accuracy")
        self.assertEqual(d["eligible"], ["apollo"])
        self.assertEqual(d["status"], "WINNER")
        self.assertEqual(d["winner"], "apollo")
        self.assertEqual(d["basis"], "sole_eligible")

    def test_budget_1698_vs_1699(self):
        d = decide(self.snap, "hq,linkedin", 200, 1698, "accuracy")
        self.assertNotIn("apollo", d["eligible"])
        self.assertIn("apollo", [e["id"] for e in d["excluded"]])
        d = decide(self.snap, "hq,linkedin", 200, 1699, "accuracy")
        self.assertIn("apollo", d["eligible"])


class AccuracyObjective(unittest.TestCase):
    def setUp(self):
        self.snap = load_snapshot()

    def test_hq_linkedin_apollo_leads_by_75(self):
        d = decide(self.snap, "hq,linkedin", 200, 1700, "accuracy")
        self.assertEqual(interval(d, "apollo"), (712, 790))
        self.assertEqual(interval(d, "companyenrich"), (582, 637))
        self.assertEqual((d["status"], d["winner"], d["basis"]), ("WINNER", "apollo", "strict_dominance"))
        self.assertEqual(d["margin"], 75)

    def test_employees_linkedin_companyenrich_leads_by_37(self):
        d = decide(self.snap, "employees,linkedin", 200, 1700, "accuracy")
        self.assertEqual(interval(d, "apollo"), (640, 723))
        self.assertEqual(interval(d, "companyenrich"), (760, 815))
        self.assertEqual((d["status"], d["winner"]), ("WINNER", "companyenrich"))
        self.assertEqual(d["margin"], 37)

    def test_three_fields_unresolved(self):
        d = decide(self.snap, "hq,employees,linkedin", 200, 1700, "accuracy")
        self.assertEqual(interval(d, "apollo"), (562, 723))
        self.assertEqual(interval(d, "companyenrich"), (524, 637))
        self.assertEqual(d["status"], "UNRESOLVED")
        self.assertIsNone(d["winner"])
        self.assertEqual(d["contenders"], ["apollo", "companyenrich"])
        [missing] = d["missing_comparisons"]
        self.assertEqual((missing["a"], missing["b"], missing["kind"]), ("apollo", "companyenrich", "overlap"))

    def test_field_order_does_not_matter(self):
        a = decide(self.snap, "linkedin,hq", 200, 1700, "accuracy")
        b = decide(self.snap, "hq,linkedin", 200, 1700, "accuracy")
        self.assertEqual(canonical_json(a), canonical_json(b))


class ValueObjective(unittest.TestCase):
    def setUp(self):
        self.snap = load_snapshot()

    def run_value(self, cents):
        return decide(self.snap, "hq,linkedin", 200, 1700, "value", cents)

    def test_value_sequence_1_3_7_15(self):
        self.assertEqual(self.run_value(1)["winner"], "SKIP")
        self.assertEqual(self.run_value(3)["winner"], "companyenrich")
        d7 = self.run_value(7)
        self.assertEqual(d7["status"], "UNRESOLVED")
        self.assertEqual(interval(d7, "apollo", "net"), (3285, 3831))
        self.assertEqual(interval(d7, "companyenrich", "net"), (3219, 3604))
        self.assertEqual(d7["contenders"], ["apollo", "companyenrich"])
        self.assertEqual(self.run_value(15)["winner"], "apollo")

    def test_threshold_question_at_7_cents(self):
        t = self.run_value(7)["threshold"]
        self.assertEqual(t["premium_provider"], "apollo")
        self.assertEqual(t["other_provider"], "companyenrich")
        self.assertEqual(t["premium_cents"], 844)
        self.assertEqual(t["min_more_records"], 121)
        self.assertFalse(t["exact_division_tie"])
        self.assertTrue(t["skip_ruled_out"])
        self.assertEqual(t["question"],
                         "Did Apollo return at least 121 more companies with both fields correct?")
        # both answers are possible given the field totals alone
        self.assertEqual((t["difference_low"], t["difference_high"]), (75, 208))

    def test_threshold_exact_division_is_a_tie(self):
        self.assertEqual(scoring.premium_threshold(844, 7), (121, False))
        self.assertEqual(scoring.premium_threshold(844, 4), (212, True))   # 211 * 4 == 844 is a tie
        self.assertEqual(scoring.premium_threshold(0, 5), (1, True))

    def test_skip_competes_at_zero(self):
        d = self.run_value(1)
        skip = [o for o in d["options"] if o["id"] == "SKIP"]
        self.assertEqual(skip, [{"id": "SKIP", "low": 0, "high": 0}])


class StrictRuleAndTies(unittest.TestCase):
    def test_exact_tie_is_unresolved_with_tie_reason(self):
        r = scoring.resolve([("a", 5, 5), ("b", 5, 5)])
        self.assertEqual(r["status"], "UNRESOLVED")
        self.assertEqual(r["unresolved_reason"], "tie")

    def test_touching_bounds_are_a_tie_not_a_win(self):
        # a's worst case equals b's best case: the strict rule refuses to pick a
        r = scoring.resolve([("a", 10, 20), ("b", 0, 10)])
        self.assertEqual(r["status"], "UNRESOLVED")
        self.assertEqual(r["unresolved_reason"], "tie")
        r = scoring.resolve([("a", 11, 20), ("b", 0, 10)])
        self.assertEqual((r["status"], r["winner"], r["margin"]), ("WINNER", "a", 1))

    def test_skip_tie_with_breakeven_provider(self):
        r = scoring.resolve([("p", -10, 0), ("SKIP", 0, 0)])
        self.assertEqual(r["status"], "UNRESOLVED")
        self.assertEqual(r["unresolved_reason"], "tie")


class BadInputs(unittest.TestCase):
    def setUp(self):
        self.snap = load_snapshot()

    def assertRejected(self, **kwargs):
        args = dict(fields="hq,linkedin", max_ms=200, budget_cents=1700,
                    objective="accuracy", value_cents=None)
        args.update(kwargs)
        with self.assertRaises(ParameterError) as ctx:
            decide(self.snap, **args)
        self.assertTrue(str(ctx.exception))
        return str(ctx.exception)

    def test_rejects_empty_and_duplicate_fields(self):
        self.assertRejected(fields="")
        self.assertRejected(fields="hq,,linkedin")
        self.assertIn("duplicate", self.assertRejected(fields="hq,hq"))
        self.assertRejected(fields=[])

    def test_rejects_unknown_and_founded(self):
        self.assertIn("unknown", self.assertRejected(fields="hq,revenue"))
        self.assertIn("871", self.assertRejected(fields="hq,founded"))

    def test_rejects_negative_or_non_integer_parameters(self):
        self.assertRejected(budget_cents=-1)
        self.assertRejected(max_ms=-5)
        self.assertRejected(budget_cents=17.5)
        self.assertRejected(max_ms=True)
        self.assertRejected(objective="value", value_cents=None)
        self.assertRejected(objective="value", value_cents=0)
        self.assertRejected(objective="accuracy", value_cents=7)
        self.assertRejected(objective="cheapest")


class OrderInvariance(unittest.TestCase):
    def test_reversing_rows_changes_no_decision(self):
        snap = load_snapshot()
        rev = snap.reversed()
        self.assertNotEqual([s.id for s in snap.setups], [s.id for s in rev.setups])
        cases = [("hq,linkedin", 200, 1700, "accuracy", None),
                 ("hq,employees,linkedin", 200, 1700, "accuracy", None),
                 ("hq,linkedin", 200, 1700, "value", 7),
                 ("industry,employees", 100000, 100000, "value", 9),
                 ("hq", 100000, 100000, "accuracy", None)]
        for c in cases:
            self.assertEqual(canonical_json(decide(snap, *c)), canonical_json(decide(rev, *c)), c)

    def test_canonical_json_is_stable(self):
        snap = load_snapshot()
        d = decide(snap, "hq,linkedin", 200, 1700, "value", 7)
        text = canonical_json(d)
        self.assertEqual(text, canonical_json(json.loads(text)))
        self.assertTrue(text.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
