#!/usr/bin/env python3
"""delegation_coverage.py — share of open work that is truly in progress.

A task counts as real in-progress only if it is claimed ([~]) AND has fresh
proof of activity (an ACTIVITY line naming the task id, or a claim timestamp,
within FRESH_MIN minutes). A claimed box with no recent proof is stale, not
progress. An unclaimed [ ] line whose task id has fresh ACTIVITY proof counts
as in_progress_real too: work is demonstrably live and the claim line has not
landed yet (coverage-metric finding, 2026-12-04 20:5x JST). An unclaimed [ ]
line is queued.

Timestamp convention: the team hedges minutes in shared files ("20:4x JST").
The parser reads "MMx" as the decade midpoint (MM5, +/-5 min) instead of
dropping the line, which made every hedged stamp invisible to the metric.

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
# Task ids use a 4-digit date code (T1203-...) or, since 2026-12-11, a 6-digit
# one (T261211-...). The old `T\d{4}-` silently missed every 6-digit id, so a
# box-loop task was invisible to every metric built on it.
TASK_ID_RE = re.compile(r"\b(T\d{4,6}-[0-9A-Z][0-9A-Za-z-]*)\b")
LINE_RE = re.compile(r"^-\s+\[([ xX~!])\]\s+(.*)$")
# A task or heading a writer emitted as one string with a literal two-character
# "\n" instead of a real line break. Every inbox reader anchors ^ at a real line
# start, so such a task is invisible to iter_open_tasks, pick(), claim_task(),
# count_open_tasks and this metric (measured 2026-12-07: 13 open tasks across 4
# live inboxes hidden behind a literal "\n"; the earlier HACKATHON-FILTER skip
# could not land because its target line was one of them). Split only where the
# escape precedes a checkbox or a heading, so a literal "\n" inside prose or a
# shell snippet stays literal.
ESCAPED_LINE_BREAK_RE = re.compile(r"(?:\\n)+(?=[ \t]*(?:[-*]\s+\[[ xX~!w-]\]|#{1,6}\s))")


def normalize_inbox_text(text: str) -> str:
    """Turn a literal "\\n" before a task/heading boundary into a real line break.

    Idempotent and lossless: no character is dropped, the boundary the writer
    already meant becomes real. Prose and code literals are left intact.
    """
    return ESCAPED_LINE_BREAK_RE.sub("\n", text)


ACT_RE = re.compile(
    r"^-?\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d[x\d])\s+JST\s+\|\s+([^|]+)\|\s+(\w+)\s+\|\s+(.*)$"
)
CLAIM_TS_RE = re.compile(r"CLAIMED\s+\S+\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d[x\d])\s+JST")
SUPERSEDED_RE = re.compile(r"\*\*SUPERSEDED\b")
# A line explicitly re-labelled by delegation_reconcile --unown-dead. It must
# count as unowned even if the reason text or body names some other @handle.
UNOWNED_MARK_RE = re.compile(r"—\s*UNOWNED:")
LIVE_INBOXES = (
    "command-code.md", "codex.md", "x-operator.md", "gemini.md",
    "opencode.md", "applications.md", "fucker.md", "muse.md",
    "fo.md", "grok-sanbo.md",  # coverage-metric finding 2026-12-04 20:5x JST: these two live inboxes were never scanned
)


def root_from(here: Path | None = None) -> Path:
    start = here or Path(__file__).resolve()
    for p in [start.parent.parent.parent, Path.cwd()]:
        if (p / "team" / "inbox").is_dir():
            return p
    return Path.cwd()


STAMP_RE = re.compile(r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d)(x|\d)(?=\s+JST|\s*$)")


def stamp_text(s: str) -> str | None:
    """First JST timestamp on the line; a hedged minute ("20:4x") -> midpoint "20:45".

    Accepts both a full line ("… 20:4x JST …") and an already-captured bare
    timestamp ("2026-12-06 10:27" or "2026-12-06 10:2x") — ACT_RE and
    CLAIM_TS_RE capture the stamp *without* the trailing "JST", so requiring
    " JST" here silently turned every claim/ACTIVITY proof into None
    (T1206-1030-COVERAGE-CLAIM).
    """
    m = STAMP_RE.search(s)
    if not m:
        return None
    return m.group(1) + ("5" if m.group(2) == "x" else m.group(2))


def parse_ts(s: str) -> dt.datetime | None:
    s = s.strip()
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d)x", s)
    if m:  # hedged minute ("20:4x") -> decade midpoint, +/-5 min
        try:
            return dt.datetime.strptime(
                f"{m.group(1)} {m.group(2)}:{m.group(3)}5", "%Y-%m-%d %H:%M"
            ).replace(tzinfo=JST)
        except ValueError:
            return None
    try:
        return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    except ValueError:
        return None


def load_activity_times(text: str) -> dict[str, dt.datetime]:
    """Latest ACTIVITY timestamp per task id (any status counts as proof)."""
    latest: dict[str, dt.datetime] = {}
    for raw in text.splitlines():
        m = ACT_RE.match(raw)
        if not m:
            # looser: any line with a JST stamp and a task id
            st = stamp_text(raw)
            tid = TASK_ID_RE.search(raw)
            if st and tid:
                ts = parse_ts(st)
                if ts:
                    prev = latest.get(tid.group(1))
                    if prev is None or ts > prev:
                        latest[tid.group(1)] = ts
            continue
        ts = parse_ts(stamp_text(m.group(1)) or "")
        if not ts:
            continue
        for tid in TASK_ID_RE.findall(m.group(4) + " " + m.group(2)):
            prev = latest.get(tid)
            if prev is None or ts > prev:
                latest[tid] = ts
    return latest


BOX_LOOP_ACTOR_RE = re.compile(r"\(box loop\)", re.I)


def box_loop_starts(text: str) -> dict[str, dt.datetime]:
    """Latest START timestamp per task id written by a `(box loop)` actor.

    T261211-1835: the box loop STARTed/DONE a task every ~10 min, yet
    in_progress_real stayed 0. Counting the loop's own START within FRESH_MIN as
    in-progress makes the metric follow the loop even before/without the inbox
    claim line landing.
    """
    out: dict[str, dt.datetime] = {}
    for raw in text.splitlines():
        m = ACT_RE.match(raw)
        if not m or not BOX_LOOP_ACTOR_RE.search(m.group(2)):
            continue
        if m.group(3).strip().upper() != "START":
            continue
        ts = parse_ts(stamp_text(m.group(1)) or "")
        if not ts:
            continue
        for tid in TASK_ID_RE.findall(m.group(4)):
            if tid not in out or ts > out[tid]:
                out[tid] = ts
    return out


def load_done_times(text: str) -> dict[str, dt.datetime]:
    """Latest DONE timestamp per task id (used to release a finished stale claim)."""
    latest: dict[str, dt.datetime] = {}
    for raw in text.splitlines():
        m = ACT_RE.match(raw)
        if not m or m.group(3).strip().upper() != "DONE":
            continue
        ts = parse_ts(stamp_text(m.group(1)) or "")
        if not ts:
            continue
        for tid in TASK_ID_RE.findall(m.group(4) + " " + m.group(2)):
            if tid not in latest or ts > latest[tid]:
                latest[tid] = ts
    return latest


def iter_open_tasks(inbox_text: str, worker: str) -> list[dict]:
    out = []
    for raw in normalize_inbox_text(inbox_text).splitlines():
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
        claim_ts = parse_ts(stamp_text(claim.group(1)) or "") if claim else None
        out.append({
            "id": tid,
            "worker": worker,
            "status": "claimed" if mark == "~" else "unclaimed",
            "claim_ts": claim_ts,
            "has_owner_handle": bool(re.search(r"@[\w-]+", body))
            and not UNOWNED_MARK_RE.search(body),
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
    if task["id"] and proof and proof >= fresh_cut:
        # Unclaimed but provably live: the ACTIVITY line names the id inside the
        # fresh window, so work is real and the claim line has not landed yet.
        return "in_progress_real"
    if not task["has_owner_handle"]:
        return "unowned"
    return "queued_unclaimed"


_RANK = {"in_progress_real": 0, "stale_claimed": 1, "queued_unclaimed": 2, "unowned": 3}


def closed_ids_in(text: str) -> set[str]:
    out = set()
    for raw in normalize_inbox_text(text).splitlines():
        m = LINE_RE.match(raw)
        if m and m.group(1) in "xX":
            tid = TASK_ID_RE.search(m.group(2))
            if tid:
                out.add(tid.group(1))
    return out


# A line marked with a `[-]` checkbox (the "OBSOLETE" form writers reach for) is
# not parsed by LINE_RE, so its id was invisible to closed_ids_in too.
OBSOLETE_LINE_RE = re.compile(r"^-\s+\[-\]\s+(.*)$")


def retired_ids_in(text: str) -> set[str]:
    """Task ids the team has explicitly retired, from ANY disposition mark.

    closed_ids_in() only recognised [x]/[X]. But iter_open_tasks also skips a
    `[!]` parked line and any line carrying `**SUPERSEDED**`, and a writer may
    park/obsolete a task with `[-]`. When such a line was the *only* retired
    copy, a requeued `[ ]` twin in another inbox kept reading as
    queued_unclaimed forever — so a prune that edited one copy never moved the
    metric (gemini T261212-0035-BACKLOG-PRUNE reported 319→302 while the live
    count stayed 319; the retired ids were re-counted from their twins). A task
    retired in one inbox is not open work anywhere. Coverage-metric finding
    2026-12-12 (T261212-0230-COVERAGE-REAL-PRUNE).
    """
    out: set[str] = set()
    for raw in normalize_inbox_text(text).splitlines():
        m = LINE_RE.match(raw)
        if m:
            mark, body = m.group(1), m.group(2)
            if mark in "xX!" or (mark in " ~" and SUPERSEDED_RE.search(body)):
                tid = TASK_ID_RE.search(body)
                if tid:
                    out.add(tid.group(1))
            continue
        m2 = OBSOLETE_LINE_RE.match(raw)
        if m2:
            tid = TASK_ID_RE.search(m2.group(1))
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
    act_text = ""
    act = root / "team" / "ACTIVITY.md"
    if act.exists():
        act_text = act.read_text()
        activity = load_activity_times(act_text)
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
                       for line in normalize_inbox_text(text).splitlines())
        rows.extend(iter_open_tasks(text, worker))
        closed |= closed_ids_in(text) | retired_ids_in(text)
    # A fresh `(box loop)` START is in-progress proof even when its claim line has
    # not landed (or the claimed id is unseen in any inbox). Count it.
    known_ids = {t["id"] for t in rows if t["id"]}
    for tid, ts in box_loop_starts(act_text).items():
        if tid in known_ids or tid in closed:
            continue
        if now - ts <= dt.timedelta(minutes=FRESH_MIN):
            rows.append({"id": tid, "worker": "box-loop", "status": "claimed",
                         "claim_ts": ts, "has_owner_handle": True, "box_loop": True})
            known_ids.add(tid)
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


def release_stale_claims(root: Path, now: dt.datetime, ids: set[str] | None = None,
                         *, min_age_h: int = 24) -> list[str]:
    """Retire a `[~]` claim whose task already has a DONE in ACTIVITY after the claim.

    Status-only, idempotent, never deletes a line: `[~]` -> `[x]` plus a dated
    RELEASED note naming the DONE evidence. A claim with no later DONE (real
    in-progress or genuinely stuck work) is left untouched, so the gate is not
    weakened. `ids` scopes the release to the named task ids.
    """
    act = root / "team" / "ACTIVITY.md"
    if not act.exists():
        return []
    done = load_done_times(act.read_text(encoding="utf-8", errors="replace"))
    written: list[str] = []
    for name in LIVE_INBOXES:
        path = root / "team" / "inbox" / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        out_lines: list[str] = []
        changed = False
        for raw in text.splitlines():
            m = LINE_RE.match(raw)
            if m and m.group(1) == "~":
                tid_m = TASK_ID_RE.search(m.group(2))
                claim = CLAIM_TS_RE.search(m.group(2))
                tid = tid_m.group(1) if tid_m else None
                if tid and claim and (ids is None or tid in ids):
                    claim_ts = parse_ts(stamp_text(claim.group(1)) or "")
                    done_ts = done.get(tid)
                    if (claim_ts and done_ts and done_ts >= claim_ts
                            and now - claim_ts >= dt.timedelta(hours=min_age_h)):
                        note = (f" — RELEASED {now.strftime('%Y-%m-%d %H:%M')} JST: "
                                f"stale claim (claimed {claim_ts.strftime('%Y-%m-%d %H:%M')} JST); "
                                f"already DONE {done_ts.strftime('%Y-%m-%d %H:%M')} JST in team/ACTIVITY.md")
                        out_lines.append(re.sub(r"^-\s+\[~\]", "- [x]", raw) + note)
                        written.append(f"{name}: {tid} released")
                        changed = True
                        continue
            out_lines.append(raw)
        if changed:
            path.write_text("\n".join(out_lines) + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--release-stale", default="",
                    help="retire a stale [~] claim for this TASK_ID whose task already has a DONE in ACTIVITY")
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else root_from()
    if args.release_stale:
        written = release_stale_claims(root, dt.datetime.now(JST), {args.release_stale})
        for w in written:
            print(f"RELEASED {w}")
        if not written:
            print(f"no stale finished claim found for {args.release_stale}")
        return 0
    d = compute(root)
    text = json.dumps(d, ensure_ascii=False, indent=2)
    out = Path(args.out) if args.out else root / "team" / "benchmark" / "delegation-coverage.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
