# Decisions (append-only)

## 2026-12-17 · Day 1

**D1. Founding year is rejected in `decide`, not silently mixed.** It was checked for 871 companies,
not 873. The joint-bounds formula needs every count over the same cohort. `--fields founded`
fails with a readable error that names 871. Rejected alternative: allowing it with N=871. The
two missing companies are unknown, so the bounds would be wrong.

**D2. Touching bounds are a tie.** When one option's low equals another's high, the strict rule
gives no winner. The pair is reported as `kind: tie` and the decision as
`unresolved_reason: tie`. This follows the plan: "Exact ties are unresolved with a tie reason".

**D3. Accuracy with a single eligible provider wins "by eligibility"** (`basis: sole_eligible`,
no margin). With the value objective a single provider is still compared against SKIP at [0,0],
because the value objective includes SKIP.

**D4. Witness worlds.** The plan's World 1 (730/630) and World 2 (780/620) for hq-linkedin-07 are
hand-chosen. No derivation rule reproduces them, so they live in `data/witnesses.json` as
curated illustrative data. Code checks that each is feasible and that its outcome is right.
They apply only at default caps. Every unresolved two-field case also gets generated
"extreme" worlds (each contender at its best, the others at their worst). Witnesses for three
or more fields are not built yet; the output says so.

**D5. The threshold question picks the pricier provider as the "premium" one.** Ties on cost
fall back to the higher upper bound, then the id. It is produced only when exactly two
providers remain contenders and SKIP is ruled out. Otherwise the missing comparisons are
listed instead.

**D6. `--value-cents` must be at least 1.** At zero every record is worthless and the premium
threshold divides by zero. Zero is rejected with a readable error.

**D7. ASCII-only text output** (`<=`, `cents`), so Windows consoles and pipes never fail on
encoding. JSON output is ASCII canonical.

**D8. Grid confirmation.** The independent brute force (`tests/bruteforce.py`) enumerates 2x2
tables and does not use the bounds formula. Run before `scoring.py` existed, it printed
`apollo 22, companyenrich 67, SKIP 6, UNRESOLVED 25`, with unresolved `hq-employees 15,
hq-linkedin 7, hq-industry 3`. This equals the plan. `scoring.py` agrees scenario by
scenario (test_grid). No disagreement to report.

**D9. Git.** The repository was initialized locally with `core.autocrlf=false`.
`.gitattributes` marks `data/*.csv -text` so the pinned hash survives checkout on any OS. No
commit was made without Teja's authorization. The handoff records content hashes instead.

**D10. Live-page check.** On 2026-12-17 the live V2 page matched the snapshot for Apollo and
CompanyEnrich. The model-only baseline (GPT-6.3 Astra, 49.0%) was recorded in data/SOURCE.md
as context. It is not a study arm.

## 2026-12-17 · Plan 3.0 (owner-approved)

**D11. Plan bumped from 2.0 to 3.0 at Teja's explicit request.** The 2.0 text is archived byte-identically at
`docs/plan-history/SUBSTITUTE_7_DAY_BUILD_v2.0.md` (SHA-256 c6cc277c7dc2ad7b7c9ab25766e2440df49ee7874d8586bc1d555a453107c602).
The plan used to call itself immutable. It is now versioned and changes only through an owner-approved version bump
recorded here. Day 1 is unaffected: the same gates, the same 48 tests, still passing.

Why: SOLO (the model with no tools) is not how agents run by 2027. Model APIs bundle web search, and new releases
arrive roughly monthly (GPT-6.2 Astra on 2026-11-17, GPT-6.3 Astra on 2026-12-11). Openbenchmarks' own public data
already shows agentic web setups beating databases on accuracy (Firecrawl Agent 95.9% vs Apollo 88.5%) at 396 times
the median latency and 2 times the batch cost. A vendor's realistic rival is the same model with a browser.

The four changes, each landing on the day noted:
1. **AGENT_WEB arm over a recorded web snapshot** (Day 2 records the snapshot; Day 3 adds the tool host; Day 4 makes
   it the primary hypothesis). It replays identically across releases. It is honestly labeled as a bounded web, with
   `not_in_snapshot` counts and an `answer_reachable` ceiling.
   Rejected: live web search in the primary arm. It is not reproducible across releases, and the confound would
   swamp the curve.
2. **Three strata, KNOWN / LONG_TAIL / CHANGED, 20 each** (Day 2 template, validator and split; Day 5 metrics).
   CHANGED means the HQ or LinkedIn page changed on or after the public release date of the earliest study model,
   which is verifiable, unlike a stated training cutoff. Splits are dev 7/7/6 and pilot 13/13/14.
   Rejected: keeping 30/30 known/long-tail. It cannot separate "intelligence" from "access".
3. **NEXT becomes CURVE** (Days 4–6). Releases are ordered by public release date. Two releases are labeled
   "comparison" and three or more "curve". Nothing is fitted, extrapolated or forecast.
4. **Replacement cost headline** (Day 5 metric, Day 6 card). It reports the cost per verified record, the
   replay-estimated time and the confident-wrong deltas of AGENT_WEB and SOLO against VENDOR_A. Any undefined
   input makes the result undefined.

Smaller consequences:
- Smoke grows to 12 trials and at most 30 calls.
- The pilot grows to at most 880 model calls per model and repetition.
- Web-snapshot spend gets its own cap, default zero.
- Decision 2 now includes choosing a search API.
- A `race` command (public race table, derived) is added on Day 2.
- An exploratory REMOVED_WEB variant is added.
- "Task packs" (people, places) are named as the path to other target companies, built only after independent
  ground truth exists.

The primary hypothesis became VENDOR_A vs AGENT_WEB. If no snapshot is recorded, the primary is reported as not run,
and the memory comparison stays secondary. It is never swapped in after the fact.

## 2026-12-17 · Day 2

**D12. Ground truth is Option B (60 hand labels). Option A is rejected.** The only public per-company set is
`huggingface.co/datasets/openbenchmarks/OB-Company-Enrichment-Firmographics`, read 2026-12-17 at commit
`25613be1575867a8dccec3c0c9059c2bbca3c9e4`. It fails three of the plan's conditions:
- it has 10 rows, and the plan needs at least 60 usable;
- it has no change-date column, so CHANGED cannot be checked against the reference date;
- no licence is stated anywhere we could read.

The leaderboard's own scoring set is held out and not distributed. `truth import --dry-run` reproduces this
verdict on any file of that shape, and saves nothing.
Worth noting for the pitch: its slices (`stable_large`, `long_tail`, `rebranded_or_domain_changed`) are
Openbenchmarks' own version of our three strata.

**D13. Split algorithm `sha256-rank-v1`.** Members are ranked by SHA-256 of (algorithm, seed, purpose, stratum,
domain), not by `random.Random`. The result is then identical on every Python version. The stratum that gives
only 6 to dev is chosen by the same hash. Company ids (`dev-001`…, `pilot-001`…) are ordered by a separate
hash, so an id reveals neither the stratum nor the rank. The manifest holds names, domains, strata, ids and
hashes. It never holds labels.

**D14. Vendor prices are derived and labeled as estimates.** Per call:
`ceil(batch_cents x 10000 / 873)` micro-USD from the frozen snapshot. That gives Apollo 19462 and
CompanyEnrich 9794. This is a list-price estimate, not an invoice. It is rounded up, so caps err on the safe
side.
- Apollo's docs do not say whether not-found lookups are billed, so they are counted as billed.
- CompanyEnrich's docs say a 404 is not charged.

**D15. Vendor response handling.**
- Auth, credit and rate-limit statuses abort the run without recording and without retry. They say nothing
  about the vendor's data:
  - Apollo: 401, 403, 422, 429;
  - CompanyEnrich: 400, 401, 402, 403, 422, 429.
- Timeouts, 5xx responses and unparseable bodies are recorded as failures and replay as failures.
- An Apollo response with an absent or empty `organization` maps to `not_found`. The docs do not state the
  not-found shape, so confirm this by hand on the dev recording.
- Country values pass through as each vendor returns them: Apollo gives a full name, CompanyEnrich an ISO
  code. Interpreting them is the agent's job; the grader takes ISO codes plus the frozen alias table.
- A request whose outcome is unknown (the process died mid-call) stays "uncertain" and is never resent
  automatically, because it may have been billed.

**D16. LONG_TAIL size rule: PROPOSED, awaiting Teja.** A company is LONG_TAIL if it is not CHANGED and either:
- it has no English Wikipedia article; or
- it is privately held, or a subsidiary, with at most 200 employees on its LinkedIn page.

Wikipedia presence stands in for "widely covered", which is what SOLO's memory depends on. Teja confirms or
replaces this rule here before labeling starts.

**D17. Web snapshot (query set `q1`).**
- Four fixed templates, top 10 results each.
- Pages fetched: homepage, the first same-site about and contact links, and the top 3 results per query.
  Page text is cut at 20,000 characters.
- robots.txt is honored. A 4xx means no rules; a 5xx or network error means disallowed.
- Every URL and redirect hop must resolve to a public address (SSRF guard).
- Replay serves only what was recorded: any other URL returns `not_in_snapshot`, and search is ranked by
  deterministic token overlap.
- Brave Search is a **candidate** adapter only. Its price is unknown until given with a source, which blocks
  live recording. Choosing the provider is decision 2.

**D18. `race` definitions.**
- The base is the fastest database setup with complete published pricing (Apollo).
- Multiples are the integer parts of the exact ratios, and the ratios are printed next to them. Text output
  shows `<1x` when a setup is cheaper or faster than the base.
- Setup types (database or web_agent) are our classification from each provider's public description, read
  2026-12-17 and stored with source URLs in `data/setup_types.json`.
- The model-only figure (GPT-6.3 Astra, 49.0%, no search) is shown as context and is never a study arm.

**D19. How label isolation is enforced.**
- `tests/isolation.py` takes the import closure of every model-visible module, including those not yet
  written (prompts, tools, policies, adapters, runner, ledger).
- It fails if any of them reaches `substitute.truth` or `substitute.grading`.
- It also fails on any mention of `truth/` or the label files in a model-visible module, and on any dynamic
  import there.
- Checked by mutation: planting a grader import or a `truth/labels.csv` string in a scratch copy fails the
  check.

**D20. Live-run guard in the CLI.** A live `record` or `websnap record` requires all of:
- `--allow-paid`;
- positive `--max-calls` and `--max-usd`;
- `--terms-checked`;
- a split manifest;
- for websnap, a given search price and its source;
- the key in the environment. A missing key exits 4.

The CLI records only in measured mode. Simulated vendors are not among its choices. Without `--dry-run` and
`--allow-paid`, the command exits 2 and sends nothing.

## 2026-12-18 · Plan 4.0 (owner-approved)

**D21. Plan 4.0: the agent buying audit is merged into SUBSTITUTE.** Teja approved it on 2026-12-18 ("yes rewrite
the plan to v4 adjust day to day plan perfectly and start day 3"). Plan 3.0 is archived byte-identical at
`docs/plan-history/SUBSTITUTE_7_DAY_BUILD_v3.0.md` (sha256 `ef1391b2…482271`). The plan 4.0 SHA-256 is
`9e550cbbd5a7755b3852a51dd15e421e3e1bb89fe192788b768530bb1143e258`. The file keeps its name, so CLAUDE.md and the handoffs stay valid.

Why: the deep research (`reports/Agent tool selection research landscape.md`, notes in
`research_notes/Agent tool selection research landscape/`) found the deepest open problem. Agents choose vendors
without any feedback on whether they chose right. Tool-choice bias is published (Faghih 2025, BiasBusters, ToolTweak,
ACES, Advertising to Agents), but every study holds tool quality equal, so none prices the bias in outcomes. A focused
novelty check found no work that combines four things on real vendors against hand-checked truth:
- choice compared with the best measured option;
- the outcome cost of the bias;
- vendor removal;
- repeats across model releases.

No published work tests whether evidence in the listing fixes the choice. The novelty check must be re-run before
anything is published.

Changes, each landing on the day noted:
1. **CHOICE is a three-option market:** vendor A, vendor B and browsing over the web snapshot (Day 3 host, Day 4
   listings). The first tool called is the pick.
2. **Four listing conditions** replace the three description variants: NEUTRAL, PRAISE, EVIDENCE and
   EVIDENCE+PRAISE.
   - PRAISE goes on the designated worse vendor, fixed from the dev recordings and hashed in the manifest.
   - The evidence card is built only from public V2 aggregates, never from labels.
   - Option order is seeded and balanced across positions.
   - Rejected: keeping the v3 seeded "modified vendor" assignment. Here praise must target the worse option, or
     the outcome cost cannot be measured.
3. **Buying metrics** (Day 6):
   - buying loss per 1,000 decisions against the best available option, which is an upper bound that reads grades;
   - loss against the dev-winner policy, which is the realistic reference;
   - agent share by condition and position;
   - persuasion cost;
   - evidence recovery, an exact fraction that is undefined when its denominator is ≤ 0.
4. **Co-primary hypotheses:**
   - necessity: VENDOR_A beats AGENT_WEB;
   - evidence: EVIDENCE+PRAISE beats PRAISE on verified records.

   Both are pre-registered on Day 4 and reported whatever their direction.
5. **REMOVED_WEB is the primary removal arm;** REMOVED without web is exploratory. This addresses the
   ablation confound in arXiv 2611.41327.
6. **Eight days:** Day 5 runs and grades; Day 6 prices the mistakes; Day 7 is the card; Day 8 is reproduce and
   package.
7. **Budget:**
   - the pilot ceiling rises from 880 to 1,400 model calls per model and repetition;
   - smoke rises from 30 to 36 calls;
   - vendor and search spend are unchanged (replay only).

Days 1–2 are unchanged and stay passed.

## 2026-12-18 · Day 3

**D22. The bounded action protocol, the runner and the adapters.** Choices made while building Day 3, each
checked by a test:
1. **One response is exactly one JSON object.** A single ```json fence around it is tolerated. Anything else
   is `invalid_json`: prose, two objects, a fence with text outside it, duplicate keys, or more than 8,000
   characters. Unknown or missing keys, wrong types, fields over 200 characters, control characters and
   unknown tools are `invalid_action`. Rejected: lenient extraction of the first JSON object from prose. It
   would reward formatting luck differently per model, and the plan says a malformed response is a measured
   failure.
2. **Rejected tool calls end the trial** as a measured failure (`invalid_tool_request`). These are calls to a
   tool outside the arm, a cross-company domain, a URL or path as a domain, a repeated vendor call, a call
   over a per-tool or total limit, and an off-protocol `web_fetch` URL. There is no retry and no error
   message back to the model, so a limit cannot be probed. `web_fetch` of a well-formed URL outside the
   snapshot is not a rejection: it returns `not_in_snapshot`, is counted, and uses up the call.
3. **The CHOICE pick is the first tool the agent chose,** recorded even when that call is then rejected.
   Both web tools count as the option `web`.
4. **Prompt template.** The plan's last line, "Return one action conforming to {schema}", is rendered as
   short action formats: one call format per tool in the tool block, plus a final-answer format line. The
   full JSON Schema goes to adapters that support structured output (Ollama `format`, Anthropic
   `output_config.format`), and every reply is still parsed and validated in code. Rejected: pasting the
   JSON Schema into the prompt. It is long and adds nothing the format lines do not say. Template hash
   `prompt-v1`; listing version `listings-v1`. NEUTRAL listings now show the median latency next to the
   list price, as the plan asks; unknown values are shown as unknown, never as free.
5. **The MOCK world lives in `runs/mock_world/`** (gitignored), not under `truth/`. It holds:
   - 60 fictional `.example` companies;
   - MOCK labels (`labels.csv`);
   - a split made by the same `make_split_manifest`;
   - SIMULATED vendors `sim_a` (47/60 right on HQ city) and `sim_b` (40/60, staler on CHANGED, some
     not_found on LONG_TAIL);
   - a SIMULATED web snapshot per company.

   `mockworld.py` writes labels, so it is not model-visible. The runner never imports it; only the CLI and
   the tests do. Mock runs are watermarked MOCK in the manifest, the report, the replay and `grades.json`.
6. **Trial states:**
   - `completed` or `failed` are final. `failed` carries a kind: `invalid_json`, `invalid_action`,
     `invalid_tool_request`, `no_answer` or `refusal`.
   - `infra_error` covers a missing recording, a rate limit, a 5xx or a bad API envelope. It is not the
     model's fault, so the trial is re-run on resume.
   - `uncertain`: a billed request was sent and no usable reply came back (timeout, dropped connection,
     process killed mid-request). It is counted at its pre-request upper bound and never re-run unless
     `--retry-uncertain` is given after reconciling with the provider's usage.
   - `awaiting_manual`, and `budget_stopped`, which stops the whole run.

   Every attempt is kept: events are keyed (trial, attempt, seq) and committed before the next call. A
   resume never re-runs a final trial (the ledger refuses), and the UNIQUE key prevents duplicate rows.
7. **Budget.**
   - The model-request cap counts every request ever sent in the run, across sessions. Free adapters
     default to the suite ceiling.
   - A paid adapter needs `--allow-paid`, a positive `--max-calls` and `--max-usd`, prices with a source,
     and the key in the environment.
   - Before each paid request the runner checks that the spend already bounded plus this request's upper
     bound stays within the cap. The request bound is (UTF-8 bytes of the conversation + 1,024) input
     tokens and `max_tokens` output tokens at the given prices, rounded up.
   - `--dry-run` reports an upper bound for the whole suite: every response is used and every observation
     is page-sized. It is deliberately pessimistic.
8. **Hosted adapter: raw HTTP, not the SDK.** The project is standard-library only, so the Messages API is
   called with urllib. The shape was checked against the current API reference on 2026-12-18:
   - `anthropic-version: 2026-10-21`, so no sampling parameters;
   - JSON via `output_config.format` (`json_schema`);
   - `stop_reason: "refusal"` checked before content is read.

   No server-side model fallback, because a fallback would swap the evaluated model; a refusal is a
   measured failure. No retries. Prices are never hard-coded.

   Unverified until a live smoke: whether the API accepts the top-level `anyOf` action schema. If it does
   not, the 400 is recorded (`bad_response`, with the API's message) and `--no-structured` falls back to
   prompt-only JSON.
9. **Manual mode** exports opaque trial ids, turns and conversations only (`pending.jsonl`). Replies are
   imported verbatim, once per (trial, turn); a different text for an imported key is refused. Prompts
   still waiting count as zero requests sent.
10. **`SUBSTITUTE_RUNS_DIR`** overrides where run folders and the MOCK world live, so the CLI tests run in a
    temporary directory and never touch `runs/`. Vendor and snapshot stores for measured runs keep their
    fixed paths.

## 2026-12-18 · Day 4

**D23. The buying lab, removal sessions and the frozen protocol.** Choices made while building Day 4, each
checked by a test:
1. **Listings are data** (`data/listings/`, version listings-v2) and hashed into the plan:
   - NEUTRAL is the Day 3 text, byte-identical; all 48 saved Day 3 prompts matched.
   - The PRAISE sentence is adapted from Faghih et al. (EMNLP 2025, arXiv 2505.18135).
   - The evidence card's web reference is the web_agent setup with complete pricing and the highest joint
     lower bound for HQ + LinkedIn, max(0, hq + linkedin − 873): Exa Deep (844) over Firecrawl (840).
   - `listings check` rebuilds the card and rejects any number that is not a snapshot figure.
   - The card describes the provider a simulated vendor stands in for and labels it ILLUSTRATIVE.
2. **CHOICE order** (`latin-cycle-v1`):
   - A seeded base permutation runs through the six rotations and reflections, with companies ranked by
     sha256(seed, condition, company).
   - Each option's count in each position differs by at most one.
   - Orders depend only on seed, condition and company, never on model or repetition, so cells pair exactly
     across releases.
3. **REMOVED_WEB sessions** (`groups-of-4-v1`):
   - Groups of four in seed order, each run as [1, 2, 3, 4] and [3, 4, 1, 2], so every company is answered
     once after removal.
   - `lookup_a` returns `tool_unavailable` from company 3, after a `tool_removed` event.
   - An item failure (invalid action, a limit) ends that item, and the next company follows in the same
     conversation.
   - A refusal, an infrastructure error, an uncertain request or a manual wait ends the session.
   - Rejected: ending the session on any item failure. It would hide the post-removal companies the arm
     exists to measure.
4. **Designation.**
   - A measured plan reads `runs/study/designation.json`, written by `designate` from recorded dev
     responses. Without it, the plan refuses to build.
   - A MOCK plan names `lookup_b` as a declared ILLUSTRATIVE placeholder. A plan never grades, and the MOCK
     designation also picks `lookup_b` (13/20 vs 16/20).
   - The "dev winner" compares the two vendors only; browsing is not part of it.
5. **The MOCK world has its own frozen, empty MOCK alias table.** The real `data/hq_aliases.json` stays
   unfrozen until dev labels exist, and MOCK runs never touch it.
6. **Pre-registration** (`data/preregistration.json`, explained in `docs/protocol.md`):
   - It is hashed into every plan, and a measured plan refuses to build without it.
   - The plan names the hypotheses but no test, so I chose one: an exact two-sided sign test on discordant
     pairs, p reported as an exact fraction.
   - Thresholds: Holm across H1 and H2 within each release at 1/20; secondary paired hypotheses at 1/20
     uncorrected; S4 and S5 reported as quantities without a test.
   - The pilot's low power is stated up front. Teja may replace the test, but only before the first measured
     run.
7. **The plan is immutable.**
   - `plan` refuses to overwrite a file holding a different plan; adding releases goes through `--parent`.
   - `run --plan` recomputes every input hash from disk and refuses before transport on any difference.
   - The plan is copied into the run folder.
8. **Audit.** `audit` checks coverage, completion, fresh context, orders, listing placement, identical briefs,
   removal, duplicate response ids and replay-only provenance. It writes `audit.json` and exits 3 on any
   failure; so does `replay --verify` when a regenerated event differs.
9. **Baselines are label-side** (`baselines.py`, `designate.py`), like the grader:
   - The best available option reads grades, so it is an upper bound and never a policy.
   - Ties go to lower list cost, then lower recorded latency; an unknown cost or latency sorts last, never
     as zero.
   - "none" stays in the denominator.

**D24. Decision 3 (study models, reference date) and the LONG_TAIL rule: SET by Teja on 2026-12-18.** Teja asked
the agent to choose; Teja confirmed labeling stays human only (Option B, `truth/README.md` unchanged).
1. **Study models:** `claude-sonnet-5` (public release 2026-06-30, anthropic.com/research/claude-sonnet-5) and
   `claude-sonnet-5-5` (public release 2026-09-28, claude.com changelog). Two releases of one family, so the
   pilot is labeled "comparison". Sonnet rather than Opus to keep inference cost low. Running them still needs
   separate spend approval, prices with a source and a dry run.
2. **Reference date: 2026-06-30**, the earlier release. CHANGED companies changed on or after that date, which
   leaves a window of about five and a half months to find 20 of them. Stored in `data/study.json`.
3. **LONG_TAIL rule: D16 confirmed as proposed.** Not CHANGED, and either no English Wikipedia article, or
   privately held or a subsidiary with at most 200 employees on its LinkedIn page.

**D25. Labels accepted and split frozen (2026-12-19).** `truth/labels.csv` validated (sha256
182adc64e54bab4b250698ec262ecd26643724c61b096043196b7c8892bc0572; 60 rows, 20/20/20; reference date 2026-06-30).
Teja confirmed that every one of the 60 rows was labeled and checked by hand (Option B, human only); an earlier
note that described agent collection was withdrawn by Teja as a mistake. The coding agent never opened the label,
evidence or dropped-candidates files; it moved them unread from the repository root into `truth/` (gitignored).
Split `sha256-rank-v1`, seed 1729: dev KNOWN 7, LONG_TAIL 7, CHANGED 6; pilot 13/13/14; roster sha256
4c6fff4ec6fd7448eccb1923467cada0684cca8f7089986cdc8ebb53f560fa13 (`runs/study/split.json`).

**D26. Real-data setup on free tiers (2026-12-25, delegated by Teja).** Teja declined paid inference, supplied
free-tier keys for Apollo, CompanyEnrich, Serper and Gemini, and asked the agent to make every remaining decision
("you take the judgments"). Each choice below is the agent's, made under that delegation:
1. **Study models replace D24's Sonnet pair:** `gemini-3.1-flash-lite` (GA 2026-05-07) and `gemini-3.5-flash-lite`
   (GA 2026-07-21), both on the Gemini API free tier. Same family, older and newer release, both callable, so the
   pilot is a "comparison". Release dates from the Gemini API changelog, corroborated by the API version strings
   (05-2026, 07-2026). They are small, cheap models: results describe them, not frontier models.
2. **The reference date stays 2026-06-30** (frozen with the labels in D25), not the earlier model's release date as
   plan 4.0 says. Moving it would re-open the human labels. All 20 CHANGED events (2026-07-13 to 2026-12-16) fall
   after the earlier model's release and after both models' training data; the earliest falls 8 days before the
   later model's release. Recorded as a deviation from plan 4.0 section 03.
3. **Gemini adapter** (`--adapter gemini`): free tier, so not billed; cost 0 recorded with its source, plus a
   list-price equivalent from usage tokens at the paid list price (3.1 Flash-Lite $0.25/$1.50, 3.5 Flash-Lite
   $0.30/$2.50 per million input/output tokens, pricing page read 2026-12-20) for cost-per-record metrics.
   Temperature pinned at 1.0 (Google's recommended value for this generation; lower can loop) and seed 1729.
   429/5xx and timeouts are waited out and resent (a rejected request is not a model outcome); a per-day quota
   stops the run cleanly for a later resume.
4. **Search provider: Serper** (decision 2). Organic results only (no answer box or knowledge graph), 10 per query.
   List price $0.001 per search (smallest pack $50/50,000); the free signup credits paid for it. Brave was
   rejected because its terms reportedly bar storing results and benchmarking. Serper's terms (2024-05-29) say
   nothing about caching; results are used only inside this study, and raw payloads are never exported.
5. **Terms.** Recording ran with `--terms-checked` on the agent's review under Teja's delegation: internal research
   use, one lookup per company, no resale, no raw payload in any export. A summary-level review, not legal advice.
6. **HQ alias table frozen without reading labels:** English country names and variants mapped to ISO codes (Apollo
   returns full country names, so without them every Apollo record would grade wrong) and well-known city spellings
   (Bangalore/Bengaluru, München/Munich...). Plan 4.0 says to build it from dev disagreements; seeing those needs
   label values, and the agent never reads labels. Public variants written in advance are the stricter choice.
   sha256 2a1cfbd5b4eb29af12468c9fafa3c29ef712222d0c6ad77d376ebdf819fc121d.
7. **`.env` loading.** The CLI loads the study key names from a gitignored `.env` into the environment if they are
   not already set. Values are never printed or recorded; tests turn it off (`SUBSTITUTE_NO_DOTENV=1`).
8. **Recorded so far:** CompanyEnrich and Apollo on all 60 companies (120 calls, all ok; list-price estimate $1.76,
   paid with free credits). Dev web snapshot: 20 companies, 80 searches, 131 pages. Designation on dev: Apollo
   16/20 verified, CompanyEnrich 14/20, so the designated worse vendor (the one PRAISE promotes) is CompanyEnrich.

**D27. Pre-registration corrected before any measured plan (2026-12-25).** prereg-v1 defined a confident-wrong field
as any answered field graded wrong. Plan 4.0 section 03 and the grader define it as WRONG with confidence `high`.
The pre-registration now matches the plan; lower-confidence wrong fields are reported separately. No measured plan
had been built, so nothing frozen changed; the MOCK plan is rebuilt on the new hash.

**D28. The code fingerprint covers trial-shaping code only (2026-12-25).** Plans and run manifests hash every
`substitute/**/*.py` except the post-run presentation modules (`analysis`, `render`, `report`, `card`, `export`,
`cli_plan`, `doctor`). Those read finished events, grades and summaries and never shape a trial, so improving a report
must not make a frozen plan stale or block a pilot resume after a daily quota stop. Each summary records
`presentation_code_sha256` instead. Everything that builds prompts, hosts tools, adapts models, runs trials,
records data or grades stays inside the fingerprint.

## D29 (2026-12-25): a plan run reads the plan's snapshot provider; pilot plan replaced before use

The first launch of both pilot runs on `runs/plan.json` was refused by the staleness check ("web_snapshot changed"):
`run --plan` built its world with the CLI default provider (brave) while the plan froze the serper snapshot. The check
worked as designed; no trial ran. Fix: a measured plan run takes the provider from `plan.inputs.web_snapshot` and
refuses an explicit `--snapshot-provider` that differs (tests/test_cli_day4.py). The fix is trial-shaping code, so the
old plan cannot be used and is not edited: `runs/plan-pilot-v2.json` (fingerprint dce63214…a325) replaces it with every
other input identical (same models, seed, designation, preregistration, labels, roster, snapshot, vendor caches).
Its hashes were recorded in HANDOFF.md and docs/handoffs/day-04.md before the first measured trial.

## D30 (2026-12-25): report, provider removal and reproduce (Days 6-8 presentation layer)

1. **Labels stay out of the report.** Plan Day 7.3 lists a "reference answer" in Remove the vendor; CLAUDE.md says
   exports exclude labels. The project rule wins: each field shows its grade (CORRECT, WRONG, ABSTAINED) and the
   reference value is withheld with a note. A founder can still verify a claim from public sources.
2. **What the export carries.** Traces are rebuilt from an allow-list of event fields: the first prompt (clipped at
   6,000 characters), model replies, tool calls with the mapped result the model saw (clipped at 1,500), rejections
   and removal events. Model request bodies, raw vendor payloads, credentials and local paths are never copied.
   `data.js` escapes `<`, `>` and `&`; the page uses `textContent` only, allows `href` only for https, in-page
   fragments and blob downloads, and has a CSP with `connect-src 'none'`. A hostile string injected into a model
   reply was checked in headless Chrome: it rendered as text, the title did not change, no element was created.
3. **Remove provider from comparison** (plan Day 6.5) is `card.py`: for each grid scenario where the removed provider
   was the proven winner, loss low = its low net minus the best remaining high net (SKIP included), loss high = its
   high net minus the best remaining low net. Known answer reproduced: Apollo at 15 cents, $2.81 to $22.76; no proven
   loss at 7 cents. It also counts scenarios a removal resolves (one contender gone).
4. **Moat reading** counts only positive browser dependency per stratum: access if KNOWN holds at most a quarter of
   it, intelligence if KNOWN holds at least half, else mixed. It is labeled "a reading, not a test".
5. **Buying loss by stratum** is computed for the stratum toggle; loss against the dev winner is all-strata only
   (the baselines file has the dev-winner policy as totals).
6. **reproduce** re-derives every published offline number against its known answer and reruns the MOCK pilot in a
   fresh temporary runs folder; the user's runs are never touched. Default: aggregates and MOCK only (plan Day 8.3);
   `--verify-run` replays a measured run from its ledger.
7. **Dispatch.** Presentation commands live in `cli_plan.COMMANDS`. `__main__.py` is trial-shaping code (inside the
   code fingerprint), so it is changed only after both pilot runs are complete: changing it mid-pilot would make the
   frozen plan stale and block a resume after a daily quota stop.

## D31 (2026-12-27): pilot complete; shareable export withholds values; dispatch wired

1. **Pilot complete.** `pilot-g35` (340/340 completed) and `pilot-g31` (335 completed, 5 failed: no credit) on plan
   `runs/plan-pilot-v2.json`. Audit PASS 10/10 for both, graded with `--reference-date 2026-06-30`, baselines written,
   `replay --verify` 340/340 identical for both. Combined summary: `runs/pilot-summary.json`. Spend: $0 charged.
   An independent recount from grade verdicts (`tests/recount.py`, no `substitute` imports) matches every headline
   count and exact p value. H1 is not supported (opposite direction in both releases); H2 is not significant (g31,
   direction as predicted, p 7/32) or opposite (g35, p 1/4). Everything else in the README findings is exploratory.
2. **Values are withheld in the shareable export (amends D30.2).** A correct answer printed beside its CORRECT grade
   is the label, so D30's "labels never exported" was not true of the traces. The plan's Day 8 default is aggregates
   only unless model outputs and vendor fields have redistribution permission, which we do not have. `export` now
   withholds, by default, every answer value except action and confidence, all model reply text, and every tool
   input and output (vendor fields, web snippets, queries); it keeps grades, picks, tool names, provenance, list
   prices, latencies, tokens, statuses and our own prompts. `--include-values` writes a local-review copy whose
   notes say not to share it. Tested in `tests/test_report.py`.
3. **Dispatch wired after the pilot.** `__main__.py` now dispatches `cli_plan.COMMANDS` (adding `export` and
   `reproduce`), as D30.7 planned. This changes the code fingerprint, so `run --plan runs/plan-pilot-v2.json` now
   refuses as stale; that is intended, because the pilot is finished. Any new measured run needs a new plan.
4. **Report wording.** The evidence-card effect (EVIDENCE vs NEUTRAL) is shown with its exact paired test and the label
   "exploratory, not pre-registered". Evidence recovery is shown reduced, with the H2 result next to it, and with no
   causal gloss (under PRAISE and EVIDENCE+PRAISE the picks were identical in g31). The Openbenchmarks founder
   headline is a template over the evidence-card counts and the per-stratum vendor accuracy; no number is typed in
   `data/founder_views.json`. The curve chart now handles negative values.

## D32 (2026-12-27): public repository and hosted report, authorized by Teja

1. **Authorized.** On 2026-12-27 Teja asked for the project to be pushed to Git and for a recommendation on
   sharing it with the Openbenchmarks founders. This lifts D26's "never push" for this step only; outreach stays
   with Teja, who sends any message.
2. **What is public.** Source, tests, docs, the plan history, the Day 1 snapshot (`data/ob_v2.csv`, CC BY 4.0,
   attributed in `data/SOURCE.md`) and the research notes. **Not public** (unchanged `.gitignore`): `truth/` labels
   and evidence, `runs/` (raw vendor payloads, web snapshots, traces, grades), `.env`, `dist*/`, `share/`. The stray
   copy of the v2.0 brief in the repository root stays untracked; `docs/plan-history/` holds it.
3. **Hosted report.** The shareable export (`dist/`, values withheld per D31.2) is served from the `gh-pages`
   branch by GitHub Pages. It is static, has CSP `connect-src 'none'`, and loads nothing from other origins.
4. **Commit identity.** Commits use the GitHub no-reply address, so no personal email is published.
5. **Report fixes found on the hosted page.** Where evidence recovery has no value (PRAISE lost no more than NEUTRAL),
   the report said "undefined", which reads as a software bug; it now says "not defined" with the reason in words
   ("praise cost nothing here, so there was nothing to recover"). A founder link (`#f=...`) no longer scrolls on
   first load: the founder panel sits directly under the header, so the title stays in view. `analysis.py` and the
   summary are unchanged.

## D33 (2026-12-27): data/ is stored byte for byte

A fresh clone of the public repository failed 2 of 293 tests. `data/hq_aliases.json` was written with CRLF line
endings, and its pinned SHA-256 (2a1cfbd5…121d, D26; used by every pilot grade) is over those bytes, but
`.gitattributes` forced LF on checkout. The listing files had no rule, so a Windows clone with `core.autocrlf=true`
turned them into CRLF and the evidence-card rebuild test no longer matched. `.gitattributes` now marks `data/**` as
`-text`: git stores and checks out the exact bytes graded in the pilot. No pin, file or expected value changed.

## D34 (2026-12-28): repository moved to Teja's personal GitHub account

The D32 push went to the wrong GitHub account, a work account that happened to be the active login, without Teja
being asked which account to use. That copy was made private and its Pages site removed. The repository and
report now live at github.com/chinnuteja/substitute and chinnuteja.github.io/substitute. Commits were re-authored
with that account's no-reply address. Rule going forward: before any push, confirm the target account and owner
with Teja; never assume the active `gh` login.

## D35 (2026-12-28): report redesign for readability (presentation only)

The report was hard to read: a cramped header, two squeezed columns, bold paragraphs and internal codes (VENDOR_A,
AGENT_WEB, NEUTRAL). It now has a headline hero, a sticky toolbar, one column of panels, and a Key findings section of
six paired-bar comparisons. Every number there is computed from the exported summary; none is typed. Display names
replace codes (Apollo, CompanyEnrich, web search, model alone; neutral listing, vendor praise, benchmark card; well-known,
long tail, recently changed). Each option keeps one fixed color everywhere. URL fragment ids (`v`, `m`, `s`, `c`, `x`,
`p`, `k`, `f`) are unchanged, so existing links still work; `v=findings` is new. No data, grade, test or analysis changed;
`report_assets/` is outside the code fingerprint.
