#!/usr/bin/env python3
"""Install one Skill or a named bundle in one discovery directory."""

import argparse
import os
import re
import sys
from pathlib import Path

from _bundles import load_bundles, validate_bundles

ROOT = Path(__file__).resolve().parents[2]

NAME = re.compile(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('skill', nargs='?', help='directory name under skills/')
    parser.add_argument('--bundle', help='bundle id from catalog/bundles.json')
    parser.add_argument('--into', required=True, type=Path, help='target .codex/skills, .agents/skills or .github/skills directory')
    parser.add_argument('--apply', action='store_true', help='create the link after preview')
    args = parser.parse_args()
    if bool(args.skill) == bool(args.bundle):
        parser.error('specify exactly one Skill or --bundle')
    if args.bundle:
        catalog = load_bundles(ROOT)
        names = {path.name for path in (ROOT / 'skills').iterdir()
                 if path.is_dir() and not path.is_symlink() and (path / 'SKILL.md').is_file()}
        errors = validate_bundles(catalog, names)
        if errors:
            parser.error('invalid bundle catalog: ' + errors[0])
        bundle = next((item for item in catalog['bundles'] if item['id'] == args.bundle), None)
        if bundle is None:
            parser.error(f'unknown bundle: {args.bundle}')
        selected = bundle['skills']
    else:
        if not NAME.fullmatch(args.skill):
            parser.error(f'invalid Skill name: {args.skill}')
        selected = [args.skill]
    sources = [ROOT / 'skills' / name for name in selected]
    for source in sources:
        if not source.is_dir() or source.is_symlink() or not (source / 'SKILL.md').is_file():
            parser.error(f'unknown or invalid Skill: {source.name}')
    destination_dir = args.into.expanduser().resolve()
    if destination_dir.name != 'skills' or destination_dir.parent.name not in ('.codex', '.agents', '.github'):
        parser.error('--into must be an existing .codex/skills, .agents/skills or .github/skills directory')
    if not destination_dir.is_dir():
        parser.error(f'destination directory does not exist: {destination_dir}')
    actions = []
    conflicts = []
    for source in sources:
        destination = destination_dir / source.name
        if (
            destination.is_symlink()
            and not destination.readlink().anchor
            and destination.resolve() == source.resolve()
        ):
            actions.append(('installed', destination, None))
        elif destination.exists() or destination.is_symlink():
            conflicts.append(destination)
        else:
            try:
                link_text = os.path.relpath(source, destination_dir)
            except ValueError:
                parser.error('relative Skill links require the central repository and discovery directory on the same drive')
            actions.append(('create', destination, link_text))
    for destination in conflicts:
        print('CONFLICT', destination)
    if conflicts:
        return 1
    for action, destination, link_text in actions:
        if action == 'installed':
            print('installed', destination)
        else:
            print('CREATE' if args.apply else 'PLAN', destination, '->', link_text)
    if args.apply:
        created = []
        try:
            for action, destination, link_text in actions:
                if action == 'create':
                    destination.symlink_to(link_text, target_is_directory=True)
                    created.append(destination)
        except OSError as exc:
            for destination in reversed(created):
                destination.unlink()
            print('ERROR: installation rolled back:', exc, file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
