"""Offline contract tests for team/agent-economy/x402_inflow_scan.py (T1205-1105-X402-LIVE-PAYTO).

No network, no RPC, no secrets. Fakes the HTTP manifest/402 reads and the JSON-RPC calls so we
can prove, on synthetic data:
  * the configured payTo set is the UNION of canonical manifest + live 402 + persisted cursor;
  * every in-window USDC transfer to a configured payTo is recorded exactly once (dedupe by
    tx:logIndex) and re-scans are idempotent;
  * an existing ledger row with log_index=null is backfilled from chain, not duplicated;
  * the cursor never advances when the scan fails, and never re-scans a gap;
  * reconcile reports missing/duplicate rows and per-address chain-vs-ledger balance.

Run: python3 -m pytest team/scripts/test_x402_inflow_scan.py -q
"""
import importlib.util
import json
import os
import pathlib

import pytest

SCAN = pathlib.Path(__file__).resolve().parents[1] / 'agent-economy' / 'x402_inflow_scan.py'
USDC = '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'
A = '0x7e8b13b7c080465903874352887656314a267e3c'  # canonical payTo
B = '0x6664fad04618fe330079557cb0bfb744276fe18a'  # live workers payTo
C = '0x7de1d49ec3f71f6ff5b920ae15a67af7410c161c'  # naive-reflect live payTo


def load_scan():
    spec = importlib.util.spec_from_file_location('x402_inflow_scan', SCAN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def word(addr):
    return '0x' + '0' * 24 + addr[2:]


def log(tx, idx, block, frm, to, usdc):
    return {
        'transactionHash': tx,
        'logIndex': hex(idx),
        'blockNumber': hex(block),
        'topics': ['0xdd', word(frm), word(to)],
        'data': hex(int(round(usdc * 1e6))),
    }


class FakeHttp:
    """Routes canonical/workers manifests and per-resource 402 descriptors."""

    def __init__(self, canonical_items, manifests, live_402):
        self.canonical_items = canonical_items
        self.manifests = manifests      # origin -> {'resources': [...]}
        self.live_402 = live_402        # resource url -> 402 body dict
        self.calls = []

    def __call__(self, url, data=None, timeout=30):
        self.calls.append((url, data))
        if url == 'https://aniccaai.com/.well-known/x402':
            return {'items': self.canonical_items}
        for origin, m in self.manifests.items():
            if url == origin + '/.well-known/x402':
                return m
        if url in self.live_402:
            return self.live_402[url]
        raise AssertionError('unexpected fetch ' + url)


def accept(pay_to):
    return {'scheme': 'exact', 'network': 'eip155:8453', 'asset': USDC, 'payTo': pay_to}


def canonical_item(res, pay_to):
    return {'resource': res, 'accepts': [accept(pay_to)]}


def live402(res, pay_to):
    return {'x402Version': 2, 'resource': {'url': res}, 'accepts': [accept(pay_to)]}


class FakeRpc:
    def __init__(self, fin, logs):
        self.fin = fin
        self.logs = logs
        self.calls = []

    def __call__(self, method, params):
        self.calls.append((method, params))
        if method == 'eth_getBlockByNumber':
            return {'number': hex(self.fin)}
        if method == 'eth_chainId':
            return hex(8453)
        if method == 'eth_getLogs':
            f = int(params[0]['fromBlock'], 16)
            t = int(params[0]['toBlock'], 16)
            wanted = {p[-40:] for p in params[0]['topics'][2]}
            return [g for g in self.logs if f <= int(g['blockNumber'], 16) <= t
                    and g['topics'][2][-40:] in wanted]
        raise AssertionError('unexpected rpc ' + method)


@pytest.fixture()
def state(tmp_path, monkeypatch):
    monkeypatch.setenv('X402_STATE_DIR', str(tmp_path))
    monkeypatch.delenv('X402_FROM', raising=False)
    monkeypatch.delenv('X402_PAYTOS', raising=False)
    monkeypatch.delenv('X402_MAX_BLOCKS', raising=False)
    return tmp_path


def base_http():
    return FakeHttp(
        canonical_items=[
            canonical_item('https://aniccaai.com/.netlify/functions/x402-affirm', A),
            canonical_item('https://aniccaai.com/.netlify/functions/x402-naive-reflect', C),
        ],
        manifests={
            'https://x402-agents.anicca-ai.workers.dev': {
                'resources': ['https://x402-agents.anicca-ai.workers.dev/context-compressor',
                              'https://x402-agents.anicca-ai.workers.dev/funding-rates']},
        },
        live_402={
            'https://aniccaai.com/.netlify/functions/x402-affirm': live402(
                'https://aniccaai.com/.netlify/functions/x402-affirm', A),
            'https://aniccaai.com/.netlify/functions/x402-naive-reflect': live402(
                'https://aniccaai.com/.netlify/functions/x402-naive-reflect', C),
            'https://x402-agents.anicca-ai.workers.dev/context-compressor': live402(
                'https://x402-agents.anicca-ai.workers.dev/context-compressor', B),
            'https://x402-agents.anicca-ai.workers.dev/funding-rates': live402(
                'https://x402-agents.anicca-ai.workers.dev/funding-rates', B),
        },
    )


# --- discovery -----------------------------------------------------------------------------

def test_discovery_is_union_of_canonical_and_live_402():
    mod = load_scan()
    got = mod.discover_paytos(http=base_http())
    assert set(got) >= {A, B, C}
    assert 'context-compressor' in got[B] and 'funding-rates' in got[B]


def test_discovery_keeps_cursor_payto_that_stops_being_advertised():
    mod = load_scan()
    dead = '0xdead000000000000000000000000000000000001'
    got = mod.discover_paytos(http=base_http(), cursor={'paytos': [dead]})
    assert dead in got and 'cursor' in got[dead]


# --- append / dedupe / idempotence ---------------------------------------------------------

def test_scan_appends_each_transfer_once(state):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01),
                                       log('0xbb', 3, 55_500_000, '0x' + '2' * 40, A, 0.005)])
    rc = mod.main([], http=base_http(), rpc_fn=rpc)
    assert rc == 0
    rows = [json.loads(l) for l in open(state / 'x402_inflows.jsonl')]
    assert len(rows) == 2
    assert {f"{r['tx']}:{r['log_index']}" for r in rows} == {'0xaa:7', '0xbb:3'}
    cur = json.load(open(state / 'x402_inflow_cursor.json'))
    assert cur['last_scanned_block'] == 56_000_000
    assert set(cur['paytos']) >= {A, B, C}


def test_mint_to_payto_is_not_counted_as_x402_revenue(state):
    mod = load_scan()
    zero = '0x' + '0' * 40
    rpc = FakeRpc(fin=56_000_000, logs=[
        log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01),
        log('0xmint', 27, 55_300_000, zero, A, 4.843786)])
    assert mod.main([], http=base_http(), rpc_fn=rpc) == 0
    rows = [json.loads(l) for l in open(state / 'x402_inflows.jsonl')]
    np = [json.loads(l) for l in open(state / 'x402_nonpayment_transfers.jsonl')]
    assert [r['tx'] for r in rows] == ['0xaa']
    assert abs(sum(r['usdc'] for r in rows) - 0.01) < 1e-9
    assert [r['tx'] for r in np] == ['0xmint']


def test_rescan_is_idempotent(state, monkeypatch):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01)])
    assert mod.main([], http=base_http(), rpc_fn=rpc) == 0
    # force a full re-scan of the same window
    monkeypatch.setenv('X402_FROM', '1')
    assert mod.main([], http=base_http(), rpc_fn=rpc) == 0
    rows = [json.loads(l) for l in open(state / 'x402_inflows.jsonl')]
    assert len(rows) == 1


def test_existing_null_log_index_row_is_backfilled_not_duplicated(state):
    mod = load_scan()
    (state / 'x402_inflows.jsonl').write_text(json.dumps({
        'tx': '0xaa', 'log_index': None, 'block': 58872344, 'from_': '0x' + '1' * 40,
        'to': B, 'endpoints': ['funding-rates'], 'usdc': 0.01, 'source': 'hand-added',
    }) + '\n')
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01)])
    assert mod.main([], http=base_http(), rpc_fn=rpc) == 0
    rows = [json.loads(l) for l in open(state / 'x402_inflows.jsonl')]
    assert len(rows) == 1
    assert rows[0]['log_index'] == 7 and rows[0]['block'] == 55_000_000
    assert rows[0]['tx'] == '0xaa'


def test_dry_run_writes_nothing(state):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01)])
    assert mod.main(['--dry-run'], http=base_http(), rpc_fn=rpc) == 0
    assert not (state / 'x402_inflows.jsonl').exists()
    assert not (state / 'x402_inflow_cursor.json').exists()


# --- failure safety ------------------------------------------------------------------------

def test_failed_scan_does_not_advance_cursor(state):
    mod = load_scan()
    (state / 'x402_inflow_cursor.json').write_text(json.dumps({'last_scanned_block': 999_000, 'paytos': [B]}))
    good = FakeRpc(fin=56_000_000, logs=[])

    class Boom(FakeRpc):
        def __call__(self, method, params):
            if method == 'eth_getLogs':
                raise RuntimeError('rpc down')
            return super().__call__(method, params)

    assert mod.main([], http=base_http(), rpc_fn=Boom(fin=56_000_000, logs=[])) == 3
    cur = json.load(open(state / 'x402_inflow_cursor.json'))
    assert cur['last_scanned_block'] == 999_000


# --- reconcile -----------------------------------------------------------------------------

def test_reconcile_clean_ledger_exits_zero(state):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01)])
    (state / 'x402_inflows.jsonl').write_text(json.dumps({
        'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'from_': '0x' + '1' * 40,
        'to': B, 'endpoints': ['funding-rates'], 'usdc': 0.01}) + '\n')
    assert mod.main(['--reconcile'], http=base_http(), rpc_fn=rpc) == 0


def test_reconcile_missing_row_exits_one(state):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[
        log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01),
        log('0xbb', 1, 55_200_000, '0x' + '3' * 40, B, 0.01)])
    (state / 'x402_inflows.jsonl').write_text(json.dumps({
        'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'from_': '0x' + '1' * 40,
        'to': B, 'usdc': 0.01}) + '\n')
    assert mod.main(['--reconcile'], http=base_http(), rpc_fn=rpc) == 1


def test_reconcile_duplicate_row_exits_one(state):
    mod = load_scan()
    rpc = FakeRpc(fin=56_000_000, logs=[log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01)])
    row = {'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'from_': '0x' + '1' * 40,
           'to': B, 'usdc': 0.01}
    (state / 'x402_inflows.jsonl').write_text(json.dumps(row) + '\n' + json.dumps(row) + '\n')
    assert mod.main(['--reconcile'], http=base_http(), rpc_fn=rpc) == 1


def test_reconcile_folds_nonpayment_file_and_matches_chain(state):
    mod = load_scan()
    zero = '0x' + '0' * 40
    rpc = FakeRpc(fin=56_000_000, logs=[
        log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01),
        log('0xmint', 27, 55_300_000, zero, A, 4.843786)])
    # apply first: payment -> ledger, mint -> nonpayment
    assert mod.main([], http=base_http(), rpc_fn=rpc) == 0
    # reconcile must see both files and match the chain exactly
    assert mod.main(['--reconcile'], http=base_http(), rpc_fn=rpc) == 0


def test_reconcile_per_address_balance_matches_chain(state):
    mod = load_scan()
    logs = [log('0xaa', 7, 55_000_000, '0x' + '1' * 40, B, 0.01),
            log('0xbb', 3, 55_100_000, '0x' + '2' * 40, A, 0.005)]
    rpc = FakeRpc(fin=56_000_000, logs=logs)
    rows = [{'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'to': B, 'usdc': 0.01},
            {'tx': '0xbb', 'log_index': 3, 'block': 55_100_000, 'to': A, 'usdc': 0.005}]
    rep = mod.reconcile(rows, mod.scan({A: [], B: [], C: []}, 1, 56_000_000, rpc_fn=rpc))
    assert rep['missing'] == [] and rep['duplicates'] == []
    assert abs(rep['by_to'][B]['chain_usdc'] - rep['by_to'][B]['ledger_usdc']) < 1e-9
    assert abs(rep['by_to'][A]['chain_usdc'] - rep['by_to'][A]['ledger_usdc']) < 1e-9


def test_balance_check_matches_recorded_inflow(state):
    mod = load_scan()
    (state / 'x402_inflows.jsonl').write_text(json.dumps({
        'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'to': B, 'usdc': 0.10}) + '\n')

    class Rpc(FakeRpc):
        def __call__(self, method, params):
            if method == 'eth_call':
                addr = '0x' + params[0]['data'][-40:]
                return hex(int(0.10 * 1e6)) if addr == B else hex(0)
            return super().__call__(method, params)

    assert mod.main(['--balance'], http=base_http(), rpc_fn=Rpc(fin=56_000_000, logs=[])) == 0


def test_balance_check_flags_mismatch(state):
    mod = load_scan()
    (state / 'x402_inflows.jsonl').write_text(json.dumps({
        'tx': '0xaa', 'log_index': 7, 'block': 55_000_000, 'to': B, 'usdc': 0.10}) + '\n')

    class Rpc(FakeRpc):
        def __call__(self, method, params):
            if method == 'eth_call':
                addr = '0x' + params[0]['data'][-40:]
                return hex(int(0.05 * 1e6)) if addr == B else hex(0)  # half moved out
            return super().__call__(method, params)

    assert mod.main(['--balance'], http=base_http(), rpc_fn=Rpc(fin=56_000_000, logs=[])) == 1


def test_non_usdc_asset_is_ignored():
    mod = load_scan()
    http = FakeHttp(
        canonical_items=[{'resource': 'https://x/y', 'accepts': [
            {'scheme': 'exact', 'network': 'eip155:8453', 'asset': '0x' + '9' * 40, 'payTo': A}]}],
        manifests={}, live_402={})
    got = mod.discover_paytos(http=http)
    assert A not in got


def test_no_payto_discovered_exits_two(state):
    mod = load_scan()
    http = FakeHttp(canonical_items=[], manifests={}, live_402={})
    rpc = FakeRpc(fin=56_000_000, logs=[])
    assert mod.main([], http=http, rpc_fn=rpc) == 2
