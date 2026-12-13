"""seer back — Flask REST API over the knowledge base."""
import os
import sys






from dotenv import load_dotenv
# explicit path: bare load_dotenv() searches from the CWD, and Passenger/wsgi
# does not chdir into the slot — the .env next to app.py was never found (found
# live: /get-updates 404 with FEAT_GET_UPDATES_SLOT=route set in the slot .env)
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))  # BEFORE config import (gotcha)

import flask  # noqa: E402

import config  # noqa: E402
import db  # noqa: E402
import kb  # noqa: E402
import mcp_http  # noqa: E402
import search as search_mod  # noqa: E402
import tasks as tasks_mod  # noqa: E402

app = flask.Flask(__name__)


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


# bearer gate: /api/* and /mcp share one token (safe row PRJ_MCP_TOKEN,
# read via config._prj("MCP_TOKEN") with unprefixed local fallback; safe row
# PRJ_MCP_TOKEN only travels to the slot on a deploy; first rides failed on a
# too-tight ssh ConnectTimeout through the jump relay — serf now uses 60s;
# 2026-12-02: Timeweb unbanned the relay IP, deploys flowing again). /healthz and
# the feat /get-updates stay open (presence map only, by design). Without a
# configured token /api stays open as before (transition) but /mcp refuses —
# an unauthenticated MCP endpoint is worse than none.
@app.before_request
def bearer_auth():
    path = flask.request.path
    if not (path.startswith("/api/") or path == "/mcp"):
        return None
    token = config.MCP_TOKEN
    if path == "/mcp" and not token:
        flask.abort(503, description="MCP_TOKEN not configured")
    if token and flask.request.headers.get("Authorization") != "Bearer " + token:
        flask.abort(401, description="bad or missing bearer token")
    return None


def json_body():
    data = flask.request.get_json(silent=True)
    if not isinstance(data, dict):
        flask.abort(400, description="JSON object body required")
    return data


def guard(fn, *args, **kwargs):
    """Map store errors to HTTP."""
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        flask.abort(400, description=str(e))
    except KeyError as e:
        flask.abort(404, description=f"unknown goal {e}")


def jlist(rows):
    """List responses as explicit JSON: the VH flask is ≤2.1 (py3.6 ceiling)
    and returning a bare list became legal only in flask 2.2 (found live:
    every list route 500'd with 'did not return a valid response')."""
    return flask.Response(flask.json.dumps(rows), mimetype="application/json")


@app.get("/healthz")
def healthz():
    # token checksum (len + first 8 of sha256) — never the secret itself — so a
    # safe@→slot value mismatch is visible from outside (found live: correct
    # PRJ_MCP_TOKEN in safe@ + landed deploy, /mcp still 401).
    import hashlib
    return {
        "ok": True,
        "token_len": len(config.MCP_TOKEN),
        "token_sha8": hashlib.sha256(config.MCP_TOKEN.encode()).hexdigest()[:8],
    }


@app.get("/api/goals")
def goals_list():
    return jlist(guard(kb.list_goals, flask.request.args.get("q"),
                      flask.request.args.get("tag"), flask.request.args.get("status")))


@app.post("/api/goals")
def goals_create():
    body = json_body()
    return guard(kb.create_goal, body.get("title"), body.get("description"),
                 body.get("status", "open"), body.get("tags")), 201


@app.get("/api/goals/<slug>")
def goal_get(slug):
    goal = guard(kb.get_goal, slug)
    if not goal:
        flask.abort(404, description=f"unknown goal {slug}")
    return goal


@app.put("/api/goals/<slug>")
def goal_update(slug):
    return guard(kb.update_goal, slug, json_body())


@app.post("/api/goals/<slug>/touch")
def goal_touch(slug):
    guard(kb.touch_goal, slug, json_body().get("note"))
    return guard(kb.get_goal, slug)


@app.post("/api/goals/<slug>/approaches")
def approach_add(slug):
    body = json_body()
    guard(kb.add_approach, slug, body.get("name"), body.get("summary"),
          body.get("details"), body.get("verdict", "unknown"))
    return guard(kb.get_goal, slug), 201


@app.put("/api/goals/<slug>/approaches/<int:aid>")
def approach_update(slug, aid):
    guard(kb.update_approach, slug, aid, json_body())
    return guard(kb.get_goal, slug)


@app.delete("/api/goals/<slug>/approaches/<int:aid>")
def approach_delete(slug, aid):
    guard(kb.delete_approach, slug, aid)
    return "", 204


@app.post("/api/goals/<slug>/sources")
def goal_source_add(slug):
    body = json_body()
    guard(kb.add_source, body.get("url"), body.get("title"), goal_slug=slug,
          snapshot_note=body.get("snapshot_note"))
    return guard(kb.get_goal, slug), 201


@app.post("/api/approaches/<int:aid>/sources")
def approach_source_add(aid):
    body = json_body()
    guard(kb.add_source, body.get("url"), body.get("title"), approach_id=aid,
          snapshot_note=body.get("snapshot_note"))
    return "", 201


@app.post("/api/goals/<slug>/links")
def link_add(slug):
    body = json_body()
    guard(kb.add_link, slug, body.get("related"), body.get("type", "similar"), body.get("note"))
    return guard(kb.get_goal, slug), 201


@app.delete("/api/goals/<slug>/links/<related_slug>/<type_>")
def link_delete(slug, related_slug, type_):
    guard(kb.delete_link, slug, related_slug, type_)
    return "", 204


@app.put("/api/goals/<slug>/tags")
def tags_set(slug):
    body = json_body()
    guard(lambda: kb.set_tags(kb._goal_id(slug), body.get("tags", [])) or None)
    return guard(kb.get_goal, slug)


@app.get("/api/search")
def search_route():
    return jlist(guard(search_mod.search, flask.request.args.get("q")))


# --- projects & tasks (operational store; knowledge stays in goals) ---

@app.get("/api/projects")
def projects_list():
    return jlist(guard(tasks_mod.list_projects, flask.request.args.get("status")))


@app.post("/api/projects")
def project_create():
    body = json_body()
    return guard(tasks_mod.create_project, body.get("name"), body.get("repo_url"),
                 body.get("status", "active"), body.get("notes")), 201


@app.get("/api/projects/<name>")
def project_get(name):
    project = guard(tasks_mod.get_project, name)
    if not project:
        flask.abort(404, description=f"unknown project {name}")
    return project


@app.put("/api/projects/<name>")
def project_update(name):
    return guard(tasks_mod.update_project, name, json_body())


@app.delete("/api/projects/<name>")
def project_delete(name):
    guard(tasks_mod.delete_project, name)
    return "", 204


@app.get("/api/projects/<name>/tasks")
def project_tasks(name):
    return jlist(guard(tasks_mod.list_tasks, name, flask.request.args.get("status")))


@app.post("/api/projects/<name>/tasks")
def task_create(name):
    body = json_body()
    return guard(tasks_mod.create_task, name, body.get("title"),
                 body.get("status", "queued"), body.get("assignee"), body.get("notes")), 201


@app.get("/api/tasks/<int:tid>")
def task_get(tid):
    task = guard(tasks_mod.get_task, tid)
    if not task:
        flask.abort(404, description=f"unknown task {tid}")
    return task


@app.put("/api/tasks/<int:tid>")
def task_update(tid):
    return guard(tasks_mod.update_task, tid, json_body())


@app.delete("/api/tasks/<int:tid>")
def task_delete(tid):
    guard(tasks_mod.delete_task, tid)
    return "", 204


# --- public /ai page + GET /ingest for external chat AIs (Google search AI
# etc.) that can only fetch plain GET URLs — no headers, no POST, so MCP is
# unreachable for them. /ingest is write-only: static token (config.INGEST_TOKEN,
# safe row PRJ_INGEST_TOKEN) grants save, never read/search. Idempotent via
# kb.save (upsert by title).
_AI_PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai_page.html")


@app.get("/ai")
def ai_page():
    with open(_AI_PAGE, encoding="utf-8") as f:
        return flask.Response(f.read(), mimetype="text/html")


def _parse_approach(raw):
    """'name|summary|verdict' -> kb.save approach dict (summary/verdict optional)."""
    parts = [p.strip() for p in raw.split("|")]
    if not parts or not parts[0]:
        flask.abort(400, description="approach needs a name: name|summary|verdict")
    verdict = parts[2] if len(parts) > 2 and parts[2] else "unknown"
    return {"name": parts[0],
            "summary": parts[1] if len(parts) > 1 else None,
            "verdict": verdict}


@app.get("/ingest")
def ingest():
    import hmac as hmac_mod
    if not config.INGEST_TOKEN:
        flask.abort(503, description="INGEST_TOKEN not configured")
    token = flask.request.args.get("token", "")
    if not hmac_mod.compare_digest(token, config.INGEST_TOKEN):
        flask.abort(403, description="bad or missing ingest token")
    args = flask.request.args
    tags = ["src:google-ai"] + [t.strip() for t in args.get("tags", "").split(",") if t.strip()]
    goal = guard(kb.save,
                 {"title": args.get("title", ""), "description": args.get("description")},
                 [_parse_approach(a) for a in args.getlist("approach")],
                 [{"url": s} for s in args.getlist("source")],
                 tags)
    return {"ok": True, "slug": goal["slug"]}


# feat backend slots (know rules #4): the loader is the only vendored feat file;
# features themselves arrive by env config (FEAT_<ID>_SLOT rows + FEAT_URL) and
# resolve remotely at boot. Silent-fail per feature — boot never breaks here.
import features.loader as feat_loader  # noqa: E402

FEAT_MOUNTED = feat_loader.mount_backend_features(app)

# remote MCP endpoint (ZCode connects by URL — no local server anywhere)
mcp_http.register(app)

# wsgi boot has no main() — ensure the schema exists on every boot (all
# statements are CREATE IF NOT EXISTS; fails soft: boot continues, queries
# will fail loudly if the DB is truly unreachable)
try:
    db.init_schema()
except Exception as exc:  # noqa: BLE001
    print("[seer] init_schema failed:", exc, file=sys.stderr)


def main():
    if hasattr(sys.stdout, "reconfigure"):  # py3.7+; VH host python is 3.6
        sys.stdout.reconfigure(line_buffering=True)
    db.init_schema()
    app.run(host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    main()
