"""校验回执必须绑定本次读取的正文，不能复用旧版本成功结果。"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(os.environ.get(
    "STRUCTURE_SCRIPT", Path(__file__).resolve().parents[1] / "validate_structure.py"
))
HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]


class StructureReceiptTests(unittest.TestCase):
    def run_check(self, path):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return json.loads(completed.stdout)

    def test_receipt_binds_document_bytes_and_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "方案.md"
            payload = ("# 技术方案\n\n" + "\n".join(
                f"## {heading}\n实际正文。\n" for heading in HEADINGS
            )).encode("utf-8")
            path.write_bytes(payload)
            receipt = self.run_check(path)
            self.assertEqual(receipt["document_sha256"], hashlib.sha256(payload).hexdigest())
            self.assertEqual(Path(receipt["document"]), path.resolve())

    def test_semantic_change_invalidates_previous_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "方案.md"
            text = "# 技术方案\n\n" + "\n".join(
                f"## {heading}\n实际正文。\n" for heading in HEADINGS
            )
            path.write_text(text, encoding="utf-8")
            first = self.run_check(path)
            path.write_text(text.replace("实际正文。", "修订后的技术决定。", 1), encoding="utf-8")
            second = self.run_check(path)
            self.assertEqual(first["actual_headings"], second["actual_headings"])
            self.assertNotEqual(first["document_sha256"], second["document_sha256"])

    def test_crlf_receipt_binds_original_file_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Windows方案.md"
            payload = ("# 技术方案\r\n\r\n" + "\r\n".join(
                f"## {heading}\r\n实际正文。\r\n" for heading in HEADINGS
            )).encode("utf-8")
            path.write_bytes(payload)
            receipt = self.run_check(path)
            self.assertEqual(receipt["document_sha256"], hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    unittest.main()
