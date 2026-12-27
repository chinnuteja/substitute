"""A minimal JSON POST transport for model adapters (standard library only).

Separate from netsafe.UrllibTransport, which refuses loopback addresses and sends no body. Each adapter fixes
its own allowed endpoint, so this never follows redirects and never reaches an arbitrary URL.
"""
from __future__ import annotations

import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field


@dataclass(frozen=True)
class PostResult:
    status: int | None
    body: bytes
    latency_ms: int
    error: str | None                 # None, "timeout" or "transport"
    headers: dict = field(default_factory=dict)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class JsonPoster:
    def __init__(self, max_bytes: int = 2_000_000):
        self.max_bytes = max_bytes
        self.opener = urllib.request.build_opener(_NoRedirect)

    def __call__(self, url: str, headers: dict, body: bytes, timeout_s: int) -> PostResult:
        start = time.monotonic()
        elapsed = lambda: int((time.monotonic() - start) * 1000)
        req = urllib.request.Request(url, data=body, method="POST", headers=headers)
        try:
            with self.opener.open(req, timeout=timeout_s) as resp:
                return PostResult(resp.status, resp.read(self.max_bytes), elapsed(), None,
                                  {k.lower(): v for k, v in resp.headers.items()})
        except urllib.error.HTTPError as e:
            data = e.read(self.max_bytes) if e.fp else b""
            return PostResult(e.code, data, elapsed(), None, {k.lower(): v for k, v in (e.headers or {}).items()})
        except (TimeoutError, socket.timeout):
            return PostResult(None, b"", elapsed(), "timeout")
        except urllib.error.URLError as e:
            kind = "timeout" if isinstance(e.reason, (TimeoutError, socket.timeout)) else "transport"
            return PostResult(None, b"", elapsed(), kind)
        except OSError:
            return PostResult(None, b"", elapsed(), "transport")


def status_error(result: PostResult) -> str | None:
    """Map an HTTP outcome to a ModelReply error kind (None when the status is 200)."""
    if result.error:
        return result.error
    if result.status == 429:
        return "rate_limited"
    if result.status is not None and (result.status >= 500 or result.status == 529):
        return "server_error"
    if result.status != 200:
        return "bad_response"
    return None
