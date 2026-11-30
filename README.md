# seer

Knowledge base for research goals, approaches and provenance (MySQL +
Flask API + Angular web + MCP server for agents). Project knowledge lives
in `harness/INDEX.md` — read it first.

## Connect the MCP server (ZCode)

The MCP server (`back/seer_mcp.py`, stdio) gives agents the tools
`seer_search`, `seer_get`, `seer_save`, `seer_touch`,
`seer_capture_harness`. Register it at **user scope** so it works from any
project (capture targets sibling projects, not just this repo).

Add to `~/.zcode/cli/config.json` (create the file if absent):

```json
{
  "mcp": {
    "servers": {
      "seer": {
        "command": "/Users/artyomantoshkin/server/seer/back/venv/bin/python",
        "args": ["/Users/artyomantoshkin/server/seer/back/seer_mcp.py"],
        "env": { "SEER_PROJECTS_ROOT": "/Users/artyomantoshkin/server" }
      }
    }
  }
}
```

Notes:
- No secrets in the config — DB creds are read from `back/.env`
  (loaded by absolute path next to `seer_mcp.py`, so the working
  directory doesn't matter).
- `SEER_PROJECTS_ROOT` is the parent of all capturable projects;
  `seer_capture_harness(project)` resolves `<root>/<project>` (arg →
  env → default `/Users/artyomantoshkin/server`).
- After editing: restart the ZCode session (MCP connects at session
  start), then check Settings → MCP — `seer` should show 5 tools.

## Capture a project's harness

In any chat: "capture <project> harness". The tool returns the raw digest
of that project's `harness/*.md`; the agent distills it into `seer_save`
calls, tagging every goal `src:<project>` (tag, not a FK — renames and
merges are one tag operation). Re-capturing is safe: `seer_save` is an
idempotent upsert by title.

Run pieces manually:

```bash
cd back
venv/bin/python -c "from dotenv import load_dotenv; load_dotenv(); import db; db.init_schema(); print('db ok')"
venv/bin/python app.py    # Flask API (healthz, /api/goals, /get-updates)
venv/bin/python seer_mcp.py  # MCP server (stdio)
```
