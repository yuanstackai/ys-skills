#!/usr/bin/env python3
"""Render or verify the human-readable Skill category index."""

import argparse
from pathlib import Path

from _catalog import load_catalog, render_catalog

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the index is out of date")
    args = parser.parse_args()
    target = ROOT / "docs" / "技能分类索引.md"
    expected = render_catalog(load_catalog(ROOT))
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != expected:
            print("category index out of date; run python3 packages/scripts/render_categories.py")
            return 1
        print("category index current")
        return 0
    target.write_text(expected, encoding="utf-8")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
