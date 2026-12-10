"""静态检查 SOP 可选的独立 Skill 依赖图；不执行流程或验收业务产物。"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

from _skill_validation import read_skill_document


def _nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_workflow(
    workflow: object,
    *,
    known_skills: set[str],
    owner: str,
    orchestrators: set[str],
) -> list[str]:
    """用显式原件名和登记入口检查 schema v2；不修改输入或读取业务文件。"""
    if not isinstance(workflow, dict):
        return ["workflow must be an object"]
    errors: list[str] = []
    if type(workflow.get("version")) is not int or workflow["version"] != 2:
        errors.append("workflow version must be 2; version 1 stage graphs are unsupported")
    nodes = workflow.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        return errors + ["workflow must contain a nonempty nodes list"]

    dependencies: dict[str, list[str]] = {}
    for index, node in enumerate(nodes):
        label = f"node[{index}]"
        if not isinstance(node, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in node:
            if field not in {"skill", "requires"}:
                errors.append(f"{label} unsupported field: {field}; only skill and requires are allowed")
        skill = node.get("skill")
        if not _nonempty_string(skill):
            errors.append(f"{label} skill must be a nonempty string")
            continue
        label = f"node {skill}"
        if skill not in known_skills:
            errors.append(f"{label} unknown Skill: {skill}")
        if skill == owner:
            errors.append(f"{label} owner orchestrator cannot be a node")
        elif skill in orchestrators:
            errors.append(f"{label} registered orchestrator cannot be a node")
        duplicate = skill in dependencies
        if duplicate:
            errors.append(f"duplicate node Skill: {skill}")
        requires = node.get("requires")
        valid_requires: list[str] = []
        if not isinstance(requires, list):
            errors.append(f"{label} requires must be a list")
        else:
            for required in requires:
                if not _nonempty_string(required):
                    errors.append(f"{label} dependency must be a nonempty Skill name")
                    continue
                if required in valid_requires:
                    errors.append(f"{label} duplicate dependency: {required}")
                else:
                    valid_requires.append(required)
                if required == skill:
                    errors.append(f"{label} cannot depend on itself")
        if not duplicate:
            dependencies[skill] = valid_requires

    children: dict[str, list[str]] = {skill: [] for skill in dependencies}
    remaining: dict[str, int] = {skill: 0 for skill in dependencies}
    for skill, requires in dependencies.items():
        for required in requires:
            if required not in dependencies:
                errors.append(f"node {skill} unknown dependency: {required}")
            else:
                children[required].append(skill)
                remaining[skill] += 1
    ready = deque(skill for skill, count in remaining.items() if count == 0)
    visited = 0
    while ready:
        visited += 1
        for child in children[ready.popleft()]:
            remaining[child] -= 1
            if remaining[child] == 0:
                ready.append(child)
    if visited != len(dependencies):
        errors.append("workflow contains a dependency cycle")

    entrypoints = workflow.get("entrypoints")
    if not isinstance(entrypoints, dict) or not entrypoints:
        errors.append("workflow must contain nonempty entrypoints")
        return errors
    for mode, selected in entrypoints.items():
        if not _nonempty_string(mode):
            errors.append("entrypoint mode must be a nonempty string")
        if not isinstance(selected, list) or not selected:
            errors.append(f"entrypoint {mode!r} must contain a nonempty Skill list")
            continue
        seen: set[str] = set()
        for skill in selected:
            if not _nonempty_string(skill):
                errors.append(f"entrypoint {mode!r} Skill must be a nonempty string")
                continue
            if skill in seen:
                errors.append(f"entrypoint {mode!r} duplicate Skill: {skill}")
            seen.add(skill)
            if skill not in dependencies:
                errors.append(f"entrypoint {mode!r} unknown node Skill: {skill}")
        # 局部入口允许上游产物由外部提供；静态检查不猜测运行时验收状态。
    return errors


def _available_skill_names(root: Path) -> tuple[set[str], list[str]]:
    """只从目录名与 frontmatter 一致的 SKILL.md 原件发现可绑定名称。"""
    names: set[str] = set()
    errors: list[str] = []
    try:
        paths = sorted((root / "skills").iterdir())
    except FileNotFoundError:
        return names, errors
    except OSError as exc:
        return names, [f"cannot discover Skill sources: {exc}"]
    for directory in paths:
        skill_file = directory / "SKILL.md"
        try:
            if directory.is_symlink() or not directory.is_dir() or skill_file.is_symlink():
                continue
            if not skill_file.is_file():
                continue
            read_skill_document(skill_file)
            names.add(directory.name)
        except (OSError, UnicodeError) as exc:
            errors.append(f"{directory.name}: cannot read Skill source: {type(exc).__name__}")
        except ValueError as exc:
            errors.append(f"{directory.name}: {exc}")
    return names, errors


def validate_workflows(root: Path, entries: set[str]) -> list[str]:
    """只读检查已登记 SOP 的可选图，绑定真实 Skill 原件并拒绝嵌套编排。"""
    known_skills, errors = _available_skill_names(root)
    for entry in sorted(entries):
        path = root / "skills" / entry / "references" / "workflow.json"
        try:
            candidate = root
            for part in ("skills", entry, "references", "workflow.json"):
                candidate = candidate / part
                try:
                    candidate.lstat()
                except FileNotFoundError:
                    # 图文件可省略；已有路径上的悬空链接与访问错误仍需报告。
                    break
                candidate.stat()
            else:
                workflow = json.loads(path.read_text(encoding="utf-8"))
                diagnostics = validate_workflow(
                    workflow, known_skills=known_skills, owner=entry, orchestrators=entries
                )
                errors.extend(f"{entry}: {error}" for error in diagnostics)
        except (OSError, ValueError) as exc:
            errors.append(f"{entry}: cannot load references/workflow.json: {exc}")
    return errors
