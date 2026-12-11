#!/usr/bin/env python3
"""1.12.4 resubmission metadata sync (owner directive 12/10 07:29 JST, #1412).

Item 3: sync the 37 stale What's New locales to the en-US text (en-US and ja untouched).
Item 4: append one sentence to every locale's app description.
Honesty guard: no "sent only during active sessions" claims (code not confirmed).
Timing guard: apply only AFTER the 1.12.4 review submission has been resubmitted
(RS state must no longer be UNRESOLVED_ISSUES).

Usage: python3 fo-locale-sync-1254.py          # dry-run, prints the plan
       python3 fo-locale-sync-1254.py --apply  # applies PATCHes (guards enforced)
"""
import json, sys, importlib.util, urllib.request, urllib.error

BASE = "https://api.appstoreconnect.apple.com/v1"
VER = "65d1771f"
RS = "5d495675-e004-47d9-8f4c-e262a393fbec"
SKIP_WN = {"en-US", "ja"}
WN_TEXT = ("Realtime location support. Your daily guidance can now take the places "
           "you actually move through into account, and you choose when to allow it. "
           "Includes fixes and stability improvements.")
DESC_ADD = ("Realtime location support: your daily guidance can now take the places "
            "you actually move through into account, and you choose when to allow it.")

spec = importlib.util.spec_from_file_location("p", "team/scripts/aso-build-poll.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
kid, iss, pem = p.load_key(); tok = p.mint(kid, iss, pem)
H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

def call(url, method="GET", body=None):
    r = urllib.request.Request(url, headers=H, method=method,
        data=json.dumps(body).encode() if body else None)
    return json.load(urllib.request.urlopen(r, timeout=30))

def get_all(url):
    out = []
    while url:
        d = call(url)
        out += d["data"]
        url = d.get("links", {}).get("next")
    return out

rs_state = call(f"{BASE}/reviewSubmissions/{RS}")["data"]["attributes"]["state"]
locs = get_all(f"{BASE}/appStoreVersions/{VER}/appStoreVersionLocalizations?limit=200")
plan_wn, plan_desc = [], []
for l in locs:
    a = l["attributes"]; loc = a["locale"]
    if loc not in SKIP_WN and "Realtime location support" not in (a.get("whatsNew") or ""):
        plan_wn.append(loc)
    if "Realtime location support" not in (a.get("description") or ""):
        plan_desc.append(loc)

print(f"RS state: {rs_state} | locales: {len(locs)}")
print(f"What's New to sync ({len(plan_wn)}): {', '.join(plan_wn)}")
print(f"Description to append ({len(plan_desc)}): {', '.join(plan_desc)}")

if "--apply" not in sys.argv:
    print("DRY RUN — nothing written.")
    sys.exit(0)
if rs_state == "UNRESOLVED_ISSUES":
    print("ABORT: submission still UNRESOLVED_ISSUES; apply only after resubmission.")
    sys.exit(1)
for l in locs:
    loc, lid = l["attributes"]["locale"], l["id"]
    body = {}
    if loc in plan_wn: body["whatsNew"] = WN_TEXT
    if loc in plan_desc: body["description"] = ((l["attributes"].get("description") or "") + "\n\n" + DESC_ADD).strip()
    if not body: continue
    call(f"{BASE}/appStoreVersionLocalizations/{lid}", "PATCH", {"data": {"type": "appStoreVersionLocalizations", "id": lid, "attributes": body}})
    print(f"patched {loc}: {'+'.join(sorted(body))}")
print("APPLIED")
