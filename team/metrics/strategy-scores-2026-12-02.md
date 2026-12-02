# 配信戦略スコア 2026-12-02 09:4x JST（参謀・日次スナップショット）
出典: accounts-snapshot-2026-12-02.json（Postiz public API /integrations /posts /analytics）、X は x.getUsersByUsernames / searchPostsAll from:diceai0 -is:reply -is:retweet（raw: metrics/x/diceai0-originals-7d-2026-12-02.json）。前日比=直近スナップショット(11/30)、前週比=11/25前後。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | オリジナル113本（24h 27、48h 48）＋返信多数（総投稿数 11/30→12/02 で +672） | 表示 32,049、フォロワー 1,887 | 表示 +3,797 / +5,718、フォロワー +130 / +355 | 倍増。トップは「つながりたい」系（629 / 383 / 332）。**新しい二重投稿2組**（12/01 19:18 28秒差・12/02 09:22 19秒差）→ X Operator へ修正依頼 |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 15日無投稿。再開か停止を X Operator が今日決める |
| TikTok 伸び垢 @aniccaaffirmation / @anicca_buddha / @anicca_slideshow | 参謀 | 19 / 15 / 12本 | 7,312 / 8,706 / 4,299 | 前週比 +3,765 / +1,823 / +1,383 | 倍増（同フォーマットを落ち垢 @anicca.jp4 -2,046・@anicca.jp -1,429・@honne_reveal -851 へ） |
| TikTok Postiz無効だが再生ある垢（@anicca.jpx 14,549・@obou_anicca 9,204・@anicca.he 7,511・@aniccaen2 3,173・@monk_anicca 3,078） | OpenCode | 2本 | 計 37,515 | +15 / +739 | 止めない。再有効化は 11/28 から未実施 → Command Code タスクに含める |
| Instagram リール（9垢） | Muse | 0本（全 integration 無効） | 再生 166 | -46 / -97 | 修正（Muse に1行、24h DONE なしは Gemini へ） |
| YouTube Shorts | 参謀 | 7本 | 再生5 | 0 / 0 | 修正継続（勝者 https://x.com/iRetinaPro/status/2121302322751959099 ） |
| LinkedIn 個人 | 参謀 | 27本 | Postiz で閲覧数なし | — | 継続（計測ソース未接続） |
| Substack ×2 | 参謀 | 各1本 | 閲覧数なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・dev.to・note | Anicca Marketer / 参謀 | Mastodon 1本以外 0本 | いいね0 | 0 | 停止（計測のみ） |
| Tumblr @dailyanicca | Anicca Marketer | 4本 | 公開の閲覧数なし | — | 継続 |
| Capafy | 参謀 | — | salesVolume 3,227 | +22 / +105 | 継続 |

## 読めなかった数字
- Threads 閲覧数（threads-token なし）、PromptBase views、note 閲覧数、LinkedIn/Substack/Tumblr の閲覧数。
- agents/*.json（muse.json・muse-relay.json・dr-eggbot.json）が 11/30 19:04 更新で24h超 → Postiz API で直接取得済み、muse・dr-eggbot に1行。
