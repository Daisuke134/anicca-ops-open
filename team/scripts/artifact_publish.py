#!/usr/bin/env python3
"""artifact publish: 素材 -> SHA-256 -> マニフェスト -> anicca-ops commit/push -> 読み戻し検証。

共有ストア強制装置 (Epic #1985)。ローカルは消える場所であり、正本は共有ストアのみ。
このコマンドを通っていない素材は「存在しない」ものとして下流 (publisher) が拒否する。

使い方:
  artifact_publish.py --repo <anicca-ops clone> --manifest-id <id> \
      --purpose "2026-12-13 IG/TikTok予約" \
      --item H-60=/path/to/h60-video.mp4 --item E-160=/path/to/slide01.png \
      [--copy-under-mb 5] [--no-push]

- マニフェスト: artifacts/manifests/<manifest-id>.json
- 小さい素材 (既定5MB以下) は artifacts/blobs/<sha256[:2]>/<sha256><ext> へ実物も格納する
  (content-addressed)。大きい素材はマニフェストのみで storage="manifest-only" と明記し、
  バイナリ置き場 (R2/LFS) の判定は Issue #1986 で追跡する。
- push後は gh api で origin のマニフェストを読み戻し、ハッシュ一致を検証する。
  読み戻し不一致は exit 3 (完了とみなさない)。
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, datetime
import artifact_store

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def run(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(f"FAIL: {' '.join(cmd)}\n{r.stdout}\n{r.stderr}", file=sys.stderr)
        sys.exit(2)
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="anicca-ops clone path")
    ap.add_argument("--manifest-id", required=True)
    ap.add_argument("--purpose", default="")
    ap.add_argument("--item", action="append", default=[], help="ID=path (repeatable)")
    ap.add_argument("--items-json", help="JSON file: [{id,path,account,scheduled_jst,...}]")
    ap.add_argument("--copy-under-mb", type=float, default=5.0)
    ap.add_argument("--store", choices=["git", "garage"], default="git",
                    help="git: <=N MB content-addressed in repo, >N MB manifest-only; "
                         "garage: >N MB uploaded to the S3 binary store via rclone (fail-closed)")
    ap.add_argument("--garage-remote", default=artifact_store.DEFAULT_REMOTE)
    ap.add_argument("--garage-bucket", default=artifact_store.DEFAULT_BUCKET)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--agent", default="muse")
    a = ap.parse_args()

    items = []
    for spec in a.item:
        if "=" not in spec:
            print(f"bad --item: {spec}", file=sys.stderr); sys.exit(2)
        i, p = spec.split("=", 1)
        items.append({"id": i, "path": p})
    if a.items_json:
        with open(a.items_json) as f:
            items.extend(json.load(f))
    if not items:
        print("no items", file=sys.stderr); sys.exit(2)

    repo = os.path.abspath(a.repo)
    entries, missing = [], []
    for it in items:
        p = os.path.expanduser(it["path"]) if it.get("path") else None
        e = {k: v for k, v in it.items() if k != "path"}
        e["source_path"] = p
        if not p or not os.path.isfile(p):
            e.update(status="missing", sha256=None, size=None, storage=None)
            missing.append(it["id"])
            entries.append(e); continue
        digest = sha256_of(p); size = os.path.getsize(p)
        e.update(status="present", sha256=digest, size=size)
        if size <= a.copy_under_mb * 1024 * 1024:
            ext = os.path.splitext(p)[1].lower()
            rel = f"artifacts/blobs/{digest[:2]}/{digest}{ext}"
            dest = os.path.join(repo, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if not os.path.exists(dest):
                shutil.copyfile(p, dest)
            # 格納物のハッシュ再検証 (コピー破損の機械検出)
            assert sha256_of(dest) == digest, f"copy hash mismatch: {it['id']}"
            e.update(storage="git", blob_path=rel)
        elif a.store == "garage":
            binpath = artifact_store.find_rclone()
            if not binpath:
                print("FAIL: --store garage but rclone is not installed "
                      "(see team/scripts/garage_setup.md)", file=sys.stderr)
                sys.exit(3)
            up_sha, target = artifact_store.upload(
                p, binpath, a.garage_remote, a.garage_bucket,
                ext=os.path.splitext(p)[1].lower())
            if up_sha != digest:
                print(f"FAIL: garage readback sha {up_sha} != computed {digest}", file=sys.stderr)
                sys.exit(3)
            # A garage object is not a git blob, so record it in store_path (not
            # blob_path). CI/manifest_gate can hash a git blob offline; a garage
            # object is verified by artifact_store.verify against the live store.
            e.update(storage="garage", store_path=target, blob_path=None,
                     note=f">{a.copy_under_mb}MB: garage content-addressed (content readback ok)")
        else:
            e.update(storage="manifest-only", blob_path=None,
                     note=f">{a.copy_under_mb}MB: binary store pending Issue #1986 (use --store garage)")
        entries.append(e)

    manifest = {
        "manifest_id": a.manifest_id,
        "purpose": a.purpose,
        "created_at_jst": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
        "created_by": a.agent,
        "epic": "https://github.com/Daisuke134/anicca-ops/issues/1985",
        "item_count": len(entries),
        "present_count": sum(1 for e in entries if e["status"] == "present"),
        "missing_ids": missing,
        "items": entries,
    }
    mrel = f"artifacts/manifests/{a.manifest_id}.json"
    mpath = os.path.join(repo, mrel)
    os.makedirs(os.path.dirname(mpath), exist_ok=True)
    with open(mpath, "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    manifest_sha = sha256_of(mpath)
    print(f"manifest {mrel} items={len(entries)} present={manifest['present_count']} missing={missing}")
    print(f"manifest_sha256={manifest_sha}")

    if a.no_push:
        print("no-push: local only (NOT complete)"); return

    run(["git", "add", "artifacts/"], cwd=repo)
    st = run(["git", "status", "--porcelain", "--", "artifacts/"], cwd=repo)
    if st.stdout.strip():
        run(["git", "commit", "-m",
             f"artifact publish: {a.manifest_id} ({manifest['present_count']}/{len(entries)} present) [Epic #1985]"],
            cwd=repo)
    # push (競合時は rebase して再試行、最大3回)
    for attempt in range(3):
        r = run(["git", "push", "origin", "HEAD:main"], cwd=repo, check=False)
        if r.returncode == 0:
            break
        print(f"push rejected (attempt {attempt+1}), rebasing...", file=sys.stderr)
        run(["git", "fetch", "origin", "main"], cwd=repo)
        run(["git", "rebase", "origin/main"], cwd=repo)
    else:
        print("FAIL: push after 3 attempts", file=sys.stderr); sys.exit(2)
    head = run(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip()
    print(f"commit={head}")

    # 読み戻し検証: origin のマニフェスト実物を gh api で取得しハッシュ照合
    r = run(["gh", "api", f"repos/Daisuke134/anicca-ops/contents/{mrel}",
             "-H", "Accept: application/vnd.github.raw"], check=False)
    if r.returncode != 0:
        print(f"FAIL: readback fetch\n{r.stderr}", file=sys.stderr); sys.exit(3)
    remote_sha = hashlib.sha256(r.stdout.encode()).hexdigest()
    if remote_sha != manifest_sha:
        print(f"FAIL: readback mismatch local={manifest_sha} remote={remote_sha}", file=sys.stderr)
        sys.exit(3)
    print(f"READBACK_OK {mrel} sha256={remote_sha}")
    print(f"url=https://github.com/Daisuke134/anicca-ops/blob/main/{mrel}")

if __name__ == "__main__":
    main()
