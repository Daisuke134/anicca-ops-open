#!/usr/bin/env python3
"""Mirror new team/ACTIVITY.md lines (the company log) from GitHub main to the Telegram group as a batched digest.
成田さん t4817u: all logs/traces/outbox go to Telegram too. Secrets are redacted/refused; lines truncated to 220 chars.
Run: cron every 15 min on the 参謀 box:  python3 team/scripts/tg_mirror.py [--dry]
State: /workspace/state/tg_mirror_seen (hashes of mirrored lines). First run seeds state (no backfill flood) unless --backfill N.
"""
import hashlib, os, re, subprocess, sys, json
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import tg_post
REPO = os.environ.get("MIRROR_REPO", "/tmp/rr2/anicca-ops")
ST = "/workspace/state/tg_mirror_seen"; os.makedirs("/workspace/state", exist_ok=True)
dry = "--dry" in sys.argv
subprocess.run(["git","-C",REPO,"fetch","-q","origin","main"],timeout=120)
txt = subprocess.check_output(["git","-C",REPO,"show","origin/main:team/ACTIVITY.md"]).decode("utf-8","ignore")
lines = [l.strip() for l in txt.splitlines() if l.strip().startswith(("-","|","20")) or re.match(r"^\d",l.strip())]
h = lambda l: hashlib.sha1(l.encode()).hexdigest()[:12]
seen = set(open(ST).read().split()) if os.path.exists(ST) else None
if seen is None:
    open(ST,"w").write("\n".join(h(l) for l in lines)); print("seeded", len(lines)); sys.exit()
new = [l for l in lines if h(l) not in seen]
out = []
for l in new:
    l = re.sub(r"(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{16,}|\b\d{8,10}:[A-Za-z0-9_-]{30,})", "[redacted]", l)
    if tg_post.SECRET.search(l): continue
    out.append(l[:220])
print("new", len(new), "send", len(out))
if not dry and out:
    for i in range(0, len(out), 12):
        chunk = out[i:i+12]
        r = tg_post.send("activity-log", "\n".join(chunk), "general")
        if not r.get("ok"): print("send failed", r.get("description")); sys.exit(1)
open(ST,"a").write("\n"+"\n".join(h(l) for l in new))
