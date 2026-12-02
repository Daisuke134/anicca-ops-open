# KABU-AUTO RISK LIMITS (paper-only; no live orders)

- Date: 2026-12-01 (Asia/Tokyo). Owner: 参謀 (research) → Command Code (implementation).
- Source draft: `team/research/KABU-AUTO-NISA-2026-12-01.md` §6.
- Status: **BINDING** for any KABU paper/live automation in this repo, until overwritten in a written change that names this file.
- This is not financial or tax advice and does not promise profit. Paper P&L is **not revenue**.

## 1. Hard mode rule

- Default mode is `paper`. There is **no code path to `live`** in `team/paper/kabu/kabu_paper.py`; live requires a
  separate reviewed change plus the owner's explicit written gate in `team/ACTIVITY.md`. A single `mode` value governs
  every decision; the module refuses anything that is not `paper`.
- No real-money orders, no new broker signup, no Windows VM, no unofficial PayPay CLI, no browser login unless the
  session already exists. No `kabuステーション` API (needs persistent Windows + daily manual login; out of scope).

## 2. Position and loss limits (paper)

| Limit | Value | Note |
|---|---|---|
| Allocated paper capital | $100.00 | Reuses `alpaca-investment` `CAPITAL_CAP` = 100.00 |
| Max position, one symbol | 20% of allocated ($20) | `max_position_pct = 0.20` |
| Max concurrent positions | 5 | `max_concurrent_positions = 5` |
| Max loss, one trade | $10.00 | Reuses `risk_policy.TRADE_LOSS_CAP` = 10.00 |
| Max daily loss | min(2% of allocated, $20) = $20 | Reuses `risk_policy.DAILY_LOSS_CAP` = 20.00 |

Compatibility: these equal the existing `team/lm-compat/lm/skills/alpaca-investment/risk_policy.py` caps
(`CAPITAL_CAP=100.00`, `TRADE_LOSS_CAP=10.00`, `DAILY_LOSS_CAP=20.00`, `CAPITAL_LADDER_USD` promotion at 30 round-trips).

## 3. Forbidden (paper and live)

- Margin, short selling, leverage, options. Crypto round-trip churn. Any automatic order into a NISA account.
- Sending paper signals to the live VOO account (account isolation: the live account holds only the existing VOO position).
- Storing raw vendor market data (J-Quants redistribution is prohibited; kabu API quotes are not persisted — see source §1).

## 4. Monthly real-money cap (unchanged, applies only after the live gate)

- ¥10,000 new money per calendar month, all venues combined, no carry-over. This limit governs **real** money; paper
  trading does not consume it. Live is still forbidden by §1 until the gate in §6 passes.

## 5. Kill switch

- File `team/research/kabu-auto-killswitch.on` existing **must** turn the order function into a no-op. The check is the
  first thing `order_submit` does; it also blocks when the module is asked for a non-paper mode, when a limit is
  exceeded, or when consecutive broker API errors exceed the threshold.

## 6. Gate to real money (all required; none met yet)

1. Paper beats its benchmark (VOO/SPY; a JP index if data allows) after risk adjustment over ≥60 business days or an
   equivalent walk-forward.
2. This limits file and the machine config are on `main`, and the kill switch demonstrably no-ops the order function.
3. The order-side API auth is verified through `team/scripts/secret.py` (paper keys today; live keys only after gate).
4. The monthly ¥10,000 cap and the no-margin rule are honored.
6. 参謀 writes the gate decision to `team/ACTIVITY.md`.

## 7. Logging contract (git only)

- Daily paper ledger: `team/paper/kabu/ledger.jsonl` — date, mode, signal, assumed fill, assumed cost/slippage, paper
  P&L vs VOO/SPY (and a JP index when data exists), drawdown, kill-switch state. No raw vendor data. No secrets.

## 8. Machine config

The executable limits live in `team/paper/kabu/limits.json` (parsed by `kabu_paper.py`). This markdown is the human
source of truth; if they disagree, fix this file and the JSON in the same commit.
