#!/usr/bin/env python3
"""seo_apply.py - apply ONE entry (or the top N ready entries) from team/state/SEO-APPLY-QUEUE.json to a real
site checkout, safely, and write a receipt. This is the lever behind the SEO-APPLY lane: the deploy/verify step
itself runs on 参謀's outward rail (publish aniccaai.com), but the edit is deterministic and testable here.

Safety (prove-it-works, fix-root-causes):
  - dry-run by default; --apply writes.
  - a JSON-backed post is changed only if its current `title`/`description` still equals the proposal's find value
    (or the key is absent for a "create description" entry). If the live value already moved, the entry is SKIPPED
    with `drift` - the applier never overwrites a newer change it did not make.
  - TSX/canonical-manager sections are never auto-edited by string match (too easy to corrupt a route file); they
    are reported `needs_manual` with the exact source file so a human-free review step (参謀 rail) applies them.
  - emits `team/state/seo-apply-receipt.json`; on `--apply` it also prints the exact `SEO-APPLIED <url>` line to
    put in ACTIVITY.md (the loop writes its own line; this is for the deployer's record).

Usage:
  python3 team/scripts/seo_apply.py --site-root /workspace/anicca-products --top 5            # dry-run
  python3 team/scripts/seo_apply.py --site-root /workspace/anicca-products --top 5 --apply
  python3 team/scripts/seo_apply.py --site-root /workspace/anicca-products --rank 3 --apply
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
QUEUE = os.path.join(ROOT, "team", "state", "SEO-APPLY-QUEUE.json")
RECEIPT = os.path.join(ROOT, "team", "state", "seo-apply-receipt.json")
JST = dt.timezone(dt.timedelta(hours=9))


def load_json(p: str):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def apply_json_entry(site_root: str, e: dict, write: bool) -> dict:
    rel = e["source_file"]
    path = os.path.join(site_root, rel)
    if not os.path.exists(path):
        return {"url": e["url"], "state": "skip", "reason": f"source missing: {rel}"}
    key = e.get("json_key")
    new = e.get("json_replace_value")
    want = e.get("json_find_value")
    if not key or new is None:
        return {"url": e["url"], "state": "skip", "reason": "no single-field json change"}
    doc = load_json(path)
    cur = doc.get(key)
    if cur == new:
        return {"url": e["url"], "state": "already", "reason": f"{key} already == target"}
    if cur != want:
        # Allow "create description" only when the key is genuinely absent (the route falls back to a markdown slice).
        if not (cur is None and key == "description"):
            return {"url": e["url"], "state": "skip",
                    "reason": f"drift: live {key} != proposal find value", "live": (cur or "")[:80]}
    doc[key] = new
    if write:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    return {"url": e["url"], "state": "applied" if write else "would-apply",
            "file": rel, "key": key, "old": (want or "")[:80], "new": new[:80]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-root", required=True)
    ap.add_argument("--top", type=int)
    ap.add_argument("--rank", type=int)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    q = load_json(QUEUE)
    entries = q["entries"]
    if a.rank:
        entries = [e for e in entries if e["rank"] == a.rank]
    elif a.top:
        entries = entries[:a.top]
    results = []
    for e in entries:
        if e.get("source_kind") == "json" and not e["needs_manual"]:
            results.append(apply_json_entry(a.site_root, e, a.apply))
        else:
            results.append({"url": e["url"], "state": "needs_manual", "source_kind": e.get("source_kind"),
                            "source_file": e.get("source_file"), "label": e["label"]})
    applied = [r for r in results if r["state"] in ("applied", "would-apply")]
    receipt = {"when": dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M JST"), "mode": "apply" if a.apply else "dry-run",
               "site_root": a.site_root, "counts": {s: sum(1 for r in results if r["state"] == s)
               for s in sorted({r["state"] for r in results})}, "results": results}
    os.makedirs(os.path.dirname(RECEIPT), exist_ok=True)
    with open(RECEIPT, "w", encoding="utf-8") as fh:
        json.dump(receipt, fh, ensure_ascii=False, indent=1)
    for r in results:
        print(f"{r['state']:12} {r['url']:52} {r.get('reason', r.get('file', ''))}")
    if a.apply and applied:
        print("\nReceipt:", os.path.relpath(RECEIPT, ROOT))
        print("Record in ACTIVITY.md (one line per applied URL):")
        for r in applied:
            print(f"  SEO-APPLIED {r['url']}")
        print("Then deploy aniccaai.com (参謀 rail), read the live <title>/<meta> back, and date marketing/SEO-CHANGES.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
