"""Contract tests for x_post_exact.py: no clipboard, exact diff in both directions, hijack guard."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_post_exact as X

GARBLED = ("solana:BksqjaKyJqHV5qqbKyAgwZ66JhGKZc33rGkMyKjApump leak isn't features, it's the store page: "
           "384 search views, 10 taps.")
CLEAN = ("The leak isn't features, it's the store page: 384 search views, 10 taps.\n"
         "M590 to $3,110 MRR in 30 days.")


def _w(tmp_path, text, name="item.txt"):
    p = tmp_path / name
    p.write_bytes(text.encode("utf-8"))
    return str(p)


# ------------------------------------------------------------------ the real 12-02 incident string
def test_clipboard_junk_catches_the_real_incident_prefix():
    hits = X.clipboard_junk(GARBLED)
    assert any(h.startswith("solana:") for h in hits), hits
    # the wallet payload itself (32+ base58 run) is also caught on its own
    assert X.clipboard_junk("BksqjaKyJqHV5qqbKyAgwZ66JhGKZc33rGkMyKjApump leak isn't features")


def test_clipboard_junk_clean_text_passes():
    assert X.clipboard_junk(CLEAN) == []
    assert X.clipboard_junk("leak isn't features, it's the store page") == []


def test_diff_flags_a_pasted_prefix_at_position_zero():
    d = X.compare_text(CLEAN, GARBLED)
    assert not d["ok"]
    assert d["first_diff_at"] == 0
    assert d["actual_len"] > d["expected_len"]


def test_diff_flags_a_truncated_tail():
    d = X.compare_text(CLEAN, CLEAN[:40])
    assert not d["ok"] and d["first_diff_at"] == 40


def test_diff_flags_a_swapped_middle():
    a = "line one here\nline two here"
    b = "line one here\nline 2 here"
    d = X.compare_text(a, b)
    assert not d["ok"] and d["first_diff_at"] == 19
    assert d["expected_at"] and d["actual_at"]


def test_diff_tolerates_the_trailing_newline_draftjs_adds():
    assert X.compare_text(CLEAN, CLEAN + "\n")["ok"]
    assert X.compare_text(CLEAN, CLEAN + "\n\n")["ok"]
    assert X.compare_text(CLEAN, CLEAN.replace("\n", "\r\n"))["ok"]


# ------------------------------------------------------------------ typing plan never pastes
def test_typing_plan_is_inserttext_and_shiftenter_only():
    ops = [s["op"] for s in X.typing_plan("a\nb\n\nc")]
    assert ops == ["insertText", "shiftEnter", "insertText", "shiftEnter", "insertText", "shiftEnter", "insertText"]
    assert all(s["op"] in ("insertText", "shiftEnter") for s in X.typing_plan(CLEAN))


def test_typing_plan_preserves_blank_lines_as_double_enter():
    steps = X.typing_plan("first\n\nsecond")
    assert [s.get("text") for s in steps if s["op"] == "insertText"] == ["first", "", "second"]
    assert [s["op"] for s in steps].count("shiftEnter") == 2


def test_load_exact_refuses_trailing_newline(tmp_path):
    with pytest.raises(ValueError, match="trailing"):
        X.load_exact(_w(tmp_path, "hello\n"))
    assert X.load_exact(_w(tmp_path, "hello")) == "hello"


# ------------------------------------------------------------------ hijack guard
def test_target_alive_detects_a_closed_tab():
    assert X.target_alive("T1", [{"id": "T1", "url": "https://x.com/home"}])
    assert not X.target_alive("T1", [{"id": "T2", "url": "https://x.com/home"}])


def test_composer_page_ok_rejects_another_agents_page():
    assert X.composer_page_ok("https://x.com/compose/post")
    assert X.composer_page_ok("https://x.com/home")
    assert not X.composer_page_ok("https://x.com/notifications")
    assert not X.composer_page_ok("https://accounts.google.com/signin")


class _BrokenWS:
    def send(self, *_a, **_k):
        pass

    def recv(self, *_a, **_k):
        raise RuntimeError("socket closed by peer")


def test_call_turns_a_broken_socket_into_a_hijack():
    cdp = X.CDP("http://127.0.0.1:9233", timeout=0.2)
    cdp.ws = _BrokenWS()
    with pytest.raises(X.Hijack, match="socket broke"):
        cdp.call("Runtime.evaluate", {"expression": "1"})


# ------------------------------------------------------------------ read-back parsing / published diff
def test_readback_api_posts_parses_a_wrapped_dump(tmp_path):
    dump = json.dumps({"result": {"data": [{"id": "1", "text": CLEAN, "created_at": "2026-12-02T00:00:00Z"}]}})
    p = _w(tmp_path, "readback: " + dump, "recent.json")
    posts = X.readback_api_posts(p)
    assert posts and posts[0]["id"] == "1"


def test_verify_published_reports_mismatch(monkeypatch, tmp_path):
    monkeypatch.setattr(X, "published_text", lambda sid, api="": (GARBLED, "test"))
    f = _w(tmp_path, CLEAN)
    ok, res = X.verify_published(f, "123", log=False)
    assert ok is False and res["first_diff_at"] == 0 and res["source"] == "test"


def test_verify_published_reports_match(monkeypatch, tmp_path):
    monkeypatch.setattr(X, "published_text", lambda sid, api="": (CLEAN, "test"))
    ok, res = X.verify_published(_w(tmp_path, CLEAN), "123", log=False)
    assert ok is True and res["similarity"] == 1.0


def test_selftest_passes():
    assert X.selftest() == 0
