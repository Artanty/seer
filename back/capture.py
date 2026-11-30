"""Harness reader for capture — pure logic, no Flask/MCP imports.

Reads a sibling project's harness .md files and returns them as a digest;
the CALLING agent distills the prose into seer_save calls (see the
instructions field)."""
import os

DEFAULT_ROOT = "/Users/artyomantoshkin/server"

MAX_FILE_CHARS = 30000
DECISIONS_TAIL_LINES = 200

INSTRUCTIONS = """\
Distill this harness into the knowledge base via seer_save calls:
- lifehack / proven recipe -> goal (status solved) with an approach verdict "works"
- successful feature implementation -> goal (status solved), approach verdict "works",
  summary = what it does + where the code lives
- field bug fix (incidents) -> goal (status solved), approach = the fix, verdict "works"
- queued/undone task -> goal status "open", approach verdict "unknown" or absent
- failed approach mentioned in prose -> approach verdict "failed"
Every goal: tags must include "src:<project>" plus topical tags. Mention the
origin file (e.g. harness/features/x.md) in the description. seer_save is an
idempotent upsert by title — reuse existing goals instead of duplicating.
Link related goals with type "similar"."""


def _read(path, rel):
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except OSError as e:
        return {"relpath": rel, "content": "", "error": str(e)}
    if len(content) > MAX_FILE_CHARS:
        content = content[:MAX_FILE_CHARS] + f"\n\n[... truncated at {MAX_FILE_CHARS} chars]"
    return {"relpath": rel, "content": content}


def _layer_files(pdir, layer):
    d = os.path.join(pdir, "harness", layer)
    if not os.path.isdir(d):
        return []
    return sorted(
        os.path.join(d, n) for n in os.listdir(d)
        if n.endswith(".md") and os.path.isfile(os.path.join(d, n))
    )


def capture_harness(project, root=None):
    """Return the harness digest for <root>/<project>. The agent distills."""
    root = root or os.environ.get("SEER_PROJECTS_ROOT") or DEFAULT_ROOT
    project = str(project).strip().strip("/")
    pdir = os.path.join(root, project)
    if not project or not os.path.isdir(pdir):
        return {"error": f"project dir not found: {pdir}"}

    paths = []
    agents_md = os.path.join(pdir, "AGENTS.md")
    if os.path.isfile(agents_md):
        paths.append(agents_md)
    for layer in ("INDEX.md",):
        p = os.path.join(pdir, "harness", layer)
        if os.path.isfile(p):
            paths.append(p)
    for layer in ("core", "features", "incidents", "tasks"):
        paths += _layer_files(pdir, layer)

    files = [_read(p, os.path.relpath(p, pdir)) for p in paths]

    # DECISIONS.md: only the live tail — INDEX/features/incidents carry the
    # distilled form; the archive is deliberately excluded.
    decisions = os.path.join(pdir, "harness", "DECISIONS.md")
    if os.path.isfile(decisions):
        with open(decisions, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        tail = "\n".join(lines[-DECISIONS_TAIL_LINES:])
        if len(lines) > DECISIONS_TAIL_LINES:
            tail = f"[... tail of {len(lines)} lines]\n" + tail
        files.append({"relpath": "harness/DECISIONS.md", "content": tail})

    if not files:
        return {"project": project, "root": root, "files": [],
                "note": "no harness .md files found", "instructions": INSTRUCTIONS}

    return {
        "project": project,
        "root": root,
        "files": files,
        "stats": {"files": len(files),
                  "total_chars": sum(len(f["content"]) for f in files)},
        "instructions": INSTRUCTIONS.replace("<project>", project),
    }
