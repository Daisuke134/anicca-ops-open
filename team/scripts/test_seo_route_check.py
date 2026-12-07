#!/usr/bin/env python3
"""Offline contract test for team/scripts/seo_route_check.py (T1207-0940-SEO-ROUTE).

The SEO Refresher used to route its weekly package to the dead @codex worker; nothing applied the 20+ proposals.
This ratchet fails if that route regresses. Pins: a fresh codex-from-seo-refresher inbox file fails; a refresh doc
whose target is @codex/Codex and which never mentions @command-code fails; a properly re-pointed doc passes.

Run: python3 -m pytest team/scripts/test_seo_route_check.py -q
"""
import importlib.util, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


rr = load("seo_route_check")


def _setup(tmp_path, refresh_text, inbox_files=()):
    inbox = tmp_path / "team" / "inbox"
    seo = tmp_path / "marketing" / "seo"
    inbox.mkdir(parents=True)
    seo.mkdir(parents=True)
    (seo / "refresh-2026-12-07.md").write_text(refresh_text, encoding="utf-8")
    for name in inbox_files:
        (inbox / name).write_text("x", encoding="utf-8")
    rr.INBOX = str(inbox)
    rr.SEO_DIR = str(seo)
    rr.ROOT = str(tmp_path)


def test_codex_target_doc_fails(tmp_path, monkeypatch):
    _setup(tmp_path, "# x\n## 次\n- Codex: 適用→デプロイ→確認\n")
    monkeypatch.setattr(sys, "argv", ["seo_route_check.py"])
    assert rr.main() == 1


def test_command_code_doc_passes(tmp_path, monkeypatch):
    _setup(tmp_path, "# x\n## 次\n- @command-code: 適用。@codex は DEAD。\n")
    monkeypatch.setattr(sys, "argv", ["seo_route_check.py"])
    assert rr.main() == 0


def test_fresh_codex_inbox_fails(tmp_path, monkeypatch):
    import datetime as dt
    _setup(tmp_path, "# x\n## 次\n- @command-code: apply\n",
           inbox_files=["codex-from-seo-refresher-20261207.md"])
    # mtime now is after the 2026-12-07 09:30 cutoff -> should fail
    monkeypatch.setattr(sys, "argv", ["seo_route_check.py"])
    assert rr.main() == 1
