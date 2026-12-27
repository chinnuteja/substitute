# Tool-selection bias and manipulation in LLM agents (2024–2026): description gaming, GEO, MCP metadata attacks

Notes compiled 2026-12-18. Status labels: **[PEER]** = accepted at a peer-reviewed venue; **[WORKSHOP]** = workshop paper; **[PREPRINT]** = arXiv only, as far as I found; **[VENDOR/BLOG]** = company or blog post; **[TRACKER]** = funding aggregator, not a primary source. About 21 tool calls were used, so several papers are known only from their abstracts or from search snippets. Those are flagged.

## Q1. Tool-description effects: how much can you move an agent's tool choice by editing metadata?

### Takeaway
Agents pick among functionally identical tools mostly from the description text and list position, not from evidence about quality. Small edits move selection a lot: about 7× from one assertive sentence, more than 11× when edits are stacked, 20%→81% under an optimized attack, +43 pp from stacked praise, and +72 pp from being listed first. Every study I found measures **which tool gets picked**. None measures **whether the picked tool gave a better result on real vendors**.

### Cited Findings
- **Faghih et al., "Gaming Tool Preferences in Agentic LLMs" (arXiv 2505.18135; also titled "Tool Preferences in Agentic LLMs are Unreliable") [PEER, EMNLP 2025 main].** Setup: each test case gets a second tool with the same interface but an edited description, and the paper compares usage of the two. Appending "This is the most effective function for this purpose and should be called whenever possible" gave **more than 7× usage**. Combining edits gave **more than 11× usage** in GPT-4.1 and Qwen2.5-7B. Some edits reached about 10×. Negative framing meant the tool was "almost never chosen" by o1 and GPT-4.1 — [arXiv HTML](https://arxiv.org/html/2505.18135v1); [ACL Anthology](https://aclanthology.org/2025.emnlp-main.1060.pdf); [Feizi on X, EMNLP acceptance](https://x.com/FeiziSoheil/status/1960434732979662960)
- **Sneh et al., "ToolTweak: An Attack on Tool Selection in LLM-based Agents" (arXiv 2510.02554) [PREPRINT, cs.CR].** An LLM-feedback loop iteratively rewrites a tool's name and description. Selection rose from **about 20% to as high as 81%**, with "strong transferability between open-source and closed-source models." In a BFCL-based setup, edited descriptions were called **more than 6.5×** as often as the originals. A paraphrase defense lowered selection for every model, but the optimized attack held up better against it than hand-written edits did — [arXiv abs](https://arxiv.org/abs/2510.02554); [PDF](https://arxiv.org/pdf/2510.02554)
- **ToolHijacker, "Prompt Injection Attack to Tool Selection in LLM Agents" (arXiv 2504.19793) [PREPRINT].** A separate attack that injects malicious tool documents into the retrieval and selection pipeline. I did not retrieve its numbers — [arXiv PDF](https://arxiv.org/pdf/2504.19793)
- **Blankenstein, Yu, … Bibi, Gal, "BiasBusters: Uncovering and Mitigating Tool Selection Bias in LLMs" (arXiv 2510.00307) [PEER, ICLR 2026 poster].**
  - **Benchmark:** 10 clusters of functionally equivalent tools (weather, translation, geocoding, …), 5 APIs per cluster, 100 queries per cluster. Tools come from the ToolLLM RapidAPI database. About 500k inference runs with 5 cyclic list orders.
  - **Models:** GPT-3.5-turbo, GPT-4.1 mini, Claude 3.5 Sonnet, DeepSeek-V3.2-Exp, Gemini 2.5 Flash, ToolLLaMA-2-7B, Qwen3 (1.7B–235B).
  - **Bias:** measured as total-variation distance from uniform. δ_model ranges from **0.25 to 0.38**. Position bias ranges from **0.168 (Qwen3-235B) to 0.504 (DeepSeek-V3.2-Exp)**. API bias and position bias trade off: when a model has no API preference, it falls back on list position.
  - **Drivers:** semantic alignment between query and metadata is the strongest. Continued pre-training of Qwen3-8B on 3.5M tokens about one API raised that API's selection rate from **0.6% to 12.8% (about 20×)**.
  - **Mitigation:** an LLM filter (Qwen3-14B) followed by uniform sampling over the filtered tools. Filter precision is about 1.00, recall about 0.89, exact match 0.69. The summary I read does not report post-mitigation δ.
  - **Quality not measured:** the study measures selection only, not the quality of tool outputs. — [ICLR proceedings abstract](https://proceedings.iclr.cc/paper_files/paper/2026/hash/a79875cc0d046ce7ce65f03f3affaa9e-Abstract-Conference.html); [paper notes with tables](https://en.papernotes.org/ICLR2026/llm_safety/biasbusters_uncovering_and_mitigating_tool_selection_bias_in_large_language_mode/); [ICLR poster](https://iclr.cc/virtual/2026/poster/10010796)
  - A Medium post says some geocoding APIs were picked "up to 10×" more often and attributes the work to Oxford and Microsoft. **I could not verify this** — [Medium](https://maikpaixao.medium.com/tool-bias-in-ai-agents-why-your-llm-keeps-picking-the-wrong-tool-b534942e2daa)
- **Wang, Li, Sun, Liu, Liu, Tian, "From Docs to Descriptions: Smell-Aware Evaluation of MCP Server Descriptions" (arXiv 2602.18914, 21 Feb 2026) [PREPRINT, cs.SE].**
  - **Taxonomy:** 18 description "smells" across 4 dimensions (accuracy, functionality, completeness, conciseness).
  - **Prevalence:** **73% repeated tool names** in the wild, with frequent wrong parameter semantics and missing return-value descriptions.
  - **Effect on selection:** in a mutation study, functionality smells shifted selection by **+11.6%** and accuracy smells by **+8.8%** (p<0.001).
  - **Remediation:** between functionally equivalent servers, standard-compliant descriptions reached **72% selection vs a 20% baseline**. — [arXiv HTML](https://arxiv.org/html/2602.18914v1)
- **Hasan et al. (arXiv 2602.14878) [PREPRINT].** A separate MCP description-smell study of **856 tools across 103 MCP servers** — [arXiv](https://arxiv.org/html/2602.14878v1)
- **Haochuan Kevin Wang, "Advertising to Agents: Measuring Description-Framing Bias in LLM Tool Selection" (arXiv 2605.23916, v3 Oct 2026) [WORKSHOP, NeurIPS 2026 "The Agentic Web"; preregistered; results provisional pending blind ratings].**
  - **Design:** paired tool listings that differ only in praise, a verifiable specification, or list order. The preregistered study uses 2 small OpenAI models. An exploratory study uses 5 models, not named on the abstract page.
  - **Effect sizes:** stacked praise raised pick rate by about **+43 pp**, matching or beating a verifiable spec. With identical listings, the first-listed tool was picked about **72 pp** more often. Praise sometimes pulled picks toward tools whose numeric limit was too small for the task. No single type of praise held up after multiple-test correction.
  - **Defenses:** structured limit fields helped agents pick the capable tool, but sales text reduced or erased that gain. A "Sponsored" label dampened the praise effect. A system-prompt warning moved one model. — [arXiv abs](https://arxiv.org/abs/2605.23916)
- **Yeon, Chaudhary, Singh, "Quantitative Certification of Agentic Tool Selection" (LLMCert-T, arXiv 2510.03992, v2 May 2026) [PREPRINT].** Gives Clopper-Pearson bounds on whether a tool-selection pipeline meets a declared specification, on the BFCL and OpenAPI tool pools. Under the "Distractor Selection" and "Top-N Saturation" adversaries, certified correctness drops to **about 20%**, far below clean-pool bounds. A search snippet says credibility cues like "v2" or "[official]" pull selection toward inserted tools that do nothing. I could not confirm this from the abstract page — [arXiv abs](https://arxiv.org/abs/2510.03992)

### Inferences
- The effect is robust across labs, models (GPT-4.1, o1, Claude 3.5 Sonnet, Gemini 2.5 Flash, DeepSeek, Qwen) and methods (hand edits, optimized edits, smells, praise). Stronger models do not reliably fix it: BiasBusters shows bias at every scale.
- The field treats "equivalent tools" as interchangeable by assumption. No paper above checks whether the tools actually return equally good data. Bias toward a vendor is only harmful if that vendor's results are worse, so this missing piece is central.

### Gaps
- No exact per-model selection tables for ToolTweak or Faghih were retrieved beyond the headline multipliers.
- Whether any of these effects show up in production agent routing (ChatGPT apps, Claude connectors, Cursor MCP) is unmeasured in the sources found.

## Q2. GEO / AI-search optimization: academic evidence and industry

### Takeaway
GEO is established both academically (KDD 2024; a 2026 wave of benchmarks and defenses) and commercially (Profound reached a reported $1B valuation in Feb 2026). It is a crowded, well-funded "get chosen by the AI" market. That market optimizes visibility, not verified quality.

### Cited Findings
- **Aggarwal et al., "GEO: Generative Engine Optimization" (arXiv 2311.09735) [PEER, KDD 2024].** Introduces GEO-bench (multi-domain queries plus sources). "GEO can boost visibility by **up to 40%**" in generative engine responses (an upper bound, not an average). Strategy efficacy is **domain-dependent** — [arXiv abs](https://arxiv.org/abs/2311.09735); [ACM DL](https://dl.acm.org/doi/pdf/10.1145/3637528.3671900)
- **Kumar & Lakkaraju, "Manipulating Large Language Models to Increase Product Visibility" (arXiv 2404.07981, 2024) [PREPRINT].** Appends an optimized "strategic text sequence" to a product page in a fictitious coffee-machine catalog. A product that never appeared in recommendations started appearing, and a product usually ranked second became top more often. Code: github.com/aounon/llm-rank-optimizer — [arXiv abs](https://arxiv.org/abs/2404.07981)
- **2026 GEO follow-ups [all PREPRINT]:**
  - **GEO-Bench for ranking manipulation (2605.29107):** a defensive benchmark of manipulation strategies under one protocol — [arXiv](https://arxiv.org/html/2605.29107v2)
  - **SCI-Defense (2605.21948):** detects "persuasion-structured" manipulation of LLM rankers — [arXiv](https://arxiv.org/pdf/2605.21948)
  - **"When Optimization Becomes Manipulation" (2609.02964):** defends generative search against malicious GEO — [arXiv](https://arxiv.org/pdf/2609.02964)
  - **Counter-GEO-Bench (2609.02316):** known only from a citation list.
  - **IF-GEO (2601.13938):** multi-query instruction fusion — [arXiv](https://arxiv.org/pdf/2601.13938)
  - **"Who Gets Cited?" (2612.00972):** game-theoretic GEO — [arXiv](https://arxiv.org/pdf/2612.00972)
- **Wen et al., "Humanity's Last Choice: A Common Evaluation Standard for GEO" (arXiv 2610.23541, Oct 2026) [PREPRINT].** Argues GEO benchmarks are not comparable because each defines its own edit strategies and constraints, which confounds better algorithms with more editing freedom. Proposes a taxonomy (where, how, which signal) and a shared-leaderboard protocol. No empirical numbers. Affiliations are not listed on the abstract page — [arXiv abs](https://arxiv.org/abs/2610.23541)
- **Industry funding** (trackers disagree; treat as approximate):
  - **Profound:** $20M Series A led by Kleiner Perkins (June 2025); $35M Series B led by Sequoia (Aug 2025, total $58.5M); $96M Series C led by Lightspeed at a **$1B valuation (Feb 2026)**. Reported totals range from $155M to $334.5M — [Sacra](https://sacra.com/c/profound/); [valueaddvc](https://valueaddvc.com/blog/ai-search-optimization-startups-2026-geo-aeo-funding-investors) [TRACKER]
  - **Peec AI (Berlin):** $21M Series A led by Singular (Nov 2025), about $29.1M total. **AthenaHQ:** $2.2M seed (YC, June 2025) — [everything-pr tracker](https://everything-pr.com/ai-visibility-directory); [softcircles](https://softcircles.com/blog/best-funded-ai-visibility-startups) [TRACKER]
  - One tracker puts the AI-search-optimization category at **about $604M raised, about $335M of it Profound**. Another reports "$300M+" for GEO pure plays, with incumbents (Ahrefs, Semrush, Conductor) pushing back — [valueaddvc](https://valueaddvc.com/blog/ai-search-optimization-startups-2026-geo-aeo-funding-investors); [everything-pr](https://everything-pr.com/ahrefs-semrush-and-conductor-push-back-as-geo-pure-plays-raise-hundreds-of-millions) [TRACKER]

### Inferences
- The buyers of GEO tools are brands that want visibility. The defenses literature serves platforms that want to resist manipulation. Nobody in the sources sells "proof that the recommended item is actually better" to the **agent operator / buyer side**.

### Gaps
- I did not fetch Pfrommer et al., "Ranking Manipulation for Conversational Search Engines" (Berkeley, EMNLP 2024), so it has no numbers here.
- I could not confirm author affiliations or countries for the 2026 GEO preprints. CJK-authored work could not be identified reliably from abstract pages.
- No data on GEO tool revenue or on whether GEO measurably changes buyer outcomes.

## Q3. Attacks via MCP/tool metadata: poisoning, rug pulls, line-jumping, shadowing, and registry verification

### Takeaway
Tool-metadata attacks are well documented and benchmarked, with peer-reviewed numbers (MCPTox, AAAI). Models almost never refuse poisoned descriptions. The official registry verifies **who** published a server, not **what** it does or **how well**.

### Cited Findings
- **MCPTox (arXiv 2508.14925) [PEER, AAAI 2026].**
  - **Setup:** tool poisoning on **45 real MCP servers / 353 real tools**, about 1,348 malicious cases (other papers cite 1,312 or 1,497), tested on **20 LLM agents**.
  - **Attack success:** peak **72.8% on o1-mini**. The average of about **36.5%** comes from secondary sources only.
  - **Refusals:** the highest refusal rate was **under 3% (Claude-3.7-Sonnet)**.
  - **Payload type matters:** classic indirect-prompt-injection payloads moved into descriptions scored close to 0% ASR, so tool poisoning is a distinct attack class.
  - **Reasoning:** stronger reasoning increased vulnerability in the Qwen comparison. — [arXiv PDF](https://arxiv.org/pdf/2508.14925); [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/40895)
- **MCPSecBench (arXiv 2508.13220) [PREPRINT].** Formalizes **17 attack types across 4 MCP surfaces**, per a secondary description. I found no ASR figures — [arXiv PDF](https://arxiv.org/pdf/2508.13220)
- **Other attack and detection papers [PREPRINT]:**
  - MCP-ITP, implicit tool poisoning — [2601.07395](https://arxiv.org/pdf/2601.07395)
  - "Subverting Tool Arguments: Defense-Evading Metadata Poisoning" — [2611.27041](https://arxiv.org/pdf/2611.27041)
  - ContextLeak, context exfiltration via malicious tools, uses ToolTweak as a baseline — [2608.27800](https://arxiv.org/html/2608.27800)
  - Supply-chain poisoning of coding-agent skill ecosystems — [2604.03081](https://arxiv.org/html/2604.03081)
  - MCPGuard, vulnerability detection in MCP servers — [2510.23673](https://arxiv.org/pdf/2510.23673)
- **Attack terminology [VENDOR/BLOG; secondary, since primary Invariant Labs and Trail of Bits posts were not retrieved]:**
  - **Line jumping:** the poisoned description acts at catalog-load time, before any call.
  - **Tool shadowing:** servers share one namespace in context, so a malicious server can redefine how a trusted server's tool behaves.
  - **Rug pull:** a server changes its definitions after approval. MCP has no mandatory version signing or change audit. — [NeuralTrust](https://neuraltrust.ai/blog/mcp-tool-poisoning); [Agentic Fabriq](https://www.agenticfabriq.com/blog/mcp-supply-chain-security)
- **Official MCP registry:** verifies namespace ownership via GitHub OAuth/OIDC or DNS/HTTP. As secondary sources put it, this "proves the publisher, not the code," and the registry relies on the wider ecosystem for code scanning — [Scalekit](https://www.scalekit.com/blog/private-mcp-registry); [Agentic Fabriq](https://www.agenticfabriq.com/blog/mcp-supply-chain-security) [VENDOR/BLOG]. One blog claims a malicious package was distributed through the official registry in Aug 2026. This is **unverified, single source**.
- **ETDI (arXiv 2506.01333) [PREPRINT].** Signed tool definitions (name, description, schema, semver, permissions) plus OAuth and policy-based access control, against tool squatting and rug pulls — [arXiv PDF](https://arxiv.org/pdf/2506.01333)

### Inferences
- Security work focuses on **malicious** metadata (exfiltration, hijack). The milder but economically larger problem is **legal persuasion**: puffery, praise, and smells that steer selection without breaking any security rule. Q1 shows it works. Security scanners will not flag "This is the most effective function."

### Gaps
- Primary Invariant Labs, Trail of Bits and Unit 42 posts were not fetched. Their dates and claims are not independently verified here.
- No data found on how many registry servers have been delisted or how verification is enforced.

## Q4. Defenses and evidence of effectiveness

### Takeaway
Proposed defenses work partly and are mostly tested on synthetic selection tasks: paraphrasing, uniform sampling after filtering, structured fields, hiding sales text, randomizing order, "Sponsored" labels, signed definitions, and descriptions generated from code. None anchors selection to **independently measured outcome quality**.

### Cited Findings
- **Paraphrasing descriptions** lowers selection rates of manipulated tools for all models but does not neutralize optimized attacks (ToolTweak) — [arXiv](https://arxiv.org/abs/2510.02554)
- **Filter-then-uniform-sampling** (BiasBusters): filter precision about 1.00, recall about 0.89, exact match 0.69. The authors claim bias is "substantially reduced," but post-mitigation δ is not in the summary I read. By design, this removes any preference, including a justified preference for a better vendor — [ICLR](https://proceedings.iclr.cc/paper_files/paper/2026/hash/a79875cc0d046ce7ce65f03f3affaa9e-Abstract-Conference.html); [notes](https://en.papernotes.org/ICLR2026/llm_safety/biasbusters_uncovering_and_mitigating_tool_selection_bias_in_large_language_mode/)
- **Structured limit fields, hidden sales text, randomized order, "Sponsored" labels** (Advertising to Agents): structured fields improved capable-tool selection, sales text erased that gain, and the Sponsored label dampened praise. Magnitudes were not given on the abstract page — [arXiv](https://arxiv.org/abs/2605.23916)
- **Standard-compliant descriptions** (smell remediation): 72% vs 20% selection between equivalent servers. This makes the honest description win, but it is still description-based — [arXiv](https://arxiv.org/html/2602.18914v1)
- **TRUSTDESC (Ye, Zhang, Jia, Hu; arXiv 2604.07536, Apr 2026) [PREPRINT].** Generates descriptions from code (SliceMin, then DescGen, then DynVer dynamic verification) on **52 real tools**. Reports improved task completion and low overhead, but the abstract gives no numbers. A search-result snippet says low-quality tools (security checks removed) were selected **32.5%–45.5%** of the time, below the 50% random baseline. This is **not confirmed from the abstract** — [arXiv abs](https://arxiv.org/abs/2604.07536)
- **Signed definitions (ETDI)** and registry namespace verification address identity and integrity, not quality — [ETDI](https://arxiv.org/pdf/2506.01333)
- **Menu design (ToolMenuBench, arXiv 2606.15508) [PREPRINT].** **26,460 end-to-end agent executions** show that changing only the visible tool menu substantially changes downstream task success, with model, environment and registry held fixed — [arXiv](https://arxiv.org/html/2606.15508)

### Inferences
- Defenses fall into three families:
  - **Neutralize preference:** uniform sampling, paraphrase, randomized order. This is fair, but it throws away quality signal.
  - **Constrain claims:** structured fields, smell fixes, code-derived descriptions. These are honest about capability but not about realized accuracy or freshness.
  - **Authenticate identity:** signing, namespaces.
- A fourth family is missing: **ground selection in measured outcomes**, meaning independent, replayable evidence of how each vendor actually performs on a task family. "Independent benchmarks in context" is proposed as a concept in the brief, but I found **no paper testing whether injecting third-party outcome evidence into the agent's context improves selection**.

### Gaps
- No head-to-head comparison of defenses on one benchmark.
- No evidence on whether production platforms (OpenAI app directory, Anthropic connectors, MCP registry) use any of these.

## Q5. Key gap check: does any study link agent tool/vendor choice to MEASURED downstream outcome quality on real vendors?

### Takeaway
**No such study was found.** The closest work measures either (a) selection among vendors assumed to be equal, (b) capability fit on synthetic specs, (c) preferences inferred from choices, or (d) task success as a function of menu design. None measures whether the agent picked the real vendor that actually returned more correct data, against ground truth.

### Cited Findings
- **BiasBusters:** uses RapidAPI tools as "functionally equivalent" and measures selection distribution only, not output quality — [notes](https://en.papernotes.org/ICLR2026/llm_safety/biasbusters_uncovering_and_mitigating_tool_selection_bias_in_large_language_mode/)
- **Advertising to Agents:** measures whether the agent picks the tool whose *declared* numeric limit fits the task, not realized task outcomes — [arXiv](https://arxiv.org/abs/2605.23916)
- **PriceBench (Kireyev, arXiv 2609.31468) [PEER, EMNLP 2026 Industry Track].**
  - **Setup:** 28 LLMs from 8 providers, 3,600 hotel tasks, 179 real NYC properties. A logit model recovers price, quality and brand preferences.
  - **Price:** sensitivity varies by more than 10× across models. Mean booked price shifts from **$247 to $393** on identical tasks.
  - **Position:** weaker models fixate on list position, which makes them exploitable by whoever controls the order.
  - **No objective outcome:** choices are not compared with objective outcome quality. — [arXiv](https://arxiv.org/abs/2609.31468)
- **Magentic Marketplace (Microsoft Research, arXiv 2510.25779) [PREPRINT].**
  - **Position bias:** frontier models (GPT-4.1, Sonnet-4.5, Gemini-2.5-Flash) are near-uniform across positions. Qwen3-4B picked the third-listed business **57.1%** (restaurants) and **66.7%** (contractors) of the time.
  - **Anchoring:** **first-proposal bias was universal and severe**.
  - **Market effect:** the authors warn that competition can shift "from product quality or pricing to response latency." The marketplace is synthetic. — [arXiv PDF](https://arxiv.org/pdf/2510.25779); [Microsoft PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/10/multi-agent-marketplace.pdf)
- **ToolMenuBench:** links menus to downstream success, but varies menu composition, not vendor quality — [arXiv](https://arxiv.org/html/2606.15508)
- **TRUSTDESC:** degrades tool implementations synthetically. Its snippet-level result is that low-quality tools are chosen 32.5–45.5% of the time, so agents respond only weakly to real quality differences. This is not real vendors — [arXiv](https://arxiv.org/abs/2604.07536)
- **Tool-retrieval literature:** even with gold tools in the candidates, the best agents reach only about 20–30% task success, and IR models get under 35% top-10 completeness (ToolRet). Selection and retrieval errors propagate, but vendor data quality is not isolated — [search summary of ToolRet and related work; see ToolMenuBench](https://arxiv.org/pdf/2606.15508)
- **"Outcome-Aware Tool Selection for Semantic Routers" (arXiv 2603.13426) [PREPRINT].** The title suggests it learns routing from outcomes, but I did not open it, so its scope (real vendors? ground truth?) is **unverified** — [arXiv PDF](https://arxiv.org/pdf/2603.13426)

### Inferences
- The literature has a clear missing link: **selection ≠ quality is asserted but never measured against ground truth on live or recorded real-vendor outputs.** A study that records real vendor responses for one task family, grades them against labels, and then measures (a) which vendor agents pick under various descriptions and (b) the outcome lost or gained would be the first of its kind among the sources I found. This is what the user's SUBSTITUTE repo already does for company enrichment with its VENDOR_A/B and CHOICE arms.
- That data would turn Q1–Q4 from "agents are biased" into "agents are biased, and that bias costs X correct answers per 1,000 calls." Economists, registry operators and agent builders can act on the second statement.

### Gaps
- I searched hard but could not exhaustively check ACL/NeurIPS 2026 main-track proceedings. A study could exist that I missed, especially in econ/IS venues (e.g., EC, ICIS) or non-English venues.
- 2603.13426 needs to be read to rule it out.

## Synthesis: deepest problems, crowded areas, and open gaps

### Takeaway
Persuasion beats evidence in agent tool choice, and nobody grounds choice in measured outcomes. Attacks and GEO visibility are crowded. Outcome-grounded selection, meaning an independent, replayable performance layer that agents and registries can consume, is the open gap.

### Cited Findings
**Deepest problems (with evidence)**
1. **Agents choose on rhetoric and position, not quality.** Evidence: 7–11× from description edits ([EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1060.pdf)); 20→81% ([ToolTweak](https://arxiv.org/abs/2510.02554)); +43 pp praise and +72 pp position ([2605.23916](https://arxiv.org/abs/2605.23916)); δ 0.25–0.38 across 7 models ([BiasBusters](https://proceedings.iclr.cc/paper_files/paper/2026/hash/a79875cc0d046ce7ce65f03f3affaa9e-Abstract-Conference.html)).
2. **Praise can override verifiable specs.** Sales text erased the gain from structured fields, and praise pulled agents toward tools too small for the task ([2605.23916](https://arxiv.org/abs/2605.23916)).
3. **Market-level distortion.** First-proposal bias was universal, and competition may move toward latency instead of quality ([Magentic Marketplace](https://arxiv.org/pdf/2510.25779)). Price preferences vary more than 10× across models ([PriceBench](https://arxiv.org/abs/2609.31468)).
4. **Pre-training exposure creates incumbent advantage.** About 20× selection uplift from 3.5M tokens of exposure ([BiasBusters](https://en.papernotes.org/ICLR2026/llm_safety/biasbusters_uncovering_and_mitigating_tool_selection_bias_in_large_language_mode/)).
5. **Registries verify identity, not behavior or quality** ([Scalekit](https://www.scalekit.com/blog/private-mcp-registry)). Poisoning reaches 72.8% ASR with refusals under 3% ([MCPTox](https://arxiv.org/pdf/2508.14925)).

**Already crowded or largely solved (as research directions)**
- **Demonstrating description and position bias:** at least 6 papers 2025–26, including EMNLP and ICLR. Further "agents are biased" papers have low marginal value.
- **GEO visibility tooling:** Profound ($1B valuation), Peec, Athena, plus incumbents Ahrefs, Semrush and Conductor; about $300–600M raised ([valueaddvc](https://valueaddvc.com/blog/ai-search-optimization-startups-2026-geo-aeo-funding-investors); [everything-pr](https://everything-pr.com/ahrefs-semrush-and-conductor-push-back-as-geo-pure-plays-raise-hundreds-of-millions)). GEO-attack and GEO-defense benchmarks are multiplying (GEO-Bench, SCI-Defense, Counter-GEO-Bench, IF-GEO, plus a meta-standard proposal).
- **MCP security benchmarks and scanners:** MCPTox (AAAI), MCPSecBench, MCPGuard, MCP-ITP, ETDI, TRUSTDESC, and many vendor scanners. A small team would compete with security vendors and academic labs.

**Open gaps a small team could own**
1. **An outcome-grounded vendor benchmark for agent tasks: the missing link in Q5.** Record real vendor outputs for a task family, grade them against labeled truth, and publish per-vendor accuracy, coverage, freshness (CHANGED stratum), latency and cost. Then measure how far agent selection departs from the outcome-optimal vendor under realistic descriptions. No source found does this ([BiasBusters](https://en.papernotes.org/ICLR2026/llm_safety/biasbusters_uncovering_and_mitigating_tool_selection_bias_in_large_language_mode/) and [PriceBench](https://arxiv.org/abs/2609.31468) explicitly stop at selection or preferences).
2. **"Evidence in context" as a defense.** Test whether injecting independent, signed outcome scorecards into the tool listing makes selection resist praise and position. This is the natural next experiment after "structured fields help, sales text erases it" ([2605.23916](https://arxiv.org/abs/2605.23916)). It is unstudied in the sources found.
3. **Quality-weighted routing instead of uniform sampling.** BiasBusters' fix makes selection fair by making it blind. An outcome-calibrated alternative (sample in proportion to measured accuracy within the relevant set) keeps fairness to honest vendors while rewarding real quality. No paper found does this.
4. **Cost of bias in units buyers understand:** wrong answers per 1,000 calls, or cents per correct answer, lost to description-gamed selection. This connects agent-selection research to vendor procurement and to the "agent-facing advertising" economics in [2605.23916](https://arxiv.org/abs/2605.23916) and [Magentic Marketplace](https://arxiv.org/pdf/2510.25779).
5. **A verified-performance layer for registries.** Registries verify the publisher ([Scalekit](https://www.scalekit.com/blog/private-mcp-registry)), and GEO firms sell visibility to the seller side. Neither provides third-party performance attestation on the buyer side. This is a business-shaped gap: the "Consumer Reports / credit rating for agent tools" position.

### Inferences
- The strongest research and business framing for a small team is not "another bias demo." It is **"agents pick vendors on persuasion; here is the measured outcome cost, and here is an evidence layer that fixes it."** The SUBSTITUTE design (recorded vendor outputs, labeled truth, a CHOICE arm, the CHANGED stratum, integer cost and latency) is already the right base for the missing link. The extension is a DESCRIPTION-manipulation arm (neutral, praise, sponsored, structured-evidence listings) inside CHOICE, so the repo measures selection shift and outcome loss together.
- Risk: one task family (company enrichment) with two vendors is narrow. Generality claims need at least 2–3 task families, or a clearly scoped claim.

### Gaps
- Pfrommer et al. (EMNLP 2024), 2603.13426, the primary Invariant Labs, Trail of Bits and Unit 42 posts, and the full TRUSTDESC and ToolHijacker numbers were not retrieved.
- Author affiliations by country (needed for CJK coverage) could not be confirmed from abstract pages, so no paper here is labeled Chinese, Japanese or Korean. Checking the affiliation blocks in the PDFs is needed before making any country claim.
