#!/usr/bin/env python3
"""技术方案唯一文件交付入口：双角色校验当前正文，通过后原子发布。"""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import uuid

import validate_structure as structure
import validate_handoff as handoff


WRITING_SKILLS = ('solution-author', 'solution-design')
# 旧任务仍可用原 CLI 参数重新初始化；新回执统一记录当前 Skill 名。
LEGACY_WRITER_NAMES = {'technical-solution-author': 'solution-author',
                       'technical-solution-design-doc': 'solution-design'}
MAX_JSON_BYTES = 256 * 1024


class GateError(ValueError):
    """可向调用方返回的门禁拒绝原因。"""


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def read_json(path: Path) -> dict[str, Any]:
    body = path.read_bytes()
    if len(body) > MAX_JSON_BYTES:
        raise GateError('JSON_TOO_LARGE')
    value = decode_json(body)
    return value


def decode_json(body: bytes) -> dict[str, Any]:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise GateError('DUPLICATE_JSON_KEY:' + key)
            result[key] = value
        return result
    value = json.loads(body, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise GateError('JSON_OBJECT_REQUIRED')
    return value


def atomic_write(path: Path, body: bytes) -> None:
    """仅写指定目录；文件替换前不暴露半份内容。"""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.' + path.name, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def rules_fingerprint() -> str:
    return sha256(Path(__file__).read_bytes() + Path(handoff.__file__).read_bytes() + Path(structure.__file__).read_bytes() + structure.CONTRACT.read_bytes())


def load_run(directory: Path) -> tuple[dict[str, Any], str]:
    run = read_json(directory / 'run.json')
    if run.get('schema_version') != 1 or run.get('rules_sha256') != rules_fingerprint():
        raise GateError('RUN_OR_RULES_CHANGED_REINITIALIZE')
    if read_json(directory / 'format_contract.json') != run.get('format_contract'):
        raise GateError('FORMAT_CONTRACT_CHANGED')
    return run, sha256(json_bytes(run))


@contextmanager
def file_lock(lock: Path):
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise GateError('RUN_LOCKED') from error
    try:
        os.close(descriptor)
        yield
    finally:
        lock.unlink(missing_ok=True)


def resolve_contract(path: Path | None, document: Path) -> dict[str, Any]:
    if path is None:
        contract = {'source': {'kind': 'central_default', 'reference': 'references/structure-contract.json'}, 'headings': read_json(structure.CONTRACT)['headings'], 'title_mode': 'h1', 'scope': 'full', 'document': str(document)}
    else:
        contract = read_json(path)
        if set(contract) != {'source', 'headings', 'title_mode', 'scope', 'document'}:
            raise GateError('INVALID_FORMAT_CONTRACT_FIELDS')
        if not isinstance(contract['source'], dict) or contract['source'].get('kind') not in ('user', 'project'):
            raise GateError('EXPLICIT_FORMAT_BASIS_REQUIRED')
        if not isinstance(contract['document'], str) or not Path(contract['document']).is_absolute():
            raise GateError('CONTRACT_DOCUMENT_MUST_BE_ABSOLUTE')
        parsed, _ = structure.read_format_contract(document, path)
        if parsed != contract:
            raise GateError('FORMAT_CONTRACT_CHANGED_DURING_INIT')
    structure.validate('', headings=contract['headings'], title_mode=contract['title_mode'])
    if contract['scope'] != 'full':
        raise GateError('FULL_DOCUMENT_CONTRACT_REQUIRED')
    return contract


def initialize(args: argparse.Namespace) -> dict[str, Any]:
    directory = args.run_dir.expanduser().resolve()
    document = args.document.expanduser().resolve()
    output = args.output.expanduser().absolute()
    if output.is_symlink():
        raise GateError('OUTPUT_SYMLINK_FORBIDDEN')
    output = output.resolve()
    if document == output or document.is_relative_to(directory) or output.is_relative_to(directory):
        raise GateError('DRAFT_OUTPUT_AND_RUN_DIRECTORY_MUST_BE_SEPARATE')
    if not args.writer_id.strip():
        raise GateError('WRITER_ID_REQUIRED')
    if args.replace_output_sha256 is not None and (len(args.replace_output_sha256) != 64 or any(c not in '0123456789abcdef' for c in args.replace_output_sha256)):
        raise GateError('INVALID_OUTPUT_BASELINE_SHA256')
    run = {'schema_version': 1, 'run_id': uuid.uuid4().hex, 'created_at': datetime.now(timezone.utc).isoformat(), 'document': str(document), 'output': str(output), 'writer_id': args.writer_id.strip(), 'writer_skill': args.writer_skill, 'format_contract': resolve_contract(args.format_contract, document), 'rules_sha256': rules_fingerprint(), 'replace_output_sha256': args.replace_output_sha256}
    directory.mkdir(parents=True, exist_ok=False)
    atomic_write(directory / 'run.json', json_bytes(run))
    atomic_write(directory / 'format_contract.json', json_bytes(run['format_contract']))
    return {'status': 'initialized', 'run_id': run['run_id'], 'run_dir': str(directory), 'format_contract': run['format_contract'], 'deliverable': False}


def check_document(run: dict[str, Any], directory: Path) -> tuple[bytes, dict[str, Any]]:
    body = Path(run['document']).read_bytes()
    completed = subprocess.run([sys.executable, '-B', str(Path(structure.__file__)), run['document'], '--format-contract', str(directory / 'format_contract.json')], capture_output=True, text=True, encoding='utf-8', timeout=30)
    checked = decode_json(completed.stdout.encode('utf-8'))
    if completed.returncode not in (0, 1):
        raise GateError('STRUCTURE_INPUT_INVALID:' + ','.join(checked.get('errors', [])))
    if checked.get('document_sha256') != sha256(body) or Path(run['document']).read_bytes() != body:
        raise GateError('DOCUMENT_CHANGED_DURING_CHECK')
    return body, checked


def validate_receipt(directory: Path, kind: str, run: dict[str, Any], manifest_sha256: str, document_sha256: str) -> dict[str, Any]:
    receipt = read_json(directory / (kind + '.json'))
    if receipt.get('passed') is not True or receipt.get('kind') != kind or receipt.get('run_id') != run['run_id'] or receipt.get('manifest_sha256') != manifest_sha256 or receipt.get('document_sha256') != document_sha256:
        raise GateError(kind.upper() + '_CHECK_MISSING_FAILED_OR_STALE')
    if kind == 'writing' and receipt.get('actor_id') != run['writer_id']:
        raise GateError('WRITER_ID_MISMATCH')
    return receipt


def check_review_report(body: bytes, actor: str, run: dict[str, Any], document_sha256: str) -> dict[str, Any]:
    if len(body) > MAX_JSON_BYTES:
        raise GateError('JSON_TOO_LARGE')
    report = decode_json(body)
    if set(report) != {'actor_id', 'author_id', 'format_contract', 'document_sha256', 'verdict', 'scope', 'coverage', 'issues', 'evidence_reference'}:
        raise GateError('INVALID_REVIEW_REPORT_FIELDS')
    if report['actor_id'] != actor or report['author_id'] != run['writer_id'] or report['document_sha256'] != document_sha256 or report['format_contract'] != run['format_contract']:
        raise GateError('REVIEW_ID_DOCUMENT_OR_SCOPE_MISMATCH')
    return report


def record_check(args: argparse.Namespace, kind: str, run: dict[str, Any], manifest_sha256: str) -> dict[str, Any]:
    directory = args.run_dir.resolve()
    receipt = {'kind': kind, 'run_id': run['run_id'], 'manifest_sha256': manifest_sha256, 'actor_id': args.actor_id.strip(), 'check_id': uuid.uuid4().hex, 'checked_at': datetime.now(timezone.utc).isoformat(), 'format_contract': run['format_contract'], 'passed': False, 'deliverable': False, 'errors': []}
    try:
        _, checked = check_document(run, directory)
        receipt.update(document_sha256=checked['document_sha256'], structure_check={'exit_code': 0 if checked['valid'] else 1, 'result': checked})
        receipt['errors'].extend(checked['errors'])
        if kind == 'writing':
            receipt['evidence_reference'] = args.evidence_reference
            if not args.evidence_reference.strip() or receipt['actor_id'] != run['writer_id']:
                raise GateError('WRITER_ID_MISMATCH')
        else:
            if not receipt['actor_id'] or receipt['actor_id'] == run['writer_id']:
                raise GateError('INDEPENDENT_REVIEWER_REQUIRED')
            writing = validate_receipt(directory, 'writing', run, manifest_sha256, checked['document_sha256'])
            receipt['writing_receipt_sha256'] = sha256((directory / 'writing.json').read_bytes())
            report_path = args.review_report.expanduser().resolve()
            if report_path.is_relative_to(directory) or report_path in (Path(run['document']), Path(run['output'])):
                raise GateError('REVIEW_REPORT_PATH_CONFLICT')
            report_body = report_path.read_bytes()
            report = check_review_report(report_body, receipt['actor_id'], run, checked['document_sha256'])
            receipt.update({key: report[key] for key in ('author_id', 'scope', 'verdict', 'coverage', 'issues', 'evidence_reference')})
            receipt.update(review_report=str(report_path), review_report_sha256=sha256(report_body))
            checked_handoff = handoff.validate_handoff(run['document'], directory / 'format_contract.json', writing, receipt)
            receipt['errors'].extend(checked_handoff['errors'])
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        receipt['errors'].append(str(error))
    receipt['passed'] = not receipt['errors']
    # 失败也覆盖旧回执，避免上一次成功掩盖当前失败。
    atomic_write(directory / (kind + '.json'), json_bytes(receipt))
    return receipt


def deliver(args: argparse.Namespace, run: dict[str, Any], manifest_sha256: str) -> dict[str, Any]:
    directory = args.run_dir.resolve()
    body, checked = check_document(run, directory)
    if not checked['valid']:
        raise GateError('DELIVERY_STRUCTURE_FAILED:' + ','.join(checked['errors']))
    digest = checked['document_sha256']
    writing = validate_receipt(directory, 'writing', run, manifest_sha256, digest)
    review = validate_receipt(directory, 'review', run, manifest_sha256, digest)
    if review.get('actor_id', '').strip() == run['writer_id'] or review.get('writing_receipt_sha256') != sha256((directory / 'writing.json').read_bytes()):
        raise GateError('REVIEW_INDEPENDENCE_OR_WRITING_RECEIPT_CHANGED')
    report_path = Path(review['review_report'])
    report_body = report_path.read_bytes()
    if sha256(report_body) != review['review_report_sha256']:
        raise GateError('REVIEW_REPORT_CHANGED')
    report = check_review_report(report_body, review['actor_id'], run, digest)
    if any(review.get(key) != report[key] for key in ('author_id', 'scope', 'verdict', 'coverage', 'issues', 'evidence_reference')):
        raise GateError('REVIEW_RECEIPT_REPORT_MISMATCH')
    checked_handoff = handoff.validate_handoff(run['document'], directory / 'format_contract.json', writing, review)
    if not checked_handoff['ready_for_delivery']:
        raise GateError('HANDOFF_BLOCKED:' + ','.join(checked_handoff['errors']))
    output = Path(run['output'])
    output.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(output.with_name('.' + output.name + '.technical-solution.lock')):
        if output.is_symlink() or output.resolve() != output:
            raise GateError('OUTPUT_PATH_CHANGED')
        if output.exists() and sha256(output.read_bytes()) not in (digest, run['replace_output_sha256']):
            raise GateError('OUTPUT_EXISTS_OR_BASELINE_CHANGED')
        if sha256(Path(run['document']).read_bytes()) != digest:
            raise GateError('DOCUMENT_CHANGED_BEFORE_PUBLICATION')
        atomic_write(output, body)
        if sha256(output.read_bytes()) != digest:
            raise GateError('OUTPUT_CHANGED_DURING_PUBLICATION')
    result = {'status': 'delivered', 'scope': 'published_snapshot', 'run_id': run['run_id'], 'document_sha256': digest, 'output': str(output), 'format_contract': run['format_contract'], 'writing_check_id': writing['check_id'], 'review_check_id': review['check_id'], 'handoff_check': checked_handoff, 'deliverable': True}
    try:
        atomic_write(directory / 'delivery.json', json_bytes(result))
    except OSError as error:
        result.update(status='published_but_receipt_failed', published=True, deliverable=False, errors=[str(error)])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest='action', required=True)
    for action in ('init', 'check-writing', 'check-review', 'deliver'):
        command = subparsers.add_parser(action)
        command.add_argument('--run-dir', required=True, type=Path)
        if action == 'init':
            command.add_argument('--document', required=True, type=Path)
            command.add_argument('--output', required=True, type=Path)
            command.add_argument('--writer-id', required=True)
            command.add_argument('--writer-skill', required=True, choices=WRITING_SKILLS,
                                 type=lambda value: LEGACY_WRITER_NAMES.get(value, value))
            command.add_argument('--format-contract', type=Path)
            command.add_argument('--replace-output-sha256')
        if action in ('check-writing', 'check-review'):
            command.add_argument('--actor-id', required=True)
        if action == 'check-writing':
            command.add_argument('--evidence-reference', required=True)
        if action == 'check-review':
            command.add_argument('--review-report', required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'init':
            result = initialize(args)
        else:
            with file_lock(args.run_dir.resolve() / '.lock'):
                (args.run_dir.resolve() / 'delivery.json').unlink(missing_ok=True)
                run, manifest_sha256 = load_run(args.run_dir.resolve())
                if args.action == 'deliver':
                    result = deliver(args, run, manifest_sha256)
                else:
                    result = record_check(args, 'writing' if args.action == 'check-writing' else 'review', run, manifest_sha256)
        print(json_bytes(result).decode('utf-8'))
        if args.action == 'init':
            return 0
        return 0 if result.get('deliverable' if args.action == 'deliver' else 'passed') is True else 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(json_bytes({'status': 'blocked', 'deliverable': False, 'errors': [str(error)]}).decode('utf-8'))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
