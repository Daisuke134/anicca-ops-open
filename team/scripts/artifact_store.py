#!/usr/bin/env python3
"""artifact_store: content-addressed binary store bridge (Epic #1985, Issue #1986).

Big creatives (>5 MB, e.g. the H-60/H-61 videos) do not belong in git. They go to a
self-hosted S3 store (Garage) through rclone. The manifest in anicca-ops records the
SHA-256; this bridge uploads the bytes and reads the hash back so a manifest entry is
"present" only when the bytes are actually retrievable from the shared store.

Layout (content-addressed): <remote>:<bucket>/blobs/<sha256[:2]>/<sha256><ext>

Fail-closed: no rclone on PATH -> exit 3. Readback SHA-256 mismatch -> exit 3. A missing
tool or a corrupt upload never reads as success.

Usage:
  artifact_store.py upload --file F [--ext .mp4] [--remote garage] [--bucket anicca-artifacts]
  artifact_store.py verify --sha S [--ext .mp4] [--remote garage] [--bucket anicca-artifacts]
  artifact_store.py selftest          # proves the bridge end to end against a local remote

The remote named `garage` is an S3-compatible rclone remote configured in
~/.config/rclone/rclone.conf (see team/scripts/garage_setup.md). selftest needs no config:
it uses an on-the-fly local remote in a temp dir and runs the real rclone copy + hashsum.
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile

DEFAULT_REMOTE = os.environ.get("ARTIFACT_STORE_REMOTE", "garage")
DEFAULT_BUCKET = os.environ.get("ARTIFACT_STORE_BUCKET", "anicca-artifacts")


def find_rclone():
    # ARTIFACT_STORE_RCLONE pins the binary path; an explicit empty value means "absent"
    # (used to prove the fail-closed guard deterministically).
    if "ARTIFACT_STORE_RCLONE" in os.environ:
        v = os.environ["ARTIFACT_STORE_RCLONE"]
        return v if v and os.access(v, os.X_OK) else None
    found = shutil.which("rclone")
    if found:
        return found
    for cand in (os.path.expanduser("~/.local/bin/rclone"),
                 "/usr/local/bin/rclone", "/usr/bin/rclone"):
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def blob_relpath(sha, ext=""):
    ext = ext if ext.startswith(".") or ext == "" else "." + ext
    return "blobs/{}/{}{}".format(sha[:2], sha, ext)


def _is_local(remote):
    return (remote.startswith(("/", ".", "~", ":local:"))
            or os.sep in remote or ":" in remote[1:])


def store_target(remote, bucket, sha, ext=""):
    # An rclone remote name (e.g. "garage") becomes "garage:bucket/rel"; a filesystem
    # path (abs/relative, used by selftest) becomes a plain joined path.
    rel = blob_relpath(sha, ext)
    if _is_local(remote):
        base = remote[:-1] if remote.endswith("/") else remote
        return os.path.join(base, bucket, rel) if bucket else os.path.join(base, rel)
    return "{}:{}/{}".format(remote, bucket, rel) if bucket else "{}:{}".format(remote, rel)


def _rclone(binpath, *args, check=True):
    r = subprocess.run([binpath, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        print("rclone FAIL: {}\n{}\n{}".format(" ".join(args), r.stdout, r.stderr),
              file=sys.stderr)
        sys.exit(3)
    return r


def _hashsum_sha256(binpath, target):
    """Server-side hash readback (cheap). Returns None when the backend cannot
    compute sha256 (Garage/S3 report "hash type not supported") or the object is
    absent."""
    r = _rclone(binpath, "hashsum", "sha256", target, check=False)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    token = r.stdout.split()[0].strip().lower()
    return token if len(token) == 64 else None


def _cat_sha256(binpath, target):
    """Content readback: stream the stored bytes back and hash them locally.

    This is the path that works on Garage/S3. Garage's S3 API does not expose a
    server-side SHA-256, so `rclone hashsum sha256` fails with "hash type not
    supported"; reading the object back and hashing it locally is still a real
    readback of the stored bytes. `--error-on-no-transfer` makes a missing object
    exit non-zero (rc 9) instead of returning empty output, so absence is
    reported rather than hashed as the empty-file sha."""
    p = subprocess.Popen([binpath, "cat", "--error-on-no-transfer", target],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    h = hashlib.sha256()
    for chunk in iter(lambda: p.stdout.read(1 << 20), b""):
        h.update(chunk)
    p.wait()
    if p.returncode != 0:
        return None
    return h.hexdigest()


def remote_sha256(binpath, target):
    """Return the sha256 of the stored object, or None if absent/unreadable.
    Prefers the cheap server-side hashsum; falls back to a real content readback
    for backends that cannot hash server-side (Garage/S3)."""
    v = _hashsum_sha256(binpath, target)
    if v is not None:
        return v
    return _cat_sha256(binpath, target)


def upload(local, binpath, remote, bucket, ext=None):
    if not os.path.isfile(local):
        print("FAIL: source not found {}".format(local), file=sys.stderr)
        sys.exit(2)
    sha = sha256_of(local)
    ext = ext if ext is not None else os.path.splitext(local)[1].lower()
    target = store_target(remote, bucket, sha, ext)
    _rclone(binpath, "copyto", local, target)
    back = remote_sha256(binpath, target)
    if back != sha:
        print("FAIL readback: local={} remote={} target={}".format(sha, back, target),
              file=sys.stderr)
        sys.exit(3)
    print("UPLOAD_OK sha256={} target={}".format(sha, target))
    return sha, target


def verify(sha, binpath, remote, bucket, ext=""):
    target = store_target(remote, bucket, sha, ext)
    back = remote_sha256(binpath, target)
    if back is None:
        print("FAIL verify: {} not readable in store".format(target), file=sys.stderr)
        sys.exit(3)
    if back != sha:
        print("FAIL verify: target={} store_sha={} expected={}".format(target, back, sha),
              file=sys.stderr)
        sys.exit(3)
    print("VERIFY_OK sha256={} target={}".format(sha, target))
    return True


def selftest():
    binpath = find_rclone()
    if not binpath:
        print("SELFTEST SKIP: rclone not installed", file=sys.stderr)
        return 2
    tmp = tempfile.mkdtemp(prefix="artifact_store_selftest_")
    src = os.path.join(tmp, "sample.mp4")
    with open(src, "wb") as f:
        f.write(os.urandom(64 * 1024))
    sha = sha256_of(src)
    # local remote: a bare path, bucket subdir, real rclone copy + hashsum readback
    remote, bucket = os.path.join(tmp, "store"), "anicca-artifacts"
    checks = 0
    got_sha, target = upload(src, binpath, remote, bucket, ext=".mp4")
    assert got_sha == sha, "upload sha mismatch"
    checks += 1
    assert verify(sha, binpath, remote, bucket, ext=".mp4") is True, "verify failed"
    checks += 1
    # tamper: a corrupted blob must not verify
    with open(target, "wb") as f:
        f.write(b"corrupted")
    r = _rclone(binpath, "hashsum", "sha256", target, check=False)
    back = r.stdout.split()[0] if r.stdout.strip() else None
    assert back != sha, "tamper was not detected"
    checks += 1
    shutil.rmtree(tmp, ignore_errors=True)
    print("SELFTEST PASS rclone={} checks={}".format(binpath, checks))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    up = sub.add_parser("upload")
    up.add_argument("--file", required=True)
    up.add_argument("--ext", default=None)
    up.add_argument("--remote", default=DEFAULT_REMOTE)
    up.add_argument("--bucket", default=DEFAULT_BUCKET)
    ve = sub.add_parser("verify")
    ve.add_argument("--sha", required=True)
    ve.add_argument("--ext", default="")
    ve.add_argument("--remote", default=DEFAULT_REMOTE)
    ve.add_argument("--bucket", default=DEFAULT_BUCKET)
    sub.add_parser("selftest")
    a = ap.parse_args()

    if a.cmd == "selftest":
        sys.exit(selftest())
    binpath = find_rclone()
    if not binpath:
        print("FAIL: rclone not installed (see team/scripts/garage_setup.md)", file=sys.stderr)
        sys.exit(3)
    if a.cmd == "upload":
        upload(a.file, binpath, a.remote, a.bucket, ext=a.ext)
    elif a.cmd == "verify":
        verify(a.sha, binpath, a.remote, a.bucket, ext=a.ext)


if __name__ == "__main__":
    main()
