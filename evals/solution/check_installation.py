"""Exercise preview, apply and a portable, standalone copy of each public entry."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / 'skills'
BUNDLES = json.loads((ROOT / 'catalog/bundles.json').read_text())['bundles']
NAMES = next(bundle['skills'] for bundle in BUNDLES if bundle['id'] == 'solution')


def check_install(options, names, folder):
    folder.mkdir(parents=True)
    command = [sys.executable, '-B', str(ROOT / 'packages/scripts/link.py'), *options, '--into', str(folder)]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    assert not list(folder.iterdir())
    subprocess.run([*command, '--apply'], check=True, stdout=subprocess.DEVNULL)
    assert sorted(p.name for p in folder.iterdir()) == sorted(names)
    for name in names:
        entry = folder / name
        assert entry.is_symlink() and entry.resolve() == SKILLS / name
        assert f'name: {name}\n' in (entry / 'SKILL.md').read_text()


def main():
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        check_install(['--bundle', 'solution'], NAMES, root / 'bundle/.agents/skills')
        for name in NAMES:
            links = root / name / ".agents/skills"
            check_install([name], [name], links)
            only = root / ('portable-' + name)
            shutil.copytree(links / name, only, symlinks=True)
            for item in only.rglob('*'):
                assert not item.is_symlink(), item
            # Solution resources use inline Markdown links with simple, space-free paths.
            for doc in only.rglob('*.md'):
                for link in re.findall(r'\]\(([^\s)]+)\)', doc.read_text()):
                    path = link.split('#', 1)[0]
                    if path and '://' not in path:
                        target = (doc.parent / path).resolve()
                        assert target.is_relative_to(only) and target.exists(), (doc, link)
        template = Path('assets/technical-solution-template.md')
        authoritative = (SKILLS / 'solution-author' / template).read_bytes()
        for name in ['solution-design', 'solution-orchestrator']:
            assert (SKILLS / name / template).read_bytes() == authoritative
        rules = json.loads((SKILLS / 'solution-orchestrator/references/structure-contract.json').read_text())
        assert re.findall(r'^## (.+)$', authoritative.decode(), re.M) == rules['headings']
    print('Bundle, five single installations, portable links and template parity passed.')


if __name__ == '__main__':
    main()
