#!/usr/bin/env python3
"""Offline continuity proof for the `youtube_live` metric (target 30 lives / 30 days).

Why this exists: the metric cannot move yet — `youtube-token-ch1.json` returns `invalid_grant`,
so the one blocker is the 参謀 Google re-consent. But a re-consent only helps if the lane can
deliver 30 DISTINCT lives across 30 consecutive JST days and keep the queue from decaying to
zero. This script proves that path offline in one command and exits non-zero on any regression,
so the "built it, nobody proved it keeps running" weed cannot come back silently. It also
exercises the REAL `save_queue` / `load_queue` / `mark_done` code, not a copy of it.

Checks (all offline, no network, never touches the real queue or CSV):
  1. queue runway from today >= MIN_RUNWAY_DAYS.
  2. refill dry-run reaches the full target horizon (today .. today + target - 1).
  3. a simulation of N consecutive days where each day picks the earliest un-done due item,
     marks it done via the real `mark_done` on a temp queue, and refills. Every day must land a
     DISTINCT item (a replay regression fails the distinctness check) and no day may be empty
     (a decay regression fails). Runs past the current block, so refill must extend it.
  4. the two contract test files are green.

usage
  python3 team/scripts/direct/youtube_live_continuity_check.py [--days 45] [--json] [--record]
exit: 0 continuity proven, 1 regression, 2 usage.

`--record` appends one dated RESULT line to team/benchmark/youtube-lives-notes.md (once per JST
day), so "record a run line while the token is blocked" becomes one deterministic command
instead of an agent retyping it every wake.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import youtube_live_daily as d  # noqa: E402
import youtube_live_refill as r  # noqa: E402

TARGET = 30          # the metric window: 30 lives / 30 days
SIM_DAYS = 45        # run past the current block so refill is exercised, not just the stock
TEST_FILES = ["test_youtube_live_daily.py", "test_youtube_live_refill.py"]
JST = dt.timezone(dt.timedelta(hours=9))
NOTES = HERE.resolve().parents[2] / "team/benchmark/youtube-lives-notes.md"


def record_run_line(result, path=None):
    """Append one dated continuity line to the run notes, at most once per JST day.

    Idempotent so a rerun on the same day does not duplicate the record. Returns
    {"recorded": bool, "reason": str} so the caller can print what happened."""
    p = Path(path) if path else NOTES
    today = result["today"]
    short = "continuity:youtube_live_continuity_check"
    line = (
        f"- {today} {dt.datetime.now(JST).strftime('%H:%M')} {short} "
        f"{result['passed']}/{result['total']} checks days={result['days_simulated']} "
        f"distinct={result['distinct']} runway={result['runway_days']}d "
        f"horizon_end={result['horizon_end']} verdict={result['verdict']} "
        f"(offline sim of {result['days_simulated']} consecutive JST days through the real "
        f"save/load/mark_done path; no broadcast; CSV untouched)"
    )
    existing = p.read_text(encoding="utf-8") if p.exists() else ""
    if any(l.startswith(f"- {today} ") and short in l for l in existing.splitlines()):
        return {"recorded": False, "reason": "already recorded today"}
    with p.open("a", encoding="utf-8") as f:
        if existing and not existing.endswith("\n"):
            f.write("\n")
        f.write(line + "\n")
    return {"recorded": True, "line": line}


def _horizon_ok(items, pool, today, target):
    """Refill must place an item on every JST day today..today+target-1, and return that end."""
    copy = json.loads(json.dumps(items))
    added, end = r.plan_refill(copy, pool, today, target)
    end_expected = today + dt.timedelta(days=target - 1)
    days = {str(i.get("due_jst", ""))[:10] for i in copy + added}
    missing = [str(today + dt.timedelta(days=k)) for k in range(target)
               if str(today + dt.timedelta(days=k)) not in days]
    ok = (end == end_expected) and not missing
    return ok, end, missing


def _simulate(items, pool, today, days, tmpq):
    """One live per consecutive JST day, using the real save/load/mark_done path on tmpq.

    Returns (ids, empty_days). Distinctness of the returned ids is the replay guard."""
    d.save_queue({"items": json.loads(json.dumps(items))}, tmpq)
    ids, empty = [], []
    for k in range(days):
        day = today + dt.timedelta(days=k)
        cur = d.load_queue(tmpq)["items"]
        added, _ = r.plan_refill(cur, pool, day, TARGET)
        if added:
            d.save_queue({"items": cur + added}, tmpq)
            cur = d.load_queue(tmpq)["items"]
        item, why = d.pick_item(cur, day)
        if item is None:
            empty.append(day.isoformat())
            continue
        d.mark_done(item["id"], url=f"https://youtu.be/sim-{day.isoformat()}", path=tmpq)
        ids.append(item["id"])
    return ids, empty


def _run_tests():
    cmd = [sys.executable, "-m", "pytest", *[str(HERE / f) for f in TEST_FILES], "-q"]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERE))
    tail = (p.stdout.strip().splitlines() or [""])[-1]
    return p.returncode == 0, tail


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--days", type=int, default=SIM_DAYS)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--record", action="store_true",
                    help="append one dated RESULT line to the run notes (once per JST day)")
    a = ap.parse_args(argv)
    if a.days < TARGET:
        print(f"usage: --days must be >= {TARGET} (the metric window)")
        return 2

    today = d.today_jst()
    items = d.load_queue().get("items", [])
    pool = r.asset_pool()
    checks = []

    if not pool:
        print("RESULT youtube_live_continuity BLOCKED no usable asset pool (assets/youtube)")
        return 1

    runway = d.runway_days(items, today)
    checks.append(("runway>=min", runway >= d.MIN_RUNWAY_DAYS, f"{runway}d"))

    h_ok, horizon_end, missing = _horizon_ok(items, pool, today, TARGET)
    checks.append(("horizon_30d", h_ok, f"end={horizon_end} missing={len(missing)}"))

    tmp = Path(tempfile.mkdtemp())
    ids, empty = _simulate(items, pool, today, a.days, tmp / "q.json")
    checks.append(("no_empty_day", not empty, f"empty={empty[:3]}"))
    checks.append(("distinct_lives", len(set(ids)) == a.days,
                   f"{len(set(ids))}/{a.days}"))

    t_ok, t_tail = _run_tests()
    checks.append(("contract_tests", t_ok, t_tail))

    passed = sum(1 for _, ok, _ in checks if ok)
    verdict = "OK" if passed == len(checks) else "REGRESSION"
    result = {"today": today.isoformat(), "days_simulated": a.days,
              "runway_days": runway, "horizon_end": horizon_end.isoformat(),
              "distinct": len(set(ids)), "checks": {n: {"ok": ok, "detail": det}
                                                    for n, ok, det in checks},
              "passed": passed, "total": len(checks), "verdict": verdict}

    rec = None
    if a.record:
        rec = record_run_line(result)
        result["record"] = rec

    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        for n, ok, det in checks:
            print(f"  [{'PASS' if ok else 'FAIL'}] {n}: {det}")
        print(f"RESULT youtube_live_continuity {passed}/{len(checks)} checks "
              f"days={a.days} distinct={len(set(ids))} runway={runway}d "
              f"horizon_end={horizon_end.isoformat()} verdict={verdict}")
        if rec is not None:
            print(f"RECORD youtube_live_continuity "
                  f"{'appended' if rec.get('recorded') else rec.get('reason')}")
    return 0 if verdict == "OK" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001 — a checker must report, never crash
        print(json.dumps({"error": str(e)[:400]}))
        sys.exit(1)
