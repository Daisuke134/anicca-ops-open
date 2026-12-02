#!/usr/bin/env python3
"""Contract test for team/capafy/fill_post_metrics.py (T1127-2300-CAPAFY-TT-METRICS).
Offline only: no network, no secrets. usage: python3 team/scripts/test_fill_post_metrics_capafy.py"""
import csv, importlib.util, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPEC = os.path.join(ROOT, "team", "capafy", "fill_post_metrics.py")


def load():
    spec = importlib.util.spec_from_file_location("fpm_capafy", SPEC)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_post_id_parser():
    m = load()
    cases = [
        ('{"id":"abc123"}', "abc123"),
        ('[{"postId":"p9"}]', "p9"),
        ('{"posts":[{"id":"n1"}]}', "n1"),
        ("not json", None),
        ('{"ok":true}', None),
        ("", None),
    ]
    for raw, exp in cases:
        assert m.post_id_from_response(raw) == exp, (raw, m.post_id_from_response(raw), exp)


def test_empty_posts_writes_header():
    m = load()
    d = tempfile.mkdtemp()
    m.POSTS = os.path.join(d, "POSTS.csv")   # absent
    m.OUT = os.path.join(d, "POST-METRICS.csv")
    assert m.main() == 0
    assert os.path.exists(m.OUT), "POST-METRICS.csv header must be created"
    with open(m.OUT, encoding="utf-8") as fh:
        header = fh.readline().strip()
    assert header == "ct,platform,views,likes,saves,read_at_jst", header


def test_matured_filter_and_append(monkeypatch_analytics=None):
    m = load()
    import datetime
    d = tempfile.mkdtemp()
    m.POSTS = os.path.join(d, "POSTS.csv")
    m.OUT = os.path.join(d, "POST-METRICS.csv")
    now = datetime.datetime.now(m.JST)
    old = (now - datetime.timedelta(hours=30)).strftime("%Y-%m-%d %H:%M")
    fresh = (now - datetime.timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
    with open(m.POSTS, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["created_jst", "slug", "agent_id", "ct", "platform", "integration",
                    "type", "when_utc", "postiz_response"])
        w.writerow([old, "s1", "1", "tt001", "tiktok", "i", "schedule", "u", '{"id":"pid-old"}'])
        w.writerow([fresh, "s2", "1", "tt002", "tiktok", "i", "schedule", "u", '{"id":"pid-fresh"}'])
    m.postiz_key = lambda: "dummy"
    m.read_analytics = lambda key, pid: {"views": 100, "likes": 5, "saves": 2}
    assert m.main() == 0
    with open(m.OUT, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1, rows            # fresh row skipped (<24h)
    assert rows[0]["ct"] == "tt001"
    assert rows[0]["views"] == "100" and rows[0]["likes"] == "5" and rows[0]["saves"] == "2"


if __name__ == "__main__":
    fails = 0
    for name, fn in [("post_id_parser", test_post_id_parser),
                     ("empty_posts_header", test_empty_posts_writes_header),
                     ("matured_append", test_matured_filter_and_append)]:
        try:
            fn(); print(f"PASS {name}")
        except Exception as e:
            fails += 1; print(f"FAIL {name}: {e}")
    sys.exit(1 if fails else 0)
