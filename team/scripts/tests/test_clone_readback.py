#!/usr/bin/env python3
"""Offline contract test for team/scripts/clone_readback.py (T1213-1545-CLONE-READBACK-BENCH).
No network, no secrets: analytics is injected, the real-repo check only reads local files.
usage: python3 -m pytest -q team/scripts/tests/test_clone_readback.py
"""
import contextlib
import datetime
import importlib.util
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)  # team/scripts
SPEC = os.path.join(SCRIPTS, "clone_readback.py")
JST = datetime.timezone(datetime.timedelta(hours=9))

SIX = {
    "cmxjt3zfg0vkxmx07pybag407",  # tiktok re-clone A (truncated as cmxjt3zfg in the note)
    "cmxjt46hb0vldmx07v21sbz7x",  # tiktok re-clone B
    "cmxk25em90zwxmx07s8krxm6z",  # IG clone A
    "cmxk25ypf0ymkqr06odkxxgt8",  # IG clone B
    "cmxkfuvde15w5qr0623uwebay",  # YT shorts clone A
    "cmxkfv7cw15x7qr06ttggrfoz",  # YT shorts clone B
}


def load():
    spec = importlib.util.spec_from_file_location("clone_readback", SPEC)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ledger():
    return {
        "cmxk25em90zwxmx07s8krxm6z": {"platform": "instagram", "account": "@ani.cca1234", "schedule": "2026-12-12T06:52:40.000Z"},
        "cmxjt3zfg0vkxmx07pybag407": {"platform": "tiktok", "account": "@anicca_slideshow", "schedule": "2026-12-12T06:00:00.000Z"},
        "cmxjt46hb0vldmx07v21sbz7x": {"platform": "tiktok", "account": "@anicca_slideshow", "schedule": "2026-12-12T12:00:00.000Z"},
        "cmwzpsq7y003gp207p3juit0a": {"platform": "youtube", "account": "@anicca-ai", "schedule": "2026-11-28T02:15:00.000Z"},  # not in note
    }


def test_select_full_and_truncated_prefix():
    m = load()
    text = (
        "| instagram @ani.cca1234 (cmq3sq7mc000eqp0y7azfm8yk) | cmxk25em90zwxmx07s8krxm6z |\n"
        "Same read for TikTok re-clones: cmxjt3zfg 232, cmxjt46hb0vldmx07v21sbz7x 306 (lane 189)\n"
    )
    ids = m.parse_clone_ids(_ledger(), text)
    # full id + the truncated 9-char prefix both resolve; the ledger id absent from the text does not
    assert set(ids) == {
        "cmxk25em90zwxmx07s8krxm6z",
        "cmxjt3zfg0vkxmx07pybag407",
        "cmxjt46hb0vldmx07v21sbz7x",
    }, ids


def test_integration_id_is_never_a_post():
    m = load()
    # an integration id lives in the note as a substring of a longer token, and is not a ledger postId,
    # so no word-boundary match fires — the integration id cannot slip in as a post.
    text = "IG channel @ani.cca1234 (cmq3sq7mc000eqp0y7azfm8yk) and prefixQcmxjt3zfgQ"
    ids = m.parse_clone_ids(_ledger(), text)
    assert ids == [], ids


def test_prefix_does_not_match_longer_cuid():
    m = load()
    # a token that merely starts with the 9-char prefix (no boundary after it) must not match
    text = "unrelated cmxjt3zfgEXTRACHARS here"
    ids = m.parse_clone_ids(_ledger(), text)
    assert "cmxjt3zfg0vkxmx07pybag407" not in ids, ids


def test_parse_analytics():
    m = load()
    payload = [
        {"label": "Views", "data": [{"date": "d1", "total": "150"}, {"date": "d2", "total": "232"}]},
        {"label": "Likes", "data": [{"date": "d1", "total": "5"}]},
    ]
    assert m.parse_analytics(payload) == {"views": 232, "likes": 5}
    assert m.parse_analytics([{"label": "Impressions", "data": [{"total": "77"}]}]) == {"views": 77, "likes": None}
    assert m.parse_analytics([]) == {"views": None, "likes": None}
    assert m.parse_analytics(None) == {"views": None, "likes": None}


def test_age_hours():
    m = load()
    now = datetime.datetime(2026, 12, 13, 15, 30, tzinfo=JST)
    # 2026-12-12T06:00Z == 15:00 JST 12/12 -> 24.5h before 15:30 JST 12/13
    assert m.age_hours("2026-12-12T06:00:00.000Z", now) == 24.5
    assert m.age_hours("", now) is None
    assert m.age_hours("not-a-date", now) is None


def test_build_records_schema():
    m = load()
    now = datetime.datetime(2026, 12, 13, 20, 0, tzinfo=JST)
    recs = m.build_records(
        ["cmxjt3zfg0vkxmx07pybag407"],
        _ledger(),
        lambda pid: {"views": 232, "likes": 5},
        now,
    )
    assert len(recs) == 1
    r = recs[0]
    for key in ("id", "channel", "age_h", "views", "likes", "read_at"):
        assert key in r, (key, r)
    assert r["channel"] == "tiktok @anicca_slideshow"
    assert r["views"] == 232 and r["likes"] == 5
    assert r["id"] == "cmxjt3zfg0vkxmx07pybag407"


def test_build_records_isolates_error():
    m = load()
    now = datetime.datetime(2026, 12, 13, 20, 0, tzinfo=JST)

    def boom(pid):
        raise RuntimeError("postiz 500")

    recs = m.build_records(["cmxjt3zfg0vkxmx07pybag407"], _ledger(), boom, now)
    assert recs[0]["views"] is None
    assert "RuntimeError" in recs[0]["error"]


def test_real_repo_selects_the_six_clone_posts():
    """Prove it works on the real files (no network): the 6 clone-experiment ids are all selected."""
    m = load()
    ids = set(m.parse_clone_ids(m.load_ledger(), m.load_clone_text()))
    assert SIX <= ids, SIX - ids
    assert len(ids) >= 6, ids


def test_dry_mode_offline_returns_zero_and_lists_ids():
    m = load()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.main(["--dry"])
    out = buf.getvalue()
    assert rc == 0, out
    assert "ids=" in out and "no network" in out
    assert "Authorization" not in out  # never leak a key path/value in dry output
