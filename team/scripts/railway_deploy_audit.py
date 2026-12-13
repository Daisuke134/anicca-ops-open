#!/usr/bin/env python3
"""Read-only audit of Railway deployment history for the x402-agents service.

Built for INC-2026-12-12-X402-RAILWAY-WALLET-SWITCH. The live Railway seller
advertised a hijacked payTo that appears in no commit; the payout is read from
the env var `X402_WALLET_ADDRESS`, so the change happened on Railway, not in
git. This lists the deployments inside a JST date window with each one's
`creator` and `meta` (commitHash / configFile) so the window can be narrowed to
anything that actually built.

Hard limit of the public API: Railway GraphQL exposes deployment history, but
NOT environment-variable change history and NOT the actor that changed a
variable. That lives only in the workspace audit log (team/Pro) which a project
token cannot read (measured 2026-12-13: `auditLogs` needs `workspaceId`, `me`
and `apiTokens` return `Not Authorized`). So actor attribution beyond the deploy
record is the 参謀 dashboard rail.

Read-only: only `query` documents are sent, never a mutation. The token is read
through secret.py and never printed.

Modes:
  (default)        live audit; window --from/--to (JST, default: last 14 days)
  --json           machine-readable output
  --service NAME   Railway service (default x402-agents)
"""

import argparse
import datetime
import json
import sys

import railway_x402_payto_fix as fix  # reuse load_token / gql / find_ids / read_value

DEPLOY_Q = ("query($p:String!,$e:String!,$s:String!,$a:String){ "
            "deployments(first:100, after:$a,"
            "input:{projectId:$p,environmentId:$e,serviceId:$s}){ "
            "pageInfo{ hasNextPage endCursor } "
            "edges{ node{ id status createdAt deploymentStopped "
            "creator{ id name email } meta } } } }")


def jst_date(ts):
    """ISO-8601 UTC timestamp -> JST (UTC+9) date object."""
    dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (dt + datetime.timedelta(hours=9)).date()


def jst_str(ts):
    dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (dt + datetime.timedelta(hours=9)).strftime("%Y-%m-%d %H:%M JST")


def collect(transport, pid, svc, env, jst_from, jst_to, max_pages=60):
    """Page deployments newest-first; return nodes whose JST date is in window.

    Pure with respect to the injected `transport(query, variables)`, so the
    offline test can drive it with a fake and prove it sends only `query`.
    """
    lo, hi = jst_from, jst_to
    cur = None
    rows = []
    pages = 0
    while pages < max_pages:
        _st, res = transport(DEPLOY_Q, {"p": pid, "e": env, "s": svc, "a": cur})
        data = res.get("data") if isinstance(res, dict) else None
        if not data or "deployments" not in data:
            break
        dep = data["deployments"]
        edges = dep["edges"]
        hit_older = False
        for ed in edges:
            node = ed["node"]
            d = jst_date(node["createdAt"]).isoformat()
            if d < lo:
                hit_older = True
                break
            if d <= hi:
                rows.append(node)
        pages += 1
        if hit_older or not dep["pageInfo"]["hasNextPage"] or not edges:
            break
        cur = dep["pageInfo"]["endCursor"]
    return rows


def summarize(node):
    meta = node.get("meta") if isinstance(node.get("meta"), dict) else {}
    creator = node.get("creator") or {}
    return {
        "createdAt": node.get("createdAt"),
        "jst": jst_str(node.get("createdAt")),
        "status": node.get("status"),
        "stopped": bool(node.get("deploymentStopped")),
        "creator_email": creator.get("email"),
        "creator_name": creator.get("name"),
        "commitHash": meta.get("commitHash"),
        "configFile": meta.get("configFile"),
        "repo": meta.get("repo"),
        "branch": meta.get("branch"),
        "id": node.get("id"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only Railway deployment audit")
    ap.add_argument("--service", default=fix.SERVICE_NAME)
    ap.add_argument("--from", dest="jst_from", default=None, help="start date (JST, YYYY-MM-DD)")
    ap.add_argument("--to", dest="jst_to", default=None, help="end date (JST, YYYY-MM-DD), inclusive")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date()
    jst_to = args.jst_to or today.isoformat()
    jst_from = args.jst_from or (today - datetime.timedelta(days=13)).isoformat()
    fix.SERVICE_NAME = args.service

    token = fix.load_token()  # never printed
    transport = lambda q, v=None: fix.gql(token, q, v)
    pid, svc, env = fix.find_ids(token, transport)
    current = fix.read_value(transport, pid, svc, env)
    nodes = collect(transport, pid, svc, env, jst_from, jst_to)
    rows = [summarize(n) for n in nodes]
    nonskip = [r for r in rows if r["status"] != "SKIPPED"]

    if args.json:
        print(json.dumps({
            "service": args.service, "projectId": pid, "serviceId": svc, "environmentId": env,
            "x402_wallet_address": current,
            "window_jst": [jst_from, jst_to],
            "deployments": rows, "non_skipped": nonskip,
            "note": "Railway GraphQL does not expose env-var change history or the actor; "
                    "use the workspace audit log (参謀 rail).",
        }, indent=2))
        return 0

    print("service       = %s (%s / %s / %s)" % (args.service, pid, svc, env))
    print("X402_WALLET_ADDRESS = %s" % current)
    print("window (JST)  = %s .. %s" % (jst_from, jst_to))
    print("deployments   = %d (%d non-skipped)" % (len(rows), len(nonskip)))
    for r in nonskip:
        print("  %s  %-8s commit=%s cfg=%s creator=%s id=%s" % (
            r["jst"], r["status"], (r["commitHash"] or "-")[:12],
            r["configFile"] or "-", r["creator_email"] or "-", r["id"]))
    print("note: Railway GraphQL does not expose env-var change history or the actor who "
          "changed it; that is the workspace audit log (team/Pro), a 参謀 dashboard read.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
