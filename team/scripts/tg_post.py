#!/usr/bin/env python3
"""Post to the company Telegram group (Anicca, supergroup -1005882224071).
Usage: tg_post.py --as <agent> [--topic general|investors|daily] [--reply-to MSGID] "text"
Posts as "[@agent] text" through the shared bot (secret.py telegram-life-manager). Refuses likely secrets.
Group rules (pinned): everything must be fit for investors to read; never post secrets; numbers only from PROOF-NUMBERS.

Every successful send is appended to team/state/TG-POSTS.log as
`<JST ts>\t<agent>\t<topic>\t<message_id>` (no message text, no secrets), so the
zero-LLM presence check in lane_freshness_check.py can prove who actually posted.
Override the path with TG_POSTS_LOG (tests).
"""
import argparse, json, re, subprocess, sys, urllib.parse, urllib.request, os
from datetime import datetime, timedelta, timezone
CHAT = "-1005882224071"
TOPICS = {"general": None, "investors": 4, "daily": 8}
SECRET = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|xox[bp]-|\b\d{8,10}:[A-Za-z0-9_-]{30,}|password\s*[:=]|AGE-SECRET-KEY|-----BEGIN)", re.I)
here = os.path.dirname(os.path.abspath(__file__))
JST = timezone(timedelta(hours=9))


def log_path():
    return os.environ.get("TG_POSTS_LOG") or os.path.join(os.path.dirname(here), "state", "TG-POSTS.log")


def _cell(s):
    """One TSV cell: never let a tab/newline in an agent or topic break the row."""
    return re.sub(r"[\t\r\n]+", " ", str(s or "")).strip()


def log_post(agent, topic, message_id):
    """Append one success row. Never raises: the send already happened, the log must not break it."""
    try:
        p = log_path()
        d = os.path.dirname(p)
        if d:
            os.makedirs(d, exist_ok=True)
        ts = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(f"{ts}\t{_cell(agent)}\t{_cell(topic)}\t{_cell(message_id)}\n")
    except OSError:
        pass


def token():
    t = os.environ.get("TELEGRAM_BOT_TOKEN")
    if t: return t
    # fail fast instead of hanging the whole send when the secret-fetch path stalls (conn-e #1963)
    try:
        out = subprocess.check_output([sys.executable, os.path.join(here, "secret.py"), "get", "telegram-life-manager"], timeout=45)
    except subprocess.TimeoutExpired:
        raise SystemExit("refused: secret.py fetch timed out after 45s (stalled, not denied); set TELEGRAM_BOT_TOKEN env or retry")
    return json.loads(out)["bot_token"]
def send(agent, text, topic="general", reply_to=None):
    if SECRET.search(text): raise SystemExit("refused: text looks like a secret")
    body = {"chat_id": CHAT, "text": f"[@{agent}] {text}"[:4000]}
    if TOPICS.get(topic): body["message_thread_id"] = TOPICS[topic]
    if reply_to: body["reply_to_message_id"] = reply_to
    req = urllib.request.Request(f"https://api.telegram.org/bot{token()}/sendMessage", data=urllib.parse.urlencode(body).encode(), method="POST")
    try: r = json.loads(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e: r = json.loads(e.read())
    if r.get("ok"):
        log_post(agent, topic, r.get("result", {}).get("message_id", ""))
    return r
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--as", dest="agent", required=True)
    ap.add_argument("--topic", default="general", choices=list(TOPICS)); ap.add_argument("--reply-to", type=int)
    ap.add_argument("text"); a = ap.parse_args()
    r = send(a.agent, a.text, a.topic, a.reply_to)
    print("ok" if r.get("ok") else r.get("description"), r.get("result", {}).get("message_id", ""))
