# search

What: `GET /api/search?q=` and MCP `seer_search`. Code: `back/search.py`.

Current: LIKE match over goal title + description + tag names, plus
link-follow expansion (a query hitting goal A also surfaces A's `similar`
neighbors with a note). Score: title match > tag match > description match.

Deferred (task `tasks/embeddings.md`): vector similarity via the
`goals.embedding` column (local model, e.g. fastembed) so wording-different
but semantically close goals are found (the notes-detection vs vocal-pitch
case). Column already exists — adding it is additive.
