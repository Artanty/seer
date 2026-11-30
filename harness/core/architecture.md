# architecture

- `back/` — Python/Flask REST API + MCP server over MySQL (noy/back shape).
- `web/` — Angular 22 front (standalone), talks to back via `/api`.
- `build/` — githooklib seat (`npm i -D githooklib`, postinstall wires `core.hooksPath`).
- `harness/` — this knowledge base.

## Run (back)

    cd back && python3 -m venv venv && venv/bin/pip install -r requirements.txt
    venv/bin/python app.py          # port 3203 (HST_PORT in .env)

MCP server (separate process): `venv/bin/python seer_mcp.py` — stdio,
register in ZCode as a local MCP server. (Named seer_mcp.py, NOT mcp.py — a
local mcp.py shadows the `mcp` package.)

## Run (web)

    cd web && npm install && npm start   # ng serve, dev proxy /api → 127.0.0.1:3212

## Route map (back)

    GET  /healthz
    POST /mcp                           # remote MCP endpoint (bearer MCP_TOKEN)
    GET  /get-updates                  # feat route slot via vendored loader (FEAT_* env config)
    GET  /api/goals?q=&tag=&status=        # /api/* gated by bearer MCP_TOKEN
    GET|POST /api/projects  +  GET|PUT|DELETE /api/projects/<name>
    GET|POST /api/projects/<name>/tasks  +  GET|PUT|DELETE /api/tasks/<id>
    POST /api/goals
    GET  /api/goals/<slug>             # full: approaches, links, tags, sources
    PUT  /api/goals/<slug>
    POST /api/goals/<slug>/touch       # refresh-on-reuse
    POST /api/goals/<slug>/approaches
    PUT  /api/goals/<slug>/approaches/<id>
    DELETE /api/goals/<slug>/approaches/<id>
    POST /api/goals/<slug>/sources     # approach sources: POST /api/approaches/<id>/sources
    POST /api/goals/<slug>/links       # {related_slug, type: part_of|similar|alternative, note}
    DELETE /api/goals/<slug>/links/<related_slug>/<type>
    PUT  /api/goals/<slug>/tags        # {tags: [names]} full replace
    GET  /api/search?q=
