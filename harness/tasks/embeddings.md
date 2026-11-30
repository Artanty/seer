# task: vector search (embeddings)

Add semantic similarity so wording-different goals are found (notes-detection
vs vocal-pitch case).

- `goals.embedding` column exists (BLOB, float32).
- Provider: local model (fastembed, bge-small-en) — no API key; cosine in
  python.
- Write on goal create/update; `search.py` merges LIKE + cosine by
  reciprocal rank.
- No scheduled embedding backfill — embed lazily when a goal is touched.
