# capture-harness

What: "capture tik project harness" — ingest a sibling project's harness .md
knowledge into the seer DB. Code: `back/capture.py` (pure reader, standalone script — the MCP tool was
removed with the server-only migration 2026-12-01).

Model (decided 2026-11-30):
- **Agent distills**: the tool returns a raw digest (AGENTS.md, INDEX.md,
  core/features/incidents/tasks layers, last ~200 lines of DECISIONS.md;
  archive excluded — harness-v2 layers already carry the distilled form).
  The CALLING agent groups it into goals/approaches and writes via
  `seer_save` (idempotent upsert). No LLM in the back end.
- **Project linkage = tag `src:<project>`**: many-to-many, renamable,
  mergeable. A project rename is one tag rename; a merge collapses two tags.
  Goal identity stays question-based and project-agnostic — no schema change.

Project root resolution: `root` arg → `SEER_PROJECTS_ROOT` env →
`/Users/artyomantoshkin/server` (sibling layout).

Related: `harness/features/mcp-server.md`, `harness/features/knowledge-api.md`.

## Post-MCP-tool usage (manual recipe)

Run `venv/bin/python back/capture.py <project> [root]` and paste the digest
into an agent session, or just have the agent read the harness files itself:
`<root>/<project>/{AGENTS.md, INDEX, core/*, features/*, incidents/*,
tasks/*}` + the DECISIONS.md tail. Distill into seer via `seer_save` with
tags including `src:<project>`.
