"""List explicit research topics and query variants as JSON Lines."""
import argparse
import json
from pathlib import Path


def queries(topics):
    if isinstance(topics, dict):
        topics = topics.get("queries", topics.get("topics"))
    if not isinstance(topics, list) or not topics:
        raise ValueError("provide at least one topic")
    result = []
    seen = set()
    for item in topics:
        if isinstance(item, str):
            item = {"topic": item}
        if not isinstance(item, dict):
            raise ValueError("invalid topic record")
        topic = item.get("topic", item.get("query"))
        scope = item.get("scope", "")
        variants = item.get("queries", [item.get("query", topic)])
        if not isinstance(topic, str) or not topic.strip() or not isinstance(scope, str):
            raise ValueError("missing topic or invalid scope")
        if not isinstance(variants, list) or not variants:
            raise ValueError("invalid queries")
        for query in variants:
            if not isinstance(query, str) or not query.strip():
                raise ValueError("empty query")
            key = (topic.strip(), query.strip(), scope.strip())
            if key not in seen:
                seen.add(key)
                result.append(dict(zip(("topic", "query", "scope"), key)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics-file", required=True, type=Path, help="UTF-8 JSON")
    args = parser.parse_args()
    try:
        rows = queries(json.loads(args.topics_file.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Unable to list queries: {exc}\n")
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
