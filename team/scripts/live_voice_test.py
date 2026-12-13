#!/usr/bin/env python3
"""Live voice room test harness (T1213-1545-LIVE-ROOM-SHIP).

One command that proves and records the aniccaai.com/live "Talk to Anicca now"
voice room: check GET /live/health, run N real POST /live/turn turns, and log
each turn's latencyMs + input/output tokens + cost into team/metrics/LIVE-VOICE-TEST.md.

Why this exists: the room is a stateless browser voice demo. "Ship it" is only
proven by a health 200 AND real turns that return reply + latency + token usage.
This turns that into a repeatable measurement instead of a one-off curl, and it is
the +24h re-measure entry point (a fresh dated `run` block is the turns metric).

Zero paid tools: it only calls the deployed endpoint (gpt-4o-mini on the existing
OPENAI_API_KEY, free in-browser speech on the client). No key, no new account.

Usage (base = the API root the VoiceRoom posts to, i.e. .../api):
  python3 team/scripts/live_voice_test.py health --base https://anicca-proxy-production.up.railway.app/api
  python3 team/scripts/live_voice_test.py run    --base https://anicca-proxy-production.up.railway.app/api --turns 4
  python3 team/scripts/live_voice_test.py selftest

The public page itself is checked with plain curl (outside this harness):
  curl -s -o /dev/null -w '%{http_code}\\n' https://aniccaai.com/live   # expect 200 once deployed

Exit: 0 ok, 1 endpoint not ok / turn failed, 2 network error / bad args.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_MARKDOWN = os.path.join(ROOT, "team", "metrics", "LIVE-VOICE-TEST.md")

# gpt-4o-mini standard list price, per 1M tokens. This is the model the /live/turn
# route hardcodes. NOTE: gpt-4o-mini was NOT on the live OpenAI pricing page when
# checked 2026-12-13 (only gpt-6.x models are listed), so this is its last published
# standard rate. Verify before relying on the $ figure; see PRICE_BASIS in the log.
PRICE_INPUT_PER_1M = 0.15
PRICE_OUTPUT_PER_1M = 0.60
PRICE_BASIS = (
    "gpt-4o-mini standard list price $0.15/1M input, $0.60/1M output "
    "(last published rate; not listed on the 2026-12-13 pricing page — verify before quoting $)"
)

TURN_TEXTS = [
    "I have a huge pile of work today and I feel overwhelmed.",
    "I keep putting off the one thing I should do first.",
    "I have about twenty minutes before my next meeting.",
    "Okay, what should I do right after that?",
]

SAY_MAX = 500


def cost_usd(input_tokens, output_tokens):
    """Per-turn cost in USD from token counts. Missing counts contribute 0."""
    inp = input_tokens or 0
    out = output_tokens or 0
    return inp / 1_000_000 * PRICE_INPUT_PER_1M + out / 1_000_000 * PRICE_OUTPUT_PER_1M


def http_json(method, url, body=None, timeout=20):
    """Minimal JSON HTTP with no third-party deps. Returns (status, dict).

    A non-JSON body (e.g. an Express 404 HTML page) comes back as {} so a dead
    endpoint is reported as a status, never a crash. HTTPError is not raised.
    """
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as e:  # 4xx/5xx still carry a body
        raw = e.read().decode("utf-8", "replace")
        status = e.code
    try:
        parsed = json.loads(raw) if raw else {}
    except ValueError:
        parsed = {"_raw": raw[:300]}
    return status, parsed if isinstance(parsed, dict) else {"_raw": parsed}


def health(base):
    url = base.rstrip("/") + "/live/health"
    status, data = http_json("GET", url)
    ok = status == 200 and bool(data.get("ok"))
    return ok, status, data, url


def run_turns(base, turns, timeout=30):
    """POST `turns` real turns. Returns (ok, rows, error)."""
    base = base.rstrip("/")
    history = []
    rows = []
    for i, text in enumerate(TURN_TEXTS[:turns], 1):
        url = base + "/live/turn"
        status, data = http_json("POST", url, {"text": text, "history": history}, timeout=timeout)
        if status != 200:
            err = data.get("error") or data.get("_raw") or "unknown"
            return False, rows, f"turn {i} HTTP {status}: {err}"
        reply = str(data.get("reply") or "")
        usage = data.get("usage") or {}
        inp = usage.get("input_tokens")
        out = usage.get("output_tokens")
        lat = data.get("latencyMs")
        if not isinstance(lat, (int, float)):
            lat = None
        rows.append({
            "turn": i,
            "text": text,
            "reply": reply,
            "input_tokens": inp,
            "output_tokens": out,
            "latency_ms": lat,
            "cost_usd": cost_usd(inp, out),
        })
        history = (history + [
            {"role": "user", "content": text},
            {"role": "assistant", "content": reply},
        ])[-10:]
    return True, rows, None


def summarize(rows):
    n = len(rows)
    sum_in = sum((r["input_tokens"] or 0) for r in rows)
    sum_out = sum((r["output_tokens"] or 0) for r in rows)
    lats = [r["latency_ms"] for r in rows if isinstance(r["latency_ms"], (int, float))]
    sum_lat = sum(lats)
    avg_lat = (sum_lat / len(lats)) if lats else None
    total_cost = sum(r["cost_usd"] for r in rows)
    per_min = None
    if sum_lat and sum_lat > 0:
        minutes = sum_lat / 60000.0
        per_min = total_cost / minutes
    return {
        "turns": n,
        "sum_input_tokens": sum_in,
        "sum_output_tokens": sum_out,
        "sum_latency_ms": sum_lat,
        "avg_latency_ms": avg_lat,
        "total_cost_usd": total_cost,
        "cost_per_min_usd": per_min,
    }


def _fmt(v, nd=6):
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def markdown_block(base, rows, s, now=None):
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [f"### Run {now} — `{base}` — {s['turns']} turns", ""]
    lines.append("| # | input_tokens | output_tokens | latency_ms | reply_chars | cost_usd |")
    lines.append("|---|---|---|---|---|---|")
    for r in rows:
        lines.append("| {t} | {i} | {o} | {l} | {rc} | {c} |".format(
            t=r["turn"], i=_fmt(r["input_tokens"]), o=_fmt(r["output_tokens"]),
            l=_fmt(r["latency_ms"]), rc=len(r["reply"]), c=_fmt(r["cost_usd"])))
    lines.append("| **total** | {si} | {so} | {sl} (avg {al}) | | {tc} |".format(
        si=s["sum_input_tokens"], so=s["sum_output_tokens"],
        sl=_fmt(s["sum_latency_ms"]), al=_fmt(s["avg_latency_ms"]),
        tc=_fmt(s["total_cost_usd"])))
    lines.append("")
    lines.append(f"`RESULT turns={s['turns']} sum_input={s['sum_input_tokens']} "
                 f"sum_output={s['sum_output_tokens']} avg_latency_ms={_fmt(s['avg_latency_ms'])} "
                 f"total_cost_usd={_fmt(s['total_cost_usd'])} cost_per_min_usd={_fmt(s['cost_per_min_usd'])}`")
    lines.append("")
    lines.append(f"Price basis: {PRICE_BASIS}.")
    lines.append("")
    return "\n".join(lines)


def append_markdown(path, block):
    """Append a run block under the log file, creating a header if absent. Never overwrites."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    exists = os.path.exists(path) and os.path.getsize(path) > 0
    with open(path, "a", encoding="utf-8") as f:
        if not exists:
            f.write("# LIVE-VOICE-TEST — aniccaai.com/live real-turn runs\n\n")
        if not block.endswith("\n"):
            block += "\n"
        f.write(block)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: live_voice_test.py {health|run|selftest} --base URL [--turns N]", file=sys.stderr)
        return 2
    cmd = argv[0]
    p = argparse.ArgumentParser(prog="live_voice_test.py")
    p.add_argument("cmd", choices=["health", "run", "selftest"], nargs="?")
    p.add_argument("--base", default="")
    p.add_argument("--turns", type=int, default=4)
    p.add_argument("--dry-run", action="store_true", help="do not write the markdown log")
    p.add_argument("--markdown", default=DEFAULT_MARKDOWN)
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    cmd = args.cmd or cmd

    if cmd == "selftest":
        return selftest()

    if not args.base:
        print("error: --base is required", file=sys.stderr)
        return 2

    if cmd == "health":
        try:
            ok, status, data, url = health(args.base)
        except urllib.error.URLError as e:
            print(f"NETWORK_ERROR {e}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps({"ok": ok, "status": status, "url": url, "body": data}))
        else:
            print(f"RESULT health_ok={str(ok).lower()} status={status} url={url} body={json.dumps(data)[:120]}")
        return 0 if ok else 1

    if cmd == "run":
        try:
            ok, rows, err = run_turns(args.base, args.turns)
        except urllib.error.URLError as e:
            print(f"NETWORK_ERROR {e}", file=sys.stderr)
            return 2
        if not ok:
            print(f"RESULT run_ok=false {err}")
            return 1
        s = summarize(rows)
        block = markdown_block(args.base, rows, s)
        if not args.dry_run:
            append_markdown(args.markdown, block)
        if args.json:
            print(json.dumps({"ok": True, "summary": s, "rows": rows}, default=str))
        else:
            print(block)
            print(f"logged -> {args.markdown}" if not args.dry_run else "(dry-run: not written)")
        return 0

    return 2


def selftest():
    """Offline proof: cost math, health pass/fail, run parse, markdown append idempotency."""
    checks = []
    # cost math
    checks.append(("cost_zero", cost_usd(None, None) == 0.0))
    checks.append(("cost_math", abs(cost_usd(120, 30) - (120 / 1e6 * 0.15 + 30 / 1e6 * 0.60)) < 1e-12))
    # injected fake http
    saved = globals()["http_json"]

    def fake_health_ok(method, url, body=None, timeout=20):
        return 200, {"ok": True, "service": "live-voice-room"}

    def fake_health_404(method, url, body=None, timeout=20):
        return 404, {"_raw": "<pre>Cannot GET /api/live/health</pre>"}

    def fake_turn_ok(method, url, body=None, timeout=20):
        return 200, {"reply": "Try a 10-minute walk.", "model": "gpt-4o-mini",
                     "latencyMs": 1500, "usage": {"input_tokens": 120, "output_tokens": 30}}

    def fake_turn_429(method, url, body=None, timeout=20):
        return 429, {"error": "rate_limited"}

    try:
        globals()["http_json"] = fake_health_ok
        ok, status, data, url = health("http://x/api")
        checks.append(("health_ok", ok and status == 200))
        globals()["http_json"] = fake_health_404
        ok, status, data, url = health("http://x/api")
        checks.append(("health_404_not_ok", (not ok) and status == 404))
        globals()["http_json"] = fake_turn_ok
        ok, rows, err = run_turns("http://x/api", 4)
        s = summarize(rows)
        checks.append(("run_4_turns_ok", ok and len(rows) == 4 and err is None))
        checks.append(("run_tokens", s["sum_input_tokens"] == 480 and s["sum_output_tokens"] == 120))
        checks.append(("run_avg_lat", s["avg_latency_ms"] == 1500))
        checks.append(("run_cost", abs(s["total_cost_usd"] - 4 * cost_usd(120, 30)) < 1e-12))
        block = markdown_block("http://x/api", rows, s, now="2026-12-13T00:00:00Z")
        checks.append(("md_rows", block.count("|") >= 4 and "RESULT turns=4" in block))
        # append idempotency (never clobbers)
        import tempfile
        d = tempfile.mkdtemp()
        path = os.path.join(d, "LIVE-VOICE-TEST.md")
        append_markdown(path, block)
        append_markdown(path, block)
        with open(path, encoding="utf-8") as f:
            content = f.read()
        checks.append(("append_twice", content.count("RESULT turns=4") == 2))
        globals()["http_json"] = fake_turn_429
        ok, rows, err = run_turns("http://x/api", 1)
        checks.append(("run_429_fails", (not ok) and "429" in (err or "")))
    finally:
        globals()["http_json"] = saved

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {n}")
    print(f"RESULT selftest={len(checks) - len(bad)}/{len(checks)} " + ("OK" if not bad else f"FAIL {bad}"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
