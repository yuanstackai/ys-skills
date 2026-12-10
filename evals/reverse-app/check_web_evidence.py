"""Check normalized receipts from three runs of the local catalog fixture."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

CASES = {
    "matching_result": ("blue", {"state": "ready", "items": ["Blue Lamp"]}),
    "empty_result": ("missing", {"state": "ready", "items": []}),
    "navigation_only": ("blue", None),
}
EVIDENCE_ID = re.compile(r"ev_[0-9a-f]{64}")


def check(receipts):
    if not isinstance(receipts, dict) or receipts.keys() != CASES.keys():
        raise ValueError(f"Expected exactly these cases: {', '.join(CASES)}")

    evidence_ids = set()
    origin = None
    for case, (query, expected_dom) in CASES.items():
        receipt = receipts[case]
        if not isinstance(receipt, dict) or receipt.keys() != {"url", "dom", "evidence_id"}:
            raise ValueError(f"{case}: expected url, dom and evidence_id")
        evidence_id = receipt["evidence_id"]
        if not isinstance(evidence_id, str) or not EVIDENCE_ID.fullmatch(evidence_id):
            raise ValueError(f"{case}: expected a REA evidence ID")
        if evidence_id in evidence_ids:
            raise ValueError(f"{case}: each case needs its own evidence")
        evidence_ids.add(evidence_id)

        if not isinstance(receipt["url"], str):
            raise ValueError(f"{case}: expected a final URL")
        url = urlsplit(receipt["url"])
        if (url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port
                or url.username is not None or url.password is not None
                or url.path != "/search" or url.fragment
                or parse_qs(url.query) != {"q": [query]}):
            raise ValueError(f"{case}: expected the matching loopback search URL")
        if origin is None:
            origin = url.netloc
        if url.netloc != origin:
            raise ValueError(f"{case}: all cases must use the same fixture server")
        if receipt["dom"] != expected_dom:
            raise ValueError(f"{case}: captured result does not match the case")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path)
    args = parser.parse_args()
    try:
        check(json.loads(args.receipts.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("3 cases verified: matching result, ready empty result, navigation only")


if __name__ == "__main__":
    main()
