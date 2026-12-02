# Beat Simile — Sim-vs-Real Calibration Metric & Confidence Layer (2026-12-02)

Task: `T1202-2310-BEAT-SIMILE-CALIB` · Owner: `@gemini` · Context: 成田さん t4779u (2026-12-02 23:10 JST) & `team/research/behavior-sim-landscape-2026-12-02.md`.
Every external number below is quoted from its linked primary source; no Anicca empirical metrics are invented here, and all unit-test fixtures in `team/bench/test_calibration.py` are explicitly labeled synthetic example data.

## 1. What Simile Actually Uses for Calibration (Primary Sources)

1. **Primary metric — Total Variation Distance (TVD):**
   $$\operatorname{TVD}(P, Q) = \frac{1}{2} \sum_{i=1}^{k} |P_i - Q_i| \in [0, 1]$$
   where $P$ is the simulated response distribution over $k$ discrete actions and $Q$ is the observed human distribution (`0` = exact match, `1` = disjoint). Source: Andrew Wesel, Sarah Chen, and Percy Liang, *"Building confidence in Simile"* ([simile.com/blog/confidence](https://www.simile.com/blog/confidence), indexed on [alphaXiv 2608.confidence](https://www.alphaxiv.org/abs/2608.confidence)).
   - Worked example from that post: Floridians tipping on DoorDash — simulated `93.4% / 6.6%` vs. observed `87.3% / 12.7%` → TVD ≈ `0.0615` (`0.06`).
2. **Decision-grade threshold:**
   - **TVD < 0.16** in [simile.com/blog/confidence](https://www.simile.com/blog/confidence), chosen by maximizing F1 (`0.856`) against ~2,750 internal ratings from 14 raters on whether two distributions lead to the same decision (Fleiss's kappa `0.75` over 410 multi-rated questions).
   - **TVD < 0.15** is also cited as Simile's North Star cutoff by CEO Joon Sung Park on the Sequoia podcast ([sequoiacap.com/podcast/simulating-humans-at-scale-similes-joon-sung-park](https://sequoiacap.com/podcast/simulating-humans-at-scale-similes-joon-sung-park)).
   - Industry analysis of this calibration layer as Simile's moat: [insightinnovationventures.substack.com/p/simile-just-priced-the-calibration](https://insightinnovationventures.substack.com/p/simile-just-priced-the-calibration); funding/scale context: [simile.com/blog/series-b](https://www.simile.com/blog/series-b).

| Method (quoted from [simile.com/blog/confidence](https://www.simile.com/blog/confidence)) | AUROC (TVD < 0.16) ↑ | RMSE ↓ | Pearson r ↑ |
|---|---:|---:|---:|
| 1. Regression on basic output/prompt features | 0.566 | 0.0992 | 0.122 |
| 2. Regression on general-purpose embedding (`text-embedding-3-large`) | 0.686 | 0.0843 | 0.446 |
| 3. Ridge regression probe on Simile hidden states (zero extra forward pass) | 0.730 | 0.0792 | 0.538 |
| 4. Continued fine-tuning (CFT) of Simile's `Qwen3.5-27B` with scalar RMSE head | 0.736 | 0.0776 | 0.565 |
| 5. Fine-tuning stock `Qwen3.5-27B` (ablation; worse than CFT) | — | 0.0790 | 0.538 |

   - Simile maps predicted TVD into four UI buckets (`High`, `Moderately High`, `Medium`, `Low`); in their reported validation, `High` confidence results meet TVD < 0.16 **95%** of the time vs. **38%** for `Low`.
4. **Connection to public benchmarks already in this repo:**
   - **SimBench** (Hu et al., ICLR 2026, [arxiv.org/html/2510.17516v4](https://arxiv.org/html/2510.17516v4)) already scores population simulation using TVD normalized against the uniform distribution: $100 \cdot (1 - \text{TVD} / \overline{\text{TVD}}_{\text{uniform}})$, implemented in `team/bench/public/simbench_cpu.py` and `team/bench/public/simbench_goat_eval.py`.
   - **Centaur / Psych-101** (Binz et al., *Nature* 2025, [nature.com/articles/s41586-025-09215-4](https://www.nature.com/articles/s41586-025-09215-4)) and its generative-fidelity critique ([arxiv.org/abs/2508.07887](https://arxiv.org/abs/2508.07887)) show that teacher-forced next-choice likelihood can look strong while open-loop simulated response distributions drift — making explicit distributional TVD (simulate-then-compare) mandatory for ManagerBench.

## 2. What We Implemented Now (`team/bench/calibration.py`)

We shipped a deterministic, offline, Python-3.12 stdlib-only calibration module (`team/bench/calibration.py`) plus unit tests (`team/bench/test_calibration.py`) and wired a one-paragraph how-to into `files/eval/managerbench/README.md`:

- **`total_variation_distance(simulated, real, *, require_same_support=False)`**: validates and normalizes discrete probability or count distributions (mappings or equal-length sequences; rejects booleans, negatives, NaN/Inf, empty or zero-sum inputs) and returns $\mathrm{TVD}(P, Q) = \frac{1}{2}\sum_i |P_i - Q_i| \in [0, 1]$.
- **`evidence_confidence(evidence_count, *, half_saturation=50.0)`**: transparent v0 confidence score by supporting human-evidence volume:
  $$c(n; n_0) = \frac{n}{n + n_0} \in [0, 1)$$
  Exact empirical-Bayes / Michaelis-Menten shrinkage interpretation ($n=0 \Rightarrow 0.0$, $n=n_0 \Rightarrow 0.5$, strictly increasing, never claiming `1.0` certainty from finite samples), mapped via `confidence_bucket()` to Simile's 4-tier labels (`High` $\ge 0.80$, `Moderately High` $\ge 0.60$, `Medium` $\ge 0.35$, `Low` $< 0.35$).
- **`sampling_tvd_upper_bound(num_options, evidence_count)`**: standard multinomial finite-sample upper bound $\mathbb{E}[\mathrm{TVD}(\hat{P}_n, P)] \le \frac{1}{2}\sqrt{(k-1)/n}$ so evaluators can immediately see when observed TVD is dominated by small-$n$ human sampling noise rather than model error.
- **`evaluate_item` / `evaluate_calibration` + CLI**: scores per-item TVD, `decision_grade` (`tvd < 0.16` default, configurable), evidence confidence, confidence bucket, sampling bound, and batch aggregates (`mean_tvd`, `median_tvd`, `max_tvd`, `decision_grade_rate`, `total_evidence_count`, `mean_confidence`, `bucket_counts`).

## 3. How Manager Beats Simile on Calibration (Next Stages)

1. **Close the loop from passive prediction to intervention calibration:** Simile's calibration checks $P(Y \mid X)$ for passive surveys/market decisions; Manager's core loop is stimulus $\to$ response intervention $P(Y \mid X, \mathrm{do}(A))$ (choosing the notification/comedy/intervention $A$ that shifts emotional state toward calm/equanimity). Applying the same TVD + evidence-confidence metric to **real post-intervention response distributions** (and randomized A/B arms) directly measures causal sim-vs-real gap, not just observational survey fit.
3. **Preserve strict evidence separation:** Never conflate synthetic unit-test fixtures (`example_data=True`), volume-based v0 confidence (`n/(n+n_0)`), and empirically cross-validated learned error predictors.

## 4. Open Gaps & Next Tasks

- `team/bench/calibration.py` is wired and unit-tested offline on synthetic example data only; no real ManagerBench / SimBenchPop / real-user intervention receipt has been piped through it yet.
- `NEXT-TASK`: Wire `team/bench/calibration.py` as an optional post-scorer on real `SimBenchPop` receipts (`team/bench/public/simbench_goat_eval.py`) and record the first real baseline TVD + `decision_grade_rate` (`TVD < 0.16`) receipt with provenance SHA-256.
