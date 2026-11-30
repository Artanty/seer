# feature-slots (seer)

Concept + slot registry: `/Users/artyomantoshkin/server/know/entries/feature-slots.md`.
Principle: project code must not know what its slots contain.

## back

- `route` (built-in) — HTTP endpoints. Resident (py impl): get-updates at
  `/get-updates`, env `FEAT_GET_UPDATES_SLOT=route`.

## web

- `app-version` — persistent chrome: version/commit display. Resident: feat
  `version-display` v1 (`<deploy-info>`), configured in
  `web/src/app/features/features.config.ts` from `FEAT_URL`; wrapper
  `feature-slot.component.ts`. Blank locally without a real version —
  expected.
