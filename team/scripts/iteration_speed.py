#!/usr/bin/env python3
"""iteration_speed.py — how fast work moves from inbox to accepted artifact.

Companion to delegation_coverage.py (are open tasks actually in progress?).
This file measures *speed* with existing winner clocks, not a new invented score:

- Throughput: accepted artifacts / commits per worker-hour (DORA deployment
  frequency, applied to our git + ACTIVITY DONE lines).
  https://dora.dev/guides/dora-metrics/
- Request lead time: median minutes from the first appearance of an inbox
  task line to the first claim (our adaptation of DORA change lead time to
  the inbox pull-queue; start clock is the next 5-minute loop tick, and a
  missed claim at +10 minutes is reassigned — team/runbooks/DELEGATION-BEST-PRACTICE.md;
  Linear first ack is 10 seconds on a human tool, which we already mapped to
  the loop tick).
- Artifact lead time: median minutes from claim to first ACTIVITY DONE
  (Factory/Devin first-artifact window of 30–60 minutes; Linear: small diffs
  and fast feedback).

Heartbeats, claim-only commits, health snapshots and FAIL-only commits are
counted in raw_commits but not in accepted artifacts.

This metric is reported alongside delegation coverage. It is NOT added to
company_score WEIGHTS (no invented composite weight).

Usage:
  python3 team/scripts/iteration_speed.py
  python3 team/scripts/iteration_speed.py --out team/benchmark/iteration-speed.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

JST = dt.timezone(dt.timedelta(hours=9))
TASK_ID_RE = re.compile(r"\b(T\d{4}-[0-9A-Z][0-9A-Za-z-]*)\b")
ACT_RE = re.compile(
    r"^-?\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+JST\s+\|\s+([^|]+)\|\s+(\w[\w /-]*)\s+\|\s+(.*)$"
)
CLAIM_TS_RE = re.compile(r"CLAIMED\s+(\S+)\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+JST")
# Sourced clocks (do not invent tighter or looser targets).
CLAIM_TARGET_MIN = 10  # missed-claim reassign window already in DELEGATION-BEST-PRACTICE
ARTIFACT_TARGET_MIN = 60  # upper bound of Factory/Devin first-artifact window
THROUGHPUT_HOURS = 24
LEAD_LOOKBACK_DAYS = 7

# Commit subjects that are motion, not accepted artifacts.
NON_ACCEPTED_SUBJ = re.compile(
    r"(?i)\b(health snapshot|claim T\d{4}|FAIL T\d{4}|heartbeat|liveness refresh)\b"
)

AUTHOR_MAP = {
    "command-code (box loop)": "command-code",
    "commandcode (box loop)": "command-code",
    "codex (box loop)": "codex",
    "gemini (box loop)": "gemini",
    "opencode (box loop)": "opencode",
    "grok bot 参謀": "sanbo",
    "参謀": "sanbo",
    "sanbo": "sanbo",
    "x operator": "x-operator",
    "x-operator": "x-operator",
    "fucker": "fucker",
    "pickle": "pickle",
    "fo (anicca)": "fo",
    "applications": "applications",
    "muse": "muse",
    "anicca marketer": "anicca-marketer",
    "devin-worker": "devin",
    "devin": "devin",
    "pally": "pally",
    "chatgpt": "chatgpt",
    "q": "q",
    "grok": "grok",
}

ACTOR_MAP = {
    "参謀": "sanbo",
    "@参謀": "sanbo",
    "@sanbo": "sanbo",
    "@sanbou": "sanbo",
    "sanbo": "sanbo",
    "@command-code": "command-code",
    "command-code": "command-code",
    "commandcode": "command-code",
    "@codex": "codex",
    "codex": "codex",
    "@gemini": "gemini",
    "gemini": "gemini",
    "@opencode": "opencode",
    "opencode": "opencode",
    "@x-operator": "x-operator",
    "x-operator": "x-operator",
    "x operator": "x-operator",
    "@pickle": "pickle",
    "pickle": "pickle",
    "@fucker": "fucker",
    "fucker": "fucker",
    "@fo": "fo",
    "fo (anicca)": "fo",
    "fo": "fo",
    "@applications": "applications",
    "applications": "applications",
    "@muse": "muse",
    "muse": "muse",
    "@devin": "devin",
    "devin": "devin",
    "@pally": "pally",
    "pally": "pally",
    "@chatgpt": "chatgpt",
    "chatgpt": "chatgpt",
    "@anicca-marketer": "anicca-marketer",
    "anicca marketer": "anicca-marketer",
    "@q": "q",
    "q": "q",
}


def root_from(here: Path | None = None) -> Path:
    start = here or Path(__file__).resolve()
    for p in [start.parent.parent.parent, Path.cwd()]:
        if (p / "team" / "inbox").is_dir() and (p / ".git").exists():
            return p
        if (p / "team" / "inbox").is_dir() and (p / ".git").is_file():
            return p
    return Path.cwd()


def parse_ts(s: str) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    except ValueError:
        return None


def parse_iso(s: str) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=JST)
        return t.astimezone(JST)
    except ValueError:
        return None


def norm_worker(raw: str) -> str:
    s = raw.strip()
    key = re.sub(r"\s+", " ", s).lower()
    key = re.sub(r"\s*\(.*loop.*\)$", "", key).strip()
    if key in AUTHOR_MAP:
        return AUTHOR_MAP[key]
    if s in ACTOR_MAP:
        return ACTOR_MAP[s]
    if key in ACTOR_MAP:
        return ACTOR_MAP[key]
    # "command-code (box loop)" already handled; try prefix
    for prefix, name in (
        ("commandcode", "command-code"),
        ("command-code", "command-code"),
        ("codex", "codex"),
        ("gemini", "gemini"),
        ("opencode", "opencode"),
        ("x-operator", "x-operator"),
        ("x operator", "x-operator"),
        ("pickle", "pickle"),
        ("fucker", "fucker"),
        ("applications", "applications"),
        ("anicca marketer", "anicca-marketer"),
        ("devin", "devin"),
        ("muse", "muse"),
        ("pally", "pally"),
        ("chatgpt", "chatgpt"),
        ("grok bot", "sanbo"),
    ):
        if key.startswith(prefix):
            return name
    return re.sub(r"[^a-z0-9-]+", "-", key).strip("-") or "other"


def is_accepted_subject(subject: str) -> bool:
    if NON_ACCEPTED_SUBJ.search(subject or ""):
        return False
    return True


def load_activity(text: str) -> list[dict]:
    rows = []
    for raw in text.splitlines():
        m = ACT_RE.match(raw)
        if not m:
            continue
        ts = parse_ts(m.group(1))
        if not ts:
            continue
        actor = norm_worker(m.group(2))
        status = m.group(3).strip().upper()
        body = m.group(4)
        ids = TASK_ID_RE.findall(body)
        rows.append({"ts": ts, "worker": actor, "status": status, "ids": ids, "body": body})
    return rows


def git_log_commits(root: Path, since: dt.datetime) -> list[dict]:
    since_s = since.astimezone(JST).strftime("%Y-%m-%d %H:%M:%S %z")
    try:
        out = subprocess.check_output(
            ["git", "log", f"--since={since_s}", "--pretty=format:%H\t%aI\t%an\t%s"],
            cwd=root,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    rows = []
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t", 3)
        if len(parts) < 4:
            continue
        sha, iso, author, subject = parts
        ts = parse_iso(iso)
        if not ts:
            continue
        rows.append({
            "sha": sha,
            "ts": ts,
            "worker": norm_worker(author),
            "subject": subject,
            "accepted": is_accepted_subject(subject),
            "ids": TASK_ID_RE.findall(subject),
        })
    return rows


def first_seen_and_claims_from_git(root: Path, since: dt.datetime) -> tuple[dict, dict]:
    """First inbox appearance and first CLAIMED timestamp per task id, from git diffs."""
    since_s = since.astimezone(JST).strftime("%Y-%m-%d %H:%M:%S %z")
    try:
        out = subprocess.check_output(
            [
                "git", "log", f"--since={since_s}", "-p", "-U0",
                "--pretty=format:COMMIT %aI",
                "--", "team/inbox",
            ],
            cwd=root,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}, {}
    first_seen: dict[str, dt.datetime] = {}
    first_claim: dict[str, dt.datetime] = {}
    current: dt.datetime | None = None
    for line in out.splitlines():
        if line.startswith("COMMIT "):
            current = parse_iso(line[len("COMMIT "):].strip())
            continue
        if current is None or not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        ids = TASK_ID_RE.findall(body)
        if not ids:
            continue
        claim = CLAIM_TS_RE.search(body)
        claim_ts = parse_ts(claim.group(2)) if claim else None
        for tid in ids:
            if tid not in first_seen or current < first_seen[tid]:
                first_seen[tid] = current
            if claim_ts and (tid not in first_claim or claim_ts < first_claim[tid]):
                first_claim[tid] = claim_ts
    return first_seen, first_claim


def claims_from_inboxes(root: Path) -> dict[str, dt.datetime]:
    out: dict[str, dt.datetime] = {}
    inbox = root / "team" / "inbox"
    if not inbox.is_dir():
        return out
    for p in inbox.glob("*.md"):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in text.splitlines():
            ids = TASK_ID_RE.findall(raw)
            claim = CLAIM_TS_RE.search(raw)
            if not ids or not claim:
                continue
            ts = parse_ts(claim.group(2))
            if not ts:
                continue
            for tid in ids:
                if tid not in out or ts < out[tid]:
                    out[tid] = ts
    return out


def median(xs: list[float]) -> float | None:
    if not xs:
        return None
    return float(statistics.median(xs))


def compute(
    root: Path,
    now: dt.datetime | None = None,
    activity_text: str | None = None,
    commits: list[dict] | None = None,
    first_seen: dict[str, dt.datetime] | None = None,
    claims: dict[str, dt.datetime] | None = None,
) -> dict:
    now = now or dt.datetime.now(JST)
    since_tp = now - dt.timedelta(hours=THROUGHPUT_HOURS)
    since_lead = now - dt.timedelta(days=LEAD_LOOKBACK_DAYS)

    if activity_text is None:
        act_path = root / "team" / "ACTIVITY.md"
        activity_text = act_path.read_text(encoding="utf-8", errors="replace") if act_path.exists() else ""
    activity = load_activity(activity_text)

    if commits is None:
        commits = git_log_commits(root, since_tp)
    else:
        commits = [c for c in commits if c["ts"] >= since_tp]

    if first_seen is None or claims is None:
        fs_git, fc_git = first_seen_and_claims_from_git(root, since_lead)
        inbox_claims = claims_from_inboxes(root)
        if first_seen is None:
            first_seen = fs_git
        if claims is None:
            claims = dict(fc_git)
            for tid, ts in inbox_claims.items():
                if tid not in claims or ts < claims[tid]:
                    claims[tid] = ts

    # ACTIVITY START is also a first-claim signal.
    start_ts: dict[str, dt.datetime] = {}
    done_ts: dict[str, dt.datetime] = {}
    done_24h_by_worker: dict[str, int] = defaultdict(int)
    for row in activity:
        for tid in row["ids"]:
            if row["status"] == "START":
                if tid not in start_ts or row["ts"] < start_ts[tid]:
                    start_ts[tid] = row["ts"]
            if row["status"] in {"DONE", "CLOSED"}:
                if tid not in done_ts or row["ts"] < done_ts[tid]:
                    done_ts[tid] = row["ts"]
                if row["ts"] >= since_tp:
                    done_24h_by_worker[row["worker"]] += 1

    for tid, ts in start_ts.items():
        if tid not in claims or ts < claims[tid]:
            claims[tid] = ts

    claim_delays = []
    artifact_delays = []
    claim_samples = []
    artifact_samples = []
    for tid, seen in (first_seen or {}).items():
        claim = (claims or {}).get(tid)
        if not claim:
            continue
        mins = (claim - seen).total_seconds() / 60.0
        if mins < 0:
            mins = 0.0  # claimed in the same commit that added the line
        # Only score claims in the lead lookback (avoid ancient tasks).
        if claim < since_lead:
            continue
        claim_delays.append(mins)
        claim_samples.append({"id": tid, "minutes": round(mins, 1), "seen": seen.strftime("%Y-%m-%d %H:%M"),
                              "claim": claim.strftime("%Y-%m-%d %H:%M")})
        done = done_ts.get(tid)
        if done and done >= claim:
            amins = (done - claim).total_seconds() / 60.0
            artifact_delays.append(amins)
            artifact_samples.append({"id": tid, "minutes": round(amins, 1), "claim": claim.strftime("%Y-%m-%d %H:%M"),
                                     "done": done.strftime("%Y-%m-%d %H:%M")})

    accepted_commits = [c for c in commits if c["accepted"]]
    raw_by = defaultdict(int)
    acc_by = defaultdict(int)
    for c in commits:
        raw_by[c["worker"]] += 1
        if c["accepted"]:
            acc_by[c["worker"]] += 1

    workers_active = sorted(set(list(acc_by) + list(done_24h_by_worker) + list(raw_by)))
    n_workers = len(workers_active)
    hours = float(THROUGHPUT_HOURS)
    accepted_commit_count = len(accepted_commits)
    activity_done_count = sum(done_24h_by_worker.values())
    # An accepted artifact is a DONE line or an accepted commit. They overlap
    # (loop writes both). Report each, plus commits-per-worker-hour.
    commits_per_worker_hour = (accepted_commit_count / n_workers / hours) if n_workers else 0.0
    dones_per_worker_hour = (activity_done_count / n_workers / hours) if n_workers else 0.0

    med_claim = median(claim_delays)
    med_art = median(artifact_delays)
    n_claim = len(claim_delays)
    n_art = len(artifact_delays)
    pct_claim = (sum(1 for m in claim_delays if m <= CLAIM_TARGET_MIN) / n_claim) if n_claim else None
    pct_art = (sum(1 for m in artifact_delays if m <= ARTIFACT_TARGET_MIN) / n_art) if n_art else None

    # Share of samples meeting sourced clocks. Informational only; not in WEIGHTS.
    parts = [p for p in (pct_claim, pct_art) if p is not None]
    score = round(100.0 * (sum(parts) / len(parts)), 1) if parts else 0.0

    per_worker = []
    for w in workers_active:
        per_worker.append({
            "worker": w,
            "raw_commits_24h": raw_by[w],
            "accepted_commits_24h": acc_by[w],
            "activity_done_24h": done_24h_by_worker[w],
        })

    return {
        "schema": "anicca-iteration-speed/v1",
        "generated_at": now.isoformat(timespec="seconds"),
        "window_hours": THROUGHPUT_HOURS,
        "lead_lookback_days": LEAD_LOOKBACK_DAYS,
        "claim_target_min": CLAIM_TARGET_MIN,
        "artifact_target_min": ARTIFACT_TARGET_MIN,
        "active_workers_24h": n_workers,
        "raw_commits_24h": len(commits),
        "accepted_commits_24h": accepted_commit_count,
        "activity_done_24h": activity_done_count,
        "accepted_commits_per_worker_hour": round(commits_per_worker_hour, 4),
        "activity_done_per_worker_hour": round(dones_per_worker_hour, 4),
        "median_min_inbox_to_first_claim": None if med_claim is None else round(med_claim, 1),
        "claim_samples": n_claim,
        "pct_claimed_within_10_min": None if pct_claim is None else round(pct_claim, 4),
        "median_min_claim_to_first_done": None if med_art is None else round(med_art, 1),
        "artifact_samples": n_art,
        "pct_done_within_60_min": None if pct_art is None else round(pct_art, 4),
        "clocks_met_score": score,
        "target": (
            f"claim within {CLAIM_TARGET_MIN} min of inbox (5-min loop tick + 10-min reassign "
            f"window); first accepted artifact within {ARTIFACT_TARGET_MIN} min of claim "
            f"(Factory/Devin 30–60 min window). Throughput is reported, not targeted "
            f"(DORA: do not set a metric as a goal)."
        ),
        "formula": (
            "median(claim_ts - first_inbox_appearance); median(done_ts - claim_ts); "
            "accepted_commits_24h / active_workers / 24; clocks_met_score = 100 * mean("
            "pct_claimed_within_10_min, pct_done_within_60_min). "
            "Accepted commits exclude health snapshots, claim-only, FAIL-only, liveness refresh."
        ),
        "sources": [
            "https://dora.dev/guides/dora-metrics/",
            "https://linear.app/data/code-review",
            "https://linear.app/method/introduction",
            "team/runbooks/DELEGATION-BEST-PRACTICE.md",
        ],
        "per_worker_24h": per_worker,
        "claim_delay_samples": sorted(claim_samples, key=lambda r: -r["minutes"])[:12],
        "artifact_delay_samples": sorted(artifact_samples, key=lambda r: -r["minutes"])[:12],
    }


def as_score_metric(d: dict) -> dict:
    med_c = d["median_min_inbox_to_first_claim"]
    med_a = d["median_min_claim_to_first_done"]
    value = (
        f"accepted commits {d['accepted_commits_24h']} in {d['window_hours']}h "
        f"({d['accepted_commits_per_worker_hour']}/worker-hour across {d['active_workers_24h']} workers); "
        f"ACTIVITY DONE {d['activity_done_24h']} ({d['activity_done_per_worker_hour']}/worker-hour); "
        f"median inbox→claim {med_c if med_c is not None else 'n/a'} min "
        f"(n={d['claim_samples']}, {d['pct_claimed_within_10_min']} within {d['claim_target_min']} min); "
        f"median claim→DONE {med_a if med_a is not None else 'n/a'} min "
        f"(n={d['artifact_samples']}, {d['pct_done_within_60_min']} within {d['artifact_target_min']} min)"
    )
    return {
        "value": value,
        "score": d["clocks_met_score"],
        "accepted_commits_per_worker_hour": d["accepted_commits_per_worker_hour"],
        "activity_done_per_worker_hour": d["activity_done_per_worker_hour"],
        "median_min_inbox_to_first_claim": d["median_min_inbox_to_first_claim"],
        "median_min_claim_to_first_done": d["median_min_claim_to_first_done"],
        "claim_samples": d["claim_samples"],
        "artifact_samples": d["artifact_samples"],
        "target": d["target"],
        "formula": d["formula"],
        "benchmark": (
            "DORA throughput (deployment frequency analog) + request/artifact lead time; "
            "clocks from DELEGATION-BEST-PRACTICE (10 min) and Factory/Devin (60 min)"
        ),
        "source": d["sources"] + ["team/scripts/iteration_speed.py"],
        "in_overall_score": False,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    ap.add_argument("--root", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else root_from()
    d = compute(root)
    text = json.dumps(d, ensure_ascii=False, indent=2)
    out = Path(args.out) if args.out else root / "team" / "benchmark" / "iteration-speed.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
