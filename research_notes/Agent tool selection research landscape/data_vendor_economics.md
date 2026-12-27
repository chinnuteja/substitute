# Data freshness, agents vs paid data vendors, and the economics of web/data access (2024–2026)

Research date: 2026-12-18. Searches only: no openbenchmarks.com page was reachable directly, and no paywalled report (TollBit full PDF, The Information) was opened. Source labels: **[filing]** = SEC/IR filing or court record; **[co]** = company claim or blog, including vendor-authored benchmarks; **[press]** = credible press; **[est]** = third-party estimate (Sacra, CB Insights, multiples.vc); **[paper]** = arXiv or conference paper. Items from before 2025 are marked (older).

## (a) How stale is model knowledge, and how well do browsing/search agents fix it?

### Takeaway
Freshness is not solved by "just browse." The research since 2023 makes three points. Models' built-in knowledge is stale and less reliable than their stated cutoffs suggest. Retrieval helps a lot on fast-changing facts. But when stale or conflicting documents are in the retrieved set, which is the normal state of the web for renamed or relocated entities, accuracy drops by 20 points or more and models become *confidently* wrong. Even frontier agents with tools score below 50% on adversarial "conflicting/noisy search" questions.

### Cited Findings
- (older, 2023) FreshQA / FreshLLMs: 600 natural questions covering fast-changing knowledge and false premises. Its FreshPrompt method injects search-engine results into the prompt. The paper (abstract, not re-fetched this session) reports that all models struggle on fast-changing and false-premise questions without search, and that FreshPrompt raises GPT-4 accuracy substantially (32.6% relaxed and 49.0% strict over vanilla GPT-4, per the abstract) — [arXiv 2310.03214](https://arxiv.org/html/2310.03214v1)
- FreshQA's answers have to be re-annotated by hand periodically, so maintaining it is costly. This is one reason static freshness benchmarks decay — [OKBench, arXiv 2511.08598](https://arxiv.org/html/2511.08598v1)
- (older, 2024) "Dated Data: Tracing Knowledge Cutoffs in LLMs" found that a model's *effective* knowledge cutoff for a given resource often differs from its reported cutoff. Causes include CommonCrawl dumps containing old content and deduplication problems. Upshot: a stated cutoff does not tell you which facts are current. Not re-fetched this session — [arXiv 2403.12958](https://arxiv.org/abs/2403.12958)
- **HoH (Mar 2025) [paper]:** 96,124 QA pairs and 219,463 documents built from monthly Wikipedia snapshots; 10,000-sample eval set. Findings:
  - Outdated passages cause "at least 20% performance drop in mainstream LLMs" *even when the current information is also retrieved*.
  - For Llama-70B, adding a single outdated passage lowered the overall score by more than 24% and raised harmful outputs by up to 11%.
  - Without outdated documents, models tend to be cautious. With them, they answer confidently and wrongly.
  - Retrievers put outdated documents in the top 5 slightly *more* often than current ones (hit rate 0.8837 vs 0.8707). With Gaussian time decay, outdated documents still appear in the top 5 "nearly 50%" of the time.
  - Source: [HoH, arXiv 2503.04800](https://arxiv.org/html/2503.04800v1)
- **SealQA (Jun 2025; ICLR 2026) [paper]:** questions built so that search results conflict, are noisy, or don't help.
  - GPT-5 with tools reaches only 43.2% on the SEAL-0 subset at its best reasoning effort.
  - DeepSeek-R1 and o3-mini are "highly vulnerable to noisy search results."
  - More test-time compute often plateaus, or even lowers accuracy early on.
  - Source: [SealQA, arXiv 2506.01062](https://arxiv.org/html/2506.01062v3); [ICLR 2026 poster](https://www.iclr.cc/virtual/2026/poster/10006449)
- A vendor write-up on SealQA [co] says models score *lower* when search returns no correct answer than when correct and incorrect answers are mixed — [Parallel](https://parallel.ai/articles/sealqa-benchmark)
- LiveSearchBench (Nov 2025) [paper] argues that static QA sets undervalue retrieval, because models can answer from memorized knowledge. It builds questions automatically from knowledge-base changes — [arXiv 2511.01409](https://arxiv.org/html/2511.01409v2)
- RecencyQA (2026) [paper]: 4,031 questions from Wikipedia/Wikidata that model *how often* an answer changes, rather than a binary current-vs-outdated split — [arXiv 2603.16544](https://arxiv.org/html/2603.16544v1)
- Infrastructure signal [co]: Cloudflare says more than 50% of AI-crawler traffic re-fetches unchanged pages. It is testing "change signals" with AI companies, which shows that freshness is expensive for crawlers too — [TechCrunch, Jul 2026](https://techcrunch.com/2026/07/01/cloudflares-new-policy-pushes-ai-companies-to-pay-for-publishers-content/) (figure as relayed in search results)

### Inferences
- Company enrichment has its own "rename/relocation" hazard: the web keeps both old and new HQs and old and new LinkedIn slugs. This is exactly the HoH setting (outdated plus current documents both retrieved). That suggests browsing agents will be most fragile on the CHANGED stratum, and that the typical failure is a confident wrong answer, not an abstention.
- Benchmarks such as FreshQA decay because labels go stale. A benchmark with a re-verification cadence (dated labels, "valid-as-of") is itself a product, not a one-off artifact.

### Gaps
- I found no study measuring how often *commercial* web agents (Perplexity, OpenAI deep research, Firecrawl/Parallel agents) return outdated *entity attributes* such as HQ or company URL after a rename or relocation. The literature uses Wikipedia/news QA, not firmographics.
- No 2025–2026 FreshQA leaderboard snapshot with frontier models plus search was retrieved.
- LiveSearchBench and RecencyQA headline accuracy numbers were not retrieved.

## (b) Do agents with browsing match or replace paid B2B databases? Vendor business health

### Takeaway
On public enrichment boards, top web agents now *beat* legacy databases on accuracy. They are much slower and cost more per call. Incumbents with a pure database are shrinking: ZoomInfo revenue is falling and its net revenue retention (NRR) is 88%. Orchestrators and agent-native data or search infrastructure are capturing value at large private valuations: Clay ~$7B, Parallel $2B, Exa $2.2B, Tavily acquired. Distribution and rights holders are tightening access (LinkedIn's lawsuits). The market is splitting, not simply substituting: stale static databases lose, while live/verified access and orchestration win.

### Cited Findings
**Benchmarks (all reached through secondary, mostly vendor-authored, write-ups)**
- **OpenBenchmarks Company Enrichment V2 (Dec 2026)**, as reported by Firecrawl [co, Firecrawl is a tested vendor]. Scope: 873 companies, 13 setups, 10 providers, 5 scored fields. Reported results:
  - Firecrawl Agent: 95.9% enrichment success, 96.4% field accuracy, 100% domain resolution; described as "statistically separable from every other setup."
  - Parallel Task (Core): 93.5%.
  - Apollo: 88.5% success, 90.9% field accuracy.
  - People Data Labs: 86.0% / 91.1%.
  - PredictLeads: 79.2% / 91.2%.
  - ZoomInfo: 66.7% / 72.8%, and the highest cost on the board at $0.35 per new company record.
  - Source: [Firecrawl blog](https://firecrawl.dev/blog/best-company-enrichment-api)
- An earlier or different OpenBenchmarks enrichment board (282 companies, refreshed 16 Oct 2026) reported:
  - PDL matched 98.2% of inputs, but only 89.0% of returned fields were correct.
  - Exa matched 100% of inputs, but only 60.4% were correct.
  - Cost per 1,000 matched records spans roughly $10–$350.
  - Source: [CUFinder, co](https://cufinder.io/blog/data-enrichment-api-benchmark/)
  - The same board is described elsewhere as "11 APIs on 282 companies," with PDL highest on success (89.0%) and Apollo highest on accuracy of returned fields (92.6%), last updated 15 Sep 2026 (search-result summary). Board versions and dates are inconsistent across write-ups.
- **Latency/cost of agents [co]:** on an OpenBenchmarks company *funding* board (Sep 2026 run), Firecrawl's spark-2 arm had a median latency of 102,203 ms at ~$1.98/company. Its spark-1-mini arm ran 92,998 ms at ~$9.95/company. The most accurate agents are the slowest and most expensive, often a minute or more per company — [Firecrawl funding-board blog](https://www.firecrawl.dev/blog/best-company-funding-data-api)
- **Firecrawl's own enrichment benchmark** [co; not OpenBenchmarks] (200 US companies, 7 fields, updated 7 Oct 2026), common-field scores:
  - Apollo 89.3%, PDL 80.6%, Ocean.io 78.7%.
  - Apollo revenue was within 5% of the filed figure 82.8% of the time; every other provider scored at most 8%.
  - LinkedIn page accuracy: PDL 98.8%.
  - HQ accuracy (ContactOut): 64.7%.
  - Firecrawl sells Apollo data through its Alexandria product, which is a conflict of interest — [Firecrawl blog](https://firecrawl.dev/blog/best-company-enrichment-api)

**Incumbents**
- **ZoomInfo:**
  - Changed its Nasdaq ticker from ZI to "GTM" effective 13 May 2025 and launched GTM Studio [co] — [ZoomInfo](https://pipeline.zoominfo.com/sales/zoominfo-ticker-change-from-zi-to-gtm)
  - FY2025 revenue was about $1.25B [filing/IR, via transcript coverage]. FY2026 guidance was $1.247–1.267B (~1% growth at midpoint), with a shift toward usage/credit-based pricing and AI "action credits" that could pressure gross margin — [Motley Fool Q4'25 transcript](https://www.fool.com/earnings/call-transcripts/2026/02/09/zoominfo-gtm-q4-2025-earnings-call-transcript/)
  - Q3 2026 (reported 4 Nov 2026): GAAP revenue $308.8M, down ~3% YoY; NRR 88% (from 89%); downmarket ACV down 14% YoY. Q4 guidance of $294–297M implies a further decline. CEO said they are "approaching the trough" — [10-Q Q3 FY2026, filing](https://www.sec.gov/Archives/edgar/data/0001794515/000179451526000067/zi-20260930.htm); [Finviz/coverage](https://finviz.com/news/416449/zoominfo-beats-on-revenue-and-raises-again-but-retention-and-backlog-trends-keep-deteriorating)
- **Dun & Bradstreet:** Clearlake completed the take-private on 26 Aug 2025 at $9.15/share in cash. Reported deal value ≈ $7.7B including debt; equity ≈ $4.1B. Financing included a ~$5–5.5B term loan [co/press] — [Clearlake](https://clearlake.com/news/clearlake-completes-acquisition-of-dun-bradstreet/); [Bloomberg Law](https://news.bloomberglaw.com/bankruptcy-law/clearlake-agrees-deal-to-buy-dun-bradstreet-for-4-1-billion)

**Orchestrators and agent-native challengers**
- **Clay:**
  - Valuation history: $1.25B (Jan 2025 Series B extension); $3.1B post-money ($100M Series C led by CapitalG, Aug 2025); $5B via a DST-led tender (Jan 2026); ~$7.0–7.1B ($115M Series D led by Wellington, ~Aug 2026) — [Yahoo/press](https://finance.yahoo.com/news/ai-gtm-platform-clay-hits-110752333.html); [TNW](https://thenextweb.com/news/clay-raises-115m-series-d-7-1bn-valuation-wellington)
  - ARR [est]: ~$100M in Nov 2025, ~$150M in May 2026, and ~$200M around Sep 2026. Clay says it is "on track for $200M ARR" — [Sacra](https://sacra.com/research/clay-crosses-150m-year/); [multiples.vc](https://multiples.vc/private-comps/clay)
- **Parallel Web Systems:** $100M Series A at $740M post-money (Nov 2025; Kleiner Perkins and Index). $100M Series B at $2B led by Sequoia (Apr 2026), confirmed by the company — [Parallel blog](https://parallel.ai/blog/series-b.md); [SiliconANGLE](https://siliconangle.com/2026/04/28/parag-agrawals-startup-raises-100m-build-parallel-web-ai-agents)
- **Exa:** $85M Series B at $700M led by Benchmark (Sep 2025). $250M Series C at $2.2B led by a16z (May 2026) — [Latham](https://www.lw.com/en/news/2025/09/latham-watkins-advises-exa-in-us85-million-series-b-financing-with-benchmark-and-lightspeed); [SiliconANGLE](https://siliconangle.com/2026/05/20/exa-labs-raises-250m-2-2b-valuation-ai-search-tools)
- **Tavily:** acquisition by Nebius announced 10 Feb 2026. Price undisclosed; reported at ~$275M (Bloomberg via Globes) to "up to $400M" (Calcalist) — [Nebius](https://nebius.com/newsroom/nebius-announces-agreement-to-acquire-tavily-to-add-agentic-search-to-its-ai-cloud-platform); [Globes](https://en.globes.co.il/en/article-1001534602)
- **Crustdata (YC F24):** a "live" company/people API for agents.
  - Funding: $6M seed (YC and A Capital; dated Oct/Nov 2025 by most sources).
  - Revenue [est/co]: ~$4M in 2025 per CB Insights; ~$7M ARR within the first 12 months, 250+ customers and profitable per Caplight.
  - Sources: [AI Insider](https://theaiinsider.tech/2025/11/11/crustdata-raises-6m-seed-round-to-power-real-time-data-infrastructure-for-ai-agents); [Caplight](https://www.caplight.com/company/crustdata)

**Access restriction at the source**
- **LinkedIn vs Proxycurl (2025):** Proxycurl shut down, a permanent injunction was entered, and Proxycurl had to delete its scraped LinkedIn data. Its CEO said he had built a ~$10M business — [LinkedIn news](https://news.linkedin.com/2025/LinkedInWinsLegalBattleToProtectMemberData); [Social Media Today](https://www.socialmediatoday.com/news/linkedin-wins-legal-case-data-scrapers-proxycurl/756101/)
- **LinkedIn vs ProAPIs:** suit filed Oct 2025 (N.D. Cal. 3:25-cv-8393), alleging an "industrial-scale fake account mill" of millions of fake accounts. A settlement was reported 9 Feb 2026, terms undisclosed [filing/press] — [SC World](https://www.scworld.com/brief/proapis-sued-by-linkedin-over-alleged-massive-data-scraping-operation); [Bloomberg Law](https://news.bloomberglaw.com/artificial-intelligence/linkedin-strikes-deal-to-settle-scraping-battle-with-startup)

### Inferences
- **Substitution is real but uneven.**
  - Web agents beat the worst databases (ZoomInfo at 66.7% success) by ~29 points, and beat Apollo by ~7 points on success rate.
  - They cost about 100x more and are slower. On the funding board an agent ran ~100 s at $2–10 per company. A database answers in under a second at cents to tens of cents per record (ZoomInfo $0.35; the cost range on the 282-company board starts at $10 per 1,000).
  - Result: databases keep the bulk/low-latency path. Agents win on long-tail and freshness-sensitive records.
- The decline in ZoomInfo's downmarket business (−14% ACV) and Clay's rise point the same way. Buyers moved from "one database" to "waterfall across many sources plus AI research." Value shifts to whoever *routes* between sources and *verifies* the results.
- LinkedIn's enforcement weakens the "agent can just open the LinkedIn page" argument. A legally clean LinkedIn URL or identity comes from first-party or licensed data, or from the company's own site, not from scraping. The rights holder can remove whole classes of supply (Proxycurl).

### Gaps
- The "396x slower" figure in the brief could not be confirmed. No source I found gives a latency ratio for the enrichment board. Treat it as unverified until the board itself is checked.
- I found no audited revenue or ARR for Apollo.io or People Data Labs for 2025–2026. PDL's $45M raise is undated in the results.
- I found no academic (non-vendor) study comparing web agents and B2B databases on cost per *correct* record.
- OpenBenchmarks numbers come from vendor blogs (Firecrawl, CUFinder), and board versions conflict (282 vs 873 companies; Sep/Oct/Dec 2026).

## (c) Economics of access: blocking, pay-per-crawl, licensing, agent payments, lawsuits

### Takeaway
2025–2026 turned the open web into a metered, partly closed web for agents.
- Cloudflare blocks AI crawlers by default (Jul 2025). It is moving from charging for access (Pay Per Crawl) to paying when content is used (Pay Per Use, 2026). From 15 Sep 2026 it blocks agent and training traffic by default on pages that carry ads.
- AI referrals to publishers are negligible compared with crawl volume.
- Licensing deals are concentrated among large publishers.
- Payment rails such as x402 exist but carry little real commerce.
- In court, scraping *search results* has survived Google's DMCA attack (SerpApi). Account-based scraping (LinkedIn) loses.

### Cited Findings
- **Cloudflare, Jul 2025:**
  - Began blocking AI crawlers by default for new domains and launched Pay Per Crawl in private beta — [TechCrunch 2025](https://techcrunch.com/2025/07/01/cloudflare-launches-a-marketplace-that-lets-websites-charge-ai-bots-for-scraping/); [MIT Tech Review](https://www.technologyreview.com/2025/07/01/1119498/cloudflare-will-now-by-default-block-ai-bots-from-crawling-its-clients-websites/amp/)
  - As of Aug 2026 Pay Per Crawl was still in closed beta. Cloudflare published no adoption or payout figures, and a spokesperson did not respond on uptake — [Press Gazette](https://pressgazette.co.uk/platforms/cloudflare-says-bot-blocking-is-fueling-publisher-ai-deals/)
- **Cloudflare, 2026:**
  - Launched **Pay Per Use** (beta), which pays sites when their content appears in AI answers. Early partners are Ceramic.ai and You.com. Cloudflare's framing: "Pay Per Crawl… charges for access. Pay Per Use pays for what happens next." [co] — [Cloudflare blog](https://blog.cloudflare.com/pay-per-use/)
  - From **15 Sep 2026**, default settings block "mixed-use" crawlers (search + agent + training) on pages with ads. Search is allowed by default; agent and training traffic are blocked by default [press] — [TechCrunch Jul 2026](https://techcrunch.com/2026/07/01/cloudflares-new-policy-pushes-ai-companies-to-pay-for-publishers-content/); [TNW](https://thenextweb.com/news/cloudflare-block-ai-crawlers-pay-publishers)
- **Cloudflare crawl-to-referral data [co] (crawls per human referral, Jan → Jul 2025):**
  - Anthropic: 286,930 → 38,066.
  - OpenAI: 1,217 → 1,091.
  - Perplexity: 55 → 195.
  - Google: 3.8 → 5.4.
  - AI crawling by purpose, Jul 2025: 79% training, 17% search, 3.2% user actions. Training's share rose ~7 points YoY.
  - Google referrals to news sites fell ~15% between Jan and Apr 2025.
  - Source: [Cloudflare blog](https://blog.cloudflare.com/crawlers-click-ai-bots-training/)
- **TollBit [co]:**
  - Q1 2025 scrape-to-referral ratios: Anthropic 8,692:1, Perplexity 369:1, OpenAI 179:1, Bing 11:1 (as relayed by Digiday).
  - Q2 2025: Google sends 831x more visitors than AI systems.
  - Q4 2025: about 1 AI bot visit per 31 human visits, up from 1 per 200 in Q1. AI tools send ~0.12% of publisher referrals, against ~80% from Google. About 30% of AI bot scrapes bypassed robots.txt.
  - Sources: [TollBit Q2 2025](https://tollbit.com/bots/25q2); [TollBit Q3–Q4 2025](https://tollbit.com/blog/portfolio-analytics); [Press Gazette](https://pressgazette.co.uk/comment-analysis/human-traffic-down-bot-traffic-up-tollbit/); [Search Engine Land](https://searchengineland.com/google-more-visitors-ai-systems-report-462905)
  - Caveat: Cloudflare and TollBit use different methods, so their ratios should not be compared directly.
- **RSL (Really Simple Licensing):**
  - Introduced Sep 2025 as a machine-readable licensing standard for AI use. RSL 1.0 was published 10 Dec 2025 — [RSL standard](https://rslstandard.org/rsl)
  - I found no quantified adoption figures.
- **x402 (HTTP 402 stablecoin payments):**
  - The Linux Foundation launched the x402 Foundation on 2 Apr 2026 — [Payments Journal](https://www.paymentsjournal.com/industry-backed-x402-foundation-is-aimed-at-agentic-commerce-gaps/)
  - ~165M transactions across ~69k agents by Apr 2026; >200M by Jun 2026 — [RZLT](https://www.rzlt.io/blog/agentic-payments-2026-x402-explainer); [Glenbrook](https://glenbrook.com/payments_news/the-x402-foundation-activated-a-27-year-old-internet-code-200-million-transactions-later-the-real-volume-is-still-tiny/)
  - Real commerce is small: roughly half the volume looks like testing (RZLT), and Forkast says 95% is "signaling, not commerce." Base carries ~85% of volume. Bankless flags a "licensing gap": payment does not equal usage rights — [Bankless](https://www.bankless.com/x402-wrapper-problem)
- **Licensing deals [press, mostly reported terms rather than disclosed ones]:**
  - Trackers list more than 40 publisher–AI deals.
  - Examples: News Corp–OpenAI reportedly $250M over 5 years. Meta signed multi-year deals with 7 publishers, including CNN, Fox News, People Inc. and USA Today Co., and a reported ~$50M deal with News Corp. The NYT's largest AI deal is with Amazon, terms undisclosed.
  - Many publishers both sign and sue (NYT, News Corp, Reddit).
  - Sources: [Press Gazette tracker](https://pressgazette.co.uk/platforms/news-publisher-ai-deals-lawsuits-openai-google/); [Digiday](https://digiday.com/media/meta-enters-ai-licensing-fray-striking-deals-with-people-inc-usa-today-co-and-more/); [Reuters Institute](https://reutersinstitute.politics.ox.ac.uk/news/inside-news-industrys-efforts-join-forces-defend-its-journalism-ai-companies); [Playwire, "publisher size problem"](https://www.playwire.com/blog/the-ai-licensing-market-has-a-publisher-size-problem)
- **Google v. SerpApi [court, via press]:**
  - Jul 2026: DMCA claims dismissed without leave to amend, except for licensed content.
  - Nov 2026: the amended complaint was dismissed because Google failed to plead authority from copyright owners for its SearchGuard anti-bot system. The court did *not* rule that the scraping is lawful.
  - No refiling was found after the 30 Nov 2026 deadline.
  - Sources: [SerpApi](https://serpapi.com/blog/google-v-serpapi-the-court-granted-our-motion-to-dismiss/); [MediaPost](https://www.mediapost.com/publications/article/419346/judge-sides-against-google-in-scraping-battle-with.html); [Bloomberg Law](https://news.bloomberglaw.com/ip-law/google-lawsuit-against-data-scraper-tossed-over-authority-issue)
- **Reddit (Oct 2025):** sued SerpApi, Oxylabs, AWMProxy and Perplexity under the DMCA. No ruling was found — [SE Roundtable](https://seroundtable.com/google-loses-again-against-serpapi-42508.html)
- **LinkedIn:** see section (b). Enforcement against account-based scraping succeeded (Proxycurl injunction; ProAPIs settlement).

### Inferences
- The *cost of a fresh fact* is going up for agents. The causes are default blocking, per-use payment schemes, anti-bot systems and legal risk on logged-in sources. This hurts the "browse everything live" approach most on long-tail and freshness-sensitive queries, which are exactly where agents beat databases.
- Pay Per Crawl was still in beta with no published numbers about 17 months after launch. x402's real commerce volume is small. So the payment rails exist but the market has not formed. The missing piece is not payment. It is *knowing what a given access is worth* to the agent: whether the fact is needed, whether it is fresh, and whether it is substitutable.
- The courts are drawing a line. Scraping public, logged-out pages tends to survive (SerpApi), while fake accounts and logged-in scraping lose (LinkedIn). That favors data businesses built on first-party, public or licensed sources with recorded provenance.

### Gaps
- No published Pay Per Crawl or Pay Per Use volumes or payouts. No RSL adoption counts. No confirmation of what happened after the 15 Sep 2026 default change.
- NYT v. OpenAI/Microsoft status in 2026 was not retrieved.
- Content Signals (Cloudflare, Sep 2025) details and adoption were not retrieved.

## Deepest problems (evidence-backed)
1. **Stale-plus-current conflict, not missing data.** Agents and RAG systems fail most when old and new facts coexist: HoH shows a ≥20% drop, and retrievers favor outdated documents; SealQA puts GPT-5 with tools at 43.2%. Entity renames and relocations are the commercial version of this, and nobody measures them at scale in firmographics.
2. **The unit economics of verification.** The most accurate agents cost about $2–10 and ~100 s per company, against cents and milliseconds for databases. Nobody publishes cost per *correct, fresh* record broken down by stratum (known, long-tail, changed). Buyers cannot tell when paying 100x is worth it.
3. **Access is closing and becoming metered** (Cloudflare defaults, TollBit's robots.txt bypass data, LinkedIn enforcement). Yet there is no price signal for a single fact's marginal value, so Pay Per Crawl and x402 carry little real volume.
4. **Benchmark trust.** Public enrichment results come mostly through vendor blogs, with conflicting versions and dates (282 vs 873 companies). Labels decay unless re-verified, as FreshQA's upkeep cost shows.

## Already crowded / solved
- **Agent web search and extraction APIs:** Exa ($2.2B), Parallel ($2B), Tavily (acquired by Nebius), Firecrawl, SerpApi. Well funded, and competing on accuracy and latency.
- **GTM data orchestration and waterfalls:** Clay (~$200M ARR estimate, ~$7B valuation), alongside Apollo, ZoomInfo GTM Studio and others.
- **Live people and company data for agents:** Crustdata, PDL, Apollo; LinkedIn-derived supply is legally risky.
- **Publisher-side toll booths and licensing marketplaces:** Cloudflare, TollBit, RSL; plus big bilateral licensing deals that favor large publishers.
- **Generic freshness QA benchmarks:** FreshQA, LiveSearchBench, RecencyQA, HoH, SealQA (academic, mostly Wikipedia/news).

## Open gaps a small team could own (with evidence)
1. **A decision layer for "buy vs browse vs skip" for agents.** A model of each source's marginal value on a task (necessity, replaceability, cost per correct record, latency) that decides per query whether to call a database, run an agent or pay a toll. Evidence for the need:
   - Agents beat databases on accuracy but cost ~100x (Firecrawl blog figures).
   - Pay-per-use payment rails exist without a value signal (Cloudflare Pay Per Use beta; x402 mostly non-commercial volume).
   - Not found as a product in any source above.
2. **A benchmark of changed entities with dated truth.** A continuously re-verified set of renamed, relocated and acquired companies with valid-as-of labels, scoring the "confidently wrong" rate. HoH and SealQA show the failure mode exists. No firmographic version was found. Vendor boards don't separate out the CHANGED stratum.
3. **Provenance and attestation for facts sold to agents.** Each returned field carries source, fetch time and legal basis (public, licensed or first-party). This is motivated by the LinkedIn rulings, Google v. SerpApi turning on authority and licensing, and Bankless's x402 "licensing gap." No dominant player was found.
4. **Change feeds instead of re-crawls.** Cloudflare reports that more than 50% of AI-crawl traffic re-fetches unchanged pages and is testing change signals. A "what changed for entity X since date T" feed for firmographics is a cheaper freshness primitive (Crustdata's Watcher API is adjacent).
5. **An independent, reproducible benchmark audit.** Public enrichment results reach buyers through interested vendors with inconsistent versions. Recorded-replay evaluations with integer-cost accounting would add trust. This is evidenced by the conflicting Firecrawl and CUFinder reports of the OpenBenchmarks boards.
