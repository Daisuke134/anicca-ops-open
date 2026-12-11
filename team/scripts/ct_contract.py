#!/usr/bin/env python3
"""The one canonical `ct` contract for the Anicca install funnel.

A `ct` is the attribution token a share link carries:
`https://aniccaai.com/go/anicca?ct=<ct>` -> 302 -> `apps.apple.com/...?ct=<ct>&pt=93486075&mt=8`.
RevenueCat and App Store Connect bucket installs by that string, so the string
that leaves our authoring gate MUST be the string the live redirect handler keeps.

Before this module two rules existed and drifted:

  * the live `/go` handler (`team/runbooks/funnel-attribution/go-anicca.mjs`,
    `sanitizeCt`) keeps `^[A-Za-z0-9._-]{1,64}$` and rewrites anything else to
    `web_direct`;
  * the X post gate (`ct_link_lint.py`) allowed only `^[a-z0-9-]{6,80}$`.

So 37 real published ct slugs (`tiktok_anicca_buddha_bio`,
`instagram_anicca.en_bio`, `mastodon_anicca_affirm_bio`, ...) were preserved by
the handler but refused by the gate, and a 65-80 char ct could pass the gate and
then be silently collapsed to `web_direct` with no error. Both are attribution
fragmentation: the surface that drove the install is lost or split.

This module is the single source. `ct_link_lint.py` imports it.
`test_ct_contract.py` reads the regex straight out of `go-anicca.mjs` and fails if
the two ever differ, so the gate and the live handler cannot drift apart again.
"""

import re

# Mirror of go-anicca.mjs sanitizeCt(). Keep byte-identical to that file; the
# parity test in test_ct_contract.py enforces it.
HANDLER_CT_PATTERN = r"^[A-Za-z0-9._-]{1,64}$"
HANDLER_CT_RE = re.compile(HANDLER_CT_PATTERN)

# What the handler substitutes for a ct it will not pass through unchanged.
FALLBACK_CT = "web_direct"

# A handler-valid but obviously placeholder slug. The handler would keep it, but
# it is not a real surface, so the authoring gate should still catch it. Kept
# short and explicit rather than a length/charset heuristic that would also
# reject real cts like `tt_jp` or `ig_monk`.
GENERIC_CTS = frozenset({"test", "abc", "x", "xx", "xxx", "foo", "bar", "todo", "tbd", "probe", "qwerty"})


def handler_preserves(raw):
    """True when the live /go handler forwards `raw` unchanged (not -> web_direct)."""
    return bool(HANDLER_CT_RE.match((raw or "").strip()))


def canonical_ct(raw):
    """The ct the live handler will actually put on the App Store URL."""
    v = (raw or "").strip()
    return v if handler_preserves(v) else FALLBACK_CT


def is_publishable_ct(raw):
    """True when a ct should be allowed through the authoring gate.

    A ct is publishable only if the handler keeps it AND it is not a placeholder.
    `is_publishable_ct` is therefore a strict subset of `handler_preserves`: no ct
    the gate allows can be rewritten to `web_direct` after it ships.
    """
    v = (raw or "").strip()
    return handler_preserves(v) and v.lower() not in GENERIC_CTS


def lint_problem(raw):
    """Classify one ct for the gate: None when publishable, else a short reason code."""
    v = (raw or "").strip()
    if not v:
        return "missing-ct"
    if v.lower() in GENERIC_CTS:
        return "bad-ct"
    if not handler_preserves(v):
        return "bad-ct"
    return None
