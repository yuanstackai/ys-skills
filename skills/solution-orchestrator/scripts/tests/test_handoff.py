"""技术方案交接的漂移、回执与独立审查反例。"""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import validate_structure as structure
import validate_handoff as handoff


HEADINGS = ["背景", "概要设计", "详细设计", "风险点&问题点"]


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.document = Path(self.folder.name) / "方案.md"
        self.document.write_text("# 技术方案\n\n" + "\n".join(
            f"## {h}\n\n实际设计内容。\n" for h in HEADINGS))
        self.contract = {
            "source": {"kind": "central_default", "reference": "中央结构合同"},
            "headings": HEADINGS, "title_mode": "h1", "scope": "full",
            "document": str(self.document),
        }
        self.contract_path = Path(self.folder.name) / "format-contract.json"
        self.write_contract()
        result = self.actual_check()
        self.author = {
            "actor_id": "author-task", "format_contract": deepcopy(self.contract),
            "structure_check": {"exit_code": 0, "result": deepcopy(result)},
            "evidence_reference": "工具调用回执 author-call",
        }
        self.review = {
            "actor_id": "review-task", "author_id": "author-task",
            "format_contract": deepcopy(self.contract),
            "structure_check": {"exit_code": 0, "result": deepcopy(result)},
            "evidence_reference": "独立审查任务 review-task 的实际返回",
            "scope": "full", "verdict": "passed",
            "coverage": ["requirements", "facts", "consistency"], "issues": [],
        }

    def write_contract(self):
        self.contract_path.write_text(json.dumps(self.contract, ensure_ascii=False, indent=2))

    def actual_check(self):
        self.write_contract()
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "validate_structure.py"),
                              str(self.document), "--format-contract", str(self.contract_path)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def check(self, expected=True):
        self.write_contract()
        result = handoff.validate_handoff(self.document, self.contract_path, self.author, self.review)
        self.assertEqual(result["ready_for_delivery"], expected, result)
        self.assertFalse(result["proves_semantic_accuracy"])
        self.assertFalse(result["proves_reviewer_independence"])
        return result

    def test_complete_current_receipts(self):
        self.check()

    def test_missing_author_or_independent_review_blocks_full_delivery(self):
        for role in ("author", "review"):
            with self.subTest(role=role):
                saved = getattr(self, role)
                setattr(self, role, None)
                self.check(False)
                setattr(self, role, saved)

    def test_author_cannot_review_itself(self):
        self.review["actor_id"] = self.author["actor_id"]
        self.assertIn("reviewer_equals_author", self.check(False)["errors"])

    def test_review_must_bind_actual_author(self):
        self.review["author_id"] = "someone-else"
        self.assertIn("review_author_mismatch", self.check(False)["errors"])

    def test_changed_document_invalidates_both_receipts(self):
        self.document.write_text(self.document.read_text() + "\n设计变化。\n")
        result = self.check(False)
        self.assertIn("author_stale_structure_check", result["errors"])
        self.assertIn("review_stale_structure_check", result["errors"])

    def test_same_content_other_file_cannot_reuse_receipts(self):
        other = self.document.with_name("另一方案.md")
        other.write_bytes(self.document.read_bytes())
        self.document = other
        self.contract["document"] = str(other)
        self.check(False)

    def test_contract_drift_with_same_headings_is_detected(self):
        self.review["format_contract"]["source"]["reference"] = "另一个依据"
        self.assertIn("review_contract_mismatch", self.check(False)["errors"])

    def test_contract_file_rewrite_invalidates_previous_digest(self):
        self.contract_path.write_text(json.dumps(self.contract, ensure_ascii=False))
        result = handoff.validate_handoff(self.document, self.contract_path, self.author, self.review)
        self.assertFalse(result["ready_for_delivery"])
        self.assertIn("author_structure_contract_mismatch", result["errors"])

    def test_document_changed_during_real_check_is_blocked(self):
        actual = handoff._current_structure
        def changing(document, contract):
            report = actual(document, contract)
            document.write_bytes(document.read_bytes() + b"\nchanged\n")
            return report
        with patch.object(handoff, "_current_structure", side_effect=changing):
            result = self.check(False)
        self.assertIn("document_changed_during_check", result["errors"])

    def test_contract_changed_during_real_check_is_blocked(self):
        actual = handoff._current_structure
        def changing(document, contract):
            report = actual(document, contract)
            contract.write_bytes(contract.read_bytes() + b"\n")
            return report
        with patch.object(handoff, "_current_structure", side_effect=changing):
            result = self.check(False)
        self.assertIn("contract_changed_during_check", result["errors"])

    def test_actual_explicit_override_receipt_cannot_replace_default_check(self):
        command = [sys.executable, str(SCRIPTS / "validate_structure.py"), str(self.document),
                   "--override-source", "用户明确模板依据"]
        for heading in HEADINGS:
            command.extend(["--expected-heading", heading])
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        explicit = json.loads(result.stdout)
        self.assertEqual(explicit["expected_source"], "explicit_override")
        for receipt in (self.author, self.review):
            receipt["structure_check"]["result"] = deepcopy(explicit)
        self.check(False)

    def test_missing_expected_source_is_not_a_complete_receipt(self):
        for receipt in (self.author, self.review):
            receipt["structure_check"]["result"].pop("expected_source")
        self.check(False)

    def test_explicit_user_template_can_pass_with_matching_actual_checks(self):
        headings = ["现状", "方案", "风险"]
        self.document.write_text("# 技术方案\n\n" + "\n".join(
            f"## {h}\n\n实际设计内容。\n" for h in headings))
        self.contract["source"] = {"kind": "user", "reference": "用户明确指定三章的消息定位"}
        self.contract["headings"] = headings
        actual = self.actual_check()
        for receipt in (self.author, self.review):
            receipt["format_contract"] = deepcopy(self.contract)
            receipt["structure_check"]["result"] = deepcopy(actual)
        self.check()

    def test_default_source_cannot_override_four_chapters(self):
        self.contract["headings"] = ["现状", "设计", "风险"]
        with self.assertRaises(ValueError):
            self.check(False)

    def test_contract_requires_concrete_basis_and_document(self):
        for key in ("scope", "document"):
            with self.subTest(key=key):
                saved = self.contract.pop(key)
                with self.assertRaises(ValueError): self.check(False)
                self.contract[key] = saved
        self.contract["source"]["reference"] = " "
        with self.assertRaises(ValueError): self.check(False)

    def test_unrelated_contract_document_is_rejected(self):
        self.contract["document"] = str(self.document.with_name("错误.md"))
        with self.assertRaises(ValueError): self.check(False)

    def test_only_structure_or_partial_review_cannot_claim_full_pass(self):
        for value in (["structure"], ["requirements", "facts"]):
            self.review["coverage"] = value
            self.check(False)
        self.review["coverage"] = ["requirements", "facts", "consistency"]
        self.review["scope"] = "仅结构及章节引用"
        self.check(False)
        self.review["scope"] = "full"
        self.contract["scope"] = "local:第3.2节"
        self.author["format_contract"] = deepcopy(self.contract)
        self.review["format_contract"] = deepcopy(self.contract)
        self.check(False)

    def test_structure_receipt_must_be_real_success_shape(self):
        for check in ({"exit_code": 0}, {"exit_code": 0, "result": {"valid": True}},
                      {"exit_code": 1, "result": self.author["structure_check"]["result"]}):
            self.author["structure_check"] = check
            self.check(False)

    def test_string_true_does_not_pass(self):
        self.review["structure_check"]["result"]["valid"] = "true"
        self.check(False)

    def test_missing_tool_reference_blocks_delivery(self):
        self.review["evidence_reference"] = ""
        self.check(False)

    def test_open_p0_blocks_even_if_claimed_accepted(self):
        self.review["issues"] = [{"priority": "P0", "status": "accepted", "acceptance_reference": "用户说明"}]
        self.check(False)

    def test_p1_requires_resolution_or_explicit_acceptance_reference(self):
        for issue, expected in [
            ({"priority": "P1", "status": "open"}, False),
            ({"priority": "P1", "status": "accepted"}, False),
            ({"priority": "P1", "status": "accepted", "acceptance_reference": "用户明确接受消息定位"}, True),
            ({"priority": "P1", "status": "resolved"}, True),
            ({"priority": "P0", "status": "resolved"}, True),
        ]:
            self.review["issues"] = [issue]
            self.check(expected)

    def test_malformed_issues_do_not_silently_pass(self):
        for issues in (None, "none", [{"priority": "P9", "status": "resolved"}], [{}],
                       [{"priority": [], "status": "resolved"}], [{"priority": "P1", "status": {}}]):
            self.review["issues"] = issues
            self.check(False)

    def test_byte_digest_is_bound_including_crlf(self):
        self.document.write_bytes(self.document.read_bytes().replace(b"\n", b"\r\n"))
        self.check(False)
        fresh = self.actual_check()
        for receipt in (self.author, self.review):
            receipt["structure_check"]["result"] = deepcopy(fresh)
        self.assertEqual(self.check()["document_sha256"], hashlib.sha256(self.document.read_bytes()).hexdigest())

    def test_structure_fail_cannot_be_masked_by_passed_review(self):
        self.document.write_text(self.document.read_text().replace("风险点&问题点", "验证、风险与实施门槛"))
        self.assertIn("document_structure_invalid", self.check(False)["errors"])

    def test_cli_uses_input_receipts_and_exposes_exit_codes(self):
        folder = Path(self.folder.name)
        paths = {}
        for key, obj in (("contract", self.contract), ("author", self.author), ("review", self.review)):
            path = folder / (key + ".json")
            path.write_text(json.dumps(obj, ensure_ascii=False, indent=2))
            paths[key] = path
        command = [sys.executable, str(SCRIPTS / "validate_handoff.py"), str(self.document),
                   "--format-contract", str(paths["contract"])]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        result = subprocess.run(command + ["--author", str(paths["author"]), "--review", str(paths["review"])], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["ready_for_delivery"])
        paths["review"].write_text("{")
        result = subprocess.run(command + ["--review", str(paths["review"])], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
