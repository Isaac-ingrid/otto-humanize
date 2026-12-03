<p align="right">
  <strong>English</strong> | <a href="./README.zh-CN.md">简体中文</a> | <a href="./SKILL.md">SKILL.md</a>
</p>

# otto-humanize

**`otto-humanize` is a bilingual (Chinese & English), scene-aware writing and de-AI-ification Agent Skill.** It strips AI clichés, translationese, marketing hype, and structural filler across technical docs, patent disclosures, weekly reports, blogs, and social posts—while guarding facts, numbers, code blocks, natural Chinese function words, patent legal terminology, and your own voice profile.

<p align="center">
  <a href="#why-it-exists">Why It Exists</a> |
  <a href="#modes--scene-playbooks">Modes &amp; Scenes</a> |
  <a href="#deterministic-linter--preservation-gate">Linter &amp; Preservation</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#boundaries--compatibility">Boundaries</a> |
  <a href="#repository-layout">Layout</a>
</p>

## Why It Exists

Generic "humanize this text" prompts routinely break real technical writing in three ways: they strip natural Chinese function words (`的`, `了`, `在`, `就`) into stiff telegraphese, rewrite protected patent or technical terminology into imprecise synonyms, or silently drop numbers, conditions, and caveats while cutting filler.

`otto-humanize` separates judgment from deterministic checks:

- **Strict conflict priority:** `Facts, certainty & protected spans > User scope & scene register > Personal voice profile > Generic de-AI patterns`.
- **True bilingual coverage:** Dedicated Chinese (`references/rules-zh.md`) and English (`references/rules-en.md`) rulesets plus EN↔ZH translationese guards, loaded on demand rather than stuffed into one bloated prompt.
- **Patent & domain safety:** Explicitly protects Chinese and English patent legal phrasing (`本发明`, `所述`, `其特征在于`, `wherein`, `comprising`, `plurality of`) while targeting real defects (empty macro backgrounds and unanchored beneficial-effect claims).
- **Anti-overcorrection guardrails:** Preserves natural Chinese function words, avoids artificial sentence-length burstiness, keeps legitimate analytical questions and numbered headings, and leaves plain sentences alone.
- **Deterministic preservation verifier:** `scripts/humanize_lint.py` (Python 3.10+ standard library only) scans residual AI clichés and verifies that numbers, version strings, paper/step IDs, URLs, inline code, patent legal markers, and mandatory terms survive edits verbatim.

## Modes & Scene Playbooks

Trigger modes in plain Chinese or English:

| Mode | Example triggers | Behavior & stop point |
| --- | --- | --- |
| **Minimal Edit** *(default)* | `去 AI 味` / `润色` / `humanize` / `polish` | Clean clear AI phrasing and filler in place; keep structure and natural sentences intact; deliver final text only |
| **Rewrite / De-hype** | `重写` / `可以重排` / `写平实` / `rewrite for clarity` | Also fix information order, merge cross-section repetition, downgrade hype, and run heading/summary linkage checks |
| **Revision List** | `修订清单` / `逐条列出改动` / `show edits` | List unchanged terms first, then numbered `Original → Revised + Reason` entries; for local files, edit in place and return only the list in chat |
| **Audit Only** | `只标问题` / `体检` / `review only` / `audit` | Read-only diagnostic report with quotes and suggestions; never edits files and stops immediately after reporting |

On-demand scene playbooks under `references/scenes/`:
- `tech-patent-report.md` — Architecture docs, RFCs, READMEs, **patent disclosures**, and weekly status reports.
- `blog-wechat.md` — WeChat Official Accounts and English/Chinese engineering blogs.
- `social-post.md` — X (Twitter), Jike, Xiaohongshu tech posts, LinkedIn, and Moments (anti-slang & anti-bro-etry).

## Deterministic Linter & Preservation Gate

`scripts/humanize_lint.py` skips YAML frontmatter (including UTF-8 BOM), fenced code blocks, inline code, display LaTeX math (`$$...$$`), and HTML `<script>`/`<style>` blocks.

```bash
# Built-in regression self-test
python scripts/humanize_lint.py --self-test

# Auto-detect language(s) and scan a draft
python scripts/humanize_lint.py draft.md --scene blog

# Patent edit check: AI clichés + deterministic preservation gate + locked component terms
python scripts/humanize_lint.py after.md \
  --scene patent \
  --verify-preservation before.md \
  --term "第一缓存模块" \
  --strict-preservation

# Machine-readable JSON report (useful for CI or agent pipelines)
python scripts/humanize_lint.py after.md --verify-preservation before.md --json
```

`WARN` lines are contextual review hints; `ALERT` lines under `--verify-preservation` flag dropped or mutated numbers, versions, URLs, inline code, patent legal terms, or locked terminology (exit code `2` when `--strict-preservation` is set).

## Quick Start

Install via the Skills CLI or clone directly into any Agent Skills-compatible client (Antigravity, Claude Code, Codex, Cursor, etc.):

```bash
npx skills add Isaac-ingrid/otto-humanize
# or clone manually:
git clone https://github.com/Isaac-ingrid/otto-humanize.git
```

Place or mount the `otto-humanize/` folder in your client's skills directory (for example `~/.claude/skills/otto-humanize`, `~/.codex/skills/otto-humanize`, or via `~/.gemini/config/skills.json`), then invoke it directly in conversation:

```text
Use otto-humanize to edit this English engineering blog post; keep all benchmark numbers and tradeoffs intact.
```

```text
用 otto-humanize 按专利交底书场景改写这段背景技术和有益效果，保护法定用语，只清宏观废话和空洞效果宣称。
```

### Personalizing Your Voice
Edit `references/voice-profile.md` to add your personal expression whitelist, banned buzzwords, and 2–3 paragraphs of your own favorite Chinese/English writing as few-shot anchors. Your voice profile always overrides generic rules.

## Boundaries & Compatibility

- **Runtime:** Zero third-party dependencies; `scripts/humanize_lint.py` uses Python 3.10+ standard library only. Verified on Windows; compatible with macOS and Linux.
- **Privacy & network:** Runs 100% locally. No API keys, accounts, telemetry, or network calls.
- **Non-goals:** Not for code review (use [`otto-code-review`](https://github.com/Isaac-ingrid/otto-code-review)), formal verification (use [`otto-formal-verify`](https://github.com/Isaac-ingrid/otto-formal-verify)), document format conversion, factual web research, or claiming guaranteed bypass of third-party AI detectors.

## Repository Layout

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

## Development & Tests

Run the regression suite after modifying `scripts/humanize_lint.py` or `evals/`:

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
