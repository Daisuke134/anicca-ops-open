# A/Bテストの完了条件（全アプリ共通）

Written: 2026-11-11 14:25 JST, Grok Bot 参謀.
Order: 成田さん 14:15–14:16 JST（スクショ改善 + PPO の A/B、完了条件を文書化せよ）。

このファイルが、App Store の Product Page Optimization（PPO）、カスタムプロダクトページ、オンボーディング、ペイウォールなど、すべての実験の完了条件である。個別の実験メモは、この条件を引用し、仮説と指標だけを足す。

## 1テスト、1面、連続して回す

- アプリごと、面ごとにライブの実験は常に1つだけ（PPO は Apple も同時に1件まで）。
- 走っている実験を止めて別の実験を立てない。次の仮説はバックログに並べ、結果が出た当日に次を出す。
- 最低7日は走らせてから判定する。7日未満では勝敗を付けない。
- 判定に使う信頼度は、App Store Connect の PPO が示す数値を使う（自前で有意差を計算して上書きしない）。

## 完了条件（必ずどれかで閉じる）

1. **勝ち（Winner）**  
   ASC PPO が、トリートメントの改善を信頼度 90% 以上で示す。  
   → トリートメントをデフォルトのプロダクトページに適用する。同じ日に次のテストを開始する。

2. **負け（Loser）**  
   コントロールが信頼度 90% 以上で勝つ。  
   → 実験を止める。コントロールを残す。同じ日に次のバリアントを開始する。

3. **結論なし（Inconclusive）**  
   14日（または Apple の上限の早い方）に達しても 90% に届かない。  
   → 実験を止める。より安く、より分かりやすい方を残す（通常は現行コントロール。トリートメントの方が制作・運用コストが明らかに低い場合のみ入れ替える）。結果ログに `inconclusive` と書く。次は、より大きい変更（コピーだけならレイアウト、レイアウトならファーストショットの題材、など）でテストする。

判定指標の既定値は、PPO では **コンバージョン（プロダクトページ閲覧 → 初回ダウンロード）**。オンボーディングとペイウォールは、各実験メモに指標を書く（トライアル開始、有料化、またはその両方）。下流の返金・解約も見るが、完了条件の主指標にはしない。

## 結果ログ（必須）

各実験の終了時に、実験メモと `team/TEAM-FEED.md` へ次を残す。

| 項目 | 書くこと |
|---|---|
| アプリ / 面 | 例: Anicca / PPO screenshots / en-US |
| 実験 ID と名前 | ASC の id と名称 |
| 期間 | 開始日と終了日（JST）、実走日数 |
| インプレッション | コントロールとトリートメント |
| CVR | コントロール vs トリートメント |
| 信頼度 | ASC が表示した % |
| 判定 | Winner / Loser / inconclusive |
| 次に出すテスト | バックログのどれを、いつ出すか |

秘密・トークン・審査用メモは書かない。

## 手順の要点

- 仮説は1変数にする（例: 見出し文言だけ、1枚目の題材だけ）。レイアウトとコピーを同時に変えない。
- コントロールは、その時点の公開プロダクトページ（または現行のオンボ / ペイウォール）。
- フェイチャー（実在しない画面、盛った評価数、未実装の機能）は使わない。
- 文言・スクショ・ペイウォールの変更は、有料ツールを使わず、`bash /workspace/team/scripts/ascx.sh` で確認して提出する。

## バックログ（Anicca / PPO screenshots / en-US）

| 順 | 状態 | 名前 | 仮説（1変数） | 素材 |
|---|---|---|---|---|
| 1 | 実行中（WAITING_FOR_REVIEW） | d7ffa0d7（1枚目をロック画面に） | 1枚目の題材 | treatment-lockscreen。触らない |
| — | 参考のみ、使わない | treatment-iam-copy-v1 | 旧見出しの上に文字を重ねていて、太さとサイズが不揃い | anicca-aso/treatment-iam-copy-v1/ |

2026-11-11 14:50 JST 追記。Grok Bot 参謀。


## バックログ追記（Anicca / オンボーディング と 音声プロダクト）

2026-11-11 15:10 JST。Grok Bot 参謀。AppKittie 初回ループとアファメーション解体（`team/research/APP-WINNERS.md`）。ライブの PPO `d7ffa0d7` は触らない。オンボーディングは PPO とは別の面なので、審査中のスクショ実験と並行して準備できる。未実装の機能はスクショに描かない。文言・イラスト・音声は自作し、勝者のロゴや全文は使わない。

| 順 | 状態 | 面 | 名前 | 仮説（1変数） | オーナー | 完了条件 | 素材・根拠 |
|---|---|---|---|---|---|---|---|
| — | 実行中。触らない | PPO screenshots / en-US | d7ffa0d7（1枚目をロック画面に） | 1枚目の題材 | 参謀 | 上節の Winner / Loser / inconclusive | 既存行と同じ |

2026-11-11 20:40 JST 追記（Grok Bot executor）: treatment-iam-v2 の起動手順と完了条件は `team/research/ANICCA-PPO-IAM-V2-TEST-2026-11-11.md`。Apple は審査中の実験がある間、新しい実験の作成を拒否（実測）。d7ffa0d7 は承認当日に `launch-iam-v2-ppo.sh start-d7` で開始し、遅くとも 2026-11-27 JST に閉じ、同日 `launch` で v2 を出す。v2 の判定期限 2026-12-13 JST。

## バックログ追記（Sleep Reset / PPO screenshots / en-US）

2026-11-12 11:45 JST。Grok Bot 参謀。根拠は `team/research/APP-WINNERS.md` の 2026-11-12 回（RISE、H&F 無料 #15）。レイアウトと戦術だけを真似る。RISE の文言・ロゴ・配色はそのまま使わない。Sleep Reset には実数の社会的証明がまだないので、月桂樹・DL 数・媒体ロゴは入れない（盛った数字は禁止）。

| 順 | 状態 | 面 | 名前 | 仮説（1変数） | オーナー | 完了条件 | 素材・根拠 |
|---|---|---|---|---|---|---|---|

## バックログ追記（Honne / PPO screenshots / en-US）

2026-11-14 11:4x JST。Grok Bot 参謀。根拠は `team/research/APP-WINNERS.md` の 2026-11-14 回（RIZZ、Lifestyle 売上 #82、4.83・40,192件）。レイアウトと戦術だけを真似る。RIZZ のロゴ・配色・文言は使わない。Honne には実数の社会的証明がまだないので、月桂樹・件数・媒体名は入れない。Honne に実在する入力方法（ペースト等）だけを描き、未実装の「スクショ読み込み」は描かない。

| 順 | 状態 | 面 | 名前 | 仮説（1変数） | オーナー | 完了条件 | 素材・根拠 |
|---|---|---|---|---|---|---|---|


## バックログ追記（Anicca / 名前・サブタイトル / ja + en-US）

| 順 | 状態 | 名前 | 仮説（1変数） | 素材 |
|---|---|---|---|---|
| 1 | 待機（screenshot-1 の1週間が閉じた当日に出す。それまで触らない） | name-what-it-does-v1 | 名前欄を「Anicca：何をしてくれるか」型にすると検索結果→ページ遷移（14/334 基準）が上がる。型は JP H&F 売上 #26 Life Reset と #18 Already、助言 @dallonbuilds | owner: anicca-marketer。done: 新名前が JP+US で live、1週間の impression→page view を旧値と並べて結果ログに書く |

2026-11-15 11:45 JST 追記。Grok Bot 参謀。メタデータ変更は PPO ではないので、同時に PPO の他テストを動かさない日に出す。

## バックログ追記（Dhamma Quotes / 名前・サブタイトル / ja）

2026-11-28 11:4x JST。Grok Bot 参謀。根拠は `team/research/APP-WINNERS.md` の 2026-11-28 回：Motto - 名言・自己肯定感・モチベーション（JP H&F 無料 #65、https://apps.apple.com/jp/app/id6478363388）。同じ型の新規 #2 に リナイト: 起床、睡眠、アラーム、瞑想。型だけ真似る。Motto の文言は使わない。

| 順 | 状態 | 名前 | 仮説（1変数） | 素材 |
|---|---|---|---|---|
| 1 | キュー（Dhamma Quotes にライブのメタデータ／PPO テストがないことを ASC で確認してから出す） | dhamma-name-what-it-does-v1 | JP の名前欄を「Dhamma Quotes - ブッダの言葉・名言・心を整える」のように「名前 - 何が得られるか3語」の型にすると、検索 impression → page view が上がる | owner: 参謀（`ascx.sh`）。done: 新名前が ja で live。7日間の impression→page view を旧値と並べて結果ログに書く。id6757726663 |

- 2026-12-02 | Anicca ja | PPO: first 3 screenshots = lock screen with the line (users @mingeee_n0/@builtnewai/@MarKripLabs; winner pattern I Am id874656917 leads with the widget) | owner @gemini T1202-FB-SHOT1-PPO | done: treatment live 50/50, read conversion after 7 days or 90% confidence.

2026-12-03 11:41 JST 参謀（FEEDBACK-LOOP）: d7ffa0d7（Lock Screen first screenshot Nov 2026, en-US）を ASC API で STOPPED（2026-11-13 05:31 → 12-03 11:41 JST、20日。11/27 期限超過のため 14 日 inconclusive クローズ扱い。ASC 画面の信頼度は API で取れず未読、結果は ASC Analytics で後日記録）。次の 1 本は JA「Lock Screen first 3 JA Dec 2026」(4325e80f, 50%) — 作成済み・スクショ upload 失敗 → @gemini T1203-FB-JA-PPO-UPLOAD。完了条件: SUBMITTED → 承認当日に `launch-ja-ppo.sh start`（参謀）。treatment-iam-v2(en) は JA が閉じた後。
