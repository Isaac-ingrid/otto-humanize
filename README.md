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

**`otto-humanize` is a bilingual (Chinese & English) writing and de-AI-ification skill for AI coding agents.** It removes AI clichés, translationese, hype, and filler across technical docs, patent disclosures, weekly reports, blogs, and social posts—paired with a zero-dependency Python checker that verifies protected blocks verbatim and tracks anchor counts before local files are written back.

<p align="center">
  <a href="#why-it-exists">Why It Exists</a> |
  <a href="#workflow">Workflow</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#examples">Examples</a> |
  <a href="#boundaries-privacy--compatibility">Boundaries &amp; Privacy</a> |
  <a href="#repository-layout">Layout</a>
</p>

## Why It Exists

Asking an AI agent to "make this sound human" routinely breaks technical prose in three ways: it strips natural Chinese function words (`的`, `了`, `在`, `就`) into stiff telegraphese, alters protected patent or technical terminology, or silently mutates code blocks, formulas, numbers, and completion states while trimming filler.

`otto-humanize` separates judgment from deterministic checks:

- **Three independent gates before editing:** Decides **write permission** (`Audit Only` and `Revision List` are read-only by default), **edit depth** (in-place by default including de-hype; structural reordering requires explicit approval), and **delivery format** separately—verifying candidate drafts before writing back to disk.
- **Per-deliverable bilingual & scene routing:** Dedicated Chinese (`references/rules-zh.md`) and English (`references/rules-en.md`) rulesets and scene playbooks load per deliverable rather than forcing one ruleset across a multi-document turn.
- **Patent & scope safety:** Patent claims and user-locked scope-sensitive sections default to **read-only**. A shared mechanical wordlist (`本发明`, `本申请`, `其特征在于`, `所述`, `仅由`, `由…组成`, `comprising`, `consisting of`, `consisting essentially of`, `wherein`, `configured to`, `plurality of`, `at least one`) detects count drift while keeping claim-scope and broader-feature review explicit at the semantic layer.
- **Voice over generic templates:** Priority follows `User request / supplied sample > Original draft's natural voice > Optional preset (references/voice-profile.md)`.
- **Deterministic preservation checker:** `scripts/humanize_lint.py` (Python 3.10+ stdlib only) compares YAML frontmatter, fenced code blocks (including nested fences), display/inline LaTeX math, and multi-backtick inline code verbatim, and diffs multiset counts (`dropped` and `added`) of URLs, versions/IDs, numbers, mechanical patent legal terms, and locked visible-prose terms (HTML comments stripped).

### Real Preservation Gate Output

Generated directly from the canonical patent smoke fixture in `tests/test_humanize_lint.py`:

```text
# Clean edit verified against original draft (exit code 0)
$ python scripts/humanize_lint.py after.md --scene patent --verify-preservation before.md --term "第一缓存模块" --strict-preservation
PASS  no wording hints matched (scene=patent; does not guarantee zero AI style)

DIFF  hits: 3 -> 0 (-3) | chars: 175 -> 154 (-12.0%)
PASS  preservation check (no protected-block or anchor-count drift; verify units, attribution, negation, and status semantically)

# When an edit mutates a fenced code block and drops URLs, numbers, versions, inline code, or locked terms (exit code 2)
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

## Workflow

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/en/workflow-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/en/workflow-light.svg">
    <img src="./assets/readme/en/workflow-light.svg" width="100%" alt="otto-humanize three-stage pipeline: scope and scene routing, voice-first minimal edit, and deterministic preservation gate">
  </picture>
</p>

### Modes & Execution Gates

| Mode | Write permission | Edit depth | Delivery & stop point |
| --- | --- | --- | --- |
| **Minimal Edit** *(default)* | Pasted text: none; named local file: verify candidate before writing | In-place cleanup only (including `de-hype` / `写平实`) | Final prose only; no unrequested self-scores |
| **Rewrite** | Same as above (requires explicit structural approval) | Cross-section merge, reordering, and heading/summary linkage checks | Final prose + brief 2–4 line change/gap note if heavily restructured |
| **Revision List** | **Read-only by default** (writes only if explicitly authorized) | Per request (default in-place) | Protected/unchanged term list + numbered `Original → Revised + Reason` entries |
| **Audit Only** | **Strictly read-only; never writes** | No rewrite; quotes and suggestions only | Stops immediately for that deliverable after reporting |

### On-Demand Scene Playbooks

| Playbook | Target documents | Core emphasis |
| --- | --- | --- |
| `references/scenes/tech-patent-report.md` | Architecture docs, RFCs, READMEs, **patent disclosures**, weekly status reports | Accuracy first; claims read-only by default; guard closed/open patent transitions, generic features, completion states, and units |
| `references/scenes/blog-wechat.md` | Engineering blogs & WeChat Official Accounts | Preserve author perspective and motivation; strip macro filler and cliché closings without fabricating baselines or caveats |
| `references/scenes/social-post.md` | X (Twitter), LinkedIn, Jike, Xiaohongshu tech posts, Moments | Cut engagement bait and viral slang while keeping blunt personal voice and concise rhythm |

## Quick Start

Install via the Skills CLI or clone into any Agent Skills-compatible client (Antigravity, Claude Code, Codex, Cursor):

```bash
npx skills add Isaac-ingrid/otto-humanize
# or clone manually into your client's skills directory:
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

Verify the local checker and regression suite work on your machine:

```bash
python scripts/humanize_lint.py --self-test
python -m unittest discover -s tests -v
```

*Done when:* `--self-test` prints `PASS` and all unit tests pass.

### First Prompts to Try

```text
Use otto-humanize to line-edit this English engineering blog draft. Strip hype and AI clichés without adding details not in the source.
```

```text
用 otto-humanize 按专利交底书场景清理背景技术和有益效果中的空话，权利要求默认只读不要改动，写回前先跑保真检查。
```

> [!TIP]
> [`references/voice-profile.md`](./references/voice-profile.md) is an **optional preset** plus your personal whitelist/blacklist. When you supply a sample—or your draft already has a clear voice—your voice always overrides both the optional preset and generic de-AI rules.

## Examples

| Scene | Before (typical AI draft) | After (`otto-humanize`) |
| --- | --- | --- |
| **Patent (ZH)** | 随着人工智能蓬勃发展，现有方案存在很具体的痛点。本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。该方案通过第一缓存模块将重复请求从 24 次降至 7 次，大幅提升系统性能，显著优化用户体验。 | 本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。该方案通过第一缓存模块将重复请求从 24 次降至 7 次，从而避免全量重读日志文件带来的重复解析开销。 |
| **Engineering Blog (EN)** | In today's fast-paced landscape, it's not just a runner—it boasts seamless quality. Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. That is the real win. <!-- polish-ignore --> | Moving to our multi-agent runner raised pass rate from 12.8% to 39.0%, using 4x–5x more tokens. |
| **Weekly Report (ZH)** | 本周在团队通力配合下，持续深耕重试机制并圆满完成优化，重复请求从每天 24 次降到 7 次，周五前无新报错则合入主分支。 | 消息重试策略重构（待合入）：重复请求从 24 次/天降至 7 次/天；若周五前无新增报错则合入主分支。 |

<details>
<summary>CLI flags reference &amp; evaluation assets (`evals/evals.json`, `evals/trigger-eval.json`)</summary>

### `scripts/humanize_lint.py` Flags

| Flag | Purpose |
| --- | --- |
| `--lang auto\|zh\|en\|both` | Language ruleset (`auto` detects Chinese, English, or short mixed bilingual drafts) |
| `--scene general\|tech\|patent\|report\|blog\|social` | Scene label (`patent`, `report`, `social` add scene-specific lint rules, and `patent` enables mechanical legal-term count checks; `tech` and `blog` currently share the core bilingual ruleset) |
| `--verify-preservation BEFORE_FILE` | Verifies protected blocks verbatim (frontmatter, code fences, display/inline math) and diffs multiset counts (`dropped` / `added`) of URLs, inline code, versions/IDs, numbers, and mechanical patent legal terms against `BEFORE_FILE` (single target file only) |
| `--strict-preservation` | Exits with code `2` when preservation or `--term`/`--terms` checks fail (errors out if neither check is enabled) |
| `--terms FILE` / `--term TERM` | Verifies mandatory terminology in visible prose and inline code (HTML comments and code fences excluded; single target file only) |
| `--whitelist FILE` | Suppresses matching phrases per match via `finditer` without masking other matches on the same line |
| `--check-spacing` | Optional check for missing spaces between Chinese characters and ASCII letters/digits |
| `--json` | Emits structured JSON summaries, diffs, preservation details, and hits |

### Evaluation Suite

- [`evals/evals.json`](./evals/evals.json) — Bilingual failure-mode evaluation cases covering fact conservation, read-only patent claims, status/unit fidelity, author-voice preservation, multi-deliverable routing, revision-list read-only gate, nested-clause translation, and prompt-injection resistance.
- [`evals/trigger-eval.json`](./evals/trigger-eval.json) — Positive and near-miss negative trigger pairs (including same-object/different-action pairs such as README prose vs. source-code docstrings) for real host trigger testing.
- [`evals/golden-cases.md`](./evals/golden-cases.md) — Human-readable fact-conserving before/after specimens.

</details>

## Boundaries, Privacy & Compatibility

- **Runtime & OS:** Zero third-party dependencies; `scripts/humanize_lint.py` uses Python 3.10+ standard library only. Verified on Windows; compatible with macOS and Linux.
- **Privacy & execution locality:** The Python script runs 100% locally with zero API keys, telemetry, or network calls. Where the LLM inference itself runs depends on the host agent and model provider you configure.
- **What the script verifies vs. what the Skill governs:**
  - *Script-verified deterministically:* style hints skip YAML frontmatter (UTF-8 BOM safe), matched code fences (including nested fences), display/inline LaTeX math, multi-backtick inline code, and HTML comments/scripts; `--verify-preservation` compares those protected blocks verbatim and diffs anchor multisets (`dropped` / `added`).
  - *Semantic checks governed by `SKILL.md` (not provable by regex):* units (`次/天` vs `次/小时`), value-to-entity attribution, negation/condition flips, completion status (`联调中` vs `已合入`), and patent claim scope (such as generic features vs. concrete embodiments).
- **Explicit non-goals:**
  - Not for code review — use [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review).
  - Not for formal verification — use [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify).
  - Not for source-code docstrings/comments creation, `.docx` export, pure web research, or promising guaranteed bypass of third-party AI detectors.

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
