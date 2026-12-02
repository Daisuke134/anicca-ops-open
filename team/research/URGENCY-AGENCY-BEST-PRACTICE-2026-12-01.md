# Urgency, agency, and iteration speed — search first, then apply

Date: 2026-12-01 ~09:45 JST (Asia/Tokyo). Owner: 参謀 (GB-100, 成田さん t4631u / t4635u). This memo is the rationale for RULE HIGH-AGENCY / HIGH-URGENCY / ITERATION-SPEED. It does not invent a culture. Every applied line cites a source that returned HTTP 200 on 2026-12-01 (Python urllib).

Request: the team lacks urgency; we do not truly believe we can build a trillion-dollar company, get into YC, and end suffering. Write the highest speed, quantity, quality, agency, urgency and iteration speed into everyone's rules. Every agent uses the same tools, skills, best practices, books and MD files, and we keep updating until we *are* the best practice.

## 1. What winners already say (sources)

### 1.1 SpaceX / Elon Musk — "The Algorithm" and cycle time

Primary-enough engineering account: Tim Berry (former SpaceX, Falcon 9/Heavy upper-stage production), reported in Aviation Week, 2024-08-23, https://aviationweek.com/space/commercial-space/algorithm-spacexs-five-step-process-better-engineering

The five steps, **in this order**, then repeat:

1. Make the requirements less dumb (challenge them; "your requirements are definitely dumb").
2. Delete the part or the process step.
3. Simplify or optimize.
4. Accelerate cycle time ("find even more ways to go faster").
5. Automate — last, because automating a step that should not exist is the common failure.

Supporting write-up of the same algorithm as published from Walter Isaacson, *Elon Musk* (2023): https://www.elonmuskbook.org/the-book-of-elon-musk-free-online-version/the-algorithm (HTTP 200; a third-party excerpt of the book — we use it as a pointer, not as a substitute for the book). Deletion test from that account, which we adopt as a check: if you never have to put something back, you are not deleting enough.

Adaptation for us: accelerate is step 4, not step 1. Deadline NOW does not mean skip questioning the requirement or shipping waste faster. Automate a loop only after the work is necessary and small. We already had SEARCH FIRST and DEADLINE-NOW; this adds the order and the "never satisfied, rinse and repeat" loop.

### 1.2 YC / Paul Graham — resourcefulness, growth, unscalable push, a startup that stays a startup

- Paul Graham, "Startup = Growth", September 2012, https://www.paulgraham.com/growth.html — a startup is a company designed to grow fast; weekly growth is the compass (good band 5–7%/week, exceptional 10%). Already applied in `team/research/GROWTH-MOMENTUM-1T-2026-12-01.md`.
- Paul Graham, "Do Things that Don't Scale", July 2013, https://www.paulgraham.com/ds.html — startups take off because founders make them take off; do the unscalable work (manual recruitment, "Collison installation") rather than waiting. Compounding makes the small absolute numbers matter.
- Y Combinator, "Founding Principles", https://www.ycombinator.com/principles/ — "YC has to be fast, cheap, informal, and focused on essentials. If something seems like the sort of bullshit a big company would engage in, it's probably a mistake." YC itself "must remain" a startup.

Adaptation: hapless pace (later start clocks, waiting for a human, inventing process instead of doing the thing) is a rule violation, not a style. We believe we can be a YC company and a $1T company *in service of ending suffering* (MISSION.md: money is not the purpose; it is the result). Acting as if that is true means starting now, doing unscalable work, and measuring weekly growth — not writing a later deadline.

### 1.3 Amazon — Bias for Action, two-way doors, high-velocity decisions

- Amazon Leadership Principles, "Bias for Action" and "Think Big": https://www.aboutamazon.com/about-us/leadership-principles — "Speed matters in business. Many decisions and actions are reversible and do not need extensive study. We value calculated risk taking." Think Big: thinking small is a self-fulfilling prophecy.
- Jeff Bezos, 2015 Letter to Shareholders, https://s2.q4cdn.com/299287126/files/doc_financials/annual/2015-Letter-to-Shareholders.PDF — Type 1 (one-way door) decisions are consequential and slow; Type 2 (two-way doors) "can and should be made quickly by high judgment individuals or small groups." Using the Type 1 process on Type 2 decisions produces slowness and risk aversion.
- Jeff Bezos, 2016 Letter to Shareholders, https://www.aboutamazon.com/news/company-news/2016-letter-to-shareholders — high-velocity decision making: most decisions at ~70% of the information you wish you had; if you wait for 90% you are probably being slow; be good at correcting; use "disagree and commit"; escalate real misalignment instead of waiting for exhaustion. "Speed matters in business — plus a high-velocity decision making environment is more fun too."

Adaptation: almost all inbox work is a two-way door (a commit can be reverted; a draft can be rewritten). Agents decide at the 70% mark, write `Ruling: … — why`, and correct in the next loop. Irreversible steps (payments, public posts, legal filings) stay Type 1 and already go through existing gates (post_gate, outward-handoff). We do not invent a new approval board.

### 1.4 Stripe, Linear, Cursor — urgency with short, reversible loops

- Stripe CTO David Singleton, operating principle "move with urgency and focus"; continuous deploy of the API ~20 times per business day, supported by automated tests and rollouts (interview): https://moderncto.io/david-singleton/ (secondary; named interview). Speed is how they serve users; safety comes from the loop, not from slowing down.
- Linear Method, https://linear.app/method/introduction — "Create momentum – don't sprint." Cadence over heroics; short cycles; a manageable backlog (important items resurface). We already rejected a far-future backlog as a *start* delay (GB-89); we keep a pull-list, we do not "sprint to exhaustion."
- Linear, "Code review at Linear", https://linear.app/data/code-review — build for fast feedback and reversibility: fast CI, frequent deploys, small PRs, easy rollback, feature flags, "use working code to inform decisions."
- Cursor product culture (public talk, "How Cursor builds products"): engineers own a change end-to-end; "speed is an essential part of our culture"; internal dogfood so something built today can ship internally tomorrow; bias to action over discussion. Video: https://www.youtube.com/watch?v=IfjM4Gy1OLA (secondary).

Adaptation: first artifact in 30–60 minutes is already the Factory/Devin check-in from DELEGATION-BEST-PRACTICE.md. Quality and quantity travel with speed through small reversible diffs, not through a slower "quality phase." Subscription health is the constraint that prevents a "sprint that kills the engine" (Linear: momentum, not a death march; 成田さん t4629u/t4631u: do not die out).

### 1.5 How winning agent teams share one standard

- AGENTS.md (open format, now under the Agentic AI Foundation / Linux Foundation): https://agents.md/ — one predictable file of instructions every coding agent reads; treat it as living documentation; closest file wins; the whole team updates it.
- Cursor skills: portable, version-controlled skill packs in-repo, https://cursor.com/docs/skills
- Multi-tool repos: one source of truth for skills and rules, thin bridges, no duplicate slightly-different copies, https://presets.dev/learn/teams/multi-tool-repos and https://developers.redhat.com/articles/2026/07/27/standardize-project-context-agentsmd-and-agent-skills
- GitLab handbook-first (already cited in BEST-PRACTICE-REGISTRY.md): one written source of truth, changed by merge, https://handbook.gitlab.com/handbook/about/handbook-usage/

Adaptation: we already have `team/RULES.md`, `team/skills/`, `team/COMMON-TOOLKIT.md`, and `team/BEST-PRACTICE-REGISTRY.md`. What was missing was **one index** every loop reads first, so agents do not each pick a different subset. That index is `team/TEAM-STANDARD.md`. The common preamble in `team/scripts/agent_loop.py` (`RULES`) now tells every CLI loop to read it first. Updates are proposed in the same commit, with sources, so the whole team moves together. We did not add a second parallel AGENTS.md at repo root in this change (the handbook already lives under `team/`); TEAM-STANDARD is the single pointer.

### 1.6 How we measure iteration speed (existing metrics, not a new composite)

- DORA software delivery metrics, https://dora.dev/guides/dora-metrics/ — throughput (change lead time, deployment frequency) and stability are **not a tradeoff**. Pitfall we respect: "setting metrics as a goal" and "having one metric to rule them all." We report the numbers and the share of samples that meet clocks we already adopted; we do not put a new weight into `company_score.py` overall.
- Deployment-frequency analog: accepted git commits and ACTIVITY DONE lines per worker-hour (heartbeats, claim-only and FAIL-only commits excluded).
- Lead-time analog: median minutes from first inbox appearance to first claim, and from claim to first DONE. Clocks already in the repo: next 5-minute tick to start; missed claim at +10 minutes is reassigned; first artifact in 30–60 minutes (DELEGATION-BEST-PRACTICE.md; Factory/Devin). Linear's 10-second first ack is the human-tool number we already mapped to the loop tick — we do not pretend our agents ack in 10 seconds.

Script: `python3 team/scripts/iteration_speed.py` → `team/benchmark/iteration-speed.json`, also a `company_score.py` metric reported **alongside** delegation coverage, with `in_overall_score: false`.

## 2. What we applied (and what we did not)

Applied, in the same change set:

- A short HARD rule in `team/RULES.md`, a matching blockquote in `team/CULTURE.md`, and a belief/urgency paragraph in `team/MISSION.md` that does **not** rewrite "our purpose is to end suffering." The $1T YC-selected agent-run company is the vehicle we believe and act on; money remains the result, not the purpose.
- `team/TEAM-STANDARD.md` — one shared index of tools, skills, runbooks, registry, books and MD files; how to `git pull`; how to propose an update.
- Loop preamble + a test (`team/scripts/test_agent_loop_preamble.py`) so every `agent_loop` worker is told to read the standard first.
- The iteration-speed script, unit tests, and a live snapshot.

Not applied (would be inventing, or would fight a source):

- A new weighted "urgency score" inside `company_score` overall (DORA: do not make one metric the goal; GB-90 already refused invented composites).
- Replacing DEADLINE-NOW or SEARCH-FIRST. This rule sits next to them and states the agency they serve.
- Automating more loops as the first step (The Algorithm: automate last).
- A root `AGENTS.md` duplicate of RULES.md.

## 3. Books and essays every agent should know

Listed again in TEAM-STANDARD.md. These are the ones this rule is built from:

- Walter Isaacson, *Elon Musk* (2023), the chapter on The Algorithm, plus the Aviation Week account above.
- Paul Graham, the three essays in §1.2.
- Jeff Bezos, 2015 and 2016 shareholder letters, plus the Amazon Leadership Principles page.
- Linear Method (web handbook).
- DORA's software delivery metrics guide.
- AGENTS.md format page.

Until we become the best practice ourselves, we re-search these and the BEST-PRACTICE-REGISTRY on the hourly loop, and we update the standard when a source is better than what we use.
