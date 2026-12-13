#!/usr/bin/env python3
"""Offline contract test for the binary-store bridge (Epic #1985, Issue #1986).

Proves: content-addressed path layout, remote-vs-local discrimination, a real rclone
upload + hashsum readback (selftest), and the two fail-closed guards a downstream
publisher relies on: no rclone -> refusal, and the artifact_publish --store garage path
records storage="garage" only after a readback match.

Run: python3 -m pytest team/scripts/test_artifact_store.py -q
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import artifact_store as A


def test_blob_relpath_content_addressed():
    sha = "ab" * 32
    assert A.blob_relpath(sha, ".mp4") == f"blobs/ab/{sha}.mp4"
    assert A.blob_relpath(sha, "png") == f"blobs/ab/{sha}.png"
    assert A.blob_relpath(sha, "") == f"blobs/ab/{sha}"


def test_store_target_remote_vs_local():
    sha = "cd" * 32
    assert A.store_target("garage", "anicca-artifacts", sha, ".mp4") == \
        f"garage:anicca-artifacts/blobs/cd/{sha}.mp4"
    assert A.store_target("/tmp/store", "anicca-artifacts", sha, ".mp4") == \
        f"/tmp/store/anicca-artifacts/blobs/cd/{sha}.mp4"
    assert A.store_target("./store", "b", sha, "") == f"./store/b/blobs/cd/{sha}"
    # default remote (a bare name) is an rclone remote, not a local dir
    assert A.store_target("garage", "b", sha).startswith("garage:b/blobs/")


def test_find_rclone_override_absent(monkeypatch):
    monkeypatch.setenv("ARTIFACT_STORE_RCLONE", "")
    assert A.find_rclone() is None


def test_find_rclone_override_present(monkeypatch):
    real = A.find_rclone()
    if not real:
        import pytest
        pytest.skip("rclone not installed")
    monkeypatch.setenv("ARTIFACT_STORE_RCLONE", real)
    assert A.find_rclone() == real


def test_selftest_passes():
    if not A.find_rclone():
        import pytest
        pytest.skip("rclone not installed")
    rc = A.selftest()
    assert rc == 0, "selftest must pass end to end with a real rclone copy"


def test_cat_sha256_reads_real_bytes_and_detects_absence(tmp_path):
    if not A.find_rclone():
        import pytest
        pytest.skip("rclone not installed")
    real = A.find_rclone()
    f = tmp_path / "blob.bin"
    f.write_bytes(os.urandom(4096))
    assert A._cat_sha256(real, str(f)) == A.sha256_of(str(f))
    # a missing object must read as None, not as the empty-file sha
    assert A._cat_sha256(real, str(tmp_path / "absent.bin")) is None


def test_remote_sha256_falls_back_when_backend_cannot_hash(monkeypatch):
    # Garage/S3 cannot hash server-side: hashsum yields None, so remote_sha256
    # must take the content-readback path and return its value (not None).
    sentinel = "e3" * 32
    monkeypatch.setattr(A, "_hashsum_sha256", lambda b, t: None)
    monkeypatch.setattr(A, "_cat_sha256", lambda b, t: sentinel)
    assert A.remote_sha256("rclone", "garage:b/x") == sentinel
    # when the backend can hash, the cheap path is preferred and no readback runs
    monkeypatch.setattr(A, "_hashsum_sha256", lambda b, t: "ab" * 32)
    monkeypatch.setattr(A, "_cat_sha256", lambda b, t: "SHOULD_NOT_RUN")
    assert A.remote_sha256("rclone", "x") == "ab" * 32


def _run_publish(repo, extra_args, env=None):
    args = [sys.executable, os.path.join(HERE, "artifact_publish.py"),
            "--repo", repo, "--manifest-id", "t", "--no-push"] + extra_args
    return subprocess.run(args, capture_output=True, text=True, env=env)


def test_publish_garage_failclosed_without_rclone(tmp_path):
    big = tmp_path / "big.mp4"
    big.write_bytes(b"x" * 5000)
    env = dict(os.environ, ARTIFACT_STORE_RCLONE="")
    r = _run_publish(str(tmp_path / "repo"),
                     ["--item", f"V={big}", "--copy-under-mb", "0",
                      "--store", "garage", "--garage-remote", str(tmp_path / "store")],
                     env=env)
    assert r.returncode == 3, r.stdout + r.stderr
    assert "rclone is not installed" in (r.stdout + r.stderr)


def test_publish_garage_records_readback(tmp_path):
    if not A.find_rclone():
        import pytest
        pytest.skip("rclone not installed")
    repo = tmp_path / "repo"
    store = tmp_path / "store"
    big = tmp_path / "big.mp4"
    big.write_bytes(os.urandom(5000))
    r = _run_publish(str(repo),
                     ["--item", f"V={big}", "--copy-under-mb", "0",
                      "--store", "garage", "--garage-remote", str(store)])
    assert r.returncode == 0, r.stdout + r.stderr
    m = json.load(open(repo / "artifacts/manifests/t.json"))
    e = m["items"][0]
    assert e["status"] == "present"
    assert e["storage"] == "garage"
    # a garage object is recorded in store_path, never as a git blob_path
    assert e.get("store_path", "").endswith(A.blob_relpath(e["sha256"], ".mp4"))
    assert not e.get("blob_path")
    blob = os.path.join(str(store), "anicca-artifacts",
                        A.blob_relpath(e["sha256"], ".mp4"))
    assert os.path.isfile(blob), "blob must exist in the store after upload"
    assert A.sha256_of(blob) == e["sha256"]
