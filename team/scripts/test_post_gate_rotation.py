"""t169u: line-1 rotation (48h) and proof-set cap (2/day) for originals and quotes."""
import datetime as dt
import pytest
import post_gate as g

NOW = dt.datetime(2026, 11, 30, 8, 0, tzinfo=g.JST)


def intent(first_line, hours_ago, in_reply_to="", key="other"):
    t = NOW - dt.timedelta(hours=hours_ago)
    return {"account": "@diceai0", "first_line": first_line, "ts": t.timestamp(), "at": f"{t:%m-%d %H:%M}",
            "in_reply_to": in_reply_to, "key": key}


def post(text, hours_ago, pid="1"):
    t = (NOW - dt.timedelta(hours=hours_ago)).astimezone(dt.timezone.utc)
    return {"id": pid, "text": text, "created_at": t.strftime("%Y-%m-%dT%H:%M:%S.000Z")}


def run(text, posts=(), intents=(), in_reply_to=""):
    return g.x_dedup_check("@diceai0", text, list(posts), NOW, in_reply_to=in_reply_to, now=NOW, intents=list(intents))


LINE1 = "個人開発してる人とつながりたいです"


def test_original_reusing_first_line_within_48h_is_refused():
    with pytest.raises(g.Refused, match="first line reused"):
        run(LINE1 + "\n\n別の本文です。", intents=[intent(LINE1, 30)])


def test_first_line_older_than_48h_or_from_a_reply_is_allowed():
    run(LINE1 + "\n\n別の本文です。", intents=[intent(LINE1, 50), intent(LINE1, 2, in_reply_to="123")])


def test_replies_are_exempt_from_rotation():
    run(LINE1 + "\n\n返信です。", intents=[intent(LINE1, 3)], in_reply_to="999")


def test_third_use_of_a_number_set_in_24h_is_refused():
    posts = [post("Store page 384 views, 155 taps, 3 buys", 3, "a"), post("384 views then 155 taps", 6, "b")]
    with pytest.raises(g.Refused, match="proof set overused"):
        run("Again: 384 people saw it and 155 tapped.", posts=posts)


def test_second_use_of_a_number_set_is_allowed_and_dates_do_not_count():
    run("Again: 384 people saw it and 155 tapped.", posts=[post("384 views then 155 taps", 6, "b")])
    run("Followers 869 on 11/2, 1,727 on 11/29 in 2026", posts=[post("869 on 11/2 and 1,727 now", 2, "c"),
                                                                 post("Day 19: 2026 goal, 11/29", 1, "d")])
    assert g.proof_numbers("11/29 in 2026 we hit 1,727 and 0.0041") == {"1727", "0.0041"}


def test_clipboard_junk_is_refused():
    bad = "solana:BksqjaKyJqHV5qqbKyAgwZ66JhGKZc33rGkMyKjApump leak isn't features"
    with pytest.raises(g.Refused, match="clipboard junk"):
        g.content_safety_check("x", "@diceai0", bad)
    assert g.content_safety_check("x", "@diceai0", "Store page: 384 views, 10 taps. https://aniccaai.com/go/anicca?ct=x-a") == []
