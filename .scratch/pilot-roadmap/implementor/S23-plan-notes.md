# S23 plan notes (implementor2)

Status: plan, written at `a5e01948` on `integration/pilot-roadmap-b` (S19, S20, S21 and S22 installed; S26 and S30 only on coord and not used). The contract is `contracts/S23-contract.md`. This file holds the reasons, the options and the questions. The contract states the recommended option of each question; an Answerer decision replaces it.

## 1. What the spec asks, in short

- A new quantitative method: native engagement (likes) of distinct X posts, compared between a baseline window and a detection window, only for posts whose measurement age is in one configured age band (S23 §Scope, §Owners).
- Metric, age band, minimum sample, missing-value policy and thresholds are configured and versioned. No default threshold.
- Live X: the measurement age is `metrics_retrieved_at − published_at`, an upper bound, labelled young-age engagement. This version is registered only under an accepted W02 (accepted, D8). The rejected-decision configuration gives `measurement_time_unknown` (S23-A05).
- Source-free alert/history integration, M1 and chart integration, runtime component (S09 list) and configuration section (S02).
- No six-hour re-measurement, no implicit read-side refresh (S23 §Scope, §Owners).

## 2. Facts of the installed code that drive the design (measured by reading the code at `a5e01948`)

- The live route (`src/smi_monitoring/polling/route.py:163-164`) writes `captured_at=None` and `metric_measured_at=None` for each capture and maps only `like_count`, `repost_count` and `reply_count`. `view_count` is never mapped. So a live capture has no per-capture measurement time; only the window receipt time `metrics_retrieved_at` (S19 `receipt_projection`, `recent/sample.py:20-49`) exists, as an upper bound.
- An offline fixture capture can carry `metric_measured_at` (column of `recent_x_observations`, `recent/schema.sql:41-61`). `body.metrics` holds the four names of `recent/route.py:16-21`, integers 0 to 10^15.
- `window_readable` checks `captured_at`, `published_at` and `imported_at` for damage, but not `metric_measured_at` (`recent/documents.py:58`). S23 reads `metric_measured_at`, so S23 must treat a damaged value of it as damage (contract AC3, rows E30-E31). The recent owner owns this predicate; S23 extends it there and does not copy it (lesson IMPLEM-021).
- The S11 capability `x-recent-search` has `metrics=('x_public_like_count','x_public_reply_count','x_public_repost_count')` and `time_semantics` `measured_at: unknown` (`src/smi_ingestion/adapters/capabilities.py:89-94,159-164`).
- The history owner already declares `matched_age_likes` (unit `likes`) with no method (`history/store.py:45`), and the point has `measurement_age_seconds`. S23 registers this key. This is the reason for the recommendation of Q2 (likes only).
- The volume owner pattern (`alerts/store.py`): source-free storage, pair digest, request digest, replay rules, `_comparability` limitations, live-page evaluator, alert row and notification only for `significant_change`. S23 copies the pattern into a new owner and reuses the shared comparability rule by a call, not a copy (IMPLEM-021): `_comparability` moves to a function that both owners call, or the engagement owner imports it.
- M1 code is two-way (`volume` else `controversy`) at about 12 places in `monitoring_reads.py` and at about 15 places in the client (explorer list in §6). S23 changes each place to a three-way table (`METHODS` map), not a third `else`.
- The inbox (`inbox_views.py:16`) labels by `kind == 'semantic'`, else "X volume alert". The page is installed English HTML; S23 adds one label, "X engagement alert", for `kind == 'engagement'`.
- The runtime has the closed list `COMPONENTS = ('schedule','tasks','polling','volume','maintenance')` (`src/smi_runtime/codes.py:17-22`) and runs only volume detection (`runtime.py:437-463`).
- Configuration: `[monitoring]` allows only `volume` and `controversy` (`configuration/settings.py:345-350`).
- Protected paths (`tools/h1/git_inputs.py:143-157`): the AGENTS.md/CLAUDE.md files only. `settings.py`, `runtime/codes.py` and `runtime.py` are not protected paths of the recorder. The spec says that these extensions "change protected files"; the contract keeps the owner sign-off at close (spec text) and flags the AGENTS.md changes as protected.

## 3. Interfaces of S19, S20, S21 and S22 that S23 uses

S19 (recent and alerts):
- `smi_monitoring.recent.sample.receipt_projection(window)` → `collection_saturated`, `metrics_retrieved_at`, `retrieval_bound_seconds`.
- `smi_monitoring.recent.sample.live_page_sample(window)` → `complete_sample | saturated_sample | incomplete | not_live`.
- `smi_monitoring.recent.documents.window_damaged(window, policy)`, `window_readable`, `capture_readable`, `observation_document` (`metric_measured_at`, `metric_definitions`).
- `RecentMonitoring.snapshot(connection, *, reconcile)`, `RecentSnapshot.window(...)`, `window_facts`, `validity()`, `policy`, `allows`.
- The shared live-shaped fixture builder of S19 (tests: `tests/test_s19_*` support) for S23-A05.
- `smi_monitoring.alerts.store` comparability rule (`_comparability`, limitations `*_incomparable`, `*_unrecorded`, `native_publication_incomparable`, `topic_incomparable`, `windows_incomparable`, `baseline_missing`) and codes `alerts/codes.py`.

S20 (M1):
- `smi_review.monitoring_reads`: `MonitoringReads`, `METHODS`, `M1_REASONS` (53), `m1_fault`, `SHAPES`, MR1 `_methods`, MR7 `assessments` (`?method=`), MR8 `assessment` (`/monitoring/assessments/{method}/{id}`), MC5/MC6 commands, `receipt`, `RECEIPT_KEYS`, `result_statement` (ten items), `method_data`, `comparison_data`, `window_data`, the unreadable marker `{state: unreadable, code: monitoring_value_unreadable}`, `compose_governed` with frontier key `recent_x`.
- `smi_review.app.MONITORING_ADDRESS` (shell addresses), `views.monitoring_shell`.
- Inspector kinds `monitoring_window` and `monitoring_alert` (`static/client/monitoring.mjs:424-425`, `workspace.mjs:266-276`).
- Client: `monitoring.mjs` (`METHODS`, route kinds, panels), `monitoring-form.mjs` (actions `assessVolume`, `assessControversy`), `monitoring-display.mjs` (`MONITORING_MAPS`, prefixes `monitoring.<name>.`), the checker `tests/client/monitoring-form-check.mjs`.
- Catalog keys `monitoring.outcome.*`, `monitoring.methodName.*`, `monitoring.methodVersion.*`, `monitoring.reason.*`, `monitoring.limitation.*` (with the M1 maps), `monitoring.component.*`, `monitoring.statement.*`.

S21 (history):
- `MonitoringHistory.register(method_key, version, read_points, *, unit)`, `metrics()`, `valid_point`, `DECLARED['matched_age_likes']`, codes `POINT_REASONS`, `BOUNDS`, `COMPARISON_STATES`.
- MR10 `GET /monitoring/topics/{topic_key}/history?metric=` (`history_reads.py:96-98`).
- Client `monitoring-history-view.mjs` (`ASSESSED`), `monitoring-history-display.mjs` (`monitoring.historyMetric.*`, `historyVersion.*`, `historyUnit.*`, `historyDefinition.*`, `historyComparison.*`, `historyMetricReason.*`).

S22 (M2):
- `smi_review.investigation_reads.METHODS = {'volume','controversy'}`, IR1 route with `{method}`, `M2_REASONS` (17). S23 does not add `engagement` here (Q8, option A): IR1 and IC1 with method `engagement` stay 404 `monitoring_alert_not_found`, unchanged.
- The context owner `alert_kind` CHECK (`quantitative`, `semantic`) stays unchanged.

S11 and S09, S02:
- `smi_ingestion.adapters.capabilities` `RouteCapability.metrics`, `REGISTRY_VERSION`, the `x-recent-search` entry.
- `smi_runtime.codes.COMPONENTS`, `LocalRuntime._volume` pattern.
- `smi_review.configuration.settings` `[monitoring]` table parser, `composition.py:87-88`, `app.py:96-99,233`.

## 4. Design (recommended options)

- New owner `smi_monitoring/engagement/` with `EngagementAlerts`, its own three tables, `codes.py`, `method.py` (the pure statistic and decision) and `AGENTS.md`. It mirrors the volume owner and the semantic owner: there is no method registry in the code, and S23 does not add one (Laziness: the third owner follows the two installed owners; a registry would be a refactor of two working owners).
- Pure core: `method.py` computes the per-window sample and the decision from plain values (Boundary Discipline: guards at the window read; the core trusts typed values). The store does I/O and storage.
- Statistic: the median of the configured metric over the distinct posts in the age band. Decision: `significant_change` when detection ≥ baseline + `minimum_increase` and detection ≥ `minimum_ratio` × baseline, else `no_change` (Q1). No significance test (Q4).
- Age band: a post counts when |age − `reference_age_seconds`| ≤ `age_tolerance_seconds` (Q3). Each window needs at least `minimum_sample_posts` posts in the band.
- Saturated window: not assessable, `collection_saturated`, in both windows (Q5). A median of a page subset gives no lower bound, so W02 rule 3 (lower-bound crossing claim only) gives no claim for a median.
- Missing values: `missing_value_policy` `exclude` (the post is out and counted) or `withhold` (not assessable, `metric_value_missing`) (Q6). No default: the key is required.
- Measurement time: v1 needs `metric_measured_at` on each member; a null value gives `measurement_time_unknown` for the window. The live-page version uses `metrics_retrieved_at` for live windows (Q7).
- Definition is constructor configuration from `[monitoring.engagement]`, not a call argument (Q9). The spec's proposed signature has `MetricDefinition` as an argument; M1 forbids a payload threshold or method, and the runtime has no source of a per-call definition. The pinned method document holds the definition, so each assessment states it.
- Source-free storage: method document (definition + version), outcome, limitations, input digest, window references. The comparison is computed again from the current windows; a changed input digest or lost support gives no comparison values (S23 §Failure).
- M1: `METHODS` becomes three entries; MR7 and MR8 accept `engagement`; one new command MC7 `POST /monitoring/assessments/engagement`; MR1 `methods.engagement` with a readiness state. One new reason `engagement_definition_unconfigured` (M1_REASONS 53 → 54). The other refusals reuse the generic volume codes (`monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`) because their text is not volume-specific; this keeps the reason set small (Q10).
- Screen: new shell addresses `/monitoring/engagement-assessments` and `/monitoring/engagement-assessments/{id}` (the list and the detail of MR7/MR8, as the installed volume and semantic pages). The engagement notification links to the detail address of its assessment (Q8). The chart gets the `matched_age_likes` series.
- Runtime: component `engagement`, request ID `runtime-engagement:{version}:{detection}:{baseline}`, after the volume step for the same new window.
- No page, route or form is retired. No parity rows (rule 2 does not apply); the contract says so.

## 5. Model checker (rule 1)

S23 adds no new client reducer. It adds one action kind, `assessEngagement`, to the installed M1 command reducer (`monitoring-form.mjs`), which already has a committed checker (`tests/client/monitoring-form-check.mjs`). The action uses the same rules as `assessVolume` (pending command, request ID reuse on retry, unknown result, refusal). The contract (AC12) asks: the checker enables `assessEngagement` in its default budget; each M1 command rule that names the command kinds gets a positive oracle for the new kind; one mutation per such rule for the new kind; the cost report; the table of offered controls per reached state for the engagement views; and the focus rows for the new controls. The history chart has no reducer change beyond a new series key in a closed map; its checker (`monitoring-history-check.mjs`) gets the series key in its metric selector event.

## 6. Existing tests that S23 changes (listed before the risk flags, rule 3)

Each needs a contract-table entry and owner approval before the edit (QUESTION first at implement time if any other edit is needed). Found by the explorer read and by `git grep` at `a5e01948`:

1. `tests/test_s20_monitoring_routes.py:72-84` — exact ordered list of 15 M1 (method, path) pairs → 16 with MC7; `routes[:9]` reads stay 9.
2. `tests/test_s20_monitoring_routes.py:99-100` — `len(M1_REASONS) == 53` → 54.
3. `tests/test_s21_history_routes.py:21` (line after S22-Q1) — 22 `/monitoring*` patterns → 23.
4. `tests/test_s20_client_display.py:28-62,103-110` — client maps equal owner sets: `methodName` gains `matched_age_native_engagement`; `methodVersion` union gains the two engagement versions; `component` `{'polling','volume'}` gains `engagement`; outcome union unchanged (engagement reuses the three volume outcomes); `M1_REASONS` count at :104.
5. `tests/test_s20_docs.py:128` — doc text "`M1_REASONS` (53 codes)" → 54.
6. `tests/test_s21_docs.py:101,104` — "stays at 53 codes" → 54.
7. `tests/test_s21_history_read.py:117` — M1_REASONS count 53 → 54.
8. `tests/test_s21_client_display.py:28-34` — `len(versions) == 2` (non-null history versions) → 3.
9. `tests/test_s21_history_points.py:24,136,140-147` — the key list stays; the stub registration of `matched_age_likes` on a bare `MonitoringHistory` stays valid (the app registers the series, not the class constructor). Expected: unchanged; listed because the app now registers the key.
10. `tests/client/monitoring-history-values.mjs` (recorded MR10 answers; `matched_age_likes` `unavailable`/`method_not_installed`) and `tests/test_s21_client_values.py` (regenerates and compares) — the recorded answers change when the app registers the series.
11. `tests/client/monitoring-history.test.mjs:246` — the `method_not_installed` text for `matched_age_likes` → the series is available.
12. `tests/test_runtime_health.py:197`, `tests/test_runtime_config.py:48,171`, `tests/runtime_support.py:33`, `tests/test_runtime_tick.py:600` — the closed component list gains `engagement`.
13. Catalog text `monitoring.historyDefinition.matched_age_likes` (EN 3755 / KO 8124, "No method is installed …") — the text changes; tests that pin it by value: `tests/client/monitoring-history.test.mjs` (to be checked by line at implement time).
14. `tests/test_graph_screen.py:467-479` (`STATIC_FILES`, exact tracked client file set), `tests/test_s21_client_display.py:18`, `tests/test_s21_docs.py:157`, `tests/client/monitoring-history.test.mjs:430` — only if S23 adds a client file. The design adds no client file (changes in `monitoring*.mjs`); expected unchanged.
15. `tests/test_s20_retirement.py:194`, `tests/test_s22_commands.py:35,97`, `tests/test_s22_reads.py:38` — method lists `['volume','controversy']` for M2. S23 keeps M2 at two methods (Q8): unchanged.
16. Settings tests that pin the `[monitoring]` allowed keys (`volume`, `controversy`): to be found by `git grep "('volume', 'controversy')" tests/` at implement time; expected one entry.

## 7. Questions (numbered; the Answerer decides)

S23-Q1 — Statistic and decision rule.
- A (recommended): median of the configured metric over the distinct posts in the age band of each window; `significant_change` when detection ≥ baseline + `minimum_increase` and detection ≥ `minimum_ratio` × baseline (integer comparisons on 2× medians); else `no_change`.
- B: mean of the metric (sensitive to one viral post).
- C: the share of posts above a configured metric value.
Recommendation: A. S23-A01 names the median; the median is robust to one large post.

S23-Q2 — Metric set.
- A (recommended): `like_count` only in this version (the definition still names platform `x`, native name `like_count` and unit `likes`). The history series is the declared `matched_age_likes`.
- B: any of `like_count`, `repost_count`, `reply_count` (not `view_count`: the live route does not map it), one per definition; the history series only for likes.
Recommendation: A. The live route maps likes, the S11 capability has likes, and S21 declared only the likes series. B adds three series questions for no pilot need.

S23-Q3 — Comparability rule of measurement age.
- A (recommended): per post. A post counts when |age − `reference_age_seconds`| ≤ `age_tolerance_seconds`. Both windows use the same band.
- B: per window. The median ages of the two windows differ by at most the tolerance; all posts count.
Recommendation: A. "Never pool snapshots of incompatible ages" holds per post only in A.

S23-Q3b — The tolerance bound "bounded by cadence and indexing delay" (S23 §Scope).
- A (recommended): an assessment check. When `age_tolerance_seconds` > topic `cadence_minutes` × 60 + `indexing_delay_seconds` (configured) for either window, the result is not assessable with `age_tolerance_exceeds_cadence`.
- B: a configuration check only against fixed bounds (no topic value).
Recommendation: A. The cadence is a topic setting, so only the assessment can see it.

S23-Q4 — Significance policy.
- A (recommended): `configured_threshold_signal` (no statistical test), as the volume method; the uncertainty text says that a sample comparison does not establish population growth.
- B: a permutation test with a configured alpha.
Recommendation: A. Samples are at most 100 posts per window (max_records), live pages 10; a test gives no useful power and would add an untested statistical claim.

S23-Q5 — Saturated windows under the live-page version.
- A (recommended): a saturated detection or baseline window is not assessable with `collection_saturated`.
- B: follow the volume rule (a saturated detection may cross).
Recommendation: A. A median of a page subset is not a bound, so W02 rule 3 permits no claim.

S23-Q6 — Missing-value policy values.
- A (recommended): `exclude` (the post is out of the sample; `missing` counts it) or `withhold` (any missing value in the band makes the window not assessable with `metric_value_missing`). The key is required; no default.
- B: only `withhold`.
Recommendation: A, as the spec lists a "missing-value policy" in the definition.

S23-Q7 — Measurement time when the capability is absent.
- A (recommended): v1 needs `metric_measured_at` on each member of both windows; any null gives `measurement_time_unknown` (not assessable). The live-page version uses `metrics_retrieved_at` for a `complete_sample` live window and the v1 rule for a `not_live` window. The configured metric must be in the S11 capability `metrics` of the window route when the route is in the registry; else `metric_capability_absent`.
- B: v1 excludes the posts with no measurement time and counts them.
Recommendation: A. A missing timestamp withholds a spike claim (S23 §Failure).

S23-Q8 — Where the engagement alert opens, and M2.
- A (recommended): the notification links to `/monitoring/engagement-assessments/{assessment_id}` (the M1 detail view with both windows); M2 (investigation) stays at two methods.
- B: a new M2 alert view `/monitoring/engagement-alerts/{alert_id}` with investigations; needs a context schema change (`alert_kind`), a new M2 not-found reason (M2_REASONS 17 → 18) and S22 test edits.
Recommendation: A. The spec asks for alert details with both windows; investigation of engagement alerts is not in S23 §Scope.

S23-Q9 — Where the definition comes from.
- A (recommended): constructor configuration from `[monitoring.engagement]`; the pinned method document holds it.
- B: a call argument as the spec's proposed signature; the M1 command and the runtime still take it from configuration.
Recommendation: A. The spec says its names are proposals for review; M1 forbids payload method values.

S23-Q10 — Refusal reasons of MC7 and MR8 engagement.
- A (recommended): reuse `monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit` and `monitoring_detection_request_limit`; add `engagement_definition_unconfigured` (M1_REASONS 54).
- B: four new engagement codes plus the unconfigured code (M1_REASONS 58).
Recommendation: A.

S23-Q11 — Runtime order.
- A (recommended): the engagement step runs for each new complete supported window after the volume step, with the previous window as baseline, as volume does; a refusal is recorded as the component state and does not stop the volume step.
- B: a separate schedule for engagement.
Recommendation: A.

S23-Q12 — The history point of a window that does not meet the sample rule (below the minimum sample in the band, saturated, incomplete, or a measurement time unknown).
- A (recommended): value null with the installed point reason `assessment_not_usable`; no new point reason (the S21 closed set `POINT_REASONS` stays).
- B: a new point reason per cause (`sample_below_minimum`, `measurement_time_unknown`), which changes `POINT_REASONS`, the S21 client maps and their pinned tests.
Recommendation: A. The MR8 limitations of the assessment give the cause; the chart only needs to show that no value exists.

## 8. Things I checked and ruled out

- A method registry for the three owners: not needed; the installed owners have none, and the M1 code becomes table-driven at its own boundary.
- Re-measurement: out of scope (S23 §Scope).
- Pooling of metrics: impossible by construction (one metric per definition) and tested by rows that mix names (A02).
- C1 (text) and C7 (launchers): S23 matches no human text and launches no program.

## 9. Lane and size

Full lane: migration (three new tables), public `/api/v1` change (MC7, MR7/MR8 values, MR1 key), protected AGENTS.md files, runtime and configuration closed lists. Expected product diff: about 1,500 to 2,200 lines (owner 500, M1 and history 300, client 400, catalogs 200, docs 200, runtime and configuration 150).
