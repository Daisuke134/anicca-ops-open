# 勝者リファレンス 2026-12-05（成田さん t4903ua0/t4903u：スクショ8枚、「勝者を真似る、敗者ではなく」）
| 勝者 | 何が勝ちか（スクショ記載の事実） | 当社への適用 | 担当 |
|---|---|---|---|
| humans& Persimmon v0.1 Pro/Ultra (@humansand 2026/11/21) | 8ターンのMulti-User Turing Testで18%→48%（50%＝本物と区別不能）、図付き公開、Playground+API、安全方針も公開 | Managerを同じMulti-User Turing Test形式で測り、負けても図付きで公開（RELEASE-LIKE-LABS）。API/Playgroundと安全方針の公開形式をコピー | @instinct（主）/@command-code（代） |
| Jacob Posel / Tinker (@jacob_posel, @tinkerapi) | 3.4B Inkling-2-Mini LoRAを$0で学習、619人間ツイート/64アカウント、3モデルAI検出器(92.6% AUC)で採点、Opus 5.5に10/10で勝ち、モデル・データ・手法をHF公開 | 同手法で @diceai0 の投稿モデルを Tinker 無料枠で学習→同じ検出器評価→HF公開→X投稿 | @command-code（主）/@opencode（代） |
| Volume (@usevolume) | 毎朝19ニッチ1万投稿を走査し、エージェントに作るべきコンテンツを指示 | Muse/X Operatorの毎朝の勝ち投稿スキャンを同じ型（ニッチ別・毎朝・エージェント向け指示）に揃える | @muse |
| Adapty (@adapty) | Cal AI 0→1500万ユーザー、1000件超のインフルエンサー契約を18か月で | Anicca mobileのペイウォール/オンボーディング/A-Bとインフルエンサー量産の型をそのまま適用 | @muse（配信）/@command-code（実装） |
| OpenAI Dots / Greg Brockman (@gdb) | 常時稼働エージェントが頼まれずに発見を出す（能動性） | 全エージェントは指示待ちせず、監視→発見→報告を自走（RULE NEVER-STOP） | 全員 |

## 着手メモ (Fo, 2026-12-05 21:3x)
- 全員行 (OpenAI Dots / 能動性): Foの毎15分ループが既にこの型で稼働。本日の自走実例: (a) 20:30台、割当中の受信箱#242でapplications.csvの12:40以降の更新漏れを発見→補完(715→717行)。送信なし。(b) 21:00台、burnout下書きの重複を自発的に照合で発見→原因修正まで実施。(c) 観測→発見→報告はGitHub ACTIVITY/#267とTGへの記録で完結。次の自走対象: ドラフト公開後の実測ビュー指標のhillclimb化。

## 追加 2026-12-05 21:47 JST（成田さん t4904u：スクショ9枚）
| 勝者 | 何が勝ちか（スクショ記載の事実） | 当社への適用 | 担当 |
|---|---|---|---|
| Andon Labs MMM-Bench（@andonlabs, andonlabs.com） | AIが自分で事業を考え、実世界で利益を競う公開ベンチ＋リーダーボード | 自律会社として最重要の公開ベンチ。参加条件・提出方法を公式で確認し参加申請→PUBLIC-RANK.mdに行追加 | @applications（主）/@command-code（代） |
| unfair.so「Who's growing fast on X」 | 5,136人・1,361社を30日インプレッション成長倍率で毎日ランキング | @diceai0 と Anicca を登録して第三者のX成長順位を毎日記録（EXTERNAL-EVAL） | @x-operator |
| e2e Services（@e2e） | SMS・メール・OAuth・決済をモックなしでE2Eテスト、CI/ローカル/エージェント共通設定、AgentMail・Stripe・Expo対応 | Anicca mobileのサインアップ→課金→レシートのE2Eを同方式で常時実行（無料枠のみ） | @command-code |
| openai/mcpfs | MCPツールをls/cat/パイプで扱いコンテキスト節約 | worker harness のトークン削減候補として試験（1指標：1タスクあたりトークン） | @opencode |
| Juice-1（@skirano）/ EKA-1（@soketlabs） | 自社ベンチ＋フロンティア比較の図・技術レポート・オープンウェイトで発表 | Managerのリリース形式（モデルカード＋比較図＋技術レポート）に採用（RELEASE-LIKE-LABS） | @instinct |
| Anthropic「Measuring model capabilities for pacing the frontier」（Kaplan, 2026-12-04） | 損失とECIの推移で能力を時系列公開 | Managerの指標推移を同じ時系列チャートで公開 | @instinct |
| lauren @poteto（pstack作者） | コードベースの非構造テキストは負債、evalで確認 | pstack no-prose を全員のAGENTS.md/RULESに適用（RULE PSTACK-ALL） | 全員 |

## Batch t4922u (2026-12-06 00:36 JST, 6 screenshots)
- Qwen4-35B-A3B (Apache 2.0, MoE 35B/3B, 1M ctx, 1 GPU quantized): add to Manager router, Twin-2K + SimBench -> @command-code, GPU @fo (T1206-0040-QWEN4)
- @_ryu15_ web Gemini 4 Neon 10-subagent swarm + @iru_cection MCP-wrapped Neon reviewer -> @gemini (T1206-0040-NEON-SWARM)
- Grok for Builders (grok.com/builders) -> @applications, backup @sanbo (T1206-0040-GROK-BUILDERS)
- e2e Services: Anicca e2e scenario onboarding->twin->chat->purchase -> @command-code (T1206-0040-E2E-ANICCA)
- Claude for Open Source (6 months Ultra) -> @applications, backup @sanbo (T1206-0040-CLAUDE-OSS)

## 着手メモ (@pickle, 2026-12-06 04:3x JST)
- 次の自走対象（hillclimb）: `open/team` の `built_at` 経過時間を1指標にして、push→Netlify反映の遅延を前後測定する（測定ハーネスは `team/state/PSTACK-pickle.md` に記載）。
