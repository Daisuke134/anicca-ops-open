#!/usr/bin/env python3
"""Notification novelty: measure the per-person 7-day template repeat rate of the
current Anicca scheduler model and apply a 7-day no-repeat rule.

What the current scheduler is
-----------------------------
The push sender described in docs/briefs/notification-decider-audit-2026-11-17.md
chooses the notification text with

    quoteIdForSlot(deliveryDayLocal, slotIndex, slotsPerDay)

a deterministic pure function of (local day, slot) over the affirmation catalog
(apps/api/src/modules/affirmations/catalog). Every person receives the same quote
for a given day+slot and the sender keeps no per-person state, so nothing stops
the same template from reaching one person twice inside a week. Duolingo KDD'20
(Yancey & Settles) calls the opposite a recency/novelty penalty.

Template (TM)
-------------
The template id is the affirmation quote id in the real catalog
files/quote-canon/quotes.json (200 quotes, verified identical to the app pool and
the server catalogs). Production emits `nudge_id` as a fresh UUID per send and
`quote_id` is null, so the reusable template in the model is the catalog quote.

Metric
------
per-person 7-day template repeat rate =
    (sends whose template this person already received in the previous <7 days)
    / (total sends for that person).

`--selftest` runs offline assertions. With no argument it prints the before/after
table for the two plausible rotation indexings.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_CATALOG = os.path.join(REPO, "files", "quote-canon", "quotes.json")

# Plan -> slots per day (free 09:00/14:00/20:00, pro 08:00/12:30/17:30/21:30).
SLOTS_PER_DAY = {"free": 3, "pro": 4}
WINDOW_DAYS = 7

# The exact index formula lives in anicca-products, not in this repo, so model the
# two documented-plausible readings of "cycle the catalog by date + slot":
#   day_slot   (dayIndex + slotIndex) % N           (adjacent days overlap)
#   sequential (dayIndex * slotsPerDay + slotIndex) % N  (no overlap)
ROTATION_MODES = ("day_slot", "sequential")


def load_catalog(path: str = DEFAULT_CATALOG) -> List[str]:
    """Return the ordered list of template ids (quote ids) from the real catalog."""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    quotes = doc.get("quotes")
    if not isinstance(quotes, list) or not quotes:
        raise ValueError(f"catalog has no quotes: {path}")
    return [q["quote_id"] for q in quotes]


def quote_id_for_slot(
    day_index: int, slot_index: int, slots_per_day: int, n: int, mode: str = "day_slot"
) -> int:
    """Index into the catalog for (day, slot). Pure, deterministic, person-agnostic."""
    if n <= 0:
        raise ValueError("catalog is empty")
    if mode == "day_slot":
        return (day_index + slot_index) % n
    if mode == "sequential":
        return (day_index * slots_per_day + slot_index) % n
    raise ValueError(f"unknown rotation mode: {mode}")


def select_with_novelty(
    base_index: int,
    catalog: Sequence[str],
    recent_templates: set,
    last_sent_day: Dict[str, int],
    current_day: int,
) -> int:
    """Advance from the scheduler's choice to the first template not sent to this
    person in the trailing window. Falls back to least-recently-used on exhaustion
    (cannot happen with a 200-template pool and <=28 sends/week, kept for safety).
    """
    n = len(catalog)
    if catalog[base_index] not in recent_templates:
        return base_index
    for step in range(1, n):
        idx = (base_index + step) % n
        if catalog[idx] not in recent_templates:
            return idx
    best_index = base_index
    best_day = None
    for idx, tmpl in enumerate(catalog):
        sent = last_sent_day.get(tmpl, -1)
        if best_day is None or sent < best_day:
            best_day = sent
            best_index = idx
    return best_index


def simulate(
    catalog: Sequence[str],
    persons: int,
    days: int = WINDOW_DAYS,
    plan_of=None,
    rotation_mode: str = "day_slot",
    use_novelty: bool = False,
    start_day: int = 0,
    active_prob: float = 1.0,
) -> dict:
    """Simulate `persons` people over `days` days.

    active_prob < 1 makes some delivery days miss (a deterministic gap model), so
    per-person histories diverge and the novelty rule operates per person.
    """
    n = len(catalog)
    if plan_of is None:
        plan_of = lambda p: "pro" if p % 5 == 0 else "free"  # noqa: E731

    per_person: List[dict] = []
    total = 0
    repeats = 0
    for p in range(persons):
        plan = plan_of(p)
        slots = SLOTS_PER_DAY[plan]
        history: List[Tuple[int, int, str]] = []
        last_sent_day: Dict[str, int] = {}
        for d in range(days):
            if active_prob < 1.0:
                # deterministic per (person, day) activity gate
                h = (p * 2654435761 + d * 40503) % 1000
                if h / 1000.0 >= active_prob:
                    continue
            abs_day = start_day + d
            for s in range(slots):
                base_index = quote_id_for_slot(abs_day, s, slots, n, rotation_mode)
                if use_novelty:
                    recent = {t for (dd, _ss, t) in history if d - dd < WINDOW_DAYS}
                    idx = select_with_novelty(base_index, catalog, recent, last_sent_day, d)
                else:
                    idx = base_index
                tmpl = catalog[idx]
                history.append((d, s, tmpl))
                last_sent_day[tmpl] = d
        rep = 0
        seen: List[Tuple[int, str]] = []
        for (dd, _ss, tmpl) in history:
            if any(t == tmpl and dd - dd2 < WINDOW_DAYS for (dd2, t) in seen):
                rep += 1
            seen.append((dd, tmpl))
        per_person.append({"plan": plan, "sends": len(history), "repeats": rep})
        total += len(history)
        repeats += rep

    rate = (repeats / total) if total else 0.0
    person_rates = [(x["repeats"] / x["sends"]) if x["sends"] else 0.0 for x in per_person]
    mean_person_rate = (sum(person_rates) / len(person_rates)) if person_rates else 0.0
    return {
        "rotation_mode": rotation_mode,
        "use_novelty": use_novelty,
        "persons": persons,
        "days": days,
        "sends": total,
        "repeats": repeats,
        "repeat_rate": rate,
        "mean_per_person_repeat_rate": mean_person_rate,
        "persons_with_any_repeat": sum(1 for r in person_rates if r > 0),
        "catalog_size": n,
        "per_person": per_person,
    }


def _fmt_row(label: str, m: dict) -> str:
    return (
        f"{label:<34} sends={m['sends']:>5} repeats={m['repeats']:>5} "
        f"repeat_rate={m['repeat_rate']:.4f} persons_with_repeat="
        f"{m['persons_with_any_repeat']}/{m['persons']}"
    )


def report(catalog: Sequence[str], persons: int = 56) -> None:
    print(f"catalog_size={len(catalog)} persons={persons} days={WINDOW_DAYS} window={WINDOW_DAYS}d")
    for mode in ROTATION_MODES:
        before = simulate(catalog, persons, rotation_mode=mode, use_novelty=False,
                          active_prob=0.85)
        after = simulate(catalog, persons, rotation_mode=mode, use_novelty=True,
                         active_prob=0.85)
        print(f"\n[{mode}]")
        print(_fmt_row("before (current scheduler)", before))
        print(_fmt_row("after  (7-day novelty rule)", after))
        delta = before["repeat_rate"] - after["repeat_rate"]
        print(f"  repeat_rate {before['repeat_rate']:.4f} -> {after['repeat_rate']:.4f} "
              f"(delta {delta:+.4f})")


def selftest() -> int:
    cat = [f"q{i:03d}" for i in range(1, 201)]
    # 1. day+slot rotation overlaps adjacent days; novelty must remove every repeat.
    before = simulate(cat, persons=56, rotation_mode="day_slot", use_novelty=False)
    after = simulate(cat, persons=56, rotation_mode="day_slot", use_novelty=True)
    assert before["repeat_rate"] > 0.3, before["repeat_rate"]
    assert after["repeat_rate"] == 0.0, after["repeat_rate"]
    # 2. sequential rotation has no within-window repeat even without the rule
    #    (the fix must not be a no-op, so assert the day_slot case above proves it).
    seq = simulate(cat, persons=56, rotation_mode="sequential", use_novelty=False)
    assert seq["repeat_rate"] == 0.0, seq["repeat_rate"]
    # 3. selection advances past a recent template
    recent = {cat[3]}
    idx = select_with_novelty(3, cat, recent, {}, 0)
    assert idx != 3 and cat[idx] not in recent
    # 4. no recent hit keeps the base choice
    assert select_with_novelty(3, cat, set(), {}, 0) == 3
    # 5. tiny pool exhausts -> least-recently-used fallback (no crash, still a choice)
    tiny = ["a", "b"]
    idx = select_with_novelty(0, tiny, {"a", "b"}, {"a": 0, "b": 1}, 2)
    assert tiny[idx] == "a"  # 'a' is older (day 0) than 'b' (day 1)
    # 6. deterministic
    assert simulate(cat, 3, use_novelty=True) == simulate(cat, 3, use_novelty=True)
    print("notification_novelty selftest: PASS (6 checks)")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--persons", type=int, default=56)
    ap.add_argument("--json", action="store_true", help="emit before/after as JSON")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    try:
        catalog = load_catalog(args.catalog)
    except (OSError, ValueError) as exc:
        print(f"notification_novelty: {exc}", file=sys.stderr)
        return 2

    if args.json:
        out = {}
        for mode in ROTATION_MODES:
            out[mode] = {
                "before": simulate(catalog, args.persons, rotation_mode=mode, active_prob=0.85),
                "after": simulate(catalog, args.persons, rotation_mode=mode, use_novelty=True,
                                  active_prob=0.85),
            }
            for k in ("before", "after"):
                out[mode][k].pop("per_person", None)
        print(json.dumps(out, indent=2))
    else:
        report(catalog, args.persons)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
