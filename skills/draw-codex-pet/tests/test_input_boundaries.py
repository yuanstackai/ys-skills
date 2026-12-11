"""Regression tests for malformed inputs and missing acceptance evidence."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SKILL_DIR = Path(__file__).resolve().parents[1]


def run_script(name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SKILL_DIR / "scripts" / name), *args],
        capture_output=True,
        text=True,
    )


class AtlasInputBoundaryTest(unittest.TestCase):
    def test_report_cannot_replace_source_atlas(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            atlas = Path(temporary) / "source.png"
            Image.new("RGBA", (1536, 2288)).save(atlas)
            original = atlas.read_bytes()
            completed = run_script("validate_atlas.py", str(atlas), "--json-out", str(atlas))
            self.assertNotEqual(completed.returncode, 0)
            self.assertEqual(atlas.read_bytes(), original)

    def test_oversized_atlas_returns_failure_report_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            atlas = root / "too-tall.png"
            Image.new("RGBA", (1536, 2496)).save(atlas)
            report = root / "validation.json"
            completed = run_script("validate_atlas.py", str(atlas), "--json-out", str(report))
            self.assertEqual(completed.returncode, 1)
            self.assertNotIn("Traceback", completed.stderr)
            self.assertTrue(report.is_file())
            result = json.loads(report.read_text())
            self.assertFalse(result["ok"])
            self.assertTrue(any("expected 1536" in error for error in result["errors"]))

    def test_unreadable_atlas_replaces_stale_success_report(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report = root / "validation.json"
            report.write_text('{"ok": true}')
            completed = run_script(
                "validate_atlas.py", str(root / "missing.png"), "--json-out", str(report)
            )
            self.assertEqual(completed.returncode, 1)
            self.assertFalse(json.loads(report.read_text())["ok"])


class PreparationInputBoundaryTest(unittest.TestCase):
    def test_input_inside_reused_run_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "run"
            source = output / "references" / "reference-01.png"
            source.parent.mkdir(parents=True)
            Image.new("RGBA", (16, 16), "red").save(source)
            original = source.read_bytes()
            completed = run_script(
                "prepare_pet_run.py", "--output-dir", str(output), "--force",
                "--reference", str(source)
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertNotIn("Traceback", completed.stderr)
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["references"])

    def test_invalid_inputs_do_not_create_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            invalid = root / "invalid.png"
            invalid.write_text("not an image")
            cases = [
                ("--reference", str(root / "missing.png")),
                ("--reference", str(invalid)),
                ("--brand-discovery-file", str(root / "missing.md")),
                ("--chroma-key", "invalid-key"),
            ]
            for index, args in enumerate(cases):
                with self.subTest(args=args):
                    output = root / f"run-{index}"
                    completed = run_script(
                        "prepare_pet_run.py", "--pet-name", "Fixture", "--output-dir", str(output), *args
                    )
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertFalse(output.exists())
                    self.assertNotIn("Traceback", completed.stderr)

    def test_force_with_missing_input_preserves_existing_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "run"
            output.mkdir()
            original = output / "pet_request.json"
            original.write_text('{"original": true}')
            completed = run_script(
                "prepare_pet_run.py", "--pet-name", "Fixture", "--output-dir", str(output),
                "--force", "--reference", str(root / "missing.png")
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertEqual(original.read_text(), '{"original": true}')
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["pet_request.json"])


class BlindEvidenceBoundaryTest(unittest.TestCase):
    def test_empty_answer_key_cannot_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            answer = root / "answer.json"
            verdict = root / "verdict.json"
            answer.write_text('{"pairs": []}')
            verdict.write_text('{"pairs": []}')
            report = root / "validation.json"
            completed = run_script(
                "validate_direction_blind_verdicts.py", "--answer-key", str(answer),
                "--verdicts", str(verdict), "--json-out", str(report)
            )
            self.assertEqual(completed.returncode, 1)
            self.assertFalse(json.loads(report.read_text())["ok"])

    def test_duplicate_pair_ids_cannot_hide_disagreement(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            answer = root / "answer.json"
            verdict = root / "verdict.json"
            answer.write_text(json.dumps({"pairs": [{
                "pair": "cardinal", "axis": "horizontal", "gate": "hard",
                "A": {"expected_direction": "screen-right", "source_direction": "090"},
                "B": {"expected_direction": "screen-left", "source_direction": "270"},
            }]}))
            verdict.write_text(json.dumps({"pairs": [
                {"pair": "cardinal", "A": "screen-left", "B": "screen-right"},
                {"pair": "cardinal", "A": "screen-right", "B": "screen-left"},
            ]}))
            report = root / "validation.json"
            completed = run_script(
                "validate_direction_blind_verdicts.py", "--answer-key", str(answer),
                "--verdicts", str(verdict), "--json-out", str(report)
            )
            self.assertEqual(completed.returncode, 1)
            self.assertFalse(json.loads(report.read_text())["ok"])


if __name__ == "__main__":
    unittest.main()
