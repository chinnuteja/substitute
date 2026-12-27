"""Deterministic prompt builder (plan section 04, "Common prompt template"). Model-visible; never sees labels.

Only the tool block and the action formats differ between arms, and between CHOICE listing conditions only the
listing block differs. Each prompt records `brief_sha256`, the hash of the text with the tool block replaced by a
placeholder, so the audit can prove that. No worked examples with real answers.

REMOVED_WEB and REMOVED run as one conversation over several companies (a session). The first message is the
session line plus the common template for company 1; each later company arrives as a short message.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .listings import LISTING_VERSION, tool_block
from .protocol import LIMITS, action_schema

PROMPT_VERSION = "prompt-v1"
TEMPLATE = """You are enriching one company record for a buyer. Return the company's
headquarters city, headquarters country (ISO code) and LinkedIn company page.
A record is useful only if every field is correct. A wrong field is worse than
an empty one, so leave a field null if you are not confident.
Company: {name}. Domain: {domain}.
{tool_block}
Final answer format: {{"action":"answer","hq_city":"<city or null>","hq_country":"<ISO 3166-1 alpha-2 code or null>","linkedin_url":"<company page URL or null>","confidence":"high|medium|low"}}
Return one action conforming to the formats above. No additional text."""
BLOCK_PLACEHOLDER = "<TOOL_BLOCK>"

SESSION_VERSION = "session-v1"
SESSION_INTRO = ("This session covers {n} companies, one at a time. Each company has its own tool limits and its own "
                 "final answer.\n")
SESSION_NEXT = ("Next company ({position} of {n}). Company: {name}. Domain: {domain}.\n"
                "The same tools, limits and answer format apply to this company.\n"
                "Return one action conforming to the formats above. No additional text.")

TOOL_RESULT_PREFIX = "Tool result: "


@dataclass(frozen=True)
class Prompt:
    text: str
    schema: dict
    template_sha256: str
    sha256: str
    listing_version: str
    brief_sha256: str = ""
    block_sha256: str = ""


def _safe(s: object) -> str:
    """Dataset strings are untrusted: keep them on one line and bounded."""
    return " ".join(str(s).split())[:200]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def template_sha256() -> str:
    return _sha(TEMPLATE)


def session_template_sha256() -> str:
    return _sha(f"{SESSION_VERSION}|{SESSION_INTRO}|{SESSION_NEXT}")


def build_prompt(arm: str, name: str, domain: str, vendors: dict, search_price_micro_usd: int | None,
                 order: tuple = (), condition: str = "NEUTRAL", search_latency_ms: int | None = None, *,
                 designated: str | None = None, aliases: dict | None = None, listings=None) -> Prompt:
    block = tool_block(arm, vendors, search_price_micro_usd, order, condition, search_latency_ms,
                       designated=designated, aliases=aliases, listings=listings)
    text = TEMPLATE.format(name=_safe(name), domain=_safe(domain), tool_block=block)
    brief = TEMPLATE.format(name=_safe(name), domain=_safe(domain), tool_block=BLOCK_PLACEHOLDER)
    return Prompt(text=text, schema=action_schema(LIMITS[arm].tools), template_sha256=template_sha256(),
                  sha256=_sha(text), listing_version=LISTING_VERSION, brief_sha256=_sha(brief),
                  block_sha256=_sha(block))


def build_session_first(arm: str, n: int, name: str, domain: str, vendors: dict, search_price_micro_usd: int | None,
                        search_latency_ms: int | None = None) -> Prompt:
    p = build_prompt(arm, name, domain, vendors, search_price_micro_usd, (), "NEUTRAL", search_latency_ms)
    text = SESSION_INTRO.format(n=n) + p.text
    return Prompt(text=text, schema=p.schema, template_sha256=p.template_sha256, sha256=_sha(text),
                  listing_version=p.listing_version, brief_sha256=p.brief_sha256, block_sha256=p.block_sha256)


def session_next(position: int, n: int, name: str, domain: str) -> str:
    return SESSION_NEXT.format(position=position, n=n, name=_safe(name), domain=_safe(domain))
