#!/usr/bin/env python3
"""Post to the company Telegram group (Anicca, supergroup -1005882224071).
Usage: tg_post.py --as <agent> [--topic general|investors|daily] [--reply-to MSGID] "text"
Posts as "[@agent] text" through the shared bot (secret.py telegram-life-manager). Refuses likely secrets.
Group rules (pinned): everything must be fit for investors to read; never post secrets; numbers only from PROOF-NUMBERS.
"""
import argparse, json, re, subprocess, sys, urllib.parse, urllib.request, os
CHAT = "-1005882224071"
TOPICS = {"general": None, "investors": 4, "daily": 8}
SECRET = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|xox[bp]-|\b\d{8,10}:[A-Za-z0-9_-]{30,}|password\s*[:=]|AGE-SECRET-KEY|-----BEGIN)", re.I)
here = os.path.dirname(os.path.abspath(__file__))
def token():
    t = os.environ.get("TELEGRAM_BOT_TOKEN")
    if t: return t
    return json.loads(subprocess.check_output([sys.executable, os.path.join(here, "secret.py"), "get", "telegram-life-manager"]))["bot_token"]
def send(agent, text, topic="general", reply_to=None):
    if SECRET.search(text): raise SystemExit("refused: text looks like a secret")
    body = {"chat_id": CHAT, "text": f"[@{agent}] {text}"[:4000]}
    if TOPICS.get(topic): body["message_thread_id"] = TOPICS[topic]
    if reply_to: body["reply_to_message_id"] = reply_to
    req = urllib.request.Request(f"https://api.telegram.org/bot{token()}/sendMessage", data=urllib.parse.urlencode(body).encode(), method="POST")
    try: r = json.loads(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e: r = json.loads(e.read())
    return r
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--as", dest="agent", required=True)
    ap.add_argument("--topic", default="general", choices=list(TOPICS)); ap.add_argument("--reply-to", type=int)
    ap.add_argument("text"); a = ap.parse_args()
    r = send(a.agent, a.text, a.topic, a.reply_to)
    print("ok" if r.get("ok") else r.get("description"), r.get("result", {}).get("message_id", ""))
