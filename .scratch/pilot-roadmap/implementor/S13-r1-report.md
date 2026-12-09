# S13 implementation report, round 1 (S13-r1)

Dispatch: S13-implement. Generation: 1a05a042635841a6b68b635b5f453d4c. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Branch: `integration/pilot-roadmap` (not pushed).

The goal of S13: a marketer can follow one acquisition task from queue acceptance through retrieval, publication and completion, on a bounded source-free surface (TR1–TR4 and the task screen T1), and the legacy English task pages are retired with their facts kept.

## Commits

| Commit | Kind | Content |
| --- | --- | --- |
| `4d36252` | chore(scratch) | contract: E10 names `EvidenceStore.start_run`; TR2 `workspace_id` fact (S13-G27) |
| `fadd0d8` | chore(scratch) | contract: AC12 parity keys of TR2, TR4 and the task cost page |
| `0e8d2e3` | test (failing) | AC1–AC4 owner tests: events, task list page, status |
| `3e5fe1e` | feat | `task_progress_events`, `progress.py`, `status.py`, worker and admission event writes, `AcquisitionTasks.page/status/events` |
| `4bdfa16` | test (failing) | TR1–TR4 over HTTP, TR4 support bounds, reply budget |
| `9a048ca` | feat | `smi_review/task_reads.py`, `TaskLineage.current` (`lineage/current.py`), routes in `ReviewApp` |
| `0fc95f0` | test | recovery, reconnect, waiting, partial and no-update rows (E35–E44) |
| `e8dc858` | test (failing) | Node tests of T1 and the inspector kind |
| `8db96b7` | feat | `tasks.mjs` (T1), `task.*` catalogs, `task_lineage` inspector kind, `entry.mjs`, bundled asset |
| `f063bed` | test | E53/E82 parity of the three retired pages, before the retirement |
| `a7cf098` | test (failing) | retirement rows (E51, E52, E61, E66, cost page) and the approved migration of the existing tests (S13-Q3) |
| `afb7d14` | feat | AC12 retirement: T1 shell routes, lineage page 404, task cost page parity, T1 status/outcome facts, inspector publication link rule |
| `5ebae21` | test | E29 caller literals, E62, E76 |
| `e053671` | refactor | names that keep `task.status`/`task.events` out of `src` (E62) |
| `dd94362` | fix | typed completed-state lookup; narrow `except` in a new test; keep the TR2 status assertion in `task-coverage.mjs` |
| `1bb4852` | fix | mypy annotations in TR1, TR2, TR4 |
| `da3e892` | docs | AC14 docs, five AGENTS.md files, `tests/test_task_docs.py` (E54–E58) |
| `814ba3e` | test | E46 guard |
| `cff0f8a` | fix | T1 reads the `unavailable` reason from `registry.mjs` (H3 registry scan) |
| `69a72f9` | test | C3.12 query row |
| `a9d4987` | test (failing) | E53 parity of the coverage `scope` and `market_coverage` statements; E20 tamper row |
| `96990af` | fix | parity gaps of the retired task page: TR2 coverage statements; T1 "Selective supplementation" title |
| `b79cdb9` | docs | the data model covers 93 installed tables |
| `65076e8` | test | S13-Q3b approved edits of five existing tests |
| `1e76572` | test | E21 data-model phrase counts 93 installed tables (coordinator note in the sign-off file; for owner sign-off) |
| (head) | chore(scratch) | this report and the summary |

### Files

- Product: `src/smi_tasks/progress.py` (new), `src/smi_tasks/status.py` (new), `src/smi_tasks/schema.sql`, `src/smi_tasks/store.py`, `src/smi_tasks/worker.py`, `src/smi_tasks/runnable.py`, `src/smi_tasks/lineage/__init__.py`, `src/smi_tasks/lineage/current.py` (new), `src/smi_review/task_reads.py` (new), `src/smi_review/app.py`, `src/smi_review/views.py`, `src/smi_review/cost_views.py`, `src/smi_review/task_views.py` (legacy list and detail removed; the submit form stays), `src/smi_review/lineage_views.py` (deleted), `src/smi_review/http.py`, `src/smi_review/static/client/{tasks.mjs (new), catalogs.mjs, workspace.mjs, entry.mjs}`.
- Docs: `docs/tasks.md`, `docs/data-model.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/user-guide.md`; AGENTS.md of `src/smi_tasks`, `src/smi_tasks/lineage`, `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client` (CLAUDE.md symlinks unchanged).
- New tests: `tests/task_events_support.py`, `tests/task_page_support.py`, `tests/test_task_events.py`, `tests/test_task_status.py`, `tests/test_task_reads_http.py`, `tests/test_task_lineage_support.py`, `tests/test_task_reply_budget.py`, `tests/test_task_recovery.py`, `tests/test_task_parity.py`, `tests/test_task_retirement.py`, `tests/test_task_callers.py`, `tests/test_task_docs.py`, `tests/client/tasks.test.mjs`, `tests/client/tasks-http.mjs`.
- Existing tests edited: the 12 files of the contract Risk flags (S13-Q3) and the five edits of S13-Q3b (in `tests/test_tasks.py`, `tests/test_keyword_discovery.py`, `tests/test_supplementation.py`, `tests/test_graph_pages.py`, `tests/test_decisions_commands.py`), see below.

## Per-AC evidence

| AC | Tests |
| --- | --- |
| AC1 events | `test_task_events.py`: `test_e09_*` (6 tests: one event per committed entry, discovery skip, assistant, refusal, schedule, campaign discovery, rollback), `test_e59_*`, `test_e31_*`, `test_e68_*`, `test_e69_*`, `test_e70_*`, `test_e32_*` (2), `test_e60_*`, `test_e06_e07_e08_*`; `test_task_recovery.py` E35–E44 |
| AC2 event read | `test_task_events.py`: `test_e06_e07_e08_*`, `test_e15_*` (2), `test_e22_*`, `test_e63_*`, `test_ac2_*` (3); `test_task_reads_http.py`: `test_e13_*`, `test_e14_*`; `test_task_reply_budget.py`: `test_c2_7_tr3_route_limit_property` (Hypothesis) |
| AC3 task list | `test_task_status.py`: `test_e01_e02_*`, `test_e03_*`, `test_e04_e64_*`, `test_e64_*`, `test_e16_e65_*`, `test_e16_*`, `test_e33_e34_*`; `test_task_reply_budget.py`: `test_c2_4_tr1_owner_limit_property` (Hypothesis) |
| AC4 status | `test_task_status.py`: `test_ac4_*` (2), `test_e38_*`, `test_e72_*`, `test_e67_*`, `test_e27_e84_*`, `test_e19_*`, `test_e21_*`, `test_e20_*` (count and statement tampers), `test_e71_*` (3), `test_e81_*`, `test_e26_*`, `test_e28_*`; `test_task_reply_budget.py`: `test_c3_7_*` (Hypothesis over `edge_cases.hostile.TAMPER_VALUES`) |
| AC5 HTTP reads | `test_task_reads_http.py`: `test_ac5_*`, `test_e05_*`, `test_e05_e16_e65_*` (13 params), `test_e16_e28_*`, `test_e34_*`, `test_e17_*` (2), `test_e18_*`, `test_e10_*`, `test_e83_*`, `test_e12_*`, `test_c3_12_*` (11 params); `test_task_reply_budget.py`: `test_e83_*` (2), `test_c2_10_*` |
| AC6 TR4 | `test_task_reads_http.py`: `test_e73_e78_*`, `test_e41_e48_*`, `test_e74_*` (2), `test_ac6_*`; `test_task_lineage_support.py`: `test_e11_*`, `test_e77_*`, `test_e75_*`, `test_e76_*` |
| AC7 sanitized values | `test_task_status.py`: `test_e19_*`, `test_e20_*`, `test_e72_*`; `test_task_reads_http.py`: `test_e30_e45_*` |
| AC8 no write on read | `table_rows` before/after in `test_ac2_the_read_writes_no_row`, `test_e30_e45_*`, `test_e05_e16_e65_*`, `test_c3_12_*`, `test_e51_*`, `test_e52_e66_*`, `test_e76_*` |
| AC9/AC10 state and recovery | `test_task_recovery.py`: `test_e35_*`, `test_e36_*`, `test_e37_*`, `test_e39_*`, `test_e40_*`, `test_e42_*`, `test_e43_*`, `test_e44_g1_*`; `test_task_status.py`: `test_e81_*`; `test_task_callers.py`: `test_e46_*` |
| AC11 T1 | `tests/client/tasks.test.mjs` (17 tests, E23–E25, E47, E49, E50, E79, E80, not found, panels, list paging, locale, close, no storage); `test_task_parity.py`: `test_e24_*`, `test_e66_*`; `test_task_retirement.py`: `test_e52_e66_*`, `test_e61_*` |
| AC12 retirement | `test_task_parity.py`: `test_e53_parity_of_the_retired_task_list` (4 kinds), `test_e53_e82_parity_of_the_retired_task_page` (4, with the coverage statements on T1), `test_e53_e82_parity_of_the_retired_lineage_page` (4); `test_task_retirement.py`: `test_e51_*` (3), `test_e52_e66_*`, `test_e61_*`, `test_ac12_*` (2); the 12 migrated existing test files and the three S13-Q3b route-call edits |
| AC13 callers | `test_task_callers.py`: `test_e29_task_owner_reads_inbox_cli_and_runnable_equal_the_literal_values`, `test_e29_s12_r14_*`, `test_e62_*`. The E29 literals also pass at the ticket base `4499aa6` (run in a temporary worktree of the base with the two test files copied in: 2 passed), so the callers give the same result as before S13. |
| AC14 docs | `test_task_docs.py`: `test_e54_*`, `test_e55_*`, `test_e56_e57_*`, `test_e58_*`; `tools/check_docs.py` passes |

Rows: all 84 rows E01–E84 have at least one named test (checked by `grep` over the S13 test files). Each AC has tests: 14 of 14.

## Lessons and catalog items applied

- IMPLEM-020 (owner read caps, one byte budget): every growing list of TR2/TR4 is a `CappedList` with count and truncated keys; worst inputs E10, E11, E12 and E83 at the largest admitted scope (`test_c2_10_*`), and a row with more rows than each cap (E04 130 tasks, E06 1,250 events, E75 10,001 items, E64 exactly full last page).
- IMPLEM-011 (one total boundary): one tolerant projection layer (`status.py` `_scope`/`_limits`/`_coverage`/`_waiting`, `progress.known_actor`, `progress.failure_code`) that every read passes; E19–E21, E71, E72 tamper every stored field kind; the client has one `taskValue` for every value.
- IMPLEM-001 (rerun every consumer on a new shape): the new unreadable value and the moved keys are read by TR1–TR4, T1 and the inspector; E29 reruns every existing caller with literal values, also at the base.
- C2.10 (response size): see IMPLEM-020; `test_c2_10_admitted_scope_text_at_its_largest_fits_tr2` (Hypothesis).
- C3.12 (unstorable text): the S13 reads store no text; `test_c3_12_*` sends U+0000 and a lone surrogate in each query key and path ID and gets 400 with no owner call and no row change.
- C5.1 (registry drift): `test_e24_the_client_maps_equal_the_owner_lists` (Python owner lists equal the Node maps, EN and KO text for each key), `test_e26_*` and `test_e28_new_owner_codes_are_registered`; `check_client.mjs` passes.
- Hypothesis: `tests/test_task_reply_budget.py` uses `edge_cases.composition.around_bound()` and `edge_cases.hostile.TAMPER_VALUES` under the `smi-check` profile; no health check or deadline setting is changed.

## Existing tests changed (S13-Q3)

S13-Q3 covers the 12 files that the contract Risk flags list. S13-Q3b (owner approval of 2026-12-09, `answers/OWNER-2026-12-09-s12-signoff.md` line 5) covers five more edits that the first full run found, and the 12 `ASSERTION_CHANGE` lines below. One more edit, `tests/test_graph_pages.py:1265` (`'all 92 installed tables'` → `'all 93 installed tables'`, the same table-count fact as the C6 edit), was found by full run 2; the coordinator allowed it and lists it in the S13 sign-off pack for the owner to approve or reject (the last line of the sign-off file). `tests/test_source_capabilities.py` is not changed: `task_views.py` stays (it keeps the submit form). The other files of the "no change" list are not changed.

The rule applied: only the route call changes. A retired page call becomes one of these calls of the same kind:

- `task_page(url, '/tasks/{id}')` (new `tests/task_page_support.py`): an HTTP read of TR2 (its status and headers) and the real bundled T1 client over loopback HTTP, returned as escaped markup of the rendered elements. With `?lineage={id}&synthetic=true` it reads TR4 and opens the shared inspector (the retired `/tasks/{id}/lineage?include_synthetic=yes`).
- `request(url, path='/tasks/{id}/costs')` for the cost facts that the retired pages showed (now on the task cost page, AC12).
- `ReviewApp(...).handle('GET', '/api/v1/tasks/{id}')` where the base made an in-process `handle` call.

The guard reports these diagnostics against the base at the head: 29 `TEST_CHANGE` and 16 `ASSERTION_CHANGE` in these files, and 5 `PROTECTED_CHANGE` (the five AGENTS.md files that the Risk flags name). No other rule (for example `BROAD_EXCEPT_ADDED`) is reported. The first 12 `ASSERTION_CHANGE` lines are each a route call inside an `assert` statement or a moved assertion. Each moved assertion keeps its fact and its strength:

| Line (head) | Change | Reason |
| --- | --- | --- |
| `tests/test_tasks.py:206` | `'Origin: &quot;campaign&quot;'` → `'Origin: campaign'` | T1 shows the origin fact as text, not as a JSON string; same fact, same `in` check on the rendered page |
| `tests/test_task_concurrency.py:247` | `'Execution' in body` → `'"execution"' in body` | the in-process call now reads TR2 JSON; the execution key is the same fact |
| `tests/test_task_concurrency.py:249` | `'offline-task-worker' in body` moves to a second in-process call of TR4 | S13-G11: TR2 `execution.owner` is null for a recoverable task without a live session; the stored worker identity is the TR4 attempt producer |
| `tests/test_task_lineage.py:168` | `assert path in request(...)` → `assert 'data-open-lineage' in task_page(...)` | the task page link to the lineage page is now the T1 lineage control |
| `tests/test_task_lineage.py:182–183` (loop split) | the cost facts (`oid`, amounts, method versions, control texts) move to the task cost page; the lineage facts stay on the lineage screen; the three "not in" checks run on both | AC12 puts the operation details on `GET /tasks/{id}/costs` |
| `tests/test_task_lineage.py:195` | forged `actor_id` query: `== 422` → TR4 `== 400` | the API refuses a forged key with 400 `invalid_request`; the forged key is kept |
| `tests/test_task_lineage.py:330` | route call inside the assertion loop | route call only |
| `tests/test_task_lineage.py:406` | `assert request(...)[0] == 404` → `assert task_page(...)[0] == 404` | route call only (TR4 of another workspace is 404) |
| `tests/test_task_lineage.py:432` | the "no link to the withdrawn publication" check reads the inspector region | the retired lineage page linked only a currently available publication; the inspector now has the same rule (fixed in `afb7d14`); T1 keeps the publication links of the retired task page, as that page had them |
| `tests/test_campaign_coverage.py:270`, `tests/test_schedules.py:134` | route call inside the assertion | route call only |
| `tests/test_graph_pages.py:1833` (S13-Q3b) | table count 92 → 93 | S13 installs `task_progress_events` |
| `tests/test_graph_pages.py:1265` (coordinator note, owner sign-off pending) | doc phrase `all 92 installed tables` → `all 93 installed tables` | the same fact; the `all 86` absence check stays |
| `tests/test_decisions_commands.py:406–407` (S13-Q3b; guard names 404–405) | route count and set grow by `S13_ROUTES` (TR1–TR4) | TR1–TR4 are API routes (AC5); the S12 assertions stay |
| `tests/client/task-coverage.mjs:19` | the `fetch` of the retired HTML page becomes the TR2 fetch (its `assert.equal(response.status, 200)` stays) and the T1 markup from `tasks-http.mjs` | route call only |

S13-Q3b route-call edits (no assertion changes): `tests/test_tasks.py:550` (`test_local_supplied_proposal_requires_exact_review_and_reopens_approval_after_restart`, with a local import alias `open_task` because the local name `task_page` shadows the helper), `tests/test_keyword_discovery.py:115` and `tests/test_supplementation.py:138` (each with a module import of `task_page`). Two parity gaps closed in product code before these edits: TR2 `historical_coverage` keeps `scope` and `market_coverage` as closed values, and the T1 supplementation title is "Selective supplementation".

The exact edit lines (`git diff -U0 4499aa6 1e76572 --` the 16 changed existing test files):

```diff
diff --git a/tests/client/task-coverage.mjs b/tests/client/task-coverage.mjs
index da63434..0f07698 100644
--- a/tests/client/task-coverage.mjs
+++ b/tests/client/task-coverage.mjs
@@ -5 +5,2 @@ import path from 'node:path';
-import {pathToFileURL} from 'node:url';
+import {fileURLToPath, pathToFileURL} from 'node:url';
+import {execFileSync} from 'node:child_process';
@@ -18 +19 @@ try {
-  const response = await fetch(`${origin}/tasks/${taskId}`);
+  const response = await fetch(`${origin}/api/v1/tasks/${taskId}`);
@@ -20 +21,5 @@ try {
-  const root = documentFromHtml(await response.text());
+  // S13: the task screen T1 renders the task page; tasks-http.mjs runs it over the same server and reports its elements.
+  const output = execFileSync(process.execPath, [fileURLToPath(new URL('./tasks-http.mjs', import.meta.url)), origin, `/tasks/${taskId}`], {encoding: 'utf8', input: ''});
+  const report = JSON.parse(output.trim().split('\n').at(-1).replace(/^REPORT /, ''));
+  const escape = text => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
+  const root = documentFromHtml(report.elements.map(node => `<${node.tag}${Object.entries(node.attrs).map(([name, value]) => ` ${name}="${escape(value)}"`).join('')}>${escape(node.own)}</${node.tag}>`).join(''));
diff --git a/tests/test_automated_interpretation.py b/tests/test_automated_interpretation.py
index 588b949..98b816f 100644
--- a/tests/test_automated_interpretation.py
+++ b/tests/test_automated_interpretation.py
@@ -21 +20,0 @@ from test_campaigns import BRIEF
-from test_client_foundation import exchange
@@ -519,0 +519 @@ def test_task_http_coverage_contains_labels_and_counts_without_recovery_ids(stac
+    from task_page_support import task_page
@@ -523 +523 @@ def test_task_http_coverage_contains_labels_and_counts_without_recovery_ids(stac
-        status, _, body = exchange(url, path=f'/tasks/{result["task_id"]}')
+        status, _, body = task_page(url, f'/tasks/{result["task_id"]}')
@@ -529 +529 @@ def test_task_http_coverage_contains_labels_and_counts_without_recovery_ids(stac
-    text = body.decode()
+    text = body
diff --git a/tests/test_campaign_coverage.py b/tests/test_campaign_coverage.py
index 75226c6..ea4f867 100644
--- a/tests/test_campaign_coverage.py
+++ b/tests/test_campaign_coverage.py
@@ -51 +51 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-    from test_review import request
+    from task_page_support import task_page as open_task
@@ -75 +75 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-        task_page = request(http.url, path='/tasks/' + tasks[0]['task_id'])[2]
+        task_page = open_task(http.url, '/tasks/' + tasks[0]['task_id'])[2]
@@ -265 +265 @@ def test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist(stack
-    from test_review import request
+    from task_page_support import task_page
@@ -270 +270 @@ def test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist(stack
-        assert 'cost_allowance_exhausted' in request(http.url, path='/tasks/' + task_id)[2]
+        assert 'cost_allowance_exhausted' in task_page(http.url, '/tasks/' + task_id)[2]
diff --git a/tests/test_cost_admission.py b/tests/test_cost_admission.py
index 57c8d0d..36de908 100644
--- a/tests/test_cost_admission.py
+++ b/tests/test_cost_admission.py
@@ -137,0 +138 @@ def test_campaign_and_approved_assistant_workers_share_guard_and_http_reason(sta
+    from task_page_support import task_page
@@ -171 +172 @@ def test_campaign_and_approved_assistant_workers_share_guard_and_http_reason(sta
-        status, _, page = request(url, path=f'/tasks/{assistant_id}')
+        status, _, page = task_page(url, f'/tasks/{assistant_id}')
diff --git a/tests/test_cost_reconciliation.py b/tests/test_cost_reconciliation.py
index c775e32..61f6c2b 100644
--- a/tests/test_cost_reconciliation.py
+++ b/tests/test_cost_reconciliation.py
@@ -226 +226 @@ def test_confirmed_uncharged_failure_releases_exact_bound_but_cannot_restart_sam
-        for path in (f'/costs/{oid}', f'/tasks/{task_id}'):
+        for path in (f'/costs/{oid}', f'/tasks/{task_id}/costs'):
diff --git a/tests/test_decisions_commands.py b/tests/test_decisions_commands.py
index d68f425..024a305 100644
--- a/tests/test_decisions_commands.py
+++ b/tests/test_decisions_commands.py
@@ -394,0 +395,2 @@ S10_ROUTES = {('GET', '/bootstrap'), ('GET', '/campaigns'), ('GET', '/source-cap
+S13_ROUTES = {('GET', '/tasks'), ('GET', '/tasks/(?P<task_id>[^/]+)'), ('GET', '/tasks/(?P<task_id>[^/]+)/events'),
+              ('GET', '/tasks/(?P<task_id>[^/]+)/lineage')}
@@ -404,2 +406,2 @@ def test_e64_s12_routes_are_r1_to_r19_and_no_tool_route(stack, tmp_path):
-    assert len(routes) == len(set(routes)) == len(S10_ROUTES) + 19
-    assert set(routes) == S10_ROUTES | S12_ROUTES | GOVERNED_ROUTES
+    assert len(routes) == len(set(routes)) == len(S10_ROUTES) + 19 + len(S13_ROUTES)
+    assert set(routes) == S10_ROUTES | S12_ROUTES | GOVERNED_ROUTES | S13_ROUTES
diff --git a/tests/test_discovery_history.py b/tests/test_discovery_history.py
index e4e6f71..2fa8669 100644
--- a/tests/test_discovery_history.py
+++ b/tests/test_discovery_history.py
@@ -87 +87,2 @@ def test_http_shows_zero_request_avoidance_and_separate_prior_publication_after_
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -93 +94 @@ def test_http_shows_zero_request_avoidance_and_separate_prior_publication_after_
-        status, _, page = request(url, path='/tasks/' + second['task_id'])
+        status, _, page = task_page(url, '/tasks/' + second['task_id'])
diff --git a/tests/test_graph_pages.py b/tests/test_graph_pages.py
index 4723779..cb5e526 100644
--- a/tests/test_graph_pages.py
+++ b/tests/test_graph_pages.py
@@ -1265 +1265 @@ def test_e21_absence_phrases_are_replaced():
-    assert 'all 86 installed tables' not in model and 'all 92 installed tables' in model
+    assert 'all 86 installed tables' not in model and 'all 93 installed tables' in model
@@ -1833 +1833 @@ def test_c6_data_model_count_and_dictionary_match_installed_tables():
-    assert len(installed) == 92 and {'knowledge_query_pages', 'runtime_instances', 'runtime_component_states',
+    assert len(installed) == 93 and {'knowledge_query_pages', 'runtime_instances', 'runtime_component_states',
diff --git a/tests/test_keyword_discovery.py b/tests/test_keyword_discovery.py
index 46158fa..b8aa119 100644
--- a/tests/test_keyword_discovery.py
+++ b/tests/test_keyword_discovery.py
@@ -9,0 +10 @@ from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
+from task_page_support import task_page
@@ -114 +115 @@ def test_http_reviews_explicit_query_window_before_approval_then_reopens_publish
-        detail = request(url, path=task_path)[2]
+        detail = task_page(url, task_path)[2]
diff --git a/tests/test_live_discovery.py b/tests/test_live_discovery.py
index 2a40a4f..5e85510 100644
--- a/tests/test_live_discovery.py
+++ b/tests/test_live_discovery.py
@@ -222,0 +223 @@ def test_http_reviews_live_contract_without_synthetic_or_readiness_claims_and_pr
+    from task_page_support import task_page
@@ -245 +246 @@ def test_http_reviews_live_contract_without_synthetic_or_readiness_claims_and_pr
-        page = request(url, path='/tasks/' + task_id)[2]
+        page = task_page(url, '/tasks/' + task_id)[2]
@@ -422 +423,2 @@ def test_review_restart_reopens_existing_offline_receipt_after_manifest_disappea
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -429 +431 @@ def test_review_restart_reopens_existing_offline_receipt_after_manifest_disappea
-        status, _, page = request(url, path='/tasks/' + completed['task_id'])
+        status, _, page = task_page(url, '/tasks/' + completed['task_id'])
diff --git a/tests/test_schedule_allowance.py b/tests/test_schedule_allowance.py
index 74a0b01..3c512be 100644
--- a/tests/test_schedule_allowance.py
+++ b/tests/test_schedule_allowance.py
@@ -38,0 +39 @@ def test_http_schedule_and_task_expose_current_allowance_and_legitimate_fewer_re
+    from task_page_support import task_page
@@ -46 +47 @@ def test_http_schedule_and_task_expose_current_allowance_and_legitimate_fewer_re
-            status, _, page = request(url, path=path)
+            status, _, page = request(url, path=path) if path == '/schedules' else task_page(url, path)
diff --git a/tests/test_schedules.py b/tests/test_schedules.py
index e879bf7..9dab09a 100644
--- a/tests/test_schedules.py
+++ b/tests/test_schedules.py
@@ -106,0 +107 @@ def test_http_operator_configures_offline_schedule_then_acknowledges_tasks_witho
+    from task_page_support import task_page
@@ -134 +135 @@ def test_http_operator_configures_offline_schedule_then_acknowledges_tasks_witho
-        assert 'schedule-offline-v1' in request(url, path=f'/tasks/{task["task_id"]}')[2]
+        assert 'schedule-offline-v1' in task_page(url, f'/tasks/{task["task_id"]}')[2]
diff --git a/tests/test_supplementation.py b/tests/test_supplementation.py
index 17a06f5..f94932a 100644
--- a/tests/test_supplementation.py
+++ b/tests/test_supplementation.py
@@ -11,0 +12 @@ from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
+from task_page_support import task_page
@@ -137 +138 @@ def test_http_human_approves_exact_profile_target_and_reads_actual_support(stack
-        page = request(url, path=task_path)[2]
+        page = task_page(url, task_path)[2]
diff --git a/tests/test_task_concurrency.py b/tests/test_task_concurrency.py
index ab9a3fe..7309f07 100644
--- a/tests/test_task_concurrency.py
+++ b/tests/test_task_concurrency.py
@@ -244 +244 @@ def test_local_task_detail_displays_recoverable_execution_state(stack, tmp_path)
-    response = ReviewApp(tasks.db).handle('GET', f'/tasks/{task_id}')
+    response = ReviewApp(tasks.db).handle('GET', f'/api/v1/tasks/{task_id}')
@@ -247 +247 @@ def test_local_task_detail_displays_recoverable_execution_state(stack, tmp_path)
-    assert 'Execution' in body
+    assert '"execution"' in body
@@ -249 +249,4 @@ def test_local_task_detail_displays_recoverable_execution_state(stack, tmp_path)
-    assert 'offline-task-worker' in body
+    # S13-G11: TR2 names no owner of a recoverable task; the stored worker identity is the TR4 attempt producer.
+    lineage = ReviewApp(tasks.db).handle('GET', f'/api/v1/tasks/{task_id}/lineage?synthetic=true')
+    assert lineage.status == 200
+    assert 'offline-task-worker' in lineage.body.decode()
diff --git a/tests/test_task_lineage.py b/tests/test_task_lineage.py
index 6a66867..fbe32e6 100644
--- a/tests/test_task_lineage.py
+++ b/tests/test_task_lineage.py
@@ -127,0 +128 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
+    from task_page_support import task_page
@@ -166 +167 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-    path = f'/tasks/{task_id}/lineage'
+    path = f'/tasks/{task_id}?lineage={task_id}'
@@ -168,2 +169,2 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-        assert path in request(url, path=f'/tasks/{task_id}')[2]
-        status, _, hidden = request(url, path=path)
+        assert 'data-open-lineage' in task_page(url, f'/tasks/{task_id}')[2]
+        status, _, hidden = task_page(url, path)
@@ -172 +173,3 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-        status, _, page = request(url, path=path + '?include_synthetic=yes')
+        status, _, page = task_page(url, path + '&synthetic=true')
+        assert status == 200
+        status, _, cost_page = request(url, path=f'/tasks/{task_id}/costs')
@@ -176,3 +179 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-                     completed['attempts'][0]['run_id'], completed['publication_ids'][0], oid, '0.125',
-                     '2.5', '1000', 'pending-report-v1', 'missing-report-v1', 'No enforced monetary ceiling',
-                     'No zero-overshoot guarantee', 'Billing lag bound: Unknown'):
+                     completed['attempts'][0]['run_id'], completed['publication_ids'][0]):
@@ -180,4 +181,8 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-        assert 'test-account' not in page
-        assert str(tmp_path) not in page
-        assert 'checkpoint' not in page
-        assert request(url, path=path + '?actor_id=forged')[0] == 422
+        for text in (oid, '0.125', '2.5', '1000', 'pending-report-v1', 'missing-report-v1', 'No enforced monetary ceiling',
+                     'No zero-overshoot guarantee', 'Billing lag bound: Unknown'):
+            assert text in cost_page
+        for shown in (page, cost_page):
+            assert 'test-account' not in shown
+            assert str(tmp_path) not in shown
+            assert 'checkpoint' not in shown
+        assert request(url, path=f'/api/v1/tasks/{task_id}/lineage?actor_id=forged')[0] == 400
@@ -192 +197 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-        status, _, denied = request(url, path=path + '?include_synthetic=yes')
+        status, _, denied = task_page(url, path + '&synthetic=true')
@@ -195 +200,2 @@ def test_http_lineage_reopens_real_cost_attribution_and_governed_support_without
-        assert f'href="/knowledge/publications/{completed["publication_ids"][0]}' not in denied
+        assert f'href="/knowledge/publications/{completed["publication_ids"][0]}' not in task_page(
+            url, path + '&synthetic=true', region='data-evidence-inspector')[2]
@@ -203 +209,2 @@ def test_partial_ingestion_and_publication_failure_have_distinct_historical_path
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -223 +230 @@ def test_partial_ingestion_and_publication_failure_have_distinct_historical_path
-        status, _, page = request(url, path=f'/tasks/{task_id}/lineage?include_synthetic=yes')
+        status, _, page = task_page(url, f'/tasks/{task_id}?lineage={task_id}&synthetic=true')
@@ -246 +253 @@ def test_partial_ingestion_and_publication_failure_have_distinct_historical_path
-        status, _, page = request(url, path=f'/tasks/{next_id}/lineage?include_synthetic=yes')
+        status, _, page = task_page(url, f'/tasks/{next_id}?lineage={next_id}&synthetic=true')
@@ -257 +264,2 @@ def test_restart_preserves_committed_publication_original_attempt_and_recovery_a
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -285 +293 @@ def test_restart_preserves_committed_publication_original_attempt_and_recovery_a
-        status, _, page = request(url, path=f'/tasks/{task_id}/lineage?include_synthetic=yes')
+        status, _, page = task_page(url, f'/tasks/{task_id}?lineage={task_id}&synthetic=true')
@@ -297 +305,2 @@ def test_fake_source_error_and_pending_handle_never_escape_into_lineage(stack, t
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -326 +335 @@ def test_fake_source_error_and_pending_handle_never_escape_into_lineage(stack, t
-            status, _, page = request(url, path=f'/tasks/{task_id}/lineage?include_synthetic=yes')
+            status, _, page = task_page(url, f'/tasks/{task_id}?lineage={task_id}&synthetic=true')
@@ -358 +367,2 @@ def test_source_provenance_distinguishes_partial_collection_from_ingestion(stack
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -372 +382 @@ def test_source_provenance_distinguishes_partial_collection_from_ingestion(stack
-        status, _, page = request(url, path=f'/tasks/{result["task_id"]}/lineage?include_synthetic=yes')
+        status, _, page = task_page(url, f'/tasks/{result["task_id"]}?lineage={result["task_id"]}&synthetic=true')
@@ -384 +394,2 @@ def test_workspace_and_explicit_visibility_are_checked_at_public_lineage_ports(s
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -406 +417 @@ def test_workspace_and_explicit_visibility_are_checked_at_public_lineage_ports(s
-        assert request(url, path=f'/tasks/{task_id}/lineage?include_synthetic=yes')[0] == 404
+        assert task_page(url, f'/tasks/{task_id}?lineage={task_id}&synthetic=true')[0] == 404
@@ -413 +424,2 @@ def test_process_display_and_retention_jointly_govern_current_lineage_support(st
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -429 +441 @@ def test_process_display_and_retention_jointly_govern_current_lineage_support(st
-        status, _, page = request(url, path=f'/tasks/{result["task_id"]}/lineage?include_synthetic=yes')
+        status, _, page = task_page(url, f'/tasks/{result["task_id"]}?lineage={result["task_id"]}&synthetic=true')
diff --git a/tests/test_tasks.py b/tests/test_tasks.py
index 3638a15..88b268e 100644
--- a/tests/test_tasks.py
+++ b/tests/test_tasks.py
@@ -186,0 +187 @@ def test_local_form_establishes_authority_and_reopens_task_publication_after_res
+    from task_page_support import task_page
@@ -202 +203 @@ def test_local_form_establishes_authority_and_reopens_task_publication_after_res
-        status, _, queued = request(url, path=task_path)
+        status, _, queued = task_page(url, task_path)
@@ -206 +207 @@ def test_local_form_establishes_authority_and_reopens_task_publication_after_res
-        assert 'Origin: &quot;campaign&quot;' in queued
+        assert 'Origin: campaign' in queued
@@ -212 +213 @@ def test_local_form_establishes_authority_and_reopens_task_publication_after_res
-        status, _, detail = request(url, path=task_path)
+        status, _, detail = task_page(url, task_path)
@@ -510,0 +512 @@ def test_local_supplied_proposal_requires_exact_review_and_reopens_approval_afte
+    from task_page_support import task_page as open_task
@@ -548 +550 @@ def test_local_supplied_proposal_requires_exact_review_and_reopens_approval_afte
-        status, _, task_page = request(url, path=task_path)
+        status, _, task_page = open_task(url, task_path)
@@ -909 +911,2 @@ def test_pending_collection_resumes_saved_operation_and_ambiguous_operation_neve
-    from test_review import request, running
+    from task_page_support import task_page
+    from test_review import running
@@ -911 +914 @@ def test_pending_collection_resumes_saved_operation_and_ambiguous_operation_neve
-        status, _, detail = request(url, path=f'/tasks/{task_id}')
+        status, _, detail = task_page(url, f'/tasks/{task_id}')
```

## Record

- Static at `65076e8`: `tools/check.py` stops at the guard with the diagnostics above. The later static stages run green by hand at that head: ruff over `src tests tools` (`All checks passed!`), the `types` stage command against the base (mypy: no issues in 13 source files), the `imports` stage command (11 contracts kept, 0 broken), `tools/check_docs.py` (passed). `1e76572` changes only one test line.
- Recorder at the final code head `1e76572` (the later commit adds only this report and the summary): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/1e7657256b4d-1796799243117611000-2cc1f3ebb41e470686aa2ff8dfadf3a1.json`, exit 1 (`CHECK_FAILED`, `valid` true, `source_unchanged` true). The guard reports 5 `PROTECTED_CHANGE`, 29 `TEST_CHANGE` and 16 `ASSERTION_CHANGE`, all in the approved paths and lines (S13-Q3, S13-Q3b and the coordinator note for line 1265). No other rule is reported. The Python and Node stages are `not_run` after the guard, so the runs below are the run evidence.
- Full managed pytest: the full-suite evidence is run 2 plus one focused rerun, as the coordinator decided (no third full run).
  - Run 1 (`implementor-20261209120631-1245`, at `da3e892`): 6 failed, 6231 passed. The failures are fixed in `cff0f8a`, `96990af`, `b79cdb9` and `65076e8`.
  - Run 2 (`implementor-20261209141905-27882`, at `65076e8`): 1 failed, 6254 passed, 1:33:08. The only failure was `tests/test_graph_pages.py::test_e21_absence_phrases_are_replaced` (the line 1265 count).
  - Focused rerun at `1e76572` (`implementor-20261209155353-33687`): `test_e21_absence_phrases_are_replaced` and `test_c6_data_model_count_and_dictionary_match_installed_tables`, 2 passed. `1e76572` changes no product code and no other test.
- Node at `65076e8` (no client file changes after it): `node --test tests/client/*.test.mjs` 132 tests, 132 pass, 0 fail; `node tools/check_client.mjs`: 602 keys in EN/KO, 458 references.

## Known limits and interpretations

- E06 uses 1,044 owner-written waiting events plus 205 worker events for the head of 1,250: the offline route caps `max_records` at 100.
- E41 uses `evidence.revoke` as the policy owner's change: there is no public operation that sets only `can_display` false on a task observation.
- E75, E77 and E11 name real saved observations in `publication_support` by SQL, as the contract allows for tamper rows.
- "The reply-budget test lists the S13 shapes" is done in the new `tests/test_task_reply_budget.py`, not by an edit of `test_decisions_reply_budget.py` (an unapproved existing-test edit).
- TR4 has one extra data key, `support_visible` (the `CappedList` count); `support_truncated` follows it. TR4 withheld reason is `unavailable`.
- TR4 caps `publications` at 20 after `TaskLineage.read` reads all publications of the task.
- E76: the support validity port reads the real time (its module is not in the `verification_clock` list of `conftest.py`, which this ticket may not edit), so the test uses a 4-second real expiry. After the expiry, TR4 leaves the support item out (`support_restricted` 1). The publication `availability` from `KnowledgePublications.read` still says `available` at that time; that owner's expiry rule is outside S13 and the test does not assert it.
- E56: the three `implementation-roadmap` lines are kept: the roadmap files are generated from `source/plan_source.json` and say nothing about built behaviour (reason in the docs agent check; no roadmap regeneration in this ticket).
- `docs/user-guide.md` also changed: its section 20.2 sent the reader to the retired lineage page.
- T1 gained two facts that the retired task page showed (`status`, `outcome`); the inspector links a publication only when its current availability is `available` (the retired lineage page rule).
- Full-suite run 1 (`da3e892`) had 6 failures: one H3 registry literal (fixed in `cff0f8a`); three tests that read the retired task page, two of them because of parity gaps (fixed in `96990af`, then the S13-Q3b route-call edits); the table count and the API route set (S13-Q3b edits). All are in `65076e8`.
- The full-suite evidence is run 2 at `65076e8` (1 failed, 6254 passed) plus the focused rerun of the one failure at `1e76572` (2 passed). There is no full run at the final code head, by the coordinator's decision.
- The `tests/test_graph_pages.py:1265` edit is allowed by the coordinator only; the owner approves or rejects it at sign-off. If the owner rejects it, the doc phrase and the C6 test cannot both hold.
- TR2 `historical_coverage` keeps only the counts and the two closed statements. Other stored coverage values (`input_coverage`, `issues`, missing-field lists, `latest_captured_at`) stay out of TR2, as the contract closed projection says; the retired page showed them inside a whole JSON object.
- S11 R2-C1/R2-C3 needed no change: `runner.py` is unchanged.
