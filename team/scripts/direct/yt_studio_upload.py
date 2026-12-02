#!/usr/bin/env python3
"""Free YouTube Shorts path: upload through YouTube Studio in the box browser (signed-in session).

成田さん t4404u 2026-11-28: free direct path per account, no paid scheduler.
Opens its OWN new tab on the shared box Chrome (CDP), closes it at the end.
Prints the watch URL. Never touches other tabs, never reads cookies.

  python3 team/scripts/direct/yt_studio_upload.py --file x.mp4 --title "..." --desc-file d.txt [--dry-run]

2026-11-30 fix (T1130-2145-SHORTS-VERIFY):
  * CDP endpoint is auto-discovered (the box Chrome port is not stable: it ran on
    9223 before, now 9233 / 9224). Without this the old default 9223 was dead and every
    upload failed to connect.
  * The public URL is captured AFTER clicking "done"/publish, from the confirmation
    dialog (share-url input / anchor / page HTML), instead of being scraped from the
    upload page before publish — which yielded the literal "None" that slot_runner
    recorded as a failed/unknown post (yt-1129-holiday02).
"""
import argparse, asyncio, json as _json, re, sys, urllib.request
from playwright.async_api import async_playwright

# Box Chrome CDP candidates, probed in order; first reachable wins.
CDP_CANDIDATES = [
    "http://127.0.0.1:9223",
    "http://127.0.0.1:9233",
    "http://127.0.0.1:9224",
    "http://127.0.0.1:9222",
]

# Matches youtu.be/ID, youtube.com/shorts/ID and youtube.com/watch?v=ID (11-char id).
URL_RE = re.compile(
    r"https://(?:youtu\.be/|(?:www\.|m\.)?youtube\.com/(?:shorts/|watch\?v=))[\w-]{11}"
)
# Extracts just the 11-char video id from any of the above forms.
ID_RE = re.compile(r"(?:youtu\.be/|youtube\.com/(?:shorts/|watch\?v=))([\w-]{11})")


def discover_cdp(candidates=None):
    """Return the first CDP endpoint that answers /json/version, else None."""
    for u in candidates or CDP_CANDIDATES:
        try:
            with urllib.request.urlopen(u.rstrip("/") + "/json/version", timeout=2) as r:
                _json.load(r)
                return u.rstrip("/")
        except Exception:
            continue
    return None


def extract_url(html):
    """First YouTube video URL found in an HTML blob, or None."""
    m = URL_RE.search(html or "")
    return m.group(0) if m else None


def normalize_short(url):
    """Turn any YouTube video URL into a canonical Shorts URL (or return None)."""
    m = ID_RE.search(url or "")
    return f"https://youtube.com/shorts/{m.group(1)}" if m else None


async def run(a):
    cdp = a.cdp or discover_cdp()
    if not cdp:
        print(f"BLOCKED: no CDP endpoint reachable (tried {', '.join(CDP_CANDIDATES)})")
        return 4
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp(cdp)
        ctx = b.contexts[0]
        pg = await ctx.new_page()
        try:
            await pg.goto("https://studio.youtube.com/", timeout=60000, wait_until="domcontentloaded")
            await pg.wait_for_timeout(5000)
            if "accounts.google.com" in pg.url:
                print("BLOCKED: YouTube Studio not signed in"); return 3
            await pg.click("#upload-icon", timeout=20000)
            fi = pg.locator("input[type=file]").first
            await fi.set_input_files(a.file, timeout=30000)
            title = pg.locator("#title-textarea #textbox, ytcp-social-suggestions-textbox#title-textarea #textbox").first
            await title.wait_for(timeout=60000)
            await pg.wait_for_timeout(2500)
            await title.click(); await pg.keyboard.press("Control+A"); await pg.keyboard.type(a.title[:100])
            desc = open(a.desc_file, encoding="utf-8").read().strip() if a.desc_file else ""
            if desc:
                d = pg.locator("#description-textarea #textbox").first
                await d.click(); await pg.keyboard.type(desc)
            await pg.locator("tp-yt-paper-radio-button[name=VIDEO_MADE_FOR_KIDS_NOT_MFK]").first.click(timeout=20000)
            for _ in range(3):
                await pg.click("#next-button", timeout=20000); await pg.wait_for_timeout(1500)
            vis = "PRIVATE" if a.dry_run else "PUBLIC"
            await pg.locator(f"tp-yt-paper-radio-button[name={vis}]").first.click(timeout=20000)
            await pg.wait_for_timeout(2000)
            await pg.screenshot(path="/tmp/yt-studio-vis.png")
            # wait for upload to finish before publishing (done button enabled)
            for _ in range(120):
                dis = await pg.locator("#done-button").get_attribute("aria-disabled")
                if dis in (None, "false"): break
                await pg.wait_for_timeout(2000)
            await pg.click("#done-button", timeout=20000)
            await pg.wait_for_timeout(8000)
            await pg.screenshot(path="/tmp/yt-studio-after.png")

            # Capture the URL AFTER publish from the confirmation dialog, not before.
            link = None
            try:
                inp = pg.locator("#share-url, input#share-url").first
                if await inp.count():
                    link = (await inp.input_value()) or None
            except Exception:
                pass
            if not link:
                try:
                    href = await pg.locator(
                        "a[href*='youtu.be/'], a[href*='youtube.com/shorts'], a[href*='youtube.com/watch?v=']"
                    ).first.get_attribute("href", timeout=5000)
                    link = href
                except Exception:
                    pass
            if not link:
                link = extract_url(await pg.content())
            short = normalize_short(link)
            if short:
                print("UPLOADED", vis, short)
                return 0
            print("BLOCKED: published but public URL not captured from confirmation dialog")
            return 5
        except Exception as e:
            await pg.screenshot(path="/tmp/yt-studio-err.png"); raise
        finally:
            await pg.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True); ap.add_argument("--title", required=True)
    ap.add_argument("--desc-file"); ap.add_argument("--cdp", default=None,
                    help="CDP endpoint; omit to auto-discover 9223/9233/9224/9222")
    ap.add_argument("--dry-run", action="store_true")
    sys.exit(asyncio.run(run(ap.parse_args())))
