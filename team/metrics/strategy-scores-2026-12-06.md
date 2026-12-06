# 配信戦略スコア 2026-12-06 09:4x JST（参謀・日次スナップショット）
出典: metrics/accounts-snapshot-2026-12-06.json（Postiz public API 49垢）。X は X API v2 get_users_posts（返信・RT除く、end_time でページ送り、189本全件）・get_posts_counts_recent・get_users_by_usernames（09:3x JST）。前日比=12/05、前週比=11/29前後のスナップショット。

| 戦略 | 担当 | 7日の出力 | 7日の結果 | 前日比/前週比 | 判定 |
|---|---|---|---|---|---|
| X @diceai0 | X Operator | オリジナル189本（24h 20、48h 47）、全投稿2,011本（返信込み） | 表示 40,647（中央値91、最高2,089 https://x.com/diceai0/status/2126983593545109890 ）、フォロワー 2,004 | 表示 -2,316 / +10,378、フォロワー +61 / +315 | 倍増。「個人開発で〜な人とつながりたい」型が上位2本（1,649/1,151）→この型を継続。二重投稿4組（5分以内同文）→ X Operator |
| X @selawmqt | X Operator | 0本（最終 11/17） | フォロワー12 | 0 | 停止扱い（19日無投稿） |
| TikTok 短尺（参謀担当7垢） | 参謀 | 48h投稿は @anicca_buddha 1本のみ。5垢（slideshow・jp4・jp・honnevideo・aniccaaffirmation）48h 0本、予約0 | 再生7日: jp4 7,734 / aniccaaffirmation 7,496 / buddha 7,385 / honnevideo 4,838 / slideshow 4,305 / jp 3,168 | buddha +201、他 ±3 で横ばい | 修正。キューは3件だけで mp4 欠損（tt-affirmation-living-home-2026-11-28.mp4）→ Command Code にカード型カルーセル補充を発注（CTAは3枚目） |
| TikTok OpenCode垢（jpx・obou_anicca・he・aniccaen2・monk_anicca） | OpenCode（STALE→代役 Command Code） | 3本（aniccaen2 2、obou 1） | jpx 14,560 / obou 8,934（-280）/ he 7,518 / aniccaen2 3,209（+35）/ monk 3,088 | 横ばい | 止めない。obou_anicca 失敗11件→再アップロード |
| Instagram リール（9垢、integration 全無効） | Muse | 0本 | 再生 52（前日 84） | 減少 | 修正：Postiz 再接続（Muse） |
| YouTube Shorts @anicca-ai | 参謀 | 4本（最終 12/02、失敗1、Postiz無効） | 再生5 | -2 | 修正継続（再生がほぼゼロ。優先度低） |
| LinkedIn 個人 | 参謀 | 10本（最終 12/01） | 閲覧数ソースなし | — | 継続（計測未接続） |
| Substack ×2 / Tumblr | 参謀 / Anicca Marketer | 各1本 | 閲覧数なし | — | 継続 |
| Bluesky・Mastodon・Nostr・Telegraph・dev.to | Anicca Marketer / 参謀 | Mastodon 1本以外 0本 | いいね0 | 0 | 停止（計測のみ） |
| Capafy | 参謀 | — | salesVolume 3,255 | +5 / +59 | 継続 |

## 勝者（負けている戦略を直す前の検索）
- TikTok スライドショー: CTA は最後ではなく3枚目 — https://x.com/julscales/status/2126737897965658193 （12/05記録、今回の補充発注に適用）。
- X: 自社の勝ち型（つながり募集＋何を作っているか1行）が7日上位2本。外部勝者の新規検索は今回なし（勝っている戦略のため）。

## 本日の修正（参謀）
- metrics/x-users.json が 11/30 のまま（@diceai0 フォロワー 1,757 と表示されていた）→ X API で 12/06 値に更新、snapshot 再生成。ページ送りを next_token ではなく end_time で行わないと 23本で打ち切られることを確認（X API が next_token を返さない）。
- TikTok キュー補充を Command Code に発注（inbox/command-code.md T1206-0940-TT-QUEUE）。

## 読めなかった数字
- Threads、PromptBase、note、LinkedIn/Substack/Tumblr の閲覧数。agents/*.json（muse・muse-relay・dr-eggbot）は 11/30 19:04 のまま6日超 → Postiz API で直接取得済み、各inboxに1行。
