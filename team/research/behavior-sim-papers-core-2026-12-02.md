# Core Literature & Company Verification: Behavioral Foundation Models & Human Simulation

- **Date:** 2026-12-02 JST
- **Task:** `T1202-2245-WIA-PAPERS-CORE` (`@gemini`)
- **Context:** 成田さん `t4769u`–`t4774u` (`team/COMPANY-ONE-LINER.md`) — *Manager* is a behavioral foundation model that learns from stimulus→response, simulates inside the model, chooses the stimulus (intervention) that elicits the desired response (up to equanimity / ending suffering), and shrinks the sim-vs-real gap on `ManagerBench`.
- **Verification rule:** Web search + direct HTTP 200 verification against primary paper/company pages on 2026-12-02 JST. Every metric below comes from the cited primary source; nothing here is Anicca traction.

---

## Executive Synthesis for Manager (Stimulus → Simulation → Intervention)

| # | Work / Entity | Core Strength | Core Failure Mode to Avoid | Highest-Leverage Copy for Manager |
|---|---|---|---|---|
| 1 | **Psych-101 + Centaur** (Binz et al., *Nature* 2025) | Unified natural-language stimulus→choice SFT across 160 experiments; beats classical cognitive models on held-out NLL & OOD generalization | Teacher-forced next-choice likelihood hides autonomous drift | Serialize diverse real stimulus→response trajectories into one unified natural-language trial format for QLoRA/SFT |
| 2 | **Not Yet AlphaFold for the Mind** (Namazova et al., 2025) | Exposes predictive-vs-generative dissociation on 3 dynamic tasks | Open-loop Centaur gets stuck or drifts randomly on reversal, horizon, and WCST | Gate ManagerBench on **open-loop multi-step rollout fidelity**, never teacher-forced NLL alone |
| 3 | **SimBench** (Hu et al., ICLR 2026) | Standardized 20-dataset TVD/JSD benchmark; reveals alignment-simulation tradeoff | General instruction tuning collapses high-entropy human pluralism; Centaur alone underperforms on consensus (`8.54` vs `16.56`) | Evaluate Manager on both **low-entropy consensus** and **high-entropy pluralistic** distributions; preserve base behavioral variance |
| 4 | **Generative Agents** (Park et al., UIST 2023) | Memory Stream + Retrieval + Reflection + Planning drives coherent emergent multi-agent society | Small sandbox (25 agents, 2 days); evaluated on believability, not causal intervention accuracy | Use Memory → Reflection → Planning as the state representation for multi-day individual and social rollouts inside Manager |
| 5 | **1,000 People / Rich Self-Reports** (Park et al., 2024/2026) | Deep interviews + surveys beat demographic stereotypes and close 53.5%–69.3% of 8 sample distortions | Still fails on incentivized economic choices / hyper-rationality | Replace thin demographic prompts with **dense qualitative onboarding + behavioral logs**, then post-train on real outcomes |
| 6 | **Simile** (Park et al., 2025–2026) | Productionized population simulator ($2B post-money) with explicit TVD < 0.16 decision gate & confidence predictor | Stops at passive prediction for enterprise research; does not close the real-world intervention loop | Copy **TVD < 0.16 decision-grade calibration + zero-overhead hidden-state confidence probe**, then go beyond Simile by closing the **causal intervention loop** |
| 7 | **"Synthow"** (owner utterance) | **Unverified** as an exact company/model name | Risk of citing a non-existent competitor externally | Most likely phonetic/ASR match for **Centaur** (model) and conceptual match for **Simile** (company); never cite "Synthow" externally |

---

## 1. Psych-101 + Centaur (Binz et al., *Nature* 2025)

- **Sources (verified HTTP 200):**
  - *Nature* (2025): [A foundation model to predict and capture human cognition](https://www.nature.com/articles/s41586-025-09215-4) (`doi:10.1038/s41586-025-09215-4`)
  - Preprint: [arXiv:2410.20268](https://arxiv.org/abs/2410.20268) (v1 Oct 26, 2024; v3 Apr 28, 2025)
  - Model weights: [marcelbinz/Llama-3.1-Centaur-70B](https://huggingface.co/marcelbinz/Llama-3.1-Centaur-70B)
  - Dataset: [marcelbinz/Psych-101](https://huggingface.co/datasets/marcelbinz/Psych-101)
- **Claim (2 lines):**
  Fine-tuning an open-weight 70B LLM (`Llama-3.1-70B`) via QLoRA on natural-language transcripts of 160 human cognitive experiments produces a single behavioral foundation model (**Centaur**) that predicts human choices better than specialized domain cognitive models.
  Centaur generalizes to held-out participants, altered cover stories, structural task modifications, and unseen cognitive domains, while aligning its internal representations more closely with human neural activity.
- **Data / scale:**
  **Psych-101**: **60,092** human participants, **10,681,650** trial-by-trial choices across **160** psychological experiments (risky choice, memory, reward learning, decision-making, etc.), unified into natural-language stimulus→choice transcripts. Fine-tuned on `Llama-3.1-70B` using QLoRA (primary paper rank $r=8$).
- **How evaluated:**
  Primary metric is **negative log-likelihood (NLL)** of actual human trial-by-trial choices on held-out participants, compared against domain-specific cognitive models (e.g., RL/BEAST), random baselines, and unfine-tuned `Llama-3.1-70B`; plus out-of-domain generalization suites (new cover stories, modified task structures, novel domains) and fMRI/neural representation alignment checks.
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Unified text serialization of stimulus→response:** Express every Anicca behavioral trace (onboarding context, notification/video/comedy stimulus, timing, observed human reaction/return/mood) in one consistent natural-language trial format so one model learns cross-domain stimulus→response transfer instead of fragmented per-app models.
  2. **QLoRA behavioral post-training on open-weight backbones:** Demonstrates that low-rank behavioral fine-tuning can shift a general LLM into a human-choice predictor without pretraining from scratch.
  3. **What NOT to copy blindly:** Do not stop at single-step teacher-forced NLL or lab-only toy choices; real Anicca interventions require closed-loop multi-turn simulation and real-world behavioral outcomes.

---

## 2. Critique: "Not Yet AlphaFold for the Mind" (Namazova et al., 2025)

- **Sources (verified HTTP 200):**
  - Preprint: [arXiv:2508.07887](https://arxiv.org/abs/2508.07887) — *"Not Yet AlphaFold for the Mind: Evaluating Centaur as a Synthetic Participant"* (Sabrina Namazova, Alessandra Brondetta, Younes Strittmatter, Matthew Nassar, Sebastian Musslick; submitted Aug 11, 2025)
  - Full HTML: [arxiv.org/html/2508.07887v1](https://arxiv.org/html/2508.07887v1)
- **Claim (2 lines):**
  Strong one-step **predictive** accuracy (low NLL conditioned on real human history) does not guarantee valid **generative** simulation when a model acts autonomously in open loop.
  Across three canonical cognitive tasks, `Llama-3.1-Centaur-70B`'s autonomous trajectories systematically diverge from real human behavior, showing it is not yet a reliable "in silico" synthetic participant.
- **Data / scale:**
  Evaluates Centaur (`Llama-3.1-Centaur-70B` and smaller/baseline comparators such as base Llama and classical models like Rescorla-Wagner / repetition models) across **3 dynamic cognitive paradigms**: (1) **two-armed bandit reversal learning** (80/20 reward probabilities flipping mid-task), (2) **horizon-dependent bandit task** (short vs. long exploration horizon), and (3) **Wisconsin Card Sorting Test (WCST)** (cognitive flexibility / rule switching).
- **How evaluated:**
  Explicitly contrasts **predictive evaluation** (NLL given real/synthetic history) against **generative evaluation** (open-loop de novo rollouts where the model receives only task instructions and its own self-generated choice/feedback history, scored via choice-proportion curves across trials, post-reversal adaptation, horizon-modulated exploration, and WCST rule-shift error dynamics). Result: Centaur scores well on NLL yet fails to adapt cleanly after reward reversals (getting stuck or drifting near 0.4–0.6 random switching), misses human horizon exploration signatures, and underperforms domain models on WCST.
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Mandatory open-loop rollout gate on ManagerBench:** Because Manager must *simulate inside the model* across multiple steps before releasing an intervention, ManagerBench must score **autonomous multi-step rollouts** (feedback loops where the simulated human reacts to its own prior states and Manager's interventions), never teacher-forced next-step NLL alone.
  2. **Regime-shift stress tests:** Explicitly test simulated humans under **preference shifts, habituation, and fatigue** (the real-world equivalent of reversal learning and WCST) so Manager catches notification fatigue or comedy staleness inside the simulation instead of burning real users.
  3. **Guard against repetition-bias shortcuts:** Teacher-forced SFT can cheat by copying recent user actions; counter this with trajectory-level evaluation and online/rollout-calibrated post-training.

---

## 3. SimBench (Hu et al., ICLR 2026)

- **Sources (verified HTTP 200):**
  - Preprint (accepted at ICLR 2026): [arXiv:2510.17516](https://arxiv.org/abs/2510.17516) — *"SimBench: Benchmarking the Ability of Large Language Models to Simulate Human Behaviors"* (Tiancheng Hu, Joachim Baumann, Lorenzo Lupo, Nigel Collier, Dirk Hovy, Paul Röttger; v1 Oct 20, 2025; v4 Apr 13, 2026)
  - Full HTML: [arxiv.org/html/2510.17516v4](https://arxiv.org/html/2510.17516v4)
- **Claim (2 lines):**
  SimBench unifies 20 behavioral/social-science datasets to expose that even frontier LLMs achieve only modest human-simulation fidelity (top score **40.80/100** for `Claude-3.7-Sonnet`), scaling log-linearly with model size but **not** with inference-time reasoning compute.
  It identifies an **alignment-simulation tradeoff**: standard instruction tuning helps low-entropy consensus questions while degrading high-entropy pluralistic human distributions, whereas specialist cognitive tuning (Centaur) preserves pluralistic variance via the opposite mechanism.
- **Data / scale:**
  **20 harmonized datasets** (moral dilemmas, economic choices, political/opinion surveys, psychology — e.g., OpinionQA, World Values Survey/ESS, Moral Machine, Jester, Afrobarometer; 8/20 use representative sampling), spanning **>130 countries across 6 continents**. Two splits: **`SimBenchPop`** (**7,167** test cases) and **`SimBenchGrouped`** (**6,343** demographic subgroup test cases). Evaluated across **45 LLMs**.
- **How evaluated:**
  Distributional fidelity between simulated and real human response distributions using **Total Variation Distance (TVD)** normalized against a uniform baseline to produce the 0–100 **SimBench Score ($S$)**, cross-checked with **Jensen-Shannon Divergence (JSD)** ($r = 0.92$ with TVD) and **Spearman Rank Correlation**. Key empirical benchmarks: `Claude-3.7-Sonnet` `S = 40.80`, `GPT-4.1` `S = 34.55`; on `Llama-3.1-70B`, general instruction tuning gets `S = 16.56` (low-entropy gains) while specialist cognitive tuning (`Centaur`) gets `S = 8.54` (avoiding high-entropy alignment collapse). Simulation skill correlates most strongly with knowledge-intensive reasoning (`MMLU-Pro`, $r = 0.939$).
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Use SimBench as a public anchor inside ManagerBench (already wired in `team/bench/public/simbench_goat_eval.py`):** Track Manager's population-level TVD score on `SimBenchPop` and `SimBenchGrouped` alongside Anicca's own intervention tasks so improvements are verifiable against an external ICLR 2026 standard.
  3. **Don't waste budget on naive test-time chain-of-thought for simulation:** Since SimBench finds test-time compute does not scale simulation fidelity, invest compute in **larger/better knowledge-rich base models + behavioral post-training + multi-persona sampling** rather than long CoT tokens per simulated person.

---

## 4. Generative Agents (Park et al., UIST 2023)

- **Sources (verified HTTP 200):**
  - Preprint / UIST '23: [arXiv:2304.03442](https://arxiv.org/abs/2304.03442) — *"Generative Agents: Interactive Simulacra of Human Behavior"* (Joon Sung Park, Joseph C. O'Brien, Carrie J. Cai, Meredith Ringel Morris, Percy Liang, Michael S. Bernstein; v1 Apr 7, 2023; v2 Aug 6, 2023)
- **Claim (2 lines):**
  Augmenting an LLM with an explicit cognitive architecture — a natural-language **Memory Stream**, relevance/recency/importance **Retrieval**, periodic **Reflection**, and hierarchical **Planning** — produces believable individual and emergent social behaviors without hardcoded scripts.
  Ablating observation, planning, or reflection degrades believability, proving structured temporal state is essential for multi-day human simulation.
- **Data / scale:**
  **25 generative agents** living in **"Smallville"**, an interactive *Sims*-like sandbox town, simulated over **2 full in-world days** from natural-language seed identities and single seed intentions (e.g., hosting a Valentine's Day party).
- **How evaluated:**
  (1) **Controlled human evaluation:** **100 human evaluators** ranked agent responses (using TrueSkill) across **25 interview questions** spanning **5 categories** (5 each: *self-knowledge, memory, plans, reactions, reflections*) comparing the full architecture, ablated variants (no reflection, no planning, neither), and human-authored baselines.
  (2) **End-to-end emergent social evaluation:** Tracking autonomous information diffusion (mayoral candidacy, party invites), relationship formation, and multi-agent event coordination across the 25-agent town.
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Memory + Reflection + Planning loop for persistent digital twins:** A single stateless prompt cannot simulate how a person's mood, habits, or rumination evolve over days. Manager's digital twin needs an episodic **memory stream** (past stimuli + reactions), periodic **reflections** (latent triggers, sensitivities, values), and **plans** (daily routines) to simulate *when* and *how* an intervention lands.
  2. **Society-scale propagation simulation:** For Anicca's social/comedy/UGC wrappers (X, TikTok, YouTube), simulate multi-agent **information diffusion and social contagion** (how one joke, affirmation, or campaign spreads through a simulated community) before publishing.
  3. **What to upgrade beyond Smallville:** Replace subjective "believability" ratings with **quantitative sim-vs-real behavioral alignment** (TVD, real click/retention/mood lift) on ManagerBench.

---

## 5. Generative Agent Simulations of 1,000 People / Rich Self-Reports (Park et al., 2024; rev. 2026)

- **Sources (verified HTTP 200):**
  - Preprint: [arXiv:2411.10109](https://arxiv.org/abs/2411.10109) — originally v1 (Nov 15, 2024) *"Generative Agent Simulations of 1,000 People"*; revised v4 (Nov 16, 2026) titled *"AI Simulations Grounded in Rich Self-Reports Increase Accuracy and Reduce Distortion"* (Joon Sung Park, Carolyn Q. Zou, Jonne Kamphorst, Niles Egan, Aaron Shaw, Benjamin Mako Hill, Carrie Cai, Meredith Ringel Morris, Percy Liang, Robb Willer, Michael S. Bernstein)
- **Claim (2 lines):**
  Grounding individual AI personas in **two-hour qualitative voice interviews** and structured surveys (rather than thin demographic labels) dramatically improves held-out individual response accuracy and eliminates over half of sample-level statistical distortions.
  Fine-tuning an open-weight model on other participants' self-reports and responses pushes accuracy and distortion reduction even further — yet **neither prompting nor fine-tuning fixes hyper-rationality in incentivized economic games**.
- **Data / scale:**
  **1,052 real U.S. adults** interviewed for **2 hours** each by an AI voice interviewer following the **American Voices Project** protocol, who also completed the **General Social Survey (GSS)**, **Big Five personality inventory**, behavioral economic games, and social-science experiments, plus a **two-week retest** to measure human self-consistency.
- **How evaluated:**
  (1) **Individual held-out accuracy** comparing demographic prompts, self-authored personas, surveys, interviews, combined interviews+surveys, and a fine-tuned open-weight model: on GSS, demographic prompting achieved **60.4%**, interviews **69.4%**, surveys **69.3%**, combined **72.8%**, and fine-tuned open-weight **75.2%** — against **79.5%** two-week human test-retest agreement (earlier v1 reported interview-grounded agents at **85%** normalized accuracy relative to human self-consistency).
  (2) **Eight sample-level statistical distortions:** biased averages, compressed variance, distorted response distributions, over-correlated items, attitudes collapsing onto one dimension, ideological sorting, amplified experimental effects, and hyper-rationality. Combined prompting closed a median **53.5%** of the distortion gap; fine-tuning closed **69.3%**, though neither reduced hyper-rationality in incentivized economic choices.
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Deep onboarding = Synthesis moat:** Demographics alone (`60.4%`) produce stereotyped twins. Anicca's onboarding (conversational/voice check-ins, daily journaling, behavioral history across apps) should capture rich qualitative self-reports + structured signals to construct high-fidelity individual twins.
  2. **Fine-tune Manager on cross-person `(self-report, stimulus) → response` pairs:** The v4 jump from `72.8%` / `53.5%` (prompting) to `75.2%` / `69.3%` (open-weight fine-tuning) directly validates Anicca's thesis that **post-training Manager** beats pure prompt engineering.

---

## 6. Simile (Joon Sung Park — Human Behavior Foundation Model Company)

- **Sources (verified HTTP 200):**
  - Company site: [simile.com](https://www.simile.com/)
  - Series B announcement (Jul 30, 2026): [simile.com/blog/series-b](https://www.simile.com/blog/series-b)
  - Calibration & confidence methodology: [simile.com/blog/confidence](https://www.simile.com/blog/confidence) (Andrew Wesel, Sarah Chen, Percy Liang)
  - Series A context: [Index Ventures — Life, the Universe, and Simile](https://www.indexventures.com/perspectives/life-the-universe-and-simile-leading-similes-series-a/) · Podcast thesis: [Latent Space — Simile](https://latent.space/p/simile/) · [Sequoia Podcast](https://sequoiacap.com/podcast/simulating-humans-at-scale-similes-joon-sung-park)
- **Claim (2 lines):**
  Simile pairs interview- and RCT/A-B-grounded population simulation with a learned **sim-vs-real calibration & confidence layer** (`TVD < 0.16` decision-grade bar) so buyers know when a simulation is trustworthy before acting.
- **Data / scale:**
- **How evaluated:**
  Primary sim-vs-real metric is **Total Variation Distance (TVD)** between simulated and real human response distributions, with a published **decision-grade threshold of `TVD < 0.16`** (maximizing F1 = `0.856` for same-decision agreement; `TVD < 0.15` also cited as North Star). A learned confidence predictor estimates per-query TVD before real data arrives: a **zero-extra-forward-pass ridge probe on Simile hidden states** reaches **AUROC `0.730`** (vs. `0.736` for full continued fine-tuning of `Qwen3.5-27B`), mapping outputs into 4 confidence tiers where `High` confidence hits `TVD < 0.16` **95%** of the time vs. **38%** for `Low`.
- **WHAT TO COPY for Manager (stimulus→response, simulate-inside-the-model, choose the intervention):**
  1. **Copy the calibration + confidence moat immediately:** Anicca already implemented offline `TVD < 0.16` + evidence-volume confidence in `team/bench/calibration.py` (`T1202-2310-BEAT-SIMILE-CALIB`). Next highest-ROI copy: Simile's **hidden-state ridge probe** (AUROC `0.730` at zero extra inference cost) so Manager knows *when* its internal simulation is trustworthy enough to pick an intervention vs. when it needs a live real-world probe.
  2. **Prioritize causal / A-B intervention data over passive web text:** As Simile argues (web text = what people *say*, RCTs/A-B tests = causal mechanism of what people *do*), Anicca's live surfaces (6 iOS apps, X, TikTok, YouTube comedy, Capafy) should run **continuous randomized micro-interventions** whose outcomes feed directly back into Manager training.
  3. **Where Manager differentiates & beats Simile:** Simile stops at passive enterprise forecasting (selling insights to consultants/marketers); **Manager closes the loop end-to-end** — simulating candidate interventions inside the model, automatically deploying the winning stimulus in the real world, measuring real human shift (laughter, calm, equanimity), and continuously updating the model on the sim-vs-real residual.

---

## 7. Disambiguation: What Did the Owner Mean by "Synthow"?

- **Verdict:** **Unverified** as an exact company or model name — web searches return **no real AI startup, research lab, or behavioral foundation model named "Synthow"**.
- **Most likely intended referents (ranked):**
  1. **Centaur** (`marcelbinz/Llama-3.1-Centaur-70B`, Binz et al., *Nature* 2025) — **strongest phonetic / ASR match** when spoken aloud (English *"Centaur"* / Japanese katakana セントール・センタウ easily transcribes as *"Synthow"*), and directly matches the Psych-101 stimulus→response cognitive model described in `t4769u`.
  2. **Simile** ([simile.com](https://www.simile.com/), Joon Sung Park) — **strongest conceptual / company match** for a high-profile human-behavior simulation foundation-model company ("The Simulation Company"), consistent with `team/COMPANY-ONE-LINER.md` and `team/research/behavior-sim-landscape-2026-12-02.md`.
- **Spelling look-alikes verified & ruled out as behavioral foundation models:**
  - **Synthflow AI** ([synthflow.ai](https://synthflow.ai/), HTTP 200) — closest spelling, but it is a Berlin-based enterprise **AI voice/phone-call agent** platform (~$30M raised), not a human-behavior simulation model.
  - **Synthetic Users** ([syntheticusers.com](https://www.syntheticusers.com/), HTTP 200) — commercial **synthetic UX / market-research persona** SaaS (multi-agent LLM + RAG interviews), not a behavioral foundation model.
  - **Syntho** ([syntho.ai](https://www.syntho.ai/), HTTP 200) — **privacy-preserving tabular/relational synthetic test data** platform (PII anonymization), not human behavior simulation.
- **Operational rule:** Never cite `"Synthow"` in outward pitches, decks, or applications; cite **Centaur / Psych-101** (for the *Nature* 2025 cognitive model) and **Simile** (for the commercial population-simulation benchmark company).

---

## Suggested ACTIVITY Line (for loop / 参謀 log)

> Note: Per worker rules, `@gemini` does not directly edit `team/ACTIVITY.md` or run `git commit`; the loop records START/DONE and commits. Ready-to-use summary line:
> `- 2026-12-02 23:4x JST | @gemini | T1202-2245-WIA-PAPERS-CORE | DONE | Verified & summarized 6 core behavior-sim works (Psych-101/Centaur, Not Yet AlphaFold 2508.07887, SimBench 2510.17516, Generative Agents 2304.03442, 1,000 People/Rich Self-Reports 2411.10109v4, Simile) + Synthow disambiguation -> team/research/behavior-sim-papers-core-2026-12-02.md`
