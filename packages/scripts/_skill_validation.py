"""供 doctor 与调用图发现复用的只读 Skill 结构校验；不联网或执行资源。"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlsplit


def read_skill_document(skill_file: Path) -> tuple[dict[str, object], str]:
    """返回元数据与正文；无效原件抛出 ValueError，读取错误由调用方定位。"""
    import yaml

    if skill_file.is_symlink():
        raise ValueError('Skill source file is a symlink')
    lines = skill_file.read_text(encoding='utf-8').splitlines()
    if not lines or lines[0] != '---':
        raise ValueError('missing frontmatter')
    close = next((index for index, line in enumerate(lines[1:], 1) if line == '---'), None)
    if close is None:
        raise ValueError('unclosed frontmatter')
    source = '\n'.join(lines[1:close])
    try:
        # 在 SafeLoader 展开合并键之前检查显式键；合法继承覆盖不算重复。
        pending = [yaml.compose(source, Loader=yaml.SafeLoader)]
        visited: set[int] = set()
        while pending:
            node = pending.pop()
            if node is None or id(node) in visited:
                continue
            visited.add(id(node))
            if isinstance(node, yaml.MappingNode):
                keys: set[tuple[str, str]] = set()
                for key, value in node.value:
                    if not isinstance(key, yaml.ScalarNode) or key.tag not in {
                        'tag:yaml.org,2002:str', 'tag:yaml.org,2002:merge',
                    }:
                        raise ValueError('frontmatter keys must be unique strings')
                    identity = (key.tag, key.value)
                    if identity in keys:
                        raise ValueError('frontmatter keys must be unique strings')
                    keys.add(identity)
                    pending.append(value)
            elif isinstance(node, yaml.SequenceNode):
                pending.extend(node.value)
        metadata = yaml.safe_load(source)
    except yaml.YAMLError as exc:
        mark = getattr(exc, 'problem_mark', None)
        location = f' at line {mark.line + 2}' if mark else ''
        raise ValueError(f'invalid frontmatter YAML{location}') from exc
    if not isinstance(metadata, dict):
        raise ValueError('frontmatter must be a mapping')
    if metadata.get('name') != skill_file.parent.name:
        raise ValueError('name mismatch with Skill directory')
    description = metadata.get('description')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('description must be a nonempty string')
    if len(description) > 1024:
        raise ValueError('description exceeds 1024 characters')
    return metadata, '\n'.join(lines[close + 1:])


def validate_local_links(skill_file: Path, body: str) -> list[str]:
    """校验主正文的 CommonMark 链接/图片目标；忽略代码、远端和绝对路径。"""
    from markdown_it import MarkdownIt

    errors: list[str] = []
    seen: set[str] = set()
    for token in MarkdownIt('commonmark').parse(body):
        for child in token.children or []:
            target = child.attrGet('href') if child.type == 'link_open' else (
                child.attrGet('src') if child.type == 'image' else None
            )
            if not target or target in seen:
                continue
            seen.add(target)
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            path = unquote(parsed.path)
            # 这些属于调用项目或运行时参数；doctor 不猜项目根、变量或占位值。
            if path.startswith(('/', '~', '$')) or any(mark in path for mark in ('<', '>', '${')):
                continue
            try:
                (skill_file.parent / path).stat()
            except FileNotFoundError:
                errors.append(f'missing local resource: {target}')
            except (OSError, ValueError):
                errors.append(f'cannot inspect local resource: {target}')
    return errors
