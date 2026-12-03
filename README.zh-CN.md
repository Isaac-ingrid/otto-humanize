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

**`otto-humanize` 是给 AI Coding Agent 用的中英双语写作与去 AI 味（humanize）技能。** 它按技术文档、专利交底书、周报、博客和社媒分场景清理 AI 套话、直译腔与营销夸张；本地文件写回前，还会先用零依赖 Python 脚本逐字核对受保护块，并检查事实锚点的增删和次数变化。

<p align="center">
  <a href="#快速开始">快速开始</a> |
  <a href="#为什么做它">为什么做它</a> |
  <a href="#审改流程与模式">审改流程</a> |
  <a href="#改写对照">改写对照</a> |
  <a href="#适用边界隐私与兼容性">边界与隐私</a> |
  <a href="#目录结构">目录结构</a>
</p>

## 快速开始

通过 Skills CLI 一键安装，或克隆到任意兼容 Agent Skills 规范的客户端（Antigravity、Claude Code、Codex、Cursor）：

```bash
npx skills add Isaac-ingrid/otto-humanize
# 或手动克隆到客户端的 skills 目录：
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

跑一遍本地自检和单元测试，确认环境正常：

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
> [`references/voice-profile.md`](./references/voice-profile.md) 里放的是**可选声线预设**和你的个人白/黑名单。只要你给了写作样本，或者原稿本身语气已经自然，就始终以你的声音为准，优先于预设和通用去 AI 规则。

## 为什么做它

直接让大模型“帮我去掉 AI 味”，在真实工程写作里常见三类问题：为了变短，把中文里的「的」「了」「在」「就」机械删成生硬电报体；悄悄改掉专利或技术文档里的法定和专有术语；或者在删废话时顺手改坏了代码块、公式、数字、单位和完成状态。

`otto-humanize` 把语境判断和确定性校验拆开：

- **动笔先过三道闸门**：分别判定**写权限**、**改写深度**和**交付形态**。`只审不改` 与 `修订清单` 默认只读不落盘；「别吹/写平实」默认只做句内清理，跨节重排须用户明确授权；本地写回前先核验候选稿。
- **按交付物加载规则**：中文（`references/rules-zh.md`）、英文（`references/rules-en.md`）和三份场景专册分别按单个交付物读取。同一轮里同时审专利、改社媒，两套规范互不干扰。
- **专利与保护范围安全**：专利权利要求书以及用户锁定的范围敏感句段默认**只读**。脚本与专册共用一份机械计数词表（`本发明`、`本申请`、`其特征在于`、`所述`、`仅由`、`由…组成`、`comprising`、`consisting of`、`consisting essentially of`、`wherein`、`configured to`、`plurality of`、`at least one`），专门提示字面次数变动；保护范围和上位特征是否被收窄，则交由语义复核把关。
- **作者声音高于预设模板**：优先顺序为 `用户要求 / 现场样本 > 原稿自身自然语气 > 可选预设（references/voice-profile.md）`，不会把随笔或吐槽强行改出单一公众号腔。
- **确定性保真核验**：`scripts/humanize_lint.py` 只用 Python 3.10+ 标准库。它会逐字比对 YAML frontmatter、围栏代码块（含嵌套围栏）、块级/行内 LaTeX 公式与多反引号行内代码，并检查 URL、版本号/ID、数字、机械专利词以及可见正文锁定术语（先剔除 HTML 注释）的次数增减。

### 保真门禁脚本实测输出

下面两段输出直接跑自 `tests/test_humanize_lint.py` 里的共享专利回归样例：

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
| `--scene general\|tech\|patent\|report\|blog\|social` | 场景标签（`patent`、`report`、`social` 启用对应场景规则，`patent` 同时做机械法定词计数核验；`tech` 与 `blog` 当前共用核心双语规则，无独立正则分支） |
| `--verify-preservation BEFORE_FILE` | 对照 `BEFORE_FILE` 逐字比对受保护块（frontmatter、代码围栏、块级/行内公式），并检查 URL、行内代码、版本号/ID、数字与机械专利法定词的次数增减（仅限单目标文件） |
| `--strict-preservation` | 保真或术语核验失败时返回退出码 `2`（未启用任何核验项时直接报参数错误） |
| `--terms FILE` / `--term TERM` | 在可见正文和行内代码中核验锁定术语（排除 HTML 注释与代码围栏；仅限单目标文件） |
| `--whitelist FILE` | 通过 `finditer` 逐处豁免个人白名单词，不掩盖同行其他命中 |
| `--check-spacing` | 可选检查中文与英文/数字之间漏空格（自动排除 URL 与行内代码） |
| `--json` | 输出结构化 JSON 报告，便于 CI 或 Agent 流水线消费 |

### 评测资产

- [`evals/evals.json`](./evals/evals.json)：围绕真实出错场景设计的中英双语评测集，覆盖事实守恒、专利权利要求只读与上位特征保护、周报状态与单位保真、不覆盖作者原声线、多交付物路由、修订清单只读闸门、英文嵌套从句翻译与提示词注入防御。
- [`evals/trigger-eval.json`](./evals/trigger-eval.json)：包含「同对象、不同动作」近邻对照对（如 README 正文 vs 源码 docstring、专利去味 vs 专利原样导出 Word）的正反触发测试集，用于宿主实测触发精度。
- [`evals/golden-cases.md`](./evals/golden-cases.md)：方便人工核对的严格事实守恒黄金对照样例。

</details>

## 适用边界、隐私与兼容性

- **运行环境**：零第三方依赖；`scripts/humanize_lint.py` 只用 Python 3.10+ 标准库，已验证 Windows，兼容 macOS 与 Linux。
- **隐私与执行位置**：Python 脚本 100% 在本地运行，不需要 API Key，也没有遥测或网络请求；宿主 Agent 的模型推理在本地还是云端，取决于你配置的客户端与模型服务商。
- **脚本确定性核验与 Skill 语义复核的分工**：
  - *脚本负责确定性检查*：风格提示跳过 YAML frontmatter（兼容 UTF-8 BOM）、按长度匹配的围栏代码块（含嵌套围栏）、块级/行内 LaTeX 公式、多反引号行内代码与 HTML 注释/脚本；`--verify-preservation` 会逐字比对这些受保护块，并对比各类锚点的次数增减。
  - *Skill 与人工负责语义复核（正则无法证明）*：单位与口径（`次/天` vs `次/小时`）、表格数值归属、否定与条件翻转、完成状态（`联调中` vs `已合入`），以及专利上位特征和权利要求保护范围。
- **明确不适用范围**：
  - 代码审查请用 [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review)。
  - 形式化验证请用 [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify)。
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
