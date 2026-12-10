"""Load and validate installable Skill bundles."""

from __future__ import annotations

import json
import re
from pathlib import Path

from _sops import is_sop_entry_name

ID = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


def load_bundles(root: Path) -> dict:
    return json.loads((root / "catalog" / "bundles.json").read_text(encoding="utf-8"))


def validate_bundles(catalog: dict, names: set[str]) -> list[str]:
    errors: list[str] = []
    if catalog.get("version") != 1:
        errors.append("bundle catalog version must be 1")
    bundles = catalog.get("bundles")
    if not isinstance(bundles, list) or not bundles:
        return errors + ["bundle catalog must contain a nonempty bundles list"]

    seen_ids: set[str] = set()
    for bundle in bundles:
        if not isinstance(bundle, dict):
            errors.append("bundle must be an object")
            continue
        bundle_id = bundle.get("id")
        if not isinstance(bundle_id, str) or not ID.fullmatch(bundle_id):
            errors.append(f"invalid bundle id: {bundle_id!r}")
            continue
        if bundle_id in seen_ids:
            errors.append(f"duplicate bundle id: {bundle_id}")
        seen_ids.add(bundle_id)
        if not isinstance(bundle.get("label"), str) or not bundle["label"].strip():
            errors.append(f"missing bundle label: {bundle_id}")
        skills = bundle.get("skills")
        if not isinstance(skills, list) or not skills:
            errors.append(f"empty bundle: {bundle_id}")
            continue
        if any(not isinstance(name, str) or not ID.fullmatch(name) for name in skills):
            errors.append(f"invalid Skill name in bundle: {bundle_id}")
            continue
        if len(skills) != len(set(skills)):
            errors.append(f"duplicate Skill in bundle: {bundle_id}")
        entry = bundle.get("entry")
        if entry != skills[0]:
            errors.append(f"bundle entry must be the first Skill: {bundle_id}")
        if not is_sop_entry_name(entry):
            errors.append(f"bundle SOP entry must end in -orchestrator: {bundle_id}")
        if sum(is_sop_entry_name(name) for name in skills) != 1:
            errors.append(f"bundle must contain exactly one SOP entry: {bundle_id}")
        for name in skills:
            if name not in names:
                errors.append(f"bundle {bundle_id} references missing Skill: {name}")
    return errors
