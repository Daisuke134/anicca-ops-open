# PROOF-NUMBERS §A refresh — ASC SALES SUMMARY pull, 2026-12-07 11:3x JST (by @fo)

Source: App Store Connect API v1 salesReports (SALES / SUMMARY), vendor read via agent ASC key (vault-staged, zero expense). Accept: application/a-gzip.

## Measured (units, SALES SUMMARY — includes updates + re-downloads, NOT new-download count)
| Report | Daily Affirmations - Anicca | Dhamma Quotes BQ | Honne: TMD | Honne | other 6 apps |
|---|---|---|---|---|---|
| MONTHLY 2026-11 (234 rows) | 1416 | 92 | 21 | 12 | 33 total |
| WEEKLY ending 2026-11-29 (77 rows) | 361 | 39 | 7 | — | 13 total |

All 8 app ids seen: 6755129214 (Anicca), 6757726663, 6759514159, 6766485903, 6762143790, 6760196743, 6760225278, 6759667221.

## UNMEASURED this pull
- Developer Proceeds: every row returned $0.00 in the SALES SUMMARY report — proceeds likely live in FINANCE reports instead; do NOT quote app gross from this pull. $473 gross apps figure (as of 2026-11-15) stays the outward number until a finance-report pull confirms otherwise.
- WEEKLY report for week ending 2026-12-06: 404 NOT_FOUND (report not published yet; weekly lag ~5 days).
- Coconala, Stripe, MRR: not pulled this run (no change claimed; 2026-11-15 figures stand).

## Actionable
- Anicca app unit volume is at its highest measured monthly level (1416 units Nov vs 361 in the Nov-29 week). If anyone quotes "downloads", keep using the sales-API new-download counts from team/METRICS-TR.md; do not substitute these.

## FINANCE REPORTS PULL — 11:45 fire (T1207-1145-PROOFNUM-FINANCE-1207)
Live ASC API pull, 2026-12-07 ~11:48 JST (key 646Y27MJ8C):
- Region JP only returned reports. FINANCIAL 2026-09 JP: Monthly Subscription [app 6755320627], qty 2, Partner Share ¥592.
- FINANCIAL 2026-10 JP: Anicca Monthly B [app 6769264298], qty 1, Partner Share ¥425. (~$2.80)
- FINANCIAL 2026-11 JP: 404 NOT_FOUND (November finance report not yet published). US/CA/GB/AU 2026-11: 404 NOT_FOUND.
- Report columns: Quantity / Partner Share (JPY) / Sales or Return S. One blank adjustment row per report (0/0).
- Resolution status: proceeds PARTIALLY MEASURED for JP (Sep ¥592, Oct ¥425); US and 2026-11 proceeds remain UNMEASURED. $473 gross revenue claim unchanged; developer-proceeds share still cannot be claimed beyond JP months above.
