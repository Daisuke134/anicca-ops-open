#!/usr/bin/env python3
"""Contract test for T1212-METRICS-BACKUP: postiz_post.resolve_account must find the
integration id for accounts whose owner row in the post-gate-owners block is a wildcard
(the 6 Instagram accounts) while still using the explicit id for accounts that have one
(TikTok, YouTube). Before this fix, every IG schedule died 'no integration id' because the
tool read only the owners block, never marketing-destinations.json."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import postiz_post as pp  # noqa: E402
import tiktok_post as tp  # noqa: E402

IG = {
    "@anicca.affirmation": "cmp9pedr700ttqh0yj8o57fog",
    "@anicca.encards": "cmpc3gx4001nklg0y27a8o66q",
    "@anicca.en": "cmn8y95rg02d2qx0y09bbk5pb",
    "@anicca.jp1": "cmn8ycvtn02djqx0ytuisn9mw",
    "@ani.cca1234": "cmq3sq7mc000eqp0y7azfm8yk",
    "@anicca.jp.videos": "cmmzzg2es0539p30ycb94ayx0",
}
YT = {
    "@anicca-ai": ("cmq3u37gi005iqp0y90a2w92n", "grok-sanbo"),
    "@anicca-affirmation-video": ("cmn8ymq6c02oio70y5ea1trv8", "grok-sanbo"),
}


def test_instagram_wildcard_owner_resolves_id_from_destinations():
    for acct, iid in IG.items():
        owner, got = pp.resolve_account("instagram", acct)
        assert owner == "muse", (acct, owner)
        assert got == iid, (acct, got, iid)


def test_youtube_explicit_rows_still_win():
    for acct, (iid, owner) in YT.items():
        assert pp.resolve_account("youtube", acct) == (owner, iid)


def test_tiktok_explicit_row_unchanged():
    assert tp.resolve("tiktok", "@aniccaaffirmation") == ("grok-sanbo", "cmp93bkpu01uvoh0yd3aj560g")


def test_missing_id_is_a_refusal_not_a_guess():
    # An unknown IG handle has a wildcard owner but no integration id; refuse, never invent one.
    try:
        pp.resolve_account("instagram", "@does.not.exist")
    except SystemExit as e:
        assert "no integration id" in str(e)
    else:
        raise AssertionError("expected SystemExit for an account without an integration id")


def test_chosen_media_is_valid_and_not_double_booked():
    media = [
        "assets/demo-videos/anicca-demo-living-home-2026-11-19.mp4",
        "assets/demo-videos/anicca-demo-widget-lock-screen.mp4",
        "assets/tiktok/tt-affirmation-living-home-2026-11-28.mp4",
        "assets/demo-videos/anicca-demo-onboarding-2026-11-20.mp4",
        "assets/tiktok/tt-affirmation-widget-2026-11-29.mp4",
        "assets/demo-videos/anicca-demo-living-home-2026-11-18.mp4",
        "files/goals-archive/anicca-revenue-growth-as-life-manager/anicca-distribution/material-batch1-2026-10-31/jp-honne-s5-daijoubu-honnevideo.mp4",
        "files/goals-archive/anicca-revenue-growth-as-life-manager/anicca-distribution/material-batch2-2026-10-31/jp-affirmation-self-compassion-anicca_buddha.mp4",
        "files/goals-archive/anicca-revenue-growth-as-life-manager/anicca-distribution/material-batch1-2026-10-31/jp-affirmation-s3-bedtime5-anicca_jp.mp4",
    ]
    for p in media:
        fn, ctype, blob = tp.prepare_media(os.path.join(tp.ROOT, p), photo=False)
        assert ctype == "video/mp4", (p, ctype)
        assert len(blob) > 100_000, (p, len(blob))
    # no creative is scheduled twice
    assert len(media) == len(set(media))
