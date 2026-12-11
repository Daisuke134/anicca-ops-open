#!/usr/bin/env python3
"""proactive_pick.py — a worker finds its own next task (RULE PROACTIVE-LOOP, 成田さん t4490u).

When a worker's inbox has no open task it can take, it must not idle. This picks the
highest-value play for the worker's lane:
  1. lane metrics come from team/config/proactive-lanes.json
  2. each metric's value = weight x (100 - score) from team/benchmark/latest.json
     (company_score.py, BENCHMARK.md), so the weakest weighted metric goes first
  3. plays already CLAIMed/DONE in team/ACTIVITY.md within dedupe_hours, or open/claimed in
     any team/inbox/*.md, are skipped (1 task, 1 owner)

Usage:
  proactive_pick.py --worker gemini|opencode|command-code|muse [--json]       # print the pick, no writes
  proactive_pick.py --worker muse --claim [--push]   # append [~] inbox line + ACTIVITY CLAIM (+commit/push)
  proactive_pick.py --worker muse --done T1129-2245-MU-PRO --proof "<url or sha>" [--push]
Used by agent_loop_support.next_backlog_item (box CLI workers) and proactive_loop.sh (Muse VM).
Never reads or prints secrets.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parents[2]
TAG_RE = re.compile(r"PRO:([a-z_]+)/([a-z0-9-]+)")
ACT_TS_RE = re.compile(r"^-?\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) JST")
DONE_TS_RE = re.compile(r"\bDONE\b[^\n]*?(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\b")
FAIL_TS_RE = re.compile(r"\(fail\b[^)\n]*?(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\b")
INBOX_TS_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\b")
OPEN_OR_CLAIMED = re.compile(r"^\s*[-*]\s+\[[ ~]\]")
DONE_LINE = re.compile(r"^\s*[-*]\s+\[[xX]\]")
FAIL_LINE = re.compile(r"^\s*[-*]\s+\[!\]")
DEFAULT_FAIL_DEDUPE_HOURS = 1.0


def _latest_line_ts(ln: str, preferred_re: re.Pattern[str] | None = None, ref_now: datetime | None = None) -> datetime | None:
    matches = preferred_re.findall(ln) if preferred_re is not None else []
    if not matches:
        matches = INBOX_TS_RE.findall(ln)
    if not matches:
        return None
    upper = (ref_now or now()) + timedelta(minutes=5)
    latest: datetime | None = None
    for raw in matches:
        try:
            dt = datetime.strptime(raw, "%Y-%m-%d %H:%M").replace(tzinfo=JST)
        except ValueError:
            continue
        if dt > upper:
            continue
        if latest is None or dt > latest:
            latest = dt
    return latest


def now() -> datetime:
    return datetime.now(JST)


def lanes(repo: Path) -> dict:
    return json.loads((repo / "team/config/proactive-lanes.json").read_text(encoding="utf-8"))


def metric_rank(repo: Path, metrics: list[str]) -> list[tuple[float, str, dict]]:
    p = repo / "team/benchmark/latest.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    weights = data.get("weights") or {}
    ms = data.get("metrics") or {}
    out = []
    for i, m in enumerate(metrics):
        info = ms.get(m) or {}
        score = info.get("score")
        w = float(weights.get(m, 1))
        gap = w * (100.0 - float(score)) if isinstance(score, (int, float)) else w * 50.0
        out.append((-gap, i, m, info))
    out.sort()
    return [(-g, m, info) for g, _, m, info in out]


def taken_tags(repo: Path, hours: float, fail_hours: float = DEFAULT_FAIL_DEDUPE_HOURS) -> set[tuple[str, str]]:
    taken: set[tuple[str, str]] = set()
    ref_now = now()
    cutoff = ref_now - timedelta(hours=hours)
    fail_cutoff = ref_now - timedelta(hours=min(hours, fail_hours))
    act = repo / "team/ACTIVITY.md"
    if act.is_file():
        for ln in act.read_text(encoding="utf-8", errors="replace").splitlines()[-4000:]:
            tags = TAG_RE.findall(ln)
            if not tags:
                continue
            m = ACT_TS_RE.match(ln)
            if m:
                try:
                    if datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=JST) < cutoff:
                        continue
                except ValueError:
                    pass
            taken.update(tags)
    for p in (repo / "team/inbox").glob("*.md"):
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            tags = TAG_RE.findall(ln)
            if not tags:
                continue
            if OPEN_OR_CLAIMED.match(ln):
                taken.update(tags)
            elif DONE_LINE.match(ln):
                ts = _latest_line_ts(ln, DONE_TS_RE, ref_now)
                if ts is not None and ts >= cutoff:
                    taken.update(tags)
            elif FAIL_LINE.match(ln):
                ts = _latest_line_ts(ln, FAIL_TS_RE, ref_now)
                if ts is not None and ts >= fail_cutoff:
                    taken.update(tags)
    return taken


def pick(repo: Path, worker: str) -> dict | None:
    cfg = lanes(repo)
    w = cfg["workers"].get(worker)
    if not w:
        return None
    dedupe_h = float(cfg.get("dedupe_hours", 24))
    fail_h = float(cfg.get("fail_dedupe_hours", DEFAULT_FAIL_DEDUPE_HOURS))
    taken = taken_tags(repo, dedupe_h, fail_h)
    for gap, metric, info in metric_rank(repo, w["metrics"]):
        for play in w["plays"].get(metric, []):
            key = play.split(":", 1)[0].strip()
            if (metric, key) in taken:
                continue
            tid = f"T{now().strftime('%m%d-%H%M')}-{w['prefix']}-PRO"
            out_dir = {"gemini": "team/gemini/out", "opencode": "team/opencode/out",
                       "command-code": "team/command-code/out", "muse": "team/muse/out"}[worker]
            body = (
                f"@{worker} {tid}: PROACTIVE self-pick PRO:{metric}/{key} — lane: {w['lane']}. "
                f"Why now: benchmark metric `{metric}` is score {info.get('score', '?')}/100 "
                f"(weighted gap {gap:.0f}; value: {str(info.get('value', 'n/a'))[:160]}; target: {str(info.get('target', 'n/a'))[:120]}). "
                f"Strategy stage: STRATEGY.md §4 30-day 'first real customers' (RED ROOM). "
                f"Play: {play.split(':', 1)[1].strip()}. "
                f"Before starting, skim team/ACTIVITY.md (last 24h) and team/inbox/*.md; if the same work is already done or claimed, "
                f"take the next unclaimed concrete step for this metric instead. Ship a real artifact (code, data, file, URL), not a plan. "
                f"Deliverable: {out_dir}/{tid}.md with what changed, files, verification and a Proof line (path, commit SHA, URL or command output). "
                f"Acceptance: deliverable >=200 chars with Proof; the artifact it names exists on main."
            )
            return {"task_id": tid, "tag": f"PRO:{metric}/{key}", "metric": metric, "gap": round(gap, 1),
                    "body": body, "worker": worker}
    return None


def git(repo: Path, *a: str, check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", *a], cwd=repo, text=True, capture_output=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip()[:300])
    return p


def act_line(actor: str, status: str, text: str) -> str:
    return f"- {now().strftime('%Y-%m-%d %H:%M')} JST | {actor} | {status} | {text}\n"


def commit_push(repo: Path, apply, msg: str, author: tuple[str, str]) -> str | None:
    for _ in range(8):
        git(repo, "pull", "-q", "--rebase", "--autostash", "origin", "main", check=False)
        if not apply():
            return None
        git(repo, "add", "team/ACTIVITY.md", "team/inbox")
        if git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
            return git(repo, "rev-parse", "HEAD").stdout.strip()
        git(repo, "-c", f"user.name={author[0]}", "-c", f"user.email={author[1]}", "commit", "-q", "-m", msg)
        if git(repo, "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            return git(repo, "rev-parse", "HEAD").stdout.strip()
        git(repo, "reset", "-q", "--hard", "HEAD~1")
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", required=True)
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--claim", action="store_true")
    ap.add_argument("--done", default=None, help="task id to close")
    ap.add_argument("--proof", default="")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--author", default=None, help="git author name (default: worker name)")
    a = ap.parse_args()
    repo = Path(a.repo)
    actor = f"@{a.worker} (proactive loop)"
    author = (a.author or a.worker.capitalize(), f"{a.worker}-proactive-loop@anicca.local")
    inbox = repo / f"team/inbox/{a.worker}.md"

    if a.done:
        if not a.proof:
            print("--proof is required (URL, commit SHA or path)", file=sys.stderr)
            return 2
        def apply_done():
            lines = inbox.read_text(encoding="utf-8").splitlines()
            hit = False
            for i, ln in enumerate(lines):
                if a.done in ln and re.match(r"^\s*[-*]\s+\[~\]", ln):
                    lines[i] = re.sub(r"\[~\]", "[x]", ln, count=1) + f" — DONE {now().strftime('%Y-%m-%d %H:%M')} JST {a.proof}"
                    hit = True
                    break
            if not hit:
                return False
            inbox.write_text("\n".join(lines) + "\n", encoding="utf-8")
            tag = next(iter(TAG_RE.findall(" ".join(l for l in lines if a.done in l))), None)
            t = f"PRO:{tag[0]}/{tag[1]} " if tag else ""
            with (repo / "team/ACTIVITY.md").open("a", encoding="utf-8") as f:
                f.write(act_line(actor, "DONE", f"{a.done} {t}proof: {a.proof}"))
            return True
        sha = commit_push(repo, apply_done, f"{a.worker}: DONE {a.done} (proactive)", author) if a.push else (apply_done() and "local")
        print(sha or "no claimed line found")
        return 0 if sha else 1

    got = pick(repo, a.worker)
    if not got:
        print("no unclaimed proactive play for this lane (all deduped in the last window)")
        return 3
    if a.claim:
        def apply_claim():
            g = pick(repo, a.worker)  # re-pick on fresh main so a concurrent claim wins
            if not g:
                return False
            got.update(g)
            with inbox.open("a", encoding="utf-8") as f:
                f.write(f"\n- [~] {g['body']} — CLAIMED {a.worker}@proactive {now().strftime('%Y-%m-%d %H:%M')} JST\n")
            with (repo / "team/ACTIVITY.md").open("a", encoding="utf-8") as f:
                f.write(act_line(actor, "CLAIM", f"{g['task_id']} {g['tag']} self-picked (RULE PROACTIVE-LOOP; weighted gap {g['gap']})"))
            return True
        sha = commit_push(repo, apply_claim, f"{a.worker}: CLAIM {got['task_id']} {got['tag']} (proactive)", author) if a.push else (apply_claim() and "local")
        got["commit"] = sha
    print(json.dumps(got, ensure_ascii=False, indent=2) if a.json or a.claim else got["body"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
