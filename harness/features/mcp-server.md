# mcp-server

What: agent-facing MCP access to the knowledge base — the part that makes
agents actually consult it before web research. Code: `back/seer_mcp.py`
(MCP SDK 2.x: `MCPServer` from `mcp.server.mcpserver` — FastMCP was renamed
in mcp 2.x; stdio). Thin wrappers over `back/kb.py`; no separate state.

Tools:

- `seer_search(query)` — candidate goals with score + last_verified_at +
  staleness hint; the AGENT decides same-question vs merely-similar.
- `seer_get(slug)` — full goal (approaches, sources, links, tags).
- `seer_save(goal, approaches?, sources?, tags?, links?)` — idempotent
  upsert by slug / (goal_id, name).
- `seer_touch(slug, changes?)` — refresh-on-reuse; optional change note
  appended to `updates`.

Run: `venv/bin/python seer_mcp.py`; register in ZCode as a local MCP server.
