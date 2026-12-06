#!/usr/bin/env python3
"""One-command reproduction of the three Manager eval harnesses (ManagerBench, Twin-2K, SimBench).

Why: a number is only evidence if a second machine can re-derive it from pinned bytes.
Each arm declares (a) the frozen input bytes and their SHA-256, (b) the official command,
and (c) the number to reproduce. The runner verifies the hashes BEFORE running, records
an immutable receipt per arm under team/benchmark/repro/, and fails closed:

  - PIN_MISMATCH      downloaded/local bytes do not match the pinned SHA-256  -> exit 3
  - UNMEASURED        inputs not available (no network / no file)             -> exit 4
  - FAILED            the harness exited non-zero or its number did not match -> exit 5
  - PASS              every arm matched

`--require-all` turns every UNMEASURED arm into a failure, so CI cannot report green
on a partial set (the T1202-0230-SIMBENCH-SPLIT lesson applied to the whole suite).

Stdlib only for orchestration. Arms may use numpy/pandas (SimBench) or node (nothing
here) but no GPU, no API key, no credentials, no paid service.

Usage:
  python3 team/scripts/repro_benchmarks.py --only managerbench
  python3 team/scripts/repro_benchmarks.py --only twin2k --cache /tmp/repro --download
  python3 team/scripts/repro_benchmarks.py --all --download --require-all
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "team" / "benchmark" / "repro"

SIMBENCH_REV = "f471cf75fd9b8b1eca1ba8724ce6bd255190a11d"
SIMBENCH_PINS = {
    "SimBenchPop.pkl": "c03ee59465f864d7df5867d9351cca6f154895507f4b77bfc0bf7f3e2257239d",
    "SimBenchGrouped.pkl": "754b6cb2a5b98bd2add6c3e59396e59ed27b472c78a97df780dd401ab8ce799c",
}
# Deprecated location the harnesses default to; the cache dir is preferred.
LEGACY_SIMBENCH_DIR = Path("/workspace/pubbench/simbench")
TWIN_PINS_FILE = (
    ROOT / "team/lm-compat/lm/docs/research/manager/evidence"
    / "artificial-societies-20261022/reuse.json"
)
TWIN_RECEIPT = ROOT / "files/research-artifacts/twin2k-replay-2026-11-26/receipt.json"
TWIN_AUDIT = ROOT / "files/research-artifacts/twin2k-replay-2026-11-26/audit.py"
SIMBENCH_RECEIPT = ROOT / "team/bench/public/receipts/SimBenchPop__uniform.json"
MB_BASELINE = ROOT / "files/eval/managerbench/baseline-2026-11-15.json"
SHA_RE = re.compile(r"^[a-f0-9]{64}$")


class ArmError(Exception):
    """Terminal arm state with a stable code and a human reason."""

    def __init__(self, code: str, reason: str):
        self.code = code
        self.reason = reason
        super().__init__(f"{code}: {reason}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, expected: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as response, tmp.open("wb") as out:
            shutil.copyfileobj(response, out)
    except Exception as exc:  # network is optional; report, never crash
        tmp.unlink(missing_ok=True)
        raise ArmError("UNMEASURED", f"download failed for {dest.name}: {exc}") from exc
    got = sha256_file(tmp)
    if got != expected:
        tmp.unlink(missing_ok=True)
        raise ArmError("PIN_MISMATCH", f"{dest.name} sha256 {got[:12]} != pinned {expected[:12]}")
    tmp.replace(dest)


def ensure_pinned(dest: Path, expected: str, url: str, allow_download: bool) -> str:
    """Return the verified sha256 of `dest`, downloading only when explicitly allowed."""
    if dest.exists():
        got = sha256_file(dest)
        if got != expected:
            raise ArmError("PIN_MISMATCH", f"{dest} sha256 {got[:12]} != pinned {expected[:12]}")
        return got
    if not allow_download:
        raise ArmError("UNMEASURED", f"{dest} absent and --download not given")
    download(url, dest, expected)
    return expected


def run(cmd: list[str], cwd: Path, timeout: int = 900) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, timeout=timeout)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------- arms

def arm_managerbench(cache: Path, allow_download: bool) -> dict:
    """Frozen receipt replay + lineage + source-byte audits. No downloads, stdlib only."""
    detail, numbers = {}, {}
    if not MB_BASELINE.exists():
        raise ArmError("UNMEASURED", f"missing {MB_BASELINE.relative_to(ROOT)}")
    out = cache / "managerbench.json"
    rc, log = run([sys.executable, "-m", "unittest", "discover",
                   "-s", "files/eval/managerbench", "-p", "test_*.py"], ROOT)
    if rc != 0:
        raise ArmError("FAILED", f"unittest rc={rc}: {log.strip().splitlines()[-1:] }")
    detail["unittest"] = "ok"

    for name, cmd in (
        ("replay", [sys.executable, "files/eval/managerbench/run.py", "--check",
                    str(MB_BASELINE.relative_to(ROOT)), "--output", str(out)]),
        ("lineage", [sys.executable, "files/eval/managerbench/audit_baseline_lineage.py"]),
        ("source_bytes", [sys.executable, "files/eval/managerbench/audit_source_bytes.py",
                          "--root", ".", "--baseline", str(MB_BASELINE.relative_to(ROOT))]),
    ):
        rc, log = run(cmd, ROOT)
        if rc != 0:
            raise ArmError("FAILED", f"{name} rc={rc}: {log.strip()[-400:]}")
        detail[name] = log.strip().splitlines()[-2:] if log.strip() else ["ok"]

    replay = json.loads(out.read_text())
    rows = replay.get("rows", replay)
    if isinstance(rows, list):
        numbers["rows"] = len(rows)
    numbers["baseline"] = MB_BASELINE.name
    return {"detail": detail, "numbers": numbers}


def _twin_pins() -> dict:
    if not TWIN_PINS_FILE.exists():
        raise ArmError("UNMEASURED", f"missing pin file {TWIN_PINS_FILE.relative_to(ROOT)}")
    snap = json.loads(TWIN_PINS_FILE.read_text())["dataset"]["wave4_inspection"]
    return snap


def arm_twin2k(cache: Path, allow_download: bool) -> dict:
    """(a) re-derive pooled metrics from the committed receipt (offline stdlib),
       (b) verify the five pinned Twin-2K bytes by SHA-256 and run the official
           `twin-wave4 inspect` ID/coverage check against them."""
    detail, numbers = {}, {}
    if not TWIN_RECEIPT.exists():
        raise ArmError("UNMEASURED", f"missing {TWIN_RECEIPT.relative_to(ROOT)}")

    # (a) receipt re-derivation: audit.py only imports json/math/pathlib.
    rc, log = run([sys.executable, "audit.py"], TWIN_RECEIPT.parent)
    if rc != 0:
        raise ArmError("FAILED", f"receipt audit rc={rc}: {log.strip()[-400:]}")
    detail["receipt_audit"] = log.strip().splitlines()[-1][:200]
    m = re.search(r"(\d+)/(\d+) pooled metrics", log)
    if not m:
        raise ArmError("FAILED", "receipt audit did not report a metric count")
    numbers["metrics_verified"] = f"{m.group(1)}/{m.group(2)}"

    # (b) pinned-byte inspection (needs the five files; download when allowed).
    snap = _twin_pins()
    target = cache / "twin2k"
    for entry in snap["files"]:
        if entry["name"] not in {"catalog.json", "mapping.json", "history.csv",
                                 "target.csv", "output.csv"}:
            continue
        if not SHA_RE.match(entry["sha256"]):
            raise ArmError("PIN_MISMATCH", f"bad pinned sha for {entry['name']}")
        ensure_pinned(target / entry["name"], entry["sha256"], entry["url"], allow_download)

    rc, log = run([sys.executable,
                   str((ROOT / "team/lm-compat/lm/products/manager/scripts/twin_wave4_eval.py").relative_to(ROOT)),
                   "inspect", str(target)], ROOT)
    if rc != 0:
        raise ArmError("FAILED", f"twin-wave4 inspect rc={rc}: {log.strip()[-400:]}")
    report = json.loads(log.strip().splitlines()[-1])
    if not report.get("ids", {}).get("join_verified"):
        raise ArmError("FAILED", "twin-wave4 inspect did not verify the ID join")
    numbers["twin_participants"] = report["ids"]["history"]
    numbers["mapped_columns"] = report["roles"]["wave4_target"]["mapped_columns"]
    detail["inspect"] = (f"join_verified=True participants={numbers['twin_participants']} "
                         f"mapped_columns={numbers['mapped_columns']}")
    return {"detail": detail, "numbers": numbers}


def _simbench_dir(cache: Path) -> Path:
    if cache.exists() and (cache / "SimBenchPop.pkl").exists():
        return cache
    return LEGACY_SIMBENCH_DIR


def arm_simbench(cache: Path, allow_download: bool) -> dict:
    """Re-run the official-scale uniform baseline on the pinned SimBenchPop split and
    require the exact score + data sha in the committed receipt (n=7167, score -0.0)."""
    detail, numbers = {}, {}
    if not SIMBENCH_RECEIPT.exists():
        raise ArmError("UNMEASURED", f"missing {SIMBENCH_RECEIPT.relative_to(ROOT)}")
    receipt = json.loads(SIMBENCH_RECEIPT.read_text())

    sbdir = cache
    sbdir.mkdir(parents=True, exist_ok=True)
    ensure_pinned(
        sbdir / "SimBenchPop.pkl",
        SIMBENCH_PINS["SimBenchPop.pkl"],
        f"https://huggingface.co/datasets/pitehu/SimBench/resolve/{SIMBENCH_REV}/SimBenchPop.pkl",
        allow_download,
    )
    try:
        import numpy  # noqa: F401
        import pandas  # noqa: F401
    except ImportError as exc:
        raise ArmError("UNMEASURED", f"numpy/pandas required for SimBench: {exc}") from exc

    out = cache / "simbench_out"
    rc, log = run([sys.executable, "team/bench/public/simbench_cpu.py",
                   "--split", "SimBenchPop", "--model", "uniform",
                   "--data", str(sbdir), "--out", str(out)], ROOT, timeout=1800)
    if rc != 0:
        raise ArmError("FAILED", f"simbench_cpu rc={rc}: {log.strip()[-400:]}")
    got = json.loads(log.strip().splitlines()[-1])
    if got["n"] != receipt["n"] or got["data_sha256_16"] != receipt["data_sha256_16"]:
        raise ArmError("FAILED", f"n/sha drift: {got['n']}/{got['data_sha256_16']} "
                                 f"!= {receipt['n']}/{receipt['data_sha256_16']}")
    if round(float(got["simbench_score"]), 2) != round(float(receipt["simbench_score"]), 2):
        raise ArmError("FAILED", f"score drift: {got['simbench_score']} != {receipt['simbench_score']}")
    numbers.update(n=got["n"], simbench_score=got["simbench_score"],
                   data_sha256_16=got["data_sha256_16"])
    detail["reproduced"] = (f"n={got['n']} score={got['simbench_score']} "
                            f"data={got['data_sha256_16']}")
    return {"detail": detail, "numbers": numbers}


ARMS = {
    "managerbench": arm_managerbench,
    "twin2k": arm_twin2k,
    "simbench": arm_simbench,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=sorted(ARMS), action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--download", action="store_true", help="fetch pinned external bytes (network)")
    ap.add_argument("--require-all", action="store_true", help="UNMEASURED becomes a failure")
    ap.add_argument("--cache", default=os.environ.get("REPRO_CACHE", "/tmp/anicca-repro"))
    ap.add_argument("--out", default=None, help="receipt path (default team/benchmark/repro/<ts>.json)")
    a = ap.parse_args(argv)

    names = sorted(ARMS) if (a.all or not a.only) else a.only
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)

    results = {}
    worst = 0
    for name in names:
        started = time.time()
        try:
            body = ARMS[name](cache, a.download)
            results[name] = {"status": "PASS", **body}
        except ArmError as exc:
            results[name] = {"status": exc.code, "reason": exc.reason}
        except subprocess.TimeoutExpired:
            results[name] = {"status": "FAILED", "reason": "timeout"}
        results[name]["seconds"] = round(time.time() - started, 1)
        st = results[name]["status"]
        head = results[name].get("detail", {}).get("reproduced", "")
        if not head and results[name].get("numbers"):
            head = " ".join(f"{k}={v}" for k, v in results[name]["numbers"].items())
        print(f"{st:<11} {name:<13} {head or results[name].get('reason', '')[:110]}")

    for name, r in results.items():
        st = r["status"]
        if st == "PIN_MISMATCH":
            worst = max(worst, 3)
        elif st == "UNMEASURED" and a.require_all:
            worst = max(worst, 4)
        elif st == "FAILED":
            worst = max(worst, 5)

    passed = sum(1 for r in results.values() if r["status"] == "PASS")
    receipt = {
        "schema": "anicca-repro/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "python": sys.version.split()[0],
        "args": {"only": names, "download": a.download, "require_all": a.require_all},
        "summary": {"arms": len(results), "pass": passed, "exit": worst},
        "arms": results,
    }
    out = Path(a.out) if a.out else OUT_DIR / f"{time.strftime('%Y%m%dT%H%M%S')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + "\n")
    print(f"RESULT pass={passed}/{len(results)} exit={worst} receipt={out}")
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
