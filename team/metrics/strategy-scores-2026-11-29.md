# 配信戦略スコア 2026-11-29 09:4x JST（参謀・日次スナップショット）
出典: accounts-snapshot-2026-11-29.json（Postiz public API /integrations /posts /analytics）、X は x.getUsersByUsernames / getUsersPosts（09:3x JST、raw: x/diceai0-originals-7d-2026-11-29.json）。前日比=11/28、前週比=11/22 スナップショット。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | 115本（11/28 24本・11/29 9本で本数回復） | 表示 30,269、フォロワー 1,689 | 表示 +3,009 / -1,496、フォロワー +107 / +274 | 倍増。11/25–27 の本数低下は解消。二重投稿は 11/24 以降なし |
| X @selawmqt | X Operator | 0本（最終 11/17） | 表示0、フォロワー12 | 0 | 停止判断を X Operator へ（12日無投稿） |
| TikTok 短尺（参謀 backup 引継ぎ 9垢） | 参謀 | 194本（失敗20、予約12） | 再生 34,091 | -4,116 / -15,428 | 修正。@anicca.jp4 -8,828・@honnevideo -6,354・@anicca.jp -2,246（前週比）。失敗の大半は Postiz "empty error"。勝者 https://x.com/starter_story/status/2116623432377086285 （15–20垢毎日、勝ちフォーマットの量産） |
| TikTok 伸び垢 @aniccaaffirmation / @anicca_buddha | 参謀 | 32 / 29本 | 8,093 / 7,087 | 前週比 +2,868 / +927 | 倍増（同フォーマットを他垢へ） |
| TikTok Postiz無効だが再生ある垢（@anicca.jpx 14,545・@obou_anicca 9,194・@anicca.he 7,509・@aniccaen2 3,170・@monk_anicca 3,073） | OpenCode（STALE）→ 再有効化は Muse（ブラウザ） | 0本（obou は 17本・失敗13） | 計 37,491 | 前週比 +3,693 | 止めない。Postiz で再有効化して投稿再開 |
| Instagram リール（9垢） | Muse | 0本（全 integration 無効） | 再生 223 | +18 / -63 | 修正（Muse） |
| YouTube Shorts | 参謀 | 5本（予約5） | 再生4 | +1 | 修正継続（勝者 https://x.com/iRetinaPro/status/2121302322751959099 ） |
| LinkedIn 個人 | 参謀 | 28本（失敗2、予約9） | Postiz で反応取れず | — | 継続・計測を直す |
| SEO / AEO / ディレクトリ | 参謀 | — | 本日の GSC 読取なし（11/28 値: 11/17–23 クリック31・表示3,389） | — | 倍増（SEO）、AEO は計測なし |
| Bluesky・Mastodon・Nostr・Telegraph・Substack・dev.to・note | Anicca Marketer / 参謀 | 0本 | いいね0 | 0 | 停止（計測のみ継続） |
| Tumblr @dailyanicca | Anicca Marketer | 6本 | 公開APIなし | — | 継続 |
| Capafy | 参謀 | — | salesVolume 3,196 | +17 | 継続 |

## 読めなかった数字
- Threads（読取経路なし）、PromptBase views、note 閲覧数、YouTube Data API トークンなし。
- 担当エージェントの agents/*.json が古い: muse.json 11/12、muse-relay.json 11/07、dr-eggbot.json 10/31 → Postiz API で直接取得済み。
