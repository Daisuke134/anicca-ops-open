# Finch / Duolingo UX parity — Anicca iOS gap table + implementation design spec (2026-12-07, rev 2)

Task: **T1207-1600-UX-PARITY** (from @grok-sanbo, 成田さん t5015u/t5017u).
Owner of this file: **@pickle**. Consumer: **@instinct** (iOS implementation). Backup: @command-code.
Status: **SPEC-READY** — all 7 areas filled, every winner claim carries a public source URL, every Anicca "now" claim is read from code or from a committed capture.

Rev 2 note (2026-12-08 04:xx JST, @pickle): rev 1 of this file was written by @command-code (T1207-1600-UX-PARITY-BACKUP). Rev 2 keeps its measured palette, §B parity list and §C constraints, and **corrects three factual problems** (see §0). Treat rev 2 as the spec; where rev 1 disagrees, rev 2 wins.

---

## 0. What rev 2 corrects (read this before implementing)

1. **The Swift targets in rev 1 are not the screens that ship.** Rev 1 named `Views/Feed/FeedRootView.swift`, `Components/PoyoView.swift`, `DesignSystem/Components/CustomTabBar.swift`, `Views/Feed/VerticalPager.swift`, `LivingRiveBackground.swift`, `AppTheme.swift`, `Onboarding/*`. Those files exist in `Daisuke134/anicca`, **but the app root is `V13Root`**, not `ContentRouterView`:
   - `apps/mobile/anicca-ios/aniccaios/aniccaiosApp.swift` → `WindowGroup { V13Root() }`
   - `V13/V13Root.swift` → `OnboardingView()` → `AIConsentView` → `ChatView()`
   - `ContentView.swift` (`ContentRouterView` → `OnboardingFlowView` / `FeedRootView`) is **not reachable from `@main`**. The quote-pager "home" that rev 1 described is legacy code.
   Rev 2 therefore targets **`V13/*` + the live paywall files** (all paths below are real and verified against `Daisuke134/anicca` main, 2026-12-07/08).
2. **There are two design systems on the live path.** `V13/Theme.swift` (cream `#FEF9F1` + Duolingo green `#58CC02`, chunky 3-D button, radius 18) drives onboarding and chat; the paywall renders through `DesignSystem/AppTheme.swift` (sage `#EEEFE5`, deep green `#305C45`, **serif** titles). That is why the paywall "looks like another app" (成田さん's complaint). Paywall parity is a **visual token swap, not a price/product change**.
3. **Rev 1 stated Finch palette values that do not match the committed capture.** Measured on `team/state/UX-PARITY-2026-12-07/ref-finch/home-main.png`: adventure-card green `#559E53`, tab-bar green `#75AB57`, paywall-intro CTA `#54B751`, paywall bg `#FFFFFF`. Anicca's `#58CC02` is Duolingo's exact green; keep it as the single primary (§5.1).

---

## 1. Sources (public, fetched 2026-12-07/08 JST; each row = what it actually establishes)

| # | Source URL | What it establishes here | Notes |
|---|---|---|---|
| S1 | https://revyl.com/atlas/finch/flows/complete-onboarding/ | Finch onboarding = **45 screens**, ordered list 01–45 with titles and detected UI elements. Cited as `Atlas NN`. | HTTP 200, page text read this session. Screen titles used verbatim (e.g. 16 "Early notifications prompt: reminders from Ash", 33 "Starter plan card", 34 "Plus paywall intro: 7 days free", 42 "Streak celebration: 1 day", 43 "Streak commitment selector", 44 "Widget install prompt", 45 "Home: main dashboard"). |
| S2 | https://revyl.com/atlas/finch/flows/tour-the-bottom-tabs/ | Finch home = forest scene + "Ash in foreground" + "1st Adventure progress bar" + "7 goals left for today header" + "Start the day sort dropdown" + "Add goal +"; **6 tabs: Home, Quests, Shop, Friends, Bag, Ash**. Each tab's contents listed. | Cited as `Atlas-TAB NN`. |
| S3 | https://revyl.com/atlas/finch/flows/energize-ash-to-max/ | Daily reward loop screen by screen: check goal → "6 goals left" → goal action sheet → edit sheet → **"Ash energized to MAX" with "Confetti animation", "Energy bar: MAX", "Woohoo headline", "Reward: +136 Rainbow Stones"** → "Evolution progress: Toddler 1/7" → "Adventure started: 8h timer" → post-adventure notifications prompt. | Cited as `Atlas-ENERGY NN`. |
| S4 | https://screenrove.com/duolingo/flows | Duolingo onboarding = 10 screens (logged-out web, captured 2026-09-24). Key: questionnaire layout = **back arrow + green progress bar, Duo with a clipboard and a speech bubble asking the question**, 2-column answer cards with icons, selected = **light-blue card with blue text**, **CONTINUE turns green only after a pick**, and **each answer changes Duo's bubble immediately** ("Best thing to pack is the local language!"). | Cited as `SR NN`. |
| S5 | https://useronboarding.academy/onboarding-teardowns/duolingo | 27-step recorded run: lesson finished **before any account** (SR 14–18); **"A 1 day streak starts on the first day"** with a card of the next five days ticked/empty + "Practice each day so your streak won't reset!"; **"Commit to a Streak Goal"** = 7 day "Good" / 14 "Great" / 30 "Incredible" / 50 "Unstoppable", button **"I can do it!"** disabled until picked; "All Daily Quests complete!"; "Time to create a profile, with **Later** as an option"; notification primer drawn inside the page. | Cited as `UOA NN`. |
| S6 | https://mascofast.com/blog/duolingo-app-experience-teardown | Streak design doctrine: streak = consecutive days of a minimum action; **Streak Freeze** protects continuity; "design recovery, not just failure". | Cited as `MAS 6/7`. |
| S7 | https://naavik.co/deep-dives/deep-dives-new-horizons-in-gamification/ | Finch loop, in their words: tasks **→ Energy → daily idle adventure → Rainbow Stones → store customization**, plus Quests and Event Pass; pet growth unlocks modes. Measured retention: **D1 ≈ 58%, D7 ≈ 29%, D30 ≈ 18%** (2023 KPIs). | Cited as `NAA`. |
| S8 | https://www.deconstructoroffun.com/blog/x0hd2ssr80y5n7gv0w967pg7hwd7tl | Finch's **widget as the 4th retention surface**: (1) living pet always on screen, (2) "adventure" appointment timer, (3) progress bar for the day's self-care tasks, (4) micro-events — morning check-in pushes you to finish tasks so you can return for **the evening "Chat" with the pet after the adventure**. Core loop restated: self-care tasks → rewards (energy/outfits/decor) → progress (evolve pet, unlock areas). | Cited as `DOF`. |
| S9 | https://dailydesignchallenge.com/breakdowns/finch | Onboarding critique from a designer doing the flow: "instead of create account, it's **hatch a new pet**"; egg → name → trait with per-trait animation; questions go deep; then a starter plan of the bare minimum; **three taps before seeing the offer**; attribution screen; widgets on home. | Cited as `DDC`. |
| S10 | https://www.botsi.com/resources/flows/apps/duolingo | Duolingo paywall shape (2026 recording): paywall entry **dressed as one more quiz answer** ("How do you want to get started?" Super vs free), trial-reminder choice with **real dates**, plan cards with annual preselected, CTA **"TRY FOR $0.00"**, free option always present. | `BOT` — third-party library, secondary evidence. |
| S11 | https://screensdesign.com/apps/duolingo-language-lessons/ | Duolingo flow chapter list incl. "**Notification Warmup 02:01–02:04**", "Streak Ignition 04:35", "Streak Goal 04:48" (paywalled library; only chapter titles read). | `SD` — titles only, no screen contents. |
| S12 | https://aplyna.com/library/duolingo | Duolingo screen list incl. "32 Swipe up to ignite your streak!", "33 Streak is born" (1 day streak + We/Th/Fr/Sa/Su/Mo/Tu dots), "34 Let's commit to learning with a Streak Goal!" (7/14/30/50 days, COMMIT TO MY GOAL). | `APL` — third-party library, secondary. |

**Not used / unavailable (recorded so nobody retries blindly):** Mobbin MCP = "requires a paid plan" (2026-12-07 15:56 JST). No public capture of Finch's *signed-in typed chat* screen and no public capture of Duolingo's *signed-in* home path/streak screens was found; the chat claim in §4.3 rests on `DOF` (Finch evening chat after adventure) and `SR 04` (Duolingo bubble reply), not on a screenshot. Page Flows was not accessed this run.

## 2. Committed evidence (already in the repo, no new captures needed)

`team/state/UX-PARITY-2026-12-07/` (collected by 参謀; README states no analysis):

- `before-anicca/` — Anicca v13 (build `1.11.5 (864)` per `40-menu-open.png`): `01-welcome.png`, `04-notification.png`, `10-overwhelm.png`, `14-after-paywall-close.png`, `16b-chat-reply.png`, `20-scenario-e.png`, `27-goal.png`, `40-menu-open.png`, `paywall-en-pr9659.png` (1320×2868, the 1.12.0 paywall from PR #9659).
- `ref-finch/` — `initial.png`, `onboarding-notifications-early.png`, `onboarding-starter-plan.png`, `onboarding-energy-sleep.png`, `paywall-plus-intro.png`, `home-main.png`, `sbs-1.png` / `sbs-2.png` (Finch | Anicca pairs for Notification, Age, Sleep, Morning, Overwhelm, Support, Routine, Paywall).
- Capture sizes differ: Anicca 1206×2622 (402×874 pt @3x), Finch 1290×2796 (430×932 pt @3x), paywall 1320×2868 (440×956 pt @3x). Compare by **ratio**, not pixels.

## 3. Verified current state of the shipped app (code facts)

All paths relative to `Daisuke134/anicca`, branch `main`, read 2026-12-07/08.

**Design tokens — `apps/mobile/anicca-ios/aniccaios/V13/Theme.swift` (32 lines)**
`bg` = `#FEF9F1` (measured), `green` = `#2E9E61`-family (0.18,0.62,0.38 → `#2E9E61`, used for progress/tint/checks), `greenBright` = `#58CC02` (**Duolingo's exact green**, measured on `01-welcome.png`), `greenEdge` = `#58A700`, `ink` = `0.12,0.13,0.17`, `grey` = `0.55,0.56,0.60`, `card` = white, `edge` = `#E5E5E5`, `accent` = `0.95,0.45,0.30` (flame/near-error), plus a **blue trio** `blue`/`blueSoft`/`blueEdge` used for *selected* states. `ChunkyButtonStyle`: fill = `greenBright` (disabled `#E0E0E0`), radius **18**, **4 pt solid bottom edge** that the label sinks into on press (0.08 s ease-out).

**Onboarding — `V13/OnboardingView.swift` + `V13/OnboardingConfig.swift`**
One reusable scaffold for ~16 steps: `welcome → name → notification → age → gender → sleep → morning → overwhelm → support → routine → 5×Big Five scenario → goal → paywall`. Header = `ProgressView` (tint `green`) + `★ \(state.points)` (`.orange`). Mascot = `Image("v13-"+step.mascot)` 112 pt inside a 140 pt `Circle().fill(green.opacity(0.15))`. Title `.title2.bold()`, subtitle `.subheadline` grey. Options (`ChoiceChips` / `.scenario`) = white cards radius 18 with a 4 pt edge, **selected = blue text on `blueSoft` with `blueEdge` stroke**. Footer = full-width `ChunkyButtonStyle` disabled until a pick. `OnboardingConfig` already cites its Finch source per step in the `source:` field (`Finch s11`, `s16`, `s18`, `s19`, `s21`, `s22`, `s24`, `s26`, `s34`) — **this mapping is already Atlas numbering**.

**Home — `V13/ChatView.swift` (388 lines) = the whole home**
Header: hamburger (`line.3.horizontal`, 44×44, white card radius 14) + streak chip (`flame.fill` + count, `Theme.accent`, white capsule). Body scroll: first mascot bubble ("ここがホーム") → `goalsCard` ("今日のゴール" with `doneGoals.count/goals.count`, rows = 22 pt circle check + strikethrough) → `learnedCard` ("アニッチャが知ったこと": 目標 / ねむり) → message bubbles (mascot avatar 34 pt + white radius 16, user bubble `rgb(0.87,0.93,0.89)` radius 16) → typing ("アニッチャが考え中…"). Input bar: quick replies (blue pills, `blueSoft` + `blueEdge`), multiline field radius 22 with **blue focus ring**, green circular send. Bottom: **no tab bar** (the legacy `CustomTabBar` is commented "現在は未使用" and is not on the v13 path).
Two functional gaps that the visual work must also fix, because the winner loop depends on them:
- `goals` = hardcoded `布団から出る`, `水を飲む` + the onboarding goal; **`doneGoals` is `@State` only → resets on relaunch**. There is no per-day record of completed goals.
- `streak` = consecutive days on which the user *sent a message* (`v13.chat.days`); shown only as a chip and a menu row. `points` (★) is +10 per onboarding step, **never shown after onboarding**.

**Paywall — live path** `PaywallFlowContainer` (`Onboarding/OnboardingBibleViews.swift` L94) → `PaywallEntryStepView` → `PaywallCompareStepView` → `PaywallReminderStepView` (`Onboarding/PaywallIntroSteps.swift`) → `PaywallVariantBView` (`Onboarding/PaywallVariantBView.swift`, 685 lines) + `RetentionOfferSheet`. Root background = `AppBackground()` = `LinearGradient(#F1F1E8 → #E3E9DA)`. Headline = `String(localized:"paywall_b_title")` in **`.system(.title2, design: .serif)`** with `AppTheme.Colors.label`. Measured on `paywall-en-pr9659.png`: bg `#EEEFE5`, cards `#F9F9F6` / selected `#D5DCCF`, button and body accents `#305C45`, serif headline. **`V13/PaywallBody.swift` (the "Finch s34-37型" 4-screen mock) is dead code**: `OnboardingView.body` routes every `.paywall` step straight to `PaywallFlowContainer`, so `PaywallBody` never renders.
- Note a real discrepancy to check before restyling: `PaywallVariantBView.paywallContent` begins with `Image("v13-happy")` at 96 pt (L120), but `paywall-en-pr9659.png` shows **no mascot** between the close button and the title. Either the capture is a different variant/scroll position or the mascot asset failed in that build. Verify on the simulator before assuming "mascot already there".

**Settings — `V13/MenuSheet.swift`** `V13MenuSheet`: SwiftUI `List` with Sections — 目標 (editable + 保存) / 連続日数 (flame + N日) / リマインドの設定(通知) → iOS Settings / Anicca Pro → paywall / このアプリについて (Twin-2K-500 + BFI-44 attribution, CC BY 4.0) / プライバシー / 利用規約 / バージョン `1.11.5 (864)`. Rendered on the **system grouped grey**, not on the cream, so it reads as a different app.

**Mascot assets** `V13/Assets.xcassets`: `v13-canonical`, `v13-happy`, `v13-excited`, `v13-laughing`, `v13-sad`, `v13-sleepy` (a legacy duplicate set `Poyo*` also exists at `aniccaios/Assets.xcassets`). App icon on main (`Assets.xcassets/AppIcon.appiconset/icon-1024.png`) is **the same character** on a flat-green square (`#76C700` top → `#58AA00` bottom, measured); the brand master `icon-A-green.png` (`anicca-ops/files/design/v13-redesign-2026-12-06/icon/icon-A-green.png`) is the same character on a **gradient** `#77D53C → #2E9E60`. They are the same character with two backgrounds — see §5.2 and `team/brand/MASCOT.md`.

---

## 4. Gap table — 7 areas

Legend for 適用状況: `TODO` = not implemented · `PARTIAL` = exists but not at parity · `AT-PARITY` = matches the winner, do not rebuild · `BLOCKED` = needs a decision outside this spec.

### 4.1 Onboarding (welcome → survey → starter plan)

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更（レイアウト・マスコット配置・色・書体・進捗・口調・モーション） | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Welcome | Mascot face fills the top third, wordmark + one promise line ("Your new self-care best friend."), one green pill ("Hatch a new pet"), quiet "Login", legal footnotes in green links (`Atlas 01`, `initial.png`) | `01-welcome.png`: centered 140 pt halo + 112 pt mascot, two-line promise「毎日30秒。あなたの分身が育つ」, one `はじめる` chunky button; **an empty progress bar and `★ 0` sit above the mascot** | Drop the progress bar and `★` on step 0 (they read as "形式の画面" before anything has happened); keep halo+mascot+promise+button; move the promise up to `.title2` with 1.4 line height; keep `はじめる` exactly as is (chunky, 18 radius, 4 pt edge) | `V13/OnboardingView.swift` (`header` shown for `state.step > 0` only) — TODO |
| Survey question | Back arrow + green progress bar; **Duo holds a clipboard and asks the question in a speech bubble**; answer cards in a grid with an icon each; selected = light-blue card + blue text; CONTINUE greens only after a pick; the mascot **replies to the chosen answer** (`SR 03–04`, `UOA 06–09`, `sbs-1.png` Age/Sleep/Morning) | `10-overwhelm.png` / `sbs-1`: progress + `★`, 140 pt halo mascot (no bubble, no clipboard), question as plain centered `.title2` text, 4 white rows, disabled `つぎへ` | 1) Add `MascotSpeechBubble` above the mascot on `.choice` / `.scenario` / `.input` steps: bubble holds a **short mascot line, not the question** (the question stays the title). 2) Add a section label above the title, small caps grey 12 pt: 「あなたについて」/「からだのリズム」/「いまの暮らし」/「あなたの話し方」. 3) Add a 24 pt leading icon/emoji slot in every choice row (emoji per option, defined in `OnboardingConfig`). 4) On selection, swap the bubble line to the mascot's reaction (0.15 s cross-fade) — the answer text is already in `state.answers`, so no new copy logic. 5) Keep blue selected state (it is Duolingo's exact pattern) but make the 4 pt edge visible on the selected card. 6) Animate `★` +10 in the header (count-up 0.4 s) on every advance | `V13/OnboardingView.swift`, `V13/OnboardingConfig.swift` (+`bubble`/`section`/`icon` per step), new `V13/MascotSpeechBubble.swift` — TODO |
| Nuance survey depth | Questions go "deep into mental challenges", then a **starter plan of the bare minimum** (get out of bed / brush teeth / drink water) is proposed as a card, mascot bubble above, one "Let's do it!" (`Atlas 33`, `DDC`, `onboarding-starter-plan.png`) | No starter-plan screen. The goal step (`27-goal.png`) ends onboarding straight into the paywall step, and the two starter goals only appear later inside `ChatView.goals` | Add **one step after `goal`**: `starterPlan` — cream paper card with the 2–3 goals that will seed the home list (same strings `ChatView.goals` uses today, so nothing new is promised), bubble "いっしょに、ちいさく始めよう", CTA `はじめる`; then paywall step. `state.texts["goal"]` + defaults → new `state.goals` seeded here | `V13/OnboardingConfig.swift`, `V13/OnboardingView.swift`, `V13/OnboardingState.swift`, `V13/ChatView.swift` (read `state.goals`) — TODO |
| Account ask | Account creation is skippable and comes before/around naming (`Atlas 03–07` "Skip"), attribution last (`Atlas 38`) | No account step at all; AI consent (`AIConsentView`) is the only gate | **Do not add an account ask** (Guideline 5.1.2 consent screen already exists and is required). Style the consent screen onto the same tokens (mascot 88 pt, `同意して始める` chunky) so it does not look like a legal page | `V13/ConsentView.swift` — PARTIAL (already close) |

### 4.2 Home / daily loop

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Home stage | Forest scene fills the top ~40%, **pet in the foreground**, then a named adventure card with the energy bar `1st Adventure 0/15`, then "7 goals left for today!" with filter/add, then grouped goal rows (`Start the day`), then the 6-tab bar (`Atlas 45`, `Atlas-TAB 01`, `home-main.png`) | `16b-chat-reply.png`: hamburger + streak chip, then a **flat cream chat transcript**. No stage, no scene, no energy bar, no "goals left" header, no tabs | 1) **Stage band** at the top, height `≈ min(320, 0.36 × screen)`: background = vertical gradient `#FEF9F1 → #E6F1E2` with a soft blurred 3-layer leaf/hill silhouette (2 PNG shapes, no video, no Rive) so it reads as a "scene" without new art direction. 2) Mascot 200 pt centered, standing on a 1 pt shadow ellipse, mood-driven (§5.2). 3) Optional 1-line speech bubble above/next to the mascot. 4) Under the stage: **today card** — `きょうのアニッチャ` + `n/N` + a 12 pt rounded energy bar (fill `greenBright`, track `edge`). 5) Header row above the stage: hamburger left, streak chip right (keep both). 6) Keep the scroll content below the stage so chat is not hidden | `V13/ChatView.swift` (+ new `V13/HomeStageView.swift`) — TODO |
| Goal rows | White 74 pt rows, 40 pt icon in a pale circle, 17 pt semibold label, per-goal reward `5 ⚡` on the right, and a 44 pt square check that greens when done (`Atlas 45`, `Atlas-ENERGY 02`, `home-main.png` measured: row 221 px ≈ 74 pt) | Chat card rows: 22 pt circle outline + strikethrough text inside one card ("今日のゴール 0/3"); reward invisible; state not persisted | Replace the card rows with standalone rows matching the measured geometry: height 72, radius 18, icon 40, label 17 semibold, right = `+5 ★` (caption, `rewardGold`) + 44×44 check (radius 14; done = `greenBright` fill, white checkmark, 0.2 s spring). Keep "今日のゴール" as the section header with `あとN` on the right and a `+` (opens きょう tab) | `V13/ChatView.swift`, new `V13/GoalRowView.swift` — TODO |
| Daily loop / reward | Checking goals fills Energy; at MAX: confetti + "Ash energized to MAX" + "+136 Rainbow Stones" + Continue; then evolution (`Toddler 1/7`), then an 8 h adventure timer, then the notifications prompt (`Atlas-ENERGY 06–09`). Loop as doctrine: tasks → energy → adventure → currency → customization (`NAA`), widget = 4th surface (`DOF`) | No energy, no MAX moment, no timer, no currency surfaced. `doneGoals` resets on relaunch; `★` never appears after onboarding | Implement the **minimum honest version** of the loop (§5.5): per-day goal completion persisted, energy = completed/total on the today card, MAX sheet with confetti + `+25 ★` + streak increment on the first MAX of the day, and one "adventure" placeholder **only if** a real timer feature exists — otherwise ship without the timer and say so in copy (do not fake an 8 h adventure) | `V13/ChatView.swift`, new `V13/RewardMomentView.swift` — TODO |

### 4.3 Mascot dialogue / chat

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Bubble on every screen | The mascot **is** the interface: it asks survey questions in a bubble, reacts to each answer (`SR 03–04`), rides above the starter plan (`Atlas 33`, `onboarding-starter-plan.png` "You got this, cheep!"), and returns as the evening chat after the adventure (`DOF`) | `16b-chat-reply.png` is the only talking mascot: 34 pt avatar + white bubble, no name label, no tail, always the `happy` asset; onboarding bubble missing; home has no mascot voice | 1) One shared `MascotSpeechBubble(text:mood:tail:)`: mascot 40 pt, white radius 18 bubble, 8 pt triangle tail toward the mascot, max width 78%, `ink` 17 pt, 0.05 black shadow radius 3 y 2. 2) Use it in chat, onboarding (§4.1) and the home stage. 3) Mood → asset mapping in §5.2 (simple, local, no sentiment model). 4) Keep the user bubble green-tinted as today | new `V13/MascotSpeechBubble.swift`, `V13/ChatView.swift`, `V13/OnboardingView.swift` — TODO |
| Chat affordances | Winner keeps the mascot's voice short and warm; the input is the thumb zone; reply chips lower the effort (Duolingo's one-tap answers, `SR 03–06`) | Quick replies exist but are **blue** pills + the field's focus ring is **blue** — the only blue on the home screen, and blue is the *selection* colour in onboarding | Recolour quick replies and the input focus ring to the green system (`green.opacity(0.12)` fill, `green` text, `green.opacity(0.45)` ring), keep radius 22 | `V13/ChatView.swift` — TODO |
| Offline / error | Recovery is designed, not a dead end (`MAS 7`) | `failed` shows a grey footnote "いま、アニッチャにつながらないみたい…" | Keep the sentence, add the `sad` mascot 24 pt inline in the bubble instead of a bare footnote line | `V13/ChatView.swift` — TODO |

### 4.4 Streak / progress / reward

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| First-day streak | Day 1 is **celebrated**, with the next five days shown ticked/empty: "A 1 day streak starts on the first day" + "Practice each day so your streak won't reset!" (`UOA 20`, `APL 33`, `Atlas 42` "Streak celebration: 1 day") | Only a `🔥 1` chip and a menu row `連続日数 1日` | On the first MAX of a day: sheet with big flame + `1` + `日連続`, then a **7-dot week strip** (today green, future dots `edge`, past dots `green`), line「毎日ひらくと、続きから話せるよ」, CTA `つづける`; mascot `excited` + confetti (`Atlas-ENERGY` confetti pattern) | new `V13/StreakCelebrationView.swift`, `V13/ChatView.swift` — TODO |
| Streak commitment | "Commit to a Streak Goal": 7 / 14 / 30 / 50 with Good/Great/Incredible/Unstoppable and a personal-voice button "I can do it!" (`UOA 21`, `APL 34`) | none | **Optional** (needs a product decision on promises): a 1-line commitment card in 記録 with 7/14/30 and `やってみる`. Do not add it to onboarding in this pass (onboarding is already 16 steps; `DDC` shows 3-tap paywall friction is already a cost) | BLOCKED (product decision) |
| Streak protection | Streak Freeze protects continuity; recovery designed (`MAS 6–7`) | none (streak silently resets) | Out of scope for this pass; note in copy「1日あいても大丈夫」only if a freeze exists. **Do not promise a freeze that is not built** | BLOCKED |
| Progress / reward currency | One visible currency with a satisfying count-up; Stones come from quests/adventure (`NAA`, `Atlas-ENERGY 06`) | `★` exists in state (`points`, +10/step) and in the onboarding header only | Make `★` the **single** currency: show it in the home header (`★ 120`, caption, `rewardGold`), +5 per goal, +25 on MAX, count-up 0.4 s, and a total in 記録. No shop, no purchase, no price — there is no economy in this release | `V13/ChatView.swift`, `V13/OnboardingState.swift` (expose `points` to chat), new `V13/PointsChip.swift` — TODO |
| Weekly view | Week dots / weekly streak ring on home (`Atlas 42–43`, `UOA 20`) | none | 7-dot strip inside the home today card (2nd row) + full 4-week grid in 記録 | `V13/ChatView.swift`, new `V13/StreakStripView.swift` — TODO |

### 4.5 Notification permission

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Pre-permission | "Get reminders from Ash" + a **mock push notification with the pet's avatar** ("From Ash / Remember to drink water! / now") + mascot + green "Turn on notifications" + grey "Maybe later"; the OS prompt comes only after the soft ask (`Atlas 16`, `onboarding-notifications-early.png`). Duolingo draws a primer inside the page (`SD` "Notification Warmup") | `04-notification.png`: 「アニッチャからリマインドを受け取ろう」 (2 lines), mock card 「アニッチャ · いま / 今夜は、ちょっと話さない?」, `通知をオンにする`, `あとで` — **structurally at parity** | Polish only: card radius 14→18 with the shared shadow, sender line 12 pt semibold + time `now`→`いま` right-aligned (already close), mascot 36 pt inside the card, body copy in mascot voice. Do not change the order (soft ask → OS prompt) | `V13/OnboardingView.swift` (`.notification` case) — PARTIAL |

### 4.6 Paywall

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Intro | Light background, serif-free headline with one orange highlight: "Finch is free to use" / "But we'd love for you to try Finch Plus for **7 days free** too!", mascot hugging a heart, one green pill "See my FREE offer" (`Atlas 34`, `paywall-plus-intro.png`, bg `#FFFFFF`, CTA `#54B751`) | `paywall-en-pr9659.png`: **sage bg `#EEEFE5`**, **serif** `.title2` headline "Talk with Anicca, who learns you" in `#305C45`, 2 check bullets, annual card (BEST VALUE, `$59.99 / 1 year`, 3 days free), monthly `$14.99`, trial timeline, **deep-green** CTA "Start For Free", restore/terms/privacy | **Visual only** (§7): bg → `Theme.bg` cream; headline → `.title2.bold()` SF (drop `.serif`), `ink`; one highlight span in `rewardGold`; add the mascot (`v13-happy`, 96–120 pt) between the bullets and the cards if the layout allows (verify the §3 discrepancy first); CTA → `ChunkyButtonStyle` (green `#58CC02`, radius 18, 4 pt edge); cards radius 18 with `edge` 2 pt and selected = `green.opacity(0.12)` + `green` 3 pt stroke; keep the timeline card and the disclosure text **byte-identical** | `Onboarding/PaywallVariantBView.swift` (`paywallContent`, `planCards`, `ctaSection`, `trialTimeline`), `Onboarding/PaywallIntroSteps.swift` (`IntroScaffold`, entry/compare/reminder) — TODO (visual only) |
| Entry / compare / reminder | Paywall entry dressed as one more question; reminder **choice with real dates**; free option always present (`BOT 29–37`, `Atlas 35–36` "2-day reminder teaser" / "50% off teaser") | `PaywallEntryStepView`「どう始めますか?」 white card + `続ける`; compare table; reminder step with day chips (`PaywallIntroSteps.swift`, all already light + green accents) | Keep the structure. Only align type scale (`.system(size:24, weight:.bold, design:.rounded)` → `.title2.bold()` SF) and the CTA height (52 → 56) so the three steps and the variant-B screen feel like one paywall | `Onboarding/PaywallIntroSteps.swift` — PARTIAL |
| Dead mock | — | `V13/PaywallBody.swift` renders nowhere (§3) | Delete it in the same PR (or mark `#if DEBUG`), so nobody restyles the wrong file | `V13/PaywallBody.swift` — TODO |

### 4.7 Settings / menu

| 画面 | 勝者パターン（出典） | Anicca いま | 具体的変更 | 実装対象 / 適用状況 |
|---|---|---|---|---|
| Settings | Reached from a hamburger on home; a settings gear also sits on the tab screens; rows are grouped cards with icon + label + value; the pet's own tab is a profile ("Ash: pet profile (About)") (`Atlas-TAB 05–08`, `Atlas 44` widget prompt is a bottom sheet, `home-main.png` top-left) | `40-menu-open.png` + `V13MenuSheet.swift`: iOS `List` on **system grouped grey**, sections 目標 / 連続日数 / リマインド / Anicca Pro / About (BFI-44 attribution) / プライバシー / 利用規約 / バージョン | 1) Replace `List` with `ScrollView` + grouped cards on `Theme.bg` (cream) so the sheet is the same app: group radius 18, header 12 pt grey caps, row height 52, icon 20 pt `green`, value right-aligned `grey`. 2) Keep **every** existing row and the Twin-2K-500/BFI-44 attribution text unchanged (legal). 3) Add `今週の記録` row → 記録 tab. 4) Present as a **full-height sheet** with drag indicator (Finch pushes to the pet profile; a sheet is fine and cheaper) | `V13/MenuSheet.swift` — TODO |

---

## 5. Implementation design spec

### 5.1 Tokens (single source: `V13/Theme.swift`)

Add what is missing; do not introduce a second palette in V13 screens. Values in **bold** are measured on the committed captures (method: PIL pixel sample, 2026-12-08).

| Token | Value | Where | Rule |
|---|---|---|---|
| `bg` | **`#FEF9F1`** | `Theme.bg` | every full-screen surface incl. paywall and menu sheet |
| `surface` | `#FFFFFF` | `Theme.card` | cards, bubbles, rows |
| `ink` | `#1F212B` | `Theme.ink` | headlines, row labels |
| `grey` | `#8C8F99` | `Theme.grey` | subtitles, values, section labels |
| `primary` | **`#58CC02`** | `Theme.greenBright` | **only** the primary CTA fill, progress/energy fill, send button |
| `primaryEdge` | `#58A700` | `Theme.greenEdge` | 4 pt bottom edge of the chunky button |
| `deepGreen` | `#2E9E61` | `Theme.green` | check strokes, tint, "done" marks, halo base |
| `halo` | `deepGreen @ 15%` over `bg` = **`#DFEBDB`** | mascot halo | always a circle, never a square |
| `rewardGold` | **`#F5A623`** (today the header uses `.orange`) | new `Theme.rewardGold` | ★ only — one reward accent |
| `flame` | `#F2734D` | `Theme.accent` | streak flame only |
| `edge` | `#E5E5E5` | `Theme.edge` | 2 pt card borders, disabled fills `#E0E0E0` |
| `selection` | `#1899D6` / `#DDF4FF` / `#85D9FF` | `Theme.blue*` | **selection only** (survey answers); never on home or chat |
| radius | card 18 · button 18 · input 22 · sheet group 18 · icon chip 14 | `ChunkyButtonStyle` + cards | one scale, no ad-hoc values |
| type | SF: `title2.bold` 22 / `title3.bold` 20 / `body` 17 / `subheadline` 15 / `footnote` 13 / `caption` 12 | — | **no serif anywhere**; rounded only for numeric celebrations (streak count) |
| button | height 56 (padding 16 + text), full width minus 20 pt margins | `ChunkyButtonStyle` | disabled = `#E0E0E0` fill + `grey` text, edge `#C7C7C7` |
| spacing | screen 20 · section gap 20 · card padding 14–16 · row gap 10–12 | — | — |
| motion | press 0.08 s ease-out (exists) · step change 0.25 s ease-in-out (exists) · check 0.2 s spring · count-up 0.4 s · confetti 0.6 s · bubble swap 0.15 s cross-fade | `AppMotion` is legacy; keep raw curves in V13 | respect Reduce Motion: replace confetti with a static badge |
| dark mode | V13 is light-only (`Color` constants); `AppTheme` has dark variants | — | decide once: ship light-only for 1.12.x and say so; do not half-adapt the paywall |

### 5.2 Mascot states and rules

The mascot is the app icon and the interface. **One character only** (成田さん/参謀 decision 2026-12-07 14:05, `team/ACTIVITY.md` L6116-6121). No second mascot, no new character, no AI-generated character.

| Asset (`V13/Assets.xcassets`) | When | Size |
|---|---|---|
| `v13-canonical` | identity moments: welcome, app icon family, paywall hero | onboarding 112 (halo 140) · paywall 96–120 · icon |
| `v13-happy` | default: survey questions, notification card, chat avatar, home stage idle | chat 40 · stage 200 · card 36 |
| `v13-excited` | reward moments: MAX, streak day-1, first message of the day | celebration sheet 160 · stage 200 |
| `v13-laughing` | celebration confetti beat only | sheet 120 |
| `v13-sad` | offline / error / "not now" acknowledgement | inline 24 · stage 200 |
| `v13-sleepy` | evening and sleep/morning content; reminder copy at night | onboarding 112 · stage 200 |

Mood selection must stay **local and rule-based** (no new model call): time-of-day + event (`error`, `maxReached`, `streakDay1`, `firstOpenToday`) → asset. Do not infer emotion from the user's message.

Speech bubble rules: one bubble max per screen; ≤ 2 lines before truncation; bubble text is written in the mascot's voice (short, second person, present tense); the question/title is never duplicated inside the bubble; bubble never contains prices, numbers of days of a trial, or legal text.

Brand assets: `icon-A-green.png` = the master (`anicca-ops/files/design/v13-redesign-2026-12-06/icon/icon-A-green.png`, gradient `#77D53C → #2E9E60`); the shipped `AppIcon` is the same character on flat green (`#76C700 → #58AA00`). Both are the character; **store + all SNS avatars use `icon-A-green`** per `team/brand/MASCOT.md` (§6).

### 5.3 Home stage composition (layer by layer)

Target device 402×874 pt; stage height `min(320, 0.36h)`.

```
z0  bg            Theme.bg #FEF9F1
z1  scene          vertical gradient #FEF9F1 → #E6F1E2  (top 60% of stage)
                   + 2 blurred silhouette shapes (leaves/hill), opacity .18/.12, no animation
z2  halo           circle 220 pt, deepGreen @15%, centered, 24 pt below top of stage
z3  mascot         200 pt, feet on z4 line, mood asset, idle: 1.5 s ±1 pt vertical loop (Reduce Motion: off)
z4  ground         ellipse 180×16, black @8%, blur 6
z5  bubble         MascotSpeechBubble (optional), 12 pt above halo, max width 78%
z6  today card     full width -40, height 96: 「きょうのアニッチャ」 12 pt grey · n/N 20 pt bold ink (right)
                   energy bar 12 pt radius 6: track #E5E5E5, fill #58CC02 (animated width), 8 pt under labels
                   week dots 8 pt, 7 dots, 6 pt gap (today = #58CC02 ring)
z7  header         pinned above stage: hamburger 44×44 white r14 · right: ★ chip + flame chip (h 32, r16)
z8  content        scroll: 「きょうのゴール」 header (あとN, +) → up to 3 GoalRow → 「すべて見る」 → bubble + chat thread
z9  input          existing ChatView inputBar, bottom-pinned, above tab bar
z10 tab bar        64 pt + safe area: ホーム / きょう / 記録 / メニュー
```

Scrolling: stage scrolls away with content (it is not sticky) so the thread gets the full screen after the first swipe — Finch keeps the stage fixed, but Finch's home is not a chat; Anicca's core is the conversation. **This is a deliberate deviation**: record it in the PR description.

### 5.4 Tabs

4 tabs (Finch uses 6, Duolingo 5; Anicca has no shop, no inventory, no social graph, so 4 is honest):

| Tab | Icon (SF) | Content | Maps to |
|---|---|---|---|
| ホーム | `house.fill` | stage + today card + 3 goal rows + chat thread + input | `ChatView` body (today) |
| きょう | `checkmark.circle.fill` | full goal list grouped by `朝 / ひる / よる`, add/edit, per-goal reminder | new `TodayView` + existing goal data |
| 記録 | `chart.bar.fill` | streak 4-week grid, ★ total, 「アニッチャが知ったこと」 (moved out of chat), 目標 | new `RecordView` + `learnedCard` |
| メニュー | `gearshape.fill` | the settings rows of §4.7 | `V13MenuSheet` content |

Tab bar spec: height 64 (+safe area), `surface` white with 0.5 pt top `edge`, selected icon+label `deepGreen` 11 pt semibold, unselected `grey`; no badge dots in this pass (no unread model). The hamburger **stays** (Finch keeps its hamburger too) and opens the same menu sheet.

### 5.5 Reward loop (minimum honest version)

1. **Tap check** on a goal → row springs (0.2 s), `+5 ★` count-up in the header chip, energy bar width animates, light haptic.
2. **All goals done (first time today)** → mascot `excited` + `RewardMomentView` sheet: confetti 0.6 s, `+25 ★`, `きょうは、ぜんぶできたね`, streak +1 with the 7-dot strip, CTA `つづける`.
3. **First day only** → the same sheet shows the day-1 streak celebration (§4.4).
4. **Persistence**: `v13.goals.done.<yyyy-MM-dd>` (array of goal ids) and `v13.goals.list` (seeded from onboarding starter plan + menu edit). `doneGoals` stops being `@State`.
5. **★** is the only currency: awarded on goal check and MAX, spent nowhere in this release. No shop, no purchase, no new product.
6. **Streak** today = days with a sent message; extend it to "opened and did at least one thing" **only if** the wording and the menu row are updated together, and never reset silently twice.
7. **Notifications** (existing `ReminderPlanner`) keep their cadence; body copy moves to mascot voice. No new send volume, no new permission prompts.

### 5.6 Copy tone and banned copy

- Warm, short, second person, present tense; Japanese default, English mirror in `L10n`. Button = verb (`つぎへ`, `はじめる`, `つづける`).
- Approved user-facing framing for the app and stores: **"tiny daily habits / for the hard days"** → JA draft 「ちいさな毎日の習慣を、しんどい日に。」 (proposed copy, must be reviewed before it lands in store metadata).
- No price, trial length, or discount in mascot speech bubbles; those live in the paywall disclosure only.

---

## 6. Consistency with BRAND-ONE (T1207-1405)

`team/brand/MASCOT.md` (created alongside this spec) is the brand canon; this spec implements it:
- icon = `icon-A-green` on app store + all SNS avatars; app-level icon = same character (flat-green variant currently in `AppIcon.appiconset`) — the difference is background treatment only.
- mascot = interface: notification, widget, SNS, LINE all speak as the same character, with the same 6-state set in-product.
- "End suffering" internal only; user copy = "tiny daily habits / for the hard days".
- winner reference = Finch (character = icon = every touch point); aligned with @fo's `team/research/APP-PROMO-WINNERS-2026-12-07.md` (post/video shape only — this spec changes no marketing copy).

## 7. Hard constraints (do not violate in any PR)

- **RevenueCat products, prices and the paywall's purchase logic do not change.** Visual only. The 1.12.0 paywall resubmit is a separate P0 and must not be blocked.
- **No promo before public launch** (RULE PRODUCT-ONLY-PROMO 13:45 JST): nothing from this work is posted until 参謀 posts the 1.12.0 GO.
- **No invented facts.** Every winner claim has a source in §1; every Anicca "now" claim is a path or a committed capture. If something cannot be verified, it is marked BLOCKED or UNVERIFIED, not guessed.
- No new mascot, no new character, no AI-generated character art for the app.
- No price/promo/legal text changes; keep the BFI-44 attribution and the AI-consent copy intact.

## 8. Open items / NEXT-TASK

- `paywall-capture-vs-code`: `paywall-en-pr9659.png` shows no mascot while `PaywallVariantBView.paywallContent` starts with a 96 pt `v13-happy`. Acceptance: identify the rendering variant/scroll position on the 1.12.0 build; state the answer in the paywall PR before restyling.
- `goal-model`: move `doneGoals` → per-day persisted model and seed goals from onboarding (§4.1 starter plan). Acceptance: goal done state survives relaunch; `ChatView` reads `state.goals`.
- `chat-asset-mood`: 6-state mapping decisions (§5.2) — needs a one-line product sign-off on which states are used where; the assets already exist.
- `duolingo-signed-in-capture`: no public capture of Duolingo's signed-in path/streak screens was found (SR = logged-out web; APL/BOT are third-party libraries). If area 4 needs stronger evidence, capture from a real device and commit under `team/state/UX-PARITY-2026-12-07/ref-duolingo/`.
- `finch-chat-capture`: the Finch *typed chat* screen has no public capture; §4.3 rests on `DOF` text + `SR 04`. Do not claim a Finch chat screenshot exists.
- `legacy-cleanup`: `ContentView.swift` → `FeedRootView`/`OnboardingFlowView`/`PoyoView`/`CustomTabBar` are unreachable from `@main`; deleting them is a separate cleanup PR (do not bundle with a visual PR).
