#!/usr/bin/env python3
"""List recent messages for an Inkbox mailbox via the official API (key from secret.py inkbox api_key).
Usage: inkbox_recent.py <email_address> [grep]"""
import json, subprocess, sys, urllib.request, os
addr = sys.argv[1]; pat = (sys.argv[2] if len(sys.argv) > 2 else "").lower()
here = os.path.dirname(os.path.abspath(__file__))
key = subprocess.run([sys.executable, os.path.join(here, "secret.py"), "get", "inkbox", "api_key"], capture_output=True, text=True).stdout.strip()
req = urllib.request.Request(f"https://inkbox.ai/api/v1/mail/mailboxes/{addr}/messages?limit=30", headers={"X-API-Key": key})
data = json.load(urllib.request.urlopen(req, timeout=30))
items = data.get("items") or data.get("messages") or data
for m in items:
    line = f"{m.get('created_at')} | {m.get('from_address')} | {m.get('subject')} | {m.get('id')}"
    if pat in line.lower(): print(line)
