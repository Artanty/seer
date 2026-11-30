# get-updates (back route slot)

What: `/get-updates` runtime-info endpoint — NO local implementation anymore.
The feat feature `get-updates` v2 (py namespace) is mounted at boot by the
vendored backend-slots loader; env config decides everything (know rules #4).

- Code: `back/features/loader.py` (the ONE vendored feat file — py twin of
  loader v4, from `feat/back/features/loader/v4/py/loader.py`) + the
  `mount_backend_features(app)` call at the end of `app.py`. The feature
  itself resolves remotely from `FEAT_URL` at boot (catalog → latest py
  module, exec-imported); nothing else is vendored.
- Toggle: `FEAT_GET_UPDATES_SLOT=route` (absent = dormant); `FEAT_URL` enables
  remote resolution; `FEAT_GET_UPDATES_MOUNT=<path|true>` overrides the path
  (default `/get-updates`); `FEAT_GET_UPDATES_VERSION` pins vN.
- Response: version (TAG_VERSION else pyproject version), framework
  (`flask@<range>` from requirements.txt), commit_*/project_id/slave_repo/
  namespace from env, features from `FEAT_<ID>_SLOT` rows, `envs` presence map
  only (values NEVER reported). Always 200, CORS `*`.
- History: was a hand-vendored `back/get_updates.py` (spec ported to Flask
  locally, thru-pattern) — replaced 2026-11-30 by the feat py namespace +
  loader. The local copy had the live cwd bug (Passenger doesn't chdir →
  requirements.txt unread → `packages: {}`, `flask@unknown`); the loader's
  `app_root` injection fixes the class of bug.
