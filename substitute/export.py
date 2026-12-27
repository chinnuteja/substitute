"""Day 7 exporter: write a self-contained, offline report to dist/ from finished runs.

Presentation only (outside the code fingerprint, D28). It reads ledgers, grades, baselines and the summary; it never
reads labels. What goes into dist/:
- index.html, app.js, style.css (copied from substitute/report_assets/), no third-party requests;
- data.js: window.SUBSTITUTE_DATA, the exported data (also data/report.json for download and inspection).

Exclusions (CLAUDE.md "Exports exclude credentials, labels, raw vendor payloads and local paths"):
- no label values: each field shows its grade (CORRECT, WRONG, ABSTAINED), never the reference answer;
- no raw vendor payloads: tool results are the mapped fields the model saw, clipped;
- no credentials, request headers or local paths: events are rebuilt field by field from an allow-list;
- model requests (full message lists) are not exported; the first prompt of each trial is, clipped.
All text from models, vendors, web pages and the dataset is data; the page renders it with textContent only.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .fsutil import write_atomic
from .hashes import presentation_fingerprint
from .ledger import Ledger
from .schema import SCHEMA_VERSION, canonical_json

ASSETS = Path(__file__).resolve().parent / "report_assets"
ASSET_FILES = ("index.html", "app.js", "style.css")
CLIP = 1500
PROMPT_CLIP = 6000
TRACE_ARMS = ("SOLO", "AGENT_WEB", "VENDOR_A", "VENDOR_B", "CHOICE")
SESSION_ARMS = ("REMOVED_WEB", "REMOVED")


class ExportError(RuntimeError):
    """A run cannot be exported (missing grades or summary, or mixed modes)."""


def clip(text, limit: int = CLIP) -> str | None:
    if text is None:
        return None
    if not isinstance(text, str):
        text = json.dumps(text, sort_keys=True, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + f" [... clipped, {len(text) - limit} more characters in the ledger]"


def _steps(events: list[dict]) -> tuple[list[dict], dict]:
    steps, info = [], {}
    for e in events:
        p, k = e["payload"], e["kind"]
        if k == "trial_start":
            info["option_order"] = p.get("option_order")
            info["model_id"] = p.get("model_id")
        elif k == "session_start":
            info.update(session_id=p.get("session_id"), companies=p.get("companies"),
                        removed_tool=p.get("removed_tool"), removal_after=p.get("removal_after"))
        elif k == "prompt":
            if p.get("position", 1) > 1:
                steps.append({"kind": "next_company", "position": p["position"], "company_id": p.get("company_id")})
            else:
                steps.append({"kind": "prompt", "sha256": p.get("sha256"), "listing_version": p.get("listing_version"),
                              "text": clip(p.get("text"), PROMPT_CLIP)})
        elif k == "model_reply":
            d = p.get("detail") or {}
            steps.append({"kind": "model", "turn": p.get("turn"), "text": clip(p.get("text")),
                          "error": clip(p.get("error"), 300), "latency_ms": p.get("latency_ms"),
                          "input_tokens": p.get("input_tokens"), "output_tokens": p.get("output_tokens"),
                          "served_model": d.get("served_model")})
            if d.get("served_model"):
                info["served_model"] = d["served_model"]
        elif k == "tool_call":
            steps.append({"kind": "tool", "turn": p.get("turn"), "tool": p.get("tool"), "input": clip(p.get("input"), 300),
                          "output": clip(p.get("output")), "provenance": p.get("provenance"),
                          "price_micro_usd": p.get("price_micro_usd"), "latency_ms": p.get("latency_ms")})
        elif k == "rejected":
            steps.append({"kind": "rejected", "reason": clip(p.get("reason"), 300), "rejection": p.get("kind")})
        elif k == "tool_removed":
            steps.append({"kind": "tool_removed", "tool": p.get("tool"), "position": p.get("position"),
                          "company_id": p.get("company_id")})
        elif k == "item_end":
            steps.append({"kind": "item_end", "position": p.get("position"), "company_id": p.get("company_id"),
                          "status": p.get("status"), "failure_kind": p.get("failure_kind"), "removed": p.get("removed")})
        elif k in ("infra_error", "marked_uncertain", "budget_stopped", "awaiting_manual", "interrupted"):
            steps.append({"kind": "note", "note": k, "reason": clip(p.get("reason"), 300)})
    return steps, info


def _grade(g: dict | None) -> dict | None:
    if not g:
        return None
    return {k: g.get(k) for k in ("status", "fields", "verified", "confidence", "confident_wrong", "field_class",
                                  "post_removal", "company_id") if k in g}


def _summary(s: dict | None) -> dict:
    s = s or {}
    keep = ("tool_calls", "tools_used", "tool_list_cost_micro_usd", "model_cost_micro_usd", "model_requests",
            "recorded_tool_latency_ms", "input_tokens", "output_tokens", "pick", "items", "of", "post_removal_items",
            "removal_after", "list_price_equivalent_micro_usd", "model_latency_ms")
    out = {k: s[k] for k in keep if k in s}
    if s.get("web"):
        out["web"] = {k: s["web"].get(k) for k in ("queries", "fetches", "not_in_snapshot", "no_match")}
    return out


def run_traces(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    gp = run_dir / "grades.json"
    if not gp.exists():
        raise ExportError(f"{run_dir.name}: no grades yet; run `grade` first")
    grades = json.loads(gp.read_text(encoding="utf-8"))["grades"]
    L = Ledger(run_dir / "ledger.sqlite")
    try:
        manifest, trials = L.manifest(), L.trials()
        traces, sessions, served = {}, {}, {}
        for t in trials:
            if not t["attempt"]:
                continue
            steps, info = _steps(L.events(t["trial_id"], t["attempt"]))
            if info.get("served_model"):
                served.setdefault(t["model"], set()).add(info["served_model"])
            base = {"trial_id": t["trial_id"], "arm": t["arm"], "condition": t["condition"], "status": t["status"],
                    "failure_kind": t["failure_kind"], "pick": t["pick"], "attempt": t["attempt"],
                    "summary": _summary(t["summary"]), "steps": steps}
            if t["arm"] in SESSION_ARMS:
                items = []
                for it in (t.get("answer") or {}).get("items", []):
                    g = grades.get(f"{t['trial_id']}#{it['position']}")
                    items.append({"position": it["position"], "company_id": it["company_id"],
                                  "stratum": it.get("stratum"), "removed": it.get("removed"), "status": it.get("status"),
                                  "failure_kind": it.get("failure_kind"), "pick": it.get("pick"),
                                  "answer": it.get("answer"), "summary": _summary(it.get("summary")),
                                  "grade": _grade(g)})
                sessions.setdefault(t["model"], []).append({**base, "session_id": info.get("session_id") or t["company_id"],
                                                            "companies": info.get("companies"),
                                                            "removed_tool": info.get("removed_tool"),
                                                            "removal_after": info.get("removal_after"), "items": items})
            elif t["arm"] in TRACE_ARMS:
                traces.setdefault(t["model"], {}).setdefault(t["company_id"], {})[f"{t['arm']}/{t['condition']}"] = {
                    **base, "answer": t.get("answer"), "option_order": info.get("option_order"),
                    "grade": _grade(grades.get(t["trial_id"]))}
    finally:
        L.close()
    for m in sessions:
        sessions[m].sort(key=lambda s: s["session_id"])
    adapter = manifest.get("adapter") or {}
    return {"run_id": manifest.get("run_id"), "mode": manifest.get("mode"), "watermark": manifest.get("watermark"),
            "adapter": {k: adapter.get(k) for k in ("kind", "model_id", "billed", "cost_source")},
            "created_at": manifest.get("created_at") or manifest.get("started_at"),
            "vendors": {k: {"vendor_id": v.get("vendor_id")} for k, v in (manifest.get("vendors") or {}).items()},
            "web_snapshot": manifest.get("web_snapshot"),
            "served_models": {m: sorted(v) for m, v in served.items()},
            "traces": traces, "sessions": sessions}


def openbenchmarks_view() -> dict:
    """Derived Day 1 material: race table, the decision flip, witnesses, grid and provider removal."""
    from .card import market_removal
    from .evidence import load_card
    from .grid import run_grid
    from .race import race_table
    from .scoring import decide
    from .sources import load_snapshot
    from .witnesses import explain_case
    snap = load_snapshot()
    flips = [{"value_cents": v, **{k: d[k] for k in ("status", "winner", "contenders", "options", "threshold")}}
             for v in (1, 3, 7, 15) for d in [decide(snap, ("hq", "linkedin"), objective="value", value_cents=v)]]
    acc = decide(snap, ("hq", "linkedin"))
    grid = run_grid(snap)
    removal = market_removal(snap)
    return {"provenance": "derived", "race": race_table(snap),
            "accuracy": {k: acc[k] for k in ("status", "winner", "providers", "eligible", "excluded", "note")},
            "value_flip": flips, "explain": explain_case(snap, "hq-linkedin-07"),
            "grid": {k: grid[k] for k in ("summary", "unresolved_by_pair", "weighting", "note", "params")} |
                    {"scenarios": [{k: s[k] for k in ("case", "status", "winner", "contenders")} for s in grid["scenarios"]]},
            "provider_removal": removal, "evidence_card": load_card()}


WITHHELD = "[withheld]"
ANSWER_KEEP = ("action", "confidence")


def _withhold(node):
    """Remove values from traces and sessions, keeping the behavior skeleton.

    A correct answer printed beside its grade is the label, vendor fields need redistribution permission
    (plan Day 8: default aggregates only), and model text and web snippets repeat both. What remains:
    grades, picks, tool names, provenance, list prices, latencies, token counts, statuses, prompts (ours)."""
    if isinstance(node, list):
        return [_withhold(x) for x in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for k, v in node.items():
        if k == "answer" and isinstance(v, dict):
            out[k] = {a: (b if a in ANSWER_KEEP or b is None else WITHHELD) for a, b in v.items()}
        else:
            out[k] = _withhold(v)
    kind = node.get("kind")
    if kind == "model" and out.get("text") is not None:
        out["text"] = WITHHELD
    if kind == "tool":
        for f in ("input", "output"):
            if out.get(f) is not None:
                out[f] = WITHHELD
    return out


def build_export(run_dirs: list[Path], summary: dict, roster: list, include_values: bool = False) -> dict:
    runs = [run_traces(d) for d in run_dirs]
    modes = {r["mode"] for r in runs}
    if len(modes) != 1:
        raise ExportError("mock and measured runs cannot share one report; export them separately")
    mode = modes.pop()
    ids = set()
    for r in runs:
        for m in r["traces"]:
            ids.update(r["traces"][m])
    companies = [{"company_id": c.company_id, "stratum": c.stratum, "name": c.name, "domain": c.domain}
                 for c in roster if c.company_id in ids]
    traces, sessions = {}, {}
    for r in runs:
        traces.update(r["traces"])
        sessions.update(r["sessions"])
    if not include_values:
        traces, sessions = _withhold(traces), _withhold(sessions)
    return {
        "values": "included" if include_values else "withheld",
        "values_note": ("Values included for local review: do not share this folder; a correct answer shown beside "
                        "its grade reveals the label.") if include_values else
                       ("Shareable: answer values, vendor fields, web snippets and model text are withheld (a correct "
                        "answer beside its grade would reveal the label; vendor data needs redistribution permission). "
                        "Grades, picks, tools, list prices, latencies and our own prompts are shown."),
        "schema_version": SCHEMA_VERSION, "kind": "report", "mode": mode,
        "watermark": "MOCK" if mode == "mock" else None,
        "evidence_note": ("MOCK: fictional companies, SIMULATED vendors and web, a scripted model. Illustrative only; "
                          "never a measurement.") if mode == "mock" else
                         ("Measured model behavior on recorded vendor responses and a recorded web snapshot, graded "
                          "against hand labels. Labels are never exported: each field shows its grade only."),
        "runs": [{k: r[k] for k in ("run_id", "mode", "adapter", "created_at", "vendors", "web_snapshot",
                                    "served_models")} for r in runs],
        "summary": summary, "companies": companies, "traces": traces, "sessions": sessions,
        "openbenchmarks": openbenchmarks_view(),
        "founder_views": _founder_views(),
        "presentation_code_sha256": presentation_fingerprint(),
        "exclusions": "no labels, no raw vendor payloads, no credentials, no local paths, no model request bodies",
    }


def _founder_views() -> list[dict]:
    from .sources import REPO_ROOT
    path = REPO_ROOT / "data" / "founder_views.json"
    if not path.exists():
        return []
    doc = json.loads(path.read_text(encoding="utf-8"))
    keep = ("id", "name", "lead", "headline", "then", "next_experiment")
    return [{k: v[k] for k in keep if k in v} for v in doc.get("views", [])]


def _js_payload(data: dict) -> bytes:
    text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    # canonical_json is ASCII; also keep the payload inert if it is ever inlined into HTML
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return ("window.SUBSTITUTE_DATA = " + text.strip() + ";\n").encode("ascii")


def write_dist(data: dict, out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    written = []
    for name in ASSET_FILES:
        dst = out_dir / name
        shutil.copyfile(ASSETS / name, dst)
        written.append(dst)
    write_atomic(out_dir / "data.js", _js_payload(data))
    write_atomic(out_dir / "data" / "report.json", canonical_json(data).encode("ascii"))
    written += [out_dir / "data.js", out_dir / "data" / "report.json"]
    return written
