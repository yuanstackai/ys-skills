"""Validate the single-entry contract for managed SOPs."""

from __future__ import annotations

import json
import re
from pathlib import Path

ID = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


def is_sop_entry_name(name: object) -> bool:
    """识别使用统一编排后缀的 SOP 入口。"""
    return isinstance(name, str) and name.endswith("-orchestrator")


def load_sops(root: Path) -> dict:
    return json.loads((root / "catalog" / "sops.json").read_text(encoding="utf-8"))


def validate_sops(catalog: dict, names: set[str]) -> list[str]:
    errors: list[str] = []
    if catalog.get("version") != 1:
        errors.append("SOP catalog version must be 1")
    entries = catalog.get("sops")
    if not isinstance(entries, list) or not entries:
        return errors + ["SOP catalog must contain a nonempty sops list"]

    seen_entries: set[str] = set()
    for item in entries:
        if not isinstance(item, dict):
            errors.append("SOP must be an object")
            continue
        entry = item.get("entry")
        if not isinstance(entry, str) or len(entry) > 64 or not ID.fullmatch(entry):
            errors.append(f"invalid SOP entry: {entry!r}")
            continue
        if entry in seen_entries:
            errors.append(f"duplicate SOP entry: {entry}")
        seen_entries.add(entry)
        if entry not in names:
            errors.append(f"missing SOP entry Skill: {entry}")
        if not is_sop_entry_name(entry):
            errors.append(f"SOP entry must end in -orchestrator: {entry}")
            continue
        if "migration_target" in item:
            errors.append(f"remove obsolete SOP migration target: {entry}")

    for name in names:
        if not isinstance(name, str) or len(name) > 64 or not ID.fullmatch(name):
            errors.append(f"invalid managed Skill name: {name!r}")
            continue
        if name.startswith("yuanstack-"):
            errors.append(f"obsolete managed Skill prefix: {name}")
        if is_sop_entry_name(name) and name not in seen_entries:
            errors.append(f"unregistered SOP entry: {name}")
    return errors
