import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "holdout_grow.py"
spec = importlib.util.spec_from_file_location("holdout_grow", SCRIPT)
holdout_grow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(holdout_grow)


def _post(**overrides):
    post = {"views": 100, "likes": 1, "replies": 0, "reposts": 0}
    post.update(overrides)
    return post


class TestPostType:
    def test_no_type_fields_is_unknown(self):
        assert holdout_grow.post_type(_post()) == "unknown"

    def test_in_reply_to_is_reply(self):
        assert holdout_grow.post_type(_post(in_reply_to="123")) == "reply"
        assert holdout_grow.post_type(_post(in_reply_to_status_id="123")) == "reply"

    def test_referenced_tweets_replied_to(self):
        post = _post(referenced_tweets=[{"type": "replied_to", "id": "1"}])
        assert holdout_grow.post_type(post) == "reply"

    def test_referenced_tweets_quoted(self):
        post = _post(referenced_tweets=[{"type": "quoted", "id": "1"}])
        assert holdout_grow.post_type(post) == "quote"

    def test_referenced_tweets_retweeted(self):
        post = _post(referenced_tweets=[{"type": "retweeted", "id": "1"}])
        assert holdout_grow.post_type(post) == "retweet"

    def test_empty_referenced_tweets_is_original(self):
        assert holdout_grow.post_type(_post(referenced_tweets=[])) == "original"

    def test_retweet_wins_over_quote_and_reply(self):
        post = _post(
            in_reply_to="9",
            referenced_tweets=[
                {"type": "quoted", "id": "1"},
                {"type": "retweeted", "id": "2"},
            ],
        )
        assert holdout_grow.post_type(post) == "retweet"


class TestBuildRecords:
    def _data(self):
        return {
            "posts": {
                "1": _post(referenced_tweets=[]),
                "2": _post(in_reply_to="0"),
                "3": _post(),
                "4": _post(referenced_tweets=[{"type": "quoted", "id": "9"}]),
            }
        }

    def test_emits_post_type(self):
        records = holdout_grow.build_records(self._data())
        by_id = {r["id"]: r for r in records}
        assert by_id["1"]["post_type"] == "original"
        assert by_id["2"]["post_type"] == "reply"
        assert by_id["3"]["post_type"] == "unknown"
        assert by_id["4"]["post_type"] == "quote"

    def test_originals_only_filters(self):
        records = holdout_grow.build_records(self._data(), originals_only=True)
        assert [r["id"] for r in records] == ["1"]
        assert all(r["post_type"] == "original" for r in records)

    def test_default_keeps_all(self):
        assert len(holdout_grow.build_records(self._data())) == 4


class TestMain:
    def _write_metrics(self, tmp_path, data):
        metrics = tmp_path / "x-post-metrics.json"
        metrics.write_text(json.dumps(data), encoding="utf-8")
        return metrics

    def test_main_writes_post_type_and_runs_bench(
        self, tmp_path, monkeypatch
    ):
        metrics = self._write_metrics(
            tmp_path,
            {
                "posts": {
                    "1": _post(referenced_tweets=[]),
                    "2": _post(in_reply_to="0"),
                }
            },
        )
        output = tmp_path / "out" / "holdout.jsonl"
        bench = tmp_path / "bench.py"
        bench.write_text("# stub\n", encoding="utf-8")

        monkeypatch.setattr(holdout_grow, "METRICS", metrics)
        monkeypatch.setattr(holdout_grow, "OUTPUT", output)
        monkeypatch.setattr(holdout_grow, "BENCH", bench)
        calls = []
        monkeypatch.setattr(
            holdout_grow.subprocess,
            "run",
            lambda *a, **k: calls.append(a) or type("R", (), {"returncode": 0})(),
        )
        monkeypatch.setattr(sys, "argv", ["holdout_grow.py"])

        holdout_grow.main()

        lines = [json.loads(line) for line in output.read_text().splitlines()]
        assert len(lines) == 2
        assert {r["post_type"] for r in lines} == {"original", "reply"}
        assert calls, "bench subprocess was not invoked"

    def test_main_originals_only_flag(
        self, tmp_path, monkeypatch
    ):
        metrics = self._write_metrics(
            tmp_path,
            {
                "posts": {
                    "1": _post(referenced_tweets=[]),
                    "2": _post(in_reply_to="0"),
                }
            },
        )
        output = tmp_path / "holdout.jsonl"
        bench = tmp_path / "bench.py"
        bench.write_text("# stub\n", encoding="utf-8")

        monkeypatch.setattr(holdout_grow, "METRICS", metrics)
        monkeypatch.setattr(holdout_grow, "OUTPUT", output)
        monkeypatch.setattr(holdout_grow, "BENCH", bench)
        monkeypatch.setattr(
            holdout_grow.subprocess, "run", lambda *a, **k: None
        )
        monkeypatch.setattr(sys, "argv", ["holdout_grow.py", "--originals-only"])

        holdout_grow.main()

        lines = [json.loads(line) for line in output.read_text().splitlines()]
        assert len(lines) == 1
        assert lines[0]["post_type"] == "original"
