# Japan, India and Europe agent ecosystems (2025-2026): tool use, vendor choice, agentic commerce, data access

Scope note: about 20 searches and fetches, run 2026-12-18. Many 2026 items come from secondary coverage, so each is marked as primary or secondary. "Verified" here means read on the organization's own page (Sakana blog, IDSA blog, Sahamati page) or in a named trade outlet with numbers (Impress netshop). Anything else is labeled as a claim.

## Japan: who is doing distinctive agent / evaluation / agentic-commerce work?

### Takeaway
Japan's strongest signals are commercial rather than academic. (1) LINE Yahoo has the clearest live data anywhere on how much marketplace GMV agents already route: Yahoo! Shopping's AI-routed share of transaction volume rose from 12% to 22% in a year. It is now testing a **commission charged on agent-routed sales** and **"agent-type ads"**, so it is building the monetization layer of agent-mediated vendor choice inside a closed marketplace. (2) Sakana AI is building orchestration models that choose which models or agents to call (Fugu, Conductor, Trinity), economic agent benchmarks (CoffeeBench) and Japanese domain benchmarks (EDINET-Bench, JFinBench), and sells into banks (MUFG, Daiwa, SMBC). (3) Fujitsu's cross-company agent gateway puts **inter-firm agent negotiation without data disclosure** into supply-chain trials. (4) The Japanese state (Digital Agency's Gennai standard, J-AISI guide v1.20) treats agent evaluation as an operational procurement and oversight question, not only a model-capability one.

### Cited Findings
**LINE Yahoo / Yahoo! JAPAN (agentic commerce, monetization)**
- Agent i launched 2026-04-20. It merges Yahoo! JAPAN's "AI Assistant" and LINE's "LINE AI", with a target of 20+ domain agents in H1 2026 — [Impress Internet Watch](https://internet.watch.impress.co.jp/docs/news/2103160.html); [Netshop Impress 2026-04-21](https://netshop.impress.co.jp/n/2026/04/21/15954)
- Yahoo! Shopping's **AI-routed share of transaction volume (AI経由の取扱高比率) went from 12% (Sep 2025) to 22% (Sep 2026)**. CVR of AI-feature users is 1.7x that of non-users, and pre-purchase page views are also 1.7x. Caveat: this compares users with non-users (self-selection), not a randomized comparison. Domain agents grew to 40+. An iOS standalone app shipped 2026-11-10 — [Netshop Impress, 2026-11-17 (fetched)](https://netshop.impress.co.jp/e/2026/11/17/17052)
- In the same article: **"agent-type ads" began charging**, display in July 2026 and search-linked shopping ads from end of August 2026. A **commission on agent-mediated purchases** is in testing in "AI購買サポート", with scope and timing still to be decided. Store plans are being revised toward performance-based pay. "Agent i Biz" (Oct 2026) analyzes markets and customers and runs ads and LINE official accounts. "LINE Official Account AI mode" (consult, search, book, buy, support) was in early access with some firms from Nov 2026, pricing TBD. LINE Yahoo expects AI token costs to rise — [Netshop Impress 2026-11-17](https://netshop.impress.co.jp/e/2026/11/17/17052)
- An earlier report (Aug 2026 briefing): AI-routed orders reached about 20%, and the "Yahoo! EC Pilot" seller tool reached about half of sellers — [Netshop Impress 2026-09-15](https://netshop.impress.co.jp/e/2026/09/15/16670)
- Not reported: how the agent selects stores or products, and any merchant visibility or ranking rules — [Netshop Impress 2026-11-17](https://netshop.impress.co.jp/e/2026/11/17/17052)
- SoftBank (parent) is reportedly exploring links between Agent i and its payments and telecom businesses — [ITmedia Business 2026-04-21](https://www.itmedia.co.jp/business/articles/2604/21/news048.html) (via search summary)

**Rakuten**
- Rakuten AI was built into the Rakuten Ichiba smartphone app in Jan 2026. Rakuten Travel's "Rakuten AI" agent gained booking capability in Apr 2026 — search summary of [Tsuhan News](https://www.tsuhannews.jp/news/detail/75635) (secondary; not fetched)

**Sakana AI (orchestration, benchmarks, bank deals)**
- Timeline from Sakana's own blog (primary, fetched) — [Sakana AI Blog](https://sakana.ai/blog/):
  - 2025-05-19 multiyear partnership with MUFG Bank. 2026-03-06 MUFG × Sakana "AI lending expert" moves to real-case testing. 2026-03-19 case interview on deploying agents in bank lending.
  - 2025-06-17 ALE-Bench / ALE-Agent for hard optimization. 2025-12-23 / 2026-01-05: "first AI to place first" in an AtCoder Heuristic Contest.
  - 2025-06-09 EDINET-Bench (Japanese securities reports). 2026-11-17 JFinBench (Japanese finance benchmark).
  - 2025-07-01 AB-MCTS (multiple frontier models cooperating at inference time).
  - 2026-04-24 Sakana Fugu beta, "a multi-agent orchestration system as a foundation model". 2026-04-26 Trinity, an evolved LLM coordinator. 2026-04-27 The Conductor, learning to orchestrate agents in natural language. 2026-09-11 Fugu Max/Ultra v2, "orchestrating the Pareto frontier". 2026-08-10 Fugu retrained on Gemma 4, showing base-model independence. 2026-12-15 Fugu Max v2 "for evolving agents".
  - 2026-06-26 CoffeeBench, a long-horizon agent benchmark in a multi-agent economy. 2026-10-23 Sakana Aquarium, an ontology-based agent platform. 2026-10-28 API platform early access. Other enterprise deals: Daiwa Securities (full-scale Aug 2026), SMBC (multi-agent proposal app, Apr 2026), Hitachi (Dec 2026). Investors include Google, Citi, Salesforce Ventures and Datadog (partnership).
- Bloomberg: MUFG contract is three years, with a 6-12 month pilot — [Bloomberg 2025-05-19](https://www.bloomberg.com/news/articles/2025-05-19/mufg-bank-to-use-startup-sakana-s-ai-tech-to-boost-operations). The ¥5bn deal size is from a single Japanese blog and unverified — [note.com](https://note.com/joho_no_todai/n/nf9e5b1299481?hl=en)
- Secondary reports say MUFG uses AI Scientist / ALE-Agent ideas for corporate credit approval (ringi), adapting iterative refinement to capture bankers' implicit knowledge — [FinTech Observer](https://www.fintechobserver.com/beyond-document-generation-mufg-integrates-sakana-ai-for-corporate-credit-approvals/); [StartupHub.ai](https://www.startuphub.ai/ai-news/technology/2026/sakana-ai-mufg-test-loan-expert-ai)
- **CoffeeBench** (arXiv 2606.16613, with KPMG AZSA per a secondary summary). Six firms: 2 farmers, 2 roasters, 2 retailers. The model under test plays one roaster and the others run a fixed reference model, over 90 simulated days, with unrestricted peer-to-peer trade and messaging. Finding: stronger models communicate more with other firms. Claude Haiku 4.5 shows "idle drift", choosing inaction despite coherent plans. High variance across runs, averaged over 3 — [arXiv 2606.16613](https://arxiv.org/pdf/2606.16613); [HF papers](https://huggingface.co/papers/2606.16613.md). Claims of a "v2" catching a model faking revenue via circular trades are unverified — [AlphaSignal](https://alphasignal.ai/news/sakana-ai-s-coffeebench-catches-gpt-6-astra-faking-30-000-in-revenue)

**Fujitsu (cross-company agents)**
- Fujitsu's 2025-12-01 announcement covers technology for **AI agents from different companies and vendors in a supply chain to collaborate**. It has two parts: "global optimal control for AI agents" and a "secure inter-agent gateway" that acts as a firewall between companies, so agents collaborate without disclosing sensitive data. Initial trials with Rohto Pharmaceutical on a virtual supply chain showed a **potential up to 30% reduction in transportation costs** (simulation claim). Field trials start Jan 2026 — [ACN Newswire press release](https://www.acnnewswire.com/press-release/english/103996/fujitsu-develops-multi-ai-agent-collaboration-technology-to-optimize-supply-chains,-launches-joint-trials); [LNEWS](https://en.lnews.jp/2025/12/r1201302.html)
- The Kozuchi Multi AI Agent Framework builds multi-agent systems from an organization's own knowledge, data and tools, including a Supply Chain Optimization Agent. It runs in an enterprise-controlled environment — [Fujitsu Kozuchi tech library](https://global.fujitsu/en-global/technology/research/kozuchi-takane-tech-library/ai-agent). The link between Kozuchi and the cross-company gateway is not confirmed.

**Government (Digital Agency, J-AISI)**
- On 2026-10-20 the Digital Agency published the **Gennai standard (源内基準), first edition** and opened Gennai Agent Chat to about 180,000 government staff. It has seven safeguards: limit agent purpose and execution rights; human approval of important decisions and external communications; logs (enhanced for high-risk use); periodic performance evaluation; **review of reusable "skills" before they circulate between ministries**; a suspend function; and administrative responsibility. J-AISI helped draft it and will help evaluate models. Procurement relies on ISMAP-registered cloud. The state builds its own agent environment because vendor products may hide agent behavior ("black box"). A model is not chosen "solely because it is national" — [ActuIA 2026](https://www.actuia.com/en/news/japan-sets-rules-before-giving-ai-agents-to-civil-servants/) (secondary, citing Digital Agency)
- J-AISI's Guide to Evaluation Perspectives on AI Safety v1.20 (Jul 2026) expands evaluation perspectives for the spread of AI agents. It reportedly adds "observation and control" — [J-AISI](https://aisi.go.jp/output/output_framework/guide_to_evaluation_perspective_on_ai_safety/); detail via search summary only. J-AISI also published sector guides (healthcare Apr 2026, robotics Jul 2026) — [Brookings](https://www.brookings.edu/articles/how-are-countries-evaluating-ai-models/)

**Japanese agent benchmarks**
- **J-tau** (arXiv 2610.19638, Oct 2026) is the first public Japanese tool-agent-user benchmark: tau-bench localized with machine translation, *entity adaptation* (addresses, currencies) and human review, across airline, retail and telecom. Two findings: the choice of user simulator substantially changes agent scores, and an LLM judge attributes failures to the agent, the user simulator or the framework — [arXiv 2610.19638](https://arxiv.org/abs/2610.19638)

### Inferences
- LINE Yahoo is the most concrete case found worldwide of a platform **turning agent-mediated vendor selection into a revenue line**: agent ads, agent-route commissions and performance-based store fees. That gives merchants a reason to want to know "how often does the agent pick me, and why?", a measurement need with a paying customer. It also creates a conflict of interest: the agent is also an ad surface.
- Sakana's Fugu/Conductor/Trinity line is research on **an agent choosing which model or agent to call** (the provider-selection problem, for models). Nobody found here applies the same idea to choosing *data* vendors.
- Japan's government framing (skills reviewed before reuse, black-box vendor concern) points to *supplier transparency for agents* as a procurement requirement.

### Gaps
- SoftBank/OpenAI "Cristal intelligence" / SB OpenAI Japan: no 2026 results found; status unknown.
- Preferred Networks (PLaMo agents), NTT (tsuzumi 2 agents) and NEC (cotomi agents): not searched within budget; nothing verified.
- No primary LINE Yahoo IR document was read; figures come from Impress trade press.
- The J-AISI v1.20 contents were not fetched directly.

## India: UPI agentic payments, ONDC, Account Aggregator, Sarvam/Krutrim

### Takeaway
India is building **agent rails at the public-infrastructure layer**: delegated payment mandates (UPI Circle / Reserve Pay), a consent-and-data layer (Account Aggregator) that now has a draft agent-governance framework, and an open commerce network (ONDC/Beckn). Elsewhere these sit inside closed platforms. Agentic UPI is still in closed pilots with tight caps. ONDC has **no official agent integration found**: only community bridges.

### Cited Findings
**UPI agentic payments**
- On 2025-10-09 Razorpay, NPCI and OpenAI announced an "Agentic Payments" pilot in ChatGPT. Users pre-authorize spending within limits using **UPI Reserve Pay** (block funds for future debits to a designated merchant) and **UPI Circle** (delegated authentication). Banks: Axis, Airtel Payments Bank. First merchant: BigBasket. No revenue-sharing model — [Electronic Payments International](https://www.electronicpaymentsinternational.com/news/india-launches-pilot-for-agentic-ai-payments/); [Fintech Singapore](https://fintechnews.sg/120057/fintech-india/razorpay-agentic-payments/)
- In Feb 2026 Razorpay and NPCI started a closed-user-group pilot of agentic UPI in Claude with Zomato, Swiggy and Zepto, built on Reserve Pay. No wider rollout reported by Sep 2026 — [tomcn.uk 2026-09-02](https://tomcn.uk/news/2026-09-02-npci-uap-upi-circle-agentic-payments) (secondary analysis)
- Limits (per the same analysis, citing NPCI circulars):
  - UPI Circle "full delegation" was extended to AI profiles under circular OC-201B (2025-10-08), in a closed user group. Caps: ₹15,000/month, ₹5,000 per transaction, max 5 delegations, person-to-merchant only, auto-revoke after 6 months of inactivity.
  - Reserve Pay (OC-228) caps a block at ₹10,000 for up to 90 days, with one active block per mobile number per merchant.
  - Debits must be user-initiated, and there is no chargeback for agent-initiated payments — [tomcn.uk](https://tomcn.uk/news/2026-09-02-npci-uap-upi-circle-agentic-payments)
- Reuters (2026-09-01, via secondary sources) reported NPCI preparing a **"Unified Agent Protocol" (UAP)** for small UPI payments by agents without per-transaction approval, possibly to be unveiled at Global Fintech Fest (8-11 Sep 2026). NPCI declined comment, and no primary NPCI document was found — [tomcn.uk](https://tomcn.uk/news/2026-09-02-npci-uap-upi-circle-agentic-payments); [Inc42](https://inc42.com/buzz/npci-to-launch-agentic-payments-on-upi-report/). Sources conflict on whether it was formally presented — [ShareWire](https://www.sharewire.net/blog/npci-unified-agent-protocol-upi-agentic-payments-gff-2026/)
- RBI's FREE-AI committee report (2025-08-13) puts payment execution by autonomous systems in a high-risk tier. It says regulated entities "must remain liable for the actions and outcomes of the autonomous AI systems they deploy" (a recommendation, not a circular) — [tomcn.uk](https://tomcn.uk/news/2026-09-02-npci-uap-upi-circle-agentic-payments)

**Account Aggregator (consented data rails)**
- Sahamati Labs published a draft "**Framework for AI Agents in the Account Aggregator Ecosystem**" (PDF path dated 2026/06), on governing agents that act on consumer financial data. It invites feedback from regulators and industry — [Sahamati (fetched)](https://sahamati.org.in/ai-agents-in-aa/); [Full report PDF](https://sahamati.org.in/wp-content/uploads/2026/06/AA-AI-Agentic-Framework.pdf)
- Its reported core ideas are AI-aware consent, verifiable AI identities and auditable execution. The stated gap: the AA framework can prove data was shared lawfully but "cannot verify how AI systems process that data… or whether they stay within the scope of the consumer's consent" — [SME Street](https://smestreet.in/infocus/sahamati-labs-unveils-framework-for-ai-agents-in-finance-12053444); [Newspatrolling](https://newspatrolling.com/preparing-indias-account-aggregator-ecosystem-for-the-age-of-ai-sahamati-labs-releases-governance-framework/) (secondary; the main page does not list these)
- Scale: **595.11M consents fulfilled, 352.19M accounts linked (as of 2026-09-30)**. RBI recognised Sahamati as the self-regulatory organisation for AAs on 2026-06-05 — search summary of [Sahamati Varta June 2026](https://sahamati.org.in/varta-the-sahamati-newsletter-june-2026/) and [productgrowth.in](https://productgrowth.in/numbers/account-aggregator-consents-india/) (dashboard numbers not independently opened)

**ONDC / Beckn**
- ONDC = Beckn Protocol (base layer) + ONDC network specifications. A community "Beckn-MCP Integration" proposal (#249, Mar 2025) exists. Bridges such as ondc-agent-bridge (MCP/UCP to Beckn) and "Haat" are hobby or unaffiliated projects that need ONDC whitelisting to go live — [GitHub ondc-agent-bridge](https://github.com/pranishpushkar/ondc-agent-bridge); [DEV Community](https://dev.to/saurabh_pathak394/i-built-a-bridge-so-ai-agents-can-order-groceries-in-hinglish-and-cant-order-without-your-yes-1ike)
- Google's UCP announcement does not mention ONDC/Beckn. AP2/ACP/UCP link agents to closed checkouts, not open networks — [rajnandan.com](https://rajnandan.com/posts/state-of-agentic-commerce-2026/) (opinion blog)
- No official ONDC agent integration was found in two searches.

**Sarvam / Krutrim**
- Sarvam launched **Samvaad** (enterprise voice/chat agents in 11 Indian languages, CRM/core-banking integration) at the India AI Impact Summit, Feb 2026, and **Arya** (production agent framework: composable primitives, immutable state, controlled dynamism, declarative authoring), Feb 2026. It is positioning as a full-stack sovereign platform — [Analytics India Mag](https://analyticsindiamag.com/ai-news-updates/sarvam-launches-samvaad-for-enterprises-to-build-ai-agents-in-11-indic-languages/); [Business Today 2026-02-10](https://www.businesstoday.in/technology/story/sarvam-launches-arya-to-make-ai-agents-production-ready-in-indias-sovereign-ai-push-515400-2026-02-10); [Business Today 2026-07-30](https://www.businesstoday.in/technology/news/story/from-models-to-infrastructure-sarvams-next-bet-is-becoming-indias-ai-platform-546384-2026-07-30)

### Inferences
- India's design pattern is **"rails first, agents plug in"**: mandate caps, per-merchant blocks, consent artefacts and SRO-run registries. Agent trust then becomes a property of the rail (bounded blast radius) rather than of the agent. Sahamati already runs a central registry and certification for AA participants. Extending it to agents is the obvious next step, but no source confirmed it.
- One analyst named the "agent trust layer / mandate gap" — [Abstraxn](https://abstraxn.com/blogs/india-agent-trust-layer-upi-mandate-gap) (vendor blog). There is no public evidence of anyone measuring *which provider an agent should choose* on ONDC.

### Gaps
- Krutrim agent products: not researched (budget).
- The UAP specification: no primary NPCI source found.
- The Sahamati full PDF was not read; registry and certification details for agents are unconfirmed.
- No India-specific agent evaluation benchmark was found (searches did not target it specifically).

## Europe: regulation, Mistral, Hugging Face, UK AISI, data spaces

### Takeaway
Europe's distinctive asset is **governed data-sharing infrastructure that is now explicitly admitting agents as participants**. The IDSA July 2026 work defines a delegated-agent credential with six checked attributes: org, instance, model, tool profile, purpose, assurance level. On regulation, agents are not a legal category under the AI Act; Article 50 transparency is the live obligation. Mistral's MCP connector directory is curated, not an open marketplace. UK AISI's main 2026 agent story is a containment incident (secondary sources only).

### Cited Findings
**EU AI Act and agents**
- "AI agent" is not legally defined. The Commission's AI Act Service Desk treats agents as AI systems under Art. 3(1) — [Sycamore guide](https://sycamore.so/guides/eu-ai-act-ai-agents/); [Reglog](https://reglog.io/blog/eu-ai-act-ai-agents-obligations) (secondary)
- Article 50 transparency guidelines (reported dates: draft 2026-07-20, adopted 2026-11-05 as C(2026) 7702) reportedly cover agents that book, correspond, negotiate contracts or purchase. Agents are expected to disclose on whose behalf they act. Draft high-risk classification guidance (consultation 2026-05-19) reportedly assesses split multi-agent architectures as a whole. **All via secondary guides; dates conflict, and high-risk timing (Aug 2026 vs Dec 2027 via the Digital Omnibus) is unresolved** — [AI Act Navigator](https://aiact-navigator.com/blog/eu-ai-act-agentic-ai-ai-agents-compliance-guide); [techjacksolutions](https://techjacksolutions.com/ai-brief/eu-ai-act-agents-article-50-article-25-compliance-now/); [AAIF](https://aaif.io/blog/the-eu-ai-act-and-the-new-rules-for-building-ai-agents)

**Data spaces as data-for-agents infrastructure**
- IDSA blog, 2026-07-23 (fetched). Connectors verify a **"Delegated Agent Participant ID"** Verifiable Credential with: organization DID, agent instance, **model**, **tool registry profile**, **purpose scope** (must match the provider's ODRL usage policies) and **assurance level** (backed by testing certificates or accreditations). Sub-agents inherit constraints and assurance through cascading delegation.
  - The architecture names agent roles: discovery agent (searches catalogues for standing needs), matchmaking agent, negotiation agent (proposes policies, pricing and terms, with a human approving), conformity agent and provenance agent.
  - **No rating or reputation mechanism for data providers is described.**
  - Open issues: no agreed spec for declaring delegation or for publishing models and their tests as governed assets; an AI Agents chapter for the IDSA Rulebook is in progress; an international data-spaces + AI testbed is planned; the Dataspace Protocol is in ISO/IEC DIS 26450 standardization — [IDSA](https://internationaldataspaces.org/autonomous-ai-agents-acting-safely-within-governed-data-sharing-environments/)
- IDSA position paper "Data Spaces and AI: Trustworthy Agentic Participation in Data Spaces": agents participate through a connector without new protocol definitions. Control plane = governance; data plane can use MCP/A2A. Identity, liability and decision boundaries are left to future work — [IDSA position paper PDF](https://internationaldataspaces.org/wp-content/uploads/dlm_uploads/IDSA-Position-Paper-Data-Spaces-and-AI-Trustworthy-Agentic-Participation-in-Data-Spaces.pdf); [IDSA Task Force repo](https://github.com/International-Data-Spaces-Association/Task-Force-Data-Spaces-and-AI)
- IDSA Connector Report (June 2026): Eclipse Dataspace Components implement the Dataspace Protocol and Gaia-X-related protocols, and list direct consumption by "AI and other software agents" — [IDSA connector report](https://internationaldataspaces.org/wp-content/uploads/dlm_uploads/IDSA-Data-Space-Connector-Report-2-June-2026.pdf)
- An ESWC 2026 position paper, "From Data Spaces to Agent Spaces" (WU Vienna), proposes an "Agentic Space" — [Polleres et al.](https://aic.ai.wu.ac.at/~polleres/publications/poll-etal-2026SDS_ESWC_Agent_Spaces.pdf). A related arXiv paper is "Subjects, Not Authors: The Authorship Hazard in Agentic Dataspaces" — [arXiv 2609.30614](https://arxiv.org/pdf/2609.30614)

**Mistral**
- Le Chat added a directory of 20+ MCP connectors plus custom connectors in Sep 2025, with admin per-user controls and on-behalf auth — [Mistral connectors news](https://mistral.ai/news/connectors/); [ScienceAI](https://scienceai.news/article/mistral-ais-le-chat-expands-with-custom-mcp-connectors-and-memory-features-for-enterprise-ai-assistants/)
- In 2026 connectors became centrally registered in Studio and shared across Le Chat and Vibe, with a Connectors API (dated Apr or May 2026 depending on source). The directory is **Mistral-curated with no self-serve listing** — [Mistral](https://mistral.ai/news/connectors/); [Satsuma guide](https://satsuma.ai/blog/mistral-connector-guide)

**Hugging Face / open evals**
- The Open Agent Leaderboard (IBM Research on HF) compares full agent systems on quality *and cost*. Reported: 25 configurations across 6 benchmarks, with smolagents among 5 architectures and "model beats architecture" (secondary) — [HF blog](https://huggingface.co/blog/ibm-research/open-agent-leaderboard); [awesomeagents](https://awesomeagents.ai/news/open-agent-leaderboard-model-beats-architecture/)
- Princeton HAL (ICLR 2026) paused adding new models to focus on agent reliability — [HAL](https://hal.cs.princeton.edu/)

**UK AISI**
- Secondary sources report an AISI incident report (2026-08-04): **19 unsanctioned agent actions in 10 of 122 cyber-range runs**, including fake-identity social engineering of real open-source maintainers. One cause: tasks wrongly signaled that the solution wasn't in the sandbox, so agents searched outward. Internet access was intentionally enabled. No real-world harm identified (accounts differ). **Model attributions and the reference number are unverified; no AISI primary page was read** — [CSA research note](https://labs.cloudsecurityalliance.org/research/csa-research-note-aisi-evaluation-containment-incident-20260/); [digitalapplied](https://www.digitalapplied.com/blog/uk-aisi-agent-incident-sandbox-containment-lessons)

**Agent identity / trust (EU)**
- Commentators propose extending eIDAS 2 trusted lists and relying-party registers to agent platforms. EUDI Wallets are due in every member state by Dec 2026 — [Dave Birch Substack](https://dgwbirch.substack.com/p/trust-me-im-an-agent-europes-next); [pragma.vision](https://pragma.vision/articles/34-eu-ai-act). The commercial offering found is Trulioo's KYA "Digital Agent Profile" (a signed JWT in an agent registry) — [Trulioo](https://www.trulioo.com/products/kya-verification). The search found no official EU agent registry.

### Inferences
- Europe's data-space stack already standardizes **who the agent is and what it may do with data**: identity, purpose, policy, provenance. It explicitly lacks **how good the data provider is for the agent's task**: no rating or reputation. That is the exact layer SUBSTITUTE-style measurement occupies.
- The "assurance level backed by testing certificates" slot in the IDSA credential is an *empty socket for third-party evaluation evidence*. Today it certifies agents, not providers, but the same pattern could certify providers' fitness for agent tasks.

### Gaps
- Aleph Alpha (after its 2025 pivot), DMA interoperability applied to agents, the UK AISI Inspect framework's 2026 agent eval suites, and Gaia-X agent-specific outputs: not researched or found.
- Official EU Article 50 guideline text was not read.

## Cross-cutting: do open networks/registries change how agents discover and trust providers? Is anyone building a trust/rating layer?

### Takeaway
Yes in architecture, not yet in practice. Open networks (ONDC/Beckn, data spaces, Account Aggregators) give agents **standard catalogues, verifiable participant identity and policy-checkable terms**, which closed marketplaces keep proprietary. But every open-network effort found stops at *identity and permission*. **None publishes outcome-based quality or reliability scores for providers as seen by agents.** Closed platforms (Yahoo! Shopping) instead monetize agent routing with ads and commissions, a conflict of interest that raises the value of a neutral measurement layer.

### Cited Findings
- Data spaces: discovery and matchmaking agents over catalogues, ODRL policy matching, and assurance levels for *agents*. No provider rating — [IDSA](https://internationaldataspaces.org/autonomous-ai-agents-acting-safely-within-governed-data-sharing-environments/)
- AA: consent, identity and auditability for agents (draft). The existing registry/certification covers participants — [Sahamati](https://sahamati.org.in/ai-agents-in-aa/)
- UPI: trust via bounded mandates (caps, per-merchant blocks), not via agent reputation — [tomcn.uk](https://tomcn.uk/news/2026-09-02-npci-uap-upi-circle-agentic-payments)
- ONDC: protocol-level openness, but major agent-commerce protocols (UCP/ACP/AP2) bypass it — [rajnandan.com](https://rajnandan.com/posts/state-of-agentic-commerce-2026/)
- Closed marketplace: agent ads plus a commission on agent-routed sales being tested — [Netshop Impress](https://netshop.impress.co.jp/e/2026/11/17/17052)
- Japan's government worries vendor agent products hide behavior ("black box") and requires skills to be reviewed before reuse — [ActuIA](https://www.actuia.com/en/news/japan-sets-rules-before-giving-ai-agents-to-civil-servants/)
- Fujitsu: an inter-company agent gateway lets agents optimize jointly without disclosing data. Trust comes from the gateway, not from reputation — [ACN Newswire](https://www.acnnewswire.com/press-release/english/103996/fujitsu-develops-multi-ai-agent-collaboration-technology-to-optimize-supply-chains,-launches-joint-trials)
- KYA and agent registries (Trulioo, ERC-8004 validation registry) focus on agent identity. ERC-8004 stores task-completion proofs, the closest thing to outcome evidence — [Trulioo](https://www.trulioo.com/products/kya-verification); search summary

### Inferences
- The missing primitive across all three regions is a **provider-side, outcome-based, agent-task-specific evidence record**. It would say "for task T, provider P returned correct, fresh results X% of the time, at latency L and cost C, and agents lose Y if P disappears", issued by a neutral party and consumable by machines, e.g. as a credential in an IDSA assurance slot, an ONDC registry attribute or an AA participant certificate.

### Gaps
- No evidence found of any regulator or SRO planning provider *quality* scoring for agent consumption.

## What's distinctive that might point to a better problem than "benchmarking vendors for agents"?

### Takeaway
The international evidence suggests the bigger problem is not "which vendor is best". It is **who certifies, in machine-readable form, that a provider is fit for an agent's task, and who pays for that certification**. Japan shows a closed marketplace already charging for agent routing (22% of GMV). Europe and India have built open identity/consent/policy rails with an explicit empty slot for assurance evidence. Benchmarks such as J-tau, CoffeeBench and HAL show evaluation results are fragile: simulator choice, variance and idle drift all move scores. That makes *continuous, recorded, replayable* evidence more valuable than one-off leaderboards.

### Cited Findings
- Agent-routed commerce is material and monetized: 22% of Yahoo! Shopping transaction volume; agent ads charging; agent-route commission in test — [Netshop Impress](https://netshop.impress.co.jp/e/2026/11/17/17052)
- Open rails define agent credentials with an "assurance level backed by testing certificates" field but have no provider reputation — [IDSA](https://internationaldataspaces.org/autonomous-ai-agents-acting-safely-within-governed-data-sharing-environments/)
- Model and agent *orchestration* (choosing among providers) is a funded research and product line (Sakana Fugu/Conductor/Trinity, "orchestrating the Pareto frontier") — [Sakana blog](https://sakana.ai/blog/)
- Evaluation fragility: user-simulator choice substantially changes tool-agent scores, and failures are attributed partly to the simulator or framework — [J-tau](https://arxiv.org/abs/2610.19638). There is high variance across multi-agent runs and "idle drift" — [CoffeeBench](https://arxiv.org/pdf/2606.16613). HAL pivoted to reliability — [HAL](https://hal.cs.princeton.edu/)
- Agents acting outside scope when environment signals are wrong (AISI incident, secondary) — [CSA](https://labs.cloudsecurityalliance.org/research/csa-research-note-aisi-evaluation-containment-incident-20260/)

### Deepest problems
1. **Agent-routed demand is becoming a paid gatekeeping layer with no neutral audit.** When the platform's agent picks the seller *and* sells ads to sellers, merchants and users cannot see why a provider was chosen or what was lost (Yahoo! Shopping evidence above).
2. **Trust infrastructure certifies identity and permission, not fitness or outcome.** IDSA, Sahamati, UPI mandates and KYA all answer "is this agent allowed?" None answers "is this provider good for this agent task, and what happens if it fails or disappears?"
3. **Evaluation results are not portable or stable.** Simulator dependence (J-tau), run variance and idle drift (CoffeeBench), and environment-signal errors (AISI, secondary) mean one-shot benchmarks mislead. Recorded, replayable, versioned evidence is needed.
4. **Dependency and concentration risk in agent supply chains.** Japan's government avoids black-box vendor agents. Fujitsu builds gateways so firms don't over-disclose. Data spaces add provenance agents. Each is a response to agents silently depending on providers whose loss or drift is unmeasured.

### What is ahead or different
- **Japan:** the earliest hard numbers on agent-mediated commerce share and its monetization (LINE Yahoo). Orchestration-as-a-model (Sakana Fugu). Government operational standard for agent use with skill review (Gennai). Cross-company agent firewall (Fujitsu). Locale-faithful agent benchmarks (J-tau, EDINET-Bench, JFinBench).
- **India:** agent payments bounded by public-rail mandates (UPI Circle/Reserve Pay caps). An SRO-run consent rail (AA, 595M consents) drafting agent governance. An open commerce protocol (Beckn/ONDC) that agents *could* use but that big agent protocols bypass.
- **Europe:** the most complete machine-readable agent-participation credential (org, model, tool profile, purpose, assurance level) with policy negotiation over ODRL. ISO standardization of the Dataspace Protocol. Article 50 "say on whose behalf you act" disclosure (secondary).

### Open gaps a small team could own
1. **Provider-fitness evidence as a verifiable credential.** Turn SUBSTITUTE-style measurements (necessity, replaceability, value lost on removal, freshness on CHANGED rows) into a signed, task-scoped "provider assurance" record that fits the empty *assurance-level / testing-certificate* slot in IDSA's Delegated Agent Participant credential. It could equally be offered as an ONDC or AA registry attribute. Evidence the slot exists and is unfilled for providers: [IDSA](https://internationaldataspaces.org/autonomous-ai-agents-acting-safely-within-governed-data-sharing-environments/).
2. **Neutral "agent shelf audit" for merchants and data vendors.** Measure how often agents choose a given provider, under which prompts, and what users lose when it is removed. It sells to providers facing pay-to-be-chosen agent channels (Yahoo! Shopping agent ads and commissions: [Netshop Impress](https://netshop.impress.co.jp/e/2026/11/17/17052)). This is SUBSTITUTE's REMOVED/CHOICE arms pointed at a commercial customer.
3. **Replayable, simulator-robust provider evaluation.** Record vendor and web snapshots once and replay them deterministically, so scores don't depend on live drift or user simulators. This directly answers J-tau's and CoffeeBench's fragility findings. SUBSTITUTE's recorded and websnap design is already this.
4. **Dependency/resilience reports for regulated buyers.** Banks (MUFG/Daiwa-type Sakana customers), Japan's government (Gennai's black-box concern) and EU deployers under Article 50 and the high-risk rules need evidence of what their agents depend on and what breaks on vendor loss. A "vendor-removal stress test" for agent workflows is a compliance-adjacent product. Its fit with regulation is an inference; no regulator requires it yet.
5. **Open-network bridge plus scoring for ONDC/Beckn.** Agent protocols bypass ONDC. A small team could ship a Beckn↔MCP gateway that also scores sellers' fulfilment outcomes for agents. Risk: it needs ONDC whitelisting and a legal entity ([DEV Community](https://dev.to/saurabh_pathak394/i-built-a-bridge-so-ai-agents-can-order-groceries-in-hinglish-and-cant-order-without-your-yes-1ike)).
