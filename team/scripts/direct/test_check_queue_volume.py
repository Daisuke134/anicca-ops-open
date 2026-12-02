"""Pass/fail tests for check_queue_volume.py (self-contained, no network)."""
import datetime as dt, importlib.util, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("check_queue_volume", os.path.join(HERE, "check_queue_volume.py"))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

# Fixed "now": next 2 JST days are 2026-12-01 and 2026-12-02.
NOW = dt.datetime(2026, 11, 30, 23, 30, tzinfo=m.JST)
TODAY = "2026-12-01"
TOMORROW = "2026-12-02"


def yt_item(day, hour=12, status="queued", platform="youtube", i=0):
    return {"id": f"t{i}", "platform": platform, "status": status,
            "due_jst": f"{day} {hour:02d}:00", "source_url": "https://example.com/x"}


def write_queue(tmp_path, items):
    p = tmp_path / "direct-queue.json"
    p.write_text(json.dumps({"items": items}))
    return str(p)


def run(tmp_path, items):
    return m.main(["--queue", write_queue(tmp_path, items), "--now", NOW.isoformat()])


def filled():
    return [yt_item(TODAY, i=0), yt_item(TODAY, hour=13, i=1),
            yt_item(TOMORROW, i=2), yt_item(TOMORROW, hour=13, i=3)]


def test_pass_when_both_days_have_two(tmp_path):
    assert run(tmp_path, filled()) == 0


def test_fail_when_a_day_has_one(tmp_path):
    items = filled()[:-1]  # tomorrow only has 1
    assert run(tmp_path, items) == 1


def test_fail_when_a_day_has_zero(tmp_path):
    items = [yt_item(TODAY, i=i) for i in range(3)]
    assert run(tmp_path, items) == 1


def test_fail_on_empty_queue(tmp_path):
    assert run(tmp_path, []) == 1


def test_missing_queue_file_fails(tmp_path):
    assert m.main(["--queue", str(tmp_path / "nope.json"),
                   "--now", NOW.isoformat()]) == 1


def test_posted_and_other_platforms_do_not_count(tmp_path):
    items = ([yt_item(TODAY, status="posted"), yt_item(TODAY, platform="tiktok"),
              yt_item(TOMORROW, status="failed"), yt_item(TOMORROW, platform="instagram")]
             + filled())
    assert run(tmp_path, items) == 0


def test_items_outside_window_do_not_count(tmp_path):
    old = "2026-11-30"
    far = "2026-12-05"
    items = [yt_item(old, i=i) for i in range(5)] + [yt_item(far, i=10 + i) for i in range(5)]
    assert run(tmp_path, items) == 1


def test_malformed_due_jst_ignored(tmp_path):
    items = filled() + [{"platform": "youtube", "status": "queued", "due_jst": "garbage"}]
    assert run(tmp_path, items) == 0


def test_exactly_two_per_day_passes(tmp_path):
    items = [yt_item(TODAY, i=0), yt_item(TODAY, hour=13, i=1),
             yt_item(TOMORROW, i=2), yt_item(TOMORROW, hour=13, i=3)]
    assert run(tmp_path, items) == 0
