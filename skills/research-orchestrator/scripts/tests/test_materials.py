from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from material_list import material_cards

NOW = datetime(2025, 3, 3, 12, tzinfo=timezone.utc)
BASE = {"url": "https://example.invalid/one", "access_method": "supplied-record",
        "evidence_level": "candidate_only", "published_at": "2025-03-01T12:00:00Z"}
REVIEW = {"url": BASE["url"], "status": "verified", "body_verified": True,
          "evidence_id": "E1", "source_locator": "row 7", "capture_method": "user_export",
          "verification_basis": "read row 7", "authorization_status": "authorized_readable"}


class MaterialTests(unittest.TestCase):
    def test_window_and_duplicate(self):
        rows = [BASE, dict(BASE, url=BASE["url"] + "?utm_source=sample")]
        for index, date in enumerate((None, "2025-03-01T11:59:59Z", "2025-03-03T13:00:00Z")):
            rows.append(dict(BASE, url=f"https://example.invalid/skip/{index}", published_at=date))
        result = material_cards(rows, [REVIEW], NOW)
        self.assertEqual(result["summary"], dict(candidates=1, verified_body=1, candidate_only=0,
                                                blocked=0, date_excluded=3))

    def test_conflicting_duplicate(self):
        with self.assertRaises(ValueError):
            material_cards([BASE, dict(BASE, title="changed")], [], NOW)

    def test_orphan_review(self):
        with self.assertRaises(ValueError):
            material_cards([], [REVIEW], NOW)

    def test_verification_requires_evidence_access_and_method(self):
        for key in ("evidence_id", "body_verified", "source_locator", "verification_basis",
                    "capture_method", "authorization_status"):
            incomplete = REVIEW.copy()
            del incomplete[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                material_cards([BASE], [incomplete], NOW)
        with self.assertRaises(ValueError):
            material_cards([dict(BASE, access_method="dry-run")], [REVIEW], NOW)

    def test_blocker_keeps_pending_identity(self):
        blocked = {"url": BASE["url"], "status": "blocked", "blocker": {
            "code": "login_required", "required_action": "obtain authorized export",
            "next_skill": "research-browser-session"}}
        card, = material_cards([BASE], [blocked], NOW)["cards"]
        self.assertEqual(card["evidence_level"], "candidate_only")
        self.assertEqual(card["next_check"], "obtain authorized export")

    def test_excluded_url_applies_to_candidates_and_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, row in (("c", BASE), ("r", REVIEW), ("x", {"url": BASE["url"]})):
                (root / name).write_text(json.dumps(row) + "\n")
            cmd = [sys.executable, str(SCRIPTS / "material_list.py"), "--candidates", str(root/"c"),
                   "--exclude", str(root/"x")]
            self.assertEqual(subprocess.check_output(cmd + ["--pending-only"]), b"")
            subprocess.run(cmd + ["--crawl", str(root/"r"), "--output", str(root/"out"),
                                  "--as-of", NOW.isoformat()], check=True, capture_output=True)
            self.assertEqual(json.loads((root/"out").read_text())["cards"], [])
