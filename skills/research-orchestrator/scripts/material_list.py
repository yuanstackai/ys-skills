"""将来源发现与采集回执格式化为轻量素材清单。"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

from record_io import read_jsonl_objects, stable_url, write_text_file
from research_records import AUTHORIZATION_STATUSES, blocker, observations, parse_timestamp

CRAWL_STATUSES = {"verified", "candidate_only", "blocked"}


def _text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _by_url(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in records:
        url = _text(row.get("url"))
        if not url or not url.startswith(("https://", "http://")):
            raise ValueError("missing_http_source")
        key = stable_url(url)
        if key in indexed and indexed[key] != dict(row, url=key):
            raise ValueError("duplicate_source")
        indexed[key] = dict(row, url=key)
    return indexed


def material_cards(
    candidates: list[dict[str, Any]], crawl: list[dict[str, Any]], as_of: datetime,
) -> dict[str, Any]:
    """只投影采集回执，保留原始发现渠道和证据身份。"""
    by_url, reviews = _by_url(candidates), _by_url(crawl)
    if reviews.keys() - by_url.keys():
        raise ValueError("missing_candidate")
    cards = []
    date_exclusions = []
    for url, candidate in by_url.items():
        review = reviews.get(url, {})
        authorization = review.get("authorization_status", candidate.get("authorization_status", "unknown"))
        capture_status = review.get("status", "candidate_only")
        if authorization not in AUTHORIZATION_STATUSES or capture_status not in CRAWL_STATUSES:
            raise ValueError("invalid_crawl_status")
        discovery_method = _text(candidate.get("access_method"))
        if discovery_method is None or candidate.get("evidence_level") != "candidate_only":
            raise ValueError("invalid_candidate_identity")
        simulated = discovery_method.casefold() == "dry-run"
        verified = capture_status == "verified"
        capture_method = _text(review.get("capture_method"))
        if verified and (
            authorization not in {"public_readable", "authorized_readable"}
            or simulated or review.get("body_verified") is not True
            or not _text(review.get("verification_basis"))
            or not _text(review.get("evidence_id")) or not _text(review.get("source_locator"))
            or capture_method is None or capture_method.casefold() == "dry-run"
        ):
            raise ValueError("unsupported_verified_status")
        gap = review.get("blocker")
        if (capture_status == "blocked" or gap is not None) and not (
            isinstance(gap, dict) and set(gap) == {"code", "required_action", "next_skill"}
            and all(_text(value) for value in gap.values())
        ):
            raise ValueError("missing_crawl_blocker")
        if not verified and not gap:
            action = "保留演练标记" if simulated else "核对详情正文"
            gap = blocker("simulated" if simulated else "body_unverified",
                          action, next_skill="research-evidence-crawl")
        snapshot = review.get("engagement_snapshot", candidate.get("engagement_snapshot", {}))
        if not isinstance(snapshot, dict):
            raise ValueError("invalid_snapshot")
        metadata = observations(review.get("published_at", candidate.get("published_at")), snapshot,
                                snapshot.get("sampled_at"), as_of)
        freshness = metadata["freshness_window"]
        if freshness not in {"within_24h", "within_48h"}:
            date_exclusions.append({"url": url, "published_at": metadata["published_at"],
                                    "freshness_window": freshness})
            continue
        linked_url = _text(candidate.get("linked_url"))
        usage_angle = _text(review.get("usage_angle"))
        next_check = gap["required_action"] if gap else _text(review.get("next_check"))
        card = {
            "url": url, "author": _text(review.get("author")) or _text(candidate.get("author")),
            "title": _text(review.get("title")) or _text(candidate.get("title")),
            "source": _text(candidate.get("source")),
            "linked_url": stable_url(linked_url) if linked_url else None,
            "candidate_access_method": "dry-run" if simulated else discovery_method,
            "discovery": candidate.get("discovery"),
            "authorization_status": authorization, "capture_status": capture_status,
            "evidence_level": "verified_body" if verified else "candidate_only",
            "evidence_id": _text(review.get("evidence_id")) if verified else None,
            "source_locator": _text(review.get("source_locator")) if verified else None,
            "capture_method": capture_method if verified else None,
            "verification_basis": _text(review.get("verification_basis")) if verified else None,
            "supports": _text(review.get("supports")) if verified else None,
            "limits": _text(review.get("limits")) if verified else None,
            "usage_angle": usage_angle,
            "next_check": next_check,
            "blocker": gap, **metadata,
        }
        cards.append(card)
    summary = {
        "candidates": len(cards),
        "verified_body": sum(card["capture_status"] == "verified" for card in cards),
        "candidate_only": sum(card["evidence_level"] == "candidate_only" for card in cards),
        "blocked": sum(card["capture_status"] == "blocked" for card in cards),
    }
    result = {"output_type": "material_summary", "summary": summary, "cards": cards}
    if date_exclusions:
        summary["date_excluded"] = len(date_exclusions)
        result["date_exclusions"] = date_exclusions
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--crawl", type=Path, help="已形成的采集回执 JSONL")
    parser.add_argument("--as-of", help="沿用发现回执的带时区 as_of，避免跨轮重新分桶")
    parser.add_argument("--output", type=Path, help="素材清单 JSON 路径")
    parser.add_argument("--pending-only", action="store_true", help="采集前输出仍待处理的候选 JSONL")
    parser.add_argument("--exclude", type=Path, help="已处理或排除的 URL 记录 JSONL")
    args = parser.parse_args()
    try:
        candidates = read_jsonl_objects(args.candidates)
        excluded = set(_by_url(read_jsonl_objects(args.exclude))) if args.exclude else set()
        remaining = {url: row for url, row in _by_url(candidates).items() if url not in excluded}
        if args.pending_only:
            if args.crawl or args.output:
                raise ValueError("unexpected_pending_option")
            for row in remaining.values():
                print(json.dumps(row, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is None:
            raise ValueError("missing_output")
        crawl = read_jsonl_objects(args.crawl) if args.crawl else []
        crawl = [row for url, row in _by_url(crawl).items() if url not in excluded]
        as_of = parse_timestamp(args.as_of) if args.as_of else datetime.now(timezone.utc)
        if as_of is None:
            raise ValueError("invalid_round_time")
        bundle = material_cards(list(remaining.values()), crawl, as_of)
        write_text_file(args.output, json.dumps(bundle, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(json.dumps({"status": "ok", "output": str(args.output), **bundle["summary"]}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({"status": "blocked", "blocker": blocker(
            "invalid_material_input_or_output", "核对候选、采集回执、项目状态和新输出路径",
            next_skill="research-evidence-crawl",
        )}, ensure_ascii=False), file=sys.stderr if args.pending_only else sys.stdout)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
