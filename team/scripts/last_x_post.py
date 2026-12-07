#!/usr/bin/env python3
"""Latest @diceai0 post time from the marketing tree — the health_check.sh diceai0 probe.

Why this exists (T1201-1830-HEALTH-DICEAI0-PARSE, 2026-12-01): health_check.sh decided
"diceai0 last_post" with an awk that only understood the legacy row shape
`YYYY-MM-DD HH:MM,x,diceai0,...`. X Operator now writes compact rows
`2026-12-01 14:2x JST,quote,...` (no account column) and records each run as a header
`## 2026-12-01 18:13 JST run (18:00 slot) @diceai0`. The awk never saw today and reported a
false FAIL "2888m ago" at 18:08/18:21 while the 18:00 slot had posted.

Sources, newest wins:
  1. marketing/X-ACTIONS.md run headers `## <date> <HH:Mx> JST run (...) @diceai0`
     (headers with no @ handle are the same X Operator loop; 参謀 headers are skipped).
  2. marketing/POST-LOG.csv, both row shapes:
       legacy  `YYYY-MM-DD HH:MM,<platform>,<account>,...`  (account check kept)
       current `YYYY-MM-DD HH:Mx JST,<kind>,<copy>,...`     (no account column; accepted
                                                             only for days with a @diceai0 run header)

`x` in a minute is the team's redaction of the ones digit (14:2x), mapped to 10*M+5 for age
math and displayed as `HH:Mx` so the health log stays redacted.

Prints `DISPLAY<TAB>EPOCH`, nothing when no post is found. Exit 0 either way: the caller
owns the PASS/FAIL wording.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

JST = dt.timezone(dt.timedelta(hours=9))

LEGACY_ROW = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})$")
JST_ROW = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d)([x\d]) JST$")
RUN_HEADER = re.compile(r"^##\s+(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d)([x\d]) JST\s+run\b(.*)$")
# T1207-1230-LASTXPOST-FALSEFAIL (2026-12-07): X Operator's runs now also land as ACTIVITY.md rows
# with the full-width/ASCII bar separators, e.g.
#   - 2026-12-07 11:43 JST|X Operator|@diceai0 run b1207-1120|done|EV5 JA uplift CI https://...
# These rows are a @diceai0 run when the actor field says X Operator and a field carries
# `@diceai0 run`; a Sanbo health FAIL row that merely mentions diceai0 must not count.
ACTIVITY_ROW = re.compile(r"^-?\s*(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d)([x\d]) JST\s*[｜|]")


def _stamp(y, mo, d, h, mi):
    """Exact clock time from a legacy row's `HH:MM`."""
    return dt.datetime(int(y), int(mo), int(d), int(h), int(mi), tzinfo=JST)


def _stamp_redacted(y, mo, d, h, tens, ones):
    """`HH:Mx` run header / compact row: `x` is a redacted ones digit, mapped to 5."""
    minute = int(tens) * 10 + (int(ones) if ones.isdigit() else 5)
    return dt.datetime(int(y), int(mo), int(d), int(h), minute, tzinfo=JST)


def _display(t):
    return f"{t:%Y-%m-%d %H}:{t.minute // 10}x"


def _is_diceai0_header(rest):
    return "@diceai0" in rest or ("@" not in rest and "参謀" not in rest)


def headers(x_actions):
    for line in _lines(x_actions):
        m = RUN_HEADER.match(line)
        if m and _is_diceai0_header(m.group(7)):
            yield _stamp_redacted(*m.groups()[:6])


def _lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return list(fh)
    except OSError:
        return []


def latest(marketing_dir):
    x_actions = os.path.join(marketing_dir, "X-ACTIONS.md")
    post_log = os.path.join(marketing_dir, "POST-LOG.csv")
    found = list(headers(x_actions))
    days = {t.strftime("%Y-%m-%d") for t in found}

    try:
        with open(post_log, encoding="utf-8", errors="replace") as fh:
            for row in csv.reader(fh):
                if not row:
                    continue
                head = row[0].strip()
                m = JST_ROW.match(head)
                if m:
                    if f"{m.group(1)}-{m.group(2)}-{m.group(3)}" in days:
                        found.append(_stamp_redacted(*m.groups()))
                    continue
                m = LEGACY_ROW.match(head)
                if m and len(row) >= 3:
                    p, a = row[1].strip(), row[2].strip()
                    if (p == "x" and a in ("diceai0", "@diceai0")) or (a == "x" and p in ("diceai0", "@diceai0")):
                        found.append(_stamp(*m.groups()))
    except OSError:
        pass

    # T1207-1230: X Operator run rows on team/ACTIVITY.md (`JST｜X Operator｜@diceai0 run ...`).
    # The actor field must be X Operator and a field must carry the literal `@diceai0 run`;
    # a 参謀 health row that only mentions diceai0 is not a post.
    activity = os.path.join(os.path.dirname(marketing_dir), "team", "ACTIVITY.md")
    for line in _lines(activity):
        m = ACTIVITY_ROW.match(line)
        if not m or "参謀" in line or "sanbo" in line.lower():
            continue
        fields = re.split(r"｜|\|", line)
        if len(fields) < 3 or "x operator" not in fields[1].lower():
            continue
        if "@diceai0 run" in line:
            found.append(_stamp_redacted(*m.groups()))

    return max(found) if found else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="latest @diceai0 post time")
    ap.add_argument("--marketing-dir", required=True, help="dir holding POST-LOG.csv and X-ACTIONS.md")
    t = latest(ap.parse_args(argv).marketing_dir)
    if t:
        print(f"{_display(t)}\t{int(t.timestamp())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
