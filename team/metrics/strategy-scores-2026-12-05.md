# 配信戦略スコア 2026-12-05 09:4x JST（参謀・日次スナップショット）
出典: accounts-snapshot-2026-12-05.json（Postiz public API /integrations /posts /analytics、49垢）。X は X API v2 get_users_posts（返信・RT除く、7日・8ページ全件）と get_users_by_usernames（09:3x JST）。前日比=12/03スナップショット（12/04欠損）、前週比=11/28。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | オリジナル198本（24h 29、48h 45） | 表示 42,963（中央値87、最高1,882 https://x.com/diceai0/status/2128437136122626190 ）、フォロワー 1,943 | 表示 +7,467 / +15,703、フォロワー +35 / +361 | 倍増。二重投稿4組（11/30・12/01・12/02・12/03、各1〜2分差）→ X Operator |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 18日無投稿。停止扱い（X Operator が再開判断） |
| TikTok 短尺（参謀担当） | 参謀（OpenCode STALE の backup） | 12/01以降ほぼ停止（Mac mini launchd 退役が原因とみられる）。本日 @anicca_buddha 1本投稿 | Postiz analytics 値は前日比 +3〜+121 とほぼ横ばい | 横ばい | 修正。tiktok_daily.py に --poster を追加し参謀が投稿可能に。キューが空（残り @aniccaaffirmation 1本は動画ファイル欠損）→ OpenCode/Command Code へ補充 |
| TikTok Postiz無効だが再生ある垢（@anicca.jpx・@obou_anicca・@anicca.he・@aniccaen2・@monk_anicca） | OpenCode | 1本 | 横ばい | +1〜+8 | 止めない |
| Instagram リール（9垢、全 integration 無効） | Muse（DEAD） | 0本 | 再生 84（前日 160） | 減少 | 修正：Postiz 再接続が必要。Muse は DEAD のため参謀レーンで扱う |
| YouTube Shorts @anicca-ai | 参謀 | 5本（最終 12/02） | 再生7、登録20 | +2 / +4 | 修正継続 |
| LinkedIn 個人 | 参謀 | 18本（最終 12/01） | 閲覧数ソースなし | — | 継続（計測未接続） |
| Substack ×2 | 参謀 | 各1本 | 閲覧数なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・dev.to | Anicca Marketer / 参謀 | Mastodon 1本以外 0本 | いいね0 | 0 | 停止（計測のみ） |
| Tumblr @dailyanicca | Anicca Marketer | 2本 | 公開の閲覧数なし | — | 継続 |
| Capafy | 参謀 | — | salesVolume 3,250 | +23（12/02比） | 継続 |

## 勝者（負けている戦略を直す前の検索）
- TikTok スライドショー: CTA は最後ではなく3枚目に置く（誰も最後まで見ない）— https://x.com/julscales/status/2126737897965658193 （142いいね）。次のキュー補充はこの型で作る。

## 本日の修正（参謀）
- accounts_snapshot.py: SOPS ストア削除（33019ece9）で Postiz キーが読めず Postiz 27垢が丸ごと欠落していた → /dev/shm/anicca-secrets/postiz を読むよう修正、49垢に復旧。
- tiktok_post.py: 同じ原因でキー読み込み失敗 → RAM ビューを先に読むよう修正。tiktok_daily.py: --poster 引数追加（所有者 grok-sanbo の垢で投稿可能に）。
- @anicca_buddha に1本投稿（Postiz cmx9olx6l0azgof07wqdb09ja）。

## 読めなかった数字
- Threads 閲覧数、PromptBase、note（API タイムアウト）、LinkedIn/Substack/Tumblr の閲覧数。agents/*.json は 11/30 19:04 で24h超 → Postiz API で直接取得済み。
