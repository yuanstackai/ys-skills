"""用虚构章节检查格式不匹配与不可见 Markdown 内容。"""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "validate_structure.py"
SPEC = importlib.util.spec_from_file_location("delivery_structure", SCRIPT)
structure = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(structure)
HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]


def document(headings=HEADINGS):
    return "# 技术方案\n\n" + "\n".join(
        f"## {heading}\n\n实际正文。\n" for heading in headings
    )


class DeliveryRegressionTests(unittest.TestCase):
    def test_unrequested_nine_chapter_format_is_rejected(self):
        headings = ["展架范围", "展位清单", "卡片字段", "登记流程", "并发处理",
                    "展示规则", "验收场景", "轮班交接", "未决事项"]
        result = structure.validate(document(headings))
        self.assertFalse(result["valid"])
        self.assertIn("chapter_names_order_or_count_mismatch", result["errors"])

    def test_all_chapters_hidden_in_comment_are_rejected(self):
        result = structure.validate("<!--\n" + document() + "\n-->\n")
        self.assertFalse(result["valid"])

    def test_comment_only_chapter_is_empty(self):
        text = document().replace("实际正文。", "<!--\n隐藏文字\n-->", 1)
        result = structure.validate(text)
        self.assertFalse(result["valid"])
        self.assertIn("empty_chapter:背景", result["errors"])

    def test_hidden_extra_chapter_does_not_change_contract(self):
        text = document() + "\n<!--\n## 附录\n隐藏内容\n-->\n"
        self.assertTrue(structure.validate(text)["valid"])

    def test_inline_comment_does_not_hide_following_visible_content(self):
        text = document().replace("实际正文。", "<!-- 备注 -->实际正文。", 1)
        self.assertTrue(structure.validate(text)["valid"])

    def test_fenced_comment_markers_are_literal_content(self):
        text = document().replace("实际正文。", "```html\n<!--\n```", 1)
        self.assertTrue(structure.validate(text)["valid"])

    def test_wrong_fourth_heading_is_rejected(self):
        result = structure.validate(document([*HEADINGS[:3], "问题点与风险点"]))
        self.assertFalse(result["valid"])

    def test_cli_valid_invalid_and_missing_document_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "方案.md"
            for text, expected in [(document(), 0), (document(HEADINGS[:-1]), 1)]:
                path.write_text(text)
                result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            path.unlink()
            result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


    def test_multiline_html_headings_cannot_bypass_contract(self):
        for level in (1, 2):
            with self.subTest(level=level):
                text = document() + f"\n<h{level}\n>隐藏额外标题</h{level}>\n"
                self.assertFalse(structure.validate(text)["valid"])

    def test_html_heading_example_in_inline_code_is_literal(self):
        text = document().replace("实际正文。", "使用 `<h2>` 表示标题样例。", 1)
        self.assertTrue(structure.validate(text)["valid"])

    def test_comment_marker_example_in_inline_code_is_literal(self):
        text = document().replace("实际正文。", "使用 `<!--` 表示注释起点。", 1)
        self.assertTrue(structure.validate(text)["valid"])

    def test_code_span_uses_matching_backtick_run_length(self):
        text = document().replace("实际正文。", "使用 ``带有 ` 和 <h2> 的代码`` 作为样例。", 1)
        self.assertTrue(structure.validate(text)["valid"])

    def test_comment_can_close_before_inline_code(self):
        text = document().replace("实际正文。", "<!--备注-->使用 `<h2>` 示例。", 1)
        self.assertTrue(structure.validate(text)["valid"])


    def test_check_receipt_is_bound_to_document_content(self):
        text = document()
        first = structure.validate(text)
        changed = structure.validate(text + "\n额外说明。\n")
        import hashlib
        self.assertEqual(first["document_sha256"], hashlib.sha256(text.encode("utf-8")).hexdigest())
        self.assertNotEqual(first["document_sha256"], changed["document_sha256"])

    def test_escaped_html_markers_are_visible_text(self):
        text = document().replace("实际正文。", "标签样例：" + chr(92) + "<h2>、" + chr(92) + "<!--。", 1)
        self.assertTrue(structure.validate(text)["valid"])


    def test_fence_info_comment_cannot_hide_extra_chapter(self):
        text = document() + "\n```html <!--\n代码\n```\n\n## 多余章节\n正文\n\n-->\n"
        self.assertFalse(structure.validate(text)["valid"])

    def test_indented_code_comment_cannot_hide_extra_chapter(self):
        for indent in ("    ", "\t", "  \t"):
            with self.subTest(indent=repr(indent)):
                text = document() + f"\n{indent}<!--\n\n## 多余章节\n正文\n\n{indent}-->\n"
                self.assertFalse(structure.validate(text)["valid"])

    def test_invalid_fence_after_closed_comment_is_rejected(self):
        text = document() + "\n<!--已结束的注释-->```code`bad\n## 多余章节\n正文\n```\n"
        self.assertFalse(structure.validate(text)["valid"])

    def test_invalid_backtick_info_cannot_hide_extra_chapter(self):
        text = document() + "\n```code`bad\n## 多余章节\n正文\n```\n"
        result = structure.validate(text)
        self.assertFalse(result["valid"])
        self.assertIn("多余章节", result["actual_headings"])

    def test_valid_code_info_and_indented_html_are_literal_content(self):
        for code in ("```html <!--\n代码\n```", "~~~含`的说明 <!--\n代码\n~~~", "    <!--\n    <h2>代码样例</h2>\n    -->"):
            with self.subTest(code=code):
                text = document().replace("实际正文。", code, 1)
                self.assertTrue(structure.validate(text)["valid"])

    def test_comment_can_hide_fence_and_indented_markers(self):
        text = document() + "\n<!--\n```html\n    代码\n## 隐藏示例\n-->\n"
        self.assertTrue(structure.validate(text)["valid"])

    def test_p1_cli_rejects_extra_chapters(self):
        tails = ("\n```html <!--\n代码\n```\n\n## 多余章节\n正文\n\n-->\n", "\n    <!--\n\n## 多余章节\n正文\n\n    -->\n", "\n```code`bad\n## 多余章节\n正文\n```\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "方案.md"
            for tail in tails:
                with self.subTest(tail=tail):
                    path.write_text(document() + tail, encoding="utf-8")
                    result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
