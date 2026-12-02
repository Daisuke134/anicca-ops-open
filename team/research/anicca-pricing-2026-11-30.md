# Anicca iOS pricing reset, 2026-11-30 (成田さん t4507u)

App: Daily Affirmations - Anicca, App Store id6755129214, bundle `ai.anicca.app.ios`.
Owner of the decision: 参謀 (AGENTS-DECIDE-ALL). Applied the same night via the ASC API (`team/scripts/ascx.sh`).

## 1. What was actually live (ASC readback 2026-11-30 01:00 JST)

The live paywall offering is RevenueCat `anicca_variant_b` (`ofrngb357e8cdb3`), served to the Anicca app by targeting rule 7488639479 (the project's global current offering is Honne's). The paywall (release 1.11.3, `PaywallVariantBView`) shows **annual first, preselected, with a 3-day free trial**. Weekly and lifetime sit behind "Other plans". Monthly is not shown. Every price on screen comes from StoreKit (`localizedPriceString`), so **a price change needs no new build and no review**.

| Plan (product) | US | JP | MX |
|---|---|---|---|
| Annual `yearly.b` (3-day trial) | $59.99 | **¥2,100** | 1,299 MXN |
| Weekly `weekly.b` | $7.99 | ¥1,300 | 179 MXN |
| Monthly `monthly.b` (not on paywall) | $14.99 | ¥1,500 | 299 MXN |
| Lifetime `lifetime` (non-consumable) | $89.99 | ¥13,980 | 1,999 MXN |
| Retention annual `yearly.retention` | $59.99 | ¥2,100 | 1,299 MXN |

So the problem 成田さん saw is real but specific: **Japan annual ¥2,100 is about $14**, a quarter of the US price, cheaper than 1.6 weeks of the weekly plan. It was copied on 10/31 from I am's JP listing. The US is already at category-leader level. MX annual is above every competitor.

Business state (RevenueCat, last 28 days): 294 new customers, 4 active subs, MRR $12.34, revenue $0. Benchmarks (Health & Fitness): initial conversion 1.6% (30–40th pct), trial→paid 26.5% (30–40th pct), realized LTV per payer $15.43 (50–60th pct).

## 2. Evidence

### Competitor App Store IAP lists (scraped 2026-11-30 from apps.apple.com us/jp/mx; raw: `data/anicca-pricing-2026-11-30/competitor-iap-2026-11-30.json`)

Annual price in each store (where Apple labels it, or the clearly-annual SKU):

| App | US annual | JP annual | MX annual | Lifetime (US / JP) |
|---|---|---|---|---|
| I am (Monkey Taps) | $59.99 (mo $14.99) | ¥2,100 (mo ¥1,500) | 399 MXN | listed ¥6,000 SKU |
| Motivation (Monkey Taps) | $47.99 | ¥3,990 | 399 MXN | ¥11,000 |
| ThinkUp | $39.99 | ¥4,300 | 759–789 MXN | $79.99–99.99 / ¥13,000–15,000 |
| Headspace | $69.99 | ¥4,800 | 879 MXN | – |
| Innertune | $29.99–69.99, weekly $4.99 | ¥5,000–6,000 | 599 MXN | – |
| Finch | $39.99–69.99 | ¥5,000–7,000 | 799–999 MXN | – |
| Stoic | $39.99 (AI $69.99–99.99) | ¥6,000 (AI ¥15,000) | 899 MXN | $299 / ¥60,000 |
| Calm | $69.99–79.99 | ¥6,500–6,600 | 749–999 MXN | – |

JP annual median of the 8 = about ¥5,000; the self-care leaders that charge a premium (Calm, Stoic, Finch) sit at ¥6,000–6,600. I am is the outlier at ¥2,100 (a Monkey Taps multi-SKU store where lower JP tiers run in parallel). Copying the outlier was the mistake.

### Reports
- RevenueCat, State of Subscription Apps 2025 (75k apps, $10B): Health & Fitness median annual $39.99, weekly $4.99, annual = 67% of category plans. High-priced apps convert download→trial at 9.8% vs 4.3% for low-priced and download→paid (D35) 2.7% vs 1.5%; low-priced apps convert trial→paid better. https://www.revenuecat.com/pdf/state-of-subscription-apps-2025.pdf
- RevenueCat, free trial length (17k apps): Health & Fitness 5–9-day trials convert 46.8% vs 40.4% for 10–16 days. https://www.revenuecat.com/blog/growth/free-trial-length
- RevenueCat, weekly subscriptions: Health & Fitness is one of the categories where weekly is least common (4.5%); 3.4% of weekly subscribers remain after a year. https://www.revenuecat.com/blog/growth/weekly-subscriptions
- Adapty, State of In-App Subscriptions 2025/2026: weekly = 55.5% of all app revenue, but **annual leads Health & Fitness (57%)**; average weekly price **Japan $8.19, Mexico $10.97**, US $8.1; JP, MX and TR are the fastest-growing App Store subscription markets; lifetime declining while one-time purchases overall reached 10.3%. https://adapty.io/state-of-in-app-subscriptions/ , https://uploads.adapty.io/state_of_in_app_subscriptions_2025.pdf , https://techcrunch.com/2025/07/14/weekly-subscriptions-dominate-ios-app-revenue-report-finds/
- Apple: a price increase can be applied to new subscribers only by preserving the current price for existing subscribers (ASC API `preserveCurrentPrice`); decreases reach existing subscribers automatically at renewal. https://developer.apple.com/help/app-store-connect/manage-subscriptions/manage-pricing-for-auto-renewable-subscriptions

## 3. Decision

1. **Plans stay: annual (default, highlighted, 3-day trial) + weekly + lifetime behind "Other plans".** Annual-first is right for Health & Fitness (Adapty 57%, RevenueCat 67%); weekly stays as the anchor and the low-commitment exit. Monthly stays off the paywall. Trial stays 3 days (I am's length; we have no engagement data yet to justify 7).
2. **Grandfathering: change the existing approved products with `preserveCurrentPrice=true`, do not create new product IDs.** Apple's preserve flag gives the same result as new SKUs (existing payers keep their price) without a new review, a new build, or RevenueCat remapping. Proof it took: in the readback, the old JP ¥2,100 record on `yearly.b` flipped to `preserved`.
3. **Prices (new subscribers, from 2026-12-01, Apple's earliest allowed start date):**

| Plan | US | JP | MX | Why |
|---|---|---|---|---|
| Annual `yearly.b` / `yearly.c` | $59.99 (no change) | **¥2,100 → ¥6,000** | **1,299 → 999 MXN** | US already equals I am and sits above the category median ($39.99), below Calm/Headspace. JP to the premium self-care band (Stoic/Finch ¥6,000, Calm ¥6,500), still ~60% of the USD-equalized price, which is how winners price JP. MX was above every competitor (Calm top at 999). |
| Weekly `weekly.b` / `weekly.c` | $7.99 (no change) | ¥1,300 (no change; `weekly.c` ¥1,100 → ¥1,300) | **179 → 199 MXN** | Matches Adapty's country averages (US $8.1, JP $8.19, MX $10.97). Keeps the annual "save" math strong. |
| Lifetime (live now) | **$89.99 → $149.99** | **¥13,980 → ¥15,000** | **1,999 → 2,499 MXN** | Lifetime was 1.5× annual, so it undercut the subscription. 2.5× annual matches ThinkUp's ratio ($39.99 / $99.99) and keeps it a cash-up-front option, not a discount. Kept, not dropped: it is folded, so it costs no conversion on the first screen. |
| Retention annual `yearly.retention` | $59.99 (no change) | **¥2,100 → ¥3,000** | **1,299 → 499 MXN** | Retention = 50% of the new annual where we changed prices. |
| Monthly `monthly.b` | unchanged | unchanged | unchanged | Not sold on the paywall. |

Other storefronts stay on Apple's equalization from USD (EUR 69.99, GBP 59.99, etc.). No competitor data was collected for them this pass, and PPP cuts in India/Brazil/Indonesia/Turkey are a separate test once there is traffic from those stores.

4. **RevenueCat**: `anicca_variant_b` stays the served offering (targeting rule 7488639479, last-seen app = Anicca iOS). No package change needed; products are unchanged. Chart annotation `chartannot9cb41012e8` marks 2026-12-01 so the before/after is measurable.
5. **App code**: no build. The only hardcoded price is the local StoreKit test file `Anicca.storekit` (lifetime 89.99), handed to OpenCode (team/inbox/opencode.md, T1130-0110-PRICE1).

## 4. How we will judge it (eval)
Compare 14 days before vs after 2026-12-01 in RevenueCat for the Anicca app, JP storefront first: trial starts per paywall view, trial→paid, and proceeds per new customer. Keep JP ¥6,000 if proceeds per JP install do not fall; if JP trial starts fall by more than 60%, test ¥4,800 (Headspace band).

## 5. Readback after applying (ASC API, 2026-11-30 ~01:10 JST)
Raw: `data/anicca-pricing-2026-11-30/readback-2026-11-30.txt` (script `readback.sh`).
- `yearly.b` JPN ¥6,000 start 2026-12-01; old ¥2,100 now `preserved`. MEX 999 start 2026-12-01. USA 59.99 unchanged.
- `yearly.c` JPN ¥6,000 / MEX 999 start 2026-12-01.
- `weekly.b` MEX 199 start 2026-12-01; JPN ¥1,300, USA $7.99 unchanged. `weekly.c` JPN ¥1,300 / MEX 199 start 2026-12-01.
- `yearly.retention` JPN ¥3,000 / MEX 499 start 2026-12-01.
- Lifetime (IAP schedule, base USA, live immediately): USA $149.99, JPN ¥15,000, MEX 2,499 MXN, GBR £149.99, DEU €179.99.
- No Apple review needed for any of this: price changes on approved products are not reviewed.
