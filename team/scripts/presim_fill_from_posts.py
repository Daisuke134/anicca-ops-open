#!/usr/bin/env python3
"""presim_fill_from_posts.py — fill actual_* in team/metrics/presim-log.csv from X API v2 posts.

Complements `presim_close.py fill-actuals` (which only matches all-digit post_ids) and
`x_presim.py actual --posts-json` (which requires a unique 40-char prefix and rewrites every
row). This joins queue/draft rows (non-digit post_id) to their shipped tweet by a STRICT key,
keeps calibration honest, and is idempotent.

A row is filled only when all of these hold:
  * one or more --posts-json files, each an X API v2 response ({"data":[...]}) or a snapshot
    carrying a "posts" list whose items have public_metrics (or flat impression_count/impressions);
  * the row has no actual_impr yet (only empty rows are touched);
  * the shipped post is at least 24h old;
  * it matches exactly ONE post, by sha1(post.text)[:10]==text_sha, else by a 40+ char
    whitespace-collapsed startswith of text_preview against post text;
  * the prediction (ts_jst) precedes the post by >= 1 minute (a real forecast, not post-hoc).
Duplicate log rows (identical text_sha+pred_impr+ts_jst+backend+post_id) are collapsed first, and
leftover git merge-conflict marker lines are dropped, so the same tweet is never counted twice.

usage:
  presim_fill_from_posts.py PATH.json [PATH2.json ...] [--csv team/metrics/presim-log.csv]
                            [--now ISO8601] [--write] [--report]
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
AGE = timedelta(hours=24)
MARKERS = ("<<<<<<<", "=======", ">>>>>>>")
REQUIRED = ("ts_jst", "surface", "account", "post_id", "text_sha", "backend", "baseline_impr",
            "stop_rate", "pred_impr", "pred_likes", "pred_replies", "pred_follows",
            "top_persona", "weak_persona", "fix_hint", "actual_impr", "actual_likes",
            "actual_replies", "actual_follows", "abs_log_err_impr", "abs_log_err_likes",
            "text_preview", "format")


def parse_ts(s):
    dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def collapse(s):
    return " ".join((s or "").split())


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def log_err(pred, actual):
    p, a = num(pred), num(actual)
    if p is None or a is None or p <= 0 or a <= 0:
        return ""
    return str(round(abs(math.log(a / p)), 3))


def load_posts(paths):
    by_id = {}
    for path in paths:
        data = json.load(open(path, encoding="utf-8"))
        posts = data.get("data") if isinstance(data, dict) and "data" in data else (
            data.get("posts") if isinstance(data, dict) else data)
        for p in posts or []:
            pm = dict(p.get("public_metrics") or {})
            for src, dst in (("impressions", "impression_count"), ("likes", "like_count"),
                             ("replies", "reply_count")):
                if pm.get(dst) in (None, "") and p.get(src) not in (None, ""):
                    pm[dst] = p.get(src)
            if pm.get("impression_count") in (None, ""):
                continue
            pid = str(p.get("id", ""))
            if not pid:
                continue
            item = dict(id=pid, created_at=p.get("created_at"), text=p.get("text", ""),
                        public_metrics=pm)
            cur = by_id.get(pid)
            if cur is None or len(item["text"]) > len(cur["text"]):
                by_id[pid] = item
    return sorted(by_id.values(), key=lambda p: p["created_at"] or "")


def read_rows(path):
    lines = [ln for ln in open(path, encoding="utf-8").read().splitlines()
             if not ln.startswith(MARKERS)]
    reader = csv.DictReader(io.StringIO("\n".join(lines) + "\n"))
    rows = [r for r in reader]
    for r in rows:
        r.pop(None, None)
    return rows


def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        if not (r.get("actual_impr") or "").strip():
            key = (r.get("text_sha"), r.get("pred_impr"), r.get("ts_jst"),
                   r.get("backend"), r.get("post_id"))
            if key in seen:
                continue
            seen.add(key)
        out.append(r)
    return out


def match(row, posts):
    sha = (row.get("text_sha") or "").strip()
    if sha:
        cand = [p for p in posts if hashlib.sha1(p["text"].encode()).hexdigest()[:10] == sha]
        if len(cand) == 1:
            return cand[0], "sha"
        if len(cand) > 1:
            return None, "sha-multi"
    prev = collapse(row.get("text_preview", ""))
    if len(prev) >= 40:
        cand = [p for p in posts if collapse(p["text"]).startswith(prev)]
        if len(cand) == 1:
            return cand[0], "prefix"
        if len(cand) > 1:
            return None, "prefix-multi"
    return None, "nomatch"


def fill(rows, posts, now):
    filled = []
    for r in rows:
        if (r.get("actual_impr") or "").strip():
            continue
        post, how = match(r, posts)
        if post is None:
            continue
        try:
            created = parse_ts(post["created_at"])
            pts = datetime.strptime(r["ts_jst"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
        except (TypeError, ValueError):
            continue
        if now - created < AGE or pts > created - timedelta(minutes=1):
            continue
        pm = post["public_metrics"]
        r["actual_impr"] = str(pm["impression_count"])
        r["actual_likes"] = "" if pm.get("like_count") in (None, "") else str(pm["like_count"])
        r["actual_replies"] = "" if pm.get("reply_count") in (None, "") else str(pm["reply_count"])
        r["abs_log_err_impr"] = log_err(r.get("pred_impr"), r["actual_impr"])
        r["abs_log_err_likes"] = log_err(r.get("pred_likes"), r["actual_likes"])
        pid = post["id"]
        cur = r.get("post_id") or ""
        if not cur.isdigit():
            r["post_id"] = (cur + "|" + pid) if cur else pid
        filled.append((r.get("pred_impr") or "", r["actual_impr"], how))
    return filled


def calib(rows):
    diffs = [math.log1p(p) - math.log1p(a) for p, a in
             ((num(r.get("pred_impr")), num(r.get("actual_impr"))) for r in rows)
             if p is not None and a is not None]
    if not diffs:
        return dict(n=0, mae_log=0.0, bias_log=0.0)
    return dict(n=len(diffs), mae_log=sum(abs(d) for d in diffs) / len(diffs),
                bias_log=sum(diffs) / len(diffs))


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REQUIRED, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("posts_json", nargs="+")
    ap.add_argument("--csv", default="team/metrics/presim-log.csv")
    ap.add_argument("--now", default=None)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    now = parse_ts(a.now) if a.now else datetime.now(timezone.utc)
    posts = load_posts(a.posts_json)
    rows = dedupe(read_rows(a.csv))
    before = calib(rows)
    filled = fill(rows, posts, now)
    for pred, actual, how in filled:
        print(f"{pred} -> {actual} ({how})")
    after = calib(rows)
    print(f"filled {len(filled)} rows; calib n {before['n']} -> {after['n']}; "
          f"mae_log {before['mae_log']:.4f} -> {after['mae_log']:.4f}; "
          f"bias_log {before['bias_log']:.4f} -> {after['bias_log']:.4f}")
    if a.write:
        write_rows(a.csv, rows)
        print(f"wrote {a.csv}")
    if a.report:
        print(json.dumps(after))
    return 0


if __name__ == "__main__":
    sys.exit(main())
