#!/usr/bin/env python3
"""Mirror team/inbox/<worker>.md task lines to GitHub Issues (tracking only).

The inbox remains the pickup queue (atomic claim is a git push of [~]).
Issues are a manager-visible mirror. Workers must not pick up from Issues.

Default is dry-run (prints the plan, writes nothing). --apply creates/comments/
closes issues on Daisuke134/anicca-ops and updates team/state/inbox-issue-map.json.

  python3 team/scripts/inbox_issue_mirror.py --workers command-code,codex --since 2026-12-01
  python3 team/scripts/inbox_issue_mirror.py --workers command-code --since 2026-12-01 --apply
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = "Daisuke134/anicca-ops"
DEFAULT_MAP = Path("team/state/inbox-issue-map.json")
INBOX_DIR = Path("team/inbox")
TASK_ID_RE = re.compile(r"\b(T\d{4}-[0-9A-Z][0-9A-Za-z-]*)\b")
LINE_RE = re.compile(r"^-\s+\[([ xX~!])\]\s+(.*)$")
SECRETISH = re.compile(
    r"(password\s*[:=]|api[_-]?key\s*[:=]|secret\s*[:=]|token\s*[:=]\s*\S|"
    r"BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]|sk-[A-Za-z0-9]{10,}|age1[0-9a-z]{20,})",
    re.I,
)
WORKER_ALIASES = {
    "command-code": "command-code",
    "commandcode": "command-code",
    "codex": "codex",
    "x-operator": "x-operator",
    "gemini": "gemini",
    "opencode": "opencode",
}


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for p in [here.parent.parent.parent, Path.cwd()]:
        if (p / "team" / "inbox").is_dir():
            return p
    return Path.cwd()


def load_map(path: Path) -> dict:
    if not path.exists():
        return {"version": 1, "issues": {}}
    return json.loads(path.read_text())


def save_map(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def parse_inbox(text: str, worker: str, since: str | None) -> list[dict]:
    """Return one record per task-id (last status wins if duplicated)."""
    found: dict[str, dict] = {}
    current_date = None
    date_head = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})")
    for raw in text.splitlines():
        hm = date_head.match(raw)
        if hm:
            current_date = hm.group(1)
            continue
        m = LINE_RE.match(raw)
        if not m:
            continue
        mark, body = m.group(1), m.group(2)
        tid_m = TASK_ID_RE.search(body)
        if not tid_m:
            continue
        tid = tid_m.group(1)
        if since and current_date and current_date < since:
            # Keep if the id itself is dated on/after since (T1201-... on Dec 1)
            id_date = _id_date(tid)
            if not id_date or id_date < since:
                continue
        elif since:
            id_date = _id_date(tid)
            if id_date and id_date < since:
                continue
            if not id_date and current_date and current_date < since:
                continue
        status = {" ": "open", "x": "done", "X": "done", "~": "claimed", "!": "failed"}[mark]
        obj = body
        # trim after first period or pipe for title
        title_src = re.sub(r"^@[\w-]+\s+", "", body)
        title_src = re.sub(rf"^{re.escape(tid)}:?\s*", "", title_src)
        title_src = title_src.split("|")[0].split(".")[0].strip()
        found[tid] = {
            "id": tid,
            "worker": worker,
            "status": status,
            "body": body,
            "title": f"[{worker}] {tid}: {title_src[:80]}",
            "secretish": bool(SECRETISH.search(body)),
            "section_date": current_date,
        }
    return list(found.values())


def _id_date(tid: str) -> str | None:
    # T1201-... -> 2026-12-01 (year inferred as 20YY from first two if needed; we use MMDD in 2026)
    m = re.match(r"T(\d{2})(\d{2})-", tid)
    if not m:
        return None
    mm, dd = m.group(1), m.group(2)
    # IDs are MMDD in this company (T1201 = Dec 1). Year is the current ops year 2026+.
    try:
        datetime.strptime(f"2026-{mm}-{dd}", "%Y-%m-%d")
        return f"2026-{mm}-{dd}"
    except ValueError:
        return None


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["gh", *args],
        check=check,
        text=True,
        capture_output=True,
    )


def plan_actions(tasks: list[dict], existing: dict) -> list[dict]:
    actions = []
    issues = existing.get("issues", {})
    for t in tasks:
        rec = issues.get(t["id"])
        if t["secretish"]:
            actions.append({**t, "action": "skip-secret"})
            continue
        if "-BL-" in t["id"]:
            # backlog batch (backlog_triage.py): its issues already exist; mirroring would add duplicates
            actions.append({**t, "action": "skip-batch"})
            continue
        if rec is None:
            if t["status"] in {"done", "failed"}:
                actions.append({**t, "action": "skip-already-closed"})
            else:
                actions.append({**t, "action": "create"})
            continue
        issue_no = rec.get("number")
        prev = rec.get("status")
        if t["status"] in {"done", "failed"} and prev not in {"done", "failed"}:
            actions.append({**t, "action": "close", "number": issue_no})
        elif t["status"] == "claimed" and prev == "open":
            actions.append({**t, "action": "comment-claimed", "number": issue_no})
        elif t["status"] == "open" and prev == "claimed":
            actions.append({**t, "action": "comment-released", "number": issue_no})
        else:
            actions.append({**t, "action": "noop", "number": issue_no})
    return actions


def issue_body(task: dict) -> str:
    return (
        f"<!-- inbox-mirror {task['id']} -->\n"
        f"**Pickup queue is the inbox, not this issue.** Workers claim the line in "
        f"`team/inbox/{task['worker']}.md`. This issue is a tracking mirror only.\n\n"
        f"- Task: `{task['id']}`\n"
        f"- Worker: `@{task['worker']}`\n"
        f"- Status at open: `{task['status']}`\n\n"
        f"```\n{task['body'][:4000]}\n```\n"
    )


def apply_action(act: dict, existing: dict, repo: str) -> None:
    issues = existing.setdefault("issues", {})
    if act["action"] == "create":
        r = gh(
            "issue", "create",
            "-R", repo,
            "--title", act["title"],
            "--body", issue_body(act),
            "--label", "inbox-mirror",
            "--label", f"worker:{act['worker']}",
            check=False,
        )
        if r.returncode != 0:
            # labels may not exist yet; retry without labels
            r2 = gh(
                "issue", "create",
                "-R", repo,
                "--title", act["title"],
                "--body", issue_body(act),
            )
            url = r2.stdout.strip()
        else:
            url = r.stdout.strip()
        num = int(url.rstrip("/").split("/")[-1])
        issues[act["id"]] = {
            "number": num,
            "url": url,
            "worker": act["worker"],
            "status": act["status"],
        }
        return
    if act["action"] == "close":
        gh("issue", "close", str(act["number"]), "-R", repo,
           "--comment", f"{act['id']} marked `{act['status']}` in the inbox mirror.")
        issues[act["id"]]["status"] = act["status"]
        return
    if act["action"] == "comment-claimed":
        gh("issue", "comment", str(act["number"]), "-R", repo,
           "--body", f"{act['id']} claimed in `team/inbox/{act['worker']}.md`.")
        issues[act["id"]]["status"] = "claimed"
        return
    if act["action"] == "comment-released":
        gh("issue", "comment", str(act["number"]), "-R", repo,
           "--body", f"{act['id']} released back to `[ ]` in the inbox.")
        issues[act["id"]]["status"] = "open"
        return


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", default="command-code,codex,x-operator",
                    help="comma-separated inbox stems")
    ap.add_argument("--since", default=None, help="only tasks dated YYYY-MM-DD or TMMDD on/after")
    ap.add_argument("--map", default=str(DEFAULT_MAP))
    ap.add_argument("--apply", action="store_true", help="create/comment/close issues (default: dry-run)")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--root", default=None)
    args = ap.parse_args(argv)

    root = Path(args.root) if args.root else repo_root()
    existing = load_map(root / args.map)
    all_tasks = []
    for raw in args.workers.split(","):
        name = WORKER_ALIASES.get(raw.strip(), raw.strip())
        path = root / INBOX_DIR / f"{name}.md"
        if not path.exists():
            print(f"missing inbox: {path}", file=sys.stderr)
            continue
        all_tasks.extend(parse_inbox(path.read_text(), name, args.since))

    actions = plan_actions(all_tasks, existing)
    counts: dict[str, int] = {}
    for a in actions:
        counts[a["action"]] = counts.get(a["action"], 0) + 1
        num = f" #{a['number']}" if a.get("number") else ""
        print(f"{a['action']:20} {a['worker']:14} {a['id']}{num}  {a['title'][:80]}")

    print(f"counts: {counts or {'none': 0}}  apply={args.apply}")
    if not args.apply:
        return 0

    for a in actions:
        if a["action"] in {"create", "close", "comment-claimed", "comment-released"}:
            apply_action(a, existing, args.repo)
    existing["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_map(root / args.map, existing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
