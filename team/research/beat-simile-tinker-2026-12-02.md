# Beating Simile with Thinking Machines Tinker: Official Docs, Post-Training Recipe, Cost/Limits & SimBench Eval

- **Date:** 2026-12-02 JST (T1202-2310-BEAT-SIMILE-TINKER, 成田さん t4779u)
- **Goal:** Establish the exact, source-verified Thinking Machines **Tinker** post-training recipe to train an open-weight behavioral foundation model (**Manager**: stimulus → response simulation + causal intervention selection) on Psych-101, SimBench train splits, and RCT/A-B counterfactual data, evaluated rigorously on **SimBench** (`SimBenchPop` & `SimBenchGrouped`).
- **Context:** Landscape in [behavior-sim-landscape-2026-12-02.md](behavior-sim-landscape-2026-12-02.md). Runnable script skeleton + offline contract tests in `team/bench/tinker/stim_resp_tinker_pipeline.py` and `team/bench/tinker/test_stim_resp_tinker_pipeline.py`.

---

## 1. Official Thinking Machines Tinker Docs & Cookbook Map

All URLs below were verified live against `https://tinker-docs.thinkingmachines.ai/llms.txt` and `models.json` on 2026-12-02:

| Resource | Verified Canonical URL | What It Covers |
|---|---|---|
| Tinker Docs Overview & Quickstart | https://tinker-docs.thinkingmachines.ai/tinker/index.md · https://tinker-docs.thinkingmachines.ai/tinker/quickstart/index.md | Core primitives: `ServiceClient`, `create_lora_training_client`, `forward_backward`, `optim_step`, `sample`, `save_state`, `save_weights_for_sampler`. |
| Models & Pricing (+ JSON feed) | https://tinker-docs.thinkingmachines.ai/tinker/models/models_and_pricing/index.md · https://tinker-docs.thinkingmachines.ai/tinker/models.json | Live 39-model catalog, per-1M-token rates (prefill / cached / sample / train), context limits, and retirements. |
| Checkpoint Storage Pricing | https://tinker-docs.thinkingmachines.ai/administration/checkpoint-storage-pricing/index.md | Free tier (100 GB or 100 checkpoints/org) vs. paid ($0.10/GB/month). |
| Loss Functions | https://tinker-docs.thinkingmachines.ai/tinker/losses/index.md | `cross_entropy`, `importance_sampling`, `ppo`, `cispo`, `dro`, `gspo`, `stable-reinforce`, and `custom` losses. |
| LoRA Primer & LR Guidance | https://tinker-docs.thinkingmachines.ai/tinker/lora-primer/index.md · https://tinker-docs.thinkingmachines.ai/tinker/learning-rate-guidance/index.md · https://thinkingmachines.ai/blog/lora/ | *"LoRA Without Regret"* rules: all-layer LoRA (MLP/MoE + attention), ~10× FullFT LR, small batch (<32), `hyperparam_utils.get_lr()`. |
| Using Inkling & Thinking Effort | https://tinker-docs.thinkingmachines.ai/cookbook/inkling/index.md · https://tinker-docs.thinkingmachines.ai/cookbook/inkling/tml-renderers/index.md · https://tinker-docs.thinkingmachines.ai/cookbook/inkling/thinking-effort/index.md | Mandatory `tml_v0` renderer (`tml-renderers`), explicit `effort` scalar in `[0, 1)`, multimodal inputs. |
| Tinker Cookbook Repo & Guides | https://github.com/thinking-machines-lab/tinker-cookbook · https://tinker-docs.thinkingmachines.ai/cookbook/supervised-learning/index.md · https://tinker-docs.thinkingmachines.ai/cookbook/rl/index.md | `sl_loop.py`, `rl_loop.py`, `TrainOnWhat`, `datum_from_model_input_weights`, async RL, deployment/HF export (`cookbook/deployment/export-hf/index.md`). |
| Forecasting with RL Recipe | https://tinker-docs.thinkingmachines.ai/cookbook/recipes/forecasting/index.md | **Direct structural analogue for Manager:** chronological split + RL with **Brier proper scoring rule** reward for calibrated probability forecasting. |
| SimBench & Psych-101 Primary Sources | https://arxiv.org/abs/2510.17516 · https://github.com/pitehu/SimBench_release · https://huggingface.co/datasets/pitehu/SimBench · https://www.nature.com/articles/s41586-025-09215-4 · https://huggingface.co/datasets/marcelbinz/Psych-101 · https://arxiv.org/abs/2508.07887 | SimBench (ICLR 2026), Centaur/Psych-101 (Nature 2025), and generative-fidelity critique (arXiv:2508.07887). |

---

## 2. Model Choice, Exact Cost & Platform Limits (Live `models.json`, 2026-12-02)

> **Important retirement check:** Older Llama-3.1/3.2/3.3 and Qwen3-8B/30B/32B models were retired on Tinker on June 12, 2026; Inkling v1 (`thinkingmachines/Inkling`) and `Nemotron-3-Ultra-550B` retire **2026-12-14** ([Model Deprecations](https://tinker-docs.thinkingmachines.ai/tinker/model-deprecations/index.md)). Do not build new pipelines on retired IDs.

|---|---|---:|---|---:|---:|---:|---|
| **Start here (Free)** | `thinkingmachines/Inkling-2-Mini:peft:65536:free` | 26.4B / 5.4B MoE (Apache-2.0) | 64K / 64K | **$0.00** ($0.00) | **$0.00** | **$0.00** | Zero-cost recipe iteration, SFT + RLVR ablations, SimBench dev runs. |
| **Paid Production Fast** | `thinkingmachines/Inkling-2-Mini` | 26.4B / 5.4B MoE | 64K / 1M | $0.15 ($0.015) | $0.50 | $0.75 | Unthrottled production training & 1M-context long-history simulation. |
| **Lowest Paid Train/1M** | `nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16` | 30B / 3B MoE (50% promo) | 64K / 64K | $0.184 ($0.0368) | $0.495 | $0.44 | Cheap non-Inkling cross-architecture comparison arm. |
| **Paid Scale-Up (Beat Simile)** | `thinkingmachines/Inkling-2-Small` | 594B / 17B MoE | 64K / 1M | $0.30 ($0.03) | $1.00 | $1.50 | High-capacity MoE (SimBench scales log-linearly with model knowledge / MMLU-Pro $r=0.939$). |
| **Alternative Dense/MoE** | `Qwen/Qwen3.6-35B-A3B` | 35B / 3B MoE | 64K / 64K | $0.45 ($0.09) | $1.335 | $1.177 | Qwen-family comparison arm if Inkling exhibits renderer/prior bias. |

### Exact Free-Tier & Billing Limits
1. **Free Inkling 2 Mini (`:peft:65536:free`):** Official pricing note states: *"Free training and sampling have a 64K context limit and are subject to rate limits. Requests may be throttled when those limits are reached. Prepaid accounts must have a positive balance to use the free tier."* → Requires `@sanbou` to provision a Tinker org with the minimum positive prepaid balance (RULE TINY-PAID-API) and store `api_key` in `tinker` via `secret.py`.
2. **Checkpoint storage:** Free up to **100 GB or 100 checkpoints per organization** (whichever is reached first). Hitting either cap saves one last checkpoint and halts the session until pruned or upgraded to paid storage (**$0.10/GB/month** billed on *all* stored GB, including the first 100 GB).
3. **Budget example (verified arithmetic via `estimate_cost_usd`):**
   - **10M train tokens + 2M prefill + 1M sample tokens** (e.g., 1 epoch of a curated 20k-example stimulus→response corpus + full SimBenchPop eval):
     - `Inkling-2-Mini:peft:65536:free`: **$0.00** (rate-limited).
     - `Inkling-2-Mini` (paid 64K): $7.50 train + $0.30 prefill + $0.50 sample = **$8.30**.
     - `Inkling-2-Small` (paid 64K, 594B/17B MoE): $15.00 train + $0.60 prefill + $1.00 sample = **$16.60**.
   - **Cached prefill discount (90% off on Inkling 2):** $0.015/1M on Mini ($0.03/1M on Small). Always structure prompts with shared system/persona prefixes first so multi-question rollouts per persona hit prefix cache.

---

## 3. Best-Practice Post-Training Recipe to Beat Simile

### Why Centaur-Style SFT Alone Fails on SimBench (and How We Beat Both Centaur & Simile)
Three empirical findings from the primary literature dictate our architecture:
1. **Centaur fails distributional & generative transfer:** Fine-tuning only on next-choice cross-entropy (Psych-101) scores **8.54/100** on SimBench vs. **16.56** for general instruction tuning ([SimBench, arXiv:2510.17516](https://arxiv.org/abs/2510.17516)), and breaks on multi-step generative tasks like reward reversal and WCST ([arXiv:2508.07887](https://arxiv.org/abs/2508.07887)).
2. **Alignment-simulation trade-off & CoT trap:** SimBench finds that standard RLHF/instruction-tuning collapses entropy on pluralistic (high-entropy) human opinions, and **long Chain-of-Thought / extra inference compute does NOT reliably improve human behavior simulation** ([SimBench](https://arxiv.org/abs/2510.17516)). On Inkling 2 Mini, this means **sweeping `effort` low-to-medium (`0.0`, `0.2`, `0.5`)** rather than blindly pinning `effort=0.9`.
3. **Causal counterfactuals are the real moat:** Simile's core thesis ([Latent Space](https://latent.space/p/simile/)) is that web text captures what people *say*, while **RCTs / A-B experiments** capture causal stimulus→response mechanisms. Simile stops at predicting market-research distributions; **Manager** predicts distributions *and* selects the intervention (notification, wording, comedy, breath cue) that maximizes desired state shift (calm / equanimity) and updates from closed-loop outcomes.

### Exact Two-Stage Tinker Recipe

#### Stage 0 — Data Curation & Strict Anti-Leakage Partitioning
Mix three complementary stimulus→response families into one unified chat schema:
1. **Psych-101 (`marcelbinz/Psych-101`, Apache/open research):** 60,000+ participants, 10M+ choices across 160 cognitive experiments.
   - Follow Binz et al. (Nature 2025): mask loss strictly to human choice spans (`<<choice>>`) — never waste capacity predicting boilerplate instructions — and cap at **1 epoch** (more epochs overfit experimental transcript phrasing).
   - **Up-weight multi-trial generative trajectories** (bandits, horizon, reversal tasks) so the model simulates *sequential* human dynamics, not just single-step teacher-forced logits.
2. **SimBench Train Splits (strictly zero-leakage):**
   - **Primary protocol (OOD generalization):** Leave-K-datasets-out on `SimBenchPop` (20 datasets, 7,167 rows; local SHA-256 prefix `c03ee59465f864d7`) and `SimBenchGrouped` (5 survey datasets, 6,343 rows; local SHA-256 prefix `754b6cb2a5b98bd2`). Never report an in-distribution SimBench number as a public benchmark score; report **zero-shot held-out-dataset SimBench** separately.
   - **Format:** Distributional target JSON (`{"A": 0.42, "B": 0.38, "C": 0.20}`) *paired* with demographic/persona conditioning so the model learns population variance instead of collapsing to modal answers.
3. **RCT / A-B Counterfactual Intervention Pairs (our wedge over Simile):**
   - Public behavioral RCTs + Anicca's real closed-loop A/B data (notification copy/timing → open/calm delta; X post stimulus → real impressions/clicks; comedy stimulus → laugh/engagement delta).
   - Format each pair with Control stimulus $A$, Treatment stimulus $B$, both empirical distributions $(P_A, P_B)$, and exact Average Treatment Effect ($\text{ATE} = P_B(y^*) - P_A(y^*)$). This directly trains counterfactual sensitivity $\Delta P / \Delta \text{stimulus}$.
   - **Leakage Guard:** Enforce `assert_no_split_leakage()` on SHA-256 fingerprints of `(dataset_name, question)` before any training job starts.

#### Stage 1 — Tinker LoRA SFT ("LoRA Without Regret" + Official Inkling Rules)
1. **Renderer & effort (mandatory for Inkling):** Always select via `model_info.get_recommended_renderer_name(model)` (`tml_v0` / `TmlV0Renderer`) and pass explicit `effort` in *both* `build_supervised_example(..., effort=E)` and `build_generation_prompt(..., effort=E)`. Omitting `effort` is out-of-distribution for Inkling.
2. **Learning rate:** Always initialize from `tinker_cookbook.hyperparam_utils.get_lr(model)` (roughly ~10× FullFT AdamW LR; rank-invariant across `r`). Never borrow a Qwen/Llama LR.
3. **LoRA rank & layers:** Tinker applies LoRA across **all layers including MLP/MoE** (eliminating attention-only regret). Start at `rank=32` (default) for ≤20k examples; scale to `rank=64`–`256` if total unique completion tokens exceed LoRA parameter count (check with `hyperparam_utils.get_lora_param_count(model, rank)`).
4. **Batch size & epochs:** Keep effective batch size **< 32** (e.g., `8` or `16`) per *"LoRA Without Regret"* (LoRA degrades faster at huge batch sizes than FullFT). Train **1 epoch** on Psych-101 / mixed corpus with `TrainOnWhat.ALL_ASSISTANT_MESSAGES` and `loss_fn="cross_entropy"`.
5. **Pipelining:** Submit `forward_backward()` and `optim_step()` back-to-back before awaiting `.result()` so Tinker packs both into one clock cycle ([Clock Cycles & Pipelining](https://tinker-docs.thinkingmachines.ai/tinker/under-the-hood/index.md)).

#### Stage 2 — Distributional RLVR on Tinker (Inspired by Tinker Cookbook `forecasting`)
Why SFT alone isn't enough: Cross-entropy on JSON strings treats predicting `0.41` vs `0.42` and `0.41` vs `0.99` identically at the token level! Following Tinker's official **Forecasting with RL** recipe ([docs](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/forecasting/index.md)) and **Tutorial 104**, follow SFT with on-policy group-relative RLVR:
1. **Rollouts:** For each training stimulus $x$ with ground-truth human distribution $P$, sample $G=8$ completions via `SamplingClient.sample(prompt, num_samples=8, temperature=0.8)`.
2. **Verifiable Distributional Reward ($r \in [0, 1]$):**
   $$r(Q, P) = 0.75 \cdot (1 - \text{TVD}(P, Q)) + 0.25 \cdot (1 - \text{Brier}(P, Q))$$
   with $r = 0.0$ on malformed/non-JSON outputs (and an optional $+0.15$ counterfactual sign bonus on RCT pairs when $\text{sign}(\widehat{\text{ATE}}) = \text{sign}(\text{ATE})$).
   - Directly optimizes **TVD** (SimBench's exact metric) while **Brier** (strictly proper scoring rule) prevents probability hedging/collapse!
3. **Advantage & Tinker RL Loss:** Compute group-normalized advantages $A_i = (r_i - \bar{r}) / (\sigma_r + \epsilon)$ (GRPO-style, no critic model). Construct `tinker.types.Datum` with **only** `target_tokens`, `logprobs`, and `advantages` (mask prompt positions with `advantage=0.0`; **never include `"weights"`**, which Tinker's RL losses reject). Update via `loss_fn="importance_sampling"` (or `"ppo"` / `"cispo"`), `rank=16`–`32` (RL needs minimal rank capacity), and `lr = 0.25 * get_lr(model)`.
4. **Effort Sweep:** Evaluate `effort ∈ {0.0, 0.2, 0.5, 0.9}` on a 300-row validation slice before committing to full 7,167-row SimBenchPop scoring.

---

## 4. SimBench Evaluation Protocol (Exact Parity with Anicca Bench)

- **Official metric (`calculate_simbench_score.py` / `team/bench/public/simbench_cpu.py`):**
  $$S(P, Q) = 100 \left(1 - \frac{\text{TVD}(P, Q)}{\overline{\text{TVD}}_{\text{dataset}}(P, U)}\right), \qquad \text{TVD}(P, Q) = \tfrac{1}{2}\sum_k |P_k - Q_k|$$
  where $\overline{\text{TVD}}_{\text{dataset}}(P, U)$ is always computed on the **full** split (`SimBenchPop` n=7,167 across 20 datasets; `SimBenchGrouped` n=6,343 across 5 datasets), so stratified dev subsets stay on the official 0–100 scale (`uniform = 0.0`, `perfect = 100.0`).
- **Two extraction modes on Tinker `SamplingClient`:**
  1. **Verbalized distribution (recommended for Stage-2 RLVR model):** Single completion returning JSON `{option: prob}` (`max_tokens=128`, `temperature=0.0`), matching `team/bench/public/simbench_goat_eval.py`. Fast (1 call/item) and directly tests distributional calibration.
  2. **Token-logprob extraction (official `SimBench_release` parity for base/SFT checks):** Append `**Answer**: (` and query `SamplingClient.sample(..., max_tokens=1, include_prompt_logprobs=True, topk_prompt_logprobs=20)` or `compute_logprobs()` over each candidate option token (`A`, `_A`, etc.), normalizing with softmax.
- **Baselines to beat (sourced from SimBench ICLR 2026, arXiv:2510.17516):**
  - Uniform random: **0.00**
  - Centaur-style specialist tuning: **8.54**
  - General instruction-tuned baseline: **16.56**
  - Frontier LLM ceiling reported in SimBench paper: **~40.8 / 100** (clear headroom for a purpose-trained behavioral model).
- **Mandatory secondary evals (avoid Centaur's failure mode):** Alongside SimBenchPop/Grouped, track (a) **JSD** & **Brier**, (b) **Counterfactual ATE sign accuracy & MAE** on held-out RCT pairs, and (c) **Anicca ManagerBench** (`manager_c2_eval.jsonl`, n=93, frozen SHA `ac9da8ba6c36`, champion C2 Ridge MAE `0.589`) via `team/bench/tinker/manager_tinker_job.py`.

---

## 5. Runnable Script Skeleton & Verification

Created in `team/bench/tinker/`:
- [stim_resp_tinker_pipeline.py](../bench/tinker/stim_resp_tinker_pipeline.py): Self-contained CLI (`dry-run`, `train-sft`, `train-rlvr`) with verified `MODELS_PRICING`, `estimate_cost_usd()`, official SimBench scorer, zero-leakage split guard, Psych-101 `<<choice>>` span extractor, RCT counterfactual formatter, distributional RLVR reward (`0.75*(1-TVD) + 0.25*(1-Brier)`), GRPO advantages, and fail-closed `TINKER_API_KEY` check.
- [test_stim_resp_tinker_pipeline.py](../bench/tinker/test_stim_resp_tinker_pipeline.py): 7 offline pytest contract tests (no secrets, no network).
- [README.md](../bench/tinker/README.md): Setup and execution guide integrating both Tinker lanes (`manager_tinker_job.py` + `stim_resp_tinker_pipeline.py`).

### Exact Execution Steps (End-to-End)
1. **Provision Tinker key (`HANDOFF @sanbou`):** Create/confirm Tinker org, load minimum positive prepaid balance (required even for `:peft:65536:free`), store API key via `python3 team/scripts/secret.py set tinker api_key -`.
2. **Install isolated venv:** `cd team/bench/tinker && uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python tinker tinker-cookbook tml-renderers scipy pandas numpy pytest`.
3. **Zero-shot baseline on SimBenchPop + ManagerBench:** Evaluate base `thinkingmachines/Inkling-2-Mini:peft:65536:free` at `effort ∈ {0.0, 0.2, 0.5, 0.9}` (free tier, $0).
4. **Stage 1 SFT (free tier):** Build mixed JSONL (Psych-101 1-epoch + leave-datasets-out SimBench train + RCT/Anicca A-B pairs), pass `assert_no_split_leakage()`, run `train-sft --rank 32 --batch-size 8 --epochs 1`.
5. **Stage 2 Distributional RLVR (free tier):** Warm-start from Stage-1 checkpoint, run `train-rlvr --loss-fn importance_sampling --group-size 8` with `1 - TVD` + Brier reward.
6. **Scale-up gate:** Once free Inkling 2 Mini shows positive OOD SimBenchPop & RCT ATE gain over base, promote the exact same recipe to paid `thinkingmachines/Inkling-2-Small` (594B/17B MoE, ~$16.60 per 10M-token cycle) and export LoRA weights to Hugging Face via [Cookbook Deployment](https://tinker-docs.thinkingmachines.ai/cookbook/deployment/export-hf/index.md).
