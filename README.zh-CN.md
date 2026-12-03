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

**`otto-humanize` 是一套面向 AI Coding Agent 的中英双语写作与去 AI 味（humanize）技能。** 它按技术文档、专利交底书、周报、博客与社媒分场景清理 AI 套话、直译腔与营销夸张，并用零依赖 Python 脚本硬核对数字、版本号、URL、行内代码与专利法定词不丢失。

<p align="center">
  <a href="#为什么做它">为什么做它</a> |
  <a href="#审改流程与模式">审改流程</a> |
  <a href="#快速开始">快速开始</a> |
  <a href="#改写对照">改写对照</a> |
  <a href="#适用边界隐私与兼容性">边界与隐私</a> |
  <a href="#目录结构">目录结构</a>
</p>

## 为什么做它

直接让大模型“帮我去掉 AI 味”，在真实工程写作里常翻车在三件事上：为了变短把中文里的「的」「了」「在」「就」机械删成生硬电报体；把专利或技术文档里的规范术语静默替换成同义词；或者删废话时顺手弄丢了数字、版本号、前置条件和完成状态。

`otto-humanize` 把语境判断和确定性校验拆开：

- **4 级冲突仲裁顺序**：所有改写严格遵循 `事实、限定强度与受保护区域 > 用户范围与场景语域 > 个人声线档案 > 通用去 AI 味规则`。
- **双语与场景按需路由**：中文（`references/rules-zh.md`）与英文（`references/rules-en.md`）各自独立维护，再按任务单选一份场景专册，避免专利严谨语域与社媒短平快规则互相打架。
- **专利与专业语域保护**：显式保护中英文专利法定用语（`本发明`、`所述`、`其特征在于`、`wherein`、`comprising`、`plurality of`），只打真正的毛病——宏观行业吹嘘和无锚点的空洞有益效果。
- **反过度改写护栏**：保留承担语法与节奏作用的中文虚词，不人为制造句长参差，保留有效设问与序数标题，原本通顺平实的句子直接放行。
- **确定性保真门禁**：`scripts/humanize_lint.py`（仅用 Python 3.10+ 标准库）自动比对 `before.md` 与 `after.md`，任何丢失或被篡改的数字、版本号、论文/步骤 ID、URL、行内代码、专利法定词与锁定术语都会直接告警。

### 保真门禁脚本实测输出

改完专利或技术文档后运行 `scripts/humanize_lint.py`，既能确认 AI 味告警归零与锚点无损，也能在模型悄悄改丢数字或核心模块名时直接以退出码 `2` 阻断：

```text
# 正常改稿：AI 套话清零且全部锚点完好
$ python scripts/humanize_lint.py after.md --scene patent --verify-preservation before.md --term "第一缓存模块" --strict-preservation
PASS  no wording hints (scene=patent)

DIFF  hits: 4 -> 0 (-4) | chars: 191 -> 241 (+26.2%)
PASS  preservation check (all tracked facts/anchors/terms intact)

# 若改稿误删数字、版本号、行内代码或专利术语（退出码 2）
ALERT preservation check detected dropped or altered anchors:
      - numbers: 24
      - versions_and_ids: v2.35.2
      - inline_code: board_cache.mjs
      - patent_legal: 本发明
      - required_terms: 第一缓存模块
```

## 审改流程与模式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/zh-CN/workflow-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/zh-CN/workflow-light.svg">
    <img src="./assets/readme/zh-CN/workflow-light.svg" width="100%" alt="otto-humanize 三阶段审改与保真门禁流程图：场景与模式锁定、声线优先微调、防漏改硬核验">
  </picture>
</p>

### 四种工作模式（自然语言触发）

| 模式 | 常见触发表达 | 执行方式与默认停止点 |
| --- | --- | --- |
| **最小改动（默认）** | `去 AI 味` / `润色` / `改自然` / `humanize` | 原句基础上清除明显 AI 腔与空洞铺垫，保留原有框架与通顺原句，直接交可发终稿 |
| **深度重写 / 去宣传腔** | `重写` / `可以重排` / `写平实` / `别吹` | 允许跨节合并去重、重排信息顺序、降调营销夸张词，并做标题/导语/摘要/配图联动清查 |
| **修订清单** | `修订清单` / `逐条列出改动` / `彻底清黑话` | 先列「不动词表」，再给带编号的 `原文 → 改后 + 理由`；改本地文件时直接写回，对话只回清单，支持按编号撤回 |
| **只审不改** | `只标问题` / `体检` / `先出报告` / `review only` | 只读诊断，列出原句定位与建议；**绝不写回原文件**，交付报告后立即停止 |

### 按需加载的场景专册

| 专册路径 | 适用文体 | 规则侧重点 |
| --- | --- | --- |
| `references/scenes/tech-patent-report.md` | 技术文档、RFC、README、**专利交底书**、周报 | 准确可查优先；保护专利法定语域与全文术语一致；严守周报完成状态、日期与责任人 |
| `references/scenes/blog-wechat.md` | 公众号、中英文技术博客 | 硬数据或真实痛点开篇；交代版本号与测试条件；结尾落到适用边界与成本代价 |
| `references/scenes/social-post.md` | X (Twitter)、LinkedIn、即刻、小红书技术向、朋友圈 | 轻量自然节奏；清理英文鸡汤体与中文短视频油腻词，保留真实从业者口吻 |

## 快速开始

通过 Skills CLI 一键安装，或克隆到任意兼容 Agent Skills 规范的客户端（Antigravity、Claude Code、Codex、Cursor）：

```bash
npx skills add Isaac-ingrid/otto-humanize
# 或手动克隆到客户端的 skills 目录：
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

验证本机检查脚本与回归测试可正常运行：

```bash
python scripts/humanize_lint.py --self-test
python -m unittest discover -s tests -v
```

*完成标志*：`--self-test` 输出 `PASS`，且全部 `13` 项单元测试通过。

### 首次调用示例

```text
用 otto-humanize 按专利交底书场景改写这段背景技术和有益效果，保护法定用语，只清宏观废话和空洞效果宣称。
```

```text
Use otto-humanize to edit this English engineering blog draft. Keep every benchmark number and cost tradeoff intact, and remove AI hype.
```

> [!TIP]
> 编辑 [`references/voice-profile.md`](./references/voice-profile.md)，填入你的个人习惯白名单、反感词黑名单，以及 2–3 段你自己写过最顺眼的中英文原稿片段。个人声线档案优先级始终高于通用去 AI 味规则。

## 改写对照

| 场景 | 改前（典型 AI 草稿） | 改后（`otto-humanize`） |
| --- | --- | --- |
| **专利交底书（中）** | 随着人工智能蓬勃发展，本申请存在很具体的痛点。本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录。该方案大幅提升系统性能，显著优化用户体验。 | 本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录，从而避免全量重读日志文件带来的重复解析开销。 |
| **技术博客（英）** | In today's fast-paced landscape, it's not just a runner—it boasts seamless quality. Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. That is the real win. <!-- polish-ignore --> | Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, at 4x–5x the token quota of a single session. |
| **工作周报（中）** | 本周在团队通力配合下，持续深耕重试机制并圆满完成优化，重复请求从每天 24 次降到 7 次，周五前无新报错则合入主分支。 | 消息重试策略重构（待合入）：重复请求从 24 次/天降至 7 次/天；若周五前无新增报错则合入主分支。 |

<details>
<summary>脚本参数速查与评测资产（`evals/evals.json`、`evals/trigger-eval.json`）</summary>

### `scripts/humanize_lint.py` 常用参数

| 参数 | 作用 |
| --- | --- |
| `--lang auto\|zh\|en\|both` | 指定语言规则集（`auto` 自动识别中文、英文或中英双语） |
| `--scene general\|tech\|patent\|report\|blog\|social` | 启用对应场景规则，并在 `patent` 模式下启用专利法定词保真检查 |
| `--verify-preservation BEFORE_FILE` | 对比 `BEFORE_FILE`，核对数字、版本号/ID、URL、行内代码与专利法定词是否完整保留（同时输出告警与字数变化） |
| `--strict-preservation` | 保真校验或锁定术语发现缺失时返回退出码 `2` |
| `--terms FILE` / `--term TERM` | 锁定专利核心模块名或专有术语，防止被静默同义替换 |
| `--whitelist FILE` | 按行加载个人白名单，跳过已认可表达 |
| `--check-spacing` | 可选检查中文与英文/数字之间漏空格（自动排除 URL 与行内代码） |
| `--json` | 输出结构化 JSON 报告，便于 CI 或 Agent 流水线消费 |

### 评测资产

- [`evals/evals.json`](./evals/evals.json)：6 条中英双语混合评测用例，覆盖技术博客、专利交底书、周报、英文博客、社媒短帖与只审不改停止边界。
- [`evals/trigger-eval.json`](./evals/trigger-eval.json)：20 条触发测试集（10 正例 + 10 易混淆反例），兼容严格训练集/保留集触发评分。
- [`evals/golden-cases.md`](./evals/golden-cases.md)：人类可读的黄金改写对照样本，便于改规则后人工复核。

</details>

## 适用边界、隐私与兼容性

- **运行环境**：零第三方依赖；`scripts/humanize_lint.py` 仅使用 Python 3.10+ 标准库，已验证 Windows，兼容 macOS 与 Linux。
- **隐私与网络**：纯本地执行，不需要任何 API Key、外部账号、遥测或网络请求。
- **自动跳过保护块**：脚本自动跳过 YAML frontmatter（兼容 Windows UTF-8 BOM）、围栏代码块（` ``` ` / ` ~~~ `）、行内代码、块级 LaTeX 公式（`$$...$$`）与 HTML `<script>`/`<style>` 标签。
- **明确不适用范围**：
  - 不用于代码审查 —— 交给 [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review)。
  - 不用于形式化验证 —— 交给 [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify)。
  - 不用于 `.docx` 格式导出、纯资料检索，也不承诺保证通过第三方 AI 检测器。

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
