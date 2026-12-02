#!/usr/bin/env python3
"""Queue Studio Cherie hub work into Anicca worker inboxes.

`inbox_issue_mirror.py` is the opposite direction (anicca-ops inbox →
anicca-ops tracking issues; workers must not pick up from those issues).
This script is the pickup path: it reads Daisuke134/studio-cherie-hub
issues labeled `from:studio-cherie` and `inbox/anicca-sanbou.md`, then
prepends a task line to `team/inbox/<worker>.md`.

Default is dry-run (prints the plan, writes nothing).

  python3 team/scripts/studio_cherie_hub_poll.py
  python3 team/scripts/studio_cherie_hub_poll.py --apply
  python3 team/scripts/studio_cherie_hub_poll.py --apply --commit

Routing: default @command-code. Honor @codex / @gemini mentions.
Gemini stays on command-code until team/health/gemini.json cooldown ends.
`type:policy` issues are skipped (standing policy, not a work ticket).
Secret-looking bodies are skipped and never written to the inbox.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HUB = "Daisuke134/studio-cherie-hub"
DEFAULT_MAP = Path("team/state/studio-cherie-hub-map.json")
HEALTH_GEMINI = Path("team/health/gemini.json")
JST = ZoneInfo("Asia/Tokyo")
LINE_RE = re.compile(r"^-\s+\[([ xX~!])\]\s+(.*)$")
TASK_ID_RE = re.compile(r"\b(T\d{4}-[0-9A-Z][0-9A-Za-z-]*)\b")
MENTION_RE = re.compile(r"@(command-code|codex|gemini)\b", re.I)
SECRETISH = re.compile(
    r"(password\s*[:=]|api[_-]?key\s*[:=]|secret\s*[:=]|token\s*[:=]\s*\S|"
    r"BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]|sk-[A-Za-z0-9]{10,}|age1[0-9a-z]{20,})",
    re.I,
)
SKIP_LABELS = frozenset({"type:policy", "queued", "wontfix", "duplicate"})
INBOX_FILES = {
    "command-code": Path("team/inbox/command-code.md"),
    "codex": Path("team/inbox/codex.md"),
    "gemini": Path("team/inbox/gemini.md"),
}
WORKER_LABEL = {
    "command-code": "worker:command-code",
    "codex": "worker:codex",
    "gemini": "worker:gemini",
}


def now_jst() -> datetime:
    return datetime.now(JST)


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for p in [here.parent.parent.parent, Path.cwd()]:
        if (p / "team" / "inbox").is_dir():
            return p
    return Path.cwd()


def load_map(path: Path) -> dict:
    if not path.exists():
        return {"version": 1, "items": {}}
    data = json.loads(path.read_text())
    data.setdefault("version", 1)
    data.setdefault("items", {})
    return data


def save_map(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def gemini_available(health_path: Path, at: datetime | None = None) -> bool:
    at = at or now_jst()
    if not health_path.exists():
        return False
    try:
        data = json.loads(health_path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    if str(data.get("status", "")).upper() != "COOLDOWN":
        return True
    until = (data.get("cooldown") or {}).get("until_jst") or ""
    m = re.search(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", until)
    if not m:
        return False
    until_dt = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    return at >= until_dt


def route(text: str, labels: list[str], gemini_ok: bool) -> str:
    mentions = {m.group(1).lower() for m in MENTION_RE.finditer(text or "")}
    labels_l = {str(x).lower() for x in labels}
    if "gemini" in mentions or "worker:gemini" in labels_l:
        return "gemini" if gemini_ok else "command-code"
    if "codex" in mentions or "worker:codex" in labels_l:
        # NO-CODEX-DELEGATION (t4761u, 2026-12-02 17:06 JST): never route to codex.
        return "gemini" if gemini_ok else "command-code"
    return "command-code"


def parse_hub_inbox(text: str) -> list[dict]:
    found: list[dict] = []
    for raw in (text or "").splitlines():
        m = LINE_RE.match(raw)
        if not m:
            continue
        mark, body = m.group(1), m.group(2)
        if mark not in {" "}:
            continue
        tid_m = TASK_ID_RE.search(body)
        # Skip README / template examples ("T<YYYYMMDD-HHMM>-<short-name>").
        if "<" in body or ">" in body or "short-name" in body:
            continue
        found.append({
            "kind": "inbox",
            "id": tid_m.group(1) if tid_m else None,
            "body": body.strip(),
            "raw": raw,
        })
    return found


def issue_labels(issue: dict) -> list[str]:
    labels = issue.get("labels") or []
    names = []
    for lab in labels:
        if isinstance(lab, dict):
            names.append(str(lab.get("name") or ""))
        else:
            names.append(str(lab))
    return [n for n in names if n]


def make_task_id(now: datetime, key: str) -> str:
    stamp = now.strftime("%m%d-%H%M")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", key).strip("-").upper()[:24] or "ITEM"
    return f"T{stamp}-CHERIE-{slug}"


def plan_items(
    issues: list[dict],
    inbox_lines: list[dict],
    existing: dict,
    gemini_ok: bool,
    now: datetime | None = None,
) -> list[dict]:
    now = now or now_jst()
    items = existing.get("items", {})
    actions: list[dict] = []
    for issue in issues:
        number = int(issue["number"])
        key = f"issue:{number}"
        labels = issue_labels(issue)
        title = str(issue.get("title") or "").strip()
        body = str(issue.get("body") or "")
        blob = f"{title}\n{body}"
        if key in items:
            actions.append({"key": key, "action": "noop", "number": number, "title": title})
            continue
        if "type:policy" in labels:
            actions.append({"key": key, "action": "skip-policy", "number": number, "title": title})
            continue
        if "wontfix" in labels or "duplicate" in labels:
            actions.append({"key": key, "action": "skip-closed-label", "number": number, "title": title})
            continue
        if SECRETISH.search(blob):
            actions.append({"key": key, "action": "skip-secret", "number": number, "title": title})
            continue
        worker = route(blob, labels, gemini_ok)
        tid = make_task_id(now, f"ISSUE{number}")
        actions.append({
            "key": key,
            "action": "queue",
            "kind": "issue",
            "number": number,
            "title": title,
            "body": body,
            "worker": worker,
            "task_id": tid,
            "url": issue.get("html_url") or f"https://github.com/{HUB}/issues/{number}",
        })
    for line in inbox_lines:
        seed = line.get("id") or line["body"]
        key = f"inbox:{seed}"
        if key in items:
            actions.append({"key": key, "action": "noop", "title": seed})
            continue
        if SECRETISH.search(line["body"]):
            actions.append({"key": key, "action": "skip-secret", "title": seed})
            continue
        worker = route(line["body"], [], gemini_ok)
        tid = line.get("id") or make_task_id(now, "INBOX")
        actions.append({
            "key": key,
            "action": "queue",
            "kind": "inbox",
            "title": line["body"][:80],
            "body": line["body"],
            "worker": worker,
            "task_id": tid,
            "url": f"https://github.com/{HUB}/blob/main/inbox/anicca-sanbou.md",
        })
    return actions


def inbox_line(act: dict) -> str:
    title = act.get("title") or "Studio Cherie request"
    url = act.get("url") or f"https://github.com/{HUB}"
    worker = act["worker"]
    tid = act["task_id"]
    source = f"hub issue #{act['number']}" if act.get("kind") == "issue" else "hub inbox"
    return (
        f"- [ ] @{worker} {tid}: Studio Cherie ({source}): {title}. "
        f"Do the work (app changes in Daisuke134/rork-studio-cherie-closet when it is an app fix). "
        f"Report the result as a comment on {url} and one line in the hub ACTIVITY.md. "
        f"Deadline NOW. No secrets in comments or files. "
        f"| acceptance: hub issue or inbox has the result, out file team/{worker}/out/{tid}.md "
        f"| deadline: NOW | check-in: next loop tick (5 min) | from: studio-cherie-hub poll"
    )


def prepend_inbox(path: Path, header: str, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text() if path.exists() else ""
    block = f"{header}\n\n{line}\n\n"
    path.write_text(block + existing)


def gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["gh", *args],
        check=check,
        text=True,
        capture_output=True,
    )


def fetch_open_issues() -> list[dict]:
    r = gh(
        "api",
        f"repos/{HUB}/issues?state=open&labels=from:studio-cherie&per_page=100",
        "--paginate",
    )
    data = json.loads(r.stdout or "[]")
    # /issues also returns PRs; drop them
    return [i for i in data if "pull_request" not in i]


def fetch_hub_inbox() -> str:
    r = gh(
        "api",
        f"repos/{HUB}/contents/inbox/anicca-sanbou.md",
        "--jq", ".content",
        check=False,
    )
    if r.returncode != 0 or not r.stdout.strip():
        return ""
    import base64
    return base64.b64decode(r.stdout.strip()).decode("utf-8", "replace")


def ensure_label(name: str, color: str) -> None:
    gh("label", "create", name, "-R", HUB, "--color", color, "--force", check=False)


def apply_action(act: dict, root: Path, existing: dict) -> None:
    if act["action"] != "queue":
        return
    worker = act["worker"]
    inbox = root / INBOX_FILES[worker]
    stamp = now_jst().strftime("%Y-%m-%d %H:%M JST")
    header = f"## {stamp} | studio-cherie-hub-poll | {act['task_id']}"
    prepend_inbox(inbox, header, inbox_line(act))
    if act.get("kind") == "issue" and act.get("number"):
        number = str(act["number"])
        body = (
            f"Queued to `@{worker}` as `{act['task_id']}`.\n\n"
            f"The worker will do the work and comment the result here, "
            f"and add one line to ACTIVITY.md. Deadline: NOW.\n"
        )
        gh("issue", "comment", number, "-R", HUB, "--body", body, check=False)
        ensure_label("queued", "5B8C5A")
        ensure_label(WORKER_LABEL[worker], "2F5D50")
        gh(
            "issue", "edit", number, "-R", HUB,
            "--add-label", "queued",
            "--add-label", WORKER_LABEL[worker],
            check=False,
        )
    existing.setdefault("items", {})[act["key"]] = {
        "task_id": act["task_id"],
        "worker": worker,
        "queued_jst": now_jst().strftime("%Y-%m-%d %H:%M JST"),
        "url": act.get("url"),
    }


def git_commit_and_push(root: Path, paths: list[Path], message: str) -> int:
    def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(cmd, cwd=root, check=check, text=True, capture_output=True)

    run(["git", "add", "--", *[str(p) for p in paths]])
    staged = run(["git", "diff", "--cached", "--name-only"], check=False)
    if not staged.stdout.strip():
        print("nothing to commit", file=sys.stderr)
        return 0
    run(["git", "commit", "-m", message])
    push = run(["git", "push", "origin", "HEAD:main"], check=False)
    if push.returncode == 0:
        return 0
    run(["git", "fetch", "origin", "main"])
    rebase = run(["git", "rebase", "origin/main"], check=False)
    if rebase.returncode != 0:
        run(["git", "rebase", "--abort"], check=False)
        print(push.stderr or rebase.stderr, file=sys.stderr)
        return 1
    push2 = run(["git", "push", "origin", "HEAD:main"], check=False)
    if push2.returncode != 0:
        print(push2.stderr, file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--repo-root", type=Path, default=None)
    parser.add_argument("--map", type=Path, default=None)
    parser.add_argument("--issues-json", type=Path, default=None, help="fixture for tests; skip gh")
    parser.add_argument("--inbox-text", type=Path, default=None, help="fixture for tests; skip gh")
    args = parser.parse_args(argv)

    root = args.repo_root.resolve() if args.repo_root else repo_root()
    map_path = args.map if args.map else root / DEFAULT_MAP
    existing = load_map(map_path)
    gemini_ok = gemini_available(root / HEALTH_GEMINI)

    if args.issues_json:
        issues = json.loads(args.issues_json.read_text())
    else:
        issues = fetch_open_issues()
    if args.inbox_text:
        inbox_text = args.inbox_text.read_text()
    else:
        inbox_text = fetch_hub_inbox()
    inbox_lines = parse_hub_inbox(inbox_text)
    actions = plan_items(issues, inbox_lines, existing, gemini_ok)

    queued = [a for a in actions if a["action"] == "queue"]
    for a in actions:
        ident = a.get("title") or a.get("key")
        print(f"{a['action']}: {ident} ({a.get('key')})")

    if not args.apply:
        print(f"dry-run: {len(queued)} would queue, {len(actions) - len(queued)} skipped/noop")
        return 0

    for a in queued:
        apply_action(a, root, existing)
    save_map(map_path, existing)

    if args.commit:
        paths = [map_path] + [root / p for p in INBOX_FILES.values()]
        msg = "inbox: queue Studio Cherie hub items for workers"
        return git_commit_and_push(root, paths, msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
