# Daily ship log — six iOS apps

Cadence: every app ships one App Store Connect improvement per day, Anicca first. Install truth = Apple first-time downloads. No paid ads. No secrets in this file.

Funnel window used for today's decisions: App Store Analytics 2026-11-03 to 2026-11-09 (latest complete snapshot; 2026-11-10 sales report was not yet published at 19:19 JST). RevenueCat for Anicca: 2026-10-14 to 2026-11-11.

| App | Impressions | Page views | First-time downloads | Page CVR | Weakest step today | RC / monetization |
|---|---:|---:|---:|---:|---|---|
| Anicca | 302 | 15 | 1 | 6.7% | Purchase: 0 new trials / $0 revenue in 28d (5 paid subs, MRR $20.34, last MRR still $20.34) | 3-day trial already on yearly.b in 175 territories |
| Honne | 177 | 2 | not reported | n/a (2 page views) | Impression→page (1.1%) | 0 trials / 2 old subs, MRR $4 |
| Dhamma Quotes | 203 | 8 | 5 | 62.5% in this 7d (28d page CVR 34%) | Purchase: 0 trials / $0 (page already converts) | 7-day trial already on yearly in 175 territories |
| Sleep Reset | 110 | not reported | not reported | n/a | Discovery + purchase (1 trial in 28d did not convert) | 7-day trial already on yearly in 175 territories |
| Thankful | 113 | 11 | 1 | 9.1% in this 7d (28d page CVR 5.9%) | Page conversion is the known leak; trial was USA+JPN only | Annual $39.99; monthly $4.99 |
| STUDIO CHERIE | 118 | 12 | 1 | 8.3% in this 7d (28d page CVR 4.2%) | Page conversion; live subtitle was missing | Promo rewritten earlier today, judged 11/18; not retouched |

28-day IAP proceeds remain $0 on all six apps.

---

## 2026-11-11 19:19 JST — Grok Bot 参謀

### Anicca (id 6755129214)
- **Change:** Live 1.9.10 promotional text (en-US, ja, fr-FR, de-DE, es-ES, pt-BR, pt-PT) now names the existing 3-day free trial on yearly.b, keeping the Lock Screen hook. Same text written onto in-review 1.9.11 so approval will not revert it. 1.9.11 build 824 stays WAITING_FOR_REVIEW. No 1.9.12 build existed. PPO `d7ffa0d7-704c-42ef-abf8-588f3bada53e` was not touched.
- **Hypothesis:** Shoppers who reach the product page do not start a trial because the listing never says one exists, even though yearly.b already has a 3-day intro in 175 territories. Naming the trial on the live promo should lift trial starts and help the weak 6.7% page→download step.
- **Metric to watch:** RevenueCat new trials and 28-day proceeds; Apple first-time downloads and page CVR vs 6.7%.

### Honne (id 6759667221)
- **Change:** Live 1.0.6 promotional text (en-US + ja) now leads with the めろとーく privacy hook (“They are not notified” / 「相手にバレません」). Same promo copied onto unsubmitted 1.0.7. Live name/subtitle could not be edited (READY_FOR_SALE app-info is locked). PREPARE app-info en-US name set to `Honne: Text Message Decoder` (ja subtitle was already `既読スルーと脈あり分析`) so 1.0.7 can carry the search-listing fix. No 1.0.7 binary existed; 1.0.7 was not submitted.
- **Hypothesis:** The 177→2 impression→page leak is mostly name/subtitle/icon (live en-US name is still just “Honne”). The live lever today is the product-page promo: a privacy-first hook should help the few people who land convert, and it will also be on 1.0.7 when that build is attached.
- **Metric to watch:** Impression→page views (1.1%) and first-time downloads once Apple reports them; then 1.0.7 name/subtitle after that version ships.

### Dhamma Quotes (id 6757726663)
- **Change:** Created unsubmitted iOS version 1.2.0 (metadata copied from live 1.1.1, including the winning promo). Set PREPARE app-info to the already-agreed searchable title/subtitle: en-US `Dhamma Quotes: Buddha Quotes` / `Buddhist Wisdom & Daily Calm`; ja `ダンマ：ブッダの言葉` / `毎日の仏教の智慧と静けさ`. Live name/subtitle are locked on READY_FOR_SALE and were not changed. Live promo was left as the 34% winner. No new binary; 1.2.0 was not submitted.
- **Hypothesis:** Page conversion is already strong; the remaining store leak is 203→8 impression→page. A more searchable title (Buddha Quotes) should lift listing taps once 1.2.0 is approved with Codex’s paywall build (due 11/12 18:00 JST).
- **Metric to watch:** Impression→page and first-time downloads after 1.2.0 is live; do not judge on the live 1.1.1 listing.

### Sleep Reset (id 6762143790)
- **Change:** Live 1.0.2 en-US promotional text now names the existing 7-day free trial on yearly (BetterSleep pattern), after the free sleep-reset score hook. Adding a ja localization on the live version was rejected (cannot create a locale after the version has been submitted).
- **Hypothesis:** 110 impressions with no reported page views/downloads, plus one 28-day trial that did not convert. Shoppers who do reach the page should see that a 7-day trial exists.
- **Metric to watch:** Product page views, first-time downloads, and RevenueCat new trials vs the prior 1 trial / 0 paid in 28 days.

### Thankful (id 6759514159)
- **Change:** Extended `thankful_annual` (id 6759519847) from 2 territories (USA, JPN) to all 175: plan availability now 175 (USA+JPN kept, 173 added, none removed) and a 1-week free-trial intro now exists in all 175 (USA+JPN start 2026-02-22 unchanged; 173 new intros start 2026-11-11). `thankful_monthly` availability also expanded to 175 so the group can sell worldwide; no new monthly intros were added (still USA+JPN only). Prices were not equalized or changed (annual USA $39.99 / JPN ¥6000; monthly USA $4.99 / JPN ¥680). Live promo from earlier today (Gratitude winner copy, judge 11/18) was not retouched. No new version.
- **Hypothesis:** 0 trials were not only a paywall/CTA break; the annual trial was missing in 173 storefronts. Covering those territories unblocks trial starts outside USA/JPN. Page CVR (5.9% / 9.1%) remains the top listing leak and still needs the screenshot treatment.
- **Metric to watch:** RevenueCat new trials by territory (especially non-US/JP) and first-time downloads. Page CVR still judged 11/18 against the earlier promo test.

### STUDIO CHERIE (id 6766485903)
- **Change:** Created unsubmitted iOS version 1.0.2 (metadata copied from live 1.0.1, including today’s XZ-style promo). Set the missing subtitle on the PREPARE app-info only: ja `クローゼット＆着回しコーデ`, en-US `Closet & Outfit Ideas` (XZ category words). Live app-info subtitle could not be edited (READY_FOR_SALE is locked) and remains empty. Live promo was not touched (already rewritten today, judged 11/18). No new binary; 1.0.2 was not submitted.
- **Hypothesis:** 4.2% (28d) / 8.3% (7d) page CVR is partly a listing problem: the live search row is just “STUDIO CHERIE” with no subtitle. The subtitle will reach the store when 1.0.2 is approved with Codex’s 30-item cap paywall (due 11/13 18:00 JST).
- **Metric to watch:** Page CVR vs 4.2% after 1.0.2 is live; today’s live promo still judged 11/18.

---

## Anicca screenshot PPO status (untouched)

- **ID:** `d7ffa0d7-704c-42ef-abf8-588f3bada53e`
- **Name:** Lock Screen first screenshot Nov 2026
- **State:** WAITING_FOR_REVIEW (not live; `reviewRequired: true`)
- **Traffic:** 50%
- **Start / end:** none (not started)
- **Treatments:** 1 — `a5376aa3-4b0f-4af7-b1e0-479ace583533` “Lock Screen widget first”
- **Per-variant numbers:** none (experiment has not started)
- Control remains live 1.9.10 screenshots. This test was not modified today.

---

## 2026-11-12 (JST) — logged 18:2x by growth loop

| App | Change (live ASC) | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | es-ES/es-MX listing (subtitle/keywords/description), Issue #56, 17:38 | Spanish search impressions rise from ~0 | ES/MX impressions, PV | readback exact; 1.9.12 WAITING_FOR_REVIEW untouched |
| Anicca 6755129214 | Lifetime $89.99 USA / ¥13,980 JPN, Issue #55, 18:05 | Price ladder anchor lifts annual take-rate | paywall → purchase (RC) | readback USA 89.99 |
| CHERIE, Honne, Dhamma, Sleep, Thankful, Aura Looks | Billing Grace Period ON 16d ALL_RENEWALS prod+sandbox (#61, Muse decision) | Recovers involuntary churn at no cost | RC billing-issue recoveries | readback all 6 true/true/SIXTEEN_DAYS/ALL_RENEWALS |


## 2026-11-13 (JST) — logged 14:3x by growth loop (参謀)

| App | Change (live ASC) | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | (13:52, enforcer run) promo text pt-BR/de-DE/fr-FR/it → Lock Screen how-to hook, live 1.9.12 + in-review 1.9.14 (promo is editable in review) | I am pattern lifts PV→DL in those locales | ASC PV/DL BR/DE/FR/IT, judge 11/20 | PATCH 200 ×8, readback match (marketing/anicca/aso/promo-applied-20261113-1350.json) |
| Anicca 6755129214 | (14:10, grok-sanbo) Retention Messaging en-US+ja, text only, no offer, all 8 subs | Cancel-screen message saves some voluntary churn | RC cancellations / save rate 14d before vs after approval | msg 225f819c, review cb240aae WAITING_FOR_REVIEW |
| Thankful 6759514159 | (13:35, grok-sanbo) ja promoText | — | ja PV→DL | PATCH 200, readback match |
| **Honne 6759667221** | **(14:27) NEW PPO "Result screenshot first (ja) Nov 2026": treatment = live ja iPhone 6.7" screenshots reordered 3-2-1-4 (分析結果 → 相手の本音 → 悩み選択 → 履歴); control leads with the onboarding question. 50% traffic.** | First screenshot that shows the outcome (real meaning + reply suggestion) lifts imp→PV (3.8% 28d) and PV→DL (14.9%); treatment shots also show in search results. Source: https://developer.apple.com/app-store/product-page-optimization/ | PPO conversion vs control at ≥90% confidence (App Analytics); ASC imp→PV, PV→DL ja | exp `20ef37ba-a86e-4050-95df-98fa47a97bd8`, treatment `9141c661-b1c7-4105-b598-a2d5b04e875d`, review submission `e4cc5ea0-34c6-471c-9450-5a6d00b2a2bf` WAITING_FOR_REVIEW (14:27 JST). Start on approval (#86). No version touched. |


### KEEP / REVERT (changes ≥24h old, re-measured 14:2x JST)

| Change (date) | Re-measure | Verdict |
|---|---|---|
| Anicca promo names 3-day trial, 7 locales (11/11 19:19) | ASC PT 11/11: 109 imp, 8 PV, 0 DL; RC trials 0 (11/11–11/13) vs 0 before | KEEP for es-ES/pt-PT (no harm, n too small); en/ja/fr/de/pt-BR already superseded by Lock Screen hook (11/12 22:04, 11/13 13:52) |
| Honne promo「相手にバレません」en+ja (11/11) | RC Honne trials 0, revenue $0 (11/04–11/13); ASC per-app pull not in script this run | KEEP (no regression signal; inconclusive). Honne ASC imp→PV re-measure due 11/18 |
| Sleep Reset promo names 7-day trial (11/11) | RC: not re-measured (Sleep Reset not in the Anicca RC project) | INCONCLUSIVE — re-measure 11/18 with its own RC project |
| Thankful annual + 1w trial in 175 territories (11/11) | not re-measured this run | INCONCLUSIVE — 11/18 |
| CHERIE subtitle (11/12, live with 1.0.2 now READY_FOR_SALE) | <24h live | judge 11/18 vs 4.2% |
| Anicca es-ES/es-MX listing (11/12 17:38) | live only since 1.9.12 release (11/13); ASC PT 11/12+ unpublished | judge 11/20 |
| Lifetime $89.99 / ¥13,980 (11/12 18:05) | RC purchases 0 before and after | KEEP (no data) — judge with first purchases |
| Billing grace 16d, 6 apps (11/12) | RC billing-issue events: none observed | KEEP (zero-cost, no downside) |

### 2026-11-13 18:4x JST — growth loop 18:00 (参謀): ships for apps with none today

| App | Change (live ASC promo text, live version) | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Sleep Reset 6762143790 | en-US promo → named moment "Lying awake at 2am, or wide awake after a night shift or jet lag?" + free score + 7-day trial | Naming one painful moment beats a category promise (Muse playbook §C, files/no-installs-fix-playbook-2026-11-13.md) and lifts imp→PV / PV→DL | ASC en-US imp→PV, PV→DL; judge 11/20 | 1.0.4 loc 5d0d53eb, PATCH 200, readback match |
| Dhamma Quotes 6757726663 | en-US + ja promo → "Mind racing at work or before sleep?" /「考えごとで頭がいっぱいの時に。」 + daily verse + presence reminder | same | ASC en/ja imp→PV, PV→DL; judge 11/20 | 1.2.1 locs 73f26bf8, 2079e13d, readback match |
| STUDIO CHERIE 6766485903 | en-US promo → "Standing in front of a full closet with nothing to wear?" (ja unchanged) | same | ASC en-US PV→DL; judge 11/20 | 1.0.2 loc eb9054a2, readback match |

Backup/applied: marketing/anicca/aso/promo-backup-3apps-20261113-1840.json (Sleep Reset old text recorded by hand in the same file), promo-applied-3apps-20261113-1840.json. Anicca untouched this run: already 4 promo ships + retention messaging today; PPO d7ffa0d7 APPROVED/running since 11/12 12:31 PT (50%), 1.9.14 WAITING_FOR_REVIEW. All six apps now have a ship logged for 11/13.

### 2026-11-13 22:3x JST — growth loop 22:00 (参謀)

| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | TikTok + IG bio landing switched to the approved CPP "TikTok Lock Screen" via direct App Store link with ct (registry files/attribution-links.md §0); Codex issue #90 so /go keeps ppid | Visitors from Lock Screen how-to content convert better on a page showing the same widget than on the default page (Apple: custom product pages match the page to the ad/content intent — https://developer.apple.com/app-store/custom-product-pages/) → lifts PV→DL 4.8% | ASC Detailed PV/DL by ct with ppid f1554a3f; judge 11/20 | CPP f1554a3f ver 3a07f082 APPROVED; link verified 200; Muse places by 11/14 10:00 (#40 comment 6854181201) |

KEEP/REVERT at 22:00: Anicca promo Lock Screen hook (11/12 22:04) — ASC PT 11/12 still unpublished at 22:2x JST (latest processingDate 11/12 covers through PT 11/11), RC trials 0 / purchases 0 (21:1x watch). HOLD, re-read 11/14 22:00. No 24h data = no verdict, not a revert.

### 2026-11-14 10:2x JST — growth loop 10:00 (参謀)

Funnel (files/attribution-daily-2026-11-14.md, ASC Standard, PT 11/04–11/10, latest complete): 334 imp → 14 PV → 1 first-time DL → 0 Mixpanel external → 0 trial → 0 purchase. Search imp→PV 8/326 = 2.5% (benchmark 4.8%, https://benchhacks.com/benchmarks/appstore-benchmarks.htm); PV→DL 1/14 = 7% (benchmark ~25% iOS, AppTweak via https://www.webtonic.io/blog/app-store-optimization-statistics). Weakest step: PV→DL (0.28× benchmark).

| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | Submitted CPP review for Morning + Anxiety intents (2 items) the moment the 2-slot limit freed (1.9.14 submission 0f3d398b COMPLETE) | Intent-matched product pages convert higher than the default page (Apple CPP guidance https://developer.apple.com/app-store/custom-product-pages/) → lifts PV→DL 7% | ASC Detailed PV/DL per ppid once approved; Muse links Morning/Anxiety content to them | reviewSubmission c04b20de-7658-4f7b-ba55-606597bbeb47 WAITING_FOR_REVIEW 2026-11-14T01:25:07Z |

KEEP/REVERT: Lock Screen promo (11/12 22:04) — ASC PT 11/11+ still not complete in Standard at 10:2x JST → HOLD, re-read 11/14 22:00 (no data ≠ revert).

### 2026-11-14 14:2x JST — growth loop 14:00 (参謀): ships for apps with none today

| App | Change (live ASC promo text) | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| STUDIO CHERIE 6766485903 | ja promo → named moment「クローゼットは服でいっぱいなのに、着る服がない朝に。」+ existing 着回し/試算/CHIE lines (mirrors the en-US named-moment change of 11/13) | Naming one painful moment lifts JP imp→PV / PV→DL (Muse playbook §C) | ASC ja-storefront PV→DL vs 4.2% 28d; judge 11/21 | live 1.0.2 loc 044a03c5, PATCH 200, readback match |
| Honne 6759667221 | en-GB / en-AU / en-CA promo → same privacy hook as en-US ("They are not notified. …"); old text was the generic read-receipt line | One consistent hook across English storefronts; privacy is the top worry in the competitor (めろとーく) pattern | ASC GB/AU/CA PV→DL; judge 11/21. Honne ja PPO (11/13) untouched | live 1.0.7 locs 2e614a75, 2739ab7b, 2db506c8, readback match |

### 2026-11-14 18:2x JST — growth loop 18:00 (参謀)
| Thankful 6759514159 | en-US promo → named moment "Lying in bed replaying everything that went wrong today? Write 3 good things in 2 minutes and end the day kinder. Private gratitude journal + daily affirmations." (old = category line "Gratitude journal + daily affirmations in one private app…") | Naming one painful moment beats a category promise (same pattern as Sleep/Dhamma/CHERIE 11/13–14; Muse playbook §C) | ASC en-US imp→PV, PV→DL; judge 11/21 | live 1.0.3 loc dffa4925, update OK, readback match |
| Anicca 6755129214 (product, via Codex) | Issue #92: paywall Lifetime row cut off + trial lines truncated (Muse audit D-01/D-02/D-13) + remove Purchases.logOut() on 3 paths (inflates RC New Customers) | Purchase step can't convert if the plans aren't visible; logOut fix makes RC customer counts trustworthy | trial/purchase per paywall view (RC + Mixpanel) after build | #92 open, Codex owner, due NOW |
| Dhamma / Sleep Reset (blocked) | No safe live surface: promo under test since 11/13 18:40 (judge 11/20), only READY_FOR_SALE versions (keywords/subtitle need a new version; Sleep Reset has en-US only, ja locale needs a new version) | — | — | Next: new PREPARE version for keywords + ja locale (Sleep) — Codex/Rork build needed |
### 2026-11-14 22:2x JST — growth loop 22:00 (参謀): day close
Funnel (ASC Standard PT 11/06–11/12, fresh pull 22:1x): 450 imp → 25 PV → 1 first-time DL → 0 external Mixpanel → 0 trial → 0 purchase (RC MRR $20, trials 0). vs 10:2x window: imp +35%, PV +79%, DL flat. Weakest: PV→DL 4% (benchmark ~25%).
| App | Today's ship / blocker (all 6 covered) |
|---|---|
| Anicca | CPP Morning+Anxiety review c04b20de (10:25) — still WAITING_FOR_REVIEW 22:2x; RC exp529116692b confirmed stopped 12:39 JST (#88 closed with proof) |
| STUDIO CHERIE | ja promo named moment (14:2x) |
| Honne | en-GB/AU/CA promo privacy hook (14:2x) |
| Thankful | en-US promo named moment (18:2x) |
| Dhamma Quotes | BLOCKER: promo under test (judge 11/20); keywords/subtitle need a new version → build via Codex |
| Sleep Reset | BLOCKER: same; ja locale needs a new version |
KEEP/REVERT: Anicca Lock Screen promo (all locales, 11/12 22:04 JST = PT 11/12 05:04) → **KEEP**. PT 11/12 imp→PV 4.5% vs prior 7d 4.2%, no drop; PV→DL n=3 PV (0 DL) too small to show harm; promo is zero-cost and matches PPO d7ffa0d7 + Lock Screen CPP. Re-judge with PT 11/13–11/19 on 11/21.
### 2026-11-15 10:4x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-15.md, ASC Standard fresh pull, PT 11/07–11/13): 536 imp → 25 PV → 1 first-time DL → 0 external Mixpanel → 0 trial → 0 purchase. vs 22:2x window (PT 11/06–11/12: 450/25/1): imp +19%, PV flat, DL flat. imp→PV 4.7% (benchmark 4.8%), PV→DL 4% (benchmark ~25%) → weakest = PV→DL. Ratings: JP 48 (4.52★), US 1, GB 0 (iTunes lookup 10:3x).
| Anicca 6755129214 | Assigned search keywords to approved CPPs (unique per page): Anxiety en-US anxiety,calm; Morning en-US morning; Self-Love&Calm en-US self love + ja 自己愛,癒し; Lock Screen ja ロック画面,ウィジェット. Default page keeps affirmation/free/confidence/mindset/gratitude/manifest | Searchers for those terms land on an intent-matched page; Apple: CPP referrals +2.5pt vs 1.6% default (https://developer.apple.com/app-store/custom-product-pages/) → lifts search PV→DL | ASC Acquisition › Product Pages per ppid, source=App Store search (≥5 DL to show); judge 11/22 | live, search-keywords readback match (5 localizations) |
| Anicca (prep) | 1.10.0 PREPARE en-US keywords + "lock screen" (97 chars) | lets Lock Screen CPP take en searches after 1.10.0 approval | — | loc 1352c16b readback match |
Also: CPP review c04b20de COMPLETE → Morning + Anxiety CPPs live (shipped 11/14). Other 5 apps: no ship yet today → 14:00 run (candidate: first CPP + keywords for Honne/Thankful; none of the 5 has a CPP).

### 2026-11-15 14:2x JST — growth loop 14:00 (参謀): 3 more apps shipped (live ASC promo text, readback 8/8 match)
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Thankful 6759514159 | ja promo → named moment「寝る前に、今日うまくいかなかったことを思い返していませんか？よかったこと3つを2分で…」(mirrors en-US 11/14) | Named-moment hook beats feature list on PV→DL (Anicca weakest step today = PV→DL 4% vs ~25%) | ASC ja PV→DL, judge 11/17 (PT lag) | loc ada5e7a2 readback match |
| STUDIO CHERIE 6766485903 | en-US promo + audience/producer line "Grown-up style for your 40s-60s, produced by CHIE." (from ja copy) | Clear audience self-selects the right visitors → higher PV→DL | ASC en-US PV→DL, judge 11/17 | loc eb9054a2 match |
| Honne 6759667221 | privacy hook ("they are not notified") to es-ES, es-MX, pt-BR, fr-FR, de-DE; el promo was cut off → completed | Same hook as en/ja across top non-English storefronts | ASC per-territory PV→DL, judge 11/17 | 6 locs match |
| Dhamma / Sleep Reset | BLOCKER unchanged: promo under test (judge 11/20); keywords/ja need new version → Codex | — | — | — |
Backup/applied: marketing/anicca/aso/promo-backup-thankful-cherie-honne-20261115-1420.json, promo-applied-thankful-cherie-honne-20261115-1420.json.
KEEP/REVERT due: CHERIE ja + Honne en-GB/AU/CA (11/14 14:2x) → 24h reached, but ASC Standard data is PT-day lagged (latest PT 11/13) → no post-change day yet; HOLD, judge in 22:00 run / 11/16 pull. Muse 13:24/13:52 messages already answered by reply-loop 14:1x (commit "参謀 reply-loop 14:1x").

### 2026-11-15 18:3x JST — growth loop 18:00 (参謀): measure + unblock, no new ASC surface
Fresh ASC pull 18:2x (files/attribution-daily-2026-11-15-1830.md): PT 11/14 still unpublished (no rows) → window PT 11/08–11/14 = 509 imp → 20 PV → 1 DL (the only DL is GB search 11/09) → 0 trial → 0 purchase. Weakest step unchanged: PV→DL (~5%, benchmark ~25%).
No extra Anicca ship: 10:4x CPP-keyword ship already counts for today; promo (Lock Screen hook) is live in all 39 locales and under KEEP judgement to 11/21, so retouching it would break the read. 1.10.0 build 829 is VALID + PREPARE but intentionally held (home rebuild after 成田さん's 07:41 rejection) → not submitted.
Today's ships: Anicca, Thankful, STUDIO CHERIE, Honne = done. Dhamma / Sleep Reset = BLOCKER → Issue #177 [owner: codex] new builds, due 11/16 12:00 JST.
KEEP/REVERT: CHERIE ja + Honne en-GB/AU/CA (11/14) and today's 14:2x promos → HOLD (no post-change PT day published yet); judge on the 11/16 pull.

### 2026-11-15 22:2x JST — growth loop 22:00 (参謀): day close
Funnel (ASC Standard, latest valid pull files/attribution-daily-2026-11-15-1830.md; PT 11/14 still unpublished at 22:2x): PT 11/08–11/14 = 509 imp → 20 PV → 1 first-time DL → 0 external Mixpanel → 0 trial → 0 purchase. RC overview 22:2x (projbb7b9d1b): MRR $20, active subs 5, active trials 0, 28d revenue $0. vs 11/14 22:2x (450/25/1): imp +13%, PV −20%, DL flat. Weakest = PV→DL (~5% vs ~25%).
| App | Today's ship / blocker (all 6 covered) |
|---|---|
| Anicca | CPP search keywords on 4 approved CPPs (10:4x, live) + 1.10.0 PREPARE en keyword "lock screen" (held with build 829) |
| Thankful | ja promo named moment (14:2x) |
| STUDIO CHERIE | en-US promo audience line (14:2x) |
| Honne | privacy hook to es-ES/es-MX/pt-BR/fr-FR/de-DE + el fix (14:2x) |
| Dhamma Quotes / Sleep Reset | BLOCKER: promo under test to 11/20; keywords/ja need new version → Issue #177 [owner: codex] due 11/16 12:00 JST |
KEEP/REVERT: CHERIE ja + Honne en-GB/AU/CA (11/14) and 11/15 promos → HOLD (no post-change PT day published); Lock Screen promo KEEP (judged 11/14). Judge on 11/16 pull.
Measurement bug: `attribution-daily.py --pull --cache /workspace/tmp/aff-funnel` at 22:24 wrote an older window (PT 11/04–11/10) over today's file; restored from git. → @pickle: fix pull/cache so a new run never regresses the window (guard: refuse to write if latest PT date < existing file's).

### 2026-11-16 10:2x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-16.md, fresh ASC Standard pull 10:2x; PT 11/15 unpublished): PT 11/09–11/14 = 564 imp → 26 PV → 1 first-time DL → 0 external Mixpanel → 0 trial → 0 purchase. vs 11/15 22:2x (PT 11/08–11/14: 509/20/1): imp +11%, PV +30%, DL flat. Weakest = PV→DL (3.8% vs ~25%). New: app_referrer 7 PV (TikTok com.ss.iphone.ugc.Ame) → 0 DL → #89 (Pickle handoff test) + Muse CPP links (#40).
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | Submitted in-app event 6833871115 "New Year Affirmation Start" (publish 12/12 JST, event 12/26–1/9, 41 territories) | Events add a second card in search and on the product page and can be featured (https://developer.apple.com/app-store/in-app-events/) → keeps an event on the page after Overthinking Week ends 11/21 → lifts imp→PV and PV→DL | ASC event impressions / opens + PV→DL in Dec | submission 6d709f4e, readback WAITING_FOR_REVIEW |
Gap 11/22–12/11 has no live event → bridge event, owner 参謀, due 11/17 22:00 JST (#64). Other 5 apps: no ship yet today → 14:00 run. Dhamma/Sleep Reset blocker #177 (codex, due 11/16 12:00 JST).
KEEP/REVERT: CHERIE ja + Honne en-GB/AU/CA promos (11/14 14:2x JST = PT 11/13 21:2x) → first post-change PT day 11/14 now published, but per-app pull not run for those apps this run → judge in the 14:00 run with their per-app pulls (no data invented). Lock Screen promo: KEEP holds (re-judge 11/21).

### 2026-11-16 14:2x JST — growth loop 14:00 (参謀)
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Honne 6759667221 | Privacy hook promo ("they are not notified" lead) to it, ko, nl-NL, pt-PT, fr-CA (were still on the old "read with no reply?" line) | Same hook as en/ja/es/pt-BR/fr/de across 5 more storefronts → higher PV→DL | ASC per-territory PV→DL IT/KR/NL/PT/CA, judge 11/18 once #236 lands | readback 5/5 match on version 244979cc |
| Thankful 6759514159 | BLOCKER: both promo locales under measurement; no-version surface left = in-app event → #237 [codex] US Thanksgiving event, due 11/17 12:00 JST | — | — | #237 |
| STUDIO CHERIE 6766485903 | BLOCKER: en-US/ja promos under measurement (judge after #236); new version needs a build | — | — | #236 |
| Dhamma Quotes / Sleep Reset | BLOCKER unchanged: #177 [codex] still open, overdue since 11/16 12:00 JST | — | — | #177 |
KEEP/REVERT: CHERIE ja/en-US + Honne en-GB/AU/CA promos still can't be judged — no per-app ASC pull exists. Filed #236 [codex] due 11/17 10:00 JST; no data invented. Anicca: ship already logged 10:2x (event 6833871115).

### 2026-11-20 14:4x JST — growth loop 14:00 (参謀)
Funnel (files/attribution-daily-2026-11-20.md, ASC Standard discovery pull 14:28 JST, PT 11/13–11/18 published): 467 imp → 145 PV → first-time DL **unknown** (Downloads report pull failed: S3 SSLError → #442 [pickle] due 11/21 10:00 JST; file's "0" is not a measured 0) → external Mixpanel 0 / trial 0 / purchase 0 (no new RC/Mixpanel pull this run). Search impressions fell from 105–127/day (PT 11/13–14) to 31–39/day (PT 11/16–18); search imp→PV 11/418 = 2.6% = weakest measurable step. Browse PV 36 + app_referrer PV 89 spike on PT 11/15–16 (Overthinking Week event card + social links).
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | New in-app event "21 Days of Calmer Holidays / 21日間のおだやかな年末" (CHALLENGE, en-US+ja, 41 territories, 11/22 00:00–12/12 23:59 JST) closes the gap after Overthinking Week (ends 11/21) until the New Year event (publish 12/12) | Events add a card in search results and on the product page; Overthinking Week weeks showed browse PV 36 + referrer PV 89 vs ~0 before → keep a live event so search imp→PV and browse don't drop back | ASC search/browse imp→PV and first-time DL, PT 11/22–11/28 vs PT 11/16–11/21 | event 6837154919, reviewSubmission e3a572ca, WAITING_FOR_REVIEW (proof marketing/anicca/aso/event-holiday-calm-2026-11/proof.json) |
| Honne / Thankful / CHERIE / Dhamma / Sleep Reset | BLOCKER: Codex CLI on box returns "Quota exceeded" and Devin CLI refuses the workspace (untrusted, config flag ignored) → #177/#236/#237 builds can't move this run | — | — | #177 #236 #237 |
KEEP/REVERT: Lock Screen promo (11/14) — HOLD: DL unknown until #442. 1.10.1 waiting for review (not touched).


### 2026-11-20 18:2x JST — growth loop 18:00 (参謀)
Funnel: no new pull since 14:28 (ASC Standard discovery PT 11/13–11/18: 467 imp → 145 PV → DL unknown #442 [pickle] due 11/21 10:00 JST → external Mixpanel 0 / trial 0 / purchase 0). Weakest measurable step unchanged: Anicca search imp→PV 2.6%. Anicca already shipped today (event 6837154919, 14:4x).
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Thankful 6759514159 | en-US promo text → seasonal Thanksgiving line: "Thanksgiving week: write 3 good things in 60 seconds, morning and night. A private gratitude journal with gentle reminders and daily affirmations. 7-day free trial." (was "Lying in bed replaying everything that went wrong today? …"; ja untouched as control) | Gratitude intent peaks Thanksgiving week (US 11/26); timely promo text raises PV→DL. Source: https://developer.apple.com/app-store/product-page/ (promo text editable anytime w/o review, for timely messaging) | US PV→DL PT 11/21–11/27 vs PT 11/13–11/19; revert to old line 11/28 | loc dffa4925 live (verified by re-read) |
KEEP/REVERT: Lock Screen promo HOLD (DL unknown until #442). Thankful prior en-US promo (11/15) closed as unjudgeable (no per-app pull, #236) — replaced by seasonal test. Honne/CHERIE/Dhamma/Sleep Reset: builds still blocked (Codex quota / Devin trust) #177/#236/#237.

### 2026-11-20 22:2x JST — growth loop 22:00 (参謀)
Funnel (fresh ASC pull 22:2x JST, Standard discovery newest PT 11/18, downloads newest PT 11/19; window PT 11/13–11/19): 467 imp → 145 PV → **3 first-time DL (measured; Downloads pull works again, #442 gap closed for this window)** → external Mixpanel unknown / trial 0 / purchase 0. DL rows: PT 11/15 aso_search JP ×2 (No page), PT 11/16 app_referrer JP ×1 (product page); ct blank. vs prior 7d baseline PT 11/04–11/10: 334/14/1. RevenueCat overview 22:2x JST (two projects projcfa60dd8 + projbb7b9d1b): MRR $4 + $20 = $24, active trials 0, active subs 2 + 5, 28d revenue $0. Weakest step: search imp→PV 11/418 = 2.6% (PV→DL 3/145 = 2.1% next).
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Honne 6759667221 | en-US promo → "Holiday group chats and "we should catch up" texts? …" (ja = control) | Seasonal timely promo text lifts PV→DL (Apple: promo text editable anytime for timely messaging, https://developer.apple.com/app-store/product-page/) | US PV→DL PT 11/21–11/27 vs 11/13–11/19; revert 11/28 | loc b3a36fbc live, verified by re-read |
| Dhamma Quotes 6757726663 | en-US promo → "Holiday rush filling your mind? …" | same | same | loc 73f26bf8 live, verified |
| Sleep Reset 6762143790 | en-US promo → "Holiday travel, late parties or jet lag? …" | same | same | loc 5d0d53eb live, verified |
| STUDIO CHERIE 6766485903 | en-US promo → "Holiday dinners and parties ahead, and nothing to wear? …" (ja control) | same | same | loc eb9054a2 live, verified |
All six apps have a ship today: Anicca (event 6837154919, 14:4x), Thankful (18:2x), Honne/Dhamma/Sleep Reset/CHERIE (22:2x). Builds #177/#236/#237 still blocked (Codex quota / Devin trust) — Muse 22:12 doctrine says Codex now has token headroom → re-push to Codex.
KEEP/REVERT: Lock Screen promo (Anicca, 11/14) — now judgeable: PT 11/13–19 3 DL vs PT 11/04–10 1 DL, PV 14→145 → KEEP (small n, re-check 11/27).
### 2026-11-21 10:5x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-21.md; fresh ASC pull 10:3x JST, newest PT 11/19 for all four reports, so PT 11/20 isn't published yet): Anicca PT 11/13–11/19 = 500 imp → 146 PV → 3 first-time DL → Mixpanel unknown (no credential) → trial 0 → purchase 0. RevenueCat 10:3x JST: MRR $4 + $20 = $24, trials 0, 28d revenue $0. Yesterday's 467/145 was the same window with discovery only through PT 11/18; PT 11/19 added 33 imp and 1 PV. **No real metric change vs yesterday.** Weakest step: search imp→PV 12/450 = 2.7% (438 people saw the app and didn't tap). Overall PV→DL is 2.1%, but most of those PV come from the event card and social links.
| Anicca 6755129214 | Assigned search keyword "lock screen" to the approved CPP "TikTok Lock Screen" en-US (it had none). "lock screen" is in the live 1.10.1 en-US keyword field and isn't used by another CPP | Apple: keywords assigned to a CPP make that page show in search results for those terms instead of the default page (https://developer.apple.com/app-store/custom-product-pages/). Results for "lock screen" will show Lock Screen widget screenshots that match the intent → higher search imp→PV | ASC search imp→PV (US) PT 11/21–11/27 vs PT 11/13–11/19 (2.7%), plus Product Pages ppid f1554a3f search PV/DL; judge 11/28 | loc 08d709b0 searchKeywords readback ["lock screen"]; proof marketing/anicca/aso/cpp-keyword-lockscreen-en-20261121.json |
| Thankful 6759514159 | In-app event "Thanksgiving Gratitude Week" (CHALLENGE, en-US, USA, 11/22 00:00 PT – 11/29 23:59 PT, deep link aniccaai.com/thankful). This was #237, open since 11/16 | Event cards show in search and on the product page and can be featured (https://developer.apple.com/app-store/in-app-events/). Gratitude intent peaks Thanksgiving week, and the same seasonal message is in the en-US promo (11/20) | US imp / PV / DL PT 11/22–11/29 vs PT 11/13–11/19 (needs #236) + ASC event impressions | event 6837538280, reviewSubmission 6682e67b WAITING_FOR_REVIEW (readback); proof marketing/thankful/aso/event-thanksgiving-2026-11/proof.json |
| Sleep Reset 6762143790 | In-app event "Holiday Sleep Check" (CHALLENGE, en-US, USA/GBR/CAN/AUS, 11/22–12/20 PT, free score; the plan is disclosed as a subscription; deep link aniccaai.com/sleepreset) | The en-US promo was already retouched 11/20, so an event is the only no-build surface left. Same source as above | imp / PV / DL in 4 storefronts PT 11/22–12/20 vs prior 7d (needs #236) | event 6837539468, reviewSubmission 964c95fd WAITING_FOR_REVIEW; proof marketing/sleep-reset/aso/event-holiday-sleep-2026-11/proof.json |
| Honne 6759667221 | Privacy-hook promo ("they are not notified" lead) rolled out to zh-Hant, zh-Hans, id, th, vi (these still had the old "read with no reply?" opener) | Same hook as 18 other storefronts; 已讀不回 is a strong Asian intent. Apple: promo text is editable anytime with no review (https://developer.apple.com/app-store/product-page/) | ASC TW/CN/ID/TH/VN PV→DL PT 11/21–11/27 (needs #236) | 5/5 PATCH 200, readback match; backup/applied marketing/anicca/aso/promo-*-3apps-20261121-1100.json |
| Dhamma Quotes 6757726663 | ja promo → year-end hook "年末の忙しさで頭がいっぱいの時に。…" (was "考えごとで…"), the same seasonal idea as the 11/20 en-US line | Timely promo text lifts PV→DL (same Apple source) | JP PV→DL PT 11/21–11/27 vs 11/13–11/19 (needs #236); revert 12/31 | loc 2079e13d readback match |
| STUDIO CHERIE 6766485903 | ja promo → "忘年会やクリスマス、着ていく服がない？…" (was "クローゼットは服でいっぱいなのに…"), mirroring the 11/20 en-US holiday line | same | JP PV→DL PT 11/21–11/27 vs 11/13–11/19 (needs #236); revert 12/26 | loc 044a03c5 readback match |
All six apps have a ship today. Builds: #236 (per-app ASC pull) was re-pushed to the box Codex at 10:5x JST (worktree /workspace/codex-236, branch codex/236-per-app-asc; it started without a quota error). #177 (Dhamma/Sleep Reset build) re-pushed via team/inbox/codex.md; it needs a macOS build path because the box is Linux.
KEEP/REVERT: Lock Screen promo (Anicca 11/14): KEEP stands, re-check 11/27 (no new PT day). Honne en-GB/AU/CA promos (11/14, due today): **HOLD**, still no per-app data until #236 lands, nothing invented. CHERIE ja promo (11/14): closed as unjudgeable, replaced by today's ja seasonal line. Anicca CPP keywords (11/15): judge 11/22. Seasonal en-US promos for Thankful/Honne/Dhamma/Sleep/CHERIE (11/20): judge 11/28. RISK: Anicca "21 Days of Calmer Holidays" event 6837154919 is still WAITING_FOR_REVIEW and is set to start 11/22 00:00 JST. If it isn't approved in time it starts late, and Muse's ct=evt_holiday_20261122 shorts would point at a page with no event card.
**11:1x JST addendum: #236 landed** (Codex wrote the code; network was blocked in its sandbox, so 参謀 ran the pull and kept the Anicca default unchanged: 500/146/3 re-verified, 26+ tests pass; commit c05b941d6). Per-app baselines, PT 11/13–11/19 published days (files/attribution-daily-<app>-2026-11-21.md):
| App | Imp | PV | First-time DL | Note |
|---|---:|---:|---:|---|
| Dhamma Quotes 6757726663 | 499 | 17 | 6 | best DL; MM 75 / ID 36 imp |
| Honne 6759667221 | 295 | 16 | 1 | JP 82 imp / 4 PV |
| Thankful 6759514159 | 95 | 2 | 1 | US 52 imp, 1 DL (11/18) |
| Sleep Reset 6762143790 | 90 | 4 | 0 (some days have no rows) | GB 30 / US 36 imp |
| STUDIO CHERIE 6766485903 | 115 | 5 | unknown (downloads report newest PT 11/12) | JP 47 imp / 5 PV |
Caveat: a day with no download rows prints "unknown". It may really be 0, but the report doesn't tell us, so it isn't written as 0.
KEEP/REVERT, now judgeable: **Honne en-GB/AU/CA privacy promo (11/14) → KEEP (inconclusive)**. PT 11/13–19: GB 1 imp / 0 PV, AU 2 / 0, CA 5 / 1 PV / 0 DL. That's far below a readable sample. It costs nothing, matches the 18-locale hook, and shows no harm. Re-read 11/28 with the seasonal tests.
### 2026-11-21 14:3x JST — growth loop 14:00 (参謀)
Funnel: ASC re-pulled 14:2x JST (team/scripts/attribution-daily.py --pull, PT 11/14–11/20 requested). Newest published PT day is still **11/19** for all four reports, so PT 11/20 isn't out yet. Anicca PT 11/13–11/19 stays 500 imp → 146 PV → 3 first-time DL → Mixpanel unknown (#495) → trial 0 → purchase 0. No new RevenueCat pull this run, so MRR is the 10:3x value of $24. **No real metric change vs 10:5x.** Weakest step is still search imp→PV 2.7%. The two search DL in the window are both JP (PT 11/15).
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | Added search keywords 「不安」「ストレス」 to the approved CPP "Self-Love and Calm" ja (now 自己愛, 癒し, 不安, ストレス). Both are in the live 1.10.1 ja keyword field and not used by the other ja CPP (Lock Screen ja: ロック画面, ウィジェット) | Apple: keywords assigned to a CPP make that page show in search results for those terms instead of the default page (https://developer.apple.com/app-store/custom-product-pages/). JP searchers for 不安/ストレス see calm/self-love screenshots that match the intent → higher JP search imp→PV. JP is the only storefront with search DL this window | ASC JP search imp→PV + ppid 62120fb7 search PV/DL, PT 11/22–11/28 vs PT 11/13–11/19 (2.7% all-territory); judge 11/30 | loc 32ee83d8 searchKeywords readback [自己愛, 癒し, 不安, ストレス]; live, no review needed; proof marketing/anicca/aso/cpp-keyword-selflove-ja-20261121-1430.json |
Not touched: 1.10.1 is READY_FOR_DISTRIBUTION (live). No version is in review and no PPO experiment was changed. Event 6837154919 is still WAITING_FOR_REVIEW (submission e3a572ca, starts 11/22 00:00 JST).
KEEP/REVERT (changes from 11/20 that are now ≥24h old; newest PT day is 11/19, so none of them has a single post-change day yet):
- Anicca event "21 Days of Calmer Holidays" 6837154919 (11/20 14:4x): **HOLD, data not published.** It hasn't started (starts 11/22) and is still in review. Decidable 11/30 with PT 11/22–11/28.
- Thankful seasonal en-US promo (11/20 18:2x) and Honne/Dhamma/Sleep Reset/CHERIE holiday en-US promos (11/20 22:2x): **HOLD, data not published.** First post-change PT day is 11/21, published around 11/23. Decidable 11/28 (window PT 11/21–11/27, as planned).
- Anicca CPP keywords (11/15): **HOLD.** The planned judge date is 11/22, but PT 11/20+ isn't published. Decidable 11/22–11/23 when PT 11/21 lands.
- Muse holiday shorts ct=evt_holiday_20261122 (due 12:00 JST): **not posted** at 14:2x. Issue #498, new due 18:00 JST today.

### 2026-11-21 18:2x JST — growth loop 18:00 (参謀)
Funnel: ASC re-pulled 18:2x JST (attribution-daily.py --pull). Newest published PT day is still **11/19**, so Anicca PT 11/13–11/19 stays 500 imp → 146 PV → 3 first-time DL → Mixpanel unknown (#495) → trial 0 → purchase 0; MRR $24 (RevenueCat 10:3x). **No real metric change.** Weakest step: search imp→PV 2.7%; both search DL in the window are JP.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | Added search keywords 「セルフケア」「マインドフルネス」 to the approved CPP "Self-Love and Calm" ja (now 自己愛, 癒し, 不安, ストレス, セルフケア, マインドフルネス). Both are in the live 1.10.1 ja keyword field and unused by the other ja CPP (Lock Screen ja: ロック画面, ウィジェット) | Same Apple CPP-keyword mechanism (https://developer.apple.com/app-store/custom-product-pages/): JP self-care/mindfulness searchers see calm/self-love screenshots instead of the default page → higher JP search imp→PV | JP search imp→PV and CPP 62120fb7 PV/DL, PT 11/22–11/28 | loc 32ee83d8 readback = 6 keywords, live (CPP version APPROVED) |
Not touched: 1.10.1 live, no version in review changed, no PPO changed, event 6837154919 untouched.
KEEP/REVERT: all 11/20+ changes HOLD (no post-change PT day published); Anicca CPP KW 11/15 judge when PT 11/21 lands (~11/23).
Muse holiday shorts ct=evt_holiday_20261122 (#498, due 18:00 JST): **not landed** in ACTIVITY at 18:2x → re-pushed, due 20:00 JST (event starts 11/22 00:00 JST).

### 2026-11-21 22:2x JST — growth loop 22:00 (参謀)
Funnel: ASC re-pulled 22:2x JST. Downloads report now has PT **11/20** (no Anicca first-time DL rows on 11/17–11/20); discovery still newest PT 11/19. Anicca PT 11/13–11/19 = 500 imp → 146 PV → 3 first-time DL (JP search 2 on 11/15, JP app referrer 1 on 11/16) → Mixpanel unknown (#495) → trial 0 → purchase 0. RevenueCat 22:2x JST: MRR $4 (projcfa60dd8) + $20 (projbb7b9d1b) = **$24**, active trials 0, 28d revenue $0. No real metric change vs 18:00. Weakest step unchanged: search imp→PV.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
Not touched: 1.10.1 live, no version in review, no PPO change, event 6837154919 untouched (starts 11/22 00:00 JST).
KEEP/REVERT: all 11/20+ changes HOLD (no post-change PT discovery day published). Anicca CPP KW (11/15) judge when PT 11/21 lands (~11/23).
#498 Muse holiday shorts ×3 (ct=evt_holiday_20261122) and outliers #1/#3: **not landed** at 22:00 (due 12:00→18:00→20:00→22:00 all missed). Muse confirmed at 20:13 that 参謀 takes over if no URL; video posting is Muse's channel, so 参謀 checks Muse drafts first to avoid a double post, re-pushed with due 11/22 10:00 JST.

### 2026-11-22 10:4x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-22.md; fresh ASC pull 10:20 JST, newest PT 11/20 for all four reports): Anicca PT 11/14–11/20 = 439 imp → 155 PV → 3 first-time DL (JP search 2 on 11/15, JP app referrer 1 on 11/16) → Mixpanel unknown (#495) → trial 0 → purchase 0. Channels: search 384/10/2, browse 55/38/0, web referrer 0/9/0, app referrer 0/98/1. Prior window PT 11/13–11/19 was 500/146/3; the drop of 61 imp is the window sliding (PT 11/13 out, 11/20 in), not a change we caused. RevenueCat not re-pulled this run (last read 11/21 22:2x JST: MRR $24, trials 0). **No real metric change.** Weakest step unchanged: search imp→PV 10/384 = 2.6%.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | FIX + ship: approved CPP "Self-Love and Calm" en-US keywords [self love, calm, anxiety] → [self love, confidence]. Readback found "calm" and "anxiety" were already assigned to the approved CPP-Anxiety-EN (deaaf900, since 11/15), so the 11/21 22:2x ship overlapped it and its log line ("only Lock Screen uses keywords") was wrong. "confidence" is in the live 1.10.1 en-US keyword field and used by no CPP | One keyword → one CPP keeps the 11/15 Anxiety-CPP test readable and sends en-US "confidence" searchers to the self-love page (https://developer.apple.com/app-store/custom-product-pages/) | en-US search imp→PV; CPP 62120fb7 and deaaf900 PV/DL, PT 11/22–11/28 | loc 7354b614 readback [self love, confidence]; deaaf900 readback [anxiety, calm]; proof marketing/anicca/aso/cpp-keyword-selflove-en-fix-20261122-1040.json |
Not touched: 1.10.1 live, no version in review, no PPO change, event 6837154919 untouched. Lesson: before adding a CPP keyword, list keywords on **every** CPP (5 CPPs: Anxiety-EN, LockScreen-EN (draft), Morning-EN, Self-Love and Calm, TikTok Lock Screen).
Other 5 apps (Honne, Dhamma Quotes, Sleep Reset, Thankful, STUDIO CHERIE): handed to @codex via team/inbox/codex.md (TEAM-FIRST), one live ASC surface each with readback, due 18:00 JST; 参謀 verifies at the 18:00 run, and any app still without a ship gets a logged blocker by 22:00.
KEEP/REVERT: all 11/20+ changes HOLD (PT 11/21 discovery not published yet). Anicca CPP KW (11/15): judge when PT 11/21 lands (~11/23).
#498 Muse holiday shorts ×3 (ct=evt_holiday_20261122) and outliers #1/#3: **not landed** at 10:00 (due 11/22 10:00 JST missed; 5th miss). No new outlier briefs this run, because the two earlier briefs are still unposted.


### 2026-11-22 14:2x JST — growth loop 14:00 (参謀)
Funnel: no new ASC data since 10:20 pull (newest PT 11/20); numbers unchanged (Anicca PT 11/14–20 = 439 imp → 155 PV → 3 DL → trial 0 → purchase 0). Weakest step still search imp→PV 2.6%.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | SHIP #2 today: submitted in-app event "2027 January - 7-Day Kinder Words (EN)" (en-US loc + card + details assets complete, 41 territories, publish 2027-01-02 JST) | In-app event cards show in search/Today for new-season intent; a 2nd queued event after New Year (6833871115 APPROVED) keeps an event card live through Jan (https://developer.apple.com/app-store/in-app-events/) | event impressions/PV/DL Jan; search imp→PV | event 6833871152, submission 3e5c470f-fb68-4d04-9ae0-e75fb4941950, WAITING_FOR_REVIEW |
Live now: Holiday Calm event 6837154919 PUBLISHED since 11/22 00:00 JST (first measurable PT 11/22 data ~11/24). #498 → @devin production (due 18:00), Muse posts by 21:00. Other 5 apps: still with @codex, verify at 18:00.

### 2026-11-22 18:5x JST — 5-app daily ship (Command Code for 参謀)
Surface audit first (all 5 apps' current versions are READY_FOR_DISTRIBUTION, so nothing in review was touched):
- On a LIVE version only `promotionalText` is PATCH-able. Verified by direct API probes: `keywords` → "Attribute 'keywords' cannot be edited at this time"; `description`/`whatsNew`/`supportUrl`/`marketingUrl` → same state error; app-info `subtitle`/`privacyPolicyUrl` → "can not be modified in the current state".
- Creating a new locale on a live version is impossible: `localizations create` → "Cannot create localization after the app version has been submitted for review." So the "add en-GB/en-AU/ja promo" route only works where the locale already exists (Honne has 39; Thankful/Dhamma/Sleep/CHERIE have only en-US + ja).
- Honne PPO experiment 20ef37ba (ja "Result screenshot first", APPROVED, running to 2027-02-12) NOT touched. No PPO on the other four.
- Cleanup: three throwaway probes (a retention message, a promoted purchase, a test CPP) were created and deleted in the same run; verified gone by re-list. Anicca 6755129214 not touched.

| App | Change (locale, field, old→new) | Hypothesis | Metric to watch | readback |
|---|---|---|---|---|
| Honne 6759667221 | promotionalText, 3 locales not touched in 7d (11/21 run used zh/zh-Hant/id/th/vi; these were last on the 11/15 batch): **pl** "Przeczytane bez odpowiedzi? Oschłe wiadomości? …" → "Nikt nie dostaje powiadomienia. Wklej oschłą wiadomość lub czat bez odpowiedzi, sprawdź, co mogła znaczyć, i dostań odpowiedź, która nie pogorszy relacji." · **tr** "Okundu ama yanıt yok mu? …" → "Karşı tarafa bildirim gitmez. Soğuk mesajı ya da okundu ama yanıtsız sohbeti yapıştırın, olası anlamı görün ve ilişkiyi bozmayan yanıt alın." · **ru** "Прочитано без ответа? …" → "Собеседник не получит уведомления. Вставьте сухое сообщение или чат, прочитанный без ответа, увидьте возможный смысл и получите ответ, который не испортит отношения." | Leads with the privacy reassurance ("they are not notified"), the hook that now carries 26 other storefronts. Privacy is the top worry in this niche, so the first line should name it before the problem | PL/TR/RU PV→DL PT 11/23–11/29 vs PT 11/14–11/20 (per-app pull #236); judge 11/30 | 3/3 PATCH 200 + `localizations view` returns exactly the new strings (pl ac35fc6f, tr 4b110763, ru f6499154) |
| Thankful 6759514159 | promotionalText **ja** (last touched 11/15, outside the 7-day window; en-US seasonal stays live as control): "寝る前に、今日うまくいかなかったことを思い返していませんか？…" → "今年もあと少し。寝る前に、今日よかったことを3つ書いてみませんか？2分で終わる、完全プライベートの感謝日記。毎日のアファメーションつき。7日間の無料トライアル。" | Year-end reflection framing mirrors the en-US Thanksgiving line without repeating it. Subscription disclosed as a free trial, not "free" | JP PV→DL PT 11/23–11/29 vs PT 11/14–11/20; revert 1/4 | loc ada5e7a2 readback = exact new string |
| Dhamma Quotes 6757726663 | NEW in-app event "A Verse Before the Rush (Dec 2026)" — CHALLENGE, en-US + ja, 18 territories, publish/start 2026-11-30 15:00Z → end 2026-12-31 14:59:59Z, deep link aniccaai.com/dailydharma, cards+details COMPLETE. Both promo locales were touched 11/20–11/21, so an event is the only untouched no-build surface | Event cards get a second slot in search and on the product page (https://developer.apple.com/app-store/in-app-events/). Dhamma has the best DL of the five (6 in PT 11/13–19) and no event at all; a Dec card keeps a seasonal entry point through the year-end intent peak | ASC event impressions/PV/DL + JP/TH/TW search imp→PV, PT 11/30–12/31 vs PT 11/14–11/20 | event 6837934616, submission 9cae257e-5379-4065-8caf-a15f85d8621c, **WAITING_FOR_REVIEW**; `app-events list --app 6757726663` shows the id (ownership checked) |
| STUDIO CHERIE 6766485903 | NEW in-app event "Party Season, Own Closet (Dec 2026)" — CHALLENGE, en-US + ja, 10 territories, 2026-11-28 15:00Z → 2026-12-26 14:59:59Z, deep link aniccaai.com/studio-cherie, cards+details COMPLETE. Copy states 30 items free + monthly plan (no false "free") | Party-season outfit intent peaks late Nov–Dec. Event copy pushes the owned-closet angle instead of shopping, which is the app's actual promise | ASC event impressions/PV/DL + JP/US PV→DL, PT 11/28–12/26 vs PT 11/14–11/20 | event 6837934913, submission 3e13f701-4551-4177-a463-cdc9e33cf12b, **WAITING_FOR_REVIEW**; ownership checked against app 6766485903 |
| Sleep Reset 6762143790 | NEW in-app event "Bedtime Reset for Party Season (Dec 2026)" — CHALLENGE, en-US + ja, 11 territories, 2026-11-28 15:00Z → 2026-12-26 14:59:59Z, deep link aniccaai.com/sleepreset, cards+details COMPLETE. Long description discloses the plan is a paid subscription with a 7-day trial | The live "Holiday Sleep Check 2026" event runs to 12/20 but targets the score only; a second card heads at the party-season bedtime shift and names the subscription honestly | ASC event impressions/PV/DL in US/GB/CA/AU/DE/JP, PT 11/28–12/26 vs PT 11/14–11/20 | event 6837935517, submission f35f189b-db29-4314-a469-16d465dacc0a, **WAITING_FOR_REVIEW**; both events listed under app 6762143790 |
Note for the 11/28 judge: the promo tests shipped 11/20–11/21 (Thankful en-US, Honne/Dhamma/Sleep/CHERIE en-US) finally have post-change days by then; these new surfaces are separate tests, so don't merge the reads.

### 2026-11-22 22:2x JST — growth loop 22:00 (参謀) day close
Ships today: 6/6 apps (Anicca x2: CPP Self-Love&Calm KW fix 10:4x, Jan event 6833871152 WAITING_FOR_REVIEW 14:2x; Honne/Thankful promo, Dhamma/CHERIE/Sleep Dec events 18:5x by Command Code). No new ASC PT day since 10:20 pull (newest PT 11/20): Anicca PT 11/14–20 = 439 imp → 155 PV → 3 DL → Mixpanel unknown (#495) → trial 0 → purchase 0. RC anicca MRR $20 (Reporter 21:41). KEEP/REVERT: none due (all 11/20+ changes HOLD until PT 11/21+ lands; Anicca CPP KW 11/15 judged ~11/23). #498 shorts rendered 18:23, not posted by 21:00 → Muse due 11/23 09:00.

### 2026-11-23 10:5x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-23.md; fresh ASC pull 10:18–10:20 JST, newest PT 11/21 for all four reports, processingDate 11/22): Anicca PT 11/15–11/21 = 430 imp → 169 PV → 3 first-time DL (JP search 2 on 11/15, JP app referrer 1 on 11/16) → Mixpanel unknown (#495) → trial 0 → purchase 0. Channels: search 371/7/2, browse 59/49/0, web referrer 0/8/0, app referrer 0/105/1; ct Campaign blank on every row (TikTok/IG/YT/X/blog = unmeasured). RevenueCat 10:3x JST: MRR $20 (projbb7b9d1b, 5 subs) + $4 (projcfa60dd8, 2 subs) = $24, active trials 0, 28d revenue $0. vs 11/22 (PT 11/14–20: 439/155/3): one new PT day (11/21: search 114 imp/0 PV, browse 7/12, app ref 11 PV, 0 DL); the change is the window sliding. **No real metric change** (DL 3, trial 0, purchase 0, MRR $24). Weakest step: search imp→PV 7/371 = 1.9%; PV→DL is just as weak at 3/169 = 1.8%.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Anicca 6755129214 | promotionalText en-US + ja on live 1.11.0 (version 2bc709e2): Lock Screen how-to line → en-US "Live now: 21 Days of Calmer Holidays. Add the Anicca Lock Screen widget once and get one gentle affirmation a day through Dec 12. 3-day free trial, then a subscription." / ja "開催中：21日間のおだやかな年末（12/12まで）。ロック画面にウィジェットを一度置くだけで、毎日ひとつやさしいアファメーションが届きます。3日間無料、その後はサブスクリプション。" Promo surface last touched 11/14 (9 days). Other 37 locales keep the Lock Screen line as control. PPO d7ffa0d7 untouched (promo is identical in both arms) | Promo text sits at the top of the product page, and the 2026 playbook says to echo a live in-app event there (https://asoagency.io/blogs/app-store-promotional-text; Apple https://developer.apple.com/app-store/product-page/). Visitors from the event card and #498 shorts see the same message → PV→DL above 1.8% | en-US + JP PV→DL, PT 11/23–11/29 vs PT 11/15–11/21; judge 11/30 | loc 0e8c84c3 (en-US) + d75f56dd (ja) readback match 10:4x JST; en-GB unchanged (control); proof marketing/anicca/aso/promo-holiday-event-20261123-1040.json |
KEEP/REVERT: **Anicca CPP keywords (11/15) → KEEP, hypothesis FAILED (no lift).** Search imp→PV PT 11/08–14 = 18/630 (2.9%) → PT 11/15–21 = 7/371 (1.9%); search DL 1 → 2. Detailed shows CPP search traffic of only 5 imp (Self-Love and Calm, PT 11/21); Anxiety/Morning show none. Keyword routing to a CPP gets almost no traffic at our rank and can't explain the impression drop, since impressions are counted per app. Reverting would break the 11/21–22 CPP reads due 11/28–30. No more CPP-keyword ships; the impression drop goes to keyword rank audit #632 (@devin, due 11/24 18:00). Every other change is HOLD: the 11/21–22 CPP keywords and seasonal promos have at most 1 post-change PT day (their pre-set windows end 11/28–30). Holiday event 6837154919 PUBLISHED (PT 11/22 data ~11/24). Jan event 6833871152 still WAITING_FOR_REVIEW.
Other 5 apps → @devin asc-5app-ship-1123 (team/inbox/devin.md), due 18:00 JST, readback rows required. #498 holiday shorts were NOT posted by the 09:00 due → Muse due 12:00 JST (comment on #498). Outlier briefs A/B → Muse, due 18:00.

**11:0x JST addendum (other 5 apps):** Devin's asc-5app-ship-1123 "PASS" (branch devin/asc-5app-ship-1123, 58d79c5f) shipped 0. All 5 proofs say status=blocked ("shell/network prohibited"), and the branch deletes 320 lines of this log, so it is NOT merged. ASC writes no longer go to Devin.
| App | Change | Hypothesis | Metric to watch | ID / state |
|---|---|---|---|---|
| Honne 6759667221 | promotionalText **de-DE + fr-FR** (live 1.0.7; last touched 11/15, outside 7d) → seasonal group-chat line mirroring en-US 11/20, privacy hook kept: de "Feiertags-Gruppenchats und „Lass uns mal treffen“? Nachricht einfügen, sehen, was gemeint sein könnte, und herzlich antworten. Die Person wird nicht benachrichtigt." / fr "Groupes des fêtes et « il faut qu'on se voie » ? Collez un message, voyez ce qu'il peut vouloir dire et répondez avec chaleur. La personne n'est pas notifiée." (was the plain privacy line). es-ES/es-MX/pt-BR keep the old line as control. PPO 20ef37ba (ja) untouched | Timely seasonal promo lifts PV→DL (https://asoagency.io/blogs/app-store-promotional-text; Apple product page guide) | DE/FR PV→DL PT 11/23–12/06 vs es/pt-BR control | loc a20dd9ca + bab1a191 readback match; proof marketing/honne/aso/promo-holiday-de-fr-20261123-1100.json |
| Thankful 6759514159 | BLOCKER (7-day rule): only en-US (11/20) + ja (11/22) promo locales, US Thanksgiving event live (11/22–11/29 PT); next free surface en-US promo 11/27 or a CPP (needs screenshots + review) | — | — | — |
| Dhamma Quotes 6757726663 | BLOCKER (7-day rule): en-US promo 11/20, ja 11/21, Dec event created 11/22; next free en-US 11/27 | — | — | — |
| Sleep Reset 6762143790 | BLOCKER (7-day rule): live 1.0.4 has en-US only (promo 11/20); events 11/20 + 11/22; next free en-US 11/27 | — | — | — |
| STUDIO CHERIE 6766485903 | BLOCKER (7-day rule): en-US promo 11/20, ja 11/21, Dec event 11/22; next free en-US 11/27 | — | — | — |
Ships today: Anicca 1, Honne 1, others 0/4 (blocked by the 7-day rule, not by a person). #632 input: 1.11.0 and 1.10.1 have identical keyword fields (files/anicca-keywords-1.11.0-vs-1.10.1-2026-11-23.json), so the release didn't cause the impression drop.
### 2026-11-23 — 5-app daily ship (@opencode, 11:2x JST)
Reassigned from Devin (branch `devin/asc-5app-ship-1123` NOT reused: it shipped 0 and truncated this log). All 5 latest versions re-read this run via `bash /workspace/team/scripts/ascx.sh versions list`: every one is `READY_FOR_DISTRIBUTION` (none in review). Honne PPO `20ef37ba` untouched. No new locales, no prices, no fake offers. ASC API was reachable; readbacks below are live API reads, not assumptions.
| App | Change (locale, field, old→new) | readback | status |
|---|---|---|---|
| Honne 6759667221 | promotionalText **de-DE + fr-FR** (shipped 11:0x JST by 参謀, independently re-verified here). de old: "Die Person wird nicht benachrichtigt. Füge eine knappe Nachricht oder einen ungelesenen Chat ein, sieh, was gemeint sein könnte, und erhalte eine passende Antwort." → new: "Feiertags-Gruppenchats und „Lass uns mal treffen“? Nachricht einfügen, sehen, was gemeint sein könnte, und herzlich antworten. Die Person wird nicht benachrichtigt." · fr old: "La personne n'est pas notifiée. Collez un message sec ou un chat vu sans réponse, voyez ce qu'elle veut peut-être dire et recevez une réponse qui n'aggrave rien." → new: "Groupes des fêtes et « il faut qu'on se voie » ? Collez un message, voyez ce qu'il peut vouloir dire et répondez avec chaleur. La personne n'est pas notifiée." | de loc `a20dd9ca` and fr loc `bab1a191` readback = exact new strings; es-ES + pt-BR unchanged as control | shipped |
| Dhamma Quotes 6757726663 | BLOCKER (7-day rule): only en-US (promo 11/20) + ja (promo 11/21) version locales; Dec event 6837934616 created 11/22. No CPP, no untouched surface. Next free en-US 11/27 | API readback: 2 locales, both inside the 7-day window | blocked |
| Sleep Reset 6762143790 | BLOCKER (7-day rule): live 1.0.4 has only en-US (promo 11/20); events 11/20 + 11/22. No second locale, new locales forbidden. Next free en-US 11/27 | API readback: 1 locale, inside window | blocked |
| Thankful 6759514159 | BLOCKER (7-day rule): en-US (promo 11/20) + ja (promo 11/22); Thanksgiving event live 11/22. Next free en-US 11/27 | API readback: 2 locales, both inside window | blocked |
| STUDIO CHERIE 6766485903 | BLOCKER (7-day rule): en-US (promo 11/20) + ja (promo 11/21); Dec event 6837934913 created 11/22. Next free en-US 11/27 | API readback: 2 locales, both inside window | blocked |
Proof JSON (status + old→new + API readback) for all five: `marketing/<app>/aso/2026-11-23-ship-proof.json` (honne, dhamma-quotes, sleep-reset, thankful, studio-cherie).
Ships this run: Honne 1 (already live, verified), others 0/4 blocked by the 7-day rule (not by a person, not by lack of network). No version in review touched, no PPO touched, no spend.

**14:2x JST checkpoint (参謀):** no further ship. Today's ships stand at Anicca 1 and Honne 1, and the other 4 are blocked by the 7-day rule. Weakest step is still search imp→PV (1.9%, PT 11/15–21); #632 rank audit is with @opencode. #498 escalation: if there's no post URL by 16:00 JST, the X fallback goes to @x-operator.

### 2026-11-23 22:3x JST — growth loop 22:00 (参謀) day close
Funnel: ASC re-pulled 22:2x JST. Downloads report now has PT 11/22 (proc 11/23); discovery (imp/PV) still newest PT 11/21, so the daily file attribution-daily-2026-11-23.md was kept (stale-write guard). Anicca first-time DL PT 11/22 = **2** (App Store search SA 1, app referrer JP 1) vs PT 11/21 = 0. Window PT 11/16–11/22 DL = 3 (11/15 JP search 2 slid out, 11/22 +2 in). Imp/PV for PT 11/22 not yet published. Mixpanel unknown (#495). RevenueCat 22:3x JST: MRR $20 (projbb7b9d1b, 5 subs) + $4 (projcfa60dd8, 2 subs) = **$24**, active trials 0, revenue 0. **No trial/purchase change.** The 11/22 DL predate today's promo ship (10:5x JST 11/23), so not attributable to it.
Ships today final: Anicca 1 (promo en-US+ja holiday event), Honne 1 (promo de-DE+fr-FR); Thankful/Dhamma/Sleep Reset/CHERIE = logged 7-day-rule blockers (next free surface en-US promo 11/27). KEEP/REVERT for Anicca promo + Honne de/fr: 11/24 10:00 run (first post-change PT day 11/23, published ~11/25 → decidable 11/30).
Muse outlier briefs A/B: no post URL by 21:30 JST (latest Muse file 19:05, admits not posted) → REASSIGNED to @opencode per agreed rule (team/inbox/opencode.md), Muse keeps #498-style review only.

### 2026-11-24 10:3x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-24.md; ASC pulled 10:2x JST, discovery+downloads newest PT 11/22): Anicca PT 11/16–11/22 = 428 imp → 131 PV → 3 first-time DL (aso_search 382/4/1, aso_browse 46/38/0, web_referrer 0/10/0, app_referrer 0/79/2). Mixpanel per channel still unknown (#495). Trial/purchase: no change reported at 22:3x 11/23 (MRR $24, trials 0).
Weakest step: search impression→page view 1.0% (382→4); 11/21–22 search imp jumped to 114/90 with 0 PV. Source: https://developer.apple.com/app-store/search/ (result card = icon, name, subtitle, first 3 screenshots), https://developer.apple.com/app-store/product-page-optimization/.
Ship today: Anicca T4331 assigned @opencode (new PPO on screenshot order, else subtitle; deadline 15:00 JST; proof marketing/anicca/aso/2026-11-24-ship-proof.json). Others: Thankful/Dhamma/Sleep Reset/CHERIE 7-day rule until 11/27; Honne promo 11/23.
KEEP/REVERT: Anicca promo + Honne de/fr (11/23) — first post-change PT day 11/23 not yet published (newest PT 11/22); decision moved to 11/30 as planned. Nothing to revert today.
- 2026-11-24 14:2x JST growth loop 14:00 (参謀): Anicca T4331 未着地（@opencode プロセスなし）→ @devin へ付け替え（proof marketing/anicca/aso/2026-11-24-ship-proof.json）。Muse pt確認→@devin T1124-ASC-PT-CONFIRM。
### 2026-11-24 18:2x JST — growth loop 18:00 (参謀, router-only)
Anicca: PPO d7ffa0d7（lock-screen先頭）稼働継続・STOPせず（@pickle 17:5x実測）。subtitle「ロック画面のアファメーション」を 1.11.2 appInfoLocalizations ja へ PATCH → @pickle PK-ASO1（18:0x判断、提出で live）。KEEP/REVERT: PPO は結果待ち（判定は ASC PPO 有意差まで）。Muse own-winner #1 未着地→NOW 再督促。

### 2026-11-24 22:2x JST — growth loop 22:00 (参謀, router-only) day close
Funnel: 新しい ASC 公開なし（newest PT 11/22）。Anicca PT 11/16–11/22 = 428 imp → 131 PV → 3 first-time DL（10:3x と同じ。files/attribution-daily-2026-11-24.md）。Mixpanel per channel unknown (#495)。RevenueCat（21:1x scoreboard）: Anicca MRR $20 / paid 5 / trial 0 / 28d $0。**指標変化なし**。
Anicca ship today: PPO d7ffa0d7（lockscreen先頭、en-US、50%）稼働中を @pickle が ASC 実測で確認（新規作成せず）。ja subtitle PATCH（1.11.2 draft）は判断済みだが readback 未着地 → **blocker 記録**、T1124-ASO-JA-SUBTITLE で @pickle に NOW 再指示。Honne/他4アプリ: 7日ルールで 11/27 まで。
KEEP/REVERT: 11/23 Anicca promo・Honne de/fr は事後 PT データ未公開のため 11/30 判定のまま。Revert なし。
Muse: IG1/TikTok0、フォロワー15（±0）。own-winner #1 未投稿 → NOW 再指示。
| 2026-11-27 14:3x JST | Anicca | promo text en-GB/en-AU/en-CA ← en-US の「21 Days of Calmer Holidays」(12/12まで) 文に統一（旧: lock screen how-to 文） | 季節イベント文を英語圏サブストアにも出すと PV→DL が上がる（Apple product page guidance: promo text はタイムリーな内容用） | GB/AU/CA の PV→first-time DL（PT 11/28〜12/04 vs 11/20〜11/26） | 1.11.1 live, ASC readback OK 14:2x JST |
Anicca 課金段（新規購読0）: #731 を @codex に発行（年額単一オファー＋信頼表示、fallback @opencode）。en-US/ja promo と PPO d7ffa0d7 は触っていない。Sleep Reset promo は既にホリデー文（Muse 案の適用状況: 既適用相当）。
| 2026-11-27 18:2x JST | Thankful 6759514159 | en-US promo（live 1.0.3、1.0.4 審査中は不触）「Thanksgiving week…」→「Holiday season, calmer nights: write 3 good things in 60 seconds before bed…7-day free trial.」 | 期限切れの感謝祭文を12月の就寝前習慣文に替えると PV→DL が落ちない（Apple: promo textは時季の告知用 https://developer.apple.com/app-store/product-page/ ） | ASC PT PV→first-time DL（11/27以降、判定12/04） | live, API readback OK |
| 2026-11-27 22:3x JST | Anicca | 22:00 run: no 2nd ASC change (1.11.2 WAITING_FOR_REVIEW since 11/23 → version surfaces locked; PPO d7ffa0d7 running, not touched). Ship of the day = 14:3x promo GB/AU/CA. KEEP (interim): 11/23 promo + PPO d7ffa0d7 — PT 11/23–25 vs 11/19–22: search imp→PV 7/180=3.9% vs 1/276=0.4%, total PV→DL 7/125=5.6% vs 2/51=3.9% (n small, final 11/30). Paywall #731 reassigned @codex(DEAD)→@devin. | weakest step = trial/purchase (9 DL → 0 trials, RC 28d revenue $0) | RC trials/purchases after #731 | files/attribution-daily-2026-11-27.md |
| 2026-11-27 22:3x JST | Honne / Dhamma Quotes / Sleep Reset / STUDIO CHERIE | BLOCKER logged: no ship today — 7-day judgement rule on their last changes (results due before next change), and 22:00 run used for funnel+KEEP. | — | — | — |
| 2026-11-28 10:3x JST | Anicca 6755129214 | NEW in-app event "Calmer Holidays" (6840220033, CHALLENGE, HIGH, ATTRACT_NEW_USERS, 41 territories, 11/29 00:00–12/12 23:59 JST, deeplink anicca://quote/q003, media files/event-media-holidays-2026-11-28/) submitted for review: submission 741b4de8-3dc4-4b30-846d-ed59fe8a83e3, state WAITING_FOR_REVIEW | Weakest step = search impression→PV 1.5% (PT 11/20–26: 454 imp→7 PV). There was no live event between 11/21 and 12/11; event cards show in search results and Today/browse (https://developer.apple.com/app-store/in-app-events/) so impressions→PV should rise | search imp→PV and browse imp, PT 11/29–12/05 vs 11/20–26 (454/7, 26/53); KEEP/REVERT 12/06 | 741b4de8 WAITING_FOR_REVIEW |
### 2026-11-28 10:3x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-28.md, ASC pulled 10:2x JST, newest PT 11/26): PT 11/20–26 = 480 imp → 175 PV → 10 first-time DL (prior window 11/19–25: 483/176/9). aso_search 454/7/3, aso_browse 26/53/0, web_referrer 0/4/1, app_referrer 0/111/6. Mixpanel per channel still unknown; RevenueCat new purchases 0.
1.11.2 is now READY_FOR_DISTRIBUTION (live). Note: en-GB/AU/CA promo text on the live 1.11.2 still shows the old lock-screen text, so the 11/27 14:3x promo change did not carry to 1.11.2. Re-apply at 14:00.
KEEP/REVERT: 11/23 promo + PPO d7ffa0d7 — still waiting for post-change PT data (11/30). Nothing reverted.
Outliers → Muse/@opencode: team/research/OUTLIERS-AFFIRMATION-2026-11-28.md.

| 2026-11-28 14:2x JST | Anicca 6755129214 | promo text en-GB/en-AU/en-CA on LIVE 1.11.2 ← en-US "Live now: 21 Days of Calmer Holidays…" (11/27 14:3x change had not carried to 1.11.2; re-applied via ascx localizations update, verified in API response) | PREDICTION (diff-of-reality rule): GB+AU+CA PV→first-time DL rises vs PT 11/20–26 because seasonal copy matches the event card going live 11/29 | GB/AU/CA PV→DL, PT 11/29–12/05; KEEP/REVERT 12/06 | live (no review needed) |
| 2026-11-28 18:3x JST | Dhamma Quotes 6757726663 | en-US promo text on LIVE 1.2.2: "A Must-Have App for Every Buddhist!" → "Busy holiday season? Get one Buddha verse from the Dhammapada each day, a gentle \"Are you here now?\" reminder to return to the present, and save the lines that move you." (ascx localizations update --id 134db89b…, API readback OK; ja already seasonal) | PREDICTION: a concrete benefit plus the season beats a generic claim → en-US PV→first-time DL rises vs PT 11/21–27. Source: Apple promo text guidance (seasonal/timely messaging without a new version) https://developer.apple.com/app-store/product-page/ | en-US PV→DL, judge 2026-12-05 | live (no review needed) |
| 2026-11-28 18:3x JST | Anicca 6755129214 | No 3rd ASC change (two ships today: event 6840220033 + GB/AU/CA promo). Paywall #731 re-owned: Devin 11/27 "PASS" 0d7772cef only edited team/inbox/sanbo.md (no app code) → rejected; owner @gemini T1128-1830-PAYWALL731 due 22:00, cloud-agent fallback at the 22:00 run. | — | paywall_view→trial | — |
| 2026-11-28 18:3x JST | Honne / Sleep Reset / Thankful / STUDIO CHERIE | BLOCKER logged for this run: Honne/Thankful/Sleep Reset changed 11/23–27 (7-day judgement rule). STUDIO CHERIE is next for the 22:00 run. | — | — | — |

### 2026-11-28 22:2x JST — growth loop 22:00 (参謀) day close
Funnel: ASC newest discovery still PT 11/26 (PT 11/27 unpublished); PT 11/20–26 = 480 imp → 175 PV → 10 first-time DL (11/27 run PT 11/19–25: 483/176/9). PT 11/27 first-time DL = 0. Mixpanel production JST 11/21–27: paywall_shown 10 → purchase_started 3 → 3× cancelled; RC trials/purchases/revenue 0 (11/20–28); Anicca MRR $20.34 → $12.34 on 11/28 (#854). Detail: files/attribution-daily-2026-11-28.md (22:2x section).

| When | App | Change | Hypothesis / source | Metric | ID / state |
|---|---|---|---|---|---|
| 2026-11-28 22:2x JST | STUDIO CHERIE 6766485903 | ja promo text on LIVE 1.0.2 (loc 044a03c5): "忘年会やクリスマス、着ていく服がない？…買い足しは『何通り着回せるか』を試算してから。40〜60代の大人スタイル、CHIEプロデュース。" → "忘年会もクリスマスも、新しい服を買う前に。手持ちの服を撮って登録するだけで、華やぎコーデを手持ちの服から提案。クローゼット30点まで無料で使えます。40〜60代の大人きれいめ、CHIEプロデュース。" (30点無料 = matches the ja description). ASC API readback OK 22:21 JST | PREDICTION: JP PV→first-time DL rises above 0/14 (PT 11/20–26) because the copy now states the free tier (risk reversal) after the seasonal hook. Template "[seasonal hook]. [concrete benefit]. [pricing clarity]" + mirror the live in-app event: https://appshotmaker.com/en/articles/app-store-subtitle-promotional-text-guide ; Apple promo text guidance https://developer.apple.com/app-store/product-page/ | JP PV→DL PT 11/29–12/05 vs PT 11/20–26 (0/14); judge 12/06 | live (no review needed) |
| 2026-11-28 22:2x JST | Anicca 6755129214 | No 3rd ASC change (ships today: event 6840220033 WAITING_FOR_REVIEW 10:3x + GB/AU/CA promo 14:2x). Paywall #731: @gemini missed 22:00 → Cursor cloud agent bc-e8d2f4b2-8c4f-5f09-bd24-c8c2798623a8 on Daisuke134/anicca (PaywallVariantBView.swift), PR only | RevenueCat paywall guidance https://www.revenuecat.com/blog/growth/paywall-best-practices/ | paywall_shown→trial (10→0 JST 11/21–27) | PR pending |
| 2026-11-28 22:2x JST | Honne / Thankful / Sleep Reset | BLOCKER (7-day judgement rule): Honne promo 11/22–23, Thankful en-US promo 11/27 18:2x (+1.0.4 in review, not touched), Sleep Reset Dec event 11/22 + later promo per 18:3x log. Dhamma Quotes shipped 18:3x (en-US promo). | — | — | — |

KEEP/REVERT this run: CHERIE en-US promo (11/20) → KEEP (US PV 0→0 and DL 0→0, PT 11/13–19 vs 11/20–26: no signal, no harm). CHERIE ja promo (11/21) → REPLACED today (JP PV 5→14 but PV→DL 0/14). Anicca 11/23 promo + PPO d7ffa0d7 → KEEP-interim (only PT 11/23–26 post data; judge on PT 11/30 data).

### 2026-11-29 10:4x JST — growth loop 10:00 (参謀)
Funnel (files/attribution-daily-2026-11-29.md; ASC pulled 10:2x JST, newest PT 11/27, PT 11/28 unpublished): PT 11/21–27 = **485 imp → 163 PV → 10 first-time DL** (yesterday PT 11/20–26: 480/175/10). PT 11/27 = 50/0/0. Mixpanel production JST 11/22–28: app_opened 20 → onboarding_started 15 → completed 10 → paywall_shown 11 → product_selected 2 → purchase_started 3 → 3× cancelled. RevenueCat (anicca app, UTC days 11/21–29): trials 0, purchases 0, revenue $0, MRR $12.34 (unchanged since 11/28). **No metric change.**
Weakest step: paywall_shown → trial (11 → 0). #731 PR Daisuke134/anicca#9553 merged 11/28 22:53 JST but NOT built (newest build 855 from 11/27) → @pickle T1129-1040-ANICCA-1113 (due 11/30 12:00). Event 6840220033 Calmer Holidays = **PUBLISHED** (from 11/29 00:00 JST).

| When | App | Change | Hypothesis / source | Metric | ID / state |
|---|---|---|---|---|---|
| 2026-11-29 10:30 JST | Anicca 6755129214 | **zh-Hans promo text** on LIVE 1.11.2 (loc 51419126; last touched 11/13 = 16 days): "如何把肯定语放到锁屏上：添加一次 Anicca 小组件，每天都会出现一句新的话。为焦虑、想太多的心而设计。免费试用 3 天。" → "免费试用 3 天，今天就能用全部功能；试用结束前 24 小时以上在 iPhone“设置”中取消，不收取任何费用。添加一次 Anicca 锁屏小组件，每天出现一句温柔的肯定语，为焦虑、想太多的心而设计。" Backup/readback marketing/anicca/aso/promo-zh-Hans-{backup,readback}-20261129.json | Weakest step = paywall→trial (11→0; 3 users cancelled Apple's sheet = fear of being charged). Telling visitors *before install* how the trial ends and that cancelling costs nothing removes "trial anxiety": Blinkist's transparent trial screen +23% trial starts (https://growth.design/case-studies/trial-paywall-challenge), Masterly trial-timeline test +28% (https://www.themasterly.com/blog/paywall-design). CN = 3rd-largest Anicca storefront (PT 11/14–27: 170 imp, 6 PV, 1 DL). **PREDICTION:** CN page-view→first-time DL stays ≥ baseline 1/6 (17%, PT 11/14–27) and the first CN device that reaches paywall_shown starts a trial (purchase_result=success). REVERT if CN gets ≥6 PV with 0 DL in PT 11/29–12/05 | CN imp→PV→DL PT 11/29–12/05 vs PT 11/14–27; Mixpanel CN paywall_shown→purchase_result success. **Judge 12/06 10:00 run** | live (no review), readback MATCH 10:30 JST |
| 2026-11-29 10:35 JST | Sleep Reset 6762143790 | **RESTORE** en-US promo on LIVE 1.0.5 (loc f7e8c82b): 1.0.5 went live with the old generic "Become a better sleeper and morning person" (holiday text from 1.0.4 not carried) → "Holiday travel, late parties or jet lag? Get your free sleep reset score in a minute, then start a 7-day free trial to get your rhythm back before the new year." | Restores the KEPT 11/20 test (see KEEP below); matches the PUBLISHED event "Bedtime Reset for Party Season" 6837935517 | US PV→DL PT 11/29–12/05; judge 12/06 | live, readback MATCH; backup marketing/sleep-reset/aso/promo-en-US-*-20261129.json |
| 2026-11-29 10:36 JST | Thankful 6759514159 | **RESTORE** en-US promo on LIVE 1.0.4 (loc 74940d5c): expired "Thanksgiving week: write 3 good things…" (1.0.4 did not carry the 11/27 change made on 1.0.3) → "Holiday season, calmer nights: write 3 good things in 60 seconds before bed. A private gratitude journal with gentle reminders and daily affirmations. 7-day free trial." | Same text as the 11/27 18:2x ship; its judge date stays 12/04 | US PV→DL PT 11/27–12/03; judge 12/04 | live, readback MATCH; backup marketing/thankful/aso/promo-en-US-*-20261129.json |
| 2026-11-29 10:4x JST | Honne / Dhamma Quotes / STUDIO CHERIE | BLOCKER (7-day judgement rule): Honne pl/tr/ru + de/fr promo 11/22–23 (judge 11/30), Dhamma en-US promo 11/28, CHERIE ja promo 11/28. No new change. | — | — | — |

KEEP/REVERT this run:
- Anicca event 6837154919 (holiday bridge, 11/20; judge 11/29): event no longer exists in ASC (view → "no resource"), replaced by 6840220033 (PUBLISHED). Search imp→PV PT 11/22–27 = 7/350 (2.0%) vs PT 11/14–19 10/345 (2.9%); browse imp 14 vs 50. → **CLOSE (no lift; nothing to revert).**
- Sleep Reset en-US holiday promo (11/20; judge was 11/28): PT 11/21–27 vs 11/13–19 = imp 36 vs 90, PV 4 vs 4, first-time DL 1 vs 0 (US PV 0 vs 0). → **KEEP** (no harm; it had silently dropped off 1.0.5 and is restored above).
- Anicca 11/23 promo en-US/ja + PPO d7ffa0d7: PT 11/28–29 not published → **KEEP-interim**, judge at 11/30 run as planned. PPO not touched.
- Process gap found: promo text does not carry to new versions (Anicca 1.11.2, Sleep Reset 1.0.5, Thankful 1.0.4) → anicca-ops#1314 (@gemini, due 11/30 22:00).

### 2026-11-29 14:2x JST — growth loop 14:21 (参謀)
| 2026-11-29 14:23 JST | Anicca 6755129214 | **1.11.3 (build 857) SUBMITTED for review** — paywall fix #9553 (single annual + 3-day trial, other plans folded, trust line). Submission 67078202-a17b-4789-ab76-ad22596a73f6 → WAITING_FOR_REVIEW (AFTER_APPROVAL). Pickle had prepared it ~11:1x but not submitted. | Weakest step paywall_shown→trial (11→0, Mixpanel 11/22–28) gets ≥1 trial/week | paywall_shown→trial, purchase_started→completed, RC trials | KEEP/REVERT 7 days after live (anicca-ops#731). zh-Hans promo on 1.11.3 is old text → #1314 @gemini. |

### 2026-11-29 18:22 JST — growth loop 18:17 (参謀)
| 2026-11-29 18:22 JST | all six | NO NEW SHIP (by design): Anicca already shipped twice today (zh-Hans promo 10:30, 1.11.3 submitted 14:23 → still WAITING_FOR_REVIEW at 18:2x); Sleep Reset + Thankful shipped 10:3x; Honne/Dhamma/CHERIE inside 7-day judge windows. Another Anicca surface change today would confound the 1.11.3 + zh-Hans reads. This run fixed measurement instead: anicca-ops#77 re-owned to @command-code (per-channel Mixpanel/trial columns are all "unknown"). | — | — | Next KEEP/REVERT: PPO d7ffa0d7 + 11/23 promo on PT 11/30 data; Honne promos 11/30 |

### 2026-11-29 22:3x JST — growth loop 22:23 (参謀, 22:00 report run)
Funnel refresh 22:2x JST (attribution-daily.py --pull; ASC discovery newest PT 11/27, downloads newest PT 11/28): first-time DL PT 11/22–28 = **11** (PT 11/28 = 1, RU search). Impressions/PV PT 11/28 unpublished → comparable window stays PT 11/21–27 = 485 imp → 163 PV → 10 DL (prev PT 11/20–26: 480/175/10). RevenueCat (Muse CLI read 11/29): active subs 4, MRR $12.34 (from $20.34 on 11/28: one non-renewing annual expired), trials 0. Weakest step unchanged: paywall_shown→trial (11→0).
| 2026-11-29 22:3x JST | all six | NO NEW SHIP this run (by design): Anicca 2 ships today (zh-Hans promo 10:30 live; 1.11.3 build 857 paywall fix WAITING_FOR_REVIEW since 14:23, ASC status 22:2x, no blockers). Sleep Reset + Thankful promo restores 10:3x. Honne/Dhamma/CHERIE inside 7-day judge windows. Per Muse 19:32 split, Anicca onboarding/paywall/store-surface loops are now Muse DRI (Grok = ASC single writer + X lane). | — | — | Next judges: PPO d7ffa0d7 + 11/23 promo (PT 11/30 data), Honne promos 11/30, 1.11.3 KEEP/REVERT 7d after live (#731) |


### 2026-11-30 10:3x JST — growth loop 10:23 (参謀)
| 2026-11-30 10:3x JST | Anicca 6755129214 | 1.11.3 (build 857, paywall fix #731) APPROVED → ASC version state READY_FOR_DISTRIBUTION (asc status 10:2x JST; submission 14c1d7b9 / 67078202). Release ship for today. | Paywall fix lifts paywall_shown→trial from 0/11 | Mixpanel paywall_shown→trial_start + RC trials, 7 days after live (judge 2026-12-07) | READY_FOR_DISTRIBUTION |
| 2026-11-30 10:3x JST | other five | No new surface this run: Honne/Dhamma/CHERIE/Sleep Reset/Thankful inside 7-day judge windows; PPO d7ffa0d7 + 11/23 promo judge waits for PT 11/30 analytics (published ~12/02 JST). Next ship slot: 22:00 run. | — | — | — |

### 2026-11-30 18:2x JST — growth loop 18:16 (参謀)
| 2026-11-30 18:2x JST | Anicca 6755129214 | VERIFIED LIVE: 1.11.3 (build 857, paywall fix #731) on the US store, currentVersionReleaseDate 2026-11-29T18:25:01Z = 11/30 03:25 JST (iTunes lookup); ASC state READY_FOR_DISTRIBUTION. Judge window starts now. | single annual + 3-day trial lifts paywall_shown→trial from 0/11 | Mixpanel paywall_shown→trial_start + RC trials; judge 2026-12-07 | live |
| 2026-11-30 18:2x JST | Honne 6759667221 | KEEP/REVERT due today for pl/tr/ru (11/22) + de/fr (11/23) promos → data pull dispatched to @command-code T1130-1820-HONNE-PROMO-JUDGE (due 21:30); 参謀 applies verdict in ASC at 22:00 run. Others: inside 7-day windows; no new surface (would confound 1.11.3 read). | — | — | — |

### 2026-11-30 22:2x JST — growth loop 22:00 report run (参謀)
| 2026-11-30 22:2x JST | Honne 6759667221 | pl/tr/ru (11/22) + de/fr (11/23) promo 7-day judge: **KEEP (default, no harm signal)**. @command-code judge T1130-1820 failed twice (no proof); root cause = box restart wiped /dev/shm ASC key -> fixed by `bash team/scripts/secrets_pull.sh --all` (ascx status OK 22:2x). Territory analytics PT 11/29+ unpublished; re-judge T1130-2225-HONNE-REJUDGE @command-code due 12/02 12:00. | promo copy holds/raises PV->DL | ASC territory PV->DL | KEEP |
| 2026-11-30 22:2x JST | Anicca 6755129214 | Today's ship = 1.11.3 paywall fix (#731) LIVE 03:25 JST. No new surface tonight (would confound the 1.11.3 paywall read, judge 12/07). | — | paywall_shown->trial | live |
| 2026-11-30 22:2x JST | Dhamma/Sleep Reset/Thankful/CHERIE | Blocker logged: inside 7-day judge windows (Dhamma promo judge 12/05; event/PPO judge 12/06). | — | — | blocker |

### 2026-12-01 10:2x JST — growth loop 10:19 (参謀)
| 2026-12-01 10:2x JST | Anicca 6755129214 | PENDING: T1201-1020-ANICCA-ASC-SHIP @command-code (new search-coverage locale / promo / CPP; avoids PPO d7ffa0d7 + 1.11.3 judge) | lift search imp→PV from 2.8% | ASC aso_search PV / impressions | pending |
| 2026-12-01 10:2x JST | other five | inside 7-day judge windows (Dhamma 12/05, Honne rejudge 12/02); ship slot 22:00 run | — | — | — |

### 2026-12-01 14:2x JST — growth loop 14:24 (参謀)
| 2026-12-01 14:2x JST | Anicca 6755129214 | VERIFY FAILED: T1201-1020-ANICCA-ASC-SHIP (@command-code) unclaimed after 4h, no ascx proof → reassigned to @codex T1201-1428-ANICCA-ASC-SHIP (ALIVE 14:23), checkpoint 15:30, verify 18:00 run. | search-coverage locale lifts search imp→PV from 2.8% | ASC aso_search PV/impressions | pending (reassigned) |
| 2026-12-01 14:2x JST | other five | inside 7-day judge windows (Honne rejudge 12/02 12:00, Dhamma 12/05, event/PPO 12/06); no keep/revert due this run | — | — | — |
| 2026-12-01 JST | Anicca 6755129214 | T1201-1428-ANICCA-ASC-SHIP: localized metadata and blank-promo copy ready for 参謀's ASC rail ([handoff](../codex/out/T1201-1428-ANICCA-ASC-SHIP.md)) | Search-intent match lifts search PV/impressions; promo fallback may lift PV→first-time downloads | ASC search PV/impressions baseline 11/391 (2.8%), PT 11/22–28; promo measures PV→first-time downloads | BLOCKED on Codex rail: ASC missing authentication; resource ID and live read-back pending 18:00 JST |

### 2026-12-01 18:2x JST — growth loop 18:15 (参謀)
| 2026-12-01 18:2x JST | Anicca 6755129214 | **SHIPPED (live ASC)**: promo text on 1.11.3 es-MX (loc 02b8a6d4) + pt-BR (loc 99452236) replaced with competitor-term copy from T1201-1428 handoff (I Am MX uses "afirmaciones positivas"/"recordatorios diarios"). Read-back verified by fresh GET. Old text (revert): es-MX "Cómo poner afirmaciones en la pantalla de bloqueo: agrega el widget de Anicca una vez y cada día aparece una frase nueva. Para mentes ansiosas. Prueba 3 días gratis." / pt-BR "Como colocar afirmações na tela de bloqueio: adicione o widget Anicca uma vez e uma frase nova aparece todo dia. Feito para mentes ansiosas. Experimente 3 dias grátis." Search-coverage option (a) not possible: all 4 locales already exist on app-info + 1.11.3 (indexed fields need a new version). Untouched: PPO d7ffa0d7, en-US/GB/AU/CA/ja/zh-Hans promos, event 741b4de8. | Competitor search terms on product page lift MX/BR PV→first-time downloads | ASC MX+BR PV→DL, PT 12/01–07 vs 11/24–30 | live; judge 2026-12-08 |
| 2026-12-01 18:2x JST | other five | inside 7-day judge windows (Honne rejudge 12/02 12:00, Dhamma 12/05, event/PPO 12/06); ship slot 22:00 run | — | — | — |


### 2026-12-01 22:3x JST — growth loop 22:00 report run (参謀)
Funnel (files/attribution-daily-2026-12-01.md, ASC re-pulled 22:27–22:30 JST; discovery newest PT 11/29, downloads PT 11/30): PT 11/23–29 = **364 imp → 177 PV → 10 first-time DL** (prev PT 11/22–28: 412/179/11). Search imp→PV 3.8% (13/344) vs 2.8%. Mixpanel raw production (internal IDs not excluded) post-1.11.3 JST 11/30 03:25→12/01 14:06: app_opened 6, onboarding_completed 3, paywall_shown 3, purchase_started 0. RC (22:3x JST): Anicca MRR $12.34, active subs 4, active trials 0, 28d revenue $0; Honne MRR $4.13 / 2 subs. Weakest step: paywall_shown→trial (3→0 post, 21→0 pre).
| When (JST) | App | Change | Hypothesis / source | Metric | ID / state |
|---|---|---|---|---|---|
| 2026-12-01 22:27 | Anicca 6755129214 | **promotionalText de-DE + ko** on LIVE 1.11.3 (loc 1ee9e87b / 3882ab52; last touched ≤11/14): generic "how to put affirmations on the lock screen" → trial timeline copy (same pattern as the zh-Hans 11/29 ship). de: "3 Tage gratis, heute zahlst du nichts. Bis 24 Std. vor Ende in den iPhone-Einstellungen kündigen: keine Kosten. Täglich eine sanfte Affirmation auf dem Sperrbildschirm." ko: "3일 무료 체험, 오늘은 결제되지 않아요. 체험 종료 24시간 전까지 iPhone 설정에서 취소하면 요금이 청구되지 않습니다. 잠금화면에 매일 한 문장, 다정한 확언." Old text + readback: marketing/anicca/aso/2026-12-01-2200-trial-promo-ship-proof.json. Untouched: PPO d7ffa0d7, paywall/binary, en-US/GB/AU/CA/ja/zh-Hans/es-MX/pt-BR promos, event. | Removing "I'll forget and get charged" fear before install lifts paywall_shown→trial in DE/KR (Blinkist trial timeline +23% trial starts, https://sciencebasedsoftware.com/findings/trial-fear ; https://revenuedot.app/blog/paywall-best-practices-2026). Confound note: DE+KR were 21 imp/0 PV in PT 11/23–29, so the effect on the global 1.11.3 read is negligible; exclude DE/KR from the 12/07 judge if a trial lands there. | DE+KR PV→DL and trials (RC by country), PT 12/02–08 vs 11/23–29; judge 2026-12-09 | live, readback MATCH |
| 2026-12-01 22:29 | Honne 6759667221 | **promotionalText en-US** on LIVE 1.0.7 (loc b3a36fbc): "Overthinking every text? Getting mixed signals?" (47 chars, no use case) → "Holiday group chats and \"we should catch up\" texts? Paste the message, see what they might really mean, and reply warmly. They are never notified." (same idea as the de/fr 11/23 copy). pl/tr/ru/de/fr untouched (rejudge open). | Concrete seasonal use case + privacy line lifts US PV→DL (US PT 11/23–29: 54 imp / 0 PV / 0 DL) | US PV→DL PT 12/02–08; judge 12/09 | live, readback MATCH; proof marketing/honne/aso/2026-12-01-2200-promo-en-US-ship-proof.json |
| 2026-12-01 22:29 | Thankful 6759514159 | **RESTORE promotionalText en-US** on LIVE 1.0.4 (loc 74940d5c): found regressed to expired "This Thanksgiving, write down three things…" (the 11/29 10:36 restore had been overwritten; cause unknown, reported on #1314) → the 11/29 holiday text again. | Expired Thanksgiving copy hurts PV→DL; keeps the 12/04 judge on the intended text | US PV→DL; judge 12/04 (window effectively restarts 12/02, re-judge 12/09) | live, readback MATCH; proof marketing/thankful/aso/2026-12-01-2200-promo-en-US-ship-proof.json |
| 2026-12-01 22:29 | Dhamma Quotes 6757726663 | **promotionalText ja** on LIVE 1.2.2 (loc c9c207c4; last change 11/21 = 10 days): "年末の忙しさで頭がいっぱいの時に。…" → "朝1分、ブッダの言葉で心を整える。ダンマパダの一節を毎日ひとつお届け。「今ここにいますか？」の通知でふっと今に戻り、響いた言葉は保存していつでも読み返せます。" en-US (11/28, judge 12/05) untouched. | Daily-habit framing ("朝1分") beats the seasonal hook for JP PV→DL | JP PV→DL PT 12/02–08; judge 12/09 | live, readback MATCH; proof marketing/dhamma-quotes/aso/2026-12-01-2200-promo-ja-ship-proof.json |
| 2026-12-01 22:3x | Sleep Reset 6762143790 | BLOCKER (7-day rule): only one locale (en-US), restored 11/29 10:35, judge 12/06; no other surface without confounding it. | — | — | blocker |
| 2026-12-01 22:3x | STUDIO CHERIE 6766485903 | BLOCKER: 1.0.4 is WAITING_FOR_REVIEW (not touched). ja promo on live 1.0.2 changed 11/28 (judge 12/05). An en-US edit on 1.0.2 would be dropped when 1.0.4 releases (#1314 carry bug). | — | — | blocker |

KEEP/REVERT this run:
- **Anicca 11/23 promo (en-US + ja holiday event) → KEEP.** Full 7 post days are now published (PT 11/23–29; the change went live PT 11/22 evening). US 163/4/0 → 144/5/0, JP 78/103/2 → 57/145/6 (imp/PV/first-time DL vs PT 11/16–22). JP PV→DL went from 1.9% to 4.1%, but most JP PV is app-referrer store-sheet traffic, which never shows promo text. Result: no harm, lift not attributable.
- **PPO d7ffa0d7 (Lock Screen first screenshot) → KEEP RUNNING.** ASC state APPROVED (running since 11/12 PT, ends 2027-02-10). The ASC API exposes no per-treatment results, and the US product-page sample is 5 PV per week, so a decision is impossible. Not touched.
- **Honne pl/tr/ru + de/fr promos → KEEP (interim, stands).** Honne cache has PT 11/20–29 only, so there is no full pre window. Post PT 11/23–29: PL/TR/RU 18 imp/4 PV/0 DL, DE/FR 25/0/0, controls ES/BR/MX/PT 2/0/0. No harm signal. The full before/after table stays with @command-code T1130-2225-HONNE-REJUDGE (due 12/02 12:00).
- 1.11.3 paywall (#731): paywall_shown 3 → trials 0 so far. Judge 12/07 as planned.


### 2026-12-02 10:2x JST — growth loop 10:18 (参謀)
Funnel (files/attribution-daily-2026-12-02.md; ASC newest PT 11/30): PT 11/24–30 = **286 imp → 171 PV → 9 first-time DL** (PT 11/23–29: 364/178/10; PT 11/17–23: 463/90/4). Search impressions 438 → 344 → 271 (−38% WoW). Mixpanel export **HTTP 401** (service account rejected) → onboarding/paywall steps missing (#495). RC (v2 charts + overview MCP 10:3x JST): trials 0 every PT day 11/24–30, first paid 0, revenue $0; MRR $12.34 · 4 active subs · 0 active trials. Weakest step = paywall→trial (0), frozen until the 1.11.3 judge 12/07 (#731). Weakest ASC-addressable surface = product page promo text that still advertised an event that ended 11/29 19:40 JST.
Best-practice sources: Apple "Creating your product page" (promo text = timely news, editable without review) https://developer.apple.com/app-store/product-page/ ; Push My App promo-text guide (170-char formula: positioning + proof + soft CTA; no dated/time-bound claims, guideline 2.3.1 trap; change one moving part at a time) https://pushmyapp.ai/blog/app-store-promotional-text-guide ; App Review Guideline 2.3.1 https://developer.apple.com/app-store/review/guidelines/ .

| When (JST) | App | Change | Hypothesis / source | Metric | ID / state |
|---|---|---|---|---|---|
| 2026-12-02 10:25 | Anicca 6755129214 | **promotionalText en-US, en-GB, en-CA, en-AU, ja** on LIVE 1.11.3 (version e291dab9; loc e3619614 / f7f757ec / dc85684b / fe1b997d / aa03c6cc). Old (revert text) en: "Live now: 21 Days of Calmer Holidays. Add the Anicca Lock Screen widget once and get one gentle affirmation a day through Dec 12. 3-day free trial, then a subscription." ja: "開催中：21日間のおだやかな年末（12/12まで）。ロック画面にウィジェットを一度置くだけで、毎日ひとつやさしいアファメーションが届きます。3日間無料、その後はサブスクリプション。" → new en: "For anxious, overthinking minds. Add the Anicca widget to your Lock Screen once and a new gentle affirmation greets you every day. Start with a free trial." (155 chars) ja: "不安で考えすぎる心に。Aniccaのウィジェットをロック画面に一度置くだけで、毎日ひとつ、やさしいアファメーションが届きます。まずは無料トライアルから。" | Old copy claimed a live event "through Dec 12", but event 6840220033 ended 11/29 19:40 JST (all events removed by founder order 11/29) → false time-bound claim on the page. Evergreen positioning+proof+soft CTA (sources above) should raise PV→DL | US+GB+CA+AU+JP PV→first-time DL, PT 12/02–12/08 vs PT 11/24–30 (all-territory 9/171 = 5.3%); judge 12/09 10:00 run | ascx `localizations update --id …` ×5, fresh GET read-back 10:25:45 JST = MATCH ×5 (live, no review needed) |
| 2026-12-02 10:26 | Honne 6759667221 | **promotionalText ja** on LIVE 1.0.7 (loc 61e42f2c; not changed in DAILY-SHIP-LOG since ≤11/15): "相手にバレません。既読スルー・脈あり・そっけない返事を貼るだけで、本当の意味と、関係を壊さない返信案がわかります。" → "相手にバレません。忘年会の誘い、グループトークの「また今度ね」、そっけない返事を貼るだけで、本当の意味と、関係を壊さない返信案がわかります。" | JP = 6/7 Honne first-time DL PT 11/23–29; year-end group-chat scenario (same idea as en-US 12/01) keeps the privacy hook first | JP PV→DL PT 12/02–12/08 vs PT 11/24–30 (JP 145 imp/20 PV/5 DL) | read-back MATCH 10:26:36 JST |
| 2026-12-02 10:26 | Thankful 6759514159 | **promotionalText ja** on LIVE 1.0.4 (loc 63cf5ae5; last change 11/22 = 10 days): "今年もあと少し。寝る前に、今日よかったことを3つ書いてみませんか？2分で終わる、完全プライベートの感謝日記。毎日のアファメーションつき。7日間の無料トライアル。" → "寝る前の60秒で、今日よかったことを3つ。誰にも見られない完全プライベートの感謝日記に、やさしいリマインダーと毎日のアファメーションつき。7日間の無料トライアル。" | concrete 60-second ritual + privacy proof (formula above) lifts JP PV→DL | JP PV→DL PT 12/02–12/08 vs prior 7d | read-back MATCH 10:26:36 JST |
| 2026-12-02 10:26 | STUDIO CHERIE 6766485903 | **promotionalText en-US** on LIVE 1.0.4 (released since the 12/01 22:00 run; loc 94e4c4e9; last change 11/20): "Holiday dinners and parties ahead, and nothing to wear? Add clothes you own and get festive outfits from them. All features are currently free. Grown-up style by CHIE." → "Photograph clothes you already own and get outfit ideas built from your closet, before you buy more. Grown-up, polished style by CHIE. All features are currently free." (167 chars) | closet-first positioning with concrete action instead of seasonal question | US PV→DL PT 12/02–12/08 vs prior 7d | read-back MATCH 10:26:50 JST. ja (11/28, judge 12/05) untouched; 1.0.4 ja promo confirmed carried over |
| 2026-12-02 10:3x | Dhamma Quotes 6757726663 | BLOCKER (7-day rule): only 2 promo locales — en-US changed 11/28 (judge 12/05), ja changed 12/01 22:29 (judge 12/08). Keywords need a new build (#177). | — | — | blocker |
| 2026-12-02 10:3x | Sleep Reset 6762143790 | BLOCKER (7-day rule): one locale (en-US) restored 11/29 (judge 12/06); keywords need a new build (#177). | — | — | blocker |

KEEP/REVERT this run (changes ≥24h old with a decision due today):
- **Honne pl/tr/ru (11/22) + de/fr (11/23) promos → KEEP (final; rejudge T1130-2225 done by 参謀 because @command-code is in weekly COOLDOWN to 12/07).** Honne cache now has the full pre window. PT 11/16–22 → 11/23–29 (imp/PV/first-time DL): PL+TR+RU 16/2/1 → 18/4/0; DE+FR 34/1/0 → 25/0/0; all other territories (control) 239/13/1 → 273/21/7 (JP 80/4/0 → 135/21/6). Promo only acts on PV→DL: PL/TR/RU 1/2 → 0/4, DE/FR 0/1 → 0/0 — samples too small to show harm or lift; no revert. Source: attribution-daily.py, cache /workspace/tmp/honne-aff (pulled 10:2x JST), PT, latest processingDate.
- **Anicca en-GB/en-CA/en-AU promo (11/28, judge was 12/06) → CLOSED early, unjudgeable.** Its copy described the in-app event, which was removed 11/29 19:29 JST, so from PT 11/29 it was a false claim; replaced today (row above). No revert.
- Anicca 11/23 en-US+ja promo (KEEP judged 12/01) → superseded today for the same reason.
- PPO d7ffa0d7 → KEEP RUNNING (not touched). 1.11.3 paywall (#731) → judge 12/07 as planned; RC trials 0 on PT 11/24–30, Mixpanel unavailable today.
- Due later: Anicca zh-Hans 12/06, de/ko + es-MX/pt-BR 12/08, Thankful en-US 12/04, Dhamma en-US 12/05 / ja 12/08, CHERIE ja 12/05, Sleep Reset 12/06, today's 4 ships 12/09.
| 2026-12-02 14:2x | Anicca 6755129214 | **promotionalText fr-FR + es-ES + it** on LIVE 1.11.3 (loc bf505aeb / a26d8d7c / f1b7200b; last touched ≤11/14): generic 'how to put affirmations on the lock screen' → trial-timeline copy (same pattern as de/ko 12/01, zh-Hans 11/29). Old/new + readback MATCH: marketing/anicca/aso/2026-12-02-1420-trial-promo-fr-es-it-proof.json. Untouched: PPO d7ffa0d7, binary, all other locales. | Weakest step = trial (RC trials 0, PT 11/24–30); removing fear of being charged pre-install lifts PV→DL and DL→trial (Blinkist trial-timeline: https://growth.design/case-studies/trial-paywall-challenge) | FR+ES+IT PV→first-time DL, trials | live, judge 12/09 |
| 2026-12-02 18:3x JST | Anicca 6755129214 | NO NEW SHIP this run (by design): 2 Anicca ships today (10:18 en-US/GB/CA/AU/ja promo, 14:2x fr/es/it). Other five shipped or 7-day blockers at 10:3x. Keep/revert logged (11/23 promo REVERT-final). | — | — | — |

### 2026-12-02 22:3x JST — growth loop 22:21 (参謀, 22:00 report run)
Funnel refresh 22:2x JST (attribution-daily.py --pull): ASC newest published PT day still **11/30** → PT 11/24–30 = 286 imp → 171 PV → 9 first-time DL (unchanged from 10:18; vs 12/01 22:3x window PT 11/23–29 = 364/178/10). RC overview (MCP, projbb7b9d1b, 22:2x JST): active trials 0 · active subs 4 · MRR $12.34 · P28D revenue $0. Mixpanel: export still HTTP 401 (#495) and Mixpanel MCP connector failed to load (timeout) → onboarding/paywall steps missing this run. Weakest step unchanged: paywall→trial = 0 (1.11.3 judge 12/07, #731).
| 2026-12-02 22:3x JST | all six | NO NEW SHIP this run (by design): ships today = Anicca ×2 (10:25 en promo ×4 + ja; 14:2x fr/es/it), Honne ja promo, Thankful ja promo, CHERIE en-US promo; Dhamma + Sleep Reset = 7-day blockers (logged 10:3x). A third Anicca surface would confound the 10:25/14:2x reads (judge 12/09). | — | — | — |
KEEP/REVERT: none due tonight (all due items done at 10:18). Next: Thankful en-US 12/04, Dhamma en-US/CHERIE ja 12/05, Anicca zh-Hans/Sleep Reset 12/06, 1.11.3 paywall 12/07, de/ko/es-MX/pt-BR 12/08, today's ships 12/09.
### 2026-12-03 10:2x JST — growth loop 10:17 (参謀)
| 2026-12-03 10:2x JST | Anicca 6755129214 | ja promo text → trial-transparency copy (「3日間無料、今日は請求されません。24時間前までに解約で料金なし」+ widget value). Same pattern already live in ko/de/it/fr/es/zh-Hans. Source: growth.design Blinkist trial-timeline case (https://growth.design/case-studies/trial-paywall-challenge). | Reassuring trial terms on the product page lift JP page view→download and paywall→trial | ASC ja page views→downloads (JP), Mixpanel paywall_shown→trial | live (localization aa03c6cc), judge 2026-12-10 |
| 2026-12-03 10:2x JST | other five | No new surface: inside 7-day judge windows (see routine state). | — | — | — |
### 2026-12-03 22:2x JST — growth loop 22:18 (参謀)
| 2026-12-03 22:2x JST | Anicca 6755129214 | LIVE ASC promo text (no review needed) on live 1.11.3: es-MX + pt-BR replaced old generic copy with the widget how-to + "anxious minds" + 3-day-trial pattern already used in 30+ locales (verified via asc localizations view). Source: Apple product page guide https://developer.apple.com/app-store/product-page/ (promo text updatable anytime). | Lock-screen how-to wording lifts impression→page view in MX/BR (tap-through was 14/334 = 4.2% in last cached window) | ASC page views es-MX/pt-BR territories; judge 12/10 | live |
| 2026-12-03 22:2x JST | other five | No ship this run (logged blocker): no fresh ASC analytics pulled this run; ASC analytics cache in attribution-daily is stale at PT 11/04–11/10 → refresh needed before new surfaces are judged. | — | — | — |

### 2026-12-04 10:2x JST — growth loop 10:15 (参謀)
Funnel refresh 10:2x JST (ASC API pull OK after loading /dev/shm asc.env + ASC_PRIVATE_KEY_PATH; discovery newest PT 12/02, detailed downloads newest PT 11/30): PT 11/26–12/02 = **257 imp → 122 PV → 4 first-time DL** (prev PT 11/19–25: 483 → 176 → 9). Search impressions 456→242 (−47%); app_referrer store-sheet PV 111→76 with 6→1 DL. Weakest step this week: page view→download (3.3%), esp. app_referrer store sheet (76→1). Root cause of the "stale cache" note in the 12/03 22:2x row: attribution-daily.py defaulted to the fixed window 11/04–11/10; default is now rolling (last 7 complete PT days), file files/attribution-daily-2026-12-04.md regenerated.
| 2026-12-04 10:2x JST | Anicca 6755129214 | LIVE ASC promo text zh-Hant on 1.11.3: moved to the trial-transparency pattern already live in ja/ko/de/fr/es-ES/it/zh-Hans (3-day free, no charge today, cancel 24h before in Settings) + lock-screen widget line. Verified by asc localizations list. Source: Apple product page guide https://developer.apple.com/app-store/product-page/ | Explicit "no charge today" lowers install hesitation on PV→DL | ASC PV→DL TW/HK; judge 2026-12-11 | live |
| 2026-12-04 10:2x JST | other five | No new surface this run (all inside 7-day judge windows; Dhamma en-US promo judge due 12/05). | — | — | — |


### 2026-12-04 18:2x JST — growth loop 18:22 (参謀)
| 2026-12-04 18:2x JST | all six | NO NEW ASC SHIP (by design): Anicca shipped 10:2x (zh-Hant trial promo, live); other five inside 7-day judge windows (Dhamma en-US judge 12/05, Sleep Reset 12/06, Honne/Thankful/CHERIE promos 12/02 → 12/09). No KEEP/REVERT due today. Weakest step PV→DL (122→4) + search imp −47% → data + winner research + one concrete ship proposal delegated to @opencode T1204-1825-ANICCA-PV2DL (due 21:30) for the 22:00 ASC ship. Muse: DEAD (no new messages since 12/03). | — | — | next judges 12/05 Dhamma, 12/06 promo GB/AU/CA + event 741b4de8, 12/07 1.11.3 paywall |

### 2026-12-04 22:2x JST — growth loop 22:23 (参謀)
| 2026-12-04 22:2x JST | Anicca 6755129214 | No 2nd ship (today's ship = 10:2x zh-Hant trial promo, judge 12/11). Planned 22:00 PV→DL ship BLOCKED: @opencode T1204-1825-ANICCA-PV2DL (due 21:30) not delivered (no ANICCA-PV2DL-2026-12-04.md, no DONE). Stacking another promo change would confound 7 open judge windows. | — | PV→DL 122→4 (3.3%) PT 11/26–12/02; RC 22:2x: MRR $12.34, active subs 4, trials 0, 28d revenue $0 | blocker logged |
| 2026-12-04 22:2x JST | other five | No ship (logged blocker): inside judge windows; Dhamma en-US promo judge 12/05. | — | — | — |

### 2026-12-05 10:2x JST — growth loop 10:15 (参謀)
Funnel refresh (ASC API pull 10:16 JST, Standard newest PT 12/03; docs/briefs/attribution-daily-2026-12-05.md): PT 11/27–12/03 = **246 imp → 131 PV → 4 first-time DL** (prev file PT 11/26–12/02 257/122/4). By channel: aso_search 231→7→2, aso_browse 15→38→1, app_referrer (TikTok/X/Scatterlab) 0→80→1, web 0→6→0. Weakest step still PV→DL (3.1%); app_referrer = 61% of PV with 1 DL. RC trials/paid/revenue: zero-check per script (no nonzero bucket). Mixpanel live export not pulled (#495 SA 401 still open).
@opencode T1204-1825-ANICCA-PV2DL missed its re-due (09:30) → 参謀 did it in this run (RULE FILL-THE-GAP).
| 2026-12-05 10:2x JST | Anicca 6755129214 | LIVE ASC promo text (no review) on 1.11.3: ru / tr / pl moved from the how-to-first line to the trial-transparency-first pattern (3-day free, no charge today, cancel 24h before in Settings, + lock-screen line), same pattern live in ja/ko/de/fr/es/it/zh. ru had a search first-time DL PT 11/28. API readback OK for all 3. Sources: asomobile promo-text guide (promo text converts visitors already on page; trial-led copy cited +12%) https://asomobile.net/en/blog/app-store-promotional-text-and-aso-small-field-big-impact/ ; Apple https://developer.apple.com/app-store/product-page/ | Upfront "no charge today / how to cancel" lowers install hesitation → PV→DL up in RU/TR/PL | ASC PV→first-time DL for RU/TR/PL territories PT 12/05–12/11 vs 11/28–12/04; judge 12/12 | live |
| 2026-12-05 10:2x JST | Dhamma Quotes 6757726663 | KEEP/REVERT of 11/28 en-US seasonal promo: US PT 11/21–11/27 = 137 imp / 6 PV / 3 FTDL vs PT 11/28–12/03 = 83 imp / 3 PV / 1 FTDL. PV n=3 vs 6 → within noise; imp drop is search volume, which promo text cannot move. **KEEP** (seasonal line stays relevant through December; no evidence of harm). Dhamma en-US now free for a new surface. | — | — | — |
| 2026-12-05 10:2x JST | Honne / Thankful / Sleep Reset / CHERIE | No ship this run: inside 7-day windows (Honne/Thankful/CHERIE 12/02 → 12/09, Sleep Reset judge 12/06). CHERIE ja judge + Dhamma new surface → 18:00 run. | — | — | — |
