# Social-Simulation, Behavioral World-Model & Digital-Twin Population Literature (2024–2026 + Foundational)

- **Date:** 2026-12-03 JST (task batch 2026-12-02 22:4x JST)
- **Task:** `T1202-2245-WIA-PAPERS-SOCIAL` (`@gemini`)
- **Context:** 成田さん `t4769u`–`t4774u` (`team/COMPANY-ONE-LINER.md`) — *Manager* is a behavioral foundation model that learns from stimulus→response, simulates individuals, populations, and societies inside the model, chooses the stimulus (intervention) that elicits the desired response (up to equanimity / ending suffering), and shrinks the sim-vs-real gap on `ManagerBench`.
- **Scope & non-overlap:** Strictly bounded to **8 items** (all **2024–2026**, except **S³** [2023] included as the explicitly requested foundational social-network baseline). Zero overlap with `team/research/behavior-sim-papers-core-2026-12-02.md` (which already covers Psych-101/Centaur, *Not Yet AlphaFold for the Mind*, SimBench, *Generative Agents*, Park et al.'s *1,000 People / Rich Self-Reports*, and Simile).
- **Verification rule:** Web search + direct HTTP 200 verification of primary arXiv / *Nature* / ACL Anthology / Hugging Face / GitHub pages on 2026-12-03 JST. Every number below is sourced from the cited primary record; nothing here is Anicca traction.

---

## Executive Synthesis for Manager (Population Simulation → Intervention Selection)

| # | Paper / System (Year) | Category | Scale | Real-Human Validation & Core Failure Mode | Highest-Leverage Copy for Manager |
|---|---|---|---|---|---|
| 1 | **S³** (Gao et al., 2023, *foundational*) | LLM social-network simulator | Real microblogging network graphs (per-case N not stated in abstract) | Individual + population propagation vs. real social-network data; early prompt-only design lacks recommendation dynamics & drift control | Model **emotion + attitude + interaction** jointly so Manager tracks internal affective shift alongside observable clicks/replies |
| 2 | **OASIS** (Yang et al., 2024) | Platform-faithful population simulator | Up to **1,000,000** agents (X & Reddit templates) | X cascades (scale/depth/max breadth, NRMSE) & Reddit herding vs. real threads; strong negative herding & scale-dependent emergence (>10k) | Include **platform ranking/recommendation algorithms** inside Manager's social simulator (X/TikTok/YouTube feed mechanics alter outcomes) |
| 3 | **AgentSociety v1 & v2** (Piao et al., 2025–2026) | Coupled urban/social simulator + executable lab | **>10,000** agents, **5M** interactions (v1); **7** micro/meso/macro studies (v2) | Aligned to real-world polarization, inflammatory-message, UBI, hurricane, and urban experiments; v2 surfaces qualitative deviations | Copy the **dual-role loop** (hypothesis/intervention designer + silicon population) to run automated pre-release A/B tests inside Manager |
| 4 | **GenSim** (Tang et al., NAACL 2025) | General large-scale social simulator | Up to **100,000** agents | Large-N variance reduction + GPT-4o 1–5 reasonableness + SFT/PPO error correction; weak on external real-human ground-truth TVD | Copy **SFT trajectory error-correction** (beats PPO on long-horizon drift) and large-N population sampling to cut Monte Carlo variance |
| 6 | **Opinion Dynamics with LLM Networks** (Chuang et al., NAACL 2024) | Rumor / opinion-dynamics simulation | $N=10$ ($T=100$) & $N=20$ ($T=200$), **15** topics | Benchmarked against empirical ABM Bias ($B$) & Diversity ($D$); default RLHF LLMs **over-converge to factual consensus** | Never trust default RLHF models for messy human resistance/rumors; model **confirmation bias** & post-train on real messy discourse |
| 7 | **Twin-2K-500** (Toubia et al., 2025) | Public digital-twin survey panel | **$N=2,058$** U.S. adults, **4 waves**, **500** questions (~2.42 h/person) | Wave 4 two-week **human test-retest ceiling**; twins capture ~87–88% of retest accuracy on held-out items but miss fine individual idiosyncrasy | Ingest **Twin-2K-500** (`LLM-Digital-Twin/Twin-2K-500`) as an immediate open individual-twin benchmark in ManagerBench with test-retest normalization |
| 8 | **Predicting Social Science Experiments** (Ashokkumar, Hewitt, Ghezae, & Willer, *Nature* 2026) | Synthetic-population causal forecasting | **70** experiments, **469** effects, **119,330** humans + **15** megastudies (**606** effects) | Strong effect-size correlation (**$r \approx 0.85$–$0.90$**) even post-cutoff; **systematically overestimates absolute effect magnitudes (2–3×)** | Use Manager to **rank candidate interventions** (high $r$), and apply **post-hoc magnitude shrinkage/calibration** before predicting absolute lift |

---

## 1. S³: Social-network Simulation System with Large Language Model-Empowered Agents (Gao et al., 2023 — *Foundational*)

- **Sources (verified HTTP 200):**
  - Preprint: [arXiv:2307.14984](https://arxiv.org/abs/2307.14984) (submitted Jul 27, 2023; Chen Gao, Xiaochong Lan, Zhihong Lu, Jinzhu Mao, Jinghua Piao, Huandong Wang, Depeng Jin, Yong Li — Tsinghua University)
- **Claim (2 lines):**
  Replacing rigid mathematical agent-based rules with prompt-engineered and prompt-tuned LLM agents enables realistic simulation of human **emotion, attitude, and interaction behaviors** inside social networks.
  When individual agents perceive local information feeds and act autonomously, macro-level propagation of information, attitudes, and emotions emerges directly from micro-level interactions.
- **Scale:**
  Real-world microblogging social-network subgraphs with inferred demographic/behavioral user profiles (note: exact per-scenario agent counts are not reported in the primary arXiv abstract; S³ is a foundational small-to-medium pre-million-agent prototype later scaled by Tsinghua's AgentSociety).
- **Evaluation vs. real humans:**
  Evaluated at **two levels** against real-world social-network data: (1) **individual level** (fidelity of simulated emotional trajectories, attitude shifts, and posting/commenting actions against real user histories) and (2) **population level** (macro propagation of information, attitudes, and emotions). Demonstrated promising qualitative and quantitative alignment for an early LLM-ABM, while lacking platform recommendation engines, long-horizon drift correction, and distribution-level calibration (TVD/JSD).
- **WHAT TO COPY for Manager:**
  1. **Jointly model internal state (`emotion`, `attitude`) + external action (`interaction`):** Anicca's mission targets internal suffering/equanimity, not just clicks. Manager's latent rollout state must explicitly track emotion and attitude trajectories alongside observable actions (opens, shares, comments).
  2. **Infer latent user traits from behavioral history:** Copy S³'s demographic/trait inference from real user interaction footprints to bootstrap digital twins when explicit onboarding answers are sparse.

---

## 2. OASIS: Open Agent Social Interaction Simulations with One Million Agents (Yang et al., 2024)

- **Sources (verified HTTP 200):**
  - Preprint: [arXiv:2411.11581](https://arxiv.org/abs/2411.11581) (submitted Nov 18, 2024; Ziyi Yang, Zaibin Zhang, Zirui Zheng, Yuxian Jiang, Ziyue Gan, Zhiyu Wang et al. — 23 authors, CAMEL-AI / Shanghai AI Lab et al.)
  - Open-source code: [github.com/camel-ai/oasis](https://github.com/camel-ai/oasis)
- **Claim (2 lines):**
  OASIS generalizes social-media agent-based simulation to **one million concurrent LLM agents** across platform-faithful X/Twitter and Reddit environments with dynamic social graphs, rich action spaces, and interchangeable recommendation algorithms.
  Scaling population size unlocks stronger emergent group dynamics and more diverse agent opinions, reproducing real-world information cascades, group polarization, and herding effects.
- **Scale:**
  Up to **1,000,000 (one million) agents** running asynchronously in platform-faithful **X/Twitter** and **Reddit** sandboxes with dynamic follower graphs, multi-dozen action spaces (post, comment, repost, like/dislike, follow), and **interest-based** plus **hot-score-based** recommendation engines.
- **Evaluation vs. real humans:**
  Anchored in real X/Twitter propagation datasets (following Vosoughi et al., 2018; real seed users + synthetic follower networks) and real Reddit comment/counterfactual threads. Quantitative comparison against real cascades uses **Scale** (total participants), **Depth** (max tree depth), **Max Breadth** (peak concurrent users per level), and **Normalized Root Mean Squared Error (NRMSE)** over time, plus Reddit early-downvote **negative herding** and misinformation-intervention checks (finding tool-augmented verification mitigates misinformation, and key collective effects require large group scales such as >10,000 agents).
- **WHAT TO COPY for Manager:**
  1. **Simulate the recommendation algorithm, not just isolated users:** For Anicca's social/comedy/UGC wrappers (X, TikTok, YouTube Shorts), a post's real response depends on the platform's ranking engine (`hot-score` / `interest-based` feed). Manager's society-scale simulator must co-simulate **content + feed recommender + audience reaction**.
  2. **Model early-feedback herding before launch:** Because OASIS shows strong negative herding from early adverse feedback, Manager should pre-simulate early reply/like dynamics to filter hooks that trigger negative cascades and pick interventions that earn constructive engagement.
  3. **Reuse open-source OASIS scaffolding (`camel-ai/oasis`)** for fast pre-deployment social-graph rollouts instead of rebuilding an X/Reddit simulator from scratch.

---

## 3. AgentSociety (v1 & v2): Large-Scale Societal Simulator & Executable Social Science (Piao et al., 2025–2026)

- **Sources (verified HTTP 200):**
  - v1 Preprint: [arXiv:2502.08691](https://arxiv.org/abs/2502.08691) (submitted Feb 12, 2025; Jinghua Piao, Yuwei Yan, Jun Zhang, Nian Li, Junbo Yan, Xiaochong Lan et al. — 16 authors, Tsinghua FIB Lab et al.)
  - v2 Preprint: [arXiv:2607.11895](https://arxiv.org/abs/2607.11895) (submitted Jun 11, 2026; Jinghua Piao, Jun Zhang, Haoyu Huang, Keming Zhang, Jing Yi Wang, Xinran Zhao et al. — 19 authors)
  - Open-source code: [github.com/tsinghua-fib-lab/AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety)
- **Claim (2 lines):**
  **AgentSociety (v1)** couples LLM-driven citizens, a realistic urban/economic/social environment, and a Ray-distributed engine to simulate **10,000+ agents and 5 million interactions** across policy and crisis interventions.
  **AgentSociety 2 (2026)** closes the experimental loop in one runtime by pairing **AI social scientists** (hypothesis, experiment design, intervention, analysis) with **silicon participants** across micro, meso, and macro social studies.
- **Scale:**
  **v1:** **>10,000 agents**, **5,000,000 interactions** (agent–agent and agent–environment), supporting surveys, interviews, and global interventions across **5 societal domains** (polarization, inflammatory messages, universal basic income [UBI], hurricanes, urban sustainability). **v2:** **7 illustrative studies** spanning micro lab experiments, meso social media, and macro urban scenarios, with MCP tool integration and stateless Ray execution.
- **Evaluation vs. real humans:**
  **v1** validates simulated outcomes against real-world empirical experiments and policy benchmarks across the 5 societal issues (e.g., labor/consumption response to UBI, evacuation/resilience under hurricane shocks, opinion drift under inflammatory content). **v2** reproduces major qualitative patterns from prior real human studies while explicitly documenting **informative deviations** where silicon participants diverge from empirical human behavior (showing the simulator is auditable for falsification, not blindly trusted).
- **WHAT TO COPY for Manager:**
  1. **Dual-role "Scientist + Silicon Population" runtime (AgentSociety 2):** Mirrors Anicca's exact autonomous company loop — an intervention-designer module proposes candidate stimuli (app notifications, comedy scripts, ad creatives), runs controlled experiments on Manager's silicon population, audits deviations, and ships only the winning intervention.
  2. **Coupled environment + social life:** Real human suffering happens inside daily routines (work, income stress, external shocks), not isolated Q&A turns. Modeling contextual environment state makes Manager's timing and framing of interventions far more realistic.

---

## 4. GenSim: A General Social Simulation Platform with LLM-Based Agents (Tang et al., NAACL 2025)

- **Sources (verified HTTP 200):**
  - Preprint / NAACL 2025 Demo Track: [arXiv:2410.04360](https://arxiv.org/abs/2410.04360) (submitted Oct 6, 2024; Jiakai Tang, Heyang Gao, Xuchen Pan, Lei Wang, Haoran Tan, Dawei Gao et al. — 14 authors, Renmin University of China / Alibaba Group / UCL)
  - Open-source code: [github.com/TangJiakai/GenSim](https://github.com/TangJiakai/GenSim)
- **Claim (2 lines):**
  GenSim provides a modular, general-purpose simulation framework supporting **100,000 concurrent LLM agents** with clean abstractions for single-agent cognition, multi-agent interaction, and counterfactual environment interventions.
  Crucially, it introduces **built-in error-correction mechanisms** (via SFT and PPO on corrected trajectories) to stop hallucinations and behavioral drift from compounding over long-horizon social simulations.
- **Scale:**
  Up to **100,000 distributed parallel agents** with modular Single-Agent (profile, short/long-term memory, reflection), Multi-Agent (first-person and script-based interaction), and Environment (external variables, global counterfactual interventions) layers.
- **Evaluation vs. real humans:**
  Evaluates (1) **scale stability** (showing larger agent populations markedly reduce run-to-run variance/fluctuation in macro ratings) and (2) **error-correction efficacy** (e.g., simulated job market scenarios) via **GPT-4o reasonableness scoring (1–5 scale)** plus human-in-the-loop supervision hooks — finding **SFT outperforms PPO** because revised target actions ($a'$) carry denser supervision than scalar rewards. **Honest gap:** primarily validated on efficiency, variance reduction, and LLM-as-judge reasonableness rather than large-scale distributional TVD against held-out real human cohorts.
- **WHAT TO COPY for Manager:**
  1. **SFT trajectory error-correction over pure RL for drift repair:** When Manager's multi-step rollouts drift from real human behavior (logged via real app/SNS outcomes), fine-tune directly on `(context, stimulus) → observed_real_response` corrections (SFT) before layering RL — directly matching GenSim's empirical SFT > PPO result and our `MGR_OUTPUT_FORMAT` Colab ratchet.
  2. **Variance-controlled population sizing:** Never judge a candidate intervention from 1–5 noisy simulated personas; sample enough parallel digital twins to drive Monte Carlo variance below the expected lift margin.

---

## 5. SocioVerse: A World Model for Social Simulation Powered by LLM Agents and 10M Real Users (Zhang et al., 2025)

- **Sources (verified HTTP 200):**
  - Preprint: [arXiv:2504.10157](https://arxiv.org/abs/2504.10157) (submitted Apr 14, 2025; Xinnong Zhang, Jiayu Lin, Xinyi Mou, Shiyue Yang, Xiawei Liu, Libo Sun et al. — 21 authors, Fudan University et al.)
- **Claim (2 lines):**
  SocioVerse frames large-scale social simulation explicitly as a **behavioral world model** solving four systemic alignment gaps — environment, target users, interaction mechanisms, and behavior — via four dedicated alignment engines.
  Grounding agents in a filtered pool of **10 million real-world social-media users** enables standardized, low-manual-tuning population forecasts across politics, breaking news, and national economics.
- **Scale:**
  **10,000,000 real-world user pool** sourced from X and Rednote/Xiaohongshu (classified across ~15 demographic dimensions), powering **4 engines** (Social Environment, User, Scenario [1-to-N questionnaires, 1-to-1 interviews, experiments, N-to-N social media], Behavior). Benchmark runs: **331,836 agents** (1:1,000 U.S. election sample), **20,000 real Rednote users** (breaking news), and **16,000 agents** (national spending survey).
- **Evaluation vs. real humans:**
  Validated directly against real-world human ground truth across 3 domains: (1) **Politics (U.S. election):** `Qwen2.5-72B-Instruct` and `DeepSeek-V3` exceeded **90% accuracy** on state-level outcomes (scored by accuracy & RMSE vs. actual votes); (2) **Breaking news (ChatGPT release on Rednote):** scored by NRMSE & KL divergence (`GPT-4o` / `Qwen2.5-72B` closest), exposing a critical bias — **virtual agents exhibited higher polarization/disagreement than real humans**; (3) **National economics:** `Llama-3-70B-Instruct` closely matched real regional spending on daily necessities, while **housing expenditures** remained hardest to predict. Ablations confirm removing either real behavioral footprints or demographic alignment sharply degrades accuracy.
- **WHAT TO COPY for Manager:**
  1. **Four-engine world-model architecture:** Separating **Environment sync** (current news/time/culture), **Real-User Pool** (grounded personas, not invented prompts), **Scenario topology** (1:1 chat vs. 1:N broadcast vs. N:N social feed), and **Behavior model** maps 1-to-1 onto Manager's individual + society stack.
  2. **Explicitly test for "virtual over-polarization":** When simulating public reactions to Anicca's X/TikTok/YouTube interventions, calibrate against SocioVerse's documented failure mode where LLM crowds react more extremely than real audiences.
  3. **Open-weight 70B models are competitive world-model backbones:** SocioVerse shows `Qwen2.5-72B`, `DeepSeek-V3`, and `Llama-3-70B` match or beat proprietary models on domain-specific population forecasting — validating Anicca's open-weight post-training path.

---

## 6. Simulating Opinion Dynamics with Networks of LLM-Based Agents (Chuang et al., Findings of NAACL 2024)

- **Sources (verified HTTP 200):**
  - Venue (*Findings of NAACL 2024*, pp. 3326–3346): [aclanthology.org/2024.findings-naacl.211](https://aclanthology.org/2024.findings-naacl.211/)
  - Preprint: [arXiv:2311.09618](https://arxiv.org/abs/2311.09618) (submitted Nov 16, 2023; Yun-Shiuan Chuang, Agam Goyal, Nikunj Harlalka, Siddharth Suresh, Robert Hawkins, Sijia Yang, Dhavan Shah, Junjie Hu, Timothy T. Rogers — University of Wisconsin–Madison)
- **Claim (2 lines):**
  Vanilla LLM agents interacting in social networks exhibit a strong **inherent accuracy/consensus bias** that causes simulated populations to rapidly converge on mainstream scientific truth, failing to reproduce real human skepticism, rumors, and polarization.
  Inducing **confirmation bias** via prompting restores realistic opinion fragmentation matching classical sociology and ABM theory, proving that simulating real human belief change requires modeling cognitive biases rather than relying on default RLHF alignment.
- **Scale:**
  Primary networks of **$N = 10$ agents** over **$T = 100$ interaction steps** (plus scalability check at **$N = 20$, $T = 200$**) across **15 factual/controversial topics** (scientific theories like climate change, historical events like 9/11, commonsense knowledge), crossed with true/false initial framings, cumulative vs. reflective memory, and 3 confirmation-bias intensities (None, Weak, Strong).
- **Evaluation vs. real humans:**
  Agent utterances are classified onto a **5-point Likert scale** ($-2$ to $+2$) and evaluated using established human opinion-dynamics metrics from Lorenz et al. (2021): final population **Bias ($B = \text{mean}$)** and **Diversity ($D = \text{std}$)**. Compared against empirical sociological patterns of consensus vs. polarization/fragmentation (not direct per-user real-human tracking — an important scope limit): default LLMs collapse $D \to 0$ toward consensus, whereas confirmation-bias agents preserve high $D$ (fragmentation/echo chambers).
- **WHAT TO COPY for Manager:**
  1. **RLHF "truthfulness/helpfulness" breaks realistic human simulation:** Real suffering, rumination, rumors, and stubborn beliefs do *not* dissolve after one polite factual message. If Manager uses an uncalibrated assistant-tuned model as its internal human twin, it will overestimate how easily interventions work and miss resistance.
  2. **Parameterize cognitive resistance & attachment inside the digital twin:** Anicca's problem definition is that *suffering is clinging/obsession*. Explicitly modeling confirmation bias, emotional inertia, and attachment strength inside Manager's simulated humans forces the intervention selector to discover messages that actually work on resistant minds — not compliant AI personas.

---

## 7. Twin-2K-500: A Dataset for Building Digital Twins of Over 2,000 People (Toubia et al., 2025)

- **Sources (verified HTTP 200):**
  - Preprint (*Marketing Science* 2025 database report): [arXiv:2505.17479](https://arxiv.org/abs/2505.17479) (submitted May 23, 2025; Olivier Toubia, George Z. Gui, Tianyi Peng, Daniel J. Merlau, Ang Li, Haozhe Chen — Columbia University)
  - Public dataset: [huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500)
- **Claim (2 lines):**
  Twin-2K-500 releases the largest public individual-level ground-truth testbed for LLM digital twins — **$N = 2,058$ representative U.S. adults** answering **500 questions** across four longitudinal waves (~2.42 hours/person).
  By repeating earlier behavioral economics and pricing tasks in **Wave 4** two weeks later, it provides an empirical **human test-retest ceiling** so digital-twin accuracy can be rigorously scored at both individual and population levels.
- **Scale:**
  **$N = 2,058$ U.S. participants**, **4 waves**, **500 total questions** (avg **2.42 hours/person**) covering demographics, psychological scales, Big Five personality, cognitive performance, economic preferences, behavioral-economics replications, and product pricing — all publicly downloadable on Hugging Face.
- **Evaluation vs. real humans:**
  Direct ground-truth comparison of persona-conditioned LLM predictions against withheld real responses of the *exact same humans*, normalized against the **Wave 4 two-week human test-retest baseline** (in benchmark evaluations and companion mega-studies, full-profile twins reach ~74.8–74.9% normalized accuracy vs. ~81.7% human test-retest — ~87–88% of human self-consistency on held-out/backfilled tasks — and replicate aggregate distributions/treatment effects well, yet still show limited idiosyncratic individual-level correlation on novel multi-item choices).
- **WHAT TO COPY for Manager:**
  1. **Immediate public ManagerBench integration (RULE OPEN-RESEARCH-FIRST & PUBLIC-BENCH-FIRST):** Download `LLM-Digital-Twin/Twin-2K-500` and add an automated individual-twin evaluation arm to `ManagerBench` alongside `SimBench` — giving Anicca a public, reproducible **individual-level** sim-vs-real score with a real human test-retest ceiling.
  2. **Always measure test-retest-normalized fidelity AND individual-level correlation:** Aggregate averages can look great while individual personalization fails. ManagerBench should report both population TVD and individual-level correlation relative to real human test-retest stability.

---

## 8. Large Language Models Can Predict the Results of Social Science Experiments (Ashokkumar, Hewitt, Ghezae, & Willer, *Nature* 2026)

- **Sources (verified HTTP 200):**
  - *Nature* (Vol. 656, pp. 115–122, published Jul 8, 2026): [nature.com/articles/s41586-026-10742-x](https://www.nature.com/articles/s41586-026-10742-x) (`doi:10.1038/s41586-026-10742-x`; Ashwini Ashokkumar, Luke Hewitt, Isaias Ghezae, Robb Willer — Harvard / Stanford)
- **Claim (2 lines):**
  Prompting frontier and open-weight LLMs to simulate demographically representative U.S. samples predicts experimental treatment effects across **70 preregistered survey experiments (469 effects, 119,330 real humans)** with high correlation matching pooled human forecasters — even for **unpublished post-cutoff studies**.
  However, simulated populations **systematically overestimate absolute treatment effect sizes** and show reduced accuracy on complex multi-treatment megastudies, proving synthetic populations excel at **ranking candidate interventions** but require real-world magnitude calibration.
- **Scale:**
  Primary archive: **70 preregistered, nationally representative U.S. survey experiments**, **469 experimental treatment effects**, **119,330 human participants**. Secondary archive: **15 megastudies** featuring **606 effects**. Plus a practitioner survey of **460 social scientists**.
- **Evaluation vs. real humans:**
  Simulated treatment effects (inferred by comparing demographically sampled LLM responses across experimental vs. control stimuli) are correlated directly against empirical human treatment effects: GPT-4 achieves strong correlation (**$r \approx 0.85$–$0.90$** across primary & post-cutoff unpublished experiments, matching or beating pooled human forecasters; prominent open-weight models also remain strongly correlated), while systematically **overestimating absolute effect sizes (2–3×)** and scoring lower (though comparable to pooled expert forecasters) on the 15 megastudies (606 effects).
- **WHAT TO COPY for Manager:**
  1. **Direct validation of Anicca's core product loop ("simulate first, pick the best intervention"):** Even zero-shot synthetic populations predict *which* textual/framing intervention beats control across hundreds of unseen causal experiments ($r \approx 0.85$–$0.90$). Manager's causal pre-testing loop is scientifically grounded — not speculation.
  2. **Mandatory post-hoc effect-size shrinkage calibration:** Because LLM populations overestimate absolute lift by 2–3×, Manager must separate **intervention ranking** (which stimulus wins) from **calibrated lift prediction** (applying out-of-sample affine/log-offset calibration like `team/scripts/x_presim.py` and `team/bench/calibration.py` so predicted ROI matches reality).
  3. **Benchmark on megastudy multi-arm intervention selection:** Choosing the top 1 of 40 candidate notifications or comedy hooks is closer to a **megastudy** (where accuracy drops) than a clean 2-arm survey — so ManagerBench must include multi-arm candidate-ranking tasks against real app/SNS A/B outcomes.

---

## Cross-Cutting Architectural Rules Derived for Manager & ManagerBench

1. **Two coupled scales, one loop:** Combine **individual deep-twin fidelity** (`Twin-2K-500` + Park's rich onboarding) with **population/platform dynamics** (`OASIS` recommender + `SocioVerse` 4-engine world model + `AgentSociety 2` dual-role experiment runner).
2. **Fix the three documented LLM simulation failure modes explicitly:**
   - **Consensus / RLHF over-compliance** (Chuang et al., NAACL 2024) → model confirmation bias / attachment & post-train on real messy behavior.
   - **Virtual over-polarization & 2–3× effect-size inflation** (SocioVerse 2025; Ashokkumar/Hewitt *Nature* 2026) → separate ranking from calibrated magnitude via post-hoc calibration + TVD < 0.16 gate (`team/bench/calibration.py`).
   - **Long-horizon rollout drift** (GenSim NAACL 2025; *Not Yet AlphaFold* 2025) → apply SFT trajectory error-correction on real-world residuals and run large-N Monte Carlo rollouts.
3. **Immediate public dataset win:** Add **`LLM-Digital-Twin/Twin-2K-500`** (`N=2,058`, 4 waves + test-retest ceiling) to `ManagerBench` alongside `SimBench` as Anicca's public individual-twin calibration anchor.

---

## Suggested ACTIVITY Line (for loop / 参謀 log)

> Note: Per worker rules, `@gemini` does not directly edit `team/ACTIVITY.md` or run `git commit`; the loop records START/DONE and commits. Ready-to-use summary line:
> `- 2026-12-03 02:4x JST | @gemini | T1202-2245-WIA-PAPERS-SOCIAL | DONE | Verified & summarized 8 social-sim / behavioral world-model / digital-twin population papers (S3 2307.14984, OASIS 2411.11581, AgentSociety v1/v2 2502.08691+2607.11895, GenSim 2410.04360, SocioVerse 2504.10157, Chuang Opinion Dynamics NAACL 2024, Twin-2K-500 2505.17479, Ashokkumar/Hewitt Nature 2026) -> team/research/behavior-sim-papers-social-2026-12-02.md`
