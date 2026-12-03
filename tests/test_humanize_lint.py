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

    def test_skips_frontmatter_with_bom_code_and_math(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "bom_doc.md"
            content = "\n".join((
                "---",
                "title: 在当今快速变化的时代下 delve tapestry",
                "---",
                "```python",
                "# 未来可期 Let that sink in.",
                "print('赋能')",
                "```",
                "$$",
                "x = y + z",
                "$$",
                "正文核对 `delve` 和 `未来可期` 行内代码时不误报。",
                "2026 年升级后，多智能体框架得分从 12.8% 升至 39.0%。",
            ))
            doc.write_text(content, encoding="utf-8-sig")

            proc = _run_cli(str(doc), "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["hits"], [])

    def test_bilingual_auto_detection_catches_both_languages(self) -> None:
        text = "\n".join((
            "在当今快速变化的时代下，我们持续赋能业务。",
            "In today's fast-paced world, we delve into a vibrant ecosystem.",
        ))
        hits, _, langs = humanize_lint.analyze_text(text, "mixed.md", lang_mode="auto")
        self.assertEqual(langs, {"zh", "en"})
        hit_langs = {h.lang for h in hits}
        self.assertEqual(hit_langs, {"zh", "en"})

    def test_contrast_threshold_allows_single_and_flags_repeated(self) -> None:
        single_zh = "这次改动不是为了压短篇幅，而是删除没有依据的客套话。"
        hits_single_zh, _, _ = humanize_lint.analyze_text(single_zh, lang_mode="zh")
        self.assertEqual(hits_single_zh, [])

        double_zh = "\n".join((
            "它不是普通工具，而是全新工作方式。",
            "我们不去直接写代码，而是先生成草案。",
        ))
        hits_double_zh, _, _ = humanize_lint.analyze_text(double_zh, lang_mode="zh")
        self.assertEqual([h.category for h in hits_double_zh], ["contrast-template", "contrast-template"])

        single_en = "This isn't a caching issue, it's a timeout."
        hits_single_en, _, _ = humanize_lint.analyze_text(single_en, lang_mode="en")
        self.assertEqual(hits_single_en, [])

        double_en = "\n".join((
            "This isn't just a linter, it's a guardrail.",
            "It's not merely a script, but a new workflow.",
        ))
        hits_double_en, _, _ = humanize_lint.analyze_text(double_en, lang_mode="en")
        self.assertEqual([h.category for h in hits_double_en], ["contrast-template", "contrast-template"])

    def test_patent_scene_protects_legal_register_and_flags_vague_hype(self) -> None:
        good_patent = "\n".join((
            "本发明提供一种增量读取日志的方法，其特征在于，响应于读取请求，核对所述日志文件的至少一个校验字节，基于预设偏移量读取多个新增记录。",
            "A method comprising verifying a plurality of checksum bytes wherein said reader loads at least one record configured to resume from lastSeq.",
        ))
        hits_good, _, _ = humanize_lint.analyze_text(good_patent, lang_mode="both", scene="patent")
        self.assertEqual(hits_good, [])

        bad_patent = "\n".join((
            "随着人工智能在各行各业蓬勃发展，赋能千行百业。",
            "本实施例大幅提升系统性能，显著优化用户体验。",
            "The disclosed method significantly improves overall system performance.",
        ))
        hits_bad, _, _ = humanize_lint.analyze_text(bad_patent, lang_mode="both", scene="patent")
        categories = {h.category for h in hits_bad}
        self.assertIn("patent-macro", categories)
        self.assertIn("patent-vague-effect", categories)

    def test_report_and_social_scenes(self) -> None:
        report_text = "\n".join((
            "本周在团队通力配合下，持续深耕核心模块并圆满完成交付。",
            "We are making great progress and driving synergies.",
        ))
        r_hits, _, _ = humanize_lint.analyze_text(report_text, lang_mode="both", scene="report")
        self.assertEqual({h.line for h in r_hits}, {1, 2})

        social_text = "\n".join((
            "家人们，这篇全网最全的教程建议收藏！",
            "Unpopular opinion: AI changes everything. Agree?",
        ))
        s_hits, _, _ = humanize_lint.analyze_text(social_text, lang_mode="both", scene="social")
        self.assertEqual({h.line for h in s_hits}, {1, 2})

    def test_whitelist_file_suppresses_matching_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wl = Path(tmp) / "whitelist.txt"
            doc = Path(tmp) / "draft.md"
            wl.write_text("# Personal overrides\ndelve\n赋能\n", encoding="utf-8")
            doc.write_text("We delve into cache design.\n这个工具持续赋能测试流程。\n", encoding="utf-8")

            proc = _run_cli(str(doc), "--whitelist", str(wl), "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["hits"], [])

    def test_compare_reports_hit_delta_and_shrinkage_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text(
                "在当今快速变化的时代下，值得注意的是，我们在团队通力配合下圆满完成了重试策略重构，为后续增长奠定了坚实基础，未来可期。\n",
                encoding="utf-8",
            )
            after.write_text("本周完成重试策略重构。\n", encoding="utf-8")

            proc = _run_cli(str(after), "--compare", str(before), "--scene", "report", "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            payload = json.loads(proc.stdout)
            comp = payload["compare"]
            self.assertGreater(comp["hits_before"], 0)
            self.assertEqual(comp["hits_after"], 0)
            self.assertLess(comp["hits_delta"], 0)
            self.assertTrue(comp["shrinkage_warning"])

    def test_verify_preservation_passes_when_anchors_kept_and_ignores_list_renumbering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text(
                "\n".join((
                    "## 1. 背景",
                    "1. 值得注意的是，在 v2.35.2 中使用 `board_cache.mjs` 后得分从 12.8% 升至 39.0%，见 arXiv:2601.13295 与 https://example.com/report。",
                    "本发明其特征在于保留所述第一缓存模块。",
                )),
                encoding="utf-8",
            )
            after.write_text(
                "\n".join((
                    "## 2. 机制说明",
                    "3. 在 v2.35.2 中通过 `board_cache.mjs` 优化后，得分从 12.8% 升至 39.0%（见 arXiv:2601.13295，https://example.com/report）。",
                    "本发明其特征在于保留所述第一缓存模块。",
                )),
                encoding="utf-8",
            )

            proc = _run_cli(
                str(after),
                "--scene",
                "patent",
                "--verify-preservation",
                str(before),
                "--term",
                "第一缓存模块",
                "--strict-preservation",
                "--json",
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["preservation"]["ok"])
            self.assertEqual(payload["preservation"]["missing"], {})

    def test_verify_preservation_strict_fails_on_dropped_facts_or_terms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            terms = Path(tmp) / "terms.txt"
            terms.write_text("# Patent modules\n第一缓存模块\n", encoding="utf-8")
            before.write_text(
                "本发明在 v2.35.2 中用 `board_cache.mjs` 将重复请求从 24 次降到 7 次，详见 https://example.com/spec，其特征在于维护所述第一缓存模块。\n",
                encoding="utf-8",
            )
            after.write_text(
                "本方案用缓存模块把重复请求降到了 7 次。\n",
                encoding="utf-8",
            )

            proc = _run_cli(
                str(after),
                "--scene",
                "patent",
                "--verify-preservation",
                str(before),
                "--terms",
                str(terms),
                "--strict-preservation",
                "--json",
            )
            self.assertEqual(proc.returncode, 2, msg=proc.stdout + proc.stderr)
            payload = json.loads(proc.stdout)
            missing = payload["preservation"]["missing"]
            self.assertFalse(payload["preservation"]["ok"])
            self.assertIn("24", missing["numbers"])
            self.assertIn("v2.35.2", missing["versions_and_ids"])
            self.assertIn("board_cache.mjs", missing["inline_code"])
            self.assertIn("https://example.com/spec", missing["urls"])
            self.assertIn("本发明", missing["patent_legal"])
            self.assertIn("第一缓存模块", missing["required_terms"])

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
        self.assertGreaterEqual(len(evals_data["evals"]), 3)
        for item in evals_data["evals"]:
            for field in ("id", "name", "prompt", "expected_output", "files", "expectations"):
                self.assertIn(field, item)
            self.assertTrue(item["expectations"])

        trigger_data = json.loads((SKILL_ROOT / "evals" / "trigger-eval.json").read_text(encoding="utf-8"))
        self.assertEqual(trigger_data["skill_name"], "otto-humanize")
        positives = [c for c in trigger_data["cases"] if c["should_trigger"] is True]
        negatives = [c for c in trigger_data["cases"] if c["should_trigger"] is False]
        self.assertGreaterEqual(len(positives), 8)
        self.assertGreaterEqual(len(negatives), 8)


if __name__ == "__main__":
    unittest.main()
