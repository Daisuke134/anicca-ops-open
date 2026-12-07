#!/usr/bin/env python3
"""team_progress_monitor.py — deterministic (zero-LLM) core of the Muse
`anicca-team-progress-monitor` cron (T1207-0915-TOKEN-OFFLOAD-SCRIPTS, offload (1)).

What the old Muse cron did every 5 min (the spec this script is the canonical copy of):
  - read team/ACTIVITY.md and team-outbox/<agent>/ activity and decide which agents
    have gone silent (no fresh artifact) past a threshold;
  - for each silent agent, write ONE stall-warning file so the team can act;
  - regenerate the team board (scripts/build_team_board.py) and commit it.

This script does exactly that with no model call:
  - freshness = newest of (ACTIVITY.md line for the agent, newest team-outbox/<agent>/
    file mtime). An agent counts as STALLED when its newest artifact is older than
    --stall-hours (default 3h) AND it has *any* artifact on record (a never-seen agent
    is reported separately, not as a stall, so a new handle does not spam).
  - one stop-warning file per stalled agent per CALENDAR DAY at
    team/state/progress-warnings/<agent>-<YYYY-MM-DD>.md (idempotent: a re-run the same
    day rewrites the same path, so the Muse cron and the box cron can both run during
    the overlap without a double send — the task's "no double alert" requirement);
  - regenerates team/TEAM-BOARD.md + team/team-board.json via scripts/build_team_board.py;
  - with --commit, commits only the files it touched and pushes (retry/rebase), the same
    pattern team/scripts/sns_posting_watchdog.py and posting_gap_check.py already use.

It never prints secret values and reads only file names / timestamps.

Idempotency contract for the double-run window (Muse cron + box cron both live):
  * warning file path is keyed by (agent, date) -> a second run rewrites, never adds;
  * TEAM-BOARD regen is a pure function of team data -> same input, same output, and the
    commit step is a no-op when nothing changed (`git status` empty -> return None);
  * a daily digest line is appended to team/state/progress-monitor.json once per run so a
    caller can see it ran without reading stdout.

Usage:
  python3 team/scripts/team_progress_monitor.py            # write warnings + board, no commit
  python3 team/scripts/team_progress_monitor.py --commit   # also commit+push touched files
  python3 team/scripts/team_progress_monitor.py --dry-run  # print what WOULD change
  python3 team/scripts/team_progress_monitor.py --stall-hours 6
Exit 0 on success (a stall is a finding, not a failure). Exit 3 if the repo root is wrong.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parents[2]  # team/scripts/ -> repo root
TEAM = ROOT / "team"
ACTIVITY = TEAM / "ACTIVITY.md"
OUTBOX = ROOT / "team-outbox"
WARN_DIR = TEAM / "state" / "progress-warnings"
STATE = TEAM / "state" / "progress-monitor.json"
BOARD_BUILDER = ROOT / "scripts" / "build_team_board.py"

# Agents the monitor cares about = every team-outbox/<dir> owner plus anyone who has a
# line in ACTIVITY.md. This mirrors build_team_board.py's roster view but stays data-driven.
LINE_RE_PIPE = re.compile(
    r"(\d{4}-\d{2}-\d{2})(?:\s+(\d{2}:\d{2})(?::\d{2})?)?\s*JST\s*\|\s*([^|]+?)\s*\|")
LINE_RE_BOLD = re.compile(
    r"\*\*(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s*JST\s*\[@?([^\]]+)\]\*\*")
# Map an ACTIVITY author token to a stable agent key. Keep this small and honest: only
# normalize obvious aliases; anything else uses its lowercased token.
ALIASES = {
    "参謀": "grok", "sanbo": "grok", "grok-sanbo": "grok", "grok bot": "grok",
    "grok-bot": "grok", "x operator": "x-operator", "x-operator": "x-operator",
    "dr eggbot": "dr-eggbot", "dr-eggbot": "dr-eggbot",
    "command-code": "command-code", "commandcode": "command-code", "cc": "command-code",
    "gemini": "gemini", "opencode": "opencode", "codex": "codex", "muse": "muse",
    "pickle": "pickle", "devin": "devin", "fo": "fo", "chatgpt": "chatgpt",
    "sns-posting-watchdog": "sns-posting-watchdog", "anicca-marketer": "marketer",
    "marketer": "marketer", "seo-refresher": "seo-refresher", "instinct": "instinct",
    "pally": "pally", "dots": "dots", "reporter": "reporter", "townie": "townie",
    "eggbot": "eggbot", "forensic-writing": "forensic-writing", "muse-relay": "muse-relay",
    "applications": "applications", "fucker": "fucker", "q": "q", "cue": "cue",
    "poke": "poke", "jev": "jev",
}
# Non-agent outbox folder names (category/handoff buckets, not owners).
SKIP_DIRS = {"current-proof", "daily-log", "done-start", "q", "muse", "codex",
             "devin", "devin-bot", "home-codex", "grok-sanbo", "muse-relay", "gemini",
             "metrics", "command-code-probe"}
# The roster of real actors this monitor warns about. Sourced from the board roster,
# NOW-NEXT handles and the active worker names (kept explicit so a category folder or a
# status token like "start" never becomes a fake agent). Extend here when a new owner joins.
ROSTER = {
    "grok", "x-operator", "command-code", "gemini", "opencode", "codex", "muse",
    "pickle", "devin", "fo", "chatgpt", "pally", "dots", "instinct", "townie",
    "dr-eggbot", "eggbot", "marketer", "applications", "reporter", "fucker",
    "forensic-writing", "muse-relay", "seo-refresher", "q", "poke", "jev",
    "anicca-marketer", "sns-posting-watchdog", "cue", "lane-supervisor",
}
# An agent is a real actor only if its key is a clean token AND (it authored an
# ACTIVITY line OR its outbox folder maps through ALIASES). This drops category
# folders and malformed author cells (e.g. "pally→@muse").
TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def now_jst() -> datetime:
    return datetime.now(JST)


def canon(name: str) -> str | None:
    n = name.strip().lower().lstrip("@").rstrip("*:：")
    n = re.sub(r"[\(（].*?[\)）]", "", n).strip()
    n = re.sub(r"\s+", " ", n)
    if not n or "http" in n or len(n) > 40:
        return None
    if n in ALIASES:
        return ALIASES[n]
    if not TOKEN_RE.match(n) or len(n) > 24:
        return None  # reject "done/start", "pally-@muse-@pickle", "grok-bot-参謀", etc.
    return n


def parse_activity(path: Path) -> dict[str, datetime]:
    """Newest ACTIVITY.md timestamp per agent key."""
    newest: dict[str, datetime] = {}
    if not path.exists():
        return newest
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = LINE_RE_PIPE.search(line) or LINE_RE_BOLD.search(line)
        if not m:
            continue
        try:
            y, mo, d = (int(x) for x in m.group(1).split("-"))
            hh, mm = (int(x) for x in m.group(2).split(":")) if m.group(2) else (0, 0)
            ts = datetime(y, mo, d, hh, mm, tzinfo=JST)
        except (ValueError, TypeError):
            continue
        key = canon(m.group(3))
        if key is None:
            continue
        if key not in newest or ts > newest[key]:
            newest[key] = ts
    return newest


def outbox_freshness(now: datetime) -> dict[str, datetime]:
    """Newest file mtime per team-outbox/<agent>/ folder (real owners only)."""
    res: dict[str, datetime] = {}
    if not OUTBOX.is_dir():
        return res
    for child in OUTBOX.iterdir():
        if not child.is_dir() or child.name.lower() in SKIP_DIRS:
            continue
        key = canon(child.name)
        if key is None:
            continue
        newest = None
        for f in child.rglob("*"):
            if not f.is_file():
                continue
            mtime = datetime.fromtimestamp(f.stat().st_mtime, JST)
            if newest is None or mtime > newest:
                newest = mtime
        if newest is not None:
            res[key] = newest
    return res


def evaluate(now: datetime, stall_hours: float,
             retire_hours: float) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (stalled, retired, never_seen).

    stalled    = was active within `retire_hours` but now silent > `stall_hours` -> warn.
    retired    = silent for longer than `retire_hours` -> a dead lane, not a fresh stall;
                 reported but NOT warned (the board/liveness already shows it DEAD).
    never_seen = has a record but no parseable timestamp (rare; report only).
    """
    act = parse_activity(ACTIVITY)
    obx = outbox_freshness(now)
    agents = (set(act) | set(obx)) & ROSTER
    stall_cut = now - timedelta(hours=stall_hours)
    retire_cut = now - timedelta(hours=retire_hours)
    stalled, retired, never_seen = [], [], []
    for a in sorted(agents):
        last = max([t for t in (act.get(a), obx.get(a)) if t is not None], default=None)
        rec = {"agent": a, "last": last.isoformat(timespec="seconds") if last else None,
               "age_min": int((now - last).total_seconds() // 60) if last else None}
        if last is None:
            never_seen.append(rec)
        elif last < retire_cut:
            retired.append(rec)
        elif last < stall_cut:
            stalled.append(rec)
    return stalled, retired, never_seen


def write_warnings(stalled: list[dict], now: datetime, dry: bool) -> list[Path]:
    """One idempotent warning file per (agent, day). Rewrites, never duplicates."""
    day = now.strftime("%Y-%m-%d")
    written: list[Path] = []
    if not stalled:
        return written
    if not dry:
        WARN_DIR.mkdir(parents=True, exist_ok=True)
    for rec in stalled:
        safe = re.sub(r"[^a-z0-9._-]", "-", rec["agent"].lower())
        path = WARN_DIR / f"{safe}-{day}.md"
        body = (
            f"# 停止警告: {rec['agent']} — {now.strftime('%Y-%m-%d %H:%M')} JST\n\n"
            f"- 検知: team_progress_monitor.py（決定論的・LLMなし, T1207-0915 offload (1)）\n"
            f"- 担当: `{rec['agent']}`\n"
            f"- 最新の成果物: {rec['last'] or '記録なし'}（{rec['age_min']} 分前）\n"
            f"- 判定: ACTIVITY.md 行・team-outbox/{rec['agent']}/ の最終更新のいずれも"
            f"しきい値を超えて古い = 停滞。\n\n"
            f"## 次の一手（発見者が引き取る。RULE PROACTIVE）\n"
            f"1. `team/inbox/{rec['agent']}.md` に未処理タスクがあるか確認する。\n"
            f"2. なければ team/STALLED-NOW.md か担当レーンから1件 claim して着地させる。\n"
            f"3. 動けないなら BLOCKERS に理由を書き、引き継ぎ先へ回す（team/LOOP-OWNERSHIP.md）。\n\n"
            f"このファイルは (agent, 日付) 単位で上書きされる。Muse cron と box cron の"
            f"二重実行期間でも警告が二重に出ない。\n"
        )
        if dry:
            print(f"DRY would write {path.relative_to(ROOT)} ({rec['agent']}, {rec['age_min']}m)")
        else:
            path.write_text(body, encoding="utf-8")
            written.append(path)
    return written


def regen_board(dry: bool) -> bool:
    """Run scripts/build_team_board.py. Returns True if it ran without error."""
    if not BOARD_BUILDER.exists():
        print(f"WARN board builder missing: {BOARD_BUILDER}", file=sys.stderr)
        return False
    if dry:
        print(f"DRY would run {BOARD_BUILDER.relative_to(ROOT)}")
        return True
    r = subprocess.run([sys.executable, str(BOARD_BUILDER)], cwd=str(ROOT),
                       capture_output=True, text=True, timeout=180)
    if r.stdout.strip():
        print(r.stdout.strip().splitlines()[-1])
    if r.returncode != 0:
        print(f"WARN board build rc={r.returncode}: {r.stderr.strip()[:200]}", file=sys.stderr)
        return False
    return True


def git(args: list[str], timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          timeout=timeout, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def commit_and_push(paths: list[str], message: str) -> str | None:
    """Commit+push only the touched paths. Works from a detached cron checkout."""
    paths = [p for p in paths if p]
    if not paths:
        return None
    git(["add", "--"] + paths)
    st = git(["status", "--porcelain", "--"] + paths)
    if not st.stdout.strip():
        print("commit: nothing to commit (idempotent no-op)")
        return None
    git(["-c", "user.name=team-progress-monitor", "-c",
         "user.email=monitor@anicca.local", "commit", "-q", "-m", message])
    for _ in range(5):
        if git(["push", "-q", "origin", "HEAD:main"], timeout=300).returncode == 0:
            sha = git(["rev-parse", "--short", "HEAD"]).stdout.strip()
            print(f"pushed {sha}")
            return sha
        git(["fetch", "-q", "origin", "main"], timeout=300)
        if git(["rebase", "-q", "--autostash", "origin/main"]).returncode != 0:
            git(["rebase", "--abort"])
            # re-apply our staged diff is impossible after abort; retry once more fetching fresh
    print("push failed after retries", file=sys.stderr)
    return None


def record_state(stalled: list[dict], retired: list[dict], never_seen: list[dict],
                 now: datetime, dry: bool) -> None:
    if dry:
        return
    STATE.parent.mkdir(parents=True, exist_ok=True)
    prev = {}
    if STATE.exists():
        try:
            prev = json.loads(STATE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            prev = {}
    prev["last_run"] = now.isoformat(timespec="seconds")
    prev["runs"] = int(prev.get("runs", 0)) + 1
    prev["stalled"] = [r["agent"] for r in stalled]
    prev["retired"] = [r["agent"] for r in retired]
    prev["never_seen"] = [r["agent"] for r in never_seen]
    prev["stall_count"] = len(stalled)
    STATE.write_text(json.dumps(prev, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", action="store_true", help="commit+push touched files")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stall-hours", type=float, default=3.0,
                    help="silence older than this (and newer than --retire-hours) = STALL warning")
    ap.add_argument("--retire-hours", type=float, default=48.0,
                    help="silence older than this = retired lane, reported not warned")
    a = ap.parse_args()

    if not (TEAM / "ACTIVITY.md").exists():
        print(f"ERROR: not in anicca-ops repo root? {TEAM}/ACTIVITY.md missing", file=sys.stderr)
        return 3

    now = now_jst()
    stalled, retired, never_seen = evaluate(now, a.stall_hours, a.retire_hours)
    print(f"team_progress_monitor {now.isoformat(timespec='seconds')} "
          f"stall_hours={a.stall_hours} retire_hours={a.retire_hours} "
          f"stalled={len(stalled)} retired={len(retired)} never_seen={len(never_seen)} "
          f"dry={a.dry_run}")
    for r in stalled:
        print(f"  STALLED {r['agent']:20} last={r['last']} ({r['age_min']}m)")

    written = write_warnings(stalled, now, a.dry_run)
    board_ok = regen_board(a.dry_run)
    record_state(stalled, retired, never_seen, now, a.dry_run)

    if a.commit and not a.dry_run:
        touched = [str(p.relative_to(ROOT)) for p in written]
        touched.append("team/TEAM-BOARD.md")
        touched.append("team/team-board.json")
        touched.append("team/state/progress-monitor.json")
        sha = commit_and_push(touched, f"team-progress-monitor: {now.strftime('%m-%d %H:%M')} "
                                       f"stalled={len(stalled)} (deterministic, no LLM)")
        if sha:
            print(f"COMMIT={sha}")
    return 0 if board_ok else 1


if __name__ == "__main__":
    sys.exit(main())
