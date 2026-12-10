"""交付入口的失败关闭、双角色检查、内容漂移与文件发布回归。"""

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace


SCRIPT = Path(__file__).resolve().parents[1] / 'run_solution.py'
HEADINGS = ['背景', '概要设计', '详细设计', '风险点&问题点']


def document(headings=HEADINGS):
    return '# 技术方案\n\n' + '\n'.join(f'## {h}\n\n实际内容。\n' for h in headings)


class DeliveryGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.draft = self.root / 'draft.md'
        self.output = self.root / 'final.md'
        self.run = self.root / 'gate'
        self.report = self.root / 'review.json'
        self.draft.write_text(document(), encoding='utf-8')

    def command(self, action, *options, expected=0):
        result = subprocess.run([sys.executable, str(SCRIPT), action, '--run-dir', str(self.run), *map(str, options)], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def init(self, *options):
        return self.command('init', '--document', self.draft, '--output', self.output, '--writer-id', 'author', '--writer-skill', 'solution-design', *options)

    def writing(self, expected=0):
        return self.command('check-writing', '--actor-id', 'author', '--evidence-reference', 'actual-author-tool-call', expected=expected)

    def review(self, *, actor='reviewer', verdict='passed', findings=None, digest=None, scope='full', expected=0):
        payload = {'actor_id': actor, 'author_id': 'author', 'format_contract': json.loads((self.run / 'run.json').read_text())['format_contract'], 'document_sha256': digest or hashlib.sha256(self.draft.read_bytes()).hexdigest(), 'verdict': verdict, 'scope': scope, 'coverage': ['requirements', 'facts', 'consistency'], 'issues': findings or [], 'evidence_reference': 'actual-review-task-return'}
        self.report.write_text(json.dumps(payload), encoding='utf-8')
        return self.command('check-review', '--actor-id', actor, '--review-report', self.report, expected=expected)

    def complete_checks(self):
        self.init(); self.writing(); self.review()

    def test_complete_checks_publish_exact_bytes(self):
        self.complete_checks()
        receipt = self.command('deliver')
        self.assertTrue(receipt['deliverable'])
        self.assertEqual(self.output.read_bytes(), self.draft.read_bytes())
        self.assertEqual(receipt['document_sha256'], hashlib.sha256(self.output.read_bytes()).hexdigest())
        self.command('deliver')

    def test_init_and_checks_never_publish(self):
        self.assertFalse(self.init()['deliverable'])
        self.writing(); self.review()
        self.assertFalse(self.output.exists())

    def test_deliver_without_both_checks_fails_closed(self):
        self.init()
        self.command('deliver', expected=1)
        self.writing()
        self.command('deliver', expected=1)
        self.assertFalse(self.output.exists())

    def test_wrong_structure_blocks_both_roles_and_delivery(self):
        self.init(); self.draft.write_text(document(HEADINGS + ['验收']), encoding='utf-8')
        result = self.writing(expected=1)
        self.assertIn('chapter_names_order_or_count_mismatch', result['errors'])
        self.review(expected=1)
        self.command('deliver', expected=1)
        self.assertFalse(self.output.exists())

    def test_review_requires_current_writing_check(self):
        self.init(); self.review(expected=1)
        self.assertFalse(self.output.exists())

    def test_author_cannot_be_independent_reviewer(self):
        self.init(); self.writing(); self.review(actor='author', expected=1)
        self.command('deliver', expected=1)

    def test_wrong_writer_identity_is_rejected(self):
        self.init()
        self.command('check-writing', '--actor-id', 'other', '--evidence-reference', 'actual-tool-call', expected=1)
        self.command('deliver', expected=1)

    def test_valid_body_change_invalidates_both_receipts(self):
        self.complete_checks(); self.draft.write_text(document() + '\n新内容。\n', encoding='utf-8')
        self.command('deliver', expected=1)
        self.review(expected=1)
        self.writing(); self.review(); self.command('deliver')

    def test_new_writer_check_requires_new_review(self):
        self.complete_checks(); self.writing()
        self.command('deliver', expected=1)
        self.review(); self.command('deliver')

    def test_review_report_change_invalidates_delivery(self):
        self.complete_checks(); self.report.write_text('{}', encoding='utf-8')
        self.command('deliver', expected=1)

    def test_failed_review_replaces_previous_success(self):
        self.complete_checks(); self.review(verdict='needs_changes', expected=1)
        self.command('deliver', expected=1)

    def test_missing_or_bad_review_report_replaces_success(self):
        self.complete_checks(); self.report.unlink()
        self.command('check-review', '--actor-id', 'reviewer', '--review-report', self.report, expected=1)
        self.command('deliver', expected=1)

    def test_stale_review_and_partial_scope_are_rejected(self):
        self.init(); self.writing()
        self.review(digest='0' * 64, expected=1)
        self.review(scope='structure_only', expected=1)
        self.command('deliver', expected=1)

    def test_open_p0_and_p1_are_blocking(self):
        self.init(); self.writing()
        for priority in ('P0', 'P1'):
            with self.subTest(priority=priority):
                self.review(findings=[{'priority': priority, 'status': 'open'}], expected=1)
                self.command('deliver', expected=1)

    def test_accepted_p1_needs_user_evidence_and_p0_cannot_be_accepted(self):
        self.init(); self.writing()
        self.review(findings=[{'priority': 'P1', 'status': 'accepted'}], expected=1)
        self.review(findings=[{'priority': 'P0', 'status': 'accepted', 'acceptance_reference': 'user-message'}], expected=1)
        self.review(findings=[{'priority': 'P1', 'status': 'accepted', 'acceptance_reference': 'user-message'}])
        self.command('deliver')

    def test_invalid_findings_cannot_be_silently_ignored(self):
        self.init(); self.writing()
        for finding in ({}, {'priority': 'P9', 'status': 'resolved'}, {'priority': 'P1', 'status': 'unknown'}):
            with self.subTest(finding=finding): self.review(findings=[finding], expected=1)

    def test_existing_output_requires_matching_baseline(self):
        self.output.write_text('用户原稿', encoding='utf-8')
        self.complete_checks(); self.command('deliver', expected=1)
        self.assertEqual(self.output.read_text(), '用户原稿')

    def test_explicit_output_replace_and_drift_guard(self):
        self.output.write_text('用户原稿', encoding='utf-8')
        baseline = hashlib.sha256(self.output.read_bytes()).hexdigest()
        self.init('--replace-output-sha256', baseline); self.writing(); self.review()
        self.output.write_text('其他任务改动', encoding='utf-8')
        self.command('deliver', expected=1)
        self.assertEqual(self.output.read_text(), '其他任务改动')
        self.output.write_text('用户原稿', encoding='utf-8'); self.command('deliver')

    def test_output_cannot_replace_draft(self):
        self.command('init', '--document', self.draft, '--output', self.draft, '--writer-id', 'author', '--writer-skill', 'solution-author', expected=1)
        self.assertFalse(self.run.exists())

    def test_init_does_not_reset_existing_run(self):
        self.init()
        self.command('init', '--document', self.draft, '--output', self.output, '--writer-id', 'author', '--writer-skill', 'solution-design', expected=1)

    def test_custom_contract_requires_explicit_basis(self):
        contract = self.root / 'contract.json'
        contract.write_text(json.dumps({'source': {'kind': 'guessed', 'reference': 'docs-folder'}, 'headings': ['现状', '设计'], 'title_mode': 'h1', 'scope': 'full', 'document': str(self.draft)}))
        self.command('init', '--document', self.draft, '--output', self.output, '--writer-id', 'author', '--writer-skill', 'solution-design', '--format-contract', contract, expected=1)
        self.assertFalse(self.run.exists())

    def test_explicit_user_contract_is_shared_by_all_checks(self):
        contract = self.root / 'contract.json'
        contract.write_text(json.dumps({'source': {'kind': 'user', 'reference': 'current-user-message'}, 'headings': ['现状', '设计'], 'title_mode': 'h1', 'scope': 'full', 'document': str(self.draft)}))
        self.draft.write_text(document(['现状', '设计']), encoding='utf-8')
        self.init('--format-contract', contract); self.writing(); self.review(); self.command('deliver')

    def test_changed_contract_cannot_reuse_checks(self):
        self.complete_checks()
        path = self.run / 'run.json'; run = json.loads(path.read_text()); run['format_contract']['source']['reference'] = 'changed'; path.write_text(json.dumps(run))
        self.command('deliver', expected=1)

    def test_lock_prevents_simultaneous_publication(self):
        self.complete_checks(); (self.run / '.lock').write_text('other-process')
        self.command('deliver', expected=1)
        self.assertFalse(self.output.exists())

    def test_crlf_hash_is_actual_published_bytes(self):
        self.draft.write_bytes(document().replace('\n', '\r\n').encode('utf-8'))
        self.complete_checks(); result = self.command('deliver')
        self.assertEqual(result['document_sha256'], hashlib.sha256(self.output.read_bytes()).hexdigest())

    def test_cli_has_no_skip_check_switch(self):
        self.init()
        result = subprocess.run([sys.executable, str(SCRIPT), 'deliver', '--run-dir', str(self.run), '--skip-check'], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.output.exists())

    def test_padded_author_identity_cannot_review_itself(self):
        self.init(); self.writing(); self.review(actor=' author ', expected=1)
        self.command('deliver', expected=1)

    def test_semantic_report_cannot_be_rebound_to_new_contract(self):
        self.complete_checks()
        report = json.loads(self.report.read_text()); report['format_contract']['source']['reference'] = 'different'; self.report.write_text(json.dumps(report))
        self.command('check-review', '--actor-id', 'reviewer', '--review-report', self.report, expected=1)
        self.command('deliver', expected=1)

    def test_semantic_report_author_and_coverage_must_match(self):
        self.init(); self.writing(); self.review()
        for changes in ({'author_id': 'other'}, {'coverage': ['structure']}, {'evidence_reference': ''}):
            with self.subTest(changes=changes):
                self.review()
                report = json.loads(self.report.read_text()); report.update(changes); self.report.write_text(json.dumps(report))
                self.command('check-review', '--actor-id', 'reviewer', '--review-report', self.report, expected=1)

    def test_duplicate_json_report_keys_are_rejected(self):
        self.complete_checks(); self.report.write_text('{"verdict":"needs_changes","verdict":"passed"}')
        self.command('check-review', '--actor-id', 'reviewer', '--review-report', self.report, expected=1)

    def test_failed_recheck_invalidates_old_delivery_certificate(self):
        self.complete_checks(); self.command('deliver')
        self.review(verdict='needs_changes', expected=1)
        self.assertFalse((self.run / 'delivery.json').exists())
        self.command('deliver', expected=1)
        self.assertTrue(self.output.exists())

    def test_changed_rules_fingerprint_blocks_old_run(self):
        self.complete_checks()
        path = self.run / 'run.json'; run = json.loads(path.read_text()); run['rules_sha256'] = '0' * 64; path.write_text(json.dumps(run))
        self.command('deliver', expected=1)

    def test_output_lock_is_shared_across_runs(self):
        self.complete_checks()
        self.output.with_name('.' + self.output.name + '.technical-solution.lock').write_text('other-run')
        self.command('deliver', expected=1)
        self.assertFalse(self.output.exists())

    def test_concurrent_runs_cannot_both_replace_same_output(self):
        self.complete_checks(); first_run, first_body = self.run, self.draft.read_bytes()
        self.run = self.root / 'second-gate'; self.draft = self.root / 'second-draft.md'; self.report = self.root / 'second-review.json'
        self.draft.write_text(document() + '\n另一个任务。\n', encoding='utf-8'); self.complete_checks()
        processes = [subprocess.Popen([sys.executable, str(SCRIPT), 'deliver', '--run-dir', str(run)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for run in (first_run, self.run)]
        outputs = [p.communicate() for p in processes]
        self.assertEqual(sorted(p.returncode for p in processes), [0, 1], outputs)
        self.assertIn(self.output.read_bytes(), (first_body, self.draft.read_bytes()))

    def test_checker_timeout_saves_failed_role_receipt(self):
        self.init(); self.writing()
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(lambda: sys.path.remove(str(SCRIPT.parent)))
        spec = importlib.util.spec_from_file_location('runner_under_test', SCRIPT)
        runner = importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)
        run, digest = runner.load_run(self.run)
        args = SimpleNamespace(run_dir=self.run, actor_id='author', evidence_reference='actual-author-tool-call')
        with patch.object(runner.subprocess, 'run', side_effect=subprocess.TimeoutExpired('format-check', 30)):
            result = runner.record_check(args, 'writing', run, digest)
        self.assertFalse(result['passed'])
        self.assertFalse(json.loads((self.run / 'writing.json').read_text())['passed'])
        self.command('deliver', expected=1)

    def test_relative_contract_document_is_rejected_before_creating_run(self):
        contract = self.root / 'contract.json'
        contract.write_text(json.dumps({'source': {'kind': 'user', 'reference': 'user-message'}, 'headings': HEADINGS, 'title_mode': 'h1', 'scope': 'full', 'document': 'draft.md'}))
        self.command('init', '--document', self.draft, '--output', self.output, '--writer-id', 'author', '--writer-skill', 'solution-design', '--format-contract', contract, expected=1)
        self.assertFalse(self.run.exists())

    def test_published_file_and_failed_delivery_receipt_are_reported_separately(self):
        self.complete_checks()
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(lambda: sys.path.remove(str(SCRIPT.parent)))
        spec = importlib.util.spec_from_file_location('runner_receipt_failure', SCRIPT)
        runner = importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)
        run, digest = runner.load_run(self.run)
        real_write = runner.atomic_write
        def write_with_receipt_failure(path, body):
            if path.name == 'delivery.json': raise OSError('fake disk full on receipt')
            real_write(path, body)
        with patch.object(runner, 'atomic_write', side_effect=write_with_receipt_failure):
            result = runner.deliver(SimpleNamespace(run_dir=self.run), run, digest)
        self.assertEqual(result['status'], 'published_but_receipt_failed')
        self.assertTrue(result['published']); self.assertFalse(result['deliverable'])
        self.assertEqual(self.output.read_bytes(), self.draft.read_bytes())
        self.assertFalse((self.run / 'delivery.json').exists())
        self.command('deliver')


if __name__ == '__main__':
    unittest.main()
