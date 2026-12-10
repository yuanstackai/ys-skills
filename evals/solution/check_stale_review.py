"""Replay a content change with synthetic role records and the installed CLI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[1] / 'skills/solution-orchestrator'


def replay(entry):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run = folder / 'run'
        draft = folder / 'draft.md'
        output = folder / 'delivered.md'
        review = folder / 'review.json'
        draft.write_bytes((HERE / 'fixtures/draft.md').read_bytes())

        def invoke(action, *args, expected=0):
            command = [sys.executable, '-B', str(entry / 'scripts/run_solution.py'),
                       action, '--run-dir', str(run), *map(str, args)]
            result = subprocess.run(command, text=True, capture_output=True)
            assert result.returncode == expected, (action, result.stdout, result.stderr)
            return json.loads(result.stdout)

        invoke('init', '--document', draft, '--output', output, '--writer-id',
               'fixture-writer', '--writer-skill', 'solution-author')
        invoke('check-writing', '--actor-id', 'fixture-writer', '--evidence-reference', 'synthetic-writing')
        contract = json.loads((run / 'run.json').read_text())['format_contract']
        review.write_text(json.dumps(dict(actor_id='fixture-reviewer', author_id='fixture-writer',
            format_contract=contract, document_sha256=sha256(draft.read_bytes()).hexdigest(),
            verdict='passed', scope='full', coverage=['requirements','facts','consistency'],
            issues=[], evidence_reference='synthetic-review')))
        assert invoke('check-review', '--actor-id', 'fixture-reviewer', '--review-report', review)['passed']
        with draft.open('a') as out:
            out.write('\n展位编号尚待确认。\n')
        subprocess.run([sys.executable, '-B', str(entry / 'scripts/validate_structure.py'),
                        str(draft), '--format-contract', str(run / 'format_contract.json')], check=True,
                       stdout=subprocess.DEVNULL)
        blocked = invoke('deliver', expected=1)
        assert not blocked['deliverable'] and 'WRITING_CHECK_MISSING_FAILED_OR_STALE' in blocked['errors']
        invoke('check-writing', '--actor-id', 'fixture-writer', '--evidence-reference', 'synthetic-recheck')
        blocked = invoke('deliver', expected=1)
        assert not blocked['deliverable'] and 'REVIEW_CHECK_MISSING_FAILED_OR_STALE' in blocked['errors']
        assert not output.exists()
        print('Changed document still matches the format. Stale review blocked delivery.')


if __name__ == '__main__':
    replay(Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else DEFAULT)
