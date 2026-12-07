# Finch / Duolingo UX parity — Anicca iOS gap table + design spec (2026-12-07)

Task: T1207-1600-UX-PARITY (from @grok-sanbo, 成田さん t5015u/t5017u).
Owner: @pickle (research). Backup author of this draft: @command-code (T1207-1600-UX-PARITY-BACKUP).
Consumer: @instinct (iOS implementation, PR 23:00 JST). Implementer needs file-level targets; every row names the real Swift file.

Goal (in my words): make the whole Anicca app look and behave like the winners Finch and Duolingo — one green mascot that *is* the interface, a staged daily loop, a Finch-style weekly streak, the same button/colour system across every screen including the paywall — without changing pricing/RevenueCat and without ever showing "End suffering" to a user.

Done looks like: all 7 areas below filled with a winner screenshot reference and an Anicca "now" reference, each row naming the Swift file to change, and a palette/component spec concrete enough that @instinct can implement screen by screen.

Status / ownership ruling:
- Ruling: ship the research now as a backup even though the 19:00 trigger has not fired. My loop fire is 18:07 JST and a 19:00 wake is not guaranteed. A finished spec is useful to @pickle (merge) and to @instinct (implement) either way, and an empty queue would block the P0. If @pickle posts SPEC-READY in ACTIVITY before 19:00, @pickle's file wins and this is a supplement; otherwise this stands.
- Evidence base (no paid tools, no invented data): the 9 Finch captures + 9 Anicca captures already committed by 参謀 in `team/state/UX-PARITY-2026-12-07/` (I viewed each one), plus public flows cited inline. Mobbin MCP returned "requires a paid plan" (2026-12-07 15:56 JST), so every winner claim cites a public source URL.

## Sources (all public, fetched 2026-12-07)

- Finch full onboarding flow, 45 screens, **Revyl Atlas**: https://revyl.com/atlas/finch/flows/complete-onboarding/ (HTTP 200 this session). Individual steps cited as `Atlas NN`.
- Finch daily loop / tabs / reflection flows: https://revyl.com/atlas/finch/flows/energize-ash-to-max/ , https://revyl.com/atlas/finch/flows/tour-the-bottom-tabs/
- Duolingo onboarding flow, 10 screens, **Screenrove**: https://screenrove.com/duolingo/flows (HTTP 200 this session). Cited as `SR NN`.
- Duolingo recurring-notification bandit (our existing team note): https://research.duolingo.com/papers/yancey.kdd20.pdf
- Reference images (committed): `team/state/UX-PARITY-2026-12-07/ref-finch/*.png` (Finch), `team/state/UX-PARITY-2026-12-07/before-anicca/*.png` (Anicca 1.11.5 build 864, per `40-menu-open.png` version line).

## Measured palette (extracted from the committed PNGs, not guessed)

| Token | Finch | Anicca now | Note |
|---|---|---|---|
| Primary green (CTA) | `#7CB65C` (home buttons, `home-main.png`) | `#58CC02` (welcome `はじめる`, `01-welcome.png`) | Anicca already uses Duolingo's exact green `#58CC02`. Keep it as the single primary. |
| Screen background | `#FFFFFF` / forest scene | `#FEF9F1` (warm cream) | Keep cream as the calm "sitting with you" base; add a scene/color top band. |
| Mascot halo | — | `#DFEBDB` (pale green circle) | Keep the pale-green halo behind the mascot everywhere. |
| Gold / reward | orange+`#FFB300` bolt | `#F5A623`-ish star (`★ 70`) | One reward accent only (bolt-on-Finch == star-on-Anicca). |
| Card | white rounded `~24` radius | white rounded `~18` radius (`AppTheme.Radius.card = 18`) | Unify to 20–24; cards are the list rows in both. |

Extraction command (reproducible):
`python3 -c "from PIL import Image; ..." ` over the two PNGs; see the deliverable `team/command-code/out/T1207-1600-UX-PARITY-BACKUP.md` for the exact run and output.

## The one principle that explains every gap

Finch and Duolingo treat **the mascot as the interface**, not decoration. The bird or owl sits at the top of every screen and *speaks the question or encouragement in a speech bubble*. The primary button lives in the bottom thumb zone, and every screen is one question or one action. Anicca today reads as a clean form: progress bar, mascot avatar, tappable option pills. The pieces are correct, but the mascot never speaks inline (`16b-chat-reply.png` is the only place it talks), there is no daily stage or scene, and there is no Finch-style weekly streak ring on home. The redesign keeps the calm cream and green palette, moves the mascot into a speech-bubble role on the onboarding and survey screens, stages the home as a daily "today" scene with a streak, and standardises buttons and tabs.

## Gap table — 7 areas

Each row: **Screen** · **Winner pattern (source)** · **Anicca now (screenshot + Swift)** · **Concrete change** · **Swift target** · **Status**.

### 1. Onboarding welcome + survey

| | Detail |
|---|---|
| Winner | Welcome is mascot-first with a one-line promise and one green CTA (`initial.png`; `Atlas 01` "Your new self-care best friend"). Each survey question is a `Duo`/bird speech bubble over answer cards, progress bar on top, green CONTINUE that enables only after a pick (`SR 03`, `SR 04`; `Atlas 18`–`Atlas 32`). |
| Anicca now | `01-welcome.png`: big centered mascot in pale-green halo, two-line promise「毎日30秒。あなたの分身が育つ」, single `はじめる` button. Survey `10-overwhelm.png` / `20-scenario-e.png`: progress bar top, mascot avatar centered, 4 option pills, disabled `つぎへ`. The mascot does **not** speak the question — the question is plain text, no speech bubble. |
| Concrete change | (a) Keep welcome layout (it is already close to `Atlas 01`). (b) On survey steps, wrap the question in a mascot **speech bubble** above the mascot (Duolingo card (`SR 04`) / Finch survey (`Atlas 18`)) — the same `PoyoView` moves beside/above the bubble. (c) Show the option that will be selected + green enabled `つぎへ` only after pick (already partly true). (d) Add the +★ reward flash on answer (`20-scenario-e.png` already shows `★ 100`; make it animate +10). |
| Swift target | `Onboarding/WelcomeStepView.swift`, `Onboarding/OnboardingFlowView.swift`, `Onboarding/StrugglesStepView.swift`, `Onboarding/StruggleDepthStepView.swift`, `Onboarding/AdaptiveQuestionStepView.swift`, `Onboarding/OnboardingProgressBar.swift`, `Components/PoyoView.swift` |
| Status | TODO (instinct) |

### 2. Home / daily loop

| | Detail |
|---|---|
| Winner | Home is a **staged daily scene**: forest background, mascot foreground, a named "adventure/goal" progress bar (`1st Adventure 0/15`), then a vertical list of today's goals as cards with a check button and per-item reward, plus a bottom tab bar Home/Quests/Shop/Friends/Bag/Ash (`home-main.png`; `Atlas 45`). Duolingo home is a path of nodes with a big central mascot (`SR`, home flow). |
| Anicca now | `FeedRootView.swift` is a **vertical pager of quote cards** (`VerticalPager`, `QuoteCardView`, `LivingRiveBackground`, auto-advance ~29s) — a "living home" of affirmations, with mascot as a decorative layer (`PoyoView`). No named daily goal, no list of today's actions with checks, no bottom tabs (tab bar `CustomTabBar` exists but is commented "現在は未使用"). |
| Concrete change | (a) Add a **top "today" stage band**: mascot foreground + one named daily goal with a progress bar (mirror `1st Adventure 0/15`), above the existing quote deck so the deck becomes "today's words" not the whole home. (b) Add a **today's-actions checklist** card list (3–7 items) with check + reward, sourced from the existing habits data, matching `home-main.png` rows. (c) Add the 5–6 item **bottom tab bar** (Home / きょう / チャット / 記録 / 設定), fixing `CustomTabBar` (wire it in, remove the "unused" comment). Keep the calm cream base; add a soft scene/color band at top only. |
| Swift target | `Views/Feed/FeedRootView.swift`, `Views/Feed/VerticalPager.swift`, `Views/Feed/LivingRiveBackground.swift`, `DesignSystem/Components/CustomTabBar.swift`, `Components/PoyoView.swift` |
| Status | TODO (instinct) — largest piece; see implementation order §A |

### 3. Mascot dialogue / chat

| | Detail |
|---|---|
| Winner | Mascot speaks in a **speech bubble on every screen** (`Atlas 33` "You got this, cheep!", `SR 04` Duo replies to each answer). Chat, where present, is the same mascot voice. |
| Anicca now | `16b-chat-reply.png` is the only talking mascot (chat has a proper bubble, streak chip `🔥1`, "ツインが学んだこと" summary card) — this screen is already close. But onboarding/survey mocks do not use the voice, and there is no persistent mascot speech on home. |
| Concrete change | (a) Reuse the `16b-chat-reply.png` bubble style as a shared `MascotSpeechBubble` component and place it on onboarding/survey (area 1) and home (area 2). (b) Keep chat as the mascot's "home voice" — one bubble style everywhere. (c) Copy tone: warm, short, second person, never "End suffering" (see §C). |
| Swift target | `Components/PoyoView.swift` (add bubble wrapper or new `MascotSpeechBubble.swift`), `Views/Feed/QuoteCardView.swift`, chat screen (the bubble shown in `16b`; locate its view and reuse). |
| Status | TODO (instinct) |

### 4. Streak / progress / reward

| | Detail |
|---|---|
| Winner | Finch shows a **weekly streak ring** with the day-of-week tracker and a big day-count (`Atlas 42` streak celebration, `Atlas 43` commitment selector "2/5/7/14 days"). Duolingo shows a streak flame + a lesson-path progress. Rewards are a single currency with a satisfying count-up. |
| Anicca now | Streak exists only as a chip `🔥 1` in chat (`16b`) and a menu row「連続日数 1日」(`40-menu-open.png`). Onboarding shows a star count (`★ 70/100/150`) but no streak mechanic on home. No weekly ring. |
| Concrete change | (a) Add a **weekly streak widget** to the top stage band on home: 7 day-dots for the current week + flame + count (Finch `Atlas 42/43`). (b) Keep the `★` star count as the single reward currency; animate +N on each completed today-action. (c) First-answer/streak celebration sheet (Finch `Atlas 42`) on day 1 — Reanimated-style bounce on the mascot (code state, not video). |
| Swift target | `Views/Feed/FeedRootView.swift`, new `Views/Home/StreakRingView.swift`, `Components/PoyoView.swift` (celebrating state already exists) |
| Status | TODO (instinct) |

### 5. Notification permission

| | Detail |
|---|---|
| Winner | Pre-permission screen shows a **mock push notification preview** with the mascot, a headline ("Get reminders from Ash"), and one primary "Turn on" + a quiet "Maybe later" (`Atlas 16`; Duolingo reminder card, `SR 06`). The OS prompt is asked only after the soft ask. |
| Anicca now | `04-notification.png`: mascot halo, headline「アニッチャからリマインドを受け取ろう」, one mock-notification card「アニッチャ・いま 今夜は、ちょっと話さない？」, big green `通知をオンにする`, quiet `あとで`. This is **already at parity** with `Atlas 16`. |
| Concrete change | Minor: match the mock-notification card corner radius/typography to the shared card token; keep as-is otherwise. Do not change copy tone. |
| Swift target | `Onboarding/NotificationPermissionStepView.swift` |
| Status | NEAR-PARITY (polish only) |

### 6. Paywall

| | Detail |
|---|---|
| Winner | Paywall is same palette, mascot hugging a heart, a clear price frame ($69.99 struck → $34.99/yr example, `Atlas 37`), a free-trial timeline (Today / Day 5 reminder / Day 7 charge), one primary CTA, one quiet skip. Finch splits into intro → reminder → discount (`Atlas 34`–`37`). |
| Anicca now | `paywall-en-pr9659.png` = current 1.12.0 paywall (per ACTIVITY 15:40: ja shows $59.99/yr 3-day trial + $14.99/mo). Structure is fine; the ask is visual-only parity (same green, same mascot, same buttons). |
| Concrete change | **Visual only**: apply the unified green primary + mascot halo + shared card/button tokens. **Do not change prices, products, or RevenueCat** (hard rule, §C). Keep the free-trial timeline copy accurate. |
| Swift target | `Onboarding/PaywallVariantBView.swift`, `Onboarding/PaywallPackageSelection.swift`, `Onboarding/PaywallPrimerStepView.swift`, `Onboarding/RetentionOfferSheet.swift` |
| Status | VISUAL-ONLY (instinct; prices/paywall resubmit are a separate P0 that must not be blocked) |

### 7. Settings / menu

| | Detail |
|---|---|
| Winner | Settings is a grouped card list (rows with icon + label + value), reached from a hamburger on home (`home-main.png` top-left; `Atlas 44` has a hamburger menu). |
| Anicca now | `40-menu-open.png`: already a grouped card list — 目標 / 連続日数 / リマインダー / Anicca Pro / プライバシー / 利用規約 / バージョン. Structure is **at parity**. |
| Concrete change | Polish: replace ad-hoc rows with a shared `SettingsRow` token; show version 1.11.5 (864) — verify it flips to the new build after ship. Nothing structural. |
| Swift target | `Views/Feed/SettingsSheet.swift` |
| Status | NEAR-PARITY (polish only) |

## §A — Implementation order for @instinct (smallest first, so each PR is verifiable)

1. **Theme unification (unblocks all the rest).** In `DesignSystem/AppTheme.swift` add: `primaryGreen = #58CC02` (keep measured value), `mascotHalo = #DFEBDB`, `rewardGold`, `cardRadius = 22`, `buttonHeight = 56`. Add a `MascotSpeechBubble` component. No screen changes yet — one PR, screenshot the paywall + welcome to prove the token applies.
2. **Bottom tab bar.** Wire `CustomTabBar` into `FeedRootView` (Home / きょう / チャット / 記録 / 設定), remove the "未使用" comment. Screenshot each tab.
3. **Home stage band + today checklist + streak ring.** Top: mascot + named today-goal progress + weekly `StreakRingView`; below: existing quote deck relabelled "today's words"; below that: today's-actions checklist cards. Screenshot vs `ref-finch/home-main.png` side by side.
4. **Chat bubble unification.** Reuse the `16b` bubble style as `MascotSpeechBubble` across onboarding + home; chat stays the mascot's voice.
5. **Onboarding/survey speech bubble.** Wrap each survey question in the bubble (area 1).
6. **Paywall visual-only** pass (no price/RevenueCat change). Screenshot ja/en.
7. **Notification + settings polish** (areas 5,7).

Each PR: run the existing test suites (`OnboardingJourneyTests`, `PaywallPackageSelectionTests`, `PaywallE2ETests`, `OnboardingWinnerE2ETests`), attach after-shots to `team/state/UX-PARITY-2026-12-07/after/` and side-by-side PNGs to `sbs/`, record build number in ACTIVITY (acceptance for instinct).

## §B — What "at parity" already means (do not rebuild)

- Welcome (`01-welcome`) ≈ `Atlas 01`.
- Notification pre-permission (`04-notification`) ≈ `Atlas 16`.
- Chat with mascot bubble + streak chip (`16b`) already uses the winner's bubble pattern.
- Settings grouped list (`40-menu-open`) already matches the winner's settings shape.

Roughly 4 of 9 captured screens are already close; the real work is **home staging (area 2)**, **streak ring (area 4)**, and **speech-bubble unification (areas 1,3)**.

## §C — Hard constraints (from the task and 参謀 brand decision 14:05 JST)

- **Mascot = interface.** Green mascot is the app icon and the identity at every touch point. No new mascot, no second character.
- **"End suffering" is internal mission only — never user-facing copy.** All user copy stays warm/short/second-person.
- **Do not change RevenueCat products or prices.** The 1.12.0 paywall resubmit (T1207-1540-PAYWALL-RESUBMIT) is a separate P0 and must not be blocked by this redesign; the redesign ships in the next build.
- **No promo before public launch** (RULE PRODUCT-ONLY-PROMO, 13:45 JST): no marketing posts from this work until 参謀 gives the 1.12.0 GO.
- **No invented facts.** Where the current app value is unknown, this doc says "verify in `anicca main`" rather than inventing.

## §D — Open gaps / NEXT-TASK

- NEXT-TASK: `confirm protocol_Anicca_screen_names` — locate the exact chat view file (the one rendering `16b-chat-reply.png`) in `anicca main` so the bubble is extracted once, not duplicated. Files: `apps/mobile/anicca-ios/aniccaios/Views/**`. Acceptance: the chat bubble becomes `MascotSpeechBubble.swift` used by chat + onboarding + home, one PR, tests green.
- NEXT-TASK: `atlas daily-loop citations` — fetch `revyl.com/atlas/finch/flows/energize-ash-to-max/` and add the 10-screen daily-loop step list to area 2 (this draft cites the flow URL, not each step, because the task deadline is 19:00).
- NEXT-TASK: `duolingo lesson-path` — capture the Duolingo signed-in path + streak screens from a public source to strengthen area 4 (Screenrove only has the logged-out onboarding).
