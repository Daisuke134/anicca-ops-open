import json
import sqlite3

import manager_journal_count as m


def _db(tmp_path, rows):
    p = tmp_path / "cases.db"
    db = sqlite3.connect(p)
    db.execute("CREATE TABLE cases (subject TEXT, id TEXT, body TEXT, PRIMARY KEY(subject,id))")
    for i, (subj, body) in enumerate(rows):
        db.execute("INSERT INTO cases VALUES (?,?,?)", (subj, str(i), body))
    db.commit()
    db.close()
    return p


def test_counts(tmp_path):
    rows = [
        ("s1", json.dumps({"managerbench_case": {"assigned_probability": 0.4},
                           "observations": [{"in_window": True}]})),
        ("s1", json.dumps({"managerbench_case": {"assigned_probability": 0},
                           "observations": []})),
        ("s2", json.dumps({"assigned_probability": 0.7, "managerbench_case": {},
                           "observations": [{"in_window": False}]})),
        ("s3", json.dumps({"legacy": True})),
        ("s4", "not json"),
    ]
    out = m.count_sqlite(_db(tmp_path, rows))
    assert out == {"rows": 5, "with_managerbench_case": 3, "with_valid_propensity": 2,
                   "with_in_window_observation": 1, "subjects": 2}


def test_pg_unknown_without_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert m.count_pg() is None


def test_bool_is_not_probability():
    assert not m._valid_p(True)
    assert m._valid_p(1.0)
