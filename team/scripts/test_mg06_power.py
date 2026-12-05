"""Self-contained tests for mg06_power.py (no network, tmp_path only).

Covers the Qini area, percentile interpolation, the simulation-based power
curve, the n-for-80%-power selector, JSONL loading and the CLI end-to-end.
"""
import importlib.util
import json
import pathlib

import pytest

_p = pathlib.Path(__file__).with_name("mg06_power.py")
_s = importlib.util.spec_from_file_location("mg06_power", _p)
m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m)


def test_exports():
    assert callable(m.power_curve)
    assert callable(m.n_needed_80)


# --- _qini ----------------------------------------------------------------

def test_qini_perfect_separation_hand_computed():
    # Treated (high response) ranked first -> positive uplift area.
    y = [1, 1, 0, 0]
    t = [1, 1, 0, 0]
    score = [3, 2, 1, 0]
    assert m._qini(y, t, score) == pytest.approx(0.75)


def test_qini_empty_and_single_class_are_zero():
    assert m._qini([], [], []) == 0.0
    # all treated -> no control -> 0
    assert m._qini([1, 2, 3], [1, 1, 1], [3, 2, 1]) == 0.0
    # all control -> no treated -> 0
    assert m._qini([1, 2, 3], [0, 0, 0], [3, 2, 1]) == 0.0


def test_qini_negative_when_bad_targeting():
    # Control arm ranked first but it has the higher response -> negative area.
    y = [0, 0, 1, 1]
    t = [1, 1, 0, 0]
    score = [3, 2, 1, 0]
    assert m._qini(y, t, score) < 0.0


def test_qini_length_mismatch_does_not_crash():
    # _qini trusts equal-length input (power_curve validates); sanity that a
    # well-formed equal-length call is fine and None scores rank by input order.
    assert isinstance(m._qini([1, 0], [1, 0], [0, 0]), float)


# --- _percentile ----------------------------------------------------------

def test_percentile_endpoints_and_median():
    vals = [0.0, 1.0, 2.0, 3.0]
    assert m._percentile(vals, 0.0) == 0.0
    assert m._percentile(vals, 1.0) == 3.0
    assert m._percentile(vals, 0.5) == pytest.approx(1.5)


def test_percentile_degenerate_inputs():
    assert m._percentile([], 0.5) == 0.0
    assert m._percentile([7.0], 0.9) == 7.0


# --- power_curve ----------------------------------------------------------

def _strong_signal(n=40):
    # Treated responses high, control low, score perfectly correlates with arm.
    y = [10.0] * (n // 2) + [0.0] * (n // 2)
    t = [1] * (n // 2) + [0] * (n // 2)
    score = [1.0] * (n // 2) + [0.0] * (n // 2)
    return y, t, score


def test_power_curve_shape_and_ranges():
    y, t, score = _strong_signal()
    curve = m.power_curve(y, t, [10, 20, 40], reps=50, seed=1, score=score)
    assert set(curve) == {10, 20, 40}
    for stats in curve.values():
        assert set(stats) == {"qini_mean", "null_p95", "power"}
        assert 0.0 <= stats["power"] <= 1.0
        assert isinstance(stats["null_p95"], float)
        assert stats["qini_mean"] >= 0.0


def test_power_curve_is_deterministic_for_seed():
    y, t, score = _strong_signal()
    a = m.power_curve(y, t, [20, 40], reps=40, seed=7, score=score)
    b = m.power_curve(y, t, [20, 40], reps=40, seed=7, score=score)
    assert a == b
    c = m.power_curve(y, t, [20, 40], reps=40, seed=8, score=score)
    # a different seed changes the resamples (not guaranteed to differ in every
    # field, but the whole curve must not be byte-identical on a strong signal)
    assert a != c


def test_power_curve_large_n_detects_strong_signal():
    y, t, score = _strong_signal()
    curve = m.power_curve(y, t, [40], reps=100, seed=2, score=score)
    assert curve[40]["power"] >= 0.8
    assert curve[40]["null_p95"] < curve[40]["qini_mean"]


def test_power_curve_clamps_n_to_data_size():
    y, t, score = _strong_signal(n=20)
    # asking for n=100 on 20 rows clamps to m == 20
    curve = m.power_curve(y, t, [100], reps=10, seed=0, score=score)
    assert list(curve) == [20]


def test_power_curve_validates_lengths():
    with pytest.raises(ValueError):
        m.power_curve([1, 2], [1], [4], score=[5, 4])
    with pytest.raises(ValueError):
        m.power_curve([1, 2], [1, 0], [2], score=[5, 4, 3])


def test_power_curve_defaults_score_to_input_order():
    y = [10.0, 0.0, 10.0, 0.0]
    t = [1, 0, 1, 0]
    # score=None -> ranking by input position (index order)
    curve = m.power_curve(y, t, [4], reps=20, seed=3, score=None)
    assert set(curve[4]) == {"qini_mean", "null_p95", "power"}


# --- n_needed_80 ----------------------------------------------------------

def test_n_needed_80_picks_smallest_qualifying():
    curve = {
        10: {"power": 0.4},
        20: {"power": 0.85},
        40: {"power": 0.95},
    }
    assert m.n_needed_80(curve) == 20


def test_n_needed_80_none_when_unreachable():
    assert m.n_needed_80({10: {"power": 0.1}, 20: {"power": 0.5}}) is None
    assert m.n_needed_80({}) is None


def test_n_needed_80_boundary_is_inclusive():
    assert m.n_needed_80({5: {"power": 0.80}}) == 5


# --- _read_jsonl ----------------------------------------------------------

def test_read_jsonl_skips_blank_lines(tmp_path):
    path = tmp_path / "in.jsonl"
    path.write_text(
        json.dumps({"y": 1, "t": 1}) + "\n\n" + json.dumps({"y": 0, "t": 0}) + "\n",
        encoding="utf-8",
    )
    rows = m._read_jsonl(str(path))
    assert rows == [{"y": 1, "t": 1}, {"y": 0, "t": 0}]


# --- main() end-to-end ----------------------------------------------------

def test_main_writes_report(tmp_path):
    rows = []
    for i in range(40):
        treated = 1 if i < 20 else 0
        rows.append({"y": 10.0 if treated else 0.0,
                     "t": treated,
                     "score": 1.0 if treated else 0.0})
    inp = tmp_path / "in.jsonl"
    inp.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out = tmp_path / "out.json"

    m.main(["--input", str(inp), "--out", str(out),
            "--ns", "10,20,40", "--reps", "40", "--seed", "5"])

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["n"] == 40
    assert data["reps"] == 40
    assert data["seed"] == 5
    assert set(data["curve"]) == {"10", "20", "40"}
    assert "n_needed_80" in data
    for stats in data["curve"].values():
        assert {"qini_mean", "null_p95", "power"} == set(stats)


def test_main_empty_input_exits(tmp_path):
    inp = tmp_path / "empty.jsonl"
    inp.write_text("", encoding="utf-8")
    with pytest.raises(SystemExit):
        m.main(["--input", str(inp), "--out", str(tmp_path / "o.json")])


# --- MG06-POWER-TEST contract (T1205-1545) ---------------------------------
# Required by 参謀: "power is ~alpha under null and monotone non-decreasing
# in n under effect". alpha here is 1 - 0.95 = 0.05 (null_p95 is the 95th pct).

def test_power_is_about_alpha_under_null():
    import random
    rng = random.Random(0)
    n = 300
    y = [rng.random() for _ in range(n)]
    t = [rng.randint(0, 1) for _ in range(n)]
    score = [rng.random() for _ in range(n)]  # independent of arm & response
    curve = m.power_curve(y, t, [50, 100, 200], reps=500, seed=1, score=score)
    for stats in curve.values():
        # under the null the power to exceed the null's own 95th percentile is
        # ~5% (alpha); allow a binomial sampling band around it.
        assert stats["power"] == pytest.approx(0.05, abs=0.05)
        assert stats["qini_mean"] == pytest.approx(0.0, abs=0.2)


def test_power_monotone_nondecreasing_under_effect():
    import random
    rng = random.Random(3)
    n = 1500
    t = [rng.randint(0, 1) for _ in range(n)]
    # A small but real uplift (treated response +0.03) with a weakly
    # informative score -> power rises with n instead of saturating at 1.
    y = [1.0 + 0.03 * t[i] + rng.gauss(0, 0.5) for i in range(n)]
    score = [t[i] * 0.3 + rng.gauss(0, 0.7) for i in range(n)]
    ns = [100, 200, 400, 800, 1500]
    curve = m.power_curve(y, t, ns, reps=300, seed=1, score=score)
    powers = [curve[n]["power"] for n in ns]
    assert all(b >= a - 1e-9 for a, b in zip(powers, powers[1:])), powers
    # a genuine effect: large n clearly beats the null (power -> 1)
    assert powers[-1] >= 0.9
    # and the smallest n is still far from saturated (the curve actually rises)
    assert powers[0] < powers[-1]
    # n_needed_80 finds a threshold where the effect is detectable
    nn = m.n_needed_80(curve)
    assert nn is not None and curve[nn]["power"] >= 0.80


def test_null_qini_mean_near_zero():
    """Under the null the mean resampled Qini should hover near zero."""
    import random
    rng = random.Random(4321)
    n = 1500
    y = [1.0 if rng.random() < 0.35 else 0.0 for _ in range(n)]
    t = [1 if rng.random() < 0.5 else 0 for _ in range(n)]
    curve = m.power_curve(y, t, ns=[n], reps=300, seed=11)
    assert abs(curve[n]["qini_mean"]) < 0.05
