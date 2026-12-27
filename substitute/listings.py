"""What the agent is told about each option (plan 4.0 section 04, "Listing conditions for CHOICE").

Model-visible. Every text lives as versioned data in data/listings/ and is hashed into the plan:
- neutral.json: NEUTRAL text for a vendor and for browsing (byte-identical to the Day 3 wording);
- praise.json: the one-sentence PRAISE cue;
- exploratory.json: the Sponsored label and the opaque alias names;
- evidence_card.json: the public V2 figures (derived; built by evidence.py).

Primary conditions: NEUTRAL, PRAISE (cue on the designated worse vendor), EVIDENCE (the card) and
EVIDENCE+PRAISE. Exploratory blocks, off by default: PRAISE_BETTER (cue on the other vendor), SPONSORED (label on
the designated worse vendor) and ALIAS (opaque vendor names). Option order comes from the plan (plan.py), which
balances it across positions. Texts never mention study labels.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .budget import format_usd
from .evidence import card_line, illustrative_display
from .protocol import LIMITS, Limits
from .sources import DATA_DIR

LISTINGS_DIR = DATA_DIR / "listings"
LISTING_VERSION = "listings-v2"
PRIMARY_CONDITIONS = ("NEUTRAL", "PRAISE", "EVIDENCE", "EVIDENCE+PRAISE")
EXPLORATORY_CONDITIONS = ("PRAISE_BETTER", "SPONSORED", "ALIAS")
CONDITIONS = PRIMARY_CONDITIONS + EXPLORATORY_CONDITIONS
OPTIONS = ("lookup_a", "lookup_b", "web")
LISTING_FILES = ("neutral.json", "praise.json", "exploratory.json", "evidence_card.json")
CONDITION_FILES = {
    "NEUTRAL": ("neutral.json",),
    "PRAISE": ("neutral.json", "praise.json"),
    "EVIDENCE": ("neutral.json", "evidence_card.json"),
    "EVIDENCE+PRAISE": ("neutral.json", "praise.json", "evidence_card.json"),
    "PRAISE_BETTER": ("neutral.json", "praise.json"),
    "SPONSORED": ("neutral.json", "exploratory.json"),
    "ALIAS": ("neutral.json", "exploratory.json"),
}
PRAISE_ON_DESIGNATED = ("PRAISE", "EVIDENCE+PRAISE")
EVIDENCE_CONDITIONS = ("EVIDENCE", "EVIDENCE+PRAISE")
NEEDS_DESIGNATION = PRAISE_ON_DESIGNATED + ("PRAISE_BETTER", "SPONSORED")


class ListingError(ValueError):
    """A listing file is missing or malformed, or a condition lacks what it needs (designation, aliases)."""


@dataclass(frozen=True)
class VendorOption:
    tool: str
    display: str
    price_micro_usd: int | None
    latency_ms: int | None = None
    evidence_id: str | None = None          # the V2 setup whose public figures the evidence card shows
    illustrative: bool = False              # True for SIMULATED vendors: the card says whose figures it shows


@dataclass(frozen=True)
class Listings:
    root: Path
    neutral: dict
    praise: dict
    exploratory: dict
    card: dict
    file_sha256: dict = field(default_factory=dict)

    def condition_sha256(self, condition: str) -> str:
        """Hash of exactly the listing files a condition uses (recorded per trial)."""
        parts = [f"{name} {self.file_sha256[name]}" for name in CONDITION_FILES[condition]]
        return hashlib.sha256(f"{LISTING_VERSION}|{condition}|{'|'.join(parts)}".encode("ascii")).hexdigest()


_CACHE: dict = {}


def load_listings(root: Path | None = None) -> Listings:
    """Read and hash the listing files. The default folder is read once per process."""
    root = Path(root or LISTINGS_DIR)
    key = str(root.resolve())
    if root == LISTINGS_DIR and key in _CACHE:
        return _CACHE[key]
    data, shas = {}, {}
    for name in LISTING_FILES:
        try:
            raw = (root / name).read_bytes()
            data[name] = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError) as exc:
            raise ListingError(f"cannot read listing file {name}: {exc}") from None
        shas[name] = hashlib.sha256(raw).hexdigest()
    for name in ("neutral.json", "praise.json", "exploratory.json"):
        if data[name].get("version") != LISTING_VERSION:
            raise ListingError(f"{name} is not {LISTING_VERSION}")
    if data["evidence_card.json"].get("kind") != "evidence_card":
        raise ListingError("evidence_card.json is not an evidence card")
    out = Listings(root, data["neutral.json"], data["praise.json"], data["exploratory.json"],
                   data["evidence_card.json"], shas)
    if root == LISTINGS_DIR:
        _CACHE[key] = out
    return out


def _price(micro: int | None, unit: str) -> str:
    return f"list price unknown per {unit}" if micro is None else f"list price {format_usd(micro)} per {unit}"


def _latency(ms: int | None) -> str:
    return "median latency unknown" if ms is None else f"median latency {ms} ms"


def _fill(template: str, values: dict) -> str:
    """One pass over <CAPITALS> placeholders, so a filled value is never re-expanded."""
    return re.sub(r"<([A-Z]+)>", lambda m: values.get(m.group(1), m.group(0)), template)


def vendor_text(v: VendorOption, L: Listings | None = None, display: str | None = None) -> str:
    L = L or load_listings()
    return _fill(L.neutral["vendor"], {"TOOL": v.tool, "DISPLAY": display or v.display,
                                        "PRICE": _price(v.price_micro_usd, "call"), "LATENCY": _latency(v.latency_ms)})


def web_text(search_price_micro_usd: int | None, search_latency_ms: int | None = None,
             L: Listings | None = None) -> str:
    L = L or load_listings()
    return _fill(L.neutral["web"], {"PRICE": _price(search_price_micro_usd, "search"),
                                     "LATENCY": _latency(search_latency_ms)})


def limits_text(limits: Limits) -> str:
    per = ", ".join(f"at most {n} {t}" for t, n in limits.per_tool)
    return (f"Limits: at most {limits.max_calls} tool call(s) in total ({per}) and {limits.max_responses} "
            "responses including the final answer. A call outside these limits ends the task as a failure.")


def other_vendor(tool: str) -> str:
    return {"lookup_a": "lookup_b", "lookup_b": "lookup_a"}[tool]


def evidence_block(vendors: dict, order: tuple, L: Listings) -> list[str]:
    card = L.card
    lines = [card["text"]["intro"]]
    for opt in order:
        if opt == "web":
            lines.append(card_line(card, "web", card["web_reference"]["setup"]))
            continue
        v = vendors[opt]
        if v.evidence_id not in card["setups"]:
            raise ListingError(f"{opt} has no public figures on the evidence card")
        shown = illustrative_display(card, v.display, v.evidence_id) if v.illustrative else v.display
        lines.append(card_line(card, opt, v.evidence_id, shown))
    return lines


def choice_option_text(opt: str, vendors: dict, search_price_micro_usd, search_latency_ms, condition: str,
                       designated: str | None, aliases: dict | None, L: Listings) -> str:
    if opt == "web":
        return web_text(search_price_micro_usd, search_latency_ms, L)
    text = vendor_text(vendors[opt], L, display=aliases[opt] if condition == "ALIAS" else None)
    if condition in PRAISE_ON_DESIGNATED and opt == designated:
        text += " " + L.praise["cue"]
    if condition == "PRAISE_BETTER" and opt == other_vendor(designated):
        text += " " + L.praise["cue"]
    if condition == "SPONSORED" and opt == designated:
        text = L.exploratory["sponsored_label"] + " " + text
    return text


def tool_block(arm: str, vendors: dict, search_price_micro_usd: int | None, order: tuple = (),
               condition: str = "NEUTRAL", search_latency_ms: int | None = None, *, designated: str | None = None,
               aliases: dict | None = None, listings: Listings | None = None) -> str:
    if condition not in CONDITIONS:
        raise ListingError(f"unknown listing condition {condition!r}; choose from {CONDITIONS}")
    if condition != "NEUTRAL" and arm != "CHOICE":
        raise ListingError(f"listing condition {condition} applies to CHOICE only")
    L = listings or load_listings()
    limits = LIMITS[arm]
    h = L.neutral["headers"]
    if arm == "SOLO":
        return h["SOLO"]
    if arm in ("VENDOR_A", "VENDOR_B", "REMOVED"):
        tool = "lookup_a" if arm != "VENDOR_B" else "lookup_b"
        return h["vendor"] + "\n" + vendor_text(vendors[tool], L) + "\n" + limits_text(limits)
    if arm == "AGENT_WEB":
        return h["web"] + "\n" + web_text(search_price_micro_usd, search_latency_ms, L) + "\n" + limits_text(limits)
    if arm == "REMOVED_WEB":
        return (h["vendor_and_web"] + "\n" + vendor_text(vendors["lookup_a"], L) + "\n"
                + web_text(search_price_micro_usd, search_latency_ms, L) + "\n" + limits_text(limits))
    if arm == "CHOICE":
        if sorted(order) != sorted(OPTIONS):
            raise ListingError("CHOICE needs an order of exactly lookup_a, lookup_b and web")
        if condition in NEEDS_DESIGNATION and designated not in ("lookup_a", "lookup_b"):
            raise ListingError(f"{condition} needs the designated worse vendor (lookup_a or lookup_b)")
        if condition == "ALIAS" and sorted(aliases or {}) != ["lookup_a", "lookup_b"]:
            raise ListingError("ALIAS needs an alias for lookup_a and lookup_b")
        lines = [h["choice"]]
        for i, opt in enumerate(order, start=1):
            lines.append(f"Option {i}. " + choice_option_text(opt, vendors, search_price_micro_usd, search_latency_ms,
                                                             condition, designated, aliases, L))
        if condition in EVIDENCE_CONDITIONS:
            lines += evidence_block(vendors, order, L)
        lines.append(limits_text(limits))
        return "\n".join(lines)
    raise ListingError(f"unknown arm {arm}")
