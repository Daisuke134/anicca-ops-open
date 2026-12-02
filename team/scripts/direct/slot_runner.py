#!/usr/bin/env python3
"""Run due items of team/distribution/direct-queue.json on the FREE direct paths (no Postiz).

Box cron: */5 * * * * flock -n /tmp/direct-slot.lock python3 team/scripts/direct/slot_runner.py
One item per run (browser tab hygiene). Writes status/url back to the queue, appends
team/metrics/direct-posts.jsonl and an ACTIVITY POSTED line, then commits+pushes those files.
Platforms: YouTube Studio or opt-in YouTube Data API recovery, plus TikTok after app audit.
"""
import argparse, datetime as dt, json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
Q = os.path.join(ROOT, "team/distribution/direct-queue.json")
LEDGER = os.path.join(ROOT, "team/metrics/direct-posts.jsonl")
JST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))


def valid_url(u):
    """Return u only if it is a real https URL. Uploaders print the literal 'None' when the
    link was not captured; before 2026-11-29 that string was recorded as status=posted."""
    if isinstance(u, str) and u.startswith("https://") and len(u) > len("https://x.co/"):
        return u
    return None


def sh(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def select_item(items, now, recovery_id):
    if recovery_id:
        return next((item for item in items
                     if item["id"] == recovery_id and item["platform"] == "youtube"
                     and item["status"] in ("queued", "skipped_stale", "failed")
                     and due_at(item) <= now), None)
    return min((item for item in items if item["status"] == "queued" and due_at(item) <= now),
               key=due_at, default=None)


def due_at(item):
    return dt.datetime.strptime(item["due_jst"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--recover-youtube", metavar="ID",
                        help="Publish one past-due Short after checking the channel for duplicates")
    parser.add_argument("--cdp", help="Verified Studio CDP endpoint for --recover-youtube")
    parser.add_argument("--youtube-api-label", choices=("ch1", "ch2"),
                        help="Use YouTube Data API credentials for --recover-youtube")
    args = parser.parse_args(argv)
    if args.recover_youtube and bool(args.cdp) == bool(args.youtube_api_label):
        parser.error("--recover-youtube requires exactly one of --cdp or --youtube-api-label")
    if (args.cdp or args.youtube_api_label) and not args.recover_youtube:
        parser.error("--cdp and --youtube-api-label require --recover-youtube")

    pulled = sh(["git", "pull", "-q", "--rebase", "--autostash", "origin", "main"])
    if pulled.returncode:
        print("BLOCKED: direct queue sync failed before publication", file=sys.stderr)
        return 1
    with open(Q, encoding="utf-8") as queue:
        q = json.load(queue)
    now = dt.datetime.now(JST)
    it = select_item(q["items"], now, args.recover_youtube)
    if it is None:
        if args.recover_youtube:
            print(f"BLOCKED: {args.recover_youtube} is not a recoverable due YouTube item",
                  file=sys.stderr)
            return 1
        return 0
    late = (now - due_at(it)).total_seconds() / 60
    if late > 180 and not args.recover_youtube:
        it["status"] = "skipped_stale"; it["note"] = f"{int(late)} min late"
    else:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write(it.get("caption", "")); cap = fh.name
        if it["platform"] == "youtube":
            command = [sys.executable, os.path.join(HERE, "yt_studio_upload.py"), "--file", it["file"],
                       "--title", it["title"], "--desc-file", cap]
            if args.cdp:
                command.extend(["--cdp", args.cdp])
            if args.youtube_api_label:
                command = [
                    sys.executable, os.path.join(HERE, "yt_api_publish.py"),
                    "--label", args.youtube_api_label, "--account", it["account"],
                    "--file", it["file"], "--title", it["title"], "--desc-file", cap, "--publish",
                ]
            try:
                r = sh(command, timeout=900)
            finally:
                os.unlink(cap)
            out = (r.stdout + r.stderr).strip().splitlines()
            prefixes = ("UPLOADED PUBLIC ", "EXISTING PUBLIC ") if args.youtube_api_label else ("UPLOADED PUBLIC ",)
            url = next((line.split()[-1] for line in out if line.startswith(prefixes)), None)
            if args.youtube_api_label and r.returncode != 0:
                url = None
            if args.youtube_api_label and not url:
                print(out[-1] if out else "BLOCKED: API uploader returned no public URL", file=sys.stderr)
                return 1
        elif it["platform"] == "tiktok":
            r = sh([sys.executable, os.path.join(HERE, "tt_api_post.py"), "--handle", it["account"].lstrip("@"),
                    "--file", it["file"], "--caption-file", cap], timeout=900)
            out = (r.stdout + r.stderr).strip().splitlines()
            try:
                url = json.loads(out[-1]).get("url")
            except Exception:
                url = None
        else:
            out, url = [f"unsupported platform {it['platform']}"], None
        url = valid_url(url)
        it["status"] = "posted" if url else "failed"
        it["url"] = url; it["posted_at"] = now.strftime("%Y-%m-%d %H:%M JST")
        it.pop("note", None)
        it.pop("error", None)
        if not url:
            it["error"] = " | ".join(out[-3:])[:400]
    json.dump(q, open(Q, "w"), ensure_ascii=False, indent=1)
    with open(LEDGER, "a") as fh:
        fh.write(json.dumps({k: it.get(k) for k in ("id", "platform", "account", "status", "url", "posted_at",
                                                    "source_url", "error")}, ensure_ascii=False) + "\n")
    act = os.path.join(ROOT, "team/ACTIVITY.md")
    with open(act, "a") as fh:
        fh.write(f"- {now:%Y-%m-%d %H:%M} JST | 参謀 (direct slot_runner) | {'POSTED' if it.get('url') else it['status'].upper()} | "
                 f"{it['platform']}:{it['account']} FREE direct path (no Postiz) {it.get('url') or it.get('error') or ''} | "
                 f"winner {it.get('source_url')} | team/distribution/direct-queue.json\n")
    sh(["git", "add", Q, LEDGER, act])
    committed = sh(["git", "commit", "-qm", f"direct slot_runner: {it['id']} {it['status']}"])
    print(it["id"], it["status"], it.get("url"))
    if committed.returncode:
        print("BLOCKED: queue result could not be committed; reconcile before retry", file=sys.stderr)
        return 1
    for _ in range(3):
        if sh(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0:
            return int(bool(args.recover_youtube and not url))
        if sh(["git", "pull", "-q", "--rebase", "--autostash", "origin", "main"]).returncode:
            break
    print("BLOCKED: queue result could not be pushed; reconcile before retry", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
