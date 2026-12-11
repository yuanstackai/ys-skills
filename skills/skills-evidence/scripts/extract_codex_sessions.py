#!/usr/bin/env python3
"""Export a redacted Codex session manifest for capability analysis."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


QUOTED_VALUE = r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')"""
OPEN_QUOTED_VALUE = r"""(?:"(?:\\.|[^"\\])*$|'(?:\\.|[^'\\])*$)"""
FIELD_VALUE = rf"(?:{QUOTED_VALUE}|{OPEN_QUOTED_VALUE}|[^\s,;]+)"

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(rf"""(?i)["']?(api[_-]?key|token|secret|password)["']?\s*[:=]\s*{FIELD_VALUE}"""),
    re.compile(rf"""(?i)["']?(authorization|cookie)["']?\s*[:=]\s*(?:{QUOTED_VALUE}|{OPEN_QUOTED_VALUE})"""),
    re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer|basic)\s+)[A-Za-z0-9._~+/=-]+"),
    re.compile(r"(?i)cookie\s*[:=]\s*[^\s;,=]+=[^;\s,]*(?:;\s*[^\s;,=]+=[^;\s,]*)*"),
    re.compile(r"(?i)(?:--cookie|-b)\s+(?:\"[^\"]*\"|'[^']*'|\S+)"),
    re.compile(r"(?i)(?:jwt[_-]?\s*=\s*|bearer\s+)[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"),
]

PRIVATE_IP_PATTERN = re.compile(
    r"(?<!\d)(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?!\d)"
)
USER_HOME_PATTERNS = [
    re.compile(r"/Users/[^/\s]+"),
    re.compile(r"/home/[^/\s]+"),
    re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s]+"),
]


class PathAliases:
    """Create stable, non-identifying aliases for paths in one export."""

    def __init__(self) -> None:
        self._workspaces: dict[str, str] = {}
        self._rollouts: dict[str, str] = {}

    def workspace(self, path: str | None) -> str | None:
        if not path:
            return None
        normalized = normalize_path(path) or path
        if normalized not in self._workspaces:
            self._workspaces[normalized] = f"<workspace-{len(self._workspaces) + 1:03d}>"
        return self._workspaces[normalized]

    def rollout(self, path: str | None) -> str | None:
        if not path:
            return None
        normalized = normalize_path(path) or path
        if normalized not in self._rollouts:
            self._rollouts[normalized] = f"<rollout-{len(self._rollouts) + 1:03d}>"
        return self._rollouts[normalized]


def redact(
    text: str, max_len: int = 600, level: str = "strict",
    workspace_path: str | None = None,
) -> str:
    if level not in {"standard", "strict"}:
        raise ValueError(f"unsupported redaction level: {level}")
    value = text.replace("\r", " ").replace("\n", " ")
    if level == "strict" and workspace_path:
        value = value.replace(workspace_path, "<workspace>")
    for pattern in SECRET_PATTERNS:
        value = pattern.sub("[REDACTED]", value)
    if level == "strict":
        value = PRIVATE_IP_PATTERN.sub("<private-ip>", value)
        for pattern in USER_HOME_PATTERNS:
            value = pattern.sub("<user-home>", value)
    value = re.sub(r"\s+", " ", value).strip()
    if len(value) > max_len:
        value = value[: max_len - 3] + "..."
    return value


def should_skip_message(text: str) -> bool:
    stripped = text.lstrip()
    return (
        stripped.startswith("# AGENTS.md instructions")
        or "<environment_context>" in stripped
        or "========= MEMORY_SUMMARY BEGINS =========" in stripped
    )


def select_state_database(home: Path, filename: str | None) -> Path:
    if filename is None:
        candidates = sorted(
            path.name for path in home.iterdir()
            if re.fullmatch(r"state(?:_[0-9]+)?\.sqlite", path.name)
            and path.is_file() and not path.is_symlink()
        )
        if not candidates:
            raise ValueError("state database not found in selected source; specify --state-db FILE")
        if len(candidates) > 1:
            raise ValueError("multiple state databases found; select one with --state-db FILE")
        filename = candidates[0]
    if not filename.strip() or Path(filename).name != filename or filename in {".", ".."}:
        raise ValueError("--state-db must be a filename inside --codex-home")
    path = home / filename
    if path.is_symlink() or not path.is_file():
        raise ValueError("selected state database must be a regular file inside --codex-home")
    return path


def connect_readonly(path: Path) -> sqlite3.Connection:
    uri = path.resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def thread_select_columns(content_mode: str) -> str:
    columns = ["id", "cwd", "rollout_path", "archived", "created_at", "updated_at"]
    if content_mode == "messages":
        columns.extend(("title", "first_user_message"))
    return ", ".join(columns)


def load_threads(
    db_path: Path,
    limit: int,
    cwd_contains: str | None,
    include_archived: bool,
    content_mode: str,
    thread_ids: list[str] | None = None,
    cwd_exact: str | None = None,
) -> list[sqlite3.Row]:
    query = [
        f"SELECT {thread_select_columns(content_mode)}",
        "FROM threads",
        "WHERE 1=1",
    ]
    params: list[Any] = []
    if not include_archived:
        query.append("AND archived = 0")
    if cwd_contains:
        query.append("AND instr(cwd, ?) > 0")
        params.append(cwd_contains)
    if cwd_exact:
        query.append("AND cwd = ?")
        params.append(cwd_exact)
    if thread_ids:
        placeholders = ", ".join("?" for _ in thread_ids)
        query.append(f"AND id IN ({placeholders})")
        params.extend(thread_ids)
    query.append("ORDER BY updated_at DESC")
    query.append("LIMIT ?")
    params.append(limit)

    with connect_readonly(db_path) as con:
        return list(con.execute(" ".join(query), params))


def normalize_path(path: str | None) -> str | None:
    if not path:
        return None
    return path.replace("\\\\?\\", "")


def iter_string_values(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for nested in value.values():
            yield from iter_string_values(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from iter_string_values(nested)


def assert_strict_output_safe(rows: list[dict[str, Any]]) -> None:
    leak_types: set[str] = set()
    for value in iter_string_values(rows):
        if any(pattern.search(value) for pattern in SECRET_PATTERNS):
            leak_types.add("credential")
        if PRIVATE_IP_PATTERN.search(value):
            leak_types.add("private-ip")
        if any(pattern.search(value) for pattern in USER_HOME_PATTERNS):
            leak_types.add("user-home")
    if leak_types:
        kinds = ", ".join(sorted(leak_types))
        raise SystemExit(f"strict redaction gate blocked output: {kinds}")


def read_session_summary(
    path_text: str | None, max_items: int, redaction_level: str = "strict",
    workspace_path: str | None = None,
) -> dict[str, Any]:
    if not path_text:
        return {"exists": False, "messages": []}
    path = Path(normalize_path(path_text) or path_text)
    if not path.exists():
        return {"exists": False, "messages": []}

    messages: list[dict[str, str]] = []
    item_count = 0
    try:
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                if len(messages) >= max_items:
                    break
                item_count += 1
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("type") != "response_item":
                    continue
                payload = row.get("payload") or {}
                if payload.get("type") != "message":
                    continue
                role = payload.get("role")
                if role not in {"user", "assistant"}:
                    continue
                content = payload.get("content") or []
                parts: list[str] = []
                for part in content:
                    if isinstance(part, dict):
                        text = part.get("text") or part.get("input_text")
                        if text:
                            parts.append(str(text))
                if parts:
                    joined = " ".join(parts)
                    if should_skip_message(joined):
                        continue
                    messages.append({
                        "role": role,
                        "text": redact(joined, 500, redaction_level, workspace_path),
                    })
    except OSError as exc:
        return {
            "exists": True,
            "error": redact(str(exc), 300, redaction_level, workspace_path),
            "messages": [],
        }

    return {"exists": True, "line_items_seen": item_count, "messages": messages}


def build_manifest_row(
    thread: Mapping[str, Any],
    generated_at: str,
    redaction_level: str,
    content_mode: str,
    messages_per_thread: int,
    aliases: PathAliases,
) -> dict[str, Any]:
    rollout_path = normalize_path(thread["rollout_path"])
    cwd = normalize_path(thread["cwd"])
    if redaction_level == "strict":
        displayed_cwd = aliases.workspace(cwd)
        displayed_rollout_path = aliases.rollout(rollout_path)
    else:
        displayed_cwd = cwd
        displayed_rollout_path = rollout_path

    row: dict[str, Any] = {
        "type": "thread_manifest",
        "generated_at": generated_at,
        "thread_id": thread["id"],
        "cwd": displayed_cwd,
        "archived": bool(thread["archived"]),
        "created_at": thread["created_at"],
        "updated_at": thread["updated_at"],
        "rollout_path": displayed_rollout_path,
        "redaction_level": redaction_level,
        "content_mode": content_mode,
    }
    if content_mode == "index":
        return row

    row.update(
        {
            "title": redact(thread["title"] or thread["first_user_message"] or "", 300, redaction_level, cwd),
            "first_user_message": redact(thread["first_user_message"] or "", 500, redaction_level, cwd),
            "session_summary": read_session_summary(rollout_path, messages_per_thread, redaction_level, cwd),
        }
    )
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description="Export redacted Codex session manifest.")
    parser.add_argument("--codex-home", required=True, help="Explicitly authorized Codex data source.")
    parser.add_argument("--state-db", metavar="FILE", help="Select a specific index filename inside --codex-home.")
    parser.add_argument("--limit", type=int, default=30, help="Number of recent threads to export.")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--cwd-contains", help="Only include threads whose cwd contains this literal text.")
    scope.add_argument("--cwd-exact", help="Only include threads at this exact workspace path.")
    scope.add_argument("--thread-id", action="append", help="Only include these authorized thread IDs; repeatable.")
    scope.add_argument("--all-threads", action="store_true", help="Select all workspaces only when that scope is authorized.")
    parser.add_argument("--include-archived", action="store_true", help="Include archived threads.")
    parser.add_argument("--messages-per-thread", type=int, default=6, help="Redacted user/assistant messages to include per thread.")
    parser.add_argument(
        "--content-mode",
        choices=("index", "messages"),
        default="index",
        help="Index exports metadata only (default); messages explicitly reads redacted conversation excerpts.",
    )
    parser.add_argument(
        "--redaction-level",
        choices=("standard", "strict"),
        default="strict",
        help="Redaction policy. Strict also aliases local paths and removes private IPs (default: strict).",
    )
    parser.add_argument("--output", help="Output JSONL path. Defaults to stdout.")
    args = parser.parse_args()
    if not args.codex_home.strip():
        parser.error("data source must not be empty")
    selections = [args.cwd_contains, args.cwd_exact, *(args.thread_id or [])]
    if any(value is not None and not value.strip() for value in selections):
        parser.error("scope selections must not be empty")
    if args.limit <= 0 or args.messages_per_thread <= 0:
        parser.error("--limit and --messages-per-thread must be positive")
    needs_local_output = args.content_mode == "messages" or args.redaction_level == "standard"
    if needs_local_output and not args.output:
        parser.error("private excerpts or standard mode require a local --output")
    if needs_local_output:
        destination = Path(args.output)
        try:
            resolved = destination.resolve()
            device_roots = {Path("/dev"), Path("/proc"), Path("/sys")}
            unsafe = (
                destination.is_symlink()
                or (destination.exists() and not destination.is_file())
                or resolved in device_roots
                or any(parent in device_roots for parent in resolved.parents)
            )
        except (OSError, RuntimeError):
            parser.error("cannot validate local private output")
        if unsafe:
            parser.error("private output must be an ordinary local file")

    try:
        db_path = select_state_database(Path(args.codex_home), args.state_db)
    except ValueError as error:
        parser.error(str(error))
    except OSError:
        parser.error("cannot inspect the authorized data source")
    try:
        threads = load_threads(
            db_path, args.limit, args.cwd_contains, args.include_archived, args.content_mode,
            args.thread_id, args.cwd_exact,
        )
    except sqlite3.DatabaseError:
        parser.error("cannot read the selected threads index; check its format and selected content mode")
    generated_at = datetime.now(timezone.utc).isoformat()
    aliases = PathAliases()

    rows: list[dict[str, Any]] = []
    for thread in threads:
        rows.append(
            build_manifest_row(
                thread,
                generated_at,
                args.redaction_level,
                args.content_mode,
                args.messages_per_thread,
                aliases,
            )
        )

    if args.redaction_level == "strict":
        assert_strict_output_safe(rows)

    output_text = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_text + ("\n" if output_text else ""), encoding="utf-8")
    else:
        print(output_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
