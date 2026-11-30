# seer harness index

Layers (semantics in `/Users/artyomantoshkin/server/know/entries/rules.md`,
"Harness model"):

- `core/` — always-true facts.
- `features/` — one file per feature: what it does, where the code lives, why.
- `incidents/` — field bugs `YY-MM-DD_keywords.md` (empty so far).
- `tasks/` — queued tasks not yet started.
- `DECISIONS.md` — LIVE session log, newest first.

Session start: this file + DECISIONS.md tail. Before a task: grep filenames
for keywords AND grep the code; read only matches.

## core/

- [architecture.md](core/architecture.md) — folder layout, run commands, ports, route map
- [data-model.md](core/data-model.md) — MySQL schema: goals, approaches, links, tags, sources, updates
- [env.md](core/env.md) — DB_* rows, FEAT_* slot rows, web FEAT_URL
- [deploy.md](core/deploy.md) — pipeline summary (githooklib → flow → serf → slave), version sources
- [gotchas.md](core/gotchas.md) — stdout buffering, dotenv order, ngx-env bracket form, blank version-display

## features/

- [knowledge-api.md](features/knowledge-api.md) — REST CRUD + touch (refresh-on-reuse)
- [search.md](features/search.md) — LIKE-based goal search; embeddings deferred
- [mcp-server.md](features/mcp-server.md) — remote MCP at POST /mcp (bearer token), server-only
- [get-updates.md](features/get-updates.md) — feat py feature via vendored loader (no local impl)
- [feature-slots.md](features/feature-slots.md) — back route slot + web app-version slot
- [web-viewer.md](features/web-viewer.md) — Angular goals list/detail/edit UI
- [capture-harness.md](features/capture-harness.md) — standalone capture.py script + manual recipe (no MCP tool anymore)

## tasks/

- [web-to-feat-feature.md](tasks/web-to-feat-feature.md) — move web viewer into ../feat as a versioned feature; adapt for gh-ext
