#!/usr/bin/env python3
"""List Skill sources by name or category without tracking installations."""

import argparse
from pathlib import Path

from _bundles import load_bundles, validate_bundles
from _catalog import load_catalog, validate_catalog
from _sops import load_sops, validate_sops

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--categories", action="store_true", help="show category labels and counts")
    group.add_argument("--category", metavar="ID", help="list Skills in one category")
    group.add_argument("--grouped", action="store_true", help="list all Skills grouped by category")
    group.add_argument("--bundles", action="store_true", help="list installable Skill bundles")
    group.add_argument("--sops", action="store_true", help="list registered SOP entry Skills")
    group.add_argument("--bundle", metavar="ID", help="list members of one bundle")
    args = parser.parse_args()
    names = {path.name for path in (ROOT / "skills").iterdir() if (path / "SKILL.md").is_file()}
    if args.sops:
        sops = load_sops(ROOT)
        errors = validate_sops(sops, names)
        if errors:
            parser.error("SOP catalog is invalid; run packages/scripts/doctor.py: " + errors[0])
        for item in sops["sops"]:
            print(item["entry"])
        return 0
    if args.bundles or args.bundle:
        bundles = load_bundles(ROOT)
        errors = validate_bundles(bundles, names)
        if errors:
            parser.error("bundle catalog is invalid; run packages/scripts/doctor.py: " + errors[0])
        if args.bundles:
            for item in bundles["bundles"]:
                print(f"{item['id']}\t{item['label']}\t{len(item['skills'])}")
            return 0
        selected = next((item for item in bundles["bundles"] if item["id"] == args.bundle), None)
        if selected is None:
            parser.error(f"unknown bundle: {args.bundle}")
        for name in selected["skills"]:
            print(name)
        return 0
    if not (args.categories or args.category or args.grouped):
        for name in sorted(names):
            print(name)
        return 0

    catalog = load_catalog(ROOT)
    errors = validate_catalog(catalog, names)
    if errors:
        parser.error("category catalog is invalid; run packages/scripts/doctor.py: " + errors[0])
    if args.categories:
        for item in catalog["categories"]:
            print(f"{item['id']}\t{item['label']}\t{len(item['skills'])}")
        return 0
    if args.category:
        selected = next((item for item in catalog["categories"] if item["id"] == args.category), None)
        if selected is None:
            parser.error(f"unknown category: {args.category}")
        for name in selected["skills"]:
            print(name)
        return 0
    for item in catalog["categories"]:
        print(f"{item['label']} ({item['id']}, {len(item['skills'])})")
        for name in item["skills"]:
            print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
