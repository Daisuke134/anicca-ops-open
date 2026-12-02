#!/usr/bin/env python3
"""Append-only union merge for share.sh conflict handling.

Given --base (the GitHub/main copy of a file) and --local (the bot's local
copy), write a merged file to --out: every line of base in order, then every
line of local that base does not already contain, in local order. No line is
ever dropped. This is the append-only analogue of git's `merge=union`, used
when a bot's local log/timeline is appended to while main has also moved on.

This replaces the old share.sh behaviour that saved a side copy under
team/shared/<bot>/conflicts/<path>.<ts> and told a human to "merge it".

Exit codes:
  normal:            0 on success
  --check:           0 if local adds no new lines (nothing to merge),
                     1 if it does add new lines
"""
import argparse
import sys


def read_lines(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as f:
        data = f.read()
    return data.splitlines()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", required=True, help="GitHub/main copy (kept as-is)")
    ap.add_argument("--local", required=True, help="bot's local copy (appended)")
    ap.add_argument("--out", help="write merged file here (default: stdout)")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if local adds new lines, else 0")
    args = ap.parse_args()

    base = read_lines(args.base)
    local = read_lines(args.local)
    base_set = set(base)
    appended = [ln for ln in local if ln not in base_set]

    if args.check:
        return 0 if not appended else 1

    merged = base + appended
    text = "\n".join(merged) + ("\n" if merged else "")
    if args.out:
        with open(args.out, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
