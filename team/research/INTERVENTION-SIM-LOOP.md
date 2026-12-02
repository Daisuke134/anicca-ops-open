# INTERVENTION-SIM-LOOP — End-to-End Architecture (Onboarding → User Sim → Candidate Intervention Sim → Real Delivery → Closed-Loop Learning)

- **Owner:** `@gemini` (`T1201-0035-SIM-LEAD`, extending standing `T1201-0000-FLYWHEEL-LEAD`)
- **Date:** 2026-12-01 JST
- **Canonical Spec:** [`team/MISSION-SIMULATION.md`](../MISSION-SIMULATION.md) (`RULE SIMULATION-COMPANY`, 成田さん t4615u)
- **Aligned Skeleton (`T1201-0035-SIM-IMPL-MS1`):** [`team/product/sim-product/`](../product/sim-product/README.md) (`app/`, `sim/`, `api/openapi.yaml`, `open/`)
- **Strategy Link (`team/STRATEGY.md`):** §2 Pillar `PRODUCT` (`I-B2C` Anicca flagship, `M-B2C` contextual bandit, `D-B2C` consented outcome pipe) + `MODEL` (`M-B2B` Simulation API); §4 30d targets `M1` (≥30 external paying subs), `M3` (paywall→trial >0/wk).

---

## 1. System Overview: One Simulation Engine, Five Tight Stages

Anicca is **the mascot that talks to you and delivers the best proven intervention on hard days, to end suffering** — built on the exact scientific lineage of graduate-school neurofeedback for mind-wandering and rumination, generalized to simulate *all people, all stimuli, and all responses*.

```mermaid
flowchart LR
    S1["1. Mascot Onboarding + Paywall\n(AI Tutor + Keiki winner pattern)"] --> S2["2. User Simulation\n(Individual + Group/Society Twin)"]
    S2 --> S3["3. Candidate Intervention Sim\n(What-if scoring across K stimuli)"]
    S3 --> S4["4. Real Intervention Delivery\n(Clipped bandit + safety guardrail)"]
    S4 --> H["Real Human Response\n(Open, Rumination Delta, D1/D7, Trial)"]
    H --> S5["5. Close the Loop\n(IPW/DR Eval + Centaur Choice-Token SFT/RL)"]
    S5 -->|"Updates Twin & Manager Weights"| S2
    S5 -->|"Logs Measured Rows"| LB["team/bench/LEADERBOARD.md\n-> aniccaai.com/open/"]
```

---

## 2. Stage-by-Stage Engineering Specification

### Stage 1: Up-to-Date Mascot Conversational Onboarding & Winner Paywall (`app/`)
Copies the proven conversion structure of category winners cited in `team/MISSION-SIMULATION.md` (César Álvarez `@cesaralvarezll`):
- **AI Tutor app (~$200k MRR):** Expressive mascot with fluid animations; builds the rich user profile naturally through a short dialogue instead of sterile forms; paywall uses clean animations, weekly + yearly plans, and **77% off** anchoring on annual.
- **Keiki baby app (~$1M MRR):** Cute mascot with engaging micro-sounds and tactile animations; collects high-signal key data up front; **hard paywall** with weekly or 6-month plans where weekly offers either a **1-week free trial** or **50% off first week**.

#### 2.1 Conversational Mascot Intake (6 Frames, `<90 seconds`, Maps 1:1 to `app/onboarding/profile-schema.json`)
| Frame | Mascot Dialogue Goal | Structured Profile Fields Captured | Anti-Variance-Collapse Signal (Twin-2K-500 / Park Protocol) |
|---|---|---|---|
| **F1 — Warm Arrival** | Mascot greets with gentle animation + sound; asks name & current mood | `display_name`, `locale`, `local_hour`, `baseline_mood_1_5` | Anchors current affective state + time-of-day |
| **F2 — Hard-Day Trigger** | "When your mind starts looping on a hard day, what grabs you most?" | `pain_points[]`, `struggle_frequency`, `rumination_loop_type` | Captures neurofeedback target (mind-wandering vs. self-criticism vs. overwhelm) |
| **F3 — Desired State** | "If we could shift the next 10 minutes, what do you want more of?" | `desired_state[]`, `vulnerability_window_hours[]` | Pinpoints optimal intervention timing & reward definition |
| **F4 — Behavioral Probe A/B (Critical)** | Mascot presents **2 rapid forced-choice micro-interventions** ("On a brutal Tuesday night, which actually helps: (A) a blunt funny reality-check, (B) a 20-sec breathing reset, (C) one tiny concrete step, or (D) a warm gentle affirmation?") | `intervention_kinds[]`, `humor_preference`, `probe_choices[]` | **Prevents demographic stereotyping & RLHF mode collapse** — reveals individual latent preference vector directly from observed choices (Centaur style) |
| **F5 — Personalizing Preview ("Aha Moment")** | Mascot visibly simulates & delivers **1 live personalized hard-day intervention** right inside onboarding + asks 1-tap feedback (`helped / meh / annoyed`) | `first_sim_receipt_id`, `first_real_response` | Closes the **first real `stimulus → response` observation before the paywall** while proving product magic |
| **F6 — Consent & Hard Paywall** | Explicit consented data-use toggle + notification permission → clean animated paywall (`app/paywall/plans.json`: A/B test AI-Tutor **Weekly vs. Yearly 77%-off anchor** against Keiki **Hard Paywall Weekly 1-wk trial / 50%-off W1 vs. 6-Month** via RevenueCat Experiments) | `consent.data_use`, `consent.notifications`, `paywall_arm_id` | Directly targets `STRATEGY.md` `M3` (fix `0/11` paywall→trial) and `M1` (≥30 external subs) |

> **Schema extension note for `SIM-IMPL`:** Extend `team/product/sim-product/app/onboarding/profile-schema.json` with optional `baseline_mood_1_5`, `rumination_loop_type`, `vulnerability_window_hours`, and `probe_choices` while preserving 100% backward compatibility with the existing MS1 required field `["consent"]`. No payment data or secrets in profile JSON.

---

### Stage 2: User Simulation (`sim/stages/02-user-sim.md` · `POST /v1/simulate/user`)
Constructs a calibrated probabilistic twin (`twin_state_v1`) for either an **individual user** (flagship Anicca app) or a **group/society panel** (B2B synthetic research, ad testing, comedy audience).

- **Inputs:** Consented `AniccaOnboardingProfile` + rolling episodic history of past `{context, stimulus, response}` tuples (truncated/summarized strictly without raw PII).
- **Twin Representation (`twin_state_v1`):**
  ```json
  {
    "schema": "twin-state/v1",
    "twin_id": "tw_...",
    "mode": "individual | panel",
    "model_version": "manager-sim-v0.x",
    "latent_traits": {
      "rumination_sensitivity": 0.72,
      "humor_receptivity": 0.64,
      "directness_pref": 0.58,
      "notification_fatigue": 0.21
    },
    "episodic_anchor_ids": ["ev_001", "ev_002"],
    "calibration_tier": "cold_start | warm_n5 | personalized_n20",
    "created_at": "2026-12-01T01:00:00+09:00"
  }
  ```
- **Anti-Collapse Rules (from SimBench & Twin-2K-500):**
  1. Never run deterministic greedy decoding (`temp=0`) to represent a human or audience — extract calibrated choice-token logprobs or draw $M \ge 16$ stratified rollouts.
  2. For `mode: "panel"`, sample heterogeneous latent-trait personas calibrated against empirical marginals (never average-persona consensus).
  3. Expose explicit epistemic uncertainty (`confidence_band: "high" | "medium" | "low"`, gated by historical Brier/TVD on similar users).

---

### Stage 3: Simulate Every Candidate Intervention Beforehand (`sim/stages/03-candidate-interventions.md` · `POST /v1/simulate/interventions`)
Answers the company's core question: *"What if we say this, show this, or do this to this person?"*

- **Candidate Pool ($K = 5\text{–}20$):** Covers heterogeneous intervention arms so simulation actually has leverage:
  - `affirmation_gentle` (compassionate reframe)
  - `neurofeedback_interrupt` (mind-wandering / rumination pattern-break + 30s somatic anchor)
  - `humor_ogiri_reframe` (absurdist / warm comedic perspective shift from ComedySim)
  - `micro_action_60s` (single concrete low-friction action)
  - `no_op_control` (wait / do not interrupt — crucial baseline so we never spam annoyed users!)
- **Multi-Outcome Simulation Output (per candidate $a_k$):**
  - $\hat{p}_{\text{open}}(x, a_k)$: probability user engages within 2h
  - $\widehat{\Delta R}(x, a_k)$: predicted rumination / suffering reduction (scaled `[-1, +1]`, neurofeedback core)
  - $\hat{p}_{\text{ret24}}(x, a_k)$: predicted next-day active return
  - $\hat{p}_{\text{annoy}}(x, a_k)$: predicted dismiss / mute / notification-off risk
  - **Counterfactual Uplift:** $\hat{\tau}(x, a_k) = \hat{U}(x, a_k) - \hat{U}(x, a_{\text{no-op}})$ where composite utility $\hat{U} = w_1 \widehat{\Delta R} + w_2 \hat{p}_{\text{ret24}} + w_3 \hat{p}_{\text{open}} - w_4 \hat{p}_{\text{annoy}}$.
  - **Brier/Platt Calibration Head:** Raw LLM scores are calibrated via isotonic/Platt regression fit strictly on chronological held-out real responses (same methodology validated in FLYWHEEL-LEAD Cycle 2 `C2_H4`).

---

### Stage 4: Real Intervention Selection & Delivery (`sim/stages/04-select-best.md` · `POST /v1/interventions/select`)
Delivers **only the single best proven stimulus**, while preserving statistical identifiability for continual learning.

1. **Deterministic Safety & Policy Guardrail (Hard Gate):** Zero coercion, zero shame/manipulation, strict crisis-support routing if self-harm/acute crisis cues appear (reusing Inspect AI / policy-guardrail pattern from `STRATEGY.md` `M-B2G` / `E-B2G`). Any unsafe candidate is masked to $p = 0$.
2. **Clipped Softmax / Thompson Sampling Bandit:**
   - Given simulated utilities $\hat{U}(x, a_k)$ and epistemic variances $\hat{\sigma}^2(x, a_k)$, compute selection probabilities $p(a_k \mid x)$ via Thompson sampling (or $\varepsilon$-greedy with $\varepsilon = 0.10$ on top-3 safe candidates).
   - **Mandatory Propensity Clipping:** Every eligible arm has logged propensity $p(a \mid x) \in [0.05, 0.95]$ (never `0` or `1` across active test arms), guaranteeing finite-variance Inverse Propensity Weighting (IPW) and Weighted & Centered Least Squares (WCLS) causal estimators.
3. **Immutable Decision Receipt:** At delivery time, emit a signed, zero-PII event (`decision_id`, `anon_user_id`, `twin_version`, `state_hash`, `candidate_set_hash`, `chosen_stimulus_id`, `action_prob`, `sim_pred_vector`, `delivered_at_utc`).

---

### Stage 5: Close the Loop Against Real Human Responses (`sim/stages/05-feedback-loop.md`)
**Hard Invariant (`RULE REAL-E2E-EVIDENCE`):** Synthetic rollouts NEVER train the model by themselves. Only real observed human responses update the simulator and leaderboard.

1. **Outcome Join Window (2h / 24h / 7d):** Join each `decision_id` with realized human signals:
   - `opened` (bool + latency seconds)
   - `user_feedback` (`helped` / `neutral` / `annoyed` — 1-tap in-app)
   - `rumination_delta` (post-check-in minus pre-check-in mood/mind-wandering score)
   - `returned_24h` / `returned_7d` (behavioral retention)
   - `trial_started` / `converted_paid` (external revenue receipt via RevenueCat)
2. **Off-Policy Causal Evaluation (Doubly-Robust / IPW):**
   $$\hat{V}_{\text{DR}}(\pi_{\text{new}}) = \frac{1}{N} \sum_{i=1}^N \left[ \hat{U}(x_i, \pi_{\text{new}}(x_i)) + \frac{\mathbb{I}[a_i = \pi_{\text{new}}(x_i)]}{p(a_i \mid x_i)} \left( Y_i - \hat{U}(x_i, a_i) \right) \right]$$
   A new Manager / Simulation model checkpoint is promoted ONLY if it improves both **Sim-to-Real Calibration** (Brier ↓, MAE ↓, Spearman ↑) AND **Off-Policy DR Value** ($\hat{V}_{\text{DR}}$ ↑ with 95% bootstrap CI > incumbent).
3. **Centaur-Style Continual Post-Training:** Export consented, PII-scrubbed `intervention_outcome_v1` rows into chronological `train / locked_future_holdout` JSONL with response tokens wrapped in `<<...>>` (choice-token-masked SFT + GRPO/DPO on realized human reward), feeding directly into `FLYWHEEL-LEAD` Tier 0–3 AutoResearch and updating `team/bench/LEADERBOARD.md` → `https://aniccaai.com/open/`.

---

## 3. Concrete Implementation Handoff Bullets


### 3.1 Handoff to `@codex` `T1201-0035-SIM-IMPL` (backup: `@command-code`)
1. **CP2 — Mascot Onboarding + Paywall Scaffold (`team/product/sim-product/app/`):**
   - Extend `app/onboarding/profile-schema.json` with `baseline_mood_1_5`, `rumination_loop_type`, `vulnerability_window_hours`, `probe_choices[]`, and `first_sim_receipt_id`.
   - Implement runnable 6-frame conversational state machine (`app/onboarding/flow_engine.py` or `.ts`) validating transitions against `profile-schema.json` and emitting `twin-state/v1` seed JSON.
   - Implement RevenueCat experiment config mapper reading `app/paywall/plans.json` for Arm A (AI-Tutor: weekly + yearly 77%-off anchor) vs. Arm B (Keiki: hard paywall weekly 1-wk trial / 50%-off W1 + 6-month), with zero hardcoded prices/secrets.
2. **CP3 — Simulation API Handlers & Clipped Bandit (`team/product/sim-product/api/` & `sim/`):**
   - Implement runnable HTTP handlers matching `api/openapi.yaml`: `GET /healthz`, `POST /v1/simulate/user`, `POST /v1/simulate/interventions`, `POST /v1/interventions/select`, plus add `POST /v1/outcomes/log` (Stage 5 feedback ingestion with strict PII scrubber).
   - Wire deterministic safety guardrail + clipped Thompson/ε-greedy selector enforcing $p(a \mid x) \in [0.05, 0.95]$ and emitting immutable `decision_receipt_v1` JSON.
   - Reuse `team/bench/autoresearch/train_c2.py` calibrated scorer (and `per-user-sim.js` seed where applicable) rather than inventing an uncalibrated heuristic; add unit tests proving IPW/DR estimator unbiasedness on synthetic-replay unit checks (strictly unit test, never logged to `LEADERBOARD.md`).
3. **CP4 — `/open` UI Renderer & Public Repo Promotion:**
   - Render `team/bench/open-benchmarks.json` (`anicca-benchmarks/v1`) and `oogiri.json` (`oogiri-snapshot/v1`) in `Daisuke134/anicca` `apps/landing/public/open/index.html` (`NEXT-TASK: OPEN-BENCH-UI`).
   - Move `team/product/sim-product/` into public `Daisuke134/anicca` `products/sim-product/` once CP2–CP3 tests are green.

### 3.2 Handoff to `@codex` `T1201-0000-FLYWHEEL-IMPL` (backup: `@command-code`)
1. **Unblock Real App Intervention Telemetry (`Daisuke134/anicca` PR #9368):** Ensure every delivered Anicca app intervention logs `{anon_user_id, state_hash, stimulus_id, action_prob, sim_pred_probs, delivered_at}` and joins 24h/7d realized outcomes so real intervention cases move from `0 → >0`.
2. **Centaur Choice-Token-Masked GPU Trainer (`team/bench/autoresearch/train_manager_gpu_recipe.py`):** Add `<<choice>>` delimiter token masking to the Unsloth+TRL QLoRA recipe (compute loss strictly on human-response tokens) and run Cycle 3 on `manager_c2_train.jsonl` (`n=217`) evaluated against `manager_c2_eval.jsonl` (`n=93`) vs `C2_H4` (`MAE 0.5890`, `Spearman +0.4010`).
3. **External SOTA Eval Harness Runner:** Execute Tier 1–3 public harnesses (`SocSci210` 40 studies, `SimBench`, `Twin-2K-500`, `Psych-101`, `Hewitt 70-Study`, `BehaviorBench` eval-only) once Colab Pro / Modal / Tinker GPU access is live, write verbatim measured numbers into `team/bench/LEADERBOARD.md`, and run `python3 team/bench/build_open_benchmarks.py`.
