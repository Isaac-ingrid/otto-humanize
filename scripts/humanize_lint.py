#!/usr/bin/env python3
"""Bilingual (ZH/EN), scene-aware prose review and preservation-check script for otto-humanize.

Separates two responsibilities cleanly:
1. Style lint (WARN): suggests AI clichés, translationese, hype, and vague claims to review in context,
   skipping protected regions (frontmatter, fenced code, inline code, math, HTML comments/scripts).
2. Deterministic preservation check (ALERT): compares protected regions verbatim and diffs multiset
   counts of URLs, inline code, versions/IDs, numbers, mechanical patent legal terms, and locked terms.
   Regex checks cannot prove units, table attribution, negation, completion state, or claim scope—those
   must still be verified semantically.

Standard library only. Never edits files automatically.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

Rule = tuple[str, re.Pattern[str], str]


@dataclass(frozen=True)
class WarningHit:
    file: str
    line: int
    lang: str
    category: str
    text: str
    suggestion: str


@dataclass(frozen=True)
class DocumentRegions:
    frontmatter: list[str]
    code_fences: list[str]
    display_math: list[str]
    inline_math: list[str]
    inline_code: list[str]
    raw_prose_lines: list[tuple[int, str]]
    visible_prose_lines: list[tuple[int, str]]


ZH_RULES: tuple[Rule, ...] = (
    ("buzzword", re.compile(r"(?:赋能|撬动|抓手|沉淀价值|价值落地|底层逻辑|组合拳|形成闭环)"), "确认这些词是否说明了具体动作或真实物理对象（如机械抓手）；若只是黑话，直接写具体动作与变化。"),
    ("staged-opener", re.compile(r"(?:原因很简单|原因很现实|真正重要的是|真正的关键是|这不仅仅?是|从更大的角度看)"), "确认领起语是否承担必要论证；若只是起跑式铺垫，直接陈述事实或判断。"),
    ("vague-pain", re.compile(r"很具体的(?:痛点|问题)"), "直接写出具体是什么问题，避免空泛占位短语。"),
    ("macro-bg", re.compile(r"(?:在当今|在当前).{0,16}(?:时代|背景|环境|浪潮)下"), "确认宏观背景是否必要；否则直接切入具体事实或问题。"),
    ("macro-trend", re.compile(r"随着.{0,18}(?:不断|持续|飞速|快速)(?:发展|演变|变化|普及)"), "确认趋势与后文是否存在直接因果；否则删除空洞开场。"),
    ("filler-lead", re.compile(r"(?:值得注意的是|需要指出的是|毋庸置疑|不可否认的是?)"), "删除没有承担限定或转折作用的固定领起语。"),
    ("self-praise", re.compile(r"(?:大白话|通俗易懂|掰开揉碎)"), "删除自我标榜表达，直接把事情讲清楚。"),
    ("fake-qa", re.compile(r"(?:常被问到|经常有人问|顺带回答一个)"), "确认提问是否有真实依据；若只是自问自答过渡，直接陈述问题或观点。"),
    ("hype", re.compile(r"(?:秒出|秒改|绝杀|降维打击|一家通吃|护城河|王炸|封神|炸裂|拉满|真香|血泪教训|保姆级|干货满满|绝绝子|冲就完了)"), "确认是否属于夸张推销或短视频修辞；改为平实具体的效果与适用边界。"),
    ("forced-slang", re.compile(r"(?:老毛病|死图|露馅|白折腾|稳稳当当|瞎画|瞎猜|干巴巴|翻车|一鱼两吃)"), "确认是否为了接地气而生造短视频俚语；需要平实语域时改为准确动宾表达。"),
    ("translationese", re.compile(r"(?:随附|观感|肌理|策展|量测|无头浏览器)"), "确认是否属于外文直译腔或说明书术语外泄；面向大众时改用自然中文，面向工程师时保留准确术语。"),
    ("absolute-claim", re.compile(r"(?:(?:100%|百分百)\s*(?:保证|确保|准确|正确|可靠|可用|安全|还原|解决)|永不(?:出错|失败|丢失|崩溃|失效)|绝对(?:安全|可靠|准确|有效|不会(?:出错|失败|丢失|崩溃|漏掉))|彻底解决)"), "核对绝对化判断是否有严格证明；若没有，改为实测范围或已知边界。"),
    ("over-personify", re.compile(r"(?:底层脾气|摸透.{0,6}脾气|千叮咛万嘱咐|傻乎乎|焊死在|纹丝不动|脏活累活)"), "确认是否过度拟人或用力过猛；改为平实准确的机制与动作描述。"),
    ("inflated-sig", re.compile(r"(?:标志着|代表着).{0,24}(?:重要|关键|全新)(?:一步|时刻|转折点|新台阶)"), "改为材料已经确认的具体变化或实测结果。"),
    ("inflated-base", re.compile(r"为.{1,24}奠定(?:了)?(?:坚实的?)?基础"), "说明具体产生了什么后续条件或结果。"),
    ("inflated-val", re.compile(r"(?:彰显|凸显|体现)(?:了)?.{0,20}(?:重要性|意义|价值)"), "确认重要性判断是否有材料支持；若空泛则直接删去。"),
    ("vague-source", re.compile(r"(?:业内|行业|专家|观察者)(?:普遍)?(?:认为|指出|表示)"), "写出材料提供的明确来源；没有来源时删除模糊归因。"),
    ("vague-users", re.compile(r"(?:很多|不少|部分)用户(?:认为|指出|表示|反馈)"), "确认用户反馈是否有明确依据；不要替作者编造大众痛点。"),
    ("vague-study", re.compile(r"(?:有|相关|多项|大量)研究(?:均)?(?:表明|显示|指出)"), "写出具体研究或论文来源；无法核实时删去借权威写法。"),
    ("shallow-tail", re.compile(r"(?:从而确保|进而体现|进一步彰显|反映了更深层次)"), "确认尾句是否有真实因果或证据支撑，避免空泛拔高。"),
    ("cliche-closing", re.compile(r"(?:未来可期|迈出(?:了)?(?:至关重要|重要|关键)的一步|开启(?:了)?(?:全新|新的?)篇章)"), "删除通用乐观结尾，改为具体结果、限制边界或下一步安排。"),
    ("challenge-template", re.compile(r"尽管.{0,24}(?:挑战|困难).{0,24}(?:仍|依然|未来)"), "直接说明已确认的限制、结果或后续安排。"),
    ("chat-residue", re.compile(r"(?:当然可以|这是一个(?:非常|很)?好的问题|你说得(?:完全)?正确|希望这对(?:你|您)有帮助|如需更多(?:信息|帮助).{0,8}(?:请)?(?:随时)?(?:告诉我|联系我))"), "删除面向读者成稿中的对话/客服残留。"),
    ("stacked-hedge", re.compile(r"(?:可能|或许|也许|在一定程度上|在某种程度上)[^，。；！？、也或\n]{0,6}(?:可能|或许|也许|在一定程度上|在某种程度上)"), "合并同一子句内的重复限定词，保留一个符合事实确定程度的说法（双分支并列如「可能 A，也可能 B」不在此列）。"),
)

EN_RULES: tuple[Rule, ...] = (
    ("stock-ai-word", re.compile(r"\b(?:delve(?:s|d|ing)?|tapestry|pivotal|watershed\s+moment|game[- ]changer|seamlessly|cutting[- ]edge|unleash(?:es|ed|ing)?|testament\s+to|holistic\s+approach|vibrant\s+(?:ecosystem|community|landscape))\b", re.IGNORECASE), "Review AI stock vocabulary; replace with concrete, exact technical wording if it adds no factual meaning."),
    ("staged-opener", re.compile(r"\b(?:in\s+today['’]s\s+(?:fast[- ]paced|rapidly\s+evolving|digital|modern)\s+(?:world|landscape|era)|with\s+the\s+rapid\s+development\s+of|it\s+is\s+worth\s+noting\s+that|let['’]s\s+dive\s+in|without\s+further\s+ado|in\s+this\s+(?:article|post|guide),?\s+we\s+will\s+(?:explore|discuss|delve)|here['’]s\s+(?:the\s+thing|why\s+this\s+matters|what\s+nobody\s+tells\s+you))\b", re.IGNORECASE), "Cut throat-clearing opener and start directly with the claim, mechanism, or metric."),
    ("absolute-claim", re.compile(r"\b(?:100%\s+guaranteed|never\s+fails|eliminates\s+all\s+(?:bugs|errors|failures))\b", re.IGNORECASE), "Verify whether this absolute claim is strictly proven; otherwise state tested scope and known limits."),
    ("dramatic-closer", re.compile(r"\b(?:that(?:'s|’s|\s+is)\s+the\s+real\s+win|let\s+that\s+sink\s+in|read\s+that\s+again|and\s+that\s+changes\s+everything|the\s+future\s+(?:looks|is)\s+bright)\b", re.IGNORECASE), "Cut dramatic closer or cliché ending; end on a concrete tradeoff, limit, or next step."),
    ("shallow-ing", re.compile(r",\s*(?:thereby\s+)?(?:ensuring\s+seamless|highlighting\s+the\s+importance\s+of|underscoring\s+the\s+(?:need|importance|value)|paving\s+the\s+way\s+for|fostering\s+(?:innovation|collaboration))\b", re.IGNORECASE), "Check whether this trailing -ing clause adds a real mechanism or just inflates significance."),
    ("vague-source", re.compile(r"\b(?:experts?\s+(?:generally\s+)?(?:agree|believe|say|note)|industry\s+observers\s+(?:note|say|point\s+out)|studies\s+(?:have\s+)?show(?:n)?\s+that|many\s+(?:teams|developers|organizations)\s+(?:struggle\s+with|assume))\b", re.IGNORECASE), "Replace vague attribution with a named source/benchmark, or drop the unsupported claim."),
    ("roundabout-verb", re.compile(r"\b(?:serves\s+as\s+a\s+(?:unified\s+)?(?:hub|foundation|cornerstone)|stands\s+as\s+a\s+(?:key|vital|critical)|boasts\s+(?:a\s+)?(?:wide\s+range|support|capabilities))\b", re.IGNORECASE), "Simplify roundabout verb phrase to direct 'is' or 'has'."),
    ("chat-residue", re.compile(r"(?:\b(?:certainly|great\s+question|hope\s+this\s+helps)[!.]|\b(?:feel\s+free\s+to\s+reach\s+out|as\s+an\s+ai\s+language\s+model)\b)", re.IGNORECASE), "Remove chatbot residue from publishable prose."),
    ("stacked-hedge", re.compile(r"\b(?:may|might|could)\s+(?:potentially|possibly|perhaps)\b|\b(?:somewhat|arguably)\s+(?:potentially|possibly)\b", re.IGNORECASE), "Collapse stacked hedges into one accurate qualifier."),
)

# Note: --scene tech and --scene blog share the core bilingual ruleset with no separate regex overrides.
SCENE_RULES: dict[str, tuple[tuple[str, Rule], ...]] = {
    "patent": (
        ("zh", ("patent-macro", re.compile(r"(?:随着|在当前).{0,20}(?:蓬勃发展|数字化转型|赋能千行百业|日新月异)"), "专利背景技术建议删去宏观行业吹嘘，直击现有技术的具体结构/算法缺陷。")),
        ("zh", ("patent-vague-effect", re.compile(r"(?:大幅|显著|极大|全面)(?:提升|提高|优化|改善)(?:了)?(?:系统性能|用户体验|运行效率|整体效果)(?![^，。；\n]{0,16}(?:\d|%|ms|秒|倍))"), "专利有益效果避免空泛形容；请锚定到具体技术手段引发的直接机理变化或标明 [待补充实测数据]。")),
        ("en", ("patent-vague-effect", re.compile(r"\b(?:dramatically|significantly|greatly)\s+(?:improves?|enhances?|boosts?)\s+(?:overall\s+)?(?:system\s+performance|user\s+experience|efficiency)\b", re.IGNORECASE), "Tie patent technical effects to a concrete mechanism or measured metric rather than broad adverbs.")),
    ),
    "report": (
        ("zh", ("report-fluff", re.compile(r"(?:通力配合|持续深耕|稳步推进|圆满完成|积极探索|全力推进|齐心协力|再上新台阶)"), "周报建议删去汇报套话，直接写具体交付物、指标变化、当前状态和阻塞点。")),
        ("en", ("report-fluff", re.compile(r"\b(?:making\s+great\s+progress|driving\s+synergies|moving\s+the\s+needle|going\s+above\s+and\s+beyond)\b", re.IGNORECASE), "Replace status-report filler with concrete deliverables, dates, metrics, or blockers.")),
    ),
    "social": (
        ("zh", ("social-bait", re.compile(r"(?:家人们|听劝|建议收藏|颠覆认知|全网最全|手把手教你|欢迎评论区告诉我)"), "删去营销号流量套话，保留真实观察与克制口吻。")),
        ("en", ("social-bait", re.compile(r"(?:\b(?:unpopular\s+opinion|hot\s+take):|\bagree\?|\b(?:drop\s+a\s+comment|repost\s+if\s+you\s+agree)\b)", re.IGNORECASE), "Remove engagement-bait opener/closer and lead directly with the concrete point.")),
    ),
}

ZH_CONTRAST_RE = re.compile(
    r"(?:(?:不是|不去|不让|不会|并非)[^，。！？\n]{2,28}[，,]?\s*而是|与其说[^，。！？\n]{2,28}[，,]?\s*不如说)"
)
EN_CONTRAST_RE = re.compile(
    r"\b(?:(?:it|this|that)(?:'s|’s|\s+is)\s+not|(?:it|this|that)\s+isn['’]t|(?:they|these|those)\s+aren['’]t|not\s+(?:just|only|merely))\s+(?:(?:just|only|merely)\s+)?[^.,;!\n]{2,48}[,;—-]\s*(?:it(?:'s|’s|\s+is)|they(?:'re|’re|\s+are)|but)\b",
    re.IGNORECASE,
)

# Mechanical patent legal terms synced 1-to-1 with references/scenes/tech-patent-report.md.
# Mechanical count verification only; never replaces claim-scope or antecedent-basis review.
PATENT_LEGAL_ZH_LITERALS: tuple[str, ...] = (
    "本发明",
    "本申请",
    "其特征在于",
    "所述",
    "至少一个",
    "具体实施方式",
    "仅由",
)
PATENT_LEGAL_ZH_COMPOSED_RE = re.compile(r"由[^，。；！？\n]{1,24}组成")
PATENT_LEGAL_EN_RE = re.compile(
    r"\b(?:consisting\s+essentially\s+of|consisting\s+of|comprising|wherein|configured\s+to|plurality\s+of|at\s+least\s+one)\b",
    re.IGNORECASE,
)

FENCE_OPEN_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
URL_RE = re.compile(r"https?://[^\s)\]>\"'，。；、！？）】》」』]+")
VERSION_ID_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:v?\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?|arXiv:\d{4}\.\d{4,5}|S\d{3,4}|P\d{2})(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
PROSE_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")
INLINE_DISPLAY_MATH_RE = re.compile(r"\$\$(.+?)\$\$")
INLINE_MATH_RE = re.compile(r"(?<!\\)\$(?!\$)(?!\s)((?:[^$\n]|\\\$)+?)(?<!\s)(?<!\\)\$(?!\$)(?!\d)")
SPACING_RE = re.compile(r"[\u4e00-\u9fff][A-Za-z0-9]|[A-Za-z0-9][\u4e00-\u9fff]")


def read_text(name: str) -> str:
    return sys.stdin.read().lstrip("\ufeff") if name == "-" else Path(name).read_text(encoding="utf-8-sig")


def load_line_list(path: str | None, *, lower: bool = False) -> list[str]:
    if not path:
        return []
    items: list[str] = []
    for raw in Path(path).read_text(encoding="utf-8-sig").splitlines():
        item = raw.strip()
        if item and not item.startswith("#"):
            items.append(item.lower() if lower else item)
    return items


def _extract_inline_code_spans(line: str) -> tuple[str, list[str]]:
    """Parse single- and multi-backtick Markdown inline code spans on one line."""
    spans: list[str] = []
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            tick_len = j - i
            close_pos = _find_matching_backticks(line, j, tick_len)
            if close_pos != -1:
                content = line[j:close_pos]
                if len(content) >= 2 and content.startswith(" ") and content.endswith(" ") and content.strip():
                    content = content[1:-1]
                spans.append(content)
                out.append(" ")
                i = close_pos + tick_len
                continue
            out.append(line[i:j])
            i = j
        else:
            out.append(line[i])
            i += 1
    return "".join(out), spans


def _find_matching_backticks(line: str, start: int, tick_len: int) -> int:
    i = start
    n = len(line)
    while i < n:
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            if j - i == tick_len:
                return i
            i = j
        else:
            i += 1
    return -1


def _strip_html_comments_stateful(line: str, in_comment: bool) -> tuple[str, bool]:
    """Strip single- and multi-line HTML comments while tracking comment state across lines."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if in_comment:
            end = line.find("-->", i)
            if end == -1:
                return "".join(out), True
            in_comment = False
            i = end + 3
        else:
            start = line.find("<!--", i)
            if start == -1:
                out.append(line[i:])
                return "".join(out), False
            out.append(line[i:start])
            in_comment = True
            i = start + 4
    return "".join(out), in_comment


def parse_document_regions(text: str) -> DocumentRegions:
    """Single region parser shared by style scanning (skip protected) and preservation (verbatim compare)."""
    raw_lines = text.splitlines()
    frontmatter: list[str] = []
    code_fences: list[str] = []
    display_math: list[str] = []
    inline_math: list[str] = []
    inline_code: list[str] = []
    raw_prose_lines: list[tuple[int, str]] = []
    visible_prose_lines: list[tuple[int, str]] = []

    in_frontmatter = False
    fm_buf: list[str] = []

    fence_char = ""
    fence_len = 0
    fence_buf: list[str] = []

    in_math = False
    math_buf: list[str] = []

    in_script = False
    in_comment = False

    for number, raw in enumerate(raw_lines, start=1):
        stripped = raw.strip()

        if number == 1 and stripped == "---":
            in_frontmatter = True
            fm_buf = [raw]
            continue
        if in_frontmatter:
            fm_buf.append(raw)
            if stripped in ("---", "..."):
                frontmatter.append("\n".join(fm_buf))
                in_frontmatter = False
                fm_buf = []
            continue

        if fence_char:
            fence_buf.append(raw)
            close_re = re.compile(rf"^\s{{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$")
            if close_re.match(raw):
                code_fences.append("\n".join(fence_buf))
                fence_char = ""
                fence_len = 0
                fence_buf = []
            continue

        m_open = FENCE_OPEN_RE.match(raw)
        if m_open and not in_math and not in_script and not in_comment:
            marker = m_open.group(1)
            info = m_open.group(2)
            # Backtick info strings cannot contain backticks (CommonMark rule).
            if not (marker[0] == "`" and "`" in info):
                fence_char = marker[0]
                fence_len = len(marker)
                fence_buf = [raw]
                continue

        if stripped == "$$" and not in_script and not in_comment:
            if not in_math:
                in_math = True
                math_buf = [raw]
            else:
                math_buf.append(raw)
                display_math.append("\n".join(math_buf))
                in_math = False
                math_buf = []
            continue
        if in_math:
            math_buf.append(raw)
            continue

        if not in_comment and re.search(r"<(script|style)\b", raw, flags=re.IGNORECASE):
            in_script = True
        if in_script:
            if re.search(r"</(script|style)>", raw, flags=re.IGNORECASE):
                in_script = False
            continue

        no_comment, in_comment = _strip_html_comments_stateful(raw, in_comment)
        if not no_comment.strip():
            continue

        raw_prose_lines.append((number, no_comment))

        # Parse inline code first so `$` inside code spans is never treated as math.
        without_code, line_code_spans = _extract_inline_code_spans(no_comment)
        inline_code.extend(line_code_spans)

        # Extract single-line $$...$$ display math spans
        for m_dm in INLINE_DISPLAY_MATH_RE.finditer(without_code):
            display_math.append(m_dm.group(0))
        without_dmath = INLINE_DISPLAY_MATH_RE.sub(" ", without_code)

        # Extract inline $...$ math spans
        for m_im in INLINE_MATH_RE.finditer(without_dmath):
            inline_math.append(m_im.group(0))
        without_math = INLINE_MATH_RE.sub(" ", without_dmath)

        without_tags = re.sub(r"<[^>]+>", " ", without_math)
        visible = html.unescape(re.sub(r"\s+", " ", without_tags)).strip()
        if visible:
            visible_prose_lines.append((number, visible))

    if in_frontmatter and fm_buf:
        frontmatter.append("\n".join(fm_buf))
    if fence_char and fence_buf:
        code_fences.append("\n".join(fence_buf))
    if in_math and math_buf:
        display_math.append("\n".join(math_buf))

    return DocumentRegions(
        frontmatter=frontmatter,
        code_fences=code_fences,
        display_math=display_math,
        inline_math=inline_math,
        inline_code=inline_code,
        raw_prose_lines=raw_prose_lines,
        visible_prose_lines=visible_prose_lines,
    )


def _normalize_number(raw_num: str) -> str:
    """Normalize valid thousand-separator commas (e.g., 1,000 -> 1000) without NLP guessing."""
    return raw_num.replace(",", "")


def extract_anchors(regions: DocumentRegions, scene: str = "general") -> dict[str, Counter[str]]:
    """Extract deterministic anchor multisets from parsed document regions."""
    urls: Counter[str] = Counter()
    inline_code: Counter[str] = Counter(s.strip() for s in regions.inline_code if s.strip())
    versions_and_ids: Counter[str] = Counter()
    numbers: Counter[str] = Counter()
    patent_legal: Counter[str] = Counter()

    for _, raw in regions.raw_prose_lines:
        no_code, _ = _extract_inline_code_spans(raw)
        for u in URL_RE.findall(no_code):
            urls[u.rstrip(".,;:")] += 1

    for _, line in regions.visible_prose_lines:
        no_url = URL_RE.sub(" ", line)

        for vid in VERSION_ID_RE.findall(no_url):
            versions_and_ids[vid] += 1

        # Strip heading marker and ONLY explicit ordinal numbering (e.g. `## 1. Title` or `## 1、标题`),
        # preserving factual numbers in titles like `# 24 小时回滚窗口`.
        num_surface = re.sub(r"^\s*#{1,6}\s*(?:\d+(?:\.\d+)*[.、)]\s+)?", "", no_url)
        num_surface = re.sub(r"^\s*[-*+]\s+", "", num_surface)
        num_surface = re.sub(r"^\s*\d+[.、)]\s+", "", num_surface)
        num_surface = VERSION_ID_RE.sub(" ", num_surface)

        for num in PROSE_NUMBER_RE.findall(num_surface):
            numbers[_normalize_number(num)] += 1

        if scene == "patent":
            for term in PATENT_LEGAL_ZH_LITERALS:
                cnt = no_url.count(term)
                if cnt:
                    patent_legal[term] += cnt
            composed_cnt = len(PATENT_LEGAL_ZH_COMPOSED_RE.findall(no_url))
            if composed_cnt:
                patent_legal["由…组成"] += composed_cnt
            for m_en in PATENT_LEGAL_EN_RE.finditer(no_url):
                key = re.sub(r"\s+", " ", m_en.group(0).lower())
                patent_legal[key] += 1

    return {
        "urls": urls,
        "inline_code": inline_code,
        "versions_and_ids": versions_and_ids,
        "numbers": numbers,
        "patent_legal": patent_legal,
    }


def _count_visible_terms(regions: DocumentRegions, required_terms: list[str]) -> Counter[str]:
    """Count mandatory terms in visible prose and inline code (HTML comments, code fences, and frontmatter excluded)."""
    joined = "\n".join(re.sub(r"<[^>]+>", " ", raw) for _, raw in regions.raw_prose_lines)
    counts: Counter[str] = Counter()
    for term in required_terms:
        counts[term] = joined.count(term)
    return counts


def _diff_protected_blocks(before: DocumentRegions, after: DocumentRegions) -> dict[str, str]:
    diffs: dict[str, str] = {}
    for field in ("frontmatter", "code_fences", "display_math", "inline_math"):
        b_list: list[str] = getattr(before, field)
        a_list: list[str] = getattr(after, field)
        if b_list != a_list:
            diffs[field] = f"changed (before={len(b_list)} block(s), after={len(a_list)} block(s))"
    return diffs


def verify_preservation(
    before_text: str,
    after_text: str,
    scene: str = "general",
    required_terms: list[str] | None = None,
) -> dict[str, object]:
    """Compare protected blocks verbatim and anchor/term multisets across edits."""
    before_regions = parse_document_regions(before_text)
    after_regions = parse_document_regions(after_text)

    protected_diffs = _diff_protected_blocks(before_regions, after_regions)
    before_anchors = extract_anchors(before_regions, scene=scene)
    after_anchors = extract_anchors(after_regions, scene=scene)

    dropped: dict[str, list[str]] = {}
    added: dict[str, list[str]] = {}

    for key in ("urls", "inline_code", "versions_and_ids", "numbers", "patent_legal"):
        b_cnt = before_anchors[key]
        a_cnt = after_anchors[key]
        key_dropped: list[str] = []
        key_added: list[str] = []
        for item in sorted(set(b_cnt) | set(a_cnt)):
            bc, ac = b_cnt[item], a_cnt[item]
            if ac < bc:
                key_dropped.append(f"{item} ({bc} -> {ac})" if bc > 1 or ac > 0 else item)
            elif ac > bc:
                key_added.append(f"{item} ({bc} -> {ac})")
        if key_dropped:
            dropped[key] = key_dropped
        if key_added:
            added[key] = key_added

    if required_terms:
        b_terms = _count_visible_terms(before_regions, required_terms)
        a_terms = _count_visible_terms(after_regions, required_terms)
        term_dropped: list[str] = []
        for term in sorted(set(required_terms)):
            bc, ac = b_terms[term], a_terms[term]
            if ac == 0:
                term_dropped.append(f"{term} ({bc} -> 0)" if bc > 0 else f"{term} (absent)")
            elif ac < bc:
                term_dropped.append(f"{term} ({bc} -> {ac})")
        if term_dropped:
            dropped["required_terms"] = term_dropped

    ok = not protected_diffs and not dropped and not added
    return {
        "ok": ok,
        "protected_blocks": protected_diffs,
        "dropped": dropped,
        "added": added,
        "before_counts": {k: sum(v.values()) for k, v in before_anchors.items()},
        "after_counts": {k: sum(v.values()) for k, v in after_anchors.items()},
        "semantic_note": "Deterministic check covers protected blocks and anchor multisets only; verify units, attribution, negation, completion state, and claim scope semantically.",
    }


def check_required_terms_standalone(text: str, required_terms: list[str]) -> dict[str, object]:
    regions = parse_document_regions(text)
    counts = _count_visible_terms(regions, required_terms)
    missing = sorted(term for term, cnt in counts.items() if cnt == 0)
    return {
        "ok": not missing,
        "protected_blocks": {},
        "dropped": {"required_terms": [f"{t} (absent)" for t in missing]} if missing else {},
        "added": {},
        "semantic_note": "Standalone visible-prose term presence check (HTML comments and code blocks excluded).",
    }


def detect_languages(lines: list[tuple[int, str]], mode: str) -> set[str]:
    if mode == "zh":
        return {"zh"}
    if mode == "en":
        return {"en"}
    if mode == "both":
        return {"zh", "en"}
    joined = " ".join(line for _, line in lines)
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", joined))
    en_words_3plus = re.findall(r"\b[A-Za-z]{3,}\b", joined)
    en_words_2plus = re.findall(r"\b[A-Za-z]{2,}\b", joined)
    langs: set[str] = set()
    if cjk_count >= 1:
        langs.add("zh")
    if len(en_words_3plus) >= 1 or len(en_words_2plus) >= 3:
        langs.add("en")
    return langs or {"zh", "en"}


def count_prose_units(lines: list[tuple[int, str]]) -> dict[str, int]:
    joined = " ".join(line for _, line in lines)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", joined))
    en_words = len(re.findall(r"\b[A-Za-z0-9_'-]+\b", joined))
    return {"lines": len(lines), "cjk_chars": cjk, "en_words": en_words, "total_chars": len(joined)}


def is_whitelisted(matched_text: str, whitelist: list[str]) -> bool:
    lowered = matched_text.lower()
    return any(w in lowered for w in whitelist)


def analyze_text(
    text: str,
    file_label: str = "<input>",
    lang_mode: str = "auto",
    scene: str = "general",
    whitelist: list[str] | None = None,
    check_spacing: bool = False,
) -> tuple[list[WarningHit], dict[str, int], set[str]]:
    wl = whitelist or []
    regions = parse_document_regions(text)
    lines = regions.visible_prose_lines
    langs = detect_languages(lines, lang_mode)
    stats = count_prose_units(lines)
    hits: list[WarningHit] = []

    zh_contrast_hits: list[tuple[int, str]] = []
    en_contrast_hits: list[tuple[int, str]] = []
    em_dash_lines: list[tuple[int, str]] = []

    active_rules: list[tuple[str, Rule]] = []
    if "zh" in langs:
        active_rules.extend(("zh", r) for r in ZH_RULES)
    if "en" in langs:
        active_rules.extend(("en", r) for r in EN_RULES)
    for r_lang, r in SCENE_RULES.get(scene, ()):
        if r_lang in langs:
            active_rules.append((r_lang, r))

    for line_no, line in lines:
        for r_lang, (category, pattern, suggestion) in active_rules:
            matched_non_whitelisted = False
            for match in pattern.finditer(line):
                if not is_whitelisted(match.group(0), wl):
                    matched_non_whitelisted = True
                    break
            if matched_non_whitelisted:
                hits.append(WarningHit(file_label, line_no, r_lang, category, line, suggestion))

        if "zh" in langs:
            for m_zh in ZH_CONTRAST_RE.finditer(line):
                if not is_whitelisted(m_zh.group(0), wl):
                    zh_contrast_hits.append((line_no, line))
            if check_spacing:
                no_url_line = URL_RE.sub(" ", line)
                if SPACING_RE.search(no_url_line):
                    hits.append(
                        WarningHit(
                            file_label,
                            line_no,
                            "zh",
                            "cjk-spacing",
                            line,
                            "中文与英文或数字之间建议留一个半角空格（如「从 12.8% 升至 39.0%」）。",
                        )
                    )
        if "en" in langs:
            for m_en in EN_CONTRAST_RE.finditer(line):
                if not is_whitelisted(m_en.group(0), wl):
                    en_contrast_hits.append((line_no, line))
            if "—" in line and "——" not in line:
                em_dash_lines.append((line_no, line))

    if len(zh_contrast_hits) >= 2:
        msg = (
            f"全文多处出现「不是/不会/与其说 A，而是/不如说 B」反差对仗（共 {len(zh_contrast_hits)} 处）；"
            "若属于假对比请直接陈述事实，承载独立诊断或真实纠偏时可保留。"
        )
        seen_zh_lines: set[int] = set()
        for line_no, line in zh_contrast_hits:
            if line_no not in seen_zh_lines:
                seen_zh_lines.add(line_no)
                hits.append(WarningHit(file_label, line_no, "zh", "contrast-template", line, msg))

    if len(en_contrast_hits) >= 2:
        msg = (
            f"Repeated 'Not (just) X, but Y' contrast pattern ({len(en_contrast_hits)} occurrences); "
            "state the positive point directly unless correcting a real misconception."
        )
        seen_en_lines: set[int] = set()
        for line_no, line in en_contrast_hits:
            if line_no not in seen_en_lines:
                seen_en_lines.add(line_no)
                hits.append(WarningHit(file_label, line_no, "en", "contrast-template", line, msg))

    if "en" in langs and len(em_dash_lines) >= 4 and len(em_dash_lines) / max(len(lines), 1) > 0.35:
        msg = (
            f"High em-dash density ({len(em_dash_lines)}/{len(lines)} lines); "
            "replace most em-dashes with periods, commas, or parentheses."
        )
        for line_no, line in em_dash_lines[:3]:
            hits.append(WarningHit(file_label, line_no, "en", "em-dash-density", line, msg))

    hits.sort(key=lambda h: (h.line, h.category))
    return hits, stats, langs


def self_test() -> int:
    zh_bad = "\n".join((
        "在当今快速变化的时代下，团队需要持续赋能核心抓手。",
        "随着人工智能技术的飞速发展，工具越来越多。",
        "值得注意的是，该接口已经上线。",
        "下面我用大白话把这套架构掰开揉碎讲清楚。",
        "这个功能秒出结果，在同类工具里属于绝杀。",
        "这个工具随附了无头浏览器脚本，用来量测页面观感。",
        "与其说这是升级，不如说是一场范式转移。",
        "它不是普通的模板工具，而是重做整套流程的新方案。",
        "业内普遍认为，这种架构更可靠。",
        "产品完成升级，未来可期。",
        "希望这对你有帮助。",
        "这项改动可能在一定程度上或许会影响延迟。",
    ))
    zh_good = "\n".join((
        "---",
        "title: 在当今快速变化的时代下",
        "---",
        "````markdown",
        "```python",
        "# 未来可期 delve tapestry",
        "print('赋能')",
        "```",
        "````",
        "<!-- 未来可期 delve -->",
        "$$",
        "E = mc^2",
        "$$",
        "阈值为 $x < 3$，详见说明。",
        "2026 年 11 月升级后，多智能体框架在测试集上的得分从 12.8% 升至 39.0%。",
        "磁盘使用率可能超过阈值，也可能下降。",
        "为什么避免多个智能体同时修改同一片代码？CooperBench（652 项任务）显示成功率会下降约 30%。",
        "这次调整不是为了把篇幅硬压短，而是删掉没有依据的客套话。",
        "容器宽度设为 100%，在窄屏下自动折行。",
    ))

    en_bad = "\n".join((
        "In today's fast-paced digital world, teams need to delve into a vibrant ecosystem.",
        "This isn't just a linter, it's a guardrail for your workflow.",
        "It's not merely a CLI, but a new way of shipping code.",
        "The service boasts support for retries, thereby ensuring seamless scalability.",
        "Experts generally agree that smaller diffs ship faster.",
        "In this article, we will explore caching.",
        "This tool is 100% guaranteed to work on every platform.",
        "Let that sink in.",
        "Certainly! Hope this helps!",
        "This change may potentially improve startup latency.",
    ))
    en_good = "\n".join((
        "Without changing model weights, switching to the multi-agent runner raised pass rate from 12.8% to 39.0%.",
        "The timeout happened during TLS handshake, not DNS resolution.",
        "Pricing runs from $5 to $10 per seat — clear and predictable.",
        "The cache reader verifies ``lastSeq`` and reads only new records.",
    ))

    failures: list[str] = []
    zh_bad_hits, _, _ = analyze_text(zh_bad, "zh_bad", lang_mode="zh")
    zh_good_hits, _, _ = analyze_text(zh_good, "zh_good", lang_mode="zh")
    en_bad_hits, _, _ = analyze_text(en_bad, "en_bad", lang_mode="en")
    en_good_hits, _, _ = analyze_text(en_good, "en_good", lang_mode="en")

    if {h.line for h in zh_bad_hits} != set(range(1, len(zh_bad.splitlines()) + 1)):
        failures.append(f"zh_bad missed lines: {set(range(1, len(zh_bad.splitlines()) + 1)) - {h.line for h in zh_bad_hits}}")
    if zh_good_hits:
        failures.append(f"zh_good false positives: {zh_good_hits}")
    if {h.line for h in en_bad_hits} != set(range(1, len(en_bad.splitlines()) + 1)):
        failures.append(f"en_bad missed lines: {set(range(1, len(en_bad.splitlines()) + 1)) - {h.line for h in en_bad_hits}}")
    if en_good_hits:
        failures.append(f"en_good false positives: {en_good_hits}")

    # Preservation multiset + protected block checks
    p_before = "```py\ntimeout=24\n```\n重试间隔 24 秒；缓存 TTL 24 小时。阈值为 $x < 3$。A device consisting of a controller."
    p_after_bad = "```py\ntimeout=7\n```\n重试间隔 24 秒。阈值为 $x > 3$。A device comprising a controller."
    p_rep = verify_preservation(p_before, p_after_bad, scene="patent")
    if (
        p_rep["ok"]
        or "code_fences" not in p_rep["protected_blocks"]  # type: ignore[operator]
        or "inline_math" not in p_rep["protected_blocks"]  # type: ignore[operator]
        or "numbers" not in p_rep["dropped"]  # type: ignore[operator]
        or "patent_legal" not in p_rep["dropped"]  # type: ignore[operator]
        or "patent_legal" not in p_rep["added"]  # type: ignore[operator]
    ):
        failures.append(f"preservation regression failed: {p_rep}")

    if failures:
        print("FAIL  otto-humanize lint self-test")
        for f in failures:
            print(f"      {f}")
        return 1
    print("PASS  otto-humanize lint self-test (ZH + EN + Protected Blocks + Multiset Preservation + Patent)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Bilingual (ZH/EN), scene-aware prose reviewer and deterministic preservation checker for otto-humanize. "
            "Note: --scene tech and --scene blog share the core ruleset; patent/report/social add scene-specific checks."
        )
    )
    parser.add_argument("files", nargs="*", help="UTF-8 files to scan, or - for stdin")
    parser.add_argument("--lang", choices=("auto", "zh", "en", "both"), default="auto", help="Language ruleset (default: auto)")
    parser.add_argument("--scene", choices=("general", "tech", "patent", "report", "blog", "social"), default="general", help="Scene ruleset")
    parser.add_argument("--whitelist", help="Optional newline-separated whitelist file")
    parser.add_argument("--terms", help="Optional newline-separated mandatory terminology file (checked on visible prose only)")
    parser.add_argument("--term", action="append", default=[], help="Mandatory term to verify verbatim in visible prose (repeatable)")
    parser.add_argument("--compare", help="Before-edit file to compare hits and length deltas against the target file (single target only)")
    parser.add_argument("--verify-preservation", metavar="BEFORE_FILE", help="Verify protected blocks verbatim and anchor multisets against BEFORE_FILE (single target only)")
    parser.add_argument("--strict-preservation", action="store_true", help="Exit with code 2 if preservation or mandatory-term checks fail (requires --verify-preservation or --term/--terms)")
    parser.add_argument("--check-spacing", action="store_true", help="Also flag missing spaces between Chinese characters and ASCII letters/digits")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in regression tests")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.files:
        parser.error("provide one or more files, or use --self-test")

    whitelist = load_line_list(args.whitelist, lower=True)
    required_terms = load_line_list(args.terms, lower=False) + [t.strip() for t in args.term if t.strip()]

    if (args.compare or args.verify_preservation or required_terms) and len(args.files) != 1:
        parser.error("--compare, --verify-preservation, and --term/--terms require exactly one target file")
    if args.strict_preservation and not (args.verify_preservation or required_terms):
        parser.error("--strict-preservation requires --verify-preservation and/or --term/--terms")

    all_hits: list[WarningHit] = []
    file_summaries: list[dict[str, object]] = []
    first_content = ""

    for idx, name in enumerate(args.files):
        content = read_text(name)
        if idx == 0:
            first_content = content
        hits, stats, langs = analyze_text(
            content,
            name,
            args.lang,
            args.scene,
            whitelist,
            check_spacing=args.check_spacing,
        )
        all_hits.extend(hits)
        file_summaries.append({
            "file": name,
            "detected_langs": sorted(langs),
            "scene": args.scene,
            "stats": stats,
            "hit_count": len(hits),
        })

    before_path = args.verify_preservation or args.compare
    compare_summary: dict[str, object] | None = None
    preservation_report: dict[str, object] | None = None

    if before_path:
        before_content = read_text(before_path)
        before_hits, before_stats, _ = analyze_text(
            before_content,
            before_path,
            args.lang,
            args.scene,
            whitelist,
            check_spacing=args.check_spacing,
        )
        after_first_stats = file_summaries[0]["stats"]
        after_first_hits = file_summaries[0]["hit_count"]
        assert isinstance(after_first_stats, dict) and isinstance(after_first_hits, int)
        before_chars = max(before_stats["total_chars"], 1)
        after_chars = int(after_first_stats["total_chars"])
        length_delta_pct = round((after_chars - before_chars) / before_chars * 100.0, 1)
        compare_summary = {
            "before_file": before_path,
            "after_file": args.files[0],
            "hits_before": len(before_hits),
            "hits_after": after_first_hits,
            "hits_delta": after_first_hits - len(before_hits),
            "chars_before": before_chars,
            "chars_after": after_chars,
            "length_delta_pct": length_delta_pct,
            "shrinkage_warning": length_delta_pct < -35.0,
        }

    # Always run preservation or standalone term check independently of --compare!
    if args.verify_preservation:
        preservation_report = verify_preservation(
            read_text(args.verify_preservation),
            first_content,
            scene=args.scene,
            required_terms=required_terms,
        )
    elif required_terms:
        preservation_report = check_required_terms_standalone(first_content, required_terms)

    preservation_failed = bool(preservation_report and not preservation_report["ok"])

    if args.json:
        payload = {
            "summaries": file_summaries,
            "compare": compare_summary,
            "preservation": preservation_report,
            "hits": [asdict(h) for h in all_hits],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2 if (args.strict_preservation and preservation_failed) else 0

    for h in all_hits:
        print(f"WARN  [{h.lang}/{h.category}] {h.file}:{h.line}: {h.text}\n      -> {h.suggestion}")
    if not all_hits:
        print(f"PASS  no wording hints matched (scene={args.scene}; does not guarantee zero AI style)")
    if compare_summary:
        print(
            f"\nDIFF  hits: {compare_summary['hits_before']} -> {compare_summary['hits_after']} "
            f"({compare_summary['hits_delta']:+d}) | chars: {compare_summary['chars_before']} -> "
            f"{compare_summary['chars_after']} ({compare_summary['length_delta_pct']:+.1f}%)"
        )
        if compare_summary["shrinkage_warning"]:
            print("      NOTE: Text shrank by >35%; double-check that no facts, conditions, or caveats were dropped.")
    if preservation_report:
        if preservation_report["ok"]:
            print("PASS  preservation check (no protected-block or anchor-count drift; verify units, attribution, negation, and status semantically)")
        else:
            print("ALERT preservation check detected drift:")
            for block_cat, desc in preservation_report["protected_blocks"].items():  # type: ignore[union-attr]
                print(f"      - protected/{block_cat}: {desc}")
            for cat, items in preservation_report["dropped"].items():  # type: ignore[union-attr]
                print(f"      - dropped/{cat}: {', '.join(items)}")
            for cat, items in preservation_report["added"].items():  # type: ignore[union-attr]
                print(f"      - added/{cat}: {', '.join(items)}")
    return 2 if (args.strict_preservation and preservation_failed) else 0


if __name__ == "__main__":
    raise SystemExit(main())
