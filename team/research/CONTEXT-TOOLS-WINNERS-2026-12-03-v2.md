# 勝者が実際に使っているGitHubツール（全員が全文脈を持つ）— 2026-12-03 18:10 JST 新規検索
t4852u: 既存リサーチではなく新規に検索。全て公開GitHub。適用状態を各行に付ける。
| ツール | 何をするか | 出典 | 適用 |
|---|---|---|---|
| dswh/company-os | Gitリポジトリ1つを「Company Brain」にする（AGENTS.md・inbox・brain・tools・skills レジストリ）。新メンバーは ONBOARD_FOR_AGENTS.md を読むだけ | https://github.com/dswh/company-os | 構造を採用: team/brain/MEMORY.md と ONBOARD |
| marcogalluccio/company-brain-os | memory/MEMORY.md の平らな索引＋プロジェクト別1ファイル、担当者別日次ログ（衝突しない）、セッション開始でsync・終了でcommit/push | https://github.com/marcogalluccio/company-brain-os | 索引を採用 |
| danivellagit/company-knowledge-brain-template | SessionStart hookでpull、Stop hookで変更をcommit。canonはPRのみ、他はmainへ直接 | https://github.com/danivellagit/company-knowledge-brain-template | .claude/settings.json に hook 適用済み |
| kombohq/company-brain | 外部ツールのデータをMarkdownにして1リポジトリへ同期（GitHub Actions）。MCPを積むより検索が強い | https://github.com/kombohq/company-brain | 未適用（同期対象: LINE/メール/Slack）→OpenCode |
| GIGAParviz/crewmemory-mcp | markdown+gitの共有メモリをMCPで全エージェントに提供。保存ごとに自動commit/push、読む前にpull、handoff/decision/gotcha型 | https://github.com/GIGAParviz/crewmemory-mcp | 未適用→OpenCode/Gemini が導入して実測 |
| dev-boz/gitmem | gitの共有メモリ＋MCP、Codex/Gemini/OpenCode等の会話を取り込む（alpha） | https://github.com/dev-boz/gitmem | 候補 |
| rohitg00/agentmemory | 30.7k★。hooks/MCP/RESTで全エージェントが同じメモリサーバ | https://github.com/rohitg00/agentmemory | 候補（サーバ要） |
| gastownhall/beads | エージェント用の依存グラフ付き課題管理（bd ready/claim） | https://github.com/gastownhall/beads | 候補（TASKS用） |
| Archestack 順位 | メモリ系OSS 45件のランキング（2026-12-02更新） | https://archestack.com/best-of-ai/memory/ | 参照 |
採用方針: 自作しない。まずGitだけ（company-os/company-brain-os型）で全員に索引を配り、CrewMemory MCPを導入して「保存＝自動push、読む前にpull」を実測する。
