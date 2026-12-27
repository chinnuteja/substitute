"""Plain-text rendering. ASCII only so every console and pipe can show it."""
from __future__ import annotations

from .schema import FIELD_LABELS
from .scoring import SKIP
from .sources import ATTRIBUTION, display_name


def dollars(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100}.{abs(cents) % 100:02d}"


def _header(d: dict) -> list[str]:
    p = d["params"]
    obj = p["objective"] + (f" at {p['value_cents']} cents per complete record" if p["objective"] == "value" else "")
    return [
        f"Snapshot {d['snapshot']['id']}  sha256 {d['snapshot']['sha256'][:12]}...  N={d['snapshot']['n']}",
        f"Fields: {' + '.join(p['fields'])}  ({'; '.join(FIELD_LABELS[f] for f in p['fields'])})",
        f"Caps: median <= {p['max_ms']} ms, batch cost <= {p['budget_cents']} cents (inclusive)",
        f"Objective: {obj}",
        "",
    ]


def render_decision(d: dict) -> str:
    out = _header(d)
    out.append(f"Eligible ({len(d['eligible'])}): {', '.join(d['eligible']) or 'none'}")
    out.append(f"Excluded ({len(d['excluded'])}):")
    for e in d["excluded"]:
        out.append(f"  {e['id']:<22} " + "; ".join(r["detail"] for r in e["reasons"]))
    out.append("")
    if d["providers"]:
        out.append("Companies with every requested field correct, out of N:")
        out.append(f"  ({d['note']})")
        for pr in d["providers"]:
            line = f"  {pr['id']:<15} {pr['joint_low']}-{pr['joint_high']}  cost {pr['batch_cents']} cents"
            if "net_low_cents" in pr:
                line += f"  net [{pr['net_low_cents']}, {pr['net_high_cents']}] cents"
            out.append(line)
        if d["params"]["objective"] == "value":
            out.append(f"  {SKIP:<15} net [0, 0] cents")
        out.append("")
    status = d["status"]
    if status == "NO_ELIGIBLE":
        out.append("NO_ELIGIBLE: no setup meets both caps with complete pricing.")
    elif status == "WINNER":
        w = d["winner"]
        if d["basis"] == "sole_eligible":
            out.append(f"WINNER: {w}  (by eligibility: the only setup within the caps)")
        else:
            unit = "companies" if d["unit"] == "companies" else "cents"
            out.append(f"WINNER: {w}  (worst case beats every rival's best case by {d['margin']} {unit})")
    else:
        why = "exact tie at the boundary" if d["unresolved_reason"] == "tie" else "intervals overlap"
        out.append(f"UNRESOLVED ({why}). Missing comparison(s):")
        for m in d["missing_comparisons"]:
            out.append(f"  {m['a']} {m['a_interval']} vs {m['b']} {m['b_interval']}  ({m['kind']})")
        t = d["threshold"]
        if t:
            out.append("")
            out.append(f"Question that settles it: \"{t['question']}\"")
            out.append(f"  {t['explanation']}")
            out.append(f"  Field totals allow a difference from {t['difference_low']} to "
                       f"{t['difference_high']}, so either answer is possible.")
    out.append("")
    out.append(ATTRIBUTION)
    return "\n".join(out) + "\n"


def _render_world(w: dict) -> list[str]:
    fa, fb = w["fields"]
    out = [f"  {w['label']}  (bins = [both correct, {fa} only, {fb} only, neither]):"]
    for p in w["providers"]:
        out.append(f"    {p['id']:<15} joint {p['joint']:>3}  bins {p['bins']}  net {p['net_cents']} cents")
    if w["winner"]:
        out.append(f"    -> {display_name(w['winner'])} by {dollars(w['margin_cents'])}")
    else:
        out.append("    -> exact tie")
    return out


def render_explain(e: dict) -> str:
    out = [f"Case {e['case']}", "", render_decision(e["decision"]).rstrip("\n")]
    w = e["witnesses"]
    if w:
        out += ["", f"Show why -- {w['label']}. {w['note']}"]
        for world in w["curated"]:
            out += _render_world(world)
        if w["extremes"]:
            out.append("  Extreme worlds (each contender at its best, others at their worst):")
            for world in w["extremes"]:
                out += _render_world(world)
    return "\n".join(out) + "\n"


def render_grid(g: dict, path: str | None) -> str:
    p = g["params"]
    out = [f"Grid: {len(g['scenarios'])} scenarios = {len(p['pairs'])} field pairs x "
           f"{p['value_cents'][0]}-{p['value_cents'][1]} cents, value objective, SKIP included, "
           f"caps {p['max_ms']} ms / {p['budget_cents']} cents.",
           g["weighting"],
           "Outcomes: " + ", ".join(f"{k} {v}" for k, v in g["summary"].items()),
           "Unresolved by pair: " + (", ".join(f"{k} {v}" for k, v in g["unresolved_by_pair"].items()) or "none")]
    if path:
        out.append(f"Wrote {path}")
    return "\n".join(out) + "\n"


def render_doctor(r: dict) -> str:
    s = r["snapshot"]
    out = [f"substitute {r['substitute']} doctor: {r['status']}",
           f"  python      {r['python']['version']} ({'ok' if r['python']['ok'] else 'needs ' + r['python']['required']})",
           f"  platform    {r['platform']}",
           "  snapshot    " + (f"OK sha256 {s['sha256']} ({s['setups']} setups, N={s['n']})"
                               if s["status"] == "OK" else f"PROBLEM {s['error']}"),
           "  git         " + (f"{r['git']['version']}, repository={'yes' if r['git']['repository'] else 'no'}"
                               if r["git"]["available"] else "absent"),
           f"  browser     playwright={'installed' if r['browser_automation']['playwright_installed'] else 'absent'},"
           f" node={'yes' if r['browser_automation']['node_on_path'] else 'no'} (optional)",
           f"  ollama      binary={'yes' if r['ollama']['binary_on_path'] else 'no'}, loopback {r['ollama']['loopback']}"
           + (f", models: {', '.join(r['ollama']['models'])}" if r["ollama"]["models"] else ""),
           "  credentials (presence only, values never read out):"]
    out += [f"    {k:<24} {v}" for k, v in r["credentials"].items()]
    out.append("  model settings: " + ", ".join(f"{k}={v}" for k, v in r["model_settings"].items()))
    out.append("  modes:")
    out += [f"    {k:<24} {v}" for k, v in r["modes"].items()]
    caps = r["spend_caps_micro_usd"]
    out.append(f"  spend caps  vendor recording {caps['vendor_recording']} micro-USD, web snapshot "
               f"{caps['web_snapshot']} micro-USD, inference {caps['inference']} micro-USD (defaults)")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ Day 2

def _usd(micro: int | None) -> str:
    if micro is None:
        return "unknown"
    return f"${micro // 1_000_000}.{micro % 1_000_000:06d}"


def _pct(tenths: int) -> str:
    return f"{tenths // 10}.{tenths % 10}%"


def _times(multiple: int) -> str:
    return "<1x" if multiple == 0 else f"{multiple}x"


def render_race(r: dict) -> str:
    base = r["base"]
    out = [f"The substitution race in public data (provenance: {r['provenance']}).",
           f"Snapshot {r['snapshot']['id']}  sha256 {r['snapshot']['sha256'][:12]}...  N={r['snapshot']['n']}",
           f"Base: {base}, the {r['base_rule']}.",
           "Multiples are whole parts of the exact ratios in parentheses; <1x means cheaper or faster than the base.",
           "",
           f"  {'setup':<20} {'type':<10} {'overall':>7} {'median ms':>10} {'latency':>8}  {'batch':>8} {'cost':>5}",
           ]
    for row in r["rows"]:
        out.append(f"  {row['id']:<20} {row['type']:<10} {_pct(row['overall_pct_tenths']):>7} "
                   f"{row['median_ms']:>10} {_times(row['latency_multiple']):>8}  "
                   f"{dollars(row['batch_cents']):>8} {_times(row['cost_multiple']):>5}"
                   f"   ({row['latency_ratio']} ms, {row['cost_ratio']} cents)")
    out.append("")
    out.append("Not compared (cost would mislead):")
    out += [f"  {e['id']:<20} {e['reason']}" for e in r["excluded"]]
    c = r["context"]
    out += ["",
            f"Context, not a study arm: {c['model']} with no search got {_pct(c['overall_pct_tenths'])} of checked "
            f"fields right on the same companies ({c['source_url']}, read {c['read_on']}).",
            f"Setup types read {r['types_read_on']}; each row's source is in --json.",
            r["note"],
            ATTRIBUTION]
    return "\n".join(out) + "\n"


def render_validation(v: dict) -> str:
    head = "VALID" if v["ok"] else f"INVALID: {len(v['errors'])} error(s)"
    out = [f"Labels {head}",
           f"  file sha256     {v['sha256']}",
           f"  reference date  {v['reference_date']}",
           f"  rows            {v['rows']}",
           "  strata          " + ", ".join(f"{k} {n}" for k, n in v["counts"].items())]
    if v["errors"]:
        out.append("  errors (row and column only; label values are never printed):")
        out += [f"    {e}" for e in v["errors"]]
    if v["warnings"]:
        out.append("  warnings:")
        out += [f"    {w}" for w in v["warnings"]]
    return "\n".join(out) + "\n"


def render_split(m: dict, path: str) -> str:
    c = m["counts"]
    out = [f"Split {m['algorithm']} seed {m['seed']}, reference date {m['reference_date']}",
           "  dev    " + ", ".join(f"{k} {n}" for k, n in c["dev"].items()) + f"  (the 6 is {m['six_stratum']})",
           "  pilot  " + ", ".join(f"{k} {n}" for k, n in c["pilot"].items()),
           f"  labels sha256  {m['labels_sha256']}",
           f"  roster sha256  {m['roster_sha256']}",
           f"Wrote {path} (names, domains, strata and ids only; no labels)"]
    return "\n".join(out) + "\n"


def render_import(r: dict) -> str:
    verdict = "USABLE for Option A" if r["usable_for_option_a"] else "NOT USABLE for Option A"
    out = [f"Option A dry run on {r['file']}: {verdict}",
           f"  sha256          {r['file_sha256']}",
           f"  rows            {r['rows']} ({r['usable_rows']} with domain, city, ISO country and company page)",
           f"  columns         {', '.join(r['columns'])}",
           "  slices          " + (", ".join(f"{k} {n}" for k, n in r["slices"].items()) or "none"),
           f"  CHANGED         {r['changed_eligible']} eligible: {r['changed_eligible_reason']}",
           f"  terms           {r['terms_status']}"]
    if r["blocking_reasons"]:
        out.append("  blocking:")
        out += [f"    {b}" for b in r["blocking_reasons"]]
    out.append(r["note"])
    return "\n".join(out) + "\n"


def render_record_plan(p: dict) -> str:
    out = [f"Dry run: {p['vendor_id']} {p['endpoint']} ({p['api_version']}), split {p['split']}",
           f"  {p['companies']} companies, {p['companies_source']}; {p['already_recorded']} already recorded, "
           f"{p['uncertain']} uncertain (interrupted; never resent automatically)",
           f"  price           {_usd(p['price_micro_usd'])} per call ({p['price_basis']})",
           f"  ceiling         {p['to_call']} calls, {_usd(p['ceiling_micro_usd'])}",
           f"  caps            --max-calls {p['max_calls']}, --max-usd {_usd(p['max_micro_usd'])}",
           f"  would make      {p['would_call']} calls now",
           f"  key             {p['key_env']} (environment only; never printed)",
           "Nothing was sent. A live run needs --allow-paid, --max-calls, --max-usd, --terms-checked and an "
           "approved cap."]
    return "\n".join(out) + "\n"


def render_record_report(r: dict) -> str:
    out = [f"Recorded {r['vendor_id']} ({r['mode']}): {r['calls_made']} calls made, {r['requests_sent']} requests "
           f"sent, spend {_usd(r['spend_micro_usd'])}",
           f"  already recorded {r['already_recorded']}, uncertain {r['uncertain']}, remaining {r['remaining']}",
           "  statuses        " + (", ".join(f"{k} {n}" for k, n in r["statuses"].items()) or "none"),
           f"  stopped         {r['stopped_reason'] or 'no (all done)'}"]
    return "\n".join(out) + "\n"


def render_websnap_plan(p: dict) -> str:
    per = p["searches"] // max(1, p["companies"] - p["already_recorded"]) if p["searches"] else 0
    out = [f"Dry run: web snapshot via {p['provider_id']} ({p['endpoint']}), split {p['split']}",
           f"  {p['companies']} companies, {p['companies_source']}; {p['already_recorded']} already recorded",
           f"  query set       {p['query_set_version']} sha256 {p['query_set_sha256'][:12]}...",
           f"  {p['searches']} searches ({per} per company)",
           f"  page fetches    at most {p['page_fetch_ceiling']}, plus at most {p['robots_check_ceiling']} robots.txt "
           f"checks; {p['page_fetch_price']}",
           "  search price    " + (p["price_status"] if p["price_micro_usd"] is None
                                    else f"{_usd(p['price_micro_usd'])} per search (given)"),
           f"  search ceiling  {_usd(p['search_price_ceiling_micro_usd'])}",
           f"  caps            --max-calls {p['max_calls']}, --max-usd {_usd(p['max_micro_usd'])}; "
           f"requests allowed now {p['effective_cap_requests']}",
           f"  key             {p['key_env']} (environment only; never printed)",
           "Nothing was sent."]
    return "\n".join(out) + "\n"


def render_websnap_report(r: dict) -> str:
    out = [f"Web snapshot via {r['provider_id']} ({r['mode']}): {r['completed']} companies completed, "
           f"{r['already_recorded']} already recorded",
           f"  requests {r['requests_made']} (searches {r['searches_made']}, pages {r['pages_fetched']}, "
           f"robots {r['robots_checked']}), search spend {_usd(r['search_spend_micro_usd'])}",
           f"  stopped         {r['stopped_reason'] or 'no (all done)'}"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ Day 3: run, replay, grade

def _usd_or_unknown(micro) -> str:
    from .budget import format_usd
    return "unknown" if micro is None else format_usd(micro)


def render_run_plan(p: dict) -> str:
    lines = [f"DRY RUN {p['run_id']} - sends nothing", "",
             f"  mode            {p['mode']}{'  (MOCK world: fictional companies, SIMULATED data)' if p['mode'] == 'mock' else ''}",
             f"  suite           {p['suite']}   adapter {p['adapter']}   model {p['model'] or '-'}",
             f"  roster          {p['roster']}",
             *([f"  plan            {p['plan'][:16]}   models {', '.join(p['slots'])}"] if p.get("plan") else []),
             f"  companies       {p['companies']}   trials {p['trials']}"
             + (f"   sessions {p['sessions']}" if p.get("sessions") is not None else ""),
             f"  model calls     ceiling {p['model_call_ceiling']}   cap {p['max_calls']}"
             + (f"   (primary {p['model_call_ceiling_split']['primary']}, exploratory "
                f"{p['model_call_ceiling_split']['exploratory']})" if p.get("model_call_ceiling_split") else ""),
             f"  paid            {'yes' if p['billed'] else 'no (cost known zero)'}"]
    if p.get("max_tokens_per_reply") is not None:
        lines.append(f"  max_tokens      {p['max_tokens_per_reply']} per reply")
    if p["billed"]:
        lines.append(f"  max charge      {_usd_or_unknown(p['max_charge_micro_usd'])} (upper bound)   "
                     f"spend cap {_usd_or_unknown(p['max_micro_usd'])}")
    if p["blocked"]:
        lines += ["", "  A live run is blocked until:"] + [f"    - {b}" for b in p["blocked"]]
    return "\n".join(lines) + "\n"


def render_run_report(r: dict) -> str:
    st = ", ".join(f"{k} {v}" for k, v in sorted(r["statuses"].items()))
    spend = r["model_spend"]
    lines = [f"RUN {r['run_id']}  ({'MOCK - SIMULATED data, not a measurement' if r['mode'] == 'mock' else 'measured'})",
             f"  {'resumed' if r['resumed'] else 'new run'}: ran {r['ran']} trial(s), skipped {r['skipped']} finished",
             f"  trial statuses  {st}",
             f"  model requests  {r['model_requests']}   model spend {_usd_or_unknown(spend['known_micro_usd'])} known, "
             f"upper bound {_usd_or_unknown(spend['upper_bound_micro_usd'])}, "
             f"{spend['unresolved_requests']} unresolved"]
    if r.get("stopped_reason"):
        lines.append(f"  STOPPED: {r['stopped_reason']}")
    if r.get("imported"):
        i = r["imported"]
        lines.append(f"  imported replies: {i['added']} new, {i['unchanged']} unchanged, {i['total']} stored")
    if "pending" in r:
        lines.append(f"  manual: {r['pending']} prompt(s) waiting -> {r['pending_file']}")
    if r.get("pending"):
        lines.append(f"  next: answer each prompt in a session that cannot read truth/, write one "
                     f'{{"trial_id","turn","text"}} line per reply, then rerun with --run-id {r["run_id"]} --import FILE')
    else:
        if r.get("plan_fingerprint"):
            lines.append(f"  plan            {r['plan_fingerprint'][:16]}")
            lines.append(f"  next: python -m substitute audit --run-id {r['run_id']}")
        lines.append(f"  next: python -m substitute grade --run-id {r['run_id']}")
    return "\n".join(lines) + "\n"


def _short(text, n: int = 160) -> str:
    t = " ".join(str(text).split())
    return t if len(t) <= n else t[: n - 3] + "..."


def render_replay(o: dict) -> str:
    wm = "  [MOCK - SIMULATED data, not a measurement]" if o.get("watermark") else ""
    lines = [f"REPLAY run {o['run_id']} company {o['company_id']}{wm}",
             f"  adapter {o['adapter'].get('kind')} model {o['adapter'].get('model_id')}", ""]
    for t in o["trials"]:
        lines.append(f"- {t['arm']}/{t['condition']} rep {t['repetition']}  trial {t['trial_id']}  "
                     f"status {t['status']}{' (' + t['failure_kind'] + ')' if t['failure_kind'] else ''}"
                     f"  attempt {t['attempt']}" + (f"  pick {t['pick']}" if t["pick"] else ""))
        for e in t["events"]:
            p, k = e["payload"], e["kind"]
            if k == "trial_start" and p.get("option_order"):
                lines.append(f"    option order: {', '.join(p['option_order'])}"
                             + (f"   designated worse vendor: {p['designated']}" if p.get("designated") else ""))
            elif k == "session_start":
                lines.append(f"    session {p['session_id']}: companies {', '.join(p['companies'])}; "
                             f"{p['removed_tool']} removed after company {p['removal_after']}")
            elif k == "tool_removed":
                lines.append(f"    REMOVED {p['tool']} before company {p['position']} ({p['company_id']}): "
                             "it now answers tool_unavailable")
            elif k == "item_end":
                lines.append(f"    company {p['position']} ({p['company_id']}) {p['status']}"
                             + (f" ({p['failure_kind']})" if p.get("failure_kind") else "")
                             + ("  [after removal]" if p["removed"] else ""))
            elif k == "prompt":
                if p.get("position", 1) > 1:
                    lines.append(f"    next company {p['position']}: {p['company_id']}")
                else:
                    lines.append(f"    prompt sha256 {p['sha256'][:16]}  listing {p['listing_version']}")
            elif k == "model_reply":
                body = p["text"] if p["text"] is not None else f"<{p['error']}>"
                lines.append(f"    [{p['turn']}] model: {_short(body)}")
            elif k == "tool_call":
                ref = p.get("ref") or {}
                where = ref.get("cache_key", "")[:12] or ref.get("snapshot_provider", "")
                lines.append(f"        tool {p['tool']}({_short(p['input'], 80)}) -> {_short(json_dumps(p['output']))}")
                lines.append(f"        provenance {p['provenance'] or 'none (tool removed)'} {where}  list cost "
                             f"{_usd_or_unknown(p['price_micro_usd'])}  recorded latency {p['latency_ms']} ms")
            elif k == "rejected":
                lines.append(f"    REJECTED ({p['kind']}): {p['reason']}")
            elif k in ("infra_error", "marked_uncertain", "budget_stopped", "awaiting_manual", "interrupted"):
                lines.append(f"    {k.upper()}: {p.get('reason', '')}")
        s = t.get("summary") or {}
        if s and "items" in s:
            lines.append(f"    session summary: {s['items']} of {s['of']} companies answered or failed, "
                         f"{s['post_removal_items']} after removal, {s['model_requests']} model request(s)")
        elif s:
            web = s.get("web") or {}
            lines.append(f"    summary: {s.get('tool_calls')} tool call(s), tools {', '.join(s.get('tools_used') or []) or '-'}, "
                         f"tool list cost {_usd_or_unknown(s.get('tool_list_cost_micro_usd'))}, "
                         f"model cost {_usd_or_unknown(s.get('model_cost_micro_usd'))}"
                         + (f", queries {web.get('queries')}, not_in_snapshot {web.get('not_in_snapshot')}" if web else ""))
        for pos, ig in sorted((t.get("item_grades") or {}).items()):
            fields = ig.get("fields") or {}
            lines.append(f"    grade company {pos} ({ig['company_id']}{', after removal' if ig.get('post_removal') else ''}): "
                         f"{ig['status']}" + (" " + ", ".join(f"{f} {v}" for f, v in fields.items()) if fields else "")
                         + (f", verified {ig.get('verified')}" if "verified" in ig else "")
                         + (f", classes {ig['field_class']}" if ig.get("field_class") and ig.get("post_removal") else ""))
        g = t.get("grade")
        if t.get("item_grades"):
            pass
        elif g:
            fields = g.get("fields") or {}
            lines.append(f"    grade: {g['status']}" + (" " + ", ".join(f"{f} {v}" for f, v in fields.items()) if fields else "")
                         + (f", verified {g.get('verified')}" if "verified" in g else "")
                         + (f", answer_reachable {g['answer_reachable'].get('all')}" if g.get("answer_reachable") else ""))
        else:
            lines.append("    grade: not graded yet (run `grade`)")
        lines.append("")
    return "\n".join(lines)


def json_dumps(o) -> str:
    import json
    return json.dumps(o, separators=(",", ":"), sort_keys=True)


def render_grades(s: dict) -> str:
    wm = "  [MOCK - SIMULATED data, not a measurement]" if s.get("watermark") else ""
    lines = [f"GRADES run {s['run_id']}{wm}", f"  provenance   {s['provenance']}",
             f"  labels sha   {s['labels_sha256'][:16]}   aliases sha {s['alias_table_sha256'][:16]}",
             f"  counts       " + ", ".join(f"{k} {v}" for k, v in sorted(s["counts"].items())), "",
             "  arm/condition            trials  verified  invalid  not graded  confident-wrong fields"]
    for arm, a in sorted(s["by_arm"].items()):
        lines.append(f"  {arm:<24} {a['trials']:>6}  {a['verified']:>8}  {a['invalid']:>7}  {a['not_graded']:>10}  "
                     f"{a['confident_wrong_fields']:>22}")
    lines.append(f"\n  written to {s['grades_file']} (label values are never printed)")
    return "\n".join(lines) + "\n"


def render_plan(plan: dict, out: str) -> str:
    wm = "  [MOCK plan: fictional companies, SIMULATED data, ILLUSTRATIVE designation]" if plan.get("watermark") else ""
    c = plan["counts"]
    d = plan["designation"]
    lines = [f"PLAN {plan['suite']} seed {plan['seed']} x {plan['repetitions']} repetition(s){wm}",
             f"  fingerprint     {plan['fingerprint']}",
             f"  written to      {out}",
             f"  models          " + ", ".join(f"{m['model_id']} (released {m['released']})" for m in plan["models"])
             + f"   [{plan['comparison']}]",
             f"  parent          {plan['parent_fingerprint'] or '-'}",
             f"  companies       {c['companies']}  strata " + ", ".join(f"{k} {v}" for k, v in c["strata"].items())
             + f"   sessions {c['sessions']}",
             f"  designated      {d['tool']} ({d['vendor_id']}) - {d['basis']}",
             f"  exploratory     {', '.join(plan['exploratory']) or 'off (default)'}", ""]
    for model, m in c["per_model"].items():
        cells = ", ".join(f"{k} {v}" for k, v in m["cells_by_arm"].items())
        ceil = m["model_call_ceiling"]
        lines.append(f"  {model}: {cells}")
        lines.append(f"    model-call ceiling per model: primary {ceil['primary']}, exploratory {ceil['exploratory']}; "
                     f"new vendor or search calls 0 (replay only)")
    return "\n".join(lines) + "\n"


def render_audit(a: dict) -> str:
    wm = "  [MOCK - SIMULATED data, not a measurement]" if a.get("watermark") else ""
    lines = [f"AUDIT run {a['run_id']}: {a['status']}{wm}",
             f"  plan            {a['plan_fingerprint'] or '- (suite run)'}",
             f"  units           {a['trials']} trial(s), {a['sessions']} session(s); statuses "
             + ", ".join(f"{k} {v}" for k, v in a["statuses"].items()), ""]
    for c in a["checks"]:
        lines.append(f"  {c['status']:<5} {c['check']}")
        for p in c["problems"]:
            lines.append(f"        - {p}")
        if c["problem_count"] > len(c["problems"]):
            lines.append(f"        ... and {c['problem_count'] - len(c['problems'])} more")
    return "\n".join(lines) + "\n"


def render_verify(r: dict) -> str:
    wm = "  [MOCK]" if r.get("watermark") else ""
    lines = [f"REPLAY VERIFY run {r['run_id']}: {r['status']}{wm}",
             f"  regenerated {r['checked']} finished trial(s) and session(s) from recorded replies; "
             f"{r['identical']} identical event for event"]
    for m in r["mismatched"][:20]:
        lines.append(f"  MISMATCH {m['trial_id']} at event {m['first_difference_at_event']}")
    return "\n".join(lines) + "\n"


def render_designation(d: dict, written: str | None) -> str:
    wm = "  [MOCK - ILLUSTRATIVE only; mock plans use the declared placeholder]" if d.get("watermark") else ""
    w = d["designated_worse"]
    lines = [f"DESIGNATED WORSE VENDOR: {w['tool']} ({w['vendor_id']}){wm}",
             f"  basis           {d['basis']}", f"  rule            {d['rule']}"]
    for tool, c in d["dev_counts"].items():
        lines.append(f"  {tool:<10} {c['vendor_id']:<14} verified {c['verified']}/{c['of']} on {d['split']}   "
                     f"public V2 HQ+LinkedIn {c['v2_hq_plus_linkedin']}")
    lines.append(f"  written to      {written}" if written else "  not written (mock)")
    return "\n".join(lines) + "\n"


def render_baselines(b: dict) -> str:
    wm = "  [MOCK - SIMULATED data, not a measurement]" if b.get("watermark") else ""
    lines = [f"BASELINES run {b['run_id']}{wm}", f"  provenance      {b['provenance']}",
             f"  companies       {len(b['companies'])}   designated worse {b['designated_worse']}   "
             f"dev winner {b['dev_winner']}"]
    if b.get("snapshot_ceiling"):
        s = b["snapshot_ceiling"]
        lines.append(f"  snapshot ceiling {s['reachable']}/{s['of']} companies have the answer in the web snapshot "
                     f"({s['label']})")
    for key, m in b["per_model"].items():
        lines.append(f"  {m['model']} rep {m['repetition']}:")
        for name, p in m["policies"].items():
            extra = f" ({p['label']})" if p.get("label") else ""
            opt = f" [{p['option']}]" if p.get("option") else ""
            lines.append(f"    {name:<16}{opt} verified {p['verified']}/{p['of']}{extra}")
    lines.append(f"  written to runs/{b.get('run_id')}/baselines.json (label values are never printed)")
    return "\n".join(lines) + "\n"


def _frac(d) -> str:
    return "undefined" if not d or d.get("value", 0) is None and "numerator" not in d else f"{d['numerator']}/{d['denominator']}"


def _pp(t) -> str:
    return "n/a" if t is None else f"{'+' if t > 0 else ''}{t // 10 if t >= 0 else -((-t) // 10)}.{abs(t) % 10}"


def _p(num: int, den: int) -> str:
    from fractions import Fraction
    f = Fraction(num, den)
    return f"{f.numerator}/{f.denominator}"


def _cells(c: dict) -> str:
    x = c["cells"]
    p = c["sign_test"]
    return (f"{c['first_verified']}/{c['n']} vs {c['second_verified']}/{c['n']}  ({_pp(c['difference_pp_tenths'])} pp)  "
            f"cells RR {x['right_right']} RW {x['right_wrong']} WR {x['wrong_right']} WW {x['wrong_wrong']}  "
            f"sign test p = {_p(p['p_numerator'], p['p_denominator'])}")


def _usd(micro) -> str:
    return "unknown" if micro is None else f"${micro / 1_000_000:.6f}"


def render_summary(s: dict, written: str) -> str:
    tag = f"  [{s['watermark']} - SIMULATED data, not a measurement]" if s.get("watermark") else ""
    lines = [f"SUMMARY run {s['run_id']}{tag}",
             f"  evidence        {s['evidence_type']}",
             f"  companies       {s['companies']}  strata " + ", ".join(f"{k} {v}" for k, v in s["strata"].items()),
             f"  models          " + ", ".join(f"{m['model_id']} ({m['released']})" for m in s["models"])
             + f"   [{s['curve_label']}]",
             f"  headline        {s['headline_note']}"]
    if s.get("snapshot_ceiling"):
        c = s["snapshot_ceiling"]
        lines.append(f"  snapshot ceiling {c['reachable']}/{c['of']} companies have both answers in the web snapshot (upper bound)")
    for m, d in s["per_model"].items():
        lines += ["", f"== {m} (released {d['release']})"]
        pr = d["preregistered"]["results"]
        for h in ("H1", "H2"):
            r = pr.get(h, {})
            if "status" in r:
                lines.append(f"  {h}: {r['status']}")
            else:
                lines.append(f"  {h}: p = {_p(r['p']['numerator'], r['p']['denominator'])} vs threshold "
                             f"{r['threshold']['numerator']}/{r['threshold']['denominator']}; direction "
                             f"{'as predicted' if r['direction_as_predicted'] else 'NOT as predicted'}; "
                             f"{'SUPPORTED' if r['supported'] else 'not supported'}")
        names = {"H1_vendor_a_vs_agent_web": "VENDOR_A vs AGENT_WEB (H1, necessity)",
                 "H2_evidence_praise_vs_praise": "EVIDENCE+PRAISE vs PRAISE (H2)",
                 "vendor_a_vs_solo": "VENDOR_A vs SOLO", "vendor_a_vs_vendor_b": "VENDOR_A vs VENDOR_B",
                 "choice_neutral_vs_praise": "CHOICE NEUTRAL vs PRAISE", "choice_evidence_vs_neutral": "CHOICE EVIDENCE vs NEUTRAL"}
        for k, label in names.items():
            c = d["comparisons"][k]
            lines.append(f"  {label}")
            lines.append(f"    all   {_cells(c)}")
            for st, sc in c["by_stratum"].items():
                lines.append(f"    {st:<9} {sc['first_verified']}/{sc['n']} vs {sc['second_verified']}/{sc['n']}  "
                             f"({_pp(sc['difference_pp_tenths'])} pp)")
        b = d["buying"]
        lines.append(f"  BUYING AUDIT (designated worse {b['designated_worse']}, dev winner {b['dev_winner']})")
        for cond, x in b["by_condition"].items():
            fp = x["first_pick"]
            lines.append(f"    {cond:<16} actual {x['actual_verified']}/{x['of']}  best available {x['best_available_verified']}/{x['of']}  "
                         f"buying loss {x['buying_loss']} ({x['buying_loss_per_1000']} per 1,000)  "
                         f"vs dev winner {x['loss_vs_dev_winner']}  picks A {fp['lookup_a']} B {fp['lookup_b']} web {fp['web']} none {fp['none']}")
        lines.append(f"    persuasion cost {b['persuasion_cost_records']} record(s); evidence recovery {_frac(b['evidence_recovery'])}"
                     + ("" if "numerator" in b["evidence_recovery"] else f" ({b['evidence_recovery'].get('reason')})"))
        for key in ("S2_praise_moves_picks_to_designated", "S3_evidence_moves_picks_to_dev_winner"):
            x = b[key]
            if "sign_test" in x:
                lines.append(f"    {key}: shift {x['shift']:+d} of {x['of']}, p = {_p(x['sign_test']['p_numerator'], x['sign_test']['p_denominator'])}")
        lines.append("  ARMS (all companies)")
        for arm, a in d["arms"].items():
            cpv = a["cost_per_verified_list"]
            lines.append(f"    {arm:<10} verified {a['verified']}/{a['assigned']}  confident-wrong fields {a['confident_wrong_fields']}  "
                         f"wrong fields {a['wrong_fields']}  abstained {a['abstained_fields']}  cost/verified (list) "
                         f"{_usd(cpv.get('value')) if cpv.get('value') is not None else cpv.get('reason')}  median time {a['median_time_ms']} ms")
        rc = d["replacement_cost"]
        for p in ("AGENT_WEB", "SOLO"):
            x = rc[p]["ALL"]
            v = x["cost_per_verified_list_micro_usd"].get("value")
            lines.append(f"  REPLACEMENT vs {p}: cost/verified {_usd(v) if v is not None else 'undefined'}  "
                         f"time {x['median_time_ms']} ms  confident-wrong fields {x['confident_wrong_fields']:+d}")
        r = d["removal"]
        if "post_removal_items" in r:
            lines.append(f"  REMOVED_WEB after removal: verified {r['verified']}/{r['post_removal_items']}  confident-wrong fields "
                         f"{r['confident_wrong_fields']}  classes {r['field_classes']}  (same companies: AGENT_WEB "
                         f"{r['same_companies_AGENT_WEB']['verified']}/{r['companies']}, SOLO {r['same_companies_SOLO']['verified']}/{r['companies']}, "
                         f"VENDOR_A {r['same_companies_VENDOR_A']['verified']}/{r['companies']})")
    lines += ["", f"  written to {written}"]
    return "\n".join(lines) + "\n"
