# S23-r1 implementation report (implementor2)

Goal: implement S23, the matched-age native engagement method. This adds the owner `EngagementAlerts` with its three tables, the configuration `[monitoring.engagement]`, the runtime component `engagement`, the M1 reads and the command MC7, the history series `matched_age_likes`, the inbox alerts, the client reducer, checker, screen and EN/KO text, and the documents.

Base `03400ef7e483d04f492b765ee41441cfb0e66faf` (ticket base). Recorder base `4daf748fb05e375a93d1c20d00dddacedb2e85ce`. Branch `integration/pilot-roadmap-b` in `/Users/makinarocks/smi-b`. It is not pushed and not merged. Code head `ad94f8d5`. The commit of this report and of the summary comes after it and changes `.scratch` only. Decision S22-D5 and the S23 tickets: the branch is not merged with coord.

Status: complete. Questions and decisions: S23-r1-Q1 → S23-D7 (option A); S23-r1c-Q1 → S23-D8 (option A); S23-r1d-Q1 → S23-D9 (option A; item 3 with option B).

Interpreter: Python 3.13.9 (`uv run --locked`). Every database command ran through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`.

## Commits (base..code head, oldest first)

| Commit | Subject |
|---|---|
| f733ad2f | test(S23): record the volume M1 answers at the base (AC15) |
| be2fca5f | refactor(S23): make the volume comparability rule one public function |
| 79f475a8 | test(S23): engagement owner rows E1-E52 and E99, E117-E154 owner parts |
| a64b7515 | feat(S23): matched-age native engagement owner |
| a6ea15f3 | test(S23): count pins for the three new tables, MC7 and the live-page scan (S23-D7) |
| dd578e7f | test(S23): engagement configuration and runtime component rows (AC1, AC8; T9, T10) |
| 075a29f1 | feat(S23): engagement configuration table, composition and runtime component |
| 73b2d1a9 | test(S23): runtime health component pin gains engagement (S23-D7) |
| 6dddda19 | test(S23): M1 engagement reads, MC7, history series, inbox and shell rows (AC7, AC9-AC11) |
| 32efa64f | test(S23): M1 route set and reason status count pins gain MC7 (S23-D7) |
| 117900b7 | feat(S23): M1 engagement method, MC7, history series and inbox entries |
| dc85bc64 | test(S23): MR1 topic list carries methods.engagement (S23-D8) |
| 67370b6a | test(S23): the M1 form checker and mutations gain assessEngagement (AC12, E106) |
| 7d301749 | feat(S23): the M1 form reducer offers assessEngagement (AC12) |
| da6f7c5c | test(S23): engagement list, detail, form, lease rows and AC16 outcomes (AC11-AC13, AC16) |
| aec0a6bc | test(S23): T4, T8 and T11 client map owner sets and digests |
| 83dd16bb | test(S23): D1 last-recorded count gains the engagement component (S23-D7) |
| 3e160a74 | feat(S23): M1 engagement views, display schema and EN/KO catalog texts (AC11, AC13) |
| e0cbf614 | test(S23): the engagement list view sets its document title (AC11) |
| 8d6bfbdc | fix(S23): the hidden engagement configuration note uses the reason text (gate lesson 5) |
| 18935056 | test(S23): D1 code leaf list gains the engagement component (S23-D7) |
| eccbb785 | test(S23): the documents state the engagement method and the example loads (AC14, E109-E112, E114-E116) |
| 8b0b8947 | docs(S23): matched-age engagement in monitoring, M1, ERD, ADR 0019, runtime and AGENTS (AC14) |
| b3c9e667 | test(S23): the table-count comment of the S22 docs pin names 101 tables (S23-D7) |
| 397f7f5d | test(S23): the S19 regression docs pins take the ADR 0019 amendment, the engagement heading and the third owner version (S23-D9) |
| c008520f | test(S23): docs/development.md stays pinned except the two S23 engagement insertions (S23-D9) |
| ad94f8d5 | test(S23): thread tests take each error through the pool and the frozen-field test needs no type suppression |

## Files (base..code head): 21 added, 60 modified

Product code:
- New `src/smi_monitoring/engagement/`: `__init__.py`, `codes.py`, `method.py`, `store.py`, `schema.sql`, `AGENTS.md` and the `CLAUDE.md` symlink.
- `src/smi_monitoring/store.py` (`migrate` calls the engagement owner), `src/smi_monitoring/alerts/store.py` (`_comparability` becomes the public `comparability`).
- `src/smi_review/app.py`, `monitoring_reads.py`, `inbox_views.py`, `configuration/settings.py`, `configuration/composition.py`.
- `src/smi_runtime/codes.py`, `runtime.py`.
- `src/smi_review/static/client/`: `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`, `monitoring-history-view.mjs`, `catalogs.mjs`.

Documents: `docs/monitoring.md`, `local-review.md`, `data-model.md`, `architecture.md`, `development.md`, `evaluation.md`, `roadmap.md`, `source-integrations.md`, `tasks.md`, `user-guide.md`, ADR 0019 (amendment); `implementation-roadmap/traceability.md`, `traceability.json`, `source/plan_source.json`; AGENTS.md of `smi_monitoring`, `smi_monitoring/engagement` (new), `smi_monitoring/history`, `smi_review`, `smi_review/configuration`, `smi_review/static/client`, `smi_runtime`.

Tests: 14 new files (`tests/test_s23_*.py` ×10, `tests/s23_support.py`, `tests/s23_volume_record.py`, `tests/fixtures/s23/base-volume-record.json`, `tests/client/monitoring-engagement.test.mjs`): 213 new Python test functions and 20 new Node tests. 26 existing test files changed (next sections).

## Build order

Owner (phase 1) → configuration and runtime (phase 2) → reads and commands (phase 3) → reducer, checker, screen and catalogs (phase 4) → documents (phase 5). Each phase put the failing tests in a commit before the code.

## Per-AC evidence

Rows of each AC from the contract table (the last column), and the test files whose test names carry the row. All 158 rows have evidence. E106 is the mutation table of `tests/client/monitoring-form.test.mjs` (24 installed mutations plus E-M1 to E-M5; S23-D6). E108 is `tests/s23_support.py::support_ids_of`, which every test that walks `support_ids` calls. E113 is the section "Existing-test edits" below.

| AC | Rows | Test files |
|---|---|---|
| AC1 | 10 rows: E73, E74, E75, E76, E77, E78, E79, E80, E142, E155 | `client/monitoring-form.test.mjs`, `test_s23_engagement_configuration.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_storage.py` |
| AC2 | 15 rows: E42, E43, E44, E45, E46, E47, E48, E51, E52, E119, E135, E145, E146, E147, E148 | `client/monitoring-form.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC3 | 45 rows: E8, E9, E10, E11, E12, E13, E14, E15, E16, E17, E18, E19, E20, E21, E22, E23, E24, E25, E26, E27, E28, E29, E30, E31, E32, E33, E34, E35, E36, E37, E99, E118, E120, E121, E123, E124, E128, E129, E130, E131, E132, E133, E134, E136, E149 | `client/monitoring-form.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_statistic.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC4 | 13 rows: E1, E2, E3, E4, E5, E6, E7, E108, E117, E125, E126, E127, E150 | `test_s23_app_routes.py`, `test_s23_engagement_statistic.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC5 | 5 rows: E38, E39, E40, E41, E42 | `test_s23_engagement_limits.py`, `test_s23_engagement_statistic.py`, `test_s23_engagement_storage.py` |
| AC6 | 15 rows: E32, E63, E64, E65, E66, E84, E119, E120, E121, E123, E136, E137, E138, E149, E154 | `client/monitoring-engagement.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_method.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC7 | 3 rows: E84, E94, E151 | `client/monitoring-engagement.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC8 | 9 rows: E49, E50, E81, E82, E83, E120, E142, E143, E144 | `client/monitoring-form.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_configuration.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC9 | 21 rows: E30, E53, E54, E55, E56, E57, E58, E59, E60, E61, E62, E63, E67, E68, E69, E70, E71, E72, E127, E135, E147 | `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_statistic.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC9a | 1 rows: E153 | `test_s23_m1_routes.py` |
| AC10 | 13 rows: E86, E87, E88, E89, E91, E117, E120, E127, E137, E139, E140, E141, E154 | `client/monitoring-engagement.test.mjs`, `client/monitoring-form.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_method.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_statistic.py`, `test_s23_engagement_storage.py`, `test_s23_m1_routes.py` |
| AC11 | 5 rows: E72, E85, E95, E98, E107 | `client/monitoring-engagement.test.mjs`, `test_s23_app_routes.py`, `test_s23_m1_routes.py` |
| AC12 | 8 rows: E101, E102, E103, E104, E105, E106, E156, E157 | `client/monitoring-engagement.test.mjs` |
| AC13 | 4 rows: E96, E97, E100, E152 | `client/monitoring-engagement.test.mjs`, `test_s23_m1_routes.py` |
| AC14 | 8 rows: E109, E110, E111, E112, E113, E114, E115, E116 | `test_s23_engagement_docs.py` |
| AC15 | 4 rows: E90, E92, E93, E122 | `client/monitoring-form.test.mjs`, `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_installed_behaviour.py`, `test_s23_m1_routes.py` |
| AC16 | 1 rows: E158 | `client/monitoring-engagement.test.mjs` |

AC12 checker: the default profile explored 911,098 states and 3,098,877 transitions (77 s); the deep profile explored 7,937,271 states and 23,381,944 transitions (748 s, `--max-old-space-size=12000`). No broken rule. Each of the 29 mutations fails the checker.

## Existing-test edits

Each existing test file that changed, with its authority:

| File | Lines (head) | Authority |
|---|---|---|
| `tests/test_s20_monitoring_routes.py` | 81, 100 | T1, T2 |
| `tests/test_s21_history_routes.py` | 19 | T3 |
| `tests/test_s20_client_display.py` | 19, 34, 63, 64, 73-76, 80, 86, 87, 108 | T4 |
| `tests/test_s20_docs.py` | 40-41, 75-76, 130 (T5); 129 (M1 route count 15 → 16), 140 (table count 98 → 101) | T5, S23-D7 |
| `tests/test_s21_docs.py` | 101 (T6); 96 (table count) | T6, S23-D7 |
| `tests/test_s21_history_read.py` | 117 | T7 |
| `tests/test_s21_client_display.py` | 10, 30, 35 | T8 |
| `tests/test_runtime_health.py` | 197 | T9 |
| `tests/test_runtime_tick.py` | 513-514, 523, 531, 599, 604 (`CALL_SITES`, `OWNERS`, class-test owners) | T10 |
| `tests/test_s26_client_display.py` | 195, 197, 198 (digests; counts 210, 420, 470) | T11 |
| `tests/test_s20_client_values.py` | 16, 18-19, 30-33, 103-115, 122-123 (the recordings) | T12 |
| `tests/client/monitoring-values.mjs` | the recorded envelopes (merged, not regenerated) | T13 |
| `tests/s20_support.py` | 142 (`engagement=self.engagement`), 136 (`self.engagement = None`) | T14, S23-D8 (2) |
| `tests/test_s19_live_volume.py` | 449 (package set adds `('smi_monitoring', 'engagement')`) | S23-D7 |
| `tests/test_conversation_docs.py` | 41 (table count 98 → 101) | S23-D7 |
| `tests/test_graph_pages.py` | 1268, 1836 (table count 98 → 101) | S23-D7 |
| `tests/test_s20_monitoring_limits.py` | 203 (/monitoring/ pattern count 22 → 23); 190 (`[6,19,19,8]` → `[6,19,19,9]`) | S23-D7, S23-D8 |
| `tests/test_runtime_acceptance.py` | 76 (`'engagement': 'disabled'`) | S23-D7, S23-D8 |
| `tests/test_decisions_commands.py` | 414 (`S20_ROUTES` adds MC7) | S23-D8 (3) |
| `tests/test_s20_monitoring_reads.py` | 49-50 (MR1 `methods.engagement` literal) | S23-D8 (1) |
| `tests/client/discovery.test.mjs` | 299 (6 → 7) | S23-D7 (runtime component list) |
| `tests/client/discovery-display.test.mjs` | 34 (`components.engagement` leaves) | S23-D7 (runtime component list) |
| `tests/test_s22_docs.py` | 100 (comment), 103 (table count) (S23-D7); 227-235, 258 and 261-266 (development.md pin, option B) (S23-D9 item 3) | S23-D7, S23-D9 |
| `tests/test_s19_regression_docs.py` | 23 (ADR 0019 digest), 28 (heading), 85-86 (`method_version` 3; owner `engagement`) | S23-D9 items 1, 2, 4 |
| `tests/client/monitoring-form-check.mjs`, `tests/client/monitoring-form.test.mjs` | the checker and the mutation table | contract AC12 (contract lines 171-172), S23-D6 |

No assertion became weaker. S23-D9 item 3 keeps the pin of `docs/development.md`: the test removes exactly the two S23 insertions and compares the rest with the S22 base; each insertion must occur once. A check with one extra word in that file made the test fail (then the file was restored).

Exact lines (`git diff -U0 03400ef7 ad94f8d5`, hunks `-base +head`), all files except `tests/client/monitoring-values.mjs`:

```diff
--- a/tests/client/discovery-display.test.mjs
+++ b/tests/client/discovery-display.test.mjs
@@ -34 +34 @@ const CODE_LEAVES = [
-  'health.instances.*.components.maintenance.state', 'health.instances.*.components.maintenance.reason', 'capability.operations.*',
+  'health.instances.*.components.engagement.state', 'health.instances.*.components.engagement.reason', 'health.instances.*.components.maintenance.state', 'health.instances.*.components.maintenance.reason', 'capability.operations.*',
--- a/tests/client/discovery.test.mjs
+++ b/tests/client/discovery.test.mjs
@@ -299 +299 @@ test('E100, AC9: a stopped instance shows its values as last recorded with no ne
-  assert.equal(first.querySelectorAll('[data-discovery-last-recorded]').length, 6);
+  assert.equal(first.querySelectorAll('[data-discovery-last-recorded]').length, 7);
--- a/tests/client/monitoring-form-check.mjs
+++ b/tests/client/monitoring-form-check.mjs
@@ -22,0 +23,4 @@
+ * S23: `assessEngagement` is a command of topic `a` as `assessVolume` is, with its own selected detection window. Only topic `a` has the
+ * action `assess_engagement`, so the control table of topic `b` shows that the reducer offers the control only with its action. Each
+ * command effect must name a kind of `KINDS`.
+ *
@@ -35 +39,2 @@ const VERSION_CONFLICT = 'monitoring_topic_version_conflict';
-const REQUESTING = {save: 'save', confirmActivation: 'activate', pause: 'pause', collect: 'collect', assessVolume: 'assessVolume', assessControversy: 'assessControversy'};
+const REQUESTING = {save: 'save', confirmActivation: 'activate', pause: 'pause', collect: 'collect', assessVolume: 'assessVolume', assessEngagement: 'assessEngagement',
+  assessControversy: 'assessControversy'};
@@ -38 +43 @@ const ALL_CONTROLS = ['edit', 'save', 'loadCurrent', 'keepMine', 'reload', 'open
-  'pause', 'collect', 'assessVolume', 'assessControversy', 'resend', 'checkSaved', 'discardUncertain'];
+  'pause', 'collect', 'assessVolume', 'assessEngagement', 'assessControversy', 'resend', 'checkSaved', 'discardUncertain'];
@@ -55 +60 @@ export const DEEP = Object.freeze({openTopic: 1, leaveTopic: 1, timerRead: 1, ed
-  collect: 0, assessVolume: 0, assessControversy: 0, refused: 1, readFailed: 1, lostRequest: 1, lostResponse: 1, writerRevision: 1, writerActivation: 1,
+  collect: 0, assessVolume: 0, assessEngagement: 0, assessControversy: 0, refused: 1, readFailed: 1, lostRequest: 1, lostResponse: 1, writerRevision: 1, writerActivation: 1,
@@ -65,0 +71 @@ function ownerRead(server, topic) {
+  // S23: only topic `a` offers the engagement assessment, so the control table also checks a topic without that offer.
@@ -67 +73 @@ function ownerRead(server, topic) {
-    'assess_controversy'];
+    ...(topic === 'a' ? ['assess_engagement'] : []), 'assess_controversy'];
@@ -131 +137 @@ function table(o, topic) {
-  return [...list, 'collect', 'assessVolume', 'assessControversy'];
+  return [...list, 'collect', 'assessVolume', ...(can('assess_engagement') ? ['assessEngagement'] : []), 'assessControversy'];
@@ -275,0 +282 @@ const ORACLE = {
+  assessEngagement(o, {topic, requestId: id}) { if (topic === 'a') o.start(topic, 'assessEngagement', id, {request_id: id, payload: {detection_window_id: 'd', baseline_window_id: null}}); },
@@ -360 +367 @@ export function checkMonitoring(form, {depth = 8, limit = 2_000_000, firstOnly =
-  const {initialMonitoring, reduceMonitoring, offers} = form;
+  const {initialMonitoring, reduceMonitoring, offers, KINDS} = form;
@@ -394,0 +402 @@ export function checkMonitoring(form, {depth = 8, limit = 2_000_000, firstOnly =
+        if (!KINDS.includes(effect.command)) fail(`R11: the command ${effect.command} is not one of KINDS`);
@@ -443 +451 @@ export function checkMonitoring(form, {depth = 8, limit = 2_000_000, firstOnly =
-        if (name === 'edit' || !offer[name] || open === 'b' && ['openActivation', 'collect', 'assessVolume', 'assessControversy'].includes(name)) continue;
+        if (name === 'edit' || !offer[name] || open === 'b' && ['openActivation', 'collect', 'assessVolume', 'assessEngagement', 'assessControversy'].includes(name)) continue;
@@ -497 +505 @@ export function checkMonitoring(form, {depth = 8, limit = 2_000_000, firstOnly =
-    for (const [field, value] of [['detection_window_id', 'd'], ['window_id', 'w']]) w.st = freeze(reduceMonitoring(w.st, {type: 'edit', topic: 'a', field, value}).state);
+    for (const [field, value] of [['detection_window_id', 'd'], ['engagement_detection_window_id', 'd'], ['window_id', 'w']]) w.st = freeze(reduceMonitoring(w.st, {type: 'edit', topic: 'a', field, value}).state);
--- a/tests/client/monitoring-form.test.mjs
+++ b/tests/client/monitoring-form.test.mjs
@@ -44 +44,8 @@ const MUTATIONS = [
-  ['F7', 'step.set(topic, {confirming: null, check: IDLE});\n  }};', 'step.set(topic, {confirming: null});\n  }};']];
+  ['F7', 'step.set(topic, {confirming: null, check: IDLE});\n  }};', 'step.set(topic, {confirming: null});\n  }};'],
+  // S23 AC12: one mutation for each new reducer site of `assessEngagement`.
+  ['E-M1', "'assessVolume', 'assessEngagement', 'assessControversy']);\n/** AC14", "'assessVolume', 'assessControversy']);\n/** AC14"],
+  ['E-M2', "assessEngagement: 'assess_engagement',", "assessEngagement: 'assess_volume',"],
+  ['E-M3', "'assessEngagement', 'assessControversy'].filter(allowed);", "'assessEngagement', 'assessControversy'].filter(name => name === 'assessEngagement' || allowed(name));"],
+  ['E-M4', '  assessEngagement: pair(\'engagement_detection_window_id\', \'engagement_baseline_window_id\'),',
+    "  assessEngagement: inputs => (inputs.engagement_detection_window_id === '' ? null : {detection_window_id: inputs.engagement_detection_window_id}),"],
+  ['E-M5', "for (const kind of ['collect', 'assessVolume', 'assessEngagement', 'assessControversy'])", "for (const kind of ['collect', 'assessVolume', 'assessControversy'])"]];
@@ -48 +55 @@ test('AC15: each mutation of a rule or of an end event fails the checker', async
-    'R1 loadCurrent', 'R1 keepMine', 'R1 checkSaved', 'R1 openExisting', 'R14', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7']);
+    'R1 loadCurrent', 'R1 keepMine', 'R1 checkSaved', 'R1 openExisting', 'R14', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'E-M1', 'E-M2', 'E-M3', 'E-M4', 'E-M5']);
--- a/tests/s20_support.py
+++ b/tests/s20_support.py
@@ -135,0 +136 @@ class M1:
+        self.engagement = None
@@ -141 +142 @@ class M1:
-                               monitoring_operator=self.operator, topic_defaults=self.defaults)
+                               monitoring_operator=self.operator, topic_defaults=self.defaults, engagement=self.engagement)
--- a/tests/test_conversation_docs.py
+++ b/tests/test_conversation_docs.py
@@ -41 +41 @@ def test_e30_the_s15_numbers_are_stated_with_the_installed_values():
-    assert len(installed) == 98 and f'all {len(installed)} installed tables' in model
+    assert len(installed) == 101 and f'all {len(installed)} installed tables' in model
--- a/tests/test_decisions_commands.py
+++ b/tests/test_decisions_commands.py
@@ -414 +414 @@ S20_ROUTES = {('GET', '/monitoring/topics'), ('GET', '/monitoring/topics/(?P<top
-              ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy')}
+              ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy'), ('POST', '/monitoring/assessments/engagement')}
--- a/tests/test_graph_pages.py
+++ b/tests/test_graph_pages.py
@@ -1268 +1268 @@ def test_e21_absence_phrases_are_replaced():
-    assert 'all 86 installed tables' not in model and 'all 98 installed tables' in model
+    assert 'all 86 installed tables' not in model and 'all 101 installed tables' in model
@@ -1836 +1836 @@ def test_c6_data_model_count_and_dictionary_match_installed_tables():
-    assert len(installed) == 98 and {'knowledge_query_pages', 'runtime_instances', 'runtime_component_states',
+    assert len(installed) == 101 and {'knowledge_query_pages', 'runtime_instances', 'runtime_component_states',
--- a/tests/test_runtime_acceptance.py
+++ b/tests/test_runtime_acceptance.py
@@ -76 +76 @@ def test_r47_a01_only_the_runtime_completes_due_discovery_and_collects_a_window(
-        'schedule': 'healthy', 'tasks': 'healthy', 'polling': 'healthy', 'volume': 'healthy', 'maintenance': 'disabled'}
+        'schedule': 'healthy', 'tasks': 'healthy', 'polling': 'healthy', 'volume': 'healthy', 'engagement': 'disabled', 'maintenance': 'disabled'}
--- a/tests/test_runtime_health.py
+++ b/tests/test_runtime_health.py
@@ -197 +197 @@ def test_r33_registry_constants_cover_every_emitted_runtime_string():
-    assert codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'maintenance')
+    assert codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'maintenance')
--- a/tests/test_runtime_tick.py
+++ b/tests/test_runtime_tick.py
@@ -512,0 +513,2 @@ CALL_SITES = {
+    'engagement.requested': ('engagement', NONE, 'S23 AC8: no contract count rule (candidate read)'),
+    'engagement.assess': ('engagement', ITEM, 'S23 AC8 item (G24)'),
@@ -520,0 +523 @@ CALL_SITES = {
+    'engagement.method_version': (None, LIFECYCLE, 'an attribute read, not a call'),
@@ -528 +531 @@ CALL_SITES = {
-OWNERS = ('schedule', 'tasks', 'polling', 'recent', 'alerts', 'evidence', 'evidence_sets', 'knowledge', 'store', 'db')
+OWNERS = ('schedule', 'tasks', 'polling', 'recent', 'alerts', 'engagement', 'evidence', 'evidence_sets', 'knowledge', 'store', 'db')
@@ -595,0 +599 @@ def test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule
+        'engagement': _Owner('engagement', inject, requested=frozenset(), assess={}),
@@ -600 +604 @@ def test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule
-    rt = LocalRuntime(h.db, 'local', settings(components=('schedule', 'tasks', 'polling', 'volume', 'maintenance'),
+    rt = LocalRuntime(h.db, 'local', settings(components=('schedule', 'tasks', 'polling', 'volume', 'engagement', 'maintenance'),
--- a/tests/test_s19_live_volume.py
+++ b/tests/test_s19_live_volume.py
@@ -449 +449 @@ def test_r69_no_source_construction_passes_method_version():
-        assert 'live-page-v1' not in text or path.parts[-3:-1] in {('smi_monitoring', 'alerts'), ('smi_monitoring', 'semantic')}, path
+        assert 'live-page-v1' not in text or path.parts[-3:-1] in {('smi_monitoring', 'alerts'), ('smi_monitoring', 'semantic'), ('smi_monitoring', 'engagement')}, path
--- a/tests/test_s19_regression_docs.py
+++ b/tests/test_s19_regression_docs.py
@@ -23 +23 @@ DECISION = ROOT / 'implementation-roadmap' / 'decisions' / '002-x-metric-measure
-ADRS = {'docs/adr/0019-source-free-quantitative-alert-history.md': 'dfc3a767b9e7fff2ee53df4b8ab92486abb13aa49ae9899a31e38c9709b686b7',
+ADRS = {'docs/adr/0019-source-free-quantitative-alert-history.md': 'c51f03f11235cf6f7a1f33cd76389cf04034d25f1e0d0070b9cdccf9fda180fd',
@@ -28 +28 @@ MONITORING_HEADINGS = ['# Independent monitoring', '## Scope and preparation', '
-    '## Existing-KB alert investigations', '## Selected recent evidence promotion', '## Accepted future X anomaly path',
+    '## Matched-age native engagement', '## Existing-KB alert investigations', '## Selected recent evidence promotion', '## Accepted future X anomaly path',
@@ -85,2 +85,2 @@ def test_r15_r19_no_cli_flag_or_path_input_selects_a_method_version():
-            assert text.count('method_version') == 2
-            for owner in ('alerts', 'semantic'):
+            assert text.count('method_version') == 3
+            for owner in ('alerts', 'semantic', 'engagement'):
--- a/tests/test_s20_client_display.py
+++ b/tests/test_s20_client_display.py
@@ -18,0 +19 @@ from smi_monitoring.alerts import store as volume_method
+from smi_monitoring.engagement import codes as engagement_codes, method as engagement
@@ -33 +34 @@ OWNER_SETS = {
-    'limitation': set(volume_codes.VOLUME_LIMITATIONS | controversy_codes.CONTROVERSY_LIMITATIONS),
+    'limitation': set(volume_codes.VOLUME_LIMITATIONS | controversy_codes.CONTROVERSY_LIMITATIONS | engagement_codes.ENGAGEMENT_LIMITATIONS),
@@ -62,2 +63,2 @@ OWNER_SETS = {
-    'methodName': {'distinct_native_post_volume', 'possible_quality_controversy'},
-    'methodVersion': {*volume_method.METHOD_VERSIONS, *controversy_method.METHOD_VERSIONS},
+    'methodName': {'distinct_native_post_volume', 'possible_quality_controversy', 'matched_age_native_engagement'},
+    'methodVersion': {*volume_method.METHOD_VERSIONS, *controversy_method.METHOD_VERSIONS, *engagement.METHOD_VERSIONS},
@@ -72 +73,4 @@ OWNER_SETS = {
-    'component': {'polling', 'volume'},
+    'component': {'polling', 'volume', 'engagement'},
+    'ageBasis': {'measured', 'receipt_upper_bound'},
+    'engagementLabel': {'matched_age', 'young_age'},
+    'definitionValue': {'x', 'like_count', 'likes', 'median', 'exclude', 'withhold'},
@@ -76 +80 @@ STATEMENT_CODES = {
-    'population': {'distinct_x_posts'},
+    'population': {'distinct_x_posts', 'distinct_x_posts_in_age_band'},
@@ -82,2 +86,2 @@ STATEMENT_CODES = {
-    'uncertainty': {'uncertainty_volume_fixture', 'uncertainty_volume_live_page', 'uncertainty_controversy'},
-    'freshness': {'receipt_upper_bound', 'receipt_not_recorded'},
+    'uncertainty': {'uncertainty_volume_fixture', 'uncertainty_volume_live_page', 'uncertainty_controversy', 'sample_not_population'},
+    'freshness': {'receipt_upper_bound', 'receipt_not_recorded', 'measured'},
@@ -104 +108 @@ def test_e55_e57_e124_each_client_map_equals_its_owner_set(client_maps):
-    assert len(M1_REASONS) == len(set(M1_REASONS)) == 53 and 'invalid_monitoring_head' in M1_REASONS
+    assert len(M1_REASONS) == len(set(M1_REASONS)) == 54 and 'invalid_monitoring_head' in M1_REASONS
--- a/tests/test_s20_client_values.py
+++ b/tests/test_s20_client_values.py
@@ -16 +16 @@ import pytest
-from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window
+from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window, x_post
@@ -17,0 +18,2 @@ from s20_support import M1, NEUTRAL, live_topic
+from smi_monitoring.engagement import LIVE_PAGE, EngagementAlerts, EngagementDefinition
+from smi_monitoring.recent.route import instant
@@ -27,0 +30,4 @@ ROOT = Path(__file__).parents[1]
+# The age band 1 h to 4 h holds both windows of the recorded engagement pair (ages 1.5 h and 3.5 h at the receipt time).
+ENGAGEMENT = EngagementDefinition(platform='x', metric='like_count', unit='likes', statistic='median', reference_age_seconds=9000,
+                                  age_tolerance_seconds=5400, indexing_delay_seconds=3600, minimum_sample_posts=3, minimum_increase=5,
+                                  minimum_ratio=2, missing_value_policy='exclude')
@@ -96,0 +103,13 @@ def record(m1, tmp_path, monkeypatch):
+    # S23 E107 (T12): MR1, MC7, MR7 and MR8 with a configured engagement owner over live pair L shaped windows.
+    m1.engagement = EngagementAlerts(recent, definition=ENGAGEMENT, clock=recent.clock, method_version=LIVE_PAGE)
+    m1.engagement.migrate()
+    receipt_time = instant('2026-10-28T07:00:00Z')
+    pair = [save_live_window(recent, OPERATOR, end, [x_post(first + i, published, f'cushion live {first + i}',
+                                                            public_metrics={'like_count': likes, 'repost_count': 0, 'reply_count': 0})
+                                                     for i, likes in enumerate(values)], now=receipt_time)
+            for end, published, first, values in (('2026-10-28T04:00:00+00:00', '2026-10-28T03:30:00Z', 700, (2, 3, 4)),
+                                                  ('2026-10-28T06:00:00+00:00', '2026-10-28T05:30:00Z', 800, (20, 30, 40)))]
+    get('topicsEngagement', '/topics')
+    engaged = post('assessedEngagement', '/assessments/engagement', {'detection_window_id': pair[1], 'baseline_window_id': pair[0]})
+    get('historyEngagement', '/assessments?method=engagement')
+    get('engagement', '/assessments/engagement/' + engaged['assessment_id'])
@@ -102,0 +122,2 @@ def record(m1, tmp_path, monkeypatch):
+    recent.withdraw('800', OPERATOR)
+    get('engagementLost', '/assessments/engagement/' + engaged['assessment_id'])
--- a/tests/test_s20_docs.py
+++ b/tests/test_s20_docs.py
@@ -40 +40,2 @@ COMMANDS = {'MC1': 'POST /api/v1/monitoring/topics/{topic_key}/revisions', 'MC2'
-            'MC5': 'POST /api/v1/monitoring/assessments/volume', 'MC6': 'POST /api/v1/monitoring/assessments/controversy'}
+            'MC5': 'POST /api/v1/monitoring/assessments/volume', 'MC6': 'POST /api/v1/monitoring/assessments/controversy',
+            'MC7': 'POST /api/v1/monitoring/assessments/engagement'}
@@ -74 +75,2 @@ def test_e46_the_route_tables_list_the_reads_the_commands_the_shells_and_the_kep
-        'GET /monitoring/semantic-assessments', 'GET /monitoring/assessments/{id}', 'GET /monitoring/semantic-assessments/{id}']
+        'GET /monitoring/semantic-assessments', 'GET /monitoring/assessments/{id}', 'GET /monitoring/semantic-assessments/{id}',
+        'GET /monitoring/engagement-assessments', 'GET /monitoring/engagement-assessments/{id}']
@@ -127,2 +129,2 @@ def test_e52_each_number_in_the_changed_docs_equals_the_code():
-    assert f'serves the {len(routes)} routes below' in text and len(routes) == 15
-    assert f'`M1_REASONS` ({len(M1_REASONS)} codes)' in text and len(M1_REASONS) == 53
+    assert f'serves the {len(routes)} routes below' in text and len(routes) == 16
+    assert f'`M1_REASONS` ({len(M1_REASONS)} codes)' in text and len(M1_REASONS) == 54
@@ -138 +140 @@ def test_e52_each_number_in_the_changed_docs_equals_the_code():
-    assert len(installed) == 98 and f'all {len(installed)} installed tables' in read('docs/data-model.md')
+    assert len(installed) == 101 and f'all {len(installed)} installed tables' in read('docs/data-model.md')
--- a/tests/test_s20_monitoring_limits.py
+++ b/tests/test_s20_monitoring_limits.py
@@ -190 +190 @@ def test_e158_each_owner_exception_and_code_gives_its_fault():
-    assert [statuses.count(status) for status in (404, 409, 400, 503)] == [6, 19, 19, 8]
+    assert [statuses.count(status) for status in (404, 409, 400, 503)] == [6, 19, 19, 9]
@@ -203 +203 @@ def test_e64_the_application_starts_with_no_connection():
-    assert sum(route.pattern.startswith('/monitoring/') for route in app.api.routes) == 22
+    assert sum(route.pattern.startswith('/monitoring/') for route in app.api.routes) == 23
--- a/tests/test_s20_monitoring_reads.py
+++ b/tests/test_s20_monitoring_reads.py
@@ -49 +49,2 @@ def test_ac1_the_topic_list(m1, pair):
-                                    'threshold': {'minimum_concern_posts': 2, 'minimum_counterposition_posts': 2}}},
+                                    'threshold': {'minimum_concern_posts': 2, 'minimum_counterposition_posts': 2}},
+                    'engagement': {'version': 'matched-age-engagement-live-page-v1', 'definition': None, 'state': 'unconfigured', 'reason': 'engagement_definition_unconfigured'}},
--- a/tests/test_s20_monitoring_routes.py
+++ b/tests/test_s20_monitoring_routes.py
@@ -81 +81 @@ def test_each_route_registers_through_the_reply_path_with_its_shape():
-        ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy')]
+        ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy'), ('POST', '/monitoring/assessments/engagement')]
@@ -100 +100 @@ def test_e55_the_closed_reason_list_has_53_codes():
-    assert len(M1_REASONS) == len(set(M1_REASONS)) == 53
+    assert len(M1_REASONS) == len(set(M1_REASONS)) == 54
--- a/tests/test_s21_client_display.py
+++ b/tests/test_s21_client_display.py
@@ -9,0 +10 @@ from s21_support import DATA_KEYS, NO_COMPARISON, POINT_KEYS, ROW_KEYS
+from smi_monitoring import engagement
@@ -29 +30 @@ def test_e65_each_map_equals_its_owner_set():
-    keys, versions = {item['metric_key'] for item in metrics}, {item['version'] for item in metrics} - {None}
+    keys, versions = {item['metric_key'] for item in metrics}, ({item['version'] for item in metrics} - {None}) | {engagement.PRODUCT_METHOD_VERSION}
@@ -34 +35 @@ def test_e65_each_map_equals_its_owner_set():
-    assert len(keys) == 4 and len(versions) == 2 and all(expected.values())
+    assert len(keys) == 4 and len(versions) == 3 and all(expected.values())
--- a/tests/test_s21_docs.py
+++ b/tests/test_s21_docs.py
@@ -96 +96 @@ def test_e105_the_data_model_shows_the_stop_time():
-    assert '`disabled_at`' in row and '`disabled_at`' in changes and 'all 98 installed tables' in text
+    assert '`disabled_at`' in row and '`disabled_at`' in changes and 'all 101 installed tables' in text
@@ -101 +101 @@ def test_e106_each_number_equals_its_constant():
-    assert (MAX_LIMIT, DEFAULT_LIMIT, MAX_SUPPORT_IDS, len(M1_REASONS)) == (50, 12, 200, 53)
+    assert (MAX_LIMIT, DEFAULT_LIMIT, MAX_SUPPORT_IDS, len(M1_REASONS)) == (50, 12, 200, 54)
--- a/tests/test_s21_history_read.py
+++ b/tests/test_s21_history_read.py
@@ -117 +117 @@ def test_mr10_adds_no_reason_code():
-    assert len(M1_REASONS) == 53 and codes.INVALID_MONITORING_CURSOR in M1_REASONS
+    assert len(M1_REASONS) == 54 and codes.INVALID_MONITORING_CURSOR in M1_REASONS
--- a/tests/test_s21_history_routes.py
+++ b/tests/test_s21_history_routes.py
@@ -19 +19 @@ def test_e01_e76_the_application_serves_mr10_and_keeps_the_installed_pages(stack
-    assert len([pattern for _, pattern in routes if pattern.startswith('/monitoring')]) == 22
+    assert len([pattern for _, pattern in routes if pattern.startswith('/monitoring')]) == 23
--- a/tests/test_s22_docs.py
+++ b/tests/test_s22_docs.py
@@ -100 +100 @@ def test_e36_each_count_in_the_documents_equals_the_code():
-    # 98 installed tables: S22 adds no table.
+    # 101 installed tables (S23 adds three): S22 adds no table.
@@ -103 +103 @@ def test_e36_each_count_in_the_documents_equals_the_code():
-    assert len(installed) == 98 and 'all 98 installed tables' in read('docs/data-model.md') and 'S22 adds no table' in read('docs/architecture.md')
+    assert len(installed) == 101 and 'all 101 installed tables' in read('docs/data-model.md') and 'S22 adds no table' in read('docs/architecture.md')
@@ -226,0 +227,9 @@ def test_e40_each_permanent_withhold_names_a_read_that_found_lost_support():
+# The two insertions of S23 in docs/development.md (S23-D9): each pair is (current text, S22 base text).
+S23_DEVELOPMENT_INSERTIONS = (
+    ('`minimum_counterposition_posts`. Optional `engagement` with exactly the ten keys of the [engagement definition](monitoring.md#matched-age-native-engagement), '
+     'each necessary; a bad key gives `invalid_engagement_definition`. Without `engagement`, the configuration digest does not change. The existing',
+     '`minimum_counterposition_posts`. The existing'),
+    ('`volume`, `engagement`, `maintenance`; `engagement` needs the table `monitoring.engagement`, else `engagement_definition_unconfigured`)',
+     '`volume`, `maintenance`)'))
+
+
@@ -249 +258 @@ def test_ac16_each_document_names_m2_and_the_pinned_files_stay():
-    pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'docs/development.md',
+    pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md',
@@ -251,0 +261,6 @@ def test_ac16_each_document_names_m2_and_the_pinned_files_stay():
+    # S23-D9: docs/development.md stays pinned. Only the two S23 insertions of the engagement component may differ.
+    development = read('docs/development.md')
+    for inserted, base_text in S23_DEVELOPMENT_INSERTIONS:
+        assert development.count(inserted) == 1, inserted
+        development = development.replace(inserted, base_text)
+    assert development == git('show', f'{BASE}:docs/development.md')
--- a/tests/test_s26_client_display.py
+++ b/tests/test_s26_client_display.py
@@ -195 +195 @@ BASE_DIGESTS = {
-    'STORED_REASONS': ('e97aef67fc9629369aa804e300ba1f44c53f670faae1ebb2adb91a82e8af66d9', 208),
+    'STORED_REASONS': ('3e47ca3b0e635b61cd5ed5a3e3423f38a13bae26b176364731722d5da695c294', 210),
@@ -197,2 +197,2 @@ BASE_DIGESTS = {
-    'discovery.runtimeReason.': ('29d3da401a9871471581d769229a7d7572e65b29de0858ab0ac19dddfd477a21', 416),
-    'monitoring.storedReason.': ('a9ad722fff8476e09bf8f2c74b0b4cbd077572c81e7856df77fa69f3b7e2be1f', 466),
+    'discovery.runtimeReason.': ('084e3c1deda8f655eeac3ad07f881d6716aaabdcc058ff62175e21d106772221', 420),
+    'monitoring.storedReason.': ('6597d288fca7e251e8f214c5ec88d84440272144ff5ee9b7f065a0e05808319a', 470),
```

`tests/client/monitoring-values.mjs` (T13, recorded data) hunks:

```
@@ -59,0 +60,6 @@
@@ -137,0 +144,6 @@
@@ -312,0 +325,6 @@
@@ -692,0 +711,6 @@
@@ -770,0 +795,6 @@
@@ -4568 +4598 @@
@@ -4570,3 +4600,111 @@
@@ -4574 +4712 @@
@@ -4578,6 +4716,10 @@
@@ -4586 +4728 @@
@@ -4589 +4731 @@
@@ -4591,9 +4733,18 @@
@@ -4600,0 +4752,21 @@
@@ -4602,7 +4774,14 @@
@@ -4610,2 +4789,2 @@
@@ -4615 +4794 @@
@@ -4626,2 +4805,2 @@
@@ -4631 +4810 @@
@@ -4636 +4815 @@
@@ -4639,2 +4818,2 @@
@@ -4649,2 +4828,2 @@
@@ -4652 +4831 @@
@@ -4657 +4836 @@
@@ -4659 +4838 @@
@@ -4682 +4861 @@
@@ -4684 +4863 @@
@@ -4693 +4872 @@
@@ -4696 +4875 @@
@@ -4707,2 +4886,2 @@
@@ -4712 +4891 @@
@@ -4717 +4896 @@
@@ -4720,2 +4899,2 @@
@@ -4730,2 +4909,2 @@
@@ -4733 +4912 @@
@@ -4738,3 +4917,3 @@
@@ -4763,3 +4942,3 @@
@@ -4767 +4946 @@
@@ -4774 +4953 @@
@@ -4780 +4959,33 @@
@@ -4783 +4994 @@
@@ -4789 +5000 @@
@@ -4791 +5002,3 @@
@@ -4799 +5012 @@
@@ -4809,4 +5022,4 @@
@@ -4818 +5031 @@
@@ -4822 +5035 @@
@@ -4824,4 +5037,6 @@
@@ -4831 +5046 @@
@@ -4837 +5052,2 @@
@@ -4843 +5059 @@
@@ -4845,4 +5061 @@
@@ -4856 +5069 @@
@@ -4861 +5074,19 @@
@@ -4864 +5095 @@
@@ -4866,8 +5097,283 @@
@@ -5970,0 +6477,285 @@
```

## Protected paths changed

The recorder lists 8 PROTECTED_CHANGE paths: `src/smi_monitoring/AGENTS.md`, `src/smi_monitoring/engagement/AGENTS.md`, `src/smi_monitoring/engagement/CLAUDE.md`, `src/smi_monitoring/history/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_runtime/AGENTS.md`. The 26 existing test files above are monitored test paths. Shared files (`app.py`, `catalogs.mjs`, `monitoring.mjs`, `monitoring-display.mjs`, `settings.py`, `runtime.py`) take additive edits.

## Record

`dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 4daf748fb05e375a93d1c20d00dddacedb2e85ce --label S23-r1`, from the worktree root, clean tree:

- Final, at `ad94f8d5`: `.scratch/pilot-roadmap/harness/check-records/ad94f8d5a6df-1798295851190717000-e51403a1cc1344c88b6e5589f7f005d6.json`. `check_record: CHECK_FAILED`, exit 1, at the guard, as the ticket expects. `valid` true, `source_unchanged` true, python and node `not_run`. Diagnostics: 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE. Every test line is in the existing-test table above.
- Earlier, at `c008520f`: `.scratch/pilot-roadmap/harness/check-records/c008520fd193-1798295681135238000-337fd0604420481aa9f464357704ab5d.json`, exit 1 at the guard, with 1 SUPPRESSION_ADDED (`tests/test_s23_engagement_method.py:43`, a `type: ignore`) and 3 BROAD_EXCEPT_ADDED (thread helpers in `test_s23_engagement_runtime.py:402`, `test_s23_engagement_storage.py:153`, `test_s23_m1_routes.py:162`). Commit `ad94f8d5` removes all four (futures carry each thread error to the test thread; `setattr` with a variable name). The assertions did not change; the four files gave 223 passed.

## Static stages

`check.py --static` at `c008520f` with the default base `HEAD~1` stops at the guard (the TEST_CHANGE of S23-D9). With `--base HEAD` (clean tree, so the guard has no change) it exits 0: ruff "All checks passed!"; mypy stage 0 changed files (see mypy below); import-linter "Contracts: 11 kept, 0 broken."; docs pass; client catalogs "4447 keys in EN/KO; 1691 references checked."; Node 993 tests, 993 pass, 0 fail, 0 cancelled.

## Full suite

Two full runs, both through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`, Python 3.13.9.

**Run 1 (discovery, at `b3c9e667`)**: `uv run --locked pytest -q --tb=short -p no:cacheprovider`: 9204 passed, 7 failed, 67 errors, 7907 s.
- The 4 failures that stayed were the pins that S23-D9 decided (fixed in `397f7f5d` and `c008520f`).
- 67 errors and 2 failures: `psycopg.OperationalError` "server closed the connection unexpectedly" (lost connections). 1 failure (`test_conversation_parity` e54) passed alone.
- Reruns alone: `test_conversation_parity` 5 passed; `test_discovery_history` 28 passed; `test_s21_history_rows` 56 passed; `test_s22_alert_versions` 6 passed; `test_s22_commands` 108 passed. One earlier batch of these five files: 94 passed, 1 failed, 109 errors (lost connections).

**Run 2 (final, at code head `ad94f8d5`)**: `uv run --locked pytest -q --tb=short`: 8310 passed, 8 failed, 969 errors, 6749 s, exit 1.
- 974 of the 975 `E` lines are `psycopg.OperationalError: connection failed` (lost connections). The other is `test_decisions_regeneration.py::test_b3_r15_…`: 503 instead of 200 (the known flaky test).
- The failures and errors are in 41 files, none of them an S23 file. Each file was rerun alone (one command per file):
  - `tests/test_workspace_inspector.py`: 150 passed in 194.01s (0:03:14)
  - `tests/test_task_status.py`: 121 passed in 88.80s (0:01:28)
  - `tests/test_source_selection_tasks.py`: 97 passed in 68.22s (0:01:08)
  - `tests/test_source_selection_gatefix2.py`: 114 passed in 56.81s
  - `tests/test_workspace_gf1.py`: 59 passed in 50.27s
  - `tests/test_s30_reads.py`: 51 passed in 40.30s
  - `tests/test_task_events.py`: 44 passed in 39.12s
  - `tests/test_tasks.py`: 37 passed in 28.10s
  - `tests/test_source_selection_gatefix.py`: 54 passed in 36.99s
  - `tests/test_workspace_gf2.py`: 27 passed in 34.65s
  - `tests/test_workspace_http.py`: 27 passed in 49.95s
  - `tests/test_supplementation.py`: 26 passed in 27.19s
  - `tests/test_source_selection_live.py`: 26 passed in 16.81s
  - `tests/test_semantic_alerts.py`: 26 passed in 11.48s
  - `tests/test_schedules.py`: 24 passed in 11.15s
  - `tests/test_workspace_gf3.py`: 21 passed in 33.00s
  - `tests/test_task_lineage.py`: 21 passed in 32.58s
  - `tests/test_task_concurrency.py`: 18 passed in 16.95s
  - `tests/test_s30_owners.py`: 21 passed in 14.22s
  - `tests/test_schedule_allowance.py`: 14 passed in 27.14s
  - `tests/test_task_parity.py`: 20 passed in 27.58s
  - `tests/test_s30_shell.py`: 10 passed in 5.19s
  - `tests/test_source_selection_history.py`: 8 passed in 6.90s
  - `tests/test_shortlist_curation.py`: 9 passed in 11.12s
  - `tests/test_verification_clock.py`: 8 passed in 2.31s
  - `tests/test_tiktok_oembed.py`: 9 passed in 1.36s
  - `tests/test_task_retirement.py`: 7 passed in 7.57s
  - `tests/test_workspace_gf5.py`: 6 passed in 9.58s
  - `tests/test_task_lineage_support.py`: 6 passed in 132.28s (0:02:12)
  - `tests/test_s30_parity.py`: 5 passed in 1.99s
  - `tests/test_workspace_gf4.py`: 3 passed in 3.50s
  - `tests/test_tiktok_web.py`: 17 passed in 0.55s
  - `tests/test_decisions_retirement.py`: 5 passed in 10.65s
  - `tests/test_workspace_current.py`: 2 passed in 1.01s
  - `tests/test_task_reply_budget.py`: 6 passed in 26.96s
  - `tests/test_task_callers.py`: 4 passed in 2.05s
  - `tests/test_decisions_transport.py`: 2 passed in 2.87s
  - `tests/test_decisions_regeneration.py`: 1 failed, 11 passed, 1 error in 186.05s (0:03:06)
    - FAILED `tests/test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`
    - ERROR `tests/test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`
  - `tests/test_task_docs.py`: 4 passed, 1 error in 0.21s
    - ERROR `tests/test_task_docs.py::test_e58_the_documented_migration_and_inspect_task_commands`
  - `tests/test_source_capability_docs.py`: 22 passed, 1 error in 0.69s
    - ERROR `tests/test_source_capability_docs.py::test_gate_p3_documented_curls_run_against_a_local_server`
  - `tests/test_decisions_revocation_http.py`: 1 passed in 2.50s
- Second run alone of the three that did not pass: `tests/test_task_docs.py` and `tests/test_source_capability_docs.py` together: 28 passed. `tests/test_decisions_regeneration.py`: 12 passed (the first run alone: 11 passed, 1 failed and 1 error, the flaky `test_b3_r15`).
- `test_discovery_rows` e12_e19 and e70 (flaky list) passed in run 2.
- Result: every failure of run 2 is a lost connection or the flaky `test_b3_r15`; each affected file passes alone.

## Node

`node --test tests/client/*.test.mjs` (the files that check.py runs) at code head `ad94f8d5`: 993 tests, 993 pass, 0 fail, 0 cancelled, 0 skipped, 2266 s. The static run at `c008520f` gave the same counts. S22 had 973 tests; S23 adds 20.

## mypy

`uv run --locked mypy` on the 13 changed `src/` and `tools/` Python files (no `tools/` file changed): "Success: no issues found in 13 source files".

## Coverage counts

- Contract rows: 158 of 158 (E1-E158) have a test; E-M1 to E-M5 are in the mutation table.
- ACs: 17 of 17 (AC1-AC16, AC9a) have tests.
- New tests: 213 Python test functions (more with parameters) and 20 Node tests.

## Contract names (gate lesson 1)

A script checked the 621 backticked names of the contract against `src`, `tools`, `tests`, `docs` and `implementation-roadmap`. Each name that is not in the tree verbatim is a file path, a test label, a key path or a text that the contract states as absent (for example `GET /monitoring/alerts/engagement/<alert id>/investigations`, E114).

## Known limits

- AC16 outcome 5 (inbox) has no client module test: `/inbox` is rendered on the server. E94 and E151 are server tests.
- The young-age history point is derived on the client from `live_page_sample`.
- The engagement form panel is hidden unless the method is ready.
- The text of `assess_engagement` is `monitoring.engagement.assess`. The readiness states are in `METHOD_STATES`.
- The runtime engagement step treats a `ValueError` of `read_topic` (a 5,000-digit cadence) as no cadence. Base defect, unchanged: the volume step does not type-check the cadence.
- LIVE_PAGE measures the age from `metrics_retrieved_at` for every live window, saturated and incomplete included.
- `metric_value_missing` and `sample_below_minimum` are left out when the window already has `source_support_unavailable` or `measurement_time_unknown`.
- T13 was merged, not regenerated. The test name `test_e55_..._53_codes` was not renamed.
- `docs/adr/0026` keeps "The installed table count is 98" (a dated S26 record; S23-D9).
- `implementation-roadmap/source/verify_plan.py` fails at the base too (a missing `src/smi_review/static/review.js`); not changed.
- One `# noqa: S608` (fixed table names) stays in `tests/test_s23_engagement_storage.py:544`; the guard does not report it.

## Gate fix 1 (S23-gf1; decision S23-D10)

The holdout tests ran against `ad94f8d5`. Decision S23-D10 lists three facts. Start head `9b53cf03`; no merge of coord. Gate-fix head `beada6f7`.

Commits:

| Commit | Subject |
|---|---|
| 7366928e | test(S23): each engagement exclusion sentence names its method and the S23 traceability state cells name S23 (S23-D10) |
| 46a1b675 | docs(S23): the combined-metric sentence names the engagement method and PROP-33 and R2-STREAM state S23 installed (S23-D10) |
| f02aba07 | test(S23): an incomplete live window with no recorded retrieval time gives both limitations (S23-D10, E24) |
| beada6f7 | chore(scratch): S23 contract AC3 line for an incomplete live window with no retrieval time (S23-D10) |

Items:
1. E110 (S23-D10 (2)): `docs/monitoring.md:145` now has "The recent module and the [engagement method](#matched-age-native-engagement) synthesize no combined engagement metric, and the engagement method reads only `like_count`." A search of every sentence that excludes a combined, synthetic or composite engagement metric (all of `docs/`, `implementation-roadmap/traceability.md`, the AGENTS.md files) found no other instance. `docs/monitoring.md:200` and `docs/user-guide.md:915` name the volume method in the same sentence; `docs/knowledge.md` does not mention engagement. The test `test_e110_…` (my own S23 file) now requires `volume method` or `engagement method` in each sentence. It failed at `7366928e` and passes at `46a1b675`.
2. Traceability (S23-D10 (3)): the "Installed foundation" cell of PROP-33 and R2-STREAM names S23 as installed, in `implementation-roadmap/traceability.md`, `traceability.json` (`foundation`) and `source/plan_source.json` (`built_foundations`, two new keys after FR-C02). The new test `test_ac14_the_state_cell_of_each_s23_traceability_row_names_s23_installed` checks the column header, the three rows FR-C02, PROP-33 and R2-STREAM, and that the three files agree. It failed at `7366928e` (PROP-33) and passes at `46a1b675`.
3. Contract (S23-D10 (1)): one line in the AC3 window-limitation list of `.scratch/pilot-roadmap/contracts/S23-contract.md`. No code change. The new test `test_e24_d10_an_incomplete_live_window_with_no_recorded_retrieval_time` (E24's window with `acquisition.retrieved_at` removed) gives `['collection_incomplete', 'measurement_time_unknown']`. It passed at once: it records the installed behaviour.

No existing test changed in this gate fix. The two changed test files are new S23 files.

Exact lines (`git diff -U0 9b53cf03 beada6f7`):

```diff
--- a/.scratch/pilot-roadmap/contracts/S23-contract.md
+++ b/.scratch/pilot-roadmap/contracts/S23-contract.md
@@ -70,0 +71 @@ Window limitations (each window alone; these are the window-level codes of AC10)
+- Both together (S23-D10, AC3, E24): LIVE_PAGE and an `incomplete` live window with no recorded `metrics_retrieved_at` give `collection_incomplete` and `measurement_time_unknown` together. E24 gives only `collection_incomplete` because its window has a recorded `metrics_retrieved_at`.
--- a/docs/monitoring.md
+++ b/docs/monitoring.md
@@ -145 +145 @@ Metrics have X-specific meanings:
-They are nonnegative integers up to 10^15. They are not unique audience (the number of distinct people who saw a post), sentiment, sales or engagement that is comparable across sources. Engagement is the set of user interactions with a post, for example likes, reposts and replies. The recent module synthesizes no combined engagement metric. The [engagement method](#matched-age-native-engagement) reads only `like_count`.
+They are nonnegative integers up to 10^15. They are not unique audience (the number of distinct people who saw a post), sentiment, sales or engagement that is comparable across sources. Engagement is the set of user interactions with a post, for example likes, reposts and replies. The recent module and the [engagement method](#matched-age-native-engagement) synthesize no combined engagement metric, and the engagement method reads only `like_count`.
--- a/implementation-roadmap/source/plan_source.json
+++ b/implementation-roadmap/source/plan_source.json
@@ -2696,0 +2697,2 @@
+    "PROP-33": "Versioned bounded methods installed; broader analytics stack future options. S23 installs the matched-age native engagement method (matched-age-engagement-live-page-v1 in the product).",
+    "R2-STREAM": "Recent timeline and volume/controversy reads; no metric history projection. S23 installs the matched-age native engagement method and its matched_age_likes history series (matched-age-engagement-live-page-v1 in the product).",
--- a/implementation-roadmap/traceability.json
+++ b/implementation-roadmap/traceability.json
@@ -1783 +1783 @@
-    "foundation": "Versioned bounded methods installed; broader analytics stack future options",
+    "foundation": "Versioned bounded methods installed; broader analytics stack future options. S23 installs the matched-age native engagement method (matched-age-engagement-live-page-v1 in the product).",
@@ -2078 +2078 @@
-    "foundation": "Recent timeline and volume/controversy reads; no metric history projection",
+    "foundation": "Recent timeline and volume/controversy reads; no metric history projection. S23 installs the matched-age native engagement method and its matched_age_likes history series (matched-age-engagement-live-page-v1 in the product).",
--- a/implementation-roadmap/traceability.md
+++ b/implementation-roadmap/traceability.md
@@ -108 +108 @@ S18 note (planning snapshot, not a row update): S18 installs the graph screen at
-| PROP-33 | Parquet/DuckDB/versioned Python/SQL/inference; warehouse or serving after measured workload need | Versioned bounded methods installed; broader analytics stack future options | A marketer can inspect an engagement spike based on comparable native metric observations rather than a volume proxy. | Proposed measurement and future analytics | Actual live/provider or named human acceptance remains independent of build. | [src/smi_monitoring/alerts/store.py](../src/smi_monitoring/alerts/store.py), [src/smi_monitoring/recent/store.py](../src/smi_monitoring/recent/store.py), [tests/test_recent_monitoring.py](../tests/test_recent_monitoring.py) | Versioned analysis methods; future analytics technology after workload need | smi_monitoring quantitative methods own calculations; ingestion/recent own metric evidence and acquisition capability | [S23: Detect supported engagement changes with comparable measurement ages](specs/23-engagement-anomalies.md), [S24: Detect provisional semantic shifts with a comparable baseline](specs/24-semantic-shift.md), [S44: Measure actual outcomes and rule-based attribution](specs/44-outcomes-attribution.md), [S45: Estimate incremental effect only under an accepted causal design](specs/45-causal-measurement.md) | [S23-A01](specs/23-engagement-anomalies.md#s23-a01), [S24-A01](specs/24-semantic-shift.md#s24-a01), [S44-A01](specs/44-outcomes-attribution.md#s44-a01), [S45-A01](specs/45-causal-measurement.md#s45-a01). Required observable states: No commerce outcome, causal lift or serving-stack claim |
+| PROP-33 | Parquet/DuckDB/versioned Python/SQL/inference; warehouse or serving after measured workload need | Versioned bounded methods installed; broader analytics stack future options. S23 installs the matched-age native engagement method (matched-age-engagement-live-page-v1 in the product). | A marketer can inspect an engagement spike based on comparable native metric observations rather than a volume proxy. | Proposed measurement and future analytics | Actual live/provider or named human acceptance remains independent of build. | [src/smi_monitoring/alerts/store.py](../src/smi_monitoring/alerts/store.py), [src/smi_monitoring/recent/store.py](../src/smi_monitoring/recent/store.py), [tests/test_recent_monitoring.py](../tests/test_recent_monitoring.py) | Versioned analysis methods; future analytics technology after workload need | smi_monitoring quantitative methods own calculations; ingestion/recent own metric evidence and acquisition capability | [S23: Detect supported engagement changes with comparable measurement ages](specs/23-engagement-anomalies.md), [S24: Detect provisional semantic shifts with a comparable baseline](specs/24-semantic-shift.md), [S44: Measure actual outcomes and rule-based attribution](specs/44-outcomes-attribution.md), [S45: Estimate incremental effect only under an accepted causal design](specs/45-causal-measurement.md) | [S23-A01](specs/23-engagement-anomalies.md#s23-a01), [S24-A01](specs/24-semantic-shift.md#s24-a01), [S44-A01](specs/44-outcomes-attribution.md#s44-a01), [S45-A01](specs/45-causal-measurement.md#s45-a01). Required observable states: No commerce outcome, causal lift or serving-stack claim |
@@ -121 +121 @@ S18 note (planning snapshot, not a row update): S18 installs the graph screen at
-| R2-STREAM | Current-highlighted metric stream with exact selected-window support | Recent timeline and volume/controversy reads; no metric history projection | Live X windows state their saturation and receipt-time bounds truthfully and, under an accepted W02, produce honest live volume and controversy outcomes inside ADR 0023's one-page rule. | Monitoring time-series/chart/table/latest and selected-window evidence | Actual live/provider or named human acceptance remains independent of build. | [src/smi_monitoring/polling/route.py](../src/smi_monitoring/polling/route.py), [src/smi_monitoring/recent/store.py](../src/smi_monitoring/recent/store.py), [src/smi_monitoring/alerts/store.py](../src/smi_monitoring/alerts/store.py) | M1 bounded windows/status/native metrics/denominators/method/baseline/current policy | smi_monitoring.recent owns window projections; smi_monitoring.alerts and smi_monitoring.semantic own the new live-page method versions | [S19: Make live X windows comparable: saturation, receipt-time bounds and live-page method eligibility](specs/19-monitoring-depth-and-timing.md), [S21: Plot current and selected monitoring windows without fabricated data](specs/21-monitoring-history.md), [S23: Detect supported engagement changes with comparable measurement ages](specs/23-engagement-anomalies.md), [S24: Detect provisional semantic shifts with a comparable baseline](specs/24-semantic-shift.md), [S25: Check graph, chart, campaign and chat interaction in a real browser](specs/25-interaction-checkpoint.md) | [S19-A01](specs/19-monitoring-depth-and-timing.md#s19-a01), [S21-A01](specs/21-monitoring-history.md#s21-a01), [S23-A01](specs/23-engagement-anomalies.md#s23-a01), [S24-A01](specs/24-semantic-shift.md#s24-a01), [S25-A01](specs/25-interaction-checkpoint.md#s25-a01). Required observable states: Normal, partial, empty, unavailable and stale-response behavior in the production contract |
+| R2-STREAM | Current-highlighted metric stream with exact selected-window support | Recent timeline and volume/controversy reads; no metric history projection. S23 installs the matched-age native engagement method and its matched_age_likes history series (matched-age-engagement-live-page-v1 in the product). | Live X windows state their saturation and receipt-time bounds truthfully and, under an accepted W02, produce honest live volume and controversy outcomes inside ADR 0023's one-page rule. | Monitoring time-series/chart/table/latest and selected-window evidence | Actual live/provider or named human acceptance remains independent of build. | [src/smi_monitoring/polling/route.py](../src/smi_monitoring/polling/route.py), [src/smi_monitoring/recent/store.py](../src/smi_monitoring/recent/store.py), [src/smi_monitoring/alerts/store.py](../src/smi_monitoring/alerts/store.py) | M1 bounded windows/status/native metrics/denominators/method/baseline/current policy | smi_monitoring.recent owns window projections; smi_monitoring.alerts and smi_monitoring.semantic own the new live-page method versions | [S19: Make live X windows comparable: saturation, receipt-time bounds and live-page method eligibility](specs/19-monitoring-depth-and-timing.md), [S21: Plot current and selected monitoring windows without fabricated data](specs/21-monitoring-history.md), [S23: Detect supported engagement changes with comparable measurement ages](specs/23-engagement-anomalies.md), [S24: Detect provisional semantic shifts with a comparable baseline](specs/24-semantic-shift.md), [S25: Check graph, chart, campaign and chat interaction in a real browser](specs/25-interaction-checkpoint.md) | [S19-A01](specs/19-monitoring-depth-and-timing.md#s19-a01), [S21-A01](specs/21-monitoring-history.md#s21-a01), [S23-A01](specs/23-engagement-anomalies.md#s23-a01), [S24-A01](specs/24-semantic-shift.md#s24-a01), [S25-A01](specs/25-interaction-checkpoint.md#s25-a01). Required observable states: Normal, partial, empty, unavailable and stale-response behavior in the production contract |
--- a/tests/test_s23_engagement_docs.py
+++ b/tests/test_s23_engagement_docs.py
@@ -5,0 +6 @@ The expected names and numbers are literals of the contract, not values that the
+import json
@@ -84 +85,2 @@ def test_e110_each_engagement_exception_sentence_names_its_method():
-        assert 'The volume method' in sentence or 'The recent module' in sentence, sentence
+        # S23-D10 (2): the method is named in the same sentence, not in the next one.
+        assert 'The volume method' in sentence or 'engagement method' in sentence, sentence
@@ -99,0 +102,12 @@ def test_e111_each_old_sentence_names_the_installed_method_or_the_coded_negative
+def test_ac14_the_state_cell_of_each_s23_traceability_row_names_s23_installed():
+    """S23-D10 (3): FR-C02, PROP-33 and R2-STREAM name S23 as installed in the "Installed foundation" cell; the JSON mirrors agree."""
+    rows = {line.split(' | ')[0].removeprefix('| '): line.split(' | ') for line in read('implementation-roadmap/traceability.md').splitlines()
+            if line.startswith('| ')}
+    assert rows['ID'][2] == 'Installed foundation'
+    trace = {row['id']: row for row in json.loads(read('implementation-roadmap/traceability.json')) if isinstance(row, dict) and 'id' in row}
+    built = json.loads(read('implementation-roadmap/source/plan_source.json'))['built_foundations']
+    for key in ('FR-C02', 'PROP-33', 'R2-STREAM'):
+        state = rows[key][2]
+        assert re.search(r'S23 installs the matched-age (native )?engagement method', state), (key, state)
+        assert trace[key]['foundation'] == state == built[key], key
+
--- a/tests/test_s23_engagement_limits.py
+++ b/tests/test_s23_engagement_limits.py
@@ -117,0 +118,8 @@ def test_e24_an_incomplete_live_window(stack, tmp_path):
+def test_e24_d10_an_incomplete_live_window_with_no_recorded_retrieval_time(stack, tmp_path):
+    # S23-D10 (1): with no recorded `retrieved_at`, each live member has an unknown time as well.
+    env = Engagement(stack, tmp_path)
+    b, w = env.live_pair()
+    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{returned_records}','4') - 'retrieved_at' WHERE id=%s", w)
+    assert assess(env.owner(version=LIVE_PAGE), w, b)['limitations'] == ['collection_incomplete', 'measurement_time_unknown']
+
+
```

Checks (all database commands through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`; no full pytest run, as the ticket says):
- Focused: all 15 `tests/test_*docs*.py` files, `tests/test_s20_enablement.py`, `tests/test_graph_docs.py` and `tests/test_s23_engagement_limits.py`: 559 passed.
- `tools/check_docs.py`: "Documentation links, physical ERD coverage and instruction symlinks passed." and "Documentation freshness passed."
- `check.py --static --base HEAD` at `beada6f7`: exit 0. ruff "All checks passed!"; mypy stage 0 changed files (no Python file under `src/` or `tools/` changed); "Contracts: 11 kept, 0 broken."; docs pass; "Client catalogs passed: 4447 keys in EN/KO"; Node 993 tests, 993 pass, 0 fail, 0 cancelled.
- Recorder `--base 4daf748fb05e375a93d1c20d00dddacedb2e85ce --label S23-gf1` at `beada6f7`: `.scratch/pilot-roadmap/harness/check-records/beada6f7085a-1798310642557591000-775ed35925c645c0ba9e398a34876818.json`. `CHECK_FAILED`, exit 1, at the guard. `valid` true, `source_unchanged` true. Diagnostics: 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE (the same as at `ad94f8d5`).
