"""A MOCK world for exercising the runner without labels or recordings (plan 4.0, Day 3 step 2).

Everything here is synthetic and watermarked MOCK: 60 fictional companies on the reserved .example TLD, MOCK
labels, two SIMULATED vendors (sim_a right about four times in five, sim_b about three in five) and a SIMULATED
web snapshot per company. It lives under runs/mock_world/, never under truth/. This module writes labels, so it
is NOT model-visible; the runner only ever receives the roster and the stores it builds.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .fsutil import write_atomic
from .schema import SCHEMA_VERSION, canonical_json
from .sources import runs_root
from .truth import COLUMNS, make_split_manifest, validate_labels
from .vendors.base import mapped
from .vendors.cache import VendorStore
from .vendors.simulated import SIM_RECORDED_AT, SimulatedVendor, simulated_entry
from .websnap import SnapshotStore, load_query_set, url_key

MOCK_REFERENCE_DATE = date(2026, 11, 17)
MOCK_SEED = 1729
WATERMARK = "MOCK"
SIM_WEB_PROVIDER = "sim_web"
SIM_SEARCH_PRICE = 5_000          # SIMULATED $0.005 per search
SIM_SEARCH_LATENCY = 900
# (vendor id, display name, SIMULATED price per call in micro-USD, latency ms, one-in-N wrong)
SIM_VENDORS = (("sim_a", "MOCK Vendor A", 10_000, 450, 5), ("sim_b", "MOCK Vendor B", 3_000, 300, 5))
# Whose public V2 figures the EVIDENCE card shows for each SIMULATED vendor (ILLUSTRATIVE, labeled in the card).
SIM_STANDS_IN_FOR = {"sim_a": "apollo", "sim_b": "companyenrich"}
_CITIES = (("Austin", "US"), ("London", "GB"), ("Berlin", "DE"), ("Sao Paulo", "BR"), ("Toronto", "CA"),
           ("Lyon", "FR"), ("Osaka", "JP"), ("Pune", "IN"))


@dataclass(frozen=True)
class MockWorld:
    root: Path
    labels_path: Path
    split_path: Path
    aliases_path: Path
    vendor_store: VendorStore
    snapshot_store: SnapshotStore
    vendors: dict                     # tool -> SimulatedVendor
    search_price_micro_usd: int
    search_latency_ms: int


def _h(*parts: str) -> int:
    return int(hashlib.sha256("|".join(("mock-v1",) + parts).encode("utf-8")).hexdigest(), 16)


def mock_rows() -> list[dict]:
    rows = []
    for stratum, tag in (("KNOWN", "known"), ("LONG_TAIL", "tail"), ("CHANGED", "changed")):
        for i in range(1, 21):
            slug = f"mock-{tag}-{i:02d}"
            city, country = _CITIES[_h("city", slug) % len(_CITIES)]
            rows.append({
                "domain": f"{slug}.example", "name": f"MOCK {tag.title()} Company {i:02d}", "stratum": stratum,
                "stratum_rule_note": "MOCK fixture", "hq_city": city, "hq_country": country,
                "hq_source_1": f"https://{slug}.example/about", "hq_source_2": f"https://registry.example/{slug}",
                "linkedin_url": f"https://www.linkedin.com/company/{slug}/", "linkedin_url_alternates": "",
                "linkedin_source_1": f"https://www.linkedin.com/company/{slug}/about/",
                "linkedin_source_2": f"https://{slug}.example/",
                "changed_on": "2026-12-01" if stratum == "CHANGED" else "",
                "change_source_url": f"https://news.example/{slug}" if stratum == "CHANGED" else "",
                "labeled_by": "MOCK Fixture", "labeled_on": "2026-12-18", "notes": "MOCK: not a real company",
            })
    return rows


def _csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(COLUMNS), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue().encode("utf-8")


def _other_city(city: str, salt: str) -> tuple[str, str]:
    choices = [c for c in _CITIES if c[0] != city]
    return choices[_h("wrong", salt) % len(choices)]


def _vendor_answer(vendor_id: str, one_in: int, row: dict) -> dict:
    """SIMULATED vendor behaviour: mostly right, sometimes a wrong city, sometimes not_found. Stale for
    CHANGED companies more often (it reports the pre-move city), which is what makes vendors differ."""
    roll = _h(vendor_id, row["domain"]) % 100
    slug = row["domain"].split(".")[0]
    wrong_share = 100 // one_in + (25 if row["stratum"] == "CHANGED" and vendor_id == "sim_b" else 0)
    if row["stratum"] == "LONG_TAIL" and vendor_id == "sim_b" and roll < 15:
        return mapped("not_found")
    if roll >= 100 - wrong_share:
        city, country = _other_city(row["hq_city"], vendor_id + row["domain"])
        return mapped("ok", city, country, row["linkedin_url"])
    return mapped("ok", row["hq_city"], row["hq_country"], f"https://www.linkedin.com/company/{slug}")


def _snapshot(row: dict, qs: dict) -> dict:
    d, name, slug = row["domain"], row["name"], row["domain"].split(".")[0]
    home, about = f"https://{d}/", f"https://{d}/about"
    tail = row["stratum"] == "LONG_TAIL"
    about_text = (f"MOCK page. {name} is headquartered in {row['hq_city']}, {row['hq_country']}. "
                  f"Follow us: https://www.linkedin.com/company/{slug}/")
    if row["stratum"] == "CHANGED":
        old_city, old_cc = _other_city(row["hq_city"], "old" + d)
        about_text += f" We moved here in December 2026 from {old_city}, {old_cc}."
    results = [{"title": f"{name} - About", "url": about, "snippet": f"MOCK. About {name}."},
               {"title": f"{name} | LinkedIn", "url": f"https://www.linkedin.com/company/{slug}/",
                "snippet": f"MOCK. {name} company page."}]
    if row["stratum"] == "CHANGED":
        old_city, old_cc = _other_city(row["hq_city"], "old" + d)
        results.append({"title": f"{name} opens office", "url": f"https://news.example/{slug}-2024",
                        "snippet": f"MOCK. {name}, based in {old_city}, announced..."})
    pages = [{"url": home, "url_key": url_key(home), "reason": "homepage", "http_status": 200, "latency_ms": 300,
              "error": None, "text": f"MOCK page. Welcome to {name}.", "truncated": False}]
    if not tail or _h("about", d) % 2 == 0:
        pages.append({"url": about, "url_key": url_key(about), "reason": "about", "http_status": 200,
                      "latency_ms": 350, "error": None, "text": about_text, "truncated": False})
    for p in pages:
        p["text_sha256"] = hashlib.sha256(p["text"].encode("utf-8")).hexdigest()
    return {"schema_version": SCHEMA_VERSION, "kind": "web_snapshot", "provenance": "simulated",
            "provider_id": SIM_WEB_PROVIDER, "query_set_version": qs["version"], "query_set_sha256": qs["sha256"],
            "company": {"domain": d, "name": name}, "recorded_at": SIM_RECORDED_AT,
            "searches": [{"template_index": 0, "query": f"{name} headquarters", "http_status": 200,
                          "latency_ms": SIM_SEARCH_LATENCY, "price_micro_usd": SIM_SEARCH_PRICE,
                          "price_basis": "SIMULATED", "error": None, "results": results}],
            "pages": pages, "price_source": "SIMULATED"}


def open_mock_world(root: Path | None = None) -> MockWorld:
    root = Path(root or runs_root() / "mock_world")
    vendors = {}
    for tool, (vid, display, price, latency, _) in zip(("lookup_a", "lookup_b"), SIM_VENDORS):
        v = SimulatedVendor(vid, display, price, latency, stands_in_for=SIM_STANDS_IN_FOR[vid])
        vendors[tool] = v
    return MockWorld(root=root, labels_path=root / "labels.csv", split_path=root / "split.json",
                     aliases_path=root / "hq_aliases.json",
                     vendor_store=VendorStore(root / "vendor_cache", root / "vendor_raw"),
                     snapshot_store=SnapshotStore(root / "websnap", root / "web_raw"), vendors=vendors,
                     search_price_micro_usd=SIM_SEARCH_PRICE, search_latency_ms=SIM_SEARCH_LATENCY)


def build_mock_world(root: Path | None = None) -> MockWorld:
    """Create the MOCK world if absent. Deterministic; an existing complete world is left untouched."""
    world = open_mock_world(root)
    if not world.aliases_path.exists():
        write_atomic(world.aliases_path, MOCK_ALIASES)
    if world.split_path.exists():
        return world
    rows = mock_rows()
    data = _csv(rows)
    result = validate_labels(data, MOCK_REFERENCE_DATE)
    if not result.ok:
        raise RuntimeError(f"MOCK labels failed validation: {result.errors[:3]}")
    manifest = make_split_manifest(result, MOCK_SEED, MOCK_REFERENCE_DATE)
    manifest["note"] = "MOCK roster of fictional companies. " + manifest["note"]
    write_atomic(world.labels_path, data)
    qs = load_query_set()
    by_tool = {tool: spec for tool, spec in zip(("lookup_a", "lookup_b"), SIM_VENDORS)}
    for row in rows:
        for tool, adapter in world.vendors.items():
            entry, raw = simulated_entry(adapter, row["domain"], _vendor_answer(adapter.vendor_id,
                                                                                by_tool[tool][4], row))
            if not world.vendor_store.has(adapter.vendor_id, entry["key"]):
                world.vendor_store.put(entry, raw)
        if not world.snapshot_store.has(row["domain"], SIM_WEB_PROVIDER):
            world.snapshot_store.finalize(_snapshot(row, qs))
    write_atomic(world.root / "README.txt", (
        "MOCK WORLD. Fictional companies, MOCK labels and SIMULATED vendor and web recordings for exercising the\n"
        "runner. Nothing here is measured data. Regenerate by deleting this folder.\n").encode("ascii"))
    write_atomic(world.split_path, canonical_json(manifest).encode("ascii"))     # written last: marks complete
    return world


# MOCK companies use canonical city names, so the MOCK alias table is empty, and frozen so pilot grading runs.
# The study's own table (data/hq_aliases.json) stays unfrozen until it is built on the real dev labels.
MOCK_ALIASES = (json.dumps({"schema_version": 1, "frozen": True, "built_from": "MOCK dev",
                            "note": "MOCK alias table for the MOCK world only. Never used for study grading.",
                            "cities": {}, "countries": {}}, indent=2) + "\n").encode("ascii")


def watermark(obj: dict) -> dict:
    return {"watermark": WATERMARK, **obj}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
