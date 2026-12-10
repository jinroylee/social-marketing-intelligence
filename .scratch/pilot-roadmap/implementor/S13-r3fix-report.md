# S13 correction round 3 report (S13-r3fix)

Dispatch: S13-r3fix. Generation: 1a05a042635841a6b68b635b5f453d4c. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Start: `git status` clean, then `git merge --ff-only coord/pilot-roadmap` to `41e8364`. Branch `integration/pilot-roadmap`, not pushed.

Inputs:
- `reviews/S13-r3/accepted.md`. Round 3 corrects only C1. C2 and the round 2 MINOR findings are known issues and are not changed.
- The binding METHOD of `implementor/S13-stepback.md`: one display schema (`TASK_DISPLAY`) and one total render function under every T1 and `task_lineage` inspector site.
- `reviews/S13-r3/candidates.md`, `reviews/S13-constraints.md` (every line applied), `contracts/S13-contract.md`.
- The coordinator product decision: the ingestion run status, the run count names, the allowance enforcement, the discovery decision and reason and the supplementation reasons show through catalog keys with EN and KO text. The kind `data` is only for a leaf with an open value set.
- The active lessons (`harness/playbook/implementor.jsonl`) and the edge-case catalog of the control checkout, read only.

All database runs are managed runs (`dbtest_lock.sh --managed implementor`), one at a time. No managed run was stopped.

Two QUESTIONs came up in this round. The answers were owner approvals S13-Q3d and S13-Q3e (`answers/OWNER-2026-12-09-s12-signoff.md`), each for one existing-test line (see "Existing-test edits"). For S13-Q3e, option B (an entry in the protected `tools/registry_literal_exceptions.toml`) was not approved and was not made.

## Commits

| Commit | Kind | Content |
| --- | --- | --- |
| `ea26bae` | test | `test(S13): failing regression for R3-C1` (the validator regression) |
| `735baf4` | fix | the display schema `TASK_DISPLAY`, `taskDisplay`, `taskDisplayAt`, `taskDisplayAttributes`, the new maps and labels |
| `53cf12d` | test | the structural walk (Node), the schema-against-owner test and the static guard |
| `2447532` | fix | migration of every T1 and inspector site; `taskValue`, `taskText` and `taskCodeText` deleted; S13 test expectations |
| `45eab8d` | docs | `docs/local-review.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` |
| `f43f35c` | test | the approved S13-Q3d edit of `tests/test_tasks.py:917` |
| `0f46f25` | test | the real TR1–TR4 reads against `TASK_DISPLAY` and the literal `NOT_SHOWN`; one docs sentence |
| `aa2436e` | fix | the two regressions of the full run: `TASK_AVAILABILITY_TEXT` keys by `[UNAVAILABLE]` from `freshness.mjs`; a size check before the actor-kind `assert all(` of `tests/test_task_parity.py` |
| `2ba4b00` | test | the approved S13-Q3e edit of `tests/client/task-coverage.mjs:12`; one sentence in `src/smi_review/static/client/AGENTS.md` |

Final code head: `2ba4b00`.

## Regressions of the full run and their fixes

The one full serial run at `0f46f25` (see "Record") had 2 failures. Both came from this round:

1. `tests/test_task_callers.py::test_e46_every_item_assertions_of_the_s13_tests_follow_a_non_empty_check` flagged `tests/test_task_parity.py:447`, an `assert all(` over the actor kinds with no size check before it. Fix (own S13 file): `assert len(actors) == 6` on the line before.
2. `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module` flagged `catalogs.mjs:2106`, where the new map `TASK_AVAILABILITY_TEXT` spelled `unavailable` as a client literal. That string is also an API error code. Fix: `catalogs.mjs` imports `UNAVAILABLE` from `freshness.mjs`, the one client spelling outside `registry.mjs`, and keys the map by `[UNAVAILABLE]`, as `AVAILABILITY_TEXT` of `workspace.mjs` does. The import made `tests/client/task-coverage.mjs` fail with `ERR_MODULE_NOT_FOUND ... freshness.mjs`, because that script copied only `catalogs`, `i18n` and `registry` (managed run `implementor-20261210155818-76091`, 1 failed). The approved S13-Q3e edit makes it copy `api` and `freshness` too.

## Test commit and failing-then-passing output

1. **The R3-C1 regression** (`ea26bae`). `tests/client/tasks.test.mjs` `C12 class: the waiting fact, discovery outcome, recorded phases, run wait and authority origin render through the catalog in KO`, and the EN pin in `tests/test_task_parity.py::test_e53_e82_parity_of_the_retired_lineage_page` (`'Recorded phases: collecting,' not in report['text']`).
   - Before the fix: Node 1 fail (the KO waiting fact showed raw JSON). Managed run `implementor-20261210131641-44136`: 4 failed (the EN pin, `Recorded phases: collecting,`).
   - After the fix: Node pass; the parity file passes (`implementor-20261210133632-61952`, 18 passed).
2. **The structural tests** (`53cf12d`).
   - Node walk `every coded leaf of T1 and the inspector renders through the catalog in EN and KO (TASK_DISPLAY walk)`. Before the migration it failed at the first leaf (`list.state=failed (en)`: no `data-value`). After: pass.
   - `test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets` passed before the migration, because it checks the schema of `735baf4` against the owners (`implementor-20261210132243-48497`: 1 passed).
   - `test_r3_c1_no_task_render_site_bypasses_the_display_function` (the static guard) failed before the migration (`implementor-20261210132243-48497`: 1 failed, `taskDisplay` not in `tasks.mjs`). After `2447532`: pass.
3. **The real reads** (`0f46f25`). The E53 parity tests check that each key path of the real TR1 row, TR2 read, TR3 events and TR4 read is a schema leaf or in `NOT_SHOWN`. The lineage parity also finds no JSON text (`{"`) in the inspector. `test_r3_c1_no_key_is_both_declared_and_not_shown` finds no key in both places. A mutation check (a temporary test file, deleted) put one declared key per root into `NOT_SHOWN`, and the consistency test failed for each of the 4 roots (`implementor-20261210140246-77969`). The parity file: 19 passed (`implementor-20261210140211-77679`).

## The method

`catalogs.mjs` holds the schema and the function. A new module was not possible without one more existing-test edit: the existing `tests/client/decisions-http.mjs` loads a fixed list of client modules. This is a difference from the file plan of the step-back note. The catalog's one import is `UNAVAILABLE` from `freshness.mjs` (`aa2436e`).

- `TASK_DISPLAY` has the roots `list` (TR1 row), `task` (TR2), `event` (TR3 event) and `lineage` (TR4). The kinds are `data`, `count`, `flag`, `code` (one or more maps), `actor`, `record`, `list` and `counts`.
- `taskDisplay(kind, value)` is total. It returns `{text, codes, composite}`. Null shows `task.fact.none`; the unreadable value and a wrong JSON type show `task.value.unreadable`; a code outside its maps shows the `unknown` entry of the first map that has one, else `task.value.unknown`; a record shows its present declared fields as `task.field.*` label and value, joined by `; `; a nested composite is in parentheses.
- `taskDisplayAt(kind, value, path)` walks record fields. `taskDisplayAttributes(shown)` gives `data-value` (the codes, space-separated).
- An import-time check throws `unlabelled_task_field` when a record field below the roots has no `task.field.*` label. Each new map is in the import-time namespace check.
- Wire values and query values stay raw: the filter option `value` attributes and the list query are unchanged (the list reload compares `listQuery(query)` in place of the JSON text of the same filters).

### Schema leaves

186 leaves in all. 48 are code leaves (code, actor or counts), with 503 codes:

| Leaf | Kind | Codes |
| --- | --- | --- |
| `list.state`, `task.state` | code `TASK_STATE_TEXT` | 10 |
| `list.status`, `task.status` | code `TASK_STATUS_TEXT` | 7 |
| `list.outcome`, `task.outcome`, `task.discovery_history.outcome` | code `TASK_OUTCOME_TEXT` | 4 |
| `list.origin`, `task.origin`, `lineage.authority.origin` | code `TASK_ORIGIN_TEXT` | 3 |
| `task.initiator`, `task.proposal_approval.approver`, `task.execution.owner`, `lineage.authority.initiator`, `lineage.authority.approval.approver`, `lineage.attempts[].producer`, `lineage.attempts[].resumed_by[]` | actor `TASK_ACTOR_KIND_TEXT` | 2 |
| `task.scope.route`, `lineage.authority.route` | code `TASK_ROUTE_TEXT` | 3 |
| `task.scope.intent` | code `TASK_INTENT_TEXT` | 3 |
| `task.execution.state` | code `TASK_EXECUTION_TEXT` | 5 |
| `task.progress.phase` | code `TASK_PHASE_TEXT`, `TASK_STATUS_TEXT` | 16 |
| `task.historical_coverage.scope` | code `TASK_COVERAGE_SCOPE_TEXT` | 2 |
| `task.historical_coverage.market_coverage` | code `TASK_MARKET_COVERAGE_TEXT` | 1 |
| `task.failure.phase` | code `TASK_FAILURE_PHASE_TEXT` | 4 |
| `task.failure.code`, `task.waiting.code`, `event.code`, `lineage.attempts[].run.waiting.code` | code `TASK_CODE_TEXT` | 48 |
| `task.interpretation.status` | code `TASK_INTERPRETATION_STATUS_TEXT` | 4 |
| `task.discovery_history.decision` | code `TASK_DISCOVERY_DECISION_TEXT` | 2 |
| `task.discovery_history.reason` | code `TASK_DISCOVERY_REASON_TEXT` | 11 |
| `task.daily_allowance.enforcement` | code `TASK_ENFORCEMENT_TEXT` | 1 |
| `task.daily_allowance.counts`, `task.daily_allowance.occurrence_counts` | counts `TASK_DISPOSITION_TEXT` | 5 |
| `task.supplementation.state` | code `TASK_SUPPLEMENTATION_STATE_TEXT` | 4 |
| `task.supplementation.decision` | code `TASK_SUPPLEMENTATION_DECISION_TEXT` | 2 |
| `task.supplementation.reason` | code `TASK_SUPPLEMENTATION_REASON_TEXT`, `TASK_CODE_TEXT` | 66 |
| `event.phase`, `lineage.attempts[].phases[]` | code `TASK_PHASE_TEXT` | 12 |
| `lineage.stages.{queue,source,ingestion,publication,completion}` | code `TASK_STAGE_TEXT`, `TASK_OUTCOME_TEXT` | 14 |
| `lineage.attempts[].run.status` | code `TASK_RUN_STATUS_TEXT` | 4 |
| `lineage.attempts[].run.counts` | counts `TASK_OBSERVATION_STATUS_TEXT` | 4 |
| `lineage.publications[].availability` | code `TASK_AVAILABILITY_TEXT` | 3 |

The other 138 leaves are `data` (IDs, times, free text, the scope free-text keys, provider, adapter, format version, time zone, scope version), `count` or `flag`.

`NOT_SHOWN` (test literal in `tests/test_task_parity.py`) lists the wire keys that the screen uses only as an attribute, a link, a cursor or a condition, or does not use: TR1 `campaign_id`, `finished_at`; TR2 `task_id`, `campaign_id`, `attempts_truncated`, `publications_truncated`, `completion`, `head`; TR3 `sequence`, `status`, `outcome`, `attempt_id`, `execution_id`; TR4 `task_id`, `attempts[].run_id`, `attempts[].started_at`, `attempts[].finished_at`, `attempts_truncated`, `publications_truncated`, `support[].derivation_id`, `support[].run_id`, `support[].state`, `support_visible`, `support_truncated`, `costs_href`.

### Walk counts

The walk renders each code of each code leaf and one unknown code (`zz_unknown_code`), in EN and KO: (503 + 48) × 2 = 1102 renders over 48 code leaves. For each render it asserts that an element with the code in `data-value` shows the catalog text, and that no new word of the screen is the code (the catalog text itself is left out, because `Work resumed` holds the word `resumed`). It asserts that the roots equal the stub roots and that each leaf set is non-empty.

### Owner test

`test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets` compares:
- the record fields with `SCOPE_KEYS` (plus `discovery`, `schedule`, `reference_count`), `DISCOVERY_KEYS`, `SCHEDULE_KEYS`, `LIMIT_KEYS` (TR2 and TR4), `COVERAGE_KEYS` with `COVERAGE_STATEMENTS`, `HISTORY_KEYS`, `ALLOWANCE_KEYS` (plus `counts`, `occurrence_counts`), `INTERPRETATION_COUNTS`, `RUN_KEYS` (plus `sources`) and `AUTHORITY_SCOPE_KEYS`;
- each code leaf with its owner set: the Python constants, the `ast` literals of `DiscoveryHistory.decide` (11 reasons), the `schema.sql` CHECK of the discovery decision, the allowance literal `atomic_unique_new_posts`, `ScheduledPostAllowance.dispositions`, the run statuses `running`, `completed`, `partial`, `waiting`, the observation statuses `pending`, `applied`, `quarantined`, `skipped`, the availability set and the actor kinds of `progress.known_actor`. The 32 supplementation reasons (the owner literals and the dynamic configuration, cost and limit reasons) are a subset of the reason maps.

## Class check (step-back inventory, 16 sites)

| Site | Now |
| --- | --- |
| T1 `initiator` | actor: ID and `task.actorKind.*` |
| T1 `scope` | record with labels; `route`, `intent` through their maps; schedule and discovery sub-records |
| T1 `limits` | record with labels |
| T1 `proposal_approval` | record with labels; `approver` actor |
| T1 `coverage` | record with 19 labels; `scope` and `market_coverage` through their maps |
| T1 `failure` | `phase` and `code` through their maps |
| T1 `waiting` | `code` through `TASK_CODE_TEXT`, `resumable` flag, `retry_not_before` data |
| T1 `attempts` | list of records with labels |
| T1 discovery | `decision`, `reason`, `outcome` through their maps |
| T1 allowance | `enforcement` through its map; the count names through `TASK_DISPOSITION_TEXT` |
| Inspector `authority`, `limits` | records with labels; `origin` and `route` through their maps |
| Inspector `phases[]` | `TASK_PHASE_TEXT` |
| Inspector `run.status` | `TASK_RUN_STATUS_TEXT` |
| Inspector `run.waiting.code` | `TASK_CODE_TEXT` |
| Inspector run count names | `TASK_OBSERVATION_STATUS_TEXT` |
| Inspector `availability` | `TASK_AVAILABILITY_TEXT` |

Each coded leaf of these sites is in the walk. The static guard finds no `taskValue`, `taskText(`, `taskCodeText` or `JSON.stringify` in `tasks.mjs` or `renderLineage`, and no `show(` in `renderLineage`.

## Visible changes that follow from the method

- Object facts show labelled fields, not JSON.
- Actors show `id (kind)`. An owner kind outside `human` and `automation` shows `task.value.unknown` in the parentheses.
- Flags show `task.value.yes` / `task.value.no`.
- An unreadable value shows `task.value.unreadable` at every leaf. The timeline phase and code of an unreadable value showed the unknown phase and code text before. TR4 `phases` holds only strings (`current.py:79` maps any other value to `unknown`), so each TR4 phase entry outside the map shows `task.phase.unknown`, as the accepted instruction says.
- A T1 state outside the owner set shows `task.value.unknown` (before: `task.value.unreadable`).
- The `data-i18n` status element of the interpretation panel takes its key from `TASK_INTERPRETATION_STATUS_TEXT`.

## Existing-test edits

- S13-Q3d (owner approval, 2026-12-10): `tests/test_tasks.py:917` in `test_pending_collection_resumes_saved_operation_and_ambiguous_operation_never_reissues`. Old: `        assert 'resumable' in detail`. New: `        assert 'Resumable: Yes' in detail`. Commit `f43f35c`.
- S13-Q3e (owner approval, 2026-12-10, option A): `tests/client/task-coverage.mjs:12`. Old: `  for (const name of ['catalogs', 'i18n', 'registry']) {`. New: `  for (const name of ['api', 'catalogs', 'i18n', 'freshness', 'registry']) {`. Commit `2ba4b00`. Option B (an exception entry in the protected `tools/registry_literal_exceptions.toml`) was not approved and was not made.
- No other existing-test line changed. The S13-Q3, S13-Q3b and S13-Q3c edits are as they were.
- S13 test files edited (own files): `tests/client/tasks.test.mjs` (the lineage stub actor kinds are `automation`; the expectations read the catalog text) and `tests/test_task_parity.py` (including the size check of `aa2436e`).
- Docs: `src/smi_review/static/client/AGENTS.md` adds, after "`catalogs.mjs` imports no decision module, because the HTTP test scripts load it alone.", the sentence "Its one import is `UNAVAILABLE` from `freshness.mjs` (the key of `TASK_AVAILABILITY_TEXT`), so an HTTP test script that loads the catalog also copies `freshness.mjs` and `api.mjs`." (`2ba4b00`).

## Lessons and catalog

- IMPLEM-011: the step-back method, one total boundary and a structural test in place of site-by-site fixes.
- IMPLEM-017: each clause of AC11, E23, E24, E25 and E53 maps to an assertion (walk, owner test, guard, real-read parity).
- IMPLEM-019: the sibling sites of the class (all 16 inventory rows), not only the 7 that R3-C1 names.
- IMPLEM-021: one owner per value set; the maps are compared with the owner constants or literals.
- IMPLEM-022: literal expectations, and a non-empty check before each every-item check.
- IMPLEM-001: the reproductions were rerun (the one-time `KeyError`, below).
- IMPLEM-014: the docs are in the same commit set.
- Catalog rows C5.1, C5.2, C6.1 and C8.4.

## Record

- Recorder (`tools/check_record.py --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --label S13-r3fix`) at the final code head `2ba4b00`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2ba4b0059850-1796887904799333000-fd5f9af0554c42dea5c16fbcdb12a50d.json`. Exit 1 (CHECK_FAILED), `valid` true, `source_unchanged` true; the static gate stops first. The recorder needs a clean tree, so the three uncommitted report files were moved out of the tree for the run and moved back after it. Diagnostics:
  - 5 PROTECTED_CHANGE: the five AGENTS.md paths.
  - 29 TEST_CHANGE and 22 ASSERTION_CHANGE: the approved S13-Q3, S13-Q3b and S13-Q3c lines (as at `ab2c07e`: 29 and 21) and the one S13-Q3d line (base line 914). The S13-Q3e line is inside the `tests/client/task-coverage.mjs` hunk that the guard already reports (line 10, from the approved S13-Q3 edit). So the diagnostic list is line for line the same as the list of the earlier record at `0f46f25` (`.../0f46f259f72d-1796879023271933000-13cf529ea4524e699ce2f1b2dd8c41b6.json`).
- `uv run --locked python tools/check.py --static` at `2ba4b00` exits 1. It compares with the parent commit `aa2436e` and lists two lines: PROTECTED_CHANGE `src/smi_review/static/client/AGENTS.md` and TEST_CHANGE `tests/client/task-coverage.mjs:11` (the S13-Q3e line). The later stages, run by hand at `2ba4b00`, pass: ruff, mypy (13 changed files against the ticket base), import contracts (11 kept), docs freshness, client catalogs (827 keys in EN and KO, 453 references).
- Full suite: as the coordinator directed, there was one full serial managed run, at `0f46f25`, and no second one. Run `implementor-20261210140407-79418`: 2 failed, 6308 passed in 1:44:33. The 2 failures are the regressions above. The full-suite evidence for the final head is that run plus these focused managed reruns:
  - `implementor-20261210155034-45574` at `aa2436e`: `tests/test_h3_registries.py`, `tests/test_task_callers.py`, `tests/test_task_parity.py`. 395 passed.
  - `implementor-20261210155143-46796` at `aa2436e`: the client-scan modules `tests/test_h1_corrections.py`, `test_h1_guard.py`, `test_h1_round2.py`, `test_h1_round3.py`, `test_h1_round4.py`, `test_h1_round6.py`, `test_h5_check_speed.py`, `test_h5_static_tools.py`. 1030 passed.
  - `implementor-20261210160256-82731` at `2ba4b00`: `tests/test_automated_interpretation.py`, `test_h3_registries.py`, `test_h3_docs_freshness.py`, `test_task_callers.py`, `test_task_parity.py`, `test_tasks.py` and the eight client-scan modules. 1854 passed.
  - `implementor-20261210161148-17388` at `2ba4b00`: every other Python test module that loads client modules or the task page: `tests/test_client_foundation.py`, `test_decisions_docs.py`, `test_decisions_parity.py`, `test_decisions_revocation_http.py`, `test_graph_pages.py`, `test_workspace_http.py`, `test_workspace_inspector.py`, `test_campaign_coverage.py`, `test_cost_admission.py`, `test_discovery_history.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_supplementation.py`, `test_task_lineage.py`, `test_task_retirement.py`. 665 passed.
- Node at `2ba4b00` (`node --test` over the sorted `tests/client/*.test.mjs`, as `tools/check.py` runs it): 137 tests, 137 pass, 0 fail, 0 cancelled (walk: 48 code leaves, 1102 renders). `node tools/check_client.mjs` passed.

## Known limits

- C2 and the round 2 MINOR findings are known issues and are not changed.
- Managed run `implementor-20261210133531-61377` (the parity file) once gave `KeyError: 'stages'` at the TR4 HTTP read (`client.get(.../lineage)`) in three lineage parity cases. This round does not change that read. Five reruns in three managed runs passed (`implementor-20261210133617-61782`, `implementor-20261210133632-61952`, and `implementor-20261210133702-62169` with three runs).
- The walk uses stub reads. The real producers are covered by the EN parity tests (no JSON text, coverage statements through the catalog, the real-read key check); `tests/client/tasks-http.mjs` has no locale option, so there is no KO real-producer run.
- The walk checks the new words of each render against the base screen; the step-back plan's check of the whole document against the union of all code sets was not used, because common words of the EN text (for example `available`, `pending`) are also codes.
