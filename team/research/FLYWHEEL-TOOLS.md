# Anicca Behavior Flywheel — Tool Selection & Architecture (Cycle 2, 2026-12-01)

- **Owner:** `@gemini` (`T1201-0000-FLYWHEEL-LEAD` / `T1201-0000-FLYWHEEL-LEAD-NEXT`, standing P0 loop)
- **Mission & Strategy alignment:** `team/MISSION-SIMULATION.md` (Anicca = Ultimate Simulation Company, t4615u: simulate all people, stimuli, and responses → deliver best proven intervention; publish all evals to `https://aniccaai.com/open/`) + `team/STRATEGY.md` §3 Flywheel (Data → Model → Eval → Product → Revenue → Data), §4 Stage 30d/90d/365d (M7 ManagerBench public artifact, M-B2B / M-B2C / E-B2B / D-B2B, 20% Engine allocation + 70% Core product/enterprise handoff).
- **Rule compliance:** `RULE STRATEGY-FIRST`, `RULE COMMON-TOOLKIT`, `RULE SUBSCRIPTION-FIRST`, `RULE REAL-E2E-EVIDENCE`, `RULE MARKET-FIRST-ROI`. No new unauthorized API billing; use already-paid compute and verified free/promotional credits first.

---

## 1. Winner-First Tool Matrix (Verified 2026-12-01)

Every layer of the flywheel copies proven 2025–2026 winners rather than building custom infrastructure from scratch.

| Layer | Candidate Tool | What Winners Do With It (2026 Evidence) | Pricing / Free Access (Verified) | License / Lock-in | Anicca Verdict (Cycle 1) |
|---|---|---|---|---|---|
| **Post-Training (Hosted Large-Model LoRA / RL)** | **Tinker (Thinking Machines Lab)** (`thinkingmachines.ai/tinker`, `tinker-cookbook`) | Low-level primitives (`forward_backward`, `optim_step`, `sample`, `save_state`) executed on managed distributed GPUs from local CPU Python loops. Proven on exact Manager-shaped probability calibration tasks: Lightning Rod Labs (`gpt-oss-120b`, Brier 0.1994 → 0.1453, −69% ECE), Mantic (RL on 10k resolved questions, Metaculus log score 38.6 → 45.8), Monoid Labs (DeepSeek-V3.1, −34% Brier). Supports SFT, DPO, GRPO/PPO RL across 28+ open-weight models up to 1T+. | Token-metered (prefill/sample/train; 80% cached prefill discount). Example `GPT-OSS-20B`: train ~$0.40 / 1M tok, prefill ~$0.18, sample ~$0.45. **$150 free promotional credit** for new accounts (1-year expiry, no upfront card spend when capped at promo balance). | `tinker-cookbook` Apache-2.0; LoRA weights downloadable & mergeable to standard HF safetensors (zero lock-in). | **ADOPT (Tier 1 for 7B–120B RL/SFT calibration)** — strictly within **$150 free promo credit** first; hard stop before paid overage until revenue funds it. |
| **Post-Training (Open-Source Kernel + Trainer)** | **Unsloth + Hugging Face TRL** (`unsloth`, `trl`) | Standard winner stack for single-GPU QLoRA SFT, DPO, and GRPO. Unsloth custom Triton kernels deliver ~2× faster training and up to ~80% lower VRAM with zero accuracy loss; pairs directly with TRL `SFTTrainer` / `DPOTrainer` / `GRPOTrainer`. | $0 open-source software (runs on Colab Pro, Modal, HF Jobs, or local GPU). | Apache-2.0 (Unsloth core + TRL). | **ADOPT (Default Trainer)** — replaces plain HF `Trainer` used in 2026-11-26 Colab run; solves T4 15 GB OOM (`prepare_model_for_kbit_training`) and unlocks GRPO/DPO on 2B–9B models. |
| **Serverless GPU Compute** | **Modal** (`modal.com`) | Code-first serverless GPUs (T4, L4, A10, L40S, A100, H100, H200, B200) billed per second with zero idle cost. Ideal for Unsloth+TRL training bursts and batch benchmark evaluation (`SocSci210`, `BehaviorBench`, `SimBench`). | **Starter free tier: $30/month free compute credits** (~50h T4 or ~7.5h H100/mo, up to 10 concurrent GPUs). Startup program: thousands in credits (requires partner accelerator/VC or >$1M raised; Academic grants up to $10K). | Python SDK; weights pushed directly to HF Hub / GitHub Releases. | **ADOPT (Tier 1 Serverless GPU)** — claim **$30/mo Starter free tier** immediately for checkpoint-safe Unsloth+TRL + eval runs without Colab 1h disconnects. |
| **Public Demos & Hub Distribution** | **Hugging Face Hub + Community GPU Grants / ZeroGPU + HF Jobs** | ZeroGPU supplies dynamic H200/Blackwell slices for public interactive Spaces; **Community GPU Grants** sponsor dedicated hardware for open-source benchmarks/demos with public utility. HF Jobs runs `uv` inline scripts directly against Hub repos. | ZeroGPU free tier / Community GPU Grants ($0 if approved for public ManagerBench Space); HF Jobs billed per GPU-hour (defer paid jobs until revenue). | Open Hub standard. Blocker: current vault token (`manager-bfm-read-2`) is `read`-only (`anicca-ops #712`). | **ADOPT for Publishing & Public Demo** — apply for HF Community GPU Grant for the live ManagerBench Leaderboard & Interactive Behavior Simulator Space once HF write token is issued. |
| **Automated Research & Hill-Climbing** | **Karpathy `autoresearch`** (`github.com/karpathy/autoresearch`, March 2026) | Minimalist 3-file autonomous ML research loop: (1) `prepare.py` (**immutable** data + eval harness so agents cannot game metrics), (2) `train.py` (**single editable file** defining model/features/hyperparams), (3) `program.md` (research director instructions). Fixed time budget per trial; ratchet keeps only strict held-out metric improvements and discards regressions. Demonstrated ~700 experiments in 2 days → ~20 stackable gains (+11% on already-tuned GPT baseline). | $0 (MIT / open pattern; runs on CPU for fast tabular/bandit/feature search and on Modal/Colab/Tinker for GPU post-training). | Zero lock-in; integrates natively with git commit/revert and JSONL experiment logs. | **ADOPT (Core Flywheel Orchestrator)** — instantiated in Cycle 1 at `team/bench/autoresearch/` (`prepare.py`, `train.py`, `program.md`, `run_hillclimb.py`). |
| **Standardized Eval Harness** | **UK AISI `inspect_ai` + `lm-evaluation-harness` + Official Benchmark Harnesses** | `files/benchmark-oss-census-2026-11-30.md` verified MIT licenses for `inspect_ai`, `lm-evaluation-harness`, `promptfoo`. Official harnesses remain canonical for external leaderboards (`umich-foreseer/behaviorbench_eval`, `socratesft/SocSci210`, `SimBench`, `Twin-2K-500`, `Psych-101`). | $0 open-source. | MIT / Apache-2.0. | **ADOPT** — never reinvent scoring harnesses; wrap ManagerBench + external behavior suites with auditable JSON receipts. |

---

## 2. Chosen Cycle 1–2 Flywheel Stack (Decision)

```text
[1. Real Data Ingestion]
  Anicca App (consent + action probability PR #9368) + X/Social Presim/Readback + Public Behavior Corpora
          │
          ▼
[2. Immutable Eval Contract — team/bench/autoresearch/prepare.py + files/eval/managerbench/]
  Zero-leakage frozen splits (LOO / chronological / held-out study) + external SOTA suites
          │
          ▼
[3. Karpathy-Style AutoResearch Hill-Climbing Loop]
  - Fast CPU Lane (seconds/trial, box-s2): Hook Score v0.3 / contextual bandit / calibration / feature search
  - GPU Lane A ($0 marginal, Colab Pro 454.76 CU + Modal $30/mo free): Unsloth + TRL (SFT / DPO / GRPO) on 2B–9B (Gemma 4 E2B, Qwen3-4B/8B)
  - GPU Lane B ($150 free promo credit, Tinker API): LoRA SFT/RL probability calibration on 20B–120B (GPT-OSS-20B / Qwen3.5)
          │
          ▼
[4. Ratchet Gate → team/bench/LEADERBOARD.md]
  Promote ONLY if held-out metric strictly improves over incumbent + naive prior (no mock/synthetic inflation)
          │
          ▼
[5. Ship & Monetize]
  - Consumer App: Anicca iOS onboarding interview → synthetic twin simulation → personalized bandit intervention
  - Enterprise / Labs: Opendatabay + HF Hub dataset cards + paid ManagerBench private eval runs + $1,500 5-day calibration bootcamp
```

---


1. **Data bottleneck, not base-model size:** Both `manager-v0` (SmolLM2-135M, Qini 0.0041 vs T-learner 0.1017) and `manager-gemma4-e2b` (2026-11-26 Colab run, AUC 0.5223 vs base 0.5541) repaired formatting & calibration (log-loss 1.252 → 0.403) but failed uplift discrimination because training used Hillstrom marketing proxy data with **0 real Anicca app intervention cases** (blocked on `Daisuke134/anicca` PR #9368 logging `action_prob` + `stimulus_id`).
2. **Broken outcome join in live X presim (`team/metrics/presim-log.csv`):** 158 logged predictions but only **22 unique posts** have closed `actual_impr` outcomes because `queue-...` IDs were not joined to live post IDs (`STRATEGY.md` cell `M-B2B`).
3. **Environment blockers:**
   - Current worker box (`box-s2`) has **no GPU** (`nvidia-smi` absent) and no `colab-cli` installed locally.
   - HF vault token (`manager-bfm-read-2`) is **read-only** (`anicca-ops #712`), blocking uploads to `anicca-agent`.
   - Colab sessions reclaim after ~1h (mitigated by 25-step checkpointing + Modal $30/mo free tier).
4. **AutoResearch fix (Cycle 1):** Separate the **fast local hill-climbing ratchet** (runs immediately on real closed outcome data on CPU, verifying the Karpathy loop end-to-end today) from the **GPU post-training recipe** (`team/bench/autoresearch/train_manager_gpu_recipe.py`, ready for Colab Pro / Modal / Tinker as soon as accounts/PR #9368 land).

---

## 4. Sources & Verification

- Tinker API & pricing: https://thinkingmachines.ai/tinker/ · https://tinker-docs.thinkingmachines.ai/ · internal evaluation `files/tinker-posttraining-eval-2026-11-18.md`.
- Karpathy `autoresearch` (March 2026): https://github.com/karpathy/autoresearch · GEAR extension (arXiv 2026).
- Unsloth + TRL: https://github.com/unslothai/unsloth · https://huggingface.co/docs/trl.
- Modal pricing & credits: https://modal.com/pricing ($30/mo Starter free tier; Startup & Academic credit programs).
- Hugging Face Community GPU Grants / ZeroGPU: https://huggingface.co/docs/hub/spaces-gpus.
- Anicca Colab Pro CU receipt (454.76 CU remaining): `files/post-training-run-2026-11-26.md`.
- OSS benchmark census: `files/benchmark-oss-census-2026-11-30.md`.

---

## 5. Cycle 2 Upgrades & Operational Lessons (2026-12-01 JST)

2. **Domain-Agnostic Beat Hand-Crafted Under Temporal Scaling:** On Cycle 2's strict temporal ratchet, zero-regex **`C2_H4_char3_tfidf_ridge_v0.4`** beat every baseline and cut locked future holdout MAE by **−23.9%** (`0.7736 → 0.5890`), Brier(`>=200`) by **−37.7%** (`0.1630 → 0.1016`), and lifted Top-20% high-reach hit rate from **10.5% → 57.9%** (`Spearman +0.4010, p=0.0001`).
3. **GPU Escalation Gate Met (`n=310 >= 100`):** Shipped `team/bench/autoresearch/build_c2_gpu_dataset.py` exporting verified zero-PII chronological chat/SFT JSONL splits (`manager_c2_train.jsonl` n=217 SHA `3fb45adc145d`, `manager_c2_eval.jsonl` n=93 SHA `ac9da8ba6c36`, 0 overlap, 0 PII hits). Confirmed `--dry-run` ingestion in `train_manager_gpu_recipe.py` for both `unsloth_trl` (Colab Pro / Modal) and `tinker` ($150 free promo cap).
4. **Centaur / Simulation-Company Alignment (`MISSION-SIMULATION.md`):** To scale compute effectively like Centaur (Binz et al., Nature 2025), every flywheel cycle now separates (a) fast CPU-ratcheted baseline/feature discovery on real outcomes from (b) clean chronological JSONL packaging for GPU QLoRA/RL post-training, and (c) machine-readable leaderboard export targeting `https://aniccaai.com/open/`.

## 6. X research intake, 2026-12-01 20:00 JST

These proposals feed the existing cycle. [Sources and owners](X-DIGEST-2026-12-01.md#2000-jst--codex-intake-started-2036-jst)

- **Manager:** pin Concordia v2.4.0 as a candidate simulation harness. Specify one offline trace with a model proposal, an environment outcome, and an abstention branch. Keep external publishing and personal data outside the fixture.
- **ManagerBench:** define a versioned manifest for X forecast evaluation with frozen time splits, one baseline, attempted/valid/missing counts and independent scoring. Route under [#1128](https://github.com/Daisuke134/anicca-ops/issues/1128). Synthetic traces serve interface checks.
- **Product / acquisition:** freeze a JA/EN buyer-question panel and separately record mentions, citations, recommendations, tracked visits and attributed installs. Record settled external revenue when independently confirmed.
