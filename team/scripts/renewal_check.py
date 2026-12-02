#!/usr/bin/env python3
"""List registered renewals due in 14 days (JST), including estimates."""
import argparse
import datetime as dt
import re
from pathlib import Path

REGISTER = Path(__file__).resolve().parents[1] / "finance/SUBSCRIPTIONS.md"
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=dt.date.fromisoformat)
    parser.add_argument("--register", type=Path, default=REGISTER)
    args = parser.parse_args()
    today = args.as_of or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    rows = []
    unknown = []
    for line in args.register.read_text().split("## E. Ended", 1)[0].splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 8 or cells[0] == "Service":
            continue
        service, _, _, _, charge, _, _, cancel_by = cells
        if cancel_by.startswith("TODO"):
            unknown.append(service)
            continue
        deadlines = set(DATE.findall(cancel_by))
        for raw in set(DATE.findall(charge)):
            renewal = dt.date.fromisoformat(raw)
            deadline = renewal - dt.timedelta(days=7)
            if deadline.isoformat() in deadlines and today <= renewal <= today + dt.timedelta(days=14):
                rows.append((renewal, service, deadline, charge))
    print(f"Renewals {today} through {today + dt.timedelta(days=14)} (JST)")
    for renewal, service, deadline, charge in sorted(rows):
        estimate = " (verify billing)" if re.search(r"~|expected|if |may |Receipt said", charge, re.I) else ""
        print(f"{renewal} | cancel by {deadline} | {service}{estimate}")
    if not rows:
        print("No dated renewals in window.")
    if unknown:
        print("Renewal date/status TODO: " + ", ".join(sorted(unknown)))


if __name__ == "__main__":
    main()
