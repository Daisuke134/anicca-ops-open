#!/usr/bin/env python3
"""bp_sources_check.py — HTTP-200 check every source URL in a daily best-practices file.

Why (T261208-0720-BPD-WINNER-SETUPS): the daily BPD pass requires every cited
source to be checked with `curl -s -o /dev/null -L -w '%{http_code}'`, and that
check was re-typed by hand each day. `standings_linkcheck.sh` already does this
for the ranking boards; this is the same lever for `team/best-practices/*.md`.
It makes "each practice has a source that returned 200" a rerunnable command
instead of pasted curl lines, so a dead or mistyped citation is caught the same
day it is written (RULE POTETO-GARDEN: fix the class, leave a checker).

Usage:
  python3 team/scripts/bp_sources_check.py team/best-practices/2026-12-08-winner-setups.md
  python3 team/scripts/bp_sources_check.py --file F [--timeout 25] [--json]
  python3 team/scripts/bp_sources_check.py --selftest      # offline, no network

Exit: 0 when every unique URL answers 2xx; 1 when any is not 2xx; 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

URL_RE = re.compile(r"https?://[^\s<>\)\]\"'`]+")
# Trailing punctuation that usually belongs to the sentence, not the URL.
_TRAIL = ".,;:!?"


def extract_urls(text: str) -> list[str]:
    """Unique http(s) URLs in first-seen order, with sentence punctuation trimmed."""
    seen: dict[str, None] = {}
    for m in URL_RE.finditer(text):
        u = m.group(0)
        while u and u[-1] in _TRAIL:
            u = u[:-1]
        if u and u not in seen:
            seen[u] = None
    return list(seen)


def is_ok(code: int) -> bool:
    return 200 <= code < 300


def curl_status(url: str, timeout: int = 25) -> int:
    """HTTP status via curl; 0 means the request failed (DNS/connect/timeout)."""
    try:
        out = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-L", "--max-time", str(timeout),
             "-w", "%{http_code}", url],
            capture_output=True, text=True, timeout=timeout + 10,
        )
        return int((out.stdout or "0").strip() or "0")
    except (ValueError, subprocess.SubprocessError):
        return 0


def check(urls: list[str], fetcher=curl_status) -> list[tuple[str, int]]:
    return [(u, fetcher(u)) for u in urls]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", help="markdown file to check")
    ap.add_argument("--file", dest="file_opt", help="markdown file to check")
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--selftest", action="store_true", help="offline self-test, no network")
    args = ap.parse_args(argv)

    if args.selftest:
        return _selftest()

    path = args.file or args.file_opt
    if not path:
        print("bp_sources_check: need a file path or --selftest", file=sys.stderr)
        return 2
    p = Path(path)
    if not p.exists():
        print(f"bp_sources_check: not found: {p}", file=sys.stderr)
        return 2

    urls = extract_urls(p.read_text(encoding="utf-8", errors="replace"))
    if not urls:
        print(f"RESULT no URLs found in {p}")
        return 1

    results = check(urls, lambda u: curl_status(u, args.timeout))
    fail = [r for r in results if not is_ok(r[1])]

    if args.json:
        print(json.dumps({"file": str(p), "total": len(results),
                          "failed": [{"url": u, "code": c} for u, c in fail]}))
    else:
        for u, c in results:
            print(f"{c}  {u}")
        print("----")
        if not fail:
            print(f"RESULT all {len(results)} unique URLs 2xx")
        else:
            print(f"RESULT {len(fail)} of {len(results)} URLs NOT 2xx")
    return 0 if not fail else 1


def _selftest() -> int:
    """Prove the extractor and the pass/fail split without touching the network."""
    text = (
        "See https://a.example/x and (https://b.example/y). Dup https://a.example/x.\n"
        "Punct https://c.example/z. Done.\n"
    )
    urls = extract_urls(text)
    assert urls == ["https://a.example/x", "https://b.example/y", "https://c.example/z"], urls

    statuses = {"https://a.example/x": 200, "https://b.example/y": 404, "https://c.example/z": 301}
    results = check(urls, lambda u: statuses[u])
    assert [c for _, c in results] == [200, 404, 301], results
    fail = [r for r in results if not is_ok(r[1])]
    assert [u for u, _ in fail] == ["https://b.example/y", "https://c.example/z"], fail
    assert is_ok(200) and is_ok(204) and not is_ok(404) and not is_ok(301) and not is_ok(0)
    print("RESULT selftest PASS (extractor trims punctuation/dedupes; 2xx passes, 404/301/0 fail)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
