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

# feat route slot toggles (know/entries/feature-slots.md — back slots)
FEAT_GET_UPDATES_SLOT = os.environ.get("FEAT_GET_UPDATES_SLOT", "").strip()
FEAT_GET_UPDATES_MOUNT = os.environ.get("FEAT_GET_UPDATES_MOUNT", "").strip() or "true"
