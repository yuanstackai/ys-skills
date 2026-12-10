import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/validate_structure.py"
loader = importlib.util.spec_from_file_location("structure", SCRIPT)
structure = importlib.util.module_from_spec(loader)
loader.loader.exec_module(structure)
HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]

def document(headings=HEADINGS):
    return "# 技术方案\n\n" + "\n".join(f"## {h}\n\n实际内容。\n" for h in headings)

class StructureTests(unittest.TestCase):
    def check(self, text, expected=True, **options):
        report = structure.validate(text, **options)
        self.assertEqual(report["valid"], expected, report)
        self.assertEqual(report["scope"], "structure_only")
        return report

    def test_default_contract(self):
        self.check(document())
    def test_numbered_headings(self):
        self.check(document([f"{i}. {h}" for i,h in enumerate(HEADINGS,1)]))
    def test_missing_repeated_wrong_order_and_extra(self):
        for headings in [HEADINGS[:-1], HEADINGS+["附录"], [HEADINGS[1],HEADINGS[0],*HEADINGS[2:]], [HEADINGS[0],HEADINGS[0],*HEADINGS[2:]]]:
            with self.subTest(headings=headings): self.check(document(headings), False)
    def test_fenced_headings_are_not_document_structure(self):
        self.check(document().replace("实际内容。", "实际内容。\n```markdown\n## 干扰章节\n```",1))
        self.check(document().replace("实际内容。", "实际内容。\n~~~~markdown\n## 干扰章节\n~~~\n## 仍在代码块\n~~~~",1))
    def test_setext_and_indented_headings(self):
        text = document().replace("## 背景", "背景\n----").replace("## 概要设计", "  ## 概要设计")
        self.check(text)
    def test_empty_section(self):
        self.check(document().replace("实际内容。", "", 1),False)
    def test_title_and_unclosed_fence(self):
        self.check(document().replace("# 技术方案", "# 技术方案\n# 重复标题"), False)
        self.check(document()+"\n```", False)
    def test_explicit_custom_contract(self):
        custom=["现状", "设计", "风险"]
        self.check(document(custom), headings=custom)
        self.check(document(custom), False)
    def test_metadata_title_requires_explicit_mode(self):
        text=document().replace("# 技术方案\n", "---\ntitle: 技术方案\n---\n")
        self.check(text,False)
        self.check(text,title_mode="external")
    def test_html_heading_cannot_bypass_extra_chapter(self):
        self.check(document()+"\n<h2>附录</h2>\n内容",False)
    def test_comment_headings_cannot_satisfy_contract(self):
        self.check("# 技术方案\n<!--\n"+document().split("\n",1)[1]+"\n-->",False)
    def test_comment_only_section_is_empty(self):
        self.check(document().replace("实际内容。", "<!--\n假正文\n-->",1),False)
    def test_comment_extra_heading_is_ignored(self):
        self.check(document()+"\n<!--\n## 附录\n```\n隐藏内容\n-->")
        self.check(document()+"\n<!--",False)
    def test_actual_client_template_matches(self):
        path=ROOT/"assets/technical-solution-template.md"
        self.check(path.read_text(encoding="utf-8"))

if __name__ == "__main__": unittest.main()
