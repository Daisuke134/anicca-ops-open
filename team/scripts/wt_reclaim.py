#!/usr/bin/env python3
"""Reclaim disk: list /workspace/*wt* git worktrees that are clean, fully pushed,
not referenced by crontab/systemd/running processes, and untouched for >=6h.
Usage: wt_reclaim.py [--apply]"""
import os, subprocess, sys, time, glob
APPLY = "--apply" in sys.argv
def sh(c, cwd=None):
    r = subprocess.run(c, shell=True, cwd=cwd, capture_output=True, text=True); return r.returncode, r.stdout.strip()
_, cron = sh("crontab -l 2>/dev/null; cat /etc/cron.d/* 2>/dev/null; ps -eo args")
now = time.time(); out = []
for d in sorted(glob.glob("/workspace/*")):
    n = os.path.basename(d)
    if not os.path.isdir(d) or not os.path.exists(os.path.join(d, ".git")) or n == "anicca-ops-main": continue
    if not ("wt" in n or n.startswith("growth-")): continue
    if d in cron or n in cron: out.append((n, "SKIP referenced")); continue
    rc, st = sh("git status --porcelain --untracked-files=no", d)
    if rc or st: out.append((n, "SKIP dirty/err")); continue
    rc, ah = sh("git rev-list --count @{u}..HEAD 2>/dev/null || echo NOUP", d)
    if ah not in ("0",):
        rc2, br = sh("git branch -r --contains HEAD | head -1", d)
        if not br: out.append((n, f"SKIP unpushed({ah})")); continue
    _, m = sh("find . -path ./.git -prune -o -type f -mmin -360 -print -quit", d)
    if m: out.append((n, "SKIP recent")); continue
    _, sz = sh(f"du -xsh {d} | cut -f1")
    if APPLY:
        rc, o = sh(f"git -C /workspace/anicca-ops-main worktree remove --force {d} 2>&1 || git -C {d} worktree remove --force {d} 2>&1")
        out.append((n, f"REMOVED {sz}" if not os.path.exists(d) else f"FAIL {o[:80]}"))
    else: out.append((n, f"CANDIDATE {sz}"))
for n, s in out: print(n, s)
sh("git -C /workspace/anicca-ops-main worktree prune")
