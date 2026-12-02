#!/usr/bin/env python3
"""Plan the daily delegation reconciliation. The queue-owning rail uses --apply."""
import argparse
import datetime as dt
import json
import re

from delegation_coverage import (
    CLAIM_TS_RE, JST, LINE_RE, LIVE_INBOXES, SUPERSEDED_RE, TASK_ID_RE,
    classify, closed_ids_in, compute, iter_open_tasks, load_activity_times, root_from,
)

WAIT = re.compile(r" — WAIT command-code until (\d{4}-\d{2}-\d{2}) JST$")
COOLDOWN_UNTIL = dt.date(2026, 12, 7)
OWNER = re.compile(r"^@[\w-]+(?:\s|:|$)")


def reconcile(lines, worker, now, activity, closed, counts):
    result = []
    for line in lines.splitlines(keepends=True):
        raw = line.rstrip("\r\n")
        ending = line[len(raw):]
        box = LINE_RE.match(raw)
        if not box:
            result.append(line)
            continue
        mark, body = box.groups()
        wait = WAIT.search(body)
        task_id = TASK_ID_RE.search(body)
        is_closed = task_id and task_id[0] in closed
        if mark == "!" and wait and dt.date.fromisoformat(wait[1]) <= now.date():
            if not is_closed:
                raw = "- [ ] " + body[:wait.start()]
                counts["released_wait"] += 1
        if mark in {" ", "~"} and not is_closed and not SUPERSEDED_RE.search(body):
            task = iter_open_tasks(raw, worker)[0]
            if classify(task, activity, now) == "stale_claimed":
                body = re.sub(r"\s+—\s*$", "", CLAIM_TS_RE.sub("", body)).rstrip()
                mark = " "
                counts["requeued_stale"] += 1
            if not task["has_owner_handle"]:
                # Preserve the lane's domain. Retired OpenCode entries go to the router.
                owner = "sanbou" if worker == "opencode" else worker
                body = f"@{owner} {body}"
                counts["assigned_unowned"] += 1
            if worker == "command-code" and mark == " " and now.date() < COOLDOWN_UNTIL:
                if not OWNER.match(body):
                    body = "@command-code " + body
                mark = "!"
                body += f" — WAIT command-code until {COOLDOWN_UNTIL} JST"
                counts["parked_wait"] += 1
            if raw != f"- [{mark}] {body}" and (mark in {" ", "!", "~"}):
                raw = f"- [{mark}] {body}"
        result.append(raw + ending)
    return "".join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root = root_from()
    now = dt.datetime.now(JST)
    paths = [root / "team/inbox" / name for name in LIVE_INBOXES]
    originals = {path: path.read_text() for path in paths if path.exists()}
    activity = load_activity_times((root / "team/ACTIVITY.md").read_text())
    closed = set().union(*(closed_ids_in(value) for value in originals.values()))
    counts = dict.fromkeys(("requeued_stale", "assigned_unowned", "parked_wait", "released_wait"), 0)
    updated = {
        path: reconcile(value, path.stem, now, activity, closed, counts)
        for path, value in originals.items()
    }
    before = compute(root, now)
    if args.apply:
        if any(path.read_text() != value for path, value in originals.items()):
            parser.exit(1, "Inbox changed during reconciliation. Rerun against the latest snapshot.\n")
        for path, value in updated.items():
            if value != originals[path]:
                path.write_text(value)
    after = compute(root, now, inbox_texts={path.name: value for path, value in updated.items()})
    keys = ("open_tasks", "in_progress_real", "stale_claimed", "unowned", "waiting")
    print(json.dumps({
        "mode": "applied" if args.apply else "preview",
        **counts,
        "before": {key: before[key] for key in keys},
        "after": {key: after[key] for key in keys},
    }, indent=2))


if __name__ == "__main__":
    main()
