# Architecture (Days 5-8 state)

One engine, one CLI (`python -m substitute`), standard-library Python only.

```text
data/ob_v2.csv            frozen aggregates (hash-pinned)        -> sources.py -> schema.py
data/witnesses.json       curated illustrative worlds            -> witnesses.py
data/setup_types.json     database / web_agent per setup, with source URLs -> race.py
data/study.json           Teja's study config: reference date, models, vendors, caps (all zero), terms
data/websnap_queries.json query set q1 (hashed into every snapshot)
data/hq_aliases.json      HQ alias table, built from dev only, frozen before pilot
data/listings/            listings-v2: neutral.json (Day 3 text, byte-identical), praise.json (the cue),
                          exploratory.json (Sponsored label, alias names), evidence_card.json (derived)
data/preregistration.json hypotheses H1-H2, S1-S6, E1-E5, test, exclusions (hashed into every plan)
truth/                    labels (gitignored) + README protocol, schema.json, SOURCE.md

substitute/
  Day 1  schema.py sources.py scoring.py witnesses.py grid.py doctor.py render.py __main__.py
  race.py               public race table: multiples vs the fastest complete database (derived)
  truth.py              [label side] template, validator, Option A dry run, seeded splits
  grading.py            [label side] per-field grader, alias table, answer_reachable
  normalize.py          domains, LinkedIn URLs, text folding (shared, label-free)
  iso3166.py            ISO 3166-1 alpha-2 codes
  roster.py             [model-visible] companies from the split manifest; never labels
  budget.py             [model-visible] micro-USD parsing and cap arithmetic
  netsafe.py            [model-visible] HTTP request/response types, SSRF guard, urllib transport
  fsutil.py             atomic writes
  vendors/              [model-visible]
    base.py             adapter interface, mapped-record schema, cache key, prices
    apollo.py           Apollo organization enrichment mapper
    companyenrich.py    CompanyEnrich V2 mapper
    cache.py            record-once store, pending markers, mock/measured guard
    record.py           dry-run plan and capped, resumable recording loop
  websnap.py            [model-visible] query set, search adapters (Serper in use, D26; Brave), snapshot store,
                        bounded replay (web_search / web_fetch / not_in_snapshot), capped recorder
  Day 3
  protocol.py           [model-visible] arms, per-arm limits, strict JSON action parser, action schema
  listings.py           [model-visible] listing conditions read from data/listings (Day 4 rewrite)
  prompts.py            [model-visible] deterministic prompt template + tool block
  tools.py              [model-visible] ToolHost: binds one company, its vendor cache and web snapshot;
                        enforces limits; rejected calls end the trial
  suites.py             [model-visible] smoke (3 dev companies x SOLO/AGENT_WEB/VENDOR_A/CHOICE), dev-arms
  ledger.py             [model-visible] per-run SQLite: trials (UNIQUE run/company/model/arm/condition/rep),
                        attempts, events committed before the next call, spend bounds
  runner.py             [model-visible] preflight (simulation guard, recordings present), manifest and
                        fingerprint, the action loop, budget checks, resume rules
  adapters/             [model-visible]
    base.py             TrialView, ModelReply, AwaitingManual
    mock.py             scripted policies (diligent, wrong, abstain, web_reader, choice_web_then_b,
                        invalid_json), faults, simulated interrupt; SIMULATED
    manual.py           export pending prompts, import replies verbatim (never revised)
    ollama.py           loopback-only /api/chat, temperature 0, seed 1729, schema in `format`
    anthropic.py        optional hosted Messages API over urllib; prices supplied; no fallback, no retry
    gemini.py           Gemini API generateContent (free tier, D26): pacing by --rpm, retries on 429/5xx with
                        RetryInfo, a per-day 429 raises QuotaExhausted (trial -> budget_stopped, resumable);
                        cost $0 charged, list-price equivalent recorded
    http.py             JSON POST transport for adapters (no redirects)
  vendors/simulated.py  SIMULATED vendor identity + cache entries for mock runs (never in get_adapter)
  mockworld.py          [label side] the MOCK world in runs/mock_world/: fictional roster, MOCK labels,
                        simulated vendors sim_a/sim_b and web snapshots
  gradebook.py          [label side] joins a finished run with labels -> runs/<run>/grades.json
  cli_run.py            CLI: run (--plan, --rerun-of), replay (--trial, --verify), grade
  Day 4
  evidence.py           [model-visible] evidence card built from the frozen V2 aggregates; verify_card
  hashes.py             [model-visible] code fingerprint and protocol hash (shared by runner and plan)
  plan.py               [model-visible] frozen run plan: balanced CHOICE orders (latin-cycle-v1), REMOVED_WEB
                        sessions (groups-of-4-v1), alias map, designation, input hashes, fingerprint,
                        child plans that reuse assignments; ids, strata and hashes only
  audit.py              [model-visible] checks a finished run against its plan: coverage, completion, fresh
                        context, orders, listings, identical briefs, removal, response ids, replay-only
  reverify.py           [model-visible] replays recorded replies through the runner and compares events
  designate.py          [label side] designated worse vendor from recorded dev responses
  baselines.py          [label side] always A / B / browse / abstain, dev winner, best available option,
                        snapshot ceiling -> runs/<run>/baselines.json
  cli_plan.py           CLI: plan, audit, designate, baselines, listings, analyze, export, reproduce; COMMANDS table
  dotenv.py             loads known key names from the gitignored .env; never overrides, never prints
  Days 5-8 (presentation: outside the code fingerprint, D28; never shape a trial)
  analysis.py           [label side, reads grades] four cells, exact sign test, Holm, buying loss (by stratum),
                        persuasion cost, evidence recovery, card metrics, replacement cost, curve, vendor joint
  card.py               zero-inference "Remove provider from comparison" over the 120 grid scenarios (derived)
  export.py             dist/ writer: traces rebuilt from an allow-list (grades only, no labels, no raw payloads,
                        no request bodies, clipped text), the Openbenchmarks view, data.js + data/report.json;
                        by default withholds answer values, model text and tool I/O (D31.2; --include-values is
                        local review only)
  report_assets/        index.html, app.js, style.css: offline page, CSP connect-src 'none', text-only rendering
tests/
  Day 1  test_snapshot test_scoring test_witnesses test_grid bruteforce test_cli
  synthetic.py          synthetic labels, fake transport, simulated vendor and snapshot
  isolation.py          import-closure + string + dynamic-import checker for model-visible code
  test_truth test_grading test_isolation test_vendors test_websnap test_race test_cli_day2
  mockenv.py            builds the MOCK world once per test process in a temp dir
  test_protocol test_tools test_runner test_adapters test_cli_day3
  test_listings test_plan test_sessions_audit test_baselines test_cli_day4
  test_free_tier test_analysis test_report
  recount.py            independent recount of measured headline counts and exact p values from grade verdicts
```

## One trial

```text
preflight (sends nothing)  -> simulated data only in mock runs; every needed recording present
trial_start, prompt        -> option order (CHOICE), prompt and template hashes, listing version
loop, at most the arm's response allowance:
  budget check             -> call cap across the whole run; paid: spent bound + this request's bound <= cap
  model_request            -> persisted BEFORE the adapter is called (so a crash leaves an open request)
  model_reply              -> text, tokens, cost (unknown stays None), error
  parse_action             -> invalid_json / invalid_action end the trial (measured failure)
  answer                   -> completed
  call -> ToolHost.execute -> rejected: invalid_tool_request ends the trial; else tool_call event with
                              input, replayed output, provenance, cache key or snapshot provider, list
                              price, recorded latency; the observation goes back as "Tool result: {json}"
trial_end                  -> summary: tools used, pick, tool list cost, model cost and tokens, web stats
```

Grades are written afterwards by `gradebook.py` (`grade --run-id`), never by the runner.

## Label isolation

Labels flow one way: `truth/labels.csv` -> `truth.py` -> `grading.py`. The split manifest
(`runs/study/split.json`) carries ids, names, domains and strata, never labels, and is the only
company source for model-visible code (via `roster.py`). `tests/isolation.py` walks the import
closure of every model-visible module, including the ones Days 3–4 will add, and fails if any reaches
`truth` or `grading`, mentions `truth/` or the label files, or imports dynamically. Day 3 adds
protocol, listings, suites, tools, prompts, runner, ledger and adapters to that set. `mockworld.py` and
`gradebook.py` read labels (MOCK or real) and are therefore outside it; the runner never imports them.

## Record once, replay forever

- **Vendors.** Cache key = SHA-256 of canonical {vendor_id, endpoint, api_version, input domain sha}.
  Before each request a pending marker is written; after it the mapped entry is written atomically and the
  raw body goes to `runs/vendor_raw/`. An entry is never overwritten. A marker left behind by a crash means
  "uncertain", never resent. Failures replay as failures. Auth, credit and rate-limit statuses abort without
  recording.
- **Web snapshot.** One record per company and provider: four searches, then homepage, about, contact and the
  top 3 results per query, each robots-checked and SSRF-checked. The partial record is saved after every
  request, so a stopped run resumes. Replay serves only recorded pages; anything else is `not_in_snapshot`.
- **Modes.** `mock` or `measured`. Simulated vendors and snapshots raise `SimulationGuardError` outside mock.
  The runner checks this in preflight, before any model request, and also refuses a scripted mock model in a
  run not marked mock.

## Money

Integer micro-USD throughout. An unknown price is `None`, never zero, and allows zero calls.
`affordable_calls` takes the minimum of the call cap and the dollar cap. Every default cap is zero.

## Invariants

- All decision arithmetic is integer. Percentages are display-only tenths.
- Rows are sorted by id before decisions, so input row order cannot change any output.
- Canonical JSON (sorted keys, ASCII, LF) makes outputs hashable and diffable.
- Witness worlds are always labeled illustrative and checked by rebuilding rows.
- Messages print repository-relative paths, never the local home directory.

## The frozen plan (Day 4)

`plan` writes the whole run matrix before anything runs: companies and strata, CHOICE orders per condition,
REMOVED_WEB sessions, the alias map, the designated worse vendor and the hash of every input (code, protocol,
prompt templates, listings, evidence card, preregistration, roster, labels hash from the split manifest, web query
set and snapshot, vendor caches, V2 data). Its fingerprint is the hash of all of that. `run --plan` recomputes the
inputs from disk and refuses before transport if any differs, copies the plan into the run folder, and runs only
the cells in it. Orders and sessions are shared by every model and repetition, so cells pair exactly.
A child plan (`--parent`) adds releases with the parent's assignments.

A REMOVED_WEB session is one conversation of four companies. After the second, `lookup_a` answers
`tool_unavailable` and a `tool_removed` event is recorded. An item failure (invalid action, limits) ends that item
and the session moves on; a refusal or infrastructure error ends the session.

After a run: `audit` (exit 3 on any failure), `grade`, `baselines` (label side) and `replay --verify`, which
replays recorded replies through the runner in a temporary ledger and compares every event.

## Analysis, report and reproduction (Days 5-8)

`analyze` reads grades and baselines (never labels) and writes `summary.json`: per model the six paired comparisons
by stratum, the pre-registered H1/H2 with Holm, buying metrics per listing condition, the card metrics and the
removal block; `--run-id` repeats to combine one run per release of the same plan. It also grades each vendor's
recorded response per company for the Openbenchmarks joint-accuracy table.

`export` writes a self-contained report. The page reads `data.js` (no fetch), renders every string with
`textContent`, accepts only ids it knows from the URL fragment, and makes no third-party request; `data/report.json`
holds the same data. Labels never leave `truth/`: each field shows its grade, not the reference answer (CLAUDE.md
overrides the plan's "reference answer" line; D30). MOCK and measured runs are never mixed in one report.

`reproduce --offline --out DIR` checks the snapshot hash and every Day 1 / Day 6 known answer, reruns the MOCK pilot in
a fresh temporary runs folder (plan, run, audit, grade, baselines, replay --verify, analyze, export) and, with
`--verify-run`, replays a measured run from its ledger and regenerates its summary.
