# 配信戦略スコア 2026-12-07 09:4x JST（参謀・日次スナップショット）
出典: metrics/accounts-snapshot-2026-12-07.json（Postiz public API 49垢）。X は X API v2 get_users_posts（返信・RT除く、end_time でページ送り、182本）・get_posts_counts_recent・get_users_by_usernames（09:3x JST）。前日比=12/06、前週比=11/30 スナップショット。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | オリジナル182本（24h 29、48h 49）、全投稿1957本 | 表示 36175（中央値90、最高1915 https://x.com/diceai0/status/2128437136122626190 ）、フォロワー 2,000 | 表示 -4,472 / +7,923、フォロワー -4 / +243 | 倍増。上位3本すべて「個人開発で〜な人とつながりたい」型（1,915/1,836/1,676）。新しい二重投稿1組（36秒差 2129507938326745534/2129508089955070457）→ X Operator |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 停止扱い（20日無投稿） |
| TikTok 短尺（参謀担当7垢） | 参謀 | 16本（48h 8本、キュー補充が効いて全垢で投稿再開） | 再生7日 合計35,479（buddha 7,283 / jp4 7,184 / aniccaaffirmation 7,121 / honnevideo 4,653 / slideshow 4,182 / jp 2,928 / honne_reveal 2,128） | -1,550 / -1,378 | 修正。投稿は戻ったが再生は全垢で減少 → 勝者の型（下記）で次の補充を作る |
| TikTok OpenCode垢（5垢） | OpenCode | 7本 | 合計35,776（jpx 14,334 / obou 8,646 / he 6,682 / monk 3,094 / aniccaen2 3,020） | -1,533 / -1,724 | 止めない。obou_anicca 失敗6件（empty error）→ OpenCode |
| Instagram リール（9垢、Postiz integration 全無効） | Muse | 0本 | 再生 79 | +27 / -133 | 修正：Postiz 再接続（Muse、SLA超過→代役 @fo） |
| YouTube Shorts @anicca-ai | 参謀（代役 Command Code） | 3本（最終 12/02、117h無投稿、Postiz無効） | 再生6 | +1 / +1 | 修正（優先度低） |
| LinkedIn 個人 | Muse/参謀 | 6本（最終 12/01、133h） | 閲覧数ソースなし | — | 修正：SLA超過→代役 @pickle |
| Substack ×2 / Tumblr | 参謀 / Anicca Marketer | 各1本 | 閲覧数なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・dev.to | Anicca Marketer / 参謀 | 0本 | いいね0 | 0 | 停止（計測のみ） |
| Capafy | 参謀 | — | salesVolume 3,257 | +2 | 継続 |

## 勝者（負けている戦略を直す前の検索、12/07）
- TikTok スライドショー: 「新しい型を作らず、ニッチで再生が出た型の構成（フックスライド・枚数・CTA）をそのまま使い、言葉と画像だけ差し替える」 https://x.com/MaxMirador/status/2125132486107631707
- 450万再生の例：フックは「問題＋約束」1行、ルール5つ、アプリ言及は1回だけ（ルール3・4枚目） https://x.com/MaxMirador/status/2126030981153148985
- 最終スライドにアプリ画面を置く https://x.com/aimirshayan/status/2124770266291093722
→ inbox/command-code.md T1207-0945-TT-WINNER-FORMAT で次の補充に適用。

## 読めなかった数字
- Threads、PromptBase、note、LinkedIn/Substack/Tumblr の閲覧数。agents/*.json（muse・muse-relay・dr-eggbot）は 11/30 19:04 のまま7日 → Postiz API で直接取得済み、muse inbox に1行。
