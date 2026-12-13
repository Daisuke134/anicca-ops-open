import importlib.util, os, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pfb", os.path.join(HERE, "paywall_funnel_bench.py"))
pfb = importlib.util.module_from_spec(spec); spec.loader.exec_module(pfb)

def ev(name, **props):
    return {"event": name, "properties": props}

def test_funnel_counts_baseline():
    evs = ([ev("paywall_shown")] * 407 + [ev("purchase_started")] * 15 +
           [ev("purchase_result", result="cancelled", product_id="ai.anicca.app.ios.yearly.b",
              **{"$app_version_string": "1.11.4"})] * 15)
    s = pfb.summarize(evs)
    assert s["counts"] == {"paywall_shown": 407, "purchase_started": 15,
                           "purchase_completed": 0, "purchase_result": 15}
    assert s["conv_start_pct"] == 3.69
    assert s["conv_complete_pct"] == 0.0
    assert s["cancel_rate_pct"] == 100.0
    assert s["by_product"] == {"ai.anicca.app.ios.yearly.b": {"cancelled": 15}}

def test_mixed_results_by_version():
    evs = ([ev("paywall_shown")] * 100 + [ev("purchase_started")] * 10 + [ev("purchase_completed")] * 2 +
           [ev("purchase_result", result="cancelled", product_id="a", **{"$app_version_string": "1.0"})] * 6 +
           [ev("purchase_result", result="completed", product_id="a", **{"$app_version_string": "1.1"})] * 2 +
           [ev("purchase_result", result="error", product_id="b", **{"$app_version_string": "1.1"})] * 2)
    s = pfb.summarize(evs)
    assert s["counts"]["purchase_completed"] == 2
    assert s["cancel_rate_pct"] == 60.0
    assert s["by_product"] == {"a": {"cancelled": 6, "completed": 2}, "b": {"error": 2}}
    assert s["by_version"] == {"1.0": {"cancelled": 6}, "1.1": {"completed": 2, "error": 2}}

def test_empty_and_zero_shown():
    s = pfb.summarize([])
    assert s["counts"]["paywall_shown"] == 0
    assert s["conv_start_pct"] is None and s["cancel_rate_pct"] is None
    assert pfb.render("test", s).count("shown 0")

def test_render_contains_funnel():
    s = pfb.summarize([ev("paywall_shown"), ev("purchase_started"), ev("purchase_result", result="cancelled", product_id="p", **{"$app_version_string": "2.0"})])
    md = pfb.render("2026-12-06..2026-12-12", s)
    assert "shown 1 / started 1 / completed 0" in md and "cancelled=1" in md
