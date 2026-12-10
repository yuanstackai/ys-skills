"""Check documented script paths against this central Skill's actual resources.

This adapts the upstream path regression to a single central source. Both
skill-relative and the documented project discovery paths resolve to that source;
the upstream repository's CLI/plugin copies and catalog generator are not required.
"""

import re
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]
INVOCATION = re.compile(r'(?<![\w/.-])(?:python3?|node|bash)\s+"?([^\s"`\']+\.(?:py|cjs|js|mjs|sh))')
PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}/"


def shipped_invocations():
    for md in sorted(SKILL_ROOT.rglob("*.md")):
        for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            for match in INVOCATION.finditer(line):
                yield SKILL_ROOT, md, lineno, match.group(1)


def resolve(skill_dir, md, path):
    """Return (target, None) for a skill-relative path, or (None, reason)."""
    if path.startswith(PLUGIN_ROOT):
        return None, "the central source does not depend on CLAUDE_PLUGIN_ROOT"
    project_prefix = f".codex/skills/{skill_dir.name}/"
    if path.startswith(project_prefix):
        return skill_dir / path[len(project_prefix):], None
    if path.startswith("scripts/"):
        return skill_dir / path, None
    if path.startswith("../"):
        parts = path.split("/")
        if len(parts) > 3 and parts[2] == "scripts" and (skill_dir.parent / parts[1]).is_dir():
            return skill_dir.parent / parts[1] / "/".join(parts[2:]), None
        return None, "a sibling invocation must be ../<skill>/scripts/<file> and the sibling must ship"
    return None, "not skill-relative (expected scripts/<file> or ../<skill>/scripts/<file>)"


class SkillScriptPathsTest(unittest.TestCase):
    def test_every_shipped_markdown_invocation_resolves_from_the_skill_directory(self):
        problems, seen = [], 0
        for skill_dir, md, lineno, path in shipped_invocations():
            seen += 1
            target, reason = resolve(skill_dir, md, path)
            if reason is None and not target.is_file():
                reason = f"no such file: {target}"
            if reason:
                problems.append(f"{md.relative_to(SKILL_ROOT)}:{lineno}: {path} -- {reason}")
        self.assertGreater(seen, 0, "extractor found no documented invocations")
        self.assertEqual(problems, [], "\n" + "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
