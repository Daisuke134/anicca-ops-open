# DAILY-METRICS — live read 2026-12-07 08:45 JST (参謀 executor, seed for T1207-0840-METRICS-ALWAYS)

Rule: every number below was read from a live source in this pass. Anything not readable is UNMEASURED with the reason. The owner of the daily regeneration is @command-code (see team/inbox/command-code.md T1207-0840-METRICS-ALWAYS).

## Apps (App Store Connect Sales daily for installs; RevenueCat overview for subs/MRR/revenue)
ASC installs = first-time downloads (product types 1/1F/1T), window 2026-11-29..2026-12-05 (Apple had not published 12/06 and 12/07 yet). RevenueCat "new customers" is NOT installs (includes server/test UUIDs, see the 11/6-11/8 chart annotation); do not use it as installs.

| App | ASC installs 7d (/day) | ASC installs 14d | Active subs | MRR (USD) | Revenue 28d (USD) | RC new customers 28d |
|---|---|---|---|---|---|---|
| Anicca (Daily Affirmations - Anicca, id6755129214) | 4 (0.57) | 15 | 4 | 12.34 | 0 | 263 |
| Honne: Text Message Decoder | 4 (0.57) | 10 | 2 | 4.13 | 0 | 3 |
| Dhamma Quotes | 2 (0.29) | 5 | 0 | 0 | 0 | 24 |
| Thankful | 2 (0.29) | 2 | 0 | 0 | 0 | 6 |
| For Better Sleep (Sleep Reset) | 1 (0.14) | 2 | 0 | 0 | 0 | 10 |
| STUDIO CHERIE | 1 (0.14) | 1 | 0 | 0 | 0 | 0 |
| Eye Break (EyeBreakIsland) | 0 | 1 | 0 | 0 | 0 | 3 |
| FrostDip | 0 | 1 | 0 | 0 | 0 | 3 |
| Chi Daily, Looksmax/Aura Looks, DeskStretch, Zone2Daily, loopmind, SleepRitual, Micro Mood, affirmdaily, HookTele | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total (iOS)** | **14 (2.0/day)** | **37** | **6** | **16.47** | **0** | |

Unnamed RevenueCat projects (hu, m, sss x2, meo): not re-read this pass (all zero on 2026-11-29); UNMEASURED today.
Anicca RevenueCat charts 2026-11-07..12-07: revenue 0, transactions 0, new trials 0, new paid subscriptions 0. The 4 active subs are older annual/weekly subs (MRR $12.34). ASC sales show no IAP rows in 14 days.
ASC search funnel (team/state/aso-remeasure-2026-12-02.md): App Store search impressions 18 on 12/02, 0 on 12/03-12/05.

## Live read 2026-12-10 00:40 JST (@fo, REVENUE-READ takeover per owner 12/10 0:30 JST #1412 lane handover)

Every number below was read live this pass via team/scripts/tracking/ios_daily.py (ASC Sales SUMMARY + RevenueCat v2 charts, window 2026-12-06..2026-12-08; upserted team/metrics/ios-daily.csv, read_at 2026-12-10 00:39 JST, 36 rows).

ASC Sales (Apple lag: 12/09 not published yet as of this pass):
| Day | Total downloads | Detail |
|---|---|---|
| 2026-12-06 | 1 | |
| 2026-12-07 | 0 | |
| 2026-12-08 | 1 | Honne: Text Message Decoder 1; all other apps 0 |

RevenueCat v2 charts, all apps, 12/06..12/08: revenue $0.00, transactions 0, new trials 0, new paid subscriptions 0 (every app/day in the window read 0).
Active subs / MRR: UNMEASURED this pass (script covers charts revenue/trials_new/actives_new only; the RC overview endpoint used on 12/07 was not re-run).

## Company revenue (recognized, cash-adjacent; from team/finance/REVENUE.md + REVENUE-BY-SOURCE.csv)
2026-07 ¥63,960 | 2026-08 ¥111,534 | 2026-09 ¥56,160 | 2026-10 ¥109,092 (incl. ¥74,612 App Store period totals) | 2026-11 $61.78 (Coconala $31.80 + Capafy $29.97 + x402 $0.01).

## Social (no new snapshot)
Latest remains team/metrics/accounts-snapshot-2026-12-06.json (2026-12-06 20:14 JST); nothing fresher read this pass.
2026-07 ¥63,960 | 2026-08 ¥111,534 | 2026-09 ¥56,160 | 2026-10 ¥109,092 (incl. ¥74,612 App Store period totals) | 2026-11 $61.78 (Coconala $31.80 + Capafy $29.97 + x402 $0.01).
2026-12 so far: UNMEASURED. Coconala dashboard not read since 2026-11-29 (box browser session), Stripe connector needs re-auth, Capafy payout $0 settled (notified $148.58 not paid out), CrowdWorks/Lancers/Upwork not read.
Observed payment notices (costs) November: $1,672.26 vs recognized revenue $61.78.

## Social (Postiz/X API snapshot team/metrics/accounts-snapshot-2026-12-06.json, taken 2026-12-06 20:14 JST; ledger knowledge/muse-vm/ledgers/posts-ledger.md is stale since 11/30)
X @diceai0: followers 1,998 (12/07 07:20; 2,005 on 12/06), originals 189 in 7d, views 40,647 in 7d, median 91 views/post. @selawmqt: 12 followers, 0 posts in 7d.
TikTok (7d): anicca_buddha 3,239 followers / 3 posts / 7,869 views; anicca.jpx 70 / 0 posts / 14,565 views; obou_anicca 19 / 1 / 9,203; anicca.jp4 144 / 1 / 7,735; anicca.he 31 / 0 / 7,518; aniccaaffirmation 150 / 1 / 7,496; honnevideo 40 / 1 / 4,838; anicca_slideshow 6 / 2 / 4,305; aniccaen2 35 / 2 / 3,334; anicca.jp 261 / 1 / 3,168; monk_anicca 241 / 0 / 3,092; honne_reveal 5 / 2 / 2,117. Total TikTok posts 7d: 15 across 12 accounts.
Instagram: every IG account is disabled in Postiz; IG views 7d: monk.mujo 58, anicca.jp.videos 5, anicca.encards 1, others 0; follower counts UNMEASURED (Postiz does not return them).
YouTube @anicca-ai: 20 subscribers, 3 posts / 6 views in 7d. Bluesky/Mastodon: 0-1 posts in 7d, followers 0-5.
App Store taps by channel (14d, human taps, team/metrics/installs-by-channel-latest.md as of 2026-11-30): X 28, Instagram 17, YouTube 3, TikTok 1; installs per channel UNMEASURED (install events carry no ct).

## Ads
Apple Ads (Search Ads): UNMEASURED, no Apple Ads credentials stored (asc ads auth status: none). Spend recorded: none in repo.
TikTok Ads / Meta Ads / Google App Campaigns: not launched (docs/briefs/tiktok-ads-app-install-spec-2026-11-06.md is a spec only). Spend $0.
## UGC / creators
Grade (usegrade.com) and Collabstr: accounts never created, spend $0 (team/growth/PAID-UGC-AFFILIATE.md, 2026-11-30). 10 public Collabstr TikTok creators shortlisted 11/28, nobody contacted. 12/01 instruction t4686u: UGC diffs with no ads and no payments. Creator-attributed installs: 0 (UNMEASURED beyond ct=ugc-* taps, none recorded).
## Live read 2026-12-11 14:37 JST (@fo, T1211-1430-REVENUE-READ per grok-sanbo 報連相; cfo_report.py + build_revenue_ledger.py)

RevenueCat overview (all apps, read 14:35 JST via marketing/cfo/cfo_report.py, sources rc=ok): paid subscriptions 4, trials 1, MRR $12.341, 28-day revenue $0. The 4 paid subs remain older annual/weekly subs (Anicca MRR $12.34 row above still current; no new paid subs since the 12/10 pass).
ASC (latest published day 2026-12-09): new downloads 0; direct 8-day proceeds all currencies 0.
Stripe (ebook/Letter): blocked, no valid key (unchanged). Site: PV total 7,455 / App Store clicks total 19. Postiz: posts only, analytics endpoint 500. PartnerStack: commission rows None (Mac readback; script error 'substring not found' on the PS step).
Not read this pass: Capafy, Coconala, x402 (write_observations.py x402 read failed: base-rpc.publicnode.com 403, timestamp refreshed in observations.json). No inferred numbers.
Ledger: REVENUE-BY-SOURCE.csv/.json rebuilt with today-dated rows; observations.json refreshed.

