# seer harness — stub

This project migrated to the seer knowledge base (2026-12-03, first dogfooded
migration). Knowledge no longer lives in files — query the DB:

- **Before any task:** MCP `seer_search` (goals carry `src:seer` tags).
- **After any decision/fix:** distill via MCP `seer_save` (tags incl. `src:seer`).
- Open tasks live in the operational store: `seer_tasks` (project "seer") —
  vector-search embeddings, web-viewer→feat migration.

Re-capture recipe for other projects: `back/capture.py` (pure reader,
auto-detects harness / AGENTS+DECISIONS / bare repo / `--src owner/repo`
GitHub remote) — full recipe: KB goal "seer: harness capture recipe".
