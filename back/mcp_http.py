"""seer MCP server over HTTP (Streamable-HTTP transport, hand-rolled).

Why hand-rolled: the official MCP python SDK needs py>=3.10; the Timeweb VH
host python is 3.6. The protocol surface we need is small — stateless
JSON-RPC over POST (single message per request, plain application/json
replies, no SSE stream, no sessions; legal per the MCP streamable-http spec
for simple servers).

Endpoint: POST /mcp (mounted by app.py). Auth: bearer token (app.py's
before_request gate, env MCP_TOKEN) — same token as /api/*.

Tools (same contracts as the old local seer_mcp.py): seer_search, seer_get,
seer_save, seer_touch over the knowledge store; seer_projects/seer_tasks/
seer_task_save over the operational store. py3.6-compatible, stdlib only.
"""
import json

import flask

import db
import kb
import search as search_mod
import tasks as tasks_mod

PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {"name": "seer", "version": "1.0"}


def _tool_result(payload, is_error=False):
    # default=str: kb/tasks rows carry datetime objects (created_at etc.) which
    # plain dumps() rejects — found live: every seer_save/seer_task_save returned
    # "TypeError: Object of type 'datetime' is not JSON serializable" although
    # the write itself had committed.
    body = payload if isinstance(payload, str) else json.dumps(payload, default=str)
    out = {"content": [{"type": "text", "text": body}]}
    if is_error:
        out["isError"] = True
    return out


def _strip_embedding(row):
    if isinstance(row, dict):
        row.pop("embedding", None)
    return row


# --- tool implementations (thin wrappers over the store modules) ---

def _t_seer_search(args):
    rows = search_mod.search(args.get("query"))
    for r in rows:
        _strip_embedding(r)
    return {"query": args.get("query"), "results": rows}


def _t_seer_get(args):
    goal = kb.get_goal(args.get("slug"))
    if not goal:
        return {"error": "unknown goal %s" % args.get("slug")}
    return _strip_embedding(goal)


def _t_seer_save(args):
    def find_related(l):
        target = l.get("related") or l.get("slug") or ""
        row = db.query("SELECT slug FROM goals WHERE slug=%s OR title=%s ORDER BY id LIMIT 1",
                       (target, target), one=True)
        return {**l, "related": row["slug"]} if row else l

    links = [find_related(l) for l in (args.get("links") or [])]
    saved = kb.save(args.get("goal"), args.get("approaches"), args.get("sources"),
                    args.get("tags"), links)
    return _strip_embedding(saved)


def _t_seer_touch(args):
    kb.touch_goal(args.get("slug"), args.get("changes"))
    return _strip_embedding(kb.get_goal(args.get("slug")))


def _t_seer_projects(args):
    return {"projects": tasks_mod.list_projects(args.get("status"))}


def _t_seer_tasks(args):
    return {"tasks": tasks_mod.list_tasks(args.get("project"), args.get("status"))}


def _t_seer_task_save(args):
    tid = args.get("task_id")
    if tid:
        return {"task": tasks_mod.update_task(int(tid), {
            k: args[k] for k in ("title", "status", "assignee", "notes") if k in args})}
    return {"task": tasks_mod.create_task(
        args.get("project"), args.get("title"), args.get("status", "queued"),
        args.get("assignee"), args.get("notes"))}


TOOLS = [
    {
        "name": "seer_search",
        "description": "Search the knowledge base for goals matching a question. Returns "
                       "candidates with score, tags, links, last_verified_at (staleness) — "
                       "the agent decides same-question vs merely-similar. Consult BEFORE "
                       "web research.",
        "inputSchema": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": ["query"]},
    },
    {
        "name": "seer_get",
        "description": "Get one goal in full: description, approaches (with verdicts), "
                       "sources, links (part_of/similar/alternative), tags, use_count, "
                       "last_verified_at.",
        "inputSchema": {"type": "object", "properties": {
            "slug": {"type": "string"}}, "required": ["slug"]},
    },
    {
        "name": "seer_save",
        "description": "Save research into the knowledge base (idempotent upsert by "
                       "title). goal: {title, description?, status?}. approaches: "
                       "[{name, summary?, details?, verdict?, sources?}]. sources: "
                       "[{url, title?}] (goal-level). tags: [name]. links: [{related: "
                       "<title or slug>, type: part_of|similar|alternative, note?}].",
        "inputSchema": {"type": "object", "properties": {
            "goal": {"type": "object"},
            "approaches": {"type": "array", "items": {"type": "object"}},
            "sources": {"type": "array", "items": {"type": "object"}},
            "tags": {"type": "array", "items": {"type": "string"}},
            "links": {"type": "array", "items": {"type": "object"}},
        }, "required": ["goal"]},
    },
    {
        "name": "seer_touch",
        "description": "Record refresh-on-reuse: bumps last_verified_at + use_count and "
                       "appends `changes` (what was re-verified / what changed) to the "
                       "update log.",
        "inputSchema": {"type": "object", "properties": {
            "slug": {"type": "string"}, "changes": {"type": "string"}},
            "required": ["slug"]},
    },
    {
        "name": "seer_projects",
        "description": "List projects (the operational anchors; knowledge itself lives "
                       "in goals tagged src:<project>).",
        "inputSchema": {"type": "object", "properties": {
            "status": {"type": "string", "enum": list(tasks_mod.PROJECT_STATUSES)}}},
    },
    {
        "name": "seer_tasks",
        "description": "List a project's tasks (operational work items with a status "
                       "machine: queued/in_progress/done/blocked/cancelled).",
        "inputSchema": {"type": "object", "properties": {
            "project": {"type": "string"},
            "status": {"type": "string", "enum": list(tasks_mod.TASK_STATUSES)}},
            "required": ["project"]},
    },
    {
        "name": "seer_task_save",
        "description": "Create (project+title) or update (task_id) a task. status: "
                       "queued|in_progress|done|blocked|cancelled; assignee: who/what "
                       "works it (human or agent role). When a task completes, distill "
                       "the outcome into a goal via seer_save.",
        "inputSchema": {"type": "object", "properties": {
            "project": {"type": "string"}, "title": {"type": "string"},
            "task_id": {"type": "integer"},
            "status": {"type": "string", "enum": list(tasks_mod.TASK_STATUSES)},
            "assignee": {"type": "string"}, "notes": {"type": "string"}},
            "required": ["project", "title"]},
    },
]

_TOOL_FNS = {t["name"]: fn for t, fn in zip(TOOLS, [
    _t_seer_search, _t_seer_get, _t_seer_save, _t_seer_touch,
    _t_seer_projects, _t_seer_tasks, _t_seer_task_save,
])}


def _rpc_result(msg_id, result):
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _rpc_error(msg_id, code, message):
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def handle_message(msg):
    """One JSON-RPC message -> response dict, or None (notification)."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "initialize":
        return _rpc_result(msg_id, {
            "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None  # notification: no response
    if method == "ping":
        return _rpc_result(msg_id, {})
    if method == "tools/list":
        return _rpc_result(msg_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        fn = _TOOL_FNS.get(name)
        if fn is None:
            return _rpc_error(msg_id, -32602, "unknown tool %s" % name)
        try:
            return _rpc_result(msg_id, _tool_result(fn(params.get("arguments") or {})))
        except ValueError as e:
            return _rpc_result(msg_id, _tool_result({"error": str(e)}, is_error=True))
        except KeyError as e:
            return _rpc_result(msg_id, _tool_result({"error": "unknown %s" % e}, is_error=True))
        except Exception as e:  # noqa: BLE001 - tool errors are results, not RPC errors
            return _rpc_result(msg_id, _tool_result(
                {"error": "%s: %s" % (type(e).__name__, e)}, is_error=True))
    return _rpc_error(msg_id, -32601, "method not found: %s" % method)


def register(app):
    """Mount POST /mcp on the Flask app (auth lives in app.py's gate)."""

    @app.route("/mcp", methods=["POST"])
    def mcp_endpoint():  # noqa: ANN001
        body = flask.request.get_json(silent=True)
        if body is None:
            return {"error": "JSON-RPC message required"}, 400
        msgs = body if isinstance(body, list) else [body]
        replies = [r for r in (handle_message(m) for m in msgs if isinstance(m, dict)) if r]
        if not replies:
            return "", 202  # all notifications
        if isinstance(body, list):
            return json.dumps(replies), 200, {"Content-Type": "application/json"}
        return json.dumps(replies[0]), 200, {"Content-Type": "application/json"}
