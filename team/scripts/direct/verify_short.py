#!/usr/bin/env python3
"""Verify a posted YouTube Short is public and read its view count.

Used for the post-slot acceptance check (T1130-2145-SHORTS-VERIFY): after the
direct slot_runner publishes, run this to confirm the YouTube URL is public and to
record the view count.

  python3 team/scripts/direct/verify_short.py --url https://youtube.com/shorts/ID
  python3 team/scripts/direct/verify_short.py --queue yt-1201-am-affirm
  python3 team/scripts/direct/verify_short.py --day 2026-12-01     # all posted items that day

Exit 0 if every checked item is public (isUnlisted=false) with a title; else 1.
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
QUEUE = os.path.join(ROOT, "team/distribution/direct-queue.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
ID_RE = re.compile(r"(?:youtu\.be/|youtube\.com/(?:shorts/|watch\?v=))([\w-]{11})")


def vid(url):
    m = ID_RE.search(url or "")
    return m.group(1) if m else None


def fetch_watch(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    headers = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            # curl fallback (urllib gets 429 from YouTube far more often than curl)
            try:
                out = subprocess.run(
                    ["curl", "-sS", "-m", "20", "-A", UA, "-H", "Accept-Language: en-US,en;q=0.9", url],
                    capture_output=True, text=True, timeout=30,
                )
                if out.returncode == 0 and len(out.stdout) > 5000:
                    return out.stdout
            except Exception as e2:
                last = e2
            time.sleep(2)
    raise last


def parse(html, video_id):
    def g(pat, default=None):
        m = re.search(pat, html)
        return m.group(1) if m else default
    title = g(r'<meta name="title" content="([^"]*)"') or g(r'"title":"([^"]*)"', "")
    views = g(r'"viewCount":"(\d+)"')
    unlisted = g(r'"isUnlisted":(true|false)')
    channel = g(r'"canonicalBaseUrl":"(/@[^"/]*)')
    return {
        "video_id": video_id,
        "url": f"https://youtube.com/shorts/{video_id}",
        "title": title,
        "views": int(views) if views is not None else None,
        "is_public": (unlisted == "false"),
        "channel": channel,
    }


def check(url):
    i = vid(url)
    if not i:
        return {"url": url, "error": "no video id in url", "is_public": False}
    try:
        return parse(fetch_watch(i), i)
    except Exception as e:
        return {"url": url, "error": str(e), "is_public": False}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--queue")
    ap.add_argument("--day", help="YYYY-MM-DD: check every posted yt item due that JST day")
    a = ap.parse_args(argv)

    targets = []
    if a.url:
        targets.append(a.url)
    elif a.queue:
        items = json.load(open(QUEUE))["items"]
        it = next((x for x in items if x.get("id") == a.queue), None)
        if not it:
            print(f"no queue item {a.queue}"); return 1
        if it.get("status") != "posted" or not it.get("url"):
            print(f"{a.queue}: status={it.get('status')} url={it.get('url')} (not posted yet)"); return 1
        targets.append(it["url"])
    elif a.day:
        items = json.load(open(QUEUE))["items"]
        for x in items:
            if x.get("due_jst", "").startswith(a.day) and x.get("platform") in ("youtube", "yt"):
                if x.get("status") == "posted" and x.get("url"):
                    targets.append(x["url"])
                else:
                    print(f"{x['id']}: NOT posted (status={x.get('status')})")
        if not targets:
            print(f"{a.day}: no posted yt items yet"); return 1
    else:
        ap.error("need --url, --queue or --day")

    ok = True
    for u in targets:
        r = check(u)
        print(json.dumps(r, ensure_ascii=False))
        ok &= bool(r.get("is_public")) and bool(r.get("title"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
