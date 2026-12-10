#!/usr/bin/env python3
"""只读校验技术方案 Markdown 结构；不代替需求、事实或语义审查。"""

import argparse
import hashlib
import json
from pathlib import Path
import re

CONTRACT = Path(__file__).resolve().parents[1] / 'references/structure-contract.json'


def normalize_heading(value):
    value = re.sub(r'(?:^|[ \t]+)#+[ \t]*$', '', value.strip())
    return re.sub(r'^\d+[.、．](?!\d)\s*', '', value).strip()


def _visible_line(line: str, in_comment: bool, *, mask_code: bool = True) -> tuple[str, bool]:
    """去除围栏外注释并保护行内代码；保留原行号与可见内容判定。"""
    parts: list[str] = []
    cursor = 0
    while cursor < len(line):
        if in_comment:
            end = line.find('-->', cursor)
            if end < 0:
                break
            cursor = end + 3
            in_comment = False
        elif line.startswith('<!--', cursor):
            in_comment = True
            cursor += 4
        elif line[cursor] == chr(92) and cursor + 1 < len(line) and line[cursor + 1] in '<`' + chr(92):
            # 被转义的标签起始/反引号只作为可见文本，不开启语法状态。
            parts.append('XX' if mask_code else line[cursor:cursor + 2])
            cursor += 2
        elif line[cursor] == '`':
            opening = re.match(r'`+', line[cursor:]).group()
            end = next((match for match in re.finditer(r'`+', line[cursor + len(opening):])
                        if len(match.group()) == len(opening)), None)
            if end is None:
                parts.append(opening)
                cursor += len(opening)
            else:
                finish = cursor + len(opening) + end.end()
                # 代码本身是可见正文，但其中 HTML 不能改变章节结构。
                parts.append('X' * (finish - cursor) if mask_code else line[cursor:finish])
                cursor = finish
        else:
            parts.append(line[cursor])
            cursor += 1
    return ''.join(parts), in_comment


def scan(text):
    lines = text.removeprefix('\ufeff').splitlines()
    headings, errors, visible = [], [], []
    fence = None
    comment = False
    cleaned = {}
    start = 0
    if lines and lines[0].strip() == '---':
        close = next((i for i in range(1, len(lines)) if lines[i].strip() == '---'), None)
        if close is None:
            return lines, [], ['unclosed_frontmatter'], []
        start = close + 1
    for index in range(start, len(lines)):
        line = lines[index]
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= fence[1] and not marker[2].strip():
                fence = None
            elif line.strip():
                visible.append(index)
            continue
        if not comment and marker:
            # 先识别原始代码围栏；说明串中的 HTML 注释符仍是字面值。
            if marker[1][0] == '`' and '`' in marker[2]:
                errors.append(f'invalid_code_fence_info:line_{index + 1}')
            else:
                fence = (marker[1][0], len(marker[1]))
            continue
        if not comment and line.expandtabs(4).startswith('    '):
            # 缩进代码中的 HTML/注释符是示例，不是隐藏正文或额外标题。
            cleaned[index] = line
            if line.strip():
                visible.append(index)
            continue
        heading_line, _ = _visible_line(line, comment, mask_code=False)
        line, comment = _visible_line(line, comment)
        cleaned[index] = heading_line
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if marker:
            # 注释结束后的围栏也必须遵守同一说明串约束。
            if marker[1][0] == '`' and '`' in marker[2]:
                errors.append(f'invalid_code_fence_info:line_{index + 1}')
            else:
                fence = (marker[1][0], len(marker[1]))
            continue
        if re.search(r'<h[12](?:\s|>|$)', line, re.IGNORECASE):
            errors.append(f'html_heading_not_supported:line_{index + 1}')
        atx = re.match(r'^ {0,3}(#{1,6})(?:[ \t]+(.*?)|[ \t]*)$', heading_line)
        if atx:
            if len(atx[1]) <= 2:
                headings.append((index, len(atx[1]), normalize_heading(atx[2] or '')))
            continue
        underline = re.match(r'^ {0,3}(=+|-+)\s*$', line)
        if underline and index > start and index - 1 in visible:
            previous = cleaned[index - 1].strip()
            if previous and not previous.startswith(('#', '|', '>')) and not cleaned[index - 1].expandtabs(4).startswith('    '):
                headings.append((index - 1, 1 if underline[1][0] == '=' else 2, normalize_heading(previous)))
                visible.remove(index - 1)
                continue
        # 定义和分隔线不构成可见正文，不能使空章通过。
        reference = re.match(r'^ {0,3}\[[^\]]+\]:[ \t]*(.*)$', heading_line)
        if reference:
            # 多行定义不渲染正文；未实现其完整语法时明确拒绝，避免续行使空章通过。
            continuation = lines[index + 1] if index + 1 < len(lines) else ''
            if not reference[1].strip() or re.match(r'''^[ \t]*["'(]''', continuation):
                errors.append(f'multiline_link_reference_not_supported:line_{index + 1}')
            continue
        if re.fullmatch(r' {0,3}(?:(?:\*[ \t]*){3,}|(?:_[ \t]*){3,}|(?:-[ \t]*){3,})', line):
            continue
        # 原始 HTML 可将 Markdown 标题吞成普通文本；本检查器明确拒绝该混用。
        block_tag = r'^ {0,3}</?(?:div|table|pre|script|style|section|article|p|ul|ol|dl|blockquote)(?=[\s/>]|$)'
        standalone_tag = r' {0,3}</?[A-Za-z][\w:-]*(?:\s[^>]*)?/?>\s*'
        if re.search(block_tag, line, re.IGNORECASE) or re.fullmatch(standalone_tag, line):
            errors.append(f'raw_html_block_not_supported:line_{index + 1}')
        # 空引用和空列表项不产生可见正文。
        if re.match(r'^ {0,3}(?:>[ \t]*)+$', line) or re.match(r'^ {0,3}(?:[-+*]|[0-9]+[.)])[ \t]*$', line):
            continue
        if line.strip() and not line.strip().startswith('<!--'):
            visible.append(index)
    if fence:
        errors.append('unclosed_code_fence')
    if comment:
        errors.append('unclosed_html_comment')
    return lines, sorted(headings), errors, visible


def validate(text, *, headings=None, title_mode='h1'):
    expected = list(headings) if headings is not None else json.loads(CONTRACT.read_text(encoding='utf-8'))['headings']
    if not expected or any(not isinstance(h, str) or not h.strip() for h in expected) or len(set(expected)) != len(expected):
        raise ValueError('expected headings must be nonempty and unique')
    # 显式模板与正文使用同一归一化口径；编号不能导致一致模板被误拒绝。
    expected = [normalize_heading(heading) for heading in expected]
    if any(not heading for heading in expected) or len(set(expected)) != len(expected):
        raise ValueError('normalized expected headings must be nonempty and unique')
    if title_mode not in ('h1', 'external'):
        raise ValueError('invalid title mode')
    lines, found, errors, visible = scan(text)
    titles = [item for item in found if item[1] == 1]
    if title_mode == 'h1' and (len(titles) != 1 or not titles[0][2]):
        errors.append('exactly_one_nonempty_h1_required')
    if title_mode == 'external' and titles:
        errors.append('external_title_mode_forbids_body_h1')
    sections = [item for item in found if item[1] == 2]
    actual = [item[2] for item in sections]
    if actual != expected:
        errors.append('chapter_names_order_or_count_mismatch')
    if titles and sections and titles[0][0] > sections[0][0]:
        errors.append('title_must_precede_chapters')
    for i, section in enumerate(sections):
        end = sections[i + 1][0] if i + 1 < len(sections) else len(lines)
        if not any(section[0] < index < end for index in visible):
            errors.append(f'empty_chapter:{section[2]}')
    return {
        'valid': not errors,
        'scope': 'structure_only',
        'document_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
        'expected_source': 'explicit_override' if headings is not None else 'central_default',
        'expected_headings': expected,
        'actual_headings': actual,
        'title_mode': title_mode,
        'errors': errors,
    }


def read_format_contract(document, contract_path):
    payload = contract_path.read_bytes()
    contract = json.loads(payload.decode('utf-8'))
    required = {'source', 'headings', 'title_mode', 'scope', 'document'}
    if not isinstance(contract, dict) or set(contract) != required:
        raise ValueError('format_contract_fields_invalid')
    source = contract['source']
    if (not isinstance(source, dict) or set(source) != {'kind', 'reference'}
            or source['kind'] not in ('central_default', 'user', 'project')
            or not isinstance(source['reference'], str) or not source['reference'].strip()):
        raise ValueError('format_contract_source_invalid')
    headings = contract['headings']
    if not isinstance(headings, list):
        raise ValueError('format_contract_headings_invalid')
    scope = contract['scope']
    if not isinstance(scope, str) or not (scope == 'full' or (scope.startswith('local:') and scope[6:].strip())):
        raise ValueError('format_contract_scope_invalid')
    current = contract['document']
    if not isinstance(current, str) or not current.strip():
        raise ValueError('format_contract_document_invalid')
    current_path = Path(current)
    if not current_path.is_absolute():
        current_path = contract_path.parent / current_path
    if current_path.resolve() != document.resolve():
        raise ValueError('format_contract_document_mismatch')
    if source['kind'] == 'central_default':
        default = json.loads(CONTRACT.read_text(encoding='utf-8'))['headings']
        if headings != default or contract['title_mode'] != 'h1':
            raise ValueError('central_default_contract_cannot_be_overridden')
    return contract, hashlib.sha256(payload).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=Path, help='待校验的 Markdown；只读，不修改文件')
    parser.add_argument('--format-contract', type=Path, help='作者与审查者交接的同一格式合同 JSON')
    parser.add_argument('--expected-heading', action='append', help='明确例外模板的主章节，须同时提供 --override-source')
    parser.add_argument('--title-mode', choices=['h1', 'external'], help='明确外部标题渲染合同才使用 external')
    parser.add_argument('--override-source', help='用户/项目明确例外模板或渲染合同的非空来源依据')
    args = parser.parse_args()
    try:
        if args.format_contract:
            if args.expected_heading is not None or args.title_mode is not None or args.override_source is not None:
                raise ValueError('format_contract_conflicts_with_manual_options')
            contract, contract_sha256 = read_format_contract(args.document, args.format_contract)
            headings, title_mode = contract['headings'], contract['title_mode']
            source, scope = contract['source'], contract['scope']
        else:
            override = args.expected_heading is not None or args.title_mode == 'external'
            if (override or args.override_source is not None) and not (args.override_source or '').strip():
                raise ValueError('explicit_override_requires_source_reference')
            headings, title_mode = args.expected_heading, args.title_mode or 'h1'
            source = ({'kind': 'explicit_override', 'reference': args.override_source}
                      if override else {'kind': 'central_default', 'reference': str(CONTRACT)})
            scope = 'full'
        payload = args.document.read_bytes()
        result = validate(payload.decode('utf-8'), headings=headings, title_mode=title_mode)
        result['document'] = str(args.document.resolve())
        result['document_sha256'] = hashlib.sha256(payload).hexdigest()
        result['format_source'] = source
        result['format_scope'] = scope
        if args.format_contract:
            result['expected_source'] = source['kind']
            result['format_contract_sha256'] = contract_sha256
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({'valid': False, 'scope': 'structure_only', 'errors': [str(error)]}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
