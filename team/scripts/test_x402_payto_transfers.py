"""Offline contract test for team/scripts/x402_payto_transfers.py.

Injects a fake JSON-RPC so the chunked log scan and total are proven with no network.
"""

import importlib.util
import pathlib

_MOD = pathlib.Path(__file__).with_name("x402_payto_transfers.py")
_spec = importlib.util.spec_from_file_location("x402_payto_transfers", _MOD)
xpt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(xpt)

ADDR = "0xe461413417e0d8b6b2a3afeb9b65e80002686d9f"
FROM = "0x1111111111111111111111111111111111111111"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _log(block, usdc_atomic, tx, log_index, frm=FROM, to=ADDR):
    return {
        "transactionHash": tx,
        "logIndex": hex(log_index),
        "blockNumber": hex(block),
        "topics": [TRANSFER, "0x" + "0" * 24 + frm[2:], "0x" + "0" * 24 + to[2:]],
        "data": hex(usdc_atomic),
    }


def _fake_rpc(logs, finalized=1000):
    def rpc(method, params):
        if method == "eth_getBlockByNumber":
            return {"number": hex(finalized)}
        if method == "eth_getLogs":
            lo = int(params[0]["fromBlock"], 16)
            hi = int(params[0]["toBlock"], 16)
            return [g for g in logs if lo <= int(g["blockNumber"], 16) <= hi]
        if method == "eth_call":  # balance_of
            return hex(sum(int(g["data"], 16) for g in logs))
        raise AssertionError(f"unexpected rpc {method}")

    return rpc


def test_enumerates_transfers_and_total():
    logs = [
        _log(999, 10_000, "0xaa", 1),   # 0.01 USDC
        _log(1000, 5_000, "0xbb", 0),   # 0.005 USDC
    ]
    rep = xpt.enumerate_transfers(ADDR, start=999, rpc_fn=_fake_rpc(logs))
    assert rep["count"] == 2
    assert rep["total_usdc"] == 0.015
    assert rep["balance_usdc"] == 0.015
    assert [t["tx"] for t in rep["transfers"]] == ["0xaa", "0xbb"]
    assert rep["transfers"][0]["from"] == FROM
    assert rep["transfers"][0]["block"] == 999


def test_empty_window_reports_zero_not_error():
    rep = xpt.enumerate_transfers(ADDR, start=999, rpc_fn=_fake_rpc([]))
    assert rep["count"] == 0 and rep["total_usdc"] == 0.0


def test_sorted_by_block_then_log_index():
    logs = [
        _log(1000, 1, "0xlate", 0),
        _log(999, 2, "0xearly-b", 3),
        _log(999, 4, "0xearly-a", 1),
    ]
    rep = xpt.enumerate_transfers(ADDR, start=999, rpc_fn=_fake_rpc(logs))
    assert [t["tx"] for t in rep["transfers"]] == ["0xearly-a", "0xearly-b", "0xlate"]
