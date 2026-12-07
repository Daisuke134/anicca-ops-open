#!/usr/bin/env python3
"""GEO-AIO comparison-block applier (GEO-AIO lane).

The live affirmation guide pages (aniccaai.com/affirmation-app/a/<slug>) render a
"what each app focuses on" comparison block when their data entry carries a
`comparison` field (apps/landing/lib/en-affirmation-problems.ts →
EnAffirmationComparison). The overthinking guides that the AI engines do NOT
cite for q1 ("overthinking at night") have no such block (measured 2026-12-08:
gv4_compare_bestfor=0 on all three). This tool inserts one, idempotently, from
verified US App Store listing facts, so a rerun cannot double-insert.

It never invents ratings, download counts, or prices: every fact below is copied
from the public US App Store listing read on `2026-12-08` (itunes.apple.com
lookup), the same "dated facts only" convention the existing comparison entries
(I Am, ThinkUp) use.

Scope: this edits the SITE repo (anicca-products), which is a separate checkout
and whose deploy is the 参謀 rail. Run it there, not in anicca-ops:

    python3 team/scripts/geo_compare_apply.py \
        --site-root /workspace/anicca-products --check      # report only
    python3 team/scripts/geo_compare_apply.py \
        --site-root /workspace/anicca-products --apply      # insert + read back

Offline self-test (proves insertion + idempotency on a synthetic file):
    python3 team/scripts/geo_compare_apply.py --selftest
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

DATA_REL = "apps/landing/lib/en-affirmation-problems.ts"

# Verified on 2026-12-08 via https://itunes.apple.com/lookup (US storefront).
COMPARISONS = {
    "affirmations-for-overthinking": {
        "competitorName": "Calm",
        "competitorStoreUrl": "https://apps.apple.com/us/app/calm/id571800810",
        "sourcedAsOf": "2026-12-08",
        "competitorFocus": [
            "Developer listed as Calm.com, Inc.; category Health & Fitness; Free with in-app purchases (US App Store page, 2026-12-08).",
            "Listing copy describes Calm as a sleep, meditation and relaxation app, with Sleep Stories, breathing exercises, sleep sounds, deep sleep music and mindfulness programs.",
            "A broader meditation/sleep suite: the app is built around audio sessions and stories, not a single daily affirmation.",
        ],
        "aniccaFocus": [
            "Developer listed as Daisuke Narita; “Daily Affirmations - Anicca” (id6755129214); category Health & Fitness; Free with optional subscription (US App Store / iTunes lookup, 2026-12-08).",
            "Listing copy emphasizes daily affirmations, a new line on the Lock Screen each day, widgets and reminders, and explicitly no streaks.",
            "Positioned as a single kind affirmation line, not a meditation course. Exact subscription prices are shown on the purchase screen and can vary by region.",
        ],
    },
    "affirmations-for-overthinking-at-night": {
        "competitorName": "Calm",
        "competitorStoreUrl": "https://apps.apple.com/us/app/calm/id571800810",
        "sourcedAsOf": "2026-12-08",
        "competitorFocus": [
            "Developer listed as Calm.com, Inc.; category Health & Fitness; Free with in-app purchases (US App Store page, 2026-12-08).",
            "Listing copy centers on sleep: Sleep Stories, bedtime stories for adults, sleep sounds and deep sleep music for insomnia.",
            "Built for winding down with audio at night; it is not primarily a daily affirmation app.",
        ],
        "aniccaFocus": [
            "Developer listed as Daisuke Narita; “Daily Affirmations - Anicca” (id6755129214); category Health & Fitness; Free with optional subscription (US App Store / iTunes lookup, 2026-12-08).",
            "Listing copy emphasizes one daily affirmation line, Lock Screen widgets and reminders, and no streaks.",
            "Anicca sends one short line rather than long audio; it is a self-care companion, not a sleep-sound library.",
        ],
    },
}


def _ts_block(slug: str) -> str:
    c = COMPARISONS[slug]
    def lines(items):
        return "\n".join(f"        {item!r}," for item in items).replace("\'", "'")
    # Build with JSON-style double quotes stripped to single quotes safely.
    def j(items):
        out = []
        for it in items:
            out.append("        " + _q(it) + ",")
        return "\n".join(out)
    return (
        "    comparison: {\n"
        f"      competitorName: {_q(c['competitorName'])},\n"
        f"      competitorStoreUrl:\n        {_q(c['competitorStoreUrl'])},\n"
        f"      sourcedAsOf: {_q(c['sourcedAsOf'])},\n"
        "      competitorFocus: [\n" + j(c["competitorFocus"]) + "\n      ],\n"
        "      aniccaFocus: [\n" + j(c["aniccaFocus"]) + "\n      ],\n"
        "    },\n"
    )


def _q(s: str) -> str:
    # Single-quoted TS string with internal single quotes escaped.
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def entry_has_comparison(lines: list[str], start: int) -> bool:
    """True if the object entry beginning at `start` already has a comparison key
    before the next top-level `slug:` or end marker."""
    depth = 0
    for i in range(start, len(lines)):
        ln = lines[i]
        if i > start and ln.startswith("    slug:"):
            break
        if ln.lstrip().startswith("comparison:"):
            return True
        if ln.strip() == "};":
            break
    return False


def apply_to(text: str) -> tuple[str, list[str]]:
    lines = text.split("\n")
    changed: list[str] = []
    # Work from the end so earlier insertions do not shift later indices.
    targets = []
    for i, ln in enumerate(lines):
        m = ln.strip()
        if m.startswith("slug:") and m.endswith(","):
            slug = m.split("'")[1] if "'" in m else ""
            if slug in COMPARISONS:
                targets.append((i, slug))
    for i, slug in reversed(targets):
        if entry_has_comparison(lines, i):
            continue
        block = _ts_block(slug).rstrip("\n").split("\n")
        # Insert right after the slug line (object property order is irrelevant).
        lines[i + 1 : i + 1] = block
        changed.append(slug)
    return "\n".join(lines), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-root", help="path to anicca-products checkout")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        fixture = (
            "export const X = [\n"
            "  {\n"
            "    slug: 'affirmations-for-overthinking',\n"
            "    jaSlug: 'x',\n"
            "  },\n"
            "  {\n"
            "    slug: 'other',\n"
            "  },\n"
            "];\n"
        )
        out, changed = apply_to(fixture)
        assert changed == ["affirmations-for-overthinking"], changed
        assert out.count("comparison: {") == 1, out
        assert "Calm.com, Inc." in out, out
        # idempotent
        out2, changed2 = apply_to(out)
        assert changed2 == [], changed2
        assert out2.count("comparison: {") == 1, out2
        print("SELFTEST PASS: insert once, idempotent, verified facts embedded")
        return 0

    if not a.site_root:
        ap.error("pass --site-root (and --check or --apply), or --selftest")
    data = Path(a.site_root) / DATA_REL
    if not data.exists():
        print(f"MISSING {data}")
        return 2
    original = data.read_text(encoding="utf-8")
    updated, changed = apply_to(original)

    if a.check:
        present = sum(1 for s in COMPARISONS if f"slug: '{s}'" in original)
        print(f"targets_present={present}/{len(COMPARISONS)} to_insert={changed}")
        return 0 if not changed else 1

    if not a.apply:
        ap.error("pass --check or --apply")

    if not changed:
        print("no change: every target already has a comparison block")
        return 0
    data.write_text(updated, encoding="utf-8")
    # read back
    back = data.read_text(encoding="utf-8")
    ok = all(f"slug: '{s}'" in back for s in changed) and back.count("comparison: {") >= len(changed)
    print(f"inserted comparison for {changed}; readback_ok={ok}")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
