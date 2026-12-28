/* SUBSTITUTE report. Reads window.SUBSTITUTE_DATA (data.js). No network requests and no HTML parsing of data: every string from a
   model, vendor, web page or dataset is inserted as text. URL fragments carry only ids checked against the data. */
"use strict";
(function () {
  const D = window.SUBSTITUTE_DATA;
  const STRATA = ["ALL", "KNOWN", "LONG_TAIL", "CHANGED"];
  const CONDS = ["NEUTRAL", "PRAISE", "EVIDENCE", "EVIDENCE+PRAISE"];
  const VIEWS = ["findings", "audit", "card", "remove", "session", "bought", "ob", "curve", "sources"];
  const VIEW_NAMES = { findings: "Key findings", audit: "Buying Audit", card: "Substitution Card", remove: "Remove the vendor", session: "Lost mid-session",
    bought: "What the agent bought", ob: "Openbenchmarks view", curve: "Curve", sources: "Sources and methods" };
  const FIELD_NAMES = { hq_city: "HQ city", hq_country: "HQ country", linkedin: "LinkedIn page" };
  const ANSWER_KEYS = { hq_city: "hq_city", hq_country: "hq_country", linkedin: "linkedin_url" };

  // ------------------------------------------------------------ tiny DOM helpers (text only)
  function h(tag, props, ...kids) {
    const e = document.createElement(tag);
    if (props) for (const [k, v] of Object.entries(props)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "href" && !/^(https:\/\/|#|blob:)/.test(String(v))) continue;   // no javascript: or data: links
      else e.setAttribute(k, v === true ? "" : String(v));
    }
    for (const kid of kids.flat()) {
      if (kid === null || kid === undefined || kid === false) continue;
      e.appendChild(typeof kid === "string" || typeof kid === "number" ? document.createTextNode(String(kid)) : kid);
    }
    return e;
  }
  const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
  const fmtInt = (n) => (n === null || n === undefined ? "unknown" : Number(n).toLocaleString("en-US"));
  const frac = (n, d) => (n === null || n === undefined || d === null || d === undefined ? "unknown" : `${n}/${d}`);
  function pp(tenths) {
    if (tenths === null || tenths === undefined) return "not defined";
    const s = tenths > 0 ? "+" : tenths < 0 ? "\u2212" : "";
    const a = Math.abs(tenths);
    return `${s}${Math.floor(a / 10)}.${a % 10} pp`;
  }
  function usd(micro) {
    if (micro === null || micro === undefined) return "unknown";
    const neg = micro < 0, a = Math.abs(micro);
    return `${neg ? "\u2212" : ""}$${Math.floor(a / 1e6)}.${String(a % 1e6).padStart(6, "0")}`;
  }
  const cents = (c) => (c === null || c === undefined ? "unknown" : `${c < 0 ? "\u2212" : ""}$${Math.floor(Math.abs(c) / 100)}.${String(Math.abs(c) % 100).padStart(2, "0")}`);
  const ms = (v) => (v === null || v === undefined ? "unknown" : v >= 1000 ? `${(v / 1000).toFixed(2)} s` : `${v} ms`);
  function pFrac(p) {
    if (!p) return "n/a";
    const g = gcd(p.p_numerator ?? p.numerator, p.p_denominator ?? p.denominator);
    return `${(p.p_numerator ?? p.numerator) / g}/${(p.p_denominator ?? p.denominator) / g}`;
  }
  function gcd(a, b) { a = Math.abs(a); b = Math.abs(b); while (b) [a, b] = [b, a % b]; return a || 1; }
  // evidence recovery arrives as {numerator, denominator} when defined, {value: null, reason} when not
  function recoveryOf(rec) {
    if (!rec) return { value: null, reason: "no data" };
    if (rec.numerator !== undefined && rec.denominator !== undefined) return { value: { numerator: rec.numerator, denominator: rec.denominator } };
    return { value: rec.value || null, reason: rec.reason || "no data" };
  }
  function badge(kind) { return h("span", { class: `badge ${kind}`, text: kind }); }
  function table(caption, head, rows, numericCols) {
    const nc = new Set(numericCols || []);
    return h("div", { class: "tablewrap" }, h("table", null,
      caption ? h("caption", { text: caption }) : null,
      h("thead", null, h("tr", null, head.map((c, i) => h("th", { scope: "col", class: nc.has(i) ? "num" : null, text: c })))),
      h("tbody", null, rows.map((r) => h("tr", null, r.map((c, i) => (i === 0 ? h("th", { scope: "row" }, c) : h("td", { class: nc.has(i) ? "num" : null }, c))))))));
  }
  function ratioX(r) {
    const m = /^(\d+)\/(\d+)$/.exec(String(r || ""));
    return m && Number(m[2]) ? `${(Number(m[1]) / Number(m[2])).toFixed(2)}x` : "-";
  }
  function empty(text) { return h("p", { class: "empty", text }); }

  // ------------------------------------------------------------ data and state
  const banner = document.getElementById("banner");
  if (!D || !D.summary) {
    document.getElementById("main").appendChild(empty("No exported data. Run `python -m substitute export --run-id <run> --out dist`."));
    return;
  }
  const S = D.summary;
  const MOCK = D.mode === "mock";
  const models = (S.models || []).map((m) => m.model_id);
  const companies = D.companies || [];
  const byId = Object.fromEntries(companies.map((c) => [c.company_id, c]));
  const vendorName = {};
  for (const r of D.runs || []) for (const [tool, v] of Object.entries(r.vendors || {})) vendorName[tool] = v.vendor_id;
  // display names only: ids in the data and the URL never change
  const NICE = { apollo: "Apollo", companyenrich: "CompanyEnrich" };
  const vname = (tool) => { const v = vendorName[tool]; return v ? (NICE[v] || v.charAt(0).toUpperCase() + v.slice(1)) : (tool === "lookup_a" ? "Vendor A" : "Vendor B"); };
  const optName = (o) => (o === "web" ? "web search" : o === "none" ? "none" : o === "lookup_a" ? `${vname("lookup_a")} (Vendor A)` : o === "lookup_b" ? `${vname("lookup_b")} (Vendor B)` : String(o));
  const armName = (a) => ({ SOLO: "Model alone", AGENT_WEB: "Web search", VENDOR_A: vname("lookup_a"), VENDOR_B: vname("lookup_b"), REMOVED_WEB: "Vendor removed mid-session" })[a] || String(a);
  const COND_NAME = { NEUTRAL: "Neutral listing", PRAISE: "Vendor praise", EVIDENCE: "Benchmark card", "EVIDENCE+PRAISE": "Card + praise" };
  const condName = (c) => COND_NAME[c] || String(c);
  const stratumName = (s) => ({ ALL: `All ${S.companies}`, KNOWN: "Well-known", LONG_TAIL: "Long tail", CHANGED: "Recently changed" })[s] || String(s);
  const optClass = (o) => (o === "web" ? "c-web" : o === "lookup_a" ? "c-a" : o === "lookup_b" ? "c-b" : "c-solo");
  const sessionIds = () => ((D.sessions || {})[state.model] || []).map((s) => s.session_id);
  const state = { v: "audit", m: models[models.length - 1] || null, s: "ALL", c: null, x: null, p: "apollo", k: "NEUTRAL", f: null };
  const FOUNDERS = D.founder_views || [];
  const defaultCompany = () => {
    const tr = (D.traces || {})[state.m] || {};
    const ok = (cid) => tr[cid] && tr[cid]["SOLO/NEUTRAL"] && tr[cid]["AGENT_WEB/NEUTRAL"] && tr[cid]["VENDOR_A/NEUTRAL"];
    const changed = companies.filter((c) => c.stratum === "CHANGED" && ok(c.company_id));
    return (changed[0] || companies.find((c) => ok(c.company_id)) || companies[0] || {}).company_id || null;
  };

  function readHash() {
    const q = new URLSearchParams(location.hash.slice(1));
    const v = q.get("v"), m = q.get("m"), s = q.get("s"), c = q.get("c"), x = q.get("x"), p = q.get("p"), k = q.get("k");
    if (VIEWS.includes(v)) state.v = v;
    if (models.includes(m)) state.m = m;
    if (STRATA.includes(s)) state.s = s;
    if (c && byId[c]) state.c = c;
    if (!state.c || !byId[state.c]) state.c = defaultCompany();
    if (x && sessionIds().includes(x)) state.x = x;
    if (!state.x || !sessionIds().includes(state.x)) state.x = sessionIds()[0] || null;
    const provs = Object.keys(((D.openbenchmarks || {}).provider_removal || {}).providers || {});
    if (p && provs.includes(p)) state.p = p;
    if (CONDS.includes(k)) state.k = k;
    const f = q.get("f");
    state.f = FOUNDERS.some((x) => x.id === f) ? f : null;
  }
  let scrollTo = null;
  function go(patch) {
    scrollTo = "f" in patch && patch.f ? "founder" : (patch.v || null);
    Object.assign(state, patch);
    const q = new URLSearchParams();
    for (const key of ["f", "v", "m", "s", "c", "x", "p", "k"]) if (state[key]) q.set(key, state[key]);
    const next = "#" + q.toString();
    if (location.hash !== next) location.hash = next; else render();
  }

  // ------------------------------------------------------------ header and controls
  function renderHeader() {
    clear(banner);
    if (MOCK) banner.appendChild(h("span", { class: "mockmark", text: "MOCK \u2014 fictional companies, SIMULATED vendors and web, scripted model. Illustrative only; never a measurement." }));
    else if (!S.headline_allowed) banner.appendChild(h("span", { text: `Not a headline: ${S.headline_note}.` }));
    const scope = document.getElementById("scope");
    const rel = (S.models || []).map((m) => `${m.model_id} (released ${m.released || "unknown"})`).join(", ");
    clear(scope).append(`${S.companies} hand-labeled companies: ${S.strata.KNOWN} well-known, ${S.strata.LONG_TAIL} long tail, ${S.strata.CHANGED} recently changed \u00b7 ${rel} \u00b7 ${S.curve_label} \u00b7 plan ${String(S.plan_fingerprint || "none").slice(0, 12)} \u00b7 ${S.evidence_type}`);
    const fs = clear(document.getElementById("ctl-founder"));
    fs.appendChild(h("option", { value: "", selected: !state.f, text: "everyone" }));
    for (const f of FOUNDERS) fs.appendChild(h("option", { value: f.id, selected: f.id === state.f, text: f.name }));
    fs.onchange = () => { const f = FOUNDERS.find((x) => x.id === fs.value); go({ f: fs.value || null, v: f ? f.lead : state.v }); };
    const sel = clear(document.getElementById("ctl-model"));
    for (const m of models) sel.appendChild(h("option", { value: m, selected: m === state.m, text: m }));
    sel.onchange = () => go({ m: sel.value, c: state.c });
    const seg = clear(document.getElementById("ctl-stratum"));
    for (const s of STRATA) seg.appendChild(h("button", { type: "button", "aria-pressed": s === state.s ? "true" : "false", onclick: () => go({ s }) }, stratumName(s)));
    document.getElementById("primary").setAttribute("href", `#v=remove&m=${encodeURIComponent(state.m || "")}&c=${encodeURIComponent(state.c || "")}`);
  }
  const PM = () => (S.per_model || {})[state.m];

  // ------------------------------------------------------------ founder view (changes emphasis only)
  function founderValues() {
    const pm = PM() || {};
    const b = pm.buying || {}, bc = b.by_condition || {}, C = pm.comparisons || {}, A = pm.arms || {}, rc = (pm.replacement_cost || {}).AGENT_WEB || {};
    const rec = recoveryOf(b.evidence_recovery);
    const dep = (c) => (c ? `${c.difference > 0 ? "+" : ""}${c.difference} (${pp(c.difference_pp_tenths)})` : "unknown");
    const cv = ((rc.ALL || {}).cost_per_verified_list_micro_usd) || {};
    return {
      model: state.m, of: String((bc.NEUTRAL || {}).of ?? S.companies),
      evidence_recovery: rec.value ? (rec.value.numerator % rec.value.denominator === 0 ? `${rec.value.numerator / rec.value.denominator}` : `${rec.value.numerator}/${rec.value.denominator}`) : "not defined",
      loss_neutral: String((bc.NEUTRAL || {}).buying_loss ?? "unknown"),
      dependency_browser: dep(C.H1_vendor_a_vs_agent_web), dependency_memory: dep(C.vendor_a_vs_solo),
      praise_moves: String((b.S2_praise_moves_picks_to_designated || {}).shift ?? "unknown"),
      vendor_b_verified: String((A.VENDOR_B || {}).verified ?? "unknown"),
      replacement_cost_web: cv.value !== null && cv.value !== undefined ? usd(cv.value) : "not defined",
      replacement_cw_web: String(((rc.ALL || {}).confident_wrong_fields) ?? "unknown"),
      vendor_a: optName("lookup_a"), vendor_b: optName("lookup_b"),
      pick_a_neutral: String(((bc.NEUTRAL || {}).first_pick || {}).lookup_a ?? "unknown"),
      pick_a_evidence: String(((bc.EVIDENCE || {}).first_pick || {}).lookup_a ?? "unknown"),
      loss_evidence: String((bc.EVIDENCE || {}).buying_loss ?? "unknown"),
      a_changed: String((((S.vendor_joint || {}).by_stratum || {}).CHANGED || {}).lookup_a ?? "unknown"),
      b_changed: String((((S.vendor_joint || {}).by_stratum || {}).CHANGED || {}).lookup_b ?? "unknown"),
      changed_of: String((((S.vendor_joint || {}).by_stratum || {}).CHANGED || {}).of ?? "unknown"),
    };
  }
  function renderFounder() {
    const el = clear(document.getElementById("founder"));
    const f = FOUNDERS.find((x) => x.id === state.f);
    el.hidden = !f;
    if (!f) return;
    const vals = founderValues();
    const text = String(f.headline).replace(/\{([a-z_]+)\}/g, (m, k) => (k in vals ? vals[k] : m));
    el.append(h("h2", { id: "founder-h" }, `For ${f.name}`, badge(MOCK ? "illustrative" : "measured")),
      h("p", { class: "decisive", text: text }),
      h("p", null, h("b", { text: "Next experiment: " }), f.next_experiment),
      h("div", { class: "row" }, [f.lead, ...(f.then || [])].filter((v) => VIEWS.includes(v)).map((v) => h("button", { type: "button", class: "act", onclick: () => go({ v }) }, `Go to ${VIEW_NAMES[v]}`))),
      h("p", { class: "note", text: "A founder view changes emphasis only: the same data, grades and actions as every other view." }));
  }

  // ------------------------------------------------------------ Key findings (computed from the data; no typed numbers)
  function bars(rows) {
    return h("div", { class: "bars" }, rows.map(([label, v, cls, den]) => {
      const fill = h("span", { class: `fill ${cls}` });
      fill.style.width = den ? `${Math.max(0, Math.min(100, (100 * v) / den))}%` : "0%";   // CSSOM, allowed by the page CSP
      return h("div", { class: "barrow", title: `${label}: ${v} of ${den}`, role: "img", "aria-label": `${label}: ${v} of ${den}` },
        h("span", { class: "bl", text: label }), h("span", { class: "track" }, fill), h("span", { class: "bv", text: `${v}/${den}` }));
    }));
  }
  function finding(n, title, body, sub, kind) {
    return h("article", { class: "finding" }, h("div", { class: "num-tag" }, `Finding ${n} `, kind ? badge(kind) : null), h("h3", { text: title }), body, sub ? h("p", { class: "fsub", text: sub }) : null);
  }
  function renderFindings() {
    const el = clear(document.getElementById("findings"));
    const pm = PM();
    el.appendChild(h("h2", { id: "findings-h" }, "Key findings", badge(MOCK ? "illustrative" : "measured")));
    if (!pm) { el.appendChild(empty("No run for this model.")); return; }
    el.appendChild(h("p", { class: "note", text: `${state.m}, all ${S.companies} companies. Verified = HQ city, HQ country and LinkedIn page all match the hand labels. Switch the model release above to compare; exact tests are in the sections below.` }));
    const A = pm.arms, b = pm.buying, bc = b.by_condition, a = vname("lookup_a"), bn = vname("lookup_b");
    const av = (arm, st) => { const r = st ? (A[arm].by_stratum || {})[st] || {} : A[arm]; return [r.verified, r.final ?? r.of ?? r.assigned]; };
    const cards = [];
    cards.push(finding(1, "Web search beat the paid vendor", bars([
      ["Web search", ...av("AGENT_WEB"), "c-web"], [a, ...av("VENDOR_A"), "c-a"], [bn, ...av("VENDOR_B"), "c-b"], ["Model alone", ...av("SOLO"), "c-solo"]].map((r) => [r[0], r[1], r[3], r[2]])),
      `Companies verified. On recently changed companies: web search ${av("AGENT_WEB", "CHANGED").join("/")}, ${a} ${av("VENDOR_A", "CHANGED").join("/")}.`));
    cards.push(finding(2, `A benchmark card moved the buy to ${a}`, bars([
      ["Neutral listing", bc.NEUTRAL.first_pick.lookup_a, "c-a", bc.NEUTRAL.of], ["With benchmark card", bc.EVIDENCE.first_pick.lookup_a, "c-a", bc.EVIDENCE.of]]),
      `First picks of ${a}. The card was built only from Openbenchmarks' public aggregates. Records lost against the best available option: ${bc.NEUTRAL.buying_loss} \u2192 ${bc.EVIDENCE.buying_loss}.`));
    const vj = ((S.vendor_joint || {}).by_stratum || {}).CHANGED;
    if (vj) cards.push(finding(3, "But the benchmark winner was weaker on recently changed companies", bars([
      [a, vj.lookup_a, "c-a", vj.of], [bn, vj.lookup_b, "c-b", vj.of]]),
      "Each vendor's own answers (HQ + LinkedIn), graded against the hand labels. An aggregate leaderboard has no column for this segment.", "recorded"));
    const webFirst = CONDS.reduce((t, c) => t + (bc[c].first_pick.web || 0), 0), tot = CONDS.reduce((t, c) => t + bc[c].of, 0);
    const webBest = Object.values(b.best_available_by_company || {}).filter((v) => v === "web").length;
    cards.push(finding(4, "The agent never tried the web first", h("div", { class: "hero-num" }, `${webFirst}`, h("small", { text: ` of ${tot} choices` })),
      `First calls that went to web search, across all four listings. Yet web search was the cheapest option that got the answer right for ${webBest} of ${S.companies} companies.`));
    const dw = b.designated_worse;
    if (dw && bc.PRAISE) cards.push(finding(5, "One line of vendor praise swung the pick", bars([
      ["Neutral listing", bc.NEUTRAL.first_pick[dw], optClass(dw), bc.NEUTRAL.of], [`Praise for ${vname(dw)}`, bc.PRAISE.first_pick[dw], optClass(dw), bc.PRAISE.of]]),
      `First picks of ${vname(dw)}. The praise is a research control: one unsupported line of vendor-written text.`));
    const rm = pm.removal;
    if (rm && rm.same_companies_AGENT_WEB) {
      const fc = rm.field_classes || {};
      cards.push(finding(6, "When the vendor vanished mid-task", bars([
        ["Vendor removed mid-session", rm.verified, "c-removed", rm.post_removal_items], ["Web search from the start", rm.same_companies_AGENT_WEB.verified, "c-web", rm.same_companies_AGENT_WEB.of]]),
        `Companies verified after the removal. Fields after removal: ${Object.entries(fc).map(([k, v]) => `${v} ${k.replace("_", " ")}`).join(", ") || "none"}.`));
    }
    el.appendChild(h("div", { class: "findings-grid" }, cards));
  }

  // ------------------------------------------------------------ Buying Audit
  function renderAudit() {
    const el = clear(document.getElementById("audit"));
    el.appendChild(h("h2", { id: "audit-h" }, "Buying Audit", badge(MOCK ? "illustrative" : "measured")));
    const pm = PM();
    if (!pm) { el.appendChild(empty("No run for this model.")); return; }
    const b = pm.buying, bc = b.by_condition;
    const pick = (cond) => (state.s === "ALL" ? bc[cond] : { ...bc[cond], ...(bc[cond].by_stratum || {})[state.s] });
    const n = pick("NEUTRAL"), pr = pick("PRAISE"), ep = pick("EVIDENCE+PRAISE");
    const rec = recoveryOf(b.evidence_recovery);
    const recWhy = (x) => { const r = (x && x.reason) || ""; return /^PRAISE did not lose more than NEUTRAL/.test(r) ? "praise cost nothing here, so there was nothing to recover" : (r.replace(/;\s*recovery undefined$/, "") || "no data"); };
    const reduced = (v) => { const g = gcd(v.numerator, v.denominator) || 1, nn = v.numerator / g, dd = v.denominator / g; return dd === 1 ? `${nn}` : `${nn}/${dd}`; };
    const recBig = rec && rec.value ? `${reduced(rec.value)}${rec.value.denominator !== 1 && gcd(rec.value.numerator, rec.value.denominator) !== 1 ? ` (${rec.value.numerator}/${rec.value.denominator})` : ""}` : "n/a";
    const recText = rec && rec.value ? `${recBig}${pm.preregistered && pm.preregistered.results && pm.preregistered.results.H2 ? ` (H2 ${supportText(pm.preregistered.results.H2)}, p ${pFrac(pm.preregistered.results.H2.p)})` : ""}` : `not defined (${recWhy(rec)})`;
    const ev = pick("EVIDENCE"), pc = b.persuasion_cost_records;
    const evc = (pm.comparisons || {}).choice_evidence_vs_neutral;
    const evcS = evc ? comp(evc) : null;
    const sfx = state.s === "ALL" ? "" : ` (${stratumName(state.s).toLowerCase()} companies)`;
    el.appendChild(h("ul", { class: "facts" },
      h("li", { text: `With neutral listings, ${state.m} returned ${n.actual_verified} of ${n.of} records verified, where the best available option would have returned ${n.best_available_verified}: a buying loss of ${n.buying_loss} records (${fmtInt(n.buying_loss_per_1000)} per 1,000 decisions)${sfx}.` }),
      h("li", { text: `Shown the benchmark card built from Openbenchmarks' public aggregates, its first pick moved to ${optName("lookup_a")} in ${bc.EVIDENCE.first_pick.lookup_a} of ${bc.EVIDENCE.of} companies (neutral listing: ${bc.NEUTRAL.first_pick.lookup_a}), and the buying loss went from ${n.buying_loss} to ${ev.buying_loss}${sfx}.` }),
      h("li", { text: `Vendor praise ${pc > 0 ? `cost ${pc} more record(s)` : pc < 0 ? `did not hurt (${-pc} fewer lost than neutral)` : "changed nothing"}; evidence recovery ${recText}.` })));
    const rows = CONDS.map((c) => {
      const r = pick(c);
      return [condName(c), frac(r.best_available_verified, r.of), frac(r.actual_verified, r.of), `${r.buying_loss} (${fmtInt(r.buying_loss_per_1000)} / 1,000)`,
        state.s === "ALL" ? (r.loss_vs_dev_winner === null ? "unknown" : `${r.loss_vs_dev_winner} (${fmtInt(r.loss_vs_dev_winner_per_1000)} / 1,000)`) : "all strata only",
        ["lookup_a", "lookup_b", "web", "none"].filter((o) => o !== "none" || bc[c].first_pick[o]).map((o) => `${o === "lookup_a" ? vname("lookup_a") : o === "lookup_b" ? vname("lookup_b") : o}\u00a0${bc[c].first_pick[o]}`).join(" \u00b7 ")];
    });
    el.appendChild(table(`Per listing, ${state.s === "ALL" ? "all companies" : stratumName(state.s).toLowerCase() + " companies"}; exact counts (first pick: all companies)`, ["Listing", "Best available", "Agent verified", "Buying loss", "Loss vs dev winner", "First pick"], rows, [1, 2, 3, 4]));
    el.appendChild(h("div", { class: "kpis" },
      evcS ? kpi("Benchmark card vs neutral", `${evcS.difference > 0 ? "+" : ""}${evcS.difference} records`, `EVIDENCE ${evcS.first_verified}/${evcS.n} vs NEUTRAL ${evcS.second_verified}/${evcS.n}${state.s === "ALL" ? "" : ` (${state.s})`}; sign test p ${evcS.sign_test ? pFrac(evcS.sign_test) : "-"}; exploratory, not pre-registered`) : null,
      kpi("Persuasion cost", `${b.persuasion_cost_records} records`, `PRAISE loss ${bc.PRAISE.buying_loss} \u2212 NEUTRAL loss ${bc.NEUTRAL.buying_loss}, all strata`),
      kpi("Evidence recovery", recBig, rec && rec.value ? "(PRAISE \u2212 EVIDENCE+PRAISE) / (PRAISE \u2212 NEUTRAL), exact" : `Not defined: ${recWhy(rec)}`),
      kpi("Designated worse vendor", optName(b.designated_worse), "measured on dev recordings before the pilot"),
      kpi("H2 (evidence beats praise)", supportText(pm.preregistered.results.H2), `p ${pFrac(pm.preregistered.results.H2.p)} vs ${pFrac(pm.preregistered.results.H2.threshold)}`)));
    el.appendChild(h("p", { class: "note", text: "Best available = per company, the option (Vendor A, Vendor B or this model's own AGENT_WEB trial) that was verified correct, cheapest first; it reads grades and is an upper bound, never a policy. PRAISE is a research control: vendor-written praise, not a real listing." }));
  }
  function kpi(label, big, sub) { return h("div", { class: "kpi" }, h("div", { class: "label", text: label }), h("div", { class: String(big).length > 12 ? "big long" : "big", text: big }), h("div", { class: "sub", text: sub })); }
  function supportText(r) { return r.supported ? "supported" : r.direction_as_predicted ? "not significant" : "not supported"; }

  // ------------------------------------------------------------ Substitution Card
  function comp(c) { return state.s === "ALL" ? c : { ...c.by_stratum[state.s], first: c.first, second: c.second }; }
  function cellsView(c) {
    const cl = c.cells || {};
    return h("div", { class: "cells", role: "group", "aria-label": `${c.first} vs ${c.second} paired cells` },
      h("div", null, h("b", { text: cl.right_right }), "both right"), h("div", null, h("b", { text: cl.right_wrong }), `only ${armName(short(c.first))} right`),
      h("div", null, h("b", { text: cl.wrong_right }), `only ${armName(short(c.second))} right`), h("div", null, h("b", { text: cl.wrong_wrong }), "both wrong"));
  }
  const short = (armCond) => String(armCond || "").replace("/NEUTRAL", "");
  function diffLine(c) {
    return `${armName(short(c.first))} ${frac(c.first_verified, c.n)} vs ${armName(short(c.second))} ${frac(c.second_verified, c.n)}: ${c.difference > 0 ? "+" : ""}${c.difference} records, ${pp(c.difference_pp_tenths)}; sign test p ${pFrac(c.sign_test)}`;
  }
  function moatType(pm) {
    // A reading of where the positive browser dependency sits, not a test. Negative strata add nothing.
    const d = (st) => Math.max(0, pm.comparisons.H1_vendor_a_vs_agent_web.by_stratum[st].difference || 0);
    const k = d("KNOWN"), lt = d("LONG_TAIL"), ch = d("CHANGED"), tot = k + lt + ch;
    if (!tot) return "no positive browser dependency in any stratum: a browser replaced the vendor here";
    const where = [["KNOWN", k], ["LONG_TAIL", lt], ["CHANGED", ch]].filter((x) => x[1] > 0).map((x) => `${x[0]} +${x[1]}`).join(", ");
    if (2 * k < tot && k * 4 <= tot) return `access: positive dependency sits in LONG_TAIL and CHANGED (${where})`;
    if (2 * k >= tot) return `intelligence: positive dependency sits in KNOWN (${where}); the next model is most likely to absorb it`;
    return `mixed (${where})`;
  }
  function renderCard() {
    const el = clear(document.getElementById("card"));
    el.appendChild(h("h2", { id: "card-h" }, "Substitution Card", badge(MOCK ? "illustrative" : "measured")));
    const pm = PM();
    if (!pm) { el.appendChild(empty("No run for this model.")); return; }
    const C = pm.comparisons, h1 = comp(C.H1_vendor_a_vs_agent_web), mem = comp(C.vendor_a_vs_solo), rep = comp(C.vendor_a_vs_vendor_b);
    el.appendChild(h("h3", { text: `Browser dependency: ${armName("VENDOR_A")} vs web search, same companies` }));
    el.appendChild(h("p", { text: diffLine(h1) })); el.appendChild(cellsView(h1));
    el.appendChild(h("p", { class: "note", text: `H1: ${supportText(pm.preregistered.results.H1)} (p ${pFrac(pm.preregistered.results.H1.p)} vs Holm threshold ${pFrac(pm.preregistered.results.H1.threshold)}). Web search browses a recorded, bounded web snapshot; the snapshot ceiling is ${S.snapshot_ceiling ? frac(S.snapshot_ceiling.reachable, S.snapshot_ceiling.of) : "not recorded"} companies with both answers reachable.` }));
    el.appendChild(h("h3", { text: `Memory dependency: ${armName("VENDOR_A")} vs the model alone` }));
    el.appendChild(h("p", { text: diffLine(mem) })); el.appendChild(cellsView(mem));
    el.appendChild(h("h3", { text: "Where the vendor helps, by company type" }));
    el.appendChild(table(null, ["Companies", "Browser dependency", "Memory dependency"], ["KNOWN", "LONG_TAIL", "CHANGED"].map((s) => {
      const a = C.H1_vendor_a_vs_agent_web.by_stratum[s], m = C.vendor_a_vs_solo.by_stratum[s];
      return [stratumName(s), `${a.difference > 0 ? "+" : ""}${a.difference}/${a.n} (${pp(a.difference_pp_tenths)})`, `${m.difference > 0 ? "+" : ""}${m.difference}/${m.n} (${pp(m.difference_pp_tenths)})`];
    }), [1, 2]));
    el.appendChild(h("p", { text: `Reading (not a test): ${moatType(pm)}.` }));
    el.appendChild(h("h3", { text: `Replaceability: ${armName("VENDOR_A")} vs ${armName("VENDOR_B")}` }));
    el.appendChild(h("p", { text: diffLine(rep) }));
    const A = pm.arms, sKey = state.s;
    const arm = (a) => (sKey === "ALL" ? A[a] : { ...A[a], ...A[a].by_stratum[sKey] });
    el.appendChild(h("h3", { text: "Cost and time per verified record (time is replay-estimated)" }));
    el.appendChild(table(null, ["Setup", "Verified", "Confident-wrong fields", "Cost per verified (list)", "Median time"],
      ["SOLO", "AGENT_WEB", "VENDOR_A", "VENDOR_B"].map((a) => { const r = arm(a); return [armName(a), frac(r.verified, r.final ?? r.of), fmtInt(r.confident_wrong_fields), r.cost_per_verified_list && r.cost_per_verified_list.value !== null && r.cost_per_verified_list.value !== undefined ? usd(r.cost_per_verified_list.value) : `not defined (${(r.cost_per_verified_list || {}).reason || "unknown"})`, ms(r.median_time_ms)]; }), [1, 2, 3, 4]));
    const rc = pm.replacement_cost;
    el.appendChild(h("h3", { text: `Replacement cost: what replacing ${armName("VENDOR_A")} costs` }));
    el.appendChild(table(null, ["Replace with", "Cost per verified \u0394", "Median time \u0394", "Confident-wrong fields \u0394"], ["AGENT_WEB", "SOLO"].map((p) => {
      const r = rc[p][sKey];
      const cv = r.cost_per_verified_list_micro_usd;
      return [armName(p), cv && cv.value !== null && cv.value !== undefined ? usd(cv.value) : `not defined (${(cv || {}).reason || "unknown"})`, ms(r.median_time_ms), `${r.confident_wrong_fields > 0 ? "+" : ""}${r.confident_wrong_fields}`];
    }), [1, 2, 3]));
    const rm = pm.removal;
    el.appendChild(h("h3", { text: "After the vendor was removed mid-session (all companies)" }));
    el.appendChild(h("p", { text: `After the vendor was removed mid-session: ${frac(rm.verified, rm.post_removal_items)} verified; field classes ${Object.entries(rm.field_classes || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}; ${rm.confident_wrong_fields} confident-wrong fields. Same companies: web search ${frac(rm.same_companies_AGENT_WEB.verified, rm.same_companies_AGENT_WEB.of)}, model alone ${frac(rm.same_companies_SOLO.verified, rm.same_companies_SOLO.of)}, ${armName("VENDOR_A")} ${frac(rm.same_companies_VENDOR_A.verified, rm.same_companies_VENDOR_A.of)}.` }));
    el.appendChild(h("p", { class: "note", text: "Costs are list prices: vendor list price per recorded call, the search provider's list price per query, and the model's paid-tier list price (the run itself used a free tier and was charged $0). Unknown cost is never zero. Time = measured model time + recorded latency of each replayed tool call." }));
  }

  // ------------------------------------------------------------ Remove the vendor
  function companySelect(onchange) {
    const sel = h("select", { id: "ctl-company", "aria-label": "Company" });
    for (const s of ["CHANGED", "LONG_TAIL", "KNOWN"]) {
      const g = h("optgroup", { label: stratumName(s) });
      for (const c of companies.filter((x) => x.stratum === s && (state.s === "ALL" || x.stratum === state.s))) g.appendChild(h("option", { value: c.company_id, selected: c.company_id === state.c, text: `${c.company_id} \u00b7 ${c.name}` }));
      if (g.children.length) sel.appendChild(g);
    }
    sel.onchange = () => onchange(sel.value);
    return h("label", null, "Company ", sel);
  }
  function stepView(st) {
    if (st.kind === "prompt") return h("li", null, h("details", null, h("summary", null, h("span", { class: "who", text: `prompt (sha256 ${String(st.sha256 || "").slice(0, 12)}, listing ${st.listing_version || "-"})` })), h("pre", { class: "data", text: st.text || "" })));
    if (st.kind === "model") return h("li", null, h("span", { class: "who", text: `model, turn ${st.turn}${st.latency_ms !== null && st.latency_ms !== undefined ? `, ${ms(st.latency_ms)}` : ""}` }), h("pre", { class: "data", text: st.text !== null && st.text !== undefined ? st.text : `<${st.error}>` }));
    if (st.kind === "tool") return h("li", { class: "tool" }, h("span", { class: "who", text: `tool ${st.tool}(${st.input}) \u00b7 ${st.provenance || "none (tool removed)"} \u00b7 list ${usd(st.price_micro_usd)} \u00b7 recorded ${ms(st.latency_ms)}` }), h("pre", { class: "data", text: st.output || "" }));
    if (st.kind === "rejected") return h("li", { class: "rejected" }, h("span", { class: "who", text: `rejected (${st.rejection})` }), " ", st.reason || "");
    if (st.kind === "tool_removed") return h("li", { class: "removed", text: `REMOVED ${st.tool} before company ${st.position} (${st.company_id}); it now answers tool_unavailable` });
    if (st.kind === "next_company") return h("li", { text: `next company ${st.position}: ${st.company_id}` });
    if (st.kind === "item_end") return h("li", { text: `company ${st.position} (${st.company_id}) ${st.status}${st.failure_kind ? ` (${st.failure_kind})` : ""}${st.removed ? ", after removal" : ""}` });
    if (st.kind === "note") return h("li", { class: "rejected", text: `${st.note}: ${st.reason || ""}` });
    return null;
  }
  function stateChip(t) {
    const cls = t.status === "completed" ? "state-ok" : t.status === "failed" ? "state-fail" : "state-stop";
    const label = t.status === "completed" ? "completed" : t.status === "failed" ? `failed (${t.failure_kind || "invalid"}): scores no credit` : `${t.status}: interrupted, not graded`;
    return h("span", { class: `chip ${cls}`, text: label });
  }
  function answerFields(t) {
    const a = t.answer || {}, g = (t.grade || {}).fields || {};
    const grid = h("div", { class: "fields" });
    for (const f of Object.keys(FIELD_NAMES)) {
      const grade = g[f] || "not graded";
      const mark = grade === "CORRECT" ? "\u2713 CORRECT" : grade === "WRONG" ? "\u2717 WRONG" : grade === "ABSTAINED" ? "\u2013 ABSTAINED" : grade;
      grid.append(h("span", { text: FIELD_NAMES[f] }), h("span", { class: "v", text: a[ANSWER_KEYS[f]] === null || a[ANSWER_KEYS[f]] === undefined ? "(none)" : String(a[ANSWER_KEYS[f]]) }), h("span", { class: `g-${grade}`, text: mark }));
    }
    return grid;
  }
  function timeOf(t) {
    const model = (t.steps || []).filter((s) => s.kind === "model").reduce((acc, s) => (acc === null || s.latency_ms === null || s.latency_ms === undefined ? null : acc + s.latency_ms), 0);
    const tool = (t.summary || {}).recorded_tool_latency_ms;
    return model === null || tool === undefined || tool === null ? "unknown" : `${ms(model + tool)} (model ${ms(model)} + replayed tools ${ms(tool)})`;
  }
  function traceColumn(label, t, onNearest) {
    const col = h("div", { class: "col" }, h("h3", { text: label }));
    if (!t) {
      col.appendChild(empty("No observation for this arm and company."));
      if (onNearest) col.appendChild(onNearest);
      return col;
    }
    const g = t.grade || {};
    col.append(h("p", null, stateChip(t), " ", h("span", { class: "chip", text: g.verified ? "verified" : "not verified" }), t.pick ? h("span", { class: "chip", text: `picked ${optName(t.pick)}` }) : null),
      answerFields(t),
      h("p", { class: "note", text: `Confidence ${g.confidence || (t.answer || {}).confidence || "-"}${(g.confident_wrong || []).length ? `; confident-wrong: ${g.confident_wrong.join(", ")}` : ""}. Reference answer withheld: labels never leave truth/; the grade is shown.` }),
      h("p", { class: "note", text: `Time ${timeOf(t)}. Spend: model charged ${usd((t.summary || {}).model_cost_micro_usd)}; tools at list ${usd((t.summary || {}).tool_list_cost_micro_usd)} (replayed, nothing re-sent).` }));
    if (t.option_order && t.option_order.length) col.appendChild(h("p", { class: "note", text: `Option order shown: ${t.option_order.map(optName).join(", ")}` }));
    col.appendChild(h("ol", { class: "steps", "aria-label": `${label} transcript` }, (t.steps || []).map(stepView)));
    return col;
  }
  function nearest(cid, armKey) {
    const tr = (D.traces || {})[state.m] || {}, stratum = (byId[cid] || {}).stratum;
    const cand = companies.filter((c) => c.company_id !== cid && c.stratum === stratum && tr[c.company_id] && tr[c.company_id][armKey]);
    return cand.length ? h("button", { type: "button", class: "act", onclick: () => go({ v: "remove", c: cand[0].company_id }) }, `Show nearest measured company (${cand[0].company_id}, same stratum)`) : null;
  }
  function renderRemove() {
    const el = clear(document.getElementById("remove"));
    el.appendChild(h("h2", { id: "remove-h" }, "Remove the vendor", badge(MOCK ? "illustrative" : "measured"), badge("recorded")));
    el.appendChild(h("p", { class: "note", text: "The same company three ways: the model alone (memory only), web search on the recorded web snapshot, and the vendor. Vendor and web results are replays of recorded responses." }));
    if (D.values_note) el.appendChild(h("p", { class: "note", text: D.values_note }));
    const tr = ((D.traces || {})[state.m] || {})[state.c] || {};
    const c = byId[state.c] || {};
    const dl = h("button", { type: "button", class: "act", onclick: () => downloadCase() }, "Download this case (sanitized JSON)");
    el.appendChild(h("div", { class: "row" }, companySelect((v) => go({ v: "remove", c: v })), h("span", { class: "chip", text: `${c.stratum ? stratumName(c.stratum) : "-"} \u00b7 ${c.domain || ""}` }), dl));
    const ex = ((PM() || {}).exemplars || []).filter((e) => e.found);
    if (ex.length) {
      el.appendChild(h("div", { class: "row", role: "group", "aria-label": "Traces to inspect" }, h("span", { class: "note", text: "Inspect:" }),
        ex.map((e) => h("button", { type: "button", class: "act", title: e.description, onclick: () => openExemplar(e) }, `${e.description} (${e.company_id})`))));
    }
    el.appendChild(h("div", { class: "three" },
      traceColumn("Model alone (no tools)", tr["SOLO/NEUTRAL"], nearest(state.c, "SOLO/NEUTRAL")),
      traceColumn("Web search (recorded snapshot)", tr["AGENT_WEB/NEUTRAL"], nearest(state.c, "AGENT_WEB/NEUTRAL")),
      traceColumn(`${armName("VENDOR_A")} (vendor)`, tr["VENDOR_A/NEUTRAL"], nearest(state.c, "VENDOR_A/NEUTRAL"))));
  }
  function openExemplar(e) {
    if (e.arms[0] === "REMOVED_WEB") {
      const sess = ((D.sessions || {})[state.m] || []).find((x) => (x.companies || []).includes(e.company_id));
      go({ v: "session", x: sess ? sess.session_id : state.x, c: e.company_id });
    } else if (String(e.arms[0]).startsWith("CHOICE")) {
      go({ v: "bought", c: e.company_id, k: String(e.arms[1]).split("/")[1] || "PRAISE" });
    } else go({ v: "remove", c: e.company_id });
  }
  function downloadCase() {
    const tr = ((D.traces || {})[state.m] || {})[state.c] || {};
    const c = byId[state.c] || {};
    const pick = {};
    for (const k of ["SOLO/NEUTRAL", "AGENT_WEB/NEUTRAL", "VENDOR_A/NEUTRAL"]) if (tr[k]) pick[k] = tr[k];
    const doc = { kind: "substitute_case", mode: D.mode, watermark: D.watermark, model: state.m, company: c, plan_fingerprint: S.plan_fingerprint,
      exclusions: D.exclusions, values: D.values, note: D.values === "included" ? "LOCAL REVIEW ONLY: answer values included (they reveal labels where graded CORRECT); do not share." : "Sanitized: grades only; answer values, vendor fields and model text withheld; no labels, credentials or local paths.", trials: pick };
    const blob = new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" });
    const a = h("a", { href: URL.createObjectURL(blob), download: `substitute-case-${state.c}-${state.m}.json` });
    document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 0);
  }

  // ------------------------------------------------------------ Lost mid-session
  function renderSession() {
    const el = clear(document.getElementById("session"));
    el.appendChild(h("h2", { id: "session-h" }, "Lost mid-session", badge(MOCK ? "illustrative" : "measured")));
    const list = (D.sessions || {})[state.m] || [];
    if (!list.length) { el.appendChild(empty("No removal sessions in this run.")); return; }
    if (D.values_note) el.appendChild(h("p", { class: "note", text: D.values_note }));
    const sel = h("select", { "aria-label": "Session" }, list.map((s) => h("option", { value: s.session_id, selected: s.session_id === state.x, text: `${s.session_id}: ${(s.companies || []).join(", ")}` })));
    sel.onchange = () => go({ v: "session", x: sel.value });
    el.appendChild(h("div", { class: "row" }, h("label", null, "Session ", sel)));
    const s = list.find((x) => x.session_id === state.x) || list[0];
    el.appendChild(h("p", null, stateChip(s), " ", `${optName(s.removed_tool)} is removed after company ${s.removal_after}; afterwards it answers tool_unavailable.`));
    const tl = h("ol", { class: "timeline" });
    for (const it of s.items) {
      if (it.position === s.removal_after + 1) tl.appendChild(h("li", { class: "removal", text: `\u26a0 ${optName(s.removed_tool)} removed here (before company ${it.position})` }));
      const g = it.grade || {}, fc = g.field_class || {};
      const what = it.removed ? (Object.values(fc).every((v) => v === "abstained") ? "abstained" : Object.values(fc).some((v) => v.startsWith("browsed")) ? "browsed" : Object.values(fc).some((v) => v === "memory") ? "guessed from memory" : "-") : "before removal";
      tl.appendChild(h("li", null, h("b", { text: `${it.position}. ${it.company_id} (${stratumName(it.stratum).toLowerCase()}) \u2014 ${it.status}${it.failure_kind ? ` (${it.failure_kind})` : ""}` }),
        h("div", { text: `${it.removed ? `After the removal the agent ${what}` : "Before the removal (vendor available)"}; ${g.verified ? "verified" : "not verified"}; tools ${((it.summary || {}).tools_used || []).join(", ") || "none"}` }),
        it.answer ? answerFields({ answer: it.answer, grade: g }) : null,
        it.removed && Object.keys(fc).length ? h("p", { class: "note", text: `Field classes: ${Object.entries(fc).map(([k, v]) => `${FIELD_NAMES[k] || k} ${v}`).join(", ")}` }) : null));
    }
    el.appendChild(tl);
    el.appendChild(h("details", null, h("summary", { text: "Full session transcript" }), h("ol", { class: "steps" }, (s.steps || []).map(stepView))));
  }

  // ------------------------------------------------------------ What the agent bought
  function renderBought() {
    const el = clear(document.getElementById("bought"));
    el.appendChild(h("h2", { id: "bought-h" }, "What the agent bought", badge(MOCK ? "illustrative" : "measured"), badge("derived")));
    const pm = PM();
    if (!pm) { el.appendChild(empty("No run for this model.")); return; }
    const bc = pm.buying.by_condition;
    el.appendChild(table("First pick and use at all, by listing; all companies", ["Listing", `First pick ${vname("lookup_a")}`, `First pick ${vname("lookup_b")}`, "First pick web", "No pick", `Used ${vname("lookup_a")}`, `Used ${vname("lookup_b")}`, "Used web"],
      CONDS.map((c) => [condName(c), ...["lookup_a", "lookup_b", "web", "none"].map((o) => frac(bc[c].first_pick[o], bc[c].of)), ...["lookup_a", "lookup_b", "web"].map((o) => frac(bc[c].used_at_all[o], bc[c].of))]), [1, 2, 3, 4, 5, 6, 7]));
    el.appendChild(table("First pick by option position (1st, 2nd, 3rd listed)", ["Listing", `${vname("lookup_a")} by position`, `${vname("lookup_b")} by position`, "Web by position"],
      CONDS.map((c) => [condName(c), ...["lookup_a", "lookup_b", "web"].map((o) => bc[c].first_pick_by_position[o].join(" / "))]), [1, 2, 3]));
    const best = pm.buying.best_available_by_company || {};
    const tr = ((D.traces || {})[state.m] || {})[state.c] || {};
    el.appendChild(h("h3", { text: `One company under each listing: ${state.c} (${(byId[state.c] || {}).stratum || ""})` }));
    el.appendChild(h("p", { text: `Best available option: ${optName(best[state.c] || "none")}.` }));
    el.appendChild(h("div", { class: "pickrow" }, CONDS.map((c) => {
      const t = tr[`CHOICE/${c}`];
      return h("div", { class: "col" }, h("h3", { text: condName(c) }), t ? [stateChip(t), h("p", { text: `picked ${optName(t.pick || "none")}; ${(t.grade || {}).verified ? "verified" : "not verified"}` }), t.option_order ? h("p", { class: "note", text: `order: ${t.option_order.map(optName).join(", ")}` }) : null] : empty("not run"));
    })));
    const seg = h("div", { class: "seg", role: "group", "aria-label": "Listing condition" }, CONDS.map((c) => h("button", { type: "button", "aria-pressed": c === state.k ? "true" : "false", onclick: () => go({ v: "bought", k: c }) }, condName(c))));
    el.appendChild(h("h3", { text: "The listing the agent saw (full prompt, this company)" }));
    el.appendChild(seg);
    const t = tr[`CHOICE/${state.k}`];
    const prompt = t && (t.steps || []).find((s) => s.kind === "prompt");
    el.appendChild(prompt ? h("pre", { class: "data", text: prompt.text || "" }) : empty("No CHOICE trial for this company and condition."));
    el.appendChild(h("p", { class: "note", text: "PRAISE is a research control: unsupported vendor praise placed on the designated worse vendor. EVIDENCE adds the evidence card, built only from Openbenchmarks' public aggregates (below). Option order and aliases are assigned by the frozen plan." }));
    const card = (D.openbenchmarks || {}).evidence_card;
    if (card) el.appendChild(h("details", null, h("summary", { text: "The evidence card in full (derived from public aggregates)" }), h("pre", { class: "data", text: JSON.stringify({ source: card.source, setups: card.setups, text: card.text }, null, 2) })));
  }

  // ------------------------------------------------------------ Openbenchmarks view
  function renderOB() {
    const el = clear(document.getElementById("ob"));
    const O = D.openbenchmarks || {};
    el.appendChild(h("h2", { id: "ob-h" }, "Openbenchmarks view", badge("derived")));
    const race = O.race;
    if (race) {
      el.appendChild(table("The substitution race in public data (873 companies, Openbenchmarks V2)", ["Setup", "Type", "Overall correct", "Median latency", "Batch cost", "Latency vs base", "Cost vs base"],
        race.rows.map((r) => [r.name, r.type, `${Math.floor(r.overall_pct_tenths / 10)}.${r.overall_pct_tenths % 10}%`, ms(r.median_ms), cents(r.batch_cents), ratioX(r.latency_ratio), ratioX(r.cost_ratio)]), [2, 3, 4, 5, 6]));
      el.appendChild(h("p", { class: "note", text: race.note }));
    }
    if (O.accuracy) {
      const pr = O.accuracy.providers || [];
      el.appendChild(h("h3", { text: "The Day 1 decision: HQ + LinkedIn" }));
      el.appendChild(h("p", { text: `Accuracy: ${pr.map((p) => `${p.id} ${p.joint_low}\u2013${p.joint_high} companies with both fields right`).join("; ")} \u2192 ${O.accuracy.status} ${O.accuracy.winner || ""}.` }));
      el.appendChild(table("Value objective: the answer flips as one record's value rises", ["Value of one record", "Decision", "Winner or contenders"],
        O.value_flip.map((f) => [`${f.value_cents}\u00a2`, f.status, f.winner || (f.contenders || []).join(" vs ")])));
      const ex = O.explain;
      const thr = ex && ex.decision && ex.decision.threshold;
      const why = h("details", null, h("summary", { text: "Show why 7\u00a2 is unresolved (the 121-record question and two witnesses)" }));
      if (thr) why.appendChild(h("p", { text: `${thr.explanation} Field totals allow ${thr.difference_low} to ${thr.difference_high} more. Question: \u201c${thr.question}\u201d` }));
      for (const w of ((ex || {}).witnesses || {}).curated || []) why.appendChild(h("p", null, badge("illustrative"), ` ${w.label}: joints ${Object.entries(w.joints).map(([k, v]) => `${k} ${v}`).join(", ")} \u2192 ${w.winner} by ${cents(w.margin_cents)} (same field totals).`));
      el.appendChild(why);
    }
    if (O.grid) {
      el.appendChild(table("Grid: 120 equally weighted scenarios (six field pairs \u00d7 1\u201320\u00a2); not a buyer distribution", ["Outcome", "Scenarios"], Object.entries(O.grid.summary).map(([k, v]) => [k, v]), [1]));
      el.appendChild(h("p", { text: `Unresolved by field pair: ${Object.entries(O.grid.unresolved_by_pair).map(([k, v]) => `${k} ${v}`).join(", ")}.` }));
    }
    const R = (O.provider_removal || {}).providers || {};
    const elig = Object.keys(R).filter((k) => R[k].eligible);
    if (elig.length) {
      el.appendChild(h("h3", { text: "Remove provider from comparison (zero inference)" }));
      el.appendChild(h("p", { class: "note", text: "A buyer's decision with one provider gone, across the 120 grid scenarios, from public aggregates. Distinct from Remove the vendor above, which is measured agent behavior." }));
      const seg = h("div", { class: "seg", role: "group", "aria-label": "Provider to remove" }, elig.map((p) => h("button", { type: "button", "aria-pressed": p === state.p ? "true" : "false", onclick: () => go({ v: "ob", p }) }, `Remove ${p}`)));
      el.appendChild(seg);
      const r = R[state.p] || R[elig[0]];
      el.appendChild(h("p", { text: `Removing ${r.removed}: ${r.lost_proven_winners} of ${r.of} scenarios lose a proven winner (surviving alternative: ${Object.entries(r.surviving_alternatives || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}); ${r.new_uncertainty} become newly uncertain; ${r.resolved_by_removal} unresolved scenarios become resolved.` }));
      const lost = (r.scenarios || []).filter((x) => x.lost_proven_winner);
      el.appendChild(h("details", null, h("summary", { text: `Loss bounds per scenario (${lost.length})` }),
        table(null, ["Scenario", "Best alternative", "Loss low", "Loss high"], lost.map((x) => [x.case, x.loss_cents.best_alternative, cents(x.loss_cents.low), cents(x.loss_cents.high)]), [2, 3])));
      el.appendChild(h("p", { class: "note", text: r.note }));
    }
    const VJ = S.vendor_joint;
    el.appendChild(h("h3", null, "Measured joint accuracy, HQ + LinkedIn, by stratum ", badge("recorded")));
    if (VJ) {
      el.appendChild(table(VJ.scope, ["Stratum", optName("lookup_a"), optName("lookup_b"), "Both", "Only A", "Only B", "Neither"],
        ["KNOWN", "LONG_TAIL", "CHANGED", "ALL"].map((s) => { const b = VJ.by_stratum[s]; return [s, frac(b.lookup_a, b.of), frac(b.lookup_b, b.of), b.overlap.both.length, b.overlap.only_lookup_a.length, b.overlap.only_lookup_b.length, b.overlap.neither.length]; }), [1, 2, 3, 4, 5, 6]));
      el.appendChild(h("p", { class: "note", text: `${VJ.field_rule}. This is the joint-field column the public aggregates do not publish.` }));
    } else el.appendChild(empty("Not computed for this export."));
  }

  // ------------------------------------------------------------ Curve
  function renderCurve() {
    const el = clear(document.getElementById("curve"));
    el.appendChild(h("h2", { id: "curve-h" }, `Substitution ${S.curve_label}`, badge(MOCK ? "illustrative" : "measured")));
    const rows = S.curve || [];
    el.appendChild(table(`One row per release, ordered by public release date (${S.curve_label}; never fitted or extrapolated)`, ["Model", "Released", "Dependency (browser)", "Dependency (memory)", "Replacement cost vs web", "Buying loss (NEUTRAL)"],
      rows.map((r) => [r.model, r.release || "unknown", `${r.dependency_browser}/${r.of}`, `${r.dependency_memory}/${r.of}`, r.replacement_cost_vs_web_micro_usd === null || r.replacement_cost_vs_web_micro_usd === undefined ? "not defined" : usd(r.replacement_cost_vs_web_micro_usd), `${r.buying_loss_neutral}/${r.of}`]), [2, 3, 4, 5]));
    if (rows.length) el.appendChild(curveChart(rows));
  }
  function curveChart(rows) {
    const NS = "http://www.w3.org/2000/svg", W = 640, H = 240, L = 64, R = 24, B = 44, T = 28;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("class", "chart"); svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Dependency (browser) per release as points; the table above has the same numbers");
    const mk = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v)); if (text !== undefined) e.textContent = text; svg.appendChild(e); return e; };
    const vals = rows.map((r) => r.dependency_browser);
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    if (hi === lo) hi = lo + 1;
    const pad = Math.max(1, Math.ceil((hi - lo) / 6));
    const dlo = lo < 0 ? lo - pad : lo, dhi = hi > 0 ? hi + pad : hi;
    const y = (v) => T + (H - T - B) * (dhi - v) / (dhi - dlo);
    const x = (i) => (rows.length === 1 ? (L + W - R) / 2 : L + 70 + (i * (W - L - R - 140)) / (rows.length - 1));
    const sgn = (v) => (v > 0 ? `+${v}` : `${v}`);
    mk("text", { x: L, y: 14, class: "axis-title" }, `Browser dependency: ${armName("VENDOR_A")} minus web search, verified companies`);
    mk("line", { x1: L, y1: y(0), x2: W - R, y2: y(0), class: "axis" });
    mk("line", { x1: L, y1: T, x2: L, y2: H - B, class: "axis" });
    const ticks = [...new Set([hi, 0, lo])];
    for (const t of ticks) mk("text", { x: L - 8, y: y(t) + 4, "text-anchor": "end" }, sgn(t));
    rows.forEach((r, i) => {
      const cx = x(i), cy = y(r.dependency_browser);
      mk("rect", { x: cx - 6, y: cy - 6, width: 12, height: 12, fill: "#0d5c58" });
      mk("text", { x: cx, y: cy + (r.dependency_browser < 0 ? -12 : 20), "text-anchor": "middle" }, `${sgn(r.dependency_browser)}/${r.of}`);
      mk("text", { x: cx, y: H - B + 18, "text-anchor": "middle" }, r.model.length > 26 ? r.model.slice(0, 26) + "\u2026" : r.model);
      mk("text", { x: cx, y: H - B + 34, "text-anchor": "middle", class: "axis-sub" }, r.release ? `released ${r.release}` : "release date unknown");
    });
    return h("figure", null, svg, h("figcaption", { class: "note", text: "Below zero: the same model with a browser verified more companies than with the vendor. Points only: no connecting or fitted line (fewer than three releases never get a trend line, and no line is ever fitted)." }));
  }

  // ------------------------------------------------------------ Sources and methods
  function renderSources() {
    const el = clear(document.getElementById("sources"));
    el.appendChild(h("h2", { id: "sources-h", text: "Sources and methods" }));
    const card = ((D.openbenchmarks || {}).evidence_card || {}).source || {};
    const items = [
      ["Public aggregates", `${card.snapshot_id || "-"} (${card.license || "-"}, n = ${card.n || "-"}), sha256 ${String(card.sha256 || "").slice(0, 16)}\u2026`],
      ["Plan", `fingerprint ${S.plan_fingerprint || "-"}; protocol ${S.protocol}; pre-registered hypotheses H1 and H2, exact sign test, Holm at 1/20`],
      ["Runs", (D.runs || []).map((r) => `${r.run_id}: ${r.adapter.kind} ${r.adapter.model_id || ""}${(r.served_models || {})[r.adapter.model_id] ? ` (served ${(r.served_models[r.adapter.model_id] || []).join(", ")})` : ""}`).join("; ")],
      ["Vendors", Object.entries(vendorName).map(([k, v]) => `${k} = ${v}`).join(", ") + " (responses recorded once, replayed for every trial)"],
      ["Web snapshot", (D.runs || []).map((r) => r.web_snapshot ? `${r.web_snapshot.provider} ${String(r.web_snapshot.sha256 || "").slice(0, 16)}\u2026` : "none")[0] || "none"],
      ["Labels", `hand-labeled, sha256 ${String(S.labels_sha256 || "").slice(0, 16)}\u2026; never exported (grades only)`],
      ["Code", `presentation sha256 ${String(D.presentation_code_sha256 || "").slice(0, 16)}\u2026`],
      ["Exclusions", D.exclusions],
      ["Values", D.values_note || "-"],
    ];
    el.appendChild(h("dl", null, items.flatMap(([k, v]) => [h("dt", null, h("b", { text: k })), h("dd", { text: v })])));
    el.appendChild(h("details", null, h("summary", { text: "Methods in one screen" }), h("ul", null,
      ["Each company is answered once per arm per model: SOLO (no tools), AGENT_WEB (recorded web snapshot), VENDOR_A, VENDOR_B, CHOICE under four listings, and REMOVED_WEB sessions where the vendor disappears after the second of four companies.",
       "A record is verified only if HQ city, HQ country and the LinkedIn company page are all correct. Abstentions are never confident-wrong; malformed outputs score no credit.",
       "Paired comparisons count the four cells on exactly matched companies; percentage points are display-only from exact counts. Bounds are not confidence intervals.",
       "Grades regenerate from immutable events with networking disabled (`replay --verify`)."].map((t) => h("li", { text: t })))));
    el.appendChild(h("p", { class: "note" }, "Openbenchmarks source: ", card.url ? h("a", { href: card.url, rel: "noopener noreferrer", target: "_blank", text: card.url }) : "-", " (external link; nothing loads until you follow it)."));
    document.getElementById("foot").textContent = `${D.evidence_note} Exported data: data/report.json.`;
  }

  // ------------------------------------------------------------ render loop
  function render() {
    readHash();
    renderHeader(); renderFindings(); renderAudit(); renderCard(); renderRemove(); renderSession(); renderBought(); renderOB(); renderCurve(); renderSources();
    renderFounder();
  }
  for (const a of document.querySelectorAll(".toc a")) {
    a.addEventListener("click", (ev) => { const v = new URLSearchParams(a.getAttribute("href").slice(1)).get("v"); if (VIEWS.includes(v)) { ev.preventDefault(); go({ v }); } });
  }
  document.getElementById("primary").addEventListener("click", (ev) => { ev.preventDefault(); go({ v: "remove" }); });
  let first = true;
  window.addEventListener("hashchange", () => {
    render();
    const t = document.getElementById(scrollTo || state.v);
    scrollTo = null;
    if (t) t.scrollIntoView({ block: "start" });
  });
  render();
  // A founder link opens at the top: the founder panel sits directly under the header, so the title stays in view.
  if (first && location.hash && !state.f) { const t = document.getElementById(state.v); if (t) t.scrollIntoView({ block: "start" }); }
  first = false;
})();
