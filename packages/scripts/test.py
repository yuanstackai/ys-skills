#!/usr/bin/env python3
"""Run repository checks and module tests, reporting all failed suites."""

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]


def test_commands():
    python = sys.executable
    yield [python, 'packages/scripts/doctor.py']
    yield [python, 'packages/scripts/render_categories.py', '--check']

    for tree in ('packages', 'skills'):
        for folder, dirs, files in os.walk(ROOT / tree):
            dirs[:] = sorted(name for name in dirs if name not in {
                '.git', '.venv', '__pycache__', 'node_modules', 'fixtures',
            })
            directory = Path(folder).relative_to(ROOT)
            if directory.name == 'tests' and any(
                name.startswith('test_') and name.endswith('.py') for name in files
            ):
                yield [python, '-m', 'unittest', 'discover', '-s', str(directory), '-v']
            for name in sorted(files):
                if name.endswith(('.test.js', '.test.mjs', '.test.cjs', '.test.ts')):
                    yield ['node', '--test', str(directory / name)]

    yield ['node', '--test', 'evals/frontend/fixtures/react-sample/src/prints.test.js']
    for script in ('solution/check_installation.py', 'solution/check_stale_review.py',
                   'reverse-app/check_asar_dry_run.py'):
        yield [python, f'evals/{script}']


def main() -> int:
    failed = []
    count = 0
    for command in test_commands():
        count += 1
        label = ' '.join(command[1:])
        print(f'\n[{count}] {label}', flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, check=False)
        except OSError as error:
            print(f'Cannot start {command[0]}: {error}', file=sys.stderr)
            failed.append(label)
        else:
            if result.returncode != 0:
                failed.append(label)

    print(f'\n{count} suites run, {len(failed)} failed.')
    for label in failed:
        print(f'FAILED: {label}')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
