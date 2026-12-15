# Weekly Industry Report · 2026-W49

_86 items kept across 16 sources · window 2026-11-23 → 2026-12-04_

## 🔥 30 秒 TL;DR

- **Meta 接近与 Google-Blackstone 合资公司 Crux 达成约 375 兆瓦 TPU 租赁协议**，五年合同总额预计数百亿美元，是巨头算力供应链向竞争对手芯片开放的最强信号之一。([The Information](https://www.theinformation.com/briefings/meta-said-near-deal-lease-tpus-google-blackstone-venture))
- **AWS 在 re:Invent 全面转向 agentic 计算**：用 AWS AI Factories 首次让 OpenAI、Anthropic 模型跑进客户私有数据中心，并发布自研 Trainium3SR 芯片与 Quick Docs/Sheets/Slides 生产力套件，直接对标 Google/Microsoft。([The Information](https://www.theinformation.com/briefings/aws-helps-openai-anthropic-models-run-private-data-centers), [The Information](https://www.theinformation.com/briefings/aws-unveils-new-trainium3-chip-boosts-ai-response-times), [The Information](https://www.theinformation.com/briefings/aws-launches-ai-docs-sheets-slides-products))
- **Cognition 以 $78B 估值完成超过 $30 亿新融资，ARR 从近 $900M 增至超过 $1.4B；同日 Baseten 也完成 $3B、$30B 估值**，AI coding/agent 的「decacorn」融资潮继续升温。([The Information](https://www.theinformation.com/briefings/cognition-raises-3-billion-78-billion-valuation), [Latent Space](https://latent.space/p/ainews-bots-drive-cognition-to-78b-baseten-at-30b-bots-are-hot/))
- **OpenAI 现金消耗今年将达 $45B、明年约 $40B，较年初预测高出 80%**，给 $1.25T 私有估值下的 IPO 增加难度；同时 OpenAI 正与 SB Energy 谈判部署约 300 兆瓦自研 Jalapeño 芯片。([The Information](https://www.theinformation.com/articles/openai-expects-cash-burn-surge-45-billion-year-forecasts), [The Information](https://www.theinformation.com/articles/openai-talks-put-jalapeno-ai-chips-sb-energy-data-center))
- **黄仁勋复职后正面迎战华盛顿**：两院就出口合规、Megaspeed 芯片流向轮番质询，Elizabeth Warren 已推动司法部作伪证调查，Nvidia 增补三位合规/安全高管并直接向黄仁勋汇报。([The Information](https://www.theinformation.com/articles/jensen-huangs-shifting-answers-leave-nvidias-export-compliance-doubt), [The Information](https://www.theinformation.com/briefings/sen-warren-says-nvidia-ceo-demonstrably-lied-congress-seeks-criminal-referral), [The Information](https://www.theinformation.com/briefings/nvidia-adds-three-compliance-security-roles-report-huang))

## ⚖️ 政策 & 地缘 / Policy & Geopolitics

**为什么本周值得看**: Nvidia 的华盛顿危机从企业治理蔓延到司法与供应链层面；同时中美在算力管控上进入「规则-规避-再收紧」的快速迭代，政策已成为 2026 年底 AI 行业最大的增量变量。

- [Jensen Huang’s Shifting Answers Leave Nvidia’s Export Compliance in Doubt](https://www.theinformation.com/articles/jensen-huangs-shifting-answers-leave-nvidias-export-compliance-doubt) — _The Information_ · Huang faced hours of Congressional grilling over how banned Nvidia chips reached Chinese firms with military ties; his answers on Nvidia’s knowledge of downstream customers were contradictory, and Sen. Warren now seeks a DOJ perjury referral. ([Warren referral](https://www.theinformation.com/briefings/sen-warren-says-nvidia-ceo-demonstrably-lied-congress-seeks-criminal-referral), [GC Teter hearing](https://www.theinformation.com/articles/nvidias-top-lawyer-day-washington))
- [191: 详解COINS和BIS算力新规：遏制中国前沿科技的三连招](https://podcast.latepost.com/191) — _晚点聊 LateTalk_ · 一个月内美国接连出台 COINS 细则和 BIS 算力新规：受限对华投资领域从 3 个扩至 6 个，要求东南亚等地数据中心自查对华高端算力，并收紧台积电代工审查；已有中国 AI 公司在融资中遇阻。
- [The Remote Access Rule Buys Six Months of Compute Lead](https://www.chinatalk.media/p/the-remote-access-rule-will-slow) — _ChinaTalk (Jordan Schneider)_ · BIS’s interim final rule on rental compute could significantly constrain Chinese labs’ access to overseas data centers in Southeast Asia, potentially buying the U.S. roughly six months of compute lead—if Commerce actually enforces it.
- [Google’s Gemini Becomes Hottest Distillation Target in China After Rivals Crack Down](https://www.theinformation.com/articles/googles-gemini-becomes-hottest-distillation-target-china-rivals-crack) — _The Information_ · After OpenAI and Anthropic cracked down on distillation, Chinese AI developers shifted to Gemini 4 Carbon/Neon; Google DeepMind is banning suspicious accounts and preparing further anti-distillation measures.
- [Nvidia’s Desktop Chips Become China’s Fallback for AI Training](https://www.theinformation.com/articles/nvidias-desktop-chips-become-chinas-fallback-ai-training) — _The Information_ · ByteDance and other Chinese firms are connecting large numbers of Nvidia desktop chips to train models as more routes to advanced accelerators close.
- [Jensen Returns](https://www.chinatalk.media/p/jensen-returns) — _ChinaTalk (Jordan Schneider)_ · The board unanimously reinstated Jensen Huang after Trump pushed it, and Commerce put Megaspeed on the Entity List; [Zvi](https://thezvi.substack.com/p/jensen-huang-reinstated-as-nvidia) noted Nvidia added over $3T in market value that day.
- [China Imposes Export Controls on Advanced Robots](https://www.theinformation.com/briefings/china-imposes-export-controls-advanced-robots) — _The Information_ · China restricted exports of high-performance legged robots with potential military use, a reciprocal dual-use controls move as U.S.-China AI tech tension escalates.

## 🤝 商业大事件 / Major Deals & Strategy

**为什么本周值得看**: 云厂商和模型公司都在重配算力与数据资产：巨头采购开始跨芯片供应商，前沿实验室通过并购和定制芯片争取更可控的供给，而被索取数据的行业则开始筑墙。

- [Meta Said To Be Near Deal to Lease TPUs From Google-Blackstone Venture](https://www.theinformation.com/briefings/meta-said-near-deal-lease-tpus-google-blackstone-venture) — _The Information_ · Meta is reportedly leasing about 375 MW of Google TPUs from Crux AI, a Blackstone-backed joint venture, in a five-year deal expected to total tens of billions of dollars.
- [Unpacking the Mystery of Getting Chip Allocation From Nvidia](https://www.theinformation.com/articles/unpacking-mystery-getting-chip-allocation-nvidia) — _The Information_ · Jensen Huang reportedly manages Nvidia chip allocations to keep AI clouds from diversifying to AMD or Google TPUs—an increasingly important lever as a possible chip glut looms next year.
- [Exclusive: OpenAI Has Held Talks To Buy AI Agent Startup Cowboy Labs](https://www.theinformation.com/briefings/exclusive-openai-held-talks-buy-ai-agent-startup-cowboy-labs) — _The Information_ · OpenAI has discussed acquiring Cowboy Labs, a marketplace for buying and selling AI agents, which could give it a distribution/transaction layer in the agent economy.
- [OpenAI in Talks to Put Its ‘Jalapeño’ AI Chips in SB Energy Data Center](https://www.theinformation.com/articles/openai-talks-put-jalapeno-ai-chips-sb-energy-data-center) — _The Information_ · OpenAI is negotiating to place about 300 MW of its custom Jalapeño chips in a SoftBank-backed SB Energy data center, with SB Energy seeking billions in debt financing.
- [The Everything Store Now Sells Annapurna Silicon](https://newsletter.semianalysis.com/p/the-everything-store-now-sells-annapurna) — _SemiAnalysis (Dylan Patel)_ · Amazon’s Trainium3 is now on InferenceX with superior performance-per-dollar against GB300, validating Annapurna’s custom-silicon strategy and positioning AWS as a serious alternative to Nvidia-based training/inference.
- [Anthropic Wants Drug Data. Biotechs Don’t Want to Give It to Them.](https://www.theinformation.com/articles/anthropic-wants-drug-data-biotechs-want-give-them) / [Why Biotech and Banks Fear Handing Anthropic Their Data](https://www.theinformation.com/articles/biotech-banks-fear-handing-anthropic-data) — _The Information_ · Anthropic, along with OpenAI and Google DeepMind, is seeking to license proprietary drug-discovery and financial data, but biotechs and banks are resisting for fear of creating a powerful competitor.
- [Nvidia Collaborates with Longtime Chip Rival Cerebras](https://www.theinformation.com/briefings/nvidia-collaborates-longtime-chip-rival-cerebras) — _The Information_ · Nvidia will work with Cerebras so developers can use both companies’ chips simultaneously for coding, scientific, and financial AI workloads—another step in Nvidia’s push to partner with upstart silicon rivals.

## 📦 产品 & 平台动向 / Products & Platforms

**为什么本周值得看**: re:Invent 是本周产品主战场，AWS 的战略从卖模型转向卖「agentic computing」和私有化部署能力；同时 OpenAI、Anthropic、Apple、Claude 在个人助理和企业工作流上继续抢入口。

- [Bringing dots to more people in ChatGPT](https://openai.com/index/bringing-dots-to-more-people-in-chatgpt) — _OpenAI News_ · OpenAI’s proactive assistant Dots is now available with ChatGPT Plus worldwide, handling everyday tasks across users’ apps at work and home.
- [AWS Helps OpenAI and Anthropic Models Run in Private Data Centers](https://www.theinformation.com/briefings/aws-helps-openai-anthropic-models-run-private-data-centers) — _The Information_ · AWS AI Factories, launched at re:Invent, allows customers to process OpenAI and Anthropic model requests in private data centers for the first time; Anthropic also announced [Claude Managed Agents for Bedrock](https://claude.com/resources/articles/claude-managed-agents-for-amazon-bedrock) and on-premises Claude via AWS AI Factories.
- [AWS Unveils New Trainium3 Chip That Boosts AI Response Times](https://www.theinformation.com/briefings/aws-unveils-new-trainium3-chip-boosts-ai-response-times) — _The Information_ · AWS introduced Trainium3SR at re:Invent, a chip designed to speed up performance of AI applications running in the cloud.
- [AWS Launches AI Docs, Sheets and Slides Products](https://www.theinformation.com/briefings/aws-launches-ai-docs-sheets-slides-products) — _The Information_ · Amazon is taking aim at Google and Microsoft with AI-native Quick Docs, Quick Sheets, and Quick Slides built on AWS assistant Quick.
- [体验「小豆」一周：国内最好的 PA，依然不够「好用」｜AI 上新](http://www.geekpark.net/news/374701) — _极客公园_ · 豆包个人智能体「小豆」开启邀请制公测，支持抖音、飞书、钉钉、高德、企业微信等多端连接；但相比 Meta Muse 上线两个月 17.1% 的 30 日留存，个人助理的长期使用习惯仍未得到验证。
- [Apple Pays Publishers From a Revenue Pool to Improve its Siri AI News Answers](https://www.theinformation.com/briefings/apple-pays-publishers-revenue-pool-improve-siri-ai-news-answers) — _The Information_ · Apple struck content-licensing deals with major publishers, paying from a revenue pool based on usage, to improve Siri AI news answers built on Google’s Gemini models.
- [SpaceX’s AI Coding Tool Cursor Rebrands to Grok Build](https://www.theinformation.com/briefings/spacexs-ai-coding-tool-cursor-rebrands-grok-build) — _The Information_ · The popular $60B-acquired AI coding tool Cursor is being renamed Grok Build, consolidating it under the Grok brand alongside Grok Bot.

## 💰 资本、财报 & 市场观点 / Capital, Earnings & Market Perspectives

**为什么本周值得看**: 资金仍在 agent 和 coding 层疯狂下注，但 OpenAI 的现金消耗和 Snowflake/Salesforce 的业绩分化，同时暴露出 AI 软件与传统 SaaS 之间的估值裂缝。

- [Cognition Raises Over $3 Billion at a $78 Billion Valuation](https://www.theinformation.com/briefings/cognition-raises-3-billion-78-billion-valuation) — _The Information_ · Existing investors Founders Fund, General Catalyst, Lightspeed, Khosla, and Avenir led Cognition’s round; [Latent Space](https://latent.space/p/ainews-bots-drive-cognition-to-78b-baseten-at-30b-bots-are-hot/) adds that Baseten also raised $3B at $30B, with Cognition’s ARR up from ~$900M to $1.4B.
- [OpenAI Expects Cash Burn to Surge to $45 Billion This Year, Above Forecasts](https://www.theinformation.com/articles/openai-expects-cash-burn-surge-45-billion-year-forecasts) — _The Information_ · OpenAI’s 2026 cash burn is on track to be $45B and $40B next year, about 80% above earlier projections, complicating efforts to go public near its $1.25T private valuation.
- [Startups Work to Impress on X as VCs Look for Buzz — and Wonder What’s Real](https://www.newcomer.co/p/startups-work-to-impress-on-x-as) — _Newcomer (Eric Newcomer)_ · TypeSafe AI’s Jev hit a $7.5B valuation after a viral X launch video drew 36M views, a 40x jump in under a month for a no-revenue company—raising investor doubts about X-driven hype.
- [Why Snowflake Is Winning the AI Trade and Salesforce Isn’t](https://www.theinformation.com/articles/snowflake-winning-ai-trade-salesforce) — _The Information_ · Snowflake beat product revenue forecasts by 7 points / $90M and shares rose over 10%, while Salesforce guided fiscal Q4 revenue growth down 3 points and fell over 10%.
- [Amazon Plans $13 Billion Convertible Debt Sale](https://www.theinformation.com/briefings/amazon-plans-13-billion-convertible-debt-sale) — _The Information_ · Amazon announced a $13B private convertible note sale, adding to more than $100B in debt issued this year to fund AI buildouts.
- [Exclusive: AlphaSense Readies for 2027 IPO With $700 Million Credit Facility](https://www.theinformation.com/briefings/exclusive-alphasense-readies-2027-ipo-700-million-credit-facility) — _The Information_ · AlphaSense secured a $700M credit line led by J.P. Morgan, Goldman Sachs, and Morgan Stanley as preparation for a 2027 IPO.
- [AI Customer Support Startup Decagon Tests Investor Interest at $6 Billion Valuation](https://www.theinformation.com/articles/ai-customer-support-startup-decagon-tests-investor-interest-6-billion-valuation-acquisition-interest) — _The Information_ · Decagon is running a dual-track process, raising ~$300M at a $6B valuation while hiring a bank to evaluate acquisition interest; separately, Anthropic employees are rushing to sell equity amid volatility fears.

## 📰 一周产业速览 / Industry Digest

- [Anthropic Delays Model as Google Edges Forward](https://www.theinformation.com/articles/anthropic-delays-model-google-edges-forward) — _The Information_ · Anthropic delayed training its latest model by at least six weeks for security improvements, while OpenAI published a safety blog suggesting a concerted industry push to signal caution.
- [与听证会撞期，黄仁勋或缺席 GTC 大会；苹果推出 5 款（RED）新品；Anthropic 推迟新模型预训练六周｜极客早知道](http://www.geekpark.net/news/374705) — _极客公园_ · 黄仁勋国会听证与 GTC 撞期，GTC 主题演讲改由副总裁 Ian Buck 接手；苹果与数十家新闻出版商合作拓展 Siri AI 新闻调取能力；Anthropic 主动推迟新模型预训练六周。
- [The Pulse: new gig offers devs $150-$250p/h to train AI models](https://newsletter.pragmaticengineer.com/p/the-pulse-new-gig-offers-devs-150) — _Pragmatic Engineer (Gergely Orosz)_ · Mercor, G2i, Turing, and micro1 are offering developers $150–250/hour to review AI code output; JetBrains is reportedly cutting staff after Microsoft CEO Satya Nadella said IDEs have “faded out.”
- [Amazon’s AI Book Crackdown Hits Stripe-Powered Startups](https://www.theinformation.com/articles/amazons-ai-book-crackdown-hits-stripe-powered-startups) — _The Information_ · Amazon restricted payment processors on Kindle Direct Publishing, cutting off Strip-owned Bridge’s clients producing AI-generated books in Africa.

## 📚 长读 / Long Reads (周末再看)

- [191: 详解COINS和BIS算力新规：遏制中国前沿科技的三连招](https://podcast.latepost.com/191) — _晚点聊 LateTalk_ · 两位专业人士逐条解读 COINS 与 BIS 新规的具体影响和对策，适合需要厘清中美科技管制的读者。~1 hr 40 min listen
- [An Interview With AWS CEO Matt Garman About AWS’s Past and Future](https://stratechery.com/2026/an-interview-with-aws-ceo-matt-garman-about-awss-past-and-future/) — _Stratechery_ · 从 AWS 战略跳到 re:Invent 布局，Garman 对 agentic computing、自研芯片和 open weights 模型的完整论述。~30 min read/listen
- [The Everything Store Now Sells Annapurna Silicon](https://newsletter.semianalysis.com/p/the-everything-store-now-sells-annapurna) — _SemiAnalysis (Dylan Patel)_ · 深读 Amazon Trainium3 的芯片系统架构和市场定位，理解 AWS 自研硅如何改变云竞争格局。~25 min read
- [The Remote Access Rule Buys Six Months of Compute Lead](https://www.chinatalk.media/p/the-remote-access-rule-will-slow) — _ChinaTalk (Jordan Schneider)_ · 对 BIS 远程算力规则的执行细节、漏洞和实际约束力做了政策层面的拆解。~45 min listen/read
- [On Dario’s Second Pacing the Frontier Essay](https://thezvi.substack.com/p/on-darios-second-pacing-the-frontier) — _Don't Worry About the Vase (Zvi Mowshowitz)_ · 对 Anthropic 提出的 AI 立法原则和安全速度上限做了逐条分析，适合关注 AI governance 的读者。~20 min read

## 📊 本周观察

本周最明显的主线是算力供应链的再平衡：一边是 Nvidia 因出口合规危机和黄仁勋个人丑闻被国会与司法部双重审视，另一边 Amazon 自研 Trainium3、Meta 租用 Google TPU、以及 Cognition/Baseten 巨额融资都在主动分散对单一芯片供应商的依赖。与此同时，服务器积压和 GPU 租赁价格下跌，说明前两年的算力短缺叙事正在反转成阶段性过剩。资金仍在涌入 agent 层，但 OpenAI $45B 现金消耗和部分 startup 转售算力的现象，说明狂热估值与真实现金流之间的裂缝正在扩大。

## 🗑️ 已分流 / 过滤

本周过滤掉 104 条噪声内容；另有 94 条技术类内容已分流至技术报告。
