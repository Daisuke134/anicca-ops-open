#!/usr/bin/env python3
"""Deterministic daemon: runs script-only jobs with zero LLM tokens.
Replaces Muse cron runs for jobs whose body was 'run this script'.
Logs to daemon.log; single-instance via lockfile. --once NAME for proof."""
import os, subprocess, sys, time
HOME = os.path.expanduser("~")
HF = f"{HOME}/workspace/goals/anicca-revenue-growth-as-life-manager/hidden_files"
JOBS = {  # name: (interval_sec, argv, cwd, timeout)
 "lane-supervisor": (900, ["python3","team/scripts/lane_supervisor.py"], f"{HOME}/workspace/anicca-ops-lanes", 240),
 "x402-watchdog": (1800, ["python3", f"{HF}/x402-permanent-watchdog.py"], HOME, 300),
 "e2e-gate-watchdog": (1800, ["python3", f"{HOME}/workspace/tools/e2e-gate/e2e_watchdog.py"], HOME, 600),
 "manager-health": (1800, ["python3","manager_health_check.py"], f"{HOME}/workspace/tools/manager-health", 600),
 "cli-lane-watchdog": (1800, ["bash", f"{HF}/cli-lane-watchdog.sh"], HOME, 600),
}
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daemon.log")
def run(name):
    _, argv, cwd, to = JOBS[name]
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        r = subprocess.run(argv, cwd=cwd, timeout=to, capture_output=True, text=True)
        line = f"{t} {name} exit={r.returncode} out={r.stdout.strip()[-200:]} err={r.stderr.strip()[-200:]}"
    except Exception as e:
        line = f"{t} {name} EXC {type(e).__name__}: {e}"
    open(LOG, "a").write(line + "\n"); print(line, flush=True)
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--once":
        run(sys.argv[2]); sys.exit(0)
    lock = LOG + ".lock"
    if os.path.exists(lock):
        try: os.kill(int(open(lock).read()), 0); print("already running"); sys.exit(0)
        except Exception: pass
    open(lock, "w").write(str(os.getpid()))
    nxt = {k: 0 for k in JOBS}
    while True:
        now = time.time()
        for k, (iv, *_ ) in JOBS.items():
            if now >= nxt[k]:
                run(k); nxt[k] = now + iv
        time.sleep(20)
