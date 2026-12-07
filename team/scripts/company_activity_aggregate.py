#!/usr/bin/env python3
"""company_activity_aggregate.py — deterministic (zero-LLM) core of the Muse
`anicca-company-activity-aggregate` cron (T1207-0915-TOKEN-OFFLOAD-SCRIPTS, offload (2)).

What the old Muse cron did every 15 min (the spec this script is the canonical copy of):
  - count what the whole organisation actually landed on GitHub today;
  - write it to the current output destination (a dated company-activity brief);
  - publish it and read the published value back to prove it landed.

This script does that with no model call:
  1. commits landed today (since 00:00 JST) in Daisuke134/{anicca-ops,anicca,anicca-products}
     via the GitHub REST commits API (pagination via the Link header) -> a real count;
  2. team/ACTIVITY.md lines dated today (counted from the checkout we run in);
  3. the latest team/TEAM-BOARD.md summary (read from team/team-board.json);
  4. builds docs/briefs/company-activity-<YYYY-MM-DD>.md in the same format the old brief
     used, PUTs it to Daisuke134/anicca-ops via the GitHub contents API, then GETs it back
     and verifies the read-back content hash equals what we wrote (the task's
     "PUT + 読み戻し検証").

Idempotency for the Muse->box double-run window:
  * if the freshly built brief is byte-identical to what is already on main, the script
    skips the PUT and prints NO_CHANGE (no duplicate commit); the per-run "版" line is keyed
    by the minute, so two runs in one minute collapse to one;
  * otherwise the PUT updates the same path (fetch existing sha first) so the file is
    overwritten in place, never duplicated.

Never prints secret values (the token is read into env only and used in an Authorization
header; the header is never printed).

Usage:
  python3 team/scripts/company_activity_aggregate.py --publish            # build + PUT + read-back
  python3 team/scripts/company_activity_aggregate.py                     # build locally + print, no PUT
  python3 team/scripts/company_activity_aggregate.py --dry-run           # counts only, write nothing
  python3 team/scripts/company_activity_aggregate.py --out /tmp/x.md     # write the brief here
Exit 0 OK, 2 GitHub read failed, 3 not in repo root, 4 PUT/read-back mismatch.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / "team"
ACTIVITY = TEAM / "ACTIVITY.md"
BOARD_JSON = TEAM / "team-board.json"
REPOS = ("anicca-ops", "anicca", "anicca-products")
OWNER = "Daisuke134"
BRIEF_REL = "docs/briefs/company-activity-{date}.md"
API = "https://api.github.com"


def now_jst() -> datetime:
    return datetime.now(JST)


def token() -> str | None:
    """Token from env, else the gh CLI session. Never printed."""
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok.strip()
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


def gh_get(url: str, tok: str, raw: bool = False):
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
         "User-Agent": "anicca-company-activity-aggregate"}
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return (r, r.read()) if raw else json.load(r)


def count_commits_since(repo: str, since_iso: str, tok: str) -> int | None:
    """Total commits landed since `since_iso` (inclusive) using the Link last-page trick."""
    url = (f"{API}/repos/{OWNER}/{repo}/commits?"
           f"since={urllib.parse.quote(since_iso)}&per_page=1")
    try:
        r, _ = gh_get(url, tok, raw=True)
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as e:
        print(f"WARN commits {repo}: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr)
        return None
    # When only one commit exists GitHub omits the Link header -> 1 if the page is non-empty.
    link = r.headers.get("Link", "")
    m = re.search(r'[?&]page=(\d+)>;\s*rel="last"', link)
    if m:
        return int(m.group(1))
    # No Link header: 0 or 1 page of one commit.
    body = json.loads(r.read())
    return len(body) if isinstance(body, list) else None


def activity_lines_today(day_str: str) -> int:
    if not ACTIVITY.exists():
        return 0
    n = 0
    for line in ACTIVITY.read_text(encoding="utf-8", errors="replace").splitlines():
        if day_str in line and "JST" in line and "|" in line:
            n += 1
    return n


def board_summary() -> str:
    if not BOARD_JSON.exists():
        return "TEAM-BOARD 未生成"
    try:
        d = json.loads(BOARD_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "TEAM-BOARD 読み取り失敗"
    s = d.get("summary", {})
    built = (d.get("built_at") or "")[:16].replace("T", " ")
    return (f"生成: {built} JST - 🟢 ACTIVE: **{s.get('active', '?')}名** / "
            f"🔴 無活動3h超: **{s.get('silent_over_3h', '?')}名** / "
            f"当日コミット(ローカル): {s.get('commits_today', '?')}")


def build_brief(now: datetime, counts: dict[str, int | None], act_lines: int,
                board: str, history: list[str]) -> str:
    today = now.strftime("%Y-%m-%d")
    total = sum(v for v in counts.values() if isinstance(v, int))
    lines = [
        f"# 会社全体の活動集計 {today}",
        "",
        f"- 日付: {today} (JST)",
        f"- 最終更新時刻: {now.strftime('%Y-%m-%d %H:%M')} JST",
        "- 生成: company_activity_aggregate.py（決定論的・LLMなし, T1207-0915 offload (2)）",
        f"- 集計範囲: {OWNER}/{{{','.join(REPOS)}}} の当日コミット（GitHub REST commits API）、"
        f"team/ACTIVITY.md 当日行、team/TEAM-BOARD.md 最新",
        "- 実績の定義: GitHub に着地した完了物のみ。「作業中」「着手」の申告は含めない。",
        f"- 当日コミット実測: 合計 **{total if counts else 'UNMEASURED'}件**"
        + ("" if all(isinstance(v, int) for v in counts.values()) else "（一部 repo 取得失敗）"),
        "",
        "## 当日コミット（repo 別・GitHub API）",
        "",
        "| repo | commits today |",
        "|---|---:|",
    ]
    for repo in REPOS:
        v = counts.get(repo)
        lines.append(f"| {OWNER}/{repo} | {v if v is not None else 'UNMEASURED'} |")
    lines += [
        "",
        "## ACTIVITY.md 当日行",
        "",
        f"{act_lines}行（{today} を含む行）",
        "",
        "## TEAM-BOARD 最新",
        "",
        f"{board}",
        "",
        "## 版の履歴（決定論的・分単位で冪等）",
        "",
    ]
    lines += history if history else ["（初回）"]
    lines.append("")
    return "\n".join(lines)


def put_and_verify(tok: str, rel: str, content: str, message: str) -> tuple[bool, str]:
    """PUT `rel` to anicca-ops main, GET it back, verify the body matches. Returns (ok, note)."""
    url = f"{API}/repos/{OWNER}/anicca-ops/contents/{urllib.parse.quote(rel)}"
    sha = None
    try:
        info = gh_get(url + "?ref=main", tok)
        sha = info.get("sha")
        existing = base64.b64decode(info.get("content", "")).decode("utf-8", "replace")
        if existing == content:
            return True, "NO_CHANGE (already on main, no duplicate commit)"
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return False, f"GET existing failed {e.code}"
    body = {"message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode(),
            "branch": "main"}
    if sha:
        body["sha"] = sha
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
         "User-Agent": "anicca-company-activity-aggregate", "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="PUT", headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.load(r)
            commit_sha = res.get("commit", {}).get("sha", "")
    except urllib.error.HTTPError as e:
        brief = e.read().decode()[:300].replace(tok, "***")
        return False, f"PUT failed {e.code} {brief}"
    # Read back and verify byte-for-byte.
    try:
        info = gh_get(url + "?ref=main", tok)
        got = base64.b64decode(info.get("content", "")).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return False, f"read-back GET failed {e.code}"
    if got != content:
        return False, "read-back MISMATCH"
    ours = hashlib.sha256(content.encode()).hexdigest()[:12]
    return True, f"commit={commit_sha[:10]} read-back=MATCH sha256={ours}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", action="store_true", help="PUT + read-back to anicca-ops main")
    ap.add_argument("--dry-run", action="store_true", help="counts only, write nothing")
    ap.add_argument("--out", default="", help="write the brief locally to this path")
    a = ap.parse_args()

    if not (TEAM / "ACTIVITY.md").exists():
        print(f"ERROR: not in anicca-ops repo root? {TEAM}/ACTIVITY.md missing", file=sys.stderr)
        return 3

    now = now_jst()
    today = now.strftime("%Y-%m-%d")
    since = datetime(now.year, now.month, now.day, 0, 0, tzinfo=JST).astimezone(timezone.utc)
    since_iso = since.strftime("%Y-%m-%dT%H:%M:%SZ")

    tok = token()
    if not tok:
        print("ERROR: no GitHub token (GITHUB_TOKEN/GH_TOKEN, or run `gh auth login`)",
              file=sys.stderr)
        return 2

    counts: dict[str, int | None] = {}
    for repo in REPOS:
        counts[repo] = count_commits_since(repo, since_iso, tok)
    act_lines = activity_lines_today(today)
    board = board_summary()

    total = sum(v for v in counts.values() if isinstance(v, int))
    print(f"company_activity_aggregate {now.isoformat(timespec='seconds')} "
          f"commits_total={total} activity_lines={act_lines} "
          f"repos={ {r: counts[r] for r in REPOS} } dry={a.dry_run}")

    if a.dry_run:
        print("DRY: no write")
        return 0

    rel = BRIEF_REL.format(date=today)
    # Per-minute history line (idempotent within a minute).
    minute = now.strftime("%H:%M")
    history_line = (f"- {minute} JST 版: commits={total} "
                    f"({', '.join(f'{r}={counts[r]}' for r in REPOS)}), "
                    f"ACTIVITY={act_lines}行")
    # Preserve prior history lines from the file already on main, if any.
    history: list[str] = []
    try:
        info = gh_get(f"{API}/repos/{OWNER}/anicca-ops/contents/{urllib.parse.quote(rel)}?ref=main", tok)
        prev = base64.b64decode(info.get("content", "")).decode("utf-8", "replace")
        if "## 版の履歴" in prev:
            tail = prev.split("## 版の履歴", 1)[1]
            history = [ln for ln in tail.splitlines()
                       if ln.startswith("- ") and "JST 版:" in ln]
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"WARN history read {e.code}", file=sys.stderr)
    if not any(h.startswith(f"- {minute} JST 版:") for h in history):
        history.append(history_line)

    brief = build_brief(now, counts, act_lines, board, history)

    if a.out:
        Path(a.out).write_text(brief, encoding="utf-8")
        print(f"wrote {a.out}")

    if not a.publish:
        if not a.out:
            print("(no --publish/--out: brief built but not written)")
        return 0

    ok, note = put_and_verify(tok, rel, brief,
                              f"company-activity {today} {minute} (deterministic, no LLM)")
    print(f"publish {'OK' if ok else 'FAILED'}: {note} -> {rel}")
    return 0 if ok else 4


if __name__ == "__main__":
    sys.exit(main())
