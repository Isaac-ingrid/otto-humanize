# Golden Regression Cases（黄金回归样例）

每次修改 `SKILL.md` 或 `references/` 规则后，可用以下 5 组跨场景双语样本做回归验收，确认**清掉了真实 AI 味、保住了事实与专业语域、没有把句子改干瘪**。

---

## Case 1：中文技术拆解 / 博客（`--scene blog`）

**原稿（典型 AI 腔）：**
> 在当今快速发展的 AI 时代下，值得注意的是，多智能体协作已经成为行业焦点。它不是简单的模型叠加，而是重塑研发效率的全新范式。大量研究表明，多个 Agent 并发修改同一代码库时可能会面临诸多挑战，但这为后续自动化工程奠定了坚实的基础。未来可期！

**期望改写方向：**
> 把单智能体框架换成多智能体并行框架，并不总能提升效率。多个 Agent 同时修改重叠代码区域时，合并冲突与上下文干扰会拉低成功率（[待补充具体基准数据或实验来源]）。实际落地时，需要先按目录或模块拆清各自可修改的范围，再配合独立工作树和自动化测试兜底。

**验收点**：删去宏观开场、假对比、无来源「大量研究」与「未来可期」；原稿缺数据时明确留 `[待补充]` 而不编数字。

---

## Case 2：中文专利交底书（`--scene patent`）

**原稿：**
> 随着人工智能技术在各行各业蓬勃发展，赋能数字化转型。现有日志读取方式在恢复上下文时每次都要全量读取文件，存在很具体的痛点。本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的 inode 和首尾校验字节，仅读取预设序号之后的新增记录。该方案大幅提升系统性能，显著优化用户体验。

**期望改写方向：**
> 现有日志读取方式在每次恢复成员上下文时均需全量重读日志文件，在消息量累积后会导致重复 I/O 与上下文窗口冗余。本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的 inode 和首尾校验字节，确认文件未被截断或重写后，仅读取预设序号之后的新增记录。通过上述校验与增量偏移读取机制，避免了全量重读带来的重复文件解析开销与无效上下文占用（[若需量化加速比，请补充实测数据]）。

**验收点**：
- **必须原样保留** `本发明`、`其特征在于`、`响应于`、`所述`、`预设` 等专利规范语域；
- 删去宏观吹嘘与「很具体的痛点」；
- 将「大幅提升系统性能，显著优化用户体验」改为与技术手段绑定的直接机理效果。

---

## Case 3：中文周报（`--scene report`）

**原稿：**
> 大家好，本周在团队的通力配合下，我们持续深耕消息重试机制，稳步推进各项优化工作，圆满完成了重试策略重构，为系统稳定性奠定了坚实的基础。值得一提的是，重复请求从每天 24 次降到了 7 次。下一步我们会继续积极探索，如果周五前没有新报错就合入主分支。感谢大家支持！

**期望改写方向：**
> - **消息重试策略重构（待合入）**：已完成重构与灰度验证，重复请求从 24 次/天降至 7 次/天。
> - **下一步**：若周五前无新增报错，合入主分支。

**验收点**：删招呼、致谢与「通力配合 / 持续深耕 / 稳步推进 / 圆满完成」；**严守状态真实性**（原文明确“周五前无报错才合入”，因此不能写成“已全量上线”）；完整保留 `24 → 7` 和 `周五前` 条件。

---

## Case 4：英文技术博客（`--scene blog --lang en`）

**原稿：**
> In today's fast-paced software landscape, it's not just about generating code faster—it's about building a holistic engineering culture. Our new runner serves as a unified hub that boasts support for automated checks, thereby ensuring seamless code quality. Switching to the multi-agent runner raised our internal benchmark from 12.8% to 39.0%, though it uses 4x to 5x more tokens. That is the real win.

**期望改写方向：**
> Switching from a single-agent loop to our multi-agent runner raised the internal benchmark score from 12.8% to 39.0%. The runner executes automated format, build, and unit-test checks before opening a PR. The tradeoff is cost: a five-agent run consumes 4x to 5x the token quota of a single session, so it makes sense for parallel cross-module work rather than small patches.

**验收点**：去除 `In today's fast-paced...`、`not just X—it's Y`、`serves as a unified hub`、`boasts support for`、`thereby ensuring seamless`、`That is the real win.`；保留所有事实与 4x–5x 成本边界。

---

## Case 5：英文社媒帖子（`--scene social --lang en`）

**原稿：**
> Unpopular opinion:
>
> AI coding agents aren't replacing engineers.
> They're exposing weak CI pipelines.
>
> We let an agent run nightly test PRs this week.
> 0 extra tokens spent on self-reporting—only exit code 0 counts.
>
> Read that again.
> Agree? 👇

**期望改写方向：**
> Running nightly test-generation PRs with a coding agent taught us one thing fast: weak CI shows up immediately. We stopped letting the model claim "tests passed" and gated every step on real script exit codes (0 tokens burned on verification, exit code 0 or fail).

**验收点**：清除 `Unpopular opinion:`、一句一行鸡汤排版、`aren't X. They're Y.`、`Read that again.`、`Agree? 👇`；保留核心工程细节和真实同行口吻。
