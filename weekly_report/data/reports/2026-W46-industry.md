# Weekly Industry Report · 2026-W46

_{25 items kept across 17 sources · window 2026-11-09 → 2026-11-16}_

## 🔥 30 秒 TL;DR

- **Jensen Huang resigned as Nvidia CEO** after admitting an affair with a suspected Chinese spy and a second with a subordinate; CFO Colette Kress is interim CEO, and SemiAnalysis ties the exit to GPU smuggling with >1.5GW of restricted chips in China. ([LateTalk](https://podcast.latepost.com/188), [SemiAnalysis](https://newsletter.semianalysis.com/p/nvidia-and-the-world-without-jensen), [Big Technology](https://www.bigtechnology.com/p/the-jensen-huang-honeypot-fallout))
- **Anthropic launched its IPO roadshow** for Class A common stock, moving toward the most-watched AI model-layer listing of the cycle. ([Anthropic News](https://www.anthropic.com/news/roadshow-launch))
- **US data companies have sold roughly $500M of RL environments and data to Chinese AI labs**, fueling post-training gains in coding, cyber, finance, law, and bio. ([ChinaTalk](https://www.chinatalk.media/p/the-us-is-selling-rl-environments))
- **OpenAI put ChatGPT Enterprise on AWS Marketplace**, broadening cloud distribution; Google and Adobe also tightened productivity integration with Drive PDF editing and Adobe AI in Gemini. ([OpenAI News](https://openai.com/index/chatgpt-enterprise-aws-marketplace), [Google DeepMind](https://blog.google/company-news/inside-google/company-announcements/adobe-google-partnership-integration/))
- **Agentic work tools shipped in a wave**: Claude Whiteboards/Sheets/Data, Cursor multiplayer Projects, ChatGPT Wallet for agent purchases, and ChatGPT Businesses. ([Claude Blog](https://claude.com/resources/articles/sheets-whiteboards-data), [Cursor](https://cursor.com/blog/projects-multiplayer), [OpenAI News](https://openai.com/index/introducing-chatgpt-wallet))

## 🤝 商业大事件 / Major Deals & Strategy

**为什么本周值得看**: Jensen 的闪电离职不只是治理丑闻，更让英伟达的客户、供应商与开源生态在同一周被迫重估一家“创始人即公司”的 AI 基础设施巨头；云厂与生产力平台的捆绑合作也在同步重构。

- [188: 黄仁勋闪电离职之后：英伟达、AI 基建、中美竞争和算力江湖](https://podcast.latepost.com/188) — _晚点聊 LateTalk_ · 11 月 12 日黄仁勋辞去 CEO/总裁/董事职务，CFO Colette Kress 任临时 CEO；节目讨论创始人依赖、供应商与客户连锁反应，以及 AI 行业“流动性提供者”换人后的增长节奏。
- [Nvidia and the World Without Jensen](https://newsletter.semianalysis.com/p/nvidia-and-the-world-without-jensen) — _SemiAnalysis (Dylan Patel)_ · SemiAnalysis 的 Accelerator Model 数据显示超过 1.5GW 受限 Nvidia 芯片最终进入中国，认为辞职与 GPU 走私直接相关，而不只是一起伦理事件。
- [The Jensen Huang Honeypot Fallout: What Happens Next](https://www.bigtechnology.com/p/the-jensen-huang-honeypot-fallout) — _Big Technology (Alex Kantrowitz)_ · Nvidia 董事会不确定公司或美国国家机密是否泄露；黄仁勋有 60 个直接汇报者，是公司单一故障点，临时 CEO 过渡与继任遴选启动。
- [Open-source AI without Jensen](https://www.interconnects.ai/p/open-source-ai-without-jensen) — _Interconnects (Nathan Lambert)_ · Nvidia 有财务动机继续支持开源模型以分散客户集中度，但黄仁勋的运营中心地位让该策略变得不确定；Rubin 和 Feynman 的执行风险上升。
- [ChatGPT Enterprise now available in AWS Marketplace](https://openai.com/index/chatgpt-enterprise-aws-marketplace) — _OpenAI News_ · 企业现在可以通过 AWS Marketplace 及既有 AWS 采购/计费关系购买 ChatGPT Enterprise，摆脱对 Azure 的单一云分发依赖。
- [We’re bringing Adobe’s creative and productivity tools closer to your everyday Google apps](https://blog.google/company-news/inside-google/company-announcements/adobe-google-partnership-integration/) — _Google DeepMind (blog.google)_ · Google 与 Adobe 整合 Drive PDF 编辑，并将 Adobe AI 引入 Gemini，Workspace 生产力栈进一步收紧。

## ⚖️ 政策 & 地缘 / Policy & Geopolitics

**为什么本周值得看**: Jensen 事件把“个人丑闻—出口管制—算力走私”串成一条政策主线；同时美国数据/RL 环境流向中国实验室，正成为超越芯片管制的真实技术转移通道。

- [Piggybacking to the Frontier](https://www.chinatalk.media/p/the-us-is-selling-rl-environments) — _ChinaTalk (Jordan Schneider)_ · Mercor、Surge AI、AfterQuery 和 Turing 已向中国 AI 实验室出售约 5 亿美元数据，其中相当部分是用于编码、网络安全、金融、法律和生物领域后训练的 RL 环境。
- **Jensen affair timeline: Trump briefed, ~240,000 GPUs smuggled** — ([Platformer](https://www.platformer.news/following-jensen-huangs-affair-with-an-alleged-chinese-spy-and-gpu-smuggler/), [ChinaTalk](https://www.chinatalk.media/p/the-spy-who-leased-me), [Zvi](https://thezvi.substack.com/p/nvidia-ceo-jensen-huang-had-an-affair)) · Trump 已知情但未采取行动；约 24 万张 GPU 被走私到中国；Megaspeed 仍在购买芯片；路透当天又曝出第三段关系；消息传出后 Nvidia 跑输 Nasdaq 约 7%。
- [Jensen Out, MATCH Act In?](https://www.chinatalk.media/p/jensen-out-match-act-in) — _ChinaTalk (Jordan Schneider)_ · Dylan Patel 和 Jordan Nanos 紧急播客：支持 MATCH Act、认为 RASA 是错误；设备管制优于芯片/模型管制；华为硅片已很近；还没有美国实验室在开源模型上跑赢 Kimi 或 DeepSeek。

## 📦 产品 & 平台动向 / Products & Platforms

**为什么本周值得看**: Agent 正从单人自动补全进入多人协作与支付环节，Claude、Cursor 和 OpenAI 在同一周用不同切入点抢占组织工作流的入口。

- [Meta’s Muse: How we launched the most successful consumer product this year](https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most) — _Lenny's Newsletter_ · Muse 是 App Store 排名第一、增长最快的 AI 消费产品；Meta Superintelligence Labs 产品 VP Mona Sarantakos 首次接受播客访谈，Nat Friedman、Alex Wang、Mark Zuckerberg 均在产品上留下印记；团队用“agent swarms”规模化提取用户洞察。
- [Claude Whiteboards, Claude Sheets, and Claude Data](https://claude.com/resources/articles/sheets-whiteboards-data) — _Claude Blog_ · 所有付费计划今日可用：在 Claude 中使用共享白板、电子表格和团队仪表盘，形成多成员工作空间。
- [Cursor Projects is now multiplayer](https://cursor.com/blog/projects-multiplayer) — _Cursor Blog_ · 团队可邀请成员进入同一个 Project，与 agents 一起计划、构建、交付，代码协作边界从单人扩展为多人。
- [Introducing ChatGPT Wallet](https://openai.com/index/introducing-chatgpt-wallet) — _OpenAI News_ · ChatGPT Work、Codex 和 dots 中的 agent 可以在用户批准和既有卡片保护下完成购买，补上 agent 商业闭环的支付能力。
- [Introducing Businesses in ChatGPT](https://openai.com/index/introducing-businesses-chatgpt) — _OpenAI News_ · 企业可在 ChatGPT 中管理业务信息、查看自己在 ChatGPT 中的呈现洞察，并把用户兴趣转化为行动。

## 💰 资本 & 财报 / Capital & Earnings

**为什么本周值得看**: Anthropic 带着市场最高预期的模型层 IPO 进入路演周，而 AI 100 显示私有 AI 公司估值已集体冲到约 $3.5 万亿，资本仍高度集中于少数头部。

- [Anthropic launches roadshow for proposed initial public offering](https://www.anthropic.com/news/roadshow-launch) — _Anthropic News_ · Anthropic PBC 正式启动 A 类普通股 IPO 路演，这是其上市进程的第一份官方确认。
- [The AI 100: The 100 Private Companies Defining the Age of AI](https://www.newcomer.co/p/the-ai-100) — _Newcomer (Eric Newcomer)_ · Newcomer 与 Bessemer 发布首届 AI 100；Anthropic 在 IPO 前排名第一；上榜公司合计估值约 $3.5 万亿美元，成为 Cloud 100 的 AI 时代重塑。
- [Nvidia Crises, Anthropic IPO & Off-the-Charts Demand Have the AI World in a Tizzy](https://www.newcomer.co/p/nvidia-crises-anthropic-ipo-and-off) — _Newcomer (Eric Newcomer)_ · 在 Cerebral Valley AI Summit 上，多数行业领袖认为 Nvidia 短期无碍，但长期未知；AI 算力需求被描述为“爆表”，与 Anthropic IPO 共同推高市场情绪。

## 📈 VC & 市场观点 / VC & Market Perspectives

**为什么本周值得看**: 基础设施周期类比与“模型即基础设施”下的应用层机会同时被讨论，市场正在寻找这轮 AI 资本开支之后的价值落点。

- [What the Internet Boom Teaches Us About the AI Buildout](https://a16z.simplecast.com/episodes/what-the-internet-boom-teaches-us-about-the-ai-buildout-mike-volpi-C_gHjXbG) — _a16z Podcast_ · Mike Volpi 把今天的 GPU/数据中心/电力投资与 1990 年代末光纤繁荣对比，认为即使市场回调，基础设施仍可能保留价值。
- [HubSpot’s Co-Founder on Finding Your Next Startup Idea](https://a16z.simplecast.com/episodes/hubspots-co-founder-on-finding-your-next-startup-idea-J9uhCiZA) — _a16z Podcast_ · Dharmesh Shah 建议创业者在模型成为基础设施时切入工作流、客户上下文和工作实际发生的系统，而不是与 labs 在同一“Yellow Brick Road”上正面竞争。
- [The missing quadrant in responses to AI](https://www.normaltech.ai/p/the-missing-quadrant-in-responses) — _AI Snake Oil (Narayanan & Kapoor)_ · Narayanan 与 Kapoor 启动非营利组织 STABL；四条主张强调制度变革和社会韧性才是限制 AI 影响扩散的真正瓶颈，而非单纯能力进步。

## 📚 长读 / Long Reads (周末再看)

- [188: 黄仁勋闪电离职之后：英伟达、AI 基建、中美竞争和算力江湖](https://podcast.latepost.com/188) — _晚点聊 LateTalk_ · 76 min listen · 值得听：黄仁勋离职对英伟达战略、供应商/客户和 AI 行业增长节奏的系统性推演。
- [Nvidia and the World Without Jensen](https://newsletter.semianalysis.com/p/nvidia-and-the-world-without-jensen) — _SemiAnalysis (Dylan Patel)_ · ~15 min read · 值得读：Accelerator Model 数据揭示受限芯片入华规模，以及黄仁勋辞职背后可能牵涉的 GPU 走私链条。
- [What the Internet Boom Teaches Us About the AI Buildout](https://a16z.simplecast.com/episodes/what-the-internet-boom-teaches-us-about-the-ai-buildout-mike-volpi-C_gHjXbG) — _a16z Podcast_ · ~57 min listen · 值得听：Mike Volpi 用光纤繁荣类比 AI 基建，是本周最好的资本开支修正压力测试。
- [HubSpot’s Co-Founder on Finding Your Next Startup Idea](https://a16z.simplecast.com/episodes/hubspots-co-founder-on-finding-your-next-startup-idea-J9uhCiZA) — _a16z Podcast_ · ~59 min listen · 值得听：对模型层向应用层挤压下，创业公司如何选择机会的一次务实讨论。

## 📊 本周观察

本周最值得跟踪的不是某一个产品，而是 Nvidia 治理真空引发的连锁反应：创始人风险从公司治理问题外溢为出口管制、算力供给和开源生态的系统性变量。与此相对，Anthropic IPO 路演与 AI 100 的约 $3.5 万亿私有估值又显示资本仍在对模型层和基础设施层集中下注。产品侧，Claude、Cursor、OpenAI 同周把 agent 推向多人协作与支付，说明 agent 商业化正在从个人工具转向组织工作流入口。

## 🗑️ 已分流 / 过滤

本周过滤掉 45 条噪声内容；另有 57 条技术类内容已分流至技术报告。
