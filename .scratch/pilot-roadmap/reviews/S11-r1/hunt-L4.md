# S11 review round 1 — hunter L4 (contracts and drift)

Review head f8bd834 (product code 5781c1e95c98). Scope: `git diff 8ca1200..5781c1e -- src tests tools docs pyproject.toml implementation-roadmap`.
Probes: `OUT/scratch-L4/test_l4_probe.py`. I ran them through the managed wrapper from the tree cwd:
`PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p conftest -c pyproject.toml --rootdir . <OUT>/scratch-L4/test_l4_probe.py`
(runs review-20261130134334-48032 and review-20261130134605-51728, both code 0).

---

## S11-RK-L4-1 — `not_collected_run_failed` is not written when the run fails outside the runner (resume after interruption)

- Class: C5.1 registry-drift (an omission-reason emitter misses a failure path that the contract and the docs cover). Also C4.1 doc-drift (the docs state the broader rule).
- Severity: MINOR. The path is reachable but rare: a worker interruption, then an operator edit of the manifest, then a resume.
- Input: REAL. The path is an interrupted task resumed after the operator changes or removes the manifest file (the installed `input_changed` / `offline_input_unavailable` failures).
- Location: `src/smi_tasks/worker.py:386-391`. `close_selection` is called only after `runner.resume` returns a report with issues, or with status other than completed. Failures that the worker raises itself go straight to the generic handler at `src/smi_tasks/worker.py:481-483` (`_finish(..., outcome='failure')`) with no `close_selection`. Examples are `input_changed` at `worker.py:369`, the `OSError` from opening the manifest at `worker.py:366`, and `unsupported_task_route` at `worker.py:372`.
- Expected:
  - Contract AC7: "When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`."
  - Contract AC8 / S11-HG1: "A run that stops at a limit or fails writes its checkpoint with these omissions at the end of the run."
  - `docs/tasks.md:232`: "`not_collected_run_failed` (a ranked candidate after a run that failed)".
  - `docs/source-integrations.md:40`: "records one omission reason for each sample record that it does not collect".
- Actual: the task fails with `input_changed` after 2 of 6 ranked candidates were collected. The checkpoint and the task read list only the two `outside_query_scope` omissions. Ranked positions 8, 3, 4 and 7 have no omission. The run stays `running`.
- Reproduction (`test_probe_resume_failure_outside_runner_omissions`):
  1. Run the standard fixture with the policy and `max_records=100`.
  2. Interrupt after the second evidence commit, as in `tests/test_source_selection_tasks.py::test_r83`.
  3. Append a space to the task's manifest file, then call `run_one` again.

  Output:
  ```
  PROBE resume: outcome = failure failure = {'phase': 'collection', 'code': 'input_changed'}
  PROBE resume: checkpoint selection = {'ranked': [2, 1, 8, 3, 4, 7], 'omitted': [[5, 'outside_query_scope'], [6, 'outside_query_scope']], 'policy_digest': '886bad7d...'} run status = running
  PROBE resume: task read selection = {'status': 'recorded', ..., 'ranked_count': 6, 'omissions': [{'source_position': 5, 'reason': 'outside_query_scope'}, {'source_position': 6, 'reason': 'outside_query_scope'}]}
  ```
- Instances: every terminal failure that reaches `worker.py:481` after the first collect, with a pinned policy:
  - `input_changed` (probed);
  - `offline_input_unavailable` (manifest file removed: `OSError` at `worker.py:366`);
  - `unsupported_task_route` (`worker.py:372`);
  - any `EvidenceError` from the publication phases after a partial collection.

  The tests cover only the failures that the runner reports (R85, R86, R90).

## S11-RK-L4-2 — `src/smi_tasks/AGENTS.md` and the `_selection` docstring describe the removed derive-at-read omission logic

- Class: C4.1 doc-drift (AGENTS.md).
- Severity: MINOR.
- Input: REAL (text in the tree).
- Location:
  - `src/smi_tasks/AGENTS.md:36`: "The task read projects `selection` (...) and derives limit or failure omissions only for finished tasks."
  - `src/smi_tasks/store.py:450`, the docstring: "omissions behind a finished run are derived from its ending".
- Expected: S11-HG1 and contract AC8: "The task read takes every omission reason from the checkpoint." Gate fix 1 (`70329b6`) removed the derivation from `AcquisitionTasks._selection`. The removed lines were `remaining = saved['ranked'][saved['collected']:]` ... `omissions += [...]`.
- Actual: `src/smi_tasks/store.py:472-474` maps only `saved['omitted']` and derives nothing. The protected instruction file, which the owner must approve at sign-off, and the docstring still state the derivation. The effect shows in S11-RK-L4-1: a finished failed task whose checkpoint has no not-collected entries shows none. If the read derived the omissions, as AGENTS.md says, the read would show them.
- Reproduction: `git show 70329b6 -- src/smi_tasks/store.py` shows the derivation removed. The S11-RK-L4-1 probe output shows a finished `failure` task with ranked positions [8, 3, 4, 7] remaining and no derived omissions in the task read.
- Instances: these two only. The other 7 changed AGENTS.md files agree with the code.

## S11-RK-L4-3 — `docs/development.md` configuration reference omits `[sources]` and `offline.selection`

- Class: C4.1 / C4.2 doc-drift (AC13: "`docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples").
- Severity: MINOR.
- Input: REAL.
- Location: `docs/development.md:341`, the "TOML version 1" reference table: "| `offline` | Optional `manifest`, `version = "offline-fixture-v1"`, `limits`, `supplementation`. ...". The table has no `sources` row and no `offline.selection` row. The rows for `offline.limits`, `offline.supplementation`, `runtime`, `runtime.tick` and the others are present.
- Expected: the reference table lists the accepted keys. The code accepts `offline.selection` (`src/smi_review/configuration/settings.py:358`: `('manifest', 'version', 'limits', 'supplementation', 'selection')`) and the top-level `sources` (`settings.py:338`, `_registry` at `settings.py:91-99`).
- Actual: the change adds only a separate example and paragraph in the readiness section (`docs/development.md:245-265`). The section titled as the configuration reference still lists the pre-S11 key sets for `offline`, with no `sources` row.
- Reproduction: the reference table is `docs/development.md:328-348` (header `| Section | Accepted keys and defaults |`, 20 rows). `sed -n 329,348p docs/development.md | grep -n "selection\|sources"; echo rc=$?` prints only `rc=1` (no hit). `grep -n "^| \`offline\` " docs/development.md` prints line 341, quoted above.
- Instances: the `offline` row, and the missing `sources` and `offline.selection` rows.

## S11-RK-L4-4 — `docs/data-model.md` claims the S11 JSON reads never raise; the discovery-history context and coverage reads raise

- Class: C4.1 doc-drift.
- Severity: MINOR (the tamper input is SYNTHETIC).
- Input: SYNTHETIC (SQL tamper of a stored row).
- New evidence relative to KL1 / S11-HG3: KL1 records the code limit for `coverage`. This finding is about the doc line, which states the opposite and names KL1 nowhere. It adds a second store that KL1 does not name: `discovery_history.retrieval_context`.
- Location: `docs/data-model.md:1513`: "Reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception." The doc says this right after it lists `acquisition_tasks.scope`, `route_authority`, `discovery_history.retrieval_context`, `ingestion_runs.checkpoint.selection` and `source_observations.coverage.discovery`.
- Expected: the doc states the implemented behaviour and the known limit (CLAUDE.md: keep `docs/` aligned with the current implementation).
- Actual:
  - `DiscoveryHistory.read` (`src/smi_tasks/discovery/history.py:144`) reads `discovery_history` with the default psycopg JSON loader. `AcquisitionTasks.read` calls it (`src/smi_tasks/store.py:520`).
  - A 5,000-digit integer in `retrieval_context.selection_policy` makes the task read raise `ValueError`.
  - The `coverage` case is KL1.
- Reproduction (`test_probe_history_retrieval_context_huge_number`): complete one standard-fixture task, then run `UPDATE discovery_history SET retrieval_context = jsonb_set(retrieval_context, '{selection_policy}', '9'*5000)`, then call `tasks.read(task_id, HUMAN)`. Output:
  ```
  PROBE history: task read raised ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use
  ```
- Instances: `discovery_history.retrieval_context` (probed) and `source_observations.coverage` (KL1). I did not probe `keyword_schedule_configurations.route_authority`. The schedule owner reads it with the default loader.

## S11-RK-L4-5 — `task_configuration_changed` is a documented S11 outcome, but the failure-code registry does not have it; lineage shows `unclassified_failure`

- Class: C5.4 registry-drift (a stored task failure code does not round-trip through `TASK_FAILURE_CODES`).
- Severity: MINOR.
- Input: SYNTHETIC (SQL tamper of `scope.capability`, as in R35/R91). The same code is also reached by REAL legacy rows whose digest fails.
- PRE-EXISTING: at base 8ca1200, `task_configuration_changed` was already stored through the generic handler and was not in the set.
- New in S11:
  - a direct emitter, `OfflineTaskWorker._refuse_before_dispatch(..., 'task_configuration_changed')` at `src/smi_tasks/worker.py:279`;
  - contract rows R32, R35, R84 and R91, and `docs/tasks.md` ("A scope that a person edited fails the execution digest first, with `task_configuration_changed`"), which make it the specified outcome.
- Location:
  - `src/smi_tasks/lineage/__init__.py:19-27`: `TASK_FAILURE_CODES` has no `task_configuration_changed`.
  - `src/smi_tasks/lineage/__init__.py:112` maps a code outside the set to `unclassified_failure`.
  - `STORED_REASONS` in `src/smi_runtime/codes.py:119` is built from the same set.
- Expected:
  - `src/smi_tasks/AGENTS.md:34`: "`lineage.TASK_FAILURE_CODES` is the public set of installed task failure codes; add a new failure code there in the same change."
  - `docs/tasks.md:719` maps only "Arbitrary collector failure codes" to `unclassified_failure`. This code is a task-owner code, not a collector code.
- Actual: the task read shows `task_configuration_changed`. `TaskLineage.read` shows `unclassified_failure`.
- Reproduction (`test_probe_lineage_of_tampered_pin`): set `scope.capability.registry_version` to `"source-capabilities-v2"` on an admitted task, then call `run_one`. Output:
  ```
  PROBE pin: task read failure = {'phase': 'collection', 'code': 'task_configuration_changed'} selection = {'status': 'unreadable'}
  PROBE pin: lineage failure = {'phase': 'collection', 'code': 'unclassified_failure'}
  PROBE pin: task_configuration_changed in TASK_FAILURE_CODES = False
  ```
- Instances: `task_configuration_changed` only. `source_capability_changed` is registered. The other S11 codes are not task failure codes.

## S11-RK-L4-6 — the task method labels have four literal copies and no agreement test (R47 "one source")

- Class: C5.5 registry-drift (a second copy of a fact with no rows on which the copies must agree).
- Severity: MINOR (the values agree today).
- Input: REAL (code in the tree).
- Location:
  - `src/smi_ingestion/adapters/capabilities.py:189-193` (`TASK_METHODS`), the source that `OfflineRoute.capability()` reads;
  - `src/smi_ingestion/adapters/keyword_fixture.py:20` (`METHOD = 'literal-caption-subject-time-v1'`), written into each offline observation's `coverage.discovery.method`;
  - `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:203` (the inline literal `'brightdata-keyword-caption-time-v1'`), written into each live observation's coverage;
  - `src/smi_review/proposal_views.py:63,65`, where the HTML text repeats both labels.
- Expected: contract R47 / S11-HG5: "One source: the method value comes from one map in the registry module (`capabilities.TASK_METHODS`) ... a test compares all three manifest adapters". Catalog C5.5 says a second copy needs agreement rows.
- Actual: the R47 test (`tests/test_source_capabilities.py:277-291`) compares `capability()` with hard-coded literals and with `TASK_METHODS` only. No test ties `TASK_METHODS` to `keyword_fixture.METHOD` or to the live collector's coverage `method`. A change of either collector label leaves `capability()` and the stored coverage `method` in disagreement, and no test fails.
- Reproduction:
  - `git grep -n "brightdata-keyword-caption-time-v1\|literal-caption-subject-time-v1" -- src` gives `capabilities.py:191-192`, `keyword_fixture.py:20`, `tiktok_keyword/__init__.py:203` and `proposal_views.py:63,65`.
  - `git grep -n "TASK_METHODS\|keyword_fixture.METHOD" -- tests` gives only `tests/test_source_capabilities.py:291`.
- Instances: the 2 discovery labels (4 copies of each, counting the HTML). The `supplied-reference-fixture-v1` label has one copy.

---

## Probes with no finding (checked and agree)

- The registry entries in `capabilities.py:97-169` match the AC1 table, row by row: operations, namespace, fields, unavailable fields, metrics, P/C/M, limits, policy basis, integration and `acquires_task_records`. `supplement` is exact.
- The `docs/source-integrations.md` route table and the readiness facet table agree with the registry and with `configuration/sources.py`.
- The `docs/local-review.md` rules agree with `workspace.py` and `router.py` (`no_query`, `[a-z0-9-]{1,64}`, 404 `same-read`, 503 `configuration_required`, port 8765 from `[review].port`).
- `smi-review --config` exists (`server.py:120`).
- The code emitters and consumers agree:
  - `unknown_source_route`: `capabilities.py:204/235` emits it; `workspace.py:195` maps it to 404.
  - `invalid_selection_policy`: `selection.py:20`, `settings.py:89` and `contracts.py:59`.
  - `capability_registry_mismatch`: `settings.py:99`.
  - `source_capability_changed`: `lineage:17` and `worker.py:109,114,118`. It is in `TASK_FAILURE_CODES`.
  - `keyword_discovery_unavailable_supplied_reference_route`: `store.py:131,237,276` and `contracts.py:19`.
  - The three omission reasons are emitted by `selection.py`, `worker.py:390` and the collectors, and read by `store.py:472` (fallback `unrecognized`).
  - `REGISTRY_VERSIONS` is used by `store.py:456`. The worker compares `REGISTRY_VERSION` (same single value).
- The `docs/data-model.md` table and column names exist (`keyword_schedule_configurations.route_authority`, `discovery_history.retrieval_context`).
- R43 absence phrases under `docs/` and `src/**/AGENTS.md`: every hit is updated. `implementation-roadmap/traceability.md:40` still says "Future beyond installed fixture/source-order selection". The file is a planning reference outside the R43 grep scope, so I do not report it.
- The 8 changed AGENTS.md files each keep a `CLAUDE.md` symlink. Apart from S11-RK-L4-2, their S11 paragraphs agree with the code.
