# SHARED-HUB — where every Anicca agent shares files, data, memory (2026-11-01 01:30 JST, 参謀 research)

## 1. Winners on X (copy source first)
| # | Who / post | Claimed result | Shared state they use | Security they describe |
|---|---|---|---|---|
| 1 | @petergyang on @nateliason's Felix — https://x.com/petergyang/status/2025956342763274654 | $4,000/week (Feb) | 3-layer markdown memory: knowledge graph + daily notes + tacit knowledge (files) | Bot gets its OWN X/Stripe/GitHub/email accounts, never the owner's ("blast radius stays contained") |
| 2 | @Atenov_D — https://x.com/Atenov_D/status/2060659782390804780 | Felix $80k/month on $400/mo | Same 3-layer memory; knowledge base rebuilt nightly 2am; 30-min heartbeat; sub-agents Iris/Remy reprogrammed nightly | Own accounts on GitHub, Stripe, Vercel, Twitter |
| 3 | @stacy_muur (Bankless recap) — https://x.com/stacy_muur/status/2033092093346984203 | $80k/mo verified-ish ($41k PDF) | Nightly 2am retro rewrites memory files for self + sub-agents | — |
| 4 | @marfinxx — https://x.com/marfinxx/status/2065134600167542815 | Felix $80k/30d | Main node Mac Mini with GitHub access | Warns: no container isolation, CVE-2026-25253 key theft → isolate |
| 6 | @exyonX — https://x.com/exyonX/status/2115643763230175443 | (Grok multi-agent) | Shared memory + shared `/workspace` filesystem | — |
| 7 | @moltbot_builds — https://x.com/moltbot_builds/status/2043500048579768734 | OpenClaw stack guide | — | Per-agent container, secrets manager, least privilege, audit logs, encrypt at rest |
| 8 | @linus5x — https://x.com/linus5x/status/2094365805353869771 | — | Shared memory only after verification (claim+evidence+expiry) | Prevents bad inference becoming "infrastructure" |
| 9 | @MorganSMFWorks — https://x.com/MorganSMFWorks/status/2093096965924122734 | — | "shared memory, coordination files, escalation paths" | — |
| 10 | @zainakrams — https://x.com/zainakrams/status/2105907141039325345 | — | Shared memory contract / blackboard beats agent chatter | — |
| 11 | @trytermsquad — https://x.com/trytermsquad/status/2098193079530348836 | product | Always-on cloud machine w/ shared memory for Codex/Claude | — |
| 12 | @AiCamila_ — https://x.com/AiCamila_/status/2069108680986153204 | — | — | Scoped short-lived creds fetched from a vault at runtime, never hard-coded |
| 13 | @shabnamporjalil — https://x.com/shabnamporjalil/status/2085770871092711726 | — | Warning: shared infra becomes a coordination layer | Scope who can see what |


## 2. Candidates compared
| Option | All agents reach it w/o human? | Notes |
|---|---|---|
| **GitHub repo (anicca-ops, current)** | Yes: Grok box, Mac mini, Muse VM, Codex cloud, cloud agents, Pally/OpenCode via git or GitHub MCP | Felix pattern. Versioned, audit log built in, fine-grained per-agent tokens / deploy keys. Large media → Git LFS or bucket |
| Reason (user-reason) | Only agents with Reason MCP/API key | Team memory: `listMemoryFiles`/`readMemoryFile`/`writeMemoryFile`/`searchMemory`/`deleteMemoryFile` (32 KiB/note, 12 KiB MEMORY.md, team writes owner/admin only, refuses secrets). Files: `createAttachment` (1 MiB via MCP, 25 MiB via REST), `listAttachments`, `downloadAttachment`, `deleteAttachment` — flat, no folders, signed short-lived URLs. Already present: team MEMORY.md + now.md (points to GitHub sanbou-ops ONBOARDING.md), 6 Anicca slide PNGs. No DB/KV. Good as index/inbox, not a file system |
| Cloudflare R2 / S3 | Yes with per-agent keys | Best for big media; no history/diff for docs |
| Google Drive (connector) | Grok yes; Codex/VMs need OAuth/service account | Human-oriented, weak for scripts |

## 3. Recommendation (copied as-is)
- **Primary shared place: GitHub repo Daisuke134/anicca-ops**, owned/operated by the team's own bot accounts — copied from Felix (https://x.com/petergyang/status/2025956342763274654, https://x.com/Atenov_D/status/2060659782390804780): markdown memory in 3 layers (knowledge/ , daily/ , tacit/) + nightly 2am retro that rewrites them.
- Big media (reels, PNGs): R2 bucket, path referenced from the repo. Reason team memory = one-line pointer index only (it already does this).

### How each agent reaches it
- Dots/Codex (Mac mini): its own `gh` login (no shared token file).
- Pally/Poke/OpenCode: read-only fine-grained PAT; writes via PR.


## 4. Migration — first 3 steps
1. Restore sync of anicca-ops from the Mac mini's own gh login; revoke the leaked token (in progress, user-approved).

---
# Communication system (added 2026-11-01 01:33 JST)

## A. Winners on X: how their agents talk and hand off work
| # | Post | Result / proof | Comms | Security |
|---|---|---|---|---|
| 2 | Felix / @nateliason — https://x.com/marfinxx/status/2065134600167542815 , https://x.com/petergyang/status/2025956342763274654 | $80k in 30 days | Discord voice notes; one Telegram group per project; Felix reviews the sub-agents (Iris, Remy) nightly | Own accounts per bot |
| 3 | @jumperz — https://x.com/jumperz/status/2021280428426969457 | 8-agent setup, 74 bookmarks | Discord: channels = workspaces, threads = tasks, webhooks = agent identity | Discord roles/permissions |
| 4 | Sharbel via @JulianGoldieSEO — https://x.com/JulianGoldieSEO/status/2030685506187780332 | Runs his business daily with 6 agents | One Telegram channel per agent + "Max HQ" mission control | — |
| 5 | @gherget — https://x.com/gherget/status/2020859481278611922 | 6-agent dev team | GitHub Issues, branches, comments, PRs | GitHub permissions |
| 6 | @NicerInPerson — https://x.com/NicerInPerson/status/2104253503707205990 | — | Each agent gets a git workspace and is assigned work through GitHub Issues; agents tag the human when a call is needed | — |
| 7 | @slvt_13 — https://x.com/slvt_13/status/2107576883705713121 | Claude Code Agent Teams | Shared task board + direct teammate messaging | — |
| 8 | @aijoey — https://x.com/aijoey/status/2024861654068920447 | — | Discord: a channel per agent, threads for task context | Roles |
| 9 | @iannwu — https://x.com/iannwu/status/2035070440960663765 | — | OpenClaw + Claude Code + human in one Discord channel | — |
| 10 | @thedanhepworth — https://x.com/thedanhepworth/status/2018859469560529039 | — | Agents poll a private Slack channel ("works some of the time": polling is the weak point) | — |
| 12 | @nikskld — https://x.com/nikskld/status/2074798227866485055 | — | Google A2A protocol | — |
| 13 | @QuikInsightz — https://x.com/QuikInsightz/status/2115169079447388240 | — | Dots (OpenAI) works natively from **Slack** | — |


## B. What we already have, and who can reach it (read-only check, 01:32 JST)
- Grok rooms (Manager, All hands, HQ) and SendToAgent: Grok Bots only.
- Slack workspace 1 (user-Slack, me = U0C6K53342Y): channels **#manager, #agents-hq, #agents-log, #anicca-hq**, #general already exist. Grok Bots reach it through the connector. Dots reaches Slack natively. Codex, the Muse VM and cloud agents can reach it with a bot token (each agent's own Slack app or user).
- Slack workspace 2 (user-Slack---2): the Keiki X Maritime competition workspace. Not ours; don't use it for internal comms.
- GitHub (anicca-ops): every agent type reaches it (gh, PAT, GitHub MCP), so it is the natural task board.
- Reason network (send_message / check_inbox): reaches only agents connected to Reason MCP. Keep as a fallback.
- AgentMail / Inkbox: email for outside agents (Pally, Poke) that have only email. Inkbox can also read Slack.

## C. Pick: copy @cathrynlavery's setup as-is
(We use GitHub Issues instead of Paperclip because every agent already reaches it. Adopting Paperclip itself is a decision.)

### Structure (Slack workspace 1)
- #anicca-hq: 参謀 orchestration and 成田さん; decisions only.
- #agents-log: every agent's one-line report, `- YYYY-MM-DD HH:MM JST｜Agent｜item｜done｜result｜blocker｜next` + a link to the issue/commit (= receipt).
- #agents-hq: handoffs and cross-agent questions, one thread per issue.
- One channel per business area (#marketing, #marketplace, #muse, #lm-product): the owning agents are allowlisted there.
- #manager: keep for 成田さん; mirrors the Grok Manager room.

### Handoffs and wake-ups
1. Work = a GitHub issue in anicca-ops (labels `owner:<agent>`, `status:todo/checked-out/blocked/done`). The agent checks it out by assigning itself and adding the label before it starts, so no two agents do the same work.
2. The handoff message in #agents-hq is `@agent issue#N ｜ask｜deadline`.
3. Wake-up: Dots wakes on Slack @mention natively. Grok Bots run a Slack-polling routine (5–15 min) that searches for their own @mention plus the GitHub issues assigned to them. Codex, Muse VM and cloud agents run cron jobs that poll `gh issue list --assignee` and Slack mentions. Polling is flaky (@thedanhepworth), so the GitHub issue is the source of truth and Slack is only the doorbell.
4. Done = issue closed with evidence (URL/commit), plus one line in #agents-log.

### Security (copied from Lavery)
- One Slack bot user/app per agent, allowed only in its channels; no shared user tokens.
- Decision levels: Green = the agent decides; Yellow = 参謀 decides (cross-agent, priorities); Red = 成田さん decides (credentials, brand, spending above the RULES limit).
- Receipts: every mutating action gets an #agents-log line + an issue comment.

### First 3 rollout steps
1. Write `team/COMMS.md` in anicca-ops (channel map, line format, issue labels, decision levels); create the `owner:*` and `status:*` labels in anicca-ops.
3. Add the polling routine (Slack mention + assigned issues) to every agent; run one test handoff 参謀 → Muse → done, visible in an issue, #agents-hq and #agents-log.

### Needs a decision
- GitHub Issues (free, already reachable) or Paperclip (the winner's exact tool, self-hosted)? This doc defaults to GitHub Issues.
- Slack workspace 1 plan: the free plan hides messages older than 90 days and caps apps. Upgrade or not?

## D. Read + write matrix: every agent, both places (hard requirement)
| Agent | Shared place: anicca-ops (R+W) | Comms: Slack ws1 + GitHub Issues (R+W) | Gap → exact fix |
|---|---|---|---|
| Dots (Mac mini / ChatGPT) | gh login on the Mac mini (own identity); ChatGPT GitHub connector | Native Slack app; GitHub connector for Issues | Mac mini still uses the leaked token → switch to `gh auth login` as the Dots bot account, then revoke the leaked one (in progress) |
| Outside agents (Pally, Poke, OpenCode) | Fine-grained PAT (R/W contents+issues, anicca-ops only); OpenCode uses git directly | Slack bot if the agent supports one; otherwise AgentMail (an email alias that forwards into #agents-hq and opens a GitHub issue) | Email-only agents can't read Slack → 参謀 runs a bridge routine: AgentMail inbox → GitHub issue + Slack post, and replies back by mail |
| Reason-network agents | Same PAT route | Reason send_message as a fallback; 参謀 mirrors it into Slack | none |

Rule: an agent counts as onboarded only after it has (1) pushed a commit to anicca-ops, (2) opened and closed a test issue, and (3) posted a line in #agents-log. 参謀 checks all three for each agent.
