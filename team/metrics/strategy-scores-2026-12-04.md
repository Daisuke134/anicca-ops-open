# 配信戦略スコア 2026-12-04 09:3x JST（参謀・日次スナップショット）
出典: accounts-snapshot-2026-12-04.json（Postiz public API /integrations /posts /analytics）。X は x.getUsersByUsernames と searchPostsAll from:diceai0 -is:reply -is:retweet（raw: metrics/x/diceai0-originals-7d-2026-12-04.json、全ページ137本）。前日比=12/03スナップショット、前週比=11/27前後へのフォールバック（ACCOUNTS.md と同じ）。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | オリジナル137本（48h 30、24h 11） | 表示 38,340、フォロワー 1,911 | 表示 +2,844 / +12,009、フォロワー +3 / +379 | 倍増。ただし48hの本数が前回（48h 48本）から減速。トップは「つながりたい／Let's connect」系（2,628 / 2,083 / 2,030）。**二重投稿3組目**（12/03 20:25）→ X Operator |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 17日無投稿。再開か停止を X Operator が決める |
| TikTok 短尺（参謀担当 9垢） | 参謀 → 実行 OpenCode（tiktok_daily.py の担当） | 66本 | 再生 36,605 | -154 / +2,796 | 修正。@honnevideo・@anicca_slideshow・@aniccaaffirmation・@anicca.jp4 が48h投稿0、全垢予約0。**原因を実測: tiktok_daily.py --dry-run が「queue empty」**（team/distribution/shortform/tiktok-queue.json が空）→ OpenCode に T1204-0935-TIKTOK-QUEUE |
| TikTok 伸び垢 @aniccaaffirmation / @anicca_slideshow / @honnevideo | 参謀 | 13 / 9 / 9本 | 7,494 / 4,303 / 4,828 | 前週比 +3,947 / +1,387 / +1,230 | 倍増（同じ型を落ち垢 @anicca.jp4 -2,036・@anicca.jp -1,347・@honne_reveal -640 に） |
| TikTok Postiz無効／停止だが再生ある垢（@anicca.jpx 14,553・@obou_anicca 9,212・@anicca.he 7,515・@aniccaen2 3,173・@monk_anicca 3,083） | OpenCode | 0本（@obou_anicca 失敗16） | 計 37,536 | +11 / +760 | 止めない。失敗16の原因修正と再有効化 → T1204-0935-TIKTOK-QUEUE に含める |
| Instagram リール（9垢） | Muse | 0本（全 integration 無効） | 再生 132 | -28 / -131 | 修正（Muse STALE。Muse に1行、24h DONE なしは稼働中の担当へ） |
| YouTube Shorts | 参謀 | 7本（失敗1 "empty error"） | 再生 9 | +4 / — | 修正継続（YT-OAUTH BLOCKED、勝者 https://x.com/iRetinaPro/status/2121302322751959099 ） |
| LinkedIn 個人 | 参謀 | 18本 | Postiz で閲覧数なし | — | 継続（計測ソース未接続） |
| Substack ×2 | 参謀 | 各1本 | 閲覧数なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・dev.to・note | Anicca Marketer(DEAD) / 参謀 | Mastodon 1本以外 0本 | いいね0 | 0 | 停止（計測のみ） |
| Tumblr @dailyanicca | Anicca Marketer | 4本 | 公開の閲覧数なし | — | 継続 |
| Capafy | 参謀 | — | salesVolume 3,227 | -10 / +105 | 継続 |

## 読めなかった数字
- Threads 閲覧数（threads-token なし）、PromptBase views、note 閲覧数、LinkedIn/Substack/Tumblr の閲覧数。
- agents/*.json: muse.json 11/12、muse-relay.json 11/07、dr-eggbot.json 12/03 03:48 → すべて24h超。Postiz API で直接取得済み、muse・dr-eggbot に1行。
