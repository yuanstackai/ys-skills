"""Discover candidate URLs in supplied records or through the public HN search API."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

from record_io import read_jsonl_objects, stable_url, write_text_file


def stories(query, limit):
    params = urlencode({"query": query, "tags": "story", "hitsPerPage": limit})
    with urlopen("https://hn.algolia.com/api/v1/search?" + params, timeout=15) as response:
        payload = response.read(4_000_001)
    if len(payload) > 4_000_000:
        raise ValueError("response exceeds size limit")
    data = json.loads(payload)
    if not isinstance(data, dict) or not isinstance(data.get("hits"), list):
        raise ValueError("missing hits")
    for hit in data["hits"]:
        if not isinstance(hit, dict):
            raise ValueError("invalid hit")
        item_id = hit.get("objectID")
        if not isinstance(item_id, str) or not item_id.isascii() or not item_id.isdecimal():
            raise ValueError("invalid story ID")
        yield {"url": "https://news.ycombinator.com/item?id=" + item_id,
               "linked_url": hit.get("url"), "author": hit.get("author"),
               "title": hit.get("title"), "published_at": hit.get("created_at"),
               "source": "Hacker News", "query": query, "access_method": "public-search"}


def candidates(rows):
    seen = set()
    result = []
    for row in rows:
        raw = row.get("url")
        if not isinstance(raw, str) or not raw.startswith(("http://", "https://")):
            raise ValueError("expected an HTTP source URL")
        url = stable_url(raw)
        linked = row.get("linked_url")
        if linked is not None and (not isinstance(linked, str) or not linked.startswith(("http://", "https://"))):
            raise ValueError("invalid linked URL")
        linked = stable_url(linked) if linked else None
        if url in seen:
            continue
        seen.add(url)
        record = {key: row.get(key) for key in ("source", "author", "title", "snippet", "query", "topic", "published_at")}
        record.update(url=url, linked_url=linked, access_method=row["access_method"],
                      fetched_at=datetime.now(timezone.utc).isoformat(),
                      evidence_level="candidate_only", authorization_status="unknown")
        result.append(record)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sources-file", type=Path, help="caller-supplied JSONL records")
    group.add_argument("--hn-queries", type=Path, help="query JSONL from topic planning")
    parser.add_argument("--max-items", type=int, default=10, help="HN results per query (1–100)")
    parser.add_argument("--output", required=True, type=Path, help="new candidate JSONL")
    args = parser.parse_args()
    if not 1 <= args.max_items <= 100:
        parser.error("--max-items must be between 1 and 100")
    try:
        if args.sources_file:
            rows = read_jsonl_objects(args.sources_file)
            for row in rows:
                row["access_method"] = "dry-run" if row.get("access_method") == "dry-run" else "supplied-record"
        else:
            rows = []
            queries = read_jsonl_objects(args.hn_queries)
            if not queries:
                raise ValueError("empty query file")
            for entry in queries:
                query = entry.get("query")
                if not isinstance(query, str) or not query.strip():
                    raise ValueError("empty query")
                for row in stories(query, args.max_items):
                    rows.append(dict(row, topic=entry.get("topic")))
        results = candidates(rows)
        write_text_file(args.output, "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in results))
    except (OSError, ValueError) as exc:
        print(f"Discovery blocked ({type(exc).__name__}); check input, provider and output path.", file=sys.stderr)
        return 2
    print(json.dumps({"status": "ok", "count": len(results)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
