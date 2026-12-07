# Manager pre-simulation for every repo's outputs: plan (shadow-only first)

Author: sim agent, 2026-12-08 00:3x JST. Request: owner 0:26 via main. Status: PLAN, nothing below is shipped unless marked WIRED.

## Principle
One scorer, `score(surface, text, context) -> predicted outcome + rank`, backed by the Manager (Stage3 adapter). Every output is scored before release and the score is logged next to the later real outcome (eval loop in team/runbooks/EVAL-DRIVEN-PRODUCTS.md, steps 1-6). Shadow-only: the score is logged and shown, it never blocks a release, until the gate below passes.

## Gate (proposed, pre-registered before the first live run)
- Data: the 122 winner posts, scored blind (text only, outcome hidden), plus every new post scored before posting.
- Metric: Spearman rank correlation between predicted and real 24h outcome.
- Shadow phase: no pass/fail anywhere. Gate opens only when rho > 0 with the 95% bootstrap interval above 0 on the 122, and it also beats the current x_presim baseline. Until then every report prints rho and n, including when negative.
- Humor surfaces (jokes, Oogiri-style copy) are excluded from any future gate until the Oogiri score is fixed.

## Known weak spots, stated plainly
- Manager v1 ranks last on Oogiri: 1.92/10 (GPT 5.17). Verified in team/benchmarks/leaderboard/comedybench.json (source docs/briefs/managerbench-status-2026-11-17.md).
- Gate rank correlation about -0.2: reported by the owner, NOT found in the repo. A negative rho means the scorer would rank worse than chance, so it must stay shadow-only.
- BST 73.0% and T2K +8.9pt, and the "Stage3 adapter" name: reported by the owner, not found in the repo. The Manager v3 card (Qwen3-8B QLoRA, dev Spearman 0.66 on 93 dev posts, release_eligible false) is the nearest recorded adapter; that split is development data, not a holdout.

## What is WIRED today (verified in code or files)
| Where | State |
|---|---|
| anicca app push + Daily Home words | WIRED to the Manager generator (models/manager/product, deepseek flash, not the adapter). Candidates are drawn by logged probability. Text quality gate merged (#9667), NOT deployed. No external pre-score of the final text. |
| anicca-ops X posts | x_presim.py (heuristic + codex persona panel) is the pre-score. Holdout-1207, n=20: shrunk MAE 219 vs null 277 (team/metrics/PRESIM-FORWARD-1207.md). The Manager adapter is not in this path. |
| Impression predictor (Manager v2/v3) | Trained and logged in team/bench/LEADERBOARD.md, not called by any posting or release step. |
| sim-product skeleton (team/product/sim-product) | Stage docs plus a comedy mode; skeleton only. |
| Listings, articles, IG, LinkedIn | Eval loop names a persona panel; manual, no Manager call. |
| Life Manager, Cherie | Not wired. Cherie also blocked by the GitHub billing lock (#1515). |

## Integration order and owner
1. Common interface and log schema (surface, id, text hash, prediction, model version, time, later outcome) in anicca-ops. Owner: fo, with the sim agent writing the scorer wrapper.
2. X posts (@diceai0, @selawmqt): add the Manager scorer beside x_presim in shadow; run the blind 122 and publish rho and n. Owner: fo (X data), sim agent (scorer). Needs the 122-post file location.
3. Anicca app messages: score every generated candidate and the chosen text in the Manager service, log only. Owner: sim agent (code), key holder (deploy, #1509).
4. Store listings and paywall copy: score variants before each submission. Owner: sim agent with the ASC owner.
5. Articles, Instagram, LinkedIn. Owner: marketing agent.
6. Life Manager, then Cherie. Owner: their repo owners; Cherie after #1515.

## Open items that block step 2 and 3
- Where the Stage3 adapter weights are served, and how to call it.
- The file of the 122 winner posts.
- Deploy rights for the Manager service.

## Closed loop per surface (added 00:3x, owner 0:35 instruction)
1. Generate K candidates (writing, comedy, interventions, notifications, in-app chat replies).
2. Score every candidate with the Manager. Log all K with a shared cand_set id (`presim_shadow.py log --cand-set ... --chosen 0|1`).
3. Send the top candidate. In shadow phase the real send still follows today's rule; the Manager pick is logged as chosen=1 next to what actually shipped, so we can later compare the two. Selection does not override anything until the gate opens.
4. Log the real response by the same id (`outcome`): impressions/likes/replies for X, open/tap for push, reply/continue for in-app chat, install/trial for listings (ties to #1517 stimulus IDs).
5. Gap tracking: `presim_shadow.py gap --surface S` prints median |ln((actual+1)/(pred+1))| for chosen candidates, per surface. Weekly calibration per EVAL-DRIVEN-PRODUCTS.md. A surface is promoted only when its gap beats the null baseline and the 122-post rho gate is open; a surface with 3 losses in a row is stopped.
6. Humor surfaces stay shadow-only regardless, until the Oogiri score is fixed.
7. Privacy: onboarding/daily-question answers and any user-private text are never logged (only the text hash and numbers; app chat replies log hash only).

## Evaluation / simulation / synthetic-population / twin stack: follow-the-winners work
Owner: research agent. Build a sourced table of what Aaru and other leaders publish (method, benchmark, numbers) and map each element to our stack (SimBench, Twin-2K, BST, 122 winners). Not started; no claim about Aaru or others is made here until sources are read.

## Status of step 2
Blind 122 set received (winners_blind_2026-12-07.json). Pre-registration and GPU runner: files/eval/presim-stage3/. Waiting for a GPU run by the training agent. Stage3 was measured only on choice tasks (BST, Twin-2K), so this is an out-of-domain probe.
