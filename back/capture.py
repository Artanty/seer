"""Project reader for capture — pure logic, no Flask/MCP imports.

Reads a project's knowledge files and returns them as a digest; the CALLING
agent distills the prose into seer_save calls (see the instructions field).
Four shapes, auto-detected (full recipe: seer KB goal
"seer: harness capture recipe" — the recipe lives in the DB, not here):
- harness:   harness/ dir (AGENTS.md, INDEX.md, core/features/incidents/tasks,
             DECISIONS.md tail)
- decisions: root DECISIONS.md (no harness) + AGENTS.md
- generic:   any local dir — README.md, docs/**/*.md, AGENTS.md/CLAUDE.md,
             tasks.md/issues.md/TODO.md
- github:    --src owner/repo — README + docs/ via the GitHub API (read-only)
"""
import argparse
import json
import os
import re
import sys

DEFAULT_ROOT = "/Users/artyomantoshkin/server"

MAX_FILE_CHARS = 30000
DECISIONS_TAIL_LINES = 200
MAX_DOC_FILES = 30
GITHUB_API = "https://api.github.com/repos"

INSTRUCTIONS = """\
Distill this project into the knowledge base via seer_save calls:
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


def _decisions_tail(path, relpath):
    """DECISIONS.md: only the live tail — INDEX/features/incidents carry the
    distilled form; the archive is deliberately excluded."""
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    tail = "\n".join(lines[-DECISIONS_TAIL_LINES:])
    if len(lines) > DECISIONS_TAIL_LINES:
        tail = f"[... tail of {len(lines)} lines]\n" + tail
    return {"relpath": relpath, "content": tail,
            "stats": {"lines": len(lines), "tail_lines": min(len(lines), DECISIONS_TAIL_LINES)}}


def _existing(pdir, names):
    return [os.path.join(pdir, n) for n in names
            if os.path.isfile(os.path.join(pdir, n))]


def _walk_docs(pdir):
    """docs/**/*.md (recursively), sorted by depth then name, capped."""
    out = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(pdir, "docs")):
        dirnames.sort()
        for n in sorted(filenames):
            if n.endswith(".md"):
                out.append(os.path.join(dirpath, n))
    out.sort(key=lambda p: (p.count(os.sep), p))
    return out[:MAX_DOC_FILES]


def _detect_shape(pdir):
    if os.path.isdir(os.path.join(pdir, "harness")):
        return "harness"
    if os.path.isfile(os.path.join(pdir, "DECISIONS.md")):
        return "decisions"
    return "generic"


def capture_harness(project, root=None):
    """Original harness reader — kept for compatibility with the KB recipe."""
    return capture_project(project, root=root)


def capture_project(project, root=None):
    """Auto-detect the project shape and return its digest. The agent distills."""
    root = root or os.environ.get("SEER_PROJECTS_ROOT") or DEFAULT_ROOT
    project_path = str(project).strip()
    if os.path.isabs(project_path):
        pdir = os.path.abspath(project_path)
    else:
        pdir = os.path.abspath(os.path.join(root, project_path))
    if not project_path or not os.path.isdir(pdir):
        return {"error": f"project dir not found: {pdir}"}
    project = os.path.basename(pdir)

    shape = _detect_shape(pdir)
    files = []

    if shape == "harness":
        paths = _existing(pdir, ["AGENTS.md", "harness/INDEX.md"])
        for layer in ("core", "features", "incidents", "tasks"):
            paths += _layer_files(pdir, layer)
        files = [_read(p, os.path.relpath(p, pdir)) for p in paths]
        decisions = os.path.join(pdir, "harness", "DECISIONS.md")
        if os.path.isfile(decisions):
            files.append(_decisions_tail(decisions, "harness/DECISIONS.md"))
    elif shape == "decisions":
        paths = _existing(pdir, ["AGENTS.md", "DECISIONS.md"])
        files = [_read(p, os.path.relpath(p, pdir)) for p in paths if not p.endswith("DECISIONS.md")]
        files.append(_decisions_tail(os.path.join(pdir, "DECISIONS.md"), "DECISIONS.md"))
    else:  # generic
        paths = (_existing(pdir, ["README.md", "AGENTS.md", "CLAUDE.md",
                                  "tasks.md", "issues.md", "TODO.md"])
                 + _walk_docs(pdir))
        files = [_read(p, os.path.relpath(p, pdir)) for p in paths]

    if not files:
        return {"project": project, "root": root, "shape": shape, "files": [],
                "note": "no knowledge .md files found — capture from git log + "
                        "package manifests instead (KB goal 'seer: harness "
                        "capture recipe')",
                "instructions": INSTRUCTIONS}

    return {
        "project": project,
        "root": root,
        "shape": shape,
        "files": files,
        "stats": {"files": len(files),
                  "total_chars": sum(len(f["content"]) for f in files)},
        "instructions": INSTRUCTIONS.replace("<project>", project),
    }


# --- github mode (read-only GitHub API, no clone) ---

def _gh_get(path):
    """One unauthenticated GitHub API GET -> (bytes|None, url)."""
    import urllib.request
    path = path[len("/repos"):] if path.startswith("/repos/") else path
    url = GITHUB_API + path
    # /readme and /contents/<file> fetches are raw; listings are JSON
    raw = "/contents/" in path or path.endswith("/readme")
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json",
        "User-Agent": "seer-capture",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read(), url
    except Exception as e:  # noqa: BLE001 - missing README/docs is normal, not fatal
        return None, "%s (%s)" % (url, e)


def capture_github(repo):
    """README + docs/*.md from the GitHub API. Read-only, unauthenticated
    (60 req/h). The agent supplements structure via its own gh/api calls."""
    repo = str(repo).strip().strip("/")
    if not re.match(r"^[\w.-]+/[\w.-]+$", repo):
        return {"error": "expected owner/repo, got %r" % repo}

    files = []

    def add(relpath, data, url):
        content = data.decode("utf-8", "replace")
        if len(content) > MAX_FILE_CHARS:
            content = content[:MAX_FILE_CHARS] + f"\n\n[... truncated at {MAX_FILE_CHARS} chars]"
        files.append({"relpath": relpath, "content": content, "url": url})

    data, url = _gh_get("/repos/%s/readme" % repo)
    if data:
        add("README.md", data, url)
    data, url = _gh_get("/repos/%s/contents/docs" % repo)
    if data:
        try:
            entries = [e for e in json.loads(data.decode("utf-8"))
                       if e.get("type") == "file" and e.get("name", "").endswith(".md")]
        except ValueError:
            entries = []
        for e in entries[:MAX_DOC_FILES]:
            d2, u2 = _gh_get("/repos/%s/contents/docs/%s" % (repo, e["name"]))
            if d2:
                add("docs/" + e["name"], d2, u2)

    project = "github:%s" % repo
    return {
        "project": project,
        "shape": "github",
        "files": files,
        "stats": {"files": len(files),
                  "total_chars": sum(len(f["content"]) for f in files)},
        "instructions": (INSTRUCTIONS + """
This is a FOREIGN repo (read-only): tag goals "src:github:<owner>/<repo>",
NOT "src:<project>". Also inspect structure yourself (gh repo view / gh api
repos/<owner>/<repo>/contents) before saving. verdict "unknown" for anything
inferred from reading; "works" only for what the repo's own docs assert.
Keep granularity coarse: what it is, architecture, key design decisions.""")
            .replace("<project>", repo).replace("<owner>/<repo>", repo),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Project capture digest (agent distills; recipe: seer KB goal 'seer: harness capture recipe')")
    ap.add_argument("project", nargs="?", help="project name under --root, or a path")
    ap.add_argument("--src", metavar="OWNER/REPO", help="capture a GitHub repo (read-only API)")
    ap.add_argument("--root", default=os.environ.get("SEER_PROJECTS_ROOT") or DEFAULT_ROOT,
                    help="projects root (default: %(default)s)")
    ap.add_argument("--pretty", action="store_true", help="indent the JSON output")
    args = ap.parse_args(argv)

    if args.src:
        digest = capture_github(args.src)
    elif args.project:
        digest = capture_project(args.project, root=args.root)
    else:
        ap.error("give a project (or --src owner/repo)")
        return 2

    dump = json.dumps(digest, indent=2 if args.pretty else None, default=str)
    sys.stdout.write(dump + "\n")
    return 0 if "error" not in digest else 1


if __name__ == "__main__":
    sys.exit(main())
