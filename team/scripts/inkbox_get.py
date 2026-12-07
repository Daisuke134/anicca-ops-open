#!/usr/bin/env python3
"""Print one Inkbox message body. Usage: inkbox_get.py <email_address> <message_id>"""
import json, subprocess, sys, urllib.request, os
addr, mid = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
key = subprocess.run([sys.executable, os.path.join(here, "secret.py"), "get", "inkbox", "api_key"], capture_output=True, text=True).stdout.strip()
req = urllib.request.Request(f"https://inkbox.ai/api/v1/mail/mailboxes/{addr}/messages/{mid}", headers={"X-API-Key": key})
m = json.load(urllib.request.urlopen(req, timeout=30))
print(m.get("body_text") or m.get("text") or m.get("body_html") or json.dumps(m)[:4000])
