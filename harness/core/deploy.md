# deploy

Standard `-d` pipeline — full entry: `/Users/artyomantoshkin/server/know/entries/deploy-slave.md`.
Target hosting: **Timeweb VH** (python back branch of serf deploy_v2.yml —
rsync slot + venv pip + restart). Serving is Apache `wsgi-script` via
`back/.htaccess` + `back/index.wsgi` (feat/pyxy pattern); slot python is 3.6 →
requirements.txt keeps py3.6-compatible floor pins, mcp lives only in
requirements-mcp.txt (local), `sys.stdout.reconfigure` guarded. VH needs no
HST_PORT (no systemd/nginx) — port is dev-only.

- `build/` holds the githooklib seat (`npm i -D githooklib`, ≥2.2.0; hooks at
  `build/node_modules/githooklib/hooks` via `core.hooksPath`).
- Version sources auto-detected: `back/pyproject.toml` (python),
  `web/package.json` (npm). Tags `v<back.M.m.p>.<web.M.m.p>`.
- Every commit with folder changes bumps patch; `-d` in the message gates
  push + tag → flow → serf → slave repo.
- Back on the pipeline = python stack (VH python branch or PaaS_snap). MySQL
  is external and already provisioned — no migrate step needed (schema
  auto-creates at boot).

## Not yet on the pipeline (when first deploying)

1. Slave repo(s) under the slave account, branch `main`.
2. safe: project `seer@github`, project_data env rows (DB_*, FEAT_*),
   slave repo GIT_*, hosting record (SERVICE_DOMAIN, creds, PROD_URL, PORT).
3. flow GitHub App installed on the repo; repo not in pushMasterIgnoredRepos.
4. First deploy: commit touching web/ or back/ + `-d` (user's call only).
