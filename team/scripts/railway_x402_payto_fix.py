#!/usr/bin/env python3
"""Restore the x402 payTo on the Railway service to the canonical address.

Incident: INC-2026-12-12-X402-RAILWAY-WALLET-SWITCH. The live Railway service
`x402-agents` advertises payTo `0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f` on all
9 routes. That address exists in no commit and no team wallet. The repo canonical,
key-held address is `0x6664FAD04618fe330079557CB0Bfb744276FE18A`.

Root cause: Railway reads the payout from the service env var `X402_WALLET_ADDRESS`
(not from any commit), so `git log` cannot show the change. This script reads the
current value through the Railway GraphQL API and, with --apply, sets it back to the
canonical address and redeploys.

Rail safety: the token is a project token for the `Anicca` project (read through
`secret.py get anicca-railway-api`, never printed). Live verification of the Railway
GraphQL endpoint needs a browser User-Agent because Cloudflare returns 403 error 1010
for a non-browser UA.

Modes:
  --check   (default) read-only: print the current X402_WALLET_ADDRESS and whether it
            matches the canonical address. No mutation.
  --apply   set X402_WALLET_ADDRESS to the canonical address, redeploy, re-read, verify.
  --down    delete the Railway service (Workers is canonical; revenue impact ~0). Needs --yes.
  --dry-run with --apply/--down: print the exact GraphQL payload, send no mutation.

Exit: 0 canonical/restored, 1 drift detected or fix failed, 2 token/unreachable error.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

from x402_payto_drift_check import CANONICAL_PAYTO

GQL_URL = "https://backboard.railway.com/graphql/v2"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PROJECT_NAME = "Anicca"
SERVICE_NAME = "x402-agents"
ENVIRONMENT_NAME = "production"
VAR_NAME = "X402_WALLET_ADDRESS"

# The 9 routes are a subject set; the acceptance is the drift check.
HERE = __file__.rsplit("/", 1)[0]


def load_token():
    try:
        tok = subprocess.check_output(
            [sys.executable, HERE + "/../scripts/secret.py", "get", "anicca-railway-api"],
            stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception as e:
        raise SystemExit("cannot read Railway token from secret.py: %s" % type(e).__name__)
    if not tok:
        raise SystemExit("Railway token is empty")
    return tok


def gql(token, query, variables=None, timeout=30):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(
        GQL_URL, data=body, method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "User-Agent": UA, "Accept": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]
    except Exception as e:
        return None, {"error": "%s: %s" % (type(e).__name__, e)}


def find_ids(token, transport=None):
    """Return (projectId, serviceId, environmentId) for Anicca/x402-agents/production."""
    transport = transport or (lambda q, v=None: gql(token, q, v))
    st, res = transport("query { projects { edges { node { id name } } } }")
    if not isinstance(res, dict) or not res.get("data"):
        raise SystemExit("projects query failed: %s" % str(res)[:200])
    pid = next((n["node"]["id"] for n in res["data"]["projects"]["edges"]
                if n["node"]["name"] == PROJECT_NAME), None)
    if not pid:
        raise SystemExit("project %s not found" % PROJECT_NAME)
    q = ("query($id:String!){ project(id:$id){ services{edges{node{id name}}} "
         "environments{edges{node{id name}}} } }")
    st, res = transport(q, {"id": pid})
    if not isinstance(res, dict) or not res.get("data", {}).get("project"):
        raise SystemExit("project detail failed: %s" % str(res)[:200])
    proj = res["data"]["project"]
    svc = next((n["node"]["id"] for n in proj["services"]["edges"]
                if n["node"]["name"] == SERVICE_NAME), None)
    env = next((n["node"]["id"] for n in proj["environments"]["edges"]
                if n["node"]["name"] == ENVIRONMENT_NAME), None)
    if not svc or not env:
        raise SystemExit("service %s / env %s not found" % (SERVICE_NAME, ENVIRONMENT_NAME))
    return pid, svc, env


def read_value(transport, pid, svc, env):
    q = ("query($p:String!,$e:String!,$s:String!){ "
         "variables(projectId:$p,environmentId:$e,serviceId:$s) }")
    st, res = transport(q, {"p": pid, "e": env, "s": svc})
    if not isinstance(res, dict) or not isinstance(res.get("data", {}).get("variables"), dict):
        raise SystemExit("variables query failed: %s" % str(res)[:200])
    return res["data"]["variables"].get(VAR_NAME)


def upsert_value(transport, pid, svc, env, value, skip_deploys=False):
    q = ("mutation($input:VariableUpsertInput!){ variableUpsert(input:$input) }")
    v = {"input": {"projectId": pid, "environmentId": env, "serviceId": svc,
                   "name": VAR_NAME, "value": value, "skipDeploys": skip_deploys}}
    return transport(q, v)


def redeploy(transport, svc, env):
    q = ("mutation($e:String!,$s:String!){ serviceInstanceRedeploy(environmentId:$e, serviceId:$s) }")
    return transport(q, {"e": env, "s": svc})


def delete_service(transport, svc, env):
    q = "mutation($id:String!,$e:String!){ serviceDelete(id:$id, environmentId:$e) }"
    return transport(q, {"id": svc, "e": env})


def main(argv=None):
    ap = argparse.ArgumentParser(description="Restore the Railway x402 payTo (see INC-2026-12-12)")
    ap.add_argument("--check", action="store_true", help="read-only (default)")
    ap.add_argument("--apply", action="store_true", help="restore X402_WALLET_ADDRESS + redeploy")
    ap.add_argument("--down", action="store_true", help="delete the Railway service (Workers is canonical)")
    ap.add_argument("--yes", action="store_true", help="required with --down")
    ap.add_argument("--dry-run", action="store_true", help="print the mutation, send nothing")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--expect", default=CANONICAL_PAYTO)
    args = ap.parse_args(argv)

    token = os.environ.get("RAILWAY_TOKEN") or load_token()  # never printed
    transport = lambda q, v=None: gql(token, q, v)

    pid, svc, env = find_ids(token, transport)
    current = read_value(transport, pid, svc, env)
    match = bool(current) and current.lower() == args.expect.lower()

    report = {"projectId": pid, "serviceId": svc, "environmentId": env,
              "var": VAR_NAME, "current": current, "canonical": args.expect,
              "match": match}

    if not (args.apply or args.down):
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            status = "OK" if match else "DRIFT"
            print("%-6s %s = %s" % (status, VAR_NAME, current))
            print("canonical = %s" % args.expect)
        return 0 if match else 1

    if args.down:
        if not args.yes:
            print("refusing --down without --yes", file=sys.stderr)
            return 2
        if args.dry_run:
            print(json.dumps({"would": "serviceDelete", "id": svc, "environmentId": env}, indent=2))
            return 0
        st, res = delete_service(transport, svc, env)
        report["delete"] = {"status": st, "result": res}
        print(json.dumps(report, indent=2) if args.json else "serviceDelete HTTP %s" % st)
        return 0 if st == 200 else 1

    # --apply
    if args.dry_run:
        print(json.dumps({"would": "variableUpsert", "input": {
            "projectId": pid, "environmentId": env, "serviceId": svc,
            "name": VAR_NAME, "value": args.expect}}, indent=2))
        return 0
    if match:
        print("already canonical (%s); no change" % args.expect)
        return 0
    st, res = upsert_value(transport, pid, svc, env, args.expect)
    report["upsert"] = {"status": st, "result": res}
    dec, rres = redeploy(transport, svc, env)
    report["redeploy"] = {"status": dec, "result": rres}
    after = read_value(transport, pid, svc, env)
    report["after"] = after
    ok = bool(after) and after.lower() == args.expect.lower()
    report["verified"] = ok
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("variableUpsert HTTP %s ; redeploy HTTP %s" % (st, dec))
        print("after %s = %s -> %s" % (VAR_NAME, after, "OK" if ok else "STILL DRIFT"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
