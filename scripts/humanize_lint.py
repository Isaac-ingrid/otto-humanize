#!/usr/bin/env python3
"""Bilingual (ZH/EN), scene-aware prose review and preservation-check script for otto-humanize.

Suggests AI clichés, translationese, hype, and vague claims to review in context,
and verifies deterministic preservation of numbers, versions, URLs, inline code,
patent legal terms, and mandatory terminology across edits.
Standard library only. Never edits files automatically.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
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


ZH_RULES: tuple[Rule, ...] = (
    ("buzzword", re.compile(r"(?:赋能|撬动|抓手|沉淀价值|价值落地|底层逻辑|组合拳|形成闭环)"), "确认这些黑话是否说明了具体动作或结果；若没有，直接写出具体做法与变化。"),
    ("staged-opener", re.compile(r"(?:原因很简单|原因很现实|真正重要的是|真正的关键是|这不仅仅?是|从更大的角度看)"), "确认领起语是否承担必要论证；若只是起跑式铺垫，直接陈述事实或判断。"),
    ("vague-pain", re.compile(r"很具体的(?:痛点|问题)"), "直接写出具体是什么问题，避免空泛占位短语。"),
    ("macro-bg", re.compile(r"(?:在当今|在当前).{0,16}(?:时代|背景|环境|浪潮)下"), "确认宏观背景是否必要；否则直接切入具体事实或问题。"),
    ("macro-trend", re.compile(r"随着.{0,18}(?:不断|持续|飞速|快速)(?:发展|演变|变化|普及)"), "确认趋势与后文是否存在直接因果；否则删除空洞开场。"),
    ("filler-lead", re.compile(r"(?:值得注意的是|需要指出的是|毋庸置疑|不可否认的是?)"), "删除没有承担限定或转折作用的固定领起语。"),
    ("self-praise", re.compile(r"(?:大白话|通俗易懂|掰开揉碎)"), "删除自我标榜表达，直接把事情讲清楚。"),
    ("fake-qa", re.compile(r"(?:常被问到|经常有人问|顺带回答一个)"), "确认提问是否有真实依据；若只是自问自答过渡，直接陈述问题或观点。"),
    ("hype", re.compile(r"(?:秒出|秒改|绝杀|降维打击|一家通吃|护城河|王炸|封神|炸裂|拉满|真香|血泪教训|保姆级|干货满满|绝绝子|冲就完了)"), "确认是否属于夸张推销或短视频修辞；改为平实具体的效果与适用边界。"),
    ("forced-slang", re.compile(r"(?:老毛病|死图|露馅|白折腾|稳稳当当|瞎画|瞎猜|干巴巴|翻车|一鱼两吃)"), "确认是否为了接地气而生造短视频俚语；需要平实语域时改为准确动宾表达。"),
    ("translationese", re.compile(r"(?:随附|观感|肌理|策展|量测|无头浏览器)"), "确认是否属于外文直译腔或说明书术语外泄；面向大众时改为「自带/内置」「视觉效果」「质感」「筛选整理」「测量/分析」「后台浏览器渲染」。"),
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
    ("stacked-hedge", re.compile(r"(?:可能|或许|也许|在一定程度上|在某种程度上).{0,8}(?:可能|或许|也许|在一定程度上|在某种程度上)"), "合并重复限定词，保留一个符合事实确定程度的说法。"),
)

EN_RULES: tuple[Rule, ...] = (
    ("stock-ai-word", re.compile(r"\b(?:delve(?:s|d|ing)?|tapestry|pivotal|watershed\s+moment|game[- ]changer|seamlessly|cutting[- ]edge|unleash(?:es|ed|ing)?|testament\s+to|holistic\s+approach|vibrant\s+(?:ecosystem|community|landscape))\b", re.IGNORECASE), "Review AI stock vocabulary; replace with concrete, exact technical wording if it adds no factual meaning."),
    ("staged-opener", re.compile(r"\b(?:in\s+today['’]s\s+(?:fast[- ]paced|rapidly\s+evolving|digital|modern)\s+(?:world|landscape|era)|with\s+the\s+rapid\s+development\s+of|it\s+is\s+worth\s+noting\s+that|let['’]s\s+dive\s+in|without\s+further\s+ado|here['’]s\s+(?:the\s+thing|why\s+this\s+matters|what\s+nobody\s+tells\s+you))\b", re.IGNORECASE), "Cut throat-clearing opener and start directly with the claim, mechanism, or metric."),
    ("dramatic-closer", re.compile(r"\b(?:that(?:'s|’s|\s+is)\s+the\s+real\s+win|let\s+that\s+sink\s+in|read\s+that\s+again|and\s+that\s+changes\s+everything|the\s+future\s+(?:looks|is)\s+bright)\b", re.IGNORECASE), "Cut dramatic closer or cliché ending; end on a concrete tradeoff, limit, or next step."),
    ("shallow-ing", re.compile(r",\s*(?:thereby\s+)?(?:ensuring\s+seamless|highlighting\s+the\s+importance\s+of|underscoring\s+the\s+(?:need|importance|value)|paving\s+the\s+way\s+for|fostering\s+(?:innovation|collaboration))\b", re.IGNORECASE), "Check whether this trailing -ing clause adds a real mechanism or just inflates significance."),
    ("vague-source", re.compile(r"\b(?:experts?\s+(?:generally\s+)?(?:agree|believe|say|note)|industry\s+observers\s+(?:note|say|point\s+out)|studies\s+(?:have\s+)?show(?:n)?\s+that|many\s+(?:teams|developers|organizations)\s+(?:struggle\s+with|assume))\b", re.IGNORECASE), "Replace vague attribution with a named source/benchmark, or drop the unsupported claim."),
    ("roundabout-verb", re.compile(r"\b(?:serves\s+as\s+a\s+(?:unified\s+)?(?:hub|foundation|cornerstone)|stands\s+as\s+a\s+(?:key|vital|critical)|boasts\s+(?:a\s+)?(?:wide\s+range|support|capabilities))\b", re.IGNORECASE), "Simplify roundabout verb phrase to direct 'is' or 'has'."),
    ("chat-residue", re.compile(r"(?:\b(?:certainly|great\s+question|hope\s+this\s+helps)[!.]|\b(?:feel\s+free\s+to\s+reach\s+out|as\s+an\s+ai\s+language\s+model)\b)", re.IGNORECASE), "Remove chatbot residue from publishable prose."),
    ("stacked-hedge", re.compile(r"\b(?:may|might|could)\s+(?:potentially|possibly|perhaps)\b|\b(?:somewhat|arguably)\s+(?:potentially|possibly)\b", re.IGNORECASE), "Collapse stacked hedges into one accurate qualifier."),
)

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

ZH_CONTRAST_RE = re.compile(r"(?:不是|不去|不让|不会|并非)[^，。！？\n]{2,28}[，,]?\s*而是")
EN_CONTRAST_RE = re.compile(
    r"\b(?:(?:it|this|that)(?:'s|’s|\s+is)\s+not|(?:it|this|that)\s+isn['’]t|(?:they|these|those)\s+aren['’]t|not\s+(?:just|only|merely))\s+(?:(?:just|only|merely)\s+)?[^.,;!\n]{2,48}[,;—-]\s*(?:it(?:'s|’s|\s+is)|they(?:'re|’re|\s+are)|but)\b",
    re.IGNORECASE,
)

PATENT_LEGAL_ZH: tuple[str, ...] = (
    "本发明",
    "本申请",
    "其特征在于",
    "所述",
    "至少一个",
    "具体实施方式",
)
PATENT_LEGAL_EN: tuple[str, ...] = (
    "comprising",
    "wherein",
    "configured to",
    "plurality of",
    "at least one",
)

URL_RE = re.compile(r"https?://[^\s)\]>\"'，。；、！？）】》」』]+")
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
VERSION_ID_RE = re.compile(
    r"\b(?:v?\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?|arXiv:\d{4}\.\d{4,5}|S\d{3,4}|P\d{2})\b",
    re.IGNORECASE,
)
PROSE_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")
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


def prose_lines_raw(text: str) -> list[tuple[int, str]]:
    """Return non-empty lines outside YAML frontmatter, code fences, display math, and HTML scripts."""
    raw_lines = text.splitlines()
    lines: list[tuple[int, str]] = []
    in_fence = False
    in_math = False
    in_script = False
    in_frontmatter = False

    for number, raw in enumerate(raw_lines, start=1):
        stripped = raw.strip()
        if number == 1 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped in ("---", "..."):
                in_frontmatter = False
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped == "$$":
            in_math = not in_math
            continue
        if in_math:
            continue
        if re.search(r"<(script|style)\b", raw, flags=re.IGNORECASE):
            in_script = True
        if in_script:
            if re.search(r"</(script|style)>", raw, flags=re.IGNORECASE):
                in_script = False
            continue
        if stripped:
            lines.append((number, raw))
    return lines


def visible_lines(text: str) -> list[tuple[int, str]]:
    """Extract visible prose text with inline math, HTML tags, and inline code removed."""
    lines: list[tuple[int, str]] = []
    for number, raw in prose_lines_raw(text):
        cleaned = re.sub(r"\$\$[^$]+\$\$", " ", raw)
        cleaned = re.sub(r"<[^>]+>", " ", cleaned)
        cleaned = INLINE_CODE_RE.sub(" ", cleaned)
        visible = html.unescape(re.sub(r"\s+", " ", cleaned)).strip()
        if visible:
            lines.append((number, visible))
    return lines


def extract_anchors(text: str, scene: str = "general") -> dict[str, set[str]]:
    """Extract deterministic factual anchors from prose for edit preservation checks."""
    urls: set[str] = set()
    inline_code: set[str] = set()
    versions_and_ids: set[str] = set()
    numbers: set[str] = set()
    patent_legal: set[str] = set()

    for _, raw in prose_lines_raw(text):
        for u in URL_RE.findall(raw):
            urls.add(u.rstrip(".,;:"))
        for code in INLINE_CODE_RE.findall(raw):
            token = code.strip()
            if token:
                inline_code.add(token)

        no_code = INLINE_CODE_RE.sub(" ", raw)
        no_url = URL_RE.sub(" ", no_code)
        no_math = re.sub(r"\$\$[^$]+\$\$", " ", no_url)
        no_tags = re.sub(r"<[^>]+>", " ", no_math)

        for vid in VERSION_ID_RE.findall(no_tags):
            versions_and_ids.add(vid)

        # Strip heading / ordered-list ordinal prefixes so renumbering does not look like a factual drop.
        num_surface = re.sub(r"^\s*#{1,6}\s*(?:\d+(?:\.\d+)*[.、\s]*)?", "", no_tags)
        num_surface = re.sub(r"^\s*[-*+]\s+", "", num_surface)
        num_surface = re.sub(r"^\s*\d+[.、)]\s+", "", num_surface)
        num_surface = VERSION_ID_RE.sub(" ", num_surface)

        for num in PROSE_NUMBER_RE.findall(num_surface):
            numbers.add(num)

        if scene == "patent":
            for term in PATENT_LEGAL_ZH:
                if term in no_tags:
                    patent_legal.add(term)
            lowered = no_tags.lower()
            for term in PATENT_LEGAL_EN:
                if re.search(rf"\b{re.escape(term)}\b", lowered):
                    patent_legal.add(term)

    return {
        "urls": urls,
        "inline_code": inline_code,
        "versions_and_ids": versions_and_ids,
        "numbers": numbers,
        "patent_legal": patent_legal,
    }


def verify_preservation(
    before_text: str,
    after_text: str,
    scene: str = "general",
    required_terms: list[str] | None = None,
) -> dict[str, object]:
    """Compare factual anchors before and after editing and verify mandatory terminology."""
    before_anchors = extract_anchors(before_text, scene=scene)
    after_anchors = extract_anchors(after_text, scene=scene)

    missing: dict[str, list[str]] = {}
    for key in ("urls", "inline_code", "versions_and_ids", "numbers", "patent_legal"):
        diff = sorted(before_anchors[key] - after_anchors[key])
        if diff:
            missing[key] = diff

    missing_terms: list[str] = []
    if required_terms:
        after_joined = "\n".join(raw for _, raw in prose_lines_raw(after_text))
        for term in required_terms:
            if term not in after_joined:
                missing_terms.append(term)
        if missing_terms:
            missing["required_terms"] = sorted(missing_terms)

    return {
        "ok": not missing,
        "missing": missing,
        "before_counts": {k: len(v) for k, v in before_anchors.items()},
        "after_counts": {k: len(v) for k, v in after_anchors.items()},
    }


def check_required_terms_standalone(text: str, required_terms: list[str]) -> list[str]:
    if not required_terms:
        return []
    joined = "\n".join(raw for _, raw in prose_lines_raw(text))
    return sorted(term for term in required_terms if term not in joined)


def detect_languages(lines: list[tuple[int, str]], mode: str) -> set[str]:
    if mode == "zh":
        return {"zh"}
    if mode == "en":
        return {"en"}
    if mode == "both":
        return {"zh", "en"}
    joined = " ".join(line for _, line in lines)
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", joined))
    en_words = len(re.findall(r"\b[A-Za-z]{2,}\b", joined))
    langs: set[str] = set()
    if cjk_count >= 4:
        langs.add("zh")
    if en_words >= 4:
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
    lines = visible_lines(text)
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
            match = pattern.search(line)
            if match and not is_whitelisted(match.group(0), wl):
                hits.append(WarningHit(file_label, line_no, r_lang, category, line, suggestion))

        if "zh" in langs:
            m_zh = ZH_CONTRAST_RE.search(line)
            if m_zh and not is_whitelisted(m_zh.group(0), wl):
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
            m_en = EN_CONTRAST_RE.search(line)
            if m_en and not is_whitelisted(m_en.group(0), wl):
                en_contrast_hits.append((line_no, line))
            if "—" in line and "——" not in line:
                em_dash_lines.append((line_no, line))

    if len(zh_contrast_hits) >= 2:
        msg = (
            f"全文多处出现「不是/不会 A，而是 B」反差对仗（共 {len(zh_contrast_hits)} 处）；"
            "非必要排他对比请直接陈述做法或事实。"
        )
        for line_no, line in zh_contrast_hits:
            hits.append(WarningHit(file_label, line_no, "zh", "contrast-template", line, msg))

    if len(en_contrast_hits) >= 2:
        msg = (
            f"Repeated 'Not (just) X, but Y' contrast pattern ({len(en_contrast_hits)} occurrences); "
            "state the positive point directly unless correcting a real misconception."
        )
        for line_no, line in en_contrast_hits:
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
        "我们不去直接写代码，而是先让它生成规范。",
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
        "```python",
        "# 未来可期 delve tapestry",
        "print('赋能')",
        "```",
        "$$",
        "E = mc^2",
        "$$",
        "2026 年 11 月升级后，多智能体框架在测试集上的得分从 12.8% 升至 39.0%。",
        "为什么避免多个智能体同时修改同一片代码？CooperBench（652 项任务）显示成功率会下降约 30%。",
        "这次调整不是为了把篇幅硬压短，而是删掉没有依据的客套话。",
        "容器宽度设为 100%，在窄屏下自动折行。",
        "这项政策可能影响结果。",
    ))

    en_bad = "\n".join((
        "In today's fast-paced digital world, teams need to delve into a vibrant ecosystem.",
        "This isn't just a linter, it's a guardrail for your workflow.",
        "It's not merely a CLI, but a new way of shipping code.",
        "The service boasts support for retries, thereby ensuring seamless scalability.",
        "Experts generally agree that smaller diffs ship faster.",
        "Let that sink in.",
        "Certainly! Hope this helps!",
        "This change may potentially improve startup latency.",
    ))
    en_good = "\n".join((
        "Without changing model weights, switching to the multi-agent runner raised pass rate from 12.8% to 39.0%.",
        "The timeout happened during TLS handshake, not DNS resolution.",
        "A five-agent run uses 4x to 5x the quota of a single session — worth noting before enabling it on small diffs.",
        "The cache reader verifies the inode and reads only lines after lastSeq.",
    ))

    patent_good = "\n".join((
        "本发明提供一种增量读取日志的方法，其特征在于，包括以下步骤：",
        "响应于所述读取请求，核对所述日志文件的至少一个校验字节，基于预设偏移量读取多个新增记录。",
        "A method for incremental log reading, comprising: verifying a plurality of checksum bytes wherein said reader loads at least one record configured to resume from lastSeq.",
    ))
    patent_bad = "\n".join((
        "随着人工智能在各行各业蓬勃发展，赋能千行百业。",
        "本实施例能够大幅提升系统性能，显著优化用户体验。",
        "The disclosed method significantly improves overall system performance.",
    ))

    report_bad = "\n".join((
        "本周在团队通力配合下，持续深耕重构任务并圆满完成。",
        "We are making great progress and driving synergies across teams.",
    ))
    social_bad = "\n".join((
        "家人们，这篇全网最全的教程建议收藏！",
        "Unpopular opinion: AI changes everything. Agree?",
    ))

    pres_before = (
        "本发明在 v2.35.2 版本中通过 `board_cache.mjs` 将延迟从 24 ms 降到 7 ms，"
        "详见 https://example.com/spec ，其特征在于保留所述偏移量。"
    )
    pres_after_ok = (
        "本发明在 v2.35.2 中通过 `board_cache.mjs` 把延迟从 24 ms 降到了 7 ms，"
        "其特征在于保留所述偏移量（参考 https://example.com/spec ）。"
    )
    pres_after_broken = "本方案通过缓存脚本降低了延迟，详见内部文档。"

    zh_bad_hits, _, _ = analyze_text(zh_bad, "zh_bad", lang_mode="zh")
    zh_good_hits, _, _ = analyze_text(zh_good, "zh_good", lang_mode="zh")
    en_bad_hits, _, _ = analyze_text(en_bad, "en_bad", lang_mode="en")
    en_good_hits, _, _ = analyze_text(en_good, "en_good", lang_mode="en")
    patent_good_hits, _, _ = analyze_text(patent_good, "patent_good", lang_mode="both", scene="patent")
    patent_bad_hits, _, _ = analyze_text(patent_bad, "patent_bad", lang_mode="both", scene="patent")
    report_bad_hits, _, _ = analyze_text(report_bad, "report_bad", lang_mode="both", scene="report")
    social_bad_hits, _, _ = analyze_text(social_bad, "social_bad", lang_mode="both", scene="social")
    wl_hits, _, _ = analyze_text("We delve into cache design.", "wl", lang_mode="en", whitelist=["delve"])
    pres_ok = verify_preservation(pres_before, pres_after_ok, scene="patent")
    pres_broken = verify_preservation(pres_before, pres_after_broken, scene="patent")

    failures: list[str] = []
    if {h.line for h in zh_bad_hits} != set(range(1, len(zh_bad.splitlines()) + 1)):
        failures.append(f"zh_bad missed lines: {set(range(1, len(zh_bad.splitlines()) + 1)) - {h.line for h in zh_bad_hits}}")
    if zh_good_hits:
        failures.append(f"zh_good false positives: {zh_good_hits}")
    if {h.line for h in en_bad_hits} != set(range(1, len(en_bad.splitlines()) + 1)):
        failures.append(f"en_bad missed lines: {set(range(1, len(en_bad.splitlines()) + 1)) - {h.line for h in en_bad_hits}}")
    if en_good_hits:
        failures.append(f"en_good false positives: {en_good_hits}")
    if patent_good_hits:
        failures.append(f"patent_good false positives: {patent_good_hits}")
    if {h.line for h in patent_bad_hits} != set(range(1, len(patent_bad.splitlines()) + 1)):
        failures.append(f"patent_bad missed lines: {set(range(1, len(patent_bad.splitlines()) + 1)) - {h.line for h in patent_bad_hits}}")
    if {h.line for h in report_bad_hits} != {1, 2}:
        failures.append(f"report_bad missed lines: { {1, 2} - {h.line for h in report_bad_hits} }")
    if {h.line for h in social_bad_hits} != {1, 2}:
        failures.append(f"social_bad missed lines: { {1, 2} - {h.line for h in social_bad_hits} }")
    if wl_hits:
        failures.append(f"whitelist failed to suppress hit: {wl_hits}")
    if not pres_ok["ok"]:
        failures.append(f"preservation false failure: {pres_ok}")
    expected_missing_keys = {"urls", "inline_code", "versions_and_ids", "numbers", "patent_legal"}
    if pres_broken["ok"] or set(pres_broken["missing"].keys()) != expected_missing_keys:  # type: ignore[union-attr]
        failures.append(f"preservation missed categories: {pres_broken}")

    if failures:
        print("FAIL  otto-humanize lint self-test")
        for f in failures:
            print(f"      {f}")
        return 1
    print("PASS  otto-humanize lint self-test (ZH + EN + Patent + Report + Social + Whitelist + Preservation + Skip)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bilingual (ZH/EN), scene-aware prose reviewer and preservation checker for otto-humanize.")
    parser.add_argument("files", nargs="*", help="UTF-8 files to scan, or - for stdin")
    parser.add_argument("--lang", choices=("auto", "zh", "en", "both"), default="auto", help="Language ruleset (default: auto)")
    parser.add_argument("--scene", choices=("general", "tech", "patent", "report", "blog", "social"), default="general", help="Scene-specific checks")
    parser.add_argument("--whitelist", help="Optional newline-separated whitelist file")
    parser.add_argument("--terms", help="Optional newline-separated mandatory terminology file (e.g. patent component names)")
    parser.add_argument("--term", action="append", default=[], help="Mandatory term to verify verbatim (repeatable)")
    parser.add_argument("--compare", help="Optional before-edit file to compare hits and length deltas against the first target file")
    parser.add_argument("--verify-preservation", metavar="BEFORE_FILE", help="Verify numbers, versions, URLs, inline code, and patent legal terms from BEFORE_FILE are preserved in the first target file (implies --compare metrics)")
    parser.add_argument("--strict-preservation", action="store_true", help="Exit with code 2 if preservation or mandatory-term checks report missing items")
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
        if args.verify_preservation:
            preservation_report = verify_preservation(
                before_content,
                first_content,
                scene=args.scene,
                required_terms=required_terms,
            )
    elif required_terms:
        missing_terms = check_required_terms_standalone(first_content, required_terms)
        preservation_report = {
            "ok": not missing_terms,
            "missing": {"required_terms": missing_terms} if missing_terms else {},
        }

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
        print(f"PASS  no wording hints (scene={args.scene})")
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
            print("PASS  preservation check (all tracked facts/anchors/terms intact)")
        else:
            print("ALERT preservation check detected dropped or altered anchors:")
            for cat, items in preservation_report["missing"].items():  # type: ignore[union-attr]
                print(f"      - {cat}: {', '.join(items)}")
    return 2 if (args.strict_preservation and preservation_failed) else 0


if __name__ == "__main__":
    raise SystemExit(main())
