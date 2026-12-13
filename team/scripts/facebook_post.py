#!/usr/bin/env python3
"""facebook_post.py: headless Facebook Page poster + public readout (T1213-0747-CC-PRO, platform_coverage).

WHY THIS EXISTS
  `platform_poster_readiness.py` named "no headless poster: build it" as the blocker for facebook
  and no script in this repo could post to a Facebook Page. Page posting is pure HTTP (Meta Graph
  API `POST /{page-id}/feed` or `/{page-id}/photos` with a Page access token), so facebook can be
  posted to and MEASURED headlessly once a Page token exists. This script is that rail, the facebook
  twin of `reddit_post.py` (T1210-0632-CC-PRO) and `pinterest_post.py` (T1212-0720-CC-PRO).

DESIGN
  - Default is `--dry-run`: it builds and prints the exact Graph API endpoint and body and makes ZERO
    network calls, so the rail is provable on a box with no Facebook Page token yet.
  - `--live` posts via the Page access token stored in `anicca-facebook`, then reads the new post back
    (`GET /{post-id}?fields=id,message,created_time,permalink_url`) and prints its permalink. It never
    trusts the create exit code alone. The store has no facebook credential today, so `--live` names
    exactly the missing fields (page_id, page_access_token; names only) and exits 3 without posting.
  - `--snapshot` reads `GET /{page-id}/posts` (Page token required) and prints posts_7d + last_post,
    so facebook can become `posts_7d`-measurable in the accounts snapshot once the token exists.

  Secret values are NEVER printed. The credential is read through `secret.py` (RULE ONE-SECRET-FILE);
  only field NAMES are reported.

USAGE
  python3 team/scripts/facebook_post.py --message "hi"                              # dry run (feed post)
  python3 team/scripts/facebook_post.py --message "hi" --link https://aniccaai.com
  python3 team/scripts/facebook_post.py --message "hi" --image-url https://x/y.jpg  # photo post
  python3 team/scripts/facebook_post.py --snapshot                                  # posts_7d readout
  python3 team/scripts/facebook_post.py --message "hi" --live                       # real post

DOCS
  Page feed: https://developers.facebook.com/docs/graph-api/reference/page/feed/
  Page photos: https://developers.facebook.com/docs/graph-api/reference/page/photos/
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import importlib.util
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
_pc_spec = importlib.util.spec_from_file_location("poster_creds", os.path.join(HERE, "poster_creds.py"))
poster_creds = importlib.util.module_from_spec(_pc_spec)
_pc_spec.loader.exec_module(poster_creds)
parse_kv = poster_creds.parse_kv
missing_live = poster_creds.missing_live

SECRET_NAME = "anicca-facebook"
GRAPH = "https://graph.facebook.com/v21.0"

# Live posting needs a Page id and a Page access token (scope pages_manage_posts). The store holds no
# facebook credential today, so this list is what a --live attempt names when it refuses to post.
REQUIRED_LIVE = ["page_id", "page_access_token"]

MESSAGE_MAX = 63206
LINK_MAX = 2048

load_creds = functools.partial(poster_creds.load_creds, SECRET_NAME)


def build_feed_payload(message: str, link: str = "") -> dict:
    """The Graph API `POST /{page-id}/feed` body. A message and/or a link is required."""
    message = (message or "").strip()
    link = (link or "").strip()
    if not message and not link:
        raise ValueError("message or link is required")
    if len(message) > MESSAGE_MAX:
        raise ValueError(f"message is {len(message)} chars > {MESSAGE_MAX}")
    if link and len(link) > LINK_MAX:
        raise ValueError(f"link is {len(link)} chars > {LINK_MAX}")
    payload = {}
    if message:
        payload["message"] = message
    if link:
        payload["link"] = link
    return payload


def build_photo_payload(image_url: str, caption: str = "", link: str = "") -> dict:
    """The Graph API `POST /{page-id}/photos` body. A photo URL is required."""
    image_url = (image_url or "").strip()
    caption = (caption or "").strip()
    link = (link or "").strip()
    if not image_url:
        raise ValueError("image_url is required (source url)")
    if len(caption) > MESSAGE_MAX:
        raise ValueError(f"caption is {len(caption)} chars > {MESSAGE_MAX}")
    if link and len(link) > LINK_MAX:
        raise ValueError(f"link is {len(link)} chars > {LINK_MAX}")
    payload = {"url": image_url}
    if caption:
        payload["caption"] = caption
    if link:
        payload["link"] = link
    return payload


def endpoint(kind: str, page_id: str) -> str:
    """The absolute Graph API endpoint for a feed or photo post."""
    page_id = (page_id or "").strip()
    if not page_id:
        raise ValueError("page_id is required")
    return f"{GRAPH}/{urllib.parse.quote(page_id)}/{kind}"


def _fb_epoch(value: str):
    """Epoch seconds from a Graph API created_time like `2026-12-13T04:23:00+0000`."""
    value = (value or "").strip()
    if not value:
        return None
    for suffix in ("+0000",):
        if value.endswith(suffix):
            value = value[: -len(suffix)] + "+00:00"
    try:
        return dt.datetime.fromisoformat(value).timestamp()
    except ValueError:
        return None


def parse_page_posts(payload: dict, now_epoch: float, window_days: int = 7) -> tuple:
    """(posts_in_window, last_created_iso) from a `GET /{page-id}/posts` payload."""
    cut = now_epoch - window_days * 86400
    n = 0
    last = None
    for item in (payload or {}).get("data") or []:
        created = _fb_epoch((item or {}).get("created_time", ""))
        if created is None:
            continue
        if last is None or created > last:
            last = created
        if created >= cut:
            n += 1
    last_iso = dt.datetime.fromtimestamp(last, dt.timezone.utc).isoformat() if last else ""
    return n, last_iso


def _http_json(url: str, data: bytes | None = None) -> dict:
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read().decode("utf-8", "replace")
    return json.loads(raw) if raw else {}


def read_page_posts(creds: dict) -> dict:
    """GET /{page-id}/posts (Page token) — the recent posts, newest first."""
    url = endpoint("posts", creds["page_id"]) + "?" + urllib.parse.urlencode({
        "fields": "id,created_time,permalink_url",
        "limit": "100",
        "access_token": creds["page_access_token"],
    })
    return _http_json(url)


def read_back(post_id: str, creds: dict, fields: str) -> dict:
    url = f"{GRAPH}/{urllib.parse.quote(post_id)}?" + urllib.parse.urlencode({
        "fields": fields, "access_token": creds["page_access_token"]})
    return _http_json(url)


def live_post(creds: dict, kind: str, payload: dict) -> int:
    """POST the body, then read the created object back. Returns 0 on a verified post."""
    body = dict(payload)
    body["access_token"] = creds["page_access_token"]
    try:
        res = _http_json(endpoint(kind, creds["page_id"]), urllib.parse.urlencode(body).encode())
    except urllib.error.HTTPError as ex:
        detail = ex.read().decode("utf-8", "replace")[:200]
        print(f"ERROR: {kind} post rejected http={ex.code} {detail}", file=sys.stderr)
        return 5
    post_id = res.get("id") or res.get("post_id")
    if not post_id:
        print(f"ERROR: {kind} post returned no id ({res.get('error') or ''})".strip(), file=sys.stderr)
        return 5
    if kind == "photos":
        try:
            back = read_back(post_id, creds, "id,created_time,link")
        except Exception as ex:  # the post exists; never lose its id
            print(f"ERROR: created photo_id={post_id} but readback failed: {str(ex)[:120]}",
                  file=sys.stderr)
            return 6
        out = {"posted": True, "photo_id": post_id, "url": back.get("link", ""),
               "created_time": back.get("created_time", "")}
        print(json.dumps(out, ensure_ascii=False))
        return 0 if back.get("id") else 6
    try:
        back = read_back(post_id, creds, "id,message,created_time,permalink_url")
    except Exception as ex:  # the post exists; never lose its id
        print(f"ERROR: created post_id={post_id} but readback failed: {str(ex)[:120]}",
              file=sys.stderr)
        return 6
    out = {"posted": True, "post_id": post_id, "url": back.get("permalink_url", ""),
           "message_readback": back.get("message", ""), "created_time": back.get("created_time", "")}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["message_readback"] == payload.get("message", "") else 6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Headless Facebook Page poster / readout (no browser)")
    ap.add_argument("--message", default="")
    ap.add_argument("--link", default="")
    ap.add_argument("--image-url", default="", help="photo post target (POST /{page}/photos)")
    ap.add_argument("--snapshot", action="store_true", help="posts_7d readout, no post")
    ap.add_argument("--live", action="store_true", help="really post (owner rail only)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    creds = load_creds()

    if a.snapshot:
        absent = missing_live(creds, REQUIRED_LIVE)
        if absent:
            print(f"ERROR: cannot read posts; credential missing {absent}. "
                  f"Mint a Page access token.", file=sys.stderr)
            return 3
        try:
            data = read_page_posts(creds)
        except Exception as ex:  # network/format: report, never guess
            print(f"ERROR: posts read failed: {str(ex)[:120]}", file=sys.stderr)
            return 4
        now_epoch = dt.datetime.now(dt.timezone.utc).timestamp()
        n, last = parse_page_posts(data, now_epoch)
        snap = {"page_id": creds["page_id"], "posts_7d": n, "last_post": last}
        print(json.dumps(snap, ensure_ascii=False) if a.json else
              f"snapshot page_id={snap['page_id']} posts_7d={snap['posts_7d']} last_post={snap['last_post']}")
        return 0

    kind = "photos" if a.image_url else "feed"
    try:
        if kind == "photos":
            payload = build_photo_payload(a.image_url, a.message, a.link)
        else:
            payload = build_feed_payload(a.message, a.link)
        url = f"{GRAPH}/{creds.get('page_id') or '<page_id>'}/{kind}"
    except ValueError as ex:
        print(f"ERROR: {ex}", file=sys.stderr)
        return 2

    absent = missing_live(creds, REQUIRED_LIVE)

    if not a.live:
        plan = {"dry_run": True, "endpoint": "POST " + url, "payload": payload,
                "credential_present": sorted(k for k in creds if creds.get(k)),
                "credential_missing_for_live": absent,
                "network": False}
        if a.json:
            print(json.dumps(plan, ensure_ascii=False, indent=1))
        else:
            print("DRY-RUN (no network, nothing posted)")
            print("endpoint: POST", url)
            print("payload:", json.dumps(payload, ensure_ascii=False))
            print("credential_missing_for_live:", absent or "none")
            if absent:
                print("HANDOFF @sanbou: create/own a Facebook Page, mint a Page access token with "
                      "pages_manage_posts (Meta app + Graph API Explorer, browser rail), then store "
                      + ", ".join(absent) + " via `secret.py set anicca-facebook <field> -` "
                      "(page_id is the numeric Page id, not the username).")
        return 0

    if absent:
        print(f"ERROR: cannot post live; credential missing {absent} (mint a Page access token). "
              f"Nothing posted.", file=sys.stderr)
        return 3
    return live_post(creds, kind, payload)


if __name__ == "__main__":
    sys.exit(main())
