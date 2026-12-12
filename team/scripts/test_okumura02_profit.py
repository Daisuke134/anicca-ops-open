#!/usr/bin/env python3
"""Offline contract tests for okumura02_profit.py (T1212-1820-CW-RAIL-FALLBACK part b).

The E153–E156 listing deliverable depends on a profit/採用 judgement that must be
mechanical and reproducible when the 商品管理表 becomes readable. These tests pin
the arithmetic to the contract formula so a wrong sale price can never be blessed
as 採用. No network.

Run: python3 -m pytest team/scripts/test_okumura02_profit.py -q
"""

import importlib.util
import pathlib
import sys

import pytest

SCRIPT = pathlib.Path(__file__).with_name("okumura02_profit.py")


def _load():
    spec = importlib.util.spec_from_file_location("okumura02_profit", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["okumura02_profit"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def prof():
    return _load()


class TestArithmetic:
    def test_cost_is_cny_times_40(self, prof):
        q = prof.Quote(sale_price=780, cny_price=5)
        assert q.cost == 200  # 5 * 40

    def test_fee_is_ten_percent_rounded(self, prof):
        assert prof.Quote(sale_price=780, cny_price=5).fee == 78
        # Python round() is banker's rounding: round(68.5) == 68
        assert prof.Quote(sale_price=685, cny_price=5).fee == 68

    def test_profit_subtracts_cost_shipping_fee(self, prof):
        q = prof.Quote(sale_price=780, cny_price=5, shipping=215)
        assert q.profit == 780 - 200 - 215 - 78  # 287
        assert q.profit == 287


class TestGate:
    def test_documented_example_680_fails_on_profit(self, prof):
        # 洗面器の例: 680円・元5。率は通るが利益が200未満なので不採用。
        r = prof.evaluate(680, 5)
        assert r["profit"] == 197
        assert r["margin"] >= 0.20
        assert r["passes"] is False

    def test_mini_shipping_can_rescue_a_borderline_row(self, prof):
        # 同じ680円・元5でも mini(160) なら利益252で採用。
        r = prof.evaluate(680, 5, shipping=prof.SHIPPING_YUPACKET_MINI)
        assert r["profit"] == 252
        assert r["passes"] is True

    def test_700_passes(self, prof):
        r = prof.evaluate(700, 5)
        assert r["profit"] == 215
        assert r["passes"] is True

    def test_high_cny_fails_until_price_rises(self, prof):
        # 元が高い行は安売りで落ち、価格を上げれば通る。
        assert prof.evaluate(650, 8)["passes"] is False
        # 極端に安いのは利益率も割る
        assert prof.evaluate(300, 5)["passes"] is False


class TestMinSalePrice:
    @pytest.mark.parametrize("cny", [0, 2, 5, 8, 12])
    def test_min_price_passes_and_one_yen_below_fails(self, prof, cny):
        mn = prof.min_sale_price(cny)
        assert prof.Quote(sale_price=mn, cny_price=cny).passes() is True
        assert prof.Quote(sale_price=mn - 1, cny_price=cny).passes() is False

    def test_negative_cny_rejected(self, prof):
        with pytest.raises(ValueError):
            prof.min_sale_price(-1)


class TestCli:
    def test_cli_prints_verdict(self, prof, capsys):
        rc = prof.main(["--sale", "780", "--cny", "5"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "採用" in out and "利益=287円" in out

    def test_cli_min_sale_mode(self, prof, capsys):
        rc = prof.main(["--min-sale", "--cny", "5"])
        out = capsys.readouterr().out.strip()
        assert rc == 0
        assert out.isdigit()
