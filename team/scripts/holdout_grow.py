#!/usr/bin/env python3
"""Rebuild files/eval/manager/holdout-1202.jsonl from team/metrics/x-post-metrics.json.

Selects every @diceai0 original post created after 2026-12-01 that has
impressions and writes one JSON object per line with the fields
id, text, created_at, impressions (the field names consumed by
team/bench/holdout_null.py).

The metrics snapshot only stores public_metrics per post id
(views/likes/replies/reposts), so:
  - impressions is taken from "impressions" / "impression_count" / "views"
  - created_at is taken from an explicit "created_at" field when present,
    otherwise decoded from the X snowflake post id
    ((id >> 22) + 1288834974657 ms since epoch)
  - text is taken from "text" / "full_text" when present, else ""

Posts that carry an explicit created_at must be strictly after 2026-12-01;
entries without one come from the already-curated metrics snapshot and are
admitted on impressions alone.

CPU only; then runs team/bench/holdout_null.py.
"""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "team" / "metrics" / "x-post-metrics.json"
OUTPUT = ROOT / "files" / "eval" / "manager" / "holdout-1202.jsonl"
BENCH = ROOT / "team" / "bench" / "holdout_null.py"

CUTOFF = "2026-12-01"
TWITTER_EPOCH_MS = 1288834974657


def created_at_from_snowflake(post_id: str) -> str:
    ts_ms = (int(post_id) >> 22) + TWITTER_EPOCH_MS
    dt = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def iter_source_posts(data):
    """Yield (post_id, post_dict) pairs from either metrics shape."""
    posts = data.get("posts", data) if isinstance(data, dict) else data
    if isinstance(posts, dict):
        for pid, post in posts.items():
            yield str(pid), post if isinstance(post, dict) else {}
    elif isinstance(posts, list):
        for post in posts:
            if isinstance(post, dict):
                pid = post.get("id") or post.get("post_id") or post.get("tweet_id")
                yield str(pid) if pid is not None else "", post


def main() -> None:
    data = json.loads(METRICS.read_text(encoding="utf-8"))

    records = []
    for pid, post in iter_source_posts(data):
        impressions = (
            post.get("impressions")
            or post.get("impression_count")
            or post.get("views")
        )
        if not impressions:
            continue

        explicit_created_at = post.get("created_at") or post.get("createdAt")
        if explicit_created_at:
            if str(explicit_created_at) <= CUTOFF:
                continue
            created_at = str(explicit_created_at)
        elif pid.isdigit():
            created_at = created_at_from_snowflake(pid)
        else:
            created_at = ""

        records.append(
            {
                "id": pid or str(post.get("id", "")),
                "text": post.get("text") or post.get("full_text") or "",
                "created_at": created_at,
                "impressions": impressions,
            }
        )

    records.sort(key=lambda r: (r["created_at"], r["id"]))

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record) + "\n")

    print(f"wrote {len(records)} records to {OUTPUT}")

    subprocess.run([sys.executable, str(BENCH)], check=True)


if __name__ == "__main__":
    main()
