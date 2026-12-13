#!/usr/bin/env python3
"""LLM-free synthetic uptime monitor for the Manager mascot chat (T1213-1425).

成田さん t5284u: "Mascot is not talking back on real app". We must detect a silent
mascot within minutes, never from a user telling us. This probe plays a real guest
conversation against the live relay exactly as the iOS app does, and records whether
the mascot answered.

What it does (one pass):

  1. best-effort GET {origin}/health (relay warm-up; result unused, not timed)
  2. POST {base}/auth/guest {"device_id":"synthetic-monitor"}  -> Bearer token
  3. POST {base}/manager/chat  x4 real turns:
       - "Feeling low"  (ja-JP context)
       - "Feeling low"  (en-US context)
       - "Later"        (ja-JP)  )
       - "Feeling low"  (ja-JP)  )  back-to-back, 300 ms apart
  4. Writes team/health/manager-chat.json (last_ok, last_fail, p50/p95 ms, consecutive_fails)
  5. On the 2nd consecutive fail: appends an ALERT line to team/ACTIVITY.md and posts the
     company Telegram group, then re-alerts hourly while still down.

A turn FAILS if status != 200, the "reply" is empty, or the turn took longer than
--max-latency seconds (default 10). "total >10s" is read per turn: a single chat answer
that takes longer than 10 s is the user-facing "mascot is silent" case, so each call is
timed on its own (the whole multi-turn run may take longer than 10 s by design).

No LLM call, API key, or paid compute happens in this script. It only calls the same
public guest-auth and chat routes the shipped app calls.

Usage:
  python3 team/scripts/manager_chat_synth.py                 # one pass, writes health json
  python3 team/scripts/manager_chat_synth.py --json          # also print a machine summary
  python3 team/scripts/manager_chat_synth.py --commit        # persist the health file on a
                                                             #   status change or alert only
  python3 team/scripts/manager_chat_synth.py --no-alert      # never touch ACTIVITY/Telegram
  python3 team/scripts/manager_chat_synth.py --base URL --max-latency 10 --timeout 20

Exit: 0 = mascot answered every turn; 1 = a turn failed (mascot silent / slow).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_BASE = "https://anicca-production.up.railway.app/api"
DEVICE_ID = "synthetic-monitor"
MAX_LATENCY_DEFAULT = 10.0   # seconds; a slower single answer is "silent" to a user
TIMEOUT_DEFAULT = 20
RECENT_CAP = 100             # rolling latency window for p50/p95
ALERT_EVERY = 12             # after the 2nd fail, re-alert every Nth fail (hourly @ 5-min)

JST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE_PATH = os.path.join(ROOT, "team", "health", "manager-chat.json")
ACTIVITY_PATH = os.path.join(ROOT, "team", "ACTIVITY.md")
TG_SCRIPT = os.path.join(ROOT, "team", "scripts", "tg_post.py")


class SynthError(Exception):
    """A structural failure (e.g. guest auth produced no token)."""


def now_jst() -> datetime:
    return datetime.now(JST)


def _iso(dt: datetime) -> str:
    return dt.astimezone(JST).strftime("%Y-%m-%dT%H:%M:%S%z")


def origin_of(base: str) -> str:
    """The scheme+host of the relay (drop a trailing /api) so {origin}/health is reachable."""
    b = base.rstrip("/")
    return b[:-4] if b.endswith("/api") else b


def _http_post(url, body, headers=None, timeout=TIMEOUT_DEFAULT):
    """POST JSON. Returns (status:int|None, text:str). None status = transport error."""
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.getcode(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:
            return e.code, ""
    except Exception as e:  # noqa: BLE001 - network layer, reported not raised
        return None, "%s: %s" % (type(e).__name__, e)


def _http_get(url, timeout=TIMEOUT_DEFAULT):
    """Best-effort GET, returns (status:int|None, text). Used only for warm-up."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.getcode(), r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return None, "%s: %s" % (type(e).__name__, e)


def guest_token(base, device_id, post=_http_post, timeout=TIMEOUT_DEFAULT):
    status, text = post(base.rstrip("/") + "/auth/guest", {"device_id": device_id}, None, timeout)
    if status != 200:
        raise SynthError("guest_auth_http_%s" % status)
    try:
        tok = (json.loads(text) or {}).get("token")
    except (ValueError, TypeError):
        tok = None
    if not tok:
        raise SynthError("guest_auth_no_token")
    return tok


def send_chat(base, token, message, ctx, post=_http_post, timeout=TIMEOUT_DEFAULT,
              max_latency=MAX_LATENCY_DEFAULT, clock=time.perf_counter):
    """One chat turn. ok only when 200, non-empty reply, and the turn is not slow."""
    t0 = clock()
    status, text = post(
        base.rstrip("/") + "/manager/chat",
        {"message": message, "context": ctx},
        {"Authorization": "Bearer " + token},
        timeout,
    )
    ms = (clock() - t0) * 1000.0
    reply = ""
    if status == 200:
        try:
            reply = ((json.loads(text) or {}).get("reply") or "").strip()
        except (ValueError, TypeError):
            reply = ""
    if status is None:
        reason = "transport_error"
    elif status != 200:
        reason = "http_%s" % status
    elif not reply:
        reason = "empty_reply"
    elif ms > max_latency * 1000.0:
        reason = "slow_%dms_gt_%dms" % (round(ms), round(max_latency * 1000.0))
    else:
        reason = "ok"
    return {
        "message": message,
        "locale": (ctx or {}).get("locale"),
        "status": status,
        "ms": int(round(ms)),
        "reply_len": len(reply),
        "ok": reason == "ok",
        "reason": reason,
    }


def percentile(values, p):
    """Linear-interpolation percentile over a non-empty list; None when empty."""
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return int(round(s[int(k)]))
    return int(round(s[lo] * (hi - k) + s[hi] * (k - lo)))


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            return d
    except (OSError, ValueError):
        pass
    return {}


def save_state(path, state):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def fire_alert(text, activity_path=ACTIVITY_PATH, tg=True, now=None):
    """Append one ALERT line to ACTIVITY.md and post the Telegram company group.

    Both halves are fail-soft: an alert that cannot be delivered must never crash the
    monitor or hide a later pass. Returns what each rail did.
    """
    stamp = (now or now_jst()).strftime("%Y-%m-%d %H:%M")
    res = {"activity": "skipped", "telegram": "skipped"}
    try:
        d = os.path.dirname(activity_path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(activity_path, "a", encoding="utf-8") as f:
            f.write("- %s JST | @command-code | ALERT | %s\n" % (stamp, text))
        res["activity"] = "appended"
    except OSError as e:
        res["activity"] = "failed:%s" % type(e).__name__
    if tg:
        try:
            p = subprocess.run(
                [sys.executable, TG_SCRIPT, "--as", "command-code", text],
                capture_output=True, text=True, timeout=60,
            )
            res["telegram"] = "sent" if p.returncode == 0 else "failed:rc%d" % p.returncode
        except Exception as e:  # noqa: BLE001
            res["telegram"] = "failed:%s" % type(e).__name__
    return res


def git_persist(paths, message, root=ROOT):
    """Commit ONLY these paths and push (used on status change / alert, never every run).

    Mirrors sns_posting_watchdog: commit the named paths alone (other dirt is untouched),
    then push; on a rejected push, fetch and rebase -X theirs and retry. Designed to run
    from a dedicated, non-shared worktree so the state file never blocks anyone's pull."""
    identity = ["-c", "user.name=manager-chat-synth", "-c", "user.email=synth@anicca.local"]
    try:
        subprocess.run(["git", "-C", root, "add", "--", *paths],
                       check=True, capture_output=True, timeout=60)
        if subprocess.run(["git", "-C", root, "status", "--porcelain", "--", *paths],
                          capture_output=True, text=True, timeout=60).stdout.strip() == "":
            return "noop"
        c = subprocess.run(["git", *identity, "-C", root, "commit", "--only", "-m", message, *paths],
                           capture_output=True, text=True, timeout=60)
        if c.returncode != 0:
            return "commit_failed"
        for _ in range(6):
            p = subprocess.run(["git", "-C", root, "push", "-q", "origin", "HEAD:main"],
                               capture_output=True, text=True, timeout=120)
            if p.returncode == 0:
                return "pushed"
            subprocess.run(["git", "-C", root, "fetch", "-q", "origin", "main"],
                           capture_output=True, timeout=120)
            r = subprocess.run(["git", "-C", root, "rebase", "-X", "theirs", "origin/main"],
                               capture_output=True, timeout=120)
            if r.returncode != 0:
                subprocess.run(["git", "-C", root, "rebase", "--abort"],
                               capture_output=True, timeout=60)
                return "push_rejected"
        return "push_rejected"
    except Exception as e:  # noqa: BLE001
        return "error:%s" % type(e).__name__


def run_once(base=DEFAULT_BASE, state_path=STATE_PATH, device_id=DEVICE_ID,
             post=_http_post, get=_http_get, timeout=TIMEOUT_DEFAULT,
             max_latency=MAX_LATENCY_DEFAULT, warmup=True, clock=time.perf_counter,
             sleep=time.sleep, now=now_jst, alert_fn=None):
    """One monitoring pass. Returns the updated health state dict."""
    state = load_state(state_path)
    state.setdefault("last_ok", None)
    state.setdefault("last_fail", None)
    prev_status = state.get("status")
    calls = []
    run_error = None
    warm = None

    if warmup:
        warm = get(origin_of(base) + "/health", timeout=max(timeout, 30))[0]

    token = None
    try:
        token = guest_token(base, device_id, post=post, timeout=timeout)
    except SynthError as e:
        run_error = str(e)

    if token:
        ja = {"locale": "ja-JP", "channel": "chat", "mood": "low"}
        en = {"locale": "en-US", "channel": "chat", "mood": "low"}
        calls.append(send_chat(base, token, "Feeling low", ja, post, timeout, max_latency, clock))
        calls.append(send_chat(base, token, "Feeling low", en, post, timeout, max_latency, clock))
        # back-to-back: "Later" then "Feeling low" 300 ms later (rapid second turn must still answer)
        calls.append(send_chat(base, token, "Later", ja, post, timeout, max_latency, clock))
        sleep(0.3)
        calls.append(send_chat(base, token, "Feeling low", ja, post, timeout, max_latency, clock))

    passed = run_error is None and bool(calls) and all(c["ok"] for c in calls)
    stamp = _iso(now())

    lat = [c["ms"] for c in calls if c["status"] is not None]
    window = list(state.get("recent_latencies_ms") or []) + lat
    window = window[-RECENT_CAP:]

    state.update({
        "service": "manager-chat",
        "probe": "manager_chat_synth",
        "base": base,
        "updated_at": stamp,
        "last_run": stamp,          # heartbeat for cron_drift_check --heartbeat
        "runs_total": int(state.get("runs_total", 0)) + 1,
        "recent_latencies_ms": window,
        "latency_ms": {
            "last": calls[-1]["ms"] if calls else None,
            "p50": percentile(window, 50),
            "p95": percentile(window, 95),
            "n": len(window),
        },
        "warmup_health": warm,
    })

    alert_fired = False
    if passed:
        state["status"] = "ok"
        state["last_ok"] = stamp
        state["consecutive_fails"] = 0
        state["last_error"] = None
        state["last_reasons"] = [c["reason"] for c in calls]
    else:
        cf = int(state.get("consecutive_fails", 0)) + 1
        state["status"] = "fail"
        state["last_fail"] = stamp
        state["consecutive_fails"] = cf
        state["last_error"] = run_error or next(
            (c["reason"] for c in calls if not c["ok"]), "unknown")
        state["last_reasons"] = [c["reason"] for c in calls]
        # alert at the 2nd consecutive fail, then hourly (every ALERT_EVERY) while still down
        if alert_fn is not None and cf >= 2 and (cf == 2 or cf % ALERT_EVERY == 0):
            p50 = state["latency_ms"]["p50"]
            text = ("manager-chat synth: %d consecutive FAILs — mascot not replying. "
                    "reason=%s last_ok=%s p50=%sms. P0 (成田さん t5284u)."
                    % (cf, state["last_error"], state.get("last_ok") or "never",
                       p50 if p50 is not None else "?"))
            state["last_alert"] = {"at": stamp, "count": cf,
                                   "rails": alert_fn(text) or {}}
            alert_fired = True

    save_state(state_path, state)
    state["_passed"] = passed
    state["_status_changed"] = prev_status != state["status"]
    state["_alert_fired"] = alert_fired
    state["_calls"] = calls
    state["_warmup_health"] = warm
    return state


def _summary_line(state):
    lat = state.get("latency_ms", {})
    calls = state.get("_calls", [])
    per = " ".join("%s=%s/%sms" % (c["locale"] or "?", c["reason"], c["ms"]) for c in calls) or "no-calls"
    verdict = "OK" if state.get("_passed") else "FAIL"
    return ("RESULT manager-chat %s status=%s consecutive_fails=%s p50=%sms p95=%sms "
            "last_ok=%s last_fail=%s alert=%s | %s"
            % (verdict, state.get("status"), state.get("consecutive_fails"),
               lat.get("p50"), lat.get("p95"),
               state.get("last_ok"), state.get("last_fail"),
               state.get("_alert_fired"), per))


def main(argv=None):
    ap = argparse.ArgumentParser(description="LLM-free synthetic monitor for Manager mascot chat")
    ap.add_argument("--base", default=os.environ.get("MANAGER_CHAT_BASE", DEFAULT_BASE))
    ap.add_argument("--state", default=STATE_PATH)
    ap.add_argument("--device-id", default=DEVICE_ID)
    ap.add_argument("--max-latency", type=float, default=MAX_LATENCY_DEFAULT,
                    help="seconds; a slower single answer counts as FAIL (default 10)")
    ap.add_argument("--timeout", type=float, default=TIMEOUT_DEFAULT)
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--no-alert", action="store_true",
                    help="never append ACTIVITY or post Telegram (still records state)")
    ap.add_argument("--commit", action="store_true",
                    help="commit+push the health file on a status change or alert only")
    ap.add_argument("--json", action="store_true", help="also print a machine JSON summary")
    a = ap.parse_args(argv)

    alert_fn = None if a.no_alert else (lambda text: fire_alert(text))
    state = run_once(
        base=a.base, state_path=a.state, device_id=a.device_id,
        timeout=a.timeout, max_latency=a.max_latency, warmup=not a.no_warmup,
        alert_fn=alert_fn,
    )

    if a.commit and (state["_status_changed"] or state["_alert_fired"]):
        paths = [os.path.relpath(a.state, ROOT)]
        if state["_alert_fired"]:
            paths.append(os.path.relpath(ACTIVITY_PATH, ROOT))
        state["_commit"] = git_persist(
            paths, "manager-chat-synth: %s (consecutive_fails=%s)"
            % (state["status"], state.get("consecutive_fails")))

    print(_summary_line(state))
    if a.json:
        machine = {k: v for k, v in state.items() if not k.startswith("_")}
        print(json.dumps(machine, ensure_ascii=False, sort_keys=True))
    return 0 if state.get("_passed") else 1


if __name__ == "__main__":
    sys.exit(main())
