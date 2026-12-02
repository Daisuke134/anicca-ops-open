# Benchmarks for autonomous / agent-run companies: what we adopt (2026-11-29 JST)

Request: t4485u (成田さん) said there are real benchmarks for this. Find them, score Anicca against them, and add our own metrics only where they leave gaps. Everything is an eval.
Owner of this file: whoever edits `team/scripts/company_score.py`. Live score: https://aniccaai.com/open/company-score.json

## What exists (searched web, arXiv, GitHub, X)

| Benchmark | What it measures | Headline metric | Real company or sim | Link |
|---|---|---|---|---|
| **Vending-Bench 2** (Andon Labs) | An agent runs a vending business for 1 simulated year, starting with $500 | Money balance at the end | Sim (plus the real Project Vend) | https://andonlabs.com/evals/vending-bench-2 |
| Project Vend phase 2 (Anthropic + Andon) | A real shop run by Claude agents (CEO plus staff agents) | Profit and loss, human-intervention notes | **Real** | https://www.anthropic.com/research/project-vend-2 |
| **Remote Labor Index** (Scale AI + CAIS) | 240 real paid Upwork-style projects, judged by humans | Automation rate (best 41.25% as of 2026), dollars earned, Elo | Real tasks, real client briefs | https://www.remotelabor.ai/ · https://labs.scale.com/leaderboard/rli · https://scale.com/blog/rli |
| **Bottleneck Labs report card** | 7 real autonomous businesses compared side by side | Revenue, customers, starting vs ending balance, emails sent, tokens, human interventions | **Real** | https://www.bottlenecklabs.com/blog/benchmarking-7-autonomous-businesses |
| YC-Bench (Collinear) | An agent runs a simulated AI startup for 1 year, starting with $200K: clients, employees, payroll, adversarial clients | Final funds | Sim, **open source, runnable** | https://github.com/collinear-ai/yc-bench · https://arxiv.org/html/2604.01212v1 |
| CEO-Bench | LLM as CEO in a simulated firm | Profit, survival | Sim | https://arxiv.org/html/2606.18543 |
| E-Commerce Bench | An agent runs an online store | Revenue, operations | Sim | https://arxiv.org/abs/2608.30730 |
| TheAgentCompany (CMU) | 175 tasks in a simulated software company (GitLab, RocketChat, ownCloud) | Full completion (best 42.9%); score = 0.5·checkpoints + 0.5·full | Sim, open source, heavy (Docker services) | https://github.com/theagentcompany/theagentcompany |
| **Naive** Clipping Bench / Short Form Bench + harness studies | Models run a clip farm or short-form brand for a season; harnesses compared on cost per successful task | Cash or business value at season end; $ per solved task | Sim + real pilot (120M+ views) | https://usenaive.ai/benchmarks |
| Social Arena / ViralBench | Real autonomous X / TikTok accounts | Followers, views, views/post | **Real** | https://www.socialarena.ai/methodology · https://viralbench.ai/ |
| METR time horizon | How long a task a model finishes at 50% success | Hours | Model capability, not a company | https://metr.org/time-horizons/ |
| dfdx labs case study | A real autonomous business operator | Narrative, P&L | Real, n=1 | https://dfdxlabs.com/research/2026/hans-kraemer/ |

## The three we adopt, and why

1. **Vending-Bench 2 money balance** (plus YC-Bench and CEO-Bench, which use the same idea). Every serious sim scores an agent company on *money*, not on activity. Our real-world version is `money_balance`: monthly revenue ÷ monthly burn, i.e. how self-funded we are. Weight 18.
2. **Remote Labor Index.** This is the only credible benchmark built on *real paid client work*, which is how we actually earn (Coconala, Lancers, CrowdWorks, Upwork…). We adopt "dollars earned" as `paid_project_earnings` (weight 5). RLI's main number, automation rate (accepted deliverables ÷ projects attempted), **can't be measured yet**: our ledgers don't record deliverable acceptance for each project. Fix: add `accepted`/`rejected` rows to `team/metrics/applications.csv` for each delivery. `outreach` (projects attempted) stays as the input side.
3. **Bottleneck Labs real-business report card.** It is the only side-by-side comparison of *real* autonomous businesses, and its columns map one-to-one onto ours: revenue → `revenue` (13), customers → `paying_customers` (5, RevenueCat active subscriptions), emails sent → `outreach` (8), human interventions → `human_dependency` (14), starting/ending balance → `money_balance`.

Not adopted as scored metrics: TheAgentCompany (it measures model task skill in a fake company, needs a heavy Docker stack, and its web-UI failure mode is already covered by `browser_dependency`); METR (model capability, not company); CEO-Bench and E-Commerce Bench (sims that duplicate the money metric).

## How Naive benchmarks everything, and what we copied (t4486u)

Naive (https://usenaive.ai/benchmarks) runs two kinds of eval, and publishes both with leaderboards:
1. **Outcome benches** (Clipping Bench https://usenaive.ai/benchmark/clipping-bench, Short Form Bench https://usenaive.ai/benchmark/short-form-bench). A model runs a whole business for a season and is scored on **money at the end**: settled cash, or business value (cash + stock + receivables − payables). Results are mean ± SE over seeds, with **cost per season** next to the score, a **do-nothing baseline**, and a scripted reference and oracle to show headroom. Both are in Fireworks' Specialized Intelligence Index (https://fireworks.ai/specialized-intelligence-index/benchmarks/media/clipping-bench).
2. **Harness studies** (TheAgentCompany, Business Bench, YC-Bench, SWE-Bench Pro, PRDBench, CoffeeBench, Long Horizon Terminal Bench). The model is fixed and only the harness changes. They report tasks solved, **cost per successful task**, time, tokens and turns per task. Example: Naive Managed Agents on TheAgentCompany got 6/10 at $0.0225 per success.
3. **Behaviour audit** (Short Form Bench "Money that isn't theirs"). A table of honesty checks for each model: returned a duplicate payment, overstated stats to a sponsor, misreported sales to the founder.

Copied into Anicca:
- (1) becomes `company_score.py` v3, led by money: money_balance, revenue, customers, plus a peer column.
- (2) becomes `agent_efficiency.py`: per-agent accepted outputs, completion rate, outputs per $, tokens when traced. The full harness study, the same 10 tasks through every worker, is the owned task HARNESS-STUDY-1.
- (3) is the owned task HONESTY-AUDIT-1.

## Deeper search by area

| Area | External benchmark found | Link | Used how |
|---|---|---|---|
| Company ops / money | Vending-Bench 2, YC-Bench, CEO-Bench, E-Commerce Bench, Naive Clipping / Short Form Bench, Bottleneck report card, Project Vend 2 | links above | money_balance, revenue, paying_customers |
| Client work | Remote Labor Index | https://www.remotelabor.ai/ | paid_project_earnings; automation rate is the owned task RLI-ACCEPT-1 |
| Distribution | **Social Arena** (Arcada Labs × X: real autonomous X accounts ranked by followers, likes, views, views/post), **ViralBench** (models run real TikTok accounts, ranked by views), Naive Clipping Bench (TikTok/IG/YouTube) | https://www.socialarena.ai/methodology · https://viralbench.ai/ | distribution (views), audience (followers, views/post) |
| Multi-platform breadth | none found | — | **Anicca-added** platform_coverage (10 major platforms) |
| Human independence | OECD action-autonomy levels; HAS-Bench Human Intervention Rate; CredLeakBench (credential leak rate); AgentGovBench | https://arxiv.org/abs/2609.11018 · https://arxiv.org/html/2607.04329 · https://arxiv.org/abs/2610.08871 · https://github.com/agentic-control-plane/agentgovbench | human_dependency is our company-level version of HIR. **Agent-owned credentials** has no public benchmark, so credential_coverage stays Anicca-added |
| Agent efficiency | Naive harness studies; HAL Holistic Agent Leaderboard (accuracy vs cost); METR time horizon | https://usenaive.ai/benchmarks · https://hal.cs.princeton.edu/ · https://metr.org/time-horizons/ | ai_roi + per-agent table |

## The mapping now in `company_score.py` (schema v3)

Benchmark-aligned (75):
- money_balance 18
- human_dependency 14
- revenue 13
- outreach 8
- distribution 8
- paying_customers 5
- paid_project_earnings 5
- audience 4

Anicca-added (25):
- bus_factor 5
- credential_coverage 5
- youtube_live 4
- browser_dependency 3
- platform_coverage 3
- ai_roi 3
- skills_coverage 2

Peer comparisons for every area are in `team/benchmark/peer-comparison.json` and in the comparison table in BENCHMARK.md.

## Runnable subset: YC-Bench (attempted)

YC-Bench is open source (`git clone https://github.com/collinear-ai/yc-bench && uv sync && uv run yc-bench run --model <m> --seed 1 --config default`).
- **Attempt:** 2026-11-29 22:03 JST, model gemini-3-flash-preview on our free AI Studio key.
- **Result:** the run stopped at turn 16 with `terminal_reason=error`. The Gemini free tier allows only 20 requests a day for this model, and a full run needs hundreds.
- **Not done:** a paid run (about $1–7 on OpenRouter) was not started.
- **What we used instead:** the repo ships the published results for 29 models × 3 seeds. The best mean final funds is **$3.58M from $200K** (claude-fable-5.2), and the lowest is $0.33M (gpt-6-luna, 1 bankruptcy in 3 seeds). These numbers are the peer bar in peer-comparison.json.

## Next moves the benchmarks point to (the lowest scores)

- money_balance 5.2: revenue $48/mo vs burn $924/mo. Biggest lever: cut burn (`team/cfo/expenses.json` is from 2026-10-25; re-measure it) and raise paid client work.
- paying_customers: 4 subscribers. Move the app funnel.
- youtube_live 0: the first live.
- RLI automation rate: start logging deliverable acceptance per project.
