"""章节可见正文、显式编号模板和代码示例的交付边界回归。"""

import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "validate_structure.py"
SPEC = importlib.util.spec_from_file_location("delivery_edges", SCRIPT)
structure = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(structure)
HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]


def document(headings=HEADINGS):
    return "# 技术方案\n\n" + "\n".join(
        f"## {heading}\n\n实际正文。\n" for heading in headings
    )


class DeliveryEdgeTests(unittest.TestCase):
    def test_decoration_and_reference_definitions_are_not_body(self):
        for content in ["[ref]: https://example.invalid", "***", "- - -", "___", ">", "> >", "-", "1."]:
            with self.subTest(content=content):
                result = structure.validate(document().replace("实际正文。", content, 1))
                self.assertFalse(result["valid"], result)
                self.assertIn("empty_chapter:背景", result["errors"])

    def test_real_reference_use_and_quoted_body_are_visible(self):
        for content in ["[资料][ref]\n\n[ref]: https://example.invalid", "> 实际正文。"]:
            with self.subTest(content=content):
                self.assertTrue(structure.validate(document().replace("实际正文。", content, 1))["valid"])

    def test_explicit_heading_keeps_inline_code_literal(self):
        for heading in ["`API` 合同", "`<h2>` 示例", "`<!--` 示例"]:
            with self.subTest(heading=heading):
                result = structure.validate(document([heading]), headings=[heading])
                self.assertTrue(result["valid"], result)
                self.assertEqual(result["actual_headings"], [heading])
        text = "# 技术方案\n\n`API` 合同\n----\n\n实际正文。\n"
        self.assertTrue(structure.validate(text, headings=["`API` 合同"])["valid"])

    def test_multiline_reference_definition_cannot_supply_body(self):
        forms = ["[ref]:\n  https://example.invalid", '[ref]: https://example.invalid\n  "标题"',
                 "[ref]:\n  <https://example.invalid>\n  '标题'", '[ref]: https://example.invalid\n  "跨行\n标题"']
        for content in forms:
            with self.subTest(content=content):
                result = structure.validate(document().replace("实际正文。", content, 1))
                self.assertFalse(result["valid"], result)
                self.assertTrue(any(error.startswith("multiline_link_reference_not_supported:") for error in result["errors"]))
                literal = structure.validate(document().replace("实际正文。", "```markdown\n" + content + "\n```", 1))
                self.assertTrue(literal["valid"], literal)

    def test_hash_only_title_is_empty(self):
        result = structure.validate(document().replace("# 技术方案", "# ###", 1))
        self.assertFalse(result["valid"])
        self.assertIn("exactly_one_nonempty_h1_required", result["errors"])

    def test_numbered_explicit_contract_matches_numbered_document(self):
        headings = ["1.现状", "2.设计", "3.风险"]
        result = structure.validate(document(headings), headings=headings)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["expected_headings"], ["现状", "设计", "风险"])

    def test_normalized_duplicate_or_empty_contract_is_invalid(self):
        for headings in [["1.现状", "2.现状"], ["1.现状", "###"]]:
            with self.subTest(headings=headings), self.assertRaises(ValueError):
                structure.validate(document(headings), headings=headings)

    def test_business_version_is_not_a_chapter_number(self):
        headings = ["1.0 接口", "2.0 接口"]
        result = structure.validate(document(headings), headings=headings)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["actual_headings"], headings)
        mismatch = structure.validate(document(["1.0 接口"]), headings=["2.0 接口"])
        self.assertFalse(mismatch["valid"], mismatch)

    def test_utf8_bom_does_not_turn_frontmatter_into_chapter(self):
        result = structure.validate("\ufeff---\ntitle: 技术方案\n---\n" + document())
        self.assertTrue(result["valid"], result)

    def test_raw_html_wrapper_cannot_satisfy_markdown_chapter_contract(self):
        text = document().replace("## 背景", "<div>\n## 背景", 1).replace("## 概要设计", "</div>\n## 概要设计", 1)
        result = structure.validate(text)
        self.assertFalse(result["valid"])
        self.assertTrue(any(error.startswith("raw_html_block_not_supported:") for error in result["errors"]))

    def test_indented_code_keeps_html_and_comment_examples_literal(self):
        for content in ["    <h2>示例</h2>", "    <!-- 字面示例 -->", "\t<div>示例</div>"]:
            with self.subTest(content=content):
                result = structure.validate(document().replace("实际正文。", content, 1))
                self.assertTrue(result["valid"], result)


if __name__ == "__main__":
    unittest.main()
