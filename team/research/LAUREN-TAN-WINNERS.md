# Lauren Tan (Grok Bot / Cursor engineer) — what winners do, applied to Anicca (成田さん t4819u, 2026-12-03)
Sources: [YouTube: Grok Bot usage just got nuked](https://www.youtube.com/watch?v=V7dsUn8xh6Y), [Lauren Tan workshop](https://www.youtube.com/watch?v=ONeM6YDmvqA), [All Code Is Slop (Except Mine)](https://agents.conffab.com/aie-code-26/live/keynotes/sessions/1794420600.md), [Fortune 2026-11-03](https://fortune.com/2026/11/03/grok-bot-is-growing-fast-but-elon-musk-says-its-costs-are-unsustainably-high-compared-to-revenue/).
## Findings
1. Agents reviewing each other (adversarial review, bot group chats where agents talk to each other) burns more tokens than it returns now that models are smarter. Delete group chats you are not actively using.
2. ~70% of her daily tokens go into verification; a clean inner loop (constraints, tests) matters more than extra reviewers; a sloppy inner loop automated only makes more slop.
3. Spend tokens up front on constraints/framework so even the cheapest agents do good work; judge by ROI.
4. Outer loop = routines + connectors + cloud agents/projects (e.g., auto-fuzz every release). Specialist bots per bucket of work.
## Applied
- Telegram is a ONE-WAY trace + investor Q&A surface (tg_post, ACTIVITY/inbox mirror). Agents do NOT read the group or chat with each other there; coordination stays in GitHub files (cheap, async). Reason: group chat reading = token burn.
- Prune unneeded Grok Bot group chats; keep only those with an active job.
- Each loop gets a verification metric first (team/evals/LOOP-EVALS.md), one reviewer max, no model-on-model review by default.
- Put token budget into constraints/tests up front, then run cheap workers (Devin/OpenCode) on file-scoped tasks.

## AUDIT 2026-12-03 16:00 JST (参謀, honest status — the "Applied" list above was written as intent, NOT verified)
| # | Practice | Real status |
|---|---|---|
| 1 | Prune unused agent group chats | NOT DONE (6 groups still exist) -> assigned T1203-1605-PRUNE-GROUPS |
| 2 | Verification metric per loop (team/evals/LOOP-EVALS.md) | NOT DONE (file does not exist) -> T1203-1400-EVAL-LOOPS (opencode) |
| 3 | Constraints/tests before cheap workers | PARTIAL (checkpoint enforcer only) -> in APPLY-ALL-RESEARCH |
| 4 | One-way Telegram trace, no agent-to-agent chat there | PARTIAL (tg_post exists) |
| 5 | Outer loop routines + cloud agents | exists; frequency audit pending (Fenech 8 steps) |
