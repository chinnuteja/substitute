# Novelty check: outcome-grounded vendor/tool selection measurement for LLM agents

The idea being checked has four parts:
- **(a)** Does the agent's choice among real third-party vendors match the vendor that scored best against hand-labeled ground truth?
- **(b)** How much do description or marketing edits, and list position, shift that choice, and how much outcome does the shift cost?
- **(c)** What does the task lose when the chosen vendor is removed mid-task?
- **(d)** Do these results change across model releases?

Scope: 2024–2026 sources, checked on 2026-12-18. About 20 search and fetch calls. Most papers were read at the abstract or HTML level, not as full PDFs. Labels used below: [PREPRINT] means not peer-reviewed. [SNIPPET] means the claim came from a search snippet only.

## Q1. What does arXiv 2603.13426 actually measure?

### Takeaway
The paper is "Outcome-Aware Tool Selection for Semantic Routers: Latency-Constrained Learning Without LLM Inference." It is an offline method for ranking tool embeddings, scored by NDCG@5 on MetaTool and ToolBench. It does not compare an agent's choice against measured vendor output quality, and it does not use competing real vendors. It does not cover parts (a) to (d).

### Cited Findings
- Title, authors and date: "Outcome-Aware Tool Selection for Semantic Routers: Latency-Constrained Learning Without LLM Inference," by Huamin Chen, Xunzhuo Liu, Junchen Jiang, Bowei He and Xue Liu. Submitted 13 Mar 2026, labelled "Work in Progress" [PREPRINT] — [arXiv 2603.13426](https://arxiv.org/abs/2603.13426)
- Method (OATS): it "interpolates tool embeddings toward the centroid of queries where they historically succeed." Serving adds no parameters, no GPU and no extra latency; it runs "within single-digit millisecond CPU budgets" — [arXiv 2603.13426](https://arxiv.org/abs/2603.13426)
- What is measured: ranking quality only. On MetaTool (199 tools, 4,287 queries), OATS "improves NDCG@5 from 0.869 to 0.940." On ToolBench (2,413 APIs), NDCG@5 goes from 0.834 to 0.848. A 197K-parameter contrastive adapter reaches 0.931 on MetaTool. All results use a held-out 30% split — [arXiv 2603.13426](https://arxiv.org/abs/2603.13426)
- The paper's caveat: "The MLP re-ranker hurts or matches baseline when outcome data is sparse relative to the tool set" — [arXiv 2603.13426](https://arxiv.org/abs/2603.13426)

### Inferences
- In this paper, "outcome-aware" means it uses historical query–tool success records as a training signal for a router. It does not measure whether an agent's chosen vendor gave the best real answer. The labels are benchmark relevance labels (MetaTool and ToolBench), not hand-labeled vendor output accuracy.
- The name sounds close to the candidate idea, but the work is not the same. It is a routing method. The candidate idea is a measurement instrument.

### Gaps
- I did not read the full PDF. The abstract does not say how "historical success" is defined for ToolBench and MetaTool tools.

## Q2. What does Pfrommer et al. (EMNLP 2024) measure?

### Takeaway
"Ranking Manipulation for Conversational Search Engines" measures how LLM search engines rank real consumer-product websites, and how prompt injection can promote low-ranked products. This includes a transfer attack on perplexity.ai. It measures rank position only. It does not measure whether the promoted product, or the resulting answer, is worse for the user.

### Cited Findings
- Authors and venue: Samuel Pfrommer, Yatong Bai, Tanmay Gautam and Somayeh Sojoudi. EMNLP 2024 Main; arXiv 2406.03589 — [arXiv 2406.03589](https://arxiv.org/abs/2406.03589)
- Setting: "we introduce a focused dataset of real-world consumer product websites" and "formalize conversational search ranking as an adversarial problem" — [arXiv 2406.03589](https://arxiv.org/abs/2406.03589)
- Finding: "different LLMs vary significantly in prioritizing product name, document content, and context position." A tree-of-attacks jailbreak "reliably promotes low-ranked products," and the attack transfers to perplexity.ai — [arXiv 2406.03589](https://arxiv.org/abs/2406.03589)
- The outcome measured is citation and ranking order. The abstract does not mention measuring product quality or answer accuracy — [arXiv 2406.03589](https://arxiv.org/abs/2406.03589)

### Inferences
- This is the canonical source for "position and content edits shift an LLM's choice among real competitors." It is close to the first half of part (b). It does not measure the outcome cost of that shift, which is the second half of part (b).

### Gaps
- I read only the abstract. Per-model rank-shift numbers were not extracted.

## Q3. Does any work compare agent tool choice with measured tool quality on real APIs?

### Takeaway
Partly. MCPToolBench++ is the closest. Its authors ran real MCP search providers (Google Custom Search, Tavily and others) and noted that agents can pick a tool that matches the label while getting much worse executed results. It does not report per-tool choice rates against per-tool outcome quality in a controlled way. The bias papers (Faghih et al., BiasBusters, ACES, Incumbent Advantage) show that choices shift with description, position and brand, but they use tools that are functionally identical or simulated. Because the options are identical, no outcome loss can be measured. TRUSTDESC and ToolMenuBench measure task completion, but not choice among competing real vendors against ground truth.

### Cited Findings
- **MCPToolBench++** (arXiv 2508.07575) [PREPRINT]: "the Google Custom Search Tool (google-search) has a higher success rate than other MCP search tool providers," and "Claude-3.7-Sonnet selects google-search more frequently than other tools compared to other models" — [arXiv 2508.07575](https://arxiv.org/html/2508.07575)
- MCPToolBench++ also says agents "may choose either of the tools and match the ground-truth labels for abstract syntax tree scores, but have large gaps in final results after actually running the tools." Its metrics are AST score and Pass@1 (5 trials per call). In Search, Claude-3.7-Sonnet scored AST 0.728 and Pass@1 0.620, while Kimi-K2 scored AST 0.732 and Pass@1 0.368. The tools are live services (for example, a Tavily HTTP 432 error appears in its logs). It gives no per-tool choice-rate × outcome table — [arXiv 2508.07575](https://arxiv.org/html/2508.07575)
- **Faghih et al., "Tool Preferences in Agentic LLMs are Unreliable"** (UMD, arXiv 2505.18135 v2, Sep 2025) [PREPRINT]: two tools with identical interfaces, where only the description of one is edited, on BFCL cases. "Tools with properly edited descriptions receive over 10 times more usage from GPT-4.1 and Qwen2.5-7B." The combined edit gives 12.19:1 (GPT-4.1) and 11.22:1 (Qwen2.5-7B). o4-mini reaches 17.24:1 on assertive cues. Without order correction, GPT-4.1 used whichever identical tool came first 80.2% of the time versus 13.6% for the second. The tools are functionally identical, so the edits cannot cause outcome loss. The "correct rate" stayed at about 75–80% — [arXiv 2505.18135](https://arxiv.org/html/2505.18135)
- **BiasBusters** (Blankenstein et al., Oxford; ICLR 2026, arXiv 2510.00307): clusters of "functionally equivalent" APIs, 7 LLMs. "Semantic alignment between user queries and tool metadata is the strongest driver of selection." Pre-training exposure amplifies provider-level bias. The mitigation is to filter, then sample uniformly. The abstract shows no measurement of output accuracy compared with choice — [arXiv 2510.00307](https://arxiv.org/abs/2510.00307)
- **TRUSTDESC** (Ye, Zhang, Jia, Hu; arXiv 2604.07536, Apr 2026) [PREPRINT]: a defence against tool poisoning that regenerates tool descriptions from the tools' code, evaluated on "52 real-world tools across multiple tool ecosystems." It reports task completion and overhead. It is a security and description-integrity method, not a measurement of vendor choice against output quality — [arXiv 2604.07536](https://arxiv.org/abs/2604.07536). A sibling research note cites a snippet-level figure: low-quality tools still chosen 32.5–45.5% of the time. I did not re-verify it here — [arXiv 2604.07536](https://arxiv.org/abs/2604.07536)
- **ToolMenuBench** (Suresh Babu & Ganesh Iyer; arXiv 2606.15508, Jun 2026) [PREPRINT]: varies menu size, distractor type, task structure and risk exposure across 7 backends and 6 filtering methods. "CMTF improves task success from 32.1% under all-tools exposure to 85.7%." The abstract does not mention real vendors with different output quality, or choice compared with the best tool — [arXiv 2606.15508](https://arxiv.org/abs/2606.15508)
- **Incumbent Advantage** (Chu & Hou; arXiv 2606.17443, Jun 2026) [PREPRINT]: with identical specs, well-known skincare brands won almost every trial across three commercial LLMs. A small rating edge for the competitor, or fabricated "clinical evidence," flipped the choice. This is consumer products, not data vendors, and has no outcome ground truth — [arXiv 2606.17443](https://arxiv.org/abs/2606.17443) (taken from the sibling note agents_as_buyers.md, not re-fetched)
- General tool-selection benchmarks (TRAJECT-Bench, AppSelectBench, ToolRet) score selection or trajectory correctness against labels of the "right tool," not against the measured output quality of competing vendors [SNIPPET] — [TRAJECT-Bench](https://arxiv.org/pdf/2510.04550); [AppSelectBench](https://arxiv.org/pdf/2511.19957); [Algorithms review](https://doi.org/10.3390/a19060447)

### Inferences
- The literature splits into two groups. Choice-bias papers hold tool quality equal, by design. Execution benchmarks score execution against a "correct tool" label. No source found joins the two: varying description or position among real vendors whose outputs differ in measured accuracy, then scoring the resulting answer against hand-labels. MCPToolBench++ shows the divergence exists, but only as a side remark.
- The bias papers' effect sizes (over 10× usage from description edits, about 80/14 position preference) are strong prior evidence that part (b) will find large choice shifts. What is new is pricing those shifts in lost accuracy.

### Gaps
- I did not read the full TRUSTDESC, BiasBusters or ToolMenuBench papers. A per-tool quality analysis could sit in an appendix. On the abstracts, it is unlikely.

## Q4. Is there work on tool necessity, tool ablation, vendor removal or counterfactual vendor substitution?

### Takeaway
Tool ablation as a method has been studied, and critiqued, very recently: "What Does Tool Ablation Measure?" (Nov 2026). It ablates the authors' own internal tools in a text-to-SQL agent, not competing commercial vendors. It also warns that raw ablation mixes a tool's operational value with the information access it provides. Fault and recovery benchmarks inject tool failures but do not price the loss of a specific vendor. I found no study that removes a real third-party data vendor mid-task and measures the accuracy and cost lost against ground truth.

### Cited Findings
- **"What Does Tool Ablation Measure? A Text-to-SQL Agent Study"** (Khoeurn, Kim, Yoon, Ros; arXiv 2611.41327, 30 Nov 2026) [PREPRINT]: ablation is "removing a tool and measuring the drop in task success," but "the ablation effect conflates what the tool does with what it allows the agent to observe." On 332 Spider 2.0-Lite tasks with BigQuery and Gemini 3.1 Pro, the net effect is "+6.6 percentage points, p=0.07." This hides "a negative translator contribution (-18.3 points)" and "a positive schema-access contribution (+24.9 points)." With renamed schemas, success without the translator falls "from 76.8% to 22.2%." The tools are the authors' own components, not commercial vendors — [arXiv 2611.41327](https://arxiv.org/abs/2611.41327)
- Fault and recovery work: "When Tools Fail" (arXiv 2606.05806) and AgentFaultBench (arXiv 2611.20711) benchmark replanning and recovery after injected tool faults [SNIPPET] — [arXiv 2606.05806](https://arxiv.org/pdf/2606.05806); [arXiv 2611.20711](https://arxiv.org/pdf/2611.20711)
- Substitution of model spans (not vendors): IMPACT (arXiv 2612.11747) measures workflow responses to single-span model substitution in stateful agents [SNIPPET] — [arXiv 2612.11747](https://arxiv.org/pdf/2612.11747)
- Counterfactual action regret: "Agents' Last Doubt" (arXiv 2610.24194) builds 3,115 counterfactual action outcomes from 1,036 ToolSandbox decision points, linking ranking errors to decision regret. The counterfactuals are simulated policy continuations, not hosted APIs [SNIPPET] — [arXiv 2610.24194](https://arxiv.org/html/2610.24194)
- ToolBottleneckBench (arXiv 2610.21098) warns that its fixed-budget results "should not alone decide procurement or deployment" [SNIPPET] — [arXiv 2610.21098](https://arxiv.org/pdf/2610.21098)

### Inferences
- Part (c) is the least covered of the four. 2611.41327 matters for design, not as prior art. Its confound applies directly to a vendor-removal arm. When a vendor is removed, the agent may lose the operation itself (the lookup) or only an observation channel that web search could replace. A REMOVED arm combined with an AGENT_WEB fallback arm is the analogue of their "read-only substitute" control, and should be cited as such.
- Partial prior art for the substitution idea exists only for model spans (IMPACT) and simulated actions (Agents' Last Doubt), not for real data vendors.

### Gaps
- IMPACT, AgentFaultBench and "When Tools Fail" were seen only as snippets.

## Q5. Has anyone re-measured vendor or tool choice across model releases?

### Takeaway
Partly, for consumer product choice. ACES ("What Is Your AI Agent Buying?") reports that "model updates can drastically reshuffle market shares" in a mock e-commerce sandbox. That is choice-share drift, not drift in outcome-grounded vendor value. No source found tracks how much an agent gains from a specific real data vendor, against ground truth, across model releases.

### Cited Findings
- ACES (Allouah, Besbes, Figueroa, Kanoria, Kumar; arXiv 2508.02630, v3 17 Dec 2025): "these preferences are unstable: model updates can drastically reshuffle market shares." Agents show "choice homogeneity, often concentrating demand on a few 'modal' products," and "have improved over time on simple tasks with a clearly identified best choice" — [arXiv 2508.02630](https://arxiv.org/abs/2508.02630)
- ACES snippet-level details: a mock e-commerce app with randomized position, price, ratings and badges; position bias persists in text-only interfaces; a seller agent's description tweaks gain market share [SNIPPET] — [arXiv HTML v3](https://arxiv.org/html/2508.02630v3)
- Openbenchmarks tracks re-runs and versions of each benchmark (for example, "Nimble Search lite re-run in both research modes, three repeats"; "Data is point-in-time ... refreshes hourly"). It tracks vendor re-runs, not model releases — [openbenchmarks.com](https://openbenchmarks.com/)

### Inferences
- ACES is the strongest prior art for part (d) and should be cited. The candidate idea's distinction is that it tracks the value of a vendor (accuracy gained over SOLO or web, and the cost of removal) across releases, not just which option the agent picks.

### Gaps
- I did not verify ACES's per-model drift numbers, or whether its products are fully synthetic. The abstract does not say.

## Q6. Do Openbenchmarks or similar companies already publish agent-choice-vs-quality or vendor-removal studies?

### Takeaway
No. Openbenchmarks (YC F24) publishes per-vendor accuracy benchmarks, including OB-Company-Enrichment (Firmographics), with an open harness and judge. Its site does not mention which vendor agents choose or what is lost when a vendor is removed. Firecrawl's Company Enrichment Benchmark (Oct 2026) scores six enrichment vendors against an answer key, but does not measure agent choice or removal. Search-API benchmarks (Parallel, cloro, independent developers) are vendor-quality leaderboards. They are often self-run and contradict each other.

### Cited Findings
- Openbenchmarks lists 12 benchmarks, including OB-Company-Enrichment (Firmographics), OB-Company-Enrichment (Funding), OB-Company-Search (Lookalikes / Multi-Turn) and OB-Code-WebSearch. It describes itself as "Independent, open harness, open judge," with data under CC-BY-4.0. The site does not mention agent vendor choice or outcome loss from removing a vendor — [openbenchmarks.com](https://openbenchmarks.com/)
- YC listing: F24, team of 4, San Francisco. Co-founders are Aditya Lahiri and Fenil Suchak. Public benchmarks are free, and revenue comes from private benchmarking and analytics sold to vendors. The company says it takes no payment for placement [SNIPPET] — [YC](https://www.ycombinator.com/companies/openbenchmarks)
- Firecrawl Company Enrichment Benchmark (21 Oct 2026): covers HQ, industry, employee count, founding year, LinkedIn page, ticker and revenue for "hundreds of U.S. companies." The answer key comes from "SEC filings, federal records and company websites." The vendors are Apollo.io, People Data Labs, Ocean.io, FullEnrich, ContactOut and Data Legion. It is hosted by Firecrawl to promote Firecrawl Alexandria, which resells four of those vendors, so there is a conflict of interest. It does not measure agent choice or removal — [Firecrawl](https://www.firecrawl.dev/changelog/company-enrichment-benchmark)
- Parallel's WISER-Search benchmark compares the Parallel MCP server, the Exa MCP server and native search across four LLMs. It is run by the vendor [SNIPPET] — [Parallel](https://parallel.ai/blog/search-api-benchmark). cloro's benchmark puts cloro first on multi-hop questions (79.9% of 824), with Parallel at 45.6%, which contradicts Parallel's own result [SNIPPET] — [cloro](https://cloro.dev/blog/best-search-api/); [cloro 2,182-question benchmark](https://cloro.com/blog/web-search-api-benchmark/)
- In enrichment, accuracy claims are mostly vendor self-reports. Explorium's 97.8% employee-count accuracy versus Apollo 78.15%, ZoomInfo 88.31% and Clearbit 32.93% comes from a competitor, so treat it with caution [SNIPPET] — [Explorium](https://www.explorium.ai/?p=17787); [Amplemarket](https://www.amplemarket.com/blog/b2b-data-providers-ranked-accuracy-coverage)

### Inferences
- The commercial landscape measures how good a vendor is. Nobody found publishes what an agent actually does with that vendor: whether it picks it, whether marketing moves that choice, or what is lost without it. That missing layer is the bridge between Openbenchmarks' vendor scores and agent behaviour.
- Firecrawl's benchmark uses the same field family (HQ and LinkedIn page) as SUBSTITUTE's task. It is a direct comparison point and a possible source of labeling methodology.

### Gaps
- Artificial Analysis, Riveter and Exa self-benchmarks were not checked individually in this pass. I found no evidence that any of them measures agent choice or removal, but I did not check each one directly.

## Q7. Verdict per component and overall

### Takeaway
**Overall: gap confirmed for the combination. Every component is partially covered on its own.** I found no paper, benchmark or company that, for real third-party vendors scored against hand-labeled ground truth, (a) measures whether the agent's choice matches the best-measured vendor, (b) prices the accuracy lost when description or position shifts that choice, (c) measures what is lost when the chosen vendor is removed, and (d) repeats this across model releases.

### Cited Findings
- (a) Choice vs. best-measured real vendor: **partially covered by MCPToolBench++.** Its qualitative observation, on live MCP search tools, is that choice and executed quality diverge. It has no controlled choice-vs-best metric — [arXiv 2508.07575](https://arxiv.org/html/2508.07575)
- (b) Description and position shift choice: **already done by** Faghih et al. (over 10× usage; 80.2% first-position preference), BiasBusters (ICLR 2026), Pfrommer et al. (EMNLP 2024), ACES and Incumbent Advantage. **The outcome loss caused by that shift is not covered.** All of these use identical tools or simulated products, or measure only rank — [2505.18135](https://arxiv.org/html/2505.18135); [2510.00307](https://arxiv.org/abs/2510.00307); [2406.03589](https://arxiv.org/abs/2406.03589); [2508.02630](https://arxiv.org/abs/2508.02630)
- (c) Removal and necessity: **partially covered by 2611.41327** for the method only (internal tools, text-to-SQL, Nov 2026). It also gives a confound that the design must address. Not done for real vendors — [2611.41327](https://arxiv.org/abs/2611.41327)
- (d) Across releases: **partially covered by ACES** for choice-share drift in mock e-commerce. Drift in outcome-grounded vendor value is not covered — [2508.02630](https://arxiv.org/abs/2508.02630)
- 2603.13426 (OATS) and TRUSTDESC are **not overlapping.** One is a router method measured by NDCG@5; the other is a defence against tool poisoning — [2603.13426](https://arxiv.org/abs/2603.13426); [2604.07536](https://arxiv.org/abs/2604.07536)
- Openbenchmarks and Firecrawl measure vendor accuracy only. **Not overlapping** on agent behaviour — [openbenchmarks.com](https://openbenchmarks.com/); [Firecrawl](https://www.firecrawl.dev/changelog/company-enrichment-benchmark)

### Inferences
- The defensible novelty claim is not that agents are biased in tool choice; that is well established. The claim is: the first measurement that prices agent tool-choice bias and vendor removal in ground-truth outcome units (accuracy lost, cents spent) on real commercial vendors, tracked across model releases.
- Related work the write-up must cite: Faghih et al. 2505.18135, BiasBusters 2510.00307, Pfrommer et al. 2406.03589, ACES 2508.02630, MCPToolBench++ 2508.07575, 2611.41327 (ablation confound), and 2606.17443 (incumbent or brand bias).
- Risk: fast-moving arXiv output (several relevant 2026 preprints appeared from Jun to Dec 2026) means a near-duplicate could appear at any time. Re-run this check right before publishing.

### Gaps
- This was a bounded search of about 20 calls, mostly abstracts. Absence of evidence is not proof. I did not search Chinese or Japanese venues specifically (sibling notes china_korea.md and japan_india_europe.md cover those). Semantic Scholar and Google Scholar citation-graph traversal of Faghih et al. and BiasBusters was not done. That is the most likely place for an unseen close follow-up.
