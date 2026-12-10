import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'validate_structure.py'
HEADINGS = ['背景', '概要设计', '详细设计', '风险点&问题点']


def document(headings=HEADINGS):
    return '# 技术方案\n\n' + '\n'.join(f'## {h}\n\n当前方案内容。\n' for h in headings)


class FormatContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.path = self.folder / '方案.md'
        self.path.write_text(document(), encoding='utf-8')
        self.contract_path = self.folder / '合同.json'
        self.contract = {
            'source': {'kind': 'central_default', 'reference': 'structure-contract.json'},
            'headings': HEADINGS,
            'title_mode': 'h1',
            'scope': 'full',
            'document': str(self.path),
        }

    def run_contract(self, expected=0, extra=()):
        self.contract_path.write_text(json.dumps(self.contract, ensure_ascii=False), encoding='utf-8')
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.path), '--format-contract', str(self.contract_path), *extra], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_cli_consumes_same_contract_and_binds_file_and_contract(self):
        report = self.run_contract()
        self.assertTrue(report['valid'])
        self.assertEqual(report['document'], str(self.path.resolve()))
        self.assertEqual(report['format_contract_sha256'], hashlib.sha256(self.contract_path.read_bytes()).hexdigest())
        self.assertEqual(report['format_source'], self.contract['source'])

    def test_contract_cannot_point_at_another_document(self):
        self.contract['document'] = str(self.folder / '旧稿.md')
        self.assertFalse(self.run_contract(2)['valid'])

    def test_required_contract_fields_cannot_be_omitted(self):
        original = dict(self.contract)
        for field in original:
            with self.subTest(field=field):
                self.contract = {k: v for k, v in original.items() if k != field}
                self.assertFalse(self.run_contract(2)['valid'])

    def test_default_contract_cannot_be_relaxed(self):
        self.contract['headings'] = ['背景', '设计', '风险']
        self.path.write_text(document(self.contract['headings']), encoding='utf-8')
        self.assertFalse(self.run_contract(2)['valid'])

    def test_custom_template_and_external_title_require_explicit_source(self):
        self.contract.update(headings=['现状', '方案', '风险'], title_mode='external')
        self.contract['source'] = {'kind': 'user', 'reference': '本次用户指定三章及外部渲染标题'}
        self.path.write_text(document(self.contract['headings']).replace('# 技术方案\n', ''), encoding='utf-8')
        self.assertTrue(self.run_contract()['valid'])
        self.contract['source']['reference'] = ' '
        self.assertFalse(self.run_contract(2)['valid'])

    def test_local_scope_preserves_actual_full_document_failure(self):
        self.contract['scope'] = 'local:详细设计中的接口字段'
        self.path.write_text(document(HEADINGS + ['附录']), encoding='utf-8')
        report = self.run_contract(1)
        self.assertFalse(report['valid'])
        self.assertEqual(report['format_scope'], self.contract['scope'])

    def test_contract_and_manual_override_cannot_be_mixed(self):
        self.assertFalse(self.run_contract(2, ['--expected-heading', '背景'])['valid'])

    def test_stale_receipt_changes_when_current_document_changes(self):
        first = self.run_contract()
        self.path.write_text(document().replace('风险点&问题点', '问题与风险'), encoding='utf-8')
        second = self.run_contract(1)
        self.assertNotEqual(first['document_sha256'], second['document_sha256'])
        self.assertFalse(second['valid'])

    def test_invalid_source_scope_and_heading_types_fail_closed(self):
        original = dict(self.contract)
        for update in [{'source': {'kind': 'old_document', 'reference': '旧稿'}}, {'scope': ''}, {'scope': 'local:'}, {'headings': '背景'}, {'headings': ['背景', '背景']}, {'source': '项目稿'}]:
            with self.subTest(update=update):
                self.contract = {**original, **update}
                self.assertFalse(self.run_contract(2)['valid'])

    def test_manual_override_requires_source_reference(self):
        custom = ['现状', '方案', '风险']
        self.path.write_text(document(custom), encoding='utf-8')
        command = [sys.executable, str(SCRIPT), str(self.path)]
        for h in custom:
            command += ['--expected-heading', h]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertFalse(report['valid'])
        result = subprocess.run(command + ['--override-source', '本次用户指定三章'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)['valid'])


if __name__ == '__main__':
    unittest.main()
