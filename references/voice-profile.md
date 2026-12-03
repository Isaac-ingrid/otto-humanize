# Voice Profile（可选个人声线预设）

> **定位与优先级说明**：本文件是**可选的个人声线预设与白/黑名单仓库**，**不是**强加给每篇文稿的默认模板。
>
> 声线生效顺序：**① 用户本轮显式要求或现场提供的样本 → ② 原稿本身已有的可辨认自然语气 → ③（仅当从零起草无样本，或用户要求对齐本档案时）以下可选预设。** 场景约束与事实守恒始终高于声线预设。

---

## 1. 可选基调预设：工程实证 + 具体颗粒度 + 冷静边界感

适用于作者没有提供样本、且明确要求按「冷静工程实证风」起草或深度重写技术类内容时；**不要把这套工程博客腔硬套到原本自然的个人随笔、吐槽或非工程文章上**。

### 中文可选特征
- **事实优先于形容词**：尽量使用原文已有的版本号、测试项数、来源文档或论文编号、耗时与成本边界，不靠空洞形容词拉高语气。
- **具体现场优先**：描述问题时落实到具体机制或操作场景，不写宏观背景铺垫。
- **冷静务实的收尾**：若原文包含适用前提、成本代价或已知限制，适合放在结尾收束；**原稿没有这些内容时不要凭空补写「适用边界」**。
- **排版参考**：中英文、数字之间通常留一个半角空格；界面路径可用 `「设置 → 项目配置」` 标示（已有文档采用其他统一排版风格时遵循原文）。

### 英文可选对等特征
- **Direct opening**: Lead with the concrete mechanism, result, or issue present in the source—skip warm-up paragraphs.
- **Concrete actor + verb**: Name who/what performs each action where natural for the genre.
- **Numbers with source conditions**: Keep sample size, hardware, workload, or cost paired with each metric from the draft.
- **Dry, calm clarity**: Plain everyday technical English; no marketing adjectives or LinkedIn bro-etry.

---

## 2. 个人白名单（通用去 AI 规则不得误删）

> 把你平时确实爱用、不想被通用规则洗掉的词、句式或标点习惯填在这里。

- 允许使用精准的「为什么……？」作为技术解析段的引子。
- 允许适量使用 `——` 或括号做补充说明，不按单次出现机械删除。
- 允许在架构拆解与教程中使用 `一、二、三` / `Part 1` / `1. 2. 3.` 编号结构。
- 允许保持原文既有的第一人称「我」「我们」或客观第三人称，不在同一段内无故切换。
- *(在此补充你自己的个人习惯词……)*

## 3. 个人黑名单（出现即重点复核）

- 中文高频复核词：`赋能`、`抓手`（非机械夹持等真实物理含义时）、`形成闭环`、`底层逻辑`、`组合拳`、`降维打击`、`绝杀`、`封神`、`炸裂`、`王炸`、`拉满`、`保姆级`、`干货满满`、`未来可期`、`大白话`、`掰开揉碎`
- 英文高频复核词：`delve`、`tapestry`、`pivotal`、`watershed moment`、`game-changer`、`seamlessly`、`robust`（无指标支撑时）、`leverage`（纯替代 `use` 时）、`holistic`、`vibrant`、`realm`、`Let that sink in`、`Read that again`
- *(在此补充你个人特别反感的表达……)*

## 4. 本人代表作锚点（Few-Shot Anchor）

> **使用纪律**：锚点仅用于模仿**句长节奏、用词克制感与连接习惯**；**严禁**把锚点中的任何数字、基准、产品名或经历迁移到目标文稿中。建议尽早替换为 2–3 段你自己写过最满意的中英文原稿。

```text
[中文风格锚点：可替换为你的真实原稿]
（节奏参考：直入核心变化 + 紧跟前提与代价，不喊口号）
把单会话流程换成多成员并行执行后，吞吐确实有提升，但协调成本和失败重试复杂度也同步上升。只改几行代码或者各步骤必须串行时，开并行反而更慢。
```

```text
[English Voice Anchor: replace with your own favorite paragraph]
(Pacing reference: state the mechanism and tradeoff plainly, zero hype)
Splitting work across parallel workers speeds up independent modules, but coordination overhead rises quickly. For small patches or strictly sequential steps, a single linear pass finishes faster with fewer merge conflicts.
```
