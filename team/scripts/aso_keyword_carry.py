#!/usr/bin/env python3
"""ASO keyword-carry guard (T1207-0845-ASO-KEEP-AFFIRMATION).

Catches the class of regression that shipped 1.12.x: a new version dropped the
affirmation / 引き寄せ / ロック画面 search keywords that the live version still carries,
and nothing measured it before the version went to review.

Two live versions are compared per locale:
  prev = the newest READY_FOR_SALE version (what real shoppers search against today)
  cand = the newest in-review / editable version (the next thing that will replace it)

For each locale, any prev term missing from cand is a LOST term. One lost term is a
regression, because App Store search matches on keywords and a dropped term silently
removes the app from that query (LazyASO measured -90% impressions after a rename that
dropped its terms).

Exit 1 when any locale dropped a term, 0 when every prev term survives, 2 on fetch error.
Read-only: it only GETs ASC. Writes the diff to team/state/ASO-KEYWORD-CARRY.md.

Usage:
  python3 team/scripts/aso_keyword_carry.py                 # live auto-pick both versions
  python3 team/scripts/aso_keyword_carry.py --json          # machine-readable to stdout
  python3 team/scripts/aso_keyword_carry.py --prev-version V --cand-version W
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP_ID = "6755129214"
OUT = ROOT / "team" / "state" / "ASO-KEYWORD-CARRY.md"


def terms(s):
    """Split a keyword string into normalized terms (callers pass the same string twice)."""
    return [t.strip().lower() for t in (s or "").split(",") if t.strip()]


def lost_terms(prev_str, cand_str):
    """Terms present in prev but absent in cand, order preserved."""
    cand = set(terms(cand_str))
    return [t for t in terms(prev_str) if t not in cand]


def diff_maps(prev_map, cand_map):
    """prev_map/cand_map: {locale: keywords_string}. Returns {locale: [lost terms]} for non-empty."""
    out = {}
    for loc, p in prev_map.items():
        gone = lost_terms(p, cand_map.get(loc, ""))
        if gone:
            out[loc] = gone
    return out


def _asc_json(args):
    r = subprocess.run(["asc"] + args + ["--output", "json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"asc {' '.join(args)} rc={r.returncode}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def version_id_for_state(app_id, state):
    d = _asc_json(["versions", "list", "--app", app_id, "--state", state, "--paginate"])
    rows = d.get("data", [])
    if not rows:
        raise RuntimeError(f"no {state} version for {app_id}")
    # newest by createdDate
    rows.sort(key=lambda v: v["attributes"].get("createdDate", ""), reverse=True)
    return rows[0]["id"], rows[0]["attributes"].get("versionString")


def keywords_map(version_id):
    d = _asc_json(["localizations", "list", "--version", version_id])
    return {l["attributes"]["locale"]: (l["attributes"].get("keywords") or "") for l in d.get("data", [])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", default=APP_ID)
    ap.add_argument("--prev-version")
    ap.add_argument("--cand-version")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        if args.prev_version:
            prev_id, prev_str = args.prev_version, "?"
        else:
            prev_id, prev_str = version_id_for_state(args.app, "READY_FOR_SALE")
        if args.cand_version:
            cand_id, cand_str = args.cand_version, "?"
        else:
            cand_id, cand_str = version_id_for_state(args.app, "WAITING_FOR_REVIEW")
        prev = keywords_map(prev_id)
        cand = keywords_map(cand_id)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR {e}", file=sys.stderr)
        return 2

    reg = diff_maps(prev, cand)
    n_lost = sum(len(v) for v in reg.values())
    result = {
        "app": args.app,
        "prev_version": prev_str, "prev_id": prev_id,
        "cand_version": cand_str, "cand_id": cand_id,
        "locales_compared": len(prev),
        "locales_regressed": len(reg),
        "terms_lost": n_lost,
        "regressions": reg,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    lines = [
        "# ASO keyword carry — live read",
        "",
        f"prev = {prev_str} ({prev_id}) READY_FOR_SALE  ·  cand = {cand_str} ({cand_id})",
        f"locales compared **{len(prev)}** · locales regressed **{len(reg)}** · terms lost **{n_lost}**",
        "",
    ]
    if reg:
        lines.append("| locale | lost terms |")
        lines.append("|---|---|")
        for loc in sorted(reg):
            lines.append(f"| {loc} | {', '.join(reg[loc])} |")
    else:
        lines.append("No keyword regression: every prev term survives in cand.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if not args.json:
        print(f"locales_compared={len(prev)} locales_regressed={len(reg)} terms_lost={n_lost}")
        for loc in sorted(reg):
            print(f"  {loc}: {', '.join(reg[loc])}")
        print(f"wrote {OUT.relative_to(ROOT)}")
    return 1 if reg else 0


if __name__ == "__main__":
    sys.exit(main())
