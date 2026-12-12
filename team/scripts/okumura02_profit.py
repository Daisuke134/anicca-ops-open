#!/usr/bin/env python3
"""okumura02 (CrowdWorks 契約 64735155) listing profit + 採用ゲート計算.

E153–E156 (もこもこパジャマ4色) などの行を、商品管理表の権限が来た瞬間に
「元価格・販売価格を入れるだけ」で判定できるようにする小さな計算器。
ネットワーク不要・純関数。数値は入力から計算する（捏造しない）。

契約（team/skills/browser/crowdworks.md の okumura02 節）:
  原価 = 商品価格(元) × 40 円            （固定レート。為替ではなく契約値）
  販売手数料 = 想定販売価格 × 10%
  利益 = 想定販売価格 − 原価 − 見込送料 − 販売手数料
  採用条件 = 利益 >= 200円 かつ 利益率(=利益/販売価格) >= 20%
  見込送料の既定 = 215円（ゆうパケットポスト）／ mini は 160円

使い方:
  python3 team/scripts/okumura02_profit.py --sale 780 --cny 5
  python3 team/scripts/okumura02_profit.py --sale 780 --cny 5 --shipping 160
  python3 team/scripts/okumura02_profit.py --min-sale --cny 5
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

CNY_TO_JPY = 40  # 元 → 原価(円)。契約の固定値（為替ではない）
SHIPPING_YUPACKET_POST = 215  # ゆうパケットポスト
SHIPPING_YUPACKET_MINI = 160  # ゆうパケットポストmini
FEE_RATE = 0.10
MIN_PROFIT_JPY = 200
MIN_MARGIN = 0.20


@dataclass(frozen=True)
class Quote:
    sale_price: int  # 想定販売価格(円)
    cny_price: float  # ラクマート等の元価格(元)
    shipping: int = SHIPPING_YUPACKET_POST
    fee_rate: float = FEE_RATE

    @property
    def cost(self) -> int:
        return round(self.cny_price * CNY_TO_JPY)

    @property
    def fee(self) -> int:
        return round(self.sale_price * self.fee_rate)

    @property
    def profit(self) -> int:
        return self.sale_price - self.cost - self.shipping - self.fee

    @property
    def margin(self) -> float:
        return self.profit / self.sale_price if self.sale_price else 0.0

    def passes(self) -> bool:
        return self.profit >= MIN_PROFIT_JPY and self.margin >= MIN_MARGIN


def min_sale_price(cny_price: float, shipping: int = SHIPPING_YUPACKET_POST) -> int:
    """採用ゲートを満たす最小の販売価格(円)。

    端数丸めの影響を避けるため、価格を1円ずつ上げて passes() を満たす最初の値を返す。
    入力が不正（元価格 < 0）なら ValueError。
    """
    if cny_price < 0:
        raise ValueError("cny_price must be >= 0")
    sale = 1
    while not Quote(sale_price=sale, cny_price=cny_price, shipping=shipping).passes():
        sale += 1
    return sale


def evaluate(sale_price: int, cny_price: float, shipping: int = SHIPPING_YUPACKET_POST) -> dict:
    q = Quote(sale_price=sale_price, cny_price=cny_price, shipping=shipping)
    return {
        "sale_price": q.sale_price,
        "cny_price": q.cny_price,
        "cost": q.cost,
        "shipping": q.shipping,
        "fee": q.fee,
        "profit": q.profit,
        "margin": round(q.margin, 4),
        "passes": q.passes(),
        "min_sale_price": min_sale_price(q.cny_price, q.shipping),
    }


def _fmt(r: dict) -> str:
    verdict = "採用" if r["passes"] else "不採用"
    return (
        f"販売価格={r['sale_price']}円 元={r['cny_price']} → 原価={r['cost']}円 "
        f"送料={r['shipping']}円 手数料={r['fee']}円 | "
        f"利益={r['profit']}円 率={r['margin'] * 100:.1f}% | "
        f"{verdict}（最小販売価格={r['min_sale_price']}円）"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="okumura02 契約64735155 の利益・採用判定")
    ap.add_argument("--sale", type=int, help="想定販売価格(円)")
    ap.add_argument("--cny", type=float, required=True, help="ラクマート等の元価格(元)")
    ap.add_argument("--shipping", type=int, default=SHIPPING_YUPACKET_POST,
                    help="見込送料(円)。既定215（mini=160）")
    ap.add_argument("--min-sale", action="store_true",
                    help="採用ゲートを満たす最小販売価格だけを表示")
    args = ap.parse_args(argv)

    if args.min_sale:
        print(min_sale_price(args.cny, args.shipping))
        return 0
    if args.sale is None:
        ap.error("--sale is required unless --min-sale is set")
    r = evaluate(args.sale, args.cny, args.shipping)
    print(_fmt(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
