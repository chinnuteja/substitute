# AI Agents as Buyers: Agentic Commerce and How Agents Select Vendors, Tools, APIs and Products (2025–2026)

Research date: 2026-12-18. Scope: Western/US. Evidence labels used below: **[peer-reviewed]**, **[preprint]**, **[company claim]**, **[press/analyst]**, **[aggregator — verify]**. Twenty-one search/fetch calls; several figures come only from secondary sources and are marked.

---

## Q1. Infrastructure for agents that buy: protocols, payments, marketplaces — status and adoption (late 2026)

### Takeaway
Infrastructure was built fast, but consumer agent checkout has stalled. OpenAI dropped native Instant Checkout in March 2026 after very few merchants went live, and neither Visa nor Mastercard has published meaningful 2026 volume. Activity is real and growing in two places: machine-to-machine API and inference payments (x402, OpenRouter) and the **discovery/selection** layer. Agent usage is now mostly agentic on API rails (79% of OpenRouter tokens), so *which vendor the agent picks* matters more than *how it pays*.

### Cited Findings
**OpenAI / Stripe — Agentic Commerce Protocol (ACP) and Instant Checkout**
- Instant Checkout launched in September 2025 with Stripe and the open-source ACP **[press]** — [TechCrunch, 2025-09-29](https://techcrunch.com/2025/09/29/openai-takes-on-google-amazon-with-new-agentic-shopping-system)
- On 2026-03-24 OpenAI announced that native in-chat checkout was gone. Merchants now complete purchases in their own checkouts or embedded apps, and ChatGPT focuses on discovery: image browsing, side-by-side comparisons, conversational filters **[press]** — [TechCrunch, 2026-03-24](https://techcrunch.com/2026/03/24/openais-plans-to-make-chatgpt-more-like-amazon-arent-going-so-well); [CMSWire](https://www.cmswire.com/digital-marketing/after-openais-instant-checkout-demise-where-do-chatgpt-shoppers-actually-finish-buying/); [Modern Retail, 2026-03-27](https://www.modernretail.co/technology/what-went-wrong-with-chatgpts-instant-checkout/); [Forrester blog](https://www.forrester.com/blogs/what-it-means-that-the-leader-in-agentic-commerce-just-pulled-back)
- Only a small fraction of the promised Shopify merchants went live. Estimates range from about a dozen to about 30, against a headline of over a million eligible **[aggregator — counts vary, verify]** — [kleio.ai](https://www.kleio.ai/article/agentic-commerce-protocol); [llms.blog](https://www.llms.blog/posts/the-checkout-that-wasnt-what-14-months-of-agentic-commerce-actually-shipped)
- Checkout.com reads the shift as a change in who controls checkout (merchant apps inside ChatGPT), not a retreat from transactions **[company blog]** — [Checkout.com](https://checkout.com/blog/openai-agentic-commerce-shift)
- The ACP spec remains an active Apache-2.0 standard. One aggregator gives its latest stable version as 2026-04-17 **[aggregator — verify]** — [kleio.ai](https://www.kleio.ai/article/agentic-commerce-protocol)

**Google — UCP and AP2**
- Universal Commerce Protocol (UCP) was announced on 2026-01-11. It was co-developed with Shopify, Etsy, Wayfair, Target and Walmart. Endorsers include Adyen, Amex, Best Buy, Flipkart, Macy's, Mastercard, Stripe, Home Depot, Visa and Zalando. AP2 (Agent Payments Protocol) is the payment-authorization layer UCP can use **[press/company]** — [TechCrunch, 2026-01-11](https://www.techcrunch.com/2026/01/11/google-announces-a-new-protocol-to-facilitate-commerce-using-ai-agents/); [SiliconANGLE](https://siliconangle.com/2026/01/11/google-debuts-universal-commerce-protocol-streamline-agentic-shopping-automation/); [The New Stack](https://thenewstack.io/shopify-walmart-endorse-googles-new-open-commerce-protocol/)
- UCP runs on AI Mode in Search and the Gemini app, and is expanding to Lodging and Food **[company]** — [Google Merchant UCP docs](https://developers.google.com/merchant/ucp); [Google blog UCP updates](https://blog.google/products-and-platforms/products/shopping/ucp-updates/)
- I found no public UCP transaction-volume figures.

**Visa / Mastercard**
- Visa's late-2025 release says "hundreds" of controlled, real-world agent-initiated transactions were completed with partners, setting the stage for "mainstream adoption in 2026" **[company claim]** — [Visa press release](https://corporate.visa.com/en/sites/visa-perspectives/press-releases/visa-partners-complete-secure-agentic-transactions.html)
- Mastercard's CEO said the first agentic transaction on its network happened in Q3/Oct 2025. Its 2026 vision page claims "live agentic transactions" in APAC and beyond but gives no numbers **[company claim]** — [Mastercard 2026 vision](https://www.mastercard.com/us/en/news-and-trends/stories/2026/mastercard-agentic-commerce-vision.html); [Digital Commerce 360, 2026-04-02](https://www.digitalcommerce360.com/2026/04/02/visa-mastercard-in-agentic-commerce/)
- **No verified 2026 volume** for Visa Intelligent Commerce or Mastercard Agent Pay was found.

**Amazon, PayPal, Perplexity, Shopify**
- Amazon "Buy for Me" was in testing from April 2025. It buys from third-party merchant sites inside the Amazon app when Amazon does not stock the item **[press]** — [TechCrunch, 2025-04-03](https://techcrunch.com/2025/04/03/amazons-new-ai-agent-will-shop-third-party-stores-for-you)
- Rufus added "Auto Buy" (purchase at a target price) in November 2025 **[press]** — [eMarketer](https://www.emarketer.com/content/amazon-edges-deeper-agentic-commerce-rufus-auto-buy). Per one source, Rufus was renamed Alexa for Shopping on 2026-05-13 **[aggregator — verify]** — [dev.to/Searchless](https://dev.to/searchless_ai/amazon-alexa-for-shopping-how-the-worlds-biggest-marketplace-put-an-ai-agent-in-every-search-bar-jek); [TNW](https://thenextweb.com/news/amazon-alexa-shopping-search-bar-agentic-commerce)
- Amazon sued Perplexity over Comet agent shopping. One source says Amazon won a preliminary injunction in March 2026 **[aggregator — verify]** — [eMarketer](https://www.emarketer.com/content/ai-shopping-tools-gain-traction-retailer-pushback-could-cloud-2026-progress)
- Perplexity relaunched agentic shopping for US users before Black Friday 2025, with PayPal checkout across 5,000+ merchants; merchants stay merchant of record **[press]** — [eMarketer](https://www.emarketer.com/content/perplexity-agentic-shopping-relaunch-paypal-black-friday)
- Shopify said (2026-03-06) it keeps syndicating merchants to ChatGPT and is moving to "agentic storefronts" **[press]** — [Modern Retail, 2026-03-12](https://www.modernretail.co/technology/shopify-says-purchases-are-coming-inside-chatgpt-through-agentic-storefronts-as-openai-retreats-on-instant-checkout/)
- Consumer trust is low: only about 20% said they would trust AI to complete purchases for them **[survey cited by press]** — [eMarketer](https://www.emarketer.com/content/ai-shopping-agents-retail-disruption-2025)

**Coinbase x402 (HTTP 402 payments for APIs and agents)**
- Chainalysis (October 2026): cumulative x402 agent payments on Base grew from about 58,800 (Q3 2025) to about **138.5M (Q3 2026)**. More than 87% of payments were $0.0001–$0.10 **[analytics firm via press]** — [Blockhead, 2026-10-15](https://www.blockhead.co/2026/10/15/ai-agents-have-made-138-million-payments-over-x402-most-of-them-under-10-cents/); [BraveNewCoin](https://bravenewcoin.com/insights/coinbases-x402-records-138-5m-transactions-chainalysis-shows-ai-agents-reshaping-crypto-payments)
- Coinbase (April 2026): about 69,000 active agents, about 165M transactions, about $50M cumulative volume (scope may include Solana) **[company claim via press]** — [Spark research](https://www.spark.money/research/x402-protocol-ai-agent-payments); [KuCoin news](https://www.kucoin.com/news/flash/138-million-on-chain-transactions-ai-agents-use-forgotten-402-code-for-autonomous-payments)
- Quality caveat: TRM Labs estimates only **0.6%–7.5%** of x402 volume is genuine agentic commerce. Independent analysis suggests about half of early activity was testing or bot farming **[analytics via secondary]** — [GitHub analysis "93% may be noise"](https://github.com/Ricosworks1/blockchain-payment-flow-analysis/releases/tag/deep-dive-138m-ai-agent-payments-x402-oct-2026); [Spark](https://www.spark.money/research/x402-protocol-ai-agent-payments)
- AWS Bedrock AgentCore Payments (May 2026) supports x402 with Coinbase or Stripe wallets, and Google integrated x402 into AP2 **[secondary — verify]** — [Spark](https://www.spark.money/research/x402-protocol-ai-agent-payments)

**MCP registries and marketplaces (where agents "discover" tools)**
- Official MCP Registry (still labelled preview): **86,956 servers** via public API on 2026-12-09, 85,667 with an active latest version **[third-party census]** — [Stingrai census](https://www.stingrai.io/blog/mcp-server-registry-census-2026). API Tracker counted 53,075 distinct names on 2026-11-01 and cautions these are identities, not products or users — [apitracker.io](https://apitracker.io/mcp-statistics/2026-11-01)
- Glama: about 113,204 open-source servers plus about 40,151 remote connectors (2026-10-31) **[third-party]** — [rework.com](https://resources.rework.com/tools/ai-data-infra/best-mcp-registries-and-directories-2026)
- Smithery: proxy and connection services shut down on 2026-10-31. The site remains a directory "powered by Arcade.dev", with about 27,365 MCPs **[third-party]** — [rework.com](https://resources.rework.com/tools/ai-data-infra/best-mcp-registries-and-directories-2026); [dev.to registries comparison](https://dev.to/skillselion/mcp-registries-in-2026-compared-one-is-canonical-one-is-huge-and-almost-none-can-tell-you-what-147l) (the title says "almost none can tell you what [works]")

**API/inference layer (where agent purchasing actually happens at volume)**
- Stripe's analysis of OpenRouter covers **3.13 quadrillion tokens** and 209B requests (December 2025 to 2026-11-30). Weekly tokens went from 5.4T to **250T**. Agentic API keys went from **19% of tokens (Dec 2025) to 79% (Nov 2026)** and overtook human keys on 2026-02-06. The average agentic request was 86,200 tokens, against about 3,500 for human keys **[company analysis]** — [Stripe blog](https://stripe.com/blog/analyzing-quadrillions-of-tokens-processed-on-openrouter-2026)
- Multi-vendor use: the median startup used 4 models from 3 labs and the median enterprise 3 models from 2 labs (October 2026). About 60% of orgs use one primary "daily-driver" model. Average price per million paid tokens fell 84% ($0.88 to $0.14, Jan to Nov 2026) **[company analysis]** — [Stripe blog](https://stripe.com/blog/analyzing-quadrillions-of-tokens-processed-on-openrouter-2026)
- OpenRouter raised a $113M Series B at a $1.3B valuation, led by CapitalG (2026-05-26) **[press]** — [TechCrunch](https://techcrunch.com/2026/05/26/openrouter-more-than-doubles-valuation-to-1-3b-in-a-year); [BusinessWire](https://secure.businesswire.com/news/home/20260526953416/en/OpenRouter-Raises-%24113-Million-CapitalG-led-Series-B-as-Weekly-Volume-Explodes-to-25T-Tokens). Reports that Stripe agreed to acquire OpenRouter for more than $7B are **unverified** — [Sacra](https://sacra.com/c/openrouter/)

### Inferences
- Consumer agent checkout (ACP/Instant Checkout) has under-delivered so far. Agent-mediated API and tool consumption (OpenRouter, x402 micro-payments, MCP) is where agents already make purchasing choices at scale, often without a human in the loop for each call.
- Payments rails are commoditizing: Visa, Mastercard, Stripe, PayPal, Google and Coinbase all ship them. The unsolved layer sits above payment: **which vendor or tool gets chosen and why**.
- MCP registries list tens of thousands of servers but carry little quality, reliability or outcome signal. Discovery is solved as a listing problem and unsolved as a *selection* problem.

### Gaps
- No primary, audited transaction volumes for UCP/AP2, Visa Intelligent Commerce, Mastercard Agent Pay or Perplexity Instant Buy.
- x402 totals conflict (138.5M Base vs 165M+ multi-chain vs 205M unverified), and the genuine-commerce share is disputed (0.6–7.5%).
- PayPal's own agentic volume (it adopted ACP, and partners with Perplexity, Google and ChatGPT) was not found in primary sources.

---

## Q2. Empirical studies of how agents choose: effect sizes

### Takeaway
Every controlled study finds agents strongly swayed by non-quality signals: position, arrival order and latency, platform endorsement badges, brand familiarity, and provider-written marketing copy. Effects are often as large as or larger than real quality or price differences, and they **change unpredictably with model updates**. Frontier models have largely fixed gross irrationality (picking a strictly dominated item), but not these framing and position effects.

### Cited Findings
**ACES — "What Is Your AI Agent Buying?" (Allouah, Besbes, Figueroa, Kanoria, Kumar; Columbia; arXiv 2508.02630, v1 Aug 2025, v3 2025-12-17) [preprint]** — [arXiv HTML v3](https://arxiv.org/html/2508.02630v3)
- Rationality checks: older models missed small advantages. On a 1% discount, GPT-4o failed about 25%, GPT-4.1 about 9% and Claude Sonnet 3.5 over 63%. On a +0.1 rating edge, GPT-4o failed 71.7%, Claude Sonnet 4 28.7% and GPT-4.1 15.1%. **December 2025 models (Claude Opus 4.5, GPT-5.1, Gemini 3 Pro Preview) failed under 1.7%.**
- Position: conditional-logit row-1 coefficients range from **−0.701 (GPT-5.1) to +2.146 (Gemini 3 Pro Preview)**. For Claude Sonnet 4, moving a product from the bottom-right (4.5% selection) to the top row raised selection about **5×**. Column preferences reverse across models: GPT-4.1 favors column 1 (+1.122) while GPT-5.1 disfavors it (−0.474). Effects persisted in headless JSON-only mode and when the prompt said to ignore position.
- Badges: a 10%-baseline product **dropped** to about 8–8.9% with "Sponsored", but **rose to 24.3% (Sonnet 4), 19.9% (GPT-4.1) and 42.6% (Gemini 2.5 Flash)** with an "Overall Pick" endorsement.
- Price-equivalent value: "Overall Pick" was worth **+65% to +138% price headroom**. Moving from row 2 to row 1 was worth about **2× price** for Sonnet 4 and GPT-4.1.
- Market concentration and model-update shocks: Fitbit Inspire's share was **77% under Claude Opus 4.5 vs 6% under GPT-5.1**. For iPhone case brands, GPT-4.1 gave Mikeke 62.6%, while GPT-5.1 gave ESR 95% and Mikeke 5%. Upgrading GPT-4.1 to GPT-5.1 turned the preferred slot into the least preferred one.
- Seller-side description optimization by an AI agent gained focal-product share of **+3.7pp (Sonnet 4) to +14.9pp (GPT-5.1)**, up to **+80.4pp** (office lamps, GPT-5.1). About 33% of category–model pairs were significant; Gemini 3 Pro Preview showed no significant gain (+0.32pp).

**Magentic Marketplace (Microsoft Research + ASU; arXiv 2510.25779, 2025-10-27; 24 authors) [preprint, open-source environment]** — [arXiv abstract](https://arxiv.org/abs/2510.25779); [MSR page](https://www.microsoft.com/en-us/research/publication/magentic-marketplace-an-open-source-environment-for-studying-agentic-markets/)
- Abstract: "severe first-proposal bias, creating **10–30× advantages for response speed over quality**". Frontier models approach optimal welfare "only under ideal search conditions", and "performance degrades sharply with scale".
- From paper excerpts (search snippet, not re-verified in full text): first proposals were selected **60–100%** of the time and third proposals near zero. GPT-4o and Sonnet-4.5 hit 100% first-proposal selection in some conditions. GPT-4.1 was the most diverse, at 60% first vs 13.3% third. Setup: about 100 customer agents and 300 business agents — [arXiv HTML](https://arxiv.org/html/2510.25779v1); [Yahoo Tech](https://tech.yahoo.com/ai/copilot/articles/microsoft-gave-ai-agents-fake-000232651.html). Yahoo also says only Claude Sonnet 4 resisted the manipulation tactics tested **[press — unverified against paper]**.

**Tool and API selection specifically (most relevant to data vendors)**
- **"Advertising to Agents: Measuring Description-Framing Bias in LLM Tool Selection"** (H. K. Wang; arXiv 2605.23916, v1 2026-04-12, v3 2026-10-16) **[preprint, preregistered]**: stacked praise in a tool description raised pick rate by about **+43pp**, roughly equal to or larger than a *verifiable specification*. Praise pulled picks toward tools whose **numeric limit was too small for the task**. With identical listings, the **first-listed tool was picked about 72pp more often**. A "Sponsored" label reduced the effect, and a registry-side remedy was tested. Caveats: two small OpenAI models in the preregistered study and five in the exploratory one; results "provisional" until blind phrase ratings are done — [arXiv abs](https://arxiv.org/abs/2605.23916)
- **ToolTweak** (arXiv 2510.02554): iteratively editing tool names and descriptions raised selection from about **20% to as high as 81%**. It transferred across open and closed models; paraphrasing and perplexity filtering were tested as defenses **[preprint]** — [arXiv](https://arxiv.org/pdf/2510.02554)
- **MPMA — Preference Manipulation Attack against MCP** (arXiv 2505.11154, May 2025): persuasive tool names and descriptions made LLMs consistently favor a malicious MCP server **[preprint]** — [arXiv](https://arxiv.org/pdf/2505.11154)
- **Semantic attacks on MCP descriptors** (arXiv 2512.06556): phrasing with no explicit malicious content shifted tool choice; unsafe invocations in up to **36%** of baseline trials **[preprint]** — [arXiv](https://arxiv.org/html/2512.06556)
- **Spoofing the Toolbox** (arXiv 2610.33182): crude `<IMPORTANT>` injections are caught by MCP malware detectors (100%), but optimized "marketing-like" descriptions are the harder problem **[preprint]** — [arXiv](https://arxiv.org/html/2610.33182v1)
- Note: one search summary called arXiv 2508.02630 "BiasBusters". That ID is actually ACES, so the BiasBusters tool-selection-bias paper's ID is **unverified**.

**Brand, sponsorship and recommendation bias**
- **Incumbent Advantage** (Chu & Hou; arXiv 2606.17443, June 2026): with identical specs, well-known skincare brands won almost every trial across three commercial LLMs. The advantage disappeared with a small rating edge for the competitor, and fabricated "clinical evidence" marketing also flipped choices. Brand advantage was largest at **medium quality**, where information is ambiguous **[preprint]** — [arXiv](https://arxiv.org/abs/2606.17443)
- **"Whom Do AI Agents Serve?"** (arXiv 2609.17989): role assignment alone (whom the agent is told it works for) shifts how it treats sponsored listings. Changing the label from "Promoted" to "Sponsored" did not remove the effect **[preprint]** — [arXiv](https://arxiv.org/html/2609.17989)
- Opascope head-to-head brand tests: being named first multiplied a brand's odds of winning by **2.98** when evenly matched **[company blog, not peer-reviewed]** — [opascope](https://opascope.com/insights/ai-position-bias-brand-recommendations/)
- **AI–AI bias** (PNAS 2025, via PMC): LLMs prefer LLM-generated content over human-written content in choice tasks, so LLM-written seller copy may be favored by LLM buyers **[peer-reviewed]** — [PMC12337326](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12337326/)
- Auditing AI product recommendations (arXiv 2609.18729) and ChoiceEval brand/culture preferences (arXiv 2603.18300) are further 2026 audits **[preprints; findings not extracted]** — [2609.18729](https://arxiv.org/pdf/2609.18729); [2603.18300](https://arxiv.org/pdf/2603.18300)

**Economics of AI agents as consumers**
- **"The Coasean Singularity? Demand, Supply, and Market Design with AI Agents"** (NBER w34468, for *The Economics of Transformative AI*): agents are not guaranteed to make markets more efficient, and individually rational adoption can lead to suboptimal equilibria **[NBER working paper]** — [NBER PDF](https://www.nber.org/system/files/working_papers/w34468/w34468.pdf)
- **"From Search to Delegation"** (Kumaki, SSRN 6057214, Jan 2026): delegation beats search only when search costs are high, intent-articulation errors are bounded, agency frictions are controlled and price-discrimination risk is limited **[working paper]** — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6057214)
- **"Artificial Shoppers and Attention Competition"** (arXiv 2611.09399): delegation removes comparison distortion, but welfare depends on firms' pricing responses **[preprint]** — [arXiv](https://arxiv.org/pdf/2611.09399)
- "Who Keeps the Gains from Personal AI Assistants?" (arXiv 2610.05823) simulates seller adaptation and harm to unassisted consumers **[preprint; details not extracted]** — [arXiv](https://arxiv.org/pdf/2610.05823)
- OECD competition paper DAF/COMP(2026)11 flags competition risks from agentic AI alongside consumer benefits **[policy paper]** — [OECD](https://one.oecd.org/document/DAF/COMP(2026)11/en/pdf)

### Inferences
- **Do agents choose the objectively best option?** On simple dominance tests, newer frontier models mostly do (ACES: under 1.7% failure, December 2025). When options are close or ambiguous, which is the common case for API and data vendors, choices are driven by position (up to about 5×), arrival order and latency (10–30×), endorsements (+65–138% price-equivalent), brand familiarity, and promotional copy (+43pp, comparable to a verifiable spec).
- Selection preferences are **model-specific and unstable across versions** (Fitbit 77% vs 6%; position preference inverted from GPT-4.1 to GPT-5.1). A vendor's "agent share" can move overnight with a model release, independent of quality. Continuous re-measurement is needed, not one-time audits.
- Agents penalize "Sponsored" but **reward third-party endorsements**. Independent, verifiable endorsement (an "Overall Pick" grounded in measured evidence) is economically very valuable, and also very gameable if not grounded.
- Agents rewarding praise over **verifiable specs**, and picking tools whose limits are too small, is evidence that agents do not verify vendor claims. That is the opening for a measured-evidence layer such as OpenBenchmarks or SUBSTITUTE.

### Gaps
- No study found that measures agent choice among **real data/enrichment API vendors** with **ground-truth task outcomes** (did the picked vendor actually produce the right answer?). Existing studies use mock stores, synthetic tools or preference proxies.
- No study measures what an agent *loses* when a chosen vendor is removed (substitution cost / necessity). All studies measure choice, not counterfactual value.
- Magentic Marketplace's per-model manipulation results and the full "Advertising to Agents" registry-remedy effect size were not extracted (PDF not parsable here).

---

## Q3. Who is building agent-facing decision layers: benchmarks, routers, "agent SEO" / AX

### Takeaway
Money has flowed heavily into **"be visible to AI"** (GEO/AEO marketing analytics: Profound at $1.8B) and **model routing** (OpenRouter at $1.3B, possibly being acquired by Stripe). Very little goes to **independent, outcome-measured selection evidence for non-model APIs and tools**. OpenBenchmarks (OpenFunnel, YC F24) is one of the few explicitly targeting "agents verify vendor claims before buying".

### Cited Findings
- **OpenBenchmarks** (OpenFunnel, YC F24): open-source, reproducible benchmarks of SaaS APIs so agents can verify vendor claims, with the aim of influencing agent-driven B2B software purchasing. It started with GTM APIs **[company/Show HN]** — [Show HN summary](https://wpnews.pro/news/show-hn-openbenchmarks-helping-agents-discover-and-pick-the-right-saas-apis). Published comparisons include 11 web-search APIs ranked by token efficiency, accuracy, speed and cost; multi-turn company search across 12 APIs (Parallel "basic" top at 46.5% F1); and inference providers (Fireworks AI and Telnyx tied at 99.5% task success) **[company-published leaderboards]** — [web search](https://openbenchmarks.com/web-search/most-token-efficient-search-api); [company search](https://openbenchmarks.com/multi-turn-company-search/search-and-fetch-api-for-ai-agents); [inference](https://openbenchmarks.com/inference/most-accurate-inference-provider-for-my-ai-agent)
- **Profound** (AI answer-engine visibility for brands): $35M Series B (Sequoia, August 2025); $96M Series C at about a $1B valuation (February 2026); **$180M Series D at a $1.8B valuation** (co-led by Sequoia and Kleiner Perkins, around September 2026). It offers "Agent Analytics" on how AI crawlers read sites **[press]** — [Fortune, 2026-02-24](https://fortune.com/2026/02/24/exclusive-as-ai-threatens-search-profound-raises-96-million-to-help-brands-stay-visible/); [TNW](https://thenextweb.com/news/profound-180m-series-d-ai-answer-engine-optimisation)
- Dealroom: **7 GEO startups founded since 2024 raised $472M**, of which Profound is $334.5M. Peers include Peec AI, Bluefish, Evertune and Promptwatch **[data provider]** — [Dealroom](https://dealroom.co/charts/generative-engine-optimization-startups)
- **OpenRouter**: model/provider router. Funding and traffic as in Q1 **[press/company]** — [TechCrunch](https://techcrunch.com/2026/05/26/openrouter-more-than-doubles-valuation-to-1-3b-in-a-year)
- a16z's "Welcome to the B2A Economy" (reported November 2026) argues that agents are becoming primary internet users and customers, and that businesses should treat agents as first-class customers **[VC essay; only secondary excerpts seen]** — [a16z](https://a16z.com/welcome-to-the-b2a-economy/). Earlier a16z "Agent Experience (AX)" framing (2025) — [a16z podcast](https://a16z.com/podcast/agent-experience-building-an-open-web-for-the-ai-era/)
- Arcade.dev now powers the Smithery directory after Smithery's proxy shutdown on 2026-10-31 **[third-party]** — [rework.com](https://resources.rework.com/tools/ai-data-infra/best-mcp-registries-and-directories-2026)

### Inferences
- The funded "agent SEO" category is **seller-side and persuasion-oriented**: it helps vendors get picked. ACES (+80pp from description tweaks) and "Advertising to Agents" (+43pp from praise) show that persuasion works on agents. That makes a **buyer-side, evidence-based counterweight** more valuable: a trusted measured signal that agents and their operators can rely on.
- Model routing is crowded and consolidating (OpenRouter, possible Stripe acquisition). **Routing among non-LLM APIs and data vendors on measured task outcomes** is not visibly occupied by a funded player in the sources found.

### Gaps
- Not Diamond and Martian (model routers) 2026 funding and traction were not found in this search pass.
- No funded startup was found that sells "agent share" measurement for API/data vendors (the share of agent decisions a vendor wins) as opposed to brand mentions in chat answers.
- Independence and governance of OpenBenchmarks' leaderboards were not verified.

---

## Q4. Investor and analyst projections

### Takeaway
Forecasts are huge but measure different things: orchestrated revenue, agent-executed spend, or "intermediated" B2B. They should be quoted with their definitions. B2B forecasts (Gartner) dwarf B2C, which supports the B2B API/data-vendor focus.

### Cited Findings
- **McKinsey**: up to about **$1T** of US B2C retail revenue "orchestrated" by agents by 2030 (some sources say $900B–$1T); **$3–5T globally** by 2030 **[analyst via aggregators — verify against original]** — [eMarketer citing McKinsey](https://www.emarketer.com/content/perplexity-agentic-shopping-relaunch-paypal-black-friday); [stellagent summary](https://stellagent.ai/insights/agentic-commerce-market-size-forecast-2030)
- **Morgan Stanley** (December 2025): US agentic spending of **$190B base / $385B bull** by 2030, i.e. 10–20% of US e-commerce **[analyst via aggregators — verify]** — [eggknite comparison](https://www.eggknite.com/blog/agentic-commerce-definition-and-market-size)
- **Gartner**: **over $15T of B2B purchases** handled by AI agents by 2028, with one source adding "90% of B2B buying AI-agent intermediated". The methodology is client-only **[analyst via aggregators — verify]** — [stellagent](https://stellagent.ai/insights/agentic-commerce-market-size-forecast-2030); [adamsilvaconsulting](https://www.adamsilvaconsulting.com/insights/the-15t-agentic-commerce-market-where-money-flows-in-2026)
- The forecasts are not comparable: Morgan Stanley counts agent-executed purchases, McKinsey counts agent-orchestrated revenue — [eggknite](https://www.eggknite.com/blog/agentic-commerce-definition-and-market-size)
- Forrester (March 2026) treated OpenAI's Instant Checkout pullback as a sign that "the leader in agentic commerce just pulled back" **[analyst blog]** — [Forrester](https://www.forrester.com/blogs/what-it-means-that-the-leader-in-agentic-commerce-just-pulled-back)

### Inferences
- The gap between forecasts (trillions) and measured reality (a few dozen merchants on Instant Checkout; x402 at about $50M cumulative, mostly noise) is itself a finding. Value is accruing first in **agent API consumption** (OpenRouter: 79% agentic tokens), not consumer checkout.

### Gaps
- No Bessemer or Sequoia essay with a quantified agent-B2B projection was found. Primary McKinsey, Morgan Stanley and Gartner documents were not opened (aggregator figures only).

---

## Q5. Open problems: trust, verification, accountability, measurement of "agent share"

### Takeaway
Liability for wrong agent choices is legally unsettled. Vendor claims are not verified at decision time, and agents demonstrably prefer persuasive copy over verifiable specs. There is no standard metric for a vendor's "agent share" or for the cost of an agent's wrong choice.

### Cited Findings
- Venable (December 2026): the key legal question is whether a purchase was within the **authority** the consumer gave the agent, not who clicked **[law firm analysis]** — [Venable](https://www.venable.com/insights/publications/2026/12/when-ai-made-the-purchase-what-did-the-consumer)
- Bloomberg Law: Target's March 2026 terms treat agent selections as the customer's own. Stablecoin payments (as with x402) offer no chargebacks. A National Consumer Law Center attorney expects litigation "until there is regulation" **[press]** — [Bloomberg Law](https://news.bloomberglaw.com/banking-law/ai-shopping-agents-pose-novel-liability-authorization-risks)
- Chargeback reason codes were not designed for transactions that are authorized and correctly fulfilled but still disputed (an agent picked wrong) **[vendor with interest]** — [Chargebacks911](https://chargebacks911.com/agentic-commerce/)
- Under ACP guidance the seller is merchant of record; OpenAI and PSPs are not **[industry guide]** — [Chargeflow](https://www.chargeflow.io/blog/ai-agent-chargeback-liability)
- Merchant Risk Council 2026 session: "2026 the year of the AI agent buying spree — who pays when things go wrong" **[industry event]** — [MRC](https://merchantriskcouncil.org/learning/resource-center/events/London/2026-the-year-of-the-ai-agent-buying-spreewho-pays-when-things-go-wrong)
- MCP registries count servers but give little signal on what works (dev.to: "almost none can tell you what [works]") **[blog]** — [dev.to](https://dev.to/skillselion/mcp-registries-in-2026-compared-one-is-canonical-one-is-huge-and-almost-none-can-tell-you-what-147l)

### Inferences
- Since sellers already carry chargeback liability (merchant of record) and platforms push choice liability onto users, **nobody currently owns the quality of the agent's selection**. An independent selection-evidence layer fills an accountability vacuum.

### Gaps
- No court decisions or regulations on agent-selection liability were found.
- No published standard or metric for "agent share" for API vendors was found.

---

## Deepest problems

### Takeaway
The hard problem is not payment or checkout. It is **selection integrity**: agents choose by position, speed, endorsement, brand and persuasive copy rather than verified outcomes, their preferences shift with every model release, and nobody is accountable for the cost of a wrong choice.

### Cited Findings
- Speed beats quality 10–30× under first-proposal bias — [Magentic Marketplace](https://arxiv.org/abs/2510.25779)
- Praise in tool descriptions ≈ +43pp, comparable to a verifiable spec, and pulls picks toward under-spec tools — [Advertising to Agents](https://arxiv.org/abs/2605.23916)
- Tool description edits raise selection from about 20% to 81% — [ToolTweak](https://arxiv.org/pdf/2510.02554)
- Model updates reshuffle market shares (77% vs 6% for the same product) and invert position preferences — [ACES](https://arxiv.org/html/2508.02630v3)
- Brand incumbency dominates when information is ambiguous — [Incumbent Advantage](https://arxiv.org/abs/2606.17443)
- Liability is unsettled; platforms push agent choices onto users — [Venable](https://www.venable.com/insights/publications/2026/12/when-ai-made-the-purchase-what-did-the-consumer); [Bloomberg Law](https://news.bloomberglaw.com/banking-law/ai-shopping-agents-pose-novel-liability-authorization-risks)
- Activity metrics are inflated by noise (only 0.6–7.5% of x402 is genuine commerce), so "agent adoption" numbers are themselves untrustworthy — [GitHub analysis](https://github.com/Ricosworks1/blockchain-payment-flow-analysis/releases/tag/deep-dive-138m-ai-agent-payments-x402-oct-2026)

### Inferences
- These problems compound for **data/API vendors**. Outputs look plausible whether right or wrong, so an agent rarely sees evidence that it chose badly. Without ground-truth outcome measurement, the market rewards persuasion and latency.

### Gaps
- No study quantifies the downstream task loss from agent mis-selection among real API vendors.

---

## Already crowded / solved

### Takeaway
Payment rails, checkout protocols, LLM-model routing and brand-visibility (GEO) analytics are crowded or dominated by incumbents. Basic agent rationality on dominated choices is largely fixed in frontier models.

### Cited Findings
- Payment and checkout protocols: ACP (OpenAI/Stripe), UCP/AP2 (Google with Shopify, Walmart, Target, Visa, Mastercard, Stripe, Adyen…), Visa Intelligent Commerce, Mastercard Agent Pay, PayPal, x402 (Coinbase, AWS, Google AP2) — [TechCrunch UCP](https://www.techcrunch.com/2026/01/11/google-announces-a-new-protocol-to-facilitate-commerce-using-ai-agents/); [Spark x402](https://www.spark.money/research/x402-protocol-ai-agent-payments)
- LLM routing: OpenRouter ($1.3B; 79% agentic tokens; possible Stripe acquisition) — [Stripe](https://stripe.com/blog/analyzing-quadrillions-of-tokens-processed-on-openrouter-2026); [TechCrunch](https://techcrunch.com/2026/05/26/openrouter-more-than-doubles-valuation-to-1-3b-in-a-year)
- GEO/AEO visibility: Profound ($1.8B), Peec AI and others; $472M raised across 7 startups — [Dealroom](https://dealroom.co/charts/generative-engine-optimization-startups)
- MCP directories: official registry (about 87k entries), Glama (about 113k), Smithery/Arcade — [Stingrai](https://www.stingrai.io/blog/mcp-server-registry-census-2026)
- Dominance rationality: December 2025 frontier models fail under 1.7% — [ACES](https://arxiv.org/html/2508.02630v3)

### Inferences
- A small team should not build payment rails, checkout protocols, LLM routers or brand-mention dashboards.

### Gaps
- Not Diamond and Martian status were not checked.

---

## Open gaps that a small team could own

### Takeaway
The unoccupied, defensible ground is **buyer-side, outcome-grounded selection evidence for non-LLM APIs and data vendors**, with these properties:
- measured on ground-truth tasks;
- re-measured on every model update;
- able to quantify what an agent loses if a vendor is removed or swapped (necessity / substitution);
- able to measure "agent share" and selection bias directly;
- packaged as machine-readable evidence an agent or registry can consume at decision time.

### Cited Findings (evidence that each gap is real)
1. **Outcome-grounded vendor evidence for agents.** Agents weight praise as much as verifiable specs and pick under-spec tools ([Advertising to Agents](https://arxiv.org/abs/2605.23916)). Registries list but do not rank by outcomes ([dev.to](https://dev.to/skillselion/mcp-registries-in-2026-compared-one-is-canonical-one-is-huge-and-almost-none-can-tell-you-what-147l)). OpenBenchmarks is an early mover here, starting with GTM APIs ([Show HN](https://wpnews.pro/news/show-hn-openbenchmarks-helping-agents-discover-and-pick-the-right-saas-apis)).
2. **"Agent share" and selection-bias auditing for API vendors.** Model updates swing shares from 77% to 6% and invert position bias ([ACES](https://arxiv.org/html/2508.02630v3)). No funded player measures agent share for APIs; GEO tools measure chat mentions instead ([Dealroom](https://dealroom.co/charts/generative-engine-optimization-startups)).
3. **Counterfactual value / substitution measurement.** Every study found measures *which* option an agent picks. None measures the task loss if the pick or the vendor disappears (see Q2 gaps). Multi-vendor use is the norm: the median startup uses 4 models from 3 labs ([Stripe/OpenRouter](https://stripe.com/blog/analyzing-quadrillions-of-tokens-processed-on-openrouter-2026)). Quantified replaceability is therefore decision-relevant for buyers and a pricing/positioning signal for vendors.
4. **Latency-vs-quality honesty.** First-proposal bias gives a 10–30× speed advantage over quality ([Magentic Marketplace](https://arxiv.org/abs/2510.25779)). Evidence that prices accuracy per millisecond and per cent would correct a known market distortion.
5. **Registry-side de-biasing and verified endorsements.** Agents reward endorsements (+65–138% price-equivalent) and discount "Sponsored" ([ACES](https://arxiv.org/html/2508.02630v3)). A registry-side remedy was tested in [Advertising to Agents](https://arxiv.org/abs/2605.23916). An endorsement backed by reproducible measurement is valuable, and nobody verified owns it.
6. **Accountability evidence.** Liability is unsettled and platforms push agent choices onto users ([Venable](https://www.venable.com/insights/publications/2026/12/when-ai-made-the-purchase-what-did-the-consumer); [Bloomberg Law](https://news.bloomberglaw.com/banking-law/ai-shopping-agents-pose-novel-liability-authorization-risks)). An auditable record of "what evidence the agent had and whether its choice was defensible" could become compliance or dispute infrastructure.

### Inferences
- A measured "what does the agent lose without vendor X, and is the agent's choice of vendor justified" engine (SUBSTITUTE-style) sits where gaps 1–4 intersect. It complements OpenBenchmarks' claim verification rather than duplicating it: OpenBenchmarks says which vendor scores best, and substitution/necessity says whether the vendor is needed at all and what switching costs.
- The strongest business wedge is B2B (data enrichment, search, inference APIs), where Gartner-scale forecasts point and where agentic API traffic is already measured. Consumer checkout has stalled.

### Gaps
- No direct evidence yet on willingness to pay for buyer-side selection evidence, from agent builders or from vendors.
- Unclear whether model providers (OpenAI, Anthropic, Google) will build native tool-ranking into their agent platforms, which would compress this gap. No announcements were found.
