from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from search_content_sources import candidates, stories


class DiscoveryTests(unittest.TestCase):
    def test_public_story_keeps_discussion_and_original_url(self):
        body = {"hits": [{"objectID": "7", "url": "https://example.invalid/?utm_source=f", "title": "Fold"}]}
        with patch("search_content_sources.urlopen", return_value=BytesIO(json.dumps(body).encode())) as get:
            rows = candidates(stories("paper bridge", 1))
        self.assertIn("query=paper+bridge", get.call_args.args[0])
        self.assertEqual(rows[0]["url"], "https://news.ycombinator.com/item?id=7")
        self.assertEqual(rows[0]["linked_url"], "https://example.invalid/")
        self.assertEqual(rows[0]["evidence_level"], "candidate_only")

    def test_response_requires_hits_and_valid_id(self):
        for payload in (b'{}', b'{"hits":[{"objectID":"bad-id"}]}'):
            with self.subTest(payload=payload), patch("search_content_sources.urlopen", return_value=BytesIO(payload)):
                with self.assertRaises(ValueError):
                    list(stories("paper", 1))

    def test_input_claim_cannot_promote_a_candidate(self):
        base = dict(url="https://example.invalid/item?id=1", access_method="supplied-record",
                    evidence_level="verified_body", body_verified=True)
        result = candidates([base, dict(base, url=base["url"] + "&utm_source=fixture")])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["evidence_level"], "candidate_only")
        self.assertNotIn("body_verified", result[0])

    def test_sensitive_url_refused(self):
        for key in ("url", "linked_url"):
            row = dict(url="https://example.invalid/", access_method="supplied-record")
            row[key] = "https://example.invalid/?" + urlencode([("access_token", "fixture")])
            with self.subTest(key=key), self.assertRaises(ValueError):
                candidates([row])

    def test_explicit_output_is_not_overwritten_on_retry(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "records.jsonl", root / "out.jsonl"
            source.write_text('{"url":"https://example.invalid/","access_method":"dry-run"}\n')
            command = [sys.executable, str(SCRIPTS / "search_content_sources.py"), "--sources-file",
                       str(source), "--output", str(output)]
            first = subprocess.run(command, capture_output=True, check=True)
            self.assertEqual(json.loads(first.stdout)["count"], 1)
            old = output.read_bytes()
            self.assertEqual(json.loads(old)["access_method"], "dry-run")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(output.read_bytes(), old)
