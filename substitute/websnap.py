"""Web snapshot: the bounded, dated web that AGENT_WEB searches and reads (plan 3.0 section 04).

Recording runs a fixed, versioned query set per company through one search API, then fetches the
company's homepage, its about and contact pages if linked, and the top results per query. Everything is
stored as canonical JSON and replayed identically for every model release. Replay never touches the
network: web_search ranks the company's recorded results by token overlap with the query, and web_fetch
returns stored text only for URLs inside that company's snapshot ({"error": "not_in_snapshot"} otherwise).
"""
from __future__ import annotations

import hashlib
import html.parser
import json
import re
import urllib.parse
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

from .budget import affordable_calls
from .fsutil import write_atomic
from .netsafe import HttpRequest, HttpResponse, UnsafeURL, check_public_url, default_resolver
from .normalize import clean_text, fold_text, has_control_chars, normalize_domain
from .roster import PLANNED_SIZES, Company
from .schema import SCHEMA_VERSION, canonical_json
from .sources import DATA_DIR, REPO_ROOT
from .vendors.base import AbortRecording
from .vendors.cache import AlreadyRecorded, SimulationGuardError, check_mode

QUERY_SET_PATH = DATA_DIR / "websnap_queries.json"
DEFAULT_ROOT = REPO_ROOT / "runs" / "websnap"
DEFAULT_RAW_ROOT = REPO_ROOT / "runs" / "web_raw"
MAX_QUERY_CHARS = 200
MAX_RESULTS = 10
ROBOTS_AGENT = "SUBSTITUTE-recorder"
_TAG = re.compile(r"<[^>]{0,200}>")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# ------------------------------------------------------------------ query set

def load_query_set(path: Path | None = None) -> dict:
    raw = Path(path or QUERY_SET_PATH).read_bytes()
    qs = json.loads(raw.decode("utf-8"))
    if not (isinstance(qs.get("templates"), list) and qs["templates"]
            and all(isinstance(t, str) for t in qs["templates"])):
        raise ValueError("query set needs a non-empty list of templates")
    qs["sha256"] = hashlib.sha256(raw).hexdigest()
    return qs


def render_queries(qs: dict, name: str, domain: str) -> list[str]:
    safe_name = clean_text(name, 100) or ""
    out = []
    for t in qs["templates"]:
        q = " ".join(t.replace("{name}", safe_name).replace("{domain}", domain).split())
        out.append(q[:MAX_QUERY_CHARS])
    return out


# ------------------------------------------------------------------ URLs and HTML

def url_key(url: str) -> str:
    """Match key for fetched pages: scheme, www., fragment, trailing slash and case are ignored."""
    p = urllib.parse.urlsplit(url.strip())
    host = (p.hostname or "").lower().removeprefix("www.")
    port = f":{p.port}" if p.port not in (None, 80, 443) else ""
    path = (p.path or "/").lower().rstrip("/") or "/"
    return f"{host}{port}{path}" + (f"?{p.query}" if p.query else "")


class _Extractor(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template", "iframe", "object"}
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6",
             "section", "article", "header", "footer", "nav", "title", "address", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self.skip = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href.strip())
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(body: bytes, content_type: str | None) -> tuple[str, list[str]]:
    m = re.search(r"charset=([\w.-]+)", content_type or "", re.IGNORECASE)
    try:
        decoded = body.decode(m.group(1) if m else "utf-8", errors="replace")
    except LookupError:
        decoded = body.decode("utf-8", errors="replace")
    ex = _Extractor()
    try:
        ex.feed(decoded)
        ex.close()
    except Exception:                    # malformed markup: keep what was parsed
        pass
    lines = []
    for line in "".join(ex.parts).split("\n"):
        line = re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", line)).strip()
        if line:
            lines.append(line)
    return "\n".join(lines), ex.links


# ------------------------------------------------------------------ search adapters

class SearchAdapter:
    provider_id = "abstract"
    endpoint = ""
    key_env = ""
    price_micro_usd: int | None = None
    price_basis = "unknown"
    simulated = False

    def build_request(self, query: str, api_key: str, count: int) -> HttpRequest:
        raise NotImplementedError

    def parse(self, resp: HttpResponse) -> tuple[list[dict], str | None]:
        raise NotImplementedError


class BraveSearchAdapter(SearchAdapter):
    """CANDIDATE adapter (decision 2 is Teja's): Brave Search web API. Response shape web.results[].
    {title, url, description}. Not yet verified against the live API; price must be supplied."""
    provider_id = "brave"
    endpoint = "https://api.search.brave.com/res/v1/web/search"
    key_env = "BRAVE_SEARCH_API_KEY"
    price_basis = "unknown: pass --price-micro-usd and --price-source from the provider's current pricing page"
    ABORT = {401: "invalid key", 403: "forbidden", 422: "bad request", 429: "rate limited"}

    def build_request(self, query: str, api_key: str, count: int) -> HttpRequest:
        params = urllib.parse.urlencode({"q": query, "count": count})
        return HttpRequest("GET", f"{self.endpoint}?{params}",
                           {"accept": "application/json", "x-subscription-token": api_key}, 20)

    def parse(self, resp: HttpResponse) -> tuple[list[dict], str | None]:
        if resp.error:
            return [], resp.error
        if resp.status in self.ABORT:
            raise AbortRecording(f"search HTTP {resp.status} ({self.ABORT[resp.status]})")
        if resp.status != 200:
            return [], f"http_{resp.status}"
        try:
            body = json.loads(resp.body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return [], "bad_json"
        items = (body.get("web") or {}).get("results") if isinstance(body, dict) else None
        results = []
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            url = item.get("url")
            if not isinstance(url, str) or len(url) > 2000 or \
                    urllib.parse.urlsplit(url).scheme not in ("http", "https"):
                continue
            results.append({"rank": len(results) + 1, "title": clean_text(item.get("title"), 300) or "",
                            "url": url, "snippet": clean_text(_TAG.sub(" ", str(item.get("description") or "")), 500) or ""})
        return results, None


class SerperSearchAdapter(SearchAdapter):
    """Serper (Google results). POST https://google.serper.dev/search, header X-API-KEY, JSON body {q, num}.
    Response shape organic[] {title, link, snippet, position}. Only organic results are kept: answer boxes and the
    knowledge graph are dropped, so the snapshot holds ranked pages, not a pre-extracted answer (D26).
    Price: Serper's smallest paid pack is the list price per search; the free signup queries cover this study."""
    provider_id = "serper"
    endpoint = "https://google.serper.dev/search"
    key_env = "SERPER_API_KEY"
    price_basis = "pass --price-micro-usd and --price-source from serper.dev pricing"
    ABORT = {400: "bad request", 401: "invalid key", 403: "forbidden or out of credits", 429: "rate limited"}

    def build_request(self, query: str, api_key: str, count: int) -> HttpRequest:
        body = json.dumps({"q": query, "num": count}).encode("utf-8")
        return HttpRequest("POST", self.endpoint, {"content-type": "application/json", "x-api-key": api_key}, 20,
                           body)

    def parse(self, resp: HttpResponse) -> tuple[list[dict], str | None]:
        if resp.error:
            return [], resp.error
        if resp.status in self.ABORT:
            raise AbortRecording(f"search HTTP {resp.status} ({self.ABORT[resp.status]})")
        if resp.status != 200:
            return [], f"http_{resp.status}"
        try:
            body = json.loads(resp.body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return [], "bad_json"
        items = body.get("organic") if isinstance(body, dict) else None
        results = []
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            url = item.get("link")
            if not isinstance(url, str) or len(url) > 2000 or \
                    urllib.parse.urlsplit(url).scheme not in ("http", "https"):
                continue
            results.append({"rank": len(results) + 1, "title": clean_text(item.get("title"), 300) or "",
                            "url": url, "snippet": clean_text(_TAG.sub(" ", str(item.get("snippet") or "")), 500) or ""})
            if len(results) >= MAX_RESULTS:
                break
        return results, None


SEARCH_ADAPTERS = {"brave": BraveSearchAdapter, "serper": SerperSearchAdapter}


# ------------------------------------------------------------------ storage

class SnapshotStore:
    def __init__(self, root: Path | None = None, raw_root: Path | None = None):
        self.root = Path(root or DEFAULT_ROOT)
        self.raw_root = Path(raw_root or DEFAULT_RAW_ROOT)
        self._qs_sha = load_query_set()["sha256"]

    def key(self, domain: str, provider_id: str) -> str:
        d = normalize_domain(domain)
        return hashlib.sha256(f"websnap-v1|{provider_id}|{self._qs_sha}|{d}".encode("utf-8")).hexdigest()[:32]

    def path_for(self, domain: str, provider_id: str) -> Path:
        return self.root / f"{self.key(domain, provider_id)}.json"

    def _partial_path(self, domain: str, provider_id: str) -> Path:
        return self.root / f"{self.key(domain, provider_id)}.partial.json"

    def has(self, domain: str, provider_id: str) -> bool:
        return self.path_for(domain, provider_id).exists()

    def load(self, domain: str, provider_id: str) -> dict:
        return json.loads(self.path_for(domain, provider_id).read_text(encoding="ascii"))

    def load_partial(self, domain: str, provider_id: str) -> dict | None:
        p = self._partial_path(domain, provider_id)
        return json.loads(p.read_text(encoding="ascii")) if p.exists() else None

    def save_partial(self, rec: dict) -> None:
        write_atomic(self._partial_path(rec["company"]["domain"], rec["provider_id"]),
                     canonical_json(rec).encode("ascii"))

    def finalize(self, rec: dict) -> None:
        domain, provider = rec["company"]["domain"], rec["provider_id"]
        path = self.path_for(domain, provider)
        if path.exists():
            raise AlreadyRecorded(f"snapshot for {domain} already recorded")
        write_atomic(path, canonical_json(rec).encode("ascii"))
        self._partial_path(domain, provider).unlink(missing_ok=True)

    def save_raw(self, rec: dict, url: str, body: bytes) -> None:
        name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
        write_atomic(self.raw_root / self.key(rec["company"]["domain"], rec["provider_id"]) / f"{name}.html", body)

    def snapshot_hash(self) -> str:
        lines = [f"{p.name} {hashlib.sha256(p.read_bytes()).hexdigest()}"
                 for p in sorted(self.root.glob("*.json")) if not p.name.endswith(".partial.json")] \
            if self.root.exists() else []
        return hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()


# ------------------------------------------------------------------ replay

def _tokens(text: str) -> set[str]:
    return set(fold_text(text).split())


def snapshot_corpus(record: dict) -> tuple[str, list[str]]:
    """All text and URLs a recorded snapshot exposes (used by the grader's answer_reachable)."""
    texts, urls = [], []
    for s in record.get("searches", []):
        for r in s.get("results", []):
            texts += [r.get("title") or "", r.get("snippet") or ""]
            urls.append(r.get("url") or "")
    for p in record.get("pages", []):
        if p.get("text"):
            texts.append(p["text"])
        urls.append(p.get("url") or "")
    return "\n".join(texts), urls


class WebSnapshot:
    """Bounded replay of one company's snapshot. Logs every query; counts misses."""

    def __init__(self, record: dict, mode: str):
        check_mode(mode)
        if record.get("provenance") != "recorded" and mode != "mock":
            raise SimulationGuardError("this web snapshot is not a recorded one; only mock runs may use it")
        self.recorded_at = record["recorded_at"]
        self.candidates, seen = [], set()
        for s in record["searches"]:
            for r in s["results"]:
                k = url_key(r["url"])
                if k not in seen:
                    seen.add(k)
                    self.candidates.append((len(self.candidates), r,
                                            _tokens(" ".join((r["title"], r["snippet"], r["url"])))))
        self.pages = {}
        for p in record["pages"]:
            self.pages.setdefault(p["url_key"], p)
        self._queries, self._no_match, self._not_in_snapshot, self._fetches = [], 0, 0, 0

    def web_search(self, query: str) -> dict:
        if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY_CHARS \
                or has_control_chars(query):
            raise ValueError(f"query must be plain text of 1 to {MAX_QUERY_CHARS} characters")
        self._queries.append(query)
        q = _tokens(query)
        scored = sorted(((len(q & toks), idx, r) for idx, r, toks in self.candidates if q & toks),
                        key=lambda t: (-t[0], t[1]))[:MAX_RESULTS]
        if not scored:
            self._no_match += 1
        return {"source": "web_snapshot", "recorded_at": self.recorded_at,
                "results": [{"title": r["title"], "url": r["url"], "snippet": r["snippet"]} for _, _, r in scored]}

    def web_fetch(self, url: str) -> dict:
        if not isinstance(url, str) or len(url) > 2000 or has_control_chars(url) or \
                urllib.parse.urlsplit(url.strip()).scheme not in ("http", "https"):
            raise ValueError("web_fetch needs an http(s) URL")
        self._fetches += 1
        page = self.pages.get(url_key(url))
        if page is None:
            self._not_in_snapshot += 1
            return {"error": "not_in_snapshot"}
        if page["text"] is None:
            return {"error": "fetch_failed_at_recording", "http_status": page["http_status"],
                    "source": "web_snapshot", "recorded_at": self.recorded_at}
        return {"source": "web_snapshot", "recorded_at": self.recorded_at, "url": page["url"],
                "text": page["text"], "truncated": page["truncated"]}

    def stats(self) -> dict:
        return {"queries": list(self._queries), "no_match": self._no_match,
                "not_in_snapshot": self._not_in_snapshot, "fetches": self._fetches}


# ------------------------------------------------------------------ recording

def plan_snapshots(adapter: SearchAdapter, companies: list[Company] | None, split: str, store: SnapshotStore,
                   max_calls: int, max_micro_usd: int, price_micro_usd: int | None) -> dict:
    qs = load_query_set()
    if companies is None:
        n, source, already = PLANNED_SIZES[split], "planned size (no roster yet)", 0
    else:
        n, source = len(companies), "split manifest"
        already = sum(store.has(c.domain, adapter.provider_id) for c in companies)
    todo = n - already
    per_company_pages = len(qs["fetch_company_pages"]) + qs["fetch_top_results_per_query"] * len(qs["templates"])
    searches = len(qs["templates"]) * todo
    affordable = affordable_calls(max_calls, max_micro_usd, price_micro_usd)
    return {
        "provider_id": adapter.provider_id, "endpoint": adapter.endpoint, "split": split, "companies": n,
        "companies_source": source, "already_recorded": already, "query_set_version": qs["version"],
        "query_set_sha256": qs["sha256"], "searches": searches, "page_fetch_ceiling": per_company_pages * todo,
        "robots_check_ceiling": per_company_pages * todo,
        "request_ceiling": searches + 2 * per_company_pages * todo,
        "price_micro_usd": price_micro_usd,
        "price_status": ("unknown: live recording blocked until --price-micro-usd and --price-source are given"
                         if price_micro_usd is None else "given"),
        "search_price_ceiling_micro_usd": None if price_micro_usd is None else searches * price_micro_usd,
        "page_fetch_price": "known zero (no API charge for fetching public pages)",
        "max_calls": max_calls, "max_micro_usd": max_micro_usd, "affordable_searches": affordable,
        "effective_cap_requests": max_calls if affordable > 0 else 0, "key_env": adapter.key_env,
    }


class _Budget:
    def __init__(self, max_calls: int, max_micro_usd: int):
        self.calls_left, self.micro_left = max_calls, max_micro_usd

    def can(self, price: int = 0) -> bool:
        return self.calls_left > 0 and price <= self.micro_left

    def spend(self, price: int = 0) -> None:
        self.calls_left -= 1
        self.micro_left -= price


class _OutOfBudget(Exception):
    pass


def _same_site(url: str, domain: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower().removeprefix("www.")
    bare = domain.removeprefix("www.")
    return host == bare or host.endswith("." + bare)


def record_snapshots(adapter: SearchAdapter, companies: list[Company], store: SnapshotStore, transport, *,
                     api_key: str, max_calls: int, max_micro_usd: int, price_micro_usd: int | None,
                     price_source: str | None, mode: str, terms_checked: bool, resolver=default_resolver,
                     now=_now) -> dict:
    check_mode(mode)
    if adapter.simulated and mode != "mock":
        raise SimulationGuardError("simulated search providers may only be recorded in mock mode")
    if mode == "measured":
        if not terms_checked:
            raise ValueError("measured recording requires confirming the search provider's terms (--terms-checked)")
        if price_micro_usd is None or not price_source:
            raise ValueError("search price unknown: pass --price-micro-usd and --price-source")
    if not api_key:
        raise ValueError(f"API key missing: set {adapter.key_env} in the environment")
    qs = load_query_set()
    budget = _Budget(max_calls, max_micro_usd)
    robots: dict[str, urllib.robotparser.RobotFileParser | bool] = {}
    report = {"provider_id": adapter.provider_id, "mode": mode, "requests_made": 0, "searches_made": 0,
              "pages_fetched": 0, "robots_checked": 0, "completed": 0, "already_recorded": 0,
              "search_spend_micro_usd": 0, "stopped_reason": None}

    def send(req: HttpRequest, price: int = 0) -> HttpResponse:
        if not budget.can(price):
            raise _OutOfBudget
        resp = transport(req)
        budget.spend(price)
        report["requests_made"] += 1
        return resp

    def allowed(url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in robots:
            resp = send(HttpRequest("GET", origin + "/robots.txt", {"accept": "text/plain"}, 10))
            report["robots_checked"] += 1
            if resp.status == 200:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(resp.body.decode("utf-8", errors="replace").splitlines())
                robots[origin] = rp
            else:                        # 4xx: no rules (allowed); 5xx or network error: assume disallowed
                robots[origin] = resp.status is not None and 400 <= resp.status < 500
        rule = robots[origin]
        return rule.can_fetch(ROBOTS_AGENT, url) if isinstance(rule, urllib.robotparser.RobotFileParser) else rule

    def fetch(rec: dict, url: str, reason: str) -> list[str]:
        k = url_key(url)
        if any(p["url_key"] == k for p in rec["pages"]):
            return []
        page = {"url": url, "url_key": k, "reason": reason, "http_status": None, "latency_ms": 0,
                "error": None, "text": None, "truncated": False, "text_sha256": None}
        links: list[str] = []
        try:
            check_public_url(url, resolver)
        except UnsafeURL:
            page["error"] = "unsafe_url"
        else:
            if not allowed(url):
                page["error"] = "robots_disallowed"
            else:
                resp = send(HttpRequest("GET", url, {"accept": "text/html,application/xhtml+xml"}, 15))
                report["pages_fetched"] += 1
                page.update(http_status=resp.status, latency_ms=resp.latency_ms, error=resp.error)
                if resp.status == 200 and resp.body:
                    text, links = html_to_text(resp.body[: qs["max_page_bytes"]], resp.headers.get("content-type"))
                    page["truncated"] = len(text) > qs["max_page_chars"]
                    page["text"] = text[: qs["max_page_chars"]]
                    page["text_sha256"] = hashlib.sha256(page["text"].encode("utf-8")).hexdigest()
                    store.save_raw(rec, url, resp.body)
        rec["pages"].append(page)
        store.save_partial(rec)
        return links

    for company in companies:
        domain = normalize_domain(company.domain)
        if store.has(domain, adapter.provider_id):
            report["already_recorded"] += 1
            continue
        rec = store.load_partial(domain, adapter.provider_id) or {
            "schema_version": SCHEMA_VERSION, "kind": "web_snapshot",
            "provenance": "simulated" if adapter.simulated else "recorded", "provider_id": adapter.provider_id,
            "query_set_version": qs["version"], "query_set_sha256": qs["sha256"],
            "company": {"domain": domain, "name": company.name}, "recorded_at": now(),
            "searches": [], "pages": [], "price_source": price_source}
        try:
            done = {s["template_index"] for s in rec["searches"]}
            for i, query in enumerate(render_queries(qs, company.name, domain)):
                if i in done:
                    continue
                price = price_micro_usd or 0
                resp = send(adapter.build_request(query, api_key, qs["results_per_query"]), price)
                try:
                    results, error = adapter.parse(resp)
                except AbortRecording as exc:
                    store.save_partial(rec)
                    report["stopped_reason"] = f"{exc}; not recorded, not retried"
                    return report
                rec["searches"].append({"template_index": i, "query": query, "http_status": resp.status,
                                        "latency_ms": resp.latency_ms, "price_micro_usd": price,
                                        "price_basis": price_source or adapter.price_basis, "error": error,
                                        "results": results[: qs["results_per_query"]]})
                report["searches_made"] += 1
                report["search_spend_micro_usd"] += price
                store.save_partial(rec)
            rec["searches"].sort(key=lambda s: s["template_index"])
            home = f"https://{domain}/"
            home_links = fetch(rec, home, "homepage")
            if not home_links:
                stored = next((p for p in rec["pages"] if p["reason"] == "homepage"), None)
                if stored and stored["text"] is not None:
                    raw = store.raw_root / store.key(domain, adapter.provider_id)
                    name = hashlib.sha256(home.encode("utf-8")).hexdigest()[:32] + ".html"
                    if (raw / name).exists():
                        home_links = html_to_text((raw / name).read_bytes(), "text/html")[1]
            for wanted in ("about", "contact"):
                for href in home_links:
                    target = urllib.parse.urljoin(home, href)
                    path = urllib.parse.urlsplit(target).path.lower()
                    if wanted in path and _same_site(target, domain) and \
                            urllib.parse.urlsplit(target).scheme in ("http", "https"):
                        fetch(rec, target, wanted)
                        break
            for s in rec["searches"]:
                for r in s["results"][: qs["fetch_top_results_per_query"]]:
                    fetch(rec, r["url"], "result")
        except _OutOfBudget:
            store.save_partial(rec)
            report["stopped_reason"] = "cap reached"
            return report
        store.finalize(rec)
        report["completed"] += 1
    return report
