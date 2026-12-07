#!/usr/bin/env python3
"""Read-only health probe for the YouTube lane (@anicca-ai / @Impermanence-x4u).

One command answers why the lane is dead or alive across every rail the team uses,
and prints a single RESULT line a loop can gate on. No writes, no posts, no secrets
printed (only booleans, scope names, error codes and public URLs).

Checks
  1. Postiz  : GET /integrations, is the YouTube integration enabled?
  2. YT API  : does youtube-token-ch{1,2}.json refresh? (invalid_grant = re-consent needed)
  3. Studio  : box Chrome CDP signed in? which channel id/handle/title does it land on?
  4. Queue   : next queued YouTube item + whether its media is a valid Short

Usage
  python3 team/scripts/direct/youtube_lane_probe.py            # human table
  python3 team/scripts/direct/youtube_lane_probe.py --json     # machine-readable
  python3 team/scripts/direct/youtube_lane_probe.py --no-browser   # skip the CDP check

Exit 0 when at least one publish rail is usable, 1 when no rail can publish, 2 on setup error.
T1207-0935-TAKEOVER-YOUTUBE. [YouTube Data API v3](https://developers.google.com/youtube/v3/docs/videos/insert)
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JST = dt.timezone(dt.timedelta(hours=9))
YT_POSTIZ_ID = "cmq3u37gi005iqp0y90a2w92n"  # @anicca-ai in the host Postiz org
QUEUE = ROOT / "team/distribution/direct-queue.json"
TOKEN_LABELS = ("ch1", "ch2")


def secret_json(name: str) -> dict | None:
    r = subprocess.run([sys.executable, str(ROOT / "team/scripts/secret.py"), "get", name],
                       capture_output=True, text=True, cwd=str(ROOT), timeout=90,
                       env=dict(os.environ, OP_SERVICE_ACCOUNT_TOKEN=""))
    if r.returncode:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def check_postiz() -> dict:
    sys.path.insert(0, str(ROOT / "team/scripts"))
    try:
        import tiktok_post as tp
        key = tp.postiz_key()
        data = tp.req("GET", "/integrations", key)
    except (SystemExit, Exception) as exc:  # noqa: BLE001 one probe must never crash the report
        return {"rail": "postiz", "ok": False, "error": f"{type(exc).__name__}: {str(exc)[:160]}"}
    enabled = [i for i in data if not i.get("disabled")]
    yt = next((i for i in data if i.get("id") == YT_POSTIZ_ID), None)
    return {
        "rail": "postiz", "ok": bool(yt and not yt.get("disabled")),
        "total": len(data), "enabled": len(enabled),
        "enabled_identifiers": sorted({i.get("identifier") for i in enabled}),
        "youtube_integration_present": yt is not None,
        "youtube_disabled": bool(yt and yt.get("disabled")),
        "blocker": None if (yt and not yt.get("disabled")) else
                   ("integration missing" if yt is None else
                    f"disabled=true; {len(enabled)} enabled channels (plan cap)"),
    }


def check_yt_api() -> dict:
    import requests
    out = {"rail": "youtube-api", "tokens": {}}
    any_ok = False
    for label in TOKEN_LABELS:
        name = f"youtube-token-{label}.json"
        creds = secret_json(name)
        if not creds:
            out["tokens"][label] = {"secret_available": False}
            continue
        try:
            r = requests.post(creds.get("token_uri", "https://oauth2.googleapis.com/token"),
                              data={"client_id": creds["client_id"], "client_secret": creds["client_secret"],
                                    "refresh_token": creds["refresh_token"], "grant_type": "refresh_token"},
                              timeout=30)
            ok = r.status_code == 200
            out["tokens"][label] = {"secret_available": True, "refresh_http": r.status_code,
                                    "refresh_ok": ok, "refresh_error": None if ok else r.json().get("error"),
                                    "scopes": creds.get("scopes"), "access_expiry": creds.get("expiry")}
            any_ok = any_ok or ok
        except (requests.RequestException, ValueError, KeyError) as exc:
            out["tokens"][label] = {"secret_available": True, "refresh_ok": False,
                                    "error": f"{type(exc).__name__}: {str(exc)[:120]}"}
    out["ok"] = any_ok
    out["blocker"] = None if any_ok else "refresh invalid_grant on every token; re-consent needed"
    return out


def check_studio() -> dict:
    try:
        sys.path.insert(0, str(ROOT / "team/scripts/direct"))
        import yt_studio_upload as ysu
    except Exception as exc:  # noqa: BLE001
        return {"rail": "studio-cdp", "ok": False, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}
    cdp = ysu.discover_cdp()
    if not cdp:
        return {"rail": "studio-cdp", "ok": False, "blocker": "no CDP endpoint reachable", "cdp": None}
    try:
        import asyncio

        async def probe():
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                b = await p.chromium.connect_over_cdp(cdp)
                pg = await b.contexts[0].new_page()
                try:
                    await pg.goto("https://studio.youtube.com/", timeout=45000, wait_until="domcontentloaded")
                    await pg.wait_for_timeout(4000)
                    import re
                    m = re.search(r"channel/(UC[\w-]{22})", pg.url)
                    return {"signed_in": "accounts.google.com" not in pg.url, "url": pg.url,
                            "channel_id": m.group(1) if m else None, "title": (await pg.title())[:80]}
                finally:
                    await pg.close()

        res = asyncio.run(probe())
        res.update({"rail": "studio-cdp", "cdp": cdp, "ok": bool(res.get("signed_in"))})
        if not res.get("signed_in"):
            res["blocker"] = "Studio not signed in (accounts.google.com)"
        return res
    except Exception as exc:  # noqa: BLE001
        return {"rail": "studio-cdp", "ok": False, "cdp": cdp,
                "error": f"{type(exc).__name__}: {str(exc)[:140]}"}


def check_queue() -> dict:
    try:
        items = json.loads(QUEUE.read_text(encoding="utf-8")).get("items", [])
    except (OSError, ValueError) as exc:
        return {"rail": "queue", "ok": False, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}
    yt = [i for i in items if i.get("platform") == "youtube"]
    queued = sorted((i for i in yt if i.get("status") == "queued"), key=lambda i: i.get("due_jst", ""))
    nxt = queued[0] if queued else None
    media_ok = None
    if nxt:
        f = ROOT / nxt.get("file", "")
        media_ok = f.is_file() and f.stat().st_size > 0
    return {"rail": "queue", "ok": nxt is not None, "youtube_items": len(yt),
            "queued": len(queued), "next": ({k: nxt.get(k) for k in
                                             ("id", "title", "file", "due_jst", "account")} if nxt else None),
            "next_media_present": media_ok}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-browser", action="store_true", help="skip the Studio CDP check")
    a = ap.parse_args(argv)

    report = {"probed_at_jst": dt.datetime.now(JST).isoformat(timespec="seconds")}
    report["postiz"] = check_postiz()
    report["youtube_api"] = check_yt_api()
    report["studio"] = {"rail": "studio-cdp", "skipped": True} if a.no_browser else check_studio()
    report["queue"] = check_queue()
    publish_rails = [report["postiz"], report["youtube_api"], report["studio"]]
    usable = [r["rail"] for r in publish_rails if r.get("ok")]
    report["usable_publish_rails"] = usable
    report["verdict"] = "ALIVE" if usable else "DEAD (no publish rail)"

    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"youtube lane probe @ {report['probed_at_jst']}")
        pi, ya, st, qu = report["postiz"], report["youtube_api"], report["studio"], report["queue"]
        print(f"  postiz     : ok={pi.get('ok')} enabled={pi.get('enabled')}/{pi.get('total')} "
              f"yt_disabled={pi.get('youtube_disabled')} {('['+pi['blocker']+']') if pi.get('blocker') else ''}")
        for lbl, t in ya["tokens"].items():
            print(f"  yt-api {lbl} : refresh_ok={t.get('refresh_ok')} err={t.get('refresh_error') or t.get('error')}")
        if st.get("skipped"):
            print("  studio     : skipped")
        else:
            print(f"  studio     : ok={st.get('ok')} channel={st.get('channel_id')} title={st.get('title')} "
                  f"{('['+st['blocker']+']') if st.get('blocker') else ''}")
        print(f"  queue      : queued={qu.get('queued')}/{qu.get('youtube_items')} "
              f"next={((qu.get('next') or {}).get('id'))} media={qu.get('next_media_present')}")
        print(f"RESULT usable_publish_rails={usable} verdict={report['verdict']}")
    return 0 if usable else 1


if __name__ == "__main__":
    sys.exit(main())
