# knowledge-api (back REST)

What: CRUD over goals/approaches/links/tags/sources + `touch` for
refresh-on-reuse. Code: `back/app.py` (routes), `back/kb.py` (store logic),
`back/db.py` (connection + schema bootstrap).

Decisions:

- Touch = `last_verified_at=now`, `use_count++`, append `updates` row — no
  background refresh job exists; refreshing happens when an agent reuses an
  entry (the agreed model).
- Links reference goals by slug in the API, by id in the DB; `part_of`,
  `similar`, `alternative` are separate rows, never merged.
- Tags are a full-replace PUT on the goal (simplest consistent semantics).
- Sources attach to a goal or an approach (one of the FKs set).
- Errors: 404 for unknown slug, 400 for malformed payloads (missing
  title/url/related slug), no silent fallbacks.
