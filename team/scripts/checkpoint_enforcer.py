#!/usr/bin/env python3
"""Emit the CHECKPOINT ACTIVITY line that 参謀's 30-min routine used to write.

Run by `.github/workflows/checkpoint-enforcer.yml` on the self-hosted `box`
runner every 30 min. It:

  1. triages `team/inbox/*.md` CP lines with the same rules as
     `worker_liveness.py --checkpoints` (PENDING until due, then OK/MISS on the
     artifact on disk, never a self-report);
  2. applies the same `--reassign-misses` policy (`worker_liveness.apply_reassigns`,
     never back to the same owner, WIP cap, dedupe, new CP = now+30m);
  3. appends ONE **append-only** line to `team/ACTIVITY.md` in the routine's
     format so routine #12 can be stopped once a scheduled run proves it:

       - <ts> JST | @checkpoint-enforcer (box) | CHECKPOINT | PASS n / MISS n / REASSIGN n / PENDING n (…)

It never rewrites existing ACTIVITY lines, never force-pushes, never prints
secrets. `--dry-run` computes and prints the line without writing anything.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker_liveness as wl  # noqa: E402

AUTHOR = "@checkpoint-enforcer (box)"


def triage(root: Path, now: datetime):
    """Return (rows, oks, misses, pending_rows, due_rows) exactly as --checkpoints."""
    rows = wl.parse_inbox_checkpoints(root)
    oks: list[dict] = []
    misses: list[dict] = []
    pending: list[dict] = []
    due: list[dict] = []
    for r in rows:
        when = r["when"]
        if when is None or now < when:
            pending.append(r)
            continue
        due.append(r)
        ok, note = wl.artifact_ok(root, r["artifact"], r["criteria"])
        if ok:
            oks.append(r)
        else:
            misses.append({**r, "note": note})
    return rows, oks, misses, pending, due


def active_workers(root: Path, now: datetime) -> tuple[list[str], list[str]]:
    names = list(wl.CORE)
    workers = {n: wl.Worker(n) for n in names}
    wl.collect_git(root, workers)
    wl.collect_activity(root, workers)
    wl.collect_outbox(root, workers)
    wl.collect_local_heartbeats(workers, now)
    wl.collect_health_files(root, workers, now)
    alive: list[str] = []
    dead: list[str] = []
    for n in names:
        st = wl.display_status(n, workers[n], now)
        if st == "ALIVE":
            alive.append(n)
        elif st == "DEAD":
            dead.append(n)
    return alive, dead


def build_line(
    now: datetime,
    rows: list[dict],
    oks: list[dict],
    misses: list[dict],
    pending: list[dict],
    reassigned: list[str],
    alive: list[str],
    dead: list[str],
    dry_run: bool,
) -> str:
    stamp = now.strftime("%Y-%m-%d %H:%M JST")
    detail = f"{len(pending)} pending"
    due_times = [r["when"] for r in pending if r["when"] is not None]
    if due_times:
        nxt = min(due_times)
        ids = [r["id"] for r in pending if r["when"] == nxt]
        detail += f", next due {nxt.strftime('%Y-%m-%d %H:%M JST')}: {', '.join(ids)}"
    if reassigned:
        detail += f", reassigned: {', '.join(reassigned)}"
    elif dry_run and misses:
        detail += ", reassigns not applied (dry-run)"
    if misses and not reassigned and not dry_run:
        detail += ", HOLD: no different ALIVE worker"
    detail += f". Alive: {', '.join(alive) or 'none'}. Dead: {', '.join(dead) or 'none'}"
    return (
        f"- {stamp} | {AUTHOR} | CHECKPOINT | PASS {len(oks)} / MISS {len(misses)}"
        f" / REASSIGN {len(reassigned)} / PENDING {len(pending)} ({detail})"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print the line, write nothing")
    ap.add_argument("--no-reassign", action="store_true", help="triage only, do not reassign")
    args = ap.parse_args()

    root = wl.repo_root()
    now = wl.now_jst()
    rows, oks, misses, pending, _due = triage(root, now)

    reassigned: list[str] = []
    if misses and not args.no_reassign and not args.dry_run:
        written = wl.apply_reassigns(root, misses, now)
        reassigned = [w.split(" → ")[0] + " → " + w.split(" → ")[1].split(" (")[0]
                     for w in written if " → @" in w]

    alive, dead = active_workers(root, now)
    line = build_line(now, rows, oks, misses, pending, reassigned, alive, dead, args.dry_run)

    if args.dry_run:
        sys.stdout.write(line + "\n")
        return 0

    act = root / "team" / "ACTIVITY.md"
    existing = act.read_text(encoding="utf-8", errors="replace") if act.exists() else ""
    prefix = "" if (not existing or existing.endswith("\n")) else "\n"
    with act.open("a", encoding="utf-8") as fh:
        fh.write(prefix + line + "\n")
    sys.stdout.write(line + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
