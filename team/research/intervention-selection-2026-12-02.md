# Intervention Selection Literature Brief: Choose the Stimulus That Elicits the Desired Response

- **Date:** 2026-12-02 JST
- **Task:** `T1202-2245-WIA-INTERVENTION` (`@gemini`, bounded <=10 min, 8 verified items)
- **Strategy anchor:** `team/COMPANY-ONE-LINER.md` (成田さん `t4769u`–`t4774u`: *Manager* learns stimulus→response, simulates candidate stimuli inside the model, chooses the stimulus/intervention that elicits the desired response—laughter, calm, mindfulness, accountability, equanimity—and shrinks the sim-vs-real gap on `ManagerBench`) · `team/STRATEGY.md` (DATA / MODEL / EVAL / PRODUCT).
- **Verification note:** Every URL, author list, venue, and reported figure below was verified on 2026-12-02 JST via web search and direct HTTP 200 primary-page checks (arXiv, ACL Anthology, PMC, Duolingo Research, GitHub). Nothing in this document is Anicca traction.
- **Sibling briefs (no duplication):** Core behavioral foundation models & Simile calibration are in `team/research/behavior-sim-papers-core-2026-12-02.md`; Japanese Oogiri, *manzai* (`ManzaiSet`), and stand-up kinesics (`TIC-TALK`, `arXiv:2603.21803`) are in `team/research/comedy-ogiri-manzai-conte-papers-2026-12-02.md`.

---

## Executive Synthesis: How Manager Should Select Interventions

| # | Area | Primary Work | Core Decision Mechanism | Primary Eval / Metric | Highest-Leverage Copy for Manager |
|---|---|---|---|---|---|
| 1 | Uplift / HTE | **HMUM** (Zhai et al., KDD 2026) + **Zhang et al.** (ACM CSUR) | Multi-treatment CATE/uplift + personalized online objective weights | Normalized AUUC, Qini (continuous labels), online A/B trade-offs | Rank candidate stimuli by **incremental causal lift over no-stimulus**, not raw response probability |
| 2 | Contextual Bandits | **Duolingo** Sleeping, Recovering Bandit (Yancey & Settles, KDD 2020) | Recovering Difference Softmax with arm eligibility & fatigue decay | Proximal 2h lesson completion; +0.5% DAU, +2.0% new-user retention | Put **time-since-last-stimulus & recovery curves** inside Manager's twin state for push & content cadence |
| 3 | Offline RL + OPE | **LinkedIn** Multi-Objective Notifications (Prabhakar et al., KDD 2022) | Sequential MDP with Conservative Q-Learning (CQL+DDQN) + IS OPE | One-step importance-sampling OPE; online sessions vs. opt-out/mute | Gate every new Manager policy on **conservative offline training + OPE** against opt-out guardrails before shipping |
| 4 | Macro Policy Sim | **AgentSociety** (Piao et al., Tsinghua 2025) | 10k+ LLM generative agents in urban/social/economic sandbox | Alignment to empirical benchmarks across 5 policy/shock scenarios | Build an **intervention-experiment harness** (inject stimulus → rollout → probe) for society/audience-scale content tests |
| 5 | Micro Policy Sim | **StepCountJITAI+LLM** (Karine & Marlin, MLHC 2025) + **RecSim** | LLM inference over free-text user states aligned to RL policy in simulator | Cumulative reward under explicit habituation & disengagement dynamics | Feed Anicca free-text mood check-ins into RL selection via LLM state inference; stress-test policies in a **habituation/churn simulator** |
| 6 | Laughter Response | **StandUp4AI** (Barriere et al., EMNLP 2025 Findings) + **UR-FUNNY** | Word-level sequence labeling of live audience laughter (+ multimodal cues) | Sequence-labeling F1/acc on 330h/7-lang stand-up; UR-FUNNY binary acc | Optimize comedy stimuli on **continuous beat/word-level laughter timelines** with setup+audio+visual context, not clip-level scores |
| 7 | JITAI + MRT | **Nahum-Shani et al.** (2018) + **HeartSteps MRT** (Klasnja & Murphy, 2019) | 4-component JITAI + repeated within-person micro-randomization (WCLS) | 30-min proximal steps (+24% / +59 steps walking; +107% early, decaying) | Run **micro-randomized decision points** in Anicca Mobile with WCLS causal estimation to measure real proximal lift and wear-out |
| 8 | Stress/Mindfulness MRT | **Sense2Stop** (Battalio, Murphy, Nahum-Shani et al., 2021) | Passive physiological stress trigger (`cStress`) + MRT for mindfulness prompts | Proximal stress reduction, relapse prevention, prompt-burden trade-off | Micro-randomize calm/mindfulness prompts **conditioned on vulnerability/stress state** (not fixed schedules) to maximize calm per prompt |

---

## Pillar A — Uplift Modelling / HTE, Contextual Bandits & Off-Policy Evaluation (OPE)

### 1. Multi-Treatment Uplift & Trade-Off Optimization — *HMUM* (Zhai et al., KDD 2026) & *Unified Survey of HTE / Uplift* (Zhang, Li & Liu, ACM CSUR)
- **Sources (verified HTTP 200):**
  - [arXiv:2511.18997](https://arxiv.org/abs/2511.18997) — Chenhao Zhai, Chang Meng, Xueliang Wang, Shuchang Liu, Xiaolong Hu, Shisong Tang, Xiaoqiang Feng, Xiu Li (Tsinghua / Kuaishou, accepted KDD 2026).
  - [arXiv:2007.12769](https://arxiv.org/abs/2007.12769) — Weijia Zhang, Jiuyong Li, Lin Liu, *A Unified Survey of Treatment Effect Heterogeneity Modeling and Uplift Modeling* (ACM Computing Surveys).
- **2-line claim:**
  Predicting raw engagement probability targets users who would act anyway ("sure things") or backfires on "sleeping dogs"; estimating **heterogeneous treatment effects (CATE / uplift)** isolates the incremental causal change caused by each stimulus.
  In multi-stimulus short-video feeds where responses conflict (e.g., watch time vs. view counts), HMUM pairs an offline **Hybrid Uplift Modeling (HUM)** estimator (capturing individual and synergistic multi-treatment effects) with an online **Dynamic Decision-Making (DDM)** module that personalizes objective weights in real time, deployed across hundreds of millions of Kuaishou users.
- **What is measured:**
  Offline causal ranking via **normalized AUUC** (Area Under the Uplift Curve) and **normalized Qini coefficient** (adapted for continuous industrial labels across two public datasets and one Kuaishou industrial dataset), plus online A/B trade-off lifts in watch time and interaction/view counts; Zhang et al. formalize Neyman-Rubin potential-outcome CATE/ITE identification and AUUC/Qini evaluation across meta-learners, causal trees, and neural representation models.
- **WHAT TO COPY for Manager:**
  1. **Score interventions by uplift $\hat{\tau}(x, a) = \hat{Y}(x, a) - \hat{Y}(x, 0)$, never raw $\hat{Y}(x, a)$:** Inside Manager's simulation, always roll out both the candidate stimulus $a$ and the **null/no-intervention baseline $0$** on the same digital twin so Manager only sends stimuli with positive incremental lift.
  2. **Personalized multi-objective weights:** Use HMUM's split (offline multi-stimulus causal model + online personalized response-value weights) to balance Anicca's competing targets (calm/mindfulness vs. retention vs. opt-out risk), and add **AUUC / Qini** as ManagerBench's causal-selection metric alongside sim-vs-real TVD.

### 2. Contextual Bandits for Recurring Notifications — *A Sleeping, Recovering Bandit Algorithm for Optimizing Recurring Notifications* (Yancey & Settles, Duolingo, ACM KDD 2020)
- **Sources (verified HTTP 200 PDF + DOI):**
  - [Duolingo Research PDF](https://research.duolingo.com/papers/yancey.kdd20.pdf) (HTTP 200) · ACM DOI: `https://doi.org/10.1145/3394486.3403351` (ACM DL returns 403 to automated bot headers; bibliographic match verified via search + Duolingo author PDF).
- **2-line claim:**
  Standard contextual bandits fail on recurring mobile notifications because arms are conditionally eligible ("sleeping" based on user state) and repeated stimuli suffer desensitization/novelty decay before gradually "recovering" over time.
  Duolingo's **Recovering Difference Softmax** bandit explicitly models eligibility and time-since-last-send recovery curves, delivering **+0.5% total DAU** and **+2.0% new-user retention** in live production against a strong baseline.
- **What is measured:**
  Proximal binary reward (whether a user completes a lesson within a fixed post-notification window, e.g., 2 hours), offline evaluation on logged notification data, and online A/B production metrics (**+0.5% total DAU**, **+2.0% new-user retention**).
- **WHAT TO COPY for Manager:**
  1. **First-class fatigue/recovery state:** Include `time_since_last_stimulus_by_template`, `recent_ignore_streak`, and `eligibility_mask` in every Anicca Mobile / affirmation / social-wrapper twin state so Manager naturally spaces and rotates stimuli instead of burning out its top-scoring message.
  2. **Proximal 2-hour response window:** Define a clean, fast proximal behavioral label per wrapper (e.g., opened app / completed calm session within 2h of push) to close Manager's daily learning loop without waiting weeks for distal retention labels.

### 3. Offline RL & Off-Policy Evaluation (OPE) for Notifications — *Multi-objective Optimization of Notifications Using Offline Reinforcement Learning* (Prabhakar et al., LinkedIn, ACM KDD 2022)
- **Sources (verified HTTP 200):**
  - [arXiv:2207.03029](https://arxiv.org/abs/2207.03029) — Prakruthi Prabhakar, Yiping Yuan, Guangyu Yang, Wensheng Sun, Ajith Muralidharan (LinkedIn, KDD 2022).
- **2-line claim:**
  Because live online RL exploration is too slow and risky for mobile notification UX, formulating sequential send/skip decisions as a multi-objective MDP and training offline with **Conservative Q-Learning (CQL) + Double DQN** mitigates distributional shift and Q-value overestimation.
  Training a suite of policies across linear preference weights and screening them offline with **importance-sampling Off-Policy Evaluation (OPE)** lets teams pick Pareto-optimal policies that raise long-term engagement without triggering notification opt-outs.
- **What is measured:**
  Offline policy selection via **one-step importance-sampling (IS) OPE** across multi-objective preference weights; online A/B production evaluation balancing **long-term platform activity** (incremental sessions, clicks, relevant interactions) against **negative UX guardrails** (notification fatigue, dismissals, mutes, opt-outs).
- **WHAT TO COPY for Manager:**
  1. **Mandatory OPE pre-ship gate:** Log exact action propensities $p(a \mid s)$ for every randomized or epsilon-greedy stimulus sent by Anicca apps, and require every candidate Manager policy to pass **importance-sampling / doubly-robust OPE** on logged trajectories before touching live users.
  2. **Conservative pessimism + negative-UX guardrails:** Penalize unsupported out-of-distribution interventions (CQL principle) and explicitly include opt-out/mute/unfollow/uninstall as negative reward terms—essential for an AI that aims to *end suffering*, not maximize clicks.

---

## Pillar B — Policy Simulation (Agent-Based) for Interventions

### 4. Large-Scale Social Policy Simulation — *AgentSociety* (Piao et al., Tsinghua FIB Lab, 2025)
- **Sources (verified HTTP 200):**
  - [arXiv:2502.08691](https://arxiv.org/abs/2502.08691) — Jinghua Piao, Yuwei Yan, Jun Zhang, et al. (Tsinghua FIB Lab).
  - [GitHub: tsinghua-fib-lab/AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety) (open-source codebase, v1 + AgentSociety 2).
- **2-line claim:**
  Integrating LLM-driven generative agents with realistic urban, social, and economic environments scales bottom-up computational social experiments to **10,000+ agents and 5 million interactions**, supporting surveys, interviews, and active policy interventions inside the sandbox.
  Across five macro-social case studies (Universal Basic Income, polarization, inflammatory-message diffusion, hurricane shocks, and urban sustainability), AgentSociety's simulated intervention outcomes align with empirical real-world findings.
- **What is measured:**
  Macro- and micro-behavioral alignment against real-world empirical studies across the 5 policy/shock scenarios, measuring attitude-distribution shifts, network information/rumor diffusion, economic indicators, spatial mobility, and structured survey/interview responses over 5M agent-agent and agent-environment interactions.
- **WHAT TO COPY for Manager:**
  1. **Society-scale intervention harness:** Copy AgentSociety's separation of **(a) agent cognitive loop**, **(b) environment/feed dynamics**, and **(c) standardized experiment probes (surveys + diffusion trackers)** to simulate how an Anicca stimulus (X thread, TikTok slideshow, comedy clip, product narrative) propagates through a population—not just a single isolated user.
  2. **Empirical alignment check per scenario:** Never treat large-scale multi-agent rollouts as ground truth; anchor each Manager population simulator against a measurable real-world diffusion/engagement benchmark (like our `x_presim.py` / `calibration.py` TVD check).

### 5. Interactive Adaptive-Intervention Simulators — *StepCountJITAI+LLM* (Karine & Marlin, MLHC 2025) & *RecSim* (Ie et al., Google Research)
- **Sources (verified HTTP 200):**
  - [arXiv:2507.03871](https://arxiv.org/abs/2507.03871) — Karine Karine, Benjamin M. Marlin, *Enhancing Adaptive Behavioral Interventions with LLM Inference from Participant-Described States* (MLHC 2025).
  - [arXiv:1909.04847](https://arxiv.org/abs/1909.04847) — Eugene Ie, Chih-wei Hsu, Martin Mladenov, Vihan Jain, Sanmit Narvekar, Jing Wang, Rui Wu, Craig Boutilier (Google Research), *RecSim: A Configurable Simulation Platform for Recommender Systems*.
- **2-line claim:**
  Sequential RL policies for behavioral interventions struggle under small-sample trial data when restricted to a few scalar sensors; allowing participants to describe their current state in natural language and using pre-trained LLM inference to align a base RL policy expands the state representation without sacrificing sample efficiency.
  Evaluated inside **StepCountJITAI**—an interactive behavioral policy simulator with explicit habituation, disengagement risk, and LLM-generated participant text states (building on the RecSim configurable user-dynamics paradigm)—LLM-aligned policies substantially improve online RL learning.
- **What is measured:**
  Online policy-learning performance (cumulative behavioral reward / step-count gains) inside the StepCountJITAI simulator under modeled **habituation** and **disengagement** trajectories; RecSim similarly benchmarks RL recommendation/intervention policies on **average cumulative reward**, **episode length**, and **content diversity** across configurable user-choice models.
- **WHAT TO COPY for Manager:**
  1. **Free-text state → RL intervention alignment:** Anicca users naturally express suffering, stress, or context in free text (affirmation journals, Honne, chat); copy Karine & Marlin's pattern of using LLM inference over natural-language user descriptions to modulate a sample-efficient RL/bandit intervention selector.
  2. **Explicit habituation & churn dynamics in Manager's simulator:** Any internal simulator used to pre-train Manager's intervention selector *must* include latent **habituation** and **disengagement/uninstall** state transitions (otherwise simulated policies learn to spam stimuli).

---

## Pillar C — Modelling Laughter / Humor Response (Computational Humor & Audience Laughter Prediction)

### 6. Continuous Audience Laughter & Multimodal Humor Prediction — *StandUp4AI* (Barriere et al., EMNLP 2025 Findings) & *UR-FUNNY* (Hasan et al., EMNLP 2019)
- **Sources (verified HTTP 200):**
  - [arXiv:2505.18903](https://arxiv.org/abs/2505.18903) — Valentin Barriere, Nahuel Gomez, Leo Hemamou, Sofia Callejas, Brian Ravenet, *StandUp4AI: A New Multilingual Dataset for Humor Detection in Stand-up Comedy Videos* (EMNLP 2025 Findings).
  - [ACL Anthology D19-1211](https://aclanthology.org/D19-1211/) — Md Kamrul Hasan et al., *UR-FUNNY: A Multimodal Language Dataset for Understanding Humor* (EMNLP-IJCNLP 2019).
  - *(Cross-ref already analyzed in `team/research/comedy-ogiri-manzai-conte-papers-2026-12-02.md`: **TIC-TALK** [`arXiv:2603.21803`], showing stillness-before-punchline kinetic energy vs. audience laughter $r=-0.75$, plus `ManzaiSet` and BTL humor-preference clusters `arXiv:2601.03103`.)*
- **2-line claim:**
  Treating humor as clip-level text classification misses both multimodal delivery (prosody, pauses, facial/gesture cues in **UR-FUNNY**) and continuous live-performance timing (**StandUp4AI**'s word-level sequence labeling of real audience laughter).
  Spanning **330+ hours across 7 languages** with ASR-error-enhanced automatic audience-laughter annotation plus manual validation, StandUp4AI proves scalable, grounded stimulus→laughter supervision directly from recorded performances.
- **What is measured:**
  - **StandUp4AI:** Word-level sequence-labeling performance on manually annotated validation subsets across **330+ hours** of stand-up video in **7 languages** (EN, FR, ES, IT, PT, HU, CS), plus automatic laughter-detection accuracy boosted by ASR-error cues.
  - **UR-FUNNY:** **Binary accuracy** (plus precision/recall/F1) across text, acoustic, visual, and multimodal fusion models on **16,514** balanced TED clips (**8,257** laughter-triggering punchlines + **8,257** controls; **63,727** context sentences; **~90.23 hours**; **1,741** speakers; **417** topics).
- **WHAT TO COPY for Manager:**
  1. **Beat/word-level laughter-curve supervision:** Instead of scoring a whole comedy script or YouTube Short with one scalar, train Manager to predict **where and when audience laughter erupts** across a full setup→punchline→tag sequence, conditioned on setup context + prosody/timing cues.
  2. **Scalable laughter harvesting:** Reuse StandUp4AI's automatic audience-laughter labeling (audio event detection + ASR-error signals) on lawfully usable Japanese/English comedy & talk datasets to build real stimulus→laughter training pairs for Anicca's comedy wrapper (`Daisuke134/anicca` `comedy/`).

---

## Pillar D — Mindfulness / Calm Response: JITAI & mHealth Micro-Randomized Trials (MRTs)

### 7. JITAI Design Architecture & Micro-Randomized Causal Estimation — *Nahum-Shani et al.* (2018) & *HeartSteps MRT* (Klasnja, Murphy et al., 2019)
- **Sources (verified HTTP 200):**
  - [PMC5364076](https://pmc.ncbi.nlm.nih.gov/articles/PMC5364076/) — Inbal Nahum-Shani, Shawna N. Smith, Bonnie J. Spring, Linda M. Collins, Katie Witkiewitz, Ambuj Tewari, Susan A. Murphy, *Just-in-Time Adaptive Interventions (JITAIs) in Mobile Health: Key Components and Design Principles for Ongoing Health Behavior Support*, *Annals of Behavioral Medicine* 52(6), 446–462 (2018), `doi:10.1007/s12160-016-9830-8`.
  - [PMC6401341](https://pmc.ncbi.nlm.nih.gov/articles/PMC6401341/) — Predrag Klasnja, Shawna Smith, Nicholas J. Seewald, Andy Lee, Kelly Hall, Brook Luers, Eric B. Hekler, Susan A. Murphy, *Efficacy of Contextually Tailored Suggestions for Physical Activity: A Micro-randomized Optimization Trial of HeartSteps*, *Annals of Behavioral Medicine* 53(6), 573–582 (2019), `doi:10.1093/abm/kay067`.
- **2-line claim:**
  Nahum-Shani et al. formalize Just-in-Time Adaptive Interventions around four explicit building blocks—**decision points, tailoring variables, intervention options, and decision rules**—to deliver support at moments of vulnerability/opportunity while controlling user burden.
  **HeartSteps** (the first mobile MRT, 6 weeks, 44 adults, up to 5 daily decision points) proves that repeated within-person micro-randomization identifies both proximal causal lift (**+24% / +59 steps**, $p=.02$ for walking suggestions; **+107% / +271 steps**, $p<.01$ early in the trial) and **time-varying habituation decay**, while exposing ineffective arms (anti-sedentary prompts had no detectable effect).
- **What is measured:**
  30-minute post-randomization step count (overall +14% / +35 steps over 253-step baseline, $p=.06$; any suggestion initially +66% / +167 steps, $p<.01$; walking suggestions +24% / +59 steps overall, +107% / +271 steps initially; anti-sedentary suggestions null), estimated via **weighted and centered least-squares (WCLS)** to handle sequential, time-varying confounding and effect moderation.
- **WHAT TO COPY for Manager:**
  1. **Instrument Anicca Mobile as an explicit JITAI + MRT:** Define fixed **decision points** (e.g., morning/midday/evening/distress check-in), log **tailoring variables** (mood, time, prior open/dismiss history), and micro-randomize a small exploration slice across candidate stimuli + "no notification".
  2. **Use WCLS for clean proximal causal attribution & wear-out tracking:** Estimate time-varying causal lift of each calm/affirmation/mindfulness prompt directly from Anicca's intensive longitudinal logs, and prune arms that show HeartSteps-style null effects or rapid habituation.

### 8. Sensor-Triggered Stress & Mindfulness JITAI MRT — *Sense2Stop* (Battalio, Murphy, Nahum-Shani et al., 2021)
- **Sources (verified HTTP 200):**
- **2-line claim:**
  Delivering mindfulness/stress-regulation prompts only when real-time psychophysiological state indicates vulnerability—rather than on rigid schedules—is testable rigorously by **micro-randomizing prompts across both sensor-detected stress minutes and non-stress minutes**.
  Sense2Stop pairs continuous chest/wrist physiological sensing (`AutoSense`/`mCerebrum`) and real-time stress classification (`cStress`) with micro-randomized smartphone mindfulness/relaxation prompts to measure whether intervening during acute stress reduces subsequent stress and relapse without inducing prompt fatigue.
- **What is measured:**
  Real-time physiological stress episodes classified by `cStress`, micro-randomized prompt delivery (prompt vs. no prompt during stress and non-stress decision points), proximal post-prompt stress-management app engagement and subsequent physiological stress trajectory, distal smoking-lapse/relapse outcomes, and notification-burden moderation.
- **WHAT TO COPY for Manager:**
  1. **State-gated mindfulness/calm interventions:** For Anicca's core mission (*ending suffering* → calm, mindfulness, equanimity), condition intervention selection on **detected vulnerability/stress windows** (phone-use spikes, late-night sleep-reset opens, self-reported mood dips, or HealthKit/wearable HRV where consented)—and micro-randomize *both* stressed and calm moments to empirically learn when prompting helps vs. annoys.
  2. **Proximal calm outcome as the bridge to equanimity:** Measure immediate post-intervention calm/stress reduction (e.g., 10–30 min mood/check-in delta or session completion) as Manager's trainable proximal reward signal toward long-horizon equanimity.

---

## Immediate Implementation Roadmap for Manager (Priority Order)

1. **Log propensities + null control arm in Anicca Mobile & social wrappers (MRT foundation):** Record `(state, candidate_stimuli, chosen_stimulus, propensity_p, proximal_response, negative_ux_guardrail)` so every real-world interaction supports WCLS uplift estimation, AUUC/Qini evaluation, and LinkedIn-style importance-sampling OPE.
2. **Add habituation/recovery + disengagement state to Manager's digital-twin simulator:** Model Duolingo-style recovery curves and StepCountJITAI-style disengagement inside Manager so candidate intervention policies cannot exploit a naive non-fatiguing twin.
3. **Require two-gate acceptance on ManagerBench before real-world rollout:** (a) Sim-vs-real calibration (`TVD < 0.16` per `team/bench/calibration.py`) **and** (b) causal selection lift (positive uplift AUUC/Qini + OPE passing opt-out guardrails).
4. **Cross-domain stimulus pipelines:** Apply word-level laughter-timeline modeling (StandUp4AI + UR-FUNNY + TIC-TALK) to the comedy wrapper, and stress/vulnerability-gated MRT prompts (Nahum-Shani + HeartSteps + Sense2Stop) to Daily Affirmations / Sleep Reset / Dhamma Quotes.

---

## Sources Summary (All Verified 2026-12-02 JST)

1. Zhai et al. (KDD 2026), *HMUM*: https://arxiv.org/abs/2511.18997
2. Zhang, Li & Liu (ACM CSUR), *Unified Survey of HTE & Uplift Modeling*: https://arxiv.org/abs/2007.12769
3. Yancey & Settles (Duolingo, KDD 2020), *Sleeping, Recovering Bandit*: https://research.duolingo.com/papers/yancey.kdd20.pdf (DOI: https://doi.org/10.1145/3394486.3403351)
4. Prabhakar et al. (LinkedIn, KDD 2022), *Multi-objective Optimization of Notifications Using Offline RL*: https://arxiv.org/abs/2207.03029
5. Piao et al. (Tsinghua, 2025), *AgentSociety*: https://arxiv.org/abs/2502.08691 · https://github.com/tsinghua-fib-lab/AgentSociety
6. Karine & Marlin (MLHC 2025), *Enhancing Adaptive Behavioral Interventions with LLM Inference*: https://arxiv.org/abs/2507.03871
7. Ie et al. (Google Research), *RecSim*: https://arxiv.org/abs/1909.04847
8. Barriere et al. (EMNLP 2025 Findings), *StandUp4AI*: https://arxiv.org/abs/2505.18903
9. Hasan et al. (EMNLP 2019), *UR-FUNNY*: https://aclanthology.org/D19-1211/
10. Nahum-Shani et al. (2018), *JITAIs in Mobile Health*: https://pmc.ncbi.nlm.nih.gov/articles/PMC5364076/
11. Klasnja, Murphy et al. (2019), *HeartSteps MRT*: https://pmc.ncbi.nlm.nih.gov/articles/PMC6401341/
12. Battalio, Murphy, Nahum-Shani et al. (2021), *Sense2Stop MRT*: https://pmc.ncbi.nlm.nih.gov/articles/PMC8556307/
