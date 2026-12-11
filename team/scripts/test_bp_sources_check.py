#!/usr/bin/env python3
"""Contract test for bp_sources_check.py (T261208-0720-BPD-WINNER-SETUPS).

Offline, stdlib only, no network. Pins the two behaviours that make the daily
source check trustworthy: URL extraction (sentence punctuation trimmed, markdown
parens handled, duplicates collapsed) and the 2xx pass/fail split.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bp_sources_check as m  # noqa: E402


def test_extract_trims_sentence_punctuation():
    urls = m.extract_urls("Source: https://example.com/a. And https://example.com/b,")
    assert urls == ["https://example.com/a", "https://example.com/b"], urls


def test_extract_handles_markdown_parens_and_dupes():
    text = "[x](https://example.com/x) then https://example.com/x again"
    assert m.extract_urls(text) == ["https://example.com/x"]


def test_extract_preserves_query_strings():
    # A fxtwitter/arxiv URL with ?query= must not be truncated at the '?'.
    urls = m.extract_urls("https://forum.example/t.json?q=grok%20bot&a=1 ok")
    assert urls == ["https://forum.example/t.json?q=grok%20bot&a=1"], urls


def test_is_ok_2xx_only():
    assert m.is_ok(200) and m.is_ok(204) and m.is_ok(299)
    assert not m.is_ok(301) and not m.is_ok(404) and not m.is_ok(0)


def test_check_reports_each_url_with_its_code():
    urls = ["https://a.example", "https://b.example"]
    res = m.check(urls, lambda u: {"https://a.example": 200, "https://b.example": 500}[u])
    assert res == [("https://a.example", 200), ("https://b.example", 500)], res


def test_main_exit_1_when_any_url_fails(tmp_path, monkeypatch):
    f = tmp_path / "s.md"
    f.write_text("https://a.example/x and https://b.example/y\n")
    monkeypatch.setattr(m, "curl_status",
                        lambda u, t=25: 200 if u.endswith("/x") else 404)
    assert m.main([str(f)]) == 1


def test_main_exit_0_when_all_2xx(tmp_path, monkeypatch):
    f = tmp_path / "s.md"
    f.write_text("https://a.example/x\n")
    monkeypatch.setattr(m, "curl_status", lambda u, t=25: 200)
    assert m.main([str(f)]) == 0


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))
