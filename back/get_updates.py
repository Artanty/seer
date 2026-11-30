"""get-updates feature, py impl of feat/back/spec/get-updates.md.

Filled into the built-in `route` slot: env FEAT_GET_UPDATES_SLOT=route is the
required toggle; FEAT_GET_UPDATES_MOUNT=<path|true> overrides the path (true =
defaultMount /get-updates). Response shape per spec; env VALUES are never
reported (presence map only).
"""
import json
import os
import re
from pathlib import Path

DEFAULT_MOUNT = "/get-updates"

ENV_RE = re.compile(r"^FEAT_([A-Z0-9]+(?:_[A-Z0-9]+)*)_SLOT$")


def _env(name):
    raw = (os.environ.get(name) or "").strip()
    return raw if raw else None


def _requirements(cwd=None):
    """deps of the consumer's requirements.txt — python analog of the packages
    field (values = declared ranges verbatim)."""
    try:
        text = Path(cwd or ".", "requirements.txt").read_text()
    except OSError:
        return {}
    out = {}
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        m = re.match(r"^([A-Za-z0-9_.\[\]-]+)\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip() or "*"
    return out


def mounted_features():
    ids = []
    for key, value in os.environ.items():
        m = ENV_RE.match(key)
        if m and isinstance(value, str) and value.strip():
            ids.append(m.group(1).lower().replace("_", "-"))
    return sorted(set(ids))


def _pyproject_version(cwd=None):
    try:
        text = Path(cwd or ".", "pyproject.toml").read_text()
    except OSError:
        return None
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    return m.group(1) if m else None


def collect_info():
    packages = _requirements()
    version = _env("TAG_VERSION") or _pyproject_version()
    features_env = _env("FEAT_GET_UPDATES_FEATURES")
    features = (features_env.split(",") and
                [s.strip() for s in features_env.split(",") if s.strip()]) \
        if features_env else mounted_features()
    return {
        "version": version,
        "framework": f"flask@{packages.get('flask', 'unknown')}",
        "commit_id": _env("COMMIT_ID"),
        "commit_message": _env("COMMIT"),
        "project_id": _env("PROJECT_ID"),
        "slave_repo": _env("SLAVE_REPO"),
        "namespace": _env("NAMESPACE"),
        "packages": packages,
        "features": features,
        "envs": {k: True for k, v in os.environ.items()
                 if isinstance(v, str) and v.strip() != ""},
    }


def mount_path():
    """FEAT_GET_UPDATES_MOUNT override; 'true' or absent = defaultMount."""
    override = _env("FEAT_GET_UPDATES_MOUNT")
    if not override or override == "true":
        return DEFAULT_MOUNT
    return override if override.startswith("/") else "/" + override


def register(app):
    """Register the route on the Flask app (self-mounting slot resident)."""
    path = mount_path()

    @app.route(path, methods=["GET"])
    def get_updates():  # noqa: ANN001 - flask view
        resp = app.response_class(
            response=json.dumps(collect_info()), status=200, mimetype="application/json")
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
