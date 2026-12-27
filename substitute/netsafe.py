"""Network types and guards. Only recording commands touch the network, and only after --allow-paid.

Replay never uses the network. Every URL taken from a vendor, a search result or a web page is
untrusted: check_public_url refuses non-HTTP schemes, credentials in URLs, unusual ports and any host
that resolves to a non-public address, and UrllibTransport re-checks every redirect hop.
"""
from __future__ import annotations

import ipaddress
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

USER_AGENT = "SUBSTITUTE-recorder/0.2"


@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: dict = field(default_factory=dict)
    timeout_s: int = 20
    body: bytes | None = None          # POST bodies (search APIs); never followed through a redirect


@dataclass(frozen=True)
class HttpResponse:
    status: int | None
    body: bytes
    latency_ms: int
    error: str | None              # None, "timeout", "network", "unsafe_url", "too_many_redirects"
    headers: dict
    final_url: str | None


class UnsafeURL(ValueError):
    """The URL must not be requested."""


def default_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    return sorted({info[4][0] for info in infos})


def check_public_url(url: str, resolver=default_resolver) -> str:
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        raise UnsafeURL("malformed URL") from None
    if parts.scheme not in ("http", "https"):
        raise UnsafeURL("only http and https URLs are fetched")
    if parts.username or parts.password:
        raise UnsafeURL("credentials in URLs are refused")
    host = (parts.hostname or "").rstrip(".")
    if not host:
        raise UnsafeURL("URL has no host")
    if port not in (None, 80, 443):
        raise UnsafeURL("only ports 80 and 443 are fetched")
    if host == "localhost" or host.endswith(".localhost"):
        raise UnsafeURL("local hosts are refused")
    try:
        addresses = [str(ipaddress.ip_address(host))]
    except ValueError:
        try:
            addresses = resolver(host)
        except OSError:
            raise UnsafeURL("host does not resolve") from None
    if not addresses:
        raise UnsafeURL("host does not resolve")
    for a in addresses:
        if not ipaddress.ip_address(a.split("%", 1)[0]).is_global:
            raise UnsafeURL("host resolves to a non-public address")
    return host


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None                      # redirects are followed manually so each hop is re-checked


class UrllibTransport:
    """Real HTTP transport. Never raises for network problems: returns an HttpResponse with error set."""

    def __init__(self, max_bytes: int = 2_000_000, max_redirects: int = 5, resolver=default_resolver):
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.resolver = resolver
        self.opener = urllib.request.build_opener(_NoRedirect)

    def __call__(self, req: HttpRequest) -> HttpResponse:
        url, start = req.url, time.monotonic()
        elapsed = lambda: int((time.monotonic() - start) * 1000)
        for _ in range(self.max_redirects + 1):
            try:
                check_public_url(url, self.resolver)
            except UnsafeURL:
                return HttpResponse(None, b"", elapsed(), "unsafe_url", {}, url)
            headers = {**req.headers, "User-Agent": USER_AGENT}
            request = urllib.request.Request(url, data=req.body if url == req.url else None,
                                             method=req.method if url == req.url else "GET", headers=headers)
            try:
                with self.opener.open(request, timeout=req.timeout_s) as resp:
                    body = resp.read(self.max_bytes + 1)[: self.max_bytes]
                    return HttpResponse(resp.status, body, elapsed(), None,
                                        {k.lower(): v for k, v in resp.headers.items()}, url)
            except urllib.error.HTTPError as e:
                location = e.headers.get("Location") if e.headers else None
                if e.code in (301, 302, 303, 307, 308) and location:
                    url = urllib.parse.urljoin(url, location)
                    continue
                body = e.read(self.max_bytes + 1)[: self.max_bytes] if e.fp else b""
                return HttpResponse(e.code, body, elapsed(), None,
                                    {k.lower(): v for k, v in (e.headers or {}).items()}, url)
            except (TimeoutError, socket.timeout):
                return HttpResponse(None, b"", elapsed(), "timeout", {}, url)
            except urllib.error.URLError as e:
                kind = "timeout" if isinstance(e.reason, (TimeoutError, socket.timeout)) else "network"
                return HttpResponse(None, b"", elapsed(), kind, {}, url)
            except OSError:
                return HttpResponse(None, b"", elapsed(), "network", {}, url)
        return HttpResponse(None, b"", elapsed(), "too_many_redirects", {}, url)
