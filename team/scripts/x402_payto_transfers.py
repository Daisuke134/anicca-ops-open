#!/usr/bin/env python3
"""Enumerate Base USDC Transfer logs into one address (read-only, no writes, no spend).

Used to turn a payout-hijack balance ("0.01 USDC at 0xe461…") into the actual transfers —
(block, usdc, from, tx) — so the cash loss is a list with receipts, not a snapshot. Reuses the
chunked eth_getLogs scanner in team/agent-economy/x402_inflow_scan.py so the 50k-block chunking
and provider-limit splitting are shared, not re-invented.

Completeness argument: a watched address that holds no private key cannot send, so its current
balance equals the sum of all inbound transfers. If the scanned window sum equals the balance,
the window contains every transfer (nothing earlier was missed).

Usage:
  python3 team/scripts/x402_payto_transfers.py 0xe461... [--from BLOCK] [--json]

Exit codes: 0 transfers found, 2 none found, 3 RPC/scan failure. Never reads or prints a secret.
"""
import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_SCAN_PATH = os.path.join(os.path.dirname(HERE), "agent-economy", "x402_inflow_scan.py")
_spec = importlib.util.spec_from_file_location("x402_inflow_scan", _SCAN_PATH)
scanner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scanner)


def enumerate_transfers(address, start=None, rpc_fn=None):
    """Return {address, from_block, to_block, count, total_usdc, balance_usdc, transfers[]}."""
    rpc_fn = rpc_fn or scanner.rpc
    start = scanner.DEFAULT_START if start is None else start
    fin = int(rpc_fn("eth_getBlockByNumber", ["finalized", False])["number"], 16)
    rows = list(scanner.scan({address.lower(): ["enumerated"]}, start, fin, rpc_fn=rpc_fn))
    rows.sort(key=lambda r: (r["block"], r["log_index"]))
    try:
        balance = round(scanner.balance_of(address, rpc_fn=rpc_fn), 6)
    except Exception:
        balance = None
    return {
        "address": address,
        "from_block": start,
        "to_block": fin,
        "count": len(rows),
        "total_usdc": round(sum(r["usdc"] for r in rows), 6),
        "balance_usdc": balance,
        "transfers": [
            {"block": r["block"], "usdc": round(r["usdc"], 6), "from": r["from_"],
             "tx": r["tx"], "log_index": r["log_index"]}
            for r in rows
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Enumerate Base USDC transfers to an address (read-only)")
    ap.add_argument("address")
    ap.add_argument("--from", dest="start", type=int, default=None,
                    help="start block (default: scanner DEFAULT_START, before x402 went live)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    try:
        rep = enumerate_transfers(args.address, start=args.start)
    except Exception as e:
        print(f"RPC/scan failure: {e}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        for t in rep["transfers"]:
            print(f"{t['block']:>10}  {t['usdc']:>12.6f} USDC  from {t['from']}  "
                  f"tx {t['tx']}  log {t['log_index']}")
        total = rep["total_usdc"]
        bal = rep["balance_usdc"]
        note = ""
        if bal is not None:
            note = " (== window sum, so no earlier transfer was missed)" if abs(bal - total) < 1e-9 else \
                   f" (balance {bal:.6f} != window sum, scan window is incomplete)"
        print(f"RESULT address={rep['address']} count={rep['count']} "
              f"total_usdc={total:.6f} blocks={rep['from_block']}-{rep['to_block']}{note}")
    return 0 if rep["count"] else 2


if __name__ == "__main__":
    sys.exit(main())
