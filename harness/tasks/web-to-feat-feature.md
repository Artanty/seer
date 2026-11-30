# task: convert web to a ../feat feature; adapt as part of gh-ext

Two parts:

1. **feat feature** — move the Angular web viewer (`web/`) into
   `/Users/artyomantoshkin/server/feat` as a versioned feature
   (`back/features/<feature>/v<n>/js-web/`), following feat's SDD rules:
   spec in `back/spec/<feature>.md` is the contract; never edit a published
   version dir; consumers load via `/<feature>/v<n>/<ns>/` (CORS `*`,
   immutable-cached versioned URLs). Seer then consumes it over FEAT_URL
   like `version-display` does (see features/feature-slots.md `web` slots).

2. **gh-ext adaptation** — make the feature work inside the ext project's
   Chrome extension (`/Users/artyomantoshkin/server/ext/web-ext`): fit its
   remotes/envelope model (DivKit JSON envelopes, never code) or the
   extension's web-component loading, per ext/AGENTS.md rules.

Open question to resolve before starting: what exactly "gh-ext" names —
nothing in seer/, ext/, or know/ mentions it; assumed the ext/web-ext
Chrome extension.
