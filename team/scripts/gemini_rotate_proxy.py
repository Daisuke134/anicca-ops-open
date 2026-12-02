#!/usr/bin/env python3
"""Local OpenAI-compatible proxy that spreads calls over Gemini free-tier models.

Each Gemini/Gemma model has its own free daily quota (e.g. 20 RPD for
gemini-2.5-flash-lite), so one model is too small for a multi-agent run.
This proxy rewrites `model` and, on HTTP 429/503, retries the same request on
the next model. Daily-quota 429s retire that model until restart.

Key: env LLM_API_KEY or /dev/shm/anicca-secrets/macmini-gemini (never printed).
Usage: python3 team/scripts/gemini_rotate_proxy.py [--port 8787]
Then point clients at http://127.0.0.1:8787/v1 with any api key.
Stats: GET /stats  (model -> served/429 counts)
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = "https://generativelanguage.googleapis.com/v1beta/openai"
MODELS = [m for m in os.environ.get("ROTATE_MODELS", ",".join([
    "gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite-preview", "gemini-2.5-flash-lite",
    "gemma-4-26b-a4b-it", "gemma-4-31b-it",
    "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash",
    "gemini-flash-latest", "gemini-3-flash-preview", "gemini-2.5-flash",
])).split(",") if m]
KEY = os.environ.get("LLM_API_KEY") or json.load(open("/dev/shm/anicca-secrets/macmini-gemini"))["api_key"]
LOCK = threading.Lock()
DEAD: set[str] = set()
COOL: dict[str, float] = {}
STATS: dict[str, dict] = {m: {"ok": 0, "429": 0, "err": 0} for m in MODELS}
CURSOR = [0]


def pick() -> list[str]:
    with LOCK:
        now = time.time()
        alive = [m for m in MODELS if m not in DEAD]
        start = CURSOR[0] % max(1, len(alive))
        order = alive[start:] + alive[:start]
        return [m for m in order if COOL.get(m, 0) <= now] + [m for m in order if COOL.get(m, 0) > now]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.endswith("/stats"):
            return self._send(200, json.dumps({"stats": STATS, "dead": sorted(DEAD)}).encode())
        if self.path.endswith("/models"):
            return self._send(200, json.dumps({"object": "list", "data": [{"id": m, "object": "model"} for m in MODELS]}).encode())
        self._send(404, b"{}")

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except Exception:
            return self._send(400, b'{"error":"bad json"}')
        path = self.path.replace("/v1", "", 1) if self.path.startswith("/v1") else self.path
        last = (502, b'{"error":"no model available"}')
        for rnd in range(3):
            for m in pick():
                body["model"] = m
                body.pop("stream", None) if body.get("stream") is False else None
                req = urllib.request.Request(UPSTREAM + path, data=json.dumps(body).encode(), method="POST",
                                             headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
                try:
                    with urllib.request.urlopen(req, timeout=180) as r:
                        out = r.read()
                    with LOCK:
                        STATS[m]["ok"] += 1
                        CURSOR[0] += 1
                    return self._send(200, out)
                except urllib.error.HTTPError as e:
                    txt = e.read()
                    last = (e.code, txt)
                    with LOCK:
                        if e.code == 429:
                            STATS[m]["429"] += 1
                            if b"PerDay" in txt:
                                DEAD.add(m)
                            else:
                                COOL[m] = time.time() + 30
                        else:
                            STATS[m]["err"] += 1
                    if e.code in (429, 500, 503, 504):
                        continue
                    if e.code == 400 and b"not supported" in txt.lower():
                        continue
                    return self._send(e.code, txt)
                except Exception as e:
                    with LOCK:
                        STATS[m]["err"] += 1
                    last = (502, json.dumps({"error": type(e).__name__}).encode())
                    continue
            time.sleep(20 * (rnd + 1))
        self._send(last[0], last[1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args()
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
