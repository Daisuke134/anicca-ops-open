"""Tests for team/scripts/claim.py (RULE ONE-OWNER-LEASE). Offline, stdlib only.
Run: python3 team/scripts/test_claim.py
"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claim as C  # noqa: E402

JST = timezone(timedelta(hours=9))
T0 = datetime(2026, 12, 12, 11, 0, 0, tzinfo=JST)


def ev(kind, key, agent, t, rest):
    return f"- {kind} | {key} | {agent} | {t.strftime(C.FMT)} JST | {rest}"


def lease(key, agent, t, mins=120, scope="s"):
    return ev("LEASE", key, agent, t, f"expires {(t + timedelta(minutes=mins)).strftime(C.FMT)} JST | {scope} | -")


def test_first_lease_wins_second_ignored() -> None:
    txt = "\n".join([lease("pr-1857", "gemini", T0), lease("pr-1857", "command-code", T0 + timedelta(minutes=1))])
    st = C.state(txt, T0 + timedelta(minutes=5))
    assert st["pr-1857"]["agent"] == "gemini"


def test_same_second_tie_is_deterministic_regardless_of_file_order() -> None:
    a, b = lease("k", "gemini", T0), lease("k", "command-code", T0)
    assert C.state(a + "\n" + b, T0)["k"]["agent"] == C.state(b + "\n" + a, T0)["k"]["agent"] == "command-code"


def test_expired_lease_is_free_and_takeover_works() -> None:
    txt = "\n".join([lease("k", "gemini", T0, 60), lease("k", "pickle", T0 + timedelta(minutes=61))])
    assert C.state(txt, T0 + timedelta(minutes=61, seconds=30))["k"]["agent"] == "pickle"
    assert C.state(lease("k", "gemini", T0, 60), T0 + timedelta(minutes=61)) == {}


def test_renew_extends_only_for_holder() -> None:
    later = (T0 + timedelta(minutes=200)).strftime(C.FMT)
    txt = "\n".join([lease("k", "gemini", T0, 60),
                     ev("RENEW", "k", "pickle", T0 + timedelta(minutes=10), f"expires {later} JST"),
                     ev("RENEW", "k", "gemini", T0 + timedelta(minutes=20), f"expires {later} JST")])
    st = C.state(txt, T0 + timedelta(minutes=150))
    assert st["k"]["agent"] == "gemini"


def test_release_frees_key_only_by_holder() -> None:
    txt = "\n".join([lease("k", "gemini", T0), ev("RELEASE", "k", "pickle", T0 + timedelta(minutes=1), "DONE | x")])
    assert "k" in C.state(txt, T0 + timedelta(minutes=2))
    txt += "\n" + ev("RELEASE", "k", "gemini", T0 + timedelta(minutes=3), "DONE | proof")
    assert "k" not in C.state(txt, T0 + timedelta(minutes=4))


def test_cli_claim_check_release_no_git() -> None:
    d = Path(tempfile.mkdtemp())
    (d / "team").mkdir()
    (d / C.CLAIMS).write_text("# CLAIMS\n- POST-CLAIM | old format line stays ignored\n", encoding="utf-8")
    base = ["--repo", str(d), "--no-git"]
    assert C.main(["claim", "PR 1857", "--agent", "gemini", "--scope", "merge pitch PRs", *base]) == 0
    assert C.main(["check", "pr-1857", *base]) == 3
    assert C.main(["claim", "pr-1857", "--agent", "pickle", *base]) == 3
    assert C.main(["renew", "pr-1857", "--agent", "pickle", *base]) == 3
    assert C.main(["renew", "pr-1857", "--agent", "gemini", *base]) == 0
    assert C.main(["release", "pr-1857", "--agent", "gemini", "--note", "merged", *base]) == 0
    assert C.main(["check", "pr-1857", *base]) == 0
    act = (d / C.ACTIVITY).read_text(encoding="utf-8")
    assert "CLAIM | pr-1857" in act and "DONE | pr-1857" in act


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
    print(f"OK {n}/{n}")
