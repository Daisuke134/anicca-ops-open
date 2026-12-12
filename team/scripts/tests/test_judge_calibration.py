import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from judge_calibration import calibrate, corrected_rate, split_of, wilson_lower


def rows(tp, fn, tn, fp, source="human"):
    return (
        [{"human": "pass", "judge": "pass", "label_source": source}] * tp
        + [{"human": "pass", "judge": "fail", "label_source": source}] * fn
        + [{"human": "fail", "judge": "fail", "label_source": source}] * tn
        + [{"human": "fail", "judge": "pass", "label_source": source}] * fp
    )


def test_gate_passes_at_090_both():
    r = calibrate(rows(45, 5, 45, 5))
    assert r["tpr"] == 0.9 and r["tnr"] == 0.9 and r["certified"]


def test_gate_blocks_below_085():
    r = calibrate(rows(40, 10, 45, 5))  # TPR 0.80
    assert not r["certified"] and any("TPR" in x for x in r["block_reasons"])


def test_mechanical_verdicts_never_count_as_human():
    r = calibrate(rows(50, 0, 50, 0, source="mechanical"))
    assert r["n_human"] == 0 and r["n_excluded_non_human"] == 100
    assert not r["certified"]


def test_small_sample_cannot_certify():
    r = calibrate(rows(9, 1, 9, 1))  # 0.90/0.90 but n=10 per class
    assert not r["certified"]


def test_rogan_gladen_worked_example():
    # Winner worked example: TPR .92 TNR .88 p_obs .80 -> 0.85
    assert abs(corrected_rate(0.80, 0.92, 0.88) - 0.85) < 1e-9


def test_correction_invalid_near_random():
    try:
        corrected_rate(0.5, 0.52, 0.50)
        raise AssertionError("should raise")
    except ValueError:
        pass


def test_wilson_lower_below_point_and_rises_with_n():
    assert wilson_lower(85, 100) < 0.85
    assert wilson_lower(850, 1000) > wilson_lower(85, 100)


def test_split_is_deterministic_and_disjoint():
    ids = [f"trace-{i}" for i in range(2000)]
    splits = {split_of(i) for i in ids}
    assert splits == {"train", "dev", "test"}
    assert all(split_of(i) == split_of(i) for i in ids)
    test_share = sum(split_of(i) == "test" for i in ids) / len(ids)
    assert 0.38 < test_share < 0.47
