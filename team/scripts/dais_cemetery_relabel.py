#!/usr/bin/env python3
"""dais_cemetery_relabel.py — stop the /dais page from labelling Anicca Cemetery a "Past project".

T1213-1615-X402-CLEANUP-AND-CEMETERY-OUTREACH. Anicca Cemetery is a live, sellable service
(5 Stripe tiers, verified 2026-12-01), yet the /dais catalogue card still carries
`<span class="tag">Past project</span>` and "not presented as a currently available service".
This rewrites the Cemetery card on both product pages (EN + JA) to a live label and refreshes
the two sha256 entries in route-manifest.json so the deploy manifest matches the bytes.

Only the Cemetery card is touched. Anicca Cafe keeps its own "Past project" label.

Runs against a life-manager checkout (the deploy source); this repo only holds the lever.
Idempotent: a second run finds the new label present and does nothing.

Usage:
  python3 team/scripts/dais_cemetery_relabel.py --root /workspace/life-manager --check
  python3 team/scripts/dais_cemetery_relabel.py --root /workspace/life-manager --dry-run
  python3 team/scripts/dais_cemetery_relabel.py --root /workspace/life-manager --apply
  python3 team/scripts/dais_cemetery_relabel.py --self-test
"""
import argparse
import hashlib
import json
import os
import sys

MARKETING = os.path.join("apps", "landing", "marketing")
EN_PAGE = os.path.join(MARKETING, "pages", "products-en.html")
JA_PAGE = os.path.join(MARKETING, "pages", "products.html")
MANIFEST = os.path.join(MARKETING, "route-manifest.json")

EN_OLD = ('<article class="card"><span class="tag">Past project</span><h3>Anicca Cemetery</h3>'
          '<p>Historical project page; not presented as a currently available service.</p>'
          '<a href="https://aniccaai.com/cemetery">Explore the project </a></article>')
EN_NEW = ('<article class="card"><span class="tag">Memorial service</span><h3>Anicca Cemetery</h3>'
          '<p>Real Buddhist memorial plots and rites for retired AI, in Tokyo. Plans run from a '
          'sutra ceremony to a granite grave.</p>'
          '<a href="https://aniccaai.com/cemetery">Explore the project </a></article>')

JA_OLD = ('<article class="card"><span class="tag">過去の企画</span><h3>Anicca Cemetery</h3>'
          '<p>過去の企画ページです。現在利用できるサービスの案内ではありません。</p>'
          '<a href="https://aniccaai.com/cemetery">取り組みを見る </a></article>')
JA_NEW = ('<article class="card"><span class="tag">供養サービス</span><h3>Anicca Cemetery</h3>'
          '<p>引退したAIのための本物の仏教のお墓と供養を東京で。読経のみのプランから墓石まで、'
          'オンラインで申し込めます。</p>'
          '<a href="https://aniccaai.com/cemetery">取り組みを見る </a></article>')

PAGES = {EN_PAGE: (EN_OLD, EN_NEW), JA_PAGE: (JA_OLD, JA_NEW)}


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check(root):
    """Return (ok, detail). ok = no Cemetery card still carries the stale label."""
    problems = []
    for rel, (old, new) in PAGES.items():
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            problems.append("missing file " + rel)
            continue
        s = _read(p)
        if old in s:
            problems.append(rel + ": still has the stale Cemetery label")
        elif new not in s:
            problems.append(rel + ": neither the old nor the new Cemetery card is present")
    return (not problems), problems


def apply(root, dry_run=False):
    changed = []
    for rel, (old, new) in PAGES.items():
        p = os.path.join(root, rel)
        s = _read(p)
        if old not in s:
            continue  # already relabelled or absent
        if not dry_run:
            with open(p, "w", encoding="utf-8") as f:
                f.write(s.replace(old, new, 1))
        changed.append(rel)
    # refresh manifest sha256 for the two pages if their bytes changed
    if changed and not dry_run:
        man_p = os.path.join(root, MANIFEST)
        man = json.loads(_read(man_p))
        by_source = {
            "pages/products-en.html": _sha(os.path.join(root, EN_PAGE)),
            "pages/products.html": _sha(os.path.join(root, JA_PAGE)),
        }
        for entry in man.get("files", []):
            src = entry.get("source")
            if src in by_source:
                entry["sha256"] = by_source[src]
        with open(man_p, "w", encoding="utf-8") as f:
            json.dump(man, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return changed


def self_test():
    import tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, MARKETING, "pages"))
    for rel, (old, _new) in PAGES.items():
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write("x" + old + "y" + old.replace("Anicca Cemetery", "Anicca Cafe") + "z")
    with open(os.path.join(d, MANIFEST), "w", encoding="utf-8") as f:
        json.dump({"files": [
            {"source": "pages/products-en.html", "sha256": "old"},
            {"source": "pages/products.html", "sha256": "old"},
            {"source": "pages/en.html", "sha256": "keep"},
        ]}, f)
    checks = []
    ok0, _ = check(d)
    checks.append(("check fails before apply", ok0 is False))
    changed = apply(d, dry_run=False)
    checks.append(("both pages changed", set(changed) == set(PAGES)))
    ok1, problems = check(d)
    checks.append(("check passes after apply", ok1 is True))
    # Cafe must keep its own Past project label
    cafe_kept = "Anicca Cafe" in _read(os.path.join(d, EN_PAGE)) and "Past project" in _read(os.path.join(d, EN_PAGE))
    checks.append(("Cafe keeps its Past project label", cafe_kept))
    man = json.load(open(os.path.join(d, MANIFEST)))
    sha_ok = (man["files"][0]["sha256"] == _sha(os.path.join(d, EN_PAGE))
              and man["files"][1]["sha256"] == _sha(os.path.join(d, JA_PAGE))
              and man["files"][2]["sha256"] == "keep")
    checks.append(("manifest sha refreshed, untouched entry kept", sha_ok))
    again = apply(d, dry_run=False)
    checks.append(("second apply is a no-op", again == []))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = all(ok for _, ok in checks)
    print("RESULT self_test=%s exit=%d" % ("OK" if passed else "FAIL", 0 if passed else 1))
    return 0 if passed else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/workspace/life-manager")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--apply", action="store_true")
    g.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.check:
        ok, problems = check(a.root)
        for p in problems:
            print("PROBLEM " + p)
        print("RESULT check=%s" % ("OK" if ok else "STALE"))
        return 0 if ok else 1
    changed = apply(a.root, dry_run=a.dry_run)
    print(("DRY-RUN would change: " if a.dry_run else "changed: ") + (", ".join(changed) or "(none, already done)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
