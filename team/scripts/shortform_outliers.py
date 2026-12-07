#!/usr/bin/env python3
"""Keyless short-form outlier finder (yt-dlp, no API key, no paid scraper).

Why this exists (anicca-ops#1361): every 10:00 growth loop must hand @muse up to 5
measured affirmation short-video outliers, and the measurement was hand-run twice
(team/command-code/out/T1201-1021-AFFIRM-OUTLIERS.md, team/research/outliers-2026-12-07.md).
No script was committed, so the next loop repeated the work. This is that script.

Definition (the one both prior runs used): a post is an outlier when its views are
>= ratio x the *same creator's* median views (median of that creator's recent posts),
not a global median. On a small account a global median makes every post look viral.

Rails, all keyless and verified on the box 2026-12-07:
  * TikTok creator list   yt-dlp --flat-playlist <profile url>        (has timestamp + views)
  * YouTube creator Shorts yt-dlp --flat-playlist <channel>/shorts    (has views, no date)
  * YouTube search         yt-dlp --flat-playlist <results?search_query=...&sp=...>
  * per-video enrichment   yt-dlp --skip-download --print upload_date (android client, keyless)

Output: a markdown table (url, views, creator median, ratio, date) to
team/research/OUTLIERS-AFFIRMATION-<YYYY-MM-DD>.md, read time in JST.

Usage:
    python3 team/scripts/shortform_outliers.py                       # seeds + "affirmations"
    python3 team/scripts/shortform_outliers.py --yt-search affirmations --window-days 14
    python3 team/scripts/shortform_outliers.py --json --no-enrich   # fast, dates may be NA

Exit codes: 0 rows printed, 3 no rows survived the filters, 2 yt-dlp missing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import statistics
import subprocess
import sys

FLAT_FIELDS = "%(id)s|%(view_count)s|%(timestamp)s|%(title)s"
META_FIELDS = "%(upload_date)s|%(view_count)s|%(channel)s|%(title)s"

DEFAULT_SEEDS = "team/research/outlier-seeds.txt"
DEFAULT_OUT_DIR = "team/research"
JST = dt.timezone(dt.timedelta(hours=9))


def now_jst() -> dt.datetime:
    return dt.datetime.now(JST)


def yt_dlp(args: list[str], timeout: int = 120) -> str:
    """Run yt-dlp and return stdout; empty string on any failure (never raise)."""
    exe = shutil.which("yt-dlp")
    if not exe:
        raise SystemExit(2)
    cmd = [exe, "--no-warnings", "--ignore-errors", *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ""
    return proc.stdout or ""


def parse_flat(stdout: str) -> list[dict]:
    """Parse `id|view_count|timestamp|title` lines. NA -> None."""
    rows = []
    for line in stdout.splitlines():
        parts = line.split("|")
        if len(parts) < 4:
            continue
        vid, views, ts, title = parts[0], parts[1], parts[2], "|".join(parts[3:])
        if not vid or vid == "NA":
            continue
        rows.append({
            "id": vid,
            "views": _num(views),
            "ts": _num(ts),
            "title": title.strip(),
        })
    return rows


def _num(value: str) -> float | None:
    value = (value or "").strip()
    if not value or value == "NA":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def median_views(rows: list[dict]) -> float | None:
    views = [r["views"] for r in rows if r["views"] is not None]
    return statistics.median(views) if views else None


def outliers(rows: list[dict], ratio: float, window_days: int, now: dt.datetime) -> list[dict]:
    """Return rows whose views >= ratio x the creator median and (if dated) in window."""
    base = median_views(rows)
    if not base or base <= 0:
        return []
    cutoff = (now - dt.timedelta(days=window_days)).timestamp()
    out = []
    for r in rows:
        if r["views"] is None:
            continue
        lift = r["views"] / base
        if lift < ratio:
            continue
        if r["ts"] is not None and r["ts"] < cutoff:
            continue
        out.append({**r, "median": base, "ratio": round(lift, 1)})
    out.sort(key=lambda r: r["ratio"], reverse=True)
    return out


def enrich_date(platform: str, url: str) -> str | None:
    """Per-video upload_date via the android client (keyless). None if unreadable."""
    if platform == "youtube":
        stdout = yt_dlp([
            "--skip-download", "--no-check-formats",
            "--extractor-args", "youtube:player_client=android",
            "--print", "%(upload_date)s", url,
        ])
        raw = stdout.strip().splitlines()
        return _fmt_ymd(raw[-1]) if raw else None
    if platform == "tiktok":
        stdout = yt_dlp([
            "--skip-download", "--no-check-formats",
            "--print", "%(timestamp)s", url,
        ])
        raw = stdout.strip().splitlines()
        ts = _num(raw[-1]) if raw else None
        return _fmt_epoch(ts) if ts else None
    return None


def _fmt_ymd(raw: str) -> str | None:
    raw = raw.strip()
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]}"
    return None


def _fmt_epoch(ts: float | None) -> str | None:
    if ts is None:
        return None
    return dt.datetime.fromtimestamp(ts, JST).strftime("%Y-%m-%d")


def scan_tiktok(handle: str, limit: int, ratio: float, window_days: int, now: dt.datetime) -> list[dict]:
    url = f"https://www.tiktok.com/@{handle.lstrip('@')}"
    rows = parse_flat(yt_dlp(["--flat-playlist", "--playlist-end", str(limit), "--print", FLAT_FIELDS, url]))
    found = outliers(rows, ratio, window_days, now)
    for f in found:
        f["platform"] = "tiktok"
        f["creator"] = handle.lstrip("@")
        f["url"] = f"https://www.tiktok.com/@{handle.lstrip('@')}/video/{f['id']}"
        f["date"] = _fmt_epoch(f["ts"])
    return found


def scan_youtube_channel(channel: str, limit: int, ratio: float, window_days: int,
                         now: dt.datetime, enrich: bool, max_enrich: int) -> list[dict]:
    url = channel if channel.startswith("http") else f"https://www.youtube.com/{channel}/shorts"
    rows = parse_flat(yt_dlp(["--flat-playlist", "--playlist-end", str(limit), "--print", FLAT_FIELDS, url]))
    found = outliers(rows, ratio, window_days, now)
    cutoff = (now - dt.timedelta(days=window_days)).strftime("%Y-%m-%d")
    kept = []
    for i, f in enumerate(found):
        f["platform"] = "youtube"
        f["creator"] = channel
        f["url"] = f"https://www.youtube.com/shorts/{f['id']}"
        f["date"] = _fmt_epoch(f["ts"]) if f["ts"] else None
        if enrich and f["date"] is None and i < max_enrich:
            f["date"] = enrich_date("youtube", f["url"])
        # A flat list carries no timestamp; enforce the window on the enriched date.
        if f["date"] and f["date"] < cutoff:
            continue
        kept.append(f)
    return kept


def discover_youtube(query: str, limit: int) -> list[str]:
    """Distinct channel urls from a YT search for the query (flat, keyless)."""
    url = f"https://www.youtube.com/results?search_query={query}"
    stdout = yt_dlp(["--flat-playlist", "--playlist-end", str(limit),
                     "--print", "%(channel_url)s", url])
    seen = []
    for line in stdout.splitlines():
        line = line.strip()
        if line and line != "NA" and line not in seen:
            seen.append(line)
    return seen


def load_seeds(path: str) -> list[tuple[str, str]]:
    """Lines of `platform:handle`, `@handle` (tiktok), `yt:@handle`/`UC...`/url, `#` comments."""
    seeds = []
    if not path or not os.path.exists(path):
        return seeds
    with open(path) as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("http://") or line.startswith("https://"):
                platform = "tiktok" if "tiktok.com" in line else "youtube"
                seeds.append((platform, line))
            elif line.startswith("tiktok:"):
                seeds.append(("tiktok", line.split(":", 1)[1]))
            elif line.startswith("yt:"):
                seeds.append(("youtube", line.split(":", 1)[1]))
            elif line.startswith("@"):
                seeds.append(("tiktok", line))
            else:
                seeds.append(("youtube", line))
    return seeds


def render_markdown(found: list[dict], when: dt.datetime, args: argparse.Namespace) -> str:
    lines = [
        f"# Affirmation short-form outliers — {when.strftime('%Y-%m-%d %H:%M JST')}",
        "",
        f"Keyless yt-dlp scan. Outlier = views >= {args.ratio}× the same creator's median; "
        f"window <= {args.window_days} d; <= {args.limit} recent posts per creator.",
        "No paid API. Dates are the platform upload date; blank where unreadable.",
        "",
        "| # | Post | Platform | Views | Creator median | Ratio | Date | Hook/title |",
        "|---|---|---|---:|---:|---:|---|---|",
    ]
    for i, f in enumerate(found, 1):
        hook = (f.get("title") or "").replace("|", "/")[:70]
        lines.append(
            f"| {i} | {f['url']} | {f['platform']} | {int(f['views'])} | "
            f"{int(f['median'])} | {f['ratio']}× | {f.get('date') or ''} | {hook} |"
        )
    if not found:
        lines.append("| - | (no rows survived the filters) | | | | | | |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Keyless short-form outlier finder")
    ap.add_argument("--seeds", default=DEFAULT_SEEDS)
    ap.add_argument("--yt-search", default="affirmations", help="query; empty string disables")
    ap.add_argument("--yt-search-creators", type=int, default=3)
    ap.add_argument("--ratio", type=float, default=10.0)
    ap.add_argument("--window-days", type=int, default=14)
    ap.add_argument("--limit", type=int, default=35)
    ap.add_argument("--max-enrich", type=int, default=5)
    ap.add_argument("--no-enrich", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if not shutil.which("yt-dlp"):
        print("shortform_outliers: yt-dlp not found on PATH", file=sys.stderr)
        return 2

    when = now_jst()
    found: list[dict] = []

    for platform, target in load_seeds(args.seeds):
        if platform == "tiktok":
            found += scan_tiktok(target, args.limit, args.ratio, args.window_days, when)
        else:
            found += scan_youtube_channel(target, args.limit, args.ratio, args.window_days,
                                          when, not args.no_enrich, args.max_enrich)

    if args.yt_search:
        for channel in discover_youtube(args.yt_search, args.limit)[: args.yt_search_creators]:
            found += scan_youtube_channel(channel, args.limit, args.ratio, args.window_days,
                                          when, not args.no_enrich, args.max_enrich)

    found.sort(key=lambda r: r["ratio"], reverse=True)
    found = found[: args.max_enrich * 4]

    if args.json:
        print(json.dumps(found, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(found, when, args))

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as fh:
            fh.write(render_markdown(found, when, args))
        print(f"wrote {args.out}", file=sys.stderr)

    return 0 if found else 3


if __name__ == "__main__":
    raise SystemExit(main())
