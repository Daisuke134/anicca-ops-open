#!/usr/bin/env python3
"""delegation_coverage.py — share of open work that is truly in progress.

A task counts as real in-progress only if it is claimed ([~]) AND has fresh
proof of activity (an ACTIVITY line naming the task id, or a claim timestamp,
within FRESH_MIN minutes). A claimed box with no recent proof is stale, not
progress. An unclaimed [ ] line is queued.

This follows Linear (move to started, set a delegate, session stale after
30 min without activity) and Factory/Anthropic/Cursor (verify artifacts and
heartbeats, not self-reports). It is not a classic Kanban "raise WIP without
limit" score: stacking many [~] on one worker with silent claims lowers the
score.

Usage:
  python3 team/scripts/delegation_coverage.py
  python3 team/scripts/delegation_coverage.py --out team/benchmark/delegation-coverage.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

JST = dt.timezone(dt.timedelta(hours=9))
FRESH_MIN = 30
TASK_ID_RE = re.compile(r"\b(T\d{4}-[0-9A-Z][0-9A-Za-z-]*)\b")
LINE_RE = re.compile(r"^-\s+\[([ xX~!])\]\s+(.*)$")
ACT_RE = re.compile(
    r"^-?\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+JST\s+\|\s+([^|]+)\|\s+(\w+)\s+\|\s+(.*)$"
)
CLAIM_TS_RE = re.compile(r"CLAIMED\s+\S+\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+JST")
SUPERSEDED_RE = re.compile(r"\*\*SUPERSEDED\b")
LIVE_INBOXES = (
    "command-code.md", "codex.md", "x-operator.md", "gemini.md",
    "opencode.md", "applications.md", "fucker.md", "muse.md",
)


def root_from(here: Path | None = None) -> Path:
    start = here or Path(__file__).resolve()
    for p in [start.parent.parent.parent, Path.cwd()]:
        if (p / "team" / "inbox").is_dir():
            return p
    return Path.cwd()


def parse_ts(s: str) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    except ValueError:
        return None


def load_activity_times(text: str) -> dict[str, dt.datetime]:
    """Latest ACTIVITY timestamp per task id (any status counts as proof)."""
    latest: dict[str, dt.datetime] = {}
    for raw in text.splitlines():
        m = ACT_RE.match(raw)
        if not m:
            # looser: any line with a JST stamp and a task id
            tm = re.search(r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+JST", raw)
            tid = TASK_ID_RE.search(raw)
            if tm and tid:
                ts = parse_ts(tm.group(1))
                if ts:
                    prev = latest.get(tid.group(1))
                    if prev is None or ts > prev:
                        latest[tid.group(1)] = ts
            continue
        ts = parse_ts(m.group(1))
        if not ts:
            continue
        for tid in TASK_ID_RE.findall(m.group(4) + " " + m.group(2)):
            prev = latest.get(tid)
            if prev is None or ts > prev:
                latest[tid] = ts
    return latest


def iter_open_tasks(inbox_text: str, worker: str) -> list[dict]:
    out = []
    for raw in inbox_text.splitlines():
        m = LINE_RE.match(raw)
        if not m:
            continue
        mark, body = m.group(1), m.group(2)
        if mark in "xX!":
            continue
        if SUPERSEDED_RE.search(body):
            continue  # explicitly retired line (metric honesty, 報連相 2026-12-01 18:3x)
        tid_m = TASK_ID_RE.search(body)
        tid = tid_m.group(1) if tid_m else None
        claim = CLAIM_TS_RE.search(body)
        claim_ts = parse_ts(claim.group(1)) if claim else None
        out.append({
            "id": tid,
            "worker": worker,
            "status": "claimed" if mark == "~" else "unclaimed",
            "claim_ts": claim_ts,
            "has_owner_handle": bool(re.search(r"@[\w-]+", body)),
        })
    return out


def classify(task: dict, activity: dict[str, dt.datetime], now: dt.datetime) -> str:
    fresh_cut = now - dt.timedelta(minutes=FRESH_MIN)
    proof = None
    if task["id"]:
        proof = activity.get(task["id"])
    if task["claim_ts"] and (proof is None or task["claim_ts"] > proof):
        proof = task["claim_ts"]
    task["last_proof"] = proof.strftime("%Y-%m-%d %H:%M") if proof else None
    if task["status"] == "claimed":
        if proof and proof >= fresh_cut:
            return "in_progress_real"
        return "stale_claimed"
    if not task["has_owner_handle"]:
        return "unowned"
    return "queued_unclaimed"


_RANK = {"in_progress_real": 0, "stale_claimed": 1, "queued_unclaimed": 2, "unowned": 3}


def closed_ids_in(text: str) -> set[str]:
    out = set()
    for raw in text.splitlines():
        m = LINE_RE.match(raw)
        if m and m.group(1) in "xX":
            tid = TASK_ID_RE.search(m.group(2))
            if tid:
                out.add(tid.group(1))
    return out


def dedupe(rows: list[dict], closed: set[str]) -> list[dict]:
    """One row per task id: a requeue copies the same id into a 2nd inbox
    (e.g. codex cooldown -> command-code), and an id done ([x]) in one inbox
    is not open work in another. Rows without an id are kept as-is."""
    best: dict[str, dict] = {}
    out = []
    for t in rows:
        tid = t["id"]
        if not tid:
            out.append(t)
            continue
        if tid in closed:
            continue
        cur = best.get(tid)
        if cur is None or _RANK[t["bucket"]] < _RANK[cur["bucket"]]:
            best[tid] = t
    return out + list(best.values())


def compute(root: Path, now: dt.datetime | None = None, *, inbox_texts: dict[str, str] | None = None) -> dict:
    now = now or dt.datetime.now(JST)
    activity = {}
    act = root / "team" / "ACTIVITY.md"
    if act.exists():
        activity = load_activity_times(act.read_text())
    rows = []
    closed: set[str] = set()
    waiting = 0
    for name in LIVE_INBOXES:
        if inbox_texts is None:
            path = root / "team" / "inbox" / name
            if not path.exists():
                continue
            text = path.read_text()
        else:
            text = inbox_texts.get(name, "")
        worker = name[:-3]
        waiting += sum(line.startswith("- [!] ") and " — WAIT command-code until " in line
                       for line in text.splitlines())
        rows.extend(iter_open_tasks(text, worker))
        closed |= closed_ids_in(text)
    raw_n = len(rows)
    for t in rows:
        t["bucket"] = classify(t, activity, now)
    rows = dedupe(rows, closed)
    buckets = {k: [] for k in ("in_progress_real", "stale_claimed", "queued_unclaimed", "unowned")}
    for t in rows:
        buckets[t["bucket"]].append(t)
    open_n = sum(len(v) for v in buckets.values())
    real_n = len(buckets["in_progress_real"])
    coverage = (real_n / open_n) if open_n else 1.0
    # Stale claims are worse than honest unclaimed (they look like progress).
    stale_penalty = 0.5 * len(buckets["stale_claimed"]) / open_n if open_n else 0.0
    score = max(0.0, 100.0 * (coverage - stale_penalty))
    def brief(items: list[dict], n: int = 8) -> list[dict]:
        return [{"id": t["id"], "worker": t["worker"], "last_proof": t.get("last_proof")} for t in items[:n]]
    return {
        "schema": "anicca-delegation-coverage/v1",
        "generated_at": now.isoformat(timespec="seconds"),
        "fresh_minutes": FRESH_MIN,
        "open_tasks": open_n,
        "open_lines_raw": raw_n,
        "in_progress_real": real_n,
        "stale_claimed": len(buckets["stale_claimed"]),
        "queued_unclaimed": len(buckets["queued_unclaimed"]),
        "unowned": len(buckets["unowned"]),
        "waiting": waiting,
        "coverage": round(coverage, 4),
        "score": round(score, 1),
        "target": "every open task has a claimed owner and proof of activity within 30 minutes (Linear stale window); fan out leftovers to a free live worker rather than stacking silent claims",
        "formula": "100 * (in_progress_real/open - 0.5*stale_claimed/open)",
        "sources": [
            "https://linear.app/developers/agent-best-practices",
            "https://factory.com/articles/long-running-coding-agent-control",
            "https://www.anthropic.com/research/building-effective-agents",
            "https://cursor.com/docs/cloud-agent/capabilities",
        ],
        "samples": {k: brief(v) for k, v in buckets.items()},
    }


def as_score_metric(d: dict) -> dict:
    return {
        "value": (
            f"{d['in_progress_real']}/{d['open_tasks']} open tasks have a claimed owner "
            f"and proof within {d['fresh_minutes']} min; "
            f"stale_claimed={d['stale_claimed']} queued={d['queued_unclaimed']} unowned={d['unowned']}"
        ),
        "score": d["score"],
        "coverage": d["coverage"],
        "open_tasks": d["open_tasks"],
        "in_progress_real": d["in_progress_real"],
        "stale_claimed": d["stale_claimed"],
        "queued_unclaimed": d["queued_unclaimed"],
        "unowned": d["unowned"],
        "target": d["target"],
        "formula": d["formula"],
        "benchmark": "Linear agent started+delegate + 30-min stale window; Factory/Anthropic/Cursor artifact+heartbeat, not self-report",
        "source": d["sources"] + ["team/scripts/delegation_coverage.py"],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    ap.add_argument("--root", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else root_from()
    d = compute(root)
    text = json.dumps(d, ensure_ascii=False, indent=2)
    out = Path(args.out) if args.out else root / "team" / "benchmark" / "delegation-coverage.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
