#!/usr/bin/env python3
"""Dispatch eligible JST recurring slots into worker inboxes."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import re
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
HEADER = "| slug | worker | cron JST | task text | acceptance |"
SLUG = r"[A-Z0-9]+(?:-[A-Z0-9]+)*"
WORKER = r"[a-z0-9]+(?:-[a-z0-9]+)*"
INBOX_TASK = re.compile(
    rf"^\s*[-*]\s+\[([ xX~!])\]\s+@{WORKER}\s+"
    rf"(T(?:\d{{6}}|\d{{4}})-\d{{4}}-({SLUG}))(?=[:\s]|$)",
    re.IGNORECASE,
)


def cron_values(field: str, maximum: int) -> range:
    if field == "*":
        return range(maximum + 1)
    if field.startswith("*/") and field[2:].isdigit():
        step = int(field[2:])
        if 1 <= step <= maximum + 1:
            return range(0, maximum + 1, step)
    if field.isascii() and field.isdigit() and int(field) <= maximum:
        value = int(field)
        return range(value, value + 1)
    raise ValueError(f"unsupported cron field: {field}")


@dataclass(frozen=True)
class Routine:
    slug: str
    worker: str
    minutes: range
    hours: range
    task: str
    acceptance: str


def load_routines(path: Path) -> list[Routine]:
    lines = iter(path.read_text(encoding="utf-8").splitlines())
    if not any(line.strip() == HEADER for line in lines):
        raise ValueError(f"missing recurring table in {path}")
    if not re.fullmatch(r"\|(?:\s*-{3,}\s*\|){5}", next(lines, "").strip()):
        raise ValueError(f"invalid recurring table separator in {path}")

    routines = []
    seen = set()
    for line in lines:
        if not line.strip().startswith("|"):
            break
        row = line.strip()
        fields = [field.strip() for field in row[1:-1].split("|")]
        if not row.endswith("|") or len(fields) != 5 or not all(fields):
            raise ValueError(f"invalid recurring table row in {path}")
        slug, worker, cron, task, acceptance = fields
        if not re.fullmatch(SLUG, slug) or slug in seen:
            raise ValueError(f"invalid or duplicate slug: {slug}")
        if not re.fullmatch(rf"@?{WORKER}", worker):
            raise ValueError(f"invalid worker for {slug}")
        parts = cron.split()
        if len(parts) != 5 or parts[2:] != ["*", "*", "*"]:
            raise ValueError(f"unsupported cron expression for {slug}: {cron}")
        routines.append(Routine(slug, worker.lstrip("@"), cron_values(parts[0], 59),
                                cron_values(parts[1], 23), task, acceptance))
        seen.add(slug)
    if not routines:
        raise ValueError(f"no recurring routines in {path}")
    return routines


def due_slot(routine: Routine, now: datetime) -> datetime | None:
    minute = now.replace(second=0, microsecond=0)
    for age in range(60):
        slot = minute - timedelta(minutes=age)
        if slot.minute in routine.minutes and slot.hour in routine.hours:
            return slot
    return None


def liveness_router(root: Path, now: datetime):
    """Return worker -> ALIVE destination; COOLDOWN/DEAD/NOT-ROUTED owners are rerouted (報連相 2026-12-02)."""
    import worker_liveness as wl
    class _Workers(dict):
        def __missing__(self, key):
            self[key] = wl.Worker(key)
            return self[key]
    workers = _Workers()
    for name in {r.worker for r in load_routines(root / "team/RECURRING.md")} | set(wl.REASSIGN_PREFER):
        workers[name]
    wl.collect_health_files(root, workers, now)
    wl.collect_local_heartbeats(workers, now)
    cache: dict[str, str | None] = {}

    def route(worker: str) -> str | None:
        if worker not in cache:
            st = wl.display_status(worker, workers[worker], now)
            cache[worker] = worker if st not in ("COOLDOWN", "DEAD", "NOT-ROUTED") else wl.choose_reassign_dest(root, worker, now)
        return cache[worker]
    return route


def dispatch(root: Path, now: datetime, *, dry_run: bool = False, route=None) -> list[str]:
    if now.utcoffset() is None:
        raise ValueError("dispatch time must include a UTC offset")
    now = now.astimezone(JST)
    routines = load_routines(root / "team/RECURRING.md")
    if route is not None:
        from dataclasses import replace
        routines = [replace(r, worker=dest) for r in routines
                    for dest in [route(r.worker)] if dest]
    inboxes = {
        worker: (root / "team" / "inbox" / f"{worker}.md").read_bytes()
        for worker in sorted({routine.worker for routine in routines})
    }
    additions: dict[str, str] = {}
    issued = []
    for routine in routines:
        slot = due_slot(routine, now)
        if slot is None:
            continue
        task_id = f"T{slot:%y%m%d-%H%M}-{routine.slug}"
        inbox = inboxes[routine.worker].decode("utf-8")
        tasks = filter(None, map(INBOX_TASK.match, inbox.splitlines()))
        if any(match[2].upper() == task_id or
               (match[1] in {" ", "~"} and match[3].upper() == routine.slug)
               for match in tasks):
            continue
        artifact = f"team/{routine.worker}/out/{task_id}.md"
        checkpoint = now + timedelta(hours=1)
        additions[routine.worker] = additions.get(routine.worker, "") + (
            f"- [ ] @{routine.worker} {task_id}: NOW. {routine.task} "
            f"Deliverable: {artifact}. Acceptance: {routine.acceptance}\n"
            f"- CP: {checkpoint:%Y-%m-%d %H:%M} JST | {artifact} | "
            f"{routine.acceptance}\n"
        )
        issued.append(f"{routine.worker} {task_id}")

    if not dry_run:
        for worker, block in additions.items():
            current = inboxes[worker]
            separator = b"" if not current or current.endswith(b"\n") else b"\n"
            with (root / "team" / "inbox" / f"{worker}.md").open("ab") as inbox:
                inbox.write(separator + block.encode("utf-8"))
    return issued


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--now", type=datetime.fromisoformat, help="ISO timestamp with UTC offset")
    args = parser.parse_args()
    try:
        now = args.now or datetime.now(JST)
        issued = dispatch(args.root, now, dry_run=args.dry_run, route=liveness_router(args.root, now))
    except (OSError, ValueError) as error:
        parser.exit(1, f"recurring dispatch: {error}\n")
    for task in issued:
        print(f"{'WOULD APPEND' if args.dry_run else 'APPENDED'} {task}")
    if not issued:
        print("No eligible recurring tasks to append.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
