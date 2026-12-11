#!/usr/bin/env python3
"""Offline contract tests for team/scripts/prose_enforce_check.py.

Each test builds a tiny repo in a temp dir and asserts the checker catches the
real violation and ignores the matching benign form. Run:
  python3 -m pytest team/scripts/test_prose_enforce_check.py -q
"""
import json
import os
import subprocess
import sys

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prose_enforce_check.py")


def run(root, *args):
    p = subprocess.run([sys.executable, SCRIPT, "--root", root, *args], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def mk(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def test_secret_literal_detected_and_masked(tmp_path):
    r = str(tmp_path)
    mk(r, "team/note.md", "key = " + "sk-" + "a" * 30 + "\n")
    rc, out = run(r, "--json")
    data = json.loads(out)
    assert rc == 2 or data["new"]
    assert any(x["check"] == "SECRET-LITERAL" for x in data["new"])
    assert "sk-aaa" not in out


def test_secret_placeholder_and_inline_warning_ignored(tmp_path):
    r = str(tmp_path)
    mk(r, "team/note.md", "use sk-<YOUR_KEY_HERE>\nNever put `" + "-" * 5 + "BEGIN OPENSSH PRIVATE KEY" + "-" * 5 + "` here.\n")
    rc, out = run(r, "--json")
    data = json.loads(out)
    assert rc == 0, out
    assert not data["new"]


def test_sendtoagent_instruction_flagged_but_prohibition_not(tmp_path):
    r = str(tmp_path)
    mk(r, "team/a.md", "send the line via SendToAgent to 参謀\n")
    rc, out = run(r, "--json")
    assert rc == 1
    assert "SENDTOAGENT" in out
    mk(r, "team/a.md", "Do not use SendToAgent. No SendToAgent.\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_jst_missing_in_root_rule_file(tmp_path):
    r = str(tmp_path)
    mk(r, "team/RULES.md", "## RULE X (2026-12-07) thing\nbody\n")
    rc, out = run(r, "--json")
    assert rc == 1 and "JST-MISSING" in out
    mk(r, "team/RULES.md", "## RULE X (2026-12-07 JST) thing\nbody\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_realname_handle_only_in_copy_dirs(tmp_path):
    r = str(tmp_path)
    mk(r, "social/post.md", "成田さん said hi on @diceai0\n")
    rc, out = run(r, "--json")
    assert rc == 1 and "REALNAME-HANDLE" in out
    mk(r, "social/post.md", "Anicca said hi on @diceai0\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_realname_handle_ignored_in_internal_ledger(tmp_path):
    r = str(tmp_path)
    mk(r, "marketing/X-ACTIONS.md", "成田さん posted on @diceai0 by hand\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_promo_available_claim_needs_proof(tmp_path):
    r = str(tmp_path)
    mk(r, "social/draft.md", "Anicca is available now on the App Store\n")
    rc, out = run(r, "--json")
    assert rc == 1 and "PROMO-AVAILABLE" in out
    mk(r, "social/draft.md", "Anicca 公開中 (proof: marketing/anicca/aso/ship-proof.json)\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_unmeasured_money_number_in_copy(tmp_path):
    r = str(tmp_path)
    mk(r, "articles/x.md", "We made $10,000 this month\n")
    rc, out = run(r, "--json")
    assert rc == 1 and "UNMEASURED-NUMBER" in out
    mk(r, "articles/x.md", "We made $10,000 this month (https://aniccaai.com/open/)\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_money_number_in_internal_ledger_ignored(tmp_path):
    r = str(tmp_path)
    mk(r, "team/METRICS-TRUTH.md", "売上 $0 | RC overview\n")
    rc, out = run(r, "--json")
    assert rc == 0, out


def test_ratchet_accepts_baseline_and_fails_new(tmp_path):
    r = str(tmp_path)
    mk(r, "team/RULES.md", "## RULE A (2026-12-07) no jst\n")
    rc, out = run(r, "--update-baseline")
    assert rc == 0
    rc, out = run(r)
    assert rc == 0, out
    mk(r, "team/RULES.md", "## RULE A (2026-12-07) no jst\n## RULE B (2026-12-08) also no jst\n")
    rc, out = run(r)
    assert rc == 1 and "new=1" in out


def test_negation_does_not_match_inside_words(tmp_path):
    r = str(tmp_path)
    mk(r, "team/a.md", "SendToAgent wake, then keep writing the log\n")
    rc, out = run(r, "--json")
    assert rc == 1 and "SENDTOAGENT" in out
