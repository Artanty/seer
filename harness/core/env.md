# env rows

safe api v2 convention (know/entries/safe-api-v2.md): project_data rows are
`PRJ_<NAME>`, hosting rows `HST_<NAME>`; pipeline-reserved keys (TAG_VERSION,
COMMIT*, PROJECT_ID, SLAVE_REPO, NAMESPACE, WORKFLOW_RUN_ID, FEAT_*, PORT)
stay unprefixed. All UPPER_SNAKE (rules.md rule 0). back reads `back/.env`
(uncommitted; committed template `back/.env.example`). **When onboarding to
safe: set the project's api select to v2** (flow then routes to
deploy_v2.yml).

## back

- `PRJ_DB_HOST`, `PRJ_DB_DATABASE`, `PRJ_DB_USERNAME`, `PRJ_DB_PASSWORD` —
  MySQL (remote, user-provided). Local runs fall back to the unprefixed
  `DB_*` names.
- `HST_PORT` — hosting placement (from the safe project's Port field);
  currently 3203. `PRJ_HOST` — bind host, default 127.0.0.1 (VDS systemd
  service binds locally behind nginx). Unprefixed `PORT`/`HOST` fallbacks
  work locally.
- `FEAT_URL` — feat host base (back rows, unprefixed; default in prod
  `https://feat.twc1.net`): the vendored `back/features/loader.py` fetches
  feat features from here at boot.
- `FEAT_GET_UPDATES_SLOT=route` — toggles the get-updates feature (required,
  reserved).
- `FEAT_GET_UPDATES_MOUNT` / `FEAT_GET_UPDATES_VERSION` — optional path
  override (`true`/absent = `/get-updates`) / vN pin (default latest).
- `PRJ_MCP_TOKEN` — bearer token gating /api/* and /mcp (required for /mcp;
  empty = /api open, /mcp refuses; unprefixed fallback locally. A future second
  MCP in one project: `PRJ_MCP_<ID>_TOKEN`.)
- Deploy-injected (pipeline): `TAG_VERSION`, `COMMIT`, `COMMIT_ID`,
  `PROJECT_ID`, `SLAVE_REPO`, `NAMESPACE`, `WORKFLOW_RUN_ID`.

## web (web/.env, consumed at build time via ngx-env)

- `FEAT_URL` — feat host base (default `https://feat.twc1.net`); drives the
  feature-slot config rows. Bracket form `process.env['FEAT_URL']` ONLY —
  dot syntax stays literal and throws in the browser.

No secrets in web envs (bundle is public).
