# Benchmarks and Evaluation of Agent Tool Use and of the Tools/APIs Themselves (2024–2026)

Notes compiled 2026-12-18. Evidence labels used below: **[PR]** peer-reviewed (conference/journal), **[PP]** arXiv preprint, **[CO]** company/vendor claim, **[AGG]** third-party aggregator site (low reliability; model names and scores often inconsistent across aggregators), **[PK]** detail from my prior knowledge of the cited primary source, not re-fetched in this session (verify before quoting exact numbers).

## 1. Major tool-use / agent benchmarks: status, saturation, top scores by late 2026

### Takeaway
The model-side tool-use benchmark space is extremely crowded (dozens of MCP benchmarks alone in 2025–26), and the first generation (ToolBench, BFCL v1–v3, WebArena, GAIA, METR TH1.1, SWE-bench Verified) is saturated or close. Late-2026 frontier numbers cluster in the 80–90% band on MCP-Atlas and Terminal-Bench 2.x, while tau2-bench and real-deployment-trace benchmarks still show gaps; but aggregator leaderboards disagree with each other, so exact standings are unreliable.

### Cited Findings
**Original-generation benchmarks (baselines at release; [PK])**
- ToolBench → StableToolBench [PP 2024]: ToolBench relied on ~16k live RapidAPI endpoints whose availability changed, making scores unstable; StableToolBench added a cached "virtual API server" plus LLM-simulated API responses for missing calls to restore reproducibility — [arXiv 2403.07714](https://arxiv.org/abs/2403.07714) [PK]. This is the earliest major "record/replay the tool" fix in tool-use eval.
- tau-bench (Sierra, Jun 2024): retail + airline customer-service domains with simulated user; introduced **pass^k** (all k trials succeed) to measure consistency; at release GPT-4o was <50% pass^1 and <25% pass^8 in retail — [arXiv 2406.12045](https://arxiv.org/abs/2406.12045) [PK]. tau2-bench (2025) added a "dual-control" telecom domain where both user and agent act on the environment — [arXiv 2506.07982](https://arxiv.org/abs/2506.07982) [PK].
- BrowseComp (OpenAI, Apr 2025): 1,266 hard-to-find, easy-to-verify questions; GPT-4o with browsing 1.9%, Deep Research 51.5% at launch — [arXiv 2504.12516](https://arxiv.org/abs/2504.12516) [PK].
- GAIA (2023): 466 questions; humans 92% vs GPT-4 with plugins 15% at release — [arXiv 2311.12983](https://arxiv.org/abs/2311.12983) [PK].
- WebArena: 812 tasks on self-hosted site clones; GPT-4 agent 14.41% vs humans 78.24% at release — [arXiv 2307.13854](https://arxiv.org/abs/2307.13854) [PK]. Self-hosting is the canonical "reproducible but unrealistic" design.
- OSWorld: 369 real-computer tasks; humans 72.36%, best model 12.24% at release — [arXiv 2404.07972](https://arxiv.org/abs/2404.07972) [PK].
- TheAgentCompany: 175 simulated-company tasks; best agent ~24% full completion at release — [arXiv 2412.14161](https://arxiv.org/abs/2412.14161) [PK].

**MCP-era benchmarks (2025–2026)**
- MCP-Universe (Salesforce, Aug 2025): 231 tasks across 6 domains on 11 real MCP servers; GPT-5 best at ~43.7% at release — [arXiv 2508.14704](https://arxiv.org/abs/2508.14704) [PK].
- MCPMark (Sep 2025): 127 tasks with programmatic verification in real environments (GitHub, Notion, Postgres, Playwright, filesystem); best model gpt-5-medium ~52.6% pass@1, ~33.9% pass^4 at release — [arXiv 2509.24002](https://arxiv.org/abs/2509.24002) [PK].
- LiveMCPBench (Aug 2025): 95 tasks over a 70-server / 527-tool environment, LLM-as-judge; Claude Sonnet 4 led ~79% at release — [arXiv 2508.01780](https://arxiv.org/abs/2508.01780) [PK].
- MCP-Bench (Aug 2025): 28 live MCP servers, 250 tools (finance, travel, scientific computing, academic search); scores task completion, tool selection/usage, planning — [arXiv 2508.20453](https://arxiv.org/abs/2508.20453) [PP].
- MCPToolBench++ (Aug 2025): large multi-domain MCP benchmark; notes long tool/parameter descriptions consume context and cap the number of tools usable per run — [arXiv 2508.07575](https://arxiv.org/abs/2508.07575) [PP].
- MCPAgentBench (Dec 2025): sandbox presenting candidate tool lists with confusable distractors to test selection/discrimination — [arXiv 2512.24565](https://arxiv.org/abs/2512.24565) [PP].
- TheMCPCompany (Oct 2025): annotates required tools per task to isolate tool-selection effects; observes task descriptions do not mirror tool descriptions — [arXiv 2510.19286](https://arxiv.org/abs/2510.19286) [PP].
- MCP-Atlas (Scale AI, paper Feb 2026): 36 real MCP servers, 220 tools, claims-based rubric on final answer — [arXiv 2602.00933](https://arxiv.org/html/2602.00933v1) [PP]. Late-2026 scores from aggregators: leader ~89–91% (Gemini 4 Argon 90.7% on one site; Muse Spark 1.2 90.3 on another; BenchLM Dec 14 2026: Muse Spark Open 89.2%, Muse Spark 1.1 88.1%, Claude Opus 5 85.8%) — [datalearner](https://www.datalearner.com/en/benchmarks/mcp-atlas), [BenchLM](https://benchlm.ai/benchmarks/mcpatlas), [benchmarkalmanac](https://www.benchmarkalmanac.com/benchmarks/mcp-atlas/) [AGG; sources conflict, official Scale leaderboard not verified]. An earlier snapshot listed Claude Opus 4.5 62.3%, Sonnet 4.6 61.3%, GPT-5.2 60.6% — i.e. ~+25–30 pts in under a year [AGG].
- AstaBench (AI2, 2025): science-research agent suite (2,400+ problems) with cost-aware reporting — [arXiv 2510.21652](https://arxiv.org/abs/2510.21652) [PK].

**Late-2026 status of other headline benchmarks**
- Terminal-Bench 2.0 (89 tasks): one leaderboard (updated Jul 28 2026) lists Claude Mythos Preview 82.0%, GPT 5.5 high ~73.2%, Claude Opus 4.8 ~70.0%; a paper reports the range 57.0–82.7%; a Terminal-Bench 2.1 figure of 91.4% (Claude Fable 5.1, max effort) is also reported — [benchmarklist](https://benchmarklist.com/benchmarks/vals_terminal_bench_2/) [AGG], [arXiv 2612.13717](https://arxiv.org/pdf/2612.13717) [PP]. Inconsistent; check tbench.ai.
- tau2-bench: an open-source entry (StepFun Step-3.5-Flash) at 0.882 on a July 2026 leaderboard; other sources say frontier pass^1 below 70% — [spheron blog](https://www.spheron.network/blog/tool-calling-benchmarks-bfcl-tau-bench-latency-optimization/) [AGG, low reliability]. No reliable evidence it is saturated.
- BFCL v4: conflicting top scores (0.770 "Atria Dawn Preview" in one paper vs 88.5% "BTL-3" on BenchLM) — [arXiv 2609.15818](https://arxiv.org/pdf/2609.15818) [PP, self-report]; [BenchLM] [AGG]. Not reliable enough to state a top score.
- METR time horizons (primary source, Nov 20 2026): GPT-6 Astra 40 h (95% CI 13–2,645 h), Opus 5.5 39 h (CI 12–1,253 h) 50%-time-horizon; doubling ~3.61 months (CI 2.08–4.94) on TH1.1+TH2, ~1.65 months on the verifiable TH2 subset; best model in Mar 2025 (Sonnet 3.7) was ~1 h. "Within a year, models had saturated the TH1.1 suite" (222 tasks). Naive extrapolation hits the 200-hour ceiling of the suite ~July 2027 — [METR Q4 2026 update](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) [CO/research org]. Note the enormous CIs.
- Saturation pace: analysis of Epoch's hub data says median time to 85%-of-range fell from 69.6 months (2016–2020 benchmarks) to ~13 months (2024–25 releases); SWE-bench Verified 0.4% → 79.2% (83.5% on Epoch) — [Half-Life Illusion](https://dupuisb.github.io/ai-benchmark-half-life/) [AGG/independent analysis]. A tracker (Mollick, SatBench) counts 109 of 173 (63%) major benchmarks "solved" at an 85% threshold as of Nov 2026 — [agihunt summary](https://agihunt.info/en/e/1a1dc77f684a6a829e6a0b78c4b) [AGG, unverified]. Epoch commentary: GDPval close to saturated, Remote Labor Index not — [Epoch "Are AI benchmarks doomed?"](https://epochai.substack.com/p/are-ai-benchmarks-doomed) [CO].

### Inferences
- Building yet another model-side tool-use/MCP benchmark is a red ocean: ≥8 MCP benchmarks appeared within ~6 months of each other in 2025, and big labs/Scale/Salesforce own the visible ones.
- Benchmarks with a fixed ceiling saturate in ~1 year now; any benchmark worth building must be either refreshable (continuously renewed items), or measure something that does not saturate with model capability (e.g., properties of the tool/data supplier, or of the economics).
- pass^k / consistency is the one metric from this generation that remains discriminating; frontier models still lose a lot of points from pass@1 to pass^k (MCPMark ~52.6 → 33.9 at release).

### Gaps
- Could not verify official late-2026 leaderboards for MCP-Universe, MCPMark, BrowseComp, GAIA, OSWorld, WebArena; only aggregator numbers found, and aggregators disagree on both model names and scores.
- No authoritative BFCL v4 / tau2-bench top score found.

## 2. Benchmarks of tools/APIs/vendors for agents (the supply side)

### Takeaway
Supply-side evaluation is young, fragmented and dominated by vendor-run benchmarks whose rankings flip depending on who runs them. Openbenchmarks (YC F24) is the most systematic independent player, with 13 benchmarks across search, company data, document parsing, inference and voice, but its leaderboards are live-call, point-in-time snapshots with private test sets and per-field accuracy; no one systematically measures replaceability/necessity, joint correctness, or stability over time.

### Cited Findings
**Openbenchmarks (YC F24)**
- Site lists 13 benchmarks (as of Dec 2026): OB-Code-WebSearch (10 search APIs: Brave, Exa, Firecrawl, Linkup, Nimble, Parallel, Perplexity, Tavily, TinyFish, You.com; V1 Aug 24 2026, V2 planned Dec 18), OB-Company-Search Multi-Turn (11 providers), OpenFinSearch (V1 Dec 14 2026), OB-Company-News (14 providers; V2 Dec 2 2026, **retired Dec 3 "due to benchmark saturation"**, all 300 questions made public), OB-Company-Search Lookalikes (4 providers; design partner Salesfinity), OB-Company-Enrichment Firmographics (V2 Dec 15 2026; private set of 873 companies), OB-Company-Enrichment Funding (17 providers incl. Crunchbase, Crustdata, Harmonic), OB-LegalQA document parsing (7: Datalab, Extend, LlamaParse, Mistral, Pulse, Reducto, Unstructured), OB-Inference microtasks (Baseten, Fireworks, Modal, Telnyx, Together, Z.AI; 600 paired requests/provider), OB-Voice-Latency, Voice-Code-Bench (data partner Besimple AI), Coval TTS (23 providers) and Coval Live STT (20) — [openbenchmarks.com](https://openbenchmarks.com) [CO].
- Self-description: "Independent, open harness, open judge"; "Free inclusion" for providers via GitHub; "Subscribe to evals, datasets and more" links to a partnership booking page; "design partner"/"data partner" labels; data CC-BY-4.0; API "point-in-time against a specific dataset and refreshes hourly". Page does not state whether runs are live or recorded or whether vendors pay — [openbenchmarks.com](https://openbenchmarks.com) [CO]. Inferred business model: free public leaderboards as distribution; revenue from subscriptions to private evals/datasets and design partnerships (not confirmed on page).
- WebRetrievalBench (announced on X): 11 search APIs × 3 task types (Factual Lookup, Hard Retrieval, Multi-Hop), framed around GTM and coding use cases — [Openbenchmarks on X](https://x.com/openbenchmarks/status/2100633023352033464) [CO].
- OB-Company-Enrichment repo: 5 fields (HQ city+country, primary industry, employee band, founding year, LinkedIn URL); 282 human-reviewed companies cited (public split 10 on HF, 4-company repo sample, 200-company validation split on request); 13 setups from 10 providers (Apollo, CompanyEnrich, PDL, PredictLeads, ZoomInfo, Exa Research v2, Firecrawl Agent, Nimble, Parallel Task/Task Pro, Seltz) plus an unranked model-only GPT-6.3 Astra baseline. **Scoring is per-field**; per-company score = share of non-blank key fields correct; overall = mean over companies; tiers from paired bootstrap (10,000 resamples). Code rules (GeoNames, US Census metro data) grade most fields; an LLM judge (gpt-5.6-terra) grades industry and ambiguous HQ. Full runs make **live API calls**; full cohort private; latency not reported in the repo; MIT license — [GitHub OB-Company-Enrichment](https://github.com/openbenchmarks-labs/OB-Company-Enrichment) [CO].
- Vendor-run result on the same benchmark (Riveter, run Nov 12 2026; other arms from an Openbenchmarks snapshot dated Sep 4 2026): correct field yield Riveter 94.8% ($9.94 est.), People Data Labs 89.0% ($27.70), Apollo 88.6% ($10.88), Parallel 86.0% ($14.10), PredictLeads 80.6% ($40.00), Explorium 70.5% ($22.00), CompanyEnrich 69.7% ($2.76), ZoomInfo 63.9% ($93.45), Exa 60.4% ($4.23), Seltz 30.0% ($1.41). Per-field extremes: Exa LinkedIn URL 5.3% and employee band 33.2% but founded year 97.6%; ZoomInfo wrong-answer rate 28.9% of returned values. Riveter notes "the board's own judge run is pending" — [Riveter blog](https://www.riveterhq.com/blog/company-enrichment-benchmark) [CO, vendor self-report]. Note the search-result title said 93.4% while the page body says 94.8%: internal inconsistency or revision.
- Parallel claims on its "best API for company research" page that it filled the most fields (94.7%) and got 86.0% right with slower median latency; a founder post gave per-field leaders (Parallel HQ; Exa industry and founding year; Explorium employee band; CompanyEnrich LinkedIn URL) — [Parallel](https://parallel.ai/articles/best-api-for-company-research) [CO] (summarized from search snippet; not fetched).

**Search-API benchmarks**
- cloro (itself a search provider) benchmark, 2,182 questions over SimpleQA Verified, FreshQA, VerticalRTK: SimpleQA Verified Parallel 97.8%, Exa 97.3%, Brave 93.1%, Tavily 91.8%; Exa median latency 0.74 s vs Parallel 2.99 s; Brave led FreshQA; Parallel–Exa gap not significant in a paired test; later version covers 10 APIs — [cloro GitHub](https://github.com/cloro-dev/web-search-api-benchmark), [cloro blog](https://cloro.com/blog/web-search-api-benchmark/) [CO].
- Tavily's own public SimpleQA run reversed the order: Tavily 93.3%, Brave 76.05%, Exa 71.24%; a You.com comparison had Exa 95.4% vs Tavily 88.53% — [tavily-search-evals](https://github.com/tavily-ai/tavily-search-evals) [CO]; via [dev.to/cloro](https://dev.to/cloro/is-there-an-independent-benchmark-of-web-search-apis-like-tavily-exa-and-brave-47pd). **Same API, 20+ point swings depending on who configured the harness.**
- Parallel publishes its own benchmarks page (BrowseComp, etc.) with non-public underlying data — [parallel.ai/benchmarks](https://parallel.ai/benchmarks) [CO].
- LMArena Search Arena (launched Mar 18 2025): crowd-sourced pairwise votes on search-augmented LLMs; Jan 29 2026 snapshot: 183,043 votes, 19 models, Anthropic first at 1179, xAI 1170 — [lmarena search leaderboard](https://lmarena.ai/leaderboard/search), [news.lmarena.ai](https://news.lmarena.ai/search-arena) [CO]. Paper: users' preferences are swayed by number of citations even when citations do not support the claim — [arXiv 2506.05334](https://arxiv.org/html/2506.05334v2) [PP; citation-count finding is PK]. Search Arena ranks LLM+search systems, not search APIs separately.
- No Artificial Analysis search-API benchmark was found in this session.

### Inferences
- The vendor-evaluation market has the classic "every vendor wins its own benchmark" pathology (Tavily vs cloro vs You.com on SimpleQA). Demand exists for a neutral referee; Openbenchmarks is occupying it with breadth (13 benchmarks in ~6 months) and fast versioning.
- Openbenchmarks' own Company-News benchmark saturated within ~1 day of V2 — vendor benchmarks of simple lookup tasks saturate even faster than model benchmarks, which pushes the value toward harder/long-tail/changed-fact strata, cost-per-correct, and stability over time.
- Per-field yield hides joint failures: a provider with 90% per field could still give a fully-correct record far less often; nobody publishes joint (all-fields-correct) accuracy or error correlation between vendors (i.e. whether vendor B fixes vendor A's misses).
- None of these measure the agent-level counterfactual (does an agent with the vendor do better than one with plain web search or with nothing?), nor replaceability between vendors — this is the space SUBSTITUTE targets.

### Gaps
- Openbenchmarks funding amount/revenue not found. Whether vendors pay for inclusion/design partnerships not stated.
- Official Openbenchmarks leaderboard numbers (vs vendor-reported) not retrieved; the homepage showed no metrics.
- Artificial Analysis coverage of search/agent tools not found.

## 3. Methodological problems: reproducibility, contamination, judges, cost, joint accuracy, freshness, self-benchmarks

### Takeaway
The field has converged on recognizing live-web non-reproducibility, contamination via search, statistically unresolved cost/accuracy Pareto rankings, judge bias and broken task validity as core problems. Fixes exist piecemeal (fixed corpora, frozen snapshots, record/replay, pass^k, checklists), but no supply-side vendor benchmark combines them.

### Cited Findings
- **Fixed corpus**: BrowseComp-Plus (Aug 2025; NeurIPS 2025 / ACL 2026) replaces the live web with ~100K human-verified documents with supporting docs and hard negatives, because black-box live search APIs "hinder fair comparisons" and make retriever contributions unisolable. GPT-5 55.9% with BM25 vs 70.1% with Qwen3-Embedding-8B; Search-R1 3.86% with BM25 — [arXiv 2508.06600](https://arxiv.org/abs/2508.06600v1), [ACL 2026](https://aclanthology.org/2026.acl-long.1023/?abstract=1), [GitHub](https://github.com/texttron/BrowseComp-Plus) [PR]. Shows the retriever (the tool) swings accuracy by ~14 pts for the same model.
- **Frozen snapshot + live dual mode**: EvidenceQuest (Dec 2026) — 120 Brazilian-Portuguese web tasks; one agent loop runs against live web or a frozen snapshot, logs the snapshot hash, refuses to resume against a different snapshot; separates "broken environment" from "weak model" — [arXiv 2612.16826](https://arxiv.org/html/2612.16826) [PP].
- WebArxiv: 510 tasks each bundling HTML snapshot, a11y tree, screenshot, trajectory for replay — [arXiv 2507.00938](https://arxiv.org/html/2507.00938v4) [PP]. ClawBench argues sandboxed = reproducible but unrealistic, live = realistic but variable; records multi-layer trajectories instead of freezing — [arXiv 2604.08523](https://arxiv.org/html/2604.08523v1) [PP]. "Where Did It Go Wrong?" notes model-side stochastic decoding still breaks end-to-end reproducibility even with seeded sites — [arXiv 2606.15673](https://arxiv.org/pdf/2606.15673) [PP].
- **Record/replay for agents**: Chronicle (Sep 2026) replays recorded traces, serving stubbed external calls from the record while running new agent code — for regression testing — [arXiv 2609.20625](https://arxiv.org/pdf/2609.20625) [PP]. StableToolBench's cached virtual API server is the 2024 precedent — [arXiv 2403.07714](https://arxiv.org/abs/2403.07714) [PK].
- **Search-time contamination**: Scale AI researchers found search agents retrieving benchmark answers from HuggingFace-hosted datasets for ~3% of questions, with accuracy on those dropping substantially when HF was blocked — [arXiv 2508.13180](https://arxiv.org/abs/2508.13180) [PK; verify numbers]. METR warns containerized evals may overestimate real-world ability "due to similar RL environments becoming common in training" — [METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **Task validity**: the Agentic Benchmark Checklist paper found flaws such as tau-bench crediting empty/trivial responses and estimated mis-estimation of agent performance up to ~100% relative — [arXiv 2507.02825](https://arxiv.org/abs/2507.02825) [PK; verify]. Epoch reports benchmark flaws hide ~three months of AI progress — [alphasignal summary](https://alphasignal.ai/news/epoch-finds-benchmark-flaws-hide-three-months-of-ai-progress) [AGG].
- **Judge reliability**: METR finds an AI judge overrates outputs of similarly strong or stronger models by ~0.2/1 vs a human scorer; only 9% of METR time estimates come directly from human baselines; finding human baseliners who beat models is "challenging and expensive" — [METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/). Openbenchmarks itself relies on an LLM judge for industry and ambiguous HQ — [GitHub](https://github.com/openbenchmarks-labs/OB-Company-Enrichment).
- **Cost-aware metrics**: "AI Agents That Matter" (2024) argued accuracy-only leaderboards reward cost-blind agents — [arXiv 2407.01502](https://arxiv.org/abs/2407.01502) [PK]. HAL (Princeton, ICLR 2026): 21,730 rollouts, 9 models × 9 benchmarks, ~$40,000; "agents can be 100x more expensive while only being 1% better"; HAL has **paused** adding new models to focus on reliability — [hal.cs.princeton.edu](https://hal.cs.princeton.edu/), [ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/hash/a0928f924a344aaebbb7f6cd8d56e34c-Abstract-Conference.html) [PR]. Reanalysis of 58,197 HAL run-task records: **27 of 35 steps on accuracy–cost Pareto frontiers are statistically unresolved**; reported costs differ from token-based estimates by up to 11.7×; successive halving reached the same SWE-bench selection with 6.6% of exhaustive spend — [arXiv 2611.21515](https://arxiv.org/pdf/2611.21515) [PP]. Reliability science paper — [arXiv 2602.16666](https://arxiv.org/pdf/2602.16666) [PP].
- **Lifecycle cost**: METR finds tasks that cost more to build show 2.9× worse model performance (~1.5 doublings); each doubling in task lifecycle cost delays the 50% threshold ~4.6 months — [METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/). Cheap benchmarks systematically overstate capability.
- **Freshness**: FreshQA (2023) separates never-changing, slow-changing and fast-changing facts and false-premise questions — [arXiv 2310.03214](https://arxiv.org/abs/2310.03214) [PK]; used today as a search-API test set (Brave led FreshQA in cloro's run) — [cloro](https://github.com/cloro-dev/web-search-api-benchmark).
- **Vendor self-benchmarks**: Tavily/cloro/You.com SimpleQA disagreement (above); Riveter self-run 94.8% with "board's own judge run pending" — [Riveter](https://www.riveterhq.com/blog/company-enrichment-benchmark).
- **Tool-description quality as a confound**: 856 tools across 103 MCP servers scored with a 6-component rubric; LLM augmentation raised median quality 2.7–4.0 points, evaluated on MCP-Universe, with a context-cost trade-off — [arXiv 2602.14878](https://arxiv.org/abs/2602.14878) [PP]. "From Docs to Descriptions": 18 smell categories over 10,831 MCP servers; fixing functionality/accuracy smells changed tool selection by +11.6%/+8.8% (p<0.001); among functionally equivalent servers, standard-compliant descriptions were selected 72% vs 20% baseline — [arXiv 2602.18914](https://arxiv.org/html/2602.18914v1) [PP]. I.e., **agents choose vendors partly on description wording, not on quality** — directly relevant to "CHOICE" arms.

### Inferences
- The reproducibility recipe for supply-side evaluation is now clear in the literature (record the tool responses once, replay deterministically, hash the snapshot, keep a live mode for drift), but it is used for agents/web environments, not for comparing paid data vendors.
- Description-driven tool selection means an agent's "choice" between vendors is a measurable, manipulable quantity — vendors have a commercial incentive to optimize descriptions (a form of agent-SEO), and nobody audits whether agents' choices track actual vendor quality.
- Statistical rigor (paired tests, bootstrap, unresolved-rank reporting) is the exception; Openbenchmarks uses paired bootstrap, HAL reanalysis shows most Pareto steps are noise.

### Gaps
- No paper found that applies record/replay specifically to paid data/enrichment API comparison, or that reports joint-field accuracy and inter-vendor error correlation.
- Exact numbers for search-time contamination and ABC checklist were not re-verified this session.

## 4. Longitudinal tracking of model releases ("capability curves")

### Takeaway
METR (time horizons) and Epoch AI (benchmarking hub, saturation analysis) dominate longitudinal model tracking; HAL and Artificial Analysis add cost dimensions. All track models; nobody tracks how the value of a given tool/vendor to agents changes as models improve (e.g. whether a data vendor becomes redundant as base models + web search get better).

### Cited Findings
- METR: 50% time horizon doubling ~3.6 months combined (CI 2.08–4.94), ~1.65 months on TH2 verifiable subset; Jan 2026 TH1.1 gave ~131 days post-2023; original 2025 paper ~7 months since 2019; METR Capability Index shows no clear overall acceleration; METR suite ceiling (200 h) reachable ~Jul 2027 — [METR Q4 2026](https://metr.org/blog/2026-11-20-q4-2026-capability-update/); a secondary source says METR's time-horizon page stopped updating new models in Sep 2026 — [search summary of agitracker/honeyhive](https://agitracker.io/blog/metr-time-horizons-2026/) [AGG].
- Epoch AI: benchmarking hub and analyses of saturation (median ~13 months for 2024–25 benchmarks) — [Half-Life Illusion](https://dupuisb.github.io/ai-benchmark-half-life/) [AGG]; [Epoch Substack](https://epochai.substack.com/p/are-ai-benchmarks-doomed) [CO].
- HAL paused leaderboard updates to focus on reliability (consistency, robustness, safety dashboards) — [HAL](https://hal.cs.princeton.edu/).
- Openbenchmarks' model-only baseline (GPT-6.3 Astra) in the enrichment benchmark is included but unranked — the only sign of a "does the model alone already know this?" arm in vendor benchmarks — [GitHub](https://github.com/openbenchmarks-labs/OB-Company-Enrichment).

### Inferences
- A "vendor necessity curve" — the marginal accuracy a data vendor adds over (a) model alone and (b) model + generic web search, re-measured at each model release — is an unoccupied longitudinal series. As the METR curve steepens, this is exactly the number data vendors and their buyers would care about (commoditization risk).

### Gaps
- Artificial Analysis and HELM 2026 longitudinal agent/tool work not retrieved this session.

## 5. Gap between benchmark results and real-world agent deployments

### Takeaway
Evidence is consistent but mostly from position papers, reviews and new benchmarks: benchmark gains correlate only weakly with deployment value, real deployments are short and supervised, and benchmarks built from real traces show far lower pass rates.

### Cited Findings
- "Benchmarked Yet Not Measured" (2026 position paper): reviews 28 deployment cases; three divergence patterns — proxy displacement, temporal collapse, distributional concealment — [arXiv 2605.06856](https://arxiv.org/pdf/2605.06856) [PP].
- Springer AI Review (2026): reports r = 0.38 between benchmark success and deployment viability; argues methodology is the bottleneck — [Springer](https://link.springer.com/article/10.1007/s10462-026-11571-0) [PR; single statistic, treat cautiously].
- TraceDance (ByteDance/UIUC): benchmarks auto-built from real deployment traces; nine frontier LLMs average 26.7% pass rate — [arXiv 2609.33295](https://arxiv.org/pdf/2609.33295) [PP], [aiweekly](https://aiweekly.co/editors-blog/found-first-nine-frontier-llms-average-26-7-pass-rate-on-auto-built-real) [AGG].
- Pan et al. 2025 (practitioner study, 306 practitioners + 20 case studies): production agents are simple and tightly supervised; reliability top challenge; 68% execute ≤10 steps before human intervention — cited via search summary of a 2026 paper [PP; secondary citation].
- METR: real-world capability may be overestimated by evals resembling RL training environments; higher-cost tasks 2.9× harder — [METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- MCP description-smell papers show deployment-relevant behaviour (which tool an agent picks) is driven by surface text — [arXiv 2602.18914](https://arxiv.org/html/2602.18914v1).

### Inferences
- "Temporal collapse" (benchmarks freeze facts that change in the world) is the main failure mode for data-vendor evaluation: company HQ/LinkedIn facts drift; a CHANGED stratum and freshness/staleness measurement address exactly this.

### Gaps
- No large controlled study measuring transfer from vendor-benchmark rank to downstream agent business outcomes (e.g. GTM pipeline quality) was found.

---

## Deepest problems
1. **Non-stationary environments vs reproducibility**: live web/APIs change daily, so vendor scores are point-in-time; fixed corpora (BrowseComp-Plus) or frozen snapshots (EvidenceQuest, WebArxiv) trade realism for reproducibility; only dual-mode (record + live drift check) designs address both ([2508.06600](https://arxiv.org/abs/2508.06600v1), [2612.16826](https://arxiv.org/html/2612.16826)).
2. **Attribution: tool vs model vs harness**: the same model swings ~14 pts with a different retriever (BrowseComp-Plus); the same search API swings 20+ pts depending on who ran SimpleQA (Tavily vs cloro). Scores are properties of (model, tool, harness, judge, date) tuples, almost never factored.
3. **Statistical fragility of rankings**: 27/35 HAL Pareto steps unresolved; cost reports off by up to 11.7× ([2611.21515](https://arxiv.org/pdf/2611.21515)).
4. **Saturation speed**: ~13-month median; Openbenchmarks retired Company-News for saturation one day after V2; METR saturated TH1.1 within a year.
5. **Judge and baseline cost**: LLM judges overrate stronger models; human baselines scarce (9% in METR) ([METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)).
6. **Selection driven by descriptions, not quality**: 72% vs 20% selection from description compliance alone ([2602.18914](https://arxiv.org/html/2602.18914v1)).
7. **Benchmark→deployment transfer weak** (r≈0.38; 26.7% on real-trace tasks).

## Already crowded/solved
- **Model-side tool-calling/MCP benchmarks**: BFCL, tau/tau2, MCP-Universe, MCPMark, MCP-Bench, LiveMCPBench, MCPToolBench++, MCPAgentBench, TheMCPCompany, MCP-Atlas — ≥10 in ~12 months, backed by Berkeley, Sierra, Salesforce, Scale. MCP-Atlas tops ~90% by Dec 2026 [AGG].
- **General agent capability tracking**: METR, Epoch, HAL, Artificial Analysis, LMArena (incl. Search Arena with 183k votes).
- **Simple factual lookup for search APIs (SimpleQA/SimpleQA Verified)**: top APIs ≥97% (cloro) — saturated; differences not significant.
- **Breadth-first independent vendor leaderboards**: Openbenchmarks already covers search, company enrichment/funding/news/lookalikes, doc parsing, inference, voice, STT/TTS with ~2-month version cadence. Competing head-on on breadth is not viable for a small team.
- **Fixed-corpus deep-research eval**: BrowseComp-Plus (ACL 2026) owns it.

## Open gaps a small team could own
1. **Counterfactual vendor value for agents (necessity/replaceability)**: measure agent outcomes with vendor vs with generic web search vs model-alone vs vendor removed, per stratum. Openbenchmarks ranks vendors head-to-head on per-field accuracy and includes an unranked model-only baseline, but publishes no removal/substitution delta ([GitHub](https://github.com/openbenchmarks-labs/OB-Company-Enrichment)). Not found anywhere in the literature.
2. **Joint-record accuracy and error correlation across vendors**: per-field yield (Riveter/Openbenchmarks) hides whether a record is fully usable and whether vendor B covers vendor A's misses (e.g. Exa LinkedIn 5.3% vs founded year 97.6% — complementary error profiles ([Riveter](https://www.riveterhq.com/blog/company-enrichment-benchmark))). Waterfall/ensemble value is a direct buying question.
3. **Record/replay vendor evaluation with drift checks**: apply StableToolBench/Chronicle/EvidenceQuest-style recorded snapshots and hashes to paid APIs, so every leaderboard row is replayable at zero marginal cost and re-scorable with new judges/models, plus a periodic live re-record to measure vendor drift and freshness (CHANGED stratum).
4. **Agent choice vs vendor quality audit**: given description-driven selection (72% vs 20%), measure whether agents' CHOICE among vendors tracks measured quality and cost — "agent-SEO" auditing, valuable to vendors and buyers.
5. **Vendor necessity curve over model releases**: re-measure the marginal value of a data vendor at each frontier release (as METR does for capability). Commoditization timing is a board-level question for data vendors; no one tracks it.
6. **Statistically honest cost-per-correct rankings**: report unresolved ranks (paired bootstrap, integer cents/micro-USD, cost per correct joint record), building on the HAL reanalysis critique ([2611.21515](https://arxiv.org/pdf/2611.21515)).
7. **Long-tail and changed-fact strata**: public benchmarks saturate on head entities (Company-News retired for saturation); difficulty and buyer value concentrate in long-tail/recently-changed companies — consistent with METR's lifecycle-cost finding that harder-to-build tasks are where models still fail.
