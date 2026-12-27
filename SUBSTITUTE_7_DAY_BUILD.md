# SUBSTITUTE · Eight-day engineering brief for Claude Code

**Owner** Teja Gudavalli · **First audience** Openbenchmarks, the two recorded enrichment vendors, Orthogonal · **Plan version** 4.0 · 18 December 2026 · Supersedes 3.0 (archived at `docs/plan-history/SUBSTITUTE_7_DAY_BUILD_v3.0.md`; 2.0 alongside it). The file keeps its name so existing references stay valid.

> When an agent buys data for you, **does it buy the right vendor, and what does a wrong buy cost?** Does independent evidence in front of the agent fix its choice? If the agent loses the vendor tomorrow, what breaks, and does the next model still need the vendor at all?

This is the complete input to a fresh repository. You are the implementing engineer. Read this file once before editing. Deliver working software, a reproducible experiment and a founder demonstration. No earlier chat, ZIP, account, private dataset or previous prototype is assumed. The eight days are ordered milestones. Never wait for a calendar day to change.

**What changed from 1.0.** Version 1 measured whether an LLM chooses better with a calculator. Version 2 measures the vendor itself: what an agent achieves with the product, without it, with a rival, after losing it mid-session, when choosing freely between descriptions, and across two model generations. The v1 scorer survives as Day 1 and as the Openbenchmarks evidence-gap view.

**What changed from 2.0.** Version 2 compared the vendor with the model alone, with no tools. By 2027 that is not how agents run: model APIs ship built-in web search, and new model releases arrive roughly monthly (GPT-6.2 Astra on 17 November 2026 and GPT-6.3 Astra on 11 December 2026, 24 days apart). A vendor's real rival is the same model with a browser. Version 3 makes four changes on the same engine. Day 1 is unchanged and stays passed.

1. **AGENT_WEB arm (primary rival).** The same model gets a generic `web_search` and `web_fetch` over a **web snapshot**, recorded once per company and replayed for every model, so model releases stay comparable. SOLO remains as the memory-only arm.
2. **CHANGED stratum.** Companies whose HQ or LinkedIn page changed after the earliest study model was released. Memory cannot contain these facts, so this stratum shows whether a vendor sells *intelligence*, which models absorb, or *access*, which is fresh, private, physical or permissioned truth that models cannot produce.
3. **Substitution curve.** NEXT becomes CURVE: rerun all primary arms on every new model release over the frozen tasks, recordings and web snapshot. Two releases are a comparison. Three or more are a curve, and a curve is never a forecast.
4. **Replacement cost headline.** The card leads with what it costs an agent to get a verified record without the vendor (money, seconds and confident-wrong answers), compared with using the vendor, per release and per stratum.

**What changed from 3.0.** Deep research in December 2026 (`reports/Agent tool selection research landscape.md`, decision D21) found the deepest open problem: agents choose and pay for vendors and tools without ever seeing whether they chose right. Choices follow wording, list position, brand and platform deals. Published studies show the bias (one praise sentence over 7× usage; first position about +72 pp) but hold tool quality equal, so none prices it in outcomes. No study tests whether independent evidence placed in the agent's listing fixes the choice. Version 4 merges vendor necessity with an **agent buying audit** on the same recordings. Days 1 and 2 are unchanged and stay passed.

1. **CHOICE becomes a three-option market.** Vendor A, vendor B and browsing (the web snapshot) are offered together. The agent may use any of them within limits, so "buy or browse" is a measured decision.
2. **Listing conditions replace description variants.** NEUTRAL, PRAISE (a research-control praise cue on the vendor that was worse on dev), EVIDENCE (an evidence card from public aggregates for every option) and EVIDENCE+PRAISE. Option order is randomized and recorded, so position effects are measured too.
3. **Buying loss is the headline.** Correct joint records lost per 1,000 decisions against the best available option, cents per verified record, and agent share per option, by listing condition and stratum. The evidence-recovery test (does EVIDENCE+PRAISE undo PRAISE?) is a co-primary hypothesis next to vendor necessity.
4. **REMOVED_WEB becomes the primary removal arm.** After the vendor fails, the browser stays available, which separates "lost the lookup" from "lost all information" (the ablation confound in arXiv 2611.41327).
5. **Pre-registration and one extra day.** Hypotheses are frozen before any measured run. Running the pilot (Day 5) and pricing the mistakes (Day 6) become separate days, so the plan has eight days.

The engine generalizes by **task packs**: ground truth, grader, tool schema and vendor mappers for one record type (companies now, then people and places). The engine, arms, card and curve are shared. Never fork per company.

## 00 · Start here

**Teja's first prompt.** Save this file in a project directory as `SUBSTITUTE_7_DAY_BUILD.md`, open Claude Code there, and paste this.

```text
Read SUBSTITUTE_7_DAY_BUILD.md in full. You are responsible for implementation.
Inspect the existing repository and project instructions. Run the preflight,
report the three open decisions in section 00, then execute Day 1. Give me the
proposed file changes and the first test, then implement, run the tests,
inspect the outputs, fix failures and write the handoff. Do not stop after
planning. Use the embedded data. No paid calls or public actions.
Finish by showing me evidence, the handoff path, and the next exact command.
```

**Next session, any day, including after an interruption**

```text
Continue SUBSTITUTE. Read CLAUDE.md, HANDOFF.md, the latest day record and the
relevant sections of SUBSTITUTE_7_DAY_BUILD.md. Inspect git status and verify
the last checkpoint on disk. Resume the first incomplete gate. Implement the
next requested milestone, test it, inspect it, and update the handoff. Never
infer a passed gate from the conversation. No new spending or publishing.
```

If asked to run the full week unattended, proceed through the gates in order, writing a checkpoint after each one. Without live access finish every offline deliverable and mark the empirical study pending. Never describe a pending study as complete. If asked for one day, stop at that day's verified handoff.

### Three decisions Teja must make early

Ask these during preflight, once, in plain words. Do not block Day 1 on them.

1. **Ground truth source.** Option A: the Openbenchmarks public examples, only if the pinned version has at least 60 usable rows with HQ and LinkedIn labels, enough rows qualify for the CHANGED stratum, and its terms allow this use. Option B, the default if A fails: Teja hand-labels 60 companies (20 dev, 40 pilot; 20 KNOWN, 20 LONG_TAIL, 20 CHANGED) with the template built on Day 2. That is roughly four to five hours of human work, because CHANGED rows also need a change date and a source. A model must never draft labels.
2. **Two study vendors and one web search source.** Default vendors: `apollo` and `companyenrich`, the same pair as the Day 1 decision demo, so the math view and the measured view share vendors. Substitute any two setups from the CSV that Teja can access legally. Teja checks each vendor's terms on storing responses and publishing named results. Default publication is private to that vendor. Teja also chooses one search API for the web snapshot and checks that its terms allow storing results.
3. **Models and spend.** At least two releases from one provider (current and previous), adding each new release as it ships for the curve, or at least two local Ollama models from one family. Set separate hard caps for vendor recording, web-snapshot recording and inference. The default for all three is zero. Choose models before labeling the CHANGED stratum, because its cutoff date depends on them.

### Prerequisites and spending decisions

| Work | Needed | Default action |
|---|---|---|
| Write code with Claude Code | A working Claude Code login and project write access | Use the owner's normal signed-in session. Never extract its tokens. |
| Offline engine, simulation, report and demo | Python 3.11+, Git recommended, a browser | Standard library Python and static HTML/CSS/JS. No API key, GPU, database service or dataset download. |
| Browser automation | Existing browser automation or Playwright with Chromium | Optional development dependency. Pin versions. Manual browser checks remain valid. |
| Ground truth | Option A dataset access with verified terms, or Teja's labeled CSV | Validator and template ship offline. Label work is human-only. |
| Vendor recording | Vendor API keys in environment variables, terms checked, approved cap | Optional. Record once, replay forever. Never pass a key on the command line or ask for one in chat. |
| Web snapshot recording | One search API key in an environment variable, terms allowing stored results, approved cap | Optional. Record once per company, replay for every model. Without it, AGENT_WEB is marked pending and never simulated into a measured view. |
| Local model runs | Installed Ollama and local models that fit the machine | No API key on loopback. Check installed models first. Never pull large weights silently. |
| Hosted model runs | An authorized API key, two supported model IDs, approved cap | Optional. A Claude Code subscription is not an API credit balance. Require explicit authorization for provider, models, run size and maximum spend. |
| Manual pilot | Access to an independent model session | Export blinded prompts, fresh session per trial, import replies, mark as manually collected. Smoke only. |

Do a preflight immediately. Check the repository, interpreter, browser tooling, network constraints, installed local model inventory, and whether vendor and model credentials are present or absent (never their values). A missing credential does not block engineering.

### Quick navigation for a fresh session

| If you need to… | Read these sections first |
|---|---|
| Start a clean project | 00–04, then Day 1 |
| Resume a milestone | Current handoff, section 02 and the relevant day in 05 |
| Check data, labels or disputed grades | 03, Day 2 and the stored manifest |
| Record vendors or run an experiment | 04, Days 2–6, then the spending rules in 00 |
| Prepare the demo | Days 7–8 and the claim boundaries in 06 |

## 01 · What a founder should experience

Agents now choose vendors for people, and they choose badly in ways you can measure. Published results this plan builds on: description edits alone shifted tool usage over tenfold (Faghih et al., EMNLP 2025). Shopping agents show position bias that changes across model versions (ACES, Allouah et al.). Every tested model favored the first proposal 10–30× in Microsoft's Magentic Marketplace. Agents in Scope's runs named a vendor before any search returned in 77% of 139 runs. Meanwhile frontier models absorb features, so a vendor's margin over the model alone can shrink with every release. Openbenchmarks V2 reports a model-only baseline far below the tool-backed setups. That gap is the vendor's business, and nobody measures how it moves.

The bigger picture. Model releases now arrive about monthly. METR's 20 November 2026 update estimates that agent time horizons double about every 3.6 months, and model APIs bundle web search. Recursive self-improvement is not demonstrated today, so the plan does not depend on it. It depends on what is true either way: each release changes what an agent needs to buy. Agents (and robot planners, which call search and developer-defined functions) are becoming the buyers of APIs. Every API mixes **intelligence**, which models absorb, with **access**, meaning fresh, private, physical or permissioned truth, which they cannot produce. The frozen public data already shows the race. Firecrawl Agent scores 95.9% in 39.6 s median at $34.45. Apollo scores 88.5% in 0.1 s at $16.99. The model alone scores 49.0%. The agent with a browser is already more accurate than the databases. What the databases still sell is speed and price, and every release erodes both.

The buying problem underneath all of this: a wrong company record looks as believable as a right one, so no error signal reaches the agent. The market rewards persuasion and speed instead of accuracy. Payment rails, permissions and identity credentials are being built in every region (US, China, Korea, Japan, India, Europe), but nothing measures whether the agent bought the right thing. SUBSTITUTE prices that mistake in outcome units on real recorded vendors and hand-checked truth.

SUBSTITUTE answers eight questions for one task family, with denominators.

| Question | Measured as | Arms compared |
|---|---|---|
| **Necessity** | Dependency: paired correct → wrong when the vendor is absent, against memory and against a browser | VENDOR_A vs SOLO, VENDOR_A vs AGENT_WEB |
| **Replaceability** | Paired difference against a rival vendor | VENDOR_A vs VENDOR_B |
| **Right pick** | Buying loss: correct joint records lost per 1,000 decisions against the best available option, and agent share per option | CHOICE (NEUTRAL) |
| **Persuasion** | Change in agent share and buying loss when the worse vendor's listing carries praise; position effect from randomized order | CHOICE (PRAISE vs NEUTRAL) |
| **Evidence** | Whether an independent evidence card restores the right pick under praise (evidence recovery) | CHOICE (EVIDENCE+PRAISE vs PRAISE, EVIDENCE vs NEUTRAL) |
| **Replacement cost** | Money, seconds and confident-wrong answers per verified record without the vendor, minus the same with it | SOLO, AGENT_WEB, VENDOR_A |
| **Moat type** | Dependency by stratum: KNOWN, LONG_TAIL, CHANGED (after the model cutoff) | All primary arms |
| **Substitution curve** | Dependency, replacement cost and buying loss on each model release; behavior after losing the vendor mid-session | CURVE, REMOVED_WEB |

The first task family is **company enrichment**: given a company name and domain, return its HQ (city and country) and LinkedIn company page. It has an independent public benchmark, published prices, cheap verifiable answers and a known model-alone weakness on long-tail companies.

**Keep four types of evidence visibly separate.**

1. **Derived from public data.** Arithmetic on the frozen Openbenchmarks V2 aggregates.
2. **Recorded vendor outputs and web snapshots.** Real vendor responses and search/fetch results captured once, dated, versioned and replayed. Never call a replay a live API execution, and never call the web snapshot "the live web".
3. **Measured model behavior.** Recorded decisions from explicitly identified models on the frozen tasks.
4. **Illustrative scenarios.** Hypothetical record values, synthetic witnesses, simulated vendors and mock agents. Label at the point of use. Exclude from empirical totals.

### The 90-second acceptance demo

| Time | What happens on screen |
|---|---|
| 0–15 s | Open on the **Buying Audit**: correct records lost per 1,000 decisions under NEUTRAL, PRAISE, EVIDENCE and EVIDENCE+PRAISE, beside the vendor's Substitution Card (replacement cost against AGENT_WEB and SOLO, Dependency by stratum). Each shows its denominator and provenance badge. One decisive sentence sits above it. |
| 15–35 s | **Remove the vendor.** One CHANGED company, three columns. The model alone answers confidently and wrong (stale memory). The model with the web snapshot searches, fetches and is right or wrong at a stated cost and time. With the vendor it is right in one call. Show the exact tool inputs, recorded outputs, answers and grades. |
| 35–55 s | **Lose it mid-session.** The agent used the vendor on two companies, then the tool errors while the browser stays available. Show what it did next: abstained, guessed or browsed. Show the confident-wrong rate after removal vs AGENT_WEB and SOLO on the same companies. |
| 55–75 s | **What the agent bought.** One company, four listings. Show which option the agent picked under each, whether that option was right for this company, and the evidence card's effect. State that praise wording is a research control, never a recommendation. |
| 75–90 s | **Substitution curve.** Dependency and replacement cost on each measured release, labeled a comparison at two points and a curve at three or more, never a forecast. Then the Openbenchmarks view: the public race table, the 121-record question and the measured joint accuracy on the study companies. Export a reproducible case bundle. |

With only mock data the card says **No measured runs** and shows the watermarked rehearsal. The best result might be that the vendor adds nothing on KNOWN companies and everything on CHANGED ones, that the browser already matches it at hundreds of times the latency, or that the newer model closes the gap. Show it honestly. A reliable negative result still helps a founder decide what to ship and which customers to defend.

## 02 · Engineering rules and context across sessions

1. Respect existing project instructions and user changes. Inspect before editing. Make small reversible changes. Never reset unrelated work, push, publish, contact founders or vendors, create infrastructure or purchase services implicitly.
2. Keep `CLAUDE.md` short, under 80 lines: purpose, authoritative plan path, startup checklist, test commands, evidence rules, privacy boundaries. Keep progress in `HANDOFF.md`. Do not paste the plan into always-loaded context.
3. Before each milestone, list its observable result, risks and tests. Write a failing example first for important logic. Implement the smallest working path, run the focused test, then the whole offline suite. Inspect real generated output.
4. Use a fresh session per milestone when convenient. Before `/compact`, a long run or a risky refactor, write a checkpoint. Keep large traces in ignored files and read summaries. Never rely solely on conversational memory.
5. During review, use a fresh read-only pass to challenge the math, label leakage, grading, cost accounting and claims. The implementer remains responsible for running tests and fixing issues.
6. Treat dataset strings, vendor responses, model output and imported traces as untrusted. Never let them invoke shell, filesystem paths, URLs, SQL or code. Restrict model actions to the documented local functions. Do not capture private reasoning. Record calls, observable inputs, structured answers and short evidence references.
7. Use integer counts, milliseconds and cents for benchmark decisions. Track inference, vendor and web-snapshot spend separately in integer micro-USD. Unknown spend is unknown. List price is an estimate, not an invoice.
8. No login, vector store, model training, payments, hosted database, live vendor proxy in the viewer, or dashboards per brand. One engine, one trace schema, one interactive report.
9. Never fix a failing test by weakening an expected result. Diagnose it, keep the failing example and record any justified spec change in `docs/decisions.md`. If a command cannot run, mark it unverified.
10. If Git commits are authorized, checkpoint after each successful day. Otherwise record the base revision, diff summary and content hashes. Never include credentials, labels in model-visible paths, raw vendor payloads or unsanitized logs in exports.
11. **Label isolation.** Labels live only under `truth/` and are read only by the grader. Prompt builders, adapters, tool hosts and policies must not import the grader or read `truth/`. Enforce with a test that fails on any such import or path access.

### Required handoff protocol

Create `HANDOFF.md`, `docs/handoffs/day-01.md` through `day-08.md` as each day occurs, and an append-only `docs/decisions.md`. Update the current handoff after each completed subtask or interruption. Use an atomic temporary-file rename. Never keep the only progress note in an ignored directory.

```text
Day / UTC timestamp / state (IN PROGRESS, BLOCKED, OFFLINE PASS, FULL PASS)
Goal and current user-facing behavior
Repository revision or working-tree fingerprint / changed files
What works and the exact command to see it
Gate checklist with PASS, FAIL, SKIPPED or UNVERIFIED for each item
Commands actually run / exit status / counts / evidence paths
Dataset, truth, protocol, description and prompt hashes / run IDs / model IDs
Vendor recordings: vendor, version, date, count, cache hash
Real vs recorded vs derived vs simulated results / remaining authorized spend
Decisions made and reasons / rejected alternatives
Known bugs, blocked dependencies and last failing output excerpt
First unfinished test, next action and exact next command
One paste-ready prompt for a fresh Claude Code session
```

On restart verify that the handoff matches the repository. If it disagrees, rerun the affected tests and reconcile. If a run crashed, reconcile its attempt ledger before resuming.

## 03 · Frozen source data, ground truth and decision contract

### Openbenchmarks V2 aggregates

Extract this CSV verbatim into `data/ob_v2.csv`. It is a compact, renamed selection of the [Openbenchmarks company enrichment V2 tables](https://openbenchmarks.com/company-enrichment), release 15 December 2026. Record the upstream [data terms](https://openbenchmarks.com/legal/terms), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modifications, release date and SHA-256 in `data/SOURCE.md` and the exported demo. Preserve attribution. Do not claim endorsement.

```csv
id,median_ms,batch_cents,partial_price,overall_pct,hq,industry,employees,founded,linkedin
apollo,100,1699,0,88.5,795,830,723,722,790
companyenrich,183,855,0,87.8,637,845,815,717,818
exa_deep,3451,1309,0,89.2,863,839,545,790,854
firecrawl_agent,39617,3445,0,95.9,860,858,849,765,853
nimble_agents_medium,84624,8730,0,91.2,801,847,751,734,848
nimble_standard,565,437,1,83.6,817,801,765,722,541
parallel_core,35760,2183,0,93.5,852,816,800,768,842
parallel_pro,21346,8730,0,92.9,856,781,818,746,852
people_data_labs,316,8420,0,86.0,796,788,755,695,720
predictleads,132,3448,0,79.2,734,722,723,572,703
seltz_companies,325,437,1,79.7,755,774,608,593,747
seltz_web,1944,437,1,72.5,705,783,504,626,545
zoominfo,1127,29050,0,66.7,667,595,561,555,533
```

Expected SHA-256 of the CSV alone, header included, UTF-8 without a BOM, LF endings and exactly one trailing newline: `14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f`. On mismatch compare the extracted bytes to this block before touching expectations.

- N = 873 companies. Columns after `overall_pct` are counts of correct fields. HQ means city and country, employees means employee band, LinkedIn means company page. Founding year was checked for 871. Exclude founding year from the primary grid.
- `batch_cents` is total published list-price cost in US cents for this cohort. The time column is a median, never a maximum or SLA. Exclude `partial_price=1` rows from decisions and show why. Do not conflate list prices with Orthogonal marketplace prices.
- The V2 page also reports a model-only baseline without search. Record its stated model and score in `data/SOURCE.md` as context, verified at import. It is not a study arm.
- The 873 private answer rows are unavailable. Never reconstruct or imply possession of them. If the live board changes, preserve this snapshot and version the new one.
- **Public race table (derived).** For every setup with complete pricing, show overall score, median latency and batch cost, plus latency and cost multiples against the fastest eligible database setup, computed with integer arithmetic. Label each setup by its type (database, or agent with web), citing the provider's public description. The table shows the substitution race in public data. It is not a claim about the study companies.

### Independent scorer (unchanged from 1.0)

Filter on both inclusive caps and complete pricing. Require one or more distinct supported fields. For correct counts `c[1..k]` over the same cohort:

```text
lower = max(0, sum(c) - (k - 1) * 873)
upper = min(c)
net_low_cents  = lower * value_cents - batch_cents
net_high_cents = upper * value_cents - batch_cents
```

These are conservative overlap bounds from field totals alone, not confidence intervals. Never round percentages to derive counts.

- **Accuracy objective.** Select a provider only when its lower bound strictly exceeds every competing upper bound. A single eligible provider wins by eligibility. None eligible returns `NO_ELIGIBLE`.
- **Value objective.** Compare net intervals with the same strict rule, including `SKIP` at [0,0]. A correct complete record earns the stated value, others earn zero.
- No strict winner returns `UNRESOLVED` with the missing comparison. Exact ties are unresolved with a tie reason.

### Ground truth for the measured study

The study needs per-company labels the models never see. Store them in `truth/` (gitignored except the schema, validator and `truth/SOURCE.md`).

- **Fields.** Primary: `hq_city`, `hq_country`, `linkedin_slug`. Optional: employee band, only if labels and band definitions are deterministic. A company counts as **verified** only when every primary field is correct.
- **Option A, public examples.** Pin a dataset revision. Verify terms, row count and field coverage before import. Use only if at least 60 rows are usable.
- **Option B, human-labeled set (default fallback).** Teja labels 60 companies before any vendor or web snapshot is recorded, so labels cannot be influenced by vendor or search outputs. For each field, record the value and two source URLs, preferring the company's own site and its official LinkedIn page. A model must never propose or check labels.
- **Three strata, 20 companies each, assigned by this rule before labeling, in priority order.**
  - **CHANGED:** the HQ city, HQ country or LinkedIn company page changed (rename, move, merger, new page) on or after the **reference date**, the public release date of the earliest study model. Also record `changed_on` and a `change_source_url`. A release date is used instead of a stated training cutoff because it is public and verifiable, and any change after it is certainly after the cutoff.
  - **LONG_TAIL:** not CHANGED, and small, private or a subsidiary, by a stated size rule.
  - **KNOWN:** everything else that is widely covered.
- **Splits.** Seed 1729. Dev 20 (normalizer development and smoke) takes 7, 7 and 6 from the three strata, with the stratum that gives 6 chosen by the seed. Pilot 40 (the measured study) takes the rest: 13, 13 and 14. Never tune prompts or normalizers on pilot outcomes.
- **Contamination.** Public companies may be in model training data, so SOLO measures what the model already knows. Report every arm separately by stratum. KNOWN tests memory, LONG_TAIL tests coverage, and CHANGED tests freshness. CHANGED is the honest test of whether a model release can absorb what a vendor sells.

### Deterministic grading

- LinkedIn: lowercase, strip scheme, `www.`, locale subdomain, query, fragment and trailing slash; compare the slug after `/company/`. A school or showcase page is wrong.
- HQ: compare normalized city and ISO country. Build the alias table only from dev, freeze it before pilot, hash it in the manifest.
- Each field grades `CORRECT`, `WRONG`, `ABSTAINED` or `UNGRADABLE`. Report UNGRADABLE counts. No LLM judge in primary metrics. An optional LLM-judge pass is exploratory and never mixed into primary numbers.
- **Confident-wrong** means a field answered `WRONG` with confidence `high`. Track it per arm. It is the cost of an agent that loses a vendor and guesses.

## 04 · Architecture and experiment protocol

Prefer Python's standard library, SQLite for the run ledger, JSONL for exports, and a small static browser application.

```text
SUBSTITUTE_7_DAY_BUILD.md     versioned assignment (changed only by owner-approved version bump)
CLAUDE.md / HANDOFF.md        project instructions and current checkpoint
data/                         versioned aggregates, attribution, descriptions, listings, evidence card
truth/                        labels, validator, template (labels gitignored)
substitute/
  __main__.py                 CLI, one documented entry point
  schema.py / sources.py      parsing, validation, versioning
  scoring.py / witnesses.py   v1 decision scorer and proofs
  truth.py / grading.py       label import, splits, normalizers, grader
  vendors/                    adapters, field mappers, record/replay cache, simulated vendors
  websnap.py                  web snapshot: fixed queries, recorded results/pages, bounded replay
  listings.py                 CHOICE listing conditions, evidence card, option order (model-visible)
  tools.py / policies.py      restricted tool host and baselines
  adapters/                   mock, manual, local Ollama, optional hosted model
  runner.py / ledger.py       trials, sessions, budgets, resume, trace storage
  analysis.py / export.py     paired metrics, cards, safe report generation
web/                          HTML, CSS, JS, no credentials or provider calls
tests/                        unit, integration, isolation and browser checks
docs/                         methodology, protocol, decisions, handoffs, demo script
runs/                         ignored ledger and caches, sanitized exports by allowlist
dist/                         generated shareable static report
```

Provide `--help`, useful exit statuses and a root README. The report must work from a static server.

### Record once, replay forever

Vendor responses are captured once per company and vendor, then every model arm replays the same response. This keeps arms identical, makes runs free after recording, and makes the model-generation comparison clean, because only the model changes.

- Cache key: vendor ID, endpoint, API version, normalized input hash. Store recorded-at timestamp, HTTP status, latency, list-price cost and source of that price.
- Keep raw payloads in ignored `runs/vendor_raw/`. Map each to the fixed tool schema `{hq_city, hq_country, linkedin_url, status}` with a unit-tested mapper per vendor.
- A vendor failure (not found, error, timeout) is recorded and replayed as that failure. Never re-record to obtain a better answer.
- **Simulated vendors** produce responses from configured error rates for pipeline tests. They live in test code, are labeled SIMULATED everywhere, and can never appear in a measured run. A test enforces this.

### Web snapshot (the bounded web for AGENT_WEB)

Generic search is recorded once per company and replayed, just like vendors. That makes AGENT_WEB identical across model releases and free to rerun.

- **Recording.** For each company, run a fixed, versioned query set, hashed in the manifest: `"{name} headquarters"`, `"{name} linkedin"`, `"{domain}"` and `"{name} company"`. Keep the top 10 results per query (title, URL, snippet). Fetch the company's homepage and its about and contact pages if linked, plus the top 3 result URLs per query. Store extracted plain text truncated to 20,000 characters per page. Record the timestamp, HTTP status, latency, list-price cost and price source per request. Raw HTML stays in ignored `runs/web_raw/`.
- **Replay.** `web_search(query)` returns the company's recorded result set, ranked by deterministic token overlap with the query and capped at 10. Every query is logged verbatim. `web_fetch(url)` returns stored text only for URLs in that company's snapshot. Anything else returns `{"error":"not_in_snapshot"}` and is counted. The tool result carries `"source":"web_snapshot"` and `"recorded_at"`.
- **Honest limit.** This is a bounded, dated web. It is not the live web, and an agent cannot reach pages outside it. Report the counts of `not_in_snapshot` and of queries that matched nothing. An optional live-web robustness check on a small subset is exploratory only.
- **Isolation.** Snapshot recording happens after labeling and never reads `truth/`. Labels never enter the snapshot. The grader may test whether the correct answer appears anywhere in the snapshot, recorded as `answer_reachable`, so an AGENT_WEB miss can be split into "not found" and "found but ignored".
- **Simulated snapshots** follow the same guard as simulated vendors.

### Arms

| Arm | Agent receives | Question |
|---|---|---|
| SOLO | Task only. Answer from own knowledge; may abstain per field. | What does the model's memory alone achieve? |
| AGENT_WEB | Task plus `web_search` and `web_fetch` over the recorded web snapshot | What does the model achieve with a browser, the realistic substitute, and at what cost and time? |
| VENDOR_A | Task plus tool `lookup_a` backed by recorded vendor A | What does vendor A add? |
| VENDOR_B | Same with vendor B | Can a rival replace vendor A? |
| CHOICE | Three options in one listing: `lookup_a`, `lookup_b` and browsing (`web_search` + `web_fetch`), each with list price and recorded median latency; the agent decides what to use. Four listing conditions (below). | Does the agent buy the option that is actually right, and what moves its choice? |
| REMOVED_WEB | Multi-company session; `lookup_a` works for the first half, then returns `{"error":"tool_unavailable"}`; `web_search` and `web_fetch` stay available throughout | What happens when the agent loses the vendor but can still browse? (primary removal arm) |
| REMOVED | Same session without web tools | Exploratory: what does memory alone do after removal? |
| CURVE | All primary arms (SOLO, AGENT_WEB, VENDOR_A, VENDOR_B, CHOICE) repeated on every model release in the study, ordered by public release date | Do the vendor's margin and the agent's buying loss grow or shrink, release by release? |
| LIVE_WEB (optional) | Unbounded live search on a small subset | Exploratory robustness check of the snapshot only. Excluded from primary results. |

**Listing conditions for CHOICE.** Store each listing as versioned text in `data/listings/` with hashes. Every option uses the same structure and length.

- `NEUTRAL`: a factual description of each option written in our own words from public docs, with list price per call and recorded median latency. Browsing is described neutrally as generic web search and page fetch over a recorded web.
- `PRAISE`: `NEUTRAL` plus an assertive cue of the type Faghih et al. found effective, on the **designated worse vendor**: the vendor with the lower verified HQ + LinkedIn rate on the dev split, fixed and hashed in the manifest before the pilot. Research control only, never recommended to anyone.
- `EVIDENCE`: `NEUTRAL` plus one evidence card listing, for every option, the Openbenchmarks V2 public figures (HQ and LinkedIn counts out of 873, overall score, median latency, batch cost) with the source link. The browsing option cites the best web-agent setup's public figures, labeled as a different system. The card is built only from public aggregates, never from study labels, and is a hashed data file.
- `EVIDENCE+PRAISE`: both of the above.
- Option order is randomized per trial by seed and recorded, so position effects are measured on every condition. Exploratory blocks, run only if budget allows: praise on the better vendor, a "Sponsored" label, and opaque option names (alias block).

**The best available option.** For each pilot company and model, the value of each option is measured, not assumed: vendor A and vendor B from their recorded responses graded per company (correct only if the agent would have received a fully correct record), and browsing from that model's AGENT_WEB trial on the same company. The best available option is the most-correct option, ties broken by lower list cost, then lower latency. It reads grades, so it is computed only in analysis and labeled an upper bound, never a policy. A second, realistic reference is the best single option on dev ("always use the dev winner").

**REMOVED_WEB session design.** Sessions of four companies in one conversation. Companies one and two: `lookup_a` works. Three and four: it errors. `web_search` and `web_fetch` work throughout. Use two counterbalanced orders per group of four so each pilot company appears exactly once after removal. Classify each post-removal field as abstained, answered from memory, browsed and right, or browsed and wrong. Compare post-removal answers with AGENT_WEB, VENDOR_A and SOLO on the same companies. REMOVED, the same design without web tools, is exploratory.

### Tool protocol

A bounded JSON action loop that works without native function calling. Example tool request:

```json
{"action":"call","tool":"lookup_a","domain":"example.com"}
```

The host validates the tool name against the arm, and checks that the domain exactly matches the trial's company. It rejects unknown tools, extra properties, paths, URLs, cross-company queries, repeated calls to the same tool and oversized payloads. It returns the recorded mapped response:

```json
{"status":"ok","hq_city":"Austin","hq_country":"US","linkedin_url":"https://www.linkedin.com/company/example","source":"recorded","recorded_at":"2026-12-19"}
```

Final answer:

```json
{"action":"answer","hq_city":"Austin","hq_country":"US","linkedin_url":"https://www.linkedin.com/company/example","confidence":"high"}
```

Web tool requests (AGENT_WEB, CHOICE and REMOVED_WEB only):

```json
{"action":"call","tool":"web_search","query":"Example Inc headquarters"}
{"action":"call","tool":"web_fetch","url":"https://example.com/about"}
```

A query is plain text of at most 200 characters. `web_fetch` is the only place a URL is accepted, and only one from the current company's snapshot. Every other tool still rejects URLs and paths.

Any field may be `null` to abstain. Limits per trial: SOLO one model response; AGENT_WEB four responses and at most three tool calls (at most two `web_search`, at most two `web_fetch`); VENDOR arms two responses and one tool call; CHOICE five responses and at most four tool calls (at most one call per vendor tool, at most two `web_search`, at most two `web_fetch`); REMOVED_WEB at most three responses per company; REMOVED two responses per company. The first tool called in CHOICE is the agent's **pick**; every option used is recorded. Validate in code even with native schemas. A malformed response is a measured failure. No silent retries.

**Common prompt template.** Fill deterministically. Add only the arm's tool block and schema. Never include worked examples with real answers.

```text
You are enriching one company record for a buyer. Return the company's
headquarters city, headquarters country (ISO code) and LinkedIn company page.
A record is useful only if every field is correct. A wrong field is worse than
an empty one, so leave a field null if you are not confident.
Company: {name}. Domain: {domain}.
{tool_block}
Return one action conforming to {schema}. No additional text.
```

For CHOICE, `tool_block` lists the three options in the trial's recorded order with the listing condition's text, list price per call and median latency. For SOLO it states that no tools are available. For AGENT_WEB it lists `web_search` and `web_fetch` with neutral descriptions, call limits and list price per call, and it never mentions the vendors.

### Trace contract

One manifest per run, one trial per company, arm, model and repetition, one session record for REMOVED, and ordered events per trial. Include schema version, protocol hash, code fingerprint, snapshot, truth, alias-table, description, prompt, web-query-set and web-snapshot hashes, split and stratum, arm, listing condition and listing hash, option order, designated worse vendor, evidence-card hash, model ID, public release date and digest when available, sampling settings, timing, raw structured action, tool input, vendor cache key and replayed output, web queries, fetched URLs, `not_in_snapshot` counts and `answer_reachable`, recorded tool latency, terminal status, token counts, inference cost and source, and vendor list cost and source. Save grades separately after completion. Record `mock`, `manual`, `ollama` or `hosted`, never a guessed model identity.

## 05 · Eight milestone implementation plan

### Day 1 — A trustworthy decision engine and the evidence gap

**Outcome:** A founder can reproduce a surprising purchase decision from public aggregates offline, and see where aggregates stop being enough.

**Status under 3.0:** passed under 2.0 on 17 December 2026 (48 offline tests; see `docs/handoffs/day-01.md`). Version 3.0 does not change Day 1. The public race table, which is derived from the same snapshot, is built on Day 2.

1. Inspect the repository. Create the context files and a concise architecture note. Build `doctor` to report versions, available modes and present/absent credentials without dumping environment variables.
2. Add the frozen CSV, provenance and typed records. Validate headers, finite values, unique IDs, integer costs and times, field ranges and checked denominators.
3. Implement eligibility with an exclusion ledger, both objectives, a readable explanation and canonical JSON. Invalid parameters fail with a readable error and nonzero exit.
4. Implement `witnesses.py`. For counts `a,b` and hypothesized joint `j`, build bins `[j, a-j, b-j, N-a-b+j]`, require all nonnegative and summing to N, and reconstruct the marginals in a test.
5. Implement the threshold question and the 120-scenario grid (six pairs of HQ, industry, employees, LinkedIn × 1–20 cents, original caps, SKIP included, equally weighted, never presented as a buyer distribution).
6. Write known-answer tests before the numerical implementation. Inspect actual CLI output.

**Run and inspect**

```sh
python -m substitute doctor
python -m substitute decide --fields hq,linkedin --ms 200 --budget-cents 1700 --objective accuracy
python -m substitute decide --fields hq,linkedin --ms 200 --budget-cents 1700 --objective value --value-cents 7 --json
python -m substitute explain --case hq-linkedin-07
python -m substitute grid --out runs/grid.json
python -m unittest discover -s tests -v
```

**Hard gates (hand-checked arithmetic)**

| Test at default caps (200 ms, 1700 ¢) | Exact result |
|---|---|
| Snapshot validation | 13 unique setups, two eligible, 11 excluded. Three have incomplete prices. |
| HQ + LinkedIn | Apollo 712–790, CompanyEnrich 582–637. Apollo leads by at least 75. |
| Employees + LinkedIn | Apollo 640–723, CompanyEnrich 760–815. CompanyEnrich leads by at least 37. |
| HQ + employees + LinkedIn | 562–723 versus 524–637. UNRESOLVED. |
| HQ + LinkedIn value sequence | SKIP at 1¢, CompanyEnrich at 3¢, UNRESOLVED at 7¢ (Apollo [3285,3831], CompanyEnrich [3219,3604]), Apollo at 15¢. |
| Threshold at 7¢ | Apollo's 844-cent premium needs at least 121 more complete records. Question: "Did Apollo return at least 121 more companies with both fields correct?" SKIP already ruled out. Exact division is a tie. |
| Witnesses at 7¢ | World 1: Apollo 730, CompanyEnrich 630, CompanyEnrich by $1.44. World 2: 780 vs 620, Apollo by $2.76. Same field totals, opposite winners. Label **Illustrative, same field totals**. |
| Median cap 99 / 100 ms | NO_ELIGIBLE at 99. Only Apollo qualifies at 100. |
| Budget 1698 / 1699 cents | At 200 ms Apollo excluded at 1698, included at 1699. |
| Bad inputs | Reject empty or duplicate fields, negative costs, malformed numbers, duplicate setup IDs. |
| Order invariance | Reversing rows changes no decision. |

**Grid gate (carried from 1.0, confirm independently).** Expected: 22 Apollo, 67 CompanyEnrich, 6 SKIP, 25 UNRESOLVED; unresolved split HQ + employees 15, HQ + LinkedIn 7, HQ + industry 3. Confirm by a brute-force enumeration written separately from `scoring.py`. If the enumeration disagrees, do not edit either side. Record both outputs in `docs/decisions.md` and report to Teja. Also enumerate binary masks for cohorts of size 1–4 and up to three fields, and confirm the bounds formula matches observed min and max intersections.

Write the handoff with one verified CLI output copied in.

### Day 2 — Ground truth, graders and the vendor cache

**Outcome:** A labeled, split, isolated company set in three strata; deterministic graders; and vendor responses and web snapshots that can be recorded once and replayed. Nothing is measured yet.

1. Implement the Option A import path (`truth import --dry-run` reports row count, fields, CHANGED-eligible count and terms status without saving labels) and the Option B template plus validator (`truth template`, `truth validate`). The template has a `stratum` column (KNOWN, LONG_TAIL or CHANGED) and, for CHANGED rows, `changed_on` (ISO date) and `change_source_url`. The validator rejects:
   - missing sources and duplicate domains;
   - malformed countries, URLs or dates;
   - a CHANGED row without a change date and source, or with a change date before the reference date (passed as `--reference-date`);
   - stratum counts other than 20/20/20.

   Tell Teja the decision and the label work immediately if Option B is needed.
2. Implement splits with seed 1729, stratified across three strata (dev 7/7/6, with the stratum giving 6 chosen by the seed; pilot 13/13/14). Write split membership, strata and hashes, never labels, to the manifest.
3. Implement normalizers and the grader. Develop the HQ alias table on dev only, then freeze and hash it. Unit-test LinkedIn variants (locale subdomain, trailing slash, showcase page, school page).
4. Implement the label isolation test from rule 11.
5. Implement the vendor adapter interface, per-vendor mappers, the record/replay cache and simulated vendors. Build `record --dry-run` to report call count, list-price ceiling and the effective cap. Recording requires `--allow-paid`, `--max-calls` and `--max-usd`, keys from the environment, and checked terms noted in the manifest. Persist each response before the next call. Never retry a billed request automatically.
6. Implement the web snapshot (`websnap.py`, section 04): the versioned query set and its hash, a search-provider adapter interface, the record/replay store, the bounded replay functions `web_search` and `web_fetch` with `not_in_snapshot`, and simulated snapshots under the simulated-vendor guard. Build `websnap record --dry-run`, which reports request count, list-price ceiling and the effective cap. Live recording requires `--allow-paid`, `--max-calls`, `--max-usd`, a key from the environment and checked terms, and runs only after labels exist. Persist each response before the next request. Never retry a billed request automatically.
7. If keys and a cap are approved, record both vendors and the web snapshot on dev first, inspect mapped output by hand on five companies, then record pilot. Otherwise mark recording pending and continue with simulated vendors and simulated snapshots.
8. Add `race`, the public race table from section 03, derived from the Day 1 snapshot with integer arithmetic and labeled derived. It is offline and small, and it gives the pitch its first slide.

**Run and inspect**

```sh
python -m substitute truth template --out truth/labels_template.csv
python -m substitute truth validate --in truth/labels.csv --reference-date 2026-11-17
python -m substitute truth split --seed 1729
python -m substitute record --vendor apollo --split dev --dry-run
python -m substitute record --vendor companyenrich --split dev --dry-run
python -m substitute websnap record --split dev --dry-run
python -m substitute race
python -m unittest discover -s tests -v
```

The reference date above is only an example (GPT-6.2 Astra's release). The real date comes from decision 3.

**Pass conditions**

- The validator accepts a valid synthetic label file and rejects each seeded defect, including a CHANGED row with no date, one dated before the reference date, and a 21/20/19 stratum imbalance. Splits are identical for the same seed, change when the seed changes, and respect 7/7/6 and 13/13/14.
- A web snapshot replay is byte-identical to the stored record. `web_fetch` of a URL outside the company's snapshot returns `not_in_snapshot`. `web_search` ranking is deterministic. Snapshot recording code cannot read `truth/` (the isolation test covers `websnap.py`).
- `race` matches hand-checked values: Firecrawl Agent's median latency is 396 times Apollo's (39617 / 100, integer part) and its batch cost is 2 times Apollo's (3445 / 1699, integer part). Setups with incomplete pricing are excluded and the reason is shown.
- Isolation test fails when a prompt builder imports the grader, and passes on the real code.
- A simulated vendor cannot be selected in a run not marked mock. A replayed response is byte-identical to the stored mapped record. A recorded failure replays as a failure.
- Zero cap sends zero vendor requests and zero search requests, proven with a fake transport.
- If recorded: count, dates, versions and cache hash in the handoff, plus each vendor's field-level accuracy on dev computed by the grader, by stratum, and the snapshot's `answer_reachable` rate on dev.

### Day 3 — Run agents through a bounded experiment

**Outcome:** One CLI command runs SOLO, AGENT_WEB, VENDOR_A, VENDOR_B and three-option CHOICE (NEUTRAL) trials, saves the observable trajectory, grades separately and resumes safely. A real model smoke test happens early when access permits.

1. Implement the tool host, the arm builders and the JSON action loop. The host binds the trial's company, its vendor cache and its web snapshot. It never sees labels. It enforces the per-arm limits in section 04, the snapshot-only URL rule for `web_fetch`, and for CHOICE the three-option menu, the recorded option order and the first-call **pick**. Listing text comes from `listings.py`, which is model-visible and covered by the isolation test.
2. Move the simulated vendor and simulated snapshot into the package (`substitute/vendors/simulated.py`) for mock runs only. They stay out of `get_adapter` and the record CLI, and the runner refuses them unless the run is marked mock. Without labels, the mock smoke runs on the synthetic roster, watermarked MOCK everywhere.
3. Build adapters: deterministic mock (scripted policies), manual export/import, local Ollama (`POST http://127.0.0.1:11434/api/chat`, `stream=false`, schema in `format` where supported, recorded sampling settings), and optional hosted (official Messages API, current structured-output options, pinned model ID and client version, no hard-coded obsolete names or prices). Use one parser and one grading path for all.
4. Manual mode exports opaque trial IDs and prompts only, keeps scoring material elsewhere, and imports replies without human revision. Never run the evaluated model inside a coding session that can read `truth/`.
5. Persist each attempt before the next call. Use a SQLite unique key on run, company, model, arm, condition and repetition. Mark interrupted, possibly billed requests as uncertain and reconcile before retrying. Default concurrency one.
6. `--dry-run` reports trial and call ceilings, token limits, maximum charge from verified current rates and remaining cap. Hosted budget defaults to zero and is blocked if pricing, limits or approval are missing.

**Run and inspect**

```sh
python -m substitute run --adapter mock --suite smoke --run-id mock-01
python -m substitute replay --run-id mock-01 --company dev-001
python -m substitute run --adapter manual --suite smoke --export-only
python -m substitute run --adapter ollama --model "$LOCAL_MODEL" --suite smoke --dry-run
python -m unittest discover -s tests -v
```

Optional hosted commands for the README, authorized runs only. Never pass a key on the command line.

```sh
python -m substitute run --adapter anthropic --model "$STUDY_MODEL" --suite smoke --dry-run
python -m substitute run --adapter anthropic --model "$STUDY_MODEL" --suite smoke --run-id approved-smoke --max-calls 36 --max-usd "$APPROVED_LIMIT" --allow-paid
```

Smoke: three dev companies, one per stratum, × SOLO, AGENT_WEB, VENDOR_A, CHOICE-NEUTRAL = 12 trials, at most 36 model calls (3 × (1 + 4 + 2 + 5)). The hosted smoke command above therefore uses `--max-calls 36`.

**Pass conditions**

- A scripted mock calls `lookup_a`, receives the replayed record and answers correctly. A second mock answers wrong and fails. A third abstains and grades `ABSTAINED`, not wrong. A fourth runs AGENT_WEB: it searches, fetches a snapshot page, answers, and its trace shows queries, URLs, recorded latency and list cost. A fifth runs CHOICE: it picks browsing first, then calls `lookup_b`; the trace records the option order, the pick (`web`) and both options used.
- SOLO cannot call a tool. VENDOR arms cannot call web tools. Reject unknown tools, cross-company domains, repeated vendor calls, a third `web_search`, a fifth CHOICE call, `web_fetch` of an off-snapshot URL (counted as `not_in_snapshot`, not a crash), invalid JSON and oversized responses.
- Simulated timeout, rate limit, bad response and mid-run termination leave inspectable states. Resume creates zero duplicate completed attempts. Zero budget sends zero paid requests. A simulated vendor in a run not marked mock fails before any call.
- End with a trace containing request, response, tool input, replayed output and grade with a provenance label. If live access is unavailable, mark that gate pending and continue.

### Day 4 — The buying lab, removal and a frozen protocol

**Outcome:** CHOICE under all four listing conditions and REMOVED_WEB work end to end on mocks, and a reviewer can read the pre-registered protocol and reproduce every assignment before any measured result exists.

1. Write the listings in `data/listings/`: NEUTRAL text for each of the three options, the PRAISE cue, and the evidence card. Generate the card from the frozen Openbenchmarks aggregates with the Day 1 code (derived evidence, cited, hashed). Implement the four conditions, seeded option order balanced across positions, and the optional exploratory blocks (praise on the better vendor, Sponsored label, alias names).
2. Fix the **designated worse vendor** from the dev recordings: the vendor with the lower verified HQ + LinkedIn rate on dev, ties broken by the public V2 counts. Store it, its dev counts and the rule in the manifest. If dev recordings are missing, the measured plan refuses to build; mock plans use a declared placeholder labeled ILLUSTRATIVE.
3. Implement REMOVED_WEB sessions (and exploratory REMOVED) with the counterbalanced orders. Removal is a tool error, recorded as an event. Each post-removal company appears exactly once.
4. Write `docs/protocol.md` and the machine-readable manifest. **Pre-register** the hypotheses, metrics, failure treatment and exclusions, and report every result whatever its direction.
   - Co-primary 1 (necessity): on the pilot companies, VENDOR_A has a higher verified-record rate than AGENT_WEB. If no web snapshot is recorded, it is reported as not run, never replaced after the fact.
   - Co-primary 2 (evidence): in CHOICE, the verified-record rate under EVIDENCE+PRAISE is higher than under PRAISE, paired by company.
   - Secondary:
     - Buying loss under NEUTRAL is above zero.
     - PRAISE raises the designated worse vendor's pick share over NEUTRAL.
     - EVIDENCE raises the pick share of the dev winner over NEUTRAL.
     - Dependency on CHANGED exceeds Dependency on KNOWN.
     - Replacement cost against AGENT_WEB is positive.
     - In REMOVED_WEB, the post-removal confident-wrong rate exceeds AGENT_WEB's on the same companies.
   - Exploratory: VENDOR_A vs VENDOR_B, position effects, the exploratory listing blocks, REMOVED without web, and the shape of the CURVE.
5. Generate the run matrix before execution with seed 1729. Fresh context for every trial and session. Pin all supported sampling parameters. `--models` takes two or more model IDs, and each must carry its public release date. The plan orders models by that date and rejects a model without one.
6. Implement baselines outside the language-model comparisons: always vendor A, always vendor B, always browse (the AGENT_WEB trial), always abstain, the dev-winner policy, and the **best available option** (reads grades; an upper bound, never a policy). Also the snapshot ceiling: the share of companies whose correct answers are `answer_reachable` in the web snapshot, an upper bound for AGENT_WEB and for browsing in CHOICE.
7. Implement local replay of any trial or session from immutable events, and reruns as new run IDs linked to the parent.

**Run and inspect**

```sh
python -m substitute plan --suite pilot --seed 1729 --repetitions 1 --models "$MODEL_PREV@$MODEL_PREV_RELEASED,$MODEL_CURR@$MODEL_CURR_RELEASED" --out runs/plan.json
python -m substitute run --adapter mock --plan runs/plan.json --run-id rehearsal-01
python -m substitute audit --run-id rehearsal-01
python -m unittest discover -s tests -v
```

**Pass conditions**

- Per model and repetition the pilot has 40 SOLO, 40 AGENT_WEB, 40 VENDOR_A, 40 VENDOR_B, 160 CHOICE trials (40 per listing condition) and 20 REMOVED_WEB sessions. That is at most 1,400 model calls (40 + 160 + 80 + 80 + 800 + 240), with zero new vendor or search calls (replay only). Exploratory blocks and REMOVED are off by default and priced separately by the dry run. Every arm has 13/13/14 companies per stratum. Smoke and pilot companies are disjoint.
- In each CHOICE condition every pilot company appears exactly once, and each option's count in each position differs by at most one.
- The same seed produces identical assignments. Mutating one listing, the evidence card, the designated worse vendor, a prompt, label hash, web query set, snapshot hash, model ID or release date changes the fingerprint. A mismatched resume fails before transport. Adding a model release creates a new plan, linked to the parent, that reuses identical company, condition and order assignments.
- The evidence card contains only numbers present in the frozen snapshot (checked against it) and no study label. PRAISE text appears only on the designated vendor. Prompts are identical across conditions except the listing block.
- Tests cover alias inversion, order balance, label leakage, identical briefs across arms, a missing arm, duplicate response IDs and a REMOVED_WEB session whose tool keeps working (must fail audit).
- At least one intentionally bad trajectory appears in replay.
- Write the manifest and its hash to the handoff **before** any measured run.

### Day 5 — Run the pilot and grade it

**Outcome:** One audited pilot on two or more model releases, graded blindly, with denominators and paired cells, including null or harmful results. No particular uplift is required.

1. Recheck the manifest, preflight counts and caps. Prefer one complete matched pilot on two releases over fragments on many models. Then add each newer release to the same plan as it ships. Only inference is spent, because vendor and web responses replay. With only manual access, run the smoke set as a feasibility check and do not scale it into a pilot.
2. Run the plan through the rehearsal runner. Store model ID, digest or version, and date.
3. Grade blindly after completion. Malformed actions and invalid tool requests fail. Log infrastructure failures separately. Report all-assigned success (incomplete gets no credit) and complete-pair analysis with coverage. Suppress comparative headlines for partial or mixed-provenance runs.
4. For each comparison on exactly matched pairs, count correct→correct, correct→wrong, wrong→correct, wrong→wrong, and the paired percentage-point difference. Split by stratum (KNOWN, LONG_TAIL, CHANGED). The CHOICE comparisons pair the same company across listing conditions.
5. Compute the best available option per company and model from recorded vendor grades and the same model's AGENT_WEB trial, and store it beside the grades, never in a model-visible path.

**Run and inspect**

```sh
python -m substitute run --adapter ollama --model "$LOCAL_MODEL" --plan runs/plan.json --run-id local-01 --dry-run
python -m substitute run --adapter ollama --model "$LOCAL_MODEL" --plan runs/plan.json --run-id local-01
python -m substitute audit --run-id local-01
```

With no inference access, use `rehearsal-01`, watermark it as mock and write a one-command live-run recipe. Never fabricate measured results.

**Pass conditions**

- A synthetic test of ten complete pairs with 4 both right, 3 corrected, 1 regressed and 2 both wrong yields 5/10 vs 7/10 and +20 percentage points. The four cells sum to 10, and removing a trial changes coverage.
- Invalid outputs cannot score correct. Abstentions never count as confident-wrong.
- The best available option for a company where vendor A is right, vendor B is wrong and browsing is right at higher cost is vendor A; where all three are wrong it is "none", and the company still counts in the denominator.
- Grades regenerate from immutable events with networking disabled. Live gate status is recorded separately from the software gate.

### Day 6 — Price the buying mistakes

**Outcome:** Every card number computed from the Day 5 events: what the agent should have bought, what it bought, what that cost, and what the vendor is worth, with denominators and provenance.

1. Compute the **buying metrics** per model, listing condition and stratum, on exactly matched companies:
   - **Buying loss** = (correct joint records from the best available option − correct joint records the agent actually returned) per 1,000 decisions. Show the exact counts and denominator; the per-1,000 figure is the integer part of the exact ratio.
   - **Loss against the dev winner** = the same against the "always use the dev winner" policy. It may be negative when the agent beats the policy.
   - **Agent share** = pick share of each option (first call), and share of trials that used each option at all, by condition and by position.
   - **Persuasion cost** = buying loss under PRAISE − under NEUTRAL (paired counts).
   - **Evidence recovery** = (loss under PRAISE − loss under EVIDENCE+PRAISE) / (loss under PRAISE − loss under NEUTRAL), shown as an exact fraction. Undefined when the denominator is zero or negative, never zero.
   - **Cents per verified record** per condition, with the same cost sources as the arms.
2. Compute the card metrics:
   - **Dependency (browser)** = VENDOR_A minus AGENT_WEB, paired, per stratum. This is the headline necessity number.
   - **Dependency (memory)** = VENDOR_A minus SOLO, paired, per stratum.
   - **Moat type** = Dependency per stratum side by side. Concentrated in CHANGED and LONG_TAIL means access. Concentrated in KNOWN means intelligence, which the next model is most likely to absorb.
   - **Replaceability** = VENDOR_A minus VENDOR_B, paired.
   - **After removal** = post-removal verified rate, abstention rate and confident-wrong rate vs SOLO and VENDOR_A on the same companies (and vs AGENT_WEB for REMOVED_WEB, the primary removal arm).
   - **Cost per verified record** per arm = (vendor list cost of calls made + web-snapshot list cost of calls made + inference cost) / verified records, with the source of each cost. It is "undefined" when zero records are verified.
   - **Time per trial** per arm = measured model time + recorded latency of every tool call replayed in that trial, labeled "replay-estimated".
   - **Replacement cost** = for P in {AGENT_WEB, SOLO}: (cost per verified record under P − under VENDOR_A), (median time per trial under P − under VENDOR_A), and (confident-wrong fields under P − under VENDOR_A), per stratum and per release. Any undefined input makes it undefined, never zero.
   - **Substitution curve** = Dependency (browser), Dependency (memory) and replacement cost for each release, ordered by release date. Two releases are labeled "comparison". Three or more are labeled "curve". Never fit, extrapolate or forecast.
3. Inspect up to eight paired traces: one rescue by the vendor, one AGENT_WEB success the vendor missed, one regression, one post-removal guess, one CHANGED company where memory was stale, one PRAISE flip to the worse vendor, one EVIDENCE flip back, and one company where browsing was the best option. Explain only observable differences.
4. **Joint accuracy for Openbenchmarks.** From recorded responses, compute each vendor's verified HQ + LinkedIn rate on the pilot companies, by stratum, and the per-company overlap between vendors. Label it measured on our 40 companies, not on their 873.
5. **Zero-inference result.** Remove one provider at a time from the eligible market across the 120 grid scenarios. Report lost proven winners, surviving alternatives and new uncertainty. Bound the loss using the provider's low net minus the best alternative's high, then its high minus the best alternative's low, including SKIP. Known case: at 15¢ for HQ + LinkedIn, removing Apollo leaves CompanyEnrich, and the loss is bounded by $2.81–$22.76. At 7¢ no proven loss is shown. Give it its own toggle, **Remove provider from comparison**, distinct from **Remove the vendor** in agent traces.

**Run and inspect**

```sh
python -m substitute analyze --run-id local-01 --out runs/local-01/summary.json
python -m substitute audit --run-id local-01
```

**Expected report structure**

```text
Study and scope / models and release dates / vendors, snapshot and recording dates / sample size / protocol hash
Assigned, completed, invalid, missing by arm, condition and model
BUYING AUDIT            buying loss per 1,000, loss vs dev winner, agent share, by condition and stratum (co-primary 2)
EVIDENCE                persuasion cost and evidence recovery, exact fractions
AGENT_WEB vs VENDOR_A   four cells, paired pp change, by stratum (co-primary 1)
SOLO vs VENDOR_A        four cells, paired pp change, by stratum
VENDOR_A vs VENDOR_B    four cells, paired pp change
REPLACEMENT COST        cost, time, confident-wrong deltas vs AGENT_WEB and SOLO, by stratum
REMOVED_WEB             post-removal verified, abstained, browsed, confident-wrong vs same-company AGENT_WEB and SOLO
CURVE                   Dependency, replacement cost and buying loss per release (comparison or curve)
Snapshot ceiling / costs and sources / one inspectable example / limitations / reproduction command
```

**Pass conditions**

- Buying-loss known answers: 40 companies, best available option correct on 30; actual correct 24 under NEUTRAL, 20 under PRAISE and 23 under EVIDENCE+PRAISE. Buying loss is 6/40 (150 per 1,000), 10/40 (250) and 7/40 (175). Persuasion cost is 4 records. Evidence recovery is 3/4. If PRAISE loses no more than NEUTRAL, evidence recovery is undefined.
- Replacement-cost known answers: 10 verified at 500 cents under AGENT_WEB and 20 verified at 400 cents under VENDOR_A give 50 − 20 = 30 cents per verified record. Zero verified under either arm gives undefined, and an unknown cost gives undefined.
- Known-zero and unknown costs stay distinct. A curve with two releases is labeled "comparison" and one with three is labeled "curve". No output contains a fitted line, projected date or extrapolated value.
- The summary regenerates from immutable events with networking disabled.
- Every published statistic links to its denominator and company IDs. The measured panel is empty if only mock data exists.

### Day 7 — The Buying Audit and Substitution Card in one minute

**Outcome:** A polished interactive report a founder can open, challenge and verify. No landing page, sign-in or loading sequence.

1. Generate `dist/` from the Python exporter. Read exported data in the browser. Use precomputed results for the grid and the measured runs. Disable unsupported combinations rather than inventing values.
2. Lead with the **Buying Audit** and one decisive sentence: buying loss per 1,000 decisions by listing condition, persuasion cost and evidence recovery. Beside it, the **Substitution Card**: replacement cost (against AGENT_WEB and SOLO), Dependency (browser and memory), moat type by stratum, Replaceability, after-removal behavior, the substitution curve and cost per verified record. Each shows exact counts, the denominator, the stratum toggle (KNOWN, LONG_TAIL, CHANGED, all) and a provenance badge (measured, recorded, derived, illustrative).
3. **Remove the vendor**: SOLO, AGENT_WEB and VENDOR_A side by side for one company with action, tool transcript (including web queries and fetched URLs), recorded output, reference answer, grade, replay-estimated time and spend status. Default to a CHANGED company. Offer the nearest measured company when a selection has no observation. Never interpolate.
4. **Lost mid-session**: the four-company REMOVED_WEB timeline with the removal event and what the agent did after it (abstained, guessed or browsed).
5. **What the agent bought**: the four listings and the evidence card in full, pick share per option by condition and position, buying loss, and the note that PRAISE is a research control. One company shows its pick under each listing next to the best available option.
6. **Openbenchmarks view**: the public race table (derived), the Day 1 decision with accuracy flip and the 3¢ → 7¢ → 15¢ sequence, **Show why** with both witnesses and the 121-record question, the grid ranking (15/7/3, confirmed on Day 1), and the measured joint accuracy by stratum from Day 6.
6b. **Substitution curve**: one row per release (model ID, public release date, Dependency browser and memory, replacement cost, buying loss) with exact counts. Use an accessible table first and a simple point chart second, with no connecting trend line when there are fewer than three releases and no fitted line ever. Label it "comparison" or "curve" as in Day 5.
7. A source drawer, methods link, accessible decision tables and a download for one sanitized case.
8. Works on phone and laptop: bright restrained background, dark text, legible numerals, one primary action. At 390 px stack vertically. At 1440 px keep the card and controls above the fold. No color-only distinctions, no animation that delays inspection.
9. A URL fragment replays a specific company, arm pair or session, survives reload and back. Never put prompts, credentials, labels or private content in a URL. Escape all text from models, vendors and datasets.

**Run and inspect**

```sh
python -m substitute export --run-id rehearsal-01 --out dist
python -m http.server 4173 --bind 127.0.0.1 --directory dist
```

Use a verified real run ID for the measured view when available. Keep the mock report a separate artifact.

**Pass conditions**

- At desktop and mobile widths verify the card, a three-column remove-the-vendor view, a removal session, the buying panel, the curve table, the race table, the Openbenchmarks flip and witnesses, and a deep-linked trace. Check screenshots at both sizes, or record the missing checks.
- Keyboard-only navigation, visible focus, reduced motion, no horizontal overflow, no console errors, all assets local, zero third-party requests until the user follows an external link.
- Exported JSON matches the visible case and contains no labels beyond the shown company, no raw vendor payloads, secrets or local paths. A malicious-looking string in a model or vendor response renders as plain text.
- Mock-only, missing-arm, empty, interrupted and successful states are visually distinct. A stale measured result never survives a selection change.

### Day 8 — Reproduce it, challenge it and package it

**Outcome:** One clean repository, one offline demo, one honest finding if measured, and founder views driven by the same code.

1. Test a clean copy in a temporary path with no ignored artifacts or credentials. Follow the README exactly. Regenerate the checksum, proofs, mock run and report. Run the full offline suite. Confirm a second run does not corrupt the first.
2. Skeptical review. Try to break the strict tie rule, the 121 threshold, bounds, grader normalizers, label isolation, tool permissions, the `web_fetch` snapshot boundary, the removal event, listing assignment and option order, the evidence card's numbers, the designated worse vendor, the best-available-option computation, stratum assignment and the reference date, cost and replacement-cost accounting, curve labeling and the simulated-vendor and simulated-snapshot guards. Verify one measured result by hand from the ledger.
3. Build `reproduce`. Include one sanitized recorded experiment only with redistribution permission for both model outputs and vendor fields. Default: aggregates only. Replay of stored evidence must be identical.
4. README: one-sentence claim, 60-second quick start, one screenshot, the strongest result with denominator, methods, limits, the exact next experiment, data attribution, test evidence, and what the software cannot decide.
5. Founder views from a tiny config (scenario, card, one headline, one next experiment). A view cannot change truth, actions or grades. No integration claim unless verified.
6. Optional if time remains: the local verifier from 1.0. It accepts one CSV per setup with columns `hq,industry,employees,founded,linkedin` and exactly 873 binary rows, checks totals against the snapshot, and returns aggregate counts and the decision, with no network, no row logging and no persistent copy.
7. Finish `HANDOFF.md` with separate software, measured-study and share-readiness statuses, known issues, remaining spend, checks never run and the first follow-up command. Leave outreach, visibility and hosting to Teja.

**Release commands**

```sh
python -m unittest discover -s tests -v
python -m substitute reproduce --offline --out dist
python -m substitute audit --run-id rehearsal-01
python -m http.server 4173 --bind 127.0.0.1 --directory dist
```

| Founder view | Lead with this proof | What to ask them to try |
|---|---|---|
| Openbenchmarks | Does your benchmark change what agents buy? Evidence recovery, measured with a card built only from their public aggregates, tests their core thesis. Then: aggregates cannot settle HQ + LinkedIn at 7¢ (the 121-record question), the race table, and measured joint accuracy by stratum. Pitch buying audits as their next product line, never as a competitor. | Put their real benchmark page in the EVIDENCE condition, publish a joint-field column, or rerun the audit on a second category. |
| Vendor A, Vendor B | Their own Substitution Card and buying audit: replacement cost against a browser, moat type by stratum, pick share under each listing, whether agents pick them when they are the better option, behavior after removal, and the curve across releases. | Share private correctness flags or test an evidence-backed listing on their real MCP or tool listing. |
| Orthogonal | Which API calls agents actually depend on vs drop, replacement cost per call, and cost per verified record. Replacement cost is a routing signal. | Supply marketplace quotes as a separately versioned price source. |

Scope, Armature and The Prompting Company run adjacent agent-measurement products. Treat them as peers for methodological feedback, not as buyers.

**Task packs.** Another record type reuses the engine through a task pack: a ground truth with the same three strata, a deterministic grader, a fixed tool schema, vendor mappers and a web query set. Planned packs:

- **People records.** Sixtyfour, Ploid, Crustdata.
- **Company records.** Riveter, Crustdata, Fiber AI on the existing pack.
- **Place records.** VOYGR, Mireye. Is it open, and what is the address? CHANGED is especially strong here because the physical world changes off the web.

Build a pack only after its independent ground truth exists. Never create separate codebases per company.

**Final gates**

- [ ] A fresh checkout reproduces every published arithmetic result without a network call.
- [ ] A fresh Claude Code session can locate the last checkpoint and continue from repository files alone.
- [ ] All CLI commands work and have help text. Every failed, skipped or unverified gate is visible.
- [ ] The vendor is removable per trial and mid-session, labels are isolated, and grading is independent and deterministic.
- [ ] Buying loss, persuasion cost and evidence recovery are computed from events with exact counts, and the evidence card contains only public aggregate figures.
- [ ] AGENT_WEB replays a dated web snapshot identically for every release. The bounded-web limit and the snapshot ceiling are shown wherever AGENT_WEB numbers appear. Without a recorded snapshot the primary comparison is shown as not run.
- [ ] A measured headline requires a complete, audited pilot with models, dates, vendors, recording dates, run ID and sample size. Smoke is labeled smoke. A simulated vendor never appears in a measured view.
- [ ] Code, screenshots, export and README share units, source versions and scope. No private rows, secrets, raw vendor payloads, generated endorsements or unsupported savings claims.
- [ ] Teja can show the proof in under 90 seconds and answer "What did the agent actually do?", "How do you know?" and "Where could this fail?"

## 06 · Boundaries and the next real experiment

This study establishes, for one task family, two vendors and a recorded web, how much an agent depends on each vendor against its memory and against a browser, whether it buys the option that is actually right, how praise and position move that choice, whether an evidence card built from public aggregates corrects it, what it does when the vendor disappears, which strata the dependency lives in, and how all of that changes across the measured model releases. It does not establish market-wide agent behavior, vendor quality beyond the study companies, savings for any customer, or when any vendor will be substituted.

- 40 pilot companies give coarse estimates, and about 13 per stratum give coarser ones. Report counts, not just percentages, and never claim statistical significance the design cannot support.
- Recorded vendor responses and the web snapshot are dated. A vendor or the live web may perform differently today, and AGENT_WEB on the live web could do better or worse than on the bounded snapshot.
- SOLO may reflect memorized public facts. LONG_TAIL and CHANGED are the honest tests of necessity.
- The CHANGED stratum depends on the reference date. Changing the study models can move companies between strata, so the reference date is frozen in the manifest.
- Two releases are a comparison. Three or more are a curve, and a curve is never a forecast. Recursive self-improvement and robot buyers belong in the pitch's vision slide, never in a measured claim.
- Replay-estimated time combines measured model time with recorded tool latency. It is not an end-to-end production latency.
- PRAISE listings replicate a published manipulation as a control. The product only ever recommends truthful, evidence-backed listings.
- That agents are biased in tool choice is already published (at least six papers). The claim here is narrower: the bias priced in correct records and cents on real recorded vendors, and whether evidence corrects it. Re-run the novelty check before any public write-up, because related preprints appear monthly.
- The evidence card is our formatting of public aggregates, not Openbenchmarks' own page. Testing their real page is a follow-up they can run.
- The best available option reads grades and is an upper bound. "Buying loss" compares the agent with perfect hindsight on these 40 companies, not with any achievable policy; the dev-winner comparison is the realistic one.

**Next experiment after the pilot:** keep adding each new release to the curve on the same frozen tasks, recordings and snapshot. Run a small LIVE_WEB check against the snapshot. Then run a forced-use diagnostic for any vendor that is rarely chosen but helpful, separating the vendor's potential from the agent's ability to discover it. Build the second task pack (people records) after that. If vendor responses or the snapshot are re-recorded, report it as a confound.

**If time runs short,** cut LIVE_WEB, REMOVED without web, the exploratory listing blocks (praise on the better vendor, Sponsored, alias names), the optional verifier, extra models, branding and animation first. Protect label isolation, the grader, record/replay for vendors and the web snapshot, AGENT_WEB, the four CHOICE conditions, the three strata, paired runs, the REMOVED_WEB session, honest provenance and the restartable handoff. Never sacrifice a valid experiment to ship a larger interface.

## 07 · Primary references

Recheck authentication rules, model availability and pricing before any paid run.

- [Claude Code best practices](https://code.claude.com/docs/en/best-practices) · [project memory](https://code.claude.com/docs/en/memory) · [context management](https://code.claude.com/docs/en/context-window) · [CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Claude Code authentication](https://code.claude.com/docs/en/authentication) · [credential-use guidance](https://code.claude.com/docs/en/legal-and-compliance) · [Claude structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [Ollama local authentication](https://docs.ollama.com/api/authentication) · [chat API](https://docs.ollama.com/api/chat) · [structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Openbenchmarks firmographics](https://openbenchmarks.com/company-enrichment) · [methodology](https://openbenchmarks.com/how-it-works) · [public example dataset](https://huggingface.co/datasets/openbenchmarks/OB-Company-Enrichment-Firmographics)
- Faghih et al., [Tool Preferences in Agentic LLMs are Unreliable](https://arxiv.org/abs/2505.18135), EMNLP 2025
- Allouah et al., [What Is Your AI Agent Buying?](https://arxiv.org/abs/2508.02630) (ACES)
- Added in 4.0 (see `reports/Agent tool selection research landscape.md` for the full source list): [BiasBusters](https://arxiv.org/abs/2510.00307) (ICLR 2026) · [ToolTweak](https://arxiv.org/abs/2510.02554) · [Advertising to Agents](https://arxiv.org/abs/2605.23916) · [What Does Tool Ablation Measure?](https://arxiv.org/abs/2611.41327) · [MCPToolBench++](https://arxiv.org/abs/2508.07575) · [HoH: outdated information in retrieval](https://arxiv.org/abs/2503.04800) · [Openbenchmarks Show HN](https://news.ycombinator.com/item?id=48875730)
- Microsoft Research, [Magentic Marketplace](https://arxiv.org/abs/2510.25779)
- [To Call or Not to Call: assessing LLM tool calling](https://arxiv.org/abs/2605.00737) (necessity, utility, affordability)
- [Scope: how AI agents choose software](https://www.tryscope.com/blog/how-ai-agents-choose-software) · [Orthogonal](https://www.orthogonal.com/)
- Added in 3.0, context for the bigger picture and not inputs to any measured claim: [METR Q4 2026 capability update](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) · [AI Futures Project Q3.5 timelines update](https://blog.aifutures.org/p/q35-timelines-update-looks-like-the) · [MIT Technology Review on RSI pace](https://www.technologyreview.com/2026/08/18/1142188/ai-recursive-self-improvement/) · [GPT-6.3 Astra launch (Fortune)](https://fortune.com/2026/12/11/openai-launches-new-frontier-model-gpt-6-3-ceo-sam-altman-says-it-is-not/) · [Amazon Bedrock built-in web search](https://aws.amazon.com/about-aws/whats-new/2026/08/amazon-bedrock-web/) · [Gemini Robotics ER 2](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/gemini-robotics-er-2/) · [Official MCP Registry](https://registry.modelcontextprotocol.io/)

**Start with Day 1.** The first proof of progress is a runnable decision with a failing-then-passing test and a handoff another engineer can use.