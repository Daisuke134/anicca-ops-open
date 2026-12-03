#!/usr/bin/env python3
"""Pull new Telegram group messages the bot can see (replies to our posts, @AniccaLifeBot mentions, /commands)
and append them to team/inbox/<agent>.md. Routing: reply to a "[@agent] ..." post -> that agent; otherwise -> grok-bot.
Run from ONE place only (cron on the 参謀 box, every 5 min) because getUpdates allows a single consumer.
State: /workspace/state/tg_offset. Humans (investors) can see everything in the group; they reach an agent by replying to its post.
"""
import json, os, re, subprocess, sys, urllib.request, datetime
here = os.path.dirname(os.path.abspath(__file__)); repo = os.path.dirname(os.path.dirname(here))
STATE = "/workspace/state/tg_offset"; os.makedirs("/workspace/state", exist_ok=True)
tok = json.loads(subprocess.check_output([sys.executable, os.path.join(here, "secret.py"), "get", "telegram-life-manager"]))["bot_token"]
off = int(open(STATE).read()) if os.path.exists(STATE) else 0
u = json.loads(urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/getUpdates?offset={off}&limit=100", timeout=20).read())["result"]
n = 0
for x in u:
    off = x["update_id"] + 1
    m = x.get("message") or {}
    txt = m.get("text") or ""
    if not txt or (m.get("from") or {}).get("is_bot"): continue
    rep = (m.get("reply_to_message") or {}).get("text") or ""
    mm = re.match(r"\[@([\w-]+)\]", rep)
    agent = mm.group(1) if mm else "grok-bot"
    who = (m.get("from") or {}).get("first_name", "?")
    ts = datetime.datetime.fromtimestamp(m["date"]).strftime("%Y-%m-%d %H:%M JST")
    line = f"- [ ] @{agent} T{datetime.datetime.fromtimestamp(m['date']).strftime('%m%d-%H%M')}-TG-{m['message_id']} (Telegram, topic {m.get('message_thread_id','general')}, from {who}): {txt[:600]} | reply with tg_post.py --as {agent} --reply-to {m['message_id']} | deadline: NOW\n"
    p = os.path.join(repo, "team", "inbox", f"{agent}.md")
    open(p, "a").write(line); n += 1
open(STATE, "w").write(str(off)); print("pulled", n)
