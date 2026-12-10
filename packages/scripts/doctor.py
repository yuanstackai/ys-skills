#!/usr/bin/env python3
"""Check the current Skill source tree without tracking installations."""

import sys
from pathlib import Path

from _bundles import load_bundles, validate_bundles
from _catalog import load_catalog, render_catalog, validate_catalog
from _skill_validation import read_skill_document, validate_local_links
from _sops import load_sops, validate_sops
from _workflows import validate_workflows

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / 'skills'


def main() -> int:
    errors = []
    paths = sorted(path for path in SKILLS.iterdir() if path.is_dir() or path.is_symlink())
    for path in paths:
        if path.is_symlink():
            errors.append(f'Skill source is a symlink: {path}')
            continue
        skill_file = path / 'SKILL.md'
        if not skill_file.is_file():
            errors.append(f'missing SKILL.md: {path}')
            continue
        try:
            _, body = read_skill_document(skill_file)
            errors.extend(f'{skill_file}: {error}' for error in validate_local_links(skill_file, body))
        except ModuleNotFoundError as exc:
            print(f'missing validation dependency: {exc.name}; install packages/scripts/requirements-quality.txt', file=sys.stderr)
            return 2
        except (OSError, UnicodeError) as exc:
            errors.append(f'cannot read {skill_file}: {type(exc).__name__}')
        except ValueError as exc:
            errors.append(f'{skill_file}: {exc}')
    try:
        catalog = load_catalog(ROOT)
        errors.extend(validate_catalog(catalog, {path.name for path in paths if path.is_dir()}))
        bundles = load_bundles(ROOT)
        errors.extend(validate_bundles(bundles, {path.name for path in paths if path.is_dir()}))
        sops = load_sops(ROOT)
        errors.extend(validate_sops(sops, {path.name for path in paths if path.is_dir()}))
        sop_entries = {item['entry'] for item in sops['sops'] if isinstance(item, dict) and isinstance(item.get('entry'), str)}
        errors.extend(validate_workflows(ROOT, sop_entries))
        for bundle in bundles['bundles']:
            if isinstance(bundle, dict) and bundle.get('entry') not in sop_entries:
                errors.append(f"bundle entry is not a registered SOP: {bundle.get('id')}")
        index = ROOT / 'docs' / '技能分类索引.md'
        if not index.is_file() or index.read_text(encoding='utf-8') != render_catalog(catalog):
            errors.append('category index out of date: docs/技能分类索引.md')
    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors.append(f'category catalog invalid: {exc}')
    print('skills', len(paths))
    print('errors', len(errors))
    for error in errors:
        print('ERROR', error)
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
