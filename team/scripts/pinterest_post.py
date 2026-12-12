#!/usr/bin/env python3
"""pinterest_post.py: headless Pinterest API v5 poster (T1212-0720-CC-PRO, platform_coverage).

WHY THIS EXISTS
  `platform_poster_readiness.py` names "no headless poster: build it" as the blocker for pinterest
  (and facebook). Pinterest pins are created over pure HTTP (Pinterest API v5 `POST /v5/pins` with an
  OAuth access token), so pinterest can be posted to headlessly once an OAuth app token exists. This
  script is that rail. It is the pinterest twin of `reddit_post.py` (T1210-0632-CC-PRO): a built,
  provable poster that advances the readiness blocker from "no headless poster" to "mint a token".

DESIGN
  - Default is `--dry-run`: it builds and prints the exact `POST /v5/pins` body and makes ZERO network
    calls, so the rail is provable on a box with no Pinterest token yet.
  - `--live` posts via the access token stored in `anicca-pinterest`, then reads the new pin back
    (`GET /v5/pins/{id}`) and prints its public URL — it never trusts the create exit code alone. The
    store currently holds a login password only, so `--live` reports exactly the missing field
    (access_token, name only) and exits 3 without posting.
  - `--boards` lists the account's boards (`GET /v5/boards`) so the board_id to pin to can be read.

  Secret values are NEVER printed. The credential is read through `secret.py` (RULE ONE-SECRET-FILE);
  only field NAMES are reported.

USAGE
  python3 team/scripts/pinterest_post.py --board-id 123 --title "hi" --image-url https://x/y.jpg   # dry run
  python3 team/scripts/pinterest_post.py --board-id 123 --title hi --image-url URL --link https://aniccaai.com
  python3 team/scripts/pinterest_post.py --boards                        # list boards (needs token)
  python3 team/scripts/pinterest_post.py --board-id 123 --title hi --image-url URL --live
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SECRET_PY = os.path.join(HERE, "secret.py")
SECRET_NAME = "anicca-pinterest"
API_BASE = "https://api.pinterest.com/v5"

# Live posting needs an OAuth access token. The store holds a login password only today, so this
# list is what a --live attempt names when it refuses to post.
REQUIRED_LIVE = ["access_token"]

TITLE_MAX = 100
DESC_MAX = 500
LINK_MAX = 2048


def parse_kv(text: str) -> dict:
    """Parse the store's `key=value` block (or a JSON object) into a dict. Never logs values."""
    text = (text or "").strip()
    if not text:
        return {}
    if text.startswith("{"):
        try:
            d = json.loads(text)
            return {str(k): ("" if v is None else str(v)) for k, v in d.items()}
        except ValueError:
            return {}
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def load_creds() -> dict:
    """Read the pinterest credential through secret.py. Returns present fields (values never printed)."""
    try:
        p = subprocess.run([sys.executable, SECRET_PY, "get", SECRET_NAME],
                           capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.SubprocessError):
        return {}
    if p.returncode != 0:
        return {}
    return parse_kv(p.stdout)


def missing_live(creds: dict) -> list:
    """The REQUIRED_LIVE fields absent from the store (names only)."""
    return [f for f in REQUIRED_LIVE if not (creds.get(f) or "").strip()]


def build_pin_payload(board_id: str, title: str, description: str = "", link: str = "",
                      image_url: str = "", alt_text: str = "") -> dict:
    """The Pinterest API v5 `POST /v5/pins` JSON body.

    A pin needs a board and an image (media_source image_url). Title/description/link/alt_text are
    optional but bounded by the documented Pinterest limits, so an over-long field fails here rather
    than being silently rejected by the API after a live call.
    """
    board_id = (board_id or "").strip()
    title = (title or "").strip()
    if not board_id or not title:
        raise ValueError("board_id and title are required")
    if len(title) > TITLE_MAX:
        raise ValueError(f"title is {len(title)} chars > {TITLE_MAX}")
    description = (description or "").strip()
    if len(description) > DESC_MAX:
        raise ValueError(f"description is {len(description)} chars > {DESC_MAX}")
    link = (link or "").strip()
    if link and len(link) > LINK_MAX:
        raise ValueError(f"link is {len(link)} chars > {LINK_MAX}")
    image_url = (image_url or "").strip()
    if not image_url:
        raise ValueError("image_url is required (media_source source_type image_url)")
    payload = {
        "board_id": board_id,
        "title": title,
        "media_source": {"source_type": "image_url", "url": image_url},
    }
    if description:
        payload["description"] = description
    if link:
        payload["link"] = link
    if alt_text:
        payload["alt_text"] = alt_text.strip()
    return payload


def _http_json(url: str, headers: dict, method: str = "GET", body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read().decode("utf-8", "replace")
    return json.loads(raw) if raw else {}


def _auth_headers(token: str) -> dict:
    return {"Authorization": "Bearer " + token, "Content-Type": "application/json"}


def read_boards(creds: dict) -> dict:
    """GET /v5/boards — the account's boards (needs a token)."""
    return _http_json(API_BASE + "/boards?page_size=100", _auth_headers(creds["access_token"]))


def live_post(creds: dict, payload: dict) -> int:
    """POST /v5/pins then read the new pin back (GET /v5/pins/{id}). Returns 0 on a verified pin."""
    headers = _auth_headers(creds["access_token"])
    res = _http_json(API_BASE + "/pins", headers, method="POST", body=payload)
    pin_id = res.get("id")
    if not pin_id:
        code = res.get("code")
        msg = res.get("message")
        print(f"ERROR: pin create returned no id ({code or ''} {msg or ''})".strip(), file=sys.stderr)
        return 5
    back = _http_json(API_BASE + "/pins/" + urllib.parse.quote(str(pin_id)), headers)
    out = {
        "posted": True,
        "pin_id": pin_id,
        "url": f"https://www.pinterest.com/pin/{pin_id}/",
        "title_readback": back.get("title", ""),
        "board_readback": back.get("board_id", ""),
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["title_readback"] == payload["title"] else 6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Headless Pinterest API v5 poster (no browser)")
    ap.add_argument("--board-id", default=os.environ.get("PINTEREST_BOARD_ID", ""))
    ap.add_argument("--title", default="")
    ap.add_argument("--description", default="")
    ap.add_argument("--link", default="")
    ap.add_argument("--image-url", default="")
    ap.add_argument("--alt-text", default="")
    ap.add_argument("--boards", action="store_true", help="list boards (needs token), no post")
    ap.add_argument("--live", action="store_true", help="really post (owner rail only)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    creds = load_creds()
    absent = missing_live(creds)

    if a.boards:
        if absent:
            print(f"ERROR: cannot list boards; credential missing {absent}. "
                  f"Mint a Pinterest OAuth app access token.", file=sys.stderr)
            return 3
        try:
            data = read_boards(creds)
        except Exception as ex:  # network/format: report, never guess
            print(f"ERROR: boards read failed: {str(ex)[:120]}", file=sys.stderr)
            return 4
        items = data.get("items") or []
        boards = [{"id": b.get("id"), "name": b.get("name")} for b in items]
        print(json.dumps({"boards": boards}, ensure_ascii=False) if a.json else
              "\n".join(f"{b['id']}\t{b['name']}" for b in boards) or "(no boards)")
        return 0

    board_id = a.board_id or creds.get("board_id", "")
    try:
        payload = build_pin_payload(board_id, a.title, a.description, a.link, a.image_url, a.alt_text)
    except ValueError as ex:
        print(f"ERROR: {ex}", file=sys.stderr)
        return 2

    if not a.live:
        plan = {"dry_run": True, "endpoint": "POST " + API_BASE + "/pins", "payload": payload,
                "credential_present": sorted(k for k in creds if creds.get(k)),
                "credential_missing_for_live": absent,
                "network": False}
        if a.json:
            print(json.dumps(plan, ensure_ascii=False, indent=1))
        else:
            print("DRY-RUN (no network, nothing posted)")
            print("endpoint: POST", API_BASE + "/pins")
            print("payload:", json.dumps(payload, ensure_ascii=False))
            print("credential_missing_for_live:", absent or "none")
            if absent:
                print("HANDOFF @sanbou: mint a Pinterest OAuth app + access token "
                      "(developers.pinterest.com, browser rail) and store it via "
                      "`secret.py set anicca-pinterest access_token -`; then read the target board_id "
                      "with `--boards` and pass `--board-id`.")
        return 0

    if absent:
        print(f"ERROR: cannot post live; credential missing {absent} (mint a Pinterest OAuth app "
              f"access token). Nothing posted.", file=sys.stderr)
        return 3
    return live_post(creds, payload)


if __name__ == "__main__":
    sys.exit(main())
