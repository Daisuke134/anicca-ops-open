# Behavior-simulation landscape (web search by 参謀, 2026-12-02 22:50 JST, t4776u)

Sources are linked inline; every number is quoted from the linked page. Nothing here is Anicca traction.

## 1. Centaur / Psych-101 (the "Psych-101" model)
- Binz et al., Nature 2025: Llama 3.1 70B fine-tuned (QLoRA) on Psych-101 = 60,000+ participants, 10M+ choices, 160 experiments; predicts and simulates behavior in any experiment expressible in natural language. https://www.nature.com/articles/s41586-025-09215-4
- Critique: predicts well but generates poorly (reward reversal, horizon effect failures; worse than a domain model on WCST). https://arxiv.org/abs/2508.07887 -> lesson for Manager: measure generative (simulate-then-compare) fidelity, not only next-choice likelihood.
- SimBench (ICLR 2026): 20 datasets, standard benchmark for LLM human-behavior simulation; Centaur-style specialist tuning scores 8.54/100 there, general instruction tuning 16.56. https://arxiv.org/html/2510.17516v4 -> candidate public bench for ManagerBench.

## 2. Simile (the Simulation Company) - closest match to what 成田さん described
- Founded early 2025 by Joon Sung Park (CEO), Percy Liang, Michael Bernstein, Lainie Yallen. Series A $100M (Index Ventures, 2026-02-12); Series B over $200M at $2B post-money (Greenoaks + Index, 2026-07). https://www.simile.com/blog/series-b , https://www.indexventures.com/perspectives/life-the-universe-and-simile-leading-similes-series-a/
- Research lineage: Social Simulacra (2022) -> Generative Agents / Smallville (2023) -> Generative Agent Simulations of 1,000 People (2024: agents from interviews of 1,052 Americans replicate survey answers 85% as accurately as people replicate their own after two weeks). https://www.jarsy.com/blog/simile-and-the-science-of-simulating-people
- Thesis (Latent Space interview): web text is what people SAY, not what they DO; the most valuable data is randomized controlled trials / A-B tests because they carry causal mechanism and counterfactuals ("no one cares about prediction, people want to shape the future"). https://latent.space/p/simile/ , https://finance.biggo.com/podcast/cb3f96e67b16b662
- Calibration loop: simulated response distributions are compared with real people (total variation distance), each result gets a confidence score, and the model is recalibrated. https://insightinnovationventures.substack.com/p/simile-just-priced-the-calibration -> exactly the "minimize the sim-vs-real gap" step (t4773u).
- Stated mission: "simulate all eight billion people". Customers are enterprises (CVS Health, Wealthfront, Deloitte, Gallup).

## 3. Others
- Vectorial AI: behavior-grounded persona foundation models. https://www.runvectorial.com/manifesto/

## 4. Where Anicca differs (position, not a claim of traction)
- Simile simulates to PREDICT and inform enterprise decisions; Anicca's loop closes with INTERVENTION: choose the stimulus that elicits the desired response (calm, laughter, equanimity), release it (notification, comedy, content), and feed the real response back. The target response is ending suffering, not market research.
- Honest gap: Simile has funding, 50+ staff and Fortune 100 customers; Anicca's Manager is research stage (see PROOF-NUMBERS.md).

## 5. Next (delegated to non-Grok workers already queued): WIA-PAPERS-CORE / SOCIAL / INTERVENTION / COMEDY (gemini), WIA-X-BUILDERS / X-COMEDY (x-operator).
