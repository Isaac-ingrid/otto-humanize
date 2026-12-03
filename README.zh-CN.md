<p align="right">
  <a href="./README.md">English</a> | <strong>简体中文</strong> | <a href="./SKILL.md">SKILL.md</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/zh-CN/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/zh-CN/hero-light.svg">
    <img src="./assets/readme/zh-CN/hero-light.svg" width="100%" alt="otto-humanize 主图：暖亚麻手稿审改对照板，展示清除 AI 套话后通过数字、版本号与专利法定词保真门禁">
  </picture>
</p>

**`otto-humanize` 是一套面向 AI Coding Agent 的中英双语写作与去 AI 味（humanize）技能。** 它按技术文档、专利交底书、周报、博客与社媒分场景清理 AI 套话、直译腔与营销夸张，并配有一套零依赖 Python 核验脚本，在写回本地文件前逐字比对受保护块并核查事实锚点增删与次数变化。

<p align="center">
  <a href="#为什么做它">为什么做它</a> |
  <a href="#审改流程与模式">审改流程</a> |
  <a href="#快速开始">快速开始</a> |
  <a href="#改写对照">改写对照</a> |
  <a href="#适用边界隐私与兼容性">边界与隐私</a> |
  <a href="#目录结构">目录结构</a>
</p>

## 为什么做它

直接让大模型“帮我去掉 AI 味”，在真实工程写作里常翻车在三件事上：为了变短把中文里的「的」「了」「在」「就」机械删成生硬电报体；悄悄改动专利或技术文档里的法定与专有术语；或者删废话时顺手改坏了代码块、公式、数字、单位与完成状态。

`otto-humanize` 把语境判断和确定性校验拆开：

- **动笔前三道独立闸门**：先分别判定**写权限**（`只审不改` 与 `修订清单` 默认只读不落盘）、**改写深度**（默认仅句内清理，含「别吹/写平实」降调；跨节重排须明确授权）与**交付形态**；本地写回前先核验候选稿。
- **按交付物路由双语与场景**：中文（`references/rules-zh.md`）、英文（`references/rules-en.md`）与三份场景专册按单个交付物按需加载，同一轮里同时审专利和改社媒不会互相污染。
- **专利与保护范围安全**：专利权利要求书及用户锁定的范围敏感句段默认**只读**。脚本与专册共用一份仅用于机械计数检测的词表（`本发明`、`本申请`、`其特征在于`、`所述`、`仅由`、`由…组成`、`comprising`、`consisting of`、`consisting essentially of`、`wherein`、`configured to`、`plurality of`、`at least one`），并明确把保护范围与上位特征核对留在语义复核层。
- **作者声音高于预设模板**：生效顺序为 `用户要求 / 现场样本 > 原稿自身自然语气 > 可选预设（references/voice-profile.md）`，不把随笔或吐槽强行改出单一公众号腔。
- **确定性保真核验器**：`scripts/humanize_lint.py`（仅用 Python 3.10+ 标准库）逐字比对 YAML frontmatter、围栏代码块（含嵌套围栏）、块级/行内 LaTeX 公式与多反引号行内代码，并按多重集对比 URL、版本号/ID、数字、机械专利词与可见正文锁定术语（自动剔除 HTML 注释）的减少与新增。

### 保真门禁脚本实测输出

以下输出直接由 `tests/test_humanize_lint.py` 中的共享专利 Smoke Fixture 实跑生成：

```text
# 正常改稿：受保护块与全部锚点零漂移（退出码 0）
$ python scripts/humanize_lint.py after.md --scene patent --verify-preservation before.md --term "第一缓存模块" --strict-preservation
PASS  no wording hints matched (scene=patent; does not guarantee zero AI style)

DIFF  hits: 3 -> 0 (-3) | chars: 175 -> 154 (-12.0%)
PASS  preservation check (no protected-block or anchor-count drift; verify units, attribution, negation, and status semantically)

# 若改稿改动代码块并丢掉 URL、数字、版本号、行内代码或锁定术语（退出码 2）
$ python scripts/humanize_lint.py broken.md --scene patent --verify-preservation before.md --term "第一缓存模块" --strict-preservation
PASS  no wording hints matched (scene=patent; does not guarantee zero AI style)

DIFF  hits: 3 -> 0 (-3) | chars: 175 -> 38 (-78.3%)
      NOTE: Text shrank by >35%; double-check that no facts, conditions, or caveats were dropped.
ALERT preservation check detected drift:
      - protected/code_fences: changed (before=1 block(s), after=1 block(s))
      - dropped/urls: https://example.com/spec
      - dropped/inline_code: board_cache.mjs
      - dropped/versions_and_ids: v2.35.2
      - dropped/numbers: 24
      - dropped/patent_legal: 其特征在于, 所述, 本发明
      - dropped/required_terms: 第一缓存模块 (1 -> 0)
```

## 审改流程与模式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/zh-CN/workflow-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/zh-CN/workflow-light.svg">
    <img src="./assets/readme/zh-CN/workflow-light.svg" width="100%" alt="otto-humanize 三阶段审改与保真门禁流程图：场景与模式锁定、声线优先微调、防漏改硬核验">
  </picture>
</p>

### 四种入口与权限闸门

| 模式 | 写权限 | 改写深度 | 交付形态与停止点 |
| --- | --- | --- | --- |
| **最小改动（默认）** | 贴文本无写盘；点名改文件须先核验候选稿再写回 | 仅句内清理（含「别吹 / 写平实」降调） | 直接交最终正文，不默认附自评 |
| **深度重写** | 同上（须用户明确授权重排结构） | 允许跨节合并、重排顺序与口径联动清查 | 交付终稿；大改时末尾附 2–4 行变动与缺口说明 |
| **修订清单** | **默认只读不落盘**（除非用户显式要求同时写回） | 按用户要求（默认句内清理） | 先列「不动词表」，再给带编号的 `原文 → 改后 + 理由` |
| **只审不改** | **严格只读，禁止写回** | 不改全文，只定位问题与给建议 | 交付诊断报告后**立即停止该交付物** |

### 按交付物加载的场景专册

| 专册路径 | 适用文体 | 规则侧重点 |
| --- | --- | --- |
| `references/scenes/tech-patent-report.md` | 技术文档、RFC、README、**专利交底书**、周报 | 准确可查优先；权利要求默认只读；守住封闭/开放专利词、上位特征、完成状态与单位 |
| `references/scenes/blog-wechat.md` | 公众号、中英文技术博客 | 保留作者原有视角与动机；清除空洞开场与套话收尾，不凭空补基线或适用边界 |
| `references/scenes/social-post.md` | X (Twitter)、LinkedIn、即刻、小红书技术向、朋友圈 | 清理互动诱导与短视频油腻词，保留真实个人情绪与轻快节奏 |

## 快速开始

通过 Skills CLI 一键安装，或克隆到任意兼容 Agent Skills 规范的客户端（Antigravity、Claude Code、Codex、Cursor）：

```bash
npx skills add Isaac-ingrid/otto-humanize
# 或手动克隆到客户端的 skills 目录：
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

验证本机核验脚本与回归测试可正常运行：

```bash
python scripts/humanize_lint.py --self-test
python -m unittest discover -s tests -v
```

*完成标志*：`--self-test` 输出 `PASS`，且全部单元测试通过。

### 首次调用示例

```text
用 otto-humanize 按专利交底书场景清理背景技术和有益效果中的空话，权利要求默认只读不要改动，写回前先跑保真检查。
```

```text
Use otto-humanize to line-edit this English engineering blog draft. Strip hype and AI clichés without adding details not in the source.
```

> [!TIP]
> [`references/voice-profile.md`](./references/voice-profile.md) 定位为**可选声线预设**与个人白/黑名单。当你提供写作样本或原稿本身语气已经自然时，作者自身声音始终优先于可选预设和通用去 AI 规则。

## 改写对照

| 场景 | 改前（典型 AI 草稿） | 改后（`otto-humanize`） |
| --- | --- | --- |
| **专利交底书（中）** | 随着人工智能蓬勃发展，现有方案存在很具体的痛点。本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。该方案通过第一缓存模块将重复请求从 24 次降至 7 次，大幅提升系统性能，显著优化用户体验。 | 本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。该方案通过第一缓存模块将重复请求从 24 次降至 7 次，从而避免全量重读日志文件带来的重复解析开销。 |
| **技术博客（英）** | In today's fast-paced landscape, it's not just a runner—it boasts seamless quality. Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. That is the real win. <!-- polish-ignore --> | Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. |
| **工作周报（中）** | 本周在团队通力配合下，持续深耕重试机制并圆满完成优化，重复请求从每天 24 次降到 7 次，周五前无新报错则合入主分支。 | 消息重试策略重构（待合入）：重复请求从 24 次/天降至 7 次/天；若周五前无新增报错则合入主分支。 |

<details>
<summary>脚本参数速查与评测资产（`evals/evals.json`、`evals/trigger-eval.json`）</summary>

### `scripts/humanize_lint.py` 常用参数

| 参数 | 作用 |
| --- | --- |
| `--lang auto\|zh\|en\|both` | 指定语言规则集（`auto` 自动识别中文、英文或短篇中英混排） |
| `--scene general\|tech\|patent\|report\|blog\|social` | 场景标签（`patent`、`report`、`social` 启用对应场景规则，`patent` 同时启用机械法定词计数核验；`tech` 与 `blog` 当前共用核心双语规则集，无独立正则分支） |
| `--verify-preservation BEFORE_FILE` | 对照 `BEFORE_FILE` 逐字比对受保护块（frontmatter、代码围栏、块级/行内公式），并按多重集对比 URL、行内代码、版本号/ID、数字与机械专利法定词的减少与新增（仅限单目标文件） |
| `--strict-preservation` | 保真或术语核验失败时返回退出码 `2`（未启用任何核验项时直接报参数错误） |
| `--terms FILE` / `--term TERM` | 在可见正文与行内代码中核验锁定术语（排除 HTML 注释与代码围栏；仅限单目标文件） |
| `--whitelist FILE` | 通过 `finditer` 逐处豁免个人白名单词，不掩盖同行其他命中 |
| `--check-spacing` | 可选检查中文与英文/数字之间漏空格（自动排除 URL 与行内代码） |
| `--json` | 输出结构化 JSON 报告，便于 CI 或 Agent 流水线消费 |

### 评测资产

- [`evals/evals.json`](./evals/evals.json)：面向真实失败模式的中英双语评测集，覆盖事实守恒、专利权利要求只读与上位特征保护、周报状态与单位保真、不覆盖作者原声线、多交付物路由、修订清单只读闸门、英文嵌套从句翻译与提示词注入防御。
- [`evals/trigger-eval.json`](./evals/trigger-eval.json)：包含「同对象、不同动作」近邻对照对（如 README 正文 vs 源码 docstring、专利去味 vs 专利原样导出 Word）的正反触发测试集，用于宿主实测触发精度。
- [`evals/golden-cases.md`](./evals/golden-cases.md)：人类可读的严格事实守恒黄金对照样例。

</details>

## 适用边界、隐私与兼容性

- **运行环境**：零第三方依赖；`scripts/humanize_lint.py` 仅使用 Python 3.10+ 标准库，已验证 Windows，兼容 macOS 与 Linux。
- **隐私与执行位置**：Python 脚本 100% 纯本地运行，无 API Key、遥测或网络请求；宿主 Agent 本身的模型推理位置由你配置的客户端与模型服务商决定。
- **脚本确定性检查 vs Skill 语义约束的分工**：
  - *脚本可确定性核验*：风格提示自动跳过 YAML frontmatter（兼容 UTF-8 BOM）、按长度匹配的围栏代码块（含嵌套围栏）、块级/行内 LaTeX 公式、多反引号行内代码与 HTML 注释/脚本；`--verify-preservation` 逐字比对上述受保护块并核对锚点多重集增删。
  - *必须由 Skill/人做语义复核（正则无法证明）*：单位换算与口径（`次/天` vs `次/小时`）、表格数值归属、否定与条件翻转、完成状态（`联调中` vs `已合入`），以及专利上位特征与权利要求保护范围。
- **明确不适用范围**：
  - 不用于代码审查 —— 交给 [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review)。
  - 不用于形式化验证 —— 交给 [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify)。
  - 不用于源码内 docstring/注释编写、`.docx` 格式导出、纯资料检索，也不承诺保证通过第三方 AI 检测器。

## 目录结构

```text
otto-humanize/
├── SKILL.md
├── LICENSE
├── README.md
├── README.zh-CN.md
├── assets/readme/
│   ├── en/{hero,workflow}-{light,dark}.svg
│   └── zh-CN/{hero,workflow}-{light,dark}.svg
├── references/
│   ├── voice-profile.md
│   ├── rules-zh.md
│   ├── rules-en.md
│   └── scenes/{tech-patent-report,blog-wechat,social-post}.md
├── scripts/humanize_lint.py
├── tests/test_humanize_lint.py
└── evals/{evals.json,trigger-eval.json,golden-cases.md}
```

## License

[MIT](./LICENSE)
