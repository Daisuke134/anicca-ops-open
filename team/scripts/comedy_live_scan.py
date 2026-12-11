#!/usr/bin/env python3
"""Headless scan of FANY ticket performances for the comedy-live watchlist.

Replaces the browser scan of ticket.fany.lol for LOOP #18
(`team/benchmark/recurring-jobs.csv` job `comedy-lottery`, interface=browser,
10:00 JST) with the site's own public JSON search endpoint
(`/search/event_more`). Read-only: never logs in, never applies, never buys.
Writes a dated report plus a small "seen" state so the daily run can flag
genuinely NEW listings.

Why this exists (T1211-0753-CC-PRO, metric browser_dependency):
The recurring action of LOOP #18 is a *scan* of ticket pages to find new shows
and open/lottery sale windows. The browser was used only to read those pages.
The JSON endpoint returns the same fields the browser reads -- sale status text
(`先着発売中` / `抽選受付中` / `先着発売前` / `抽選受付終了` / sold out), the sale
window, and a direct apply URL -- so the browser is no longer needed for the
scan. Applying or buying a ticket stays an owner action (phone, e-ticket) and is
already outside the automated job; this script does not touch it.

Usage:
  python3 team/scripts/comedy_live_scan.py                    # live scan, writes
  python3 team/scripts/comedy_live_scan.py --no-write --json   # live scan, print only
  python3 team/scripts/comedy_live_scan.py --fixture F.json     # offline (test/debug)
  python3 team/scripts/comedy_live_scan.py --acts "令和ロマン,ニューヨーク"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

T = Path(__file__).resolve().parent.parent  # team/
JST = timezone(timedelta(hours=9))
DEFAULT_ACTS = ["令和ロマン", "ランジャタイ", "ニューヨーク", "ジェラードン"]
ENDPOINT = "https://ticket.fany.lol/search/event_more"
DETAIL_URL = "https://ticket.fany.lol/event/detail/{event_id}"
USER_AGENT = "Mozilla/5.0 (anicca comedy-live-scan; read-only)"
STATE_PATH = T / "state" / "comedy-live-scan-seen.json"

# Classification of a sale window from the site's own display text / style.
ON_SALE = "ON_SALE"
NOT_YET = "NOT_YET"
SOLD_OUT = "SOLD_OUT"
CLOSED = "CLOSED"
OTHER = "OTHER"
RANK = {ON_SALE: 0, NOT_YET: 1, SOLD_OUT: 2, CLOSED: 3, OTHER: 4}


def strip_tags(s) -> str:
    if s is None:
        return ""
    return re.sub(r"<[^>]+>", "", str(s)).strip()


def parse_perf_date(s) -> str:
    """'2026/12/14(<span ...>月</span>)' -> '2026-12-14'."""
    t = strip_tags(s)
    m = re.search(r"(\d{4})/(\d{2})/(\d{2})", t)
    if not m:
        return t
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def parse_dt(raw) -> str:
    """'20261105100000' or '2026/11/05(...) 10:00' -> '2026-11-05 10:00'."""
    if not raw:
        return ""
    s = str(raw)
    m = re.search(r"(\d{4})/(\d{2})/(\d{2}).*?(\d{1,2}):(\d{2})", strip_tags(s))
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)} {int(m.group(4)):02d}:{m.group(5)}"
    digits = re.sub(r"\D", "", s)
    if len(digits) >= 12:
        d = digits[:12]
        return f"{d[0:4]}-{d[4:6]}-{d[6:8]} {d[8:10]}:{d[10:12]}"
    return strip_tags(s)


def classify(status_text, style="") -> str:
    """Map a FANY sale status to a coarse class using the page's own text."""
    txt = strip_tags(status_text)
    sty = (style or "").strip()
    if sty == "fany_icon__soldout" or "完売" in txt or "SOLD" in txt.upper():
        return SOLD_OUT
    if "受付中" in txt or "発売中" in txt:
        return ON_SALE
    if "受付前" in txt or "発売前" in txt:
        return NOT_YET
    if "終了" in txt:
        return CLOSED
    return OTHER


def _best_sale(sales):
    """Pick the most actionable sale window for one performance."""
    best, best_key = None, None
    for s in sales:
        cls = classify(s.get("display_sales_status"), s.get("display_sales_style"))
        key = (RANK.get(cls, 9), s.get("sales_start_datetime_raw") or "99999999999999")
        if best_key is None or key < best_key:
            best, best_key = (s, cls), key
    return best


def perf_records(payload, act) -> list:
    """One record per performance in a search payload, tagged with the act."""
    out = []
    for p in payload.get("performances") or []:
        sales = p.get("performance_sales") or []
        best = _best_sale(sales)
        if best is None:
            sale, cls = {}, OTHER
        else:
            sale, cls = best
        out.append({
            "act": act,
            "perf_id": p.get("id"),
            "event_id": p.get("event_id"),
            "name": strip_tags(p.get("name")),
            "venue": strip_tags(p.get("venue_name")),
            "date": parse_perf_date(p.get("performance_date")),
            "time": strip_tags(p.get("open_start_time_text") or ""),
            "status": cls,
            "status_text": strip_tags(sale.get("display_sales_status") or ""),
            "sale_start": parse_dt(sale.get("sales_start_datetime_raw") or sale.get("sales_start_datetime")),
            "sale_end": parse_dt(sale.get("sales_end_datetime_raw") or sale.get("sales_end_datetime")),
            "sale_name": strip_tags(sale.get("sales_name") or ""),
            "apply_url": sale.get("destination_url") or "",
            "detail_url": DETAIL_URL.format(event_id=p.get("event_id")),
            "n_windows": len(sales),
        })
    return out


def http_get(url, timeout=20) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def url_for(act, offset) -> str:
    q = urllib.parse.urlencode(
        {"keywords": act, "search_type": "search_string", "offset": offset})
    return f"{ENDPOINT}?{q}"


def fetch_act(act, max_pages, sleep, fetcher=http_get) -> tuple:
    """Page through one act's search results. Returns (records, gaps).

    A page shorter than the first page's size marks the end; ``max_pages`` caps
    the walk so a fixed page size cannot loop forever.
    """
    records, gaps, offset, page_size = [], [], 0, None
    for _ in range(max_pages):
        try:
            data = fetcher(url_for(act, offset))
        except Exception as exc:  # network/parse gap, never fatal
            gaps.append(f"{act}@{offset}: {type(exc).__name__}: {exc}")
            break
        recs = perf_records(data, act)
        records.extend(recs)
        load = int(data.get("load_count") or 0)
        if page_size is None:
            page_size = load or len(recs)
        if load <= 0 or not recs or len(recs) < page_size:
            break
        offset += len(recs)
        if sleep:
            time.sleep(sleep)
    return records, gaps


def dedupe(records) -> list:
    """One row per performance, keeping the first act that matched it."""
    seen, out = set(), []
    for r in records:
        if r["perf_id"] in seen:
            continue
        seen.add(r["perf_id"])
        out.append(r)
    return out


def load_seen(path=STATE_PATH) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")).get("seen", {})
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_seen(seen, now, path=STATE_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps({"updated_at": now, "seen": seen}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")


def mark_new(records, seen) -> tuple:
    """Annotate records with 'new'; return (records, updated_seen)."""
    seen = dict(seen)
    for r in records:
        pid = str(r["perf_id"])
        r["new"] = pid not in seen
        seen.setdefault(pid, {"first_seen": None, "status": r["status"]})
        seen[pid]["status"] = r["status"]
    return records, seen


def render_markdown(records, gaps, acts, now) -> str:
    on_sale = [r for r in records if r["status"] == ON_SALE]
    new = [r for r in records if r.get("new")]
    lines = [
        f"# Comedy live scan — {now} JST",
        "",
        f"Acts: {', '.join(acts)}",
        "Source: FANY public JSON search (`/search/event_more`), read-only, no login.",
        f"performances={len(records)} on_sale={len(on_sale)} new={len(new)} gaps={len(gaps)}",
        "",
        "| new | act | date | show | venue | status | sale window | apply |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(records, key=lambda x: (x["date"], x["name"])):
        win = f"{r['sale_start']} → {r['sale_end']}" if r["sale_start"] else r["status_text"]
        lines.append("| {n} | {a} | {d} | {s} | {v} | {st} | {w} | {u} |".format(
            n="NEW" if r.get("new") else "",
            a=r["act"], d=r["date"], s=r["name"].replace("|", "/"),
            v=r["venue"].replace("|", "/"), st=r["status_text"] or r["status"],
            w=win, u=r["apply_url"] or r["detail_url"]))
    if gaps:
        lines += ["", "## Gaps (unreadable this run, never guessed)", ""]
        lines += [f"- {g}" for g in gaps]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Headless FANY scan for comedy-live watchlist.")
    ap.add_argument("--acts", default=",".join(DEFAULT_ACTS))
    ap.add_argument("--json", action="store_true", help="print machine JSON to stdout")
    ap.add_argument("--fixture", help="read this JSON file instead of the network (offline)")
    ap.add_argument("--no-write", action="store_true", help="do not write state/report files")
    ap.add_argument("--max-pages", type=int, default=2)
    ap.add_argument("--sleep", type=float, default=0.4)
    ap.add_argument("--now", help="override JST timestamp (tests)")
    ap.add_argument("--out", help="report path override")
    ap.add_argument("--state", default=str(STATE_PATH))
    args = ap.parse_args(argv)

    acts = [a.strip() for a in args.acts.split(",") if a.strip()]
    now = args.now or datetime.now(JST).strftime("%Y-%m-%d %H:%M")

    records, gaps = [], []
    if args.fixture:
        data = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
        for act in acts:
            records.extend(perf_records(data, act))
    else:
        for act in acts:
            recs, g = fetch_act(act, args.max_pages, args.sleep)
            records.extend(recs)
            gaps.extend(g)

    records = dedupe(records)
    seen = load_seen(args.state)
    records, seen = mark_new(records, seen)

    if not args.no_write:
        for pid in seen:
            if seen[pid].get("first_seen") is None:
                seen[pid]["first_seen"] = now
        save_seen(seen, now, args.state)
        out = Path(args.out) if args.out else (T / "life" / f"comedy-live-scan-{now[:10]}.md")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_markdown(records, gaps, acts, now), encoding="utf-8")

    on_sale = sum(1 for r in records if r["status"] == ON_SALE)
    new = sum(1 for r in records if r.get("new"))
    if args.json:
        print(json.dumps({"now": now, "acts": acts, "performances": len(records),
                          "on_sale": on_sale, "new": new, "gaps": gaps,
                          "records": records}, ensure_ascii=False, indent=2))
    else:
        for r in sorted(records, key=lambda x: x["date"]):
            tag = "NEW " if r.get("new") else "    "
            print(f"{tag}{r['date']}  {r['status']:<9} {r['name'][:34]}  {r['venue'][:22]}  {r['apply_url'] or r['detail_url']}")
        for g in gaps:
            print(f"GAP {g}")
    print(f"RESULT acts={len(acts)} performances={len(records)} on_sale={on_sale} new={new} gaps={len(gaps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
