# DECISIONS — live session log (newest first)

## 2026-12-01 — server-only seer: remote MCP + projects/tasks + bearer auth

Plan: seer runs entirely from the VH slot; any machine just points ZCode at
the URL. Delete the local stdio MCP; add operational projects/tasks tables
(agreed shape: knowledge stays in goals with kind tags, only anchors and
state-machine tasks get tables); gate /api/* and /mcp with one bearer token.

Result:
- `back/mcp_http.py` — hand-rolled MCP Streamable-HTTP endpoint (py3.6, no
  SDK — it needs py3.10): stateless JSON-RPC on POST /mcp, 7 tools (4 KB +
  projects/tasks). `/healthz` + `/get-updates` stay open; `MCP_TOKEN` gates
  the rest (unset: /api open as transition, /mcp 503).
- `back/db.py` — projects + tasks tables in init_schema; `app.py` now calls
  init_schema() at import (wsgi boot has no main() — the new tables would
  never have been created on deploy). `back/tasks.py` — store module;
  task create auto-creates the project anchor.
- REST: /api/projects CRUD + /api/projects/<name>/tasks + /api/tasks/<id>.
- `back/seer_mcp.py` DELETED (local stdio, read prod MySQL directly — the
  local IP is denied anyway). `back/capture.py` stays as a standalone
  script; capture recipe now documented in features/capture-harness.md.
- Local e2e (sqlite-stubbed DB, /tmp/seer_e2e.py): 23/23 — auth gating,
  JSON-RPC protocol, all 7 tools, REST CRUD. py3.6 ast-checked on the slot
  venv (3.6.9). Live-DB test impossible locally: MySQL is localhost-scoped
  (both direct vh328 forward — sshd refuses — and jump-relayed — arrives as
  jump IP, denied). Prod verification after deploy via curl from vh328.
- Next: user adds safe@ rows (PRJ_DB_HOST=localhost done by user;
  PRJ_MCP_TOKEN=a1eb…0e6e2 (renamed from MCP_TOKEN before the safe row was created — safe api v2 doctrine: project data is PRJ_-prefixed)), deploy, Windows-laptop ZCode test, then
  one-by-one harness migration of sibling projects.


## 2026-11-30 — feat py loader migration (rules #4 conformance) + COMMIT_ID

Plan: the hand-vendored `back/get_updates.py` violated know rules #4 (features
live in feat, arrive by env config). feat had no py loader — build it there,
then rewire seer to vendor only `features/loader.py`.

Result:
- feat gained `features/loader/v4/py/loader.py` (py3.6/stdlib twin of loader
  v4: SLOT toggles, VERSION pin, catalog validation, local-first resolution,
  exec-import of remote modules, silent-fail; injects `settings['app_root']` —
  Passenger hosts don't chdir) and `features/get-updates/v2/py/` (additive
  namespace; js-node untouched). Details in feat harness DECISIONS 2026-11-30.
- seer@back: `back/get_updates.py` DELETED; `back/features/loader.py` vendored
  (the one feat file); `app.py` ends with
  `mount_backend_features(app)`; `config.py` FEAT rows removed (env config,
  not code). `.env.example` documents FEAT_URL + SLOT/MOUNT/VERSION rows.
- serf deploy_v2.yml now writes `COMMIT_ID=$GITHUB_SHA` into slave .envs —
  get-updates `commit_id` was null (nothing set it; the slot has no .git).
- Local e2e (fake feat host): /get-updates 200 with packages populated,
  `flask@>=2.0`, commit_id from env — even from a foreign cwd (app_root
  anchor). Dormant case (no FEAT_URL): clear stderr diagnostic, boot fine.
- NOT committed; needs feat deployed (py ns) BEFORE seer's next deploy, else
  the loader finds no py module remotely (silent-fail, endpoint absent).


## 2026-11-30 — VH deploy prep (safe env list + serving files)

Plan: derive seer@back's Timeweb-VH safe rows from noy@back (v1) renamed to
v2 prefixes, split project vs hosting placement; read serf deploy_v2.yml for
the exact names the VH-python branch consumes.

Result: env list delivered (hosting HST_* incl. jump pair both-or-neither;
project PRJ_DB_* + reserved FEAT_*; SRC_* derived from the linked slave
repo). App-side: added back/index.wsgi (feat pattern, venv site-packages
pick-up, chmod 755) + back/.htaccess; requirements.txt now py3.6-safe floor
pins with mcp split into requirements-mcp.txt; stdout.reconfigure guarded.
HST_PORT in .env is now 3203 (user bump) — proxy.conf.json retargeted.
Pending in safe: create rows + slave repo link; flow App install.

## 2026-11-30 — capture-harness feature

Plan (approved): MCP tool `seer_capture_harness(project)` returns a digest of
`<root>/<project>` harness files (AGENTS.md, INDEX, core/features/incidents/
tasks, DECISIONS tail); the CALLING agent distills into `seer_save` calls —
no LLM in the back. Project linkage via tag `src:<project>` (renamable/
mergeable, no schema change). Reader in `back/capture.py` (pure, root from
arg → SEER_PROJECTS_ROOT → /Users/artyomantoshkin/server).

Result: built. `back/capture.py` (reader; root arg → SEER_PROJECTS_ROOT →
/Users/artyomantoshkin/server) + `seer_capture_harness` tool in
seer_mcp.py; features/capture-harness.md + INDEX.md updated. Verified
against tik: 11 files / 23k chars (AGENTS, INDEX, core x3, features x5,
DECISIONS tail); unknown project → error dict; seer_mcp imports clean.
End-to-end DB write NOT verified: remote MySQL denies this IP
(`cs99850_seer`@93.100.74.64 access denied) — user must whitelist IP /
open tunnel, then re-test save with src:tik tag.

Update same day: IP whitelisted; db ok (7 tables existed). E2e pass:
save w/ src:tik + works-verdict approach, re-save idempotent (same slug,
1 row), search finds it ('safe api v2' score 4, 'env' score 6). Note:
search is whole-PHRASE LIKE — multi-word queries must appear verbatim;
token/embedding search still deferred (tasks/embeddings.md).

Update later same day: seer MCP registered (user scope,
~/.zcode/cli/config.json, SEER_PROJECTS_ROOT=server/), user confirmed it
in ZCode Settings. LIVE capture run: seer_capture_harness("tik") → 7
distilled goals via MCP seer_save (all src:tik; safe-api-v2 deduped onto
goal id 5 — idempotency through MCP confirmed), similar-link added,
seer_search finds them incl. a similar-neighbor. seer_mcp.py now loads
back/.env by absolute path (cwd-independent launch). README.md: MCP
connect guide + capture usage written.

## 2026-11-30 — host/port envs prefixed

Plan: per the user's safe get/v2 emission — HOST → PRJ_HOST (app runtime),
PORT → HST_PORT=3202 (hosting placement). Also web proxy target → 3202.
PRJ_AUTH_*/JWT/BASE_KEY rows: ignored for now (VDS is protected; queue later).

Result: config.py reads PRJ_HOST / HST_PORT (unprefixed fallbacks), .env +
.env.example + env.md updated, proxy.conf.json → 3202, restarted + verified
(healthz 200 @3202, goals, /get-updates sees HST_PORT). Note from the same
emission, for the safe onboarding: PRJ_DB_* rows must be filled with the
MySQL creds and the slot/repo/prefix rows in the example said "tik" —
seer's VDS rows need their own slot name + HST_PORT collision check.

## 2026-11-30 — env keys → safe api v2
onboarding: DB rows become PRJ_DB_* in config.py/.env/.env.example +
harness/core/env.md; pipeline-reserved (FEAT_*, PORT, TAG_VERSION, …) stay
unprefixed. Local fallback to unprefixed DB_* kept for convenience.

Result: config.py reads PRJ_ first w/ unprefixed fallback; .env/.env.example
+ env.md updated; smoke-tested (healthz + /api/goals against the prefixed
.env). Hosting rows will be HST_* when the pipeline is onboarded (api select
must be v2 in safe then).

## 2026-11-30 — initial build

Plan (approved): harness v2 first, then back/ (Flask + MySQL + REST + MCP +
get-updates route slot), web/ (Angular 22 + feature slots), build/ (githooklib
seat). MySQL is the user's remote db; Python back per user choice; MCP server
in scope. Refresh-on-reuse model, no background jobs; embeddings deferred
(task queued).

Result: built and smoke-tested.
- harness v2 in place (INDEX, core x5, features x6, tasks x2, AGENTS.md).
- back/: Flask API (app.py, kb.py, db.py, search.py), remote MySQL 5.7
  (schema auto-created), get-updates Flask impl gated by
  FEAT_GET_UPDATES_SLOT=route, MCP server seer_mcp.py (mcp 2.x MCPServer).
  Smoke: CRUD, touch, search (direct + similar-neighbor), /get-updates shape,
  MCP tools round-trip — all pass. Test goals (wheel/car/notes) live in the db.
- web/: Angular 22.3 standalone, @ngx-env/builder (FEAT_URL inlined, verified
  in bundle), FeatureSlot wrapper + features.config.ts (app-version →
  version-display v1), goals list + detail UI, dev proxy /api → 3212 (works
  via `npm start`; plain `ng serve` misses proxy.conf.json).
- build/: githooklib 2.4.1 installed, core.hooksPath wired. Version sources:
  back/pyproject.toml 0.0.1, web/package.json.
- Not committed (user's call). Deploy not configured yet (slave/safe/flow
  onboarding pending, see core/deploy.md).
