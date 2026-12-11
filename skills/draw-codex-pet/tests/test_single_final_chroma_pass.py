import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"


class SingleFinalChromaPassTest(unittest.TestCase):
    def test_cleanup_runs_only_after_v2_assembly(self) -> None:
        root = SKILL.parent
        guide = root / "references/方向验收与打包.md"
        self.assertIn("references/方向验收与打包.md", SKILL.read_text())
        instructions = guide.read_text()
        standard = (root / "references/标准行生成.md").read_text()
        self.assertNotIn("scripts/despill_chroma_edges.py", standard)

        self.assertEqual(instructions.count("scripts/despill_chroma_edges.py"), 1)
        self.assertNotIn("chroma-despill-standard.json", instructions)
        self.assertLess(
            instructions.index("scripts/assemble_extended_atlas.py"),
            instructions.index("scripts/despill_chroma_edges.py"),
        )


if __name__ == "__main__":
    unittest.main()
