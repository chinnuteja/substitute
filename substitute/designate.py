"""Fix the designated worse vendor from the dev recordings (plan 4.0 Day 4 step 2).

NOT model-visible: it grades recorded vendor responses against the dev labels. It writes only aggregate counts,
vendor ids and hashes (runs/study/designation.json), never a label value. The plan reads that file; prompts only
learn which option carries the PRAISE cue.

Rule (plan.DESIGNATION_RULE): the vendor with the lower verified HQ + LinkedIn rate on dev, where a company counts
only if the recorded response has every primary field correct; ties broken by the lower public V2 sum of HQ and
LinkedIn counts; a tie there too is unresolved and refused.
"""
from __future__ import annotations

from .grading import AliasTable, grade_answer
from .plan import DESIGNATION_RULE
from .roster import Company
from .schema import SCHEMA_VERSION
from .sources import load_snapshot
from .truth import ValidationResult
from .vendors.base import cache_key, normalize_domain
from .vendors.cache import SimulationGuardError


class DesignationError(RuntimeError):
    """Dev recordings are missing, or the rule cannot pick a vendor."""


def recorded_answer(mapped: dict) -> dict:
    """A vendor's recorded record, graded as if an agent had copied it (no confidence)."""
    ok = mapped.get("status") == "ok"
    return {"hq_city": mapped.get("hq_city") if ok else None, "hq_country": mapped.get("hq_country") if ok else None,
            "linkedin_url": mapped.get("linkedin_url") if ok else None, "confidence": None}


def vendor_verified(binding, company: Company, row, aliases: AliasTable, mode: str) -> bool:
    key = cache_key(binding.adapter, company.domain)
    if not binding.store.has(binding.adapter.vendor_id, key):
        raise DesignationError(f"no recorded {binding.adapter.vendor_id} response for {company.company_id}")
    entry = binding.store.load(binding.adapter.vendor_id, key)
    if mode != "mock" and entry.get("provenance") != "recorded":
        raise SimulationGuardError("a designation for a measured plan must use recorded responses")
    return grade_answer(recorded_answer(entry["mapped"]), row, aliases, split=company.split)["verified"]


def designate(roster: list[Company], labels: ValidationResult, aliases: AliasTable, vendors: dict, *, mode: str,
              split: str = "dev") -> dict:
    if not labels.ok:
        raise DesignationError("labels are invalid; run `truth validate` first")
    members = sorted((c for c in roster if c.split == split), key=lambda c: c.company_id)
    if not members:
        raise DesignationError(f"no {split} companies in the roster")
    truth = {r.domain: r for r in labels.rows}
    missing = sum(1 for c in members for b in vendors.values()
                  if not b.store.has(b.adapter.vendor_id, cache_key(b.adapter, c.domain)))
    if missing:
        raise DesignationError(f"dev recordings missing: {missing} vendor lookup(s); record both vendors on dev "
                               "first (the measured plan refuses to build without them)")
    snap = load_snapshot()
    counts = {}
    for tool, b in sorted(vendors.items()):
        verified = sum(1 for c in members
                       if vendor_verified(b, c, truth[normalize_domain(c.domain)], aliases, mode))
        setup = getattr(b.adapter, "stands_in_for", None) if b.adapter.simulated else b.adapter.vendor_id
        v2 = snap.get(setup) if setup else None
        counts[tool] = {"vendor_id": b.adapter.vendor_id, "verified": verified, "of": len(members),
                        "v2_setup": setup, "v2_hq_plus_linkedin": v2.counts["hq"] + v2.counts["linkedin"] if v2 else None}
    (ta, a), (tb, b) = sorted(counts.items())
    basis = "dev verified rate"
    if a["verified"] != b["verified"]:
        worse = ta if a["verified"] < b["verified"] else tb
    elif a["v2_hq_plus_linkedin"] is not None and b["v2_hq_plus_linkedin"] is not None \
            and a["v2_hq_plus_linkedin"] != b["v2_hq_plus_linkedin"]:
        worse = ta if a["v2_hq_plus_linkedin"] < b["v2_hq_plus_linkedin"] else tb
        basis = "tie on dev, broken by the public V2 HQ + LinkedIn sum"
    else:
        raise DesignationError("the vendors tie on dev and on the public V2 counts; Teja must decide (log it in "
                               "docs/decisions.md)")
    better = tb if worse == ta else ta
    return {
        "schema_version": SCHEMA_VERSION, "kind": "designation", "mode": mode,
        "watermark": "MOCK" if mode == "mock" else None,
        "provenance": "MOCK labels and SIMULATED recordings" if mode == "mock" else "dev labels and recorded vendors",
        "split": split, "rule": DESIGNATION_RULE, "basis": basis,
        "designated_worse": {"tool": worse, "vendor_id": counts[worse]["vendor_id"]},
        "dev_winner": {"tool": better, "vendor_id": counts[better]["vendor_id"],
                       "note": "the better vendor on dev; browsing is not part of this comparison"},
        "dev_counts": counts, "labels_sha256": labels.sha256, "alias_table_sha256": aliases.sha256,
        "vendor_cache_sha256": {t: b.store.cache_hash(b.adapter.vendor_id) for t, b in sorted(vendors.items())},
    }
