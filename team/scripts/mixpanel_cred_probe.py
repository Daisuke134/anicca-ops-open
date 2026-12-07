#!/usr/bin/env python3
"""Classify the stored Mixpanel credential so a dead read key is named, not guessed.

Why this exists (T1207-2225-MIXPANEL-401, anicca-ops#495)
--------------------------------------------------------
`files/attribution-daily-*.md` showed `Mixpanel Raw Event Export: HTTP 401` for
days without saying *why*. 401 alone cannot tell apart three very different
fixes:

  * REJECTED        - the stored service-account secret is wrong/revoked.
                      Fix: create a NEW service account, replace username+secret.
  * INGESTION_ONLY  - the identity is valid but Mixpanel scoped it to the
                      ingestion API only (`service-accounts-ingestion-only`),
                      so every Query/Export call is 403/401. This is the shape of
                      the 2026-12-01 platform incident, where pre-existing service
                      accounts were left working for ingestion but stripped of
                      query/export and are NOT restored. Fix: create a NEW service
                      account (Owner/Admin in the Mixpanel web UI).
  * API_SECRET_DISABLED - legacy project API-secret auth is off.
                      Fix: use (or create) a service account.

Run:
    python3 team/scripts/mixpanel_cred_probe.py            # human line
    python3 team/scripts/mixpanel_cred_probe.py --json     # one JSON object

Exit codes (so a cron/health check can alarm on the exact failure):
    0  OK               - export returns 200
    2  MISSING          - no `mixpanel` entry / empty secret
    3  INGESTION_ONLY   - valid identity, no query/export scope  (create new SA)
    4  REJECTED         - identity rejected                      (create new SA)
    5  API_SECRET_DISABLED
    6  NETWORK          - could not reach Mixpanel

Never prints secret values. stdlib only. The HTTP layer is injectable
(`probe(credential, http=...)`) so the contract test runs fully offline.
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET_PY = REPO_ROOT / "team" / "scripts" / "secret.py"

EXPORT_URL = "https://data.mixpanel.com/api/2.0/export"
NAMES_URL = "https://mixpanel.com/api/query/events/names"

# (status:int, body:str) for a GET to url with the given Authorization header.
Http = Callable[[str, dict], "tuple[int, str]"]


def read_credential(secret_name: str = "mixpanel") -> Optional[dict]:
    """Return the stored entry as a dict, or None when it is not present."""
    try:
        out = subprocess.run(
            [sys.executable, str(SECRET_PY), "get", secret_name],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    try:
        data = json.loads(out.stdout or "{}")
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _basic(username: str, secret: str) -> str:
    return "Basic " + base64.b64encode(f"{username}:{secret}".encode()).decode()


def urllib_http(url: str, headers: dict) -> "tuple[int, str]":
    """Default HTTP layer: real urllib GET, returning (status, body)."""
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read(2048).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(2048).decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        raise ConnectionError(type(e).__name__)


def classify(body: str, status: int) -> str:
    """Map an HTTP status + body to one verdict token."""
    low = (body or "").lower()
    if "service-accounts-ingestion-only" in low:
        return "INGESTION_ONLY"
    if "api secret authentication is disabled" in low:
        return "API_SECRET_DISABLED"
    if "invalid service account credentials" in low or "unable to authenticate" in low:
        return "REJECTED"
    if 200 <= status < 300:
        return "OK"
    return "REJECTED"


def probe(credential: Optional[dict], http: Http = urllib_http,
          from_date: str = "2026-12-01", to_date: str = "2026-12-01") -> dict:
    """Probe the credential and return a structured verdict.

    Tries the `secret` field first (the live service-account secret), then the
    legacy `env_MIXPANEL_API_SECRET` field only if the first is empty.
    """
    if not credential:
        return {"verdict": "MISSING", "detail": "no `mixpanel` entry in the secret store"}
    username = str(credential.get("username") or "")
    secret = str(credential.get("secret") or credential.get("env_MIXPANEL_API_SECRET") or "")
    project_id = str(credential.get("project_id") or "")
    if not username or not secret:
        return {"verdict": "MISSING", "detail": "credential present but username/secret empty"}
    if not project_id:
        return {"verdict": "MISSING", "detail": "credential present but project_id empty"}

    auth = _basic(username, secret)
    common = {"verdict_detail_project_id": project_id}

    # 1) The Query API gives the most specific reason (the 403 body names the scope).
    query = NAMES_URL + "?" + urllib.parse.urlencode({"project_id": project_id})
    try:
        q_status, q_body = http(query, {"Authorization": auth, "Accept": "application/json"})
    except ConnectionError as e:
        return {"verdict": "NETWORK", "detail": f"query endpoint unreachable ({e})", **common}
    q_verdict = classify(q_body, q_status)
    if q_verdict != "OK":
        return {"verdict": q_verdict, "http": q_status,
                "endpoint": "query/events/names", "detail": q_body[:300], **common}

    # 2) Confirm the raw export actually returns events.
    export = EXPORT_URL + "?" + urllib.parse.urlencode({
        "project_id": project_id, "from_date": from_date, "to_date": to_date,
        "event": json.dumps(["app_opened"]), "limit": 1,
    })
    try:
        e_status, e_body = http(export, {"Authorization": auth})
    except ConnectionError as e:
        return {"verdict": "NETWORK", "detail": f"export endpoint unreachable ({e})", **common}
    e_verdict = classify(e_body, e_status)
    if e_verdict != "OK":
        return {"verdict": e_verdict, "http": e_status,
                "endpoint": "export", "detail": e_body[:300], **common}
    return {"verdict": "OK", "http": e_status, "endpoint": "export",
            "detail": "export returned data", **common}


EXIT = {"OK": 0, "MISSING": 2, "INGESTION_ONLY": 3, "REJECTED": 4,
        "API_SECRET_DISABLED": 5, "NETWORK": 6}

ACTION = {
    "OK": "read works; nothing to do",
    "MISSING": "store the credential: secret.py put mixpanel <file>",
    "INGESTION_ONLY": ("stored identity is valid but ingestion-only. Mixpanel's "
                       "2026-12-01 incident stripped query/export from pre-existing "
                       "service accounts and will not restore them. Create a NEW "
                       "service account (Owner/Admin in the Mixpanel web UI), grant "
                       "the Anicca project a read/Analyst role, then "
                       "secret.py set mixpanel secret - and secret.py set mixpanel username -"),
    "REJECTED": ("stored secret is rejected. Create a NEW service account in the "
                 "Mixpanel web UI and replace username+secret via secret.py set"),
    "API_SECRET_DISABLED": ("legacy API-secret auth is disabled; create a service "
                            "account and use it instead"),
    "NETWORK": "could not reach Mixpanel; retry on a healthy network",
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--from-date", default="2026-12-01")
    ap.add_argument("--to-date", default="2026-12-01")
    args = ap.parse_args(argv)

    cred = read_credential()
    result = probe(cred, from_date=args.from_date, to_date=args.to_date)
    result["action"] = ACTION[result["verdict"]]
    rc = EXIT[result["verdict"]]
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"RESULT verdict={result['verdict']} rc={rc}")
        if result.get("http") is not None:
            print(f"  http={result['http']} endpoint={result.get('endpoint')}")
        print(f"  detail={result.get('detail')}")
        print(f"  action={result['action']}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
