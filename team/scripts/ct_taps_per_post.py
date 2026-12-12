#!/usr/bin/env python3
"""Per-post App Store link-tap attribution for @diceai0 X posts.

Joins:
  * the ct slug each post carried (parsed from marketing/X-ACTIONS.md slot runs:
    "o1: <id>" + "o1link: <id> slug <ct>", "c1: <id> ... link self-reply c2: <id> ct=<ct>",
    "d1/d2", "p2/p2link"), and
  * the real /go redirect taps for that ct (PostHog project 327882, event
    app_store_click%, source=web_redirect; the bare `anicca-ops` site counter
    (aniccaai.com/api/stats) only carries 12 legacy ct keys and no 11/30+ taps).
  * public impressions/views via https://api.fxtwitter.com/status/<id> (`views`).

Only taps that happened AFTER the post was published are counted, so a ct slug that
was reused for an earlier draft cannot inflate a later post. Human taps
(app_store_click) and bot/prefetch taps (app_store_click_nonhuman) are reported
separately — judging a post by the raw total overstates reach by ~3-4x.

Usage:
  python3 team/scripts/ct_taps_per_post.py --start 2026-11-30 --end 2026-12-01 \
      --out files/eval/distribution/ct-taps-per-post-1201.csv --summary-md <path>

Never prints secrets: the PostHog read key is read from the decrypted secret store
at /dev/shm/anicca-secrets/macmini-home-.claude.json.t4-backup (the only place the
phx_ project-327882 key exists today; GAP tracked in the deliverable).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X_ACTIONS = os.path.join(REPO, "marketing", "X-ACTIONS.md")
POSTHOG_KEY_FILES = (
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t4-backup",
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t6-backup",
)
PROJECT = "327882"
HOGQL_URL = f"https://us.posthog.com/api/projects/{PROJECT}/query/"

ID_RE = re.compile(r"\b(21\d{17})\b")
# A ct token in prose. The charset/limit mirror the canonical handler contract
# (team/scripts/ct_contract.py HANDLER_CT_PATTERN = ^[A-Za-z0-9._-]{1,64}$). Dots
# are part of real canonical slugs (`instagram_anicca.en_bio`) the live /go
# handler preserves, so the token must include them. A trailing sentence period
# (`ct=x-diceai0-connect-en-1129.`) is stripped after capture, not treated as
# part of the ct. Before this, the parser stopped at the first dot and truncated
# every dotted slug, so those posts' taps were attributed to a ct that never
# resolved back to the post (attribution fragmentation).
CT_TOKEN = r"[A-Za-z0-9._-]{1,64}"
CT_RE = re.compile(r"\bct=(" + CT_TOKEN + r")")
SLUG_RE = re.compile(r"\bslug (?:ct=)?(" + CT_TOKEN + r")")
CT_SPACE_RE = re.compile(r"\bct ([a-z0-9][a-z0-9._-]{5,63})")


def _clean_ct(token):
    """Drop a trailing sentence period from a captured ct, keep interior dots."""
    return token.rstrip(".")


SECTION_RE = re.compile(r"(?m)^## ")
OVERRIDES = os.path.join(REPO, "files", "eval", "distribution", "ct-post-overrides.json")


def load_posthog_key() -> str:
    for path in POSTHOG_KEY_FILES:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        m = re.search(r'--posthogApiKey"\s*,\s*"(phx_[A-Za-z0-9]+)"', text)
        if m:
            return m.group(1)
    raise SystemExit("BLOCKED: no PostHog read key (phx_) on this box")


def hogql(key: str, sql: str):
    req = urllib.request.Request(
        HOGQL_URL,
        data=json.dumps({"query": {"kind": "HogQLQuery", "query": sql}}).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    d = json.load(urllib.request.urlopen(req, timeout=90))
    if d.get("error"):
        raise SystemExit(f"HogQL error: {d['error']}")
    return d.get("results") or []


MAIN_LABEL_RE = re.compile(r"\b(o1|c1|d1|p2|o2|c3)\b\s*:?\s*(?:https?://x\.com/diceai0/status/)?(\d{15,20})")
LEAD_LABEL_RE = re.compile(r"^\s*(?:[-*]\s*)?(o1|c1|d1|p2|o2|c3)\b")
LINK_LABEL_RE = re.compile(r"\b(o1link|c2|d2|p2link)\b\s*:?\s*(?:https?://x\.com/diceai0/status/)?(\d{15,20})")
PAIR = {"o1link": "o1", "o2": "o1", "c2": "c1", "c3": "c1", "d2": "d1", "p2link": "p2"}


def load_overrides(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        return {}


def parse_post_ct_pairs(path: str, day_from: str, day_to: str):
    """Return [{parent_id, link_id, ct, slot, day}] for @diceai0 posts in the window.

    The ct slug is written on the post's link self-reply ("<label>link: <id> ct=<slug>"),
    so pairing is label-based (c1 -> c2, o1 -> o1link, d1 -> d2, p2 -> p2link). Sections
    that record a bare "original <id> ... + link self-reply <id>" (no labels) pair the
    first/last id on that line. ct slugs that were never written into X-ACTIONS.md come
    from ct-post-overrides.json (documented in the deliverable, sourced from
    marketing/X-QUEUE-diceai0.md).
    """
    overrides = load_overrides(OVERRIDES)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    out = []
    for section in SECTION_RE.split(text)[1:]:
        lines = section.split("\n")
        m = re.match(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d)", lines[0])
        if not m:
            continue
        day, slot = m.group(1), m.group(2)
        if not (day_from <= day <= day_to):
            continue
        main_ids, link_ids, line_ct = {}, {}, {}
        for line in lines[1:]:
            for lab, pid in MAIN_LABEL_RE.findall(line):
                main_ids.setdefault(lab, pid)
            lead = LEAD_LABEL_RE.match(line)
            if lead and lead.group(1) not in main_ids:
                ids_on_line = ID_RE.findall(line)
                if ids_on_line:
                    main_ids[lead.group(1)] = ids_on_line[0]
            for lab, pid in LINK_LABEL_RE.findall(line):
                link_ids.setdefault(lab, pid)
            ct = None
            mm = CT_RE.search(line) or SLUG_RE.search(line) or CT_SPACE_RE.search(line)
            if mm:
                ct = _clean_ct(mm.group(1))
            ids = ID_RE.findall(line)
            if ct and ids:
                # ct belongs to the nearest post id on the line (the reply), else the original
                if len(ids) >= 2 and ("original" in line.lower() or "self-reply" in line.lower()):
                    line_ct[(ids[0], ids[-1])] = ct
                else:
                    line_ct[ids[-1]] = ct
        paired = False
        for link_lab, parent_lab in PAIR.items():
            lp, pp = link_ids.get(link_lab), main_ids.get(parent_lab)
            if not (lp and pp):
                continue
            ct = line_ct.get((pp, lp)) or line_ct.get(lp) or overrides.get(pp) or overrides.get(lp)
            if ct:
                out.append({"parent_id": pp, "link_id": lp, "ct": ct, "slot": slot, "day": day})
                paired = True
        if not paired:
            for key, ct in line_ct.items():
                if isinstance(key, tuple):
                    pp, lp = key
                else:
                    pp, lp = key, key
                out.append({"parent_id": pp, "link_id": lp, "ct": ct, "slot": slot, "day": day})
        # a draft queued but never written into the run line: attach the override slug
        for line in lines[1:]:
            for pid in ID_RE.findall(line):
                if pid in overrides and not any(p["parent_id"] == pid for p in out):
                    out.append(
                        {"parent_id": pid, "link_id": pid, "ct": overrides[pid], "slot": slot, "day": day}
                    )
    seen, uniq = set(), []
    for p in out:
        k = (p["parent_id"], p["ct"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(p)
    return uniq


def fetch_tweet(pid: str):
    try:
        with urllib.request.urlopen(f"https://api.fxtwitter.com/diceai0/status/{pid}", timeout=25) as r:
            return json.load(r).get("tweet") or {}
    except Exception:
        return {}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-11-30")
    ap.add_argument("--end", default="2026-12-01")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary-md", default="")
    ap.add_argument("--x-actions", default=X_ACTIONS)
    a = ap.parse_args(argv[1:])

    pairs = parse_post_ct_pairs(a.x_actions, a.start, a.end)
    if not pairs:
        raise SystemExit("no (post, ct) pairs parsed from X-ACTIONS.md")

    key = load_posthog_key()
    since = f"{a.start} 00:00:00"  # JST; converted below by explicit UTC bound
    start_utc = datetime.fromisoformat(a.start + "T00:00:00+09:00")
    end_utc = datetime.fromisoformat(a.end + "T23:59:59+09:00")
    sql = (
        "SELECT properties.ct AS ct, event, timestamp FROM events "
        "WHERE event LIKE 'app_store_click%' "
        f"AND timestamp >= toDateTime('{start_utc.astimezone(timezone.utc):%Y-%m-%d %H:%M:%S}') "
        f"AND timestamp <= toDateTime('{end_utc.astimezone(timezone.utc):%Y-%m-%d %H:%M:%S}') "
        "AND properties.source = 'web_redirect'"
    )
    rows = hogql(key, sql)
    events = []
    for ct, ev, ts in rows:
        try:
            t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            continue
        events.append({"ct": ct, "human": ev == "app_store_click", "ts": t})

    out_rows = []
    for p in pairs:
        tw = fetch_tweet(p["parent_id"])
        published = None
        if tw.get("created_at"):
            try:
                published = datetime.strptime(tw["created_at"], "%a %b %d %H:%M:%S %z %Y")
            except ValueError:
                published = None
        mine = [e for e in events if e["ct"] == p["ct"] and (published is None or e["ts"] >= published)]
        human = sum(1 for e in mine if e["human"])
        nonhuman = len(mine) - human
        first = min((e["ts"] for e in mine), default=None)
        last = max((e["ts"] for e in mine), default=None)
        out_rows.append(
            {
                "post_id": p["parent_id"],
                "slot": f"{p['slot']} {p['day'][5:]}",
                "ct": p["ct"],
                "clicks": human,
                "nonhuman_checks": nonhuman,
                "clicks_total_raw": len(mine),
                "impressions": tw.get("views") or "",
                "likes": tw.get("likes") or "",
                "replies": tw.get("replies") or "",
                "published_jst": published.astimezone(JST).strftime("%m-%d %H:%M") if published else "",
                "first_tap_utc": first.strftime("%m-%d %H:%M") if first else "",
                "last_tap_utc": last.strftime("%m-%d %H:%M") if last else "",
                "link_id": p["link_id"],
            }
        )

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cols = list(out_rows[0].keys())
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out_rows)

    clicks = [r["clicks"] for r in out_rows]
    med = statistics.median(clicks) if clicks else 0
    top = sorted(out_rows, key=lambda r: (-r["clicks"], -int(r["impressions"] or 0)))[:3]
    print(f"posts={len(out_rows)} taps_human_total={sum(clicks)} median_taps={med}")
    for r in top:
        print(f"TOP {r['post_id']} {r['slot']} clicks={r['clicks']} views={r['impressions']} ct={r['ct']}")
    print(f"WROTE {a.out}")

    if a.summary_md:
        with open(a.summary_md, "w", encoding="utf-8") as f:
            f.write(summary_md(a, out_rows, med, top))
    return 0


def summary_md(a, rows, med, top):
    n = len(rows)
    taps = sum(r["clicks"] for r in rows)
    imp = sum(int(r["impressions"]) for r in rows if r["impressions"] != "")
    ratio = f"{1000.0 * taps / imp:.2f}" if imp else "n/a"
    best = "; ".join(
        f"{r['slot']} {r['ct']} {r['clicks']} taps/{r['impressions'] or 0} views" for r in top
    )
    worst = sorted(rows, key=lambda r: (r["clicks"], -int(r["impressions"] or 0)))[:3]
    zeroes = ", ".join(f"{r['slot']} {r['ct']}" for r in worst)
    return "\n".join(
        [
            f"1. **{n} posts with a ct-tagged App Store link ({a.start}..{a.end} JST); "
            f"{taps} human taps total; median {med:g} tap/post; {ratio} taps per 1,000 impressions** "
            f"(bot/prefetch `app_store_click_nonhuman` excluded — counting it overstates reach 3-4x).",
            f"2. Top 3 by taps: {best}.",
            f"3. Bottom 3: {zeroes}. Judge a post by taps, not views: the best post here had "
            f"{top[0]['impressions'] if top else 0:,} views and {top[0]['clicks'] if top else 0} taps, while the "
            f"{max((int(r['impressions']) for r in rows if r['impressions'] != ''), default=0):,}-view post got "
            f"{sorted(rows, key=lambda r: -int(r['impressions'] or 0))[0]['clicks'] if rows else 0}.",
        ]
    ) + "\n"


if __name__ == "__main__":
    sys.exit(main(sys.argv))
