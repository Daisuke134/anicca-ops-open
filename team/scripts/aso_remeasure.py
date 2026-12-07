#!/usr/bin/env python3
"""ASO post-release re-measure: search impressions -> page views (T1204-2145 lane tool).

Reuses attribution-daily's ASC Standard report pull (GET only) and channel taxonomy
(aso_search = source type "App Store search"). Given a release date (Pacific Time,
matching ASC report dates), it sums App Store search impressions and page views for
the release day and each following day, and writes a snapshot to team/state/.

Usage: python3 team/scripts/aso_remeasure.py --release-date 2026-12-05 [--cache DIR]
"""
import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
JST = timezone(timedelta(hours=9))
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_attr():
    spec = importlib.util.spec_from_file_location("attribution_daily", HERE / "attribution-daily.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release-date", required=True, help="ASC report date (Pacific) of the release, YYYY-MM-DD")
    ap.add_argument("--app-id", default="", help="ASC app id (default: Anicca APP_ID from attribution-daily)")
    ap.add_argument("--cache", default=str(HERE / "aso-cache"), help="cache dir for discovery.json")
    ap.add_argument("--out", default="", help="output markdown path (default team/state/)")
    args = ap.parse_args()

    rel = date.fromisoformat(args.release_date)
    end = rel + timedelta(days=3)  # +72h window
    root = HERE.parents[1]
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)

    mod = load_attr()
    app_id = args.app_id or mod.APP_ID
    report_id = mod.STANDARD_DISCOVERY
    if app_id != mod.APP_ID:
        # Other live apps each carry their own discovery report; resolve it by app id.
        reports, _ = mod.resolve_reports(app_id)
        report_id = reports.get("App Store Discovery and Engagement Standard")
        if not report_id:
            print(f"ERROR: no discovery report for app {app_id} (needs an ONGOING report request)", file=sys.stderr)
            return 3
    dest = cache / f"discovery-{app_id}.json"

    rows = mod.pull_asc_report(report_id, (rel - timedelta(days=7)).isoformat(), dest)
    if not rows:
        print("ERROR: no discovery rows fetched", file=sys.stderr)
        return 2

    agg = defaultdict(lambda: {"impr": 0, "impr_u": 0, "pv": 0, "pv_u": 0, "taps": 0})
    for r in mod.latest_rows(rows, app_id)[0]:
        if not isinstance(r, dict):
            continue  # defensive: cache or segment may carry non-row entries
        d = r.get("Date") or ""
        if not (args.release_date <= d <= end.isoformat()):
            continue
        ch = mod.channel_from_asc(r.get("Source Type") or "", r.get("Source Info") or "", r.get("Campaign") or "")
        if ch != "aso_search":
            continue
        c, u = mod.to_int(r.get("Counts")), mod.to_int(r.get("Unique Counts"))
        ev = r.get("Event")
        if ev == "Impression":
            agg[d]["impr"] += c
            agg[d]["impr_u"] += u
        elif ev == "Page view":
            agg[d]["pv"] += c
            agg[d]["pv_u"] += u
        elif ev == "Tap":
            agg[d]["taps"] += c

    newest = mod.newest_pt_date_in_rows(rows) or ""
    out_dir = Path(args.out) if args.out else root / "team" / "state"
    out_dir.mkdir(parents=True, exist_ok=True)
    app_suffix = "" if app_id == mod.APP_ID else f"-{app_id}"
    out = out_dir / f"aso-remeasure{app_suffix}-{args.release_date}.md"
    lines = [
        f"# ASO search imp->PV re-measure, app {app_id}, release {args.release_date} (+72h)",
        "",
        f"Generated: {date.today().isoformat()} (JST). ASC dates are Pacific Time; newest row date {newest}.",
        f"Channel: App Store search only (Standard Discovery report, GET-only pull).",
        "",
        "| Date (PT) | Search impressions | Unique | Page views | Unique | Taps | PV/imp % |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    d = rel
    while d <= end:
        a = agg.get(d.isoformat(), {})
        impr, pv = a.get("impr", 0), a.get("pv", 0)
        pct = round(100 * pv / impr, 1) if impr else "-"
        lines.append(f"| {d.isoformat()} | {impr} | {a.get('impr_u', 0)} | {pv} | {a.get('pv_u', 0)} | {a.get('taps', 0)} | {pct} |")
        d += timedelta(days=1)

    # Baseline: same day last week and previous 7-day mean, for context.
    base_days = [(rel - timedelta(days=i)).isoformat() for i in range(1, 8)]
    bi = sum(agg.get(x, {}).get("impr", 0) for x in base_days)
    bp = sum(agg.get(x, {}).get("pv", 0) for x in base_days)
    lines += ["", f"7-day pre-release baseline (search): impressions {bi}, page views {bp}.",
              "Re-run with the same --release-date after the +72h window closes to fill in late rows."]
    out.write_text("\n".join(lines) + "\n")
    print(f"OK {out}")
    print(f"summary impr={sum(a.get('impr',0) for a in agg.values())} pv={sum(a.get('pv',0) for a in agg.values())} newest_pt={newest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
