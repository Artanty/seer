"""Plain module constants from env (loaded via load_dotenv in app.py).

safe api v2 naming (know/entries/safe-api-v2.md): project_data rows are
entity-scoped PRJ_<NAME>; PORT is hosting placement (HST_PORT, derived from
the safe project's Port field). Unprefixed fallbacks keep local runs simple.
"""
import os


def _prj(name):
    """PRJ_-prefixed row first, unprefixed fallback."""
    return os.environ.get(f"PRJ_{name}", "") or os.environ.get(name, "")


def _int(name, default):
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


HOST = _prj("HOST") or "127.0.0.1"
PORT = _int("HST_PORT", 0) or _int("PORT", 3202)

DB_HOST = _prj("DB_HOST")
DB_DATABASE = _prj("DB_DATABASE") or "cs99850_seer"
DB_USERNAME = _prj("DB_USERNAME")
DB_PASSWORD = _prj("DB_PASSWORD")

# bearer token gating /api/* and /mcp (safe row PRJ_MCP_TOKEN, unprefixed
# local fallback; empty = /api stays open as before, /mcp refuses to serve
# unauthenticated). Future second MCP in one project: PRJ_MCP_<ID>_TOKEN.
MCP_TOKEN = _prj("MCP_TOKEN")

# static write-only token for GET /ingest (public /ai page for external
# chat AIs that can only fetch URLs): safe row PRJ_INGEST_TOKEN, unprefixed
# local fallback. Never grants read/search — /ingest saves only.
INGEST_TOKEN = _prj("INGEST_TOKEN")

# feat backend slots need no code rows here: the vendored features/loader.py
# reads FEAT_<ID>_SLOT/FEAT_URL directly (know rules #4 — feature knowledge
# lives in env config, not host code).
