"""本地记录命令共用的对象读取及受控文本文件写入；不判断业务内容。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any, NoReturn
import urllib.parse


def _reject_nonfinite(value: str) -> NoReturn:
    raise ValueError('JSON 不允许非有限数字')


def read_jsonl_objects(path: str | Path) -> list[dict[str, Any]]:
    """只读指定 UTF-8 JSONL；诊断不含记录原文，非对象行拒绝。"""
    records: list[dict[str, Any]] = []
    with Path(path).open('r', encoding='utf-8-sig') as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line, parse_constant=_reject_nonfinite)
            except ValueError:
                raise ValueError(f'输入第 {number} 行不是有效 JSON') from None
            if not isinstance(record, dict):
                raise ValueError(f'输入第 {number} 行必须为 JSON 对象')
            records.append(record)
    return records


def write_text_file(path: str | Path, text: str, *, overwrite: bool = False) -> None:
    """写显式普通文件；默认排他创建，获准覆盖才原子替换，失败清理临时文件。"""
    output = Path(path)
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise ValueError('输出必须为普通文件，不能为软链接或设备')
    if output.exists() and not overwrite:
        raise ValueError('输出已存在；另选路径，或在获准覆盖时使用 --overwrite')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', encoding='utf-8', newline='\n', dir=output.parent,
            prefix='.record-output-', delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(text)
        if output.is_symlink():
            raise ValueError('输出不能为软链接')
        if overwrite:
            os.replace(temporary, output)
        else:
            os.link(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


TRACKING_PARAMS = {"fbclid", "gclid", "yclid", "spm"}
SENSITIVE_PARAMS = {
    "access_token", "api_key", "apikey", "authorization", "password", "token",
    "share_token", "xsec_token",
}


def stable_url(url: str) -> str:
    """清理已知跟踪参数，保留资源定位语义；不访问 URL 或核验其可达性。"""
    raw = url.strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = f"https://{raw}"
    try:
        parts = urllib.parse.urlsplit(raw)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            raise ValueError
        if parts.username is not None or parts.password is not None:
            raise ValueError("来源 URL 含鉴权信息，须先脱敏")
        parts.port  # 验证端口，不把非法端口的原值带入诊断。
    except ValueError:
        raise ValueError("来源 URL 无效或含鉴权信息，须先核对/脱敏") from None
    query = []
    for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in SENSITIVE_PARAMS:
            raise ValueError("来源 URL 含敏感参数，须先脱敏")
        if key.lower().startswith("utm_") or key.lower() in TRACKING_PARAMS:
            continue
        query.append((key, value))
    normalized_query = urllib.parse.urlencode(query, doseq=True)
    netloc = parts.netloc.lower()
    return urllib.parse.urlunsplit(
        (parts.scheme.lower(), netloc, parts.path or "/", normalized_query, parts.fragment)
    )
