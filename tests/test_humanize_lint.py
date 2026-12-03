from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_ROOT / "scripts" / "humanize_lint.py"
SPEC = importlib.util.spec_from_file_location("otto_humanize_lint", SCRIPT_PATH)
assert SPEC and SPEC.loader
humanize_lint = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = humanize_lint
SPEC.loader.exec_module(humanize_lint)

# Canonical README smoke fixtures (shared by tests and README CLI output examples)
README_PATENT_BEFORE = "\n".join((
    "```yaml",
    "timeout: 24",
    "```",
    "随着人工智能蓬勃发展，现有方案存在很具体的痛点。",
    "本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。",
    "该方案通过第一缓存模块将重复请求从 24 次降至 7 次，大幅提升系统性能，显著优化用户体验。",
))
README_PATENT_AFTER = "\n".join((
    "```yaml",
    "timeout: 24",
    "```",
    "本发明在 v2.35.2 中通过 `board_cache.mjs` 提供一种增量日志读取方法，其特征在于，响应于读取请求，核对所述日志文件的校验字节并仅读取预设序号后的新增记录（详见 https://example.com/spec ）。",
    "该方案通过第一缓存模块将重复请求从 24 次降至 7 次，从而避免全量重读日志文件带来的重复解析开销。",
))
README_PATENT_BROKEN = "\n".join((
    "```yaml",
    "timeout: 7",
    "```",
    "本方案通过缓存模块将重复请求降至 7 次，避免了全量重读带来的重复解析开销。",
))


def _run_cli(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class HumanizeLintTest(unittest.TestCase):
    def test_builtin_self_test_passes(self) -> None:
        proc = _run_cli("--self-test")
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("PASS", proc.stdout)

    def test_skips_frontmatter_nested_fences_comments_and_math_in_style_lint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "bom_doc.md"
            content = "\n".join((
                "---",
                "title: 在当今快速变化的时代下 delve tapestry",
                "---",
                "````markdown",
                "```python",
                "# 未来可期 Let that sink in.",
                "print('赋能')",
                "```",
                "````",
                "<!--",
                "未来可期 delve tapestry",
                "-->",
                "$$",
                "x = y + z",
                "$$",
                "阈值为 $x < 3$，正文核对 ``delve`` 和 `未来可期` 行内代码时不误报。",
                "磁盘使用率可能超过阈值，也可能下降。",
                "2026 年升级后，多智能体框架得分从 12.8% 升至 39.0%。",
            ))
            doc.write_text(content, encoding="utf-8-sig")

            proc = _run_cli(str(doc), "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["hits"], [])

    def test_protected_regions_are_verified_verbatim_in_preservation_mode(self) -> None:
        before = "\n".join((
            "---",
            "version: 1",
            "---",
            "````markdown",
            "```py",
            "timeout = 24",
            "```",
            "````",
            "阈值为 $x < 3$，并包含 $$a + b = c$$ 与 ``foo`bar``。",
        ))
        # Mutate code fence, inline math, display math, frontmatter, and double-backtick inline code
        after_broken = "\n".join((
            "---",
            "version: 2",
            "---",
            "````markdown",
            "```py",
            "timeout = 7",
            "```",
            "````",
            "阈值为 $x > 3$，并包含 $$a - b = c$$ 与 ``foo`baz``。",
        ))
        rep = humanize_lint.verify_preservation(before, after_broken)
        self.assertFalse(rep["ok"])
        self.assertIn("frontmatter", rep["protected_blocks"])
        self.assertIn("code_fences", rep["protected_blocks"])
        self.assertIn("display_math", rep["protected_blocks"])
        self.assertIn("inline_math", rep["protected_blocks"])
        self.assertIn("inline_code", rep["dropped"])
        self.assertIn("inline_code", rep["added"])

        # Unchanged protected regions pass cleanly
        rep_ok = humanize_lint.verify_preservation(before, before)
        self.assertTrue(rep_ok["ok"])

    def test_multiset_preservation_catches_duplicate_drop_and_hallucinated_add(self) -> None:
        before = "重试间隔 24 秒；缓存 TTL 为 24 小时。"
        after_drop = "重试间隔 24 秒；缓存按默认设置。"
        rep_drop = humanize_lint.verify_preservation(before, after_drop)
        self.assertFalse(rep_drop["ok"])
        self.assertIn("24 (2 -> 1)", rep_drop["dropped"]["numbers"])

        after_add = "重试间隔 24 秒；缓存 TTL 为 24 小时，命中率 99%。"
        rep_add = humanize_lint.verify_preservation(before, after_add)
        self.assertFalse(rep_add["ok"])
        self.assertIn("99% (0 -> 1)", rep_add["added"]["numbers"])

    def test_patent_preservation_catches_closed_to_open_transition_and_comment_hiding(self) -> None:
        # Closed-ended -> open-ended claim transition
        en_before = "A device consisting of a controller."
        en_after = "A device comprising a controller."
        rep_en = humanize_lint.verify_preservation(en_before, en_after, scene="patent")
        self.assertFalse(rep_en["ok"])
        self.assertIn("consisting of", rep_en["dropped"]["patent_legal"])
        self.assertIn("comprising (0 -> 1)", rep_en["added"]["patent_legal"])

        # Repeated `所述` partially dropped
        zh_before = "所述模块连接所述接口。"
        zh_after = "所述模块连接该接口。"
        rep_zh = humanize_lint.verify_preservation(zh_before, zh_after, scene="patent")
        self.assertFalse(rep_zh["ok"])
        self.assertIn("所述 (2 -> 1)", rep_zh["dropped"]["patent_legal"])

        # Hiding locked term inside an HTML comment MUST NOT pass
        comment_before = "本方案采用第一缓存模块。"
        comment_after = "本方案采用第二缓存模块。<!-- 第一缓存模块 -->"
        rep_comment = humanize_lint.verify_preservation(
            comment_before,
            comment_after,
            scene="patent",
            required_terms=["第一缓存模块"],
        )
        self.assertFalse(rep_comment["ok"])
        self.assertIn("required_terms", rep_comment["dropped"])

        # Standalone check must also ignore HTML comments
        standalone = humanize_lint.check_required_terms_standalone(comment_after, ["第一缓存模块"])
        self.assertFalse(standalone["ok"])

    def test_number_normalization_heading_facts_and_cjk_adjacent_versions(self) -> None:
        # Valid thousand-separator normalization: 1000 <-> 1,000 passes
        rep_comma = humanize_lint.verify_preservation("处理 1000 条记录。", "处理 1,000 条记录。")
        self.assertTrue(rep_comma["ok"])

        # Factual number in heading is NOT stripped as ordinal
        rep_heading = humanize_lint.verify_preservation("# 24 小时回滚窗口", "# 小时级回滚窗口")
        self.assertFalse(rep_heading["ok"])
        self.assertIn("24", rep_heading["dropped"]["numbers"])

        # Explicit ordinal heading (`## 1. 背景` -> `## 2. 背景`) IS ignored
        rep_ordinal = humanize_lint.verify_preservation("## 1. 背景\n得分 39.0%。", "## 2. 背景\n得分 39.0%。")
        self.assertTrue(rep_ordinal["ok"])

        # Version adjacent to CJK characters (`升级到v2.35.2后重启`) extracted cleanly
        anchors = humanize_lint.extract_anchors(humanize_lint.parse_document_regions("升级到v2.35.2后重启"))
        self.assertEqual(anchors["versions_and_ids"]["v2.35.2"], 1)

    def test_short_bilingual_detection_and_per_match_whitelist(self) -> None:
        # Short mixed text still enables EN rules
        hits_mixed, _, langs = humanize_lint.analyze_text("举个例子。 Game-changer.", lang_mode="auto")
        self.assertEqual(langs, {"zh", "en"})
        self.assertTrue(any(h.category == "stock-ai-word" for h in hits_mixed))

        # Whitelisting one match on a line does NOT suppress another match of the same rule on that line
        line = "The pivotal joint is fixed. This is a game-changer for the sector."
        hits_wl, _, _ = humanize_lint.analyze_text(line, lang_mode="en", whitelist=["pivotal"])
        self.assertEqual([h.category for h in hits_wl], ["stock-ai-word"])

        # Whitelisting both suppresses all
        hits_wl2, _, _ = humanize_lint.analyze_text(line, lang_mode="en", whitelist=["pivotal", "game-changer"])
        self.assertEqual(hits_wl2, [])

    def test_cli_flag_matrix_no_silent_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            other = Path(tmp) / "other.md"
            before.write_text("采用第一缓存模块。\n", encoding="utf-8")
            after.write_text("采用第二缓存模块。\n", encoding="utf-8")
            other.write_text("采用第一缓存模块。\n", encoding="utf-8")

            # --compare + --term + --strict-preservation MUST still enforce term check (exit 2)
            proc1 = _run_cli(
                str(after),
                "--compare",
                str(before),
                "--term",
                "第一缓存模块",
                "--strict-preservation",
                "--json",
            )
            self.assertEqual(proc1.returncode, 2, msg=proc1.stdout + proc1.stderr)
            payload1 = json.loads(proc1.stdout)
            self.assertFalse(payload1["preservation"]["ok"])

            # Bare --strict-preservation with no verification target MUST error out
            proc2 = _run_cli(str(after), "--strict-preservation")
            self.assertEqual(proc2.returncode, 2)
            self.assertIn("requires", proc2.stderr)

            # Multiple targets with --verify-preservation or --term MUST error out
            proc3 = _run_cli(str(after), str(other), "--term", "第一缓存模块")
            self.assertEqual(proc3.returncode, 2)
            self.assertIn("exactly one target file", proc3.stderr)

    def test_readme_canonical_examples_smoke(self) -> None:
        """Smoke test guaranteeing README before/after/broken CLI specimens match real script output."""
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            broken = Path(tmp) / "broken.md"
            before.write_text(README_PATENT_BEFORE, encoding="utf-8")
            after.write_text(README_PATENT_AFTER, encoding="utf-8")
            broken.write_text(README_PATENT_BROKEN, encoding="utf-8")

            proc_ok = _run_cli(
                str(after),
                "--scene",
                "patent",
                "--verify-preservation",
                str(before),
                "--term",
                "第一缓存模块",
                "--strict-preservation",
            )
            self.assertEqual(proc_ok.returncode, 0, msg=proc_ok.stdout + proc_ok.stderr)
            self.assertIn("PASS  no wording hints matched", proc_ok.stdout)
            self.assertIn("PASS  preservation check", proc_ok.stdout)

            proc_bad = _run_cli(
                str(broken),
                "--scene",
                "patent",
                "--verify-preservation",
                str(before),
                "--term",
                "第一缓存模块",
                "--strict-preservation",
            )
            self.assertEqual(proc_bad.returncode, 2, msg=proc_bad.stdout + proc_bad.stderr)
            for marker in (
                "protected/code_fences",
                "dropped/urls",
                "dropped/numbers",
                "dropped/versions_and_ids",
                "dropped/inline_code",
                "dropped/patent_legal",
                "dropped/required_terms",
            ):
                self.assertIn(marker, proc_bad.stdout)

    def test_optional_cjk_spacing_check(self) -> None:
        text = "使用Claude后耗时从24ms降到7ms，详见 https://example.com/v1 与 `foo2bar`。\n"
        default_hits, _, _ = humanize_lint.analyze_text(text, lang_mode="zh", check_spacing=False)
        self.assertEqual(default_hits, [])
        spacing_hits, _, _ = humanize_lint.analyze_text(text, lang_mode="zh", check_spacing=True)
        self.assertEqual([h.category for h in spacing_hits], ["cjk-spacing"])

    def test_stdin_input_works(self) -> None:
        proc = _run_cli("-", "--lang", "en", stdin_text="Certainly! Hope this helps!\n")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("chat-residue", proc.stdout)

    def test_eval_assets_match_schema_requirements(self) -> None:
        evals_data = json.loads((SKILL_ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(evals_data["skill_name"], "otto-humanize")
        self.assertGreaterEqual(len(evals_data["evals"]), 6)
        for item in evals_data["evals"]:
            for field in ("id", "name", "prompt", "expected_output", "files", "expectations"):
                self.assertIn(field, item)
            self.assertTrue(item["expectations"])

        trigger_data = json.loads((SKILL_ROOT / "evals" / "trigger-eval.json").read_text(encoding="utf-8"))
        self.assertEqual(trigger_data["skill_name"], "otto-humanize")
        positives = [c for c in trigger_data["cases"] if c["should_trigger"] is True]
        negatives = [c for c in trigger_data["cases"] if c["should_trigger"] is False]
        self.assertGreaterEqual(len(positives), 10)
        self.assertGreaterEqual(len(negatives), 10)


if __name__ == "__main__":
    unittest.main()
