# ORCA-BOTS-HOWTO — how the Orca Bots in 成田さん's screenshots work, and what we can run with no human

Researched 2026-12-02 ~17:00 JST (Asia/Tokyo) by 参謀 executor. Owner: 成田さん t4755u–t4757u ("Orca bot: search that, and delegate"; "it is in the screenshot"; Codex allowed again). The screenshots are private to the parent agent; the product is identified from the two Zenn articles and X posts of @ruki_engineer / @yamk_fuu_k named in the brief. Facts below were fetched live or run on this box; anything else is marked **UNVERIFIED**.

**日本語要約:** Orca Bots は orca.dev（MIT・無料）の常駐ボット機能（ベータ）。フォルダ `~/.orca/bots/<名前>/` に `SOUL.md` と `MEMORY.md`。既存のサブスクのエージェント（公式は Claude Code / Codex 中心）で動き、新しい課金なし。**ただし v1.4.285 では `orca-ide bot create` は「確認カードを出すだけ」で、人が Create bot を押さないと作られない（ヘッドレス直接作成の PR は未マージ）。さらにヘッドレス `serve` ではボットのチャットが起きないバグが open。** よって「ボット本体」は今すぐ人手ゼロでは作れない。無人で使えるのは worktree＋エージェント起動＋`automations`（スケジュール）の部分。

## Sources (all fetched 2026-12-02)

- Bots quickstart https://orca.dev/docs/bots · landing https://orca.dev/bots · connectors https://orca.dev/docs/bots/connectors · security https://orca.dev/docs/bots/security
- Remote servers https://orca.dev/docs/remote-servers · ways to run https://orca.dev/docs/ways-to-run · install https://orca.dev/docs/install · supported agents https://orca.dev/docs/agents/supported
- Repo https://github.com/stablyai/orca (MIT) · releases: v1.4.286 (2026-12-01 22:33Z = 12-02 07:33 JST) is now latest, v1.4.285 is what is installed · @orca_build is the official X account (README)
- Issues/PRs: #53862 https://github.com/stablyai/orca/issues/53862 · #51556 https://github.com/stablyai/orca/issues/51556 · PR #51558 https://github.com/stablyai/orca/pull/51558 · PR #50058 https://github.com/stablyai/orca/pull/50058 · #52353 https://github.com/stablyai/orca/issues/52353 · v1.4.268 notes https://github.com/stablyai/orca/releases/tag/v1.4.268
- Zenn: Contrea/てるてる https://zenn.dev/contrea/articles/8f46067b3071da · yamk https://zenn.dev/yamk/articles/orca-pstack-kanban-multi-bot-dev
- Local CLI help on this box: `orca-ide bot --help`, `bot create --help`, `automations create --help`, `agent launch --help`, `serve --help` (v1.4.285)
- Third-party cheatsheet (not official): https://devhints.io/orca-bots ("verified with Orca 1.4.282")
- X: only the official account URL confirmed; the two X post URLs were not retrievable (UNVERIFIED which post says what; the Zenn articles are the primary text).

## Answers

**1. Can a bot be created and run with no GUI?** Not fully, today.
- `orca-ide bot create --offer --name … --purpose … [--agent …]` "Propose[s] a new bot to your owner as a card in your chat; it is created only when they accept"; "Nothing is created until they press Create bot" (local `bot create --help`, security page "New bots need you"). So it needs a click. Quickstart creation is also via the sidebar UI (https://orca.dev/docs/bots).
- Direct local creation is requested in #51556 and implemented in draft PR #51558 / PR #50058 as `orca serve --allow-cli-bot-create` (off by default). Both are **open, unmerged** as of today; not in v1.4.285. Check `orca-ide serve --help` on v1.4.286 for that flag before using it.
- Running bots headless has an open bug: #53862 "Bot chats never wake in headless serve mode" (handoff/`--chat`/`--once` automations queue forever; web client has no bot UI). Related #52353 (OMP bot on a headless server did not reply). Reported on 1.4.280+; the report says still present on main.
- Conclusion: a human-free *bot* is **blocked upstream**. Do not design the company around it. The headless-capable pieces are workers and automations (below). Hand-creating `~/.orca/bots/<name>/SOUL.md` and `MEMORY.md` and seeing whether Orca registers the bot is **UNVERIFIED** (task for Gemini).

**2. SOUL.md / MEMORY.md structure.** A bot lives on one computer in `~/.orca/bots/<name>/` (local `bot create --help`). `SOUL.md` = who it is; first line/paragraph is the purpose. `MEMORY.md` = plain Markdown memory; nightly tidy-up may move details into `memory/` (cheatsheet; Zenn Contrea: "SOUL.md - Botの説明・役割, MEMORY.md - やりとりで記憶を保存する媒体"). Chat history is kept in Orca's own storage, not in the folder (security page). Bots are told never to save secrets in memory. Our seed copies: `team/orca-bot/`.

**3. Schedules / webhooks.** Schedules (hourly, daily, weekdays, weekly, cron, RRULE) work with no sign-in: `orca-ide automations create --name <n> --bot <bot> --trigger weekdays --time 09:00 --prompt "…" [--agent <id>] [--runs-in new|chat|chat:<id>] [--results-to chat|thread|none|channel:<c>]` (local help; cheatsheet example). Without a bot, `--provider <agent> --repo <selector>|--workspace <selector>` is accepted by the same command (local help); whether it runs reliably on headless serve is **UNVERIFIED**. Also `automations list|show|edit|remove|run|runs`. Webhooks and GitHub/Slack/Linear events go through **Orca Cloud** and need sign-in (connectors page). The computer must stay awake (bots page).

**4. Which agents.** Orca launches any CLI agent: supported list includes Codex (deep integration: usage, hot-swap), Gemini, Antigravity, OpenCode (auto-setup, status, account profiles), Command Code (auto-setup, status), Grok, Cursor, Copilot, etc. (https://orca.dev/docs/agents/supported). Official bot text names "Claude Code, Codex or another supported agent"; v1.4.268 says bots can run on Cursor, GitHub Copilot and Hermes and gives OpenCode 2.x bots standing instructions; Qwen Code is listed as "bots". **Bot-on-Gemini / bot-on-Command Code / bot-on-OpenCode-free is UNVERIFIED.** Workers via `orca-ide worktree create --agent <id>` work for Command Code (proven, commit 8be1e73081e2f37f7a0b986d42b0290f901266c7, team/command-code/out/T1201-2355-ORCA-TRIAL.md). Default permission flags are bypass/yolo (supported-agents page); keep each run inside one worktree. Warning from the yamk article: Google's personal-plan FAQ was read as saying embedding Gemini (`agy -p`) inside other coding agents/apps is unsupported, so he stopped calling it from bots (Zenn yamk §4). We have **not** read that FAQ first-hand: UNVERIFIED; treat Gemini-inside-Orca as a single-proof task only until read.

**5. Orca Cloud sign-in.** Needed (avoid): Slack, GitHub, Linear connectors and webhooks (request bodies kept up to 7 days; connectors + security pages). Not needed: chat, schedules, Google (own Cloud app), local worktrees, `orca serve`, mobile pairing over a private network. Remote Orca Servers are beta; never expose the port publicly (remote-servers page).

**6. Cost.** $0 new: app/CLI/bots are free and MIT ("Nothing new to buy… No new model bill, no markup", https://orca.dev/bots); work counts on the agent subscription already held. Not free: Cloud VM recipes bill the provider (ways-to-run). Orca Cloud future pricing: not published (UNVERIFIED). No API keys, no Cloud VM, no Enterprise.

## What others do (Zenn)

- Contrea/てるてる: bots per job (morning schedule HTML at 9:00 weekdays, PR first review, session-improvement loop with MEMORY.md); he runs them on the desktop app. Not headless.
- yamk: PM bots + worker bots + GitHub Projects kanban; push/merge stay human-approved; Grok Bot kept for phone use. Neither article runs headless.

## Plan for us (split, no duplicates)

- **@gemini T1202-1640-ORCA-SETUP-GM** — create/run the bot lane: check v1.4.286 for `--allow-cli-bot-create`; if present create `bot create --agent codex` and sync folder to GitHub; if absent, hand-create the folder, test registration, and run the headless-worker/automation path; report exact errors. 
- **@opencode T1202-1640-ORCA-SETUP-OC** — free-model worker proof only.
- **@codex T1202-1645-ORCA-CODEX** — Codex as driven agent + runbook verification.
