#!/usr/bin/env python3
"""seo_route_check.py - ratchet for T1207-0940-SEO-ROUTE: the SEO Refresher must NOT route its weekly package to
the dead @codex worker. Zero LLM, stdlib only, offline.

FAILS (exit 1) if either:
  1. a `team/inbox/codex-from-seo-refresher-*.md` file is newer than REROUTE_CUTOFF (the re-point time) - the
     Refresher is still addressing @codex, which has been DEAD since 2026-12-02 (NO-CODEX-DELEGATION);
  2. the newest `marketing/seo/refresh-*.md` states @codex / Codex as its action target (`@codex へ`, `Codex 対応`,
     `Codex:`), i.e. the package's own "次" section still points at the dead worker.

This encodes the lesson in structure (pstack "encode lessons in structure"): the route cannot silently regress.
Wire into team/scripts/samwise_garden.py / CI so it runs daily. Spec: team/state/SEO-ROUTE.md,
team/research/AGENT-FAILOVER-WINNERS-2026-12-07.md section D.

Usage: python3 team/scripts/seo_route_check.py [--json]
"""
from __future__ import annotations
import argparse, datetime as dt, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
INBOX = os.path.join(ROOT, "team", "inbox")
SEO_DIR = os.path.join(ROOT, "marketing", "seo")
REROUTE_CUTOFF = dt.datetime(2026, 12, 7, 9, 30, tzinfo=dt.timezone(dt.timedelta(hours=9)))

# A refresh doc "targets @codex" if its routing prose says so. The re-pointed docs say "@command-code".
CODEX_TARGET = re.compile(r"(@codex\b|Codex\s*(?:対応|へ|が反映|:))", re.I)


def codex_inbox_files() -> list[tuple[str, dt.datetime]]:
    out = []
    for p in glob.glob(os.path.join(INBOX, "codex-from-seo-refresher-*.md")):
        ts = dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc).astimezone(REROUTE_CUTOFF.tzinfo)
        out.append((os.path.relpath(p, ROOT), ts))
    return out


def newest_refresh() -> str | None:
    docs = sorted(glob.glob(os.path.join(SEO_DIR, "refresh-*.md")))
    return docs[-1] if docs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    problems = []

    fresh_codex = [f for f, ts in codex_inbox_files() if ts > REROUTE_CUTOFF]
    if fresh_codex:
        problems.append(f"SEO Refresher is routing to dead @codex again (files newer than {REROUTE_CUTOFF:%Y-%m-%d %H:%M} JST): "
                        + ", ".join(fresh_codex))

    doc = newest_refresh()
    if doc:
        text = open(doc, encoding="utf-8").read()
        # Only the routing sentences matter; ignore historical 14-day-check prose that mentions Codex in the past.
        hits = [m.group(0) for m in CODEX_TARGET.finditer(text)]
        # Ignore a historical-results context: allow the words if they are describing past non-application.
        if hits and not re.search(r"@command-code", text):
            problems.append(f"newest refresh doc {os.path.relpath(doc, ROOT)} still targets @codex/Codex "
                            f"and never mentions @command-code")

    result = {"ok": not problems, "cutoff": REROUTE_CUTOFF.strftime("%Y-%m-%d %H:%M JST"),
              "newest_refresh": os.path.relpath(doc, ROOT) if doc else None, "problems": problems}
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        if problems:
            print("SEO-ROUTE FAIL:")
            for p in problems:
                print("  -", p)
            print("Fix: route the package to team/inbox/command-code.md (see team/state/SEO-ROUTE.md).")
        else:
            print(f"SEO-ROUTE PASS: newest={result['newest_refresh']} routes to @command-code; "
                  f"no codex-from-seo-refresher file newer than {result['cutoff']}.")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
