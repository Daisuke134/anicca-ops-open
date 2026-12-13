#!/usr/bin/env python3
"""App Store Connect metadata ops for GitHub Actions (box egress to Apple can fail).

Modes:
  read  --apps id,id     -> JSON snapshot: versions + version localizations (promotionalText,
                            keywords, whatsNew) + appInfo localizations (name, subtitle).
  apply --ops file.json  -> list of {"loc_id","type":"appStoreVersionLocalizations"|"appInfoLocalizations",
                            "field","expected_old","new"}. Patches only when the live value equals
                            expected_old, then reads back. Never touches versions/submissions/PPO.
Env: ASC_KEY_ID, ASC_ISSUER_ID, ASC_PRIVATE_KEY (PEM text).
"""
import argparse, http.client, json, os, sys, time, urllib.request, urllib.error
import jwt  # PyJWT

API = "https://api.appstoreconnect.apple.com/v1"


def private_key():
    k = os.environ["ASC_PRIVATE_KEY"].strip()
    if "BEGIN" not in k:
        import base64
        k = base64.b64decode(k).decode()
    return k.replace("\\n", "\n")


def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100,
                       "aud": "appstoreconnect-v1"}, private_key(),
                      algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None):
    req = urllib.request.Request(API + path if path.startswith("/") else path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + token(),
                                          "Content-Type": "application/json"})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:800]
            if e.code >= 500 and attempt < 3:
                time.sleep(3); continue
            raise SystemExit(f"{method} {path} -> HTTP {e.code}: {msg}")
        except (http.client.HTTPException, urllib.error.URLError, ConnectionError, TimeoutError) as e:
            # A JSON body arrives as one chunked response. Apple/box-egress proxies can
            # truncate that stream (http.client.IncompleteRead) or drop the connection
            # mid-read; GET/PATCH here are idempotent, so retry the whole request.
            last = e
            if attempt < 3:
                time.sleep(3); continue
            raise SystemExit(f"{method} {path} -> {type(e).__name__}: {e}")
    raise SystemExit(f"{method} {path} -> retries exhausted: {last}")


def read(apps):
    out = {}
    for app in apps:
        a = {"versions": [], "appInfos": []}
        vs = call("GET", f"/apps/{app}/appStoreVersions?filter[platform]=IOS&limit=4")
        for v in vs["data"]:
            at = v["attributes"]
            ver = {"id": v["id"], "version": at.get("versionString"),
                   "state": at.get("appStoreState") or at.get("appVersionState"), "locs": []}
            locs = call("GET", f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")
            for l in locs["data"]:
                la = l["attributes"]
                ver["locs"].append({"id": l["id"], "locale": la.get("locale"),
                                    "promotionalText": la.get("promotionalText"),
                                    "keywords": la.get("keywords"), "whatsNew": la.get("whatsNew")})
            a["versions"].append(ver)
        infos = call("GET", f"/apps/{app}/appInfos")
        for i in infos["data"]:
            info = {"id": i["id"], "state": i["attributes"].get("appStoreState") or i["attributes"].get("state"), "locs": []}
            locs = call("GET", f"/appInfos/{i['id']}/appInfoLocalizations?limit=50")
            for l in locs["data"]:
                la = l["attributes"]
                info["locs"].append({"id": l["id"], "locale": la.get("locale"), "name": la.get("name"),
                                     "subtitle": la.get("subtitle")})
            a["appInfos"].append(info)
        out[app] = a
    return out


def apply(ops):
    res = []
    for op in ops:
        t, lid, f = op["type"], op["loc_id"], op["field"]
        cur = call("GET", f"/{t}/{lid}")["data"]["attributes"].get(f)
        if cur != op["expected_old"]:
            res.append({**op, "result": "SKIP_MISMATCH", "live": cur}); continue
        call("PATCH", f"/{t}/{lid}", {"data": {"type": t, "id": lid, "attributes": {f: op["new"]}}})
        back = call("GET", f"/{t}/{lid}")["data"]["attributes"].get(f)
        res.append({**op, "result": "MATCH" if back == op["new"] else "READBACK_DIFF", "readback": back,
                    "at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    return res




def reviews(apps):
    out = {}
    for app in apps:
        items = []
        next_url = f"/apps/{app}/customerReviews?limit=200&sort=-createdDate"
        while next_url and len(items) < 500:
            res = call("GET", next_url)
            for row in res.get("data", []):
                at = row.get("attributes", {})
                items.append({
                    "id": row.get("id"),
                    "rating": at.get("rating"),
                    "title": at.get("title"),
                    "body": at.get("body"),
                    "reviewerNickname": at.get("reviewerNickname"),
                    "territory": at.get("territory"),
                    "createdDate": at.get("createdDate"),
                })
            next_url = (res.get("links") or {}).get("next")
        out[app] = {"count": len(items), "reviews": items}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["read", "apply", "reviews"])
    p.add_argument("--apps", default="")
    p.add_argument("--ops", default="")
    p.add_argument("--out", default="asc-ci-out.json")
    a = p.parse_args()
    apps_list = [x for x in a.apps.split(",") if x]
    data = read(apps_list) if a.mode == "read" else (reviews(apps_list) if a.mode == "reviews" else apply(json.load(open(a.ops))))
    json.dump(data, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(data, ensure_ascii=False)[:60000])
    if a.mode == "apply" and any(r["result"] != "MATCH" for r in data):
        sys.exit(2)
