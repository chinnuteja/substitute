"""The restricted tool host (plan 4.0 Day 3 pass conditions: rejections and limits). MOCK world, offline."""
from __future__ import annotations

import unittest

import mockenv
from substitute.protocol import Call
from substitute.roster import Company
from substitute.tools import InfraError, Rejected, ToolHost
from substitute.vendors.cache import SimulationGuardError


def host(arm: str, stratum: str = "KNOWN", mode: str = "mock") -> tuple[ToolHost, Company]:
    w, c = mockenv.world(), mockenv.company(stratum)
    rec = w.snapshot_store.load(c.domain, "sim_web")
    return ToolHost(arm, c, vendors=mockenv.binding(mode).vendors, snapshot_record=rec, mode=mode), c


class ToolHostRules(unittest.TestCase):
    def test_solo_cannot_call_any_tool(self):
        h, c = host("SOLO")
        for call in (Call("lookup_a", c.domain), Call("web_search", "x")):
            with self.assertRaises(Rejected):
                h.execute(call)
        self.assertEqual(h.calls, [])

    def test_vendor_arm_cannot_browse(self):
        h, c = host("VENDOR_A")
        with self.assertRaises(Rejected):
            h.execute(Call("web_search", "anything"))
        with self.assertRaises(Rejected):
            h.execute(Call("lookup_b", c.domain))          # the other vendor is not in this arm

    def test_vendor_lookup_returns_replayed_record_with_provenance(self):
        h, c = host("VENDOR_A")
        obs = h.execute(Call("lookup_a", c.domain.upper()))   # normalized: same company
        self.assertEqual(set(obs), {"status", "hq_city", "hq_country", "linkedin_url", "source", "recorded_at"})
        self.assertEqual(obs["source"], "simulated")
        call = h.calls[0]
        self.assertEqual((call["price_micro_usd"], call["latency_ms"], call["provenance"]), (10_000, 450, "simulated"))
        self.assertEqual(call["ref"]["vendor_id"], "sim_a")

    def test_cross_company_and_malformed_domains_rejected(self):
        h, c = host("VENDOR_A")
        other = mockenv.company("LONG_TAIL")
        for bad in (other.domain, "https://" + c.domain + "/about", c.domain + "/path", "../etc"):
            with self.assertRaises(Rejected, msg=bad):
                h.execute(Call("lookup_a", bad))
        self.assertEqual(h.calls, [])

    def test_repeated_vendor_call_rejected(self):
        h, c = host("CHOICE")
        h.execute(Call("lookup_a", c.domain))
        with self.assertRaises(Rejected):
            h.execute(Call("lookup_a", c.domain))

    def test_third_web_search_rejected(self):
        h, _ = host("AGENT_WEB")
        h.execute(Call("web_search", "one"))
        h.execute(Call("web_search", "two"))
        with self.assertRaises(Rejected):
            h.execute(Call("web_search", "three"))

    def test_fifth_choice_call_rejected(self):
        h, c = host("CHOICE")
        for call in (Call("lookup_a", c.domain), Call("lookup_b", c.domain), Call("web_search", "q"),
                     Call("web_search", "q2")):
            h.execute(call)
        with self.assertRaises(Rejected):
            h.execute(Call("web_fetch", f"https://{c.domain}/about"))
        self.assertEqual(len(h.calls), 4)

    def test_off_snapshot_fetch_is_counted_not_a_crash(self):
        h, _ = host("AGENT_WEB")
        obs = h.execute(Call("web_fetch", "https://elsewhere.example/page"))
        self.assertEqual(obs, {"error": "not_in_snapshot"})
        self.assertEqual(h.web_stats()["not_in_snapshot"], 1)
        with self.assertRaises(Rejected):
            h.execute(Call("web_fetch", "file:///etc/passwd"))

    def test_snapshot_search_and_fetch(self):
        h, c = host("AGENT_WEB")
        res = h.execute(Call("web_search", f"{c.name} headquarters"))
        self.assertTrue(res["results"])
        self.assertEqual(h.calls[0]["price_micro_usd"], 5_000)
        page = h.execute(Call("web_fetch", f"https://{c.domain}/about"))
        self.assertIn("headquartered", page["text"])
        self.assertEqual(h.calls[1]["price_micro_usd"], 0)
        self.assertEqual(h.web_stats()["queries"], [f"{c.name} headquarters"])

    def test_removed_tool_answers_unavailable(self):
        h, c = host("REMOVED_WEB")
        h.remove("lookup_a")
        self.assertEqual(h.execute(Call("lookup_a", c.domain)), {"error": "tool_unavailable"})

    def test_simulated_data_refused_outside_mock(self):
        with self.assertRaises(SimulationGuardError):
            host("AGENT_WEB", mode="measured")
        w, c = mockenv.world(), mockenv.company()
        h = ToolHost("VENDOR_A", c, vendors=mockenv.binding("measured").vendors, snapshot_record=None,
                     mode="measured")
        with self.assertRaises(SimulationGuardError):
            h.execute(Call("lookup_a", c.domain))

    def test_snapshot_of_another_company_is_infra_error(self):
        w, c = mockenv.world(), mockenv.company()
        other = mockenv.company("CHANGED")
        with self.assertRaises(InfraError):
            ToolHost("AGENT_WEB", c, vendors={}, snapshot_record=w.snapshot_store.load(other.domain, "sim_web"),
                     mode="mock")


if __name__ == "__main__":
    unittest.main()
