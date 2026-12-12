#!/usr/bin/env python3
"""Offline contract test for T1212-1500-COLDMAIL-EVAL-WIRE.

Proves two things stay wired:
  1. team/scripts/cold_email_daily_report.py builds a due list + calibration (Brier, reply rate by link_count)
     and keeps an idempotent per-day history row, with no recipient address in its output.
  2. team/scripts/build_ontology.py ingests team/data/cold-email-interventions.jsonl as Stimulus/Response/Being
     nodes wired to the Gmail channel, text modality, the being_id hash and the logged outcome.

Stdlib + pytest only, no network.
"""
import datetime as dt
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TEAM = os.path.dirname(HERE)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ce_report = _load("cold_email_daily_report", os.path.join(HERE, "cold_email_daily_report.py"))
ce = ce_report.ce


def _rows(path):
    rows = [
        {"id": "ce-a", "being_id": "being-aaaa", "recipient_domain": "x.edu", "channel": "gmail", "modality": "text",
         "link_count": 0, "template_family": "t0", "mail_host": "google", "outcome": "replied_positive",
         "predicted_reply_prob": 0.2, "predicted_meeting_prob": 0.05, "sent_at": "2026-12-01 10:00",
         "resolved_at": "2026-12-03 09:00", "split": "eval"},
        {"id": "ce-b", "being_id": "being-bbbb", "recipient_domain": "y.com", "channel": "gmail", "modality": "text",
         "link_count": 3, "template_family": "t3", "mail_host": "google", "outcome": "no_reply_14d",
         "predicted_reply_prob": 0.2, "predicted_meeting_prob": 0.05, "sent_at": "2026-11-01 10:00",
         "resolved_at": "2026-11-20 09:00", "split": "train"},
        {"id": "ce-c", "being_id": "being-cccc", "recipient_domain": "z.ai", "channel": "gmail", "modality": "text",
         "link_count": 1, "template_family": "t1", "mail_host": "generic", "outcome": "pending",
         "predicted_reply_prob": 0.1, "predicted_meeting_prob": 0.02, "sent_at": "2026-12-07 10:00",
         "resolved_at": None, "split": "eval"},
    ]
    ce.save(ce.Path(path), rows)


def test_selftest_passes():
    assert ce_report.selftest() == 0


def test_due_and_calibration(tmp_path):
    rp = str(tmp_path / "rows.jsonl")
    _rows(rp)
    d = ce_report.build(rp, dt.datetime(2026, 12, 12, 12, 0, tzinfo=ce.JST))
    assert [x["id"] for x in d["due"]] == ["ce-c"]
    assert d["due"][0]["needs"] == "+4d"
    r = d["report"]
    assert r["finalized_scored"] == 2
    assert r["brier_reply"] == round(((0.2 - 1) ** 2 + (0.2 - 0) ** 2) / 2, 4)
    assert r["reply_rate_by_link_count"]["0"]["reply_rate"] == 1.0
    assert r["reply_rate_by_link_count"]["2+"]["reply_rate"] == 0.0


def test_markdown_has_no_address(tmp_path):
    rp = str(tmp_path / "rows.jsonl")
    _rows(rp)
    md = ce_report.render_markdown(ce_report.build(rp, dt.datetime(2026, 12, 12, tzinfo=ce.JST)))
    assert "link_count" in md and "Brier (reply)" in md and "Due now" in md
    assert "z.ai" in md  # the due row's domain (domain only)
    assert "@x.edu" not in md and "@y.com" not in md and "@z.ai" not in md  # never a full address


def test_history_idempotent_per_day(tmp_path):
    rp = str(tmp_path / "rows.jsonl")
    _rows(rp)
    hist = str(tmp_path / "hist.csv")
    d = ce_report.build(rp, dt.datetime(2026, 12, 12, 8, 0, tzinfo=ce.JST))
    ce_report._write_history_row(d, hist)
    d2 = ce_report.build(rp, dt.datetime(2026, 12, 12, 20, 0, tzinfo=ce.JST))
    ce_report._write_history_row(d2, hist)
    lines = [l for l in open(hist, encoding="utf-8").read().splitlines() if l.strip()]
    assert len(lines) == 2  # header + exactly one row for 2026-12-12


def test_ontology_ingests_cold_email():
    data = os.path.join(TEAM, "data", "cold-email-interventions.jsonl")
    if not os.path.exists(data):
        return  # nothing to ingest yet
    bo = _load("build_ontology", os.path.join(HERE, "build_ontology.py"))
    g = bo.build()
    cold = [o for o in g.objects.values() if o["type"] == "Stimulus" and o["id"].startswith("stimulus:cold-email:")]
    assert cold, "no cold-email Stimulus nodes built"
    resp = {o["id"] for o in g.objects.values() if o["type"] == "Response" and o["id"].startswith("response:cold-email:")}
    beings = {o["id"] for o in g.objects.values() if o["type"] == "Being" and o["id"].startswith("being:cold-email:")}
    links = {(l["type"], l["from"], l["to"]) for l in g.links}
    for s in cold:
        assert ("USES_MODALITY", s["id"], "modality:text") in links
        assert ("DELIVERS_VIA", s["id"], "channel:gmail:owner") in links
        assert any(l[0] == "ELICITED" and l[1] == s["id"] and l[2] in resp for l in links)
        assert any(l[0] == "TARGETS" and l[1] == s["id"] and l[2] in beings for l in links)
    assert g.validate()
