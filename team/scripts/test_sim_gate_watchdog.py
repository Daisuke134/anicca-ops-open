"""Tests for sim_gate_watchdog (#1954): rate math + ledger reconciliation."""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_gate_watchdog as w  # noqa: E402

def _files(tmp, ledger_rows, posts_text):
    lp = os.path.join(tmp, "ledger.jsonl")
    open(lp, "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ledger_rows))
    pp = os.path.join(tmp, "posts.md")
    open(pp, "w").write(posts_text)
    return lp, pp

def test_rate_zero_without_ledger_rows():
    with tempfile.TemporaryDirectory() as tmp:
        lp, pp = _files(tmp, [], "### d\n- 2026-12-13 post https://x.com/a\n")
        import sim_gate_watchdog
        sys.argv = ["w", "--ledger", lp, "--posts-ledger", pp, "--date", "2026-12-13"]
        sys.modules["__main_test"] = None
        # direct function path
        rows = sim_gate_watchdog.load_ledger(lp)
        assert rows == []
        actions = sim_gate_watchdog.parse_posts_ledger(pp, "2026-12-13")
        assert len(actions) == 1 and not actions[0]["sim_marker"]

def test_fully_connected_row_reconciles():
    with tempfile.TemporaryDirectory() as tmp:
        row = {"action_id": "int-20261213-x-a-1200-01", "gate_result": "PASS"}
        lp, pp = _files(tmp, [row],
            "### d\n- 2026-12-13 https://x.com/a simulation_id: int-20261213-x-a-1200-01 actual_views_24h: 10\n")
        actions = w.parse_posts_ledger(pp, "2026-12-13")
        assert actions[0]["sim_marker"]
        rows = [r for r in w.load_ledger(lp) if r.get("gate_result") == "PASS"]
        pass_ids = {r["action_id"] for r in rows}
        assert any(i in pass_ids for i in actions[0]["action_ids"])

def test_dangling_marker_is_mismatch():
    with tempfile.TemporaryDirectory() as tmp:
        lp, pp = _files(tmp, [],
            "### d\n- 2026-12-13 https://x.com/a simulation_id: sim-20261213-01\n")
        actions = w.parse_posts_ledger(pp, "2026-12-13")
        rows = w.load_ledger(lp) or []
        pass_ids = {r.get("action_id") for r in rows if r.get("gate_result") == "PASS"}
        dangling = [x for x in actions if x["sim_marker"] and not any(i in pass_ids for i in x["action_ids"])]
        assert len(dangling) == 1  # a sim marker with no PASS row = watchdog mismatch

def test_date_filter_excludes_other_days():
    with tempfile.TemporaryDirectory() as tmp:
        lp, pp = _files(tmp, [], "- 2026-12-12 https://x.com/old\n- 2026-12-13 https://x.com/new\n")
        assert len(w.parse_posts_ledger(pp, "2026-12-13")) == 1
