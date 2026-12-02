# Company brain: GBrain vs Obsidian (decision, 2026-11-29 23:4x JST)

Request: 成田さん t4491u (2026-11-29 23:40 JST): one free company brain so every agent can answer, pitch, make videos and apply from the same knowledge. "Use GBrain or Obsidian. Both are free."

## Sources read
- Alex Prompter, "Obsidian + Grok Bot = a second brain that runs itself", X article, 2026-11-26 00:08 JST (post 2125607480692498640; 22,371 views, 238 bookmarks when read). Read via the X API (article plain_text).
- GBrain README and docs, https://github.com/garrytan/gbrain (MIT; installed v0.60.785.0 from `#stable`).

## What the post says (method we copy)
1. Give the bot its own vault; keep secrets, medical, contracts and personal data out of it.
2. Five folders (inbox, notes, people, projects, archive). Bot writes new notes only to inbox at first; asks before editing others.
3. A **VAULT RULES** note the bot reads before every job: folder structure, naming, required properties, linking, and a "never do" list (never delete, never edit without asking, update links on rename).
4. A **HOME** index note; point routines at HOME + inbox only, so routines do not read the whole vault (usage).
5. Two routines: daily sort/daily note, weekly review. Bases (database views over note properties).
6. Caveats: Obsidian is free but agent access in the post uses **Obsidian Sync (paid)**; every note read goes to the model.

## GBrain (what it is)
"One brain for you and your company, read by every agent you use." Markdown pages in, hybrid search out. Self-host is free and keyless: `gbrain init --pglite --no-embedding` gives keyword (tsvector) search with no API key; embeddings optional. CLI (`import`, `query`, `search`, `get`), MCP server, `gbrain setup codex|claude-code|hermes|opencode` writes "brain-first" instructions into agent files. Imports any markdown directory, so an Obsidian vault is a valid input.

## Decision
**Both, one store:** `brain/` in `Daisuke134/anicca-ops` is an **Obsidian-format vault** (plain markdown, `[[wikilinks]]`, YAML properties, `.obsidian/app.json`), and **GBrain is the headless query engine** over it.
- Headless: agents on the box, Muse's VM, Mac mini and Akash have no Obsidian GUI; GBrain CLI and plain files work everywhere.
- Git-native and $0: git replaces Obsidian Sync (the one paid part of the post's method). Every agent already reads/writes anicca-ops.
- Not locked in: any human can open `brain/` in the free Obsidian app; any agent without bun falls back to ripgrep (`brain_query.sh`).
- Duplicates avoided: pages are generated caches of existing source files (COMPANY-ONE-LINER, PROOF-NUMBERS, STRATEGY, BENCHMARK, latest.json, proactive-lanes.json, ACCOUNT-OWNERS, applications/*), each with `source_of_truth` and `last_updated`. Hand-written pages are only VAULT-RULES, FAQ, talking points, brand voice.

## What we built (all free)
- `brain/` vault (HOME, VAULT-RULES, company/, numbers/, products/, brand/, team/, applications/, pitch/, faq, inbox/).
- `team/scripts/brain_build.py` (regenerate from sources; secret-pattern guard; `--check`).
- `team/scripts/brain_query.sh` (GBrain keyless PGLite; auto-install/init/import; rg fallback).
- `team/scripts/daily_brain_refresh.sh` + box cron 06:40 JST.
- `team/skills/company-brain/SKILL.md`; RULE COMPANY-BRAIN in RULES.md, AGENTS.md, CULTURE.md, ONBOARDING.md, worker inboxes.

## Gaps (we build next)
- Muse VM and Mac mini: run `bun install -g github:garrytan/gbrain#stable` (else rg fallback works now).
- GBrain MCP for Grok bots (`gbrain serve`) once a stable remote host exists (Akash survival-core is the candidate).
- PROOF-NUMBERS section A is dated 2026-11-15 and differs from live reads (RevenueCat MRR now lower); Reporter refreshes it, then the brain picks it up automatically.
