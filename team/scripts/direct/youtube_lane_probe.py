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
  5. Direct  : is the box cron's slot_runner checkout (/workspace/direct-runner-wt) on main,
               clean, and therefore able to publish? A stranded/dirty checkout makes the
               scheduled path die silently even when Studio/Postiz look fine - this is the
               signal that was missing for the 12-02..12-07 blackout (T1207-1023-TAKEOVER-YOUTUBE).

usage
  python3 team/scripts/direct/youtube_lane_probe.py            # human table
  python3 team/scripts/direct/youtube_lane_probe.py --json     # machine-readable
  python3 team/scripts/direct/youtube_lane_probe.py --no-browser   # skip the CDP check

Exit 0 when the lane can self-publish (a provider rail is usable AND the box cron's
slot_runner checkout is on main and clean), 1 otherwise, 2 on setup error. Requiring
both stops a cosmetic "Studio is signed in" from masking a stranded cron checkout.
T1207-0935-TAKEOVER-YOUTUBE, T1207-1023-TAKEOVER-YOUTUBE. [YouTube Data API v3](https://developers.google.com/youtube/v3/docs/videos/insert)
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JST = dt.timezone(dt.timedelta(hours=9))
YT_POSTIZ_ID = "cmq3u37gi005iqp0y90a2w92n"  # @anicca-ai in the host Postiz org
QUEUE = ROOT / "team/distribution/direct-queue.json"
TOKEN_LABELS = ("ch1", "ch2")
AUTOMATED_CHECKOUT = Path(os.environ.get("DIRECT_RUNNER_WT", "/workspace/direct-runner-wt"))
# Fresh-runway rule shared with check_queue_volume.py: >= this many queued items per JST day.
MIN_PER_DAY = 2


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


def check_queue(now: dt.datetime | None = None) -> dict:
    """Content health for the next 2 JST days, not merely "is any item queued".

    Root cause of the recurring dry lane (T1208-0023-TAKEOVER-YOUTUBE): the probe called the
    queue OK whenever a queued item existed, so on 2026-12-08 four items dated 12-01/12-02 (six
    days stale, all destined for skipped_stale by slot_runner) read as "queue ok=True". Nothing
    measured *fresh* runway, so the lane emptied without an alarm. We now count queued YouTube
    items due on each of the next two JST days (the same rule check_queue_volume.py enforces)
    and require >= MIN_PER_DAY on both; a stale-only queue reads ok=False.
    """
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
    today = (now or dt.datetime.now(JST)).astimezone(JST).date()
    days = [today + dt.timedelta(days=n) for n in range(1, 3)]
    fresh = {d: 0 for d in days}
    for i in queued:
        try:
            d = dt.datetime.strptime(i["due_jst"], "%Y-%m-%d %H:%M").date()
        except (KeyError, ValueError):
            continue
        if d in fresh:
            fresh[d] += 1
    low_days = [d.isoformat() for d in days if fresh[d] < MIN_PER_DAY]
    return {"rail": "queue", "ok": not low_days, "youtube_items": len(yt),
            "queued": len(queued), "next": ({k: nxt.get(k) for k in
                                             ("id", "title", "file", "due_jst", "account")} if nxt else None),
            "next_media_present": media_ok,
            "fresh_per_day": {d.isoformat(): fresh[d] for d in days},
            "min_per_day": MIN_PER_DAY, "low_days": low_days,
            "blocker": None if not low_days else
                       f"fresh runway below {MIN_PER_DAY}/day on {low_days}: the queued items do not cover the next 2 JST days"}


def _git(path: Path, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=30)
        return r.returncode, (r.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def check_automated_rail() -> dict:
    """The scheduled path: box cron runs slot_runner.py from AUTOMATED_CHECKOUT every 5 min.

    slot_runner starts with `git pull -q --rebase origin main`, which fails (and returns
    BLOCKED before any publish) when the checkout is stranded on a non-main branch, is dirty
    with a rebase conflict, or cannot fast-forward. That is the failure that read as five days
    of silence. The checkout is a linked worktree where `main` is already checked out in the
    primary tree, so healthy means HEAD == origin/main (on branch `main` or detached), clean.
    """
    d = AUTOMATED_CHECKOUT
    out = {"rail": "direct-cron", "path": str(d)}
    if not (d / ".git").exists():
        out.update(ok=False, blocker=f"no git checkout at {d}")
        return out
    rc, branch = _git(d, "rev-parse", "--abbrev-ref", "HEAD")
    if rc:
        out.update(ok=False, blocker=f"not a git checkout at {d}")
        return out
    _git(d, "fetch", "-q", "origin", "main")
    rc_head, head = _git(d, "rev-parse", "HEAD")
    rc_main, main = _git(d, "rev-parse", "origin/main")
    rc, porcelain = _git(d, "status", "--porcelain")
    dirty = sorted({ln[3:] for ln in porcelain.splitlines() if ln.strip()}) if rc == 0 else []
    on_main = rc_head == 0 and rc_main == 0 and head == main
    out.update(branch=branch, head=head[:12], origin_main=main[:12], on_main=on_main,
               dirty_files=len(dirty), dirty_sample=dirty[:5])
    blockers = []
    if not on_main:
        n = _git(d, "rev-list", "--count", f"{head}..{main}")[1] if head else "?"
        blockers.append(f"HEAD {head[:12]} != origin/main {main[:12]} ({n} behind); "
                        f"the cron's git pull --rebase cannot fast-forward")
    if dirty:
        blockers.append(f"{len(dirty)} uncommitted/conflicted path(s); git pull --rebase aborts")
    out.update(ok=not blockers, blocker="; ".join(blockers) or None)
    return out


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
    report["automated"] = check_automated_rail()
    # A provider rail (Postiz / API / Studio) is what actually publishes. The cron checkout
    # does not publish by itself - it drives Studio, so it is reported next to the rails as
    # the reason the scheduled path is silent, not counted as a rail that can publish alone.
    publish_rails = [report["postiz"], report["youtube_api"], report["studio"]]
    usable = [r["rail"] for r in publish_rails if r.get("ok")]
    report["usable_publish_rails"] = usable
    report["automated_ok"] = bool(report["automated"].get("ok"))
    report["queue_ok"] = bool(report["queue"].get("ok"))
    report["verdict"] = "ALIVE" if usable else "DEAD (no publish rail)"
    # Self-publishing requires all three: a usable provider rail, a healthy cron checkout, AND
    # fresh queued inventory. A signed-in Studio + healthy cron with a dry/stale queue posts
    # nothing, which is the second half of the recurring blackout this probe exists to catch.
    report["lane_self_publishing"] = bool(usable) and report["automated_ok"] and report["queue_ok"]

    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"youtube lane probe @ {report['probed_at_jst']}")
        pi, ya, st, qu, au = report["postiz"], report["youtube_api"], report["studio"], report["queue"], report["automated"]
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
              f"next={((qu.get('next') or {}).get('id'))} media={qu.get('next_media_present')} "
              f"fresh={qu.get('fresh_per_day')} "
              f"{('['+qu['blocker']+']') if qu.get('blocker') else ''}")
        print(f"  direct-cron: ok={au.get('ok')} branch={au.get('branch')} dirty={au.get('dirty_files')} "
              f"{('['+au['blocker']+']') if au.get('blocker') else ''}")
        print(f"RESULT usable_publish_rails={usable} automated_ok={report['automated_ok']} "
              f"queue_ok={report['queue_ok']} self_publishing={report['lane_self_publishing']} verdict={report['verdict']}")
    # A usable provider rail is not enough: if the box cron's checkout is stranded, the
    # scheduled path pulls-and-aborts every 5 min and posts nothing, which is the exact
    # false-ALIVE that hid the 12-02..12-07 blackout. Exit 0 only when a rail can publish
    # AND the cron checkout is healthy, so a monitoring line alarms on the real state.
    return 0 if report["lane_self_publishing"] else 1


if __name__ == "__main__":
    sys.exit(main())
