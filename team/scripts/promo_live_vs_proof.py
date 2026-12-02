#!/usr/bin/env python3
"""Live promotionalText vs the newest ship-proof "new" text (Issue #1314, same-version regression).

Why this exists: `promo_carry_check.py` compares the newest READY_FOR_SALE version
against the *previous* version. That catches the carry bug (a new version does not
inherit the old promo) but it is blind to the failure measured on 2026-12-01:
Thankful 1.0.4 en-US (loc 74940d5c) was restored to "Holiday season, calmer nights…"
on 11/29 10:36 with a MATCH readback, then found back on the expired Thanksgiving
text at 22:2x on 12/01 — with no version transition in between (1.0.4 was still the
newest READY_FOR_SALE version, so newest==previous and `promo_carry_check.py`
printed nothing for that app). That is a live-locale overwrite, not a carry bug, so
the comparison must be live-vs-intended, where "intended" is the text this company
last shipped and read back (`marketing/*/aso/*ship-proof.json`, "new").

Detect only. This script never writes to App Store Connect (RULE: 参謀 is the single
ASC writer).

Usage:
  python3 team/scripts/promo_live_vs_proof.py             # table + exit 1 on any MISMATCH
  python3 team/scripts/promo_live_vs_proof.py --json      # machine-readable report
  python3 team/scripts/promo_live_vs_proof.py --app 6759514159

Exit codes: 0 = every proof-covered locale matches, 1 = at least one mismatch,
2 = ASC fetch error.

Proof shapes handled: `changes:[{locale,new,...}]` (multi-locale) and a flat
`{locale:..., new:...}` (single-locale). Both the top-level `new` key and
`readback_match:false` are ignored for text selection — only `new`/`changes[].new`
is the intended text. `--version <id>` forces a specific version (e.g. to inspect
an in-review version); the default is the newest READY_FOR_SALE version.
"""
import argparse, glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

APPS = {
    "Anicca": "6755129214",
    "Honne": "6759667221",
    "Thankful": "6759514159",
    "Dhamma Quotes": "6757726663",
    "Sleep Reset": "6762143790",
    "STUDIO CHERIE": "6766485903",
}

DIRS = {
    "Anicca": "marketing/anicca/aso",
    "Honne": "marketing/honne/aso",
    "Thankful": "marketing/thankful/aso",
    "Dhamma Quotes": "marketing/dhamma-quotes/aso",
    "Sleep Reset": "marketing/sleep-reset/aso",
    "STUDIO CHERIE": "marketing/studio-cherie/aso",
}


def ascx(args, root, timeout=120):
    cmd = ["bash", os.path.join(root, "team/scripts/ascx.sh")] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"ascx {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def _items(data):
    return data.get("data", data) if isinstance(data, dict) else data


def _default_fetch(args, root=ROOT):
    return ascx(args, root)


def newest_ready_version(app_id, fetch=None):
    fetch = fetch or _default_fetch
    data = fetch(["versions", "list", "--app", str(app_id)], ROOT)
    ready = []
    for v in _items(data) or []:
        attrs = v.get("attributes", v) if isinstance(v, dict) else {}
        state = attrs.get("appStoreState") or attrs.get("versionState") or ""
        if "READY_FOR_SALE" in str(state).upper():
            ready.append(v)
    ready.sort(key=lambda v: (v.get("attributes", v).get("createdDate") or ""), reverse=True)
    return ready[0] if ready else None


def live_promo(version_id, fetch=None):
    fetch = fetch or _default_fetch
    data = fetch(["localizations", "list", "--version", version_id], ROOT)
    out = {}
    for loc in _items(data) or []:
        attrs = loc.get("attributes", loc) if isinstance(loc, dict) else {}
        locale = attrs.get("locale") or (loc.get("locale") if isinstance(loc, dict) else None)
        if not locale:
            continue
        out[locale] = attrs.get("promotionalText") or ""
    return out


def intended_texts(app_name, root=ROOT):
    """Newest ship-proof 'new' text per locale. Returns {locale: {text, proof}}.

    Only proof files that carry an intended text are used; the lexicographically
    greatest filename wins per locale (dated names sort chronologically)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(root, DIRS.get(app_name, ""), "*ship-proof*.json"))):
        try:
            with open(path) as f:
                j = json.load(f)
        except Exception:
            continue
        if isinstance(j.get("changes"), list):
            for c in j["changes"]:
                if isinstance(c, dict) and c.get("locale") and c.get("new") is not None:
                    out[c["locale"]] = {"text": c["new"], "proof": os.path.relpath(path, root)}
        elif j.get("locale") and j.get("new") is not None:
            out[j["locale"]] = {"text": j["new"], "proof": os.path.relpath(path, root)}
    return out


def compare(app_name, app_id, forced_version=None, fetch=None, root=ROOT):
    if forced_version:
        version_id = forced_version
    else:
        v = newest_ready_version(app_id, fetch)
        if not v:
            return {"app": app_name, "error": "no READY_FOR_SALE version", "rows": []}
        version_id = v.get("id") or v.get("attributes", {}).get("id")
    live = live_promo(version_id, fetch)
    intended = intended_texts(app_name, root)
    rows = []
    for locale, meta in intended.items():
        cur = live.get(locale, "")
        rows.append({
            "locale": locale,
            "verdict": "MATCH" if cur == meta["text"] else "MISMATCH",
            "live": cur,
            "intended": meta["text"],
            "proof": meta["proof"],
        })
    return {"app": app_name, "app_id": str(app_id), "version": version_id, "rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare live promotionalText to the newest ship-proof 'new' text (detect only).")
    ap.add_argument("--app", help="single ASC app id")
    ap.add_argument("--version", help="force a version id (default: newest READY_FOR_SALE)")
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    args = ap.parse_args(argv)

    targets = APPS
    if args.app:
        match = {n: i for n, i in APPS.items() if i == str(args.app)}
        if not match:
            print(f"unknown --app {args.app}", file=sys.stderr)
            return 2
        targets = match

    report = []
    mismatches = 0
    error = False
    for name, app_id in targets.items():
        try:
            res = compare(name, app_id, forced_version=args.version)
        except Exception as e:
            print(f"{name}: ERROR {e}", file=sys.stderr)
            error = True
            report.append({"app": name, "error": str(e)})
            continue
        report.append(res)
        if res.get("error"):
            error = True
            continue
        for r in res["rows"]:
            if r["verdict"] != "MATCH":
                mismatches += 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for res in report:
            if res.get("error"):
                print(f"{res['app']}: ERROR {res['error']}")
                continue
            if not res["rows"]:
                print(f"{res['app']}: NO_PROOF (no ship-proof 'new' text)")
                continue
            for r in res["rows"]:
                if r["verdict"] == "MATCH":
                    print(f"{res['app']}: MATCH {r['locale']} (shipped {os.path.basename(r['proof'])})")
                else:
                    print(f"{res['app']}: MISMATCH {r['locale']} (shipped {os.path.basename(r['proof'])})")
                    print(f"    live    = {r['live'][:120]!r}")
                    print(f"    intended= {r['intended'][:120]!r}")
        print(f"total mismatching locales: {mismatches}")

    if error:
        return 2
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
