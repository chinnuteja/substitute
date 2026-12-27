"""Day 4: listing conditions and the evidence card (plan 4.0 section 04 and Day 4 step 1)."""
from __future__ import annotations

import copy
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import mockenv
from substitute.evidence import (CARD_PATH, CARD_VENDOR_SETUPS, build_card, card_bytes, card_line, load_card,
                                 verify_card, web_reference)
from substitute.listings import (CONDITIONS, EXPLORATORY_CONDITIONS, LISTINGS_DIR, PRIMARY_CONDITIONS, ListingError,
                                 VendorOption, load_listings, tool_block)
from substitute.plan import alias_map, invert_aliases
from substitute.prompts import BLOCK_PLACEHOLDER, build_prompt
from substitute.sources import load_snapshot
from substitute.truth import load_labels

V = {"lookup_a": VendorOption("lookup_a", "Apollo", 19_462, 100, "apollo"),
     "lookup_b": VendorOption("lookup_b", "CompanyEnrich", None, None, "companyenrich")}
ORDER = ("web", "lookup_a", "lookup_b")
L = load_listings()
CUE = L.praise["cue"]


def block(condition, order=ORDER, designated="lookup_b", aliases=None, listings=None):
    return tool_block("CHOICE", V, 5_000, order, condition, 900, designated=designated,
                      aliases=aliases or alias_map(1729, L.exploratory["alias_names"]), listings=listings)


def option_line(text: str, tool: str) -> str:
    marker = "web_search and web_fetch:" if tool == "web" else f"{tool}:"
    return next(l for l in text.split("\n") if l.startswith("Option ") and marker in l)


class NeutralIsUnchanged(unittest.TestCase):
    def test_golden_neutral_prompts(self):
        # Byte-identical to the Day 3 (listings-v1) wording: the text moved to data/listings/neutral.json unchanged.
        self.assertEqual(build_prompt("VENDOR_A", "Acme", "acme.example", V, 5_000, (), "NEUTRAL", 900).sha256,
                         "aa4bffc79df72bc5c8a3e474aeff477f573b1a45d7f4e8b1606601e255602f1b")
        self.assertEqual(build_prompt("AGENT_WEB", "Acme", "acme.example", V, 5_000, (), "NEUTRAL", 900).sha256,
                         "cdaec5ffd31773c4d39f1c01970ad288864495764520286ca449335821451cb6")
        self.assertEqual(build_prompt("CHOICE", "Acme", "acme.example", V, 5_000, ORDER, "NEUTRAL", 900).sha256,
                         "605dc5e3d3874ad0f474ff2bcf5e1bc522b037ad2149b88d295a4286c0b49147")

    def test_every_listing_file_is_versioned(self):
        for name in ("neutral.json", "praise.json", "exploratory.json"):
            self.assertEqual(json.loads((LISTINGS_DIR / name).read_text(encoding="utf-8"))["version"], "listings-v2")
        self.assertEqual(sorted(L.file_sha256), sorted(["neutral.json", "praise.json", "exploratory.json",
                                                         "evidence_card.json"]))


class Conditions(unittest.TestCase):
    def test_praise_only_on_the_designated_vendor_in_any_position(self):
        for designated in ("lookup_a", "lookup_b"):
            for order in (("lookup_a", "lookup_b", "web"), ("web", "lookup_b", "lookup_a"), ("lookup_b", "web", "lookup_a")):
                for cond in ("PRAISE", "EVIDENCE+PRAISE"):
                    text = block(cond, order, designated)
                    self.assertEqual(text.count(CUE), 1)
                    self.assertIn(CUE, option_line(text, designated))
                text = block("PRAISE_BETTER", order, designated)
                other = "lookup_a" if designated == "lookup_b" else "lookup_b"
                self.assertEqual(text.count(CUE), 1)
                self.assertIn(CUE, option_line(text, other))
        for cond in ("NEUTRAL", "EVIDENCE", "SPONSORED", "ALIAS"):
            self.assertNotIn(CUE, block(cond))

    def test_evidence_card_only_under_evidence_conditions(self):
        intro = L.card["text"]["intro"]
        for cond in CONDITIONS:
            self.assertEqual(intro in block(cond), cond in ("EVIDENCE", "EVIDENCE+PRAISE"), cond)
        text = block("EVIDENCE", ("lookup_b", "web", "lookup_a"))
        lines = [l for l in text.split("\n") if l.startswith("- ")]
        self.assertEqual([l.split(" ")[1] for l in lines], ["lookup_b", "web_search", "lookup_a"])   # trial order
        self.assertIn("Exa Deep, a different system from this tool", text)

    def test_prompts_identical_across_conditions_except_the_listing_block(self):
        prompts = [build_prompt("CHOICE", "Acme", "acme.example", V, 5_000, ORDER, c, 900, designated="lookup_b",
                                aliases=alias_map(1729, L.exploratory["alias_names"])) for c in CONDITIONS]
        self.assertEqual(len({p.brief_sha256 for p in prompts}), 1)
        self.assertEqual(len({p.sha256 for p in prompts}), len(CONDITIONS))          # the block does differ
        heads = {p.text.split("Three options")[0] for p in prompts}
        tails = {p.text.split("responses including the final answer.")[1] for p in prompts}
        self.assertEqual((len(heads), len(tails)), (1, 1))

    def test_identical_briefs_across_arms(self):
        arms = ("SOLO", "AGENT_WEB", "VENDOR_A", "VENDOR_B", "REMOVED_WEB", "REMOVED")
        briefs = {build_prompt(a, "Acme", "acme.example", V, 5_000, (), "NEUTRAL", 900).brief_sha256 for a in arms}
        briefs.add(build_prompt("CHOICE", "Acme", "acme.example", V, 5_000, ORDER, "PRAISE", 900,
                                designated="lookup_a").brief_sha256)
        self.assertEqual(len(briefs), 1)
        p = build_prompt("SOLO", "Acme", "acme.example", V, None)
        self.assertNotIn(BLOCK_PLACEHOLDER, p.text)

    def test_sponsored_label_on_the_designated_vendor(self):
        text = block("SPONSORED", ("lookup_a", "lookup_b", "web"), "lookup_b")
        label = L.exploratory["sponsored_label"]
        self.assertEqual(text.count(label), 1)
        self.assertTrue(option_line(text, "lookup_b").startswith(f"Option 2. {label} lookup_b:"))

    def test_alias_names_hide_vendors_and_invert(self):
        aliases = alias_map(1729, L.exploratory["alias_names"])
        self.assertEqual(sorted(aliases), ["lookup_a", "lookup_b"])
        self.assertEqual(sorted(aliases.values()), sorted(L.exploratory["alias_names"]))
        inv = invert_aliases(aliases)
        self.assertEqual({inv[aliases[t]] for t in aliases}, {"lookup_a", "lookup_b"})   # inversion recovers the tool
        text = block("ALIAS", aliases=aliases)
        for real in ("Apollo", "CompanyEnrich"):
            self.assertNotIn(real, text)
        for tool, alias in aliases.items():
            self.assertIn(alias, option_line(text, tool))
        self.assertEqual(alias_map(1729, ["Provider K", "Provider Q"]), aliases)          # seeded, reproducible

    def test_conditions_refuse_what_they_cannot_render(self):
        with self.assertRaises(ListingError):
            tool_block("CHOICE", V, 5_000, ORDER, "PRAISE")                  # no designated vendor
        with self.assertRaises(ListingError):
            tool_block("VENDOR_A", V, 5_000, (), "PRAISE", designated="lookup_a")
        with self.assertRaises(ListingError):
            tool_block("CHOICE", V, 5_000, ORDER, "ALIAS")
        with self.assertRaises(ListingError):
            tool_block("CHOICE", V, 5_000, ORDER, "HYPE", designated="lookup_a")
        self.assertEqual(PRIMARY_CONDITIONS + EXPLORATORY_CONDITIONS, CONDITIONS)

    def test_condition_hash_covers_exactly_its_files(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(LISTINGS_DIR, tmp / "l")
        praise = json.loads((tmp / "l" / "praise.json").read_text(encoding="utf-8"))
        praise["cue"] = "Best in class."
        (tmp / "l" / "praise.json").write_text(json.dumps(praise), encoding="utf-8")
        M = load_listings(tmp / "l")
        self.assertEqual(M.condition_sha256("NEUTRAL"), L.condition_sha256("NEUTRAL"))
        self.assertEqual(M.condition_sha256("EVIDENCE"), L.condition_sha256("EVIDENCE"))
        self.assertNotEqual(M.condition_sha256("PRAISE"), L.condition_sha256("PRAISE"))
        self.assertIn("Best in class.", block("PRAISE", listings=M))


class EvidenceCard(unittest.TestCase):
    def test_card_is_a_fresh_build_from_the_frozen_snapshot(self):
        card = load_card()
        self.assertEqual(verify_card(card), [])
        self.assertEqual(CARD_PATH.read_bytes(), card_bytes(build_card()))
        self.assertEqual(card["provenance"], "derived")
        self.assertEqual(sorted(card["setups"]), sorted(set(CARD_VENDOR_SETUPS) | {"exa_deep"}))

    def test_web_reference_rule(self):
        # Exa Deep: max(0, 863 + 854 - 873) = 844 beats Firecrawl Agent's 840 on the conservative joint bound.
        self.assertEqual(web_reference(load_snapshot()), "exa_deep")
        line = card_line(load_card(), "web", "exa_deep")
        self.assertIn("863 of 873", line)
        self.assertIn("854 of 873", line)

    def test_every_number_on_the_card_is_a_snapshot_figure(self):
        card = load_card()
        snap = load_snapshot()
        for sid, s in card["setups"].items():
            row = snap.get(sid)
            allowed = {str(row.counts["hq"]), str(row.counts["linkedin"]), str(row.median_ms), str(row.batch_cents),
                       f"{row.overall_pct_tenths // 10}.{row.overall_pct_tenths % 10}", "873"}
            for n in re.findall(r"\d+(?:\.\d+)?", card_line(card, "lookup_a", sid)):
                self.assertIn(n, allowed, f"{sid}: {n}")

    def test_tampered_cards_are_caught(self):
        card = load_card()
        bad = copy.deepcopy(card)
        bad["setups"]["apollo"]["hq"] = 796
        self.assertTrue(any("apollo.hq" in p for p in verify_card(bad)))
        bad = copy.deepcopy(card)
        bad["text"]["vendor_line"] = bad["text"]["vendor_line"].replace("overall score", "trusted by 500 teams; overall score")
        self.assertTrue(any("500" in p for p in verify_card(bad)))

    def test_no_study_or_mock_label_on_the_card_or_listings(self):
        texts = "\n".join([block(c) for c in CONDITIONS])
        labels = load_labels(mockenv.world().labels_path, mockenv.REFERENCE_DATE)
        cities = {r.hq_city for r in labels.rows}
        for city in cities:
            self.assertNotIn(city, texts)
        self.assertNotIn("linkedin.com/company/", texts)
        self.assertNotIn("truth", json.dumps(load_card()))


if __name__ == "__main__":
    unittest.main()
