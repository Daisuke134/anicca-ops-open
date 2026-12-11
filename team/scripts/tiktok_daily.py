#!/usr/bin/env python3
"""TikTok daily loop (owner: opencode). Runs with no Muse, no human.

For each focus account in team/distribution/shortform/tiktok-queue.json:
  - skip if an item for that account is already used today (JST)
  - take the first unused item, render its media if the item is a card carousel
  - post it through team/scripts/tiktok_post.py (which runs the hard post-gate twice)
  - mark the item used_on=<today>, append a POSTED line to team/ACTIVITY.md
  - optionally commit + push (--push) so the claim/ACTIVITY is visible to the team

Before each publish a POST-CLAIM must exist in team/CLAIMS.md on main for that account
(team/scripts/post-gate.py refuses otherwise). The loop writes the claim itself when --claim
is given and pushes it first; run it that way in a scheduled job.

Examples:
  python3 team/scripts/tiktok_daily.py --dry-run
  python3 team/scripts/tiktok_daily.py --claim --push
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUEUE = os.path.join(ROOT, "team", "distribution", "shortform", "tiktok-queue.json")
CLAIMS = os.path.join(ROOT, "team", "CLAIMS.md")
ACTIVITY = os.path.join(ROOT, "team", "ACTIVITY.md")
POST = os.path.join(ROOT, "team", "scripts", "tiktok_post.py")
CARDS = os.path.join(ROOT, "team", "scripts", "tiktok_buddha_cards.py")
JST = dt.timezone(dt.timedelta(hours=9))


def now() -> dt.datetime:
    return dt.datetime.now(JST)


def sh(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def push(msg: str, attempts: int = 4) -> bool:
    """Commit + push queue/ACTIVITY/ledger to origin/main, retrying the fetch/rebase/push cycle.

    2026-12-09 T1209-1123-TAKEOVER-TIKTOK: the box cron resets posting-wt to origin/main before each
    run, so a post made but whose evidence never reaches main is discarded and re-posted on the next
    2h retry slot (measured 12-09: identical captions published twice per account because a slideshow
    failure kept rc!=0 and the old end-of-run gate skipped the push entirely). The rebase can also
    lose a push race to another worker's commit, so retry the whole cycle instead of giving up on the
    first non-fast-forward.
    """
    for _ in range(attempts):
        if sh(["git", "add", "-A"]).returncode != 0:
            return False
        sh(["git", "commit", "-q", "-m", msg + "\n\nAgent: opencode"])
        sh(["git", "fetch", "-q", "origin", "main"])
        if sh(["git", "rebase", "-q", "--autostash", "origin/main"]).returncode != 0:
            sh(["git", "rebase", "--abort"])
            continue
        if sh(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0:
            return True
    return False


def checkout_staleness(root: str) -> tuple[bool, str]:
    """(stale, detail) for the posting checkout.

    2026-12-09 T1209-1315-SNSRECOVERY-ANICCASLIDES: the box cron is
    ``cd posting-wt && git fetch origin main && git reset --hard origin/main; flock ... tiktok_daily.py``
    — the ``;`` means the poster runs even when the fetch/reset fails, from whatever checkout state
    exists. posting-wt is branch-switched by the backup pass (measured: on ``backup/2026-12-09-posting-wt``,
    101 commits behind origin/main, the T1209-1215 upload retry absent), so a fetch hiccup at post time
    would run stale code + a stale queue. This is the same stranded-checkout class that blacked out the
    YouTube lane (T1207-1023). Refuse to post when HEAD is *positively behind* origin/main; allow when the
    refs cannot be resolved (git broken -> the post would fail anyway) or HEAD is equal/ahead.
    """
    def rev(spec: str) -> str:
        r = subprocess.run(["git", "-C", root, "rev-parse", spec], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""

    head, om = rev("HEAD"), rev("origin/main")
    if not head or not om:
        return False, f"git refs unavailable (HEAD={head!r} origin/main={om!r})"
    if head == om:
        return False, "HEAD==origin/main"
    behind = subprocess.run(["git", "-C", root, "rev-list", "--count", f"{head}..{om}"],
                            capture_output=True, text=True)
    n = behind.stdout.strip() if behind.returncode == 0 else ""
    if n.isdigit() and int(n) > 0:
        return True, f"HEAD {head[:10]} is {n} behind origin/main {om[:10]} (cron fetch/reset did not run)"
    return False, f"HEAD {head[:10]} != origin/main {om[:10]} but not behind (allowed)"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--claim", action="store_true", help="write POST-CLAIM rows and push before posting")
    a.add_argument("--push", action="store_true", help="commit + push queue/ACTIVITY after posting")
    a.add_argument("--account", default="", help="only this account")
    a.add_argument("--poster", default="opencode", help="owner in post-gate-owners; 2026-12-05 参謀: grok-sanbo backup owns most TikTok rows")
    args = a.parse_args()

    if not args.dry_run:
        stale, detail = checkout_staleness(ROOT)
        if stale:
            print(f"BLOCKED: posting checkout is stale — {detail}. Refusing to post stale code/queue "
                  f"(run `git fetch origin main && git reset --hard origin/main` first).")
            return 3
        print(f"checkout: {detail}")

    today = now().strftime("%Y-%m-%d")
    stamp = now().strftime("%Y-%m-%d %H:%M JST")
    q = json.load(open(QUEUE, encoding="utf-8"))
    accounts = [args.account] if args.account else q["focus_accounts"]

    todo = []
    for acct in accounts:
        items = [i for i in q["items"] if i["account"] == acct]
        if any(i.get("used_on") == today for i in items):
            print(f"SKIP {acct}: already posted today")
            continue
        fresh = [i for i in items if not i.get("used_on")]
        # 2026-12-12 t5054u: no legacy card-carousel slideshows; only mascot / real demo video (mp4) items.
        if not os.environ.get("ALLOW_SLIDESHOW"):
            fresh = [i for i in fresh if not (i.get("photo") or i.get("cards_from"))]
        if not fresh:
            print(f"SKIP {acct}: queue empty — add an item to {QUEUE}")
            continue
        todo.append(fresh[0])

    if not todo:
        print("NOTHING_TO_DO")
    else:
        for item in todo:
            print(f"QUEUED {item['id']} -> {item['account']}")

    if args.claim and todo:  # also allowed with --dry-run, so the claim path can be tested without publishing
        with open(CLAIMS, "a", encoding="utf-8") as fh:
            for item in todo:
                fh.write(f"- POST-CLAIM | {stamp} | {args.poster} | tiktok:{item['account']} | create | {item['source_url']}\n")
        if not push(f"{args.poster}: POST-CLAIM tiktok daily loop {today}"):
            print("BLOCKED: could not push POST-CLAIM")
            return 2

    rc = 0
    for item in todo:
        media = item.get("media", [])
        if item.get("cards_from"):
            out_dir = os.path.join(ROOT, "assets", "tiktok", "buddha-cards", item["id"])
            built = sh([sys.executable, CARDS, "--lines-file", os.path.join(ROOT, item["cards_from"]),
                        "--out-dir", out_dir])
            if built.returncode != 0:
                print(f"BLOCKED {item['id']}: card render failed: {built.stderr[:300]}")
                rc = 2
                continue
            media = json.loads(built.stdout)["cards"]
        cap = os.path.join(ROOT, "work-tmp", f"tt-cap-{item['id']}.txt")
        os.makedirs(os.path.dirname(cap), exist_ok=True)
        open(cap, "w", encoding="utf-8").write(item["caption"].strip() + "\n")
        cmd = [sys.executable, POST, "--account", item["account"], "--caption-file", cap,
               "--source-url", item["source_url"], "--title", item.get("title", ""),
               "--media", *media]
        cmd[2:2] = ["--poster", args.poster]  # 2026-12-05 参謀
        if item.get("photo"):
            cmd.append("--photo")
        if item.get("cover_ms"):
            cmd += ["--cover-ms", str(item["cover_ms"])]
        if args.dry_run:
            cmd.append("--dry-run")
        print("RUN", item["id"])
        res = sh(cmd)
        sys.stdout.write(res.stdout)
        sys.stderr.write(res.stderr)
        if res.returncode != 0:
            print(f"FAILED {item['id']} rc={res.returncode}")
            rc = 2
            continue
        postiz_id = ""
        for line in res.stdout.splitlines():
            if line.startswith("POSTED_OR_SCHEDULED "):
                try:
                    postiz_id = json.loads(line.split(" ", 1)[1]).get("id") or ""
                except Exception:
                    pass
        if args.dry_run:
            continue
        item["used_on"] = today
        with open(ACTIVITY, "a", encoding="utf-8") as fh:
            fh.write(f"- {stamp} | @{args.poster} | POSTED | tiktok:{item['account']} — {item['title'] or item['id']}"
                     f"（Postiz `{postiz_id}`）。勝者原典 {item['source_url']} 。loop: team/scripts/tiktok_daily.py"
                     f" | {item['source_url']}\n")
        with open(QUEUE, "w", encoding="utf-8") as fh:
            json.dump(q, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print(f"POSTED {item['account']} postiz={postiz_id}")

    # LinkedIn presence lane (T1211-0000-SNSRECOVERY-DAISUKENARIT). @daisuke-narita is judged as
    # PRESENCE:72 by the SNS watchdog but has no per-slot scheduler; three recovery incidents in a
    # row ended in a manual handoff nobody ran. This installed cron already runs 5x/day, so it
    # lands the presence post from the committed draft queue when one is owed. Failures are
    # isolated from the TikTok result (rc is OR-ed, never masks a completed post).
    if not args.account:
        li_cmd = [sys.executable, os.path.join(os.path.dirname(POST), "linkedin_presence.py"),
                  "--poster", args.poster]
        if args.dry_run:
            li_cmd.append("--dry-run")
        print("RUN linkedin-presence")
        li = sh(li_cmd)
        sys.stdout.write(li.stdout)
        sys.stderr.write(li.stderr)
        if li.returncode != 0:
            print(f"FAILED linkedin-presence rc={li.returncode}")
            rc = rc or 2

    # Always push the evidence when --push, even if one account failed. The old `and rc == 0` gate
    # meant a single failing account (e.g. a slideshow upload timeout) skipped the push for every
    # SUCCESSFUL account too, so their used_on/ACTIVITY/ledger stayed only in the reset worktree and
    # the same items were re-posted on the next 2h slot (2026-12-09 duplicate TikTok posts).
    if args.push and not args.dry_run:
        if not push(f"opencode: TikTok daily loop {today} (queue + ACTIVITY)"):
            print("BLOCKED: evidence push failed — posts may have landed but queue/ACTIVITY/ledger "
                  "are not on main, so a retry slot would re-post them")
            return 4
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
