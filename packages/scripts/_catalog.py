"""Read and render the Skill category catalog."""

from __future__ import annotations

import json
import re
from pathlib import Path

CATEGORY_ID = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


def load_catalog(root: Path) -> dict:
    return json.loads((root / "catalog" / "skills.json").read_text(encoding="utf-8"))


def validate_catalog(catalog: dict, names: set[str]) -> list[str]:
    errors: list[str] = []
    if catalog.get("version") != 2:
        errors.append("catalog version must be 2")
    categories = catalog.get("categories")
    if not isinstance(categories, list) or not categories:
        return errors + ["catalog categories must be a nonempty list"]

    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    for category in categories:
        if not isinstance(category, dict):
            errors.append("catalog category must be an object")
            continue
        category_id = category.get("id")
        label = category.get("label")
        skills = category.get("skills")
        if not isinstance(category_id, str) or not CATEGORY_ID.fullmatch(category_id):
            errors.append(f"invalid category id: {category_id!r}")
            continue
        if category_id in seen_ids:
            errors.append(f"duplicate category id: {category_id}")
        seen_ids.add(category_id)
        if not isinstance(label, str) or not label.strip():
            errors.append(f"missing label: {category_id}")
        if "preferred_prefix" in category:
            errors.append(f"obsolete preferred prefix: {category_id}")
        if not isinstance(skills, list) or not skills:
            errors.append(f"empty skills list: {category_id}")
            continue
        if skills != sorted(skills):
            errors.append(f"skills not sorted: {category_id}")
        for name in skills:
            if not isinstance(name, str):
                errors.append(f"invalid Skill name in {category_id}: {name!r}")
                continue
            if name in seen_names:
                errors.append(f"Skill has multiple categories: {name}")
            seen_names.add(name)
            if name not in names:
                errors.append(f"catalog references missing Skill: {name}")
    for name in sorted(names - seen_names):
        errors.append(f"uncategorized Skill: {name}")
    return errors


def render_catalog(catalog: dict) -> str:
    lines = [
        "# Skill 分类索引",
        "",
        "每个 Skill 只有一个主类别。类别用于查找，不决定名称前缀，也不改变 `skills/<name>/` 的扁平原件结构。",
        "",
        "分类源文件为 [`catalog/skills.json`](../catalog/skills.json)；本页由 `python3 packages/scripts/render_categories.py` 生成。新自管 Skill 的命名与复用规则见 [维护规范](维护规范.md)：SOP 编排入口使用真实业务名加 `-orchestrator`，独立 Skill 使用业务/对象/动作名，不加维护者前缀。",
        "",
        "| 类别 | 数量 |",
        "|---|---:|",
    ]
    for category in catalog["categories"]:
        lines.append(
            f"| [{category['label']}](#{category['id']}) | {len(category['skills'])} |"
        )
    for category in catalog["categories"]:
        lines.extend(
            [
                "",
                f"<a id=\"{category['id']}\"></a>",
                f"## {category['label']}",
                "",
                category["description"],
                "",
            ]
        )
        for name in category["skills"]:
            lines.append(f"- [{name}](../skills/{name}/SKILL.md)")
    return "\n".join(lines) + "\n"
