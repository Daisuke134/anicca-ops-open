#!/usr/bin/env python3
"""Offline contract test for team/scripts/seo_apply_queue.py + seo_apply.py (T1207-0940-SEO-ROUTE).

Pins the SEO apply pipeline that replaced the dead @codex route:
  - the queue parses every `### N. /url — field` section of a refresh doc and keeps find/replace verbatim,
  - a JSON-backed post yields the exact `title`/`description` value (the ' | Anicca Articles' suffix stripped),
  - the applier writes the value, is idempotent ('already'), and REFUSES drift (never overwrites a newer change),
  - `--check` fails when proposals are open and nothing shipped in the SLA window, passes once SEO-APPLIED exists.

Run: python3 -m pytest team/scripts/test_seo_apply_queue.py -q
"""
import importlib.util, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
import pytest


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


qe = load("seo_apply_queue")
ap = load("seo_apply")


def make_site(tmp_path, slug, payload):
    root = tmp_path / "site" / "apps" / "landing" / "data" / "research"
    root.mkdir(parents=True)
    (root / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return str(tmp_path / "site")


def test_find_replace_block_parsed_verbatim():
    body = ("Why: x\n\nfind:\n```\n<title>Old | Anicca Articles</title>\n```\n\n"
            "replace:\n```\n<title>New | Anicca Articles</title>\n```\n")
    blocks = qe.blocks_of(body)
    assert len(blocks) == 1
    assert "Old | Anicca Articles" in blocks[0]["find"]
    assert "New | Anicca Articles" in blocks[0]["replace"]


def test_diff_fence_parsed():
    body = "```diff\n-<title>Old</title>\n+<title>New</title>\n```\n"
    blocks = qe.blocks_of(body)
    assert blocks == [{"find": "<title>Old</title>", "replace": "<title>New</title>"}]


def test_json_value_strips_anicca_suffix():
    blocks = [{"find": "<title>Old Title | Anicca Articles</title>",
               "replace": "<title>New Title | Anicca Articles</title>"}]
    f = qe.entry_block_fields(blocks)
    assert f["json_key"] == "title"
    assert f["json_find_value"] == "Old Title"
    assert f["json_replace_value"] == "New Title"


def test_section_regex_matches_both_heading_shapes():
    text = ("### 1. /blog/a — title\nbody1\n"
            "## 2. `/en` — ブランド名検索向けに社名を先に\nbody2\n")
    urls = [m.group(1) for m in qe.SECTION.finditer(text)]
    assert urls == ["/blog/a", "/en"]


def test_manager_blog_is_canonical_not_data_research():
    src, kind = qe.source_hint("/blog/manager-radiant-societies-field-guide-en")
    assert src is None and kind == "canonical-manager"


def test_apply_writes_then_already_then_refuses_drift(tmp_path):
    site = make_site(tmp_path, "post", {"slug": "post", "title": "Old Title"})
    e = {"url": "/blog/post", "source_kind": "json", "needs_manual": False,
         "source_file": "apps/landing/data/research/post.json",
         "json_key": "title", "json_find_value": "Old Title", "json_replace_value": "New Title"}
    r1 = ap.apply_json_entry(site, e, write=True)
    assert r1["state"] == "applied"
    written = json.load(open(os.path.join(site, "apps/landing/data/research/post.json")))
    assert written["title"] == "New Title"
    r2 = ap.apply_json_entry(site, e, write=True)
    assert r2["state"] == "already"
    # someone changes it again -> applier must NOT overwrite
    p = os.path.join(site, "apps/landing/data/research/post.json")
    json.dump({"slug": "post", "title": "Someone Else"}, open(p, "w"))
    r3 = ap.apply_json_entry(site, e, write=True)
    assert r3["state"] == "skip" and "drift" in r3["reason"]
    assert json.load(open(p))["title"] == "Someone Else"


def test_create_description_allowed_when_key_absent(tmp_path):
    site = make_site(tmp_path, "post", {"slug": "post", "title": "T"})  # no description key
    e = {"url": "/blog/post", "source_kind": "json", "needs_manual": False,
         "source_file": "apps/landing/data/research/post.json",
         "json_key": "description", "json_find_value": "whatever", "json_replace_value": "Fresh desc"}
    r = ap.apply_json_entry(site, e, write=True)
    assert r["state"] == "applied"


def test_check_fails_without_ship_and_passes_with_it(tmp_path, monkeypatch):
    site = make_site(tmp_path, "post", {"slug": "post", "title": "Old Title"})
    tmp_root = tmp_path
    (tmp_root / "marketing" / "seo").mkdir(parents=True)
    (tmp_root / "marketing" / "seo" / "refresh-2026-12-07.md").write_text(
        "### 1. /blog/post — title\nfind:\n```\n<title>Old Title</title>\n```\n"
        "replace:\n```\n<title>New Title</title>\n```\n", encoding="utf-8")
    (tmp_root / "team" / "state").mkdir(parents=True)
    monkeypatch.setattr(qe, "ROOT", str(tmp_root))
    monkeypatch.setattr(qe, "SEO_DIR", str(tmp_root / "marketing" / "seo"))
    monkeypatch.setattr(qe, "QUEUE", str(tmp_root / "team" / "state" / "SEO-APPLY-QUEUE.json"))
    act = tmp_root / "team" / "ACTIVITY.md"
    monkeypatch.setattr(qe, "ACTIVITY", str(act))
    q = qe.build(site)
    json.dump(q, open(qe.QUEUE, "w"))
    assert q["total"] == 1 and q["ready"] == 1
    # no SEO-APPLIED yet -> check fails (rc 1)
    monkeypatch.setattr(sys, "argv", ["seo_apply_queue.py", "--check"])
    rc = qe.main()
    assert rc == 1
    # add a recent SEO-APPLIED activity line -> passes
    import datetime as dt
    now = qe.now_jst()
    act.write_text(f"{now.strftime('%Y-%m-%d %H:%M')} JST | command-code | DONE | SEO-APPLIED /blog/post\n",
                   encoding="utf-8")
    rc2 = qe.main()
    assert rc2 == 0
