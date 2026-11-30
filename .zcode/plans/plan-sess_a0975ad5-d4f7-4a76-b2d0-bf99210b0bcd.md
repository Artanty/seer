## Context

seer is a knowledge base (goals/approaches/sources/tags/links in MySQL) exposed via Flask REST + an MCP server (`back/seer_mcp.py`, tools: seer_search / seer_get / seer_save / seer_touch). The user wants a "capture harness" ability: saying "capture tik project harness" should parse that project's `harness/*.md` knowledge and distill it (lifehacks, unique tasks, successful feature implementations) into the seer DB.

Decisions (approved by user):
- **Agent distills**: the MCP tool returns the harness digest; the calling agent turns it into `seer_save` calls. No LLM in the back end.
- **Project linking via tag `src:<project>`**: many-to-many, renamable, mergeable — survives project renames/merges with a single tag rename/merge. No schema change. Goal identity stays question-based.

## Changes

### 1. New file `back/capture.py` — harness reader (pure logic, no Flask/MCP imports)

- `capture_harness(project, root=None)`:
  - Resolve project dir: `root or os.environ.get("SEER_PROJECTS_ROOT") or /Users/artyomantoshkin/server` → `<root>/<project>` (keeps server/* sibling layout; env var makes it portable to the VDS later).
  - Read, in this order: `AGENTS.md` (if present), `harness/INDEX.md`, all `harness/core/*.md`, `harness/features/*.md`, `harness/incidents/*.md`, `harness/tasks/*.md`, and the tail of `harness/DECISIONS.md` (last ~200 lines; archive excluded — INDEX + features/incidents already carry the distilled form per the harness-v2 model).
  - Truncate very large files defensively (e.g. 30k chars each, note the truncation).
  - Return a dict: `{project, root, files: [{relpath, content}], stats: {files, total_chars}, instructions}` where `instructions` is a short embedded recipe for the calling agent: group content into reusable goals (lifehacks → goal with approach verdict `works`; successful feature implementations → goal status `solved`, approach verdict `works`; tasks not done → goal status `open`), always pass `tags: ["src:<project>"]` (plus topical tags), use `seer_save` (idempotent upsert by title), and link related goals with `similar`.
- Unit-ish: keep it a plain function so it's importable and testable.

### 2. `back/seer_mcp.py` — one new tool

- `seer_capture_harness(project: str, root: str | None = None) -> dict` — thin wrapper over `capture.capture_harness`, docstring telling the agent: this returns raw digest, YOU distill it and call `seer_save` per entry with tag `src:<project>`.

### 3. Harness docs (per DECISIONS.md workflow)

- `harness/features/capture-harness.md` — what/where/why, the agent-distill + `src:`-tag model, rename/merge story.
- `harness/INDEX.md` — add the features line.
- `harness/DECISIONS.md` — plan entry before coding, result entry after.

## Reuse

- Distillation lands through the existing `seer_save` / `kb.save()` idempotent upsert (no new write path).
- No DB/schema changes; `src:tik` is just a tag via existing `set_tags`.

## Verification

1. `cd back && venv/bin/python -c "import capture; d=capture.capture_harness('tik'); print(d['stats'], [f['relpath'] for f in d['files']])"` — expect all tik harness layers listed, AGENTS.md included.
2. Error paths: unknown project → `{"error": ...}`; project without harness → digest with empty files list + note.
3. End-to-end via the MCP server (or direct `kb.save`): capture tik, save one distilled entry with `tags: ["src:tik"]`, then `seer_search("env naming")` finds it and `seer_get` shows the tag.
4. Register/use from ZCode as "capture tik project harness" flow.