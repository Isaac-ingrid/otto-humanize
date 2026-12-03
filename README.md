<p align="right">
  <strong>English</strong> | <a href="./README.zh-CN.md">简体中文</a> | <a href="./SKILL.md">SKILL.md</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/en/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/en/hero-light.svg">
    <img src="./assets/readme/en/hero-light.svg" width="100%" alt="otto-humanize hero showing a warm linen editorial proof sheet removing AI clichés while passing the deterministic fact-preservation gate">
  </picture>
</p>

**`otto-humanize` is a bilingual (Chinese & English) writing and de-AI-ification skill for AI coding agents.** It removes AI clichés, translationese, hype, and filler across technical docs, patent disclosures, weekly reports, blogs, and social posts—backed by a zero-dependency Python linter that catches dropped numbers, versions, URLs, inline code, and patent legal terms.

<p align="center">
  <a href="#why-it-exists">Why It Exists</a> |
  <a href="#workflow">Workflow</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#examples">Examples</a> |
  <a href="#boundaries-privacy--compatibility">Boundaries &amp; Privacy</a> |
  <a href="#repository-layout">Layout</a>
</p>

## Why It Exists

Asking an AI agent to "make this sound human" routinely breaks technical prose in three ways: it strips natural Chinese function words (`的`, `了`, `在`, `就`) into stiff telegraphese, rewrites protected patent or technical terminology into imprecise synonyms, or silently drops numbers, conditions, and completion states while trimming filler.

`otto-humanize` separates judgment from deterministic verification:

- **Strict conflict arbitration:** Every edit follows one fixed hierarchy: `Facts, certainty & protected spans > User scope & scene register > Personal voice profile > Generic de-AI rules`.
- **On-demand bilingual & scene routing:** Dedicated Chinese (`references/rules-zh.md`) and English (`references/rules-en.md`) rulesets load only for the active language, paired with one scene playbook so patent prose never collides with social-post brevity.
- **Patent & technical domain safety:** Explicitly protects Chinese and English patent legal phrasing (`本发明`, `所述`, `其特征在于`, `wherein`, `comprising`, `plurality of`) while targeting real defects—macro industry filler and unanchored beneficial-effect claims.
- **Anti-overcorrection guardrails:** Keeps natural Chinese function words, avoids artificial sentence-length burstiness, preserves useful analytical questions and numbered headings, and leaves ordinary clean sentences untouched.
- **Deterministic preservation gate:** `scripts/humanize_lint.py` (Python 3.10+ stdlib only) compares `before.md` against `after.md` to verify that every prose number, version/paper ID, URL, inline code token, patent legal phrase, and locked term survives intact.

### Real Preservation Gate Output

Running `scripts/humanize_lint.py` on a revised patent disclosure catches zero remaining clichés and confirms every factual anchor survived—or blocks with exit code `2` if an edit silently dropped a metric or component name:

```text
# Clean edit verified against original draft
$ python scripts/humanize_lint.py after.md --scene patent --verify-preservation before.md --term "第一缓存模块" --strict-preservation
PASS  no wording hints (scene=patent)

DIFF  hits: 4 -> 0 (-4) | chars: 191 -> 241 (+26.2%)
PASS  preservation check (all tracked facts/anchors/terms intact)

# When an edit accidentally drops a metric, version, URL, or locked patent term (exit code 2)
ALERT preservation check detected dropped or altered anchors:
      - numbers: 24
      - versions_and_ids: v2.35.2
      - inline_code: board_cache.mjs
      - patent_legal: 本发明
      - required_terms: 第一缓存模块
```

## Workflow

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/en/workflow-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/en/workflow-light.svg">
    <img src="./assets/readme/en/workflow-light.svg" width="100%" alt="otto-humanize three-stage pipeline: scope and scene routing, voice-first minimal edit, and deterministic preservation gate">
  </picture>
</p>

### Modes (Triggered in Plain Language)

| Mode | Natural triggers | Behavior & stop point |
| --- | --- | --- |
| **Minimal Edit** *(default)* | `humanize` / `polish` / `clean up` / `去 AI 味` / `润色` | Clean clear AI phrasing and filler in place; keep structure and clean sentences intact; return final text only |
| **Rewrite / De-hype** | `rewrite for clarity` / `重写` / `可以重排` / `写平实` / `别吹` | Also repair section order, merge repetition, downgrade hype, and run heading/summary linkage checks |
| **Revision List** | `show edits` / `修订清单` / `逐条列出改动` / `彻底清黑话` | List unchanged terms first, then numbered `Original → Revised + Reason` entries; edits local files in place and returns only the list in chat |
| **Audit Only** | `review only` / `audit` / `只标问题` / `体检` / `先出报告` | Read-only diagnostic report with quotes and fixes; never modifies files and stops immediately |

### On-Demand Scene Playbooks

| Playbook | Target documents | Core emphasis |
| --- | --- | --- |
| `references/scenes/tech-patent-report.md` | Architecture docs, RFCs, READMEs, **patent disclosures**, weekly status reports | Accuracy first; protect legal patent register & term consistency; keep exact completion states and dates |
| `references/scenes/blog-wechat.md` | Engineering blogs & WeChat Official Accounts | Lead with hard evidence or real friction; state version/benchmark conditions; close on tradeoffs and limits |
| `references/scenes/social-post.md` | X (Twitter), LinkedIn, Jike, Xiaohongshu tech posts, Moments | Short natural pacing; cut bro-etry, engagement bait, and viral slang while keeping genuine personal voice |

## Quick Start

Install via the Skills CLI or clone into any Agent Skills-compatible client (Antigravity, Claude Code, Codex, Cursor):

```bash
npx skills add Isaac-ingrid/otto-humanize
# or clone manually into your client's skills directory:
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

Verify the local linter and regression suite work on your machine:

```bash
python scripts/humanize_lint.py --self-test
python -m unittest discover -s tests -v
```

*Done when:* `--self-test` prints `PASS` and all `13` unit tests pass.

### First Prompts to Try

```text
Use otto-humanize to edit this English engineering blog draft. Keep every benchmark number and cost tradeoff intact, and remove AI hype.
```

```text
用 otto-humanize 按专利交底书场景改写这段背景技术和有益效果，保护法定用语，只清宏观废话和空洞效果宣称。
```

> [!TIP]
> Edit [`references/voice-profile.md`](./references/voice-profile.md) to add your personal expression whitelist, banned buzzwords, and 2–3 paragraphs of your own favorite Chinese/English writing. Your voice profile always overrides generic de-AI rules.

## Examples

| Scene | Before (typical AI draft) | After (`otto-humanize`) |
| --- | --- | --- |
| **Patent (ZH)** | 随着人工智能蓬勃发展，本申请存在很具体的痛点。本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录。该方案大幅提升系统性能，显著优化用户体验。 | 本发明提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录，从而避免全量重读日志文件带来的重复解析开销。 |
| **Engineering Blog (EN)** | In today's fast-paced landscape, it's not just a runner—it boasts seamless quality. Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. That is the real win. <!-- polish-ignore --> | Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, at 4x–5x the token quota of a single session. |
| **Weekly Report (ZH)** | 本周在团队通力配合下，持续深耕重试机制并圆满完成优化，重复请求从每天 24 次降到 7 次，周五前无新报错则合入主分支。 | 消息重试策略重构（待合入）：重复请求从 24 次/天降至 7 次/天；若周五前无新增报错则合入主分支。 |

<details>
<summary>CLI flags reference &amp; evaluation assets (`evals/evals.json`, `evals/trigger-eval.json`)</summary>

### `scripts/humanize_lint.py` Flags

| Flag | Purpose |
| --- | --- |
| `--lang auto\|zh\|en\|both` | Language ruleset (`auto` detects Chinese, English, or bilingual drafts) |
| `--scene general\|tech\|patent\|report\|blog\|social` | Enables scene-specific rules and patent legal term protection |
| `--verify-preservation BEFORE_FILE` | Compares numbers, versions/IDs, URLs, inline code, and patent legal terms against `BEFORE_FILE` (includes hit/length diff) |
| `--strict-preservation` | Exits with code `2` when `--verify-preservation` or `--term`/`--terms` detects missing anchors |
| `--terms FILE` / `--term TERM` | Verifies mandatory terminology (such as patent component names) remains verbatim |
| `--whitelist FILE` | Suppresses warnings matching personal whitelist words |
| `--check-spacing` | Optional check for missing spaces between Chinese characters and ASCII letters/digits |
| `--json` | Emits structured JSON summaries, diffs, preservation status, and hits |

### Evaluation Suite

- [`evals/evals.json`](./evals/evals.json) — 6 bilingual objective + subjective evaluation cases covering tech blog, patent disclosure, weekly report, English blog, social post, and read-only audit stop boundary.
- [`evals/trigger-eval.json`](./evals/trigger-eval.json) — 20-case trigger benchmark (10 positive + 10 near-miss negatives) compatible with strict train/holdout trigger scoring.
- [`evals/golden-cases.md`](./evals/golden-cases.md) — Human-readable before/after reference cases for manual rule reviews.

</details>

## Boundaries, Privacy & Compatibility

- **Runtime & OS:** Zero third-party dependencies; `scripts/humanize_lint.py` uses Python 3.10+ standard library only. Verified on Windows; compatible with macOS and Linux.
- **Privacy & network:** Runs 100% locally. No API keys, external accounts, telemetry, or network calls.
- **Protected content:** Skips YAML frontmatter (including UTF-8 BOM), fenced code blocks (` ``` ` / ` ~~~ `), inline code, display LaTeX math (`$$...$$`), and HTML `<script>`/`<style>` blocks.
- **Explicit non-goals:**
  - Not for code review — use [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review).
  - Not for formal verification — use [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify).
  - Not for `.docx` export, factual web research, or claiming guaranteed bypass of third-party AI detectors.

## Repository Layout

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
