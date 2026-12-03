<p align="right">
  <a href="./README.md">English</a> | <strong>简体中文</strong> | <a href="./SKILL.md">SKILL.md</a>
</p>

# otto-humanize

**`otto-humanize` 是一套中英双语、分场景的写作与去 AI 味（humanize）Agent Skill。** 面向技术文档、专利交底书、周报、公众号/技术博客与社媒帖子，清除 AI 套话、直译腔、营销夸张与结构冗余，同时守住事实边界、数字版本、代码块、中文自然虚词、专利法定术语与作者个人声线。

<p align="center">
  <a href="#为什么做它">为什么做它</a> |
  <a href="#工作模式与场景专册">模式与场景</a> |
  <a href="#静态检查与保真门禁">保真门禁脚本</a> |
  <a href="#快速开始">快速开始</a> |
  <a href="#使用边界与兼容性">边界与兼容</a> |
  <a href="#目录结构">目录结构</a>
</p>

## 为什么做它

通用的“帮我去掉 AI 味”提示词在真实工程写作中经常踩三个坑：为了变短把中文里的「的」「了」「在」「就」机械删成生硬电报体；把专利或技术文档里的规范术语静默替换成同义词；或者在删废话时悄悄弄丢了数字、版本号、前置条件和完成状态。

`otto-humanize` 把语义判断与确定性核验拆开处理：

- **清晰的 4 级冲突仲裁**：`事实、限定强度与受保护区域 > 用户范围与场景语域 > 个人声线档案 > 通用去 AI 味规则`。
- **中英双语并重**：分别维护中文（`references/rules-zh.md`）与英文（`references/rules-en.md`）规则库以及 EN↔ZH 互译防直译腔指南，按任务按需读取。
- **专利与专业语域保护**：显式保护中英文专利法定用语（`本发明`、`所述`、`其特征在于`、`wherein`、`comprising`、`plurality of`），专门清理宏观行业吹嘘和无机理/数据锚点的空洞有益效果。
- **反过度改写护栏**：保留承担语法与节奏作用的中文虚词，不人为制造句长参差，保留合理设问与序数标题，允许普通平实句子自然留白。
- **确定性保真门禁**：零依赖 Python 脚本 `scripts/humanize_lint.py` 在扫描残留 AI 套话之外，自动校验改前与改后的数字、版本号、论文/步骤 ID、URL、行内代码、专利法定词与指定术语是否原样保留。

## 工作模式与场景专册

用日常中英文直接触发 4 种模式：

| 模式 | 常见触发表达 | 执行方式与默认停止点 |
| --- | --- | --- |
| **最小改动（默认）** | `去 AI 味` / `润色` / `改自然` / `humanize` | 原句基础上清理明显 AI 腔与空洞铺垫，保留原有框架与通顺原句，直接交可发终稿 |
| **深度重写 / 去宣传腔** | `重写` / `可以重排` / `写平实` / `别吹` | 允许跨节合并去重、重排信息顺序、降调营销夸张词，并对标题/导语/摘要/配图做口径联动清查 |
| **修订清单** | `修订清单` / `逐条列出改动` / `彻底清黑话` | 先列「不动词表」，再给带编号的 `原文 → 改后 + 理由` 清单；改本地文件时直接写回，对话只回清单，支持按编号撤回 |
| **只审不改** | `只标问题` / `体检` / `先出报告` / `review only` | 只读诊断：标出原句问题与建议，**绝不写回原文件**，交付报告后立即停止 |

按需加载的 3 份场景专册位于 `references/scenes/`：
- `tech-patent-report.md`：技术文档、RFC、README、**专利交底书**与周报。
- `blog-wechat.md`：公众号与中英文技术博客（工程实证、具体颗粒度、冷静边界收尾）。
- `social-post.md`：X (Twitter)、即刻、小红书技术向、LinkedIn 与朋友圈（反短视频油腻词、反英文 Bro-etry）。

## 静态检查与保真门禁

`scripts/humanize_lint.py` 自动跳过 YAML frontmatter（兼容 Windows UTF-8 BOM）、围栏代码块、行内代码、块级 LaTeX 公式（`$$...$$`）与 HTML `<script>`/`<style>` 标签。

```bash
# 运行内置回归自检
python scripts/humanize_lint.py --self-test

# 自动识别语言并扫描草稿
python scripts/humanize_lint.py draft.md --scene blog

# 专利改稿核验：残留 AI 味 + 数字/版本/代码/法定词保真门禁 + 专有术语锁定
python scripts/humanize_lint.py after.md \
  --scene patent \
  --verify-preservation before.md \
  --term "第一缓存模块" \
  --strict-preservation

# 输出 JSON 报告（便于 CI 或 Agent 流水线消费）
python scripts/humanize_lint.py after.md --verify-preservation before.md --json
```

`WARN` 仅作为结合语境复核的表达提示；开启 `--verify-preservation` 后，若原稿中的数字、版本、URL、行内代码、专利法定词或锁定术语丢失，会输出 `ALERT`（配合 `--strict-preservation` 时以退出码 `2` 阻断）。

## 快速开始

通过 Skills CLI 一键安装，或直接克隆到任意兼容 Agent Skills 规范的客户端（Antigravity、Claude Code、Codex、Cursor 等）：

```bash
npx skills add Isaac-ingrid/otto-humanize
# 或手动克隆：
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

将 `otto-humanize/` 目录放入或挂载到对应客户端的 skills 目录（如 `~/.claude/skills/otto-humanize`、`~/.codex/skills/otto-humanize` 或 `~/.gemini/config/skills.json`），即可直接在对话中调用：

```text
用 otto-humanize 按专利交底书场景改写这段背景技术和有益效果，保护法定用语，只清宏观废话和空洞效果宣称。
```

```text
Use otto-humanize to edit this English engineering blog post; keep all benchmark numbers and tradeoffs intact.
```

### 定制个人声线
编辑 `references/voice-profile.md`，填入你的个人常用词白名单、反感词黑名单，以及 2–3 段你自己写过最满意的中英文原稿片段。个人声线档案的优先级高于通用去 AI 味规则。

## 使用边界与兼容性

- **运行环境**：零第三方依赖；`scripts/humanize_lint.py` 仅使用 Python 3.10+ 标准库，已验证 Windows，兼容 macOS 与 Linux。
- **隐私与网络**：纯本地执行，不需要任何外部账号、API Key 或网络请求。
- **不适用范围**：不用于代码审查（交给 [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review)）、形式化验证（交给 [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify)）、文档格式导出、纯资料检索，也不承诺保证通过第三方 AI 检测器。

## 目录结构

```text
otto-humanize/
├── SKILL.md
├── LICENSE
├── README.md
├── README.zh-CN.md
├── references/
│   ├── voice-profile.md
│   ├── rules-zh.md
│   ├── rules-en.md
│   └── scenes/
│       ├── tech-patent-report.md
│       ├── blog-wechat.md
│       └── social-post.md
├── scripts/
│   └── humanize_lint.py
├── tests/
│   └── test_humanize_lint.py
└── evals/
    ├── evals.json
    ├── trigger-eval.json
    └── golden-cases.md
```

## 开发与测试

修改 `scripts/humanize_lint.py` 或 `evals/` 后运行完整回归测试：

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
