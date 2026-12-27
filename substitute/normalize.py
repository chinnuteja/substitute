"""Pure text normalizers shared by the validator, the grader, vendor mappers and the web snapshot.

No access to labels here: these functions only transform strings they are given.
"""
from __future__ import annotations

import re
import unicodedata
import urllib.parse
from dataclasses import dataclass

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_DOMAIN_RE = re.compile(r"(?=.{4,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
_LOCALE_HOST = re.compile(r"(?:[a-z]{2}|m)\.linkedin\.com")


def has_control_chars(text: str) -> bool:
    return bool(_CONTROL.search(text))


def clean_text(value: object, max_len: int) -> str | None:
    """Make an untrusted value safe to show: string only, no control characters, bounded, None if empty."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        value = str(value)
    if not isinstance(value, str):
        return None
    text = " ".join(_CONTROL.sub(" ", value).split())
    text = text[:max_len].strip()
    return text or None


def fold_text(text: str) -> str:
    """Casefold, strip accents, turn every non-alphanumeric character into a space, collapse spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in stripped).split())


def normalize_domain(text: str) -> str:
    """Lowercase bare hostname such as example.com. Raises ValueError for URLs, paths or junk."""
    if not isinstance(text, str):
        raise ValueError("domain must be a string")
    d = text.strip().lower().rstrip(".")
    if not _DOMAIN_RE.fullmatch(d):
        raise ValueError("domain must be a bare hostname such as example.com, with no scheme, path or port")
    return d


@dataclass(frozen=True)
class LinkedIn:
    kind: str            # company | school | showcase | other | invalid
    slug: str | None


def normalize_linkedin(url: object) -> LinkedIn:
    """Plan rule: lowercase; strip scheme, www., locale subdomain, query, fragment, trailing slash;
    compare the slug after /company/. School and showcase pages are not company pages."""
    if not isinstance(url, str) or not url.strip():
        return LinkedIn("invalid", None)
    s = url.strip().lower()
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = s.split("#", 1)[0].split("?", 1)[0]
    host, _, path = s.partition("/")
    if "@" in host:
        return LinkedIn("other", None)
    host = host.split(":", 1)[0]
    if host.startswith("www."):
        host = host[4:]
    if _LOCALE_HOST.fullmatch(host):
        host = "linkedin.com"
    if host != "linkedin.com":
        return LinkedIn("other", None)
    segments = [seg for seg in path.split("/") if seg]
    if not segments or segments[0] not in ("company", "school", "showcase"):
        return LinkedIn("other", None)
    if len(segments) < 2:
        return LinkedIn("invalid", None)
    slug = urllib.parse.unquote(segments[1]).casefold().strip()
    if not slug or has_control_chars(slug):
        return LinkedIn("invalid", None)
    return LinkedIn(segments[0], slug)
