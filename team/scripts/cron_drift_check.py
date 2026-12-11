#!/usr/bin/env python3
"""cron_drift_check.py — a declared cron job that is not actually installed is invisible.

T1207-0926-SNSRECOVERY-ANICCAJP: `team/state/box-worker-crontab.txt` declared `sns_posting_watchdog.py`
every 15 min as ACTIVE, but the live `crontab -l` on the box had no such line. The watchdog ran 3
times (heartbeat last_run 09:29 JST) and then went silent for 12 h; nothing measured the difference
between "declared" and "installed", so the posting monitor itself became the outage.

This checker compares every ACTIVE (uncommented) command in the canonical crontab file against the
live crontab and fails on drift. It is the ratchet for the "declared but not installed" mistake.

  python3 team/scripts/cron_drift_check.py                 # human report; exit 1 on any drift
  python3 team/scripts/cron_drift_check.py --json          # machine report
  python3 team/scripts/cron_drift_check.py --live-file F   # test against a captured crontab
  python3 team/scripts/cron_drift_check.py --check ID      # exit 1 if that script is not live

Exit: 0 = every declared ACTIVE job is installed; 1 = drift (declared missing OR live-only job);
      2 = canonical file or live crontab unreadable.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CANON = os.path.join(ROOT, "team", "state", "box-worker-crontab.txt")
# A job line: optional cron schedule (5 fields) then a command. Comment lines start with '#'.
SCHEDULE_RE = re.compile(r"^\s*[\d*/,A-Za-z-]+(\s+[\d*/,A-Za-z-]+){4}\s+(.*)$")
JST = dt.timezone(dt.timedelta(hours=9))


def heartbeat_age_min(path: str) -> float | None:
    """Minutes since a JSON heartbeat file's last_run (keys: last_run or last_heartbeat_jst).

    Returns None when the file or timestamp is unreadable, so the caller reports UNKNOWN instead of
    a false OK. This is the 'watch the watcher' check the SNS design (§8) requires: the watchdog
    writes last_run on every run, and an installed-but-crashing job is caught here even when the
    cron line itself is present."""
    if not os.path.isfile(path):
        return None
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    raw = d.get("last_run") or d.get("last_heartbeat_jst")
    if not raw:
        return None
    try:
        t = dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=JST)
    return (dt.datetime.now(JST) - t.astimezone(JST)).total_seconds() / 60.0


def script_token(command: str) -> str:
    """The stable identity of a cron job: the .py/.sh script it runs (basename), else the trimmed command."""
    m = re.search(r"([A-Za-z0-9_./-]+\.(?:py|sh))\b", command)
    if m:
        return os.path.basename(m.group(1))
    return re.sub(r"\s+", " ", command.strip())[:120]


# Box-local roots whose paths must exist for a live job to have any chance of running.
LOCAL_ROOTS = ("/workspace/", "/tmp/")
CD_RE = re.compile(r"\bcd\s+([^\s;&|]+)")
ABS_SCRIPT_RE = re.compile(r"(/[A-Za-z0-9_./-]+\.(?:py|sh))\b")


def referenced_paths(command: str) -> list[str]:
    """Box-local paths a cron line depends on: `cd` targets (must be a dir) and absolute .py/.sh
    scripts (must be a file). A cron line whose worktree was deleted still shows in `crontab -l`
    but errors on every fire, so it must fail the drift check — that is how commandcode lane 2
    died silently (T1208-0550)."""
    out: list[str] = []
    for m in CD_RE.finditer(command):
        p = m.group(1)
        if p.startswith(LOCAL_ROOTS):
            out.append(p.rstrip("/"))
    for m in ABS_SCRIPT_RE.finditer(command):
        p = m.group(1)
        if p.startswith(LOCAL_ROOTS):
            out.append(p)
    # de-dup, keep order
    seen: set[str] = set()
    uniq = [p for p in out if not (p in seen or seen.add(p))]
    return uniq


def missing_paths(lines: list[str]) -> list[tuple[str, str]]:
    """(script_token, path) for live job lines whose box-local cd target or script file is absent.

    Scans every supplied line (from parse_lines), so lanes sharing a script basename are each
    checked instead of collapsing to one."""
    bad: list[tuple[str, str]] = []
    for line in lines:
        for p in referenced_paths(line):
            if not os.path.exists(p):
                bad.append((script_token(line), p))
    return bad


def parse_jobs(text: str) -> dict:
    """command-token -> raw line, for uncommented scheduled lines only."""
    jobs = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("SHELL=") or line.startswith("HOME=") or line.startswith("PATH="):
            continue
        if not SCHEDULE_RE.match(line):
            continue
        tok = script_token(line)
        jobs.setdefault(tok, line.strip())
    return jobs


def parse_lines(text: str) -> list[str]:
    """Every uncommented scheduled line, de-duped by the full line (not by script basename).

    Two cron lanes that both run `agent_loop.py` collapse to one entry in parse_jobs (setdefault
    on the shared basename), which is exactly how commandcode lane 2 stayed invisible: lane 1's
    live worktree masked lane 2's deleted one. Path existence must scan the full lines."""
    out: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("SHELL=") or line.startswith("HOME=") or line.startswith("PATH="):
            continue
        if not SCHEDULE_RE.match(line):
            continue
        s = line.strip()
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def live_crontab(path: str | None) -> str:
    if path:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"cron_drift_check: crontab -l failed rc={r.returncode}: {r.stderr.strip()[:200]}")
    return r.stdout


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--json", action="store_true")
    a.add_argument("--live-file", default="")
    a.add_argument("--check", default="", help="only assert this script basename is installed")
    a.add_argument("--heartbeat", default="", help="JSON heartbeat path; exit 1 if last_run older than --max-age-min")
    a.add_argument("--max-age-min", type=int, default=45, help="heartbeat staleness budget (default 45 = 3x the 15-min cadence)")
    a.add_argument("--canon", default=CANON)
    a.add_argument("--allow-missing", action="store_true",
                   help="skip the live-missing-path check (for a host that is not the box)")
    a.add_argument("--check-paths", action="store_true",
                   help="only report live jobs whose cd target / script file is missing; exit 1 if any")
    args = a.parse_args()

    if args.heartbeat:
        age = heartbeat_age_min(args.heartbeat)
        stale = age is None or age > args.max_age_min
        if args.json:
            print(json.dumps({"heartbeat": args.heartbeat, "age_min": age,
                              "max_age_min": args.max_age_min, "stale": stale}, ensure_ascii=False))
        else:
            print(f"{'STALE' if stale else 'OK   '} heartbeat {os.path.basename(args.heartbeat)} "
                  f"age={('?' if age is None else f'{age:.0f}')}min budget={args.max_age_min}min")
        return 1 if stale else 0

    if not os.path.isfile(args.canon):
        print(f"cron_drift_check: canonical file missing: {args.canon}")
        return 2
    declared = parse_jobs(open(args.canon, encoding="utf-8").read())
    try:
        live_text = live_crontab(args.live_file or None)
    except SystemExit as e:
        print(str(e))
        return 2
    live = parse_jobs(live_text)
    live_lines = parse_lines(live_text)

    if args.check:
        tok = args.check if args.check.endswith((".py", ".sh")) else args.check
        tok = os.path.basename(tok)
        installed = tok in live
        if args.json:
            print(json.dumps({"check": tok, "installed": installed}, ensure_ascii=False))
        else:
            print(f"{'OK  ' if installed else 'DRIFT'} {tok} {'installed' if installed else 'declared but NOT in live crontab'}")
        return 0 if installed else 1

    if args.check_paths:
        bad = missing_paths(live_lines)
        if args.json:
            print(json.dumps({"ok": not bad,
                              "live_missing_path": [{"job": t, "path": p} for t, p in bad]},
                             ensure_ascii=False, indent=1))
        else:
            print(f"live jobs with missing path: {len(bad)}")
            for t, p in bad:
                print(f"  MISSING_PATH     {t}  <- live job needs {p} which does not exist")
        return 0 if not bad else 1

    missing = sorted(t for t in declared if t not in live)
    live_only = sorted(t for t in live if t not in declared)
    bad_paths = [] if args.allow_missing else missing_paths(live_lines)
    ok = not missing and not live_only and not bad_paths
    if args.json:
        print(json.dumps({"ok": ok, "declared": len(declared), "live": len(live),
                          "declared_not_live": missing, "live_not_declared": live_only,
                          "live_missing_path": [{"job": t, "path": p} for t, p in bad_paths]},
                         ensure_ascii=False, indent=1))
    else:
        print(f"declared={len(declared)} live={len(live)} drift={'NONE' if ok else 'FOUND'}")
        for t in missing:
            print(f"  MISSING_IN_LIVE  {t}  <- declared ACTIVE in box-worker-crontab.txt")
        for t in live_only:
            print(f"  UNDECLARED_LIVE  {t}  <- installed but not in the canonical file")
        for t, p in bad_paths:
            print(f"  MISSING_PATH     {t}  <- live job needs {p} which does not exist")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
