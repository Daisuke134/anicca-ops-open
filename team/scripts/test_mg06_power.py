import importlib.util, pathlib, pytest

_p = pathlib.Path(__file__).with_name("mg06_power.py")
_s = importlib.util.spec_from_file_location("mg06_power", _p)
m = importlib.util.module_from_spec(_s); _s.loader.exec_module(m)


def test_exports():
    assert callable(m.power_curve) and callable(m.n_needed_80)
