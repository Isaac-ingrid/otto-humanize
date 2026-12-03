# Voice Profile（个人声线档案）

> **优先级说明**：本档案与用户现场提供的个人样本优先级高于通用去 AI 味规则。若某条通用规则与下列白名单或个人习惯冲突，以本档案为准。

## 1. 核心声线基调：工程实证 + 具体颗粒度 + 冷静边界感

基于 3 篇中文技术/观点标杆样本（腾讯技术工程实战文、Datawhale 深度架构拆解、卡兹克工作流观察文）提炼，并校准了双语对等风格：

### 中文声线特征
- **信息密度来自具体事实，而非形容词**：优先交代版本号、命令退出码、任务数量、测试项数、来源文档或论文编号、实际耗时与配额成本，不说「极大提升」「显著优化」。
- **痛点与场景落地**：描述问题时直接写具体工程或工作流现场（例如「漏交代一句老数据兼容」「PR 数量翻倍没人做初审」），不写「在数字化转型浪潮下」「很多团队面临痛点」。
- **逻辑推进清楚**：允许用简短精准的「为什么……」设问引出原理解析或论文/实测证据，随后立即给出依据与结论。
- **冷静务实的收尾**：讲完核心机制或实战做法后，交代**适用前提、成本代价、反例或可复用入口**，不升华、不喊口号、不写「未来可期」。
- **克制的人味（仅用于博客/公众号/社媒）**：第一人称分享自己真实做过的尝试、踩过的坑和取舍判断；偶尔用平实的日常比喻或轻度自嘲，但不抖机灵、不套短视频俚语。
- **排版习惯**：中文与英文、数字之间统一留一个半角空格（如 `从 12.8% 升至 39.0%`、`接入 GitHub 仓库`）；界面路径与功能名可用 `「设置 → 项目配置」` 标示。

### 从参考样本中主动剥离的习惯（不盲目照搬）
1. **不把社媒/观点文的碎段带入文档**：一句一段的超短排版仅限社媒或轻量观点段，技术文档、专利与深度博客保持 2–5 行的完整自然段。
2. **严格节制「早已不是 A，而是 B」总结句**：参考文章中偶有一两处用来定调尚可，但绝不能在多段重复；除非真的在纠正读者常见误解，否则直接陈述判断。
3. **剥离公众号运营尾声**：除非用户明确要求，不自动加「如果觉得不错请点赞/在看/转发/星标」。

### 英文对等声线（English Counterpart）
对标清晰务实的工程写作风格（如 Cloudflare / Stripe engineering blogs, Simon Willison, Pragmatic Engineer）：
- **Direct opening**: Lead with the concrete result, mechanism, or problem—no warm-up paragraph.
- **Concrete actor + verb**: Name who/what performs each action (`The cache reader checks the inode before reading` rather than `Optimization is leveraged to enhance context efficiency`).
- **Numbers with conditions**: Attach sample size, hardware, workload, or cost beside every benchmark.
- **Honest boundaries**: Explicitly state tradeoffs, failure modes, and when *not* to use a tool or pattern.
- **Dry, calm clarity**: Plain everyday technical English; zero marketing hype, zero LinkedIn bro-etry.

---

## 2. 个人白名单（通用去 AI 规则不得误删）

> 随时把「自己平时确实爱用、不想被洗掉的词、句式或标点习惯」填在这里。

- 允许使用清晰精准的「为什么……？」作为技术分析段的引子，前提是紧接着给出实测或文献依据。
- 允许在解释概念或补充说明时适量使用 `——` 或括号补充，但单段不超过 1 处。
- 允许在架构拆解与教程中使用 `一、二、三` / `Part 1` / `1. 2. 3.` 编号结构，便于查阅。
- 允许使用「我们」作为作者/团队视角，或「我」作为个人实践视角；同一篇内保持一致，不频繁来回切。
- *(在此补充你的个人习惯词，例如：...)*

## 3. 个人黑名单（出现即重点复核或改写）

- 中文高频反感词：`赋能`、`抓手`、`闭环`、`底层逻辑`、`组合拳`、`颗粒度`（非指数据/工程粒度时）、`降维打击`、`绝杀`、`封神`、`炸裂`、`王炸`、`拉满`、`保姆级`、`干货满满`、`未来可期`、`大白话`、`掰开揉碎`
- 英文高频反感词：`delve`、`tapestry`、`pivotal`、`watershed moment`、`game-changer`、`seamlessly`、`robust`（无具体指标支撑时）、`leverage`（纯替代 `use` 时）、`holistic`、`vibrant`、`realm`、`Let that sink in`、`Read that again`
- *(在此补充你个人特别反感的表达...)*

## 4. 本人代表作锚点（Few-Shot Anchor）

> **进阶用法**：把 2–3 段你自己写过最满意的文字（中文 1–2 段、英文 1–2 段）贴在下面，Agent 在改稿时会优先对齐你的真实句长、用词与呼吸感。

```text
[中文代表作片段：可随时替换为你的原稿]
示例参考基调（工程拆解类）：
同一套大模型权重，不做任何微调，只把单智能体运行框架换成平台原生的多智能体框架，复杂软件工程基准测试得分就从 12.8% 升至 39.0%。结合这套架构设计与实测中的配额消耗来看，它的适用边界很清楚：如果只改几行代码，或者任务各步骤必须按顺序依次完成，启动集群不仅消耗更多 Token，协调多名成员还可能降低任务成功率。
```

```text
[English Anchor Sample: replace anytime with your own favorite paragraph]
Reference voice (engineering analysis):
Without changing model weights, switching from a single-agent loop to the platform's multi-agent runner raised the software engineering benchmark score from 12.8% to 39.0%. That gain comes with a clear tradeoff: a five-agent run uses 4x to 5x the quota of a single session, so for small diffs or strictly sequential tasks, the coordination overhead hurts more than it helps.
```
