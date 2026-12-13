#!/usr/bin/env python3
"""Offline contract test for facebook_post (T1213-0747-CC-PRO, platform_coverage).

Guards the facebook headless rail: a dry run makes ZERO network calls and prints the exact Graph API
endpoint and body, a live attempt without a Page token exits 3 (and posts nothing), the feed/photo
payload builders enforce the documented shape, and the page-posts parser counts only the trailing
window. No network, no secret.py, no real credential.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
from contextlib import redirect_stdout, redirect_stderr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "facebook_post", os.path.join(ROOT, "team", "scripts", "facebook_post.py"))
fp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fp)


def _run(argv, monkey_creds=None):
    """Run main() with stdout/stderr captured and creds isolated."""
    orig = fp.load_creds
    if monkey_creds is not None:
        fp.load_creds = lambda: monkey_creds
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            rc = fp.main(argv)
    finally:
        fp.load_creds = orig
    return rc, out.getvalue(), err.getvalue()


def test_parse_kv_block():
    d = fp.parse_kv("page_id=1234\npage_access_token=a=b=c\nnote=x\n")
    assert d["page_id"] == "1234"
    assert d["page_access_token"] == "a=b=c"      # split on first '=' only


def test_parse_kv_json():
    assert fp.parse_kv('{"page_id":"9","page_access_token":"t"}')["page_access_token"] == "t"


def test_build_feed_payload_message_and_link():
    p = fp.build_feed_payload("hello", "https://aniccaai.com")
    assert p == {"message": "hello", "link": "https://aniccaai.com"}
    assert fp.build_feed_payload("", "https://aniccaai.com") == {"link": "https://aniccaai.com"}


def test_build_feed_payload_rejects_empty_and_oversize():
    for args in [("", ""), ("x" * (fp.MESSAGE_MAX + 1), ""),
                 ("hi", "https://a/" + "b" * 2050)]:
        try:
            fp.build_feed_payload(*args)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {args}")


def test_build_photo_payload_requires_image():
    assert fp.build_photo_payload("https://x/y.jpg", "cap") == {"url": "https://x/y.jpg", "caption": "cap"}
    try:
        fp.build_photo_payload("", "cap")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError without an image_url")


def test_endpoint_shape():
    assert fp.endpoint("feed", "123") == "https://graph.facebook.com/v21.0/123/feed"
    assert fp.endpoint("photos", "123") == "https://graph.facebook.com/v21.0/123/photos"


def test_missing_live_names_fields_only():
    assert fp.missing_live({}, fp.REQUIRED_LIVE) == ["page_id", "page_access_token"]
    assert fp.missing_live({"page_id": "1", "page_access_token": "t"}, fp.REQUIRED_LIVE) == []


def test_parse_page_posts_counts_window_only():
    payload = {"data": [
        {"id": "1", "created_time": "2026-12-01T00:00:00+0000"},
        {"id": "2", "created_time": "2026-12-10T00:00:00+0000"},
        {"id": "3", "created_time": "bogus"},
    ]}
    # Window anchored on a fixed clock so the test is deterministic.
    anchor = fp._fb_epoch("2026-12-13T00:00:00+0000")
    n, last = fp.parse_page_posts(payload, anchor, window_days=7)
    assert n == 1, n                       # only 12-10 falls in the trailing 7d of the 12-13 anchor
    assert last.startswith("2026-12-10T00:00:00")


def test_dry_run_makes_no_network_and_names_missing():
    def boom(*a, **k):
        raise AssertionError("dry run must not touch the network")
    orig = fp._http_json
    fp._http_json = boom
    try:
        rc, out, _ = _run(["--message", "hi"], monkey_creds={})
    finally:
        fp._http_json = orig
    assert rc == 0
    assert "DRY-RUN" in out and '"message": "hi"' in out
    assert "https://graph.facebook.com/v21.0/<page_id>/feed" in out
    assert "page_access_token" in out       # missing live creds surfaced


def test_dry_run_photo_selects_photos_endpoint():
    def boom(*a, **k):
        raise AssertionError("dry run must not touch the network")
    orig = fp._http_json
    fp._http_json = boom
    try:
        rc, out, _ = _run(["--message", "hi", "--image-url", "https://x/y.jpg"],
                          monkey_creds={"page_id": "9"})
    finally:
        fp._http_json = orig
    assert rc == 0
    assert "POST https://graph.facebook.com/v21.0/9/photos" in out
    assert '"url": "https://x/y.jpg"' in out


def test_live_without_creds_exits_3_and_posts_nothing():
    def boom(*a, **k):
        raise AssertionError("must not post without creds")
    orig = fp._http_json
    fp._http_json = boom
    try:
        rc, _, err = _run(["--message", "hi", "--live"], monkey_creds={})
    finally:
        fp._http_json = orig
    assert rc == 3
    assert "page_access_token" in err and "Nothing posted" in err


def test_snapshot_without_creds_exits_3():
    def boom(*a, **k):
        raise AssertionError("must not read without creds")
    orig = fp._http_json
    fp._http_json = boom
    try:
        rc, _, err = _run(["--snapshot"], monkey_creds={})
    finally:
        fp._http_json = orig
    assert rc == 3
    assert "page_id" in err


def test_live_readback_failure_still_reports_created_id():
    # A create that succeeds but whose readback fails must still surface the created id (exit 6).
    calls = {"n": 0}

    def fake(url, data=None, **k):
        calls["n"] += 1
        if data is not None:              # the create POST
            return {"id": "123_456"}
        raise RuntimeError("readback down")  # the follow-up GET

    orig = fp._http_json
    fp._http_json = fake
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            rc = fp.live_post({"page_id": "123", "page_access_token": "t"}, "feed",
                              {"message": "hi"})
    finally:
        fp._http_json = orig
    assert rc == 6
    assert "123_456" in err.getvalue()
