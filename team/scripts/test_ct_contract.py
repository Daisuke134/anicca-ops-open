"""Tests for the canonical ct contract (team/scripts/ct_contract.py).

The critical test is `test_handler_pattern_matches_live_js`: it reads the regex
straight out of the live /go handler source and fails if the authoring contract
and the redirect handler ever drift apart again. That drift is what let 37 real
published ct slugs be refused by the gate while the handler kept them.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import ct_contract as c

REPO = Path(__file__).resolve().parents[2]
HANDLER_JS = REPO / "team" / "runbooks" / "funnel-attribution" / "go-anicca.mjs"


def _js_regex_and_fallback():
    src = HANDLER_JS.read_text(encoding="utf-8")
    m = re.search(r"const\s+CT_RE\s*=\s*/(.+?)/;", src)
    assert m, "could not find `const CT_RE = /.../;` in go-anicca.mjs"
    f = re.search(r'export\s+const\s+FALLBACK_CT\s*=\s*"([^"]+)"', src)
    assert f, "could not find FALLBACK_CT in go-anicca.mjs"
    return m.group(1), f.group(1)


def test_handler_pattern_matches_live_js():
    js_pattern, _ = _js_regex_and_fallback()
    assert js_pattern == c.HANDLER_CT_PATTERN, (
        f"ct contract drifted from the live handler: js={js_pattern!r} "
        f"contract={c.HANDLER_CT_PATTERN!r}"
    )


def test_fallback_matches_live_js():
    _, js_fallback = _js_regex_and_fallback()
    assert js_fallback == c.FALLBACK_CT


def test_handler_preserves_matrix():
    for ok in ["tiktok_anicca_buddha_bio", "instagram_anicca.en_bio", "web_direct",
               "x-diceai0-20261121-en-connect", "a", "A_1.b-2"]:
        assert c.handler_preserves(ok), ok
    for bad in ["", " ", "a b", 'a"b', "a<b", "a" * 65, "a/b", "a?b", "a&b", "a%b"]:
        assert not c.handler_preserves(bad), bad


def test_canonical_ct_rewrites_like_handler():
    assert c.canonical_ct("tiktok_anicca_buddha_bio") == "tiktok_anicca_buddha_bio"
    assert c.canonical_ct("a" * 65) == c.FALLBACK_CT
    assert c.canonical_ct('a"><script>') == c.FALLBACK_CT
    assert c.canonical_ct("") == c.FALLBACK_CT


def test_publishable_is_subset_of_handler_preserved():
    sample = ["tt_jp", "ig_monk", "web_blog_", "tiktok_anicca_buddha_bio", "test", "abc"]
    for ct in sample:
        if c.is_publishable_ct(ct):
            assert c.handler_preserves(ct), ct


def test_placeholder_rejected_but_preserved():
    for ct in ("test", "abc", "TODO"):
        assert c.handler_preserves(ct)  # handler would keep them
        assert not c.is_publishable_ct(ct)  # but the gate should not
        assert c.lint_problem(ct) == "bad-ct"


def test_lint_problem_codes():
    assert c.lint_problem("") == "missing-ct"
    assert c.lint_problem("a" * 65) == "bad-ct"
    assert c.lint_problem("tiktok_anicca_buddha_bio") is None


def test_real_published_bio_cts_are_publishable():
    # The exact baseline that the old `[a-z0-9-]` gate wrongly refused.
    real = [
        "tiktok_anicca_buddha_bio", "instagram_anicca.en_bio", "mastodon_anicca_affirm_bio",
        "instagram_ani.cca1234_bio", "instagram_monk.mujo_bio", "youtube_anicca-ai_bio",
        "bluesky_anicca-affirm_bio", "tt_jp", "tt_buddha", "web_landing",
        "xq_20261121_ltt_start", "x_flywheel_c1",
    ]
    for ct in real:
        assert c.is_publishable_ct(ct), ct
