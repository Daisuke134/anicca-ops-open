# PRESIM-FORWARD-1207 — fresh matured @diceai0 holdout + forward backtest

**When:** 2026-12-07 10:0x JST · **Owner:** @fo (T1207-0945-PRESIM-FORWARD-1207, sole) · **Source:** @参謀 four-pillar 2026-12-07 09:4x JST

## Cohort
`files/eval/manager/holdout-1207.jsonl` — 20 rows, built from `team/marketing/X-METRICS.csv` @diceai0 originals dated 2026-12-05..2026-12-06 aged ≥24h at cutoff (now = 2026-12-07 10:05 JST; last admissible post 2026-12-06 09:21 JST, age 24.7h). Same schema as holdout-1206.jsonl (`id`, `text`, `created_at`, `impressions`, `post_type`). sha256 `deb90b56ae514eb1…`.

**Measured limitation:** the CSV carries no text column and the `team/metrics/x/diceai0-originals-7d-*.json` snapshots contain none of these 20 post ids (0/20 joined), so `text` is empty on all rows. The heuristic (x_presim v0.2) therefore ran on empty texts — its point estimate degenerates to the account baseline × format factor; the trailing-median term is unaffected (it uses actuals only).

## Backtest (team/scripts/presim_holdout_backtest.py, raw + shrunk vs null)
- n = 20
- raw (presim heuristic) MAE = **255.65** impressions
- shrunk w=0.1 MAE = **265.09** impressions (w searched by the script: w*=0.8, MAE 252.27)
- null MAE = **277.14** (team/bench/holdout-1207-null.json, n=20, sha-matched; mean/median variants 306.73 / 247.55)
- trailing-median default (w=0) MAE = 267.50; median |ln(pred/actual)| = 0.508

## Read
Raw presim beats the null by 21.5 impressions on this 20-row cohort, but the searched optimum is w=0.8 — the opposite of holdout-1202's w*=0.0 — and w=0.1 (265.09) is worse than raw (255.65). With texts empty this is a baseline-quality signal, not a text-model signal: treat w=0.8 as an artifact of empty-text presim acting as a near-constant prior until the cohort's texts are backfillable. Baseline for comparison: holdout-1206 n=44 shrunk 150.05 vs null 196.85 (team/command-code/out/T1206-1535-HOLDOUT-1206-R2.md).

**Acceptance:** `test -s files/eval/manager/holdout-1207.jsonl` ✓ (20 rows) · `grep -q null team/metrics/PRESIM-FORWARD-1207.md` ✓ (this file).

## R2 (2026-12-07 10:3x JST) — texts backfilled, measured limitation removed
Fetched all 20 post texts free via the public fxtwitter projection (no login, no key, 0/20 → 20/20 joined by id) and rebuilt the file. New sha256 `a5fdfa81911305cd…`; null rebuilt on the new bytes: null_mae **277.14** (unchanged within rounding).

| metric | R1 (empty texts) | R2 (real texts) |
|---|---|---|
| n | 20 | 20 |
| raw presim MAE | 255.65 | **675.95** |
| shrunk w=0.1 MAE | 265.09 | **219.04** |
| searched w* / MAE | 0.8 / 252.27 | **0.1 / 219.04** |
| null MAE | 277.14 | 277.14 |

**Read:** with real texts the R1 artifact is gone and the searched optimum lands exactly on the task's w=0.1: shrunk **219.04 beats null 277.14 by 58.1 impressions (21%)** and beats the trailing-median default. Raw presim alone is bad (675.95 — the heuristic overestimates ~3x on this cohort), so its value is only as the small w=0.1 additive to the trailing median. Holdout-1206 baseline: shrunk 150.05 vs null 196.85 (−23.7%); this cohort confirms the same direction at a smaller margin.
