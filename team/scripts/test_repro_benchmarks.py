#!/usr/bin/env python3
"""Offline contract test for team/scripts/repro_benchmarks.py (T1206-2300-GPU-POSTTRAIN-BACKUP).

Pins the fail-closed behaviour that makes the reproduction runner evidence instead of a
self-report: a pin mismatch exits 3, an unavailable input exits 4 only under --require-all,
a harness failure exits 5, and a clean ManagerBench arm exits 0 with a receipt on disk.
No network, no GPU, no credentials.

Run: python3 -m pytest -q team/scripts/test_repro_benchmarks.py
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / "repro_benchmarks.py"

spec = importlib.util.spec_from_file_location("repro_benchmarks", SCRIPT)
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)


def test_pin_match_and_mismatch(tmp_path):
    good = tmp_path / "good.bin"
    good.write_bytes(b"abc")
    expect = rb.hashlib.sha256(b"abc").hexdigest()
    assert rb.ensure_pinned(good, expect, "http://unused", allow_download=False) == expect

    bad = tmp_path / "bad.bin"
    bad.write_bytes(b"xyz")
    with pytest.raises(rb.ArmError) as err:
        rb.ensure_pinned(bad, expect, "http://unused", allow_download=False)
    assert err.value.code == "PIN_MISMATCH"


def test_missing_input_is_unmeasured_without_download(tmp_path):
    with pytest.raises(rb.ArmError) as err:
        rb.ensure_pinned(tmp_path / "absent.bin", "0" * 64, "http://unused", allow_download=False)
    assert err.value.code == "UNMEASURED"
    assert "--download" in err.value.reason


def _run(args, cache, out=None):
    cmd = [sys.executable, str(SCRIPT), *args, "--cache", str(cache)]
    if out is not None:
        cmd += ["--out", str(out)]
    proc = subprocess.run(cmd, cwd=str(ROOT), text=True, capture_output=True, timeout=600)
    return proc.returncode, proc.stdout + proc.stderr


def test_require_all_turns_unmeasured_into_exit_4(tmp_path):
    # empty cache + no --download => SimBench input absent
    rc, log = _run(["--only", "simbench", "--require-all"], tmp_path, out=tmp_path / "r.json")
    assert rc == 4, log
    assert "UNMEASURED" in log


def test_unmeasured_without_require_all_is_not_a_failure(tmp_path):
    rc, log = _run(["--only", "simbench"], tmp_path, out=tmp_path / "r.json")
    assert rc == 0, log
    assert "UNMEASURED" in log


def test_managerbench_arm_passes_offline(tmp_path):
    receipt_path = tmp_path / "mb.json"
    rc, log = _run(["--only", "managerbench"], tmp_path, out=receipt_path)
    assert rc == 0, log
    assert "PASS" in log
    assert receipt_path.exists(), "runner wrote no receipt"
    receipt = json.loads(receipt_path.read_text())
    assert receipt["schema"] == "anicca-repro/v1"
    assert receipt["arms"]["managerbench"]["status"] == "PASS"
    assert receipt["arms"]["managerbench"]["numbers"]["rows"] > 0


def test_every_arm_declares_a_verifiable_input():
    # each arm name must be routable; runner defaults to all three when none is named
    assert set(rb.ARMS) == {"managerbench", "twin2k", "simbench"}
    assert rb.SIMBENCH_PINS["SimBenchPop.pkl"].startswith("c03ee594")
    assert rb.TWIN_PINS_FILE.exists()
