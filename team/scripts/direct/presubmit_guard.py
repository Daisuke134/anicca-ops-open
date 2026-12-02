#!/usr/bin/env python3
"""WIP pre-publish gate for `anicca-dist-pub-tiktok` (Issue #1259). NOT wired into cron.

Reuses the existing tools/pre-submit-gate/pre_submit_gate.py (video|slideshow modes, already
FAIL-CLOSED) and calls it immediately BEFORE the TikTok publish step. A pack may be published
only when the gate exits 0 (PASS). Every other outcome — non-zero exit, missing gate tool,
unbuildable/incomplete manifest, unreadable manifest, or an exception — is FAIL-CLOSED:
the caller must not reach the provider.

This is a WIP patch + mock E2E harness (see test_presubmit_guard_wip.py). It is referenced by
no cron body or running job. Acceptance shape: files/central-decisions-2026-11-30.md (06:01 JST
decision) and files/dist-pub-tiktok-gate-e2e-check-2026-11-30.md.

Library use (inside the publish job, right before the provider call):
    import presubmit_guard as g
    d = g.verify_before_publish(pack)
    if not d.ok:
        raise SystemExit(g.exit_code_for(d))   # -> FAIL-CLOSED, no publish

CLI:
    presubmit_guard.py verify --pack-json pack.json [--mode video|slideshow] [--job <id>]
    exit 0 PASS, exit 1 FAIL / cannot verify / missing manifest fields.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, re, shutil, subprocess, sys, tempfile

JST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

# Required manifest fields (source 4-point set + MSPW + registry match), same contract the
# watchdog assembles: see files/source-gate-verification-2026-11-29.md and
# files/pre-submit-gate-wiring-verification-2026-11-29.md.
REQUIRED_MANIFEST_FIELDS = [
    "winner_account", "winner_post_url", "winner_metrics", "format_elements",
    "source_recorded_at", "platform", "product", "language", "format", "format_type",
    "aspect", "duration_sec", "mspw",
]
SLIDESHOW_EXTRA_FIELDS = ["pixelmatch"]

DEFAULT_CONFIG = {
    "gate": os.environ.get("PRE_SUBMIT_GATE",
                           os.path.expanduser("~/workspace/tools/pre-submit-gate/pre_submit_gate.py")),
    "py": os.environ.get("PRE_SUBMIT_GATE_PY", sys.executable),
    "log": os.environ.get("PRE_SUBMIT_GATE_LOG",
                          os.path.join(REPO_ROOT, "hidden_files/pre-submit-gate-log.jsonl")),
    "timeout": int(os.environ.get("PRE_SUBMIT_GATE_TIMEOUT", "600")),
    "platform": os.environ.get("PRE_SUBMIT_GATE_PLATFORM", "tiktok"),
}


class ManifestError(Exception):
    """The pack cannot produce a gate manifest -> FAIL-CLOSED (do not publish)."""


def mode_for(pack: dict) -> str:
    m = (pack.get("mode") or "").lower()
    if m in ("video", "slideshow"):
        return m
    blob = " ".join(str(pack.get(k, "")) for k in ("format", "format_type", "type", "kind")).lower()
    if any(w in blob for w in ("slide", "carousel", "photo", "image")):
        return "slideshow"
    return "video"


def _nonempty(v) -> bool:
    if v is None:
        return False
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, (list, dict)):
        return len(v) > 0
    return True


def build_manifest(pack: dict, mode: str, platform: str = "tiktok") -> dict:
    """Assemble the gate manifest from the pack's source 4-point set + MSPW.

    Prefers a prebuilt `manifest` dict; otherwise maps the pack's flat fields. Raises
    ManifestError when any required field is missing/empty (FAIL-CLOSED)."""
    m = pack.get("manifest")
    if isinstance(m, dict):
        manifest = json.loads(json.dumps(m))  # copy
    else:
        fields = list(REQUIRED_MANIFEST_FIELDS)
        if mode == "slideshow":
            fields += SLIDESHOW_EXTRA_FIELDS
        manifest = {k: pack.get(k) for k in fields}
        if not manifest.get("platform"):
            manifest["platform"] = platform
    required = list(REQUIRED_MANIFEST_FIELDS)
    if mode == "slideshow":
        required += SLIDESHOW_EXTRA_FIELDS
    missing = [k for k in required if not _nonempty(manifest.get(k))]
    if missing:
        raise ManifestError("manifest incomplete for %s mode: missing/empty %s"
                             % (mode, ", ".join(missing)))
    if str(manifest.get("platform", "")).lower() != (platform or "").lower():
        raise ManifestError("manifest platform %r != job platform %r"
                             % (manifest.get("platform"), platform))
    return manifest


class Decision:
    def __init__(self, ok, mode, exit_code, verdict, reason="", failed_checks=None,
                 manifest_sha256_16="", manifest_path="", job="", pack_id="", at=None,
                 stdout="", stderr=""):
        self.ok = ok
        self.mode = mode
        self.exit_code = exit_code
        self.verdict = verdict
        self.reason = reason
        self.failed_checks = failed_checks or []
        self.manifest_sha256_16 = manifest_sha256_16
        self.manifest_path = manifest_path
        self.job = job
        self.pack_id = pack_id
        self.at = at or dt.datetime.now(JST)
        self.stdout = stdout
        self.stderr = stderr

    def log_line(self) -> dict:
        return {
            "at": self.at.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
            "job": self.job,
            "pack_id": self.pack_id,
            "mode": self.mode,
            "verdict": self.verdict,
            "exit_code": self.exit_code,
            "reason": self.reason,
            "failed_checks": self.failed_checks,
            "manifest_sha256_16": self.manifest_sha256_16,
            "rerun_mode": "pre_submit_gate.py %s full run this job (WIP)" % self.mode,
        }


def _parse_failed(out: str) -> list:
    return sorted(set(re.findall(r"(wired_[a-z_]+|bestpractice_[a-z_]+|manifest_[a-z_]+)\b.*FAIL",
                                out or "", re.I)))


def _default_runner(cmd, timeout):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise RuntimeError("gate tool not found: %s" % e)


def verify_before_publish(pack: dict, config=None, runner=None) -> Decision:
    """Run the existing pre-submit gate for `pack`. Returns a Decision; never raises to allow
    publish on failure — FAIL-CLOSED means ok=False. `runner` may be injected for tests."""
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update(config)
    mode = mode_for(pack)
    job = cfg.get("job", "anicca-dist-pub-tiktok")
    pack_id = pack.get("id", "")
    runner = runner or _default_runner

    try:
        manifest = build_manifest(pack, mode, platform=cfg.get("platform", "tiktok"))
    except ManifestError as e:
        return Decision(False, mode, 1, "FAIL", reason="manifest: %s" % e,
                        job=job, pack_id=pack_id)

    gate = cfg["gate"]
    if not os.path.exists(gate):
        return Decision(False, mode, 1, "FAIL",
                        reason="gate tool missing at %s (FAIL-CLOSED)" % gate,
                        job=job, pack_id=pack_id)

    tmp = tempfile.mkdtemp(prefix="presubmit-")
    manifest_path = os.path.join(tmp, "manifest.json")
    raw = json.dumps(manifest, ensure_ascii=False, sort_keys=True)
    with open(manifest_path, "w", encoding="utf-8") as fh:
        fh.write(raw)
    sha16 = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    cmd = [cfg["py"], gate, mode, "--manifest", manifest_path]
    try:
        proc = runner(cmd, cfg.get("timeout", 600))
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return Decision(False, mode, 1, "FAIL", reason="gate execution error: %s" % e,
                        job=job, pack_id=pack_id, manifest_sha256_16=sha16)
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    rc = proc.returncode
    ok = rc == 0
    failed = [] if ok else _parse_failed(out)
    reason = "" if ok else ("gate exit %d" % rc)
    d = Decision(ok, mode, rc, "PASS" if ok else "FAIL", reason=reason, failed_checks=failed,
                 manifest_sha256_16=sha16, manifest_path=manifest_path, job=job,
                 pack_id=pack_id, stdout=proc.stdout or "", stderr=proc.stderr or "")
    shutil.rmtree(tmp, ignore_errors=True)
    return d


def append_gate_log(log_path: str, decision: Decision) -> None:
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(decision.log_line(), ensure_ascii=False) + "\n")


def exit_code_for(d: Decision) -> int:
    return 0 if d.ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="WIP pre-publish gate wrapper (Issue #1259)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--pack-json", required=True)
    v.add_argument("--mode", choices=["video", "slideshow"])
    v.add_argument("--job", default="anicca-dist-pub-tiktok")
    v.add_argument("--gate")
    v.add_argument("--log")
    o = ap.parse_args(argv)
    pack = json.load(open(o.pack_json, encoding="utf-8"))
    if o.mode:
        pack["mode"] = o.mode
    cfg = {"job": o.job}
    if o.gate:
        cfg["gate"] = o.gate
    if o.log:
        cfg["log"] = o.log
    d = verify_before_publish(pack, cfg)
    if o.log:
        append_gate_log(o.log, d)
    print(json.dumps(d.log_line(), ensure_ascii=False))
    return exit_code_for(d)


if __name__ == "__main__":
    sys.exit(main())
