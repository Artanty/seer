# data model

MySQL, utf8mb4/InnoDB, database `cs99850_seer` (remote host, creds in
`back/.env`). Schema auto-created at boot if absent (`back/db.py`).

- `goals(id PK AI, slug UNIQUE, title, description TEXT, status
  ENUM(open,solved,archived) DEFAULT open, created_at, last_verified_at,
  embedding BLOB NULL, use_count INT DEFAULT 0)` — one research question.
  `embedding` reserved for vector search (task queued).
- `approaches(id PK AI, goal_id FK→goals, name, summary, details TEXT,
  verdict ENUM(works,failed,unknown), created_at, last_verified_at)` — a way
  to do the goal.
- `goal_links(goal_id FK, related_goal_id FK, type
  ENUM(part_of,similar,alternative), note, PK(goal_id,related_goal_id,type))`
  — goal relations; part_of / similar / alternative are DISTINCT semantics,
  never mixed in one row.
- `tags(id PK AI, name UNIQUE)` + `goal_tags(goal_id, tag_id, PK both)`.
- `sources(id PK AI, goal_id NULL FK, approach_id NULL FK, url, title,
  retrieved_at, last_checked_at, snapshot_note)` — at least one of
  goal_id/approach_id set; provenance for refresh-on-reuse.
- `updates(id PK AI, entry_type ENUM(goal,approach,source,link),
  entry_id INT, change_note, created_at)` — append-only refresh log written
  by touch and edits.

Slug rule: title → kebab-case, deduped with `-2`, `-3`… suffix; never
renamed automatically after creation (pinned by links).

Operational tables (2026-12-01, server-only migration):

- `projects(id PK AI, name UNIQUE, repo_url, status
  ENUM(active,paused,done) DEFAULT active, notes, created_at)` — project
  anchors; knowledge itself stays in goals tagged `src:<project>`.
- `tasks(id PK AI, project_id FK→projects CASCADE, title, status
  ENUM(queued,in_progress,done,blocked,cancelled) DEFAULT queued, assignee,
  notes, created_at, updated_at ON UPDATE)` — operational work items,
  machine-mutated (scheduler / pipeline agents); on completion the outcome
  distills into a goal via seer_save, the task row stays as history.
