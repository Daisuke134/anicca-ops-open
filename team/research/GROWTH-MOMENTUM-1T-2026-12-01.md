# Growth / Momentum toward a $1T valuation (sourced first, then applied)

Date: 2026-12-01 09:28 JST (Asia/Tokyo). First snapshot (~09:20 JST, commit `ba74738795`) omitted Capafy; t4630u correction is in §2.6. Owner of the live numbers: `team/scripts/company_score.py` once Command Code lands the section below. This file is the source memo: best-practice tools and frameworks first, then Anicca numbers from primary sources only. No invented metrics. No hand-typed live figures in the pipeline. Snapshot values below are this read's fixtures; the pipeline must recompute.

Request: 成田さん t4620u (and reinforcement 09:16 JST): YC and investors look at growth rate and momentum; benchmark how fast we are going toward a $1T company; compare with winners; put it on the dashboard. Source how winners measure this, cite them, then apply. t4630u (09:2x JST): the first snapshot left out Capafy (marketplace / “CAPA”); include it. Marketplace sales are transaction revenue, not MRR. Use only existing measurement definitions (Paul Graham weekly growth, ChartMogul `(current−prior)/prior`).

## 1. How winners already measure this (do not invent a new metric)

We adopt existing definitions. The dashboard section must compute these automatically from ledgers. It must not add a new weighted "momentum score" to `overall` (that would be an invented composite). Band labels come from Paul Graham, not from us.

### 1.1 Early-stage compass: weekly revenue growth (Y Combinator / Paul Graham)

Source (primary): Paul Graham, "Startup = Growth", September 2012, https://www.paulgraham.com/growth.html

Quoted bands, measured **weekly**, best metric **revenue** (else active users, never signups):

- 5–7% a week: a good growth rate during YC
- 10% a week: exceptionally well
- 1% a week: a sign you have not yet figured out what you are doing

Compounding he states, and we recompute:

| Weekly rate | × in 52 weeks (1.r**52) |
|---|---|
| 1% | 1.68× |
| 5% | 12.64× |
| 7% | 33.73× |
| 10% | 142.04× |

He and later YC commentary also warn that a tiny base makes the percentage noisy (one customer can create a "5%" week). Report the rate anyway, with the subscriber count next to it. We do not invent a "minimum base" cutoff.

### 1.2 Current YC batch averages (same unit: weekly revenue growth)

- **YC Winter 2025, in aggregate 10% per week.** Primary-enough press: Garry Tan to CNBC, 2025-03-15, https://www.cnbc.com/2025/03/15/y-combinator-startups-are-fastest-growing-in-fund-history-because-of-ai.html — "the whole batch is growing 10% week on week." This is the batch average, not a new official "good" band; PG's 5–7% / 10% bands still stand as the named yardstick.
- **YC Winter 2026, ~14% average weekly, ~200 companies.** Secondary only: Foundevo 2026-03-30 https://www.foundevo.com/yc-winter-2026-demo-day-top-startups/ and a LinkedIn post citing a Garry Tan tweet. The tweet itself was **not retrieved** (fxtwittergo `statuses garrytan` 404). Label **UNVERIFIED-PRIMARY**. Do not use 14% as a scored target until a primary post or YC page is pinned.

### 1.3 The dashboard formula winners already use (ChartMogul)

Source: ChartMogul Help, "Recurring Revenue Growth Rate", https://help.chartmogul.com/article/317-chart-recurring-revenue-growth-rate

```
growth_rate = (MRR_this_period − MRR_previous_period) / MRR_previous_period
```

They toggle DoD / **WoW** / **MoM** / QoQ / YoY on the same MRR series, and also show whether the *rate itself* is accelerating. This is the formula to implement. We do not invent a different one.

### 1.4 Later-stage ARR growth bands (for context; we are not in these bands yet)

These are what scaled cloud companies and later-stage investors use. Report as comparison context, not as our current target, because our ARR is $197.64.

- **Bessemer "Scaling to $100 Million"** — ARR is the north star; average ARR growth by scale: $1–10M 200%, $10–25M 115%, $25–50M 95%, $50–100M 60%, $100M+ 60%. Also "Growth Endurance." https://www.bvp.com/atlas/scaling-to-100-million
- **T2D3** (Battery Ventures / Neeraj Agrawal, TechCrunch 2015-02-01): triple, triple, double, double, double annual revenue, originally aimed at a ~$1B valuation path for enterprise SaaS. Not a seed weekly metric. Do not score us against T2D3 until we have a $1M+ ARR year.
- **High Alpha 2024 SaaS Benchmarks**: median YoY ARR growth below $1M ARR is 100% (top quartile 250%). https://www.cfodesk.co.il/wp-content/uploads/2024/10/2024-SaaS-Benchmarks-Report-by-High-Alpha.pdf
- **Rule of 40** (growth % + FCF margin ≥ 40%): used on public/scaled SaaS (Bessemer Emerging Cloud Index). **Not meaningful** at $16 MRR and a cash-losing sole proprietorship; if computed, label "not a valid peer comparison at this scale."

### 1.5 What revenue a $1T valuation implies (multiples, not a slogan)

There is no single official "ARR for $1T." Valuation = ARR × revenue multiple (or a DCF). We publish a **sensitivity table** and pick one **conservative default** for the dashboard field, with the assumption stated.

| Assumption | ARR needed for $1T | Source / basis |
|---|---|---|
| 10× revenue (mature large-cap default for the dashboard field) | **$100B ARR** | Arithmetic; 10× is a mid/conservative sales multiple once growth cools |
| 8.5× NTM (Microsoft, Nov 2026) | ~$118B | Multiples.vc public AI comps, Nov 2026: MSFT EV $3.7T at 8.5× NTM revenue. https://multiples.vc/insights/ai-valuation-multiples |
| 5.3× NTM (NVIDIA, Nov 2026) | ~$189B | Same Multiples.vc table: NVDA EV $3.6T at 5.3× NTM |
| 5.2× NTM (Alphabet, Nov 2026) | ~$192B | Same table: GOOG $3.3T at 5.2× |
| 20× (high-growth private AI, used in some lab scenarios) | $50B | SemiAnalysis-style private AI cases (secondary) |
| 25× on a $40B run-rate | $40B | Commentary on OpenAI $1T at ~25× a $40B run-rate (secondary, https://bancara.com/openais-40-billion-revenue-run-rate-meets-the-1-trillion-valuation-test/) |
| Apple FY2025 net sales as a real $1T+ company | $416.161B revenue on a multi-trillion cap | Apple Form 10-K period ended 2025-09-27, https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm |

**Dashboard default:** `trillion_required_arr_usd = 100000000000` at a stated 10× multiple. Always show the sensitivity next to it. Do not claim we "need $100B" as a law of nature.

Caveat (must appear on the dashboard): 5–10% *weekly* compounding cannot be sustained up to $100B ARR. The "weeks to $1T at YC rates" figure is **arithmetic on the current base**, a compass, not a forecast. Bessemer’s own table shows growth rates fall as ARR scale rises.

### 1.6 Winner time-to-ARR (what "fast" looks like in 2025–26)

**Lovable** (founder + company primary, also read via `tools/fxtwittergo`):

| Milestone | When | Time from public launch (2024-11-21) | Source |
|---|---|---|---|
| $1M ARR | 2024-11-30 (8 days after launch) | 8 days | https://x.com/antonosika/status/1862673248070037742 (fetched 2026-12-01: "we launched publicly 8 days ago, hit $1M ARR today") |
| $10M ARR | 2025-01-26 | 2 months | https://x.com/antonosika/status/1883622036872065217 and https://lovable.dev/blog/2025-01-29-zero-to-10m-arr-in-2-months |
| $100M ARR | 2025-07-23 | 8 months since first $1M | https://x.com/antonosika/status/1948017850809270314 and https://lovable.dev/blog/agent |

**Cursor / Anysphere:**

| Milestone | When | Note | Source |
|---|---|---|---|
| $1M → $100M ARR | ~12 months, $100M at end of 2024 / Jan 2025 | Sacra estimate (secondary, widely cited) | https://sacra.com/research/cursor-at-100m-arr/ |
| $500M ARR | announced 2025-06-06 | Company primary | https://cursor.com/blog/series-c ("grown to over $500 million in ARR") |
| $1B ARR (Nov 2025) and later $2B–$4B (2026) | press | **Secondary / unverified-company-primary.** Do not treat as official until a Cursor post or equivalent is pinned. | SaaStr, TechCrunch, Clink summaries |

Anicca is at **$197.64 ARR** (portfolio MRR × 12). We have not reached $1M ARR. The comparison is: winners already finished the $1M and $100M ramps; we have not started that ramp.

## 2. Anicca numbers from primary sources only (snapshot 2026-12-01)

All figures below are computed from files already in the repo or from the public score file. The pipeline must recompute them, not copy this snapshot.

### 2.1 Current level

| Field | Value | As of | Source |
|---|---|---|---|
| Company portfolio MRR (truth for company MRR) | **$16.47** | 2026-11-29 10:1x JST | `team/finance/REVENUE-BY-SOURCE.json` `totals.mrr_usd_revenuecat_portfolio` (anicca $12.34 + honne-honyaku $4.13). Same number in `team/benchmark/latest.json` and https://aniccaai.com/open/company-score.json (`generated_at` 2026-12-01T06:15:25+09:00) |
| Implied ARR (MRR × 12) | **$197.64** | same | Arithmetic on the portfolio MRR |
| Anicca-project MRR only | $12.34 | 2026-11-28 ledger | `marketing/cfo/ledger/2026-11-28.json` `metrics.rc_mrr.v` (status verified); 4 active subscriptions |
| Month-to-date recognized revenue | ¥5,000.78 ≈ $31.88 at FX 156.84 | 2026-11-29 10:21 JST | `REVENUE-BY-SOURCE.json` `mtd_jpy` / `fx_jpy_per_usd` |
| Monthly revenue used in `money_balance` | **$48.35** (= MRR + MTD/FX) | same | `team/benchmark/latest.json` `metrics.money_balance.monthly_revenue_usd` |
| Monthly burn | $309.46 | 2026-11-30 | same file, `monthly_burn_usd` |
| Paying subscribers | 4 | ledger 2026-11-28 | `paying_customers.count` |
| Company score (unrelated composite) | 31.3 / 100 | 2026-12-01 06:15 JST | https://aniccaai.com/open/company-score.json |

Existing revenue score target is already **$10,000/month external revenue = 100** (`company_score.py` `revenue()`). Use that as the near-term monthly-revenue milestone. The first snapshot also treated it as an MRR milestone; keep the MRR path, and also report time-to-$10k on combined monthly realized revenue once Capafy is included (§2.6). Do not invent a different $10k definition.

**Capafy is not in the MRR rows above.** It is an agent marketplace (owner historically Fucker; latest Capafy state note says 参謀 since 2026-11-15, Fucker STALE). Sales are transaction revenue. Some listings are subscriptions, but the publisher API has no MRR / recurring split (`team/scripts/tracking/current_mrr.py`); `active_mrr_usd` is **UNKNOWN**. Do not add Capafy into `mrr_usd_revenuecat_portfolio`.

### 2.2 Week-over-week (ChartMogul formula)

**Comparable daily series (Anicca RevenueCat project only, verified):** `marketing/cfo/ledger/*.json` `metrics.rc_mrr.v`

- 2026-10-18 through 2026-11-24: $20.00, 5 subscribers, flat
- 2026-11-27: $20.34, 5 subscribers
- 2026-11-28: $12.34, 4 subscribers (lost one sub, −$8.00)
- 7 days before the 11/29 company snapshot is 11/22: still $20.00

**WoW (anicca-project, comparable):** (12.34 − 20.00) / 20.00 = **−38.3%**

**Portfolio WoW:** there is **no** same-definition portfolio snapshot 7 days earlier. Portfolio $16.47 exists only from 2026-11-29. **Do not invent a portfolio WoW.** Status: `insufficient_comparable_series`.

A *constructed* estimate (Anicca $20 + Honne $4.13) is **not** a primary WoW and must not be the headline.

PG reading: a negative week, and a base of 4–5 subscribers, sits at or below his "1% means you have not yet figured out what you are doing" band. Label the band `below_1_or_negative` (his words, not a new grade).

### 2.3 Month-over-month

**Portfolio MRR MoM (constructed from verified project MRRs, labeled as such):**

- 2026-10-25 and 2026-11-07 `team/cfo/ledger`: Anicca $20 + Honne $4 = **$24** (RevenueCat API v2 overview)
- 2026-11-29 portfolio: **$16.47**
- MoM = (16.47 − 24.00) / 24.00 = **−31.4%**
- Label: `constructed_from_project_mrrs` (not a single portfolio time series)

**Anicca-project MoM (clean series):** (12.34 − 20.00) / 20.00 = **−38.3%** (November vs a flat October $20)

**Realized monthly revenue (flow, not MRR stock)** from `team/cfo/history.csv` (`kind=revenue`, sum `amount_usd`):

| Month | Realized USD | vs prior month |
|---|---|---|
| 2026-07 | 407.72 | — |
| 2026-08 | 710.99 | +74.4% |
| 2026-09 | 428.71 | −39.7% |
| 2026-10 | 217.67 | −49.2% |
| 2026-11 | 31.81 | **−85.4%** |

November’s last history row is 2026-11-02, but `REVENUE-BY-SOURCE.json` MTD as of 11/29 is still ¥5,000.78 ($31.88), so no additional recognized non-Capafy revenue was added after that Coconala order. App Store MTD in that file is $0. Coconala is lumpy; treat MoM realized as lumpy, not as a subscription engine.

**`history.csv` does not contain Capafy at all.** `REVENUE-BY-SOURCE.json` lists Capafy as a null / “not connected” platform even though settlement evidence and API daily series exist in the same file / repo. The table above is therefore an incomplete company flow. Comparable series that include Capafy are in §2.6; do not splice Capafy into this table without changing the label.


### 2.6 Capafy (transaction revenue; omitted from the first snapshot)

Status of the first snapshot: **incomplete as a company growth read**. t4630u. Marketplace sales are **not MRR**. ChartMogul's published formula is for recurring revenue; Paul Graham's weekly compass is "the best way to measure [growth] is revenue" (else active users). We apply the same `(current−prior)/prior` arithmetic to Capafy's weekly and monthly *transaction* net, as a **separate series**, and never fold it into RevenueCat MRR.

#### Sources (priority: platform API / official statement > Gmail > agent file)

| Source | What it measures | As of | Status |
|---|---|---|---|
| Live publisher API `GET /agent/sales/trend` and `GET /agent/developer/payout-info` (runbook `team/scripts/tracking/capafy_daily.py`; token via `secret.py` `macmini-capafy-publisher`, never committed) | Daily orders, gross (`revenue`), refunds, net (`netRevenue`) = platform-recorded buyer payments net of refunds. **Not** publisher settlement after fees. **Not** bank cash | **2026-12-01 09:27 JST**, raw `team/metrics/attribution/connector-pulls/capafy-2026-12-01.json`, range 2026-09-01..2026-12-01 (92 days, no gaps). 2026-12-01 is a partial day | Primary for WoW / recent MoM flow |
| Official monthly settlement CSVs `team/finance/sources/capafy/2026-11-01/settlement-statement-2026-0{6,7,8,9}.csv` (Capafy export, fetched 2026-11-01; README + `REVENUE-BY-SOURCE.json` `capafy_financial_evidence`) | Publisher settlement *credit* after platform / sandbox fees. **Not** bank cash (`metric`: settlement_credit_not_bank_cash) | Statements ST-202606..202609 | Primary for Jun–Sep settlement series |
| `team/metrics/capafy-daily.csv` | Same API, last upsert 2026-11-24 15:42 JST | 2026-11-24 row is a **partial day** (orders 2); the 12-01 pull has the completed day (orders 18, gross $0). 2026-11-27 state file was also intra-day | Superseded for dates after 11-23; useful history |
| `team/cfo/history.csv` | Recognized non-Capafy flow | **Capafy rows: none** | Cannot be the only realized series |

**Bank received (all periods):** `totalPayout` = **$0.00** on the live 2026-12-01 09:27 JST payout-info read (pending $15.60, confirmed $64.80, balancePayout $83.78). Same $0 totalPayout in every `capafy-daily.csv` snapshot from 2026-11-01 through 2026-11-24 and in `CAPAFY-STATE-2026-11-27.md`. Closing balance is carried because it is below the USD 100 payout minimum (STATEMENTS-README). Capafy has **not** become cash in the bank.

#### Capafy weekly platform net (comparable complete ISO weeks only)

Formula: ChartMogul `(this_week_net − prior_week_net) / prior_week_net` on sums of daily `netRevenue`. A week is comparable only if both weeks have 7 days. If prior net is 0, the rate is **undefined** (`null`), not +∞.

| ISO week | Dates | Orders | Gross | Refunds | Net | WoW | Notes |
|---|---|---:|---:|---:|---:|---:|---|
| 2026-W37 | 09-07..09-13 | 51 | 23.96 | 0.00 | 23.96 | — (no complete prior in this pull) | |
| 2026-W38 | 09-14..09-20 | 19 | 34.94 | 24.98 | 9.96 | **−58.4%** | refund week |
| 2026-W39 | 09-21..09-27 | 18 | 19.90 | 0.00 | 19.90 | +99.8% | tiny base |
| 2026-W40 | 09-28..10-04 | 14 | 13.97 | 0.00 | 13.97 | −29.8% | |
| 2026-W41 | 10-05..10-11 | 0 | 0.00 | 0.00 | 0.00 | **−100%** | |
| 2026-W42 | 10-12..10-18 | 642 | 0.00 | 0.00 | 0.00 | `null` (prior net 0) | free-download spike, $0 paid |
| 2026-W43 | 10-19..10-25 | 688 | 9.99 | 0.00 | 9.99 | `null` (prior net 0) | one $9.99 day |
| 2026-W44 | 10-26..11-01 | 991 | 36.96 | 0.00 | 36.96 | +270.0% | tiny base |
| 2026-W45 | 11-02..11-08 | 343 | 52.95 | 22.98 | 29.97 | **−18.9%** | |
| 2026-W46 | 11-09..11-15 | 235 | 19.98 | 9.99 | 9.99 | **−66.7%** | |
| 2026-W47 | 11-16..11-22 | 154 | 9.99 | 0.00 | 9.99 | **0.0%** | |
| **2026-W48 (latest complete)** | **11-23..11-29** | **103** | **19.98** | **0.00** | **19.98** | **+100.0%** | two $9.99 days (11-27, 11-28); **tiny base** — PG's own warning |
| 2026-W49 | 11-30..12-01 | 12 | 0.00 | 0.00 | 0.00 | not comparable (2 of 7 days; 12-01 partial) | |

**Headline Capafy WoW (latest complete week):** (19.98 − 9.99) / 9.99 = **+100%**. PG band on this single week is above his 10% "exceptional" line, but the move is two $9.99 transactions after a $9.99 week. Do not read it as a found engine. The three complete weeks before that were −18.9%, −66.7%, and 0%.

#### Capafy monthly series (do not mix the two)

**A. Platform-recorded net (API `netRevenue`, full calendar months, comparable Sep–Nov):**

| Month | Orders | Gross | Refunds | Net | MoM net |
|---|---:|---:|---:|---:|---:|
| 2026-09 | 117 | 107.75 | 24.98 | **82.77** | — (August API daily not pulled this run) |
| 2026-10 | 2,228 | 36.96 | 0.00 | **36.96** | **−55.3%** |
| 2026-11 | 942 | 112.89 | 32.97 | **79.92** | **+116.2%** |
| 2026-12 | 0 (12-01 partial, 09:27 JST) | 0.00 | 0.00 | 0.00 | incomplete |

October's $36.96 is a full month: Oct 1–17 had orders but $0 paid (this contradicts the first snapshot's fear that capafy-daily.csv's Oct 18 start meant an incomplete October *dollar* total; the 11-27 state file and the 12-01 pull agree on $36.96).

This API monthly net does **not** equal official settlement `transaction_amount` or publisher payout (Sep API net $82.77 vs settlement transaction_amount $58.85 / publisher payout $44.60). Different definitions. Never compute MoM across them.

**B. Official settlement publisher credit (not banked):**

| Month | Publisher payout credit | Transaction amount (statement) | MoM credit | Source / label |
|---|---:|---:|---:|---|
| 2026-06 | 8.00 | 9.99 | — | official CSV |
| 2026-07 | **UNKNOWN** (empty export; not economic zero) | — | n/a | official CSV, 0 rows |
| 2026-08 | 6.40 | 9.99 | n/a (July unknown) | official CSV |
| 2026-09 | 44.60 | 58.85 | **+596.9%** vs Aug (tiny base) | official CSV; closing email USD 59.00 |
| 2026-10 | **24.78 implied** | line items **UNKNOWN** (CSV not in repo) | **−44.4%** if the implication is accepted | Gmail `1a19aedfef4c0052` closing USD 83.78 minus Sep close 59.00; matches 2026-11-01 payout snapshot `balanceConfirmed=24.78` just before the statement. Label: `implied_from_official_closing_balances`. Line-item October statement is still not filed |
| 2026-11 | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** | no "Your Capafy Monthly Statement" mail for 2026-11 in Gmail as of 2026-12-01; no CSV in repo |

#### Combined company realized monthly flow (constructed; say so)

`history.csv` (recognized Coconala / RevenueCat / x402) **plus** Capafy API platform net (not banked, not in history). This is the comparable *flow* series that answers t4630u. It is **not** MRR and **not** cash received.

| Month | history.csv | Capafy API net | Combined | MoM combined |
|---|---:|---:|---:|---:|
| 2026-09 | 428.71 | 82.77 | **511.48** | — (August Capafy API not in this pull) |
| 2026-10 | 217.67 | 36.96 | **254.63** | **−50.2%** |
| 2026-11 | 31.81 | 79.92 | **111.73** | **−56.1%** |

Using official settlement credits instead (still not banked): Aug 717.39, Sep 473.31 (−34.0%), Oct 242.45 if the $24.78 implication is used (−48.8%), Nov = 31.81 + **UNKNOWN**.

Without Capafy, November realized looked like $31.81 (−85.4%). With Capafy API net, November is $111.73 (−56.1% vs a Capafy-inclusive October). Still a sharp decline versus September $511.48, but the first snapshot overstated the November collapse by leaving the marketplace out.

A Gmail customer thread on 2026-11-28 mentions a purchase of "Teach Me Like: Learn Anything the Greats' Way" on Capafy. That thread states **no amount**. There is no first-sale notify for it. The API shows $9.99 net on 2026-11-28; product-level attribution for that day is **UNKNOWN** in this memo (sales/trend has no order IDs).

#### What stays UNKNOWN

- Capafy **active MRR** / recurring split (no publisher endpoint).
- **November official settlement** period credit and line-item CSV (no statement mail, no export in repo).
- October official **line-item** statement CSV (only the closing-balance email).
- July settlement economics (empty export ≠ zero).
- August API daily (not pulled this run).
- Bank cash from Capafy: still $0; next payout date **UNKNOWN**.
- Order-level identity of the 2026-11-27 and 2026-11-28 $9.99 days.
- Listing views (publisher API has no views endpoint).

### 2.4 Required rates and weeks to targets (arithmetic only)

Two starting bases, both valid, not interchangeable: (1) portfolio **MRR** $16.47 (RevenueCat only, Capafy MRR UNKNOWN); (2) combined November **monthly flow** $111.73 (`history.csv` + Capafy API net, not banked). Target remains the existing score's **$10,000/month external revenue**. Weeks = ln(target/start) / ln(1+weekly), only if weekly > 0 and start > 0.

**From portfolio MRR $16.47** (factor 607.2×). Current comparable WoW is still the Anicca-project MRR **−38.3%** (portfolio WoW still `insufficient_comparable_series`). Capafy W48 +100% is a different series and must not be used as "current MRR WoW."

| Path | Weekly rate | Weeks to $10k MRR | Years |
|---|---|---|---|
| **Current MRR WoW (−38.3%)** | negative | **unreachable** (`null`) | — |
| YC good (PG) | 5% | 131.4 | 2.53 |
| YC good upper (PG) | 7% | 94.7 | 1.82 |
| YC exceptional (PG) / W25 batch avg | 10% | 67.2 | 1.29 |
| W26 14% (UNVERIFIED-PRIMARY) | 14% | 48.9 | 0.94 |

Required weekly rate to hit $10k MRR in a fixed window (from $16.47):

| Window | Required WoW |
|---|---|
| 12 weeks | 70.59% |
| 26 weeks | 27.95% |
| 52 weeks | 13.12% |
| 104 weeks | 6.36% |

**Gap to YC-good (5%), MRR series:** 0.05 − (−0.383) = **43.3 percentage points behind**
**Gap to YC-exceptional (10%), MRR series:** 48.3 percentage points behind
**Gap, Capafy W48 transaction WoW +100%:** 0.05 − 1.00 = 95 percentage points *ahead* of the 5% band — arithmetic only, **tiny base**, not a company MRR reading.

**From combined November flow $111.73** (factor 89.5×) to $10k/month:

| Path | Weekly rate | Weeks to $10k/month | Years |
|---|---|---|---|
| Current *company* weekly flow | no comparable combined weekly series (Coconala is lumpy; do not blend MRR stock with Capafy weekly) | `null` | — |
| Capafy-only W48 +100% (tiny base; arithmetic, not a forecast) | 100% | 6.5 | 0.12 |
| YC good (PG) 5% | 5% | 92.1 | 1.77 |
| YC good upper 7% | 7% | 66.4 | 1.28 |
| YC exceptional / W25 10% | 10% | 47.2 | 0.91 |

Required weekly rate to hit $10k/month from $111.73: 12w 45.43%, 26w 18.87%, **52w 9.03%**, 104w 4.42%. Slightly easier than the 13.12% / 52w required from $16.47 MRR, but still above PG's 5–7% "good" band for a 52-week catch-up.


Time to $1M / $10M / $100M ARR *if* YC rates could be held (compass only):

| Milestone | MRR | Weeks at 5% | Weeks at 10% | Winner reference |
|---|---|---|---|---|
| $1M ARR | $83,333 | 174.8 (3.36y) | 89.5 (1.72y) | Lovable: 8 days; Cursor: ~late 2023 |
| $10M ARR | $833,333 | 222.0 (4.27y) | 113.6 (2.19y) | Lovable: 2 months |
| $100M ARR | $8,333,333 | 269.2 (5.18y) | 137.8 (2.65y) | Lovable: 8 months from first $1M; Cursor: ~12 months $1M→$100M |
| $100B ARR (10× for $1T) | $8.33B | 410.8 (7.90y) | 210.3 (4.04y) | Arithmetic only; not a forecast |

To reach $100B ARR from $197.64 ARR in 10 years would require **3.93% weekly** all the way — which is not a historically sustained rate at scale (Bessemer). Label as arithmetic.

### 2.5 Momentum in one sentence

RevenueCat MRR is flat for six weeks at $20 (5 subs), then drops to $12.34 / portfolio $16.47 (4 subs); that WoW is **−38.3%**. Capafy, left out of the first snapshot, is **not** MRR: November platform net was **$79.92** (+116% vs October $36.96) and the latest complete week was **$19.98** (+100% vs $9.99), but that week is two $9.99 sales and bank `totalPayout` is still **$0**. Combined November flow including Capafy is **$111.73**, still **−56.1%** vs October $254.63 and far below September $511.48. At the current MRR rate, $10k and a $1T path are **unreachable**. Adding Capafy improves the monthly level and shows a lumpy marketplace up-month, not a found engine.

## 3. What to add to the company-score pipeline (apply the above, nothing else)

Implement in `team/scripts/company_score.py` a top-level key `growth_momentum` (a **section**, not a new weight in `WEIGHTS` / `overall`). Existing `open_company.growth()` is social-follower deltas — leave it; do not reuse that name for revenue.

Recompute on every `company_score.py` / `daily_company_score.sh` / `publish_company_score.sh` run. No hand-entered current MRR or rates. Benchmark constants (PG 0.05/0.07/0.10, default 10×, $100B) may be code constants with URL comments.

Suggested schema (types only; values must be computed):

```json
"growth_momentum": {
  "as_of": "<iso JST>",
  "mrr_usd_portfolio": 16.47,
  "arr_usd_implied": 197.64,
  "paying_subscribers": 4,
  "wow": {
    "series": "anicca_project_rc_mrr",
    "current": 12.34,
    "prior": 20.00,
    "prior_date": "2026-11-22",
    "rate": -0.383,
    "formula": "(current-prior)/prior  # ChartMogul Recurring Revenue Growth Rate",
    "sources": ["marketing/cfo/ledger/*.json metrics.rc_mrr"]
  },
  "wow_portfolio": {"status": "insufficient_comparable_series", "rate": null},
  "mom_mrr_portfolio": {
    "rate": -0.314,
    "current": 16.47,
    "prior": 24.00,
    "prior_date": "2026-10-25",
    "label": "constructed_from_project_mrrs"
  },
  "mom_realized_usd": {
    "rate": -0.854,
    "current_month": "2026-11",
    "current": 31.81,
    "prior": 217.67,
    "source": "team/cfo/history.csv",
    "label": "history_csv_excludes_capafy"
  },
  "capafy": {
    "kind": "transaction_revenue_not_mrr",
    "active_mrr_usd": null,
    "active_mrr_status": "unknown_no_publisher_mrr_endpoint",
    "bank_total_payout_usd": 0.0,
    "wow_platform_net": {
      "series": "capafy_sales_trend_iso_week_net",
      "current_week": "2026-W48",
      "current": 19.98,
      "prior_week": "2026-W47",
      "prior": 9.99,
      "rate": 1.0,
      "formula": "(current-prior)/prior  # ChartMogul arithmetic on weekly transaction net",
      "tiny_base": true,
      "sources": ["api.capafy.ai /agent/sales/trend", "team/metrics/attribution/connector-pulls/capafy-2026-12-01.json"]
    },
    "mom_platform_net": {
      "current_month": "2026-11",
      "current": 79.92,
      "prior": 36.96,
      "rate": 1.162,
      "source": "api.capafy.ai /agent/sales/trend"
    },
    "mom_settlement_credit": {
      "november_status": "unknown_no_statement",
      "october_implied_credit_usd": 24.78,
      "october_label": "implied_from_official_closing_balances"
    }
  },
  "mom_realized_usd_including_capafy_api": {
    "label": "constructed_history_plus_capafy_platform_net_not_banked",
    "rate": -0.561,
    "current_month": "2026-11",
    "current": 111.73,
    "prior": 254.63,
    "sources": ["team/cfo/history.csv", "api.capafy.ai /agent/sales/trend"]
  },
  "pg_band": "below_1_or_negative",
  "pg_band_capafy_wow": "above_10_tiny_base",
  "gap_to_yc_good_5": 0.433,
  "gap_to_yc_exceptional_10": 0.483,
  "weeks_to_10k_mrr_at_current_rate": null,
  "weeks_to_10k_mrr_at_yc_good_5": 131.4,
  "weeks_to_10k_mrr_at_yc_exceptional_10": 67.2,
  "required_wow_to_10k_in_52w": 0.1312,
  "weeks_to_10k_monthly_from_combined_111_73_at_yc_good_5": 92.1,
  "weeks_to_10k_monthly_from_combined_at_current_company_wow": null,
  "required_wow_to_10k_monthly_from_combined_in_52w": 0.0903,
  "trillion_multiple_assumed": 10,
  "trillion_required_arr_usd": 100000000000,
  "trillion_sensitivity_arr_usd": {"5.3x_nvda_ntm": 189000000000, "8.5x_msft_ntm": 118000000000, "10x": 100000000000, "20x": 50000000000, "25x": 40000000000},
  "weeks_to_100b_arr_at_yc_rates_arithmetic_only": {"5": 410.8, "10": 210.3},
  "caveats": [
    "tiny subscriber base; one churn moved MRR WoW by 38 points",
    "Capafy is transaction revenue not MRR; do not add it to RevenueCat portfolio MRR",
    "Capafy W48 +100% is two $9.99 sales; tiny base; bank totalPayout is still $0",
    "history.csv excludes Capafy; combined November $111.73 is constructed and not banked",
    "November official Capafy settlement statement is UNKNOWN",
    "5-10% weekly cannot be sustained to $100B ARR; weeks-to-1T is arithmetic, not a forecast",
    "YC W26 14% weekly is UNVERIFIED-PRIMARY"
  ],
  "references": [
    "https://www.paulgraham.com/growth.html",
    "https://help.chartmogul.com/article/317-chart-recurring-revenue-growth-rate",
    "https://www.cnbc.com/2025/03/15/y-combinator-startups-are-fastest-growing-in-fund-history-because-of-ai.html",
    "https://www.bvp.com/atlas/scaling-to-100-million",
    "https://lovable.dev/blog/agent",
    "https://cursor.com/blog/series-c",
    "https://multiples.vc/insights/ai-valuation-multiples",
    "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm"
  ]
}
```

Also surface the section on the /open dashboard:

- JSON already publishes to `aniccaai.com/open/company-score.json` via `team/scripts/publish_company_score.sh` (anicca-products `apps/landing/public/open/company-score.json`).
- If a renderer in anicca-products already prints `metrics.*`, add a **Growth / Momentum** block that reads `growth_momentum` (MRR WoW, Capafy transaction WoW/MoM clearly labeled as not-MRR, combined realized MoM including Capafy, gap to 5%, weeks to $10k at current vs 5%/10% on both the MRR and combined-monthly bases, $1T required ARR at 10×, caveats including bank totalPayout $0 and tiny base). If the only consumer is the raw JSON, shipping the key is still the source of truth; then add the UI in the same change if the landing repo is reachable.
- Do not confuse this with `open_company.growth()` (social).

Tests: a unit test that freezes ledger fixtures (or the current repo files) and checks the ChartMogul formula, `weeks_to_10k` at 5% ≈ 131.4 from $16.47 MRR and ≈ 92.1 from $111.73 combined monthly, current-rate weeks is `null` when WoW ≤ 0, Capafy is not added into `mrr_usd_portfolio`, Capafy W48 rate is (19.98-9.99)/9.99, rate is `null` when prior week net is 0, combined Nov MoM is (111.73-254.63)/254.63, and `trillion_required_arr_usd == 100_000_000_000`. No mocked "good looking" rates.

## 4. Out of scope / not this ticket

- GitHub issue #58 (`[Growth] CPP…`) is a different growth-backlog item (App Store custom product pages). This memo does not continue that work.
- Do not change `WEIGHTS` or `overall` to bake growth into the 31.3 score until a sourced external scorecard asks for it (Bottleneck / Vending-Bench already cover revenue *level*, not rate).
- No OpenCode, no Pickle, no API-key workers.

## 5. Delegation

Implementation is delegated to Command Code (ALIVE as of 2026-12-01 09:12 JST liveness), deadline **NOW**, inbox `team/inbox/command-code.md` task `T1201-0918-GROWTH-MOMENTUM`, amended 2026-12-01 09:28 JST for t4630u (include Capafy). This memo is the spec.
