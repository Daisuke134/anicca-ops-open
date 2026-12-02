#!/usr/bin/env python3
"""Offline contract test for the per-install-source app_opened table.

Covers anicca-ops#77's reporting half in `attribution-daily.py`:
`channel_key`, `channel_app_opens` and `render_channel_app_opens` must key
`app_opened` on the app's `install_source` super property, keep a deep-linked
`campaign_ct` separate from organic, and put anything unresolved in an explicit
`unclassified` bucket instead of folding it into organic or a campaign.

Run: python3 team/scripts/test_attribution_channel_opens.py
"""
import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name("attribution-daily.py")
spec = importlib.util.spec_from_file_location("attribution_daily", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# 2026-11-30 00:00 PT epoch (Pacific is UTC-8 in November).
PT_DAY = 1796025600


def row(distinct_id, *, event="app_opened", install_source=None, ct=None,
        app_id="ai.anicca.app.ios", environment="production", day_offset=0):
    properties = {
        "time": PT_DAY + day_offset * 86400 + 3600,
        "distinct_id": distinct_id,
        "app_id": app_id,
        "app_environment": environment,
    }
    if install_source is not None:
        properties["install_source"] = install_source
    if ct is not None:
        properties["campaign_ct"] = ct
    return {"event": event, "properties": properties}


failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")


def test_channel_key():
    check("asa", mod.channel_key({"install_source": "apple_search_ads"}), "apple_search_ads")
    check("organic", mod.channel_key({"install_source": "unknown_organic"}), "unknown_organic")
    check("asa+ct", mod.channel_key({"install_source": "apple_search_ads", "campaign_ct": "abc"}),
          "campaign_ct=abc")
    check("organic+ct", mod.channel_key({"install_source": "unknown_organic", "campaign_ct": "abc"}),
          "campaign_ct=abc")
    check("missing", mod.channel_key({}), "unclassified")
    check("missing+ct", mod.channel_key({"campaign_ct": "abc"}), "unclassified:campaign_ct=abc")


def test_channel_app_opens():
    identities = {"external": ["u1", "u2", "u3", "u4", "u5", "u6", "u7"], "excluded": ["u7"]}
    rows = [
        row("u1", install_source="apple_search_ads"),
        row("u2", install_source="apple_search_ads"),
        # duplicate open by the same person counts once
        row("u1", install_source="apple_search_ads", day_offset=1),
        row("u3", install_source="unknown_organic"),
        row("u4", install_source="unknown_organic", ct="launch"),
        row("u5"),  # no install_source -> unclassified
        row("u7", install_source="unknown_organic"),  # excluded internal id
        row("u6", install_source="unknown_organic", environment="simulator"),  # dropped
        row("u6", install_source="unknown_organic", event="onboarding_started"),  # not app_opened
        row("u6", install_source="unknown_organic", app_id="other.app"),  # wrong app
        row("u6", install_source="unknown_organic", day_offset=30),  # out of window
    ]
    users, ambiguous = mod.channel_app_opens(rows, "2026-11-30", "2026-12-01", identities)
    check("asa_users", len(users["apple_search_ads"]), 2)
    check("organic_users", len(users["unknown_organic"]), 1)
    check("campaign_users", len(users["campaign_ct=launch"]), 1)
    check("unclassified_users", len(users["unclassified"]), 1)
    check("excluded_absent", "u7" in users["unknown_organic"], False)
    check("no_ambiguous", dict(ambiguous), {})

    # A non-production identity in a channel makes that channel unknown, not counted.
    users2, amb2 = mod.channel_app_opens(
        [row("u9", install_source="apple_search_ads", environment="staging")],
        "2026-11-30", "2026-12-01", {})
    check("amb_has_channel", "apple_search_ads" in amb2, True)
    check("amb_not_counted", "apple_search_ads" in users2, False)


def test_render():
    rendered = "\n".join(mod.render_channel_app_opens(
        {"apple_search_ads": {"u1", "u2"}, "unknown_organic": {"u3"}}, {}))
    check("render_asa_row", "| apple_search_ads | 2 | ok |" in rendered, True)
    check("render_unclassified_none", "\n| unknown (no app_opened events in window) | unknown | unknown |\n" in rendered, False)
    unknown = "\n".join(mod.render_channel_app_opens(None, None))
    check("render_none", "unknown (enable --pull-mixpanel)" in unknown, True)
    amb = "\n".join(mod.render_channel_app_opens({}, {"apple_search_ads": {"u9"}}))
    check("render_ambiguous", "| apple_search_ads | unknown | ambiguous" in amb, True)


test_channel_key()
test_channel_app_opens()
test_render()

if failures:
    print("FAIL")
    for failure in failures:
        print(" -", failure)
    sys.exit(1)
print("PASS: channel_key / channel_app_opens / render_channel_app_opens")
