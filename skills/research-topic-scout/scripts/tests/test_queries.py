import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from list_topic_queries import queries


class TopicTests(unittest.TestCase):
    def test_no_implicit_topic(self):
        for bad in ([], {}, [None], [42], [{"topic": "  "}], [{"topic": "t", "queries": []}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                queries(bad)

    def test_distinct_queries_and_scopes(self):
        topics = [{"topic": "桥", "queries": ["受力", " 受力 ", "失效"], "scope": "模型"},
                  {"topic": "桥", "query": "受力", "scope": "实物"}]
        self.assertEqual([(q["query"], q["scope"]) for q in queries({"topics": topics})],
                         [("受力", "模型"), ("失效", "模型"), ("受力", "实物")])

    def test_explicit_plain_topic(self):
        self.assertEqual(queries(["fold"])[0], {"topic": "fold", "query": "fold", "scope": ""})

    def test_cli_emits_jsonl_and_rejects_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "topics.json"
            command = [sys.executable, str(SCRIPTS / "list_topic_queries.py"), "--topics-file", str(file)]
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            file.write_text('["paper"]', encoding="utf-8")
            self.assertEqual(json.loads(subprocess.check_output(command))["topic"], "paper")
