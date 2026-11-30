"""seer MCP server — agent tools over the knowledge base (MCP SDK 2.x, stdio).

Run: venv/bin/python seer_mcp.py. Register in ZCode as a local MCP server.
"""
import os

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from mcp.server.mcpserver import MCPServer  # noqa: E402

import capture as capture_mod  # noqa: E402
import db  # noqa: E402
import kb  # noqa: E402
import search as search_mod  # noqa: E402

mcp = MCPServer(name="seer")


@mcp.tool()
def seer_search(query: str) -> dict:
    """Search the knowledge base for goals matching a question. Returns
    candidates with score, tags, links, last_verified_at (staleness) — the
    agent decides same-question vs merely-similar. Consult BEFORE web research."""
    rows = search_mod.search(query)
    for r in rows:
        r.pop("embedding", None)
    return {"query": query, "results": rows}


@mcp.tool()
def seer_get(slug: str) -> dict:
    """Get one goal in full: description, approaches (with verdicts), sources,
    links (part_of/similar/alternative), tags, use_count, last_verified_at."""
    goal = kb.get_goal(slug)
    if not goal:
        return {"error": f"unknown goal {slug}"}
    goal.pop("embedding", None)
    return goal


@mcp.tool()
def seer_save(goal: dict, approaches: list | None = None, sources: list | None = None,
              tags: list | None = None, links: list | None = None) -> dict:
    """Save research into the knowledge base (idempotent upsert by title).
    goal: {title, description?, status?}. approaches: [{name, summary?,
    details?, verdict?, sources?}]. sources: [{url, title?}] (goal-level).
    tags: [name]. links: [{related: <goal title>, type: part_of|similar|
    alternative, note?}] — `related` may be a title or slug of an existing
    goal; link types have distinct semantics, never mix them."""
    def find_related(l):
        target = l.get("related") or l.get("slug") or ""
        row = db.query("SELECT slug FROM goals WHERE slug=%s OR title=%s ORDER BY id LIMIT 1",
                       (target, target), one=True)
        return {**l, "related": row["slug"]} if row else l

    links = [find_related(l) for l in (links or [])]
    saved = kb.save(goal, approaches, sources, tags, links)
    saved.pop("embedding", None)
    return saved


@mcp.tool()
def seer_touch(slug: str, changes: str | None = None) -> dict:
    """Record refresh-on-reuse: bumps last_verified_at + use_count and appends
    `changes` (what was re-verified / what changed) to the update log."""
    kb.touch_goal(slug, changes)
    goal = kb.get_goal(slug)
    goal.pop("embedding", None)
    return goal


@mcp.tool()
def seer_capture_harness(project: str, root: str | None = None) -> dict:
    """Capture a project's harness: reads <root>/<project>'s harness .md files
    (AGENTS.md, INDEX, core/features/incidents/tasks, DECISIONS tail) and
    returns them as a raw digest with instructions. YOU (the calling agent)
    distill the digest into reusable knowledge: call seer_save per entry with
    tags including "src:<project>" (see the instructions field). root defaults
    to SEER_PROJECTS_ROOT env or /Users/artyomantoshkin/server."""
    return capture_mod.capture_harness(project, root)


def main():
    db.init_schema()
    mcp.run()


if __name__ == "__main__":
    main()
