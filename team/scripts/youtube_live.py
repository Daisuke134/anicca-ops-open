#!/usr/bin/env python3
"""YouTube Live via the YouTube Live Streaming API — replaces the browser/Studio human step.

Flow (YouTube Data API v3, REST over `requests`, no heavy google client libs needed):
  1. refresh the OAuth token (token JSON from anicca-ops/secrets via secret.py, never printed)
  2. POST /liveStreams                -> a stream (cdn.ingestionAddress + streamName for ffmpeg)
  3. POST /liveBroadcasts (bind=true) -> a broadcast bound to that stream
  4. ffmpeg pushes the RTMP source to the ingestion address
  5. POST /liveBroadcasts/transition  -> testing -> live
  6. (optional) transition -> complete and GET peakConcurrentViewers

Required OAuth scope: https://www.googleapis.com/auth/youtube (or youtube.force-ssl).
The current youtube-token-ch{1,2}.json only carry youtube.upload + youtube.readonly, so
the live endpoints answer 403 insufficientPermissions until the token is re-consented.
That re-consent is a HANDOFF (the agent that owns the Google rail does it), never a human step.

Usage:
  youtube_live.py --dry-run                 # no network writes: print the full plan
  youtube_live.py --json                    # machine-readable result on stdout
  youtube_live.py --go-live --file f.mp4 --title "..." [--privacy public]
  youtube_live.py --label ch1 --source 20261130-live.mp4 --duration 1800 --title "..."
Never prints tokens or stream keys.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCOPES_NEEDED = ["https://www.googleapis.com/auth/youtube",
                 "https://www.googleapis.com/auth/youtube.force-ssl"]
YOUTUBE_API = "https://www.googleapis.com/youtube/v3"
TOKEN_URI = "https://oauth2.googleapis.com/token"


def log(*a):
    print(*a, file=sys.stderr)


def secret_get(name, field=None):
    """Return a secret's value (or one field) via secret.py. Never logged."""
    cmd = ["python3", str(ROOT / "team/scripts/secret.py"), "get", name]
    if field:
        cmd.append(field)
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
    if r.returncode != 0:
        raise RuntimeError(f"secret.py get {name} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def load_token(label):
    """Return the token dict for a channel label (ch1/ch2/...)."""
    name = f"youtube-token-{label}.json"
    return json.loads(secret_get(name))


def refresh(creds):
    """Refresh the OAuth access token in memory. Returns the access token string."""
    import requests
    for k in ("client_id", "client_secret", "refresh_token"):
        if not creds.get(k):
            raise RuntimeError(f"token missing {k}")
    r = requests.post(TOKEN_URI, data={
        "client_id": creds["client_id"],
        "client_secret": creds["client_secret"],
        "refresh_token": creds["refresh_token"],
        "grant_type": "refresh_token",
    }, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"token refresh HTTP {r.status_code}: {r.text[:200]}")
    return r.json()["access_token"]


class YT:
    def __init__(self, access_token):
        self.tok = access_token

    def _headers(self):
        return {"Authorization": f"Bearer {self.tok}", "Content-Type": "application/json"}

    def call(self, method, path, body=None, params=None):
        import requests
        url = f"{YOUTUBE_API}/{path}"
        r = requests.request(method, url, headers=self._headers(),
                             params=params, json=body, timeout=60)
        if r.status_code >= 300:
            raise RuntimeError(f"{method} {path} -> HTTP {r.status_code}: {r.text[:300]}")
        return r.json()

    def live_streams_insert(self, title):
        return self.call("POST", "liveStreams", params={"part": "snippet,cdn,status"},
                         body={"snippet": {"title": title[:128]},
                               "cdn": {"frameRate": "variable", "resolution": "variable",
                                       "ingestionType": "rtmp"},
                               "status": {"streamStatus": "active"}})

    def live_broadcasts_insert(self, title, desc, stream_id, privacy="unlisted"):
        return self.call("POST", "liveBroadcasts", params={"part": "snippet,status"},
                         body={"snippet": {"title": title[:100], "description": desc[:5000]},
                               "status": {"privacyStatus": privacy,
                                          "selfDeclaredMadeForKids": False},
                               "contentDetails": {"enableAutoStart": False, "enableAutoStop": False,
                                                  "monitorStream": {"enableMonitorStream": False}},
                               "boundStreamId": stream_id},)


def plan(label, title, desc, duration, privacy):
    return {
        "label": label,
        "title": title,
        "privacy": privacy,
        "duration_min": duration // 60,
        "steps": [
            "refresh OAuth token (from anicca-ops/secrets, never printed)",
            "POST /liveStreams   -> ingestion address + stream name",
            "POST /liveBroadcasts (boundStreamId) -> broadcast id",
            "ffmpeg -re -i <source> -f flv <ingestionAddress>/<streamName>",
            "POST /liveBroadcasts/transition?broadcastStatus=testing",
            "POST /liveBroadcasts/transition?broadcastStatus=live",
            "encode; then transition?broadcastStatus=complete",
            "GET /liveBroadcasts (part=statistics) -> peakConcurrentViewers",
        ],
        "required_scope": "https://www.googleapis.com/auth/youtube",
    }


def run_dry(a):
    tok = None
    token_ok, scope_ok, stream_keys = False, False, False
    try:
        creds = load_token(a.label)
        token_ok = bool(creds.get("refresh_token") and creds.get("client_id"))
        scopes = creds.get("scopes") or []
        scope_ok = any(s in scopes for s in SCOPES_NEEDED)
    except Exception as e:
        log(f"[dry-run] token load: {e}")
    out = plan(a.label, a.title, a.desc, a.duration, a.privacy)
    out.update({
        "dry_run": True,
        "token_present": token_ok,
        "live_scope_present": scope_ok,
        "ffmpeg_present": shutil.which("ffmpeg") is not None,
        "source_present": bool(a.file and Path(a.file).exists()),
        "expected_403_until_reconsent": token_ok and not scope_ok,
    })
    return out


def run_live(a):
    import requests  # noqa: F401  (fail fast if missing)
    if not a.file or not Path(a.file).exists():
        raise RuntimeError(f"source file not found: {a.file}")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not on PATH")
    creds = load_token(a.label)
    tok = refresh(creds)
    yt = YT(tok)
    stream = yt.live_streams_insert(a.title)
    stream_id = stream["id"]
    addr = stream["cdn"]["ingestionInfo"]["ingestionAddress"]
    name = stream["cdn"]["ingestionInfo"]["streamName"]
    log(f"[live] stream created id={stream_id}")
    bc = yt.live_broadcasts_insert(a.title, a.desc, stream_id, a.privacy)
    bc_id = bc["id"]
    log(f"[live] broadcast created id={bc_id} privacy={a.privacy}")
    rtmp = f"{addr}/{name}"
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "warning", "-re",
                           "-i", a.file, "-c:v", "libx264", "-preset", "veryfast",
                           "-tune", "zerolatency", "-b:v", "2500k", "-maxrate", "2500k",
                           "-bufsize", "5000k", "-pix_fmt", "yuv420p", "-g", "50",
                           "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                           "-f", "flv", rtmp])
    time.sleep(a.warmup)
    yt.call("POST", "liveBroadcasts/transition", params={"broadcastStatus": "live", "id": bc_id,
                                                         "part": "status"})
    log("[live] on air")
    try:
        ff.wait(timeout=a.duration)
    except subprocess.TimeoutExpired:
        ff.terminate(); ff.wait(timeout=30)
    yt.call("POST", "liveBroadcasts/transition", params={"broadcastStatus": "complete",
                                                          "id": bc_id, "part": "status"})
    stats = yt.call("GET", "liveBroadcasts", params={"part": "statistics", "id": bc_id})
    s = (stats.get("items") or [{}])[0].get("statistics", {})
    return {"broadcast_id": bc_id, "stream_id": stream_id,
            "url": f"https://youtu.be/{bc_id}", "peak_concurrent_viewers": s.get("concurrentViewers")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="ch1", help="token label (youtube-token-<label>.json)")
    ap.add_argument("--title", default="Anicca live")
    ap.add_argument("--desc", default="")
    ap.add_argument("--file", default=None, help="local video / audio to stream")
    ap.add_argument("--duration", type=int, default=1800, help="seconds to stream")
    ap.add_argument("--warmup", type=int, default=8, help="seconds ffmpeg warms before going live")
    ap.add_argument("--privacy", default="unlisted", choices=["public", "unlisted", "private"])
    ap.add_argument("--go-live", action="store_true", help="actually create the stream + broadcast")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.dry_run or not a.go_live:
        res = run_dry(a)
    else:
        res = run_live(a)
    print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(json.dumps({"error": str(e)[:500]}))
        sys.exit(1)
