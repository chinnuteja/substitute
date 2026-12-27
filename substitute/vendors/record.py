"""Recording loop and dry-run plan. Budget-capped, resumable, one request at a time, no automatic retries."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone

from ..budget import affordable_calls
from ..fsutil import write_atomic
from ..roster import PLANNED_SIZES, Company
from ..schema import SCHEMA_VERSION
from .base import AbortRecording, VendorAdapter, cache_key, normalize_domain, validate_mapped
from .cache import SimulationGuardError, VendorStore, check_mode


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def plan_recording(adapter: VendorAdapter, companies: list[Company] | None, split: str, store: VendorStore,
                   max_calls: int, max_micro_usd: int) -> dict:
    if companies is None:
        n, source, already, uncertain = PLANNED_SIZES[split], "planned size (no roster yet)", 0, 0
    else:
        n, source = len(companies), "split manifest"
        keys = [cache_key(adapter, c.domain) for c in companies]
        pending = set(store.pending_keys(adapter.vendor_id))
        already = sum(store.has(adapter.vendor_id, k) for k in keys)
        uncertain = sum(k in pending for k in keys)
    to_call = n - already - uncertain
    cap = affordable_calls(max_calls, max_micro_usd, adapter.price_micro_usd)
    return {
        "vendor_id": adapter.vendor_id, "endpoint": adapter.endpoint, "api_version": adapter.api_version,
        "split": split, "companies": n, "companies_source": source, "already_recorded": already,
        "uncertain": uncertain, "to_call": to_call, "price_micro_usd": adapter.price_micro_usd,
        "price_basis": adapter.price_basis, "ceiling_micro_usd": to_call * adapter.price_micro_usd,
        "max_calls": max_calls, "max_micro_usd": max_micro_usd, "effective_cap_calls": cap,
        "would_call": min(to_call, cap), "key_env": adapter.key_env,
    }


def record(adapter: VendorAdapter, companies: list[Company], store: VendorStore, transport, *, api_key: str,
           max_calls: int, max_micro_usd: int, mode: str, terms_checked: bool, now=_now) -> dict:
    """Record each company once. Persist every response before the next request."""
    check_mode(mode)
    if adapter.simulated and mode != "mock":
        raise SimulationGuardError(f"{adapter.vendor_id} is SIMULATED; it may only be recorded in mock mode")
    if mode == "measured" and not terms_checked:
        raise ValueError("measured recording requires confirming the vendor's terms (--terms-checked)")
    if not api_key:
        raise ValueError(f"API key missing: set {adapter.key_env} in the environment")
    cap = affordable_calls(max_calls, max_micro_usd, adapter.price_micro_usd)
    pending = set(store.pending_keys(adapter.vendor_id))
    report = {"vendor_id": adapter.vendor_id, "mode": mode, "effective_cap_calls": cap, "calls_made": 0,
              "requests_sent": 0, "already_recorded": 0, "uncertain": 0, "remaining": 0,
              "spend_micro_usd": 0, "statuses": Counter(), "stopped_reason": None}
    todo = []
    for c in companies:
        key = cache_key(adapter, c.domain)
        if store.has(adapter.vendor_id, key):
            report["already_recorded"] += 1
        elif key in pending:
            report["uncertain"] += 1
        else:
            todo.append((c, key))
    for i, (c, key) in enumerate(todo):
        if report["calls_made"] >= cap:
            report["stopped_reason"] = "cap reached"
            report["remaining"] = len(todo) - i
            break
        domain = normalize_domain(c.domain)
        request = adapter.build_request(domain, api_key)
        store.mark_pending(adapter.vendor_id, key, {"vendor_id": adapter.vendor_id, "started_at": now()})
        response = transport(request)               # an exception here leaves the marker: uncertain
        report["requests_sent"] += 1
        try:
            m = validate_mapped(adapter.map_response(response))
        except AbortRecording as exc:
            store.clear_pending(adapter.vendor_id, key)
            report["stopped_reason"] = f"{exc}; nothing recorded for this company, not retried"
            report["remaining"] = len(todo) - i
            break
        price = adapter.price_for(m)
        store.put({
            "schema_version": SCHEMA_VERSION, "kind": "vendor_response",
            "provenance": "simulated" if adapter.simulated else "recorded",
            "vendor_id": adapter.vendor_id, "endpoint": adapter.endpoint, "api_version": adapter.api_version,
            "key": key, "input": {"domain": domain}, "recorded_at": now(), "http_status": response.status,
            "transport_error": response.error, "latency_ms": response.latency_ms, "price_micro_usd": price,
            "price_basis": adapter.price_basis, "mapped": m,
            "raw_sha256": hashlib.sha256(response.body).hexdigest(), "terms_checked": bool(terms_checked),
            "mode": mode,
        }, response.body)
        store.clear_pending(adapter.vendor_id, key)
        report["calls_made"] += 1
        report["spend_micro_usd"] += price
        report["statuses"][m["status"]] += 1
    report["statuses"] = dict(sorted(report["statuses"].items()))
    log = store.root / adapter.vendor_id / "runs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": now(), **report}, sort_keys=True) + "\n")
    return report
