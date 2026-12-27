"""Snapshot integrity and strict parsing of the frozen aggregates."""
import hashlib
import unittest

from substitute.schema import COHORT_N, HEADER, SnapshotError, parse_snapshot
from substitute.sources import EXPECTED_SHA256, SNAPSHOT_PATH, load_snapshot

GOOD = SNAPSHOT_PATH.read_bytes()


def mutate(old: bytes, new: bytes) -> bytes:
    assert GOOD.count(old) == 1, old
    return GOOD.replace(old, new)


class FrozenBytes(unittest.TestCase):
    def test_sha256_matches_plan(self):
        self.assertEqual(hashlib.sha256(GOOD).hexdigest(), EXPECTED_SHA256)
        self.assertEqual(EXPECTED_SHA256,
                         "14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f")

    def test_lf_no_bom_one_trailing_newline(self):
        self.assertFalse(GOOD.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", GOOD)
        self.assertTrue(GOOD.endswith(b"\n") and not GOOD.endswith(b"\n\n"))

    def test_hash_mismatch_is_refused(self):
        import tempfile, pathlib, os
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "ob.csv"
            p.write_bytes(mutate(b"apollo,100,1699", b"apollo,100,1698"))
            with self.assertRaises(SnapshotError) as ctx:
                load_snapshot(p)
            self.assertIn("SHA-256", str(ctx.exception))


class Records(unittest.TestCase):
    def test_thirteen_unique_typed_setups(self):
        snap = load_snapshot()
        self.assertEqual(snap.n, COHORT_N)
        ids = [s.id for s in snap.setups]
        self.assertEqual(len(ids), 13)
        self.assertEqual(len(set(ids)), 13)
        apollo = snap.get("apollo")
        self.assertEqual((apollo.median_ms, apollo.batch_cents, apollo.partial_price), (100, 1699, False))
        self.assertEqual(apollo.overall_pct_tenths, 885)
        self.assertEqual(dict(apollo.counts),
                         {"hq": 795, "industry": 830, "employees": 723, "founded": 722, "linkedin": 790})
        for s in snap.setups:
            self.assertIsInstance(s.median_ms, int)
            self.assertIsInstance(s.batch_cents, int)
            self.assertLessEqual(s.counts["founded"], 871)
        self.assertEqual(sum(s.partial_price for s in snap.setups), 3)


class Rejections(unittest.TestCase):
    def assertBad(self, data: bytes, fragment: str = ""):
        with self.assertRaises(SnapshotError) as ctx:
            parse_snapshot(data)
        self.assertIn(fragment, str(ctx.exception))

    def test_duplicate_setup_id(self):
        self.assertBad(mutate(b"companyenrich,183", b"apollo,183"), "duplicate")

    def test_negative_cost(self):
        self.assertBad(mutate(b"apollo,100,1699", b"apollo,100,-1699"), "batch_cents")

    def test_malformed_numbers(self):
        for bad in (b"1699.0", b"1e3", b"nan", b"inf", b"", b" 1699", b"+1699", b"01699"):
            self.assertBad(mutate(b"apollo,100,1699", b"apollo,100," + bad), "batch_cents")
        self.assertBad(mutate(b"88.5", b"88.55"), "overall_pct")
        self.assertBad(mutate(b"88.5", b"100.1"), "overall_pct")
        self.assertBad(mutate(b"88.5", b"NaN"), "overall_pct")

    def test_partial_price_flag(self):
        self.assertBad(mutate(b"apollo,100,1699,0", b"apollo,100,1699,2"), "partial_price")

    def test_counts_cannot_exceed_denominators(self):
        self.assertBad(mutate(b",795,830,", b",874,830,"), "873")
        self.assertBad(mutate(b"723,722,790", b"723,872,790"), "871")

    def test_shape_errors(self):
        self.assertBad(b"", "empty")
        self.assertBad(b"\xef\xbb\xbf" + GOOD, "BOM")
        self.assertBad(GOOD.replace(b"\n", b"\r\n"), "LF")
        self.assertBad(GOOD + b"\n", "trailing newline")
        self.assertBad(GOOD.rstrip(b"\n"), "trailing newline")
        self.assertBad(mutate(b"median_ms", b"p50_ms"), "header")
        self.assertBad(mutate(b"apollo,100,1699,0,88.5,795,830,723,722,790",
                              b"apollo,100,1699,0,88.5,795,830,723,722"), "columns")
        self.assertBad((",".join(HEADER) + "\n").encode(), "no setups")
        self.assertBad(mutate(b"\ncompanyenrich", b"\n\ncompanyenrich"), "columns")
        self.assertBad(mutate(b"apollo,", b"Apollo Inc,"), "id")


if __name__ == "__main__":
    unittest.main()
