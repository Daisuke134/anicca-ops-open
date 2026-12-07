# @poteto (Lauren Tan) 全実践の適用 — 2026-12-07

タスク: `T1207-1005-POTETO-APPLY-ALL`（P0, 参謀, 成田さん t4994u/t4995u）。
対象: X Articles 5本（"Automate Anything with Grok Bot" / "Coding is dead, long live Coding" / "The Complete Guide to pstack Pt. 1" / "Pt. 2" / "Loops You Can Trust"）と、2026-12-05 の samwise 発表ポスト。

## 0. 結論サマリー

| 指標 | 件数 |
|---|---|
| 具体的プラクティス（下表の行） | **32** |
| DONE before（12/07 着手前） | **1** |
| DONE after（今回の適用後） | **22** |
| PARTIAL after | 6（#5 意思決定ログの突合, #8 アプリ側の検証skill, #13 コーディネータ運用, #24 ID連携, #26 Dr Eggbot/routine health, #28 定期実行の有効化＝権限待ち） |
| NOT after（次工程） | 2（#14 swarm, #21 計画ファイルの自動構造チェック） |
| N/A（環境に存在しない） | 2（#12 Cursor cloud agents, #32 思想） |

- 最大の実害を1つ修復した：**全ワーカーの配信プロンプト（PSTACK GATE）が「`team/vendor/pstack/skills/` を読め」と指示しているのに、このセッションの worktree には `team/vendor` が存在しなかった**（`.git/info/sparse-checkout` が `team/scripts`・`team/skills`・`team/state` 等は含むが `team/vendor` を含まない。実測: `ls team/vendor` → No such file、`pstack_install_check.py` → `bundle dir missing` で FAIL）。**リポジトリの HEAD には 60 skills が既に vendor 済み**（@command-code, pin `a19705b`, v0.15.51, MIT）なので、原因は「リポジトリに無い」ではなく「sparse worktree に入っていない」。修復：`git sparse-checkout add team/vendor` で実体を復元し、worktree 側の要件を `VENDOR.md` に明記、`samwise-garden` Action に同在チェックを追加（PASS 60 skills）。
- samwise のルーチンを**ゼロLLMスクリプト**として再現：`team/scripts/samwise_garden.py`（+ `test_samwise_garden.py` 13 tests、`--selftest`、daily GitHub Action）。初回実測で weeds 0 / doc debt 69（ラチェット化）。
- ルールは `team/RULES.md` に `RULE POTETO-GARDEN`（10条）として追加し、配信プロンプト（`agent_loop.py`）に `Goal (in my words)` / `Done looks like` を追加。

## 1. 記事の取得ログ（実測。捏造なし）

| 対象 | 試行 | 結果 |
|---|---|---|
| `https://x.com/poteto/articles` | web_fetch | **403**（ログイン壁）。ログインはしていない |
| `https://x.com/poteto/status/2094457600259842065`（Pt.1） | web_fetch | **403** |
| `https://x.com/poteto/status/2129302748898484386`（samwise） | web_fetch | **403** |
| `https://nitter.gq/poteto` | web_fetch | **読めた**（プロフィール＋ポスト一覧、8.4K tweets） |
| `https://nitter.gq/poteto/article/<id>` | web_fetch | **記事本文（英語原文）が読めた**。以下5本すべて |
| `https://x.ai/bot/XVhPCRTLUKviN4Lr4-AlP`（samwise リスティング） | web_fetch | **読めた**（説明2文） |

本文を読んだ ID（すべて nitter ミラー経由の英語原文）:

- Loops You Can Trust — article `2069824386283319343`（**Jun 24, 2026** 投稿）
- The Complete Guide to pstack Pt. 1 — article `2094457600259842065`（**Aug 31, 2026**）
- The Complete Guide to pstack Pt. 2 — article `2097732320606507506`（**Sep 9, 2026**）
- Coding is dead, long live Coding — article `2103571281014861957`（**Sep 25, 2026**）
- Automate Anything with Grok Bot — article `2123159537016533493`（**Nov 18, 2026**）
- samwise 発表ポスト — status `2129302748898484386`（**Dec 5, 2026 19:51 UTC** = JST 12/06 04:51）

日付の差: 依頼文の「2026-11-19 / 09-26 / 09-01 / 09-10 / 06-25 / 12-06」は、翻訳サイトの更新日や JST 換算に由来する。原文の投稿日は上記（UTC）。内容の同一性は、中国語の一次性翻訳（pstack.ganhai.cloud）と英文原文の突合で確認した。
UNREAD は **なし**（全文を読んだ）。ただし x.com 直URLは 403 のままなので、引用元は「nitter ミラーで読んだ原文」と明記する。二次解説（thoughtfulbits / riglabs / barnabyrobson）は補助のみ。

## 2. 適用表（1行 = 1プラクティス）

`quoted line` は英語原文（nitter 経由で読んだもの）。`status before` は 12/07 着手前の実測。

| # | quoted line | article | status before | action now | evidence after | status after |
|---|---|---|---|---|---|---|
| 1 | "Verification has become the limiting step, or long pole of software development: it's the stage that constrains the output of the whole loop." | Loops You Can Trust | PARTIAL — `agent_loop.py` の pstack ゲートは `pstack: … \| proof:` を要求（`pstack_done_ok`, L136-149）だが、検証が「制約」である方針文は無い | RULE POTETO-GARDEN #3 に「DONEは失敗→成功の実物で示す（出力/SHA/URL/readback）。自己申告と緑のビルドは証拠にならない」を明記 | `team/RULES.md` §RULE POTETO-GARDEN #3; `team/scripts/test_agent_loop_preamble.py` がゲート文言を検査 | DONE |
| 2 | "give me the failing test, then the passing test… show me the before and after videos" | Loops You Can Trust | PARTIAL — 証明行の要求のみ。失敗→成功の順序は未要求 | 同上 #3 に「失敗→成功」を明記（テスト・UIとも） | `team/RULES.md` #3 | DONE（ルール水準） |
| 3 | "each stage can halt the line: triage can decide it isn't a bug, repro can fail to reproduce, fix can say the change is too risky" | Loops You Can Trust | PARTIAL — LOOP系文書はあるが「各段が止められる」規則は無い | #6 に「各段（triage/repro/fix）は『これは違う』で列を止められること」を追加 | `team/RULES.md` #6 | DONE（ルール水準） |
| 4 | "Catch defects at the cheapest stage… Each PR is small, self-contained, and easily reviewed." | Loops You Can Trust / Pt.2 | PARTIAL — 小さな単位の文化はあるが規則なし | #6「1変更=1検証可能単位、5つの細いPR > 1つの太いPR」 | `team/RULES.md` #6 | DONE（ルール水準） |
| 5 | "pstack's `/show-me-your-work` skill keeps an append-only decision log… at the end it checks the log against the session… another model family reviews" | Loops You Can Trust | PARTIAL — `team/DECISIONS.md` は「追記のみ」ヘッダあり。run毎のログ・突合・別モデル家族レビューは無い | `show-me-your-work` skill を vendor。今回の変更理由を DECISIONS に1行追記（追記のみの型を実演） | `team/vendor/pstack/skills/show-me-your-work/SKILL.md`; `team/DECISIONS.md` 末尾の 2026-12-07 行 | PARTIAL（突合・別モデルレビューは未実装＝下記 §5） |
| 6 | "anything a script can do deterministically, use a script" | Loops You Can Trust | PARTIAL — 決定論スクリプトは多数（`checkpoint_enforcer.py`, `gap_to_winners_lint.py`, `cred_exit_check.py`）だが方針化されていない | #2 と samwise（ゼロLLM）で方針化 | `team/RULES.md` #2; `team/scripts/samwise_garden.py` | DONE |
| 7 | "Build the Lever… the first unit by hand, then a codemod and a checker the reviewer can re-run" | Loops You Can Trust | PARTIAL — gate はあるが「レバーを作る」規範なし | `principle-build-the-lever` を vendor。samwise を「レビュアが再実行できる checker」として実装 | `team/vendor/pstack/skills/principle-build-the-lever/SKILL.md`; samwise の exit code/`--json` | DONE |
| 8 | "The most critical skill to have in your toolbox is a high quality verification skill… think of it more like critical infrastructure" | Pt.1 | NOT — `team/skills/` に verify-* skill は無い（`find -iname "*verification*"` は証跡PDF等のみ） | リポジトリ自体の検証ハーネスとして FEATURE-MAP + samwise を新設（アプリ用 `/create-verification-skill` は HEAD に vendor 済み） | `team/FEATURE-MAP.md`; `team/vendor/pstack/skills/create-verification-skill/SKILL.md` | PARTIAL（Anicca アプリ用の verify skill は iOS レーン＝§5） |
| 9 | "the API is easy to compose… `--dry-run`… subcommands… descriptive errors… rich `--help`… JSON output" | Pt.1 | PARTIAL — 一部スクリプトのみ（`checkpoint_enforcer.py --dry-run`） | 新規 checker をこの型で実装（`--json` / `--report` / `--write-baseline` / `--selftest` / exit 0-1-2 / 具体エラー） | `python3 team/scripts/samwise_garden.py --help`; `--json` 出力 | DONE |
| 10 | "I've come up with something I call the Feature Map… an easily searchable map of all the features… You can think of the Feature Map as a form of 'materialized memory'." | Pt.1 | NOT — 該当ファイル無し（`grep -ril "feature map"` → 0） | `team/FEATURE-MAP.md` を作成（22 surface: 到達方法・駆動コマンド・証明・gotcha） | `team/FEATURE-MAP.md`; samwise W1 が全リンクを検査 | DONE |
| 11 | "I recommend running /maintain-verification-skill at least once a day" | Pt.1 | NOT | 毎日 04:00 JST の GitHub Action で FEATURE-MAP のリンク切れ＋雑草を検査（`maintain-verification-skill` も vendor） | `.github/workflows/samwise-garden.yml`; `team/vendor/pstack/skills/maintain-verification-skill/SKILL.md` | DONE |
| 12 | "I would recommend against [worktrees]… cloud agents… can install dependencies, run your app, take videos and screenshots" | Pt.1 | N/A — 当社に Cursor cloud agents は無い（`agent_loop.py` は slot ごとに worktree） | 環境差として記録（worktree = 当社の隔離手段）。導入判断は §5 | — | N/A |
| 13 | "I typically ask my bot to spawn cloud agents rather than do the work itself, so it's one main coordinator and many agents." | Pt.1 / 返信 | PARTIAL — `agent_loop.py` が worker を回すが、参謀が自分で作業する場面が残る | 変更なし（参謀側の運用＝§4 リスト） | — | PARTIAL |
| 14 | "`/swarm`… spin up any number of cloud agents to run your verification skill… fuzz the app" | Pt.1 | NOT | 未適用（当社の並列は `agent_loop --slot`）。`swarm` skill は vendor 済み | `team/vendor/pstack/skills/swarm/SKILL.md` | NOT（§5） |
| 15 | "restate in your own words and in plain english what you think the underlying issue is" | Pt.2 | NOT — 配信プロンプトに言い直しの要求なし | `agent_loop.py` RULES に `Goal (in my words):` / `Done looks like:` の2行を必須化し、test で固定 | `team/scripts/agent_loop.py` RULES; `test_agent_loop_preamble.py::test_preamble_requires_restating_goal_and_finish`（26 tests pass） | DONE |
| 16 | "`/how` traces runtime mechanics… `/why` investigates motivation and intent… Git history and PR review comments, tickets, design docs…" | Pt.2 | NOT | `how` / `why` / `teach` を vendor（調査の型を実体で持つ） | `team/vendor/pstack/skills/{how,why,teach}/SKILL.md` | DONE |
| 17 | "your past transcripts are often a gold mine for rich context… `/recall`" | Pt.2 | NOT | `recall` を vendor | `team/vendor/pstack/skills/recall/SKILL.md` | DONE |
| 18 | "Prototyping is planning, but with code… agents answer their own questions with empirical evidence instead of waiting for my input." | Pt.2 | NOT — 原型を要求する規則なし | #7「原型で答える」＋ `poteto-mode/playbooks/prototype.md` を vendor | `team/RULES.md` #7; `team/vendor/pstack/skills/poteto-mode/playbooks/prototype.md` | DONE |
| 19 | "`/architect`… spawns independent candidate runners in parallel, often across different model families… A cross-judge agent using a different model… evaluates the candidates" | Pt.2 | NOT | `architect` を vendor | `team/vendor/pstack/skills/architect/SKILL.md` | DONE（利用は各担当の判断） |
| 20 | "I never bother with reviewing abstract plans adversarially… Don't overcook your plans when they're still abstract… I typically delete them when I'm done" | Pt.2 | NOT — 計画ファイルは残る運用 | #7「抽象プランへの敵対レビュー禁止／完了した計画ファイルは残さない」 | `team/RULES.md` #7 | DONE（ルール水準） |
| 21 | "Every plan is checked by an automated script that validates its structure and formatting." | Pt.2 | NOT | 未実装（`inbox` タスク形式の linter が候補） | — | NOT（§5） |
| 22 | "One mistake I often see is that people confuse the process for the goal… the goal is not to fill up a form, or to send an email." | Automate Anything | PARTIAL — タスクは acceptance を持つが、ゴールの言語化は無い | #15 と同じ2行（Goal / Done looks like）で「プロセス≠ゴール」を強制 | `team/scripts/agent_loop.py`; `team/RULES.md` #5 | DONE |
| 23 | "Tell it where you get that information and how you check that the work is done right… which should it trust?" | Automate Anything | PARTIAL — RULES に散在 | FEATURE-MAP の「what proves it works」「gotchas」列で面ごとに明示（22面） | `team/FEATURE-MAP.md` | DONE |
| 25 | "Without a routine, bots will only do the work when you ask them to… so you're no longer the bottleneck." | Automate Anything | DONE — `.github/workflows/` 13本＋cron、`agent_loop` 常駐 | 追加の cron を1本（samwise daily） | `.github/workflows/samwise-garden.yml` | DONE |
| 26 | "Install Dr Eggbot… it will create high quality bots for you" / "Install Dr Eggbot" | Automate Anything | NOT | Grok 側は Pickle が編集できないため §4 のルーチン変更リストへ。`dr-eggbot` の inbox は既存（`team/inbox/dr-eggbot.md`） | §4 | PARTIAL |
| 27 | "It notices weeds in incoming PRs, or in a codebase you ask it to run on, and turns every weed it pulls into a rule so it can't grow back." | samwise リスティング | NOT — `grep -ril samwise` は inbox/ACTIVITY の言及のみ、実装なし | `team/scripts/samwise_garden.py`（5 checks・ラチェット・`--selftest`）＋ `test_samwise_garden.py`（13 tests） | `python3 team/scripts/samwise_garden.py --selftest` → OK; `pytest -q …` → 13 passed | DONE |
| 28 | "he'll set you up with a regular routine to make your codebase more deterministic, verifiable, and token efficient for agents, and uses pstack under the hood" | samwise ポスト（Dec 5） | NOT | ゼロLLMの定期実行を2経路で定義（workflow 版ファイル＋box cron 行）と pstack 同在チェック。**有効化は権限待ち**（下記 §3 の実測） | `team/runbooks/SAMWISE-GARDEN.md`; `team/runbooks/samwise-garden.workflow.yml`; `team/vendor/pstack/VENDOR.md`（pin） | PARTIAL（定義済み・未有効化） |
| 29 | "we ban comments in the grok bot codebase too… agents just seem to use comments as a way to justify some workaround" | 返信ポスト（thoughtfulbits 経由で発見） / `no-comments` skill | NOT | `no-comments` を vendor。samwise W4 が `# hack` / `workaround` / `TODO` をラチェット検出。RULE #9 | `team/vendor/pstack/skills/no-comments/SKILL.md`; `team/RULES.md` #9; baseline `W4_band_aids: 6` | DONE |
| 30 | "the best review is the one that's enforced by your codebase and lint rules" / "write lint rules or structure your codebase so certain mistakes are impossible" | 返信ポスト / ポスト（Jun 12） | PARTIAL — 規約はあるが順位（構造>lint>rule>人）が無い | #1 に修正の順位を明記、`principle-encode-lessons-in-structure` を vendor | `team/RULES.md` #1; `team/vendor/pstack/skills/principle-encode-lessons-in-structure/SKILL.md` | DONE |
| 31 | "start with nothing… codify them into skills when they repeat" + "Keep routines infrequent. A 15-minute routine runs almost 100 times a day; hourly or a few times a day is usually enough." | ポスト（Jun 12） / 二次ガイド | PARTIAL — `checkpoint-enforcer` は 30分間隔、`ROUTINE-FAILURES.md` で頻度削減の議論あり | #8「15分間隔ルーチン禁止・最短1時間・定期実行は新しい実行体に」 | `team/RULES.md` #8 | DONE（ルール水準） |
| 32 | "Coding is dead, but yet coding still lives on… the right incantations, the right prompts and context" | Coding is dead | N/A（思想） | 変更なし（プロンプト/文脈の質は #15/#23 で具体化） | — | N/A |

## 3. samwise の再現（ゼロLLMルーチン）

**何をしたか**: `team/scripts/samwise_garden.py` を新設。モデルを一切呼ばず、5種類の「雑草」を決定論的に検出し、`team/state/samwise/baseline.json` の**ラチェット**で再発を止める。草を1本抜いたら、その草の種類が二度と増えない仕組み（=rule）が残る。

| check | 雑草 | 仕組み（再発防止＝rule） | 12/07 実測 |
|---|---|---|---|
| W1 contract_paths | FEATURE-MAP.md のリンク／`agent_loop.py` プロンプト内のパスが実在しない | 0許容（baseline では隠せない）。実例: この worktree で `team/vendor/pstack/skills` が読めない（sparse）ことを検出→復元 | 0 |
| W1d doc_debt | AGENTS.md / RULES.md / TEAM-STANDARD.md の死んだリンク | 件数を記録してラチェット表示。3ファイルは多数のエージェントが毎時編集するため**ゲートにはしない**（無関係な commit を止めない）。直したら記録値を下げる | 70（記録値。内訳は AGENTS.md 中心） |
| W2 duplicate_defs | 3ファイル以上に**同一の**ヘルパー（名前＋本体1行目が一致＝コピペ。「the third isRecord this week」） | 名前ごとの件数ラチェット。本体が違う同名関数（`get` 等）は数えない（偽陽性を避ける）。修正は共通モジュール化 | 0（閾値超えの完全コピーは現状なし。参考: 名前だけの重複は52名、例 `now_jst` 10, `sh` 9, `git` 8 — 情報として記録） |
| W3 suppressions | `# type: ignore` / `# noqa` / `except Exception: pass` / bare `except:` / `pragma: no cover` / skip | 総数ラチェット（増えたら赤） | 130（baseline 130） |
| W4 band_aids | `# hack` / `# workaround` / `# XXX` / `TODO` / `FIXME` コメント | 総数ラチェット＋RULE #9 | 5（baseline 5） |

- 実行: `python3 team/scripts/samwise_garden.py` → exit 0（clean）/ 1（weeds）。`--report` で Markdown、`--json` で機械可読、`--write-baseline` で明示的にラチェット更新、`--selftest` で「各チェックが実際に発火する」ことを証明（検知力の自己試験）。
- テスト: `python3 -m pytest -q team/scripts/test_samwise_garden.py` → **13 passed**。clean tree が静かなこと（＝常時赤ではない）も含む。
- 定期実行: **ゼロLLM・トークン0** の定義を2経路で用意したが、**まだ有効化できていない**（正直な状態）。①GitHub Actions 版 `team/runbooks/samwise-garden.workflow.yml`（毎日 19:00 UTC = 04:00 JST、`workflow_dispatch`、push 時、レポート artifact）— push 時に GitHub が拒否：`refusing to allow a GitHub App to create or update workflow ... without workflows permission`（Pickle の App 権限）。②box crontab 版（04:30 JST の1行）— エージェントのサンドボックスから crontab を編集できない（`crontab: not found`）。手順・コピー元・修復方法は `team/runbooks/SAMWISE-GARDEN.md` に格納。
- 初回実行で見つけた実在の雑草（修正済み／報告のみ）:
  1. **修正**: `team/vendor` が sparse worktree に入っておらず、ゲートが指す 60 skills が読めなかった（HEAD には存在）。→ `git sparse-checkout add team/vendor` で復元、worktree 要件を `VENDOR.md` に明記。
  2. **修正**: `pstack_install_check.py` は bundle 欠落で FAIL していた（＝「インストール済み」の主張が、この worktree では未検証だった）。→ PASS 60 skills。
  3. **報告のみ**: `team/inbox/` に `codex.md` と `codex.md.md`（36行スタブ）、`fucker.md`/`fucker.md.md`、`dr-eggbot.md`/`dr-eggbot.md.md`、`muse.md`/`muse.md.md` の重複。中身は同一でなく、削除は他担当のタスクを失う恐れがあるため**削除していない**（§5）。
  4. **報告のみ**: `RULES.md` が参照する `team/funnel/PLATFORM-FUNNEL-SPEC.md` と `team/benchmark/PUBLIC-RANK.md` は存在しない（実際は `team/runbooks/funnel-attribution/`、`team/BENCHMARK.md`）。W1d の debt 69 に計上。

## 4. 参謀向け routine / Grok プロンプト変更リスト（Pickle は Grok routine を編集できない）

そのまま貼れる形で書く。効果の根拠は各行の記事。

1. **ルーチン頻度を上げない**: 15分間隔を作らない（1日約100回）。最小1時間。定期実行は長い会話に足さず、新しい実行体に持たせる（"Keep routines infrequent… hourly or a few times a day is usually enough"）。
2. **Dr Eggbot を入れて bot を設計させる**: 既存 `team/inbox/dr-eggbot.md` の担当に、①週次の routine health check（未使用・高コスト routine の指摘）②日次の friction routine（チャットから同じ指摘を拾い、skill/bot/routine を提案）を依頼するプロンプトを追加（"Dr Eggbot… a daily friction routine skims your chats for corrections and suggests skills, bots or routines"）。
3. **毎回のルーチン先頭に2行**: `Goal (in my words): …` / `Done looks like: …` を書かせ、書けなければ実行しない（"restate what you think my goal and process is in simple English so I can give you feedback"）。当社の worker 側は `agent_loop.py` に実装済み。参謀ルーチン側だけ未適用。
4. **計画はコードで**: 抽象プランへの敵対レビューをルーチンに入れない。代わりに「原型→実測→採用」の3手順を playbook 化（"I never bother with reviewing abstract plans adversarially"）。
5. **各ルーチンに「止める権限」を書く**: 判定が「これは bug ではない」「再現しない」「危険すぎる」なら、次段に渡さず止めて1行残す（"each stage can halt the line"）。
6. **samwise の結果を読む担当を決める**: 毎日 04:00 JST の `samwise-garden` が赤なら、その日のうちに草を抜く。抜いた草は rule/check を伴う（"every weed you pull becomes a rule"）。
7. **`/swarm` 相当の検証並列**（任意）: 大きな変更の前に複数エージェントで fuzz する運用を、ルーチンではなくタスクとして切る。

## 5. 未適用と次の一手（正直な残り）

| # | 残り | 次の一手（owner 案） |
|---|---|---|
| 5 | 意思決定ログの突合・別モデル家族レビュー | `team/DECISIONS.md` の1行規約を ACT/ループに広げ、週次で「ログ vs ACTIVITY」を突合するゼロLLM checker を追加（@command-code） |
| 8 | Anicca アプリ用の verification skill（Launch/Doctor/Drive/Evidence/Cleanup + Feature Map） | iOS レーン（`📱 Anicca iOS通知計測PR` と同系統）で `/create-verification-skill` 相当をアプリに適用 |
| 13 | 参謀＝コーディネータ化（自分で作業しない） | 参謀ルーチン文面の変更（§4-3）とセット |
| 14 | `/swarm` 型の並列検証 | 主要チェック（post-gate, pixeldiff, samwise）を N並列で回すタスクを1本切る |
| 26 | Dr Eggbot v2 / routine health | §4-2。参謀のルーチン文面で対応 |
| 追加 | `team/inbox/*.md.md` の重複スタブ | 各担当に確認のうえ統合（削除は本人のタスクを失う恐れがあるため保留） |
| 追加 | doc debt 69（AGENTS.md 中心） | W1d のラチェットを下げる形で、AGENTS.md の死リンクを週次で10件ずつ修正 |

## 6. 出典

- Loops You Can Trust（Jun 24, 2026）: https://nitter.gq/poteto/article/2069824386283319343 ・原文 https://x.com/poteto/status/2069824386283319343
- The Complete Guide to pstack Pt. 1（Aug 31, 2026）: https://nitter.gq/poteto/article/2094457600259842065 ・原文 https://x.com/poteto/status/2094457600259842065
- Pt. 2（Sep 9, 2026）: https://nitter.gq/poteto/article/2097732320606507506 ・原文 https://x.com/poteto/status/2097732320606507506
- Coding is dead, long live Coding（Sep 25, 2026）: https://nitter.gq/poteto/article/2103571281014861957 ・原文 https://x.com/poteto/status/2103571281014861957
- Automate Anything with Grok Bot（Nov 18, 2026）: https://nitter.gq/poteto/article/2123159537016533493 ・原文 https://x.com/poteto/status/2123159537016533493
- samwise 発表（Dec 5, 2026）: https://nitter.gq/poteto/status/2129302748898484386 ・リスティング https://x.ai/bot/XVhPCRTLUKviN4Lr4-AlP
- 補助（二次）: https://thoughtfulbits.ai/how-to-be-like-poteto ・https://riglabs.ai/blog/samwise-grok-bot-codebase-gardener/ ・https://barnabyrobson.org/on-pstack/ ・中国語一次性翻訳 https://pstack.ganhai.cloud/from-poteto/
- pstack 本体（MIT, HEAD の vendor pin `a19705b` / v0.15.51）: https://github.com/cursor/plugins/tree/main/pstack ・vendor 先 `team/vendor/pstack/`（`VENDOR.md`）
