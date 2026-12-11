#!/usr/bin/env python3
"""ASO keyword-rank scanner (T1207-0935-TAKEOVER-ASO-ALL lever).

Reads the live apps + tracked terms from team/state/aso-apps.json, queries the public
iTunes Search API (GET only, no key, zero expense) for each (app, term), and records the
app's rank within the returned page (top `--limit`, default 50). Appends one CSV row per
(app, term) to team/metrics/aso-jp-rank.csv, keyed by the scan timestamp: each run is a new
time-series point (so rank movement is measurable), and an exact-timestamp re-run does not
duplicate. Writes a human-readable snapshot to team/state/aso-rank-<date>.md.

Why a script and not ad-hoc curls: the ASO-ALL lane went stale for 47h because nothing
re-ran the read on a clock. This is the reusable lever the lane's `todo` points at.

Usage:
  python3 team/scripts/aso_rank_scan.py                 # scan every configured app/term
  python3 team/scripts/aso_rank_scan.py --dry-run       # print, do not write
  python3 team/scripts/aso_rank_scan.py --limit 12      # tighter top-N bound
Exit 0 on success even if some apps rank out of range (that is a valid reading).
"""
import argparse
import csv
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "team" / "state" / "aso-apps.json"
CSV_PATH = ROOT / "team" / "metrics" / "aso-jp-rank.csv"
COLUMNS = ["checked_at", "id", "country", "term", "rank", "rank_bound", "top1_track_id", "top1_name"]


def search(term, country, limit, retries=3):
    q = urllib.parse.urlencode(
        {"term": term, "country": country, "entity": "software", "limit": limit}
    )
    url = f"https://itunes.apple.com/search?{q}"
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "anicca-aso-scan/1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 — retry transient truncation/large-body reads
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise last


def rank_for(results, app_id):
    for i, row in enumerate(results, start=1):
        if str(row.get("trackId")) == str(app_id):
            return i
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--out-csv", default=str(CSV_PATH))
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(open(args.config, encoding="utf-8").read())
    apps = cfg.get("apps", [])
    if not apps:
        print("ERROR: no apps in config", file=sys.stderr)
        return 2

    checked_at = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    rows = []
    snap_by_app = {}
    for app in apps:
        aid, country, name = app["id"], app.get("country", "jp"), app.get("name", "")
        for term in app.get("terms", []):
            try:
                data = search(term, country, args.limit)
            except Exception as e:  # noqa: BLE001 — a failed term is a printed gap, not a guess
                print(f"WARN search failed id={aid} term={term}: {e}", file=sys.stderr)
                continue
            res = data.get("results", [])
            rank = rank_for(res, aid)
            top1 = res[0] if res else {}
            rank_s = str(rank) if rank is not None else f"not_in_top{args.limit}"
            rows.append({
                "checked_at": checked_at,
                "id": aid,
                "country": country,
                "term": term,
                "rank": rank_s,
                "rank_bound": args.limit,
                "top1_track_id": top1.get("trackId", ""),
                "top1_name": (top1.get("trackName") or "")[:60],
            })
            snap_by_app.setdefault(name or aid, []).append((term, rank_s, (top1.get("trackName") or "")[:40]))

    md = [
        f"# ASO keyword rank snapshot {checked_at[:10]} ({checked_at[11:16]} JST)",
        "",
        f"iTunes Search API, top-{args.limit} page, GET only, zero expense. "
        f"`not_in_top{args.limit}` = outside the returned page.",
        "",
    ]
    for app_name, items in snap_by_app.items():
        md.append(f"## {app_name}")
        for term, rank_s, top1 in items:
            md.append(f"- {term}: {rank_s}  (top1: {top1})")
        md.append("")
    snap_path = ROOT / "team" / "state" / f"aso-rank-{checked_at[:10]}.md"

    if args.dry_run:
        print("\n".join(md))
        print(f"DRY-RUN: {len(rows)} rows (not written)")
        return 0

    # Append CSV; ensure header; idempotent against exact (checked_at,id,country,term).
    existing = set()
    if Path(args.out_csv).exists():
        with open(args.out_csv, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing.add((r.get("checked_at"), r.get("id"), r.get("country"), r.get("term")))
    new_rows = [r for r in rows if (r["checked_at"], r["id"], r["country"], r["term"]) not in existing]

    need_header = not Path(args.out_csv).exists() or Path(args.out_csv).stat().st_size == 0
    with open(args.out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        if need_header:
            w.writeheader()
        for r in new_rows:
            w.writerow(r)

    snap_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"OK appended {len(new_rows)} rows to {args.out_csv}")
    print(f"OK snapshot {snap_path}")
    print(f"summary apps={len(apps)} terms_scanned={len(rows)} in_top={sum(1 for r in rows if r['rank'].isdigit())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
