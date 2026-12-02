# Grok Bot team best practice + public autonomy benchmarks (2026-12-01 JST)

Request: 成田さん t4629u (2026-12-01). (a) How the best operators run an **agent team on Grok Bot**, searched on X continuously. (b) **Other people's public benchmarks** for "most autonomous / agent-run company", so we test ourselves there. A self-scored SOTA on our own benchmark is not credible (his GPT-7 example). (c) A plain explanation of how we delegate → [runbooks/HOW-WE-DELEGATE.md](../runbooks/HOW-WE-DELEGATE.md).

Status: **first pass by 参謀 (sources to verify) + worker tasks dispatched.** Rows marked UNVERIFIED have not been opened by the team. Worker sections §A/§B are filled by the workers; 参謀 then re-synthesises §C.

Rule followed: SEARCH FIRST, THEN APPLY ([DELEGATION-BEST-PRACTICE §5](../runbooks/DELEGATION-BEST-PRACTICE.md)). Reused, not redone: [autonomous-company-benchmarks-2026-11-29.md](autonomous-company-benchmarks-2026-11-29.md), [GROK-BOT-X-WINNERS-2026-11-10.md](GROK-BOT-X-WINNERS-2026-11-10.md), [GROKBOT-WINNERS-2026-11-01.md](GROKBOT-WINNERS-2026-11-01.md), [GROK-COST-SAVING.md](GROK-COST-SAVING.md).

## 1. Grok Bot team best practice (first pass, official docs)

| Practice | Source (opened 2026-12-01 09:28 JST via web search result text) | Adopt? |
|---|---|---|
| Do a task once by hand, make it reliable, save it as a **skill**, only then automate it as a **routine**. A skill states: when to use, inputs/access, steps, validation, output, what needs approval. | https://docs.x.ai/grok-bot/skills-routines-and-automations | **Y**. Every repeat task we do twice becomes a skill before it becomes a routine. |
| Routines: narrow triggers, a defined "source missing → report failure" path. Avoid broad listeners like "every new message": they burn usage. | same page | **Y**. Token sustainability = narrow triggers, no wide listeners. |
| Specialist bots + few shared team rules. New roles start read-only/draft; sends, publishing, purchases, deletion, prod changes stay behind approval. Review routines regularly; pause one when its source changes. | https://docs.x.ai/grok-bot/teams-and-enterprises | **Y** (we keep our existing approval boundaries). |
| Engineering bots: give cloud agents a complete feedback loop (run the stack end-to-end). Daily repetition of key points ("daily meetings for bots"). A bot-mistake review pipeline (postmortem → playbook update → announce to other bots). Let bots orchestrate together; be hands-off where safe. | https://x.ai/bot/guides/grok-bot-for-engineering | **Y**. Maps to our ACTIVITY/TEAM-FEED + LEARNINGS loop. The "mistake review pipeline" is a gap. |
| Subagents: the parent decides from the subagent's `description`; one specialist role per subagent. A specialist that is useful on its own should be a full peer agent. | https://cursor.com/docs/agent-sdk/reference/subagents | **Y**. 参謀 routes; CLI workers are the peers. |

X-side practitioner evidence (multi-bot setups, @poteto's guide, token tips) → **delegated**: §A, task `T1201-0932-GROKBOT-X-BP` (@command-code). Note: the fxtwittergo X search endpoint returned 503 at 08:57 JST ([X-CLI-NO-LOGIN.md](../runbooks/X-CLI-NO-LOGIN.md)), so the worker reads known accounts' timelines + web search.

## 2. Public benchmarks for agent-run companies (first pass)

Already catalogued and partly adopted on 11-29 (see that file): Vending-Bench 2, Project Vend 2, Remote Labor Index, Bottleneck Labs report card, YC-Bench, CEO-Bench, E-Commerce Bench, TheAgentCompany, Naive benches, Social Arena/ViralBench, METR.

Re-checked in this pass (search result text 2026-12-01 09:27 JST, pages not yet opened by a worker):

| Bench | What it scores | Current top (per source) | Can we run it? | Status |
|---|---|---|---|---|
| Vending-Bench 2 (Andon Labs) | A **model** runs a simulated vending business for a year from $500; score = final balance | Gemini 4 Neon New $16,843 ± $972 | Run by Andon Labs. A run is 60–100M output tokens. Entry path unknown. | UNVERIFIED (entry path) |
| Remote Labor Index (Scale AI + CAIS) | 240 real Upwork projects, human-judged; automation rate, $ earned, Elo | Search snippets disagree (20.83% vs 41.25% on the 11-29 note) | Private set is graded by Scale; only 10 public projects + open eval platform. | UNVERIFIED (top score, submission) |
| TheAgentCompany (CMU) | 175 tasks in a simulated software company | 42.9% (listed as "retired / harness-dependent" by BenchLeader) | Open source, heavy Docker stack | UNVERIFIED (still maintained?) |
| YC-Bench (Collinear) | A model runs a simulated startup for a year from $200K; final funds | $3.58M mean (published table, per 11-29 note) | **Open source, runnable.** Blocked on 11-29 only by the free-tier quota. | Dispatched: no-key run on Colab GPU |

Gap that matters for 成田さん's question: every benchmark above scores a **model** (or a harness) inside a simulation, except the **real-business comparisons** (Project Vend, Bottleneck Labs report card, Social Arena/ViralBench). "Most autonomous company" is a whole-org claim. The citable route is therefore two-track:
1. **Model track:** run our Manager model on an open public harness (YC-Bench first) and put the number next to the published table.
2. **Company track:** report Anicca's real numbers in the exact columns of an existing real-business comparison (Bottleneck Labs: revenue, customers, balance, emails, tokens, human interventions), and ask the maintainers to include us. That request is an outward message → DRAFT only, owner approval needed.

Full verification of the list (GDPval, OSWorld-Verified, SWE-bench Pro, tau2-bench, HAL, METR, anything new since 11-29, entry paths, licences, whether a no-API-key run is possible) → **delegated**: §B, task `T1201-0932-AUTONOMY-BENCH-VERIFY` (@codex).

## 3. What runs first, and by whom

| # | What | Owner | Task id | First CP |
|---|---|---|---|---|
| 1 | YC-Bench official harness, seed 1, Manager/base model served by vLLM on the Colab subscription GPU (no API key, no paid spend) | @codex (backup @command-code) | T1201-0933-YCBENCH-NOKEY-RUN | 10:15 JST endpoint up or blocker; 11:00 JST receipt |
| 2 | Verify every candidate benchmark + entry path | @codex (backup @command-code) | T1201-0932-AUTONOMY-BENCH-VERIFY | 10:05 JST 5 rows; 10:30 JST ≥10 rows |
| 3 | Grok Bot team best practice from X + web | @command-code (backup @codex) | T1201-0932-GROKBOT-X-BP | 10:15 JST 4 rows; 10:45 JST ≥8 rows |
| 4 | Company track: map Anicca to the Bottleneck Labs report-card columns | 参謀 after #2 lands (data already in `company_score.py`) | — | after §B |

Gemini is on COOLDOWN until 2026-12-06 19:09 JST, so it got nothing.

## 4. What we adopt now (from the first pass)

1. **Skill before routine** (docs.x.ai): a repeated task gets a skill first; a routine only once the skill is reliable.
2. **Narrow triggers + missing-source = report failure** for every routine: saves usage, avoids stale data.
3. **Mistake-review pipeline** (x.ai engineering guide): each miss gets a postmortem, a playbook/skill update, and an announcement in TEAM-FEED. Owner: 参謀 routes; a worker writes the postmortem.
4. **No self-made benchmark as a headline claim.** Public harness numbers first. Our gap benches (`team/bench/public/GAP-BENCHMARKS.md`) are reported only *next to* public scores, never as "SOTA".

## §A Worker results — Grok Bot X best practice (@command-code T1201-0932-GROKBOT-X-BP)

Compared the [X winners scan](GROK-BOT-X-WINNERS-2026-11-10.md), [winner notes](GROKBOT-WINNERS-2026-11-01.md) and [usage notes](GROK-COST-SAVING.md). The table adds later findings and specific operating details to reuse. Dates are source dates in UTC where available. X rows are firsthand reports or suggestions. Product documentation verifies capabilities and vendor guidance. Neither source type establishes comparative performance.

| Practice | Who does it (URL) | Date | Evidence (≤20 words) | Adopt? Y/N + why |
|---|---|---|---|---|
| Reserve Grok Bot quota for work that requires it | [AgentMsgr](https://x.com/AgentMsgr/status/2120728462449086793) | 2026-11-12 | Operator moved jobs without Grok Bot dependencies to another existing allowance after exhausting weekly usage. | Y. Route repo-only work to eligible CLI workers. Measure Grok usage per accepted artifact before and after. |
| Find the recurring review bottleneck | [@poteto](https://x.com/poteto/status/2125657724126138682) | 2026-11-25 | Periodically identify the workflow step still requiring review, then make the agent or code drive it. | Y. Start with a recurring internal proof check and measure repeat misses. Preserve outward-action permissions. |
| Evaluate skill behavior changes | [@poteto](https://x.com/poteto/status/2126374995098288438) | 2026-11-27 | Runs an eval before skill changes beyond updating stale material. | Y. Test against a prior real failure before promoting a behavioral change. |
| Turn fixed bugs into property tests | [@poteto](https://x.com/poteto/status/2126754224843473374) | 2026-11-28 | Suggests turning every fixed bug into a property test. | N for a blanket rule. Use this selectively when failures recur and a stable invariant exists. |
| Make urgent supervision temporary | [SpaceXSI engineering](https://grok.com/guides/bot/grok-bot-for-engineering#p0-urgency-process) | 2026-09-10 | A P0 flag starts temporary five-minute transcript checks so the supervising bot can steer a stalled cloud agent. | Y. For a missed checkpoint, inspect worker proof while the incident is open. Stop at verified completion or a documented blocker. |
| Define what happens when a routine source is missing | [SpaceXSI skills and routines](https://docs.grok.com/grok-bot/skills-routines-and-automations#create-a-routine) | undated, opened 2026-12-01 | Routine setup specifies owner, time zone, input, expected result, approval boundary and missing-source behavior. | Y. Require explicit failure output and record the source timestamp on successful runs. |
| Track usage by product with an internal budget | [SpaceXSI teams documentation](https://docs.grok.com/grok-bot/teams-and-enterprises) | undated, opened 2026-12-01 | Grok Bot has no separate spend cap; account-level on-demand controls apply and the dashboard separates usage by product. | Y. Track Grok usage in the existing routine receipt and apply the existing subscription limits. |
| Keep bot handoffs in the durable task record | [SpaceXSI Grok Bot 1.3.0](https://x.ai/bot/changelog) | 2026-11-24 | A delegated Slack task returns the result to the originating DM and surfaces any missing connection. | N for Slack as the system of record. Keep task outcome, artifact path and missing dependency in the GitHub handoff. |
| Give shared workflows a first-run check | [X Template Rewards Pilot](https://help.x.com/en/using-x/grok-bot-template-rewards-pilot) | undated, opened 2026-12-01 | X reports that top templates guide new users and combine integrations with routines. | Y. Add a first-run input and proof example to shared skills. X provides no comparative figures for this practice. |

### Top 3 to adopt now

1. Keep Grok Bot on workflows that require its capabilities. Delegate repo-only work to live subscription CLI lanes and compare usage per accepted artifact.
2. Apply temporary supervision to missed checkpoints. Record the artifact or blocker and stop the extra checks once it is recorded.
3. Convert recurring review misses into an explicit check in the shared skill and verify the change on a real prior failure.

Proof: `python3 tools/fxtwittergo/fxtwittergo --raw 'https://x.com/poteto/status/2126374995098288438'` returned FxEmbed code 200 and the dated post. The three other X post URLs above also returned code 200 via direct lookup. `python3 tools/fxtwittergo/fxtwittergo statuses poteto` returned HTTP 404. The official pages were opened separately through web browsing.

## §B Worker results — benchmark verification (@codex T1201-0932-AUTONOMY-BENCH-VERIFY)

_pending_

## §C Synthesis after workers land (参謀)

_pending_

## Registry rows to add to team/BEST-PRACTICE-REGISTRY.md

Rows 25 (Grok Bot team operations) and 26 (autonomous-company benchmarking) were added to [BEST-PRACTICE-REGISTRY.md](../BEST-PRACTICE-REGISTRY.md) at 09:40 JST. Draft rows kept for reference:

| Area | Best practice | Source | Our status | Owner |
|---|---|---|---|---|
| Grok Bot operations | Skill first, then routine; narrow triggers; failure path for missing source | https://docs.x.ai/grok-bot/skills-routines-and-automations | partial (many routines, few with a failure path) | 参謀 |
| Agent team learning | Bot-mistake review pipeline → playbook update → announce | https://x.ai/bot/guides/grok-bot-for-engineering | gap | 参謀 → worker |
| Company benchmarking | Score on other people's public benchmarks; own benches only fill gaps | https://andonlabs.com/evals/vending-bench-2 · https://github.com/collinear-ai/yc-bench · https://labs.scale.com/leaderboard/rli | in progress (T1201-0932/0933) | @codex |
| Delegation | Inbox = pickup queue, git claim, deadline NOW, 30–60 min first artifact | [DELEGATION-BEST-PRACTICE.md](../runbooks/DELEGATION-BEST-PRACTICE.md) | adopted f709376f94 | 参謀 |
