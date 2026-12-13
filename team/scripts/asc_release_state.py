#!/usr/bin/env python3
"""asc_release_state.py - one deterministic answer to "does this app need a release action?"

App Review sends a "ready for distribution" email that cites a review submission ID.
That ID can belong to an appStoreVersion submission or to an appCustomProductPageVersion
submission (a custom product page). Only an app version in PENDING_DEVELOPER_RELEASE
needs a release. A custom product page approval publishes itself and its submission
reads COMPLETE while the app version stays WAITING_FOR_REVIEW, so acting on the email
alone is wrong.

Usage
    python3 team/scripts/asc_release_state.py --app 6755129214
    python3 team/scripts/asc_release_state.py --app 6755129214 --submission 4a1b90a4-1c2b-4be1-b2e1-4b83e330e91b
    python3 team/scripts/asc_release_state.py --app 6755129214 --no-net --json
    python3 team/scripts/asc_release_state.py --selftest

Exit 0 when no release action is required, 3 when an app version is
PENDING_DEVELOPER_RELEASE, 2 when an asc or iTunes call fails. Read-only.
"""
import argparse
import json
import subprocess
import sys
from urllib.request import urlopen as _urlopen

DEFAULT_APP = "6755129214"  # Anicca: Nudges & Streaks (ai.anicca.app.ios)
ACTIVE_STATES = {"PENDING_DEVELOPER_RELEASE", "READY_FOR_SALE"}
_run = subprocess.run


def run_asc(args, timeout=120):
    try:
        proc = _run(["asc"] + args, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise RuntimeError("asc CLI not found on PATH")
    if proc.returncode != 0:
        raise RuntimeError("asc %s exited %d: %s"
                           % (" ".join(args), proc.returncode,
                              (proc.stderr or proc.stdout).strip()[:400]))
    return json.loads(proc.stdout or "{}")


def fetch_versions(app):
    return run_asc(["versions", "list", "--app", app, "--paginate", "--output", "json"])


def fetch_history(app):
    data = run_asc(["review", "history", "--app", app, "--output", "json"])
    if isinstance(data, dict):
        return data.get("data") or []
    return data or []


def fetch_public_version(app, country="us", timeout=30):
    url = "https://itunes.apple.com/lookup?id=%s&country=%s" % (app, country)
    with _urlopen(url, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    results = payload.get("results") or []
    return results[0].get("version") if results else None


def parse_versions(payload):
    out = []
    for v in payload.get("data") or []:
        a = v.get("attributes") or {}
        out.append({
            "id": v.get("id"),
            "version": a.get("versionString"),
            "platform": a.get("platform"),
            "state": a.get("appStoreState"),
            "createdDate": a.get("createdDate") or "",
        })
    return out


def newest(rows):
    ordered = sorted(rows, key=lambda r: (r.get("createdDate") or "", r.get("version") or ""))
    return ordered[-1] if ordered else None


def newest_ready_for_sale(rows):
    return newest([r for r in rows if r.get("state") == "READY_FOR_SALE"])


def classify_submission(history, submission_id):
    if not submission_id:
        return None
    for row in history:
        if row.get("submissionId") == submission_id:
            items = row.get("items") or []
            kinds = sorted({(i.get("type") or "") for i in items})
            return {
                "submission_id": submission_id,
                "version": row.get("versionString"),
                "state": row.get("state"),
                "outcome": row.get("outcome"),
                "item_kinds": kinds,
                "item_states": sorted({(i.get("state") or "") for i in items}),
                "is_app_version": "appStoreVersion" in kinds,
            }
    return None


def verdict_for(version_state):
    if version_state == "PENDING_DEVELOPER_RELEASE":
        return {"release_required": True, "verdict": "release_pending"}
    if version_state == "READY_FOR_SALE":
        return {"release_required": False, "verdict": "live"}
    if version_state in ("WAITING_FOR_REVIEW", "IN_REVIEW"):
        return {"release_required": False, "verdict": "in_review"}
    return {"release_required": False, "verdict": (version_state or "unknown").lower()}


def build_report(app, versions_payload, history, submission_id=None, public_version=None):
    versions = parse_versions(versions_payload)
    current = newest(versions)
    live = newest_ready_for_sale(versions)
    sub = classify_submission(history, submission_id)
    current_state = current.get("state") if current else None
    verdict = verdict_for(current_state)
    return {
        "app": app,
        "version": current.get("version") if current else None,
        "version_id": current.get("id") if current else None,
        "state": current_state,
        "ready_for_sale_version": live.get("version") if live else None,
        "submission_id": submission_id,
        "submission": sub,
        "submission_affects_app_release": bool(sub and sub["is_app_version"]),
        "public_version": public_version,
        "release_required": verdict["release_required"],
        "verdict": verdict["verdict"],
        "versions": versions,
    }


def result_line(report):
    sub = report.get("submission") or {}
    kind = ",".join(sub.get("item_kinds") or []) or "none"
    return ("RESULT app=%s version=%s state=%s release_required=%s "
            "submission=%s submission_kind=%s submission_is_app_version=%s "
            "app_store_page=%s ready_for_sale=%s verdict=%s"
            % (report["app"], report["version"], report["state"],
               str(report["release_required"]).lower(),
               report["submission_id"] or "none", kind,
               str(report["submission_affects_app_release"]).lower(),
               report["public_version"] or "UNKNOWN",
               report["ready_for_sale_version"] or "none",
               report["verdict"]))


def selftest():
    versions = {"data": [
        {"id": "v124", "attributes": {"versionString": "1.12.4", "platform": "IOS",
                                      "appStoreState": "WAITING_FOR_REVIEW",
                                      "createdDate": "2026-12-09T10:52:09-08:00"}},
        {"id": "v123", "attributes": {"versionString": "1.12.3", "platform": "IOS",
                                      "appStoreState": "READY_FOR_SALE",
                                      "createdDate": "2026-12-07T14:43:08-08:00"}},
    ]}
    history = [
        {"submissionId": "cpp", "versionString": "1.12.3", "state": "COMPLETE",
         "outcome": "approved",
         "items": [{"type": "appCustomProductPageVersion", "state": "APPROVED"}]},
        {"submissionId": "ver", "versionString": "1.12.4", "state": "WAITING_FOR_REVIEW",
         "outcome": "waiting_for_review",
         "items": [{"type": "appStoreVersion", "state": "READY_FOR_REVIEW"}]},
    ]
    r = build_report("1", versions, history, "cpp", "1.12.3")
    assert r["version"] == "1.12.4" and r["state"] == "WAITING_FOR_REVIEW", r
    assert r["release_required"] is False and r["verdict"] == "in_review", r
    assert r["submission_affects_app_release"] is False, r
    assert r["public_version"] == "1.12.3", r
    assert "submission_kind=appCustomProductPageVersion" in result_line(r), result_line(r)

    r2 = build_report("1", versions, history, "ver", "1.12.3")
    assert r2["submission_affects_app_release"] is True, r2

    pending = {"data": [{"id": "v", "attributes": {"versionString": "1.12.5",
                                                   "appStoreState": "PENDING_DEVELOPER_RELEASE",
                                                   "createdDate": "2026-12-13T00:00:00Z"}}]}
    r3 = build_report("1", pending, [], None, None)
    assert r3["release_required"] is True and r3["verdict"] == "release_pending", r3
    assert verdict_for("READY_FOR_SALE")["verdict"] == "live"
    print("selftest OK: custom-page COMPLETE does not release app version, "
          "appStoreVersion submission detected, PENDING_DEVELOPER_RELEASE exits 3")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app", default=DEFAULT_APP)
    parser.add_argument("--submission", help="review submission id cited by App Review's email")
    parser.add_argument("--country", default="us")
    parser.add_argument("--no-net", action="store_true", help="skip the public App Store lookup")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    try:
        versions = fetch_versions(args.app)
        history = fetch_history(args.app)
        public = None if args.no_net else fetch_public_version(args.app, args.country)
    except (RuntimeError, ValueError, OSError, json.JSONDecodeError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    report = build_report(args.app, versions, history, args.submission, public)
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for v in sorted(report["versions"], key=lambda r: r["createdDate"], reverse=True)[:5]:
            print("version=%s state=%s created=%s" % (v["version"], v["state"], v["createdDate"]))
        sub = report["submission"]
        if sub:
            print("submission=%s version=%s state=%s outcome=%s kinds=%s"
                  % (sub["submission_id"], sub["version"], sub["state"], sub["outcome"],
                     ",".join(sub["item_kinds"])))
        print(result_line(report))
    return 3 if report["release_required"] else 0


if __name__ == "__main__":
    sys.exit(main())
