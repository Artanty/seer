# mcp-server (remote, server-only)

What: agent-facing MCP access — the whole seer runs from the VH slot; any
machine (Mac, Windows laptop, …) connects ZCode to the URL and gets the
tools. No local project, python, or venv needed on the consumer machine.

Code: `back/mcp_http.py` — hand-rolled MCP Streamable-HTTP endpoint
(`POST /mcp`, stateless JSON-RPC, plain application/json replies, no SSE).
Hand-rolled because the official MCP SDK needs py≥3.10 and the VH host
python is 3.6; the needed protocol surface (initialize / tools/list /
tools/call / ping) is small. Tools are thin wrappers over `back/kb.py` +
`back/tasks.py` in-process (no HTTP self-hop).

Auth: `Authorization: Bearer <MCP_TOKEN>` — the same token gates `/api/*`
(`/healthz` and `/get-updates` stay open). Without a configured MCP_TOKEN
`/mcp` refuses (503) and `/api` stays open (transition).

ZCode registration (any machine):

```json
"seer": { "type": "http", "url": "https://seer.twc1.net/mcp",
          "headers": { "Authorization": "Bearer <MCP_TOKEN>" } }
```

Tools:

- `seer_search(query)` — candidate goals with score + last_verified_at +
  staleness hint; the AGENT decides same-question vs merely-similar.
- `seer_get(slug)` — full goal (approaches, sources, links, tags).
- `seer_save(goal, approaches?, sources?, tags?, links?)` — idempotent
  upsert by slug / (goal_id, name).
- `seer_touch(slug, changes?)` — refresh-on-reuse; optional change note
  appended to `updates`.
- `seer_projects(status?)` — list project anchors.
- `seer_tasks(project, status?)` — list a project's tasks.
- `seer_task_save(project, title, task_id?, status?, assignee?, notes?)` —
  create (auto-creates the project anchor) or update a task; on completion
  distill the outcome into a goal via `seer_save`.

History: was `back/seer_mcp.py` — local stdio server (MCP SDK 2.x) reading
the prod MySQL directly; replaced 2026-12-01 (local IP is denied by MySQL;
the server-only model needs no local component at all). `back/capture.py`
stays in the repo as a standalone convenience script (see
features/capture-harness.md).
