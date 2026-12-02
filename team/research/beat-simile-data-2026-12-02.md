# Public Stimulus→Response & Causal Data Inventory to Beat Simile

- **Task:** `T1202-2310-BEAT-SIMILE-DATA`
- **Date:** 2026-12-02 JST
- **Owner:** `@gemini` (for Manager / ManagerBench; context: 成田さん t4769u, t4779u; landscape: [`team/research/behavior-sim-landscape-2026-12-02.md`](behavior-sim-landscape-2026-12-02.md))
- **Scope:** Publicly accessible stimulus→response, RCT, A/B-test megastudy, behavioral foundation, and comedy-response datasets that carry causal/behavioral signal stronger than raw web text. Every URL and number below is sourced from verified web results; missing fields are marked `TODO`.

---

## 0. Executive Thesis: Why These Datasets Beat Web Text — and How Manager Beats Simile

Simile's core thesis ([Latent Space](https://latent.space/p/simile/)) is right: **web text records what people *say*, not what they *do* under controlled interventions**. However, Simile focuses on enterprise market-research simulation (interview-grounded twins + total-variation-distance calibration).

To beat Simile on **Simulation + Intervention**, Manager needs a **three-layer data stack**:
1. **Commercial-Safe Causal Training Pool (Apache-2.0 / MIT / CC0 / CC-BY-4.0):** Natural-language stimuli paired with *randomized* human behavioral outcomes (`Upworthy`, `Ashokkumar/Hewitt/Willer`, `Twin-2K-500` + `Mega-Study`, `Psych-101` train split, `CLoT-Oogiri-GO`, `Humicroedit`, `Many Labs 2`, `Open Bandit Dataset`). Used for **distributional SFT**, **counterfactual lift ranking (DPO/GRPO)**, and **digital-twin conditioning** (e.g., via LoRA / Tinker post-training).
2. **Intervention-Rich Behavior-Change Megastudies (OSF / Dataverse):** Direct real-world text-nudge and framing RCTs (`Milkman` gym & vaccination megastudies, `Voelkel` partisan animosity, `Vlasceanu` 63-country climate, `Costello` dialogue RCT, `DellaVigna & Linos` nudge units). Directly mirror Anicca's core loop (choosing the best stimulus to shift behavior/emotion/suffering). *Verify per-project license tags on download before commercial weight training.*
3. **Strictly Held-Out Evaluation & Calibration Suite (Never Train On):** `SimBench` (`CC-BY-NC-SA-4.0`, 20 datasets, zero-contamination public benchmark), `Psych-101-test` (`CC-BY-ND-4.0`), plus NC/research-only high-signal benchmarks (`yguooo/newyorker_caption_ranking`, `Criteo Uplift`, `Anthropic/persuasion`, `StandUp4AI`, `UR-FUNNY`) used to measure **both distributional calibration (TVD / JSD / Spearman ρ) and generative rollout fidelity** (fixing the Centaur failure mode documented in [arXiv:2508.07887](https://arxiv.org/abs/2508.07887)).

> **Anti-Contamination Rule (Hard):** `Choices13k`, `Jester`, `MoralMachine`, `OpinionQA`, and `GlobalOpinionQA` appear inside `SimBench`. Exclude them from Manager's training mix (or isolate held-out tasks/splits) whenever reporting SimBench scores.

---

## 1. Master Ranking by Value for Manager

Ranking criteria (weighted for Manager's 4 pillars: Data → Synthesis → Simulation → Intervention):
- **Causal strength:** True randomized assignment (RCT / A/B / uniform bandit) > crowdsourced preference > observational.
- **Stimulus richness:** Natural-language or multimodal stimulus Manager can read *and* generate > tabular/anonymized features.
- **Commercial trainability:** Permissive license (Apache-2.0 / MIT / CC0 / CC-BY-4.0) vs. NC / research-only.
- **Mission fit:** Direct alignment with Anicca's intervention loop (behavior change, emotion/equanimity, persuasion, comedy/laughter).

| Rank | Dataset | Category | Causal? | Commercial Train? | Primary Manager Role |
|---:|---|---|---|---|---|
| **1** | **Upworthy Research Archive** | A/B-Test Megastudy | Yes (RCT) | **Yes (CC-BY-4.0)** | **Train + Eval:** Largest natural-language A/B lift corpus (32,487 tests, 150,817 arms, 538M impressions). Ideal for pairwise counterfactual lift DPO/GRPO. |
| **2** | **Psych-101** (`marcelbinz/Psych-101`) | Cognitive/Behavioral Foundation | Yes (Lab RCTs/tasks) | **Yes (Apache-2.0 train)**; Test is `CC-BY-ND-4.0` | **Train (backbone):** 160 experiments, 60,092 participants, 10.68M trial-by-trial choices in natural language. Core behavioral-dynamics backbone. |
| **3** | **Twin-2K-500 + Twin-2K-500-Mega-Study** | Digital Twin + RCT Megastudy | Yes (Mega-study arms + within-person waves) | **Yes (CC-BY-4.0 / Apache-2.0)** | **Train + Eval (Synthesis→Simulation):** 2,058 US participants × 500+ questions + mega-study replications. Directly trains/evals *Synthesis* (persona → behavior) to beat Simile's interview twins. |
| **4** | **Ashokkumar, Hewitt, Ghezae, & Willer Archive** (*Nature*) | Multi-RCT Survey Archive | Yes (Pre-registered RCTs) | **Yes (CC0 1.0)** | **Train + Eval:** ~70 pre-registered US survey RCTs (~476 treatments, 100K+ participants). Gold standard for predicting causal treatment effects (`ATE`) from text descriptions. |
| **5** | **CLoT-Oogiri-GO** (`zhongshsh/CLoT-Oogiri-GO`) | Comedy-Response (Multilingual) | Crowdsourced human likes/votes | **Yes (MIT)** | **Train + Eval (Comedy):** >130,000 EN/ZH/**JA** ogiri stimuli + responses + human likes. Directly powers Anicca's JA/EN ogiri & laughter intervention loop. |
| **6** | **Behavior-Change Megastudies Bundle (Milkman Gym/Vaccine + Voelkel Democracy + Vlasceanu Climate)** | Behavior-Change Megastudies | Yes (Field & Global RCTs) | **Verify per OSF repo** (some aggregate-only) | **Eval + Train (where licensed):** Real-world text nudges/messages changing gym visits, vaccinations, partisan animosity, and climate action (59K–680K participants each). Highest mission fit. |
| **7** | **SimBench (20 Datasets)** (`pitehu/SimBench`) | Standardized Simulation Benchmark | Mixed (surveys + behavioral tasks) | **No (`CC-BY-NC-SA-4.0`) — EVAL ONLY** | **Eval (Public Bench):** Canonical public leaderboard (`SimBenchPop` 7,167 + `SimBenchGrouped` 6,343) for ManagerBench; already has shard runner in `team/bench/public/simbench_goat_eval.py`. |
| **8** | **Humicroedit (+ FunLines)** | Comedy-Response (Counterfactual Edits) | Minimal-edit causal pairs | **Yes (CC-BY-4.0)** | **Train + Eval (Comedy):** 15,095 (+8,248) minimal 1-word edits to headlines with human funniness deltas. Teaches exact micro-stimulus→laughter sensitivity. |
| **9** | **yguooo/newyorker_caption_ranking (+ jmhessel/newyorker_caption_contest)** | Comedy-Response (Massive Preference) | Human pairwise/scale ratings | **jmhessel: Yes (CC-BY-4.0)**; **yguooo: No (CC-BY-NC-4.0)** | **Eval (yguooo) / Train (jmhessel):** 284M human ratings across 2.2M captions (`yguooo`) + matching/ranking/explanation (`jmhessel`). Best comedy reward-model & eval signal. |
| **10** | **Many Labs 2** | Cross-Cultural Behavioral RCTs | Yes (Multi-site RCTs) | **Yes (CC-BY-4.0 / CC0)** | **Train + Eval:** 15,305 participants across 36 countries and 28 experiments. Tests cross-cultural heterogeneity (beating US-only bias). |
| **11** | **Costello et al. DebunkBot RCT + Salvi et al. AI Persuasion RCT** | Multi-Turn Dialogue Intervention RCTs | Yes (Dialogue RCTs) | **Verify Dryad/OSF terms** (papers open-access) | **Eval + Prompt/RL Design:** Real multi-turn AI-human persuasion/belief-change dialogues. Crucial for testing *generative multi-turn* interventions (Anicca app chat). |
| **12** | **Open Bandit Dataset (ZOZO)** | Industrial Counterfactual / Bandit RCT | Yes (Uniform random policy) | **Yes (CC-BY-4.0)** | **Train/Eval (Off-Policy Evaluation):** 26M impressions including uniform-random logging policy. Trains/tests unbiased counterfactual policy evaluation (IPS/DR estimators). |
| **13** | **StandUp4AI + UR-FUNNY** | Live/Multimodal Comedy Laughter | Real audience laughter response | **No (Research-only / CC-BY-NC-SA-4.0)** | **Eval (Live Laughter):** 130,000+ stand-up laughter labels across 7 languages (`StandUp4AI`) + 16,514 TED laughter segments (`UR-FUNNY`). Real acoustic/crowd laughter ground truth. |
| **14** | **Anthropic/persuasion** | Persuasion RCT / Attitude Shift | Yes (Pre/post rating shift) | **No (`CC-BY-NC-SA-4.0`)** | **Eval Only:** Pre- vs. post-reading opinion deltas across human & LLM arguments. High-signal benchmark for persuasion/attitude-change simulation. |
| **15** | **DellaVigna & Linos Nudge Units Meta-Dataset** | Government RCT Meta-Archive | Yes (126 Field RCTs) | **Verify Harvard Dataverse terms** | **Eval / Meta-Calibration:** 126 real government nudge RCTs covering 23M+ individuals. Calibrates real-world effect-size shrinkage (academic vs. scaled field reality). |
| **16** | **Criteo Uplift + Hillstrom Email RCT + ASOS OCE + KuaiRand** | Industrial A/B & Uplift Datasets | Yes (Randomized exposure) | Mixed (`CC-BY-NC-SA-4.0` / `GPL-3.0` / Research) | **Eval / Uplift Sanity Checks:** Tabular/ID-based (no rich NL stimulus text), so lower direct value for an LLM's language head, but valuable for heterogeneous treatment effect (CATE/uplift) and sequential stopping verification. |

---

## 2. Detailed Inventory by Category

### Category A: Psych-101 & Digital-Twin Behavioral Foundations

#### 1. Psych-101 (`marcelbinz/Psych-101`)
- **URL:**
  - Train/main dataset: https://huggingface.co/datasets/marcelbinz/Psych-101
  - Held-out test split: https://huggingface.co/datasets/marcelbinz/Psych-101-test
  - Paper (*Nature* 2025, Centaur): https://www.nature.com/articles/s41586-025-09215-4
  - Generative-fidelity critique: https://arxiv.org/abs/2508.07887
- **Size:** 160 psychological experiments, 60,092 participants, >10.68 million trial-by-trial individual choices formatted as natural-language transcripts (HF size bracket: 10K–100K transcripts/rows).
- **License:** **Apache 2.0** (`marcelbinz/Psych-101`); **CC-BY-ND-4.0** (`marcelbinz/Psych-101-test`).
- **How to use for Training / Eval:**
  - *Train:* SFT / QLoRA on `marcelbinz/Psych-101` (Apache-2.0) to teach sequential trial-by-trial human decision dynamics, learning, exploration/exploitation, and bounded rationality. **Important:** Combine with unroll/rollout training (not solely teacher-forced next-choice NLL) to avoid Centaur's generative collapse ([arXiv:2508.07887](https://arxiv.org/abs/2508.07887)). Exclude any task overlapping SimBench (e.g., `Choices13k`) when evaluating on SimBench.
  - *Eval:* Use `marcelbinz/Psych-101-test` strictly for held-out evaluation (both negative log-likelihood and closed-loop multi-trial simulation rollouts).

#### 2. Twin-2K-500 & Twin-2K-500-Mega-Study
- **URL:**
  - Base digital-twin dataset: https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500
  - Mega-study extension: https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500-Mega-Study
  - Code: https://github.com/TianyiPeng/Twin-2K-500-Mega-Study
- **Size:** 2,058 representative U.S. participants answering >500 demographic, psychological, economic, personality, and cognitive questions across 4 waves (~2.42 hours/person) plus mega-study experimental arms (TODO: verify exact row count of `Twin-2K-500-Mega-Study` parquet files on pull).
- **License:** **CC-BY-4.0** (`Twin-2K-500`); **Apache 2.0** (`Twin-2K-500-Mega-Study`).
- **How to use for Training / Eval:**
  - *Train:* Directly trains Manager's **Synthesis → Simulation** step: condition on waves 1–3 persona profile, predict held-out wave-4 behavioral/experimental choices and treatment effects. Directly addresses Simile's core moat (deep persona grounding) with a permissive open dataset.
  - *Eval:* Hold out a subset of participants (e.g., 20%) and mega-study arms to score within-person behavioral prediction accuracy and subgroup distribution TVD.

#### 3. Generative Agent Simulations of 1,000 People (Park et al., 2024 — Simile Lineage Reference)
- **URL:**
  - Paper: https://arxiv.org/abs/2411.10109
  - Code: https://github.com/StanfordHCI/genagents
- **Size:** 1,052 real U.S. participants with 2-hour qualitative interviews (American Voices Project protocol) + survey/experiment batteries.
- **License / Access:** Simulation architecture & code are public on GitHub (`StanfordHCI/genagents`); raw interview transcripts have privacy/access restrictions (TODO: verify exact data-access terms/license in `StanfordHCI/genagents` README before any use).
- **How to use for Training / Eval:** Use as an **architectural and protocol reference** for Anicca's own long-form onboarding/interview data collection (`team/COMPANY-ONE-LINER.md` §Four capabilities), while training on open `Twin-2K-500`.

---

### Category B: SimBench's 20 Datasets (Standardized Human-Behavior Simulation Benchmark)

- **Unified Benchmark URL:**
  - Paper (ICLR 2026): https://arxiv.org/abs/2510.17516
  - Hugging Face: https://huggingface.co/datasets/pitehu/SimBench
  - GitHub: https://github.com/pitehu/SimBench_release
  - Website: http://simbench.tiancheng.hu/
  - Existing Anicca runner: `team/bench/public/simbench_goat_eval.py`
- **Unified Size:** Two standardized multiple-choice splits harmonizing 20 datasets:
  - `SimBenchPop`: **7,167** test cases (population-level response distributions).
  - `SimBenchGrouped`: **6,343** test cases across 5 demographic survey datasets (subgroup-level response distributions).
- **Unified License:** **CC-BY-NC-SA-4.0** (NonCommercial ShareAlike — **STRICTLY EVAL-ONLY** for ManagerBench; never train Manager weights on SimBench).
- **How to use for Eval:** Score Manager's predicted probability distribution over discrete options against real human empirical distributions (SimBench official metric + TVD / JSD), across both `SimBenchPop` and `SimBenchGrouped`. Note from paper: specialist next-choice tuning like Centaur scored **8.54/100** vs. general instruction tuning **16.56/100** and frontier models **~40.80/100** — proving that naive single-task SFT destroys general distributional calibration unless trained across diverse causal/distributional data!

#### Complete Inventory of SimBench's 20 Constituent Datasets (from arXiv:2510.17516)
*Note: Exact per-dataset row counts inside `pitehu/SimBench` and upstream per-dataset licenses are marked `TODO` where not stated in the paper summary; verify via `load_dataset("pitehu/SimBench")` inspection.*

| # | Dataset Name in SimBench | Behavioral Domain | Description / Ground Truth | Upstream Source / License Note |
|---:|---|---|---|---|
| 1 | **WisdomOfCrowds** (Simoiu et al., 2019) | Consensus / Estimation | Crowd quantitative & factual judgments | Harmonized in `pitehu/SimBench` (`CC-BY-NC-SA-4.0`); upstream TODO |
| 2 | **Jester** (Goldberg et al., 2001) | Preference / Humor | Joke funniness ratings (4.1M continuous ratings on 100 jokes; http://www.ieor.berkeley.edu/~goldberg/jester-data/ / https://grouplens.org/datasets/jester/) | Academic/research use |
| 3 | **Choices13k** (Peterson et al., 2021) | Economic Decision-Making | 13,006 risky choice problems, >242,000 human decisions (https://github.com/jcpeterson/choices13k) | `CC-BY-NC-SA-4.0` in benchmark releases / unspecified raw repo |
| 4 | **OpinionQA** (Santurkar et al., 2023) | Social Attitudes | U.S. public opinion distributions (Pew ATP) | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream Pew terms |
| 5 | **MoralMachineClassic** (Awad et al., 2020) | Moral Reasoning | Classic trolley-type moral dilemmas | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 6 | **MoralMachine** (Awad et al., 2018) | Moral Reasoning | Large-scale autonomous-vehicle ethical dilemmas | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 7 | **ChaosNLI** | Subjective Text Judgment | Ambiguous NLI items with multi-annotator label distributions | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 8 | **European Social Survey (ESS)** | Cross-National Attitudes | Political & social attitudes across European populations | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); ESS non-commercial/research terms |
| 9 | **Afrobarometer** | Cross-National Attitudes | Governance, democracy & social attitudes across Africa | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 10 | **OSPsychBig5** | Personality Traits | Open-Source Psychometrics Big Five inventory | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); OpenPsychometrics open data |
| 11 | **OSPsychMACH** | Personality / Agency | Machiavellianism psychological scale | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); OpenPsychometrics open data |
| 12 | **OSPsychMGKT** | Psychological Traits | Multi-group psychological trait/knowledge items | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); OpenPsychometrics open data |
| 13 | **OSPsychRWAS** | Political Psychology | Right-Wing Authoritarianism Scale (RWAS) | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); OpenPsychometrics open data |
| 14 | **ISSP** (International Social Survey Programme) | Cross-National Attitudes | Multi-country survey modules (religion, inequality, health, environment) | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); ISSP academic/research terms |
| 15 | **LatinoBarómetro** | Cross-National Attitudes | Public opinion & socioeconomic attitudes across Latin America | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 16 | **GlobalOpinionQA** | Cross-National Attitudes | Multi-country public opinion distributions (Pew Global / WVS) | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 17 | **DICES** | Conversational Safety Perception | Demographic variability in AI safety/risk judgments | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 18 | **NumberGame** | Cognitive / Numerical Reasoning | Numerical pattern recognition & quantity estimation | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 19 | **ConspiracyCorr** | Belief / Misinformation | Conspiracy-theory belief & misinformation susceptibility | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |
| 20 | **TISP** (Trust in Science & Science-Related Populism) | Institutional Trust | Cross-national trust in science & populism items | Harmonized in SimBench (`CC-BY-NC-SA-4.0`); upstream TODO |

*Verification note:* `TODO` — confirm exact 20 dataset key strings and per-dataset sample counts directly from `pitehu/SimBench` metadata when running the first pull.

---

### Category C: A/B-Test Megastudies & Industrial Counterfactual RCTs

#### 1. Upworthy Research Archive (Matias et al., *Nature Scientific Data* 2021; updated June 2024)
- **URL:** https://osf.io/jd64p/ (documentation: https://natematias.com/)
- **Size:** **32,487** unique A/B tests, **150,817** headline/image experimental arms, **>538 million** user impressions (Jan 2013 – Apr 2015).
- **License:** **CC-BY-4.0** (commercial-safe with attribution).
- **Critical Data-Quality Caveat:** June 2024 update flagged systematic randomization anomalies in ~22% of the timeline (June 25, 2013 – Jan 10, 2014). **Always filter using the `randomization_imbalance_risk` column** before training or evaluating!
- **How to use for Training / Eval:**
  - *Train:* Construct within-test pairwise stimulus comparisons `(headline_A, headline_B, context) → winner / CTR_delta / click_rate_distribution`. Ideal for **DPO / GRPO / Bradley-Terry reward modeling** and SFT on real causal attention lift. Directly transfers to Anicca's notifications, X posts, TikTok hooks, and ads.
  - *Eval:* Hold out chronological test blocks (e.g., 2015 tests) and evaluate pairwise winner accuracy + Spearman ρ of predicted CTR lift within each test.

#### 2. Open Bandit Dataset (ZOZO Research)
- **URL:**
  - Official download page: https://research.zozo.com/data.html
  - Pipeline / GitHub: https://github.com/st-tech/zr-obp
- **Size:** **26 million** impression rows across multiple campaigns, including a **uniform random policy** arm (true randomized counterfactual logging!).
- **License:** **CC-BY-4.0** (commercial-safe with attribution).
- **How to use for Training / Eval:**
  - *Train/Eval:* Tabular/item-ID features (not rich natural language), so do **not** burn LLM text-SFT tokens on raw IDs. Instead, use `zr-obp` + Open Bandit Dataset to build and unit-test Manager's **off-policy evaluation (OPE)** estimators (IPS / Self-Normalized IPS / Doubly Robust) that evaluate candidate interventions from logged real-world app/SNS interaction data without running unsafe live experiments.

#### 3. Criteo Uplift Modeling Dataset
- **URL:** https://ailab.criteo.com/criteo-uplift-prediction-dataset/ (via `scikit-uplift` / Criteo AI Lab)
- **Size:** **13,979,592** rows (~3.2 GB uncompressed; full variants up to ~25M rows); randomized ad-exposure treatment indicator + visit/conversion outcomes + 12 anonymized user features.
- **License:** **CC-BY-NC-SA-4.0** (NonCommercial — research/eval only).
- **How to use for Training / Eval:**
  - *Eval Only:* Benchmark heterogeneous treatment effect (CATE / Qini / AUUC) heads or tabular uplift sub-modules. Low priority for LLM language simulation due to anonymized features.

#### 4. Hillstrom MineThatData Email Marketing RCT
- **URL:** https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html (CSV: `http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv`)
- **Size:** **64,000** customers (~3.2 MB CSV), randomized into 3 arms (Men's email, Women's email, Control) with visit/conversion/spend outcomes.
- **License:** Publicly shared for research/educational challenges (repackaged Kaggle mirrors often carry Apache-2.0; verify upstream terms before commercial weights).
- **How to use for Training / Eval:**
  - *Eval / Fast Sanity Check:* Serialize customer histories into natural-language persona cards and test whether Manager predicts heterogeneous uplift across the 3 email arms (classic fast smoke test for intervention targeting).

#### 5. ASOS Digital Experiments Dataset (`liuchbryan/oce-dataset`)
- **URL:** https://github.com/liuchbryan/oce-dataset
- **Size:** Real e-commerce Online Controlled Experiments (OCEs) from ASOS (exact count: TODO verify on repo clone).
- **License:** **GPL-3.0** (copyleft — avoid mixing into proprietary/non-GPL model weights; safe for internal evaluation & statistical benchmarking).
- **How to use for Training / Eval:**
  - *Eval:* Benchmark sequential A/B stopping rules and uncertainty calibration for Anicca's live app/growth intervention experiments.

#### 6. KuaiRand (Kuaishou Unbiased Random-Exposure Video Dataset)
- **URL:** https://kuairand.com/ · https://github.com/chongminggao/KuaiRand
- **Size:** Multiple tiers (`KuaiRand-1K`, `KuaiRand-27K`, full logs spanning tens of millions to >600M interactions; ~11.1 GB compressed archives), featuring **intervened random video exposures** alongside organic feeds.
- **License:** Academic/research use terms (check exact repository/Zenodo license before commercial use).
- **How to use for Training / Eval:**
  - *Eval / Short-Video Modeling:* Benchmarks debiased engagement/retention prediction under randomized short-video exposure — relevant to Anicca's TikTok/Reels/YouTube Shorts intervention wrappers.

---

### Category D: Public Social-Science, Persuasion & Dialogue RCTs

#### 1. Ashokkumar, Hewitt, Ghezae, & Willer Social Science Experiments Archive (*Nature*)
- **URL:** https://osf.io/3svep/
- **Size:** ~**70** pre-registered, nationally representative U.S. survey experiments, ~**469–476** experimental treatments, **>100,000** participants (plus secondary megastudy archives).
- **License:** **CC0 1.0 Public Domain** (fully commercial-safe, zero restrictions!).
- **How to use for Training / Eval:**
  - *Train:* Prime training corpus for **causal treatment-effect forecasting** (`(experiment_design, control_stimulus, treatment_stimulus, population) → standardized_effect_size_d` and subgroup shifts). Note the paper's key failure mode: frontier LLMs correlate at $r \approx 0.85\text{–}0.90$ but **systematically overestimate effect sizes**. Training Manager directly on true observed `d` values fixes effect-size inflation!
  - *Eval:* Hold out 20–30% of studies (by study ID, never leaking arms of the same study across train/test) to measure correlation $r$, MAE on standardized effect size, and sign accuracy.

#### 2. Many Labs 2 (Klein et al., 2018)
- **URL:** https://osf.io/8cd4r/
- **Size:** **15,305** participants across **125** samples in **36** countries replicating **28** behavioral/psychological experiments (~1.9 GB archive; >150,000 item-response observations in structured derivatives).
- **License:** **CC-BY-4.0 / CC0 1.0** (verify per sub-folder on OSF; commercial-safe).
- **How to use for Training / Eval:**
  - *Train + Eval:* Teaches and evaluates **cross-cultural generalization** — predicting *how* the same stimulus produces different effect sizes across 36 countries and demographic contexts (directly combating WEIRD / US-only simulation collapse).

#### 3. Costello, Pennycook, & Rand — DebunkBot Multi-Turn Dialogue RCT (*Science* 2024)
- **URL:**
  - OSF: https://osf.io/xcwdn/
  - Dryad official replication/correction package: https://doi.org/10.5061/dryad.v6wwpzh4h
- **Size:** Multi-turn AI-human persuasion dialogues reducing conspiracy beliefs (TODO: verify exact final N in Dryad corrected package after post-publication data correction).
- **License:** Dryad/OSF open replication package (TODO: confirm CC0 vs. CC-BY on Dryad record).
- **How to use for Training / Eval:**
  - *Train + Eval:* Rare **multi-turn conversational RCT** with measured pre/post belief change! Ideal for evaluating Manager's ability to simulate *interactive* belief/emotion shifts across multi-turn chats (directly matching the Anicca mascot conversational intervention).

#### 4. Salvi et al. — Conversational Persuasiveness of GPT-4 RCT (*Nature Human Behaviour* 2025)
- **URL:** Paper (open-access CC-BY-4.0): *Nature Human Behaviour* Vol. 9, pp. 1645–1653 (Aug 2025); companion OSF logs referenced at https://osf.io/8pz4y/ (TODO: verify exact final public dataset link from published paper Data Availability section).
- **Size:** **900** participants in randomized multi-round debates (human vs. AI, with/without demographic personalization).
- **License:** Article is **CC-BY-4.0**; verify dataset archive license on download.
- **How to use for Training / Eval:**
  - *Eval:* Tests whether Manager accurately simulates **personalization lift** (how conditioning a conversational intervention on demographic attributes increases attitude shift).

#### 5. Anthropic Persuasion Dataset (`Anthropic/persuasion`)
- **URL:** https://huggingface.co/datasets/Anthropic/persuasion
- **Size:** HF size bracket `1K < n < 10K` (`persuasion_data.csv` ≈ **6.94 MB**): claims paired with human/LLM arguments and pre/post participant rating shifts.
- **License:** **CC-BY-NC-SA-4.0** (NonCommercial — **EVAL ONLY**).
- **How to use for Training / Eval:**
  - *Eval Only:* Held-out persuasion-lift benchmark: given `(claim, initial_stance, argument_text)`, predict post-reading stance shift and rank competing arguments.

---

### Category E: Behavior-Change Megastudies (Direct Intervention Goldmines)


| Study | URL | Size & Arms | License / Access | How to Use for Manager (Train / Eval) |
|---|---|---|---|---|
| **Milkman et al. (2021) — Gym Habit Megastudy** (*Nature*) | https://osf.io/9av87/ | **61,293** fitness chain members; **54** distinct text/digital behavioral interventions vs. control | De-identified individual data & code on OSF (verify exact OSF license tag before commercial weights) | **Train + Eval (Flagship Intervention Bench):** Given exact intervention text/framing + user baseline habits, predict 4-week gym visit lift and rank all 54 arms. Directly mirrors Anicca daily-habit nudges. |
| **Milkman et al. (2021) — Doctor's Appointment Flu Vaccine Megastudy** (*PNAS*) | https://osf.io/tucjs/ | **47,306** patients (Penn Medicine & Geisinger); **19** SMS nudge scripts vs. usual care (+ **2,214** Prolific workers coding subjective message attributes) | OSF materials, exact SMS texts, and summary/analysis data (verify patient-level privacy bounds & license on OSF) | **Eval + Prompt Calibration:** Pure **push-notification / SMS copy optimization RCT**! Score Manager's Spearman ρ ranking all 19 SMS scripts by true vaccination uptake lift. |
| **Milkman et al. (2022) — Walmart Pharmacy Flu Vaccine Megastudy** (*PNAS*) | https://osf.io/rn8tw/ | **~680,000+** pharmacy customers; **22** SMS nudge arms | **Aggregated summary data only** on OSF (raw patient-level health data withheld for privacy) | **Eval (Arm-Level Ranking):** Zero-shot & fine-tuned evaluation of Manager's ability to rank 22 real-world SMS interventions by population conversion lift. |
| **Voelkel et al. (2024) — Strengthening Democracy / Partisan Animosity Megastudy** (*Science*) | https://osf.io/jzbnt/ | **~32,000+** U.S. participants; **25** crowd-sourced behavioral interventions | OSF repository (verify exact OSF license tag on download) | **Train + Eval (Emotion/Conflict Reduction):** Directly measures reduction in **anger, hostility, and partisan animosity** — directly aligned with Anicca's mission to reduce suffering/aversion! |
| **Vlasceanu et al. (2024) — Global Climate Change Intervention Tournament** (*Science Advances*) | https://osf.io/ytf89/ | **59,440** participants across **63** countries; **11** behavioral interventions | OSF repository (verify exact OSF license tag on download) | **Train + Eval (Cross-Cultural Intervention):** Predict country-specific and individual-level treatment effects of 11 messaging interventions across 63 nations. |
| **DellaVigna & Linos (2022) — Two Nudge Units RCT Meta-Archive** (*Econometrica*) | https://doi.org/10.7910/DVN/XOCJOF (Harvard Dataverse; NBER WP 27594) | **126** real government field RCTs covering **>23 million** individuals (plus academic benchmark comparison) | Harvard Dataverse replication archive (verify license on Dataverse) | **Eval / Calibration Prior:** Real-world calibration anchor showing how scaled field effect sizes shrink (~1.4 percentage points vs. ~8.7 pp in academic papers; TODO: verify exact table numbers in replication file before citing outwardly). Prevents overconfident simulation claims. |

---

### Category F: Comedy-Response Datasets (Laughter as a Measurable Stimulus→Response Loop)

As defined in [`team/COMPANY-ONE-LINER.md`](../COMPANY-ONE-LINER.md) (t4770u), comedy is a clean, fast-feedback instance of Manager's loop: **stimulus (joke / ogiri answer / punchline) → response (burst of laughter / audience votes)**.

| Dataset | URL | Size | License | How to Use for Manager (Train / Eval) |
|---|---|---|---|---|
| **CLoT-Oogiri-GO** | https://huggingface.co/datasets/zhongshsh/CLoT-Oogiri-GO | **>130,000** multilingual Oogiri samples (English, Chinese, **Japanese**), ~1.39 GB; includes text/image prompts + human preference likes | **MIT** (**Commercial-safe!**) | **Train (SFT + DPO/GRPO) + Eval:** #1 commercial comedy dataset for Anicca! Train Manager to (a) simulate audience laugh/like distributions on JA/EN ogiri responses and (b) generate/select top-ranked ogiri interventions. |
| **Humicroedit (+ FunLines)** (Hossain et al., NAACL 2019 / SemEval-2020 Task 7) | https://github.com/n-hossain/semeval-2020-task-7-humicroedit | **15,095** minimally edited news headlines + **8,248** FunLines samples, each scored for funniness by human judges | **CC-BY-4.0** (**Commercial-safe!**) | **Train + Eval (Causal Micro-Edits):** True counterfactual minimal pairs: changing *one word* in a neutral headline shifts human funniness from 0 to 3. Teaches Manager sharp sensitivity to subtle phrasing interventions. |
| **New Yorker Caption Contest Benchmarks** (`jmhessel/newyorker_caption_contest`) | https://huggingface.co/datasets/jmhessel/newyorker_caption_contest · https://github.com/jmhessel/caption_contest_corpus | Matching, quality-ranking, and humor-explanation splits from *The New Yorker* contests (TODO: verify exact split row counts on HF pull) | **CC-BY-4.0** (**Commercial-safe!**) | **Train + Eval:** Train multimodal/text humor ranking + explicit explanation of *why* a stimulus triggers laughter. |
| **New Yorker Caption Ranking** (`yguooo/newyorker_caption_ranking`) | https://huggingface.co/datasets/yguooo/newyorker_caption_ranking · https://github.com/yguooo/cartoon-caption-generation | **365** contests (#530–#895), **~2.2 million** captions, **>284 million** crowdsourced human humor ratings | **CC-BY-NC-4.0** (**Research / Eval ONLY**) | **Eval (Gold-Standard Humor Reward Bench):** Massive-scale continuous funniness distribution ground truth (`not funny / somewhat funny / funny`). Use to evaluate whether Manager's simulated audience distribution matches 284M real votes. |
| **Raw NextML Caption Contest Data** | https://github.com/nextml/caption-contest-data | Multi-year raw active-learning/dueling-bandit rating logs (participant IDs, response times, pairwise & Likert votes) | **No explicit license** (**Research / Eval ONLY**) | **Eval (Individual Heterogeneity):** Captures per-participant taste variance and response latency, testing individual-level humor twins rather than crowd averages. |
| **StandUp4AI** (EMNLP 2025 / arXiv:2505.18903) | https://github.com/vbarreira/StandUp4AI | **3,617** stand-up videos across 7 languages (EN, FR, ES, IT, PT, HU, CS), 334 hours, ~3M transcribed words, **130,000+** audience laughter labels (transcripts + timestamps; no raw video) | **Research purposes only** (**Eval ONLY**) | **Eval (Live Stand-Up Laughter):** Evaluates real-time setup→punchline→crowd-laughter prediction across 7 languages without relying on crowdworker ratings. |
| **UR-FUNNY** (Hasan et al., EMNLP 2019) | https://github.com/ROC-HCI/UR-FUNNY · https://roc-hci.com/papers/humor.html | **16,514** TED talk video segments (**8,257** audience-laughter punchlines + **8,257** negative segments), multimodal text/audio/vision | **CC-BY-NC-SA-4.0** (**Research / Eval ONLY**) | **Eval (Conversational/Talk Humor):** Tests whether Manager predicts *real live audience laughter* during spoken talks (closer to natural conversation than standalone jokes). |
| **Jester Joke Dataset** (Goldberg et al., 2001) | http://www.ieor.berkeley.edu/~goldberg/jester-data/ · https://grouplens.org/datasets/jester/ | **>4.1 million** continuous ratings (−10 to +10) on 100 jokes (~9–10 MB compressed) | **Academic / Research use** (**Eval ONLY; also in SimBench!**) | **Eval Only (Do NOT train if evaluating SimBench):** Classic individual-taste joke rating matrix; already part of `SimBench`. |

---

## 3. Recommended Manager Training & Evaluation Architecture (Tinker / LoRA Ready)

To beat Simile (which relies on prompt-engineered/calibrated frontier models over proprietary enterprise interviews) with **better training and data**:

### Stage 1: Commercial-Safe Training Mix (Zero NC / Zero SimBench Leakage)
Convert every commercial-safe dataset into a **unified Stimulus→Response Causal Schema**:
```json
{
  "context_twin": "population or individual profile (demographics, prior wave answers, history)",
  "stimulus_a": "text / framing / nudge / headline / ogiri prompt + candidate",
  "stimulus_b": "optional counterfactual control or competing arm",
  "response_format": "empirical_distribution | individual_choice | scalar_lift | pairwise_winner",
  "ground_truth": "observed real human response / empirical probability vector / ATE",
  "metadata": {"source": "...", "n_participants": 0, "randomized": true, "license": "CC-BY-4.0"}
}
```
1. **Backbone Behavioral SFT (Colab L4 / Tinker LoRA):**
   - `Psych-101` train split (`Apache-2.0`, excluding `Choices13k` & any SimBench overlap)
   - `Twin-2K-500` (`CC-BY-4.0`) + `Twin-2K-500-Mega-Study` (`Apache-2.0`)
   - `Ashokkumar/Hewitt/Willer` train split (`CC0 1.0`) + `Many Labs 2` (`CC-BY-4.0`)
   - *Loss:* Soft-label cross-entropy / KL divergence against **empirical human response distributions** (not hard argmax labels — prevents mode collapse and directly beats Simile's TVD gap!).
2. **Counterfactual Intervention Lift Post-Training (DPO / GRPO on Tinker / Unsloth):**
   - `Upworthy Research Archive` (`CC-BY-4.0`, filtered to `randomization_imbalance_risk == 0`) — pairwise arm ranking weighted by statistical confidence ($z$-score / sample size).
   - `CLoT-Oogiri-GO` (`MIT`) + `Humicroedit` (`CC-BY-4.0`) + `jmhessel/newyorker_caption_contest` (`CC-BY-4.0`) — pairwise humor/laughter lift ranking.
   - *Objective:* Directly train Manager both to **predict** `P(response | stimulus_A) - P(response | stimulus_B)` and to **generate/select** the stimulus maximizing desired human response.
3. **Closed-Loop Real-World Recalibration (Anicca Flywheel):**
   - Fold Anicca's own live intervention outcomes (iOS app notifications/affirmations, X posts via `x_presim.py` / `x_calib_day.py`, TikTok/Capafy slideshows, ogiri audience votes) back into Stage 2 with post-hoc log-offset / temperature calibration.

### Stage 2: Held-Out ManagerBench Public Evaluation Gates (Never Trained On)
1. **Distributional Fidelity (Population & Subgroup):** `SimBench` (`SimBenchPop` + `SimBenchGrouped`, `CC-BY-NC-SA-4.0`) — target: beat general instruction-tuned 16.56 and close gap to frontier 40.80 using a small post-trained Manager model.
2. **Causal Treatment-Effect Forecasting:** Held-out 20% studies from `Ashokkumar/Hewitt/Willer` (`CC0`) + `Milkman` SMS vaccine megastudies (`osf.io/tucjs`, `osf.io/rn8tw`) + `Anthropic/persuasion` (`CC-BY-NC-SA-4.0`) — measure Spearman ρ, ATE MAE (penalizing effect-size overestimation!), and top-arm selection regret.
3. **Generative Multi-Turn Fidelity:** `Psych-101-test` (`CC-BY-ND-4.0`) closed-loop rollouts + `Costello` / `Salvi` multi-turn persuasion dialogues — explicitly avoiding Centaur's next-token-only trap.
4. **Comedy / Laughter Intervention Fidelity:** Held-out `CLoT-Oogiri-GO` (JA/EN) + `yguooo/newyorker_caption_ranking` (`CC-BY-NC-4.0`) + `StandUp4AI` (`Research only`) — measure pairwise laughter-ranking accuracy and audience-distribution TVD.

---

## 4. Open Gaps & Next Executable Tasks

- **License verification needed before downloading OSF/Dataverse files into training:** Exact per-file license headers on `osf.io/9av87`, `osf.io/tucjs`, `osf.io/rn8tw`, `osf.io/jzbnt`, `osf.io/ytf89`, `doi:10.5061/dryad.v6wwpzh4h`, and `doi:10.7910/DVN/XOCJOF` were not fully exposed in search snippets and must be programmatically verified on first fetch.
- **Exact SimBench subset verification:** Confirm exact 20 dataset key strings and row counts directly via `load_dataset("pitehu/SimBench")` and verify zero overlap with `marcelbinz/Psych-101` before launching Manager SFT.
- **Japanese behavior-change / RCT data gap:** Almost all public behavior-change megastudies are U.S. or English-centric (`CLoT-Oogiri-GO` is the notable JA-inclusive exception, alongside `Vlasceanu` 63-country and `Many Labs 2` 36-country). Anicca's own JA app/X/ogiri loops + Japanese behavioral/economic survey archives (e.g., JGSS) will be a distinct moat over U.S.-centric Simile.
