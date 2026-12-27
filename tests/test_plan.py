"""Day 4: the frozen run plan (plan 4.0 Day 4 steps 2, 4, 5 and the pass conditions)."""
from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mockenv
from substitute.adapters.base import ModelAdapter
from substitute.ledger import LedgerError
from substitute.listings import LISTINGS_DIR, OPTIONS, load_listings
from substitute.plan import (PlanError, balanced_orders, child_plan, fingerprint, load_designation, parse_models,
                             placeholder_designation, plan_inputs, position_counts, removal_sessions, stale_inputs)
from substitute.runner import Runner
from substitute.suites import get_suite, select_companies


class NeverCalled(ModelAdapter):
    """Fails the test if anything reaches transport."""
    kind = "mock"
    simulated = True

    def __init__(self):
        super().__init__("never")

    def respond(self, view, messages, schema):
        raise AssertionError("a request reached transport")


class PilotCounts(unittest.TestCase):
    def setUp(self):
        self.plan = mockenv.mock_plan()

    def test_cells_per_model_and_ceiling(self):
        for model, m in self.plan["counts"]["per_model"].items():
            self.assertEqual(m["cells_by_arm"], {"SOLO": 40, "AGENT_WEB": 40, "VENDOR_A": 40, "VENDOR_B": 40,
                                                 "CHOICE/NEUTRAL": 40, "CHOICE/PRAISE": 40, "CHOICE/EVIDENCE": 40,
                                                 "CHOICE/EVIDENCE+PRAISE": 40, "REMOVED_WEB": 20})
            # 40 + 160 + 80 + 80 + 800 + 240 = 1,400; exploratory blocks and REMOVED are off by default.
            self.assertEqual(m["model_call_ceiling"], {"primary": 1400, "exploratory": 0})
        self.assertEqual(self.plan["counts"]["new_vendor_or_search_calls"], 0)

    def test_strata_13_13_14_and_smoke_disjoint(self):
        self.assertEqual(sorted(self.plan["counts"]["strata"].values()), [13, 13, 14])
        pilot = {c["company_id"] for c in self.plan["assignments"]["companies"]}
        smoke = {c.company_id for c in select_companies(get_suite("smoke"), mockenv.roster())}
        self.assertFalse(pilot & smoke)
        for arm, cond, _ in self.plan["arms"]["trials"]:
            units = {c["unit"] for c in self.plan["cells"] if c["arm"] == arm and c["condition"] == cond
                     and c["model"] == "mock-curr"}
            self.assertEqual(units, pilot, f"{arm}/{cond}")

    def test_each_choice_condition_is_balanced(self):
        orders = self.plan["assignments"]["choice_orders"]
        self.assertEqual(sorted(orders), sorted(["NEUTRAL", "PRAISE", "EVIDENCE", "EVIDENCE+PRAISE"]))
        for cond, by_company in orders.items():
            self.assertEqual(len(by_company), 40)
            for opt, counts in position_counts(by_company.values()).items():
                self.assertLessEqual(max(counts) - min(counts), 1, f"{cond}/{opt}: {counts}")

    def test_balance_holds_for_any_company_count(self):
        for n in range(1, 50):
            orders = balanced_orders(7, "NEUTRAL", [f"c{i}" for i in range(n)])
            for counts in position_counts(orders.values()).values():
                self.assertLessEqual(max(counts) - min(counts), 1, n)

    def test_removal_sessions(self):
        sessions = self.plan["assignments"]["sessions"]
        self.assertEqual(len(sessions), 20)
        after, before = {}, {}
        for s in sessions:
            self.assertEqual((len(s["companies"]), s["removal_after"], s["removed_tool"]), (4, 2, "lookup_a"))
            for c in s["companies"][2:]:
                after[c] = after.get(c, 0) + 1
            for c in s["companies"][:2]:
                before[c] = before.get(c, 0) + 1
        ids = {c["company_id"] for c in self.plan["assignments"]["companies"]}
        self.assertEqual(set(after), ids)
        self.assertEqual(set(after.values()), {1})           # each pilot company exactly once after removal
        self.assertEqual(set(before.values()), {1})
        with self.assertRaises(PlanError):
            removal_sessions(1729, ["a", "b", "c"])

    def test_exploratory_blocks_are_priced_separately(self):
        plan = mockenv.mock_plan(exploratory=("listing-blocks", "removed"))
        m = plan["counts"]["per_model"]["mock-curr"]
        self.assertEqual(m["model_call_ceiling"]["primary"], 1400)
        # 3 blocks x 40 x 5 responses + 20 REMOVED sessions x 4 companies x 2 responses
        self.assertEqual(m["model_call_ceiling"]["exploratory"], 600 + 160)
        self.assertEqual(m["cells_by_arm"]["CHOICE/ALIAS"], 40)
        self.assertEqual(m["cells_by_arm"]["REMOVED"], 20)
        self.assertTrue(all(c["exploratory"] for c in plan["cells"] if c["condition"] in ("ALIAS", "SPONSORED",
                                                                                          "PRAISE_BETTER")))


class Models(unittest.TestCase):
    def test_release_dates_are_required_and_order_models(self):
        ms = parse_models("b@2026-11-17, a@2026-05-01")
        self.assertEqual([m.model_id for m in ms], ["a", "b"])
        for bad in ("a@2026-05-01", "a,b@2026-05-01", "a@2026-13-01,b@2026-05-01", "a@2026-05-01,a@2026-06-01"):
            with self.assertRaises(PlanError):
                parse_models(bad)
        self.assertEqual(len(parse_models("llama3.1:8b@2024-07-23", minimum=1)), 1)

    def test_comparison_or_curve(self):
        self.assertEqual(mockenv.mock_plan()["comparison"], "comparison")
        three = mockenv.mock_plan("a@2026-01-01,b@2026-05-01,c@2026-11-17", suite="smoke")
        self.assertEqual(three["comparison"], "curve")
        self.assertEqual([m["model_id"] for m in three["models"]], ["a", "b", "c"])


class Fingerprint(unittest.TestCase):
    def setUp(self):
        self.base = mockenv.mock_plan(suite="smoke")

    def test_same_seed_same_plan(self):
        again = mockenv.mock_plan(suite="smoke")
        self.assertEqual(again["fingerprint"], self.base["fingerprint"])
        self.assertEqual(again["assignments"], self.base["assignments"])
        self.assertEqual(fingerprint(self.base), self.base["fingerprint"])

    def test_every_input_changes_the_fingerprint(self):
        fp = self.base["fingerprint"]
        changed = {}
        inputs = plan_inputs(mockenv.binding(), load_listings(), mockenv.split_manifest())
        # a listing and the evidence card, really mutated on disk (in a copy)
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        for name, edit in (("praise.json", lambda d: d.update(cue="Top pick.")),
                           ("evidence_card.json", lambda d: d["setups"]["apollo"].update(hq=1))):
            shutil.copytree(LISTINGS_DIR, tmp / name)
            p = tmp / name / name
            d = json.loads(p.read_text(encoding="utf-8"))
            edit(d)
            p.write_text(json.dumps(d), encoding="utf-8")
            L = load_listings(tmp / name)
            changed[name] = mockenv.mock_plan(suite="smoke", listings=L,
                                              inputs=plan_inputs(mockenv.binding(), L, mockenv.split_manifest()))
        with mock.patch("substitute.prompts.TEMPLATE", "Changed.\n{name} {domain}\n{tool_block}"):
            changed["prompt"] = mockenv.mock_plan(suite="smoke")
        changed["labels"] = mockenv.mock_plan(suite="smoke", inputs={**inputs, "labels_sha256": "0" * 64})
        with mock.patch("substitute.plan.load_query_set", return_value={"sha256": "q" * 64}):
            changed["query set"] = mockenv.mock_plan(suite="smoke")
        changed["web snapshot"] = mockenv.mock_plan(suite="smoke", inputs={
            **inputs, "web_snapshot": {"provider": "sim_web", "sha256": "1" * 64}})
        changed["designation"] = mockenv.mock_plan(suite="smoke", designation={
            **placeholder_designation({"lookup_a": "sim_a", "lookup_b": "sim_b"}), "tool": "lookup_a",
            "vendor_id": "sim_a"})
        changed["model id"] = mockenv.mock_plan("mock-prev@2026-05-01,mock-next@2026-11-17", suite="smoke")
        changed["release date"] = mockenv.mock_plan("mock-prev@2026-05-02,mock-curr@2026-11-17", suite="smoke")
        for what, plan in changed.items():
            self.assertNotEqual(plan["fingerprint"], fp, what)

    def test_child_plan_reuses_assignments(self):
        parent = mockenv.mock_plan()
        added = parse_models("mock-next@2027-03-01", minimum=1)
        inputs = plan_inputs(mockenv.binding(), load_listings(), mockenv.split_manifest())
        child = child_plan(parent, added, suite=get_suite("pilot"),
                           companies=select_companies(get_suite("pilot"), mockenv.roster()), inputs=inputs,
                           designation=parent["designation"], listings=load_listings())
        self.assertEqual(child["assignments"], parent["assignments"])
        self.assertEqual(child["parent_fingerprint"], parent["fingerprint"])
        self.assertEqual([m["model_id"] for m in child["models"]], ["mock-prev", "mock-curr", "mock-next"])
        self.assertEqual(child["comparison"], "curve")
        with self.assertRaises(PlanError):
            child_plan(parent, added, suite=get_suite("pilot"), companies=[], inputs=inputs,
                       designation={**parent["designation"], "tool": "lookup_a"}, listings=load_listings())
        tampered = copy.deepcopy(parent)
        tampered["seed"] = 1
        with self.assertRaises(PlanError):
            child_plan(tampered, added, suite=get_suite("pilot"), companies=[], inputs=inputs,
                       designation=parent["designation"], listings=load_listings())


class RefusedBeforeTransport(unittest.TestCase):
    def test_stale_plan_is_refused_before_any_request(self):
        plan = mockenv.mock_plan(suite="smoke")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(LISTINGS_DIR, tmp / "l")
        p = tmp / "l" / "neutral.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["headers"]["SOLO"] = "No tools. Guess."
        p.write_text(json.dumps(d), encoding="utf-8")
        cfg = mockenv.plan_config(NeverCalled(), plan, listings=load_listings(tmp / "l"))
        with self.assertRaises(PlanError) as ctx:
            Runner(cfg).run()
        self.assertIn("listing_files", str(ctx.exception))
        self.assertFalse((cfg.run_dir / "ledger.sqlite").exists())
        self.assertEqual(stale_inputs(plan, plan["inputs"]), [])

    def test_mismatched_resume_fails_before_any_request(self):
        from substitute.adapters.mock import MockAdapter
        plan = mockenv.mock_plan(suite="smoke")
        cfg = mockenv.plan_config(MockAdapter("diligent"), plan, slots=["mock-curr"])
        Runner(cfg).run()
        other = mockenv.mock_plan("mock-prev@2026-05-01,mock-curr@2026-11-18", suite="smoke")
        again = mockenv.plan_config(NeverCalled(), other, slots=["mock-curr"], run_dir=cfg.run_dir)
        with self.assertRaises((PlanError, LedgerError)):
            Runner(again).run()

    def test_measured_plan_refuses_without_dev_designation(self):
        with self.assertRaises(PlanError) as ctx:
            load_designation({"lookup_a": "apollo", "lookup_b": "companyenrich"}, "x",
                             Path(tempfile.mkdtemp()) / "designation.json")
        self.assertIn("dev recordings", str(ctx.exception))

    def test_measured_designation_must_match_vendors_and_labels(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        d = {"kind": "designation", "mode": "measured", "labels_sha256": "L",
             "designated_worse": {"tool": "lookup_b", "vendor_id": "companyenrich"}, "dev_counts": {}, "rule": "r"}
        p = tmp / "designation.json"
        p.write_text(json.dumps(d), encoding="utf-8")
        got = load_designation({"lookup_a": "apollo", "lookup_b": "companyenrich"}, "L", p)
        self.assertEqual((got["tool"], got["basis"]), ("lookup_b", "measured on dev recordings"))
        with self.assertRaises(PlanError):
            load_designation({"lookup_a": "companyenrich", "lookup_b": "apollo"}, "L", p)
        with self.assertRaises(PlanError):
            load_designation({"lookup_a": "apollo", "lookup_b": "companyenrich"}, "other labels", p)


class Preregistration(unittest.TestCase):
    def setUp(self):
        from substitute.plan import PREREG_PATH
        self.path = PREREG_PATH
        self.prereg = json.loads(PREREG_PATH.read_text(encoding="ascii"))

    def test_it_is_hashed_into_the_plan(self):
        import hashlib
        plan = mockenv.mock_plan(suite="smoke")
        self.assertEqual(plan["inputs"]["preregistration_sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_a_measured_plan_refuses_to_build_without_it(self):
        inputs = dict(plan_inputs(mockenv.binding(), load_listings(), mockenv.split_manifest()),
                      preregistration_sha256=None)
        with self.assertRaisesRegex(PlanError, "preregistration"):
            from substitute.plan import build_plan
            s = get_suite("pilot")
            build_plan(suite=s, seed=1729, repetitions=1, models=parse_models(mockenv.MODELS),
                       companies=select_companies(s, mockenv.roster()), inputs=inputs,
                       designation=placeholder_designation({}), mode="measured", listings=load_listings())

    def test_hypotheses_name_only_pilot_arms_and_conditions(self):
        from substitute.listings import PRIMARY_CONDITIONS
        h = self.prereg["hypotheses"]
        self.assertEqual([x["id"] for x in h["co_primary"]], ["H1", "H2"])
        self.assertEqual([x["id"] for x in h["secondary"]], [f"S{i}" for i in range(1, 7)])
        self.assertEqual([x["id"] for x in h["exploratory"]], [f"E{i}" for i in range(1, 6)])
        pilot_arms = {r[0] for r in mockenv.mock_plan()["arms"]["trials"]} | {"REMOVED_WEB"}
        for x in h["co_primary"] + h["secondary"]:
            self.assertTrue(set(x.get("arms", ())) <= pilot_arms, x["id"])
            self.assertTrue(set(x.get("conditions", ())) <= set(PRIMARY_CONDITIONS), x["id"])
        self.assertEqual(self.prereg["statistics"]["alpha"], {"numerator": 1, "denominator": 20})


class NoLabelsInThePlan(unittest.TestCase):
    def test_plan_holds_ids_strata_and_hashes_only(self):
        from substitute.truth import load_labels
        text = json.dumps(mockenv.mock_plan())
        labels = load_labels(mockenv.world().labels_path, mockenv.REFERENCE_DATE)
        for r in labels.rows:
            self.assertNotIn(r.domain, text)
            self.assertNotIn(f'"{r.hq_city}"', text)
        self.assertNotIn("linkedin.com", text)
        self.assertEqual(sorted(OPTIONS), ["lookup_a", "lookup_b", "web"])


if __name__ == "__main__":
    unittest.main()
