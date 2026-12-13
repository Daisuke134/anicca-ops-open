#!/usr/bin/env python3
"""manifest gate: publisher fail-closed 判定 (Epic #1985, Issue #1989)。

予約・投稿の前に素材IDが共有ストアのマニフェストに存在し、実ファイルの
SHA-256が一致するか機械判定する。不在・不一致は exit 1 (予約拒否)。

使い方:
  manifest_gate.py --repo <anicca-ops clone> --id H-60 --file /path/to/h60.mp4
  manifest_gate.py --repo <clone> --id TA2-85            # 存在のみ判定
  manifest_gate.py --repo <clone> --check-all <manifest-id>  # マニフェスト全件の実物照合

移行手順: 既存予約は事後登録マニフェスト (2026-12-13分) で救済し、
新規予約から本ゲート必須。猶予は Issue #1989 の移行表に従う。
"""
import argparse, glob, hashlib, json, os, sys

def sha256_of(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def load_items(repo):
    items = {}
    for mp in sorted(glob.glob(os.path.join(repo, "artifacts/manifests/*.json"))):
        m = json.load(open(mp))
        for e in m.get("items", []):
            items[e["id"]] = (m["manifest_id"], e)
    return items

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--id")
    ap.add_argument("--file")
    ap.add_argument("--check-all")
    a = ap.parse_args()
    items = load_items(a.repo)
    if a.check_all:
        mp = os.path.join(a.repo, f"artifacts/manifests/{a.check_all}.json")
        if not os.path.isfile(mp):
            print(f"FAIL manifest not found: {a.check_all}"); sys.exit(1)
        m = json.load(open(mp)); bad = 0
        for e in m["items"]:
            if e["status"] != "present":
                print(f"MISSING {e['id']}"); bad += 1; continue
            if e.get("blob_path"):
                bp = os.path.join(a.repo, e["blob_path"])
                ok = os.path.isfile(bp) and sha256_of(bp) == e["sha256"]
                print(f"{'OK' if ok else 'FAIL'} {e['id']} blob {e['blob_path']}")
                bad += 0 if ok else 1
            elif e.get("store_path"):
                # verified against the live store by artifact_store.verify, not offline
                print(f"STORE {e['id']} storage={e.get('storage')} {e['store_path']}")
            else:
                print(f"MANIFEST-ONLY {e['id']} sha256={e['sha256'][:12]}")
        print(f"check-all {a.check_all}: bad={bad}")
        sys.exit(1 if bad else 0)
    if not a.id:
        print("--id or --check-all required", file=sys.stderr); sys.exit(2)
    if a.id not in items:
        print(f"FAIL {a.id}: not in any shared-store manifest (reservation refused)")
        sys.exit(1)
    mid, e = items[a.id]
    if e["status"] != "present":
        print(f"FAIL {a.id}: manifest {mid} marks it missing"); sys.exit(1)
    if a.file:
        if not os.path.isfile(a.file):
            print(f"FAIL {a.id}: file not found {a.file}"); sys.exit(1)
        d = sha256_of(a.file)
        if d != e["sha256"]:
            print(f"FAIL {a.id}: hash mismatch manifest={e['sha256'][:12]} file={d[:12]}")
            sys.exit(1)
    print(f"OK {a.id} manifest={mid} sha256={e['sha256'][:12]} storage={e.get('storage')}")

if __name__ == "__main__":
    main()
