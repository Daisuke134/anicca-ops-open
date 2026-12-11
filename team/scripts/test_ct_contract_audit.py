import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import ct_contract_audit as a


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def test_classify():
    assert a.classify("tiktok_anicca_buddha_bio") == "preserved"
    assert a.classify("abc") == "weak"
    assert a.classify("a" * 65) == "collapsed"
    assert a.classify('a"><script>') == "collapsed"


def test_extraction_stops_at_delimiters(tmp_path):
    _write(tmp_path, "x.md",
           "https://aniccaai.com/go/anicca?ct=tiktok_anicca_buddha_bio) and "
           "https://aniccaai.com/go/anicca?ct=web_quotes&pt=93486075 ")
    pairs = list(a.iter_ct_links([str(tmp_path)]))
    cts = {ct for _, ct in pairs}
    assert cts == {"tiktok_anicca_buddha_bio", "web_quotes"}


def test_direct_app_store_link_ignored(tmp_path):
    _write(tmp_path, "x.md", "https://apps.apple.com/app/id1?ct=v1&amp;mt=8")
    assert list(a.iter_ct_links([str(tmp_path)])) == []


def test_audit_collapsed_fails(tmp_path):
    _write(tmp_path, "good.md", "https://aniccaai.com/go/anicca?ct=instagram_anicca.en_bio")
    _write(tmp_path, "bad.md", "https://aniccaai.com/go/anicca?ct=" + "z" * 70)
    res = a.audit([str(tmp_path)])
    assert res["collapsed"] == 1 and res["preserved"] == 1
    assert res["conformant"] is False


def test_audit_clean_passes(tmp_path):
    _write(tmp_path, "ok.md", "https://aniccaai.com/go/anicca?ct=tt_jp")
    res = a.audit([str(tmp_path)])
    assert res["collapsed"] == 0 and res["conformant"] is True


def test_weak_counted_separately(tmp_path):
    _write(tmp_path, "w.md", "https://aniccaai.com/go/anicca?ct=test")
    res = a.audit([str(tmp_path)])
    assert res["weak"] == 1 and res["collapsed"] == 0 and res["conformant"] is True


def test_record_idempotent_per_day(tmp_path):
    csv_path = tmp_path / "ct.csv"
    res = {"audited_at": "2026-12-11T05:00:00+00:00", "links": 1, "unique_ct": 1,
           "preserved": 1, "weak": 0, "collapsed": 0}
    a.record(str(csv_path), res)
    a.record(str(csv_path), res)
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 1 and rows[0]["date_utc"] == "2026-12-11"


def test_main_exit_codes(tmp_path, capsys):
    _write(tmp_path, "bad.md", "https://aniccaai.com/go/anicca?ct=" + "z" * 70)
    assert a.main(["--root", str(tmp_path)]) == 1
    _write(tmp_path, "bad.md", "https://aniccaai.com/go/anicca?ct=tt_jp")
    assert a.main(["--root", str(tmp_path)]) == 0
