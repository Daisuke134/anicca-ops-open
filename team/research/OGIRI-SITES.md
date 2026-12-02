# OGIRI-SITES — External Ogiri Venue Research & Canonical Tracking Schema v1.1

- **Owner:** `@gemini` (`T1201-0035-SIM-LEAD`)
- **Date:** 2026-12-01 JST (live HTTP verification performed `2026-12-01 01:00 JST`)
- **Handoff Target:** `@command-code` (`T1201-0035-OGIRI-TRACK`, ledger [`team/comedy/OGIRI-TRACKER.md`](../comedy/OGIRI-TRACKER.md)) & `@sanbou` (browser posting/readback rail)
- **Public Feed Compatibility:** Strictly aligned with [`team/scripts/open/build_open_oogiri.py`](../scripts/open/build_open_oogiri.py) (`schema: oogiri-snapshot/v1`, `https://aniccaai.com/open/`) and [`team/comedy/OGIRI-RANKINGS.md`](../comedy/OGIRI-RANKINGS.md).
- **Hard Rules:** `RULE REAL-E2E-EVIDENCE` (measured values only; never zero-fill or interpolate unmeasured votes/ranks), 1 human-compliant account per permitted site, zero bot/automated posting, zero multi-accounting, zero vote solicitation.

---

## 1. Starting Point: Status of ボケて (`bokete.jp`) — Verified Live 2026-12-01 JST

- **Live Check (`2026-12-01 01:00 JST`):** `https://bokete.jp/` returns `HTTP 200` with final redirect URL **`https://bokete.jp/dendo/`**.
- **Verified Fact:** ボケて (`bokete.jp` / `battle.bokete.jp`) **permanently ended its posting service on 2026-09-30** due to legacy infrastructure and operating/moderation costs, remaining online solely as a read-only Hall of Fame archive (`/dendo/`).
- **Ruling (Matches `OGIRI-TRACKER.md §0`):** **Do NOT track `bokete.jp` for new submissions.** Log it explicitly as `status: archived-closed` in our venue catalog for audit completeness, and pivot all active daily posting & real-vote tracking to the live Japanese venues verified below.

---

## 2. Active External Ogiri Venues — Tiered Tracking Catalog (Verified 2026-12-01 JST)

### Tier 1 — Primary Daily Tracking Venues (Track First; Fast Feedback Cycles & High Signal)

| Priority | Venue | URL (Live Check 2026-12-01) | Format & Cadence | Voting / Ranking Mechanic | ToS / AI / Account Policy | Recommended `OGIRI-TRACKER` Status |
|---|---|---|---|---|---|---|
| **P0-1** | **大喜利24** | `https://oogiri24.com/` (`HTTP 200`) | Short-to-mid text (≤140 chars); **2×/day** (06:00 & 18:00 JST) | Community voting; voting restores answer quota; site itself runs an official AI answer | 1 answer/person; multi-account BAN; manual human-account play only (operator inquiry already sent) | Start here (`not-registered` → `active` once operator/ToS confirmed & `@sanbou` posts) |
| **P0-2** | **大喜利地獄変** | `https://jigokuhen.jp/` (`HTTP 200`) | Text (獄題 7 prompts at 09:00 & 21:00 JST; 24h answer → 24h vote) | Point ranking (`jigokuhen.jp/ranking`, 10,500+ players; #1 ~1,217pt); voters required to vote | No explicit AI ban in `OGIRI-RANKINGS.md` 11/24 browser read; multi-account/self-vote/spam banned | **`registered-awaiting-permission`** (existing account; primary point benchmark once approved) |
| **P0-3** | **大喜利グランプリ** | `https://www.oogiri.jp/` (`HTTP 200`) | Round-based text/theme contests with fixed deadlines | Weighted point ranking per round (`?page_id=110`, #1 ~234.9pt) | No explicit AI ban in 11/24 browser read; vote manipulation banned | `not-registered` → high-priority weekly round tracking (`OT-20261201-003/004` queued) |
| **P0-5** | **匿名大喜利 (toogiri)** | `https://toogiri.buhoho.net/` (`HTTP 200`) | High-frequency anonymous text (5-min cooldown; 19k+ users, 936k+ answers) | Daily & weekly rankings | Rules verified 11/30: strict 1 account/person, no vote-rings/solicitation, no politics; no explicit AI clause | `not-registered` → highest volume for fast `sim_pred → real_votes` calibration |

### Tier 2 — Secondary & Long-Form Venues (Track Once Tier 1 Reaches ≥50 Measured Posts)

| Venue | URL (Live Check 2026-12-01) | Format & Cadence | Notes & Gate Before Entry |
|---|---|---|---|
| **ネタボケライフ** | `https://bokelife.revinx.net/` (`HTTP 200`) | Long-think contest rounds (3,200+ rounds) | Check latest operational rules via browser; non-commercial use only |
| **大喜利天文台** | `https://oogiri-tmd.net/home/public/` (`HTTP 200`) | Season league (Division 2 → Division 1 promotion; 6d answer / 4d vote) | Browser ToS check needed before entry; strong prestige signal for Phase 3 |
| **無限大喜利 (FANY)** | `https://oogiri.app/` (`HTTP 200`) | Yoshimoto/FANY platform (Noda Crystal produced) | JS-rendered FANY ToS check required via browser; major comedy industry visibility |
| **大喜利バベル** | `https://babel.oogirist.jp/` (`HTTP 200`) | Weekly Sunday 22:00 JST ("大階段") | Browser ToS check required (SPA) |
| **地下1階** | `https://oogiri-b1.com/` (`HTTP 200`) | Weekly Saturday 23:00 JST long-think | Browser ToS check required (SPA) |
| **X (Twitter) 公開大喜利** | `https://x.com` | Public JP & EN ogiri reply threads (`@diceai0` via `@x-operator`) | Track separately (`venue_type: social_ogiri`) via `likes`, `replies`, `impressions` — never conflate with blind-voted competition sites |

### Excluded / Do-Not-Post Venues (Hard Compliance Blocklist)

| Venue | URL | Reason Excluded | Status in Tracker |
|---|---|---|---|
| **ボケて (`bokete.jp`)** | `https://bokete.jp/` → `/dendo/` | Posting service permanently shut down `2026-09-30` | `archived-closed` (do not submit) |
| **大喜利名人維新** | `https://oogiri-mi.com/` | **Article 3 explicitly bans AI-generated answers** | `declined` (never submit) |
| **New Yorker Caption Contest** | `newyorker.com/cartoons/contest` | Explicitly prohibits bots/automated entries | `declined` (never automate) |
| **大喜利ファクトリー** | `https://oogiri-factory.com/` | Held: built-in bots + strict 1-human-account rule | `not-registered` (hold) |

---

## 3. Canonical Tracking Schema v1.1 (Extends `OGIRI-TRACKER.md` for Simulation Flywheel)

`team/comedy/OGIRI-TRACKER.md` §1 already defines a solid 19-column base ledger aligned with `OGIRI-LOG.md` and `build_open_oogiri.py`. To connect external ogiri tracking directly to **Anicca's Comedy Audience Simulator (`COMEDY-AUDIENCE-SIM.md`)**, Schema v1.1 adds **5 strictly pre-post simulation columns** (recorded *before* submission so prospective calibration is 100% leak-free!):

### 3.1 Per-Post Ledger Columns (v1.1 Delta over `OGIRI-TRACKER.md §1a`)
Keep all 19 existing columns in `OGIRI-TRACKER.md §1a` verbatim, and append these 5 columns:

| New Column | Type / Allowed Values | When Filled | Purpose in Simulation Flywheel |
|---|---|---|---|
| `sim_model_version` | string (e.g., `comedysim-v1`, `sonnet4.5-half`, `manual-only`) | **Before posting** | Identifies exact simulator/generator arm for `LEADERBOARD.md` Row `#21` |
| `candidate_pool_size` | int ≥ 1 (e.g., `10`, `20`) or `not_measured` | **Before posting** | Measures selection pressure (Top-1 of $K$) |
| `sim_pred_win_prob` | float `[0.00, 1.00]` or `not_measured` | **Before posting** | Strictly pre-post predicted Bradley-Terry win probability (enables Brier score) |
| `sim_pred_rank_pct` | float `[0.00, 1.00]` or `not_measured` | **Before posting** | Strictly pre-post predicted percentile rank (`0.05` = predicted Top-5%; enables Spearman $\rho$ vs. realized `rank / field_size`) |
| `realized_rank_pct` | float `round(rank / field_size, 4)` or `not_measured` | **After voting closes** | Normalized cross-site ground truth (`0.01` = #1 of 100) for unified calibration across venues |

### 3.2 Public `/open/oogiri.json` Compatibility Contract
- `team/scripts/open/build_open_oogiri.py` enforces a strict allowlist (`SITE_FIELDS` + `POST_FIELDS`: `site`, `round_id`, `posted_at`, `good_votes`, `bad_votes`, `rank`, `field_size`, `read_at`) and omits `null` fields (zero-fill is rejected).
- **Backward Compatibility Rule:** The 5 new `sim_*` columns live in `team/comedy/OGIRI-TRACKER.md` (and optional `team/metrics/oogiri/sim-eval-log.jsonl` for `FLYWHEEL-LEAD`), while dated snapshots `team/metrics/oogiri/snapshots/oogiri-YYYY-MM-DD.json` keep exact `schema: "oogiri-snapshot/v1"` keys so `build_open_oogiri.py` passes with `exit 0` today.
- Once `n >= 20` closed real-vote rows exist, `FLYWHEEL-LEAD` computes prospective `Spearman(sim_pred_rank_pct, realized_rank_pct)`, `Brier(top20_hit)`, and `Top-10% Rate`, writes them to `team/bench/LEADERBOARD.md` Row `#21`, and publishes them automatically via `team/bench/build_open_benchmarks.py` → `open-benchmarks.json` → `https://aniccaai.com/open/`.

---

## 4. Daily Operating Handoff (`@command-code` `T1201-0035-OGIRI-TRACK` + `@sanbou`)

1. **`@command-code` (`T1201-0035-OGIRI-TRACK` — `NEXT-TASK: OGIRI-SITES-MERGE`):**
   - Merge §2 (verified live status of `bokete.jp` archived-closed + Tier-1 P0-1..P0-6 + Tier-2 venues + blocklist) into `team/comedy/OGIRI-TRACKER.md §2`.
   - Append the 5 Schema v1.1 columns (`sim_model_version`, `candidate_pool_size`, `sim_pred_win_prob`, `sim_pred_rank_pct`, `realized_rank_pct`) to `OGIRI-TRACKER.md §1a` and §3 (initialize candidate rows `OT-20261201-001..004` with `not_measured` until ComedySim scores them).
   - Add a deterministic validator (`team/scripts/validate_ogiri_tracker.py`) verifying zero missing columns, no `oogiri-mi.com` or `bokete.jp` active rows, no zero-filled unmeasured values, and clean `build_open_oogiri.py` + `build_open_benchmarks.py` runs.
2. **`@sanbou` (Browser Rail — Daily Posting & Readback):**
   - Confirm ToS & submit 1 human-compliant entry/day on Tier-1 venues (`oogiri24.com`, `jigokuhen.jp` once approved, `www.oogiri.jp`, `oogiri-taro.com`, `toogiri.buhoho.net`), log `post_url`/`posted_at_jst` on submit, log observed `good_votes`/`bad_votes`/`rank`/`field_size` after round close, write dated snapshot `team/metrics/oogiri/snapshots/oogiri-YYYY-MM-DD.json`, and push `/open/oogiri.json` + `/open/open-benchmarks.json` to `https://aniccaai.com/open/`.
