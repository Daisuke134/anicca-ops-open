#!/usr/bin/env python3
"""Post to X with zero clipboard use, and fail loudly when the published text is not the gated text.

Why (T1202-0430-XO-EXACT-TEXT, 2026-12-02): two posts on the shared box browser went out garbled by
clipboard paste. q1 2126937483913179519 published as
  "solana:BksqjaKyJqHV5qqbKyAgwZ66JhGKZc33rGkMyKjApump leak isn't features, it's the store page: ..."
because the shared X11 clipboard, not this run, decided the first characters. The 03:35 slot also lost
3 items when another process navigated the shared tab mid-task.

This helper removes both failure modes:
  1. NO CLIPBOARD, EVER. Text reaches the composer through the Chrome DevTools Protocol (Input.insertText
     per line + Shift+Enter key events). No xclip/pbcopy/xdotool, no navigator.clipboard, no Cmd+V.
  2. OWN TAB + LOCK + HIJACK GUARD. It opens its own target, holds an exclusive lock so two agents cannot
     type in the same browser, re-checks that the target still exists and is focused before every typing
     step and immediately before the Post click, and aborts (exit 4) instead of posting into someone
     else's page.
  3. COMPOSER DIFF. Before clicking Post it reads the composer text back out of the DOM and diffs it,
     character by character, against the gated file. A mismatch clears the composer and aborts (exit 3).
  4. PUBLISHED DIFF. After the click it reads the published post back (x getUsersPosts JSON if supplied,
     else the public FxTwitter read) and diffs it against the same file. A mismatch is written to
     team/state/x-exact-mismatch.jsonl and exits 5. It never deletes; it tells you to post a corrected
     follow-up.

Usage
  # post (gate first, then type, then verify)
  python3 team/scripts/x_post_exact.py post --text-file /tmp/x-item.txt \
      --account diceai0 --source-url https://x.com/<winner>/status/<id> \
      --poster "X Operator" --recent-json /tmp/x-recent.json

  # reply / quote
  python3 team/scripts/x_post_exact.py post --text-file F --source-url U --in-reply-to 2127...

  # verify any already-published post against its gated text (no browser needed)
  python3 team/scripts/x_post_exact.py verify --text-file F --status 2127830662497407204

  # offline self-check of the diff/typing/junk logic
  python3 team/scripts/x_post_exact.py selftest

  # what the browser half would do, without touching the browser
  python3 team/scripts/x_post_exact.py post --text-file F --source-url U --dry-run

Exit codes: 0 ok; 2 preflight/gate refused; 3 composer mismatch (not posted); 4 hijack/lock/timeout
(not posted); 5 published text != gated text (posted, needs corrected follow-up); 6 no status URL found.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import fcntl
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
JST = dt.timezone(dt.timedelta(hours=9))
STATE_DIR = os.path.join(ROOT, "team", "state")
LEDGER = os.path.join(STATE_DIR, "x-exact-ledger.jsonl")
MISMATCH = os.path.join(STATE_DIR, "x-exact-mismatch.jsonl")
LOCK_PATH = os.environ.get("X_EXACT_LOCK", "/tmp/x-exact-post.lock")
DEFAULT_CDP = os.environ.get("X_EXACT_CDP", "http://127.0.0.1:9233")
COMPOSER = '[data-testid="tweetTextarea_0"]'
POST_BUTTONS = ['[data-testid="tweetButtonInline"]', '[data-testid="tweetButton"]']
FX = "https://api.fxtwitter.com/status/%s"
UA = {"User-Agent": "anicca-x-post-exact/1.0"}


# ----------------------------------------------------------------------------- pure text logic
def load_exact(path: str) -> str:
    """Read the gated file byte-exact; refuse a trailing newline (X would post a blank line)."""
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    if text.endswith("\n"):
        raise ValueError(f"{path} ends with a newline; write it with printf '%s' (no trailing \\n)")
    return text


def normalize_newlines(t: str) -> str:
    return (t or "").replace("\r\n", "\n").replace("\r", "\n")


def compare_text(expected: str, actual: str) -> dict:
    """Character-level diff of the gated text and the published/composer text. Trailing blank lines
    are ignored (X and Draft.js add them); everything else must match exactly."""
    e = normalize_newlines(expected).rstrip("\n")
    a = normalize_newlines(actual).rstrip("\n")
    if e == a:
        return {"ok": True, "expected_len": len(e), "actual_len": len(a), "similarity": 1.0}
    idx = next((i for i in range(min(len(e), len(a))) if e[i] != a[i]), min(len(e), len(a)))
    return {
        "ok": False,
        "expected_len": len(e),
        "actual_len": len(a),
        "first_diff_at": idx,
        "expected_at": e[max(0, idx - 25):idx + 35],
        "actual_at": a[max(0, idx - 25):idx + 35],
        "inserted": a[idx:idx + max(0, len(a) - len(e))] if len(a) > len(e) else "",
        "similarity": round(difflib.SequenceMatcher(None, e, a).ratio(), 4),
    }


def typing_plan(text: str) -> list[dict]:
    """Turn the gated text into CDP input steps. One insertText per line, Shift+Enter between lines.
    No step ever touches the clipboard."""
    lines = normalize_newlines(text).split("\n")
    steps: list[dict] = []
    for i, line in enumerate(lines):
        steps.append({"op": "insertText", "text": line})
        if i < len(lines) - 1:
            steps.append({"op": "shiftEnter"})
    return steps


_CLIPBOARD_JUNK = re.compile(r"\b(?:solana|bitcoin|ethereum|tron):|\b[1-9A-HJ-NP-Za-km-z]{32,}\b")


def clipboard_junk(text: str) -> list[str]:
    """Same junk rule the post gate uses: wallet/URI prefixes and 32+ char base58 runs (the 11-29 and
    12-02 23:2x paste incidents both match it)."""
    return [m.group(0) for m in _CLIPBOARD_JUNK.finditer(text or "")]


def target_alive(target_id: str, targets: list[dict]) -> bool:
    return any(t.get("id") == target_id for t in targets or [])


def composer_page_ok(url: str) -> bool:
    """The composer tab must still be one of our composer routes, not a hijacked page."""
    return any(k in (url or "") for k in ("/compose/", "/home", "/i/status/"))


# ----------------------------------------------------------------------------- read-back
def fx_read(status_id: str, timeout: int = 25) -> dict:
    req = urllib.request.Request(FX % status_id, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def readback_api_posts(path: str) -> list[dict]:
    """Parse an `x getUsersPosts` dump (raw, or wrapped in tool output text) into [{id,text,created_at}].
    Tries every JSON start and keeps the first one that carries post objects, so a `result: {...}` wrapper
    or a `readback: [...]` prefix does not hide the data."""
    raw = open(path, encoding="utf-8").read()
    for start in [m.start() for m in re.finditer(r"[\[{]", raw)][:80]:
        try:
            data, _ = json.JSONDecoder().raw_decode(raw[start:])
        except ValueError:
            continue
        posts = data.get("data", []) if isinstance(data, dict) else data
        if isinstance(posts, dict):
            posts = [posts]
        found = [p for p in posts or [] if isinstance(p, dict) and "id" in p and "text" in p]
        if found:
            return found
    return []


def published_text(status_id: str, api_posts: str = "") -> tuple[str, str]:
    """Return (text, source). API dump wins when it holds the id (that is the canonical x read)."""
    if api_posts and os.path.exists(api_posts):
        for p in readback_api_posts(api_posts):
            if str(p.get("id")) == str(status_id):
                return p["text"], "x-api getUsersPosts"
    tw = (fx_read(status_id) or {}).get("tweet") or {}
    if tw.get("text"):
        return tw["text"], "fxtwitter"
    raise RuntimeError(f"no published text found for {status_id}")


def verify_published(text_file: str, status_id: str, api_posts: str = "", log: bool = True) -> tuple[bool, dict]:
    expected = load_exact(text_file)
    actual, source = published_text(status_id, api_posts)
    res = compare_text(expected, actual)
    res.update({"status_id": status_id, "source": source,
                "gated_sha256": hashlib.sha256(expected.encode()).hexdigest()[:16],
                "published_sha256": hashlib.sha256(normalize_newlines(actual).rstrip("\n").encode()).hexdigest()[:16]})
    if log:
        rec = {"at": dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST"), "status_id": status_id,
               "source": source, "ok": res["ok"], "similarity": res["similarity"]}
        if not res["ok"]:
            rec.update({k: res[k] for k in ("first_diff_at", "expected_at", "actual_at", "inserted")})
        _append_jsonl(MISMATCH if not res["ok"] else LEDGER, rec)
    return res["ok"], res


def _append_jsonl(path: str, rec: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------- CDP client
class CDP:
    """Minimal Chrome DevTools Protocol client. No clipboard, no xdotool, no AutoHotkey."""

    def __init__(self, base: str = DEFAULT_CDP, timeout: float = 20.0):
        self.base = base.rstrip("/")
        self.timeout = timeout
        self.ws = None
        self._id = 0
        self.target_id = ""

    # --- HTTP side
    def _http(self, path: str, method: str = "GET") -> dict:
        req = urllib.request.Request(self.base + path, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            body = r.read().decode("utf-8", "replace")
        try:
            return json.loads(body) if body.strip() else {}
        except ValueError:
            return {"raw": body}

    def targets(self) -> list[dict]:
        d = self._http("/json/list")
        return d if isinstance(d, list) else []

    def version(self) -> dict:
        return self._http("/json/version")

    # --- page side
    def open_page(self, url: str) -> str:
        d = self._http("/json/new?" + urllib.request.quote(url, safe=":/?#=&"), method="PUT")
        self.target_id = d.get("id") or ""
        if not self.target_id or not d.get("webSocketDebuggerUrl"):
            raise RuntimeError(f"could not open a new tab: {d}")
        self._connect(d["webSocketDebuggerUrl"])
        return self.target_id

    def close_page(self) -> None:
        try:
            if self.ws:
                self.ws.close()
        finally:
            self.ws = None
            if self.target_id:
                try:
                    self._http("/json/close/" + self.target_id)
                except Exception:
                    pass

    def _connect(self, ws_url: str) -> None:
        import websocket  # websocket-client
        self.ws = websocket.create_connection(ws_url, timeout=self.timeout)

    def call(self, method: str, params: dict | None = None) -> dict:
        if not self.ws:
            raise RuntimeError("CDP not connected")
        self._id += 1
        mid = self._id
        try:
            self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        except Exception as e:
            raise Hijack(f"CDP socket broke while sending {method} ({type(e).__name__}); "
                         "another process likely took the tab") from e
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            try:
                raw = self.ws.recv()
            except Exception as e:
                raise Hijack(f"CDP socket broke while waiting for {method} ({type(e).__name__}); "
                             "treat as a hijacked tab, do not post") from e
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result") or {}
        raise TimeoutError(f"{method} timed out")

    def js(self, expression: str):
        r = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        return (r.get("result") or {}).get("value")

    # --- guards
    def assert_ours(self) -> str:
        """Abort (exit 4) unless our own tab still exists, is on a composer route, and has focus."""
        t = [x for x in self.targets() if x.get("id") == self.target_id]
        if not t:
            raise Hijack("our tab was closed by another process")
        url = t[0].get("url", "")
        if not composer_page_ok(url):
            raise Hijack(f"our tab navigated to {url!r}; another process took the shared browser")
        if not self.js("document.hasFocus()"):
            self.call("Page.bringToFront")
            time.sleep(0.5)
            if not self.js("document.hasFocus()"):
                raise Hijack("our tab lost keyboard focus; refusing to type into an unknown page")
        return url

    # --- typing (no clipboard)
    def focus_composer(self, timeout_s: float = 25) -> bool:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if self.js(f"!!document.querySelector('{COMPOSER}')"):
                self.js(f"document.querySelector('{COMPOSER}').focus()")
                return True
            time.sleep(0.5)
        return False

    def type_steps(self, steps: list[dict]) -> None:
        for s in steps:
            self.assert_ours()
            if s["op"] == "insertText":
                if s["text"]:
                    self.call("Input.insertText", {"text": s["text"]})
            elif s["op"] == "shiftEnter":
                self._key("Enter", 13, modifiers=8)
            time.sleep(0.03)

    def _key(self, key: str, vk: int, modifiers: int = 0) -> None:
        base = {"key": key, "code": key, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk,
                "modifiers": modifiers}
        self.call("Input.dispatchKeyEvent", dict(base, type="rawKeyDown"))
        self.call("Input.dispatchKeyEvent", dict(base, type="keyUp"))

    def composer_text(self) -> str:
        """Read the composer's own text model. X's composer is Draft.js: one `[data-block="true"]` div per
        line, and innerText doubles blank lines because of its filler <br>. Reading the blocks and joining
        with a single newline is the exact text a reader will see."""
        return self.js(
            "(()=>{const root=document.querySelector('" + COMPOSER + "');if(!root)return '';"
            "const blocks=root.querySelectorAll('[data-block=\"true\"]');"
            "if(blocks.length)return Array.from(blocks).map(b=>{"
            "const s=b.querySelector('[data-text=\"true\"]');return s?s.innerText:(b.innerText||'')"
            "}).join('\\n');"
            "return root.innerText||''})()"
        ) or ""

    def clear_composer(self) -> None:
        self.js(f"document.querySelector('{COMPOSER}').focus()")
        self.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "a", "code": "KeyA",
                                             "windowsVirtualKeyCode": 65, "modifiers": 2})
        self.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA",
                                             "windowsVirtualKeyCode": 65, "modifiers": 2})
        self._key("Backspace", 8)

    def click_post(self) -> bool:
        for sel in POST_BUTTONS:
            box = self.js(
                "(()=>{const b=document.querySelector('" + sel + "');"
                "if(!b||b.disabled)return null;const r=b.getBoundingClientRect();"
                "return {x:r.x+r.width/2,y:r.y+r.height/2}})()"
            )
            if box:
                for t in ("mouseMoved", "mousePressed", "mouseReleased"):
                    self.call("Input.dispatchMouseEvent", {"type": t, "x": box["x"], "y": box["y"],
                                                           "button": "left", "clickCount": 1})
                return True
        return False

    def wait_status_url(self, timeout_s: float = 30) -> str:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            href = self.js(
                "(()=>{const a=document.querySelector('a[data-testid=\"toastLink\"]')"
                "||document.querySelector('a[href*=\"/status/\"]');return a?a.href:''})()"
            )
            m = re.search(r"/status/(\d+)", href or "")
            if m:
                return "https://x.com/i/status/" + m.group(1)
            time.sleep(0.7)
        return ""


class Hijack(RuntimeError):
    pass


# ----------------------------------------------------------------------------- post flow
def _gate(text_file: str, poster: str, account: str, source_url: str, recent_json: str,
          in_reply_to: str, kind: str, record_intent: bool) -> dict:
    import subprocess
    cmd = [sys.executable, os.path.join(HERE, "post_gate.py"), "--action", "create",
           "--poster", poster, "--platform", "x", "--account", account,
           "--text-file", text_file, "--source-url", source_url]
    if recent_json:
        cmd += ["--recent-json", recent_json]
    if in_reply_to:
        cmd += ["--in-reply-to", in_reply_to]
    if kind:
        cmd += ["--kind", kind]
    if record_intent:
        cmd.append("--record-intent")
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return {"rc": out.returncode, "stdout": out.stdout.strip(), "stderr": out.stderr.strip()}


def post(args) -> int:
    try:
        text = load_exact(args.text_file)
    except ValueError as e:
        print(f"REFUSED: {e}")
        return 2
    sha = hashlib.sha256(text.encode()).hexdigest()[:16]
    junk = clipboard_junk(text)
    if junk:
        print(f"REFUSED: clipboard junk in the gated text ({junk[:2]}); fix the file first")
        return 2
    steps = typing_plan(text)
    if args.dry_run:
        if args.gate:
            g = _gate(args.text_file, args.poster, args.account, args.source_url, args.recent_json,
                      args.in_reply_to, args.kind, record_intent=False)
            print("gate:", g["rc"], g["stdout"] or g["stderr"])
            if g["rc"] != 0:
                return 2
        print(json.dumps({"dry_run": True, "sha256": sha, "chars": len(text), "lines": text.count("\n") + 1,
                          "steps": len(steps), "clipboard": "never", "cdp": args.cdp}, indent=2))
        return 0

    lock = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("ABORT: another x_post_exact run holds the browser lock; one poster at a time")
        return 4

    if args.gate:
        g = _gate(args.text_file, args.poster, args.account, args.source_url, args.recent_json,
                  args.in_reply_to, args.kind, record_intent=False)
        print("gate:", g["rc"], g["stdout"] or g["stderr"])
        if g["rc"] != 0:
            return 2

    cdp = CDP(args.cdp)
    if not cdp.version().get("Browser"):
        print(f"ABORT: no Chrome CDP at {args.cdp}")
        return 4
    url = (f"https://x.com/i/status/{args.in_reply_to}" if args.in_reply_to else "https://x.com/compose/post")
    status_url = ""
    try:
        tid = cdp.open_page(url)
        print(f"tab: {tid} ({url}) — own target, exclusive lock held")
        if not cdp.focus_composer():
            print("ABORT: composer never appeared (login wall or a hijacked tab); nothing posted")
            return 4
        cdp.assert_ours()
        cdp.type_steps(steps)
        composer = cdp.composer_text()
        check = compare_text(text, composer)
        if not check["ok"]:
            cdp.clear_composer()
            print("ABORT: composer text != gated text; composer cleared, nothing posted")
            print(json.dumps(check, ensure_ascii=False, indent=2))
            return 3
        print(f"composer: exact match ({len(composer)} chars, sha {sha})")
        cdp.assert_ours()
        if args.gate:
            # record the intent in the same minute as the click (post_gate dedup + uncertain-submit rule)
            _gate(args.text_file, args.poster, args.account, args.source_url, args.recent_json,
                  args.in_reply_to, args.kind, record_intent=True)
        if not cdp.click_post():
            print("ABORT: Post button not found/enabled; nothing posted")
            return 4
        print("clicked Post once")
        status_url = cdp.wait_status_url()
    except Hijack as e:
        print(f"ABORT: {e}; nothing posted by this run")
        return 4
    finally:
        cdp.close_page()

    if not status_url:
        print("UNKNOWN: no status URL appeared within 30 s. Do NOT click Post again. "
              "Wait 3+ min, read the timeline, and run: verify --text-file ... --status <id>")
        return 6
    ok, res = verify_published(args.text_file, status_url.rsplit("/", 1)[-1], args.api_posts)
    rec = {"at": dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST"), "status": status_url,
           "sha256": sha, "ok": ok, "source": res.get("source")}
    _append_jsonl(LEDGER, rec)
    if not ok:
        print(f"MISMATCH: published text != gated text ({status_url})")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        print("Action: do NOT delete; post a corrected follow-up and log the mismatch.")
        return 5
    print(f"POSTED+VERIFIED: {status_url} (exact match, source={res.get('source')})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Post to X with no clipboard and a published-text diff.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("post", help="gate, type without clipboard, post once, verify the published text")
    p.add_argument("--text-file", required=True)
    p.add_argument("--source-url", required=True)
    p.add_argument("--account", default="diceai0")
    p.add_argument("--poster", default=os.environ.get("ANICCA_POSTER", "X Operator"))
    p.add_argument("--recent-json", default=os.environ.get("POST_GATE_X_RECENT", ""))
    p.add_argument("--in-reply-to", default="")
    p.add_argument("--kind", default="")
    p.add_argument("--api-posts", default="", help="optional x getUsersPosts JSON for the read-back")
    p.add_argument("--cdp", default=DEFAULT_CDP)
    p.add_argument("--no-gate", dest="gate", action="store_false", default=True)
    p.add_argument("--dry-run", action="store_true")

    v = sub.add_parser("verify", help="diff an already-published post against the gated text")
    v.add_argument("--text-file", required=True)
    v.add_argument("--status", required=True, help="status id or full URL")
    v.add_argument("--api-posts", default="")

    sub.add_parser("selftest", help="offline check of the diff/typing/junk logic")

    a = ap.parse_args(argv)
    if a.cmd == "post":
        return post(a)
    if a.cmd == "verify":
        sid = re.search(r"(\d{6,})", a.status).group(1) if re.search(r"(\d{6,})", a.status) else a.status
        ok, res = verify_published(a.text_file, sid, a.api_posts)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if ok else 5
    return selftest()


def selftest() -> int:
    bad = "solana:BksqjaKyJqHV5qqbKyAgwZ66JhGKZc33rGkMyKjApump leak isn't features"
    assert clipboard_junk(bad), "clipboard junk must be detected"
    assert clipboard_junk("leak isn't features, it's the store page") == []
    assert compare_text("a\nb", "a\nb")["ok"]
    assert compare_text("a\nb\n", "a\nb")["ok"], "trailing newline tolerated"
    d = compare_text("leak isn't features", bad[:25] + " leak isn't features")
    assert not d["ok"] and d["first_diff_at"] == 0, d
    steps = typing_plan("line1\n\nline3")
    assert [s["op"] for s in steps] == ["insertText", "shiftEnter", "insertText", "shiftEnter", "insertText"]
    assert target_alive("x", [{"id": "x"}]) and not target_alive("y", [{"id": "x"}])
    assert composer_page_ok("https://x.com/compose/post") and not composer_page_ok("https://x.com/notifications")
    print("selftest OK: junk detector, exact diff, typing plan, tab guard")
    return 0


if __name__ == "__main__":
    sys.exit(main())
