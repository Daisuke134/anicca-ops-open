# 全員が全文脈を持つ方法：勝者の型（2026-12-03 JST 参謀、t4850u/t4851u）
出典（実際に検索して確認）:
- https://joxo.ai/docs/guides/share-context-between-ai-coding-agents  静的層(AGENTS.md)＋動的層(TASKS/DECISIONS/HANDOFF)。エージェントは会話を共有しない、ファイルだけが共有。
- https://www.fredrin.com/docs/memory/writing  AGENTS.md1枚を正本、概念ごとに小さいファイル、決定記録は日付名のappend-only（衝突しない）。作業前に必ず読む。
- https://www.anthropic.com/research/multi-agent-research-system  計画を外部メモリに保存、成果物はファイルに書き参照だけ返す（伝言ゲームと文脈切れの防止）。
- https://www.maximem.ai/blog/multi-agent-shared-memory  共有するのは世界の事実と決定、作業中の思考は共有しない。昇格は担当者のみ、出典・鮮度付き。
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool  作業開始時にメモリディレクトリを必ず確認する。

## 会社への適用
| 勝者の型 | 会社での実装 | 状態 |
|---|---|---|
| AGENTS.md が唯一の正本、他は1行で参照 | CLAUDE.md / GEMINI.md に `@AGENTS.md` | 適用済み(2026-12-03) |
| 動的層：TASKS / DECISIONS / HANDOFF | team/DECISIONS.md（日付・理由・1行）、team/HANDOFF.md、既存BOARD/BLOCKERS | DECISIONS新設・適用済み |
| 成果物は文書に書き参照を渡す | 案件ごとに team/context/<件名>.md、受信箱にはパスだけ書く | 適用済み（EY第1号） |
| 作業開始時に必ず読む | AGENTS.md に "Shared context" 規則を追記 | 適用済み |
| 決定記録はappend-only | DECISIONS.md は追記のみ | 適用済み |
| 全員が読んだか測る | 受信箱ACK＋ worker_liveness | 未適用（OpenCodeへ） |
