#!/usr/bin/env python3
"""Offline contract test for pinterest_post (T1212-0720-CC-PRO, platform_coverage).

Guards the pinterest headless rail: a dry run makes ZERO network calls and prints the exact
`POST /v5/pins` body, a live attempt without an OAuth token exits 3 (and posts nothing), the payload
builder rejects an over-long title/description/link and a missing board/image, and the store parser
never needs a value to be read. No network, no secret.py, no real credential.
"""
from __future__ import annotations

import importlib.util
import io
import os
from contextlib import redirect_stdout, redirect_stderr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "pinterest_post", os.path.join(ROOT, "team", "scripts", "pinterest_post.py"))
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)


def _run(argv, monkey_creds=None):
    """Run main() with stdout/stderr captured and creds isolated."""
    orig = pp.load_creds
    if monkey_creds is not None:
        pp.load_creds = lambda: monkey_creds
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            rc = pp.main(argv)
    finally:
        pp.load_creds = orig
    return rc, out.getvalue(), err.getvalue()


def test_parse_kv_block_and_json():
    t = "username=alice\naccess_token=a=b=c\n"
    d = pp.parse_kv(t)
    assert d["username"] == "alice"
    assert d["access_token"] == "a=b=c"        # split on first '=' only
    assert pp.parse_kv('{"access_token":"tok"}')["access_token"] == "tok"


def test_build_payload_image_and_optional_fields():
    p = pp.build_pin_payload("b1", "hi", description="d", link="https://aniccaai.com",
                             image_url="https://x/y.jpg", alt_text="alt")
    assert p["board_id"] == "b1" and p["title"] == "hi"
    assert p["media_source"] == {"source_type": "image_url", "url": "https://x/y.jpg"}
    assert p["description"] == "d" and p["link"] == "https://aniccaai.com" and p["alt_text"] == "alt"
    # optional empties are dropped, not sent as blank
    q = pp.build_pin_payload("b1", "hi", image_url="https://x/y.jpg")
    assert "description" not in q and "link" not in q and "alt_text" not in q


def test_build_payload_rejects_bad_input():
    good = dict(board_id="b1", title="hi", image_url="https://x/y.jpg")
    cases = [
        dict(good, board_id=""),                       # no board
        dict(good, title=""),                          # no title
        dict(good, title="x" * (pp.TITLE_MAX + 1)),    # title too long
        dict(good, description="x" * (pp.DESC_MAX + 1)),
        dict(good, link="https://x/" + "a" * pp.LINK_MAX),
        dict(good, image_url=""),                      # no image
    ]
    for c in cases:
        try:
            pp.build_pin_payload(**c)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {list(c)}")


def test_missing_live_names_field_only():
    assert pp.missing_live({"username": "u", "password": "p"}, pp.REQUIRED_LIVE) == ["access_token"]
    assert pp.missing_live({"access_token": "tok"}, pp.REQUIRED_LIVE) == []


def test_dry_run_makes_no_network_and_names_missing():
    def boom(*a, **k):
        raise AssertionError("dry run must not touch the network")
    orig = pp._http_json
    pp._http_json = boom
    try:
        rc, out, _ = _run(["--board-id", "b1", "--title", "hi", "--image-url", "https://x/y.jpg"],
                          monkey_creds={"username": "u", "password": "p"})
    finally:
        pp._http_json = orig
    assert rc == 0
    assert "DRY-RUN" in out and "POST https://api.pinterest.com/v5/pins" in out
    assert '"source_type": "image_url"' in out
    assert "access_token" in out     # missing live cred surfaced


def test_live_without_creds_exits_3_and_posts_nothing():
    def boom(*a, **k):
        raise AssertionError("must not post without creds")
    orig = pp._http_json
    pp._http_json = boom
    try:
        rc, _, err = _run(["--board-id", "b1", "--title", "hi", "--image-url",
                           "https://x/y.jpg", "--live"],
                          monkey_creds={"username": "u", "password": "p"})
    finally:
        pp._http_json = orig
    assert rc == 3
    assert "access_token" in err and "Nothing posted" in err


def test_boards_without_creds_exits_3():
    rc, _, err = _run(["--boards"], monkey_creds={"password": "p"})
    assert rc == 3 and "access_token" in err
