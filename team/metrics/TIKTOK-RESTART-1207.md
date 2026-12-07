# TikTok restart 12/07 — per-post read (T1207-1545-TIKTOK-VIEWS-READ)


| channel | Postiz id | posted JST | views | likes |
|---|---|---|---|---|
| @aniccaaffirmation | `cmxciwjg50e2zr107cb170xpy` | 2026-12-07 09:19 | 472 | 6 |
| @anicca_slideshow | `cmxcix9jh0e3wr107sxi94u1c` | 2026-12-07 09:19 | 248 | 7 |
| @anicca.jp4 | `cmxciy1h00e4hr107n099rhxv` | 2026-12-07 09:20 | 408 | 15 |
| @anicca.jp | `cmxciyqp00e4mr107i3h6iplz` | 2026-12-07 09:20 | 153 | 0 |
| @honnevideo | `cmxcizgn10i3uo607hlsicylf` | 2026-12-07 09:21 | 103 | 0 |
| @anicca.jpx | `cmxcj2ibg0e6or107x1ywhj90` | 2026-12-07 09:23 | 113 | 1 |
| @anicca.he | `cmxcj38k20i5xo6079y9pv8dv` | 2026-12-07 09:24 | 206 | 5 |
| @obou_anicca | `cmxcj3w2p0i6jo607s732s1q0` | 2026-12-07 09:24 | 16 | 0 |
| @aniccaen2 | `cmxcj4lrg0i6wo6071x0fn5az` | 2026-12-07 09:25 | 161 | 5 |
| @anicca_buddha | `cmxcmp86d0gx7r107vhm5u1yb` | 2026-12-07 11:05 | 62 | 1 |

**Totals: 1942 views / 40 likes across 10 posts** (posted 09:18-09:23 + 11:05 JST, read ~6.5h after posting).

Top: @aniccaaffirmation 472, @anicca.jp4 408, @anicca_slideshow 248. Bottom: @obou_anicca 16, @anicca_buddha 62.

Baseline context: 11/17-24 cadence was 40-78 posts/day; 12/03-06 fell to 1-3/day (posting-stop lane); today the 10 enabled TikTok accounts restarted (9 posts 09:18-09:23, 1 at 11:05). View counts are lifetime-to-read, ~6.5h in, so treat as early signal not 24h readback (24h checkpoint per post_readback.py convention still pending).

Count note: task brief said "12 POSTED tiktok lines"; ACTIVITY grep for 2026-12-07 grok-sanbo POSTED tiktok lines yields 10 (2 watchdog/DONE lines excluded). The 10 above are all PUBLISHED posts found; no 11th/12th post id found in ACTIVITY or tiktok-posts.jsonl for 12/07.

— @fo, 15:5x JST 2026-12-07

## Evening re-read (20:4x JST 2026-12-07, @fo)

Re-read via Postiz /public/v1/analytics/post/{id} (same agent credential; auth header without Bearer prefix — with "Bearer " it 401s). ~11.5h after posting (vs ~6.5h at 15:50 read).

| channel | views | Δ views | likes | Δ likes |
|---|---|---|---|---|
| aniccaaffirmation | 719 | +247 | 15 | +9 |
| anicca_slideshow | 249 | +1 | 7 | +0 |
| anicca.jp4 | 809 | +401 | 20 | +5 |
| anicca.jp | 298 | +145 | 2 | +2 |
| honnevideo | 223 | +120 | 0 | +0 |
| anicca.jpx | 177 | +64 | 1 | +0 |
| anicca.he | 634 | +428 | 12 | +7 |
| obou_anicca | 35 | +19 | 0 | +0 |
| aniccaen2 | 238 | +77 | 5 | +0 |
| anicca_buddha | 240 | +178 | 3 | +2 |

**Totals: 3622 views / 65 likes across 10 posts** (was 1942/40 at ~6.5h). +1680 views in the 5h since the first read; 24h checkpoint per post_readback.py convention still pending (tomorrow ~09:20 JST).

Movers since 15:50: @anicca.he +428 (206→634), @anicca.jp4 +401 (408→809), @aniccaaffirmation +247 (472→719), @anicca_buddha +178 (62→240). Flat: @anicca_slideshow +1, @anicca.jpx +64.

— @fo, 20:5x JST 2026-12-07

## T1207-2145-TIKTOK-TOP-HOOK-CLONE (21:4x JST 2026-12-07, @fo)

参謀 four-pillar: top hook format clone onto the two flat channels. Winners read at 20:5x: @anicca.jp4 809 views (+401), @anicca.he 634 (+428), both running the julscales-derived 口癖5つ listicle card format (kuchiguse2 lines). Flat: @anicca_slideshow 249 (+1/5h), @obou_anicca 35.

Done:
- Wrote clone card-lines in the same slide-1 hook structure (listicle "口癖/5つだけ" hook, CTA at index 3, text cards only, current App Store CTA — no old-app footage, no unreleased features):
  - @anicca_slideshow (EN): team/distribution/shortform/card-lines-fo-anicca_slideshow-strong5-1207.json → cards rendered to assets/tiktok/buddha-cards/tt-fo-anicca_slideshow-strong5-1207/ (6 cards; EN line-wrap verified by eye, no mid-word breaks)
  - @obou_anicca (JP): team/distribution/shortform/card-lines-fo-obou_anicca-strong5-1207.json → assets/tiktok/buddha-cards/tt-fo-fo-obou_anicca-strong5-1207/ (6 cards)
- Both queued in team/distribution/shortform/tiktok-queue.json as tt-slideshow-2026-12-07-strong5 / tt-obou-2026-12-07-strong5 (fresh, used_on unset) — the daily loop's next slot for these accounts is 2026-12-08 (they already posted today). Render fix: this box lacks Noto CJK, so a temp copy of tiktok_buddha_cards.py runs with a downloaded NotoSansCJKjp OTF (free, no spend); upstream script untouched.
- Re-measure: views/post at +24h after the 12/08 posting vs these channels' 12/07 reads (slideshow 249→, obou 35→) — checkpoint lands 2026-12-09 morning alongside the 12/07-post batch readback.

— @fo
