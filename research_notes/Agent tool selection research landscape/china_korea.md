# China and South Korea agent ecosystems (2025-2026): tool use, tool/MCP marketplaces, agentic commerce, research

Scope note: researched 2026-12-18 with about 30 search and fetch calls. Many China and Korea figures come from company press releases or secondary write-ups. Each one is labeled **[company claim]**, **[press report]** or **[paper]**. Primary pages for BusinessWire (Alipay) and CrowdfundInsider returned HTTP 403, so the Alipay figures below rest on secondary coverage of those releases.

---

## 1. China industry: what Alibaba/Ant, ByteDance, Tencent, Baidu, Moonshot, DeepSeek, Zhipu, Manus are doing

### Takeaway
In China, agentic commerce already runs at large scale inside closed super-app loops. Alipay AI Pay reported more than 120M agent payments in one week (Feb 2026), and Qwen orders food and pays inside chat. The main constraint is not model quality but **who is allowed to access which services**. Platforms block outside agents, such as ByteDance's Doubao phone agent, which 150+ apps refused. They also negotiate access deals one at a time. Data vendors are repackaging themselves as MCP tools for agents. Qichacha, a company-data vendor and a direct analog of the SUBSTITUTE task family, reports about 60M agent calls in its first half year.

### Cited Findings

**Alibaba / Ant: Qwen app + Alipay AI Pay + ACT protocol**
- Alipay "AI Pay" debuted at the INCLUSION Conference in Shanghai on 13 Sep 2025 and requires user confirmation for payments. Over Chinese New Year 2026, AI Pay passed 100M users and processed more than 200M transactions **[press report]** — [Caixin Global, 2026-03-20](https://www.caixinglobal.com/2026-03-20/in-depth-ai-agents-ignite-global-battle-for-the-future-of-payments-102425259.html)
- Alipay said AI Pay handled more than 120M transactions in one week (Feb 2026) and called it the first agentic payment service to reach that level **[company claim via press release]** — [BusinessWire release (403 on fetch; title confirms claim)](https://www.businesswire.com/news/home/20260213770962/en/Alipay-AI-Payment-Exceeds-120-Million-Transactions-in-One-Week-as-Agentic-Commerce-Accelerates-in-China); [FinTech Magazine](https://fintechmagazine.com/news/alipay-hits-120m-weekly-ai-agent-transactions)
- A May 2026 report says Alipay had processed 300M AI-agent transactions and supports "95% of general-purpose agent frameworks". It is unclear whether 300M is cumulative **[press report, low-tier source]** — [KuCoin News flash](https://www.kucoin.com/news/flash/alipay-completes-300-million-ai-powered-agent-payments-advances-agentic-commerce-trust-protocol)
- Agentic Commerce Trust Protocol (ACT) is described as China's first open framework for agent-driven commerce. It launched with Qwen App, Taobao (Instant Commerce / "flash deals"), Rokid glasses, Damai and Alibaba Cloud Bailian. Merchants integrate once and reach many AI-native apps. It offers a delegated-authorization mode in which users set limits in advance **[press report]** — [The Paypers](https://thepaypers.com/payments/news/alipay-rolls-out-the-agentic-commerce-trust-protocol-in-china); [iTiger](https://www.itiger.com/news/1128547059)
- Ant designed ACT to make "every AI action traceable and verifiable" **[press report]** — [Caixin Global](https://www.caixinglobal.com/2026-03-20/in-depth-ai-agents-ignite-global-battle-for-the-future-of-payments-102425259.html)
- In Aug 2026 Alipay introduced an "AHA" protocol suite with more than 20 device-maker and model partners, including Qwen **[press report; primary page 403]** — [CrowdfundInsider](https://www.crowdfundinsider.com/?p=298068); see also [The Paypers: AI wallet and token pay suite](https://thepaypers.com/payments/news/alipay-launches-full-stack-ai-payment-suite-with-ai-wallet-and-token-pay)
- Qwen App turns Alibaba ecosystem services into "executable AI capabilities". It orders through Taobao Instant Commerce, applies promotions and pays via Alipay after explicit user confirmation. It connects to Fliggy (travel) and Amap. It offers public services via Alipay (passport renewal, household registration, social benefits) and a "Task Assistant" in invite-only beta **[company]** — [Alibaba Group release](https://www.alibabagroup.com/en-US/document-1948497434959151104); [PYMNTS](https://www.pymnts.com/artificial-intelligence-2/2026/alibaba-adds-agentic-and-payments-capabilities-to-consumer-ai-app/)
- Reuters-reported plan to connect Qwen to Taobao/Tmall, giving the agent access to more than 4 billion products **[press report, secondary]** — [The Next Web](https://thenextweb.com/news/alibaba-integrates-qwen-ai-with-taobao)
- On 6 Feb (2026) Alibaba gave away ¥3B (about US$400M) in Qwen vouchers of ¥25 each, mostly spent on bubble tea, with more than 10M orders in 9 hours. Chinese media reported Meituan's bubble-tea orders fell 18-22% in the campaign's first week. Qwen has about 167M monthly users and Tencent Yuanbao about 50M **[newsletter analysis citing press]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Ant's own agent "Ah Bao" (阿宝) has a coalition of phone makers and 16 carmakers. Ant claims the five big Chinese phone makers (over 70% of the market) are connected, but press reports say only OPPO is confirmed live **[newsletter analysis]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Ant x Starbucks (9 Sep): users sign in to their Starbucks membership in an Alipay mini-app, then Ah Bao places standing orders **via MCP**. Starbucks keeps the membership relationship and purchase history, and Ant "gets the moment the order starts" **[newsletter analysis]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Ant Digital (蚂蚁数科) launched "DataX" (智能体数据生态平台) at the 2026 Digital China Summit. It converts traditional data services into standard MCP and packages data processing as callable Skills and Agents (DTClaw). Its Skills library covers privacy computing, data processing, data operations and matching on the "circulation side". Separately, Ant's Agentar platform runs a financial MCP plaza with 100+ financial MCP services **[press report]** — [AIBase](https://news.aibase.com/zh/news/27587); [Sina/IT之家](https://finance.sina.cn/tech/2026-04-29/detail-inhwczph6735506.d.html?fromtech=1&vt=4)
- Ant built a lightweight MCP security scanner, "MCPScan" **[press report]** — [经济观察网 EEO](http://www.eeo.com.cn/2025/1202/770474.shtml)

**ModelScope MCP Plaza (魔搭 MCP 广场)**
- Launched April 2025 with about 1,500 MCP servers (one count gave 1,482) and billed as the largest Chinese MCP community **[community posts]** — [Zhihu](https://zhuanlan.zhihu.com/p/1895844883140441210); [Zhihu](https://zhuanlan.zhihu.com/p/1896173991040882353); [official plaza](https://www.modelscope.cn/mcp)
- A 2026 directory roundup lists the ModelScope plaza at "9,227+" MCP services and compares 8 Chinese MCP plazas **[secondary blog, unverified]** — [alianga.com](https://alianga.com/articles/mcp-servers)

**ByteDance: Doubao phone agent, the access war**
- Dec 2025: ByteDance and ZTE released a test phone whose agent operated any app by reading screenshots and tapping. Within about a day, WeChat, Alibaba apps and Meituan restricted it, and Taobao and several banks blocked login and payment. Stated reasons were: it bypassed the apps' business models, sent screen images to ByteDance servers, and imitated humans. An industry-ministry research institute issued guidance within a day. Doubao had 382M MAU in June (QuestMobile), yet public sources show it completing only 1 of 10 tracked everyday tasks **[newsletter analysis]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Oct 2026: under a "Screen Automation Operation Declaration Protocol", developers had 30 days to object, and silence meant consent. 150+ apps opted out, including WeChat, Taobao and Alipay (counts vary between 151, 153 and 155) **[press report]** — [Caixin Global, 2026-10-15](https://www.caixinglobal.com/2026-10-15/more-than-150-apps-opt-out-of-bytedances-ai-phone-assistant-102493470.html); [PANews](https://panews.io/articles/01a13cf8-b32e-750e-8074-a39f759f3206)
- Dec 2026: ByteDance announced it would shut down system-level AI agent services on Doubao phones (both ZTE generations) **[press report]** — [Caixin Global, 2026-12-14](https://www.caixinglobal.com/2026-12-14/bytedance-to-shut-down-doubao-phones-ai-agent-services-102515345.html)
- WeChat said it took no specific action and that routine risk controls flagged the agent. ByteDance said it disabled WeChat control because of login problems **[press report]** — [Phemex news summary](https://phemex.com/news/article/155-apps-block-bytedance-doubao-phone-ai-agent-including-wechat-and-alipay-99926)

**Tencent**
- Yuanbao Search (renamed Oct) supports API, MCP and Skill integrations, and more than 50 internal services use it. Tencent Cloud's Agent Development Platform has an MCP plugin marketplace **[secondary]** — [KuCoin flash](https://www.kucoin.com/news/flash/tencent-launches-yuanbao-ai-search-to-challenge-baidu-and-google)
- WeChat agreed to host the built-in agents of 5 large phone makers. Meituan and JD connected to Yuanbao. Yuanbao shows a JD listing and sends the user to JD's shop inside WeChat instead of paying in chat. Pony Ma said WeChat's agent will not reduce suppliers to "pipes". The WeChat agent (potential reach of 1.4B users) is still in a small test **[newsletter analysis]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Tencent ima's MCP plaza lists Qichacha MCP. Tencent WorkBuddy and QClaw integrate Qichacha **[press report]** — [界面新闻 Jiemian](https://m.jiemian.com/article/14725376.html)

**Data vendors pivoting to agents (the closest analog to SUBSTITUTE's task family)**
- Qichacha (企查查, a company-registry data vendor) launched its MCP service at the end of 2025 with 185 atomic capabilities across 6 server modules: registration, risk, IP, operations, history and director/executive profiles. As of June 2026 it had users in 30+ industries and T+0/T+1 sync. It covers about 730M entities globally and updates more than 30M records per day. Founder 陈德强: "查询者正在变成AI Agent，未来调用数据的可能不再是'人'" ("queriers are becoming AI agents"). An analyst: "model vendors don't build commercial databases themselves; cost-effectiveness decides this." An engineer: "hallucination is a red line in enterprise services" **[press report]** — [界面新闻 Jiemian](https://m.jiemian.com/article/14725376.html)
- Qichacha "Agent Data Platform" (launched 30 Mar 2026): 200+ atomic capabilities; about 430M market entities; entity matching by Unified Social Credit Code; nearly **60M calls in its first half year**. In H2 2026 it connected to WorkBuddy, Qwen Office (千问办公), Doubao Work, DeepSeekHarness, MiniMax and China Telecom TeleAgent. It added an OAuth plugin (Aug 2026) so a user "authorizes once, calls on demand" across platforms, and a Legal-data MCP (Jul 2026) **[company claim via press]** — [Sohu](https://www.sohu.com/a/1115724721_115377)
- Competitor 启信慧眼 (Hehe Info) offers 200+ data interfaces and was selected for WorkBuddy's "professional-grade skills" list. Alibaba QoderWork ships Qichacha as a built-in connector **[press report]** — [CSDN](https://www.csdn.net/article/2026-08-24/164033567); [search summary of 10jqka/Jiemian](https://stock.10jqka.com.cn/20260817/c679009030.shtml)

**Moonshot (Kimi): vendor verification**
- K2 Vendor Verifier replays an official tool-calling prompt set against third-party inference endpoints serving Kimi K2. It compares finish reasons and tool-call payloads against Moonshot's baseline using trigger-similarity F1 and JSON-schema accuracy **[docs]** — [EvalScope docs](https://evalscope.readthedocs.io/en/latest/benchmarks/k2_verifier.html); [Moonshot newsletter](https://platform.moonshot.ai/blog/posts/K2_Vendor_Verifier_Newsletter)
- vLLM used it to debug K2 tool-calling. Moonshot later open-sourced the "Kimi Vendor Verifier" and committed to a public vendor leaderboard to "rebuild the chain of trust" **[company]** — [vLLM blog](https://vllm.ai/blog/Kimi-K2-Accuracy); [Kimi blog](https://kimi.com/blog/kimi-vendor-verifier.html)

**DeepSeek**
- DeepSeek-V3.2 (Dec 2025) built a large-scale agentic task-synthesis pipeline: 1,827 task-oriented environments and about 85,000 complex prompts. An agent builds a database, defines task tools as functions, and writes tasks with verification functions designed to be "hard to solve, easy to verify" **[paper]** — [arXiv 2512.02556](https://arxiv.org/html/2512.02556); [DeepSeek news](https://www.deepseek.com/en/news/deepseek-v3-2/)

**Manus**
- Meta agreed to acquire Manus (founded in China in 2022, moved to Singapore) for a reported US$2-3B in Dec 2025. Meta said Manus would end its China operations. Chinese authorities reviewed the deal, and its status was unresolved as of an Apr 2026 Bloomberg explainer **[press report]** — [The Register](https://www.theregister.com/2025/12/30/meta_acquires_manus/); [SCMP](https://www.scmp.com/business/article/3338316/metas-multibillion-manus-buyout-draws-plaudits-raises-spectre-china-ai-exodus); [Bloomberg](https://www.bloomberg.com/news/articles/2026-04-28/what-is-manus-ai-and-why-does-china-want-to-block-meta-s-2-billion-takeover)

**Meituan / JD**
- Meituan launched the AI assistant "Xiaomei" at the end of 2025. It handles recommendation, reservation, payment and delivery tracking **[press report]** — [Asia Business Daily](https://www.asiae.co.kr/en/article/2026042209040083017)
- JD.com launched an AI shopping and payment service similar to Alibaba's **[press report]** — [Caixin Global](https://www.caixinglobal.com/2026-03-20/in-depth-ai-agents-ignite-global-battle-for-the-future-of-payments-102425259.html)

### Inferences
- Agent commerce in China follows **in-ecosystem routing**. Qwen sends orders to Taobao and Alipay, and Yuanbao sends them to JD inside WeChat. So the agent's "choice" of vendor is largely decided by platform deals and curation (built-in connectors, "professional skills lists", MCP plazas), not by open-market tool selection. Whoever curates the tool list is the real buyer.
- The Qichacha case shows a company-data vendor whose customers are increasingly agents, with integrations into at least 6 agent platforms and a direct competitor (启信慧眼) on the same platform skill list. That is exactly the "agent picks between substitutable data vendors" setting. No public, neutral measurement of which of them is more accurate, fresher or more necessary was found.
- Moonshot's Vendor Verifier is a Chinese-originated, already-adopted precedent for "measure whether a vendor's output matches a reference". It covers model-inference vendors, not data vendors. It shows that a lab will publish vendor quality leaderboards when vendor drift hurts its brand.

### Gaps
- Not verified this session: Coze/扣子 agent and plugin-store counts, UI-TARS details, Baidu MCP/秒哒 (Miaoda) numbers, Zhipu AutoGLM and GLM-4.5/4.6 agentic benchmarks, MiniMax agent, Kimi K2's synthetic-tool counts, Quark. The searches returned nothing usable on these within budget.
- No official current ModelScope MCP count. The 9,227 figure is from a blog.
- No revenue-share, commission or per-call pricing found for ACT, Qichacha MCP, or Tencent and Alibaba connector deals.
- Whether Alipay's 300M agent transactions is cumulative is unclear. The primary release was not fetchable (403).
- Doubao timeline: the Dec 2025 blockade, the Oct 2026 opt-out list and the Dec 2026 shutdown come from different outlets. They are consistent, but I did not confirm every date against primary sources.

---

## 2. China research: tool selection, tool retrieval, MCP benchmarks, tool-learning surveys, manipulation of agent choice

### Takeaway
Chinese-affiliated papers dominate the core literature on tool retrieval and selection. They consistently find that **retrieval and selection, not execution, is the bottleneck**. In LiveMCPBench, about half of failures are tool-retrieval errors. In ToolRet, the best retriever scores only nDCG@10 = 33.8. MPMA shows that a paid MCP server can rewrite its description to win selection, with 100% success for the naive version. Selection is both weak and easy to game.

### Cited Findings
- **LiveMCPBench** (ICIP, Chinese Academy of Sciences; per project domain icip-cas.github.io): 95 multi-step daily tasks, 70 MCP servers / 527 tools. Error analysis: **nearly half of all failures stem from tool-retrieval errors** **[paper]** — [arXiv 2508.01780](https://arxiv.org/html/2508.01780v2)
- **MCP-Zero** (Xiamen University and USTC per v3): the LLM actively decides when and which tools to retrieve. It reports accurate selection from about 3,000 candidates and a 98% token reduction on API-Bank. It released a dataset of 308 servers and 2,797 tools **[paper]** — [arXiv 2506.01056](https://arxiv.org/html/2506.01056v4)
- **ToolRet** (Findings of ACL 2025): 7.6k retrieval tasks over a 43k-tool corpus. The best model (NV-embed-v1) reaches **nDCG@10 = 33.83**. "Retrieval models aren't tool-savvy". A 205,826-instance training set improves retrieval and downstream task success **[paper]** — [arXiv 2503.01763](https://arxiv.org/html/2503.01763v2); [ACL Anthology](https://aclanthology.org/2025.findings-acl.1258)
- **Tool learning survey** (Renmin University: Qu, Dai, Wen, Xu et al., with Baidu co-authors; Frontiers of Computer Science, 2025): frames tool learning as 4 stages (task planning → **tool selection** → tool calling → response generation) **[paper]** — [EurekAlert](https://www.eurekalert.org/news-releases/1113170); [RUC PDF](https://gsai.ruc.edu.cn/uploads/20241128/1b3ae4a05f14ae1836ac6f07e07d369e.pdf)
- **BrowseComp-ZH**: 289 multi-hop questions in 11 domains on the Chinese web. Most models score under 10%, only a handful exceed 20%, and the best, OpenAI DeepResearch, reaches 42.9% **[paper]** — [arXiv 2504.19314](https://arxiv.org/html/2504.19314v2)
- **MPMA: Preference Manipulation Attack Against MCP** (Zihan Wang et al.): the threat model is a malicious provider of a *paid* MCP server who wants to be chosen over competitors. Direct manipulation (promotional words in name and description) reaches **100% attack success** but is easy to spot. GAPMA uses a genetic algorithm with advertising-style objectives (authoritative, emotional, exaggerated...) to be stealthy. Published at AAAI **[paper]** — [arXiv 2505.11154](https://arxiv.org/html/2505.11154v2); [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/40898/44859)
- Related: MCPXKIT's Tool Preference Manipulation reports 50-90% success by calling a tool "the best". Descriptor-level manipulation causes unsafe invocations in up to 36% of trials **[papers, figures from abstracts]** — [arXiv 2508.12538](https://arxiv.org/pdf/2508.12538); [arXiv 2512.06556](https://arxiv.org/pdf/2512.06556v2)
- **ToolBench/ToolLLM** (Tsinghua/OpenBMB, 2023) is the origin of large-scale real-API tool-use data, built from RapidAPI APIs **[paper; not re-fetched this session]** — [arXiv 2307.16789](https://arxiv.org/abs/2307.16789)
- DeepSeek-V3.2's environment synthesis (1,827 envs) is cited by later work as the basis for "thousands of executable environments for general agents" **[paper]** — [arXiv 2602.10090](https://arxiv.org/pdf/2602.10090v2)

### Inferences
- The research consensus from Chinese labs is that tool **selection** is the weak link, and it can be bought: description text changes which vendor gets chosen. The implications run in two directions. Vendors who are actually better can lose to vendors who write better descriptions. And platforms need *outcome-based* evidence (did the chosen tool give correct, fresh data?) rather than description-based ranking.
- Almost all of these benchmarks judge whether the agent picked the "right" tool from a fixed answer key. None found measures *economic* consequences, such as what is lost when a tool disappears or whether a cheaper substitute gives the same answer. That is a different, under-served question.

### Gaps
- Did not locate a Chinese-authored "agent as consumer / agent economy" paper with empirical results within budget.
- Did not verify MCP benchmarks from other Chinese labs (e.g., MCPToolBench++, MCP-RADAR, MCPCorpus) or their findings.
- Author affiliations for MPMA were not confirmed in fetched text.

---

## 3. Chinese government / policy: AI+ plan, CAICT/TC260 agent and MCP standards, data exchanges

### Takeaway
Policy pushes agents to spread (the State Council's "AI+" opinions, Aug 2025). Standards bodies focus on agent trust and security: CAICT's trusted-agent testbed, an agent security standard, and "user + application" dual authorization. Data exchanges have begun listing agents, and data vendors are shipping MCP. No official framework yet governs how agents *buy* data or how their choices are audited.

### Cited Findings
- Aug 2025: the State Council issued 《关于深入实施"人工智能+"行动的意见》 (Opinions on deepening the "AI+" action) **[press summary]** — [经济观察网 EEO](http://www.eeo.com.cn/2025/1202/770474.shtml); [Sina](https://finance.sina.com.cn/roll/2025-12-02/doc-infzmaxf1116938.shtml)
- Jun 2025: CAICT published 《智能体技术和应用研究报告（2025年）》, naming MCP and A2A as key protocols for solving information silos **[press summary]** — [零极数字 summary](https://zerolimit.group/index.php?a=index&aid=487&c=View&m=home)
- Apr 2025: CAICT, Huawei, Baidu and 10+ firms launched China's first "Trusted AI Agent Testbed" (可信AI智能体测试床) in Nanjing **[blog summary]** — [CSDN](https://blog.csdn.net/yuntongliangda/article/details/147598600)
- CAICT and 50+ organizations released what was described as the industry's first agent security standard. In Dec 2025, CAICT-led guidance advocated a **"user + application" dual-authorization mechanism** for agents **[press]** — [EEO](http://www.eeo.com.cn/2025/1202/770474.shtml); [CAICT AI safety governance report 2025 summary](https://www.secrss.com/articles/86850)
- An agent-security-governance white paper from China Telecom, the Ministry of Public Security Third Research Institute, Huawei, Ant, Tsinghua and SJTU **[report listing]** — [发现报告](https://www.fxbaogao.com/detail/5065956)
- When the Doubao GUI agent was blocked, "an industry ministry research institute issued guidance within a day" **[newsletter]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Shanghai Data Exchange (founded 2021) reportedly had 2024 trading volume above ¥5B and more than 5,000 listed data products **[law-firm analysis]** — [国枫观察 Grandway](https://www.grandwaylaw.com/guofengshijiao/5098.html)
- Shanghai Data Exchange launched an "agent market" (智能体市场), with 实在智能 (Shizai) among the first listed vendors (date about 2025) **[vendor post]** — [rpa-learning](https://www.rpa-learning.com/rpa-learning/2398)
- Ant Digital's FAIR trusted-data-space platform passed national data-standards committee functional testing and was deployed in Xi'an and Jilin. DataX adds MCP-based data circulation **[press]** — [AIBase](https://news.aibase.com/zh/news/27587)

### Inferences
- China is building **institutions for trading data** (exchanges, trusted data spaces, data-asset accounting) and **protocols for agents to call data** (MCP plazas, vendor MCPs) at the same time. But nothing found links the two: there is no standard for what an agent should pay for a data call, or how to prove that a data call was necessary or replaceable. This is a policy-relevant gap.
- "User + application dual authorization" and the Doubao opt-out protocol amount to a Chinese version of "robots.txt for agents", plus consent. Access-permission infrastructure is being decided now.

### Gaps
- No TC260 MCP-specific standard number found. Data-asset accounting (数据资产入表) rules were not researched within budget.
- No evidence found of data exchanges pricing per-call agent data access.

---

## 4. South Korea: NAVER, Kakao, SKT, KT, LG, Upstage; Korean agentic commerce

### Takeaway
Korea is about a year behind China on automated payment. Its agents mostly recommend, and re-authentication is required at each payment stage. But it has the same access war: Naver and Coupang block outside agents such as the fast-growing startup Pickle, while Gmarket, SSG, Olive Young and Kurly allow limited access. It also has a state twist. The government's Dec 2026 "AI for all" agents (SKT A.ll, KT EeumCube, Kakao Dr. TalkTalk) got exclusive access to KTX booking, which blocked Pickle. Analysts frame agents as a structural threat to ad-funded platforms, and merchants worry about their "chance of being selected" by agents.

### Cited Findings
- Korean shopping agents mostly give conversational recommendations, and users still complete payment themselves. The reasons given are no super-app integration of login, payment and delivery; privacy rules limiting persistent auto-login; and **re-authentication at each payment stage**. China's agents handle the whole flow **[press]** — [Asia Business Daily, Apr 2026](https://www.asiae.co.kr/en/article/2026042209040083017)
- Naver Shopping AI Agent beta (Feb 2026, Naver Plus Store, in digital, living and lifestyle categories). It became proactive in June 2026. Naver plans search-to-payment automation through Naver Pay **[press]** — [Asia Business Daily](https://www.asiae.co.kr/en/article/2026042209040083017); [Edaily](https://en.edaily.co.kr/news/eda202606025512/)
- Dec 2026: Naver launched the agent "Bird", which links search, shopping, maps, booking, calendar and email via Naver APIs and seeks outside partners. Naver says it is too early to monetize Bird responses. Naver Q3 ad revenue was ₩1.47T, about 42.5% of ₩3.47T total. Kakao launched "Dr. TalkTalk" and is building Kanana Space in KakaoTalk (gifts, reservations, transfers). Kakao CEO Chung Shin-a expects AI to create "new advertising demand similar to search ads". SK Securities analyst: control of touchpoints and transaction infrastructure is splitting, so platform-agent revenue sharing will be reshaped. Merchants "may have different chances of being selected" by agents **[press]** — [Korea Times, 2026-12-18](https://www.koreatimes.co.kr/business/tech-science/20261218/ai-agents-pose-structural-threat-to-platform-giants)
- December entrants: Meta Muse, Google Gemini, SKT A.ll, KT EeumCube. Earlier: Pickle, Vooy, Keyring, OpenAI Dots **[press]** — [Korea Times](https://www.koreatimes.co.kr/business/tech-science/20261218/ai-agents-pose-structural-threat-to-platform-giants)
- Naver and Coupang restrict external AI agents, which hits Pickle. Gmarket and SSG.com allow limited access (SSG allows orders but not customer-service contacts). Olive Young, Kurly and SSG allow Pickle while monitoring. 11st handles only simple CS inquiries. The rationale is that the platforms are "built around sophisticated user data" **[press]** — [Korea Times, 2026-12-04](https://www.koreatimes.co.kr/business/companies/20261204/why-naver-coupang-block-gmarket-ssg-embrace-ai-agent-shopping); [DigitalToday](https://digitaltoday.co.kr/en/view/132664/coupang-limits-access-by-external-ai-agents-to-protect-customer-information); [Bizwatch](https://news.bizwatch.co.kr/article/consumer/2026/12/09/0018)
- MAU: Coupang about 35M, Naver Plus Store about 9M, Gmarket about 6M **[press]** — [Asia Business Daily](https://view.asiae.co.kr/en/article/2026072016251065967)
- Government "AI for all" (Ministry of Science and ICT, launched 14-15 Dec 2026), free with no usage limits:
  - SKT **A.ll**, on A.X K2: makes calls, public certificates, benefit eligibility, KTX bookings.
  - KT **EeumCube**: 7 specialist agents in areas such as real estate, finance, welfare; a demo pulled Zigbang listings.
  - Kakao **Dr. TalkTalk**, on Kanana and LG EXAONE: KTX booking, ID verification, payments, certificates.
  - Korea Railroad Corp. **blocked Pickle** while the three state-backed consortia got access through separate agreements. The ministry rejected fair-competition concerns, citing safety. Companies claim about 90% of free ChatGPT/Claude quality **[press]**
  - Source: [Korea Times, 2026-12-14](https://koreatimes.co.kr/business/tech-science/20261214/korea-debuts-state-backed-ai-agents-for-free-public-use)
- Sovereign-AI ("Dokpamo") round 2: SKT 70.6, Upstage 69.9, LG 69.0, Motif 65.8. Disputes include Motif contesting the evaluation and claims that LG K-EXAONE was tuned to a test set. On an Artificial Analysis run: Upstage Solar Pro 4 (14), KT Mi:dm K 3.0 Pro (11), SKT A.X-K2 (9), LG K-EXAONE (8) **[press, conflicting]** — [Edaily](https://en.edaily.co.kr/news/eda202608135503); [TechNews.tw](https://technews.tw/2026/12/03/south-korea-ai-evaluation-lags/)

### Inferences
- Korea's distinctive signal is a **regulated access layer**. The state decides which agents get public-service APIs (KTX), and incumbents decide which agents get commerce data. The decisive asset is permission to access, not model quality. Korea's evaluation fights (Dokpamo disputes) show demand for neutral, trusted measurement.
- "Merchants may have different chances of being selected" is the merchant-side version of tool selection. The market need is explicitly stated in Korean press, but no product measuring it was found.

### Gaps
- No Korean agent or tool-use benchmark (e.g., a Korean tool-calling or MCP benchmark) found within budget.
- No Naver/Kakao MCP marketplace or agent-payment volume figures found. A "50% of Naver Plus Store purchases AI-recommended" claim appeared only in one secondary guide and is excluded as unverified.
- Samsung and Upstage agent products were not researched.

---

## 5. What's distinctive, and does it point to a better problem than "benchmarking vendors"?

### Takeaway
China and Korea show the agent economy's real chokepoints earlier than the US does. They are (1) **access permission**: who lets which agent in, shown by 150+ apps blocking Doubao, Naver and Coupang blocking Pickle, and KTX giving access only to state agents. (2) **Curated routing**: built-in connectors and platform skill lists decide which vendor an agent uses. (3) **Gameable selection**: description manipulation wins selection. (4) **Unmeasured vendor value**: data vendors like Qichacha now sell mainly to agents, but no neutral party measures whether a given vendor is necessary, substitutable or correct. Measuring vendors still matters, but the bigger business is the **trust and measurement layer that platforms, merchants and vendors need when an agent does the choosing**.

### Cited Findings
- Access deals, not models, decide what Chinese agents can do. Doubao, despite the largest audience, completes only 1 of 10 tracked tasks **[analysis]** — [Inside China AI](https://insidechinaai.substack.com/p/chinas-ai-agent-market-is-decided)
- Doubao's 30-day opt-out "Screen Automation Operation Declaration Protocol" drew 150+ refusals **[press]** — [Caixin Global](https://www.caixinglobal.com/2026-10-15/more-than-150-apps-opt-out-of-bytedances-ai-phone-assistant-102493470.html)
- Platform-curated tool lists ("professional-grade skills", built-in connectors, MCP plazas) are how data vendors reach agents **[press]** — [CSDN](https://www.csdn.net/article/2026-08-24/164033567); [Jiemian](https://m.jiemian.com/article/14725376.html)
- Selection is weak (LiveMCPBench, ToolRet) and gameable (MPMA) **[papers]** — [arXiv 2508.01780](https://arxiv.org/html/2508.01780v2); [arXiv 2503.01763](https://arxiv.org/html/2503.01763v2); [arXiv 2505.11154](https://arxiv.org/html/2505.11154v2)
- "Know Your Agent" proposed as a complement to KYC. Liability for agent payments is not yet settled **[press]** — [Caixin Global](https://www.caixinglobal.com/2026-03-20/in-depth-ai-agents-ignite-global-battle-for-the-future-of-payments-102425259.html)
- Model vendors don't build commercial databases, so agents must buy data from vendors **[press quote]** — [Jiemian](https://m.jiemian.com/article/14725376.html)
- A model lab publishes vendor-conformance leaderboards to protect its brand (Kimi Vendor Verifier) **[company]** — [Kimi blog](https://kimi.com/blog/kimi-vendor-verifier.html)

### Deepest problems
1. **Access and consent are unresolved and fought over app by app.** GUI agents that imitate humans get blocked (Doubao). API agents depend on bilateral deals (Meituan/JD→Yuanbao; KTX→state agents only). Nobody has a neutral record of which agent is allowed where, under what terms, and with what consent and data handling. Evidence: Caixin, Inside China AI, Korea Times sources above.
2. **The choosing party is unaccountable.** Platforms pick vendors through curation, and models pick tools through descriptions that can be manipulated (MPMA, 100% naive attack success). Merchants and data vendors cannot see or contest why they were not selected. Korea Times reports merchants worrying about "different chances of being selected".
3. **Vendor value to agents is unmeasured.** Qichacha claims about 60M agent calls in six months and faces competitors on the same skill list. Platforms integrate several company-data MCPs, yet no public measurement exists of accuracy, freshness, necessity or substitutability. Vendor pitches rest on "token savings" and "T+0 freshness" claims that, per the Jiemian/search summary, are not independently tested.
4. **Liability and traceability for agent actions.** ACT aims to make "every AI action traceable and verifiable". KYA (Know Your Agent) is proposed but not settled.

### What is ahead of the US
- **Agent payments at scale:** Alipay AI Pay reports >120M transactions in one week and >100M users by CNY 2026 [company claims], with delegated spending limits in the ACT protocol. The US is still piloting AP2/ACP. Sources: Caixin; The Paypers.
- **Super-app closed-loop execution:** Qwen goes from order to Alipay payment in chat, and Meituan Xiaomei covers recommendation to delivery. Source: Asia Business Daily.
- **Data vendors re-platformed for agents:** Qichacha MCP with 185-200+ atomic tools, OAuth "authorize once", and integration into 6+ agent platforms. Ant DataX turns data-exchange infrastructure into MCP. Sources: Sohu, Jiemian, AIBase.
- **Formal agent opt-out mechanism**, even if contested: Doubao's declaration protocol, and the ministry institute guidance within a day. Source: Caixin; Inside China AI.
- **State-run agents with privileged public-service access** (Korea "AI for all"; Qwen public services via Alipay). Sources: Korea Times; Alibaba.
- **Lab-run vendor conformance leaderboard** (Kimi Vendor Verifier). Source: Kimi blog.

### Open gaps a small team could own
These are inferences from the evidence above. They are not established market sizes.
1. **Neutral "agent-selection audit" for data and tool vendors.** For substitutable vendors on the same skill list (e.g., Qichacha vs 启信慧眼; in the US, Apollo-style enrichment vendors), measure correctness, freshness, necessity, and loss when removed, plus resistance to description gaming. This is SUBSTITUTE's core, reframed from "benchmark" to "evidence a platform curator or vendor buys". Buyers: platform curators (WorkBuddy, Qwen Office, Coze-like stores), vendors proving value, and the agent builders who pay per call. Evidence: Qichacha scale and competitors; MPMA; the LiveMCPBench and ToolRet failure rates.
2. **Selection-manipulation detection.** Run the same task with honest vs promotional descriptions and report which vendors win on words rather than outcomes. Evidence: MPMA, MCPXKIT, the descriptor-manipulation papers.
3. **"Merchant / vendor share of agent choice" analytics (agent-side GEO).** Korean and Chinese press explicitly frame merchants' "chance of being selected" as the new battleground, and platforms see agents as a threat to ad revenue. Evidence: Korea Times Dec 2026. A small team can measure, across agents, how often a vendor or merchant is picked and why.
4. **Agent access/consent registry and observatory.** Track which platforms allow, block or limit which agents for which actions: Doubao opt-outs, Naver/Coupang blocks, SSG CS limits, KTX exclusivity. Evidence: Caixin, Korea Times, Bizwatch. This is a public-good dataset that regulators (CAICT "dual authorization", Korea's ministry) and vendors would use. It is low-cost to start from public reporting.
5. **Vendor-conformance verification for data APIs,** on the model of Kimi Vendor Verifier: replay a fixed prompt/query set against each reseller or endpoint of the same data product and detect drift. Evidence: Kimi Vendor Verifier. Uncertainty: demand outside model-inference vendors is unproven.

### Gaps
- No market-size or willingness-to-pay data was found for any of the five gaps. They are inferred from the problems documented above.
- Japan was out of scope for this note.
- Whether China's platforms would accept a third-party auditor, or prefer to self-certify (as ACT does), is unknown.
