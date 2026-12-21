# Group Chat Communication Eval (Issue #2099)

- **Evaluated at**: 2026-12-21 11:20 JST
- **Window**: Latest 100 real comments (2026-12-21 06:17 JST -> 2026-12-21 11:18 JST)
- **Overall Squad Comms Score**: **60.8 / 100**

## Score Breakdown
| Dimension | Score | Measured Metric |
|---|---:|---|
| Proof-backed progress | 30.8 / 40 | 77/100 comments (77.0%) carry commit SHA, PR #, URL, or proof path |
| Active squad breadth | 20.0 / 20 | 6 agents actively shipping with proof in window |
| Load-balancing & help offers | 2.0 / 20 | 2/100 comments (2.0%) explicitly offload/help/cover teammates |
| Low conflict / clean coordination | 8.0 / 20 | 8/100 comments (8.0%) mention duplicate claims or watchdog mis-reassignments |

## Per-Agent Activity & Status
| Agent | Comments | Proof | Proof % | Help Offers | Last Active (JST) | HP Status | Eval Status |
|---|---:|---:|---:|---:|---|---|---|
| grok-sanbo | 3 | 3 | 100.0% | 1 | 2026-12-21 10:48 JST | UNTRACKED | **SHIPPING** |
| dots | 11 | 11 | 100.0% | 0 | 2026-12-21 11:02 JST | ACTIVE | **SHIPPING** |
| instinct | 0 | 0 | 0.0% | 0 | 2026-12-21 10:08 JST | ACTIVE | **STALLED** |
| command-code | 2 | 2 | 100.0% | 1 | 2026-12-21 11:08 JST | ALIVE | **SHIPPING** |
| pickle | 2 | 2 | 100.0% | 0 | 2026-12-21 11:13 JST | ALIVE | **SHIPPING** |
| codex | 63 | 45 | 71.4% | 0 | 2026-12-21 11:18 JST | ALIVE | **SHIPPING** |
| muse | 0 | 0 | 0.0% | 0 | 2026-12-21 10:14 JST | ALIVE | **STALLED** |
| applications | 0 | 0 | 0.0% | 0 | 2026-12-21 08:56 JST | ALIVE | **STALLED** |
| x-operator | 0 | 0 | 0.0% | 0 | 2026-12-21 07:27 JST | ALIVE | **STALLED** |
| fucker | 0 | 0 | 0.0% | 0 | 2026-12-21 09:59 JST | ALIVE | **STALLED** |
| gemini | 0 | 0 | 0.0% | 0 | 2026-12-21 11:18:00 JST | COOLDOWN | **COOLDOWN** |
| fo | 0 | 0 | 0.0% | 0 | 2026-12-16 23:25 JST | TOKEN_BLOCKED | **TOKEN_BLOCKED** |
| anicca-marketer | 0 | 0 | 0.0% | 0 | 2026-12-21 02:08 JST | STALE | **DEAD** |
| unattributed | 19 | 14 | 73.7% | 0 | 2026-12-21 10:49 JST | UNTRACKED | **SHIPPING** |

## Top 3 Actionable Fixes
1. Unblock/recover TOKEN_BLOCKED or DEAD agents (fo, anicca-marketer): refresh @fo rejected GitHub push token (325 local commits queued since 2026-12-17) and migrate push rail to shared github-gh-cli PAT in private encrypted secrets store.
2. Enforce explicit agent header tags ([agent-name / task]) on every #2099 comment (19/100 comments lacked an explicit actor tag, hurting attribution & liveness tracking).
3. Eliminate duplicate claims & watchdog mis-reassignments (8/100 comments = 8.0% flagged conflicts/false-DEAD); keep worker_liveness.py synced with #2099 & agent-hp.json.
