"""不可见定义、分隔线和原始 HTML 块不得冒充方案正文。"""

import importlib.util
import os
from pathlib import Path
import unittest


SCRIPT = Path(os.environ.get(
    "STRUCTURE_SCRIPT", Path(__file__).resolve().parents[1] / "validate_structure.py"
))
spec = importlib.util.spec_from_file_location("body_structure", SCRIPT)
structure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(structure)
HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]


def document():
    return "# 技术方案\n\n" + "\n".join(
        f"## {heading}\n\n实际正文。\n" for heading in HEADINGS
    )


class BodyVisibilityTests(unittest.TestCase):
    def test_link_definition_alone_is_not_chapter_body(self):
        text = document().replace("实际正文。", "[ref]: https://example.invalid", 1)
        self.assertFalse(structure.validate(text)["valid"])

    def test_thematic_break_alone_is_not_chapter_body(self):
        for separator in ("***", "_ _ _", "---"):
            with self.subTest(separator=separator):
                text = document().replace("实际正文。", separator, 1)
                self.assertFalse(structure.validate(text)["valid"])

    def test_raw_html_block_cannot_hide_document_headings(self):
        self.assertFalse(structure.validate("<div>\n" + document() + "</div>")["valid"])


if __name__ == "__main__":
    unittest.main()
