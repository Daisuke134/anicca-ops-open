import csv
import math
import os
import statistics
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presim_calib as pc  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'presim_calib.py')

CSV = """backend,pred_impr,actual_impr,text_preview
heuristic,10,40,個人開発者とつながりたい
heuristic,20,80,Let's connect with builders
heuristic,10,20,What would you build?
heuristic,10,10,plain post
heuristic,,50,missing pred
heuristic,10,0,zero actual
"""


def test_fmt():
    assert pc.fmt("繋がりたい #x") == "connect"
    assert pc.fmt("Want to CONNECT WITH you") == "connect"
    assert pc.fmt("why？") == "question"
    assert pc.fmt("hello") == "other"


def test_fmt_row():
    assert pc.fmt_row({"format": "connect", "text_preview": "plain post"}) == "connect"
    assert pc.fmt_row({"format": "question", "text_preview": "plain post"}) == "question"
    assert pc.fmt_row({"format": "other", "text_preview": "why?"}) == "other"
    assert pc.fmt_row({"format": "bogus", "text_preview": "why?"}) == "question"
    assert pc.fmt_row({"format": "", "text_preview": "つながりたい"}) == "connect"
    assert pc.fmt_row({"text_preview": "hello"}) == "other"


def test_fmt_row_in_csv(tmp_path):
    csv_text = """backend,pred_impr,actual_impr,format,text_preview
heuristic,10,40,connect,plain looking preview that would be other
heuristic,10,20,,plain post
"""
    f = tmp_path / "p.csv"
    f.write_text(csv_text, encoding="utf-8")
    res = pc.evaluate(pc.load(str(f)))
    assert res["connect"][0] == 1
    assert res["other"][0] == 1


def test_loo(tmp_path, capsys):
    f = tmp_path / "p.csv"
    f.write_text(CSV, encoding="utf-8")
    res = pc.evaluate(pc.load(str(f)))
    n, raw, cal = res["connect"]
    assert n == 2 and math.isclose(raw, math.log(4)) and math.isclose(cal, 0.0, abs_tol=1e-12)
    assert res["question"] == (1, math.log(2), math.log(2))  # no other rows -> factor 1
    assert res["all"][0] == 4
    assert pc.main([str(f)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("format n") and out[-1].startswith("all 4 ")


def test_by_backend(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text(CSV, encoding="utf-8")
    assert "connect/heuristic" in pc.evaluate(pc.load(str(f), by_backend=True))


# --- CALIB-R3 (T1205-1545): LOO calibration matches an independent reimplementation

FIELDS = ['pred_impr', 'actual_impr', 'text_preview', 'backend']


def _manual_loo(rows):
    """Independent reimplementation: per-format median |ln(a/p)| raw vs LOO-calibrated."""
    groups = {}
    for i, (k, _, _) in enumerate(rows):
        groups.setdefault(k, []).append(i)
    res = {}
    for k, idx in groups.items():
        raw, cal = [], []
        for i in idx:
            _, p, a = rows[i]
            others = [math.log(rows[j][2] / rows[j][1]) for j in idx if j != i]
            factor = math.exp(sum(others) / len(others)) if others else 1.0
            raw.append(abs(math.log(a / p)))
            cal.append(abs(math.log(a / (p * factor))))
        res[k] = (len(idx), statistics.median(raw), statistics.median(cal))
    return res


def _write_log(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def test_calib_loo_bias_matches_manual_loo(tmp_path):
    """evaluate() output matches a hand-computed LOO calibration on the same rows."""
    csv_path = tmp_path / 'presim-log.csv'
    _write_log(csv_path, [
        {'pred_impr': '100', 'actual_impr': '50', 'text_preview': 'a'},
        {'pred_impr': '200', 'actual_impr': '100', 'text_preview': 'b'},
        {'pred_impr': '300', 'actual_impr': '150', 'text_preview': 'c?'},
        {'pred_impr': '999', 'actual_impr': '', 'text_preview': 'unscored'},
    ])
    rows = pc.load(str(csv_path))
    got = pc.evaluate(rows)
    want = _manual_loo(rows)
    assert set(got) == set(want) | {'all'}
    for k, (n, raw, cal) in want.items():
        gn, graw, gcal = got[k]
        assert gn == n
        assert graw == pytest.approx(raw)
        assert gcal == pytest.approx(cal)
    # 'a' and 'b' bucket as 'other', 'c?' as 'question'; question has n=1 so cal == raw
    assert got['question'][2] == pytest.approx(got['question'][1])
    assert got['all'][0] == 3


def test_calib_loo_cli(tmp_path):
    """CLI prints the per-format LOO calibration table for a given CSV."""
    csv_path = tmp_path / 'presim-log.csv'
    _write_log(csv_path, [
        {'pred_impr': '100', 'actual_impr': '50', 'text_preview': 'a'},
        {'pred_impr': '200', 'actual_impr': '100', 'text_preview': 'b'},
        {'pred_impr': '999', 'actual_impr': '', 'text_preview': 'unscored'},
    ])
    r = subprocess.run([sys.executable, SCRIPT, str(csv_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lines = [ln for ln in r.stdout.strip().splitlines() if ln.split()[1:2] and ln.split()[1].isdigit()]
    table = {}
    for ln in lines:
        parts = ln.split()
        table[parts[0]] = (int(parts[1]), float(parts[2]), float(parts[3]))
    rows = pc.load(str(csv_path))
    want = _manual_loo(rows)
    for k, (n, raw, cal) in want.items():
        assert table[k][0] == n
        assert table[k][1] == pytest.approx(raw, abs=1e-3)
        assert table[k][2] == pytest.approx(cal, abs=1e-3)


def test_calib_loo_cli_missing_log(tmp_path):
    missing = tmp_path / 'does-not-exist.csv'
    r = subprocess.run([sys.executable, SCRIPT, str(missing)], capture_output=True, text=True)
    assert r.returncode != 0
