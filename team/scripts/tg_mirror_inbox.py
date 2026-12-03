#!/usr/bin/env python3
"""Mirror newly added lines of team/inbox/*.md and team/outbox/** from GitHub main to Telegram, one post per agent file,
so every agent's traces appear in the group even if the agent does not call tg_post itself (成田さん t4818u).
Run: cron every 15 min.  State: /workspace/state/tg_mirror_inbox_sha (first run seeds). Secrets redacted/refused. --dry supported."""
import os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import tg_post
REPO = os.environ.get("MIRROR_REPO", "/tmp/rr2/anicca-ops"); ST = "/workspace/state/tg_mirror_inbox_sha"
dry = "--dry" in sys.argv
g = lambda *a: subprocess.check_output(["git","-C",REPO,*a],timeout=120).decode("utf-8","ignore")
subprocess.run(["git","-C",REPO,"fetch","-q","origin","main"],timeout=120)
head = g("rev-parse","origin/main").strip()
if not os.path.exists(ST): open(ST,"w").write(head); print("seeded", head[:8]); sys.exit()
base = open(ST).read().strip()
if base == head: print("no change"); sys.exit()
diff = g("diff","-U0",base,head,"--","team/inbox","team/outbox")
per, cur = {}, None
for l in diff.splitlines():
    m = re.match(r"\+\+\+ b/team/(inbox|outbox)/(.+?)(\.md)?$", l)
    if m: cur = m.group(2).split("/")[0][:40]; continue
    if l.startswith("+") and not l.startswith("+++") and cur and l[1:].strip():
        t = re.sub(r"(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{16,}|\b\d{8,10}:[A-Za-z0-9_-]{30,})","[redacted]",l[1:].strip())
        if not tg_post.SECRET.search(t): per.setdefault(cur, []).append(t[:200])
print({k: len(v) for k, v in per.items()})
if not dry:
    for ag, ls in per.items():
        for i in range(0, min(len(ls), 24), 8):
            r = tg_post.send(f"inbox:{ag}", "\n".join(ls[i:i+8]), "general")
            if not r.get("ok"): print("send failed", r.get("description")); sys.exit(1)
    open(ST,"w").write(head)
