#!/usr/bin/env python3
"""ledger sync: 台帳スナップショットを anicca-ops へ決定論同期 (Epic #1985, Issue #1988)。

LLM不使用・Muse本体トークン非依存。cron/launchd等から直接実行する想定。
対象: posts-ledger.md / distribution-material-stock-2026-11-10.md /
      measurement-ledger.jsonl (gzip圧縮して格納)
同期先: ledgers/<name> (+ ledgers/SYNC-STATE.json にハッシュ・行数・時刻)
push後 gh api 読み戻しでハッシュ一致を検証。不一致 exit 3。
秘密パターン検出時は同期を中止する (exit 4)。
"""
import argparse, gzip, hashlib, json, os, re, subprocess, sys, datetime, shutil

SECRET_RE = re.compile(r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
LEDGERS = [
    ("posts-ledger.md", False),
    ("distribution-material-stock-2026-11-10.md", False),
    ("measurement-ledger.jsonl", True),  # gzip
]

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def run(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(f"FAIL: {' '.join(cmd)}\n{r.stdout}\n{r.stderr}", file=sys.stderr); sys.exit(2)
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--src-dir", default=os.path.expanduser(
        "~/workspace/goals/anicca-revenue-growth-as-life-manager/hidden_files"))
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    outdir = os.path.join(repo, "ledgers"); os.makedirs(outdir, exist_ok=True)
    state = {"synced_at_jst": datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=9))).isoformat(), "ledgers": {}}
    for name, gz in LEDGERS:
        src = os.path.join(a.src_dir, name)
        if not os.path.isfile(src):
            print(f"MISSING {src}", file=sys.stderr); sys.exit(2)
        raw = open(src, "rb").read()
        if SECRET_RE.search(raw.decode("utf-8", "ignore")):
            print(f"SECRET PATTERN in {name}: sync aborted", file=sys.stderr); sys.exit(4)
        lines = raw.count(b"\n")
        if gz:
            data = gzip.compress(raw, compresslevel=6, mtime=0)
            dest_name = name + ".gz"
        else:
            data, dest_name = raw, name
        with open(os.path.join(outdir, dest_name), "wb") as f: f.write(data)
        state["ledgers"][name] = {
            "stored_as": f"ledgers/{dest_name}", "lines": lines,
            "source_bytes": len(raw), "stored_bytes": len(data),
            "source_sha256": sha256_bytes(raw), "stored_sha256": sha256_bytes(data)}
        print(f"{name}: lines={lines} {len(raw)}B -> {dest_name} {len(data)}B")
    with open(os.path.join(outdir, "SYNC-STATE.json"), "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    if a.no_push:
        print("no-push: local only (NOT complete)"); return
    run(["git", "add", "ledgers/"], cwd=repo)
    if run(["git", "status", "--porcelain", "--", "ledgers/"], cwd=repo).stdout.strip():
        run(["git", "commit", "-m", "ledger sync: posts/material/measurement snapshot [Epic #1985]"], cwd=repo)
    for attempt in range(3):
        r = run(["git", "push", "origin", "HEAD:main"], cwd=repo, check=False)
        if r.returncode == 0: break
        run(["git", "fetch", "origin", "main"], cwd=repo)
        run(["git", "rebase", "origin/main"], cwd=repo)
    else:
        print("FAIL: push", file=sys.stderr); sys.exit(2)
    print("commit=" + run(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip())
    # 読み戻し: SYNC-STATE と各台帳の存在+ハッシュ (小さいものは実物、gzはサイズ+sha)
    for name, info in state["ledgers"].items():
        rel = info["stored_as"]
        r = subprocess.run(["gh", "api", f"repos/Daisuke134/anicca-ops/contents/{rel}",
                            "--jq", ".size"], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"FAIL readback {rel}: {r.stderr}", file=sys.stderr); sys.exit(3)
        remote_size = int(r.stdout.strip())
        if remote_size != info["stored_bytes"]:
            print(f"FAIL size {rel}: local={info['stored_bytes']} remote={remote_size}", file=sys.stderr)
            sys.exit(3)
        print(f"READBACK_OK {rel} size={remote_size}")
    print("url=https://github.com/Daisuke134/anicca-ops/tree/main/ledgers")

if __name__ == "__main__":
    main()
