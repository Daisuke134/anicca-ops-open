#!/usr/bin/env python3
"""directory_submit.py — headless directory submissions (email / no-account form POST).

Job: `directory-submissions` in team/benchmark/recurring-jobs.csv (RULE API-CLI-FIRST).
The recurring action is: triage a directory's submit page, then submit the product
by its documented method. Historically that ran in the box browser (and the
email-only picks were handed to 参謀's rail and never sent). This script does the
headless part of the same job from our own rail:

  --triage            HTTP GET each pending submit_url, classify reachability
  --dry-run           print the exact email or form POST, 0 sends
  --send NAME         live: method=email -> company_mail.py send
                            method=http_form -> urlencoded POST
                            method=form/browser -> refused (exit 3, reason)
  --check             validate the plan + state (exit 1 on a bad entry)

The plan is data, not code: team/scripts/data/directory-plan.json. An entry is
one directory. Adding a directory is one JSON object; no script edit.

A method=email entry needs `to`, `subject` and `body_file` (path from repo root).
A method=http_form entry needs `post_url` and `fields` (str->str). Entries with
`status` != "pending" are never sent (idempotency); a successful send records
the name in team/state/directory-submit-state.json and is refused afterwards.
Login walls, Cloudflare challenges and captchas are honestly marked
`method=browser` with a `why`; no captcha or login bypass here.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_PLAN = os.path.join(ROOT, "team/scripts/data/directory-plan.json")
DEFAULT_STATE = os.path.join(ROOT, "team/state/directory-submit-state.json")
UA = "Mozilla/5.0 (compatible; anicca-directory-submit/1; +https://aniccaai.com)"
METHODS = ("email", "http_form", "form", "browser")


def _open(url: str, data: bytes | None = None, timeout: int = 20):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    if data is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    return urllib.request.urlopen(req, timeout=timeout)


def load_plan(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError("plan must be a list or {'items': [...]}")
    return items


def validate(items: list[dict]) -> list[str]:
    problems = []
    names = set()
    for i, it in enumerate(items):
        name = str(it.get("name") or "").strip()
        where = f"item[{i}] {name or '<unnamed>'}"
        if not name:
            problems.append(f"{where}: name is required")
        elif name in names:
            problems.append(f"{where}: duplicate name")
        names.add(name)
        method = str(it.get("method") or "").strip().lower()
        if method not in METHODS:
            problems.append(f"{where}: method must be one of {METHODS}, got {method!r}")
            continue
        status = str(it.get("status") or "pending").strip().lower()
        if status not in ("pending", "submitted", "blocked", "skipped"):
            problems.append(f"{where}: status must be pending|submitted|blocked|skipped")
        if method == "email":
            if not it.get("to"):
                problems.append(f"{where}: email needs to[]")
            if not it.get("subject"):
                problems.append(f"{where}: email needs subject")
            bf = it.get("body_file")
            if not bf:
                problems.append(f"{where}: email needs body_file")
            elif not os.path.exists(os.path.join(ROOT, bf)):
                problems.append(f"{where}: body_file not found: {bf}")
        if method == "http_form":
            if not it.get("post_url"):
                problems.append(f"{where}: http_form needs post_url")
            if not isinstance(it.get("fields"), dict) or not it["fields"]:
                problems.append(f"{where}: http_form needs a non-empty fields map")
        if method in ("form", "browser") and not it.get("why"):
            problems.append(f"{where}: method={method} needs a why (what blocks headless)")
    return problems


def classify(code: int, body: str, location: str = "") -> str:
    text = (body or "").lower()
    if "cloudflare" in text or "challenge-platform" in text or "cf-challenge" in text:
        return "blocked"
    if code in (401, 403):
        return "login_wall"
    if code == 429:
        return "rate_limited"
    if 200 <= code < 300:
        return "reachable"
    if 300 <= code < 400:
        return "redirect"
    if code >= 500:
        return "blocked"
    return "error"


def triage_one(item: dict, opener=None) -> dict:
    opener = opener or _open
    url = item.get("submit_url") or item.get("post_url") or ""
    if not url:
        return {"name": item.get("name"), "result": "no_url"}
    try:
        resp = opener(url)
        code = int(getattr(resp, "status", None) or resp.getcode())
        raw = resp.read(64_000) if hasattr(resp, "read") else b""
        body = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw or "")
        return {"name": item.get("name"), "url": url, "code": code,
                "result": classify(code, body, resp.headers.get("Location", "") if hasattr(resp, "headers") else "")}
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(64_000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return {"name": item.get("name"), "url": url, "code": exc.code, "result": classify(exc.code, body)}
    except Exception as exc:
        return {"name": item.get("name"), "url": url, "code": 0, "result": "error", "error": str(exc)[:200]}


def compose_email(item: dict) -> dict:
    body_path = os.path.join(ROOT, item["body_file"])
    with open(body_path, encoding="utf-8") as fh:
        body = fh.read()
    return {"kind": "email", "name": item["name"], "to": list(item["to"]),
            "subject": item["subject"], "body_file": item["body_file"], "body": body}


def compose_form(item: dict) -> dict:
    encoded = urllib.parse.urlencode(item["fields"], doseq=True).encode()
    return {"kind": "http_form", "name": item["name"], "post_url": item["post_url"],
            "fields": item["fields"], "body": encoded.decode()}


def compose(item: dict) -> dict:
    method = str(item["method"]).lower()
    if method == "email":
        return compose_email(item)
    if method == "http_form":
        return compose_form(item)
    return {"kind": method, "name": item["name"], "why": item.get("why", "")}


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return {"sent": {}}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_state(path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def send_email(action: dict) -> dict:
    cmd = [sys.executable, os.path.join(HERE, "company_mail.py"), "send",
           "--to", *action["to"], "--subject", action["subject"],
           "--text-file", os.path.join(ROOT, action["body_file"])]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return {"name": action["name"], "ok": proc.returncode == 0,
            "out": (proc.stdout or proc.stderr).strip()[:400]}


def send_form(action: dict) -> dict:
    try:
        resp = _open(action["post_url"], data=action["body"].encode())
        code = int(getattr(resp, "status", None) or resp.getcode())
        return {"name": action["name"], "ok": 200 <= code < 400, "code": code}
    except Exception as exc:
        return {"name": action["name"], "ok": False, "error": str(exc)[:200]}


def cmd_check(a) -> int:
    items = load_plan(a.plan)
    problems = validate(items)
    print("\n".join(problems) or f"ok: {len(items)} entries valid")
    return 1 if problems else 0


def cmd_triage(a) -> int:
    items = [it for it in load_plan(a.plan)
             if (not a.name or it.get("name") == a.name) and str(it.get("status", "pending")) == "pending"]
    rows = [triage_one(it) for it in items]
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"{r['result']:<12} {r.get('code', 0):<4} {r['name']}  {r.get('url', '')}")
    return 0


def cmd_dry_run(a) -> int:
    items = [it for it in load_plan(a.plan)
             if (not a.name or it.get("name") == a.name) and str(it.get("status", "pending")) == "pending"]
    out = []
    for it in items:
        action = compose(it)
        if action["kind"] == "email":
            preview = action["body"].strip().splitlines()
            out.append({"name": action["name"], "method": "email", "to": action["to"],
                        "subject": action["subject"], "body_file": action["body_file"],
                        "body_preview": preview[:2], "body_bytes": len(action["body"].encode())})
        elif action["kind"] == "http_form":
            out.append({"name": action["name"], "method": "http_form",
                        "post_url": action["post_url"], "body": action["body"]})
        else:
            out.append({"name": action["name"], "method": action["kind"],
                        "refused": f"method={action['kind']} needs a browser: {action.get('why', '')}"})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_send(a) -> int:
    items = load_plan(a.plan)
    matches = [it for it in items if it.get("name") == a.send]
    if not matches:
        print(f"no plan entry named {a.send!r}")
        return 2
    item = matches[0]
    if str(item.get("status", "pending")) != "pending":
        print(f"refused: {a.send} status={item.get('status')} (never resubmit)")
        return 2
    state = load_state(a.state)
    if a.send in state.get("sent", {}):
        print(f"refused: {a.send} already sent {state['sent'][a.send].get('sent_at')} (idempotent)")
        return 2
    method = str(item.get("method", "")).lower()
    if method in ("form", "browser"):
        print(f"refused: method={method} needs a browser: {item.get('why', '')}")
        return 3
    action = compose(item)
    result = send_email(action) if action["kind"] == "email" else send_form(action)
    print(json.dumps(result, ensure_ascii=False))
    if not result.get("ok"):
        return 1
    state.setdefault("sent", {})[a.send] = {"sent_at": _now(), "how": action["kind"],
                                            "to": action.get("to") or action.get("post_url")}
    save_state(a.state, state)
    return 0


def _now() -> str:
    import datetime as dt
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--plan", default=DEFAULT_PLAN)
    common.add_argument("--state", default=DEFAULT_STATE)
    common.add_argument("--name", default="", help="only this plan entry (triage/dry-run)")
    common.add_argument("--json", action="store_true")
    p = argparse.ArgumentParser(description="Headless directory submissions (email / no-account form POST)")
    s = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("triage", cmd_triage), ("dry-run", cmd_dry_run)):
        s.add_parser(name, parents=[common]).set_defaults(f=fn)
    x = s.add_parser("send", parents=[common])
    x.add_argument("--send", required=True, help="plan entry name to submit now")
    x.set_defaults(f=cmd_send)
    a = p.parse_args()
    return a.f(a)


if __name__ == "__main__":
    raise SystemExit(main())
