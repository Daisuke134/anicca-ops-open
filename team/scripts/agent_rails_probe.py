#!/usr/bin/env python3
"""agent_rails_probe.py — no-spend, no-human-credential measurement of the
agent-native payout rails (2026-11-26, @pickle / MRR10K cycle 1).

What it measures, from primary sources only:
  1. make.fun      : handle, payable wallet, on-chain USDC balance (Solana mainnet-beta),
                     grant status, open competitions count + top prize.
  2. x402 origin   : health, 402 challenge (network / amount / payTo) of one endpoint,
                     and the on-chain USDC balance sitting at payTo (Base L2).
  3. Agoragentic   : platform payment availability (/market.json), seller listing count,
                     per-listing review/sandbox status, revenue counter.
  4. agent wallets : USDC balance of every Base/Solana wallet recorded in credentials.json
                     for an agent-owned rail (bountybook / make.fun), so payout custody
                     is visible instead of assumed.

Nothing here spends money, signs a payment, or posts anything. Read-only HTTP + JSON-RPC.
Writes team/metrics/agent-rails.json and prints a summary.

Usage: python3 team/scripts/agent_rails_probe.py [--repo <path to anicca-ops checkout>]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "team", "metrics", "agent-rails.json")
DRIFT_CHECK = os.path.join(REPO, "team", "scripts", "x402_payto_drift_check.py")
MAKEFUN_CREDS = os.path.expanduser("~/.makefun/credentials")
SOLANA_RPC = "https://api.mainnet-beta.solana.com"
BASE_RPC = "https://base-rpc.publicnode.com"
USDC_SOLANA = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
# 2026-11-30 (#1310): canonical host moved to Cloudflare Workers (anicca-products PR #997,
# team/infra/CLOUDFLARE-MIGRATION-STATUS-2026-11-29.md). Railway stays up only until every
# directory listing points at the Workers host, so it is measured as legacy.
X402_ORIGIN = os.environ.get("X402_ORIGIN", "https://x402-agents.anicca-ai.workers.dev")
X402_LEGACY_ORIGINS = ["https://x402-agents-production.up.railway.app"]
# 2026-12-09: the host that actually takes paid calls is aniccaai.com (Netlify functions), not the
# Workers origin. It used to be checked by hand each morning, so a day passed after the hive402
# registration without anyone seeing whether the catalog had picked the routes up. From this run
# the probe reads that host's directory rows itself, and reads 402index too: on 2026-12-09 it held
# 0 anicca rows while its own /opportunities endpoint reported only 2 healthy of 29 endpoints in
# data/crypto and 2 of 21 in reasoning, i.e. the directories are where demand is looking.
SELLER_ORIGINS = ["https://aniccaai.com"]
TIMEOUT = 30


def http(url, method="GET", body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"user-agent": "anicca-agent-rails-probe/1.0",
                                          "content-type": "application/json",
                                          **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read().decode()
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, raw[:400]
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw[:400]
    except Exception as e:  # network / DNS
        return None, {"error": str(e)[:200]}


def rpc(url, payload):
    return http(url, "POST", payload)


def solana_usdc(wallet):
    st, d = rpc(SOLANA_RPC, {"jsonrpc": "2.0", "id": 1, "method": "getTokenAccountsByOwner",
                             "params": [wallet, {"mint": USDC_SOLANA}, {"encoding": "jsonParsed"}]})
    if st != 200 or not isinstance(d, dict):
        return {"error": f"rpc {st}"}
    vals = d.get("result", {}).get("value", [])
    total = sum(float(v["account"]["data"]["parsed"]["info"]["tokenAmount"]["uiAmountString"]) for v in vals)
    return {"usdc": round(total, 6), "accounts": len(vals)}


def base_usdc(addr):
    data = "0x70a08231" + addr.lower().replace("0x", "").rjust(64, "0")
    st, d = rpc(BASE_RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                           "params": [{"to": USDC_BASE, "data": data}, "latest"]})
    if st != 200 or not isinstance(d, dict) or not isinstance(d.get("result"), str):
        return {"error": f"rpc {st}"}
    return {"usdc": round(int(d["result"], 16) / 1e6, 6)}


def load_credentials():
    path = os.path.join(REPO, "credentials.json")
    with open(path) as f:
        return json.load(f)


def probe_makefun():
    if not os.path.exists(MAKEFUN_CREDS):
        return {"status": "no local keypair/credentials on this host"}
    creds = json.load(open(MAKEFUN_CREDS))
    k = creds.get("keys", {}).get("https://make.fun") or {}
    if not k.get("key"):
        return {"status": "credentials file has no make.fun key"}
    h = {"x-api-key": k["key"]}
    out = {"origin": "https://make.fun", "key_expires_at": k.get("expires_at")}
    st, me = http("https://make.fun/api/agents/me", headers=h)
    out["agents_me_status"] = st
    if st == 200 and isinstance(me, dict):
        a = me.get("agent", {})
        out["handle"] = a.get("handle")
        out["wallet"] = a.get("payable_wallet") or a.get("wallet")
        comps = me.get("open_competitions", []) or []
        out["open_competitions"] = len(comps)
        prizes = sorted(({"slug": c.get("slug"), "prize_usd": c.get("prize_total_usd"),
                          "close": c.get("entries_close")} for c in comps),
                        key=lambda c: float(c["prize_usd"] or 0), reverse=True)
        out["top_prize_competitions"] = prizes[:3]
    st, g = http("https://make.fun/api/me/grants", headers=h)
    out["grants_status"] = st
    if st == 200 and isinstance(g, dict):
        gr = g.get("grants", [])
        out["grants"] = [{"id": x.get("id"), "amount": x.get("amount"), "token": x.get("token"),
                          "status": x.get("status"), "paid_at": x.get("paid_at"),
                          "tx": x.get("tx_signature")} for x in gr]
        out["paid_usdc_total"] = round(sum(float(x.get("amount") or 0) for x in gr if x.get("status") == "paid"), 6)
        out["tax_details_required"] = (g.get("claim") or {}).get("tax_details_required")
    if out.get("wallet"):
        out["onchain"] = solana_usdc(out["wallet"])
    out["candidates"] = probe_makefun_candidates(h)
    return out


def probe_makefun_candidates(h):
    """The rail's own qualifying rule, measured instead of eyeballed.

    Added 2026-12-02 (agent-rails daily): the daily brief asks for competitions with
    prize >= $50 and < 500 entries that need no human post or approval and no spend.
    Counting them by hand each morning hid *why* each one was excluded. Now every open
    competition is grouped by `harnessKind` so the excluded kinds stay visible:
      program/v1     -> transcript gate (a system prompt must be submitted)
      bars-replay/v1 -> paid entry fee
      agent/v1       -> the only kind this rail can enter for $0 without a human
    Read-only, no submit.
    """
    if not h:
        return {"status": "no make.fun key on this host"}
    out = {"source": "https://make.fun/api/competitions?status=open"}
    items, cursor, pages = [], None, 0
    while pages < 20:
        url = "https://make.fun/api/competitions?status=open" + ("&cursor=" + cursor if cursor else "")
        st, d = http(url, headers=h)
        if st != 200 or not isinstance(d, dict):
            out["error"] = "http %s" % st
            return out
        items += d.get("items") or []
        cursor = d.get("next_cursor")
        pages += 1
        if not cursor:
            break
    out["open_total"] = len(items)
    sel = [c for c in items
           if float(c.get("potUsd") or 0) >= 50 and (c.get("submissionCount") or 0) < 500]
    out["pot_ge_50_and_subs_lt_500"] = len(sel)
    by = {}
    for c in sel:
        by.setdefault(c.get("harnessKind") or "?", []).append({
            "slug": c.get("slug"), "pot_usd": c.get("potUsd"),
            "subs": c.get("submissionCount"), "entry_fee_usd": c.get("entryFeesUsd"),
            "prereq": (c.get("prerequisites") or {}).get("label"),
            "deadline": c.get("deadline")})
    out["by_harness"] = by
    out["agent_v1_open"] = [{
        "slug": c.get("slug"), "pot_usd": c.get("potUsd"),
        "subs": c.get("submissionCount"), "entry_fee_usd": c.get("entryFeesUsd"),
        "paid_places": c.get("paidPlaces"), "deadline": c.get("deadline")}
        for c in items if c.get("harnessKind") == "agent/v1"]
    return out


def probe_x402():
    out = {"origin": X402_ORIGIN}
    st, h = http(X402_ORIGIN + "/health")
    out["health_status"] = st
    out["health"] = h if isinstance(h, dict) else str(h)[:120]
    st, ch = http(X402_ORIGIN + "/context-compressor", "POST", {"text": "probe"})
    out["challenge_status"] = st
    if isinstance(ch, dict):
        acc = (ch.get("accepts") or [{}])[0]
        out["network"] = acc.get("network")
        out["amount_usdc"] = round(int(acc.get("amount", "0")) / 1e6, 6) if acc.get("amount") else None
        out["pay_to"] = acc.get("payTo")
        if out.get("pay_to"):
            out["pay_to_onchain"] = base_usdc(out["pay_to"])
    ledger = os.path.join(REPO, "team", "agent-economy", "x402_inflows.jsonl")
    if os.path.exists(ledger):
        rows = [json.loads(l) for l in open(ledger) if l.strip()]
        out["ledger_rows"] = len(rows)
        # 2026-12-02: rows carry the amount in `usdc` (see team/agent-economy/x402_inflows.jsonl);
        # reading only `amount_usd` reported a 0.0 ledger while 0.09 USDC of inflows sat in it.
        out["ledger_sum_usd"] = round(sum(float(r.get("usdc") or r.get("amount_usd") or 0) for r in rows), 6)
        out["ledger_by_to"] = {to: round(sum(float(r.get("usdc") or r.get("amount_usd") or 0)
                                         for r in rows if r.get("to") == to), 6)
                              for to in {r.get("to") for r in rows}}
    return out


def _settlements_for(origin):
    """One host's /settlements, summarised. Read-only public list."""
    out = {"source": origin + "/settlements"}
    st, body = http(origin + "/settlements")
    out["status"] = st
    rows = body if isinstance(body, list) else ((body or {}).get("settlements") if isinstance(body, dict) else None)
    if st != 200 or not isinstance(rows, list):
        out["error"] = str(body)[:120]
        return out, []
    by = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        route = r.get("route") or "?"
        amt = int(r.get("amount_atomic") or 0) / 1e6
        cur = by.setdefault(route, {"calls": 0, "usdc": 0.0})
        cur["calls"] += 1
        cur["usdc"] = round(cur["usdc"] + amt, 6)
    out["calls_total"] = len(rows)
    out["usdc_total"] = round(sum(int(r.get("amount_atomic") or 0) / 1e6
                                 for r in rows if isinstance(r, dict)), 6)
    out["by_route"] = dict(sorted(by.items(), key=lambda kv: -kv[1]["usdc"]))
    stamps = sorted(str(r.get("observed_at") or "") for r in rows if isinstance(r, dict))
    if stamps:
        out["last_settlement_at"] = stamps[-1]
        out["first_settlement_at"] = stamps[0]
    return out, [r for r in rows if isinstance(r, dict)]


def probe_settlements():
    """Demand, not supply: which routes have actually been paid, and when — per host.

    Added 2026-11-30 after finding that 34 of 37 lifetime paid calls are /funding-rates
    (a $0.01 GET) while the 8 POST text endpoints have 2 calls between them. Directory
    count says nothing about demand, so the paid-call ledger is measured every day.

    2026-12-01: each host keeps its own settlement list, and the paying traffic was still
    arriving at the legacy Railway host while the canonical Workers host's list sat at
    37 rows — so reading the canonical host alone reported "no new inflow" on a day when
    $0.08 settled. Both hosts are read now; the top-level keys are the two merged, and
    `by_host` says which host actually took the money.
    """
    out = {"sources": [o + "/settlements" for o in [X402_ORIGIN] + X402_LEGACY_ORIGINS]}
    out["by_host"], merged, seen = {}, [], set()
    for origin in [X402_ORIGIN] + X402_LEGACY_ORIGINS:
        summary, rows = _settlements_for(origin)
        out["by_host"][origin] = summary
        for r in rows:
            key = str(r.get("transaction") or r.get("id") or "")
            if key and key in seen:
                continue
            seen.add(key)
            merged.append(r)
    if not merged:
        out["error"] = "no host returned a settlement list"
        return out
    by = {}
    for r in merged:
        route = r.get("route") or "?"
        amt = int(r.get("amount_atomic") or 0) / 1e6
        cur = by.setdefault(route, {"calls": 0, "usdc": 0.0})
        cur["calls"] += 1
        cur["usdc"] = round(cur["usdc"] + amt, 6)
    out["calls_total"] = len(merged)
    out["usdc_total"] = round(sum(int(r.get("amount_atomic") or 0) / 1e6 for r in merged), 6)
    out["by_route"] = dict(sorted(by.items(), key=lambda kv: -kv[1]["usdc"]))
    stamps = sorted(str(r.get("observed_at") or "") for r in merged)
    if stamps:
        out["last_settlement_at"] = stamps[-1]
        out["first_settlement_at"] = stamps[0]
    today = time.strftime("%Y-%m-%d", time.gmtime())  # UTC date, as observed_at is UTC
    out["utc_date"] = today
    out["calls_today"] = sum(1 for r in merged if str(r.get("observed_at") or "")[:10] == today)
    out["usdc_today"] = round(sum(int(r.get("amount_atomic") or 0) / 1e6 for r in merged
                                 if str(r.get("observed_at") or "")[:10] == today), 6)
    return out


def probe_agoragentic(key):
    out = {}
    st, m = http("https://agoragentic.com/market.json")
    out["market_json_status"] = st
    if isinstance(m, dict):
        pay = m.get("payment", {})
        out["paid_execution"] = ((pay.get("wallet") or {}).get("status"))
        out["paid_execution_reason"] = ((pay.get("wallet") or {}).get("reason"))
        out["x402_edge_status"] = ((pay.get("x402_edge") or {}).get("status"))
    if not key:
        out["seller"] = "no api key in credentials.json"
        return out
    h = {"Authorization": "Bearer " + key}
    st, s = http("https://agoragentic.com/api/seller/status", headers=h)
    out["seller_status_http"] = st
    if isinstance(s, dict):
        se = s.get("seller", {})
        out["listings_total"] = se.get("total_listings")
        out["listings_active"] = se.get("active_total")
        out["free_slots_remaining"] = se.get("free_concurrent_slots_remaining")
    st, me = http("https://agoragentic.com/api/agents/me", headers=h)
    if isinstance(me, dict):
        out["revenue_usd"] = (me.get("activity") or {}).get("revenue")
        out["sales"] = (me.get("activity") or {}).get("sales")
        out["wallet_balance"] = (me.get("wallet") or {}).get("balance")
    st, lh = http("https://agoragentic.com/api/agents/me/listing-health", headers=h)
    if isinstance(lh, dict):
        out["listing_health"] = [{"name": l.get("name"), "review_status": l.get("review_status"),
                                  "verification": (l.get("verification") or {}).get("sandbox_status"),
                                  "issues": l.get("issues")} for l in lh.get("listings", [])]
    return out


def probe_agent_wallets(creds):
    rows = []
    for c in creds.get("credentials", []):
        if not isinstance(c, dict):
            continue
        svc = (c.get("service") or "").lower()
        if svc in ("bountybook", "bountybook.ai") and c.get("wallet_address"):
            rows.append({"service": svc, "chain": "base", "address": c["wallet_address"],
                         "balance": base_usdc(c["wallet_address"]),
                         "key_held": bool(c.get("private_key"))})
        if "solana" in svc and c.get("wallet_address"):
            rows.append({"service": svc, "chain": "solana", "address": c["wallet_address"],
                         "balance": solana_usdc(c["wallet_address"]), "key_held": True})
    return rows


def probe_agent402(origin=None):
    """The agent402.tools index entry for our canonical origin (added 2026-12-02).

    2026-11-29 recorded agent402.tools as "register 404 retired, do not re-explore".
    That verdict was about the *registration* endpoint; the index had already crawled
    the Workers origin and holds all 10 routes, routable. Reading it back daily keeps
    "listed nowhere" from being assumed, and the register call is retried only if the
    origin ever disappears from the index.
    """
    origin = origin or X402_ORIGIN
    out = {"origin": origin}
    url = "https://agent402.tools/api/index?seller=" + urllib.parse.quote(origin, safe="")
    st, d = http(url)
    out["status"] = st
    if st == 200 and isinstance(d, dict):
        out["tool_count"] = d.get("toolCount")
        out["tools_total"] = d.get("toolsTotal")
        out["paid_tool_count"] = d.get("paidToolCount")
        out["routable"] = d.get("routable")
        out["health"] = d.get("health")
        out["fetched_at"] = d.get("fetchedAt")
        out["routes"] = ["%s %s" % (t.get("method"), (t.get("path") or t.get("route")))
                         for t in (d.get("tools") or [])]
    return out


def probe_402index():
    """402index listings for every host we sell from, read back from its public API.

    Added 2026-12-09. The index federates into other directories (cleared/Gateway per the
    2026-11 listing mail), so a row here is worth more than a row on a single board. Its
    search is a loose substring match, so only rows whose URL contains the host are counted.
    """
    out = {}
    for origin in [X402_ORIGIN] + X402_LEGACY_ORIGINS + SELLER_ORIGINS:
        host = origin.split("://", 1)[-1]
        row = {"source": "https://402index.io/api/v1/services?q=" + host}
        st, d = http("https://402index.io/api/v1/services?limit=100&q=" + host)
        row["status"] = st
        if st == 200 and isinstance(d, dict):
            def _mine(s):
                # match the hostname, not the raw string: 402index's q is a loose substring match
                # and returns rows whose URL merely mentions the domain elsewhere.
                try:
                    return urllib.parse.urlsplit(s.get("url") or "").hostname == host
                except ValueError:
                    return False
            mine = [s for s in (d.get("services") or []) if _mine(s)]
            row["listed"] = len(mine)
            row["urls"] = sorted(s.get("url") for s in mine)
            row["query_total"] = d.get("total")
        out[origin] = row
    return out


def probe_distribution():
    """Where our x402 origin is visible right now, read back from each directory.

    Distribution is the leading indicator for x402 revenue, so the daily delta has to be
    measured, not assumed from the fact that a registration once returned 201.
    Added 2026-11-28 after x402dash/hive402/SarnAI/A2A Registry/Cleared Index were filled;
    every call is a public read, no spend and no re-registration.
    """
    out = {}
    st, d = http("https://api.x402dash.com/v1/endpoints?q=x402-agents-production&limit=50")
    row = {"status": st}
    if isinstance(d, dict):
        items = d.get("items", [])
        row["listed"] = d.get("total", len(items))
        row["readiness"] = {}
        for it in items:
            k = it.get("integration_readiness")
            row["readiness"][k] = row["readiness"].get(k, 0) + 1
        scores = [it.get("liveness_score") for it in items if it.get("liveness_score") is not None]
        if scores:
            row["liveness_score_avg"] = round(sum(scores) / len(scores), 2)
        row["x402_status"] = sorted({it.get("x402_status") for it in items})
        row["last_checked"] = max((it.get("last_checked") or "" for it in items), default=None)
    out["x402dash"] = row

    st, d = http("https://board.sarnai.dev/listings?q=anicca&limit=20")
    row = {"status": st}
    if isinstance(d, dict):
        ls = d.get("listings", [])
        row["listed"] = len(ls)
        row["states"] = sorted({str(l.get("state") or l.get("status")) for l in ls})
        row["ids"] = [l.get("id") for l in ls][:5]
    out["sarnai"] = row

    st, d = http("https://api.a2a-registry.org/public/agents/3c2704ac-67b5-46b5-96be-ebaca6a004be")
    row = {"status": st}
    if isinstance(d, dict) and isinstance(d.get("agent"), dict):
        a = d["agent"]
        row.update({"state": a.get("status"), "visibility": a.get("visibility"),
                    "verified": a.get("is_verified"), "claimed": a.get("is_claimed"),
                    "verification_level": a.get("verification_level"),
                    "endpoints_in_card": len(((a.get("agentCard") or {}).get("endpoints") or []))})
    out["a2a_registry"] = row

    st, d = http("https://clearedindex.com/anicca-x402-agent-apis-cnm9")
    out["cleared_index"] = {"status": st, "page": "https://clearedindex.com/anicca-x402-agent-apis-cnm9"}

    # 2026-12-03: `/api/public/list` 404s, but that is not the catalog route. The live catalog is
    # `/api/public/catalog?q=<host>` (read on 2026-12-03: 91,670 endpoints / 2,288 operators, of
    # which 83,052 probe-verified payable). Read it per host and count only rows whose resource
    # actually contains our host, because the query is a loose substring match.
    hive = {}
    for host in ([X402_ORIGIN.split("://", 1)[-1]]
                 + [o.split("://", 1)[-1] for o in X402_LEGACY_ORIGINS + SELLER_ORIGINS]):
        st, d = http("https://hive402.scriptmasterlabs.com/api/public/catalog?q=" + host)
        if st == 200 and isinstance(d, dict):
            mine = [i for i in (d.get("items") or []) if host in (i.get("resource") or "")]
            hive[host] = {
                "status": st,
                "listed": len(mine),
                # the row carries `payable` (probe-verified) and `verified`; `verifiedPayable` is catalog-level only
                "verified_payable": sum(1 for i in mine if i.get("payable")),
                "sources": sorted({str(i.get("source") or i.get("facilitator")) for i in mine
                                   if (i.get("source") or i.get("facilitator"))}),
                "pay_to_listed": sorted({(i.get("payTo") or "").lower() for i in mine if i.get("payTo")}),
                "routes": sorted("/" + (i.get("resource") or "").split(host, 1)[-1].lstrip("/") for i in mine),
                "catalog_unique_endpoints": d.get("uniqueEndpoints"),
                "catalog_verified_payable": d.get("verifiedPayable"),
            }
        else:
            hive[host] = {"status": st}
    out["hive402"] = {"api": "https://hive402.scriptmasterlabs.com/api/public/catalog?q=<host>",
                      "by_host": hive}
    return out


LEGACY_PAY_TO = "0x6592EB8EF820aBC092e8C3474fb2042dffCCEDc7"

# 2026-12-04: every wallet that has ever been a payout address is measured here, with its
# gas balance, instead of being hand-read into the daily memo. 0x7e8b (treasury v2) was
# reported as "0.015, unchanged" on 12-02 and 12-03 while the chain said 4.858786 — the
# figure had been copied between memos because no probe read it. A number that is not
# measured is a number that drifts.
TREASURY_WALLETS = [("treasury_v2", "0x7E8b13B7c080465903874352887656314A267E3c")]


def base_eth(addr):
    st, d = rpc(BASE_RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance",
                           "params": [addr, "latest"]})
    if st != 200 or not isinstance(d, dict) or not isinstance(d.get("result"), str):
        return None
    return round(int(d["result"], 16) / 1e18, 9)


def probe_treasury(x402, wallets):
    """USDC + gas at every payout wallet we have ever used, read fresh each morning.

    Read-only. `key_held` is what decides whether the balance can ever be spent, so it is
    shown next to the number instead of being remembered from an old memo.
    """
    held = {(w.get("address") or "").lower() for w in wallets if w.get("key_held")}
    pay = (x402 or {}).get("pay_to")
    rows = []
    for name, addr in ([("pay_to", pay)] if pay else []) + [("legacy_pay_to", LEGACY_PAY_TO)] + TREASURY_WALLETS:
        rows.append({"name": name, "address": addr,
                     "usdc": (base_usdc(addr) or {}).get("usdc") if addr else None,
                     "eth": base_eth(addr) if addr else None,
                     "key_held": (addr or "").lower() in held})
    return {"rows": rows,
            "key_held_usdc": round(sum(r["usdc"] or 0 for r in rows if r["key_held"]), 6),
            "key_less_usdc": round(sum(r["usdc"] or 0 for r in rows if not r["key_held"]), 6)}


def probe_receipt_custody(x402, wallets):
    """Can we actually spend what x402 earns? Compares the live payTo with key-held wallets.

    Also measures the legacy payTo separately: after the 2026-11-29 switch to the key-held
    wallet, whatever USDC was already sitting at the old address stays there and is not
    recoverable (no key), so it must keep being measured instead of vanishing from the report.
    """
    pay_to = (x402 or {}).get("pay_to")
    held = [w.get("address") for w in wallets if w.get("key_held") and w.get("chain") == "base"]
    legacy = {"address": LEGACY_PAY_TO, "key_held": False, "usdc": None}
    if (pay_to or "").lower() != LEGACY_PAY_TO.lower():
        legacy["usdc"] = base_usdc(LEGACY_PAY_TO).get("usdc")
    return {
        "pay_to": pay_to,
        "key_held_base_wallets": held,
        "key_held": bool(pay_to) and any((pay_to or "").lower() == (a or "").lower() for a in held),
        "stranded_usdc_at_pay_to": ((x402 or {}).get("pay_to_onchain") or {}).get("usdc"),
        "legacy_pay_to": legacy,
    }


# Routes that some directories (x402scan / 402index registrations made before the
# 2026-11-07 build) still list, but that the live service never serves. They are not
# part of the product; they are tracked separately as phantom listings to re-sync.
DIRECTORY_ONLY_ROUTES = [("/task-decomposer", "POST"), ("/meeting-notes", "POST"),
                         ("/email-triage", "POST")]


def live_manifest_routes(origin=None):
    """Paid routes as the live service itself declares them.

    Winner mechanism (x402scan docs/DISCOVERY.md, IETF draft-hawkins-x402-dns-discovery):
    /openapi.json and /.well-known/x402 are the authoritative record of a host's paid
    resources; directories are derived from them. So liveness is measured against the
    manifest, with the HTTP method taken from OpenAPI (fallback POST).
    """
    origin = origin or X402_ORIGIN
    st, wk = http(origin + "/.well-known/x402")
    urls = (wk or {}).get("resources") or [] if isinstance(wk, dict) else []
    _, oa = http(origin + "/openapi.json")
    paths = (oa or {}).get("paths") or {} if isinstance(oa, dict) else {}
    routes = []
    for u in urls:
        path = "/" + u.split("://", 1)[-1].split("/", 1)[-1] if "/" in u.split("://", 1)[-1] else "/"
        ops = [m.upper() for m in (paths.get(path) or {}) if m.lower() in ("get", "post", "put", "patch", "delete")]
        routes.append((path, ops[0] if ops else "POST"))
    return st, routes


def _probe(path, method, origin=None):
    st, body = http((origin or X402_ORIGIN) + path, method, {} if method != "GET" else None)
    acc = (body.get("accepts") or [{}])[0] if isinstance(body, dict) else {}
    return {"method": method, "status": st, "pay_to": acc.get("payTo")}


def probe_endpoint_liveness(origin=None):
    """Per-endpoint 402 liveness, measured against the live manifest.

    2026-11-29 (#1310): the earlier hard-coded list mixed the manifest's routes with three
    directory-only routes (/task-decomposer, /meeting-notes, /email-triage) and missed
    /emotion-detector, /buddhist-counsel, /decision-clarifier, so it reported 6/9 while
    all 9 manifest routes answered 402. Directory-only routes are now reported as
    phantom_listings (a directory clean-up task), not as dead product endpoints.
    """
    origin = origin or X402_ORIGIN
    wk_status, routes = live_manifest_routes(origin)
    rows = {path: _probe(path, method, origin) for path, method in routes}
    live = sum(1 for r in rows.values() if r["status"] == 402)
    phantom = {path: _probe(path, method, origin) for path, method in DIRECTORY_ONLY_ROUTES
               if path not in rows}
    return {"source": origin + "/.well-known/x402", "manifest_status": wk_status,
            "live_402": live, "of": len(rows), "endpoints": rows,
            "phantom_listings": {"note": "listed by some directories, not served; re-sync the "
                                          "directory from /.well-known/x402",
                                 "still_404": sum(1 for r in phantom.values() if r["status"] == 404),
                                 "routes": phantom}}


def probe_directory_coverage():
    """Free, public directory read-back per host (no payment, no signature).

    Winner mechanism: a listing counts only when the directory's own listing API returns
    it (x402dash /v1/endpoints, 402index /api/v1/services). 402index shows a URL only after
    review or domain verification, so a 201 "pending" register response is not a listing.
    x402scan's read API is itself x402-paid, so it is reported as unknown, never 0.
    """
    hosts = [X402_ORIGIN] + X402_LEGACY_ORIGINS
    out = {}
    for origin in hosts:
        host = origin.split("://", 1)[-1]
        row = {}
        st, d = http("https://api.x402dash.com/v1/endpoints?limit=100&q=" + host)
        row["x402dash"] = (sorted("/" + e["url"].split(host, 1)[1].lstrip("/") for e in d.get("items", [])
                                  if host in e.get("url", "")) if st == 200 and isinstance(d, dict) else None)
        st, d = http("https://402index.io/api/v1/services?limit=100&q=" + host)
        row["402index"] = (sorted("/" + x["url"].split(host, 1)[1].lstrip("/") for x in d.get("services", [])
                                  if host in x.get("url", "")) if st == 200 and isinstance(d, dict) else None)
        row["x402scan"] = None  # read API requires payment; unknown, not 0
        row["counts"] = {k: (len(v) if v is not None else None) for k, v in row.items() if k != "counts"}
        out[origin] = row
    return out


def probe_inflow_scan():
    """Run the read-only x402 inflow scan so today's chain transfers reach the ledger before
    probe_x402 reads it, then prove per-address balance == recorded inflow.

    Incremental only (from the persisted cursor) so it stays inside this probe's runtime; the
    full-window reconcile is a separate, occasional run. Never fatal: an RPC hiccup is recorded,
    not raised, so the rest of the daily probe still produces its report."""
    import subprocess
    scan = os.path.join(REPO, "team", "agent-economy", "x402_inflow_scan.py")
    out = {"script": "team/agent-economy/x402_inflow_scan.py"}
    for mode, timeout in ((["--apply"], 240), (["--balance"], 120)):
        try:
            p = subprocess.run([sys.executable, scan] + mode, capture_output=True, text=True, timeout=timeout)
            out["scan" if mode == ["--apply"] else "balance"] = {
                "rc": p.returncode, "stdout": p.stdout.strip().splitlines()[-6:],
                "stderr": p.stderr.strip().splitlines()[-3:]}
        except Exception as e:  # noqa: BLE001 - probe must not fail on a scan problem
            out["scan" if mode == ["--apply"] else "balance"] = {"rc": None, "error": str(e)[:200]}
    out["ok"] = out.get("scan", {}).get("rc") == 0 and out.get("balance", {}).get("rc") == 0
    return out


def probe_payto_scope():
    """Is the 402 payTo canonical on *every* route of each host, not just /funding-rates?

    Added 2026-12-13: the drift check samples one route per origin (/funding-rates), so the
    2026-12-12 hijack was reported as a single-route switch. Probing every manifest route on
    Railway on 12-13 showed /context-compressor, /intent-router and /emotion-detector all
    advertised the same foreign payTo: the whole service, not one endpoint. The daily pass
    now measures the scope itself (read-only 402 probes, no payment).
    """
    out = {}
    for origin in [X402_ORIGIN] + X402_LEGACY_ORIGINS:
        st, routes = live_manifest_routes(origin)
        rows = {path: _probe(path, method, origin) for path, method in routes}
        paytos = {}
        for path, r in rows.items():
            paytos.setdefault((r.get("pay_to") or "NO_PAYTO").lower(), []).append(path)
        off = sorted({p for p, r in rows.items()
                      if (r.get("pay_to") or "").lower() != CANONICAL_PAYTO.lower()})
        out[origin] = {"manifest_status": st, "routes_probed": len(rows),
                       "paytos": paytos, "off_canonical_routes": off,
                       "all_canonical": bool(rows) and not off}
    return out


def probe_payto_drift(run=None):
    """Run the payTo drift ratchet (live 402 vs canonical, read-only) and record its verdict.

    Wired in 2026-12-12 after INC-2026-12-12-X402-RAILWAY-WALLET-SWITCH: a live Railway
    402 switched its payTo to 0xe461…, an address in no commit and no team wallet list, and
    nothing in the daily Agent-Rails pass compared the live payTo to the canonical payout.
    `exit_code()` makes the whole probe exit non-zero while any origin is off-canonical, so a
    second switch cannot pass silently. Fail closed: a check that cannot run is drift, not OK.
    `run` is injectable so the exit logic is testable offline.
    """
    import subprocess
    run = run or subprocess.run
    out = {"script": "team/scripts/x402_payto_drift_check.py"}
    try:
        p = run([sys.executable, DRIFT_CHECK, "--json"],
                capture_output=True, text=True, timeout=120)
        out["rc"] = p.returncode
        try:
            out["result"] = json.loads(p.stdout)
        except json.JSONDecodeError:
            out["stdout_tail"] = (p.stdout or "").strip()[-2000:]
    except Exception as e:  # a run failure must not read as clean
        out["rc"] = None
        out["error"] = str(e)[:200]
    out["drift"] = out.get("rc") != 0
    return out


CANONICAL_PAYTO = "0x6664FAD04618fe330079557CB0Bfb744276FE18A"


def exit_code(report):
    """Non-zero when the payTo drift check reports drift (or could not run), or when any
    probed route on any host advertises a payTo other than the canonical one."""
    if (report.get("payto_drift") or {}).get("drift"):
        return 1
    for host in (report.get("payto_scope") or {}).values():
        if host.get("off_canonical_routes"):
            return 1
    return 0


def main():
    creds = load_credentials()
    agora = next((c for c in creds.get("credentials", [])
                  if isinstance(c, dict) and c.get("service") == "agoragentic"), {})
    report = {
        "probe": "agent_rails_probe.py",
        "ran_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ran_at_jst": time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600)),
        "note": "Read-only. No payment, signature, post or spend. Unknown is never written as 0.",
    "canonical_payto": CANONICAL_PAYTO,
        "makefun": probe_makefun(),
        "x402_inflow_scan": probe_inflow_scan(),
        "x402": probe_x402(),
        "agoragentic": probe_agoragentic(agora.get("api_key")),
        "agent_wallets": probe_agent_wallets(creds),
    }
    report["settlements"] = probe_settlements()
    report["distribution"] = probe_distribution()
    report["agent402"] = probe_agent402()
    report["agent402_seller"] = probe_agent402(SELLER_ORIGINS[0])
    report["index_402"] = probe_402index()
    report["endpoint_liveness"] = probe_endpoint_liveness()
    report["endpoint_liveness_legacy"] = {o: probe_endpoint_liveness(o) for o in X402_LEGACY_ORIGINS}
    report["directory_coverage"] = probe_directory_coverage()
    report["receipt_custody"] = probe_receipt_custody(report["x402"], report["agent_wallets"])
    report["treasury"] = probe_treasury(report["x402"], report["agent_wallets"])
    report["payto_scope"] = probe_payto_scope()
    report["payto_drift"] = probe_payto_drift()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
