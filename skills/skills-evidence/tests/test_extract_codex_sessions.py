from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "extract_codex_sessions.py"
SPEC = importlib.util.spec_from_file_location("extract_codex_sessions", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class StrictRedactionTests(unittest.TestCase):
    def test_assignment_headers_and_unclosed_values_fail_closed(self) -> None:
        samples = [
            "Authorization=Bearer fixture-equals-auth",
            "Cookie=sid=fixture-equals-cookie; csrf=fixture-equals-csrf",
            'password="first fixture-unclosed-value',
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                redacted = MODULE.redact(sample, level="strict")
                self.assertNotIn("fixture-", redacted)
                with self.assertRaisesRegex(SystemExit, "strict redaction gate"):
                    MODULE.assert_strict_output_safe([{"text": sample}])

    def test_rollout_alias_omits_filename_and_distinguishes_paths(self) -> None:
        aliases = MODULE.PathAliases()
        first = aliases.rollout("/tmp/fixture-private-person.jsonl")
        self.assertEqual(first, aliases.rollout("/tmp/fixture-private-person.jsonl"))
        self.assertNotEqual(first, aliases.rollout("/other/fixture-private-person.jsonl"))
        self.assertNotIn("fixture-private-person", first)

    def test_quoted_credential_values_and_gate(self) -> None:
        samples = [
            '{"api_key": "fixture-api-value with spaces"}',
            "'password': 'fixture-password-value with spaces'",
            '{"Authorization": "Basic fixture-basic-value"}',
            '{"Cookie": "sid=fixture-sid-value; csrf=fixture-csrf-value"}',
        ]
        secrets = ["fixture-api-value", "fixture-password-value", "fixture-basic-value", "fixture-sid-value", "fixture-csrf-value"]
        for sample in samples:
            with self.subTest(sample=sample):
                redacted = MODULE.redact(sample, level="strict")
                self.assertFalse(any(value in redacted for value in secrets))
                with self.assertRaisesRegex(SystemExit, "strict redaction gate"):
                    MODULE.assert_strict_output_safe([{"text": sample}])

    def test_linux_home_is_redacted_and_rejected_by_gate(self) -> None:
        sample = "/home/fixture-person/private/work/file.txt"
        self.assertNotIn("/home/fixture-person", MODULE.redact(sample, level="strict"))
        with self.assertRaisesRegex(SystemExit, "strict redaction gate"):
            MODULE.assert_strict_output_safe([{"text": sample}])

    def test_known_workspace_is_aliased_in_message_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            rollout = Path(temporary) / "rollout-fixture.jsonl"
            workspace = "/srv/fixture-private-project"
            raw = "read " + workspace + "/module.py"
            rollout.write_text(json.dumps({"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"text": raw}]}}) + "\n")
            thread = {"id": "thread-fixture", "cwd": workspace, "rollout_path": str(rollout), "archived": 0, "created_at": 1, "updated_at": 2, "title": raw, "first_user_message": raw}
            row = MODULE.build_manifest_row(thread, "fixture-time", "strict", "messages", 1, MODULE.PathAliases())
            self.assertNotIn(workspace, json.dumps(row))

    def test_index_select_columns_exclude_message_content(self) -> None:
        index_columns = MODULE.thread_select_columns("index")
        message_columns = MODULE.thread_select_columns("messages")

        self.assertNotIn("title", index_columns)
        self.assertNotIn("first_user_message", index_columns)
        self.assertIn("title", message_columns)
        self.assertIn("first_user_message", message_columns)

    def test_strict_redaction_removes_credentials_network_and_home_paths(self) -> None:
        raw = (
            "Authorization: Bearer secret-token-123 Cookie: sid=session-secret "
            "jwt_=header.payload.signature password=hunter2 "
            "http://10.0.0.254:9050/api?token=query-secret "
            "/Users/example/private/project C:\\Users\\example\\private\\project"
        )

        result = MODULE.redact(raw, level="strict")

        for secret in (
            "secret-token-123",
            "session-secret",
            "header.payload.signature",
            "hunter2",
            "query-secret",
            "10.0.0.254",
            "/Users/example",
            "C:\\Users\\example",
        ):
            self.assertNotIn(secret, result)
        self.assertIn("[REDACTED]", result)
        self.assertIn("<private-ip>", result)
        self.assertIn("<user-home>", result)

    def test_path_aliases_are_stable_and_do_not_expose_absolute_paths(self) -> None:
        aliases = MODULE.PathAliases()

        first = aliases.workspace("/Users/example/code/project-a")
        repeated = aliases.workspace("/Users/example/code/project-a")
        second = aliases.workspace("/Users/example/code/project-b")
        rollout = aliases.rollout(
            "/Users/example/.codex/sessions/rollout-2026-07-14T00-00-00-thread-id.jsonl"
        )

        self.assertEqual(first, repeated)
        self.assertEqual(first, "<workspace-001>")
        self.assertEqual(second, "<workspace-002>")
        self.assertEqual(
            rollout,
            aliases.rollout("/Users/example/.codex/sessions/rollout-2026-07-14T00-00-00-thread-id.jsonl"),
        )
        self.assertNotIn("/Users/", " ".join((first, repeated, second, rollout)))

    def test_strict_redaction_removes_all_cookie_header_pairs(self) -> None:
        result = MODULE.redact(
            "Cookie: sid=session-secret; csrf=csrf-secret NextHeader: retained",
            level="strict",
        )

        self.assertNotIn("session-secret", result)
        self.assertNotIn("csrf-secret", result)
        self.assertIn("NextHeader: retained", result)

    def test_read_error_does_not_expose_source_path(self) -> None:
        with (
            patch.object(Path, "exists", return_value=True),
            patch.object(
                Path,
                "open",
                side_effect=OSError("permission denied: /Users/example/.codex/session.jsonl"),
            ),
        ):
            result = MODULE.read_session_summary(
                "/Users/example/.codex/session.jsonl",
                max_items=1,
                redaction_level="strict",
            )

        self.assertNotIn("/Users/example", result["error"])
        self.assertIn("<user-home>", result["error"])

    def test_index_mode_omits_message_content_without_reading_rollout(self) -> None:
        thread = {
            "id": "thread-001",
            "title": "sensitive title",
            "cwd": "/Users/example/code/project",
            "rollout_path": "/Users/example/.codex/session.jsonl",
            "archived": 0,
            "created_at": 1,
            "updated_at": 2,
            "first_user_message": "sensitive message",
        }

        with patch.object(MODULE, "read_session_summary") as read_summary:
            row = MODULE.build_manifest_row(
                thread,
                generated_at="2026-07-15T00:00:00+00:00",
                redaction_level="strict",
                content_mode="index",
                messages_per_thread=2,
                aliases=MODULE.PathAliases(),
            )

        read_summary.assert_not_called()
        self.assertEqual(row["content_mode"], "index")
        self.assertNotIn("title", row)
        self.assertNotIn("first_user_message", row)
        self.assertNotIn("session_summary", row)
        self.assertEqual(row["cwd"], "<workspace-001>")

    def test_strict_output_gate_rejects_unredacted_values(self) -> None:
        unsafe_rows = [
            {
                "path": "/Users/example/private",
                "endpoint": "http://10.0.0.254/api",
                "credential": "token=still-visible",
            }
        ]

        with self.assertRaisesRegex(SystemExit, "strict redaction gate"):
            MODULE.assert_strict_output_safe(unsafe_rows)


class ManifestScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.rollout = self.home / "rollout-fixture.jsonl"
        self.rollout.write_text(json.dumps({"type": "response_item", "payload": {
            "type": "message", "role": "user", "content": [{"text": "fixture message"}],
        }}) + "\n")
        with sqlite3.connect(self.home / "state_5.sqlite") as connection:
            connection.execute("CREATE TABLE threads (id TEXT, cwd TEXT, rollout_path TEXT, "
                               "archived INTEGER, created_at INTEGER, updated_at INTEGER, "
                               "title TEXT, first_user_message TEXT)")
            for name, cwd in [("one", "/srv/project-one"), ("two", "/srv/percent%project")]:
                connection.execute("INSERT INTO threads VALUES (?, ?, ?, 0, 1, 2, ?, ?)",
                                   (name, cwd, str(self.rollout), "fixture title", "fixture first"))

    def run_cli(self, *arguments: str) -> tuple[int, list[dict]]:
        output = io.StringIO()
        with patch("sys.argv", ["extract", "--codex-home", str(self.home), *arguments]), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            result = MODULE.main()
        return result, [json.loads(line) for line in output.getvalue().splitlines() if line.strip()]

    def test_discovers_a_new_version_without_opening_unrelated_databases(self) -> None:
        (self.home / "state_5.sqlite").rename(self.home / "state_12.sqlite")
        (self.home / "logs_2.sqlite").write_bytes(b"unrelated")
        _, rows = self.run_cli("--thread-id", "one")
        self.assertEqual([row["thread_id"] for row in rows], ["one"])

    def test_multiple_indexes_require_an_explicit_choice(self) -> None:
        (self.home / "state_10.sqlite").write_bytes(b"unused")
        with patch.object(MODULE, "load_threads") as load:
            with self.assertRaises(SystemExit):
                self.run_cli("--all-threads")
            load.assert_not_called()
        _, rows = self.run_cli("--state-db", "state_5.sqlite", "--thread-id", "two")
        self.assertEqual([row["thread_id"] for row in rows], ["two"])

    def test_explicit_nonstandard_filename_preserves_uri_characters(self) -> None:
        # A literal percent is valid on both Windows and POSIX.
        name = "custom%23index.db"
        (self.home / "state_5.sqlite").rename(self.home / name)
        _, rows = self.run_cli("--thread-id", "one", "--state-db", name)
        self.assertEqual(len(rows), 1)

    @unittest.skipIf(os.name == "nt", "creating a symlink may require Windows privileges")
    def test_does_not_follow_a_database_symlink_outside_the_selected_home(self) -> None:
        with tempfile.TemporaryDirectory() as external:
            path = self.home / "state_5.sqlite"
            target = Path(external) / "state.sqlite"
            path.rename(target)
            path.symlink_to(target)
            for args in [(), ("--state-db", path.name)]:
                with self.subTest(args=args), self.assertRaises(SystemExit):
                    self.run_cli("--thread-id", "one", *args)

    def test_missing_invalid_and_out_of_scope_databases_are_rejected(self) -> None:
        (self.home / "state_5.sqlite").rename(self.home / "other.db")
        for args in [(), ("--state-db", "../other.db"), ("--state-db", "missing.db"),
                     ("--state-db", str(self.home / "other.db"))]:
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.run_cli("--thread-id", "one", *args)
        self.assertFalse((self.home / "missing.db").exists())
        (self.home / "state.sqlite").write_bytes(b"not a database")
        with self.assertRaises(SystemExit):
            self.run_cli("--thread-id", "one")

    def test_default_is_index_without_reading_messages(self) -> None:
        with patch.object(MODULE, "read_session_summary", return_value={"exists": False, "messages": []}) as read:
            result, rows = self.run_cli("--cwd-contains", "project-one")
        self.assertEqual(result, 0)
        read.assert_not_called()
        self.assertEqual(rows[0]["content_mode"], "index")
        self.assertNotIn("title", rows[0])

    def test_scope_is_required_before_reading_database(self) -> None:
        with patch.object(MODULE, "load_threads", return_value=[]) as load:
            with self.assertRaises(SystemExit):
                self.run_cli()
        load.assert_not_called()

    def test_thread_scope_omits_other_project(self) -> None:
        try:
            result, rows = self.run_cli("--thread-id", "one")
        except SystemExit:
            self.fail("explicit thread selection is not supported")
        self.assertEqual(result, 0)
        self.assertEqual([row["thread_id"] for row in rows], ["one"])

    def test_exact_workspace_scope_omits_other_project(self) -> None:
        try:
            _, rows = self.run_cli("--cwd-exact", "/srv/project-one")
        except SystemExit:
            self.fail("explicit workspace selection is not supported")
        self.assertEqual([row["thread_id"] for row in rows], ["one"])

    def test_cwd_contains_treats_percent_as_literal(self) -> None:
        _, rows = self.run_cli("--cwd-contains", "%")
        self.assertEqual([row["thread_id"] for row in rows], ["two"])

    def test_nonpositive_budgets_fail_before_reading_database(self) -> None:
        for option, value in [("--limit", "-1"), ("--limit", "0"),
                              ("--messages-per-thread", "0")]:
            with self.subTest(option=option, value=value), \
                    patch.object(MODULE, "load_threads", return_value=[]) as load:
                with self.assertRaises(SystemExit):
                    self.run_cli("--cwd-contains", "project-one", option, value)
                load.assert_not_called()

    def test_empty_scope_is_not_an_all_threads_request(self) -> None:
        for option, value in [("--cwd-contains", ""), ("--cwd-exact", " "),
                              ("--thread-id", "")]:
            with self.subTest(option=option), \
                    patch.object(MODULE, "load_threads", return_value=[]) as load:
                with self.assertRaises(SystemExit):
                    self.run_cli(option, value)
                load.assert_not_called()

    def test_message_mode_requires_local_output_before_reading(self) -> None:
        with patch.object(MODULE, "load_threads", return_value=[]) as load:
            with self.assertRaises(SystemExit):
                self.run_cli("--thread-id", "one", "--content-mode", "messages")
        load.assert_not_called()

    def test_source_must_be_explicit_before_reading(self) -> None:
        with patch.dict(os.environ, {"CODEX_HOME": str(self.home)}), \
                patch.object(MODULE, "load_threads", return_value=[]) as load, \
                patch("sys.argv", ["extract", "--all-threads"]), \
                contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                MODULE.main()
        load.assert_not_called()

    def test_empty_source_does_not_fall_back_to_current_directory(self) -> None:
        with patch.object(MODULE, "load_threads", return_value=[]) as load, \
                patch.object(Path, "exists", return_value=True):
            with self.assertRaises(SystemExit):
                self.run_cli("--all-threads", "--codex-home", "")
        load.assert_not_called()

    def test_message_output_cannot_redirect_to_stdout(self) -> None:
        destination = self.home / "stdout-link"
        destination.symlink_to("/dev/stdout")
        with patch.object(MODULE, "load_threads", return_value=[]) as load, \
                patch.object(Path, "write_text") as write:
            with self.assertRaises(SystemExit):
                self.run_cli("--thread-id", "one", "--content-mode", "messages",
                             "--output", str(destination))
        load.assert_not_called()
        write.assert_not_called()

    def test_standard_mode_is_local_only_even_for_index(self) -> None:
        destination = self.home / "standard-stdout-link"
        destination.symlink_to("/dev/stdout")
        for extra in [[], ["--output", str(destination)]]:
            with self.subTest(extra=extra), \
                    patch.object(MODULE, "load_threads", return_value=[]) as load, \
                    patch.object(Path, "write_text") as write:
                with self.assertRaises(SystemExit):
                    self.run_cli("--all-threads", "--redaction-level", "standard", *extra)
                load.assert_not_called()
                write.assert_not_called()

    def test_explicit_message_output_and_all_index_scope(self) -> None:
        destination = self.home / "manifest.jsonl"
        result, stdout_rows = self.run_cli("--thread-id", "one", "--content-mode",
                                          "messages", "--output", str(destination))
        self.assertEqual(result, 0)
        self.assertEqual(stdout_rows, [])
        records = [json.loads(line) for line in destination.read_text().splitlines()]
        self.assertEqual([record["thread_id"] for record in records], ["one"])
        _, rows = self.run_cli("--all-threads")
        self.assertEqual({row["thread_id"] for row in rows}, {"one", "two"})


if __name__ == "__main__":
    unittest.main()
