#!/usr/bin/env python3
"""asc_build_warnings.py — read the App Store Connect processing warnings for every
uploaded build of an app, so an Apple "one or more issues" email is never the only
record of a build warning.

App Store Connect exposes upload processing warnings at
`GET /v1/buildUploads` (via `asc builds uploads list`), as
`data[].attributes.state.warnings[] = {code, description}`. Nothing in this repo read
them, so warnings such as ITMS-90725 (SDK version) existed only in a mailbox.

Usage
    python3 team/scripts/asc_build_warnings.py --app 6755129214
    python3 team/scripts/asc_build_warnings.py --app 6755129214 --version 1.12.5 --json
    python3 team/scripts/asc_build_warnings.py --app 6755129214 --check
    python3 team/scripts/asc_build_warnings.py --selftest

`--check` exits 1 when the newest COMPLETE upload carries any warning, 0 when it is
clean or no complete upload exists yet, 2 when `asc` itself fails. Read-only; it never
mutates App Store Connect.
"""
import argparse
import json
import subprocess
import sys

DEFAULT_APP = "6755129214"  # Anicca: Nudges & Streaks (ai.anicca.app.ios)

# injectable for offline tests
_run = subprocess.run


def fetch_uploads(app, version=None, timeout=120):
    cmd = ["asc", "builds", "uploads", "list", "--app", app,
           "--platform", "IOS", "--paginate", "--output", "json"]
    if version:
        cmd += ["--cf-bundle-short-version", version]
    try:
        proc = _run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise RuntimeError("asc CLI not found on PATH")
    if proc.returncode != 0:
        raise RuntimeError("asc builds uploads list exited %d: %s"
                           % (proc.returncode, (proc.stderr or proc.stdout).strip()[:400]))
    payload = json.loads(proc.stdout or "{}")
    return payload.get("data") or []


def classify(uploads):
    """Return one record per COMPLETE build upload, newest last.

    Multiple buildUpload rows can share one (version, build): the accepted upload is
    COMPLETE while an abandoned duplicate upload attempt stays AWAITING_UPLOAD.
    """
    records = []
    for upload in uploads:
        attrs = upload.get("attributes") or {}
        state = attrs.get("state") or {}
        if state.get("state") != "COMPLETE":
            continue
        warnings = []
        for w in state.get("warnings") or []:
            warnings.append({"code": str(w.get("code", "")),
                             "description": w.get("description") or ""})
        records.append({
            "version": attrs.get("cfBundleShortVersionString"),
            "build": attrs.get("cfBundleVersion"),
            "uploaded": attrs.get("uploadedDate") or attrs.get("createdDate") or "",
            "warnings": warnings,
        })
    records.sort(key=lambda r: (r["uploaded"], str(r["build"])))
    return records


def newest(records):
    return records[-1] if records else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app", default=DEFAULT_APP)
    parser.add_argument("--version", help="filter to one CFBundleShortVersionString")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the newest COMPLETE upload has warnings")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        fixture = [
            {"attributes": {"cfBundleShortVersionString": "1.0", "cfBundleVersion": "1",
                            "uploadedDate": "2026-01-01T00:00:00Z",
                            "state": {"state": "COMPLETE"}}},
            {"attributes": {"cfBundleShortVersionString": "1.1", "cfBundleVersion": "2",
                            "uploadedDate": "2026-01-02T00:00:00Z",
                            "state": {"state": "COMPLETE",
                                      "warnings": [{"code": "90725", "description": "sdk"}]}}},
            {"attributes": {"cfBundleShortVersionString": "1.1", "cfBundleVersion": "3",
                            "state": {"state": "AWAITING_UPLOAD"}}},
        ]
        recs = classify(fixture)
        assert len(recs) == 2, recs
        assert recs[-1]["warnings"][0]["code"] == "90725", recs
        assert newest(recs)["build"] == "2"
        print("selftest OK: 2 complete builds, awaiting row ignored, newest build=2 warns=90725")
        return 0

    try:
        uploads = fetch_uploads(args.app, args.version)
    except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    records = classify(uploads)
    warned = [r for r in records if r["warnings"]]
    if args.json:
        print(json.dumps({"app": args.app, "complete": len(records),
                          "warned": len(warned), "newest": newest(records),
                          "records": records}, indent=1))
    else:
        print("app=%s uploads=%d complete=%d warned=%d"
              % (args.app, len(uploads), len(records), len(warned)))
        for r in records:
            for w in r["warnings"]:
                print("%s %s %s ITMS-%s %s"
                      % (r["version"], r["build"], "COMPLETE", w["code"], w["description"]))
        n = newest(records)
        print("RESULT newest=%s complete=%d warned=%d"
              % (("%s/%s" % (n["version"], n["build"])) if n else "none",
                 len(records), len(n["warnings"]) if n else 0))

    if args.check:
        n = newest(records)
        return 1 if (n and n["warnings"]) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
