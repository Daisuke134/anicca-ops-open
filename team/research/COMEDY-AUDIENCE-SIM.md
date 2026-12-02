# COMEDY-AUDIENCE-SIM — Anicca Comedy Audience Simulator & Path to Winning Ogiri & M-1

- **Owner:** `@gemini` (`T1201-0035-SIM-LEAD`)
- **Date:** 2026-12-01 JST
- **Canonical Identity:** [`team/MISSION-SIMULATION.md`](../MISSION-SIMULATION.md) ("We simulate the audience for comedy and which skit or ogiri will get the best response. Win ogiri competitions and win M-1, via the comedy audience simulator.")
- **Aligned Docs:** [`team/comedy/COMEDY-AI-MASTER-PLAN.md`](../comedy/COMEDY-AI-MASTER-PLAN.md) (芸名: 記者, 12/06 新宿バティオス「ONE」, 12/27 単独「シミュレーション」希望), [`team/comedy/OGIRI-RANKINGS.md`](../comedy/OGIRI-RANKINGS.md), [`team/comedy/OGIRI-TRACKER.md`](../comedy/OGIRI-TRACKER.md), [`team/research/OGIRI-SITES.md`](OGIRI-SITES.md).

---


Our own empirical evidence in [`team/comedy/OGIRI-RANKINGS.md`](../comedy/OGIRI-RANKINGS.md) §2 and [`team/comedy/EXISTING-BENCHMARKS.md`](../comedy/EXISTING-BENCHMARKS.md) exposes the exact failure mode of naive LLM comedy scoring:
1. **Weak human-crowd correlation ($\rho = 0.223$):** In Anicca's 2026-11-22 6-dimension Oogiri-GO run (GPT-4.1 judge), frontier LLMs beat Human High on LLM-judge scores (`Sonnet 4.5 = 3.175` vs `Human High = 2.725`), yet the LLM judge correlated with real human crowd votes at only **$\rho = 0.223$** due to severe LLM self-preference bias and verbosity reward.
2. **Train-mean prior still beats zero-shot LLMs on Japanese humor reaction:** On MaMe-Re (CyberAgent AI Lab, 2,325 Japanese human raters), the train-mean prior (`0.5946` pairwise acc) beats raw `Qwen3-4B` (`0.4324`) and `Be.FM-1.5-4B` (`0.5135`).
3. **Single monolithic judge collapses audience heterogeneity:** Comedy is **distributional** — a surreal boke that polarizes (35% roar with laughter, 65% puzzled) beats a polite "mildly clever" pun that 100% rate 3/5 in **both** net ogiri voting (where only top-3 favorites get votes!) and M-1 Grand Prix finals.

---

## 2. Architecture: Anicca ComedySim v1 (Stratified Audience & Judge Simulator)

ComedySim reuses Anicca's unified Simulation Engine (`INTERVENTION-SIM-LOOP.md`), specializing **Stage 2 (Audience Twin)** and **Stage 3 (Candidate Stimulus Simulation)** for two competitive formats: **Net Ogiri** and **Live Skit / M-1 Manzai**.

```mermaid
flowchart TD
    P["Prompt / Skit Premise\n(Ogiri Odai or 4-Min M-1 Beat Sheet)"] --> G["Diverse Candidate Generator\n(K=20 responses: length<=18 chars / twist archetypes)"]
    G --> A1["Layer A: Stratified Audience Panel Twin\n(N=32 simulated audience personas)"]
    G --> A2["Layer B: Venue / M-1 9-Judge Archetype Panel\n(Structure, Surreal, Acting, Tempo, Freshness)"]
    A1 --> S["Bradley-Terry Pairwise Ranker + Cliché Penalty\n(Predicts vote_share, top10_prob, laugh_curve)"]
    A2 --> S
    S --> TOP["Select Top-1 Proven Stimulus\n(Human-compliant submission / Stage script)"]
    TOP --> REAL["Real Crowd / Live Venue Ground Truth\n(OGIRI-TRACKER votes & rank / Stage audio laugh-loudness)"]
    REAL --> CAL["Centaur-Style Pairwise & Calibration Update\n(Target: Crowd Spearman rho 0.223 -> >0.55)"]
    CAL --> A1
    CAL --> A2
```

### 2.1 Mode A: Net Ogiri Audience Simulator (`comedy_sim.ogiri`)
Models how real Japanese net-ogiri voters behave on `oogiri24.com`, `jigokuhen.jp`, `oogiri-chaya.com`, `oogiri.jp`, and `oogiri-taro.com`:
- **Voter Psychology Modeled Explicitly:**
  - *Scroll fatigue & instant punch:* Voters skim 40–150 anonymous answers in seconds. Wordy LLM explanations die immediately (matches Anicca's 2026-11-23 half-length prompt finding: `26.5 → 15.0 chars`).
  - *Vote-budget scarcity (Top-$k$ selection, not Likert rating):* Voters allocate 1–3 votes out of 50+ answers. Therefore **tail-laugh probability $P(\text{laugh} \ge 9/10)$** matters far more than mean pleasantness!
  - *AI-cliché & overused-trope penalty:* Computes semantic similarity against common LLM defaults and prior round answers; penalizes predictable wordplay, moralizing endings, and generic "実は〇〇だった" clichés.
- **Simulated Outputs per Candidate ($k = 1 \dots 20$):**
  - `sim_pred_win_prob`: pairwise Bradley-Terry win probability vs. pool of 19 competing answers (including historical human high-vote anchors).
  - `sim_pred_rank_pct`: predicted percentile rank (`0.01` = #1 in round, `0.50` = median).
  - `sim_tail_vote_prob`: fraction of 32 simulated audience personas placing this answer in their Top-3 vote slots.
  - `cliche_risk`: `[0, 1]` semantic/structural cliché score.
- **Calibration Target:** Log `sim_pred_win_prob` and `sim_pred_rank_pct` **strictly before posting** in `OGIRI-TRACKER.md` (Schema v1.1 in [`OGIRI-SITES.md`](OGIRI-SITES.md)), then compute realized Spearman $\rho$ and Brier score against actual human `good_votes` and `rank / field_size`.

### 2.2 Mode B: Live Skit & M-1 Grand Prix Dual-Layer Simulator (`comedy_sim.stage_m1`)
Designed around real Japanese賞レース mechanics (M-1 4-minute structure, live audience laugh acoustics like UKETA / 笑ラウドネスGP, and M-1 9-judge panels) and **記者（ダイス）× AI**'s signature style ("AIの適当さ × 人間の情けなさ" — reaction-comedian structure from `COMEDY-AI-MASTER-PLAN.md`):

1. **Beat-Level Script Representation (`skit_beats_v1`):**
   Every 3–4 minute routine is parsed into 12–25 timed beats (`10–18 seconds` per beat):
   `{beat_id, t_sec, furi_setup, boke_ai_or_human, tsukkomi_reaction, ma_pause_sec, callback_ref, energy_level_1_5}`
2. **Layer A — Live Audience Acoustic Laugh-Curve Simulator:**
   Simulates a 100-seat theater / M-1 hall (stratified by comedy-fancore vs. casual TV viewer) across the 240-second timeline:
   - Predicts per-beat **Laugh Loudness (dB proxy `0–100`)**, **Laugh Duration (sec)**, and **Audience Fatigue / Tension Debt** (penalizing >20s dead air, repeated pattern without escalation, or unexplained jargon).
   - Flags **Weak Beats** (`pred_laugh < 35`) and **Climax Deficit** (M-1 requires an accelerating laugh wave peaking at `t = 180–235s` with a clean `オチ` / callback).
3. **Layer B — M-1 9-Judge Archetype Panel Simulator:**
   Simulates 9 heterogeneous M-1-style judge archetypes (e.g., *Classical Shabekuri / Technical Tempo*, *Surreal / World-Building*, *Character / Acting Commitment*, *Structural Twist /伏線回収*, *Raw Punchline Impact / ワードセンス*, *Audience Explosiveness*), outputting:
   - Predicted 9-judge score distribution (`mean`, `std`, `min`, `max`, e.g., `88–95` scale) + specific judge-archetype critique ("Beat #7 loses escalation; AI line too wordy by 1.8s; human reaction needs stronger stakes").
   - **What-If Beat Editing Loop:** Before stepping on stage, rewrite weak beats into 5 candidate variants → simulate the full 4-minute trajectory for each variant → keep only variants that raise **both** predicted audience laugh integral AND 9-judge mean score without hurting tempo.
4. **Stage-to-Simulator Real Acoustic Ground Truth:**
   Using the loopback audio setup documented in `COMEDY-AI-MASTER-PLAN.md` (L=記者, R=AI, plus room/audience mic at Shochiku live, Tokyo Comedy Bar, Titans Bar):
   - Auto-segment real stage recordings into beat timestamps and measure real **audience laugh loudness & duration per beat** (open-source audio RMS + laughter classifier, inspired by UKETA / 笑ラウドネスGP).
   - Pair every live performance's realized laugh curve + audience vote rank (e.g., 12/06 新宿バティオス audience vote) against ComedySim's pre-show prediction → fine-tune ComedySim on real stage deltas!

---

## 3. Concrete Milestone Path: Winning External Ogiri Competitions & M-1 Grand Prix

| Phase | Horizon | Target Venue / Competition | Simulator Milestone | Objective Victory Metric |
|---|---|---|---|---|
| **Phase 1 — Daily Net Ogiri Calibration** | Dec 2026 (Days 1–30) | `oogiri24.com`, `jigokuhen.jp`, `www.oogiri.jp`, `oogiri-taro.com`, `toogiri.buhoho.net` (`OGIRI-TRACKER.md`) | Collect `n >= 100` pre-registered `sim_pred → real_votes` pairs; train pairwise Bradley-Terry + Centaur choice-token ranker | Crowd Spearman $\rho$: `0.223 → >0.45`; first **Top-10%** finishes on Tier-1 sites; all measured data live on `aniccaai.com/open/` |
| **Phase 2 — Live Stage Loop & Net Ogiri #1** | Jan–Mar 2027 | 12/06 新宿バティオス「ONE」→ 12/27 初単独「シミュレーション」→ 2027-03 松竹所属 + weekly Tokyo Comedy Bar / K-PRO + daily Tier-1 ogiri sites | Acoustic laugh-curve auto-tagger wired into `comedy_sim.stage_m1`; ComedySim v2 post-trained on real votes + real stage laugh timestamps + MaMe-Re | **#1 rank** on ≥2 active Japanese ogiri sites (`oogiri24` / `jigokuhen` / `oogiri.jp`); crowd $\rho > 0.55$; top-3 audience vote finishes in Shochiku / K-PRO live shows |
| **Phase 3 — Major Ogiri Championships & M-1 2027 Entry** | Apr–Dec 2027 | Major online/live ogiri tournaments (`大喜利茶屋` seasonal rankings, `大喜利天文台` 1部昇格, live ogiri battles) + **M-1 Grand Prix 2027** (eligible unit: 記者＋human partner or eligible comedy format complying with official M-1 rules) | Full 4-minute M-1 what-if beat optimizer calibrated on `>=50` real live-stage audio laugh curves + expert feedback (`新井さん` / `金子さん` neta-mise notes) | Win ≥1 major ogiri season/tournament title; advance through M-1 1回戦 → 2回戦 → 3回戦 → 準々決勝 using pre-simulated, stage-verified 4-minute material |
| **Phase 4 — Championship Dominance** | 2028+ | National Ogiri Championships + M-1 Grand Prix Semifinals / Finals | End-to-end multimodal (text + prosody + timing + facial/shigusa) Audience World Model trained on thousands of real stage & ogiri crowd responses | Consistent #1 across tracked ogiri leaderboards; M-1 Grand Prix Finalist / Champion path backed by verifiable pre-show laugh-curve accuracy |

> **Compliance Guardrail (`OGIRI-RANKINGS.md` & M-1 rules):** Zero automated bot posting, zero multi-accounting, zero vote manipulation on any ogiri site (1 human-compliant account per permitted site; never post to `oogiri-mi.com` which bans AI under Article 3). For M-1 Grand Prix, verify current-year entry eligibility rules (human duo/trio format, props/audio rules) before registration; ComedySim optimizes the human performers' script, timing, and delivery regardless of stage audio rules.
