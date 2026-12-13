"""Contract test for team/scripts/manager_chat_synth.py (T1213-1425-CHAT-SYNTH-MONITOR).

Offline only: an injected fake HTTP layer replaces the network, so no request ever
leaves the box. Locks the behaviour the P0 monitor depends on:

  1. guest auth parses {"token":...} and fails closed on a non-200 / missing token.
  2. a chat turn passes only on 200 + non-empty reply + latency within budget.
  3. run_once writes team/health JSON: last_ok, last_fail, consecutive_fails, p50/p95.
  4. consecutive_fails accumulates across runs and resets on a pass.
  5. the ALERT fires exactly at the 2nd consecutive fail (and hourly after), not on the 1st.
  6. percentile matches nearest-linear-interpolation reference values.
  7. the real fire_alert() appends one ACTIVITY line (Telegram off in the test).
  8. the ja + en + back-to-back turns are all sent (4 turns), and a slow turn FAILs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manager_chat_synth as m  # noqa: E402


class Fake:
    """Injectable HTTP layer. Set response per path; track calls."""

    def __init__(self, guest=(200, '{"token":"T"}'), chat=(200, '{"reply":"hi","backend":"x"}')):
        self.guest = guest
        self.chat = chat
        self.calls = []

    def post(self, url, body, headers=None, timeout=20):
        self.calls.append(("POST", url, body))
        if url.endswith("/auth/guest"):
            return self.guest
        if url.endswith("/manager/chat"):
            return self.chat
        raise AssertionError("unexpected POST " + url)

    def get(self, url, timeout=20):
        self.calls.append(("GET", url, None))
        return 200, '{"ok":true}'


def _clock_seq(values):
    it = iter(values)
    return lambda: next(it)


def test_origin_of_drops_api_without_double_slash():
    assert m.origin_of("https://anicca-production.up.railway.app/api") == \
        "https://anicca-production.up.railway.app"
    assert m.origin_of("https://anicca-production.up.railway.app/api/") == \
        "https://anicca-production.up.railway.app"
    # no /api suffix: unchanged
    assert m.origin_of("https://h.example") == "https://h.example"


def test_guest_token_ok_and_fail():
    f = Fake(guest=(200, '{"token":"abc"}'))
    assert m.guest_token("https://x/api", "dev", post=f.post) == "abc"
    with pytest.raises(m.SynthError):
        m.guest_token("https://x/api", "dev", post=Fake(guest=(503, "{}")).post)
    with pytest.raises(m.SynthError):
        m.guest_token("https://x/api", "dev", post=Fake(guest=(200, "{}")).post)


def test_send_chat_pass():
    f = Fake(chat=(200, '{"reply":"you are not alone"}'))
    clock = _clock_seq([0.0, 0.5])  # 500 ms
    r = m.send_chat("https://x/api", "T", "Feeling low", {"locale": "ja-JP"},
                    post=f.post, clock=clock, max_latency=10)
    assert r["ok"] and r["reason"] == "ok"
    assert r["status"] == 200 and r["ms"] == 500 and r["reply_len"] > 0


def test_send_chat_empty_reply_fails():
    r = m.send_chat("https://x/api", "T", "hi", {}, post=Fake(chat=(200, '{"reply":"  "}')).post,
                    clock=_clock_seq([0.0, 0.1]))
    assert not r["ok"] and r["reason"] == "empty_reply"


def test_send_chat_non_200_fails():
    r = m.send_chat("https://x/api", "T", "hi", {}, post=Fake(chat=(503, "{}")).post,
                    clock=_clock_seq([0.0, 0.1]))
    assert not r["ok"] and r["reason"] == "http_503"


def test_send_chat_slow_fails():
    clock = _clock_seq([0.0, 12.0])  # 12 s > 10 s budget
    r = m.send_chat("https://x/api", "T", "hi", {}, post=Fake().post, clock=clock, max_latency=10)
    assert not r["ok"] and r["reason"].startswith("slow_")


def test_percentile_reference():
    vals = [100, 200, 300, 400, 500]
    assert m.percentile(vals, 50) == 300
    assert m.percentile(vals, 95) == 480      # 4.8 between 400 and 500
    assert m.percentile([], 50) is None


def test_send_chat_transport_error_fails():
    r = m.send_chat("https://x/api", "T", "hi", {}, post=lambda *a, **k: (None, "TimeoutError: x"),
                    clock=_clock_seq([0.0, 0.1]))
    assert not r["ok"] and r["reason"] == "transport_error"


def test_run_once_pass_writes_state(tmp_path):
    state_path = str(tmp_path / "manager-chat.json")
    f = Fake()
    st = m.run_once(base="https://x/api", state_path=state_path, post=f.post,
                    get=f.get, warmup=True, alert_fn=None)
    assert st["_passed"] is True
    assert st["status"] == "ok" and st["consecutive_fails"] == 0
    assert st["last_ok"] and st["last_fail"] is None  # never failed yet, key present
    # four chat turns: ja, en, "Later", "Feeling low"
    chat_msgs = [b["message"] for (meth, url, b) in f.calls if url.endswith("/manager/chat")]
    assert chat_msgs == ["Feeling low", "Feeling low", "Later", "Feeling low"]
    # locales cover ja + en
    locs = [b["context"]["locale"] for (meth, url, b) in f.calls if url.endswith("/manager/chat")]
    assert "ja-JP" in locs and "en-US" in locs
    on_disk = json.loads(Path(state_path).read_text())
    assert on_disk["status"] == "ok" and on_disk["latency_ms"]["n"] == 4


def test_consecutive_fails_accumulate_and_reset(tmp_path):
    state_path = str(tmp_path / "manager-chat.json")
    fail = Fake(chat=(503, "{}"))
    st1 = m.run_once(base="https://x/api", state_path=state_path, post=fail.post,
                     get=fail.get, warmup=False, alert_fn=None)
    assert not st1["_passed"] and st1["consecutive_fails"] == 1
    st2 = m.run_once(base="https://x/api", state_path=state_path, post=fail.post,
                     get=fail.get, warmup=False, alert_fn=None)
    assert st2["consecutive_fails"] == 2
    ok = Fake()
    st3 = m.run_once(base="https://x/api", state_path=state_path, post=ok.post,
                     get=ok.get, warmup=False, alert_fn=None)
    assert st3["_passed"] and st3["consecutive_fails"] == 0


def test_alert_fires_at_second_fail_not_first(tmp_path):
    state_path = str(tmp_path / "manager-chat.json")
    fail = Fake(chat=(503, "{}"))
    fired = []
    alert = lambda text: (fired.append(text), {"activity": "appended"})[1]

    m.run_once(base="https://x/api", state_path=state_path, post=fail.post, get=fail.get,
               warmup=False, alert_fn=alert)
    assert fired == []                       # 1st fail: no alert
    m.run_once(base="https://x/api", state_path=state_path, post=fail.post, get=fail.get,
               warmup=False, alert_fn=alert)
    assert len(fired) == 1                   # 2nd fail: alert
    assert "2 consecutive FAILs" in fired[0] and "P0" in fired[0]


def test_alert_repeats_hourly_not_every_run(tmp_path):
    state_path = str(tmp_path / "manager-chat.json")
    fail = Fake(chat=(503, "{}"))
    fired = []
    alert = lambda text: (fired.append(text), {})[1]
    for _ in range(3):
        m.run_once(base="https://x/api", state_path=state_path, post=fail.post, get=fail.get,
                   warmup=False, alert_fn=alert)
    assert len(fired) == 1                   # 3rd fail (not a multiple of 12): still 1 alert
    for _ in range(9):                       # reach 12
        m.run_once(base="https://x/api", state_path=state_path, post=fail.post, get=fail.get,
                   warmup=False, alert_fn=alert)
    assert len(fired) == 2                   # alert again at the 12th


def test_guest_auth_failure_marks_fail(tmp_path):
    state_path = str(tmp_path / "manager-chat.json")
    f = Fake(guest=(401, "{}"))
    st = m.run_once(base="https://x/api", state_path=state_path, post=f.post, get=f.get,
                    warmup=False, alert_fn=None)
    assert not st["_passed"] and st["last_error"] == "guest_auth_http_401"


def test_fire_alert_appends_activity_and_skips_tg(tmp_path):
    act = tmp_path / "ACTIVITY.md"
    res = m.fire_alert("mascot silent test", activity_path=str(act), tg=False)
    assert res["activity"] == "appended" and res["telegram"] == "skipped"
    body = act.read_text()
    assert "@command-code | ALERT | mascot silent test" in body
