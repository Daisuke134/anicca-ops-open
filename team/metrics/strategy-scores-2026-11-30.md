# 配信戦略スコア 2026-11-30 09:4x JST（参謀・日次スナップショット）
出典: accounts-snapshot-2026-11-30.json（Postiz public API /integrations /posts /analytics。今日から Postiz キーを secret.py＝一つの秘密ファイルから読むよう accounts_snapshot.py を修正。修正前は TikTok/IG/YouTube 27垢が欠落していた）、X は x.getUsersByUsernames / getUsersPosts（raw: x/diceai0-originals-7d-2026-11-30.json）。前日比=11/29、前週比=11/23。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | 128本（24h 36本、48h 65本） | 表示 28,252、フォロワー 1,757 | 表示 -2,017 / +8,003、フォロワー +68 / +280 | 倍増。トップは「つながりたい」系（4,023 / 2,584 / 2,007）。新しい二重投稿なし（7日内の2組は 11/23–24 の既知分） |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 13日無投稿。X Operator が再開か停止を判断 |
| TikTok 短尺（参謀担当 9垢） | 参謀 | 171本（失敗20） | 再生 36,857 | +2,766 / +1,715 | 修正（失敗20件を Command Code へ）。落ち: @anicca.jp4 -5,911・@anicca.jp -1,681・@honne_reveal -929（前週比） |
| TikTok 伸び垢 @aniccaaffirmation / @anicca_buddha | 参謀 | 28 / 25本 | 7,583 / 8,619 | 前週比 +3,854 / +2,746 | 倍増（同フォーマットを落ち垢へ） |
| TikTok Postiz無効だが再生ある垢（@anicca.jpx 14,546・@obou_anicca 9,199・@anicca.he 7,511・@aniccaen2 3,170・@monk_anicca 3,074） | OpenCode → 再有効化は Gemini へ再割当（Muse 停止中） | 0本（obou 12本・失敗18） | 計 37,500 | +9 / +1,309 | 止めない。11/29 の Muse 宛て再有効化は未実施 |
| Instagram リール（9垢） | Muse | 0本（全 integration 無効） | 再生 212 | -11 / -60 | 修正（Gemini へ再割当） |
| YouTube Shorts | 参謀 | 6本（予約4） | 再生5 | +1 / +5 | 修正継続（勝者 https://x.com/iRetinaPro/status/2121302322751959099 ） |
| SEO / AEO / ディレクトリ | 参謀 | — | 本日 GSC 読取なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・Substack・dev.to・note | Anicca Marketer / 参謀 | Mastodon 1本以外 0本 | いいね0 | 0 | 停止（計測のみ） |
| Tumblr @dailyanicca | Anicca Marketer | 6本 | 公開の閲覧数なし | — | 継続 |
| Capafy | 参謀 | — | salesVolume 3,205 | +9 | 継続 |

## 読めなかった数字
- Threads の閲覧数（threads-token なし）、PromptBase views、note 閲覧数。
- agents/*.json が古い（muse.json・muse-relay.json・dr-eggbot.json とも 11/29 04:47 更新、24h超）→ Postiz API で直接取得済み、Muse に1行。
