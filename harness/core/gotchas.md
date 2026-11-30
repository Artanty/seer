# gotchas

- stdout block-buffering hides prints in redirected/hosting logs →
  `sys.stdout.reconfigure(line_buffering=True)` in app.py main.
- `load_dotenv()` must run BEFORE `from config import …` (call at top of
  app.py, import config below with `# noqa: E402`).
- ngx-env inlines only the bracket form `process.env['KEY']` — dot syntax
  stays literal and throws "process is not defined" in the browser.
- `deploy-info` renders NOTHING without a real version attr (local dev shows
  a blank badge — expected, don't "fix" it).
- CORS: browser consumers call the back cross-origin → after_request sets
  `Access-Control-Allow-Origin: *` (mandatory).
- Never commit with `-d` unless the user explicitly asks (it deploys).
- Remote MySQL latency: keep queries few and indexed; pool via a module-level
  connection with reconnect-on-error rather than per-request connects.
- NEVER name a local module after a pip package it imports (`mcp.py` shadowed
  the `mcp` package → ModuleNotFoundError). Fixed: seer_mcp.py.
- MySQL is 5.7.35: `CHECK` constraints are parsed-and-ignored (sources'
  goal-or-approach check is app-enforced), and reserved-word aliases must be
  avoided (`AS score` → 1064; renamed match_score).
- Stale dev server trap: `pkill -f "python app.py"` misses the Homebrew
  binary (`…MacOS/Python app.py`, capital P) — the old process keeps the
  port and serves OLD code while you think you restarted. Kill by PID from
  `pgrep -fl app.py`.
- mcp 2.x: FastMCP → `MCPServer` (`from mcp.server.mcpserver import
  MCPServer`); `.tool()` decorator and `.run()` unchanged.
