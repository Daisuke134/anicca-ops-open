#!/usr/bin/env python3
"""claim.py — one owner per task, with a lease that expires (RULE ONE-OWNER-LEASE, AGENTS.md).

Why: team/CLAIMS.md claims never expired, so a crashed agent's claim blocked the task
forever, and two agents could start the same task because nothing checked first.
Best practice followed (sources in team/BEST-PRACTICE-REGISTRY.md row ONE-OWNER-LEASE):
claim before work, one active owner per task, a time-limited lease renewed while
working, takeover only after expiry, release with a result or handoff note.

Append-only events in team/CLAIMS.md (merge=union, so two pushes never conflict):
  - LEASE   | <key> | <agent> | <YYYY-MM-DD HH:MM:SS JST> | expires <ts> | <scope> | <link>
  - RENEW   | <key> | <agent> | <ts> | expires <ts>
  - RELEASE | <key> | <agent> | <ts> | DONE|HANDOFF|DROP | <result or handoff note>
State is a fold over events in time order: the earliest LEASE on a free key wins;
a LEASE on a key someone holds (lease not expired) is ignored.

Usage (run from the repo root):
  python3 team/scripts/claim.py list
  python3 team/scripts/claim.py check <key>
  python3 team/scripts/claim.py claim <key> --agent gemini --scope "what, which files" [--link URL] [--ttl 120]
  python3 team/scripts/claim.py renew <key> --agent gemini [--ttl 120]
  python3 team/scripts/claim.py release <key> --agent gemini --status DONE --note "result + proof link"
Exit codes: 0 ok, 3 held by another agent (pick another task), 2 usage error.
--no-git skips pull/commit/push (tests, dry runs).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
FMT = "%Y-%m-%d %H:%M:%S"
DEFAULT_TTL_MIN = 120
MAX_TTL_MIN = 480
CLAIMS = "team/CLAIMS.md"
ACTIVITY = "team/ACTIVITY.md"
EV_RE = re.compile(r"^- (LEASE|RENEW|RELEASE) \| ([^|]+?) \| ([^|]+?) \| (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) JST \| (.*)$")
EXP_RE = re.compile(r"expires (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) JST")


def now() -> datetime:
    return datetime.now(JST).replace(microsecond=0)


def norm_key(k: str) -> str:
    return re.sub(r"\s+", "-", k.strip().lower()).replace("|", "/")


def parse_ts(s: str) -> datetime:
    return datetime.strptime(s, FMT).replace(tzinfo=JST)


def events(text: str) -> list[dict]:
    out = []
    for i, ln in enumerate(text.splitlines()):
        m = EV_RE.match(ln.strip())
        if not m:
            continue
        kind, key, agent, ts, rest = m.groups()
        e = {"kind": kind, "key": norm_key(key), "agent": agent.strip(), "ts": parse_ts(ts), "rest": rest, "i": i}
        em = EXP_RE.search(rest)
        e["exp"] = parse_ts(em.group(1)) if em else None
        out.append(e)
    # time order; same second -> agent name, then file order (deterministic after a union merge)
    return sorted(out, key=lambda e: (e["ts"], e["agent"], e["i"]))


def state(text: str, at: datetime) -> dict[str, dict]:
    """key -> {'agent','exp','scope','since'} for leases still active at `at`."""
    held: dict[str, dict] = {}
    for e in events(text):
        cur = held.get(e["key"])
        live = cur is not None and cur["exp"] > e["ts"]
        if e["kind"] == "LEASE":
            if live and cur["agent"] != e["agent"]:
                continue  # someone else holds it: this lease lost
            parts = [p.strip() for p in e["rest"].split("|")]
            held[e["key"]] = {"agent": e["agent"], "exp": e["exp"], "since": e["ts"],
                              "scope": parts[1] if len(parts) > 1 else ""}
        elif e["kind"] == "RENEW" and live and cur["agent"] == e["agent"] and e["exp"]:
            cur["exp"] = e["exp"]
        elif e["kind"] == "RELEASE" and cur is not None and cur["agent"] == e["agent"]:
            held.pop(e["key"], None)
    return {k: v for k, v in held.items() if v["exp"] > at}


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def append(repo: Path, rel: str, line: str) -> None:
    p = repo / rel
    t = p.read_text(encoding="utf-8") if p.exists() else ""
    if t and not t.endswith("\n"):
        t += "\n"
    p.write_text(t + line + "\n", encoding="utf-8")


def sync(repo: Path, msg: str, use_git: bool) -> None:
    if not use_git:
        return
    git(repo, "add", CLAIMS, ACTIVITY)
    git(repo, "commit", "-q", "-m", msg)
    for _ in range(6):
        if git(repo, "push", "-q", "origin", "HEAD:main").returncode == 0:
            return
        git(repo, "pull", "-q", "--rebase", "origin", "main")
    raise SystemExit("push failed after 6 tries; nothing is claimed until it is on main")


def pull(repo: Path, use_git: bool) -> None:
    if not use_git:
        return
    br = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if br != "main":
        # Claims must land on main, and pushing a feature branch's commits to main is never OK.
        raise SystemExit(f"claim.py runs in a main checkout (now on '{br}'). "
                         "Use: git worktree add ../anicca-ops-main main  then  --repo ../anicca-ops-main")
    git(repo, "pull", "-q", "--rebase", "origin", "main")


def text_of(repo: Path) -> str:
    p = repo / CLAIMS
    return p.read_text(encoding="utf-8") if p.exists() else ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "check", "claim", "renew", "release"])
    ap.add_argument("key", nargs="?")
    ap.add_argument("--agent")
    ap.add_argument("--scope", default="")
    ap.add_argument("--link", default="-")
    ap.add_argument("--ttl", type=int, default=DEFAULT_TTL_MIN)
    ap.add_argument("--status", choices=["DONE", "HANDOFF", "DROP"], default="DONE")
    ap.add_argument("--note", default="")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--no-git", action="store_true")
    a = ap.parse_args(argv)
    repo, use_git = Path(a.repo), not a.no_git
    pull(repo, use_git)
    t = now()
    live = state(text_of(repo), t)

    if a.cmd == "list":
        for k, v in sorted(live.items(), key=lambda kv: kv[1]["exp"]):
            print(f"{k}\t{v['agent']}\tuntil {v['exp'].strftime('%H:%M')} JST\t{v['scope']}")
        print(f"{len(live)} active lease(s)")
        return 0
    if not a.key:
        print("key required", file=sys.stderr)
        return 2
    key = norm_key(a.key)
    cur = live.get(key)
    if a.cmd == "check":
        if cur:
            print(f"HELD {key} by {cur['agent']} until {cur['exp'].strftime(FMT)} JST: {cur['scope']}")
            return 3
        print(f"FREE {key}")
        return 0
    if not a.agent:
        print("--agent required", file=sys.stderr)
        return 2
    ttl = max(5, min(a.ttl, MAX_TTL_MIN))
    exp = (t + timedelta(minutes=ttl)).strftime(FMT)
    stamp = t.strftime(FMT)

    if a.cmd == "claim":
        if cur and cur["agent"] != a.agent:
            print(f"HELD {key} by {cur['agent']} until {cur['exp'].strftime(FMT)} JST — pick another task", file=sys.stderr)
            return 3
        scope = (a.scope or "-").replace("|", "/")
        append(repo, CLAIMS, f"- LEASE | {key} | {a.agent} | {stamp} JST | expires {exp} JST | {scope} | {a.link}")
        append(repo, ACTIVITY, f"- {t.strftime('%Y-%m-%d %H:%M')} JST | @{a.agent} | CLAIM | {key} until {exp[11:16]} JST | {scope} | {a.link}")
        sync(repo, f"claim: {a.agent} {key}", use_git)
        pull(repo, use_git)
        win = state(text_of(repo), now()).get(key)
        if not win or win["agent"] != a.agent:  # lost a same-time race after the union merge
            who = win["agent"] if win else "?"
            append(repo, CLAIMS, f"- RELEASE | {key} | {a.agent} | {now().strftime(FMT)} JST | DROP | lost race to {who}")
            sync(repo, f"claim: {a.agent} lost {key} to {who}", use_git)
            print(f"LOST {key} to {who} — pick another task", file=sys.stderr)
            return 3
        print(f"CLAIMED {key} by {a.agent} until {exp} JST")
        return 0
    if a.cmd == "renew":
        if not cur or cur["agent"] != a.agent:
            print(f"not your lease: {key} (claim it again if it is free)", file=sys.stderr)
            return 3
        append(repo, CLAIMS, f"- RENEW | {key} | {a.agent} | {stamp} JST | expires {exp} JST")
        sync(repo, f"claim: renew {a.agent} {key}", use_git)
        print(f"RENEWED {key} until {exp} JST")
        return 0
    # release
    if cur and cur["agent"] != a.agent:
        print(f"not your lease: {key} is held by {cur['agent']}", file=sys.stderr)
        return 3
    note = (a.note or "-").replace("\n", " ")
    append(repo, CLAIMS, f"- RELEASE | {key} | {a.agent} | {stamp} JST | {a.status} | {note}")
    append(repo, ACTIVITY, f"- {t.strftime('%Y-%m-%d %H:%M')} JST | @{a.agent} | {a.status} | {key} | {note}")
    sync(repo, f"claim: release {a.agent} {key} {a.status}", use_git)
    print(f"RELEASED {key} ({a.status})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
