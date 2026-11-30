# web-viewer

What: Angular 22 front in `web/` — the human-side browser of the knowledge
base. Code: `web/src/app/` (goals list, goal detail, goal edit; feature-slot
wrapper in `src/app/features/`).

Decisions:

- Standalone components, CUSTOM_ELEMENTS_SCHEMA app-wide (custom elements
  from feat).
- Feature slots: config-row-driven (safe@web pattern), FEAT_URL from
  `web/.env` via ngx-env bracket form.
- Dev proxy `/api` → `127.0.0.1:3203` (via `npm start`; bare `ng serve` misses
  proxy.conf.json).
- Staleness: goals with old/NULL `last_verified_at` are visually flagged in
  the detail view (refresh-on-reuse model — staleness is first-class info).
- Goal detail links navigate the `goal_links` graph both directions.
