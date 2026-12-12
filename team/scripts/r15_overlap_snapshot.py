#!/usr/bin/env python3
"""R-15 overlap snapshot: same metric as the 2026-12-11 baseline.

Baseline (anicca#9805): 158/250 = 63.2% of open PRs overlapped another
open PR (shared >=1 changed file). This script re-measures that exact
metric on the current open-PR set of Daisuke134/anicca, and additionally
reports PRs created after a cutoff (default: #9805 merge time) with their
overlap vs the current open set and merge latency. Short-window changes
are NOT causal effects; the open set is mostly pre-rule PRs.

Usage: python3 team/scripts/r15_overlap_snapshot.py [--since ISO8601Z]
Requires: gh CLI authenticated. Read-only.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

QUERY = """
query($cursor:String){
  repository(owner:"Daisuke134", name:"anicca"){
    pullRequests(states:OPEN, first:50, after:$cursor,
                 orderBy:{field:CREATED_AT, direction:DESC}){
      pageInfo{ hasNextPage endCursor }
      nodes{ number createdAt title
             files(first:100){ totalCount nodes{ path } } }
    }
  }
}
"""

RECENT_QUERY = """
query($cursor:String){
  repository(owner:"Daisuke134", name:"anicca"){
    pullRequests(first:50, after:$cursor,
                 orderBy:{field:CREATED_AT, direction:DESC}){
      pageInfo{ hasNextPage endCursor }
      nodes{ number createdAt mergedAt state title
             files(first:100){ totalCount nodes{ path } } }
    }
  }
}
"""


def gql(query, cursor=None):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    if cursor:
        args += ["-f", f"cursor={cursor}"]
    out = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        sys.exit(f"gh api graphql failed: {out.stderr[:500]}")
    return json.loads(out.stdout)["data"]["repository"]["pullRequests"]


def fetch_open():
    prs, cursor = [], None
    while True:
        page = gql(QUERY, cursor)
        prs += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return prs
        cursor = page["pageInfo"]["endCursor"]


def fetch_since(since_iso):
    prs, cursor = [], None
    while True:
        page = gql(RECENT_QUERY, cursor)
        nodes = page["nodes"]
        prs += [n for n in nodes if n["createdAt"] >= since_iso]
        if not page["pageInfo"]["hasNextPage"] or (
            nodes and nodes[-1]["createdAt"] < since_iso
        ):
            return prs
        cursor = page["pageInfo"]["endCursor"]


def overlap_stats(prs):
    owners = defaultdict(set)
    for pr in prs:
        for f in pr["files"]["nodes"]:
            owners[f["path"]].add(pr["number"])
    overlapped, truncated = [], 0
    for pr in prs:
        if pr["files"]["totalCount"] > len(pr["files"]["nodes"]):
            truncated += 1
        if any(len(owners[f["path"]]) > 1 for f in pr["files"]["nodes"]):
            overlapped.append(pr["number"])
    hot = Counter({p: len(o) for p, o in owners.items() if len(o) > 1})
    return overlapped, truncated, hot.most_common(10)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-12T01:24:50Z",
                    help="cutoff for 'new PRs' (default: anicca#9805 merge)")
    a = ap.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    open_prs = fetch_open()
    overlapped, truncated, hot = overlap_stats(open_prs)
    n, k = len(open_prs), len(overlapped)
    print(f"measured_at_utc: {now}")
    print(f"open_prs: {n}")
    print(f"overlapped_open_prs: {k}")
    print(f"overlap_rate_pct: {100.0 * k / n:.1f}" if n else "overlap_rate_pct: n/a")
    print(f"prs_with_truncated_file_list(>100 files): {truncated}")
    print("hottest_shared_files:")
    for path, cnt in hot:
        print(f"  {cnt} PRs  {path}")

    recent = fetch_since(a.since)
    open_numbers = {pr["number"] for pr in open_prs}
    recent_open = [pr for pr in recent if pr["number"] in open_numbers]
    ov_set = set(overlapped)
    merged = [pr for pr in recent if pr["mergedAt"]]
    lat = []
    for pr in merged:
        c = datetime.fromisoformat(pr["createdAt"].replace("Z", "+00:00"))
        m = datetime.fromisoformat(pr["mergedAt"].replace("Z", "+00:00"))
        lat.append((m - c).total_seconds() / 3600)
    print(f"prs_created_since {a.since}: {len(recent)}")
    print(f"  still_open: {len(recent_open)}"
          f" (of which overlapping current open set: "
          f"{sum(1 for pr in recent_open if pr['number'] in ov_set)})")
    print(f"  merged: {len(merged)}"
          + (f", merge_latency_h median={sorted(lat)[len(lat)//2]:.2f} "
             f"min={min(lat):.2f} max={max(lat):.2f}" if lat else ""))
    print(f"  closed_unmerged: "
          f"{sum(1 for pr in recent if pr['state'] == 'CLOSED' and not pr['mergedAt'])}")
    for pr in sorted(recent, key=lambda p: p["createdAt"]):
        print(f"  #{pr['number']} {pr['createdAt']} {pr['state']}"
              f"{' merged ' + pr['mergedAt'] if pr['mergedAt'] else ''}"
              f" files={pr['files']['totalCount']} {pr['title'][:70]}")


if __name__ == "__main__":
    main()
