# SIM-EVAL-SUITE — Anicca Simulation Evaluation Suite & Centaur Compute Plan

- **Owner:** `@gemini` (`T1201-0035-SIM-LEAD`, extending standing `T1201-0000-FLYWHEEL-LEAD`)
- **Date:** 2026-12-01 JST
- **Canonical Identity:** [`team/MISSION-SIMULATION.md`](../MISSION-SIMULATION.md) (`RULE SIMULATION-COMPANY`, 成田さん t4615u)
- **Strategy Link (`team/STRATEGY.md`):** §2 Pillar `EVAL / MODEL`, §3 Flywheel (`Data → Model → Eval → Product → Revenue`), §4 `M7` (`ManagerBench` public leaderboard), §5.5 Research; 20% Engine allocation feeding 70% Core B2C/B2B revenue.
- **Public Publication Target:** `https://aniccaai.com/open/` (public repo `Daisuke134/anicca`, built from [`team/bench/LEADERBOARD.md`](../bench/LEADERBOARD.md) via `python3 team/bench/build_open_benchmarks.py` → `team/bench/open-benchmarks.json`).
- **Evidence Gate:** `RULE REAL-E2E-EVIDENCE` — zero mock/synthetic numbers as empirical results; zero cross-stack mixing; explicit `UNMEASURED` / `RUNNABLE` / `BLOCKED` tags; strict license enforcement (never train on CC BY-NC-ND eval-only benchmarks).

---

## 1. Research Synthesis: Centaur & Prior Human-Simulation Literature

### 1.1 Centaur (Binz, Schulz et al., *Nature* 2025; `arXiv:2410.20268`)
- **What Centaur proved:** Fine-tuning an open-weight LLM (`Llama-3.1-70B`) with **QLoRA** on **Psych-101** (>10,000,000 trial-by-trial human choices from 60,000+ participants across 160 psychology experiments) in **~5 days on a single 80GB A100 GPU** (via Unsloth) produced a unified foundation model of human cognition that beats classical domain-specific cognitive models on held-out participants, generalizes to modified task structures and novel cover stories, and spontaneously aligns its internal hidden representations with human neural activity.
- **Key Architectural Secret (Adopt Immediately):** **Choice-token loss masking (`<<choice>>`).** Centaur formats experiments as plain natural-language transcripts and computes cross-entropy loss **exclusively on the tokens representing actual human choices**, ignoring prompt/cover-story tokens. This focuses 100% of gradient updates on conditional human response distributions $P(y_t \mid x_{1:t}, y_{1:t-1})$.
- **Critical Limitations of Centaur (Where Anicca Differentiates & Wins):**
  1. *Lab-task circularity & observational-only scope:* Psych-101 measures passive lab choices (bandits, risky gambles, memory trials), not real-world longitudinal life interventions (rumination interrupts, habit formation, paywall conversion, live comedy laughter).
  2. *Micro-mechanism & reaction-time divergence (Bowers et al. critiques):* Matches macro choice probabilities better than fine-grained timing/working-memory bottlenecks.
  3. *Prompt-shortcut overfitting (National Science Open critique):* Models can exploit structural formatting shortcuts in lab prompts unless tested on strict temporal/out-of-domain holdouts and real closed-loop behavioral outcomes.
  4. *No active intervention optimization:* Centaur predicts *what happens*; Anicca closes the causal loop to **select and deliver the best proven intervention** and re-train on the resulting real human response.

### 1.2 Prior & Contemporary Simulation Benchmarks (2023–2026)
| Lineage | Primary Paper | Core Finding Anicca Must Design Around |
|---|---|---|
| **Causal RCT Effect Prediction** | **Hewitt, Ashokkumar, Willer et al.** (*Nature* / 2024, 70 pre-registered nationally representative survey RCTs) | Frontier LLMs forecast experimental treatment effects at $r = 0.85\text{–}0.90$ across demographic subgroups, matching/beating human forecasters. Proves LLM simulation has genuine zero-shot causal-effect signal — our baseline bar for intervention what-if prediction. |
| **Interview → Digital Twin** | **Park et al. / Simile** (`arXiv:2411.10109`, 1,000-People Protocol) | 2-hour qualitative interviews → generative twins reach 72.8% raw GSS accuracy (85% of 2-week human test-retest ceiling). Proves rich conversational onboarding beats static demographic checkboxes. |
| **Variance Collapse Audit** | **Toubia et al. — Twin-2K-500** (2025, 2,058 US participants × 500+ Qs) | Frontier LLMs suffer severe **variance collapse** (under-predicting human heterogeneity across economics, pricing, psychology). Anicca must track distribution dispersion (Variance Ratio / EMD / Wasserstein-1), not just mean accuracy. |
| **Alignment-Simulation Tradeoff** | **Hu et al. — SimBench** (ICLR 2026, `arXiv:2510.17516`, 20 global datasets) | Published SOTA is only **~40.80 / 100**. Simulation fidelity scales log-linearly with parameter count, **does NOT improve with Chain-of-Thought inference compute**, and **RLHF/instruction-tuning degrades high-entropy human distributions** into consensus-average personas. |
| **Survey Distribution Tuning** | **Kolluri et al. — SocSci210 / Socrates** (EMNLP 2025, `arXiv:2505.10839`) | Post-training Qwen-14B on social-science response distributions cuts Wasserstein-1 from `0.174` (GPT-4o) to **`0.151`** across 40 unseen studies (empirical ceiling `0.125`). |
| **Unified Multi-Capability Eval** | **BehaviorBench UMich** (COLM 2026, `arXiv:2606.24162`) & **Salesforce BehaviorBench** (`arXiv:2606.02798`) | Splits Individual vs. Distributional prediction (Be.FM-1.5-4B reaches `95.3%` distributional win rate; **CC BY-NC-ND — EVAL ONLY**). Salesforce tracks 141k belief + 1.48M real observed trade traces. |
| **Long-Horizon & Action Steering** | **OmniBehavior** (`arXiv:2604.08362`) & **AgentPersonaBench / APB** (`arXiv:2610.04379`) | Exposes "persona homogenization" & utopian/positive-average bias over long horizons (`OmniBehavior`), and tests whether persona conditioning steers **observable actions** rather than self-reported opinions (`APB`). |
| **Consolidated Post-Training** | **OSim / OdySim** (CMU-LTI, `arXiv:2606.14199`) | Consolidated post-training + held-out simulation suite (SocSci210 slice, HUMANUAL, AlignX) showing multi-domain behavioral transfer. |
| **Humor & Crowd Reaction** | **MaMe-Re** (`arXiv:2602.15842`), **Oogiri 6-Dim** (`arXiv:2511.09133`), **Oogiri-Master** (`arXiv:2512.21494`), **HumorBench** (`arXiv:2507.21476`) | LLM-as-a-judge correlates weakly with real human ogiri votes ($\rho = 0.223$, verified in Anicca 2026-11-22 run); train-mean prior still beats zero-shot LLMs on full MaMe-Re splits. Real human votes are non-negotiable ground truth. |

---

## 2. The Canonical 5-Tier Simulation Eval Suite (For Every `FLYWHEEL-LEAD` Cycle)

Every cycle of `T1201-0000-FLYWHEEL-LEAD` executes the applicable tiers below against immutable frozen/chronological splits, writes measured numbers into [`team/bench/LEADERBOARD.md`](../bench/LEADERBOARD.md), and regenerates `team/bench/open-benchmarks.json` for `https://aniccaai.com/open/`.

| Tier | Cadence & Compute | Suites (`LEADERBOARD.md` Row IDs) | Primary Metrics & Promotion Gate | License / Usage Boundary |
|---|---|---|---|---|
| **Tier 1 — Individual Cognitive & Digital-Twin Fidelity** | **Every GPU checkpoint** (Colab Pro / Modal / Tinker) | `#9` **Psych-101 / Centaur** (held-out experiments + OOD cover stories) · `#10` **Twin-2K-500** (individual accuracy + variance-collapse ratio) · `#16` **1,000-People Protocol** (applied internally to Anicca app onboarding twins) | Choice NLL (↓), Individual Acc (↑), **Variance Ratio $\in [0.85, 1.15]$** (hard gate against RLHF mode collapse) | Psych-101 / Twin-2K-500 academic verification before commercial training; 1,000-People protocol only (no closed raw data) |
| **Tier 2 — Group & Society Distribution Fidelity** | **Every GPU checkpoint** (weekly / per milestone) | `#5` **BehaviorBench (UMich)** · `#6` **SocSci210 (40 unseen studies)** · `#8` **SimBench (20 global datasets)** · `#11` **OpinionQA** · `#12` **OSim / OdySim** | Wasserstein-1 (↓, target `<0.151` on SocSci210), SimBench Score `/100` (↑, target `>40.80`), Mean Win Rate (↑) | **CRITICAL:** BehaviorBench is `CC BY-NC-ND 4.0` — **STRICTLY EVAL ONLY, ZERO TRAINING** |
| **Tier 3 — Causal Intervention Effect & Long-Horizon Behavior** | **Every GPU checkpoint + Weekly App Replay** | `#3` **MG-06 Hillstrom Uplift** · `#4` **EBA Calibration** · `#13` **BehaviorBench (Salesforce)** · `#17` **Hewitt 70-Study RCT Mega-Study** · `#18` **OmniBehavior** · `#19` **AgentPersonaBench (APB)** · **Anicca Live App Replay (PR #9368)** | Treatment-Effect $r$ (↑, bar `0.85`), Qini/AUUC (↑), Brier/ECE (↓), Action-Steering Fidelity (↑), Long-Horizon Homogenization Drift (↓) | Public academic benchmarks + consented zero-PII Anicca app `intervention_outcome_v1` rows |
| **Tier 4 — Comedy Audience & Live Human-Vote Ground Truth** | **Daily tracking + Per ComedySim release** | `#7` **MaMe-Re** (Japanese humor reaction) · `#15` **HumorBench (EN)** · `#20` **Oogiri 6-Dim / Oogiri-Master** · `#21` **External Ogiri Live Human Votes (`OGIRI-TRACKER.md`)** + Live stage laugh-density logs (Shochiku 12/06 → M-1) | Pairwise Acc (↑, beat MaMe-Re prior `0.5946`), Crowd-Vote Spearman $\rho$ (↑, beat GPT-4.1 `0.223` → target `>0.55`), Real Site Top-10% / #1 Finish Rate | MaMe-Re CC BY 4.0 (+ credit); HumorBench MIT; Oogiri-Master data **BLOCKED** until rights/robots cleared; `OGIRI-TRACKER.md` 100% first-party human-observed receipts |

---

## 3. Compute Scaling & Efficiency Plan ("Learn from Centaur; Use More Compute Effectively")

Centaur demonstrated that **data representation + loss masking** beats naive brute-force compute: 1× A100 80GB × 5 days with choice-token-masked QLoRA beat giant unadapted frontier models across 160 behavioral tasks.

### 3.1 Four-Tier Compute Ladder
| Compute Tier | Hardware / Credit Source | Budget & Status (2026-12-01) | Workload Assigned |
|---|---|---|---|
| **Tier A — Always-On CPU AutoResearch** | Local worker VM (`box-s2`, CPU) | `$0` (active now) | Karpathy AutoResearch loops (`prepare_c2.py` / `run_hillclimb_c2.py`), TF-IDF/Ridge/GBDT/Bradley-Terry ratchets, calibration & IPW/DR offline replay, schema/PII gates |
| **Tier B — Immediate Zero-Incremental-Cash GPU** | **Colab Pro** (`454.76 CU` paid) + **Modal Starter** (`$30/mo` free tier) + **Tinker** (`$150` promo credit) | Already paid / free credits (waiting on `@sanbou` key provisioning in `secrets/credentials.sops.json`) | Unsloth+TRL QLoRA SFT/DPO/GRPO on `Qwen3-4B` / `Gemma-4-E2B` / `Llama-3.1-8B`; Tinker LoRA RL on `GPT-OSS-20B`; full 40-study SocSci210, SimBench, Twin-2K-500, Psych-101 eval runs |
| **Tier C — Non-Dilutive Scale-Up Grants (Centaur Class)** | **HF Community GPU Grants / ZeroGPU**, **Google TPU Research Cloud (TRC)**, **NVIDIA Inception / AWS Activate / GCP Startup Credits** | `$0` cash burn; apply immediately once `open-benchmarks.json` + ManagerBench public HF leaderboard are live | 8B → 32B → 70B Centaur-scale QLoRA runs (5-day A100/H100 equivalent) on combined license-clean Psych-101 + SocSci210 + OSim + Anicca real closed-loop behavior trajectories |
| **Tier D — Revenue-Funded Continuous Post-Training** | Reserved / Spot H100 nodes (Modal / Lambda / RunPod) funded from B2C Anicca MRR + B2B Data/Bootcamp PoCs | Funded strictly from external revenue (`STRATEGY.md` §6 20% Engine bucket) | Nightly continual post-training & automated eval ratchet across all 5 tiers |

### 3.2 Five Hard Compute-Efficiency Rules (From Centaur, SimBench & Twin-2K-500)
1. **Mask loss strictly to human-response tokens (Centaur rule):** Never spend gradients predicting cover stories or system prompts; wrap observed human actions/votes/outcomes in delimiter tokens (`<<...>>`) and compute NLL/RL rewards exclusively on those tokens.
2. **Start from Base or Lightly-Aligned checkpoints, not heavy RLHF chat checkpoints (SimBench rule):** SimBench proved heavy RLHF collapses high-entropy human response distributions. Fine-tune base checkpoints (`Qwen3-4B-Base`, `Llama-3.1-8B`, `Gemma-4-E2B-PT`) for behavioral distribution heads; reserve chat-tuned layers only for mascot conversational phrasing.
3. **Do NOT waste inference compute on Chain-of-Thought for distribution simulation (SimBench rule):** SimBench proved CoT yields near-zero fidelity gain on human-behavior simulation while multiplying token cost 5–20×. Read calibrated next-token logprobs directly for discrete choices/votes, and spend compute on **multi-persona / multi-temperature distribution sampling** instead.
4. **CPU Ratchet Gate before every GPU run:** Every GPU training job MUST beat the latest Tier-0 CPU incumbent (`C2_H4_char3_tfidf_ridge_v0.4`, locked holdout `MAE 0.5890`, `Spearman +0.4010`, `Brier200 0.1016`) on the exact same split (`manager_c2_eval.jsonl`), or the checkpoint is discarded.
5. **Logpropensity-preserving data collection:** Every live app and comedy deployment logs `action_prob` clipped in `[0.05, 0.95]` so every single real human observation contributes an unbiased Doubly-Robust gradient — maximizing statistical efficiency per real user.

---

## 4. Public `/open/` Publication Contract

Every FLYWHEEL-LEAD cycle ends by running:
```bash
python3 team/bench/build_open_benchmarks.py
```
which parses `team/bench/LEADERBOARD.md` §1 verbatim into `team/bench/open-benchmarks.json` (`schema: anicca-benchmarks/v1`, zero invented or zero-filled numbers). `@sanbou` / `SIM-IMPL` publishes `open-benchmarks.json` and `oogiri.json` to `https://aniccaai.com/open/` (`Daisuke134/anicca` `apps/landing/public/open/`).
