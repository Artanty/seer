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
import search as search_mod  # noqa: E402

app = flask.Flask(__name__)


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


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


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/goals")
def goals_list():
    return guard(kb.list_goals, flask.request.args.get("q"),
                 flask.request.args.get("tag"), flask.request.args.get("status"))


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
    return guard(search_mod.search, flask.request.args.get("q"))


# feat backend slots (know rules #4): the loader is the only vendored feat file;
# features themselves arrive by env config (FEAT_<ID>_SLOT rows + FEAT_URL) and
# resolve remotely at boot. Silent-fail per feature — boot never breaks here.
import features.loader as feat_loader  # noqa: E402

FEAT_MOUNTED = feat_loader.mount_backend_features(app)


def main():
    if hasattr(sys.stdout, "reconfigure"):  # py3.7+; VH host python is 3.6
        sys.stdout.reconfigure(line_buffering=True)
    db.init_schema()
    app.run(host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    main()
