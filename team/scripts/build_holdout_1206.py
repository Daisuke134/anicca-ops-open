#!/usr/bin/env python3
"""Build files/eval/manager/holdout-1206.jsonl — a fresh, matured, out-of-sample
@diceai0 originals cohort for the Manager pre-sim backtest (T1206-1535-HOLDOUT-1206-R2).

Schema matches files/eval/manager/holdout-1202.jsonl:
    {"id","text","created_at"(ISO-8601 UTC),"impressions","post_type"}

Ruling (recorded in the deliverable):
  X-METRICS.csv, the nominal source, stopped at 2026-12-01 — it has zero rows
  after the requested 2026-12-05T07:00Z cutoff. The canonical impression store
  the CSV itself is filled from is team/metrics/x/diceai0-originals-7d-*.json
  (X API public_metrics snapshots). We union those snapshots and live-read the
  unsnapshotted 2026-12-04 originals from the public fxtwitter projection
  (views == impression_count, same field the snapshots use).

  To keep the cohort a true forward/out-of-sample test (FPP3 §5.8 rolling-origin
  tscv), a post is admitted only when it is created strictly after the newest
  training original in X-METRICS.csv AND its id is absent from that CSV's
  id set (leakage guard), AND it is matured (created <= now-24h, so its
  impressions are >=24h cumulative, matching the CSV's age_h>=24 rule).

Sources only; no secrets, no login.
"""
import csv
import datetime
import glob
import json
import socket
import sys
import urllib.request

ROOT = "/workspace/commandcode-cron-wt"
METRICS_CSV = f"{ROOT}/team/marketing/X-METRICS.csv"
SNAPSHOT_GLOB = f"{ROOT}/team/metrics/x/diceai0-originals-7d-*.json"
POST_LOG = f"{ROOT}/marketing/POST-LOG.csv"
OUT = f"{ROOT}/files/eval/manager/holdout-1206.jsonl"
JST = datetime.timezone(datetime.timedelta(hours=9))
UTC = datetime.timezone.utc
TW_EPOCH_MS = 1288834974657


def parse_iso(value):
    return datetime.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))


def normalize_created_at(value):
    """Accept ISO-8601 or Twitter 'Wed Dec 02 02:10:34 +0000 2026' -> ISO UTC."""
    v = (value or "").strip()
    try:
        return parse_iso(v).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    except ValueError:
        pass
    dt = datetime.datetime.strptime(v, "%a %b %d %H:%M:%S %z %Y")
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def snowflake_ts(pid):
    return datetime.datetime.fromtimestamp(((int(pid) >> 22) + TW_EPOCH_MS) / 1000, tz=UTC)


def load_training():
    """Newest original posted_at (UTC) and the full diceai0 post-id set from X-METRICS.csv."""
    ids, newest = set(), None
    for r in csv.DictReader(open(METRICS_CSV, encoding="utf-8")):
        if r.get("account") != "diceai0":
            continue
        if r.get("post_id"):
            ids.add(r["post_id"].strip())
        if r.get("format") not in ("reply", "profile", "retweet", "self_reply_link"):
            pa = (r.get("posted_at_jst") or "").strip()
            if pa:
                dt = datetime.datetime.strptime(pa, "%Y-%m-%d %H:%M").replace(tzinfo=JST).astimezone(UTC)
                if newest is None or dt > newest:
                    newest = dt
    return ids, newest


def load_snapshots():
    """Union canonical impression snapshots; keep the largest impressions seen per id."""
    by = {}
    for f in sorted(glob.glob(SNAPSHOT_GLOB)):
        d = json.load(open(f))
        posts = d.get("posts") if isinstance(d, dict) else d
        for p in posts or []:
            pid, ca = p.get("id"), p.get("created_at")
            if not pid or not ca:
                continue
            pm = p.get("pm") or {}
            imp = p.get("impressions") if p.get("impressions") is not None else pm.get("impression_count")
            if imp is None:
                continue
            txt = p.get("text") or ""
            prev = by.get(pid)
            if prev:
                if int(imp) < prev["impressions"]:
                    continue
                txt = txt or prev["text"]
            by[pid] = {"id": str(pid), "created_at": normalize_created_at(ca),
                       "impressions": int(imp), "text": txt, "src": "snapshot"}
    return by


def post_log_candidates(lo, hi):
    """@diceai0 original status ids from POST-LOG.csv with created_at in (lo, hi]."""
    out = {}
    for line in open(POST_LOG, encoding="utf-8", errors="replace"):
        if "diceai0" not in line:
            continue
        low = line.lower()
        if "format=quote" in low or "format=reply" in low:
            continue
        import re
        m = re.search(r"/status/(\d{15,20})", line)
        if not m:
            continue
        pid = m.group(1)
        try:
            t = snowflake_ts(pid)
        except ValueError:
            continue
        if lo < t <= hi:
            out[pid] = t
    return out


def fetch(pid):
    socket.setdefaulttimeout(8)
    err = "timeout"
    for _ in range(2):
        try:
            with urllib.request.urlopen(f"https://api.fxtwitter.com/status/{pid}", timeout=8) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 — network read, retried once
            err = str(e)
    return {"_err": err}


def main():
    train_ids, train_newest = load_training()
    now = datetime.datetime.now(UTC)
    mature_cut = now - datetime.timedelta(hours=24)

    by = load_snapshots()
    snapmax = max(parse_iso(r["created_at"]) for r in by.values())

    cands = post_log_candidates(snapmax, mature_cut)
    for pid in sorted(cands, key=lambda p: cands[p]):
        if pid in by:
            continue
        d = fetch(pid)
        t = d.get("tweet")
        if not t:
            print(f"  ERR {pid} {d.get('_err')}", file=sys.stderr)
            continue
        author = (t.get("author") or {}).get("screen_name", "")
        if author and author.lower() != "diceai0":
            continue
        if t.get("replying_to") or t.get("replying_to_status") or t.get("quote"):
            continue
        if not t.get("views"):
            continue
        by[pid] = {"id": pid, "created_at": normalize_created_at(t.get("created_at")),
                   "impressions": int(t["views"]), "text": t.get("text", ""), "src": "fxtwitter"}

    cohort = []
    seen = set()
    for r in by.values():
        ca = parse_iso(r["created_at"])
        if r["id"] in train_ids:            # leakage guard
            continue
        if ca <= train_newest or ca > mature_cut:  # strictly after training, matured >=24h
            continue
        if r["impressions"] <= 0:
            continue
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        cohort.append({"id": r["id"], "text": r["text"] or "",
                       "created_at": r["created_at"], "impressions": r["impressions"],
                       "post_type": "original"})

    cohort.sort(key=lambda x: (x["created_at"], x["id"]))
    with open(OUT, "w", encoding="utf-8") as fh:
        for rec in cohort:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"train_newest={train_newest.isoformat()} mature_cut={mature_cut.isoformat()}", file=sys.stderr)
    print(f"train_ids={len(train_ids)} snapshot_rows={len(by)} cohort={len(cohort)}", file=sys.stderr)
    print(f"wrote {len(cohort)} rows to {OUT}")
    return len(cohort)


if __name__ == "__main__":
    sys.exit(0 if main() >= 0 else 1)
