import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import storeclick_by_ct as sc


def sql_results(by_event):
    """Return a fake hogql() that answers the three query shapes build() issues.

    by_event['app_store_click']       -> {'ct': {...}, 'referrer': {...}, 'total': N}
    by_event['app_store_click_nonhuman'] -> same
    """
    calls = []

    def fake_hogql(key, sql):
        calls.append(sql)
        event = "app_store_click_nonhuman" if "app_store_click_nonhuman" in sql else "app_store_click"
        d = by_event[event]
        if "count() FROM events" in sql and "GROUP BY" not in sql:
            return [[d["total"]]]
        prop = "referrer" if "properties.referrer" in sql else "ct"
        return [[g, c] for g, c in d[prop].items()]

    fake_hogql.calls = calls
    return fake_hogql


def test_every_group_query_states_a_limit(monkeypatch):
    """Regression: an unqualified GROUP BY hit HogQL's default LIMIT 100, dropped the
    tail of app_store_click_nonhuman's 110 ct groups, and shipped 604 where the true
    total was 698 (2026-12-05 Q audit). Every GROUP BY sql must carry a LIMIT."""
    data = {
        "app_store_click": {"total": 1, "ct": {"a": 1}, "referrer": {"r": 1}},
        "app_store_click_nonhuman": {"total": 1, "ct": {"b": 1}, "referrer": {"r": 1}},
    }
    fake = sql_results(data)
    monkeypatch.setattr(sc, "hogql", fake)
    sc.build("key", "2026-12-01 00:00:00", "2026-12-02 00:00:00")
    grouped = [s for s in fake.calls if "GROUP BY" in s]
    assert grouped, "build() must issue GROUP BY queries"
    for sql in grouped:
        assert "LIMIT" in sql.upper(), f"GROUP BY without LIMIT: {sql}"
        assert str(sc.GROUP_LIMIT) in sql


def test_totals_come_from_ungrouped_count(monkeypatch):
    """The headline total must be the ungrouped count(), not a sum over a possibly
    truncated GROUP BY. (Grouped sums reconcile to it here, as build() requires.)"""
    data = {
        "app_store_click": {"total": 294, "ct": {"a": 294}, "referrer": {"r": 294}},
        "app_store_click_nonhuman": {"total": 698, "ct": {"b": 698}, "referrer": {"r": 698}},
    }
    monkeypatch.setattr(sc, "hogql", sql_results(data))
    built = sc.build("key", "2026-12-01 00:00:00", "2026-12-02 00:00:00")
    assert built["total_human"] == 294
    assert built["total_nonhuman"] == 698
    assert built["reconciles"] is True


def test_reconciliation_fails_closed_when_groups_dropped(monkeypatch):
    """If a grouped view under-sums the ungrouped count (a dropped group), build()
    must raise instead of returning an internally inconsistent report."""
    data = {
        "app_store_click": {"total": 10, "ct": {"a": 10}, "referrer": {"r": 10}},
        # per-ct nonhuman sums to 9 but the authoritative total is 10 -> gap
        "app_store_click_nonhuman": {"total": 10, "ct": {"b": 9}, "referrer": {"r": 10}},
    }
    monkeypatch.setattr(sc, "hogql", sql_results(data))
    try:
        sc.build("key", "2026-12-01 00:00:00", "2026-12-02 00:00:00")
    except SystemExit as e:
        assert "reconciliation FAILED" in str(e)
    else:
        raise AssertionError("build() must fail closed on a non-reconciling group view")


def test_recommended_fetch_counts_includes_limit(monkeypatch):
    seen = []

    def fake_hogql(key, sql):
        seen.append(sql)
        return []

    monkeypatch.setattr(sc, "hogql", fake_hogql)
    sc.fetch_counts("key", "ct", "timestamp >= 0")
    assert len(seen) == 2
    for sql in seen:
        assert "LIMIT 100000" in sql


def test_render_report_marks_reconciliation(monkeypatch):
    data = {
        "app_store_click": {"total": 3, "ct": {"a": 3}, "referrer": {"r": 3}},
        "app_store_click_nonhuman": {"total": 2, "ct": {"b": 2}, "referrer": {"r": 2}},
    }
    monkeypatch.setattr(sc, "hogql", sql_results(data))
    built = sc.build("key", "2026-12-01 00:00:00", "2026-12-02 00:00:00")
    md = sc.render_report_md(built, "2026-12-01 00:00", "2026-12-02 00:00", "explicit")
    assert "Reconciliation: ✅" in md
    assert "referrer human/nonhuman = 3/2" in md


def test_doubling_target_skips_unattributed():
    """'direct (no referrer)' can never be doubled on purpose, so the doubling
    target must be the top attributable channel even when direct leads — Q audit."""
    data = {
        "total_human": 210,
        "total_nonhuman": 0,
        "by_ct": [{"ct": "c1", "group": "g", "human": 210, "nonhuman": 0}],
        "by_referrer": [
            {"referrer": "(none)", "channel": "direct (no referrer)", "human": 120, "nonhuman": 0},
            {"referrer": "https://t.co/x", "channel": "X (t.co)", "human": 90, "nonhuman": 0},
        ],
    }
    ch, v = sc.top_attributable_channel(data)
    assert ch == "X (t.co)" and v["human"] == 90
    md = sc.render_report_md(data, "a", "b", "explicit")
    assert "attributable channel **X (t.co)**" in md
    assert "'direct (no referrer)' has no source to repeat" in md
