# S16 sign-off preparation report

Goal: prepare the human sign-off of the S16 protected-path changes and the approved edits of existing tests. Product code is not changed. No approval is installed: only the human product owner writes the real trust store.

## Approval request

- Approval commit: `90ad5583a869fa3761502ca64ab54a8271e25ff5` on the local branch `approval/S16-signoff-2026-12-20`. It is not pushed.
  - Parent: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`, the final code and test head of `integration/pilot-roadmap`. The approval commit adds only `tools/check_approvals.json`, so there is no self-hash cycle.
  - I made it with Git plumbing (a temporary index, `commit-tree`, `update-ref`), so the branch of the worktree did not change.
- Manifest path: `tools/check_approvals.json` (in the approval commit).
  - Evidence copy: `.scratch/pilot-roadmap/implementor/S16-signoff-prep-evidence/check_approvals.json`.
  - Lowercase SHA-256: `6cb095916a3d8d0129847711323ba84cc7f221a8ac9512d8da188ff2cf4668a0`.
- Manifest schema: `schema_version` 1, ticket `S16`, `base_sha` `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`. It has 11 exact paths and no wildcard.
  - Hashes and modes come from the Git objects of the base and the head (`build_manifest.py` in the evidence folder).
  - The paths and rules come from the guard output at `6ae04fc7` against that base (`guard-head.log`).

| Path | Rules and guard counts | Before SHA-256 | After SHA-256 | Mode |
|---|---|---|---|---|
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE 1 | 65b8b348f59b… | c157f097a8a4… | 100644 → 100644 |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE 1 | 64e5863fdda1… | 5793c8be44ef… | 100644 → 100644 |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE 1 | ef84af40c460… | 32d1aae6ba47… | 100644 → 100644 |
| `src/smi_runtime/AGENTS.md` | PROTECTED_CHANGE 1 | 08b8e64475c7… | 7835fe045dcb… | 100644 → 100644 |
| `src/smi_tasks/schedules/AGENTS.md` | PROTECTED_CHANGE 1 | 20d6759a35dd… | 7ae25488e78b… | 100644 → 100644 |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE 2, TEST_CHANGE 1 | a703b90d2412… | acfb73a4f7c1… | 100644 → 100644 |
| `tests/test_live_schedules.py` | ASSERTION_CHANGE 8, TEST_CHANGE 1 | b3fea08a6466… | 9bf03e0cd4d8… | 100644 → 100644 |
| `tests/test_schedule_allowance.py` | ASSERTION_CHANGE 2, TEST_CHANGE 2 | b9a1a125b239… | 76a22d48edac… | 100644 → 100644 |
| `tests/test_schedules.py` | ASSERTION_CHANGE 12, TEST_CHANGE 1 | d0b59a7ed7f5… | 1e52bbfe3535… | 100644 → 100644 |
| `tools/docs_freshness_allowlist.toml` | PROTECTED_CHANGE 1 | ba796dfab1fd… | 4d300f0d0f99… | 100644 → 100644 |
| `tools/registry_literal_exceptions.toml` | PROTECTED_CHANGE 1 | a51c6e144261… | 99e7c77b7c05… | 100644 → 100644 |

Totals: PROTECTED_CHANGE 7, TEST_CHANGE 5, ASSERTION_CHANGE 24 (36 diagnostics). No diagnostic of another rule or path. No `CLAUDE.md` link changed since the base (`git diff --name-status` shows only the five AGENTS.md files and the two TOML files), so the manifest covers no CLAUDE.md path. The full hashes are in the manifest.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "90ad5583a869fa3761502ca64ab54a8271e25ff5", "manifest_sha256": "6cb095916a3d8d0129847711323ba84cc7f221a8ac9512d8da188ff2cf4668a0", "decision_id": "S16-signoff-2026-12-20"}
```

## Synthetic verification (no grant)

- `synthetic_verify.sh` (evidence folder) clones the worktree with `--no-checkout` into the scratchpad. The clone has its own git-common-dir, and the script refuses to run if that directory is the real one or is outside the scratchpad. It then runs `tools/check_test_integrity.py --repo <clone> --base b1220cd7… --head 6ae04fc7…` three times.
- Nothing opened, created or wrote the real `h1-trust/`. `check_record.py` did not run in this step.
- Output (`synthetic-verification.log`):

```text
synthetic git-common-dir: <scratchpad>/s16sp/synth/.git
== case 1: synthetic context absent (no S16 approval)
ls: <scratchpad>/s16sp/synth/.git/h1-trust: No such file or directory
comparison base=b1220cd785d158629ebc7ef236ce2ce43a1cfae5 head=6ae04fc7d86b72dc17950848e80fb9cbfa996219
diagnostics: 36
  24 ASSERTION_CHANGE
   7 PROTECTED_CHANGE
   5 TEST_CHANGE
exit=1
== case 2: synthetic context with the S16 approval
{"schema_version": 1, "approvals": [{"approval_commit": "90ad5583a869fa3761502ca64ab54a8271e25ff5", "manifest_sha256": "6cb095916a3d8d0129847711323ba84cc7f221a8ac9512d8da188ff2cf4668a0", "decision_id": "S16-signoff-2026-12-20"}], "revoked": []}
comparison base=b1220cd785d158629ebc7ef236ce2ce43a1cfae5 head=6ae04fc7d86b72dc17950848e80fb9cbfa996219
diagnostics: 0
exit=0
== case 3: synthetic context with the S16 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "90ad5583a869fa3761502ca64ab54a8271e25ff5", "manifest_sha256": "6cb095916a3d8d0129847711323ba84cc7f221a8ac9512d8da188ff2cf4668a0", "decision_id": "S16-signoff-2026-12-20"}], "revoked": ["S16-signoff-2026-12-20"]}
comparison base=b1220cd785d158629ebc7ef236ce2ce43a1cfae5 head=6ae04fc7d86b72dc17950848e80fb9cbfa996219
diagnostics: 36
  24 ASSERTION_CHANGE
   7 PROTECTED_CHANGE
   5 TEST_CHANGE
exit=1
case 3 PROTECTED_CHANGE paths:
src/smi_review/AGENTS.md
src/smi_review/api/AGENTS.md
src/smi_review/static/client/AGENTS.md
src/smi_runtime/AGENTS.md
src/smi_tasks/schedules/AGENTS.md
tools/docs_freshness_allowlist.toml
tools/registry_literal_exceptions.toml
```

- The 7 PROTECTED_CHANGE paths of case 3 are exactly the 7 manifest paths with that rule. The case 3 diagnostics (`guard-revoked.log`) are equal line for line to case 1 (`guard-head.log`).

## Edits of existing tests (decision S16-Q10, with S16-Q10b and the line 340–341 import)

Four existing test files changed (`git diff b1220cd7 HEAD -- tests`; every other changed test file is new in S16). S16-Q10 allows only route calls, the text source and stated counts to change, keeps the owner assertions and weakens no assertion. Each changed line:

`tests/test_decisions_commands.py` (`test_e64_s12_routes_are_r1_to_r19_and_no_tool_route`):
- New constant `S16_ROUTES` (the six D1 routes): count or set edit.
- `len(routes) == … + len(S15_ROUTES)` → `… + len(S16_ROUTES)`: count edit (6 more routes).
- `set(routes) == … | S15_ROUTES` → `… | S16_ROUTES`: set edit.
- Nothing removed or weakened. The "no tool route" and "no reasons on S10 routes" assertions stay.

`tests/test_schedule_allowance.py`:
- `test_http_schedule_and_task_expose_current_allowance_and_legitimate_fewer_records`:
  - New import `from a1_support import loopback`: route-call change.
  - New lines: DR1 `allowance` `(used, remaining, counts.limit_excluded_posts) == (1, 0, 1)`: route-call and text-source change for the `/schedules` case.
  - Loop list `['/schedules', '/tasks/…']` → `['/tasks/…']`: **the `/schedules` case of the page assertions is removed.** The removed checks are: status 200, "Used: 1", "Remaining: 0", "Fewer records can be returned", "limit_excluded_posts" and the enforcement guard (`'Atomic new-post allowance enforcement is not installed' not in page`). The task page keeps all of them. This is known issue S16-P2. Step 5 below carries each lost fact.
- `test_new_day_before_tick_shows_zero_used_and_applicable_remaining_without_admitting_work` (lines 340–341, the import that the coordinator allowed):
  - `from test_review import request, running` → `from a1_support import loopback` and `from test_review import running`: route-call change.
  - `request(url, path='/schedules')` → `loopback(url).get('/schedules')`: route-call change.
  - `'Used: 0' in page` → `body['data']['allowance']['used'] == 0`; `'Remaining: 1' in page` → `['remaining'] == 1`: text-source change, same values.
  - `status == 200` stays. Nothing weakened.

`tests/test_live_schedules.py` (`test_http_activation_is_explicit_operator_save_and_never_dispatches_on_configuration_or_tick`):
- Imports `json`, `form`, `request` → `uuid`, `loopback`: route-call change.
- `fields['execution_mode'] == ['offline']` (the form default) → DR1 `mode is None` (unconfigured): text-source change with another value. **The fact "a new schedule is offline by default" is no longer checked here.** Step 5 carries it.
- POST `/schedules` with `origin` → 422 became POST `/schedules/configuration` with `origin` in the payload → `(400, 'invalid_schedule_request')`: route-call change and expected status change (stronger: it also checks the reason).
- `owner.read(HUMAN)['version'] == 0`: kept.
- Save POST `/schedules` (one form with `execution_mode` live) → 303 became DC1 → 200 and DC2 `live` → 200: route-call change and expected status change. The one live save became save plus activation (contract AC4).
- `'Recorded live activation' in page` → DR1 `mode == 'live'`; `'brightdata-tiktok-keyword' in page` → `current.route_authority.route == 'brightdata-tiktok-keyword'`: text-source change (more exact).
- Tick POST → 303 became DC3 → 200: route-call change and expected status change. `len(tasks.list(HUMAN)) == 1` and `requests == []` are kept.
- Restarted server: `'Recorded live activation' in page` → DR1 `mode == 'live'`: text-source change. The save with a fresh CSRF → 422 became DC1 → `(503, 'schedule_operator_authority_required')`: expected status change (stronger: reason checked).

`tests/test_schedules.py` (`test_http_operator_configures_offline_schedule_then_acknowledges_tasks_without_origin_fields`):
- Imports `json`, `form`, `request` → `uuid`, `loopback`: route-call change.
- `request(url, path='/schedules')` → `client.get('/schedules')`; `status == 200` kept.
- `'Offline registered keyword discovery' in page` and `'Live activation is disabled' in page` → DR1 `mode is None`: text-source change. **The "not live" fact is weaker** (`mode is None` alone). Step 5 carries it.
- `'admission allowance' in page` → DR1 `defaults.daily_allowance == 50`: text-source change. **The keyword limit 10 of the old text is not checked here.** Step 5 carries it.
- `'Atomic unique new-post admission is enforced' in page` (before the first save) → after the save, DR1 `allowance.enforcement == 'atomic_unique_new_posts'`: text-source change. The check moved to after the save, because DR1 has no allowance at version 0. The screen shows the static note before the save (step 5).
- POST with `origin` → 422 became DC1 with `origin` → `(400, 'invalid_schedule_request')`: expected status change (stronger).
- `owner.read(HUMAN)['version'] == 0`: kept.
- Save → 303 became DC1 → 200; new: DR1 `mode == 'offline'`: route-call change.
- Tick with `actor` → 422 became DC3 with `actor` → `(400, 'invalid_request')`: expected status and code change. `tasks.list(HUMAN) == []` kept.
- Tick → 303 became DC3 → 200: route-call change.
- `f'/tasks/{task_id}' in page` → DR1 `occurrences[0].task.task_id == task_id`; `'queued' in page` → `task.status == 'queued'`: text-source change (more exact).
- `'schedule-offline-v1'` on the task page: kept.
- Restarted server: `'operator role' in page` → DR1 `schedule_operator is False`: text-source change. The screen text is checked by E81. Tick with CSRF → 422 became DC3 → `(503, 'schedule_tick_authority_required')`: expected status change (stronger). `len(tasks.list(HUMAN)) == 1` kept.

Every changed expected result (old → new):

| File | Old | New |
|---|---|---|
| test_decisions_commands.py | route count `S10 + 19 + S13 + S14 + S15` | `+ S16` (6 routes) |
| test_schedule_allowance.py (fewer records) | `/schedules` page: 200, "Used: 1", "Remaining: 0", fewer-records text, `limit_excluded_posts`, no "not installed" | DR1 `(used, remaining, limit_excluded_posts) == (1, 0, 1)` |
| test_schedule_allowance.py (new day) | page "Used: 0", "Remaining: 1" | DR1 `used` 0, `remaining` 1 |
| test_live_schedules.py | form `execution_mode` `['offline']` | DR1 `mode` None |
| test_live_schedules.py | extra `origin` → 422 | 400 `invalid_schedule_request` |
| test_live_schedules.py | live save → 303 | DC1 200, then DC2 `live` 200 |
| test_live_schedules.py | "Recorded live activation", route name in page | DR1 `mode` `live`, `route_authority.route` |
| test_live_schedules.py | tick → 303 | DC3 200 |
| test_live_schedules.py | restarted, save → 422 | 503 `schedule_operator_authority_required` |
| test_schedules.py | page texts "Offline registered keyword discovery", "Live activation is disabled", "admission allowance", "Atomic unique new-post admission is enforced" | DR1 `mode` None, `defaults.daily_allowance` 50; after the save `mode` `offline`, `allowance.enforcement` `atomic_unique_new_posts` |
| test_schedules.py | extra `origin` → 422; save → 303 | 400 `invalid_schedule_request`; DC1 200 |
| test_schedules.py | tick with `actor` → 422; tick → 303 | 400 `invalid_request`; DC3 200 |
| test_schedules.py | task link and "queued" in page | DR1 occurrence `task.task_id`, `task.status` `queued` |
| test_schedules.py | restarted: "operator role"; tick → 422 | DR1 `schedule_operator` false; 503 `schedule_tick_authority_required` |

## Lost checks (step 5)

The existing test files are not changed. New tests in S16's own files carry each fact (`6ae04fc7`):

| Lost base check | New test | Failing proof (temporary product mutation, then reverted) |
|---|---|---|
| test_schedule_allowance.py base lines 46–53, `/schedules`: status 200, the installed enforcement ("…not installed" absent), used 1, remaining 0, `limit_excluded_posts` | `tests/test_discovery_api.py::test_s16_q10_lost_check_dr1_shows_the_installed_atomic_enforcement_with_the_base_allowance_values`: real server, base values (records `one` and `two`, allowance 1, one tick, one worker run). DR1 200, `enforcement` `atomic_unique_new_posts`, `(limit, used, remaining)` `(1, 1, 0)`, every count | `allowance.py:143` enforcement → `not_installed`: the test fails (`assert 'not_installed' == 'atomic_unique_new_posts'`), run `implementor-20261220123535-32173` |
| test_schedule_allowance.py: "Fewer records can be returned" | Existing S16 screen test `P10, P11: the allowance panel shows … the fewer-records note` (`tests/client/discovery.test.mjs`) | (already in S16) |
| test_schedules.py: "Offline registered keyword discovery", "Live activation is disabled", "admission allowance" (initially 50 across at most 10 keywords) | `test_s16_q10_lost_check_dr1_is_not_live_before_and_after_the_first_save_with_the_initial_allowance`: DR1 before the save `mode` None and `live_authority` `{state: not_live, reason: null}`, `defaults.daily_allowance` 50, `keyword_limit` 10; after the save `mode` `offline`, still `not_live` | `schedule_reads.py:258` `not_live` → `current`: the test fails, run `implementor-20261220123541-32285` |
| test_live_schedules.py: form `execution_mode` default `offline` | `test_s16_q10_lost_check_the_first_save_on_a_live_enabled_server_is_offline_and_dispatches_nothing`: live-enabled server; after the first DC1, DR1 version 1, `mode` `offline`, `not_live`, `route_authority` null; owner `live_activation` false; no HTTP dispatch | same mutation: the test fails, run `implementor-20261220123541-32285` |
| test_schedules.py and test_schedule_allowance.py screen texts: "Live activation is disabled", "Atomic unique new-post admission is enforced", the enforcement value | `tests/client/discovery.test.mjs`: `S16-Q10 lost checks: an offline or unconfigured schedule says live activation is disabled; the allowance panel shows the atomic enforcement` | `discovery.mjs` offline/live note condition inverted: the test fails (`pass 0, fail 1`) |

- With the product code restored, the three Python tests pass (`3 passed`, run `implementor-20261220123514-31987`), and the screen test passes.
- Dropped facts: none. Each lost base check has an equal fact on DR1 or on the D1 screen, and a test now asserts it.

## Checks

| Check | Result |
|---|---|
| ruff (`src tests tools`) | pass |
| mypy `tests/test_discovery_api.py` (the one changed Python file) | no issues |
| lint-imports | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `node tools/check_client.mjs` | pass, 1,955 keys |
| Recorder `--label S16-signoff` at `6ae04fc7` | run `implementor-20261220123600-32581`: exit 1 at the guard, `valid: true`, `source_unchanged: true`; PROTECTED_CHANGE 7, TEST_CHANGE 5, ASSERTION_CHANGE 24, no other diagnostic. Record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/6ae04fc7d86b-1797737763182599000-4f3ca935c42745c0bc78623e66278b5e.json` |
| Full serial managed pytest at `6ae04fc7` | run `implementor-20261220123613-33230`: 2 failed, 6,706 passed, 121 errors, 6,358 s. Each of the 121 errors and the `test_decisions_governed.py` failure is `psycopg.OperationalError: server closed the connection unexpectedly` (port 6543, 122 times). The `test_assistant.py` failure is a 503 from the restarted server in the same period. S16 changed none of these 8 files (`git diff --stat b1220cd7 HEAD` is empty for them). The rerun of the 8 files through the managed lock at the same head, run `implementor-20261220142233-46724`, gave 205 passed, 0 failed, 0 errors |
| Node stage at `6ae04fc7` | 416 passed, 0 failed, 0 cancelled, 2,334 s, peak resident memory 4.71 GB. Default checker budget 5,850,736 states, E90 711,949, S16-R1-C1 5,567, no broken rule |

## Lessons applied

- IMPLEM-001: the earlier reproductions are not changed by this step (no product change). The lost checks are proved by mutation.
- IMPLEM-003: the recorder and the guard ran through their own entry points.
- IMPLEM-007: the documented approval procedure (synthetic clone, three cases) ran for real.
- IMPLEM-014: no docs sentence changes; the test-diff review lists each changed line.
- IMPLEM-022: the expected values of the new tests are literals from the base test values.
