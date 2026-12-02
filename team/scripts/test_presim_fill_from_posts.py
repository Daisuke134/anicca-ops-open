import csv
import hashlib
import json

import presim_fill_from_posts as pf

HEADER = pf.REQUIRED
NOW = "2026-11-15T00:00:00+00:00"


def sha(text):
    return hashlib.sha1(text.encode()).hexdigest()[:10]


POSTS = {
    "data": [
        {"id": "5001", "created_at": "2026-11-10T00:00:00.000Z", "text": "AAA first line\nsecond line here",
         "public_metrics": {"impression_count": 500, "like_count": 12, "reply_count": 3}},
        {"id": "5002", "created_at": "2026-11-14T20:00:00.000Z", "text": "tooyoung",
         "public_metrics": {"impression_count": 99, "like_count": 1, "reply_count": 0}},
        {"id": "5003", "created_at": "2026-11-05T00:00:00.000Z",
         "text": "Bbb prefix match row text that is long enough to pass forty chars",
         "public_metrics": {"impression_count": 700, "like_count": 7, "reply_count": 2}},
        {"id": "5004", "created_at": "2026-11-05T00:00:00.000Z", "text": "dupdup shared prefix xxx",
         "public_metrics": {"impression_count": 800, "like_count": 8, "reply_count": 1}},
        {"id": "5005", "created_at": "2026-11-05T00:00:00.000Z", "text": "dupdup shared prefix yyy",
         "public_metrics": {"impression_count": 900, "like_count": 9, "reply_count": 4}},
        {"id": "5006", "created_at": "2026-11-01T00:00:00.000Z",
         "text": "posthoc row text that is also long enough to pass forty",
         "public_metrics": {"impression_count": 111, "like_count": 1, "reply_count": 0}},
    ]
}


def row(**kw):
    base = {k: "" for k in HEADER}
    base.update(kw)
    return base


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def test_sha_and_prefix_fill(tmp_path, capsys):
    posts = tmp_path / "posts.json"
    posts.write_text(json.dumps(POSTS))
    text_a = "AAA first line\nsecond line here"
    csv_path = tmp_path / "presim-log.csv"
    write_csv(csv_path, [
        row(ts_jst="2026-11-09 06:00", text_sha=sha(text_a), pred_impr="400", pred_likes="10"),
        row(ts_jst="2026-11-03 00:00",
            text_preview="Bbb prefix match row text that is long enough to pass forty chars",
            pred_impr="200", pred_likes="4"),
        row(ts_jst="2026-11-03 00:00", text_preview="dupdup shared prefix", pred_impr="50"),
        row(ts_jst="2026-11-05 00:00",  # prediction AFTER post 2026-11-01 -> post-hoc -> untouched
            text_preview="posthoc row text that is also long enough to pass forty", pred_impr="50"),
    ])
    assert pf.main([str(posts), "--csv", str(csv_path), "--now", NOW, "--write"]) == 0
    got = read_rows(csv_path)
    # sha match, 24h+ old
    assert got[0]["actual_impr"] == "500"
    assert got[0]["post_id"] == "5001"
    # prefix match (len>=40 chars against post text)
    assert got[1]["actual_impr"] == "700"
    # ambiguous shared prefix -> untouched
    assert got[2]["actual_impr"] == ""
    # prediction (2026-11-05) is AFTER post created_at 11-01 in ts but still earlier? ensure forecast rule
    # post created 2026-11-01 < prediction 2026-11-05 -> post-hoc -> untouched
    assert got[3]["actual_impr"] == ""


def test_forecast_must_precede_post(tmp_path):
    posts = tmp_path / "posts.json"
    posts.write_text(json.dumps(POSTS))
    csv_path = tmp_path / "presim-log.csv"
    # post created 2026-11-10T00:00Z = 09:00 JST; a prediction one minute earlier is a real forecast
    write_csv(csv_path, [row(ts_jst="2026-11-10 08:59",
                             text_sha=sha("AAA first line\nsecond line here"), pred_impr="400")])
    pf.main([str(posts), "--csv", str(csv_path), "--now", NOW, "--write"])
    assert read_rows(csv_path)[0]["actual_impr"] == "500"


def test_idempotent_and_dedupes_conflict_markers(tmp_path):
    posts = tmp_path / "posts.json"
    posts.write_text(json.dumps(POSTS))
    text_a = "AAA first line\nsecond line here"
    csv_path = tmp_path / "presim-log.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerow(row(ts_jst="2026-11-09 06:00", text_sha=sha(text_a), pred_impr="400"))
        f.write("<<<<<<< Updated upstream\n=======\n>>>>>>> Stashed changes\n")
        w.writerow(row(ts_jst="2026-11-09 06:00", text_sha=sha(text_a), pred_impr="400"))
    assert pf.main([str(posts), "--csv", str(csv_path), "--now", NOW, "--write"]) == 0
    first = csv_path.read_text()
    rows = read_rows(csv_path)
    assert len(rows) == 1  # duplicate collapsed, markers dropped
    assert rows[0]["actual_impr"] == "500"
    # idempotent
    assert pf.main([str(posts), "--csv", str(csv_path), "--now", NOW, "--write"]) == 0
    assert csv_path.read_text() == first


def test_calib_counts(tmp_path):
    posts = tmp_path / "posts.json"
    posts.write_text(json.dumps(POSTS))
    csv_path = tmp_path / "presim-log.csv"
    write_csv(csv_path, [
        row(ts_jst="2026-11-09 06:00", text_sha=sha("AAA first line\nsecond line here"), pred_impr="400"),
    ])
    rows = pf.dedupe(pf.read_rows(str(csv_path)))
    assert pf.calib(rows)["n"] == 0
    pf.fill(rows, pf.load_posts([str(posts)]), pf.parse_ts(NOW))
    got = pf.calib(rows)
    assert got["n"] == 1
    assert got["mae_log"] > 0
