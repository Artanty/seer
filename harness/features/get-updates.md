# get-updates (back route slot)

What: `/get-updates` runtime-info endpoint implementing
`feat/back/spec/get-updates.md` verbatim in Flask. Code: `back/get_updates.py`
+ route registration in `app.py`.

Why Flask and not the js-node feature: the spec allows any-language
implementations; the backend-slots loader is js-node only, so a py consumer
implements the contract directly (thru-pattern). A later task can contribute
this as a `py` namespace to feat itself — then the local copy dies.

- Toggled by `FEAT_GET_UPDATES_SLOT=route` env (slot = config, code stays
  generic); `FEAT_GET_UPDATES_MOUNT` overrides the path, default
  `/get-updates`.
- Response: version (TAG_VERSION else pyproject version), framework
  (`flask@<range>` from requirements.txt — python analog of the packages
  field), commit_*/project_id/slave_repo/namespace from env, features from
  `FEAT_<ID>_SLOT` rows, `envs` presence map only (values NEVER reported).
- Always 200, CORS `*`.
