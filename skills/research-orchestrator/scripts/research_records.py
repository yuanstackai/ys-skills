"""调研候选和证据共有的授权、时间及互动字段。"""

from datetime import datetime, timedelta, timezone
from typing import Any


AUTHORIZATION_STATUSES = frozenset({"public_readable", "authorized_readable", "login_required", "unknown"})
METRICS = ("likes", "reposts", "comments", "views")


def parse_timestamp(value: object) -> datetime | None:
    """接受带时区的 ISO 时间或整数 Unix 秒，拒绝日期、缺时区值和无效值。"""
    try:
        if type(value) is int:
            return datetime.fromtimestamp(value, timezone.utc)
        if isinstance(value, str) and "T" in value:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is not None:
                return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError):
        pass
    return None


def count(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None


def observations(
    published: object, metrics: dict[str, Any], sampled: object, as_of: datetime,
) -> dict[str, Any]:
    """给出 UTC 分桶及来源互动样本。未知字段用 null，保留实际采样时间。"""
    publication = parse_timestamp(published)
    sample = parse_timestamp(sampled)
    age = as_of - publication if publication is not None else None
    freshness = None
    if age is not None and age >= timedelta(0):
        if age <= timedelta(hours=24):
            freshness = "within_24h"
        elif age <= timedelta(hours=48):
            freshness = "within_48h"
        else:
            freshness = "older"
    snapshot: dict[str, Any] = {name: count(metrics.get(name)) for name in METRICS}
    if "points" in metrics:
        snapshot["points"] = count(metrics["points"])
    if sample is None:
        snapshot = dict.fromkeys(snapshot)
    snapshot["sampled_at"] = sample.isoformat() if sample is not None else None
    return {
        "published_at": publication.isoformat() if publication is not None else None,
        "engagement_snapshot": snapshot,
        "freshness_window": freshness,
    }


def blocker(code: str, action: str, *, next_skill: str) -> dict[str, str]:
    """机器交接只携带脱敏动作与责任入口。"""
    return {"code": code, "required_action": action, "next_skill": next_skill}
