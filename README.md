# seer

Knowledge base for research goals, approaches and provenance (MySQL +
Flask API + Angular web + remote MCP for agents). Project knowledge lives in
the seer KB itself — `seer_search` before work, `seer_save` after decisions
(goals tagged `src:seer`). Stub pointer: `harness/INDEX.md`.

## Public /ai page for chat AIs (write-only ingest)

External chat AIs (Google search AI etc.) can't use MCP — no headers, no
POST. Give them `https://seer.twc1.net/ai` (instructions page) + the ingest
token; they save knowledge via one GET:

```
GET /ingest?token=<INGEST_TOKEN>&title=...&description=...&approach=name|summary|verdict&source=<url>&tags=...
```

Write-only (no read/search), idempotent (upsert by title), auto-tags
`src:google-ai`. Token: safe row `PRJ_INGEST_TOKEN` (env fallback
`INGEST_TOKEN`); 403 without it, 503 if unset. Rotation can be layered on
later (time-derived HMAC) if leaks become a concern.

## Connect the MCP server (any machine, any MCP client)

Remote endpoint: `POST https://seer.twc1.net/mcp` — hand-rolled stateless
JSON-RPC (Streamable HTTP, no SSE), bearer-gated. 7 tools:
`seer_search`, `seer_get`, `seer_save`, `seer_touch`, `seer_projects`,
`seer_tasks`, `seer_task_save`.

ZCode (`~/.zcode/cli/config.json`) / opencode (`opencode.json`, type
`http`/`remote`):

```json
{
  "mcp": {
    "servers": {
      "seer": {
        "type": "http",
        "url": "https://seer.twc1.net/mcp",
        "headers": { "Authorization": "Bearer <PRJ_MCP_TOKEN>" },
        "timeoutMs": 60000
      }
    }
  }
}
```

Token = safe@ row `PRJ_MCP_TOKEN` (ask the owner). No python, no venv, no
sibling projects needed on the client machine.

### Transient DNS/network failures

`*.twc1.net` DNS is intermittently flaky on some resolvers: calls can fail
with `getaddrinfo ENOTFOUND` / `EAI_AGAIN` / timeouts while the server is
fine (it answers in ~100ms when resolvable). Paste this into the machine's
agent instruction file (opencode: `~/.config/opencode/AGENTS.md`):

```markdown
## seer MCP resilience

Calls to the "seer" MCP server can fail transiently with DNS/network errors
(getaddrinfo ENOTFOUND / EAI_AGAIN / timeout). This is NOT the server being
down. On such an error:
- Retry the same call up to 3 times, waiting a few seconds between attempts.
- Only after 3 failures report "seer unreachable" and continue without the KB.
- Never conclude "seer has no answer" from a transport error — empty
  seer_search results are the only valid "not found".
```

## Local development

```bash
cd back
venv/bin/python -c "from dotenv import load_dotenv; load_dotenv(); import db; db.init_schema(); print('db ok')"
venv/bin/python app.py    # Flask API (healthz, /mcp, /api/*, /get-updates)
```

Deploy: pipeline only (`-d;` commit → tag → flow → serf → slave → VH slot).
Capturing other projects into the KB: `back/capture.py` auto-detects any
shape (harness / AGENTS+DECISIONS / bare repo / `--src owner/repo` GitHub
remote) — recipe: KB goal "seer: harness capture recipe".
