#!/usr/bin/env python3
"""Can THIS host send a CrowdWorks message? One command, one named blocker.

Why this exists (T1212-1510-CW-OKUMURA02-SEND): client replies on CrowdWorks were
assigned to the @command-code box lane three times even though that lane cannot
reach crowdworks.jp at all — the box sandbox egress tunnel returns 403 for every
crowdworks.jp hostname while the site itself is up (measured 2026-12-12 15:2x
JST: host curl 403, Chrome profile 403, platform-side fetch 200). The assignment
kept re-created the same blocked task instead of routing the send to the rail
that owns a CrowdWorks session (@pickle / 参謀 Mac-mini browser).

This probe names the blocker in one line so a task writer can route the send
before the client waits:

  RESULT sendable=false blocker=egress_denied http=403
  RESULT sendable=false blocker=logged_out final=<url>
  RESULT sendable=true http=200

Exit 0 sendable, 1 egress denied (this host), 2 logged out, 3 unexpected.

`--check-inbox` is the ratchet for the other half of the mistake: even with this
probe available, a CrowdWorks send task was claimed on the same blocked lane
again at 16:47 JST because nothing checked the inbox. It scans the inboxes of the
lanes that run on this host and FAILS (exit 1) when one of their CrowdWorks lines
is claimed (`[~]`); an unclaimed assignment is printed as WARN only, so a stale
backlog copy cannot keep the gate permanently red.

Read-only. Never prints cookies, tokens or body content.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

PROBE_URL = "https://crowdworks.jp/messages"
PROBE_TIMEOUT = 20
LOGIN_PATH = "/login"
# A logged-in CrowdWorks page carries the worker dashboard chrome; the logged-out
# page is the login form. Body markers keep the check cheap and JS-free.
LOGGED_IN_MARKERS = ("mypage", "ログアウト", "メッセージ")
LOGGED_OUT_MARKERS = ("ログイン", "パスワード")

# Inboxes of the lanes that share this egress-blocked host. @pickle / @muse run
# elsewhere and own a working CrowdWorks session, so their lines are not faults.
BOX_LANES = ("command-code", "fo")
OPEN_LINE_RE = re.compile(r"^\s*-\s*\[([ ~])\]")
CW_LINK_RE = re.compile(r"crowdworks\.jp/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def default_proxy() -> str | None:
    for key in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
        val = os.environ.get(key)
        if val:
            return val
    # The box Chrome reaches the network through this local egress tunnel; using
    # it is the sanctioned route, not a bypass.
    try:
        import socket

        with socket.create_connection(("127.0.0.1", 8791), timeout=2):
            return "http://127.0.0.1:8791"
    except OSError:
        return None


def fetch(url: str, proxy: str | None, timeout: int = PROBE_TIMEOUT) -> dict:
    """Return {status, final_url, body} without following redirects.

    A 403 from the sandbox egress tunnel has no upstream `server` header; we use
    that only for the message, never for the verdict.
    """
    handlers = [_NoRedirect()]
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "ja-JP,ja;q=0.9",
        },
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            return {
                "status": resp.status,
                "final_url": resp.geturl(),
                "location": resp.headers.get("Location", ""),
                "body": resp.read(20000).decode("utf-8", "replace"),
            }
    except urllib.error.HTTPError as exc:
        location = exc.headers.get("Location", "") if exc.headers else ""
        body = ""
        try:
            body = exc.read(20000).decode("utf-8", "replace")
        except (http.client.HTTPException, OSError, ValueError):
            pass
        return {
            "status": exc.code,
            "final_url": url,
            "location": location,
            "body": body,
        }
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as exc:
        return {"status": 0, "final_url": url, "location": "", "body": "", "error": str(exc)}


def judge(result: dict) -> tuple[bool, str, int]:
    """(sendable, blocker, exit_code)."""
    status = result.get("status", 0)
    if status == 403:
        return False, "egress_denied", 1
    if status in (301, 302, 303, 307, 308):
        loc = result.get("location", "")
        if LOGIN_PATH in loc:
            return False, "logged_out", 2
        return True, "redirect_ok", 0
    if status == 200:
        body = result.get("body", "")
        if any(m in body for m in LOGGED_IN_MARKERS):
            return True, "ok", 0
        if any(m in body for m in LOGGED_OUT_MARKERS):
            return False, "logged_out", 2
        # A 200 that is neither the dashboard nor the login form is not proof of
        # a usable session (e.g. a JS-only error shell). Never call that sendable.
        return False, "unknown_page", 3
    if status == 0:
        return False, "network_unreachable", 3
    return False, f"http_{status}", 3


def scan_inbox_text(text: str) -> list[tuple[int, str, str]]:
    """(lineno, state, line) for every CrowdWorks task line in one inbox.

    state is "~" (claimed) or " " (open, unclaimed). A claimed line is a send in
    progress on this lane; an open line is an assignment that has not started.
    """
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        m = OPEN_LINE_RE.match(line)
        if not m or not CW_LINK_RE.search(line):
            continue
        hits.append((lineno, m.group(1), line.strip()))
    return hits


def check_inbox(inbox_dir: str, lanes: tuple[str, ...] = BOX_LANES) -> dict:
    claimed: list[tuple[str, int, str]] = []
    open_only: list[tuple[str, int, str]] = []
    for lane in lanes:
        path = Path(inbox_dir) / f"{lane}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, state, line in scan_inbox_text(text):
            row = (lane, lineno, line[:160])
            (claimed if state == "~" else open_only).append(row)
    return {"claimed": claimed, "open": open_only}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Probe whether this host can send on CrowdWorks.")
    ap.add_argument("--url", default=PROBE_URL)
    ap.add_argument("--proxy", default=None, help="http(s) proxy; default auto-detect")
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--check-inbox",
        action="store_true",
        help="fail if a CrowdWorks send is CLAIMED in a lane that runs on this blocked host",
    )
    ap.add_argument("--inbox-dir", default="team/inbox")
    args = ap.parse_args(argv)

    if args.check_inbox:
        res = check_inbox(args.inbox_dir)
        for lane, lineno, line in res["open"]:
            print(f"WARN unclaimed_cw_task {lane}.md:{lineno} {line}")
        for lane, lineno, line in res["claimed"]:
            print(f"MISROUTE claimed_cw_task {lane}.md:{lineno} {line}")
        print(
            "RESULT claimed_cw_tasks_on_blocked_lanes="
            f"{len(res['claimed'])} unclaimed={len(res['open'])}"
        )
        if res["claimed"]:
            print(
                "NEXT close it or hand the send to a CrowdWorks-session rail "
                "(@sanbou Mac-mini browser / @muse); this host returns 403."
            )
            return 1
        return 0

    proxy = args.proxy if args.proxy is not None else default_proxy()
    result = fetch(args.url, proxy)
    sendable, blocker, code = judge(result)

    if args.json:
        print(
            json.dumps(
                {
                    "sendable": sendable,
                    "blocker": blocker,
                    "http": result.get("status"),
                    "proxy": bool(proxy),
                    "final_url": result.get("final_url"),
                }
            )
        )
    else:
        print(
            f"RESULT sendable={str(sendable).lower()} blocker={blocker} "
            f"http={result.get('status')} proxy={'yes' if proxy else 'no'}"
        )
        if not sendable:
            print(
                "NEXT route the send to the rail that owns a CrowdWorks session "
                "(@pickle / 参謀 Mac-mini browser); do not re-assign it to this host."
            )
    return code


if __name__ == "__main__":
    sys.exit(main())
