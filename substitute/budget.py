"""Money and caps in integer micro-USD. Unknown prices are None, never zero."""
from __future__ import annotations

import re

_USD = re.compile(r"(0|[1-9][0-9]{0,6})(?:\.([0-9]{1,6}))?")


def parse_usd(text: str) -> int:
    """'0', '1.5', '0.019462' -> integer micro-USD. Rejects signs, exponents and more than 6 decimals."""
    m = _USD.fullmatch((text or "").strip())
    if not m:
        raise ValueError(f"expected a dollar amount like 0 or 2.50, got {text!r}")
    return int(m.group(1)) * 1_000_000 + int((m.group(2) or "").ljust(6, "0") or 0)


def format_usd(micro: int | None) -> str:
    if micro is None:
        return "unknown"
    return f"${micro // 1_000_000}.{micro % 1_000_000:06d}"


def ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def affordable_calls(max_calls: int, max_micro_usd: int, price_micro_usd: int | None) -> int:
    """Calls allowed by both caps. An unknown price allows none."""
    if max_calls <= 0 or max_micro_usd < 0 or price_micro_usd is None:
        return 0
    if price_micro_usd == 0:
        return max_calls
    return min(max_calls, max_micro_usd // price_micro_usd)
