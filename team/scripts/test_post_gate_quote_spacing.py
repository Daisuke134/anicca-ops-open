"""(j) quote spacing: max 1 quote per run, a quote >= 30 min after any other original or quote."""
import datetime as dt
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_gate

@pytest.fixture(autouse=True)
def _presim_registered(monkeypatch):
    # Issue #1953: check() now FAIL-CLOSED on missing presim registration;
    # these suites test other gates, presim itself is covered in test_post_gate_presim.py.
    monkeypatch.setattr(post_gate, "presim_logged", lambda *a, **k: True)


JST = post_gate.JST
NOW = dt.datetime(2026, 12, 1, 20, 10, tzinfo=JST)


def P(i, minutes_ago, kind="original", text=None):
    refs = {"quote": [{"type": "quoted", "id": "9"}], "reply": [{"type": "replied_to", "id": "9"}],
            "repost": [{"type": "retweeted", "id": "9"}]}.get(kind)
    p = {"id": str(i), "text": text or f"post {i}", "created_at": (NOW - dt.timedelta(minutes=minutes_ago)).isoformat()}
    if refs:
        p["referenced_tweets"] = refs
    return p


def run(posts, run_start=None, intents=()):
    return post_gate.quote_spacing_check("x:@test", posts, NOW, run_start=run_start, intents=list(intents),
                                         text="the new quote")


def test_post_type_classifies_readback():
    assert post_gate.post_type(P(1, 1)) == "original"
    assert post_gate.post_type(P(1, 1, "quote")) == "quote"
    assert post_gate.post_type(P(1, 1, "reply")) == "reply"
    assert post_gate.post_type(P(1, 1, "repost")) == "repost"
    assert post_gate.post_type({"text": "RT @a: hi", "created_at": NOW.isoformat()}) == "repost"


def test_quote_ok_when_last_original_and_quote_are_30_min_old():
    assert run([P(1, 31), P(2, 45, "quote"), P(3, 1, "reply"), P(4, 0, "repost")]) == {"quote_spacing": "ok"}


def test_quote_refused_within_30_min_of_an_original():
    with pytest.raises(post_gate.Refused, match=r"\(j\).*30 min.*Earliest: 20:22"):
        run([P(1, 18)])


def test_quote_refused_within_30_min_of_another_quote():
    with pytest.raises(post_gate.Refused, match=r"\(j\)"):
        run([P(1, 29, "quote")])


def test_second_quote_in_same_run_refused_even_when_40_min_apart():
    run_start = NOW - dt.timedelta(minutes=50)
    with pytest.raises(post_gate.Refused, match="max 1 quote per run"):
        run([P(1, 40, "quote")], run_start=run_start)


def test_old_claim_does_not_stretch_the_run_beyond_60_min():
    run_start = NOW - dt.timedelta(hours=6)
    assert run([P(1, 61, "quote")], run_start=run_start) == {"quote_spacing": "ok"}


def test_replies_and_reposts_do_not_block_a_quote():
    assert run([P(i, 1 + i, "reply") for i in range(10)] + [P(99, 2, "repost")]) == {"quote_spacing": "ok"}


def test_intent_ledger_counts_a_submitted_original_not_yet_in_readback():
    it = {"account": "x:@test", "ts": (NOW - dt.timedelta(minutes=5)).timestamp(), "at": "20:05", "in_reply_to": "",
          "sha256": "x", "first_line": "fresh original"}
    with pytest.raises(post_gate.Refused, match="intent"):
        run([], intents=[it])


def test_intent_ledger_quote_counts_toward_one_per_run_and_replies_ignored():
    q = {"account": "x:@test", "ts": (NOW - dt.timedelta(minutes=35)).timestamp(), "at": "19:35", "in_reply_to": "",
         "sha256": "q", "kind": "quote"}
    r = {"account": "x:@test", "ts": (NOW - dt.timedelta(minutes=2)).timestamp(), "at": "20:08",
         "in_reply_to": "123", "sha256": "r"}
    other = dict(q, account="x:@other", ts=(NOW - dt.timedelta(minutes=1)).timestamp())
    assert run([], intents=[r, other]) == {"quote_spacing": "ok"}
    with pytest.raises(post_gate.Refused, match="max 1 quote per run"):
        run([], run_start=NOW - dt.timedelta(minutes=50), intents=[q])


# ---- wiring through post_gate.check ----
def _setup(tmp_path, monkeypatch, posts, claim="2026-12-01 19:50"):
    repo = tmp_path / "repo"
    (repo / "team" / "distribution" / "shortform").mkdir(parents=True)
    (repo / "team" / "ACCOUNT-OWNERS.md").write_text("```post-gate-owners\nx | @test | tester |\n```\n", encoding="utf-8")
    (repo / "team" / "CLAIMS.md").write_text(
        f"- POST-CLAIM | {claim} JST | tester | x:@test | create | https://anicca.ai/winner/1\n", encoding="utf-8")
    (repo / "team" / "distribution" / "shortform" / "marketing-destinations.json").write_text(
        json.dumps({"targets": [{"platform": "x", "native_handle": "@test"}], "holds": []}), encoding="utf-8")
    recent = tmp_path / "recent.json"
    recent.write_text(json.dumps({"data": posts}), encoding="utf-8")
    monkeypatch.setenv("POST_GATE_LOCAL_ROOT", str(repo))
    monkeypatch.setenv("POST_GATE_IGNORE_MTIME", "1")
    monkeypatch.setenv("POST_GATE_INTENTS", str(tmp_path / "intents.jsonl"))
    monkeypatch.setenv("POST_GATE_DUP_ACKS", str(tmp_path / "acks.jsonl"))
    monkeypatch.setattr(post_gate, "ct_link_check", lambda *a, **k: None)
    return recent, tmp_path / "intents.jsonl"


def _check(recent, kind, text="a quote with a finding about onboarding", dry=False):
    return post_gate.check("tester", "x", "@test", "create", "https://anicca.ai/winner/1", now=NOW, text=text,
                           recent_json=str(recent), kind=kind, dry=dry)


def test_check_refuses_quote_10_min_after_original(tmp_path, monkeypatch):
    recent, _ = _setup(tmp_path, monkeypatch, [P(1, 10)])
    with pytest.raises(post_gate.Refused, match=r"\(j\) quote spacing"):
        _check(recent, "quote")


def test_check_allows_original_10_min_after_original_spacing_is_quote_only(tmp_path, monkeypatch):
    recent, _ = _setup(tmp_path, monkeypatch, [P(1, 10)])
    assert _check(recent, "connect", text="another original post")["allowed"]


def test_check_allows_spaced_quote_and_tags_intent_kind(tmp_path, monkeypatch):
    recent, intents = _setup(tmp_path, monkeypatch, [P(1, 40), P(2, 3, "reply")])
    res = _check(recent, "quote")
    assert res["quote_spacing"] == "ok"
    rec = json.loads(intents.read_text(encoding="utf-8").splitlines()[-1])
    assert rec["kind"] == "quote"
    # a second quote in the same run is now refused via the ledger
    with pytest.raises(post_gate.Refused, match="max 1 quote per run"):
        _check(recent, "quote", text="a different second quote text entirely")


def test_check_dry_quote_does_not_write_ledger(tmp_path, monkeypatch):
    recent, intents = _setup(tmp_path, monkeypatch, [P(1, 40)])
    assert _check(recent, "quote", dry=True)["quote_spacing"] == "ok"
    assert not intents.exists()
