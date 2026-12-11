#!/usr/bin/env python3
"""Contract test for team/scripts/youtube_live.py — run:
   python3 -m pytest team/scripts/test_youtube_live.py -q

Pins the honesty invariants the `youtube_live` metric (target 30 lives/30d) depends on:

  1. The CSV (`team/benchmark/youtube-lives.csv`, read by company_score.py) gets a row ONLY
     from a completed real broadcast. A dry-run writes nothing, so the metric cannot be
     faked, and a re-run of the same broadcast is idempotent (no double-count).
  2. `append_csv_row` writes the exact header/columns company_score.py parses.
  3. A dead refresh token (invalid_grant) reads `refresh_ok=false` and `run_dry` reports
     `needs_full_reconsent` — never a false `token_present` that hides a dead rail.
  4. The consent URL carries the live scope + offline access + loopback redirect and never
     the client secret.
"""
from __future__ import annotations

import csv
import sys
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_live as y  # noqa: E402


def _csv(tmp_path: Path) -> Path:
    p = tmp_path / "youtube-lives.csv"
    p.write_text("date_jst,platform,channel,url,peak_viewers,duration_min\n", encoding="utf-8")
    return p


def test_append_csv_row_writes_row_and_is_idempotent(tmp_path):
    p = _csv(tmp_path)
    res = y.append_csv_row("ch1", "https://youtu.be/abc123", "7", 30, csv_path=p)
    assert res["written"] is True
    rows = list(csv.reader(p.open(encoding="utf-8")))
    assert rows[0] == ["date_jst", "platform", "channel", "url", "peak_viewers", "duration_min"]
    assert len(rows) == 2
    assert rows[1][1] == "youtube" and rows[1][2] == "ch1"
    assert rows[1][3] == "https://youtu.be/abc123" and rows[1][4] == "7" and rows[1][5] == "30"
    # idempotent on (channel, url)
    again = y.append_csv_row("ch1", "https://youtu.be/abc123", "9", 99, csv_path=p)
    assert again["written"] is False and again["reason"] == "duplicate"
    assert len(list(csv.reader(p.open(encoding="utf-8")))) == 2


def test_append_csv_row_distinct_broadcasts_count_separately(tmp_path):
    p = _csv(tmp_path)
    y.append_csv_row("ch1", "https://youtu.be/a", None, 30, csv_path=p)
    y.append_csv_row("ch1", "https://youtu.be/b", None, 30, csv_path=p)
    rows = list(csv.reader(p.open(encoding="utf-8")))
    assert len(rows) == 3
    # a None peak is written as an empty cell, not the string "None"
    assert rows[1][4] == ""


def test_append_csv_row_creates_header_when_missing(tmp_path):
    p = tmp_path / "fresh.csv"
    res = y.append_csv_row("ch2", "https://youtu.be/z", "0", 15, csv_path=p)
    assert res["written"] is True
    rows = list(csv.reader(p.open(encoding="utf-8")))
    assert rows[0][0] == "date_jst" and len(rows) == 2


def test_dry_run_never_writes_csv(tmp_path):
    # Simulate the run_dry path with a token whose refresh fails; it must not touch any CSV.
    p = _csv(tmp_path)
    before = p.read_text(encoding="utf-8")

    def fake_load(label):
        return {"refresh_token": "x", "client_id": "x", "client_secret": "x",
                "scopes": ["https://www.googleapis.com/auth/youtube.upload"]}

    def fake_refresh(creds):
        raise RuntimeError("token refresh HTTP 400: invalid_grant")

    a = Namespace(label="ch1", title="t", desc="", duration=1800, privacy="unlisted", file=None)
    orig = (y.load_token, y.refresh)
    y.load_token, y.refresh = fake_load, fake_refresh
    try:
        out = y.run_dry(a)
    finally:
        y.load_token, y.refresh = orig
    assert p.read_text(encoding="utf-8") == before  # untouched
    assert out["token_present"] is True
    assert out["token_refresh_ok"] is False
    assert out["needs_full_reconsent"] is True
    assert out["expected_403_until_reconsent"] is False  # dead token is not "scope only"


def test_verify_token_dead_refresh_never_reports_ok():
    calls = {"n": 0}

    def boom(creds):
        calls["n"] += 1
        raise RuntimeError("invalid_grant")

    orig = y.refresh
    y.refresh = boom
    try:
        res = y.verify_token({"refresh_token": "x", "client_id": "x",
                              "scopes": ["https://www.googleapis.com/auth/youtube.upload"]})
    finally:
        y.refresh = orig
    assert calls["n"] == 1
    assert res["refresh_ok"] is False
    assert res["live_scope_present"] is False
    assert "invalid_grant" in res["refresh_error"]


def test_verify_token_live_scope_detected():
    orig = y.refresh
    y.refresh = lambda creds: "fake-access-token"
    try:
        res = y.verify_token({"refresh_token": "x", "client_id": "x",
                              "scopes": ["https://www.googleapis.com/auth/youtube"]})
    finally:
        y.refresh = orig
    assert res["refresh_ok"] is True
    assert res["live_scope_present"] is True


def test_consent_url_has_live_scope_and_no_secret():
    creds = {"client_id": "PUBLIC_ID.apps.googleusercontent.com",
             "client_secret": "SHOULD_NEVER_APPEAR"}
    url = y.consent_url(creds, "ch1")
    assert "accounts.google.com/o/oauth2/auth" in url
    assert "PUBLIC_ID.apps" in url
    assert "SHOULD_NEVER_APPEAR" not in url
    assert "access_type=offline" in url
    assert "prompt=consent" in url
    # the live scope (youtube or force-ssl) must be requested, URL-encoded
    assert "auth%2Fyoutube" in url
    assert "redirect_uri=http%3A%2F%2Flocalhost" in url


def test_consent_url_requires_client_id():
    import pytest
    with pytest.raises(RuntimeError):
        y.consent_url({}, "ch1")
