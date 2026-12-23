# S20 contract

Lane: full — public /api/v1 change, protected files, method enablement, size L.

Status: plan. Checked against `f42c03f8` (S10, S16, S18 and S19 installed). Source spec: `implementation-roadmap/specs/20-monitoring-workspace.md`, cited as "S20 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization"). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Decision draft: `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, cited as "W02 draft". The marks S20-Q1 to S20-Q10 name the open questions of `implementor/S20-plan-notes.md`; each marked text is the proposed value until the answer. ADR 0004, 0020, 0021 and 0022 stay in force. ADR 0019 and ADR 0023 stay in force with the text changes of AC17.

## Objective

In one M1 screen, a marketer configures and explicitly activates an independent topic and inspects its windows, alert history and original alert evidence. M1 composes the installed recent, polling, alert, semantic and snapshot monitoring owners. The screen needs no campaign and no populated KB. It shows saturation, receipt-time bounds and live-page method outcomes. Saving topic settings grants no recurring live authority. (S20 §User outcome, §Scope, §UI, §Invariants)

## Definitions used by this contract

- **Owners**: recent owner `RecentMonitoring`; polling owner `RecentPolling`; volume owner `QuantitativeAlerts`; controversy owner `SemanticAlerts`; snapshot owner `MonitoringStore`. **Runtime health read**: `GET /api/v1/runtime/health` (S16, unchanged). **Capability read**: `GET /api/v1/source-capabilities/x-recent-search` (S11, unchanged).
- **M1 adapter**: new module `smi_review/monitoring_reads.py`, class `MonitoringReads`. It calls only the five owners. It holds no SQL. It registers each route through `decisions.reply.read` or `decisions.reply.command` with one `ReplyShape` for each read (`SHAPES`).
- **Topic key**: `[a-z0-9_-]{1,80}`. **Method name** (`method`): `volume` or `controversy`.
- **Settings**: exactly `query`, `cadence_minutes`, `window_minutes`, `max_records`, `retention_hours`, `source_policy_id`. The owner rules at `f42c03f8` stay: `query` 1–200 code points after `str.strip()` and no U+0000; `cadence_minutes` 1–1,440; `window_minutes` 1–10,080; `max_records` 1–100; `retention_hours` 1–720; `source_policy_id` a string that names a stored policy.
- **Policy**: a stored source policy context. S20 has no command that writes a policy, a native withdrawal or a method threshold (S20-Q5).
- **M1 reads** (GET, `/api/v1`, `Route.reasons` set):
  - MR1 `GET /monitoring/topics`: the topic list, defaults, policy contexts, method configuration. No query key.
  - MR2 `GET /monitoring/topics/{topic_key}`: one topic with revisions, activations, attempts, last collection and actions. No query key.
  - MR3 `GET /monitoring/topics/{topic_key}/windows`: a page of windows. Query keys `cursor`, `limit` (1–100, default 25).
  - MR4 `GET /monitoring/topics/{topic_key}/captures`: a page of retained captures. Query keys `cursor` (decimal 0–20,000), `limit` (1–100, default 25). Governed.
  - MR5 `GET /monitoring/windows/{window_id}`: one window and a page of its members. Query keys `cursor` (decimal 0–100), `limit` (1–100, default 25). Governed.
  - MR6 `GET /monitoring/captures/{observation_id}`: one capture. No query key. Governed.
  - MR7 `GET /monitoring/assessments`: a page of the assessment history of one method. Query keys `method` (required), `topic` (a topic key), `cursor`, `limit` (1–50, default 25).
  - MR8 `GET /monitoring/assessments/{method}/{assessment_id}`: one assessment. No query key. Governed.
  - MR9 `GET /monitoring/snapshots`: the newest 50 snapshot investigations. No query key.
  - Each ID is a canonical lowercase UUID. MR1, MR2, MR3, MR7 and MR9 are source-free.
- **M1 commands** (POST, `/api/v1`, CSRF and Origin required). Body keys: `request_id` (canonical lowercase UUID), `payload` (object) and, for MC1, MC2 and MC4, `expected_head` (integer 0–2,147,483,647: the topic version). No other key.
  - MC1 `POST /monitoring/topics/{topic_key}/revisions`: payload exactly the settings. `expected_head` 0 creates the topic. Owner call `configure`.
  - MC2 `POST /monitoring/topics/{topic_key}/activation`: payload exactly `first_window_end` (string) and `confirmed` (must be `true`). Owner call `activate(..., refuse_attempted=True)`.
  - MC3 `POST /monitoring/topics/{topic_key}/pause`: payload exactly `activation_id` (canonical lowercase UUID). Owner call `deactivate(..., activation_id=...)`.
  - MC4 `POST /monitoring/topics/{topic_key}/collections`: payload exactly `window_end` (string). Owner call `poll(..., expected_version=...)`.
  - MC5 `POST /monitoring/assessments/volume`: payload exactly `detection_window_id` (UUID) and `baseline_window_id` (UUID or null). Owner call `QuantitativeAlerts.detect`.
  - MC6 `POST /monitoring/assessments/controversy`: payload exactly `window_id` (UUID). Owner call `SemanticAlerts.detect`.
- **Request identity**: the owner request ID is `m1:configure:<request_id>` (MC1), `m1:activation:<request_id>` (MC2), `m1:volume:<request_id>` (MC5) and `m1:controversy:<request_id>` (MC6). MC3 is idempotent by `activation_id` and MC4 by topic and window end (owner rule); their `request_id` is required and not stored (S20-Q4).
- **M1 receipt**: `{status, topic_key, version, activation_id, window_id, assessment_id, alert_id, outcome}`. `status` is one of `configured`, `activated`, `paused`, `collected`, `assessed`, `duplicate`. Keys with no value are null. A receipt holds no query text and no source value.
- **Polling state** (`polling_state` of MR1 and MR2, one server function):
  - `not_activated`: the topic has no activation.
  - `paused`: it has an activation and no enabled activation.
  - `reactivation_required`: the enabled activation names another topic version than the current one, or its stored configuration differs from the installed polling configuration.
  - `interval_blocked`: the enabled activation is current, and its `next_window_end` has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected`.
  - `active`: every other enabled activation.
  - The first matching line in the order `not_activated`, `paused`, `reactivation_required`, `interval_blocked`, `active` applies.
- **Next boundary** (`suggested_first_window_end`): the smallest instant later than `now` that is a multiple of `cadence_minutes` from the UTC epoch and has no attempt of this topic. `now` is the owner clock value of the read.
- **Activation blockers** (`activation_blockers`): the ordered list of codes that MC2 returns now for the current version and the next boundary, from the same owner validators: `monitoring_poll_already_active`, `recent_x_collection_not_permitted`, `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`, `monitoring_poll_activation_limit`.
- **Actions** (`allowed_actions`; each needs the monitoring operator role): `configure_topic` (MR1; MR2 when the topic has fewer than 100 revisions); `activate_topic` (MR2; `activation_blockers` is empty); `pause_topic` (MR2; an enabled activation exists); `collect_offline` (MR2; an offline route is composed and the policy permits process and retain); `assess_volume` (MR1, MR2; a volume threshold is configured); `assess_controversy` (MR1, MR2; a controversy threshold and a model route are configured).
- **Sample kind** of a window, from the stored `acquisition.synthetic`: `true` gives `synthetic_sample`, `false` gives `live_page_sample`, another value gives the M1 unreadable value.
- **Count bound**: `exact` or `lower_bound`. For volume it is the stored rule `detection_count_bound` of the owner comparison; a comparison without that key is `exact`. For controversy it is `lower_bound` when the window class is `saturated_sample`, else `exact`.
- **Validity port**: each governed owner read returns `validity` `{checked_at, frontier, expiries}`. `checked_at` is one value of the owner clock, taken after the recent workspace lock; the same value decides reconciliation, permission and expiry in that read. `expiries` holds the `expires_at` of each policy that the read used and that permits the purpose, and the `retain_until` of each capture with an available body that the shown values depend on. `frontier` is the lowercase hex SHA-256 of the canonical JSON of the ordered member states (`observation_id`, body present, `purged_reason`, `retain_until`) and of the stored text of each policy that the read used.
- **M1 unreadable value**: `{state: "unreadable", code: "monitoring_value_unreadable"}`, for a stored value of a wrong type, a number outside its bound, an integer of more than 4,300 digits, a time that the reader cannot convert, or stored JSON deeper than 32 levels.
- **M1 reasons** (closed list `M1_REASONS`, the `error.reason` of an M1 route; 49 codes):
  - 404 `not_found` (6): `monitoring_topic_not_found`, `monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found`, `monitoring_semantic_assessment_not_found`, `monitoring_poll_activation_not_found`.
  - 409 `conflict`, retry `new-human-request` (18): `monitoring_topic_version_conflict` (carries `expected_head` and `current_head`), `monitoring_topic_request_conflict`, `monitoring_poll_activation_conflict`, `monitoring_poll_already_active`, `monitoring_poll_interval_attempted`, `detection_request_conflict`, `semantic_request_conflict`, `recent_x_capture_conflict`, `recent_x_collection_not_permitted`, `monitoring_topic_limit`, `monitoring_topic_revision_limit`, `monitoring_poll_activation_limit`, `recent_x_window_limit`, `recent_x_observation_limit`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `monitoring_semantic_assessment_limit`, `monitoring_semantic_request_limit`.
  - 409 `conflict`, retry `operator-reconciliation` (1): `monitoring_state_unreadable`.
  - 400 `invalid_request` (20): `invalid_monitoring_request`, `invalid_monitoring_head`, `invalid_monitoring_topic_key`, `invalid_monitoring_topic`, `invalid_monitoring_topic_query`, `invalid_monitoring_topic_cadence_minutes`, `invalid_monitoring_topic_window_minutes`, `invalid_monitoring_topic_max_records`, `invalid_monitoring_topic_retention_hours`, `invalid_recent_x_policy`, `monitoring_source_policy_not_found`, `invalid_recent_x_window`, `invalid_recent_x_time`, `recent_x_timezone_required`, `monitoring_activation_confirmation_required`, `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`, `invalid_monitoring_window_id`, `invalid_monitoring_cursor`.
  - 503 `configuration_required` (4): `monitoring_operator_required`, `recent_x_fixture_unavailable`, `volume_threshold_unconfigured`, `controversy_threshold_unconfigured`.
  - The listed codes map first. MC4 maps `recent_x_route_unavailable` and each code that the offline file read raises to `recent_x_fixture_unavailable`. Then another code that ends in `not_found` is 404 with reason null, another code that starts with `invalid_` is 400 with reason null, and every other code is 503 `unavailable` with reason null. A failure after the POST execution starts that is not an owner code is 503 `unavailable`, retry `unknown-external-response`, reason null.
- **M1 request errors**. The checks run in this order and only the first failure is returned:
  1. Router and shared parser (400 `invalid_request`, reason null; 403 for CSRF and Origin; 413 above 1,048,576 bytes): the S16 list of `contracts.parse_json` and `contracts.request_identity`, and a string with U+0000 or a lone surrogate.
  2. Path: a topic key outside its pattern is `invalid_monitoring_topic_key`.
  3. Body shape: a key `target`, a missing or non-object `payload`, or an `expected_head` in an MC3, MC5 or MC6 body is `invalid_monitoring_request`. An MC1, MC2 or MC4 body with no `expected_head` or with a value that is not an integer in its range is `invalid_monitoring_head`.
  4. Payload shape: a missing or extra key, or a value of the wrong JSON type, is `invalid_monitoring_request` (MC1: `invalid_monitoring_topic`). MC2 `confirmed` other than `true` is `monitoring_activation_confirmation_required`. A window ID that is not a canonical lowercase UUID is `invalid_monitoring_window_id`.
  5. Then the owner order of AC4 and AC5.
- **Existing English pages** that stay (S20-Q2): `GET /monitoring/windows/{id}`, `GET /monitoring/alerts/{id}`, `GET /monitoring/semantic-alerts/{id}`, `GET /monitoring/alert-investigations/{id}`, `GET /monitoring/promotions/{id}`, `POST /monitoring/windows/{id}/promote`, `POST /monitoring/(alerts|semantic-alerts)/{id}/investigations`, and the snapshot pages `/investigations*` and `/insights/{id}`.
- **Client modules**: `monitoring.mjs` (DOM, events, effects, inspector kinds), `monitoring-form.mjs` (pure command and form reducer), `monitoring-display.mjs` (`MONITORING_DISPLAY` and its total render function).

## Acceptance criteria

1. **AC1 — Topic reads.** (S20 §Owners, §Scope; AT §Shared contract)
   - MR1 `data`: `topics` (at most 50, by key; each `{topic_key, version, query, polling_state, last_collection}`), `topic_count`, `topics_truncated`, `defaults` (the six settings: the installed suggestions with the configured topic defaults), `policies` (at most 50, by context ID; each `{context_id, version, can_process, can_display, can_retain, revoked, expires_at}`), `policy_count`, `policies_truncated`, `methods` (`volume` and `controversy`; each `{version, threshold}`; `threshold` null when unconfigured), `monitoring_operator` (boolean), `offline_route` (boolean), `campaign_required` (`false`).
   - MR2 `data`: `topic_key`, `version`, `current` (`{version, settings, recorded_by, recorded_at}`), `revisions` (all, newest first, the same keys), `revision_count`, `revisions_truncated`, `policy` (the MR1 policy projection of the current `source_policy_id`), `polling_state`, `activations` (newest 100; each `{activation_id, topic_version, request_id, next_window_end, activated_by, activated_at, enabled, checked_at}`), `activation_count`, `activations_truncated`, `attempts` (newest 100; each `{occurrence_id, activation_id, window_end, topic_version, state, reason, operation_id, window_id, requests, bytes_read, response_status, cooldown_seconds, recorded_at}`), `attempt_count`, `attempts_truncated`, `last_collection`, `suggested_first_window_end`, `activation_blockers`, `window_count`.
   - `last_collection` is null when the topic has no window. Else it is `{window_id, window_end, imported_at, metrics_retrieved_at, collection_saturated, sample_kind}` of the window with the latest `imported_at` (then the latest `window_end`).
   - `revision_count`, `activation_count`, `attempt_count`, `topic_count` and `policy_count` are owner counts of all rows. MR1 and MR2 write no row and need no operator role.
2. **AC2 — Window and capture reads.** (S20 §Owners, §UI; S20-A01, S20-A03; docs/monitoring.md §Reopen and lifecycle)
   - MR3 `data`: `topic_key`, `windows` (newest `window_end` first, then ID; each `{window_id, topic_version, window_start, window_end, imported_at, collected_by, collection_status, sample_kind, collection_saturated, metrics_retrieved_at, retrieval_bound_seconds, activation_id, baseline_state, baseline_window_id}`), `window_count`, `next_cursor`.
   - `baseline_state` is `not_periodic` for a window with no activation, `available` when a collected window of the same topic and activation ends exactly one pinned cadence earlier (`baseline_window_id` is its ID), else `unavailable`.
   - MR5 `data`: `window_id`, `topic_key`, `topic_version`, `configuration`, `window_start`, `window_end`, `coverage`, `acquisition`, `sample_kind`, `collected_by`, `imported_at`, `collection_saturated`, `metrics_retrieved_at`, `retrieval_bound_seconds`, `sample_class` (the `live_page_sample` value), `current_permissions`, `support_permitted`, `members`, `member_count`, `next_cursor`.
   - MR4 `data`: `topic_key`, `captures`, `next_cursor`. The order is original capture time (unknown last), then ID. MR6 `data`: one capture.
   - A capture is `{observation_id, native_id, capture_id, source_reference, state, body, captured_at, published_at, metric_measured_at, imported_at, retain_until, missing_fields, policy_context_id, acquisition, metric_definitions}`. `body` is `{text, metrics}` or null. `state` is `available`, `source_withdrawn`, `retention_expired`, `source_retention_unavailable` or `permission_denied`.
   - The four times stay separate fields. `metrics_retrieved_at` is never copied into `captured_at` or `metric_measured_at`.
   - Each saved window, member and capture is reachable by following `next_cursor` from the first page.
3. **AC3 — Assessment reads.** (S20 §Owners, §Failure and recovery; S20-A01, S20-A03; AT §Shared contract, ten items)
   - MR7 `data`: `method`, `topic_key` (or null), `assessments` (newest `recorded_at` first, then ID; each `{assessment_id, alert_id, outcome, status, reason, current_support, method_version, limitations, window_id, baseline_window_id, recorded_by, actor_kind, recorded_at}`), `assessment_count`, `next_cursor`. For volume `status` and `reason` are null and `window_id` is the detection window. A row holds no count, no ratio, no excerpt and no source text.
   - MR8 `data` for both methods: `assessment_id`, `method`, `alert_id`, `notification_id`, `outcome`, `current_support`, `limitations`, `method_document`, `windows`, `recorded_by`, `actor_kind`, `recorded_at`, `result_statement`. Each window is the MR5 `data` without `members` and `next_cursor`.
   - Volume adds `comparison`: null or `{baseline_posts, detection_posts, increase_posts, ratio, count_bound}`. Controversy adds `status`, `reason`, `usable`, `support_purged`, `judgments`, `position_counts` (`{quality_concern, quality_counterposition, unresolved, count_bound}` or null), `input_observation_ids`, `input_digest`, `configuration`, `comparison` (`change_status` `not_assessed`, `baseline_window_id` null), `generated_by`, `operation_id`, `usage`, `finished_at`.
   - `result_statement` has exactly the ten keys `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness`, `limits`. Each value is built from the other fields of the same body. `market_coverage` is `unknown`.
   - When support is lost, `comparison`, `position_counts` and each judgment are null or empty, `current_support` is `unavailable`, and `assessment_id`, `alert_id`, `notification_id`, `outcome` and `recorded_at` stay (S20 §Failure and recovery).
4. **AC4 — Settings, activation and pause commands.** (S20 §Scope, §Owners, §Invariants, §Failure and recovery; S20-A02; ADR 0023)
   - MC1 owner order at `f42c03f8` stays: operator role; setting rules; the saved request (an equal replay is `duplicate` with the saved version; the same ID with another body or actor is `monitoring_topic_request_conflict`); the version (`monitoring_topic_version_conflict` with both heads); the revision limit; the policy; the topic limit. Its receipt status is `configured`. MC1 changes no activation row and no attempt row.
   - MC2 order: operator role; the saved request (`duplicate`, or `monitoring_poll_activation_conflict`); topic; window end rules; version; policy permission; live request rules; `monitoring_poll_already_active`; `monitoring_poll_interval_attempted` when the topic has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected` for `first_window_end` (S20-Q10); the activation limit. Its receipt status is `activated`. All checks after the saved request and the insert hold the recent workspace lock.
   - `activate` without `refuse_attempted` keeps its results at `f42c03f8`.
   - MC3 with the enabled activation sets `enabled` false and returns `paused`. With an activation that is already disabled it changes nothing and returns `duplicate`. With an ID that this topic does not hold it is 404 `monitoring_poll_activation_not_found`. MC3 changes no attempt, window or cost row. `deactivate` without `activation_id` keeps its result at `f42c03f8`.
   - No combined pause-and-activate command exists. No M1 command makes a provider request or runs the polling worker.
   - A refused command writes no row.
5. **AC5 — Collection and assessment commands.** (S20 §Owners; S20-A01)
   - MC4 order: operator role; topic; window end rules; an existing window for that topic and end (`duplicate` with its ID); the version (`monitoring_topic_version_conflict` with both heads); the window limit; the observation limit; the offline route; policy permission; the file read. Its receipt status is `collected`. The version check and the save hold one recent workspace lock.
   - MC5 and MC6 keep the owner order at `f42c03f8`: operator role; threshold; window IDs; windows; the saved request; the saved pair or window; the limits. Their receipt status is `assessed` with `assessment_id`, `alert_id` and `outcome`; an equal replay gives `duplicate` with the saved values.
   - One MC6 makes at most one model call. An equal replay, a new request for the same window, method and configuration, and each read make none.
   - No M1 route creates a campaign, a task, a proposal, a KB row, a topic change by detection or an external search (S20-A01; PROP-06).
6. **AC6 — Governed validity.** (S20 §UI, S20-A05; AT §Shared contract)
   - MR4, MR5, MR6 and MR8 return `content_state` `governed` through one `compose_governed` call of `monitoring_reads` with the validity port values and `request_time` equal to `checked_at`. `display_valid_until` is not later than any value of `expiries` and not later than `checked_at` plus the configured maximum age.
   - One frontier key is used: `recent_x`.
   - A read whose window, captures or assessment holds no available body stays `governed` with the source-free fields and the states.
   - A read makes no source, model or KB call. The installed removal of expired, withdrawn or denied bodies and judgments during a read stays.
7. **AC7 — Damaged stored values.** (S20 §Failure and recovery; AT §Shared contract)
   - Each M1 read answers 200 when one stored JSON document, number or time on its path is damaged, and the damaged field is the M1 unreadable value. The other fields of the body keep their values.
   - A policy document that cannot be read permits no purpose, is never reconciled and purges no body. Each capture under it has `state` `permission_denied`.
   - A topic whose current settings, or an activation whose `configuration`, cannot be read offers no `activate_topic` and no `collect_offline`. MC2 and MC4 for it are 409 `monitoring_state_unreadable` and write nothing. MC1 stays offered. `run_due` for it returns `waiting` with reason `monitoring_poll_reactivation_required` and makes no request.
   - An assessment with a damaged `method` keeps the installed `method_version_unsupported` result.
   - The result does not depend on the Python version (3.12, 3.13, 3.14): the depth check runs on the text before the decode.
8. **AC8 — Reply budget.** (AT §Shared contract)
   - Each M1 read fits 1,048,576 bytes through `reply.bounded`. MR3, MR4, MR5 (`members`) and MR7 are paged shapes. Capped lists: MR1 `topics` (identity `topic_key`) and `policies` (`context_id`); MR2 `revisions` (`version`), `activations` (`activation_id`) and `attempts` (`occurrence_id`); MR8 `judgments` (`observation_id`); MR9 `investigations` (`investigation_id`). Each capped list has its count and truncated key.
   - A value that cannot fit is the M1 unreadable value. No M1 read answers 500 for size.
9. **AC9 — Method versions of the product.** (S20 §Scope; S20-A04; W02 draft §Enablement; S20-Q1)
   - `ReviewApp` constructs `QuantitativeAlerts` with `distinct-post-volume-live-page-v1` and `SemanticAlerts` with `bounded-quality-controversy-live-page-v1`. `PilotComposition.runtime` constructs its volume owner with `distinct-post-volume-live-page-v1`. The runtime has no controversy component.
   - Without a recorded W02 acceptance, these constructions omit the argument and build version 1. The change to the live-page versions and AC17 bullets 1 and 2 are one separate commit after the recorded acceptance.
   - Each owner exports the constant `PRODUCT_METHOD_VERSION`. The two compositions pass that constant. No configuration key, environment variable, CLI flag, HTTP field or query key selects a method version.
   - The owner default for an omitted argument stays version 1. `MonitoringStore`, `AlertInvestigations` and `src/smi_review/quality/store.py` keep the omitted argument.
   - Each assessment that exists before the change keeps its method document, outcome, limitations, alert ID, notification ID and message.
   - The runtime request ID `runtime-volume:<method>:<D>:<B>` holds the new version. Each collected same-activation pair with only a version 1 result gets one new assessment (S20-Q3).
10. **AC10 — Truthful sample text.** (S20 §UI; S20-A03; POPOSAL.md:99, :160; PROP-09)
    - A window view shows `sample_kind`, `collection_saturated`, `metrics_retrieved_at` as "not later than" text, `retrieval_bound_seconds`, `sample_class`, declared coverage and market coverage unknown. A null projection shows "not recorded" text. These lines show for each window, with no control that hides them.
    - A count with `count_bound` `lower_bound` shows as "at least N", also the increase and the ratio and each position count. A count with `exact` shows as N.
    - A live page never shows the synthetic text. A synthetic sample never shows the live text.
    - `sample_class` `complete_sample` shows as one full page of the provider's recent-search results for the literal query, and not as complete coverage.
    - The kept English alert pages show "at least" before the detection count, the increase and the ratio when `detection_count_bound` is `lower_bound`. Their other text does not change (S20-Q9).
    - Each assessment view shows the ten `result_statement` items. A controversy view shows that no baseline and no change over time was assessed.
11. **AC11 — M1 screen and routes.** (S20 §UI; S20-A01)
    - The shell `views.monitoring_shell` with `[data-monitoring]` and `[data-workspace-detail]` serves `GET /monitoring/topics` (view `topics`), `GET /monitoring/topics/{key}` (`topic`), `GET /monitoring/observations/{id}` (`capture`), `GET /monitoring/assessments` and `GET /monitoring/semantic-assessments` (`assessments`, method `volume` and `controversy`), `GET /monitoring/assessments/{id}` and `GET /monitoring/semantic-assessments/{id}` (`assessment`). Each answers 200 also for an unknown or malformed ID; the screen then shows `monitoring.notFound`, and it sends no request for a malformed ID.
    - The topic view shows the settings form, the polling panel (state, activation, next interval, attempts, blockers), the last collection, the runtime health of the components `polling` and `volume` with the staleness rules of D1 (S16 AC9), the capability facets of `x-recent-search` as separate values, the window list, the capture list, both assessment histories filtered by the topic and the assessment forms.
    - `polling_state` `reactivation_required` shows the pause and then the activate steps. `interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval.
    - A window with `baseline_state` `unavailable` shows `monitoring.window.baselineUnavailable`. The volume form takes the detection window and pre-selects `baseline_window_id` when `baseline_state` is `available`; the marketer can change it or select "no baseline".
    - The topics view shows the snapshot list (MR9) with links to `/investigations/{id}` and `/investigations` (S20-Q6).
    - The screen offers a control only when `allowed_actions` holds its action. Without the operator role it shows `monitoring.operatorRequired`, and no form control is enabled.
    - The navigation entry `monitoring` keeps `href` `/monitoring/topics` and its prefix.
12. **AC12 — Inspector selection kinds.** (S20 §Scope; S20-A05)
    - `monitoring.mjs` registers the inspector kinds `monitoring_window` and `monitoring_alert` with `registerInspectorKind`. The query keys are `window=<window_id>` and `assessment=<method>:<assessment_id>`. Both kinds exist only on pages with `[data-monitoring]`. When the query has both keys, `assessment` applies. The keys `lineage`, `scope`, `turn` and `candidate` keep their order before the M1 kinds.
    - A selection pushes one history entry. `popstate` applies the URL and pushes nothing. An invalid or repeated key selects nothing and sends no request.
    - `monitoring_window` shows the MR5 read. `monitoring_alert` shows the MR8 read, the alert and notification identity when present, and a control for each of its windows that selects `window`.
    - `monitoring_window` has the link `monitoring.window.promoteLink` to `/monitoring/windows/{id}`. `monitoring_alert` with an `alert_id` has the link `monitoring.alert.investigateLink` to its kept alert page. Both link texts state that the page is in English.
13. **AC13 — Freshness.** (S20 §UI; S20-A05; AT §Shared contract)
    - Each read of an open view goes through `freshness.open`. Keys: `monitoring-topics`, `monitoring-topic:<key>`, `monitoring-windows:<key>:<cursor>`, `monitoring-captures:<key>:<cursor>`, `monitoring-window:<id>:<cursor>`, `monitoring-capture:<id>`, `monitoring-assessments:<method>:<topic>:<cursor>`, `monitoring-assessment:<method>:<id>`, `monitoring-snapshots`, `runtime-health`, `source-capability:x-recent-search`.
    - Each list view shows one page. "Next" and "First page" replace the page. No M1 lease or envelope is built from two or more reads.
    - A revalidation (timer, focus, navigation) makes one read for each open key. There is no other timer or poll.
    - A withheld, expired or failed governed view removes each governed value of that view: text, metrics, counts, excerpts, copied labels, accessible names and announcements. A language switch after that shows none of them.
    - A late response for a closed or replaced key changes nothing.
14. **AC14 — Command and form state model.** (S20 §Invariants, §Failure and recovery; S20-A02; AT §Shared contract "conflicts preserve the human's draft")
    - State facts of `monitoring-form.mjs`, one state for each topic key and one for the new topic, kept in screen memory only:

      | Fact | Start event | End events |
      |---|---|---|
      | F1 `stored` (version, settings) and `allowed` | `loaded` with a read number not below `last_read` | the next applied `loaded` |
      | F2 `edited`, `base_version` | `edit` | `loadCurrent` when its read applies; an applied `loaded` whose settings equal `edited` |
      | F3 `in_flight` `{kind, request_id, body, topic_key}` | `save`, `confirmActivation`, `pause`, `collect`, `assessVolume`, `assessControversy`, `resend`, a `keepMine` that sends | `accepted`, `duplicate`, `refused`, `conflict` or `uncertain` for that `request_id` |
      | F4 `uncertain` `{kind, request_id, body}` | `uncertain` | `accepted`, `duplicate`, `refused` or `conflict` of the resend; a `checkSaved` read that proves the effect; `discardUncertain` after a `checkSaved` read that does not prove it |
      | F5 `conflict` `{kind, current_version, keep}` | `conflict` | `loadCurrent` when its read applies; `keepMine` when its command starts; for a kind other than `save`, an applied `loaded` with version ≥ `current_version` |
      | F6 `confirming` `{version, first_window_end}` | `openActivation` | `confirmActivation`; `cancelActivation`; an applied `loaded` with another version or without `activate_topic`; `leaveTopic` |
      | F7 `check` (`idle`, `pending`, `failed`) | `checkSaved`, `loadCurrent`, `keepMine` | the end of that read; `leaveTopic` sets `idle` |
      | F8 `last_read` | the first `loaded` | never |
    - **Proof of effect** for `checkSaved`: `save`, a revision with the request ID `m1:configure:<request_id>`; `activate`, an activation with `m1:activation:<request_id>`; `pause`, that activation with `enabled` false; `collect`, a window of the topic with that end. For the two assessment kinds no read proves the effect; only `resend` or `discardUncertain` ends F4.
    - Rules (each has a positive oracle, and a mutation in the checker):
      - R1 A read with a number below `last_read` changes nothing.
      - R2 An applied read sets F1. When F2 is not dirty, it also sets `edited` and `base_version`. When F2 is dirty, both stay, and `monitoring.form.newerVersion` shows when the versions differ. Dirty means that the canonical JSON of `edited` differs from that of `stored.settings`.
      - R3 While F3 or F4 is set for a topic, no other command of that topic starts, except `resend`.
      - R4 `resend` sends the retained `request_id` and body unchanged.
      - R5 `conflict` of a save keeps `edited` and offers `loadCurrent` and `keepMine`. `keepMine` starts one MR2 read and then sends MC1 with `edited`, the version of that read and a new `request_id`, only when `allowed` holds `configure_topic`; else F5 stays with `keep` true.
      - R6 `confirmActivation` sends MC2 with the version and the end that the confirmation showed. No other event sends MC2. An `accepted` save starts no activation.
      - R7 `accepted` and `duplicate` keep an edit that the marketer made after the send.
      - R8 `leaveTopic`, `localeChanged`, `readFailed`, focus and timer events change no F2, F3, F4 or F5 fact.
      - R9 An answer for topic A changes only the state of topic A, also when topic B is open.
      - R10 No reachable state has zero controls, except while F3 or a pending F7 is set; each such state ends with the end of that request.
      - R11 An assessment command never starts by a read, a resend is never automatic, and a control starts one command for each activation.
      - R12 `collect` and the two assessment commands keep their typed or selected inputs after `refused`, `conflict` and `uncertain`.
    - Controls (`offers(state)`, one pure function; the screen and the checker read it):

      | State | Offered |
      |---|---|
      | clean, no F3–F6 | `edit`, and each command of `allowed`; no `save` |
      | dirty, no F3–F6 | the same and `save`, `loadCurrent` |
      | F3 set | `edit` |
      | F4 set, `check` `idle` or `failed` | `edit`, `resend`, `checkSaved` |
      | F4 set, a `checkSaved` read did not prove the effect, or an assessment kind | `edit`, `resend`, `checkSaved` (not for an assessment kind), `discardUncertain` |
      | F5 set for `save` | `edit`, `loadCurrent`, `keepMine` |
      | F5 set for another kind | `edit`, `reload` |
      | F6 set | `confirmActivation`, `cancelActivation` |
      | F7 `pending` | `edit` |
    - An event that the state does not offer changes nothing and has no effect.
    - Integer fields use the S16 rule `^(0|[1-9][0-9]*)$` with the setting range. A field with an error keeps its text, and `save` sends nothing.
    - While a form is dirty, `beforeunload` calls `preventDefault()`. The client uses no browser storage.
15. **AC15 — Model checker.** (S20 §UI; AT §Shared contract)
    - `tests/client/monitoring-form-check.mjs` explores each order of events of the reducer against a model owner with two topics and a second writer. The alphabet has each event of AC14, each response kind, a lost response, a response that arrives after `leaveTopic`, an older read after a newer read, a second-writer revision, activation and pause, and a language change.
    - The model computes each expected fact from the events and the rule text, not from the reducer state. An exemption cites a rule ID of AC14.
    - The checker asserts R1–R12, the F1–F8 end events, the control table in each reached state, and that each event of the alphabet occurs in at least one path.
    - `tests/client/monitoring-form.test.mjs` runs the default profile and one mutation for each of R1–R12 and for each fact F2–F7 (a dropped end event); each mutation fails the checker.
    - The default profile ends in at most 5 minutes on the managed environment. The test prints the number of states, the depth and the elapsed seconds, and `implementor/S20-report.md` records them.
16. **AC16 — Text, languages and keys.** (S20 §UI; S20-A05; UD-03)
    - Each visible text of M1 comes from `catalogs.mjs` keys `monitoring.*` in EN and KO, through `MONITORING_DISPLAY` and one total display function. Null, unreadable, wrong type and unknown code each have a catalog text. `tools/check_client.mjs` passes.
    - New registries: `smi_monitoring/alerts/codes.py` (`VOLUME_OUTCOMES`, `VOLUME_LIMITATIONS`, `VOLUME_CODES`) and `smi_monitoring/semantic/codes.py` (`CONTROVERSY_STATUSES`, `CONTROVERSY_OUTCOMES`, `CONTROVERSY_REASONS`, `CONTROVERSY_LIMITATIONS`, `CONTROVERSY_CODES`). The owners import their codes from them. The string values do not change.
    - Each value that an owner can write to a field that M1 shows has a text in EN and KO: attempt states and reasons (`RECENT_X_CODES`, `POLLING_CODES`, the cost pause codes that polling stores), outcomes, statuses, limitations, positions, capture states, coverage values, missing fields, metric names, sampling methods, sample kinds, sample classes, polling states, blockers and the 49 reasons.
    - Stored text (query, topic key, caption, excerpt, actor ID, policy ID) renders as text nodes. Source language stays unchanged. A source link shows only when `workspace.source_link` accepts it, with `rel="noreferrer"`.
    - Key rules: K1 Escape closes the open activation confirmation and puts the focus on the control that opened it. K2 Enter in a single-line field starts no command. No other M1 key handler exists. Enter and Space on a native control keep the browser behavior.
    - After each command result, a polite live region states the result one time. After an activation or a pause, the focus goes to the polling panel heading.
17. **AC17 — Recorded W02 acceptance and documents.** (S20 §Data; S20-A04; W02 draft)
    - The W02 decision file has the status `resolved`, the name of the deciding human, the date and the exact accepted scope. Its record cites the owner record file of S20-Q1.
    - ADR 0019 and ADR 0023 each get the W02 draft paragraph as a new last paragraph; their other text does not change. `docs/monitoring.md` gets the W02 draft text in place of each sentence that states that the live-page versions are not enabled.
    - `docs/local-review.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/development.md`, `docs/client-review-checklist.md` and the instruction files of Interfaces touched state the installed S20 behavior. `docs/data-model.md` keeps 97 tables.
    - `docs/client-review-checklist.md` gets a short M1 checklist for S25 or S35. Its state is "not run". It is not a completion gate.
18. **AC18 — Legacy retirement and parity.** (S20 §UI; S20-A05; S20-Q2)
    - After the parity tests pass, `POST /monitoring/topics`, `POST /monitoring/topics/{key}`, `POST /monitoring/topics/{key}/poll`, `POST /monitoring/assessments` and `POST /monitoring/semantic-assessments` answer 404 after the shared checks and write no row.
    - Removed view functions: `recent_views.configuration`, `recent_views.index`, `recent_views.topic`, `alert_views.index`, `semantic_views.index`. Kept: `recent_views.observation`, `recent_views.window`, `recent_views.promotion_result`, `alert_views.detail`, `semantic_views.detail`, `context_views.py`, `monitoring_views.py`.
    - **Parity oracle**: before the removal, the base renders are committed as `tests/fixtures/s20/legacy-<page>-<state>.html`, made by the view functions at `f42c03f8` from real owner rows, for these states: topics (operator with two topics; empty with operator; no operator; refused save with kept fields); topic (never activated and empty; active with a collected and an uncertain attempt; paused after a revision; second capture page); capture (available; withdrawn; permission denied); volume history (operator with threshold; no threshold; refused form) and assessment (crossing; not assessable with no baseline; support lost); controversy history (the same three) and assessment (usable alert; no signal; support lost; blocked).
    - One parity test for each of the 9 retired pages reads its fixtures, finds each item of the parity map in them, and asserts the M1 place with a real M1 body and the real client module.
19. **AC19 — Fixtures and stubs.** (S20 §Completion evidence)
    - `tests/client/monitoring-values.mjs` holds one recorded real response of each M1 read and command. A Python test makes the same responses from real PostgreSQL rows and compares each key, each list shape and each JSON type with the recording.
    - Live-shaped windows come from the S19 builder `save_live_window`. No test makes a provider, model or network request.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C1.1 | MC1 with `query` `Aster는`, then `Asterの新作`, then `新作Aster`; MR2 | each `configured`; `current.settings.query` equals the sent string | AC1, AC4 |
| E02 | C1.2 | Offline collection, query `aster`, posts `asterisk` and `aster 신작` | membership equals the owner rule at `f42c03f8`; MR5 members equal the `read_window` members | AC2 |
| E03 | C1.3 | MC1 with `Café` in NFC, then in NFD at the next head | two revisions; each `query` keeps its own code points | AC1, AC4 |
| E04 | C1.4 | MC1 with `query` `ＡＢＣ` | `configured`; stored and shown as `ＡＢＣ` | AC1, AC4 |
| E05 | C1.5 | MC1 with `query` `Straße`, then `İpek` | `configured`; shown unchanged; no case change in the client | AC1, AC16 |
| E06 | C1.6 | MC1 with `query` `쿠션을`, then `쿠` | `configured`; shown unchanged | AC1, AC4 |
| E07 | C1.7 | MC1 with `query` `""`, then `"   "`, then `"!!"`, then `"😀"` | 400 `invalid_monitoring_topic_query` for the first two, no row; `configured` for the last two; MR2 `activation_blockers` of the last two holds `live_x_literal_query_required` | AC1, AC4 |
| E08 | C1.8 | MC1 with `query` `-term`, then `not term` | `configured`; the query stays the literal text | AC4 |
| E09 | C2.1 | MR7 `method=volume&topic=cushion`, with 3 assessments of `cushion` and 2 of `serum` | 3 rows, all of `cushion`; `assessment_count` 3 | AC3 |
| E10 | C2.2 | MR7 `topic=cushion&limit=2`, with the 3 newest rows of `serum` and 3 older rows of `cushion` | 2 `cushion` rows and a `next_cursor`; the next page has 1 row and `next_cursor` null | AC3 |
| E11 | C2.3 | MR7 for all topics, then with `topic=cushion` | each ID of the filtered result is in the full result | AC3 |
| E12 | C2.4 | MR3 `limit` 0, 101, `+5`, `05`; MR7 `limit=51` | each 400 `invalid_request`, reason null; no owner call | AC2, AC3 |
| E13 | C2.4 | `cadence_minutes` 0 and 1,441; `window_minutes` 0 and 10,081; `max_records` 0 and 101; `retention_hours` 0 and 721; `query` of 201 code points | each 400 with the code of its field; no row | AC4 |
| E14 | C2.4 | `cadence_minutes` 1 and 1,440; `window_minutes` 1 and 10,080; `max_records` 1 and 100; `retention_hours` 1 and 720; `query` of 200 code points | each `configured` | AC4 |
| E15 | C2.5 | App with a volume threshold and no controversy threshold | MR1 `methods.controversy.threshold` null; no `assess_controversy`; MC6 503 `controversy_threshold_unconfigured`; MC5 works | AC1, AC5 |
| E16 | C2.5 | App with topic defaults `cadence_minutes` 17 and `retention_hours` 72 only | MR1 `defaults` has 17 and 72 and the installed values `cushion`, 120, 50, `offline-x` for the others | AC1 |
| E17 | C2.7 | `[review]` maximum display age 10 s; a capture with `retain_until` 5 s after `checked_at`; then 60 s after | `display_valid_until` is `checked_at` + 5 s; then `checked_at` + 10 s | AC6 |
| E18 | C2.8 | 130 windows of one topic; follow MR3 with `limit=50` | pages of 50, 50 and 30; each of the 130 IDs occurs one time; `window_count` 130 | AC2 |
| E19 | C2.8 | 120 volume assessments; follow MR7 with `limit=50` | 50, 50 and 20 rows; each ID one time (the oldest 20 are behind the installed list of 100) | AC3 |
| E20 | C2.8 | 105 attempts of one topic; the uncertain attempt of `next_window_end` is older than the newest 100 | `attempts` 100, `attempt_count` 105, `attempts_truncated` true; `polling_state` `interval_blocked` | AC1 |
| E21 | C2.9 | Feature pair: an MC1 edit while the topic has an enabled activation | `configured`; the activation row is unchanged; MR2 `polling_state` `reactivation_required`; `run_due` gives `waiting` with `monitoring_poll_reactivation_required` and sends no request | AC4 |
| E22 | C2.9 | Feature pair: live-page volume version with offline windows of 1 and 4 posts, threshold 1/3/3 | `significant_change`, `count_bound` `exact`, `sample_kind` `synthetic_sample`; same outcome as version 1 | AC9, AC10 |
| E23 | C2.9 | Feature pair: a paused and resumed topic and the runtime volume component, first window of the new activation | MR3 `baseline_state` `unavailable`; no assessment for that window; the runtime reason is `volume_baseline_unavailable` | AC2, AC11 |
| E24 | C2.10 | MR5 with 100 members, each text 4,096 × U+0001, `limit=100`; then `limit=25`; then `limit=1` | each HTTP 200 and at most 1,048,576 bytes; `next_cursor` names the last held member; the followed pages give 100 members | AC2, AC8 |
| E25 | C2.10 | MR2 with 100 revisions, each `query` 200 × U+0001 and `source_policy_id` of 100,000 × U+0001 (stored with SQL) | HTTP 200, at most 1,048,576 bytes; `version` of each held revision readable; `revision_count` 100 | AC8 |
| E26 | C2.10 | MR8 controversy with 20 judgments of 300 × U+0001 each | HTTP 200 with 20 judgments and their excerpts | AC3, AC8 |
| E27 | C2.10 | MR1 with 50 topics and 50 policies at their longest stored values | HTTP 200, at most 1,048,576 bytes; `topic_count` 50 | AC8 |
| E28 | C2.11 | Each `next_cursor` of MR3, MR4, MR5 and MR7, also when the cursor row has a damaged `coverage`, body or `method` | the next page with HTTP 200 | AC2, AC3, AC7 |
| E29 | C2.11 | MR3 and MR7 `cursor` `abc`, `""`, a cursor of a year 0001 offset time; MR4 `cursor` `20001`; MR5 `cursor` `101` | each 400 `invalid_monitoring_cursor`; no owner call | AC2, AC3 |
| E30 | C2.11 | A capture arrives between MR4 page 1 and page 2 | page 2 answers 200 and can repeat a capture of page 1; no older capture is skipped | AC2 |
| E31 | C3.1 | MC1 body nested 33 levels | 400 `invalid_request`, reason null; no row | AC4 |
| E32 | C3.2 | `smi-ingest activate-x-topic --topic cushion` (abbreviated flag) | unchanged: the installed CLI result; no row | AC4 |
| E33 | C3.3 | MC1 `cadence_minutes` as an integer of 5,000 digits; `expected_head` 2,147,483,648; `expected_head` `true`; `1.0` | 400 reason null; then `invalid_monitoring_head` three times; no row | AC4 |
| E34 | C3.4 | Topic key path `..`, `%2e%2e`, `A`, 81 characters, `쿠션` | 400 `invalid_monitoring_topic_key` for each value that reaches the route, else 404; no owner call; no file access | AC4, AC11 |
| E35 | C3.5 | MC1 empty body; missing `payload`; `payload` `[]`; `payload` without `query`; with an extra key `method_version`; duplicate key `payload` | 400 with reason null; `invalid_monitoring_request`; `invalid_monitoring_request`; `invalid_monitoring_topic`; `invalid_monitoring_topic`; null; no row | AC4 |
| E36 | C3.5 | Bodies with `actor_id`, `workspace`, `threshold`, `campaign_id`, `route`, `clock`, `source_policy` or `search_query` in the payload of MC1–MC6 | each 400; no row in any table | AC4, AC5 |
| E37 | C3.6 | A POST body of 1,048,577 bytes | 413; no row | AC4 |
| E38 | C3.7 | With SQL, set each of these to each C3.7 value: policy `document`; revision `document`; window `coverage` and `acquisition`; observation `body`, `acquisition` and `missing_fields`; activation `configuration`; attempt `acquisition`; volume `method` and `limitations`; semantic `method`, `configuration`, `limitations`, `judgments` and `usage`. Controls: 4,300 digits and depth 32 | each M1 read of that row is HTTP 200 with the M1 unreadable value (or the installed null projection of S19) in that field only; the controls decode; no 503 and no exception; same result on Python 3.12 and 3.14 | AC7 |
| E39 | C3.7 | `window_end` `9999-12-31T23:59:59-05:00`; `first_window_end` `0001-01-01T00:00:00+05:00` | MC4 and MC2: 400 `invalid_recent_x_time`; no row | AC4, AC5 |
| E40 | C3.7 | A damaged policy document for `offline-x` and a readable policy for `x-live` | captures of `offline-x`: `state` `permission_denied`, the stored `body` unchanged; captures of `x-live`: `available` | AC7 |
| E41 | C3.7 | A judgment whose `observation_id` is not an input of the row; a judgment span outside the text (SQL) | MR8 200; that judgment is the M1 unreadable value; the other judgments stay | AC7 |
| E42 | C3.9 | `acquisition.synthetic` `"false"`, `0`, `null`, absent | `sample_kind` is the M1 unreadable value; the screen shows neither sample text | AC10 |
| E43 | C3.10 | `window_end` `2026-10-28T12:00:00.` + 300,000 fractional digits + `+00:00` | 400 `invalid_recent_x_time` or `invalid_recent_x_window`; the error body has no echo of the value | AC5 |
| E44 | C3.11 | `next_window_end`, `topic_version` and `version` of one row set to 2,147,483,647 and −1 (SQL) | MR2 200; a value below 1 is the M1 unreadable value; no action `activate_topic` | AC1, AC7 |
| E45 | C3.12 | MC1 `query` with U+0000; with a lone surrogate; `source_policy_id` with U+0000 | 400 before any write; no row | AC4 |
| E46 | C4.1 | `docs/local-review.md` route tables of the retired POST routes | the tables list MR1–MR9 and MC1–MC6, the M1 shell routes and the kept English pages | AC17 |
| E47 | C4.1 | `docs/local-review.md:619` and `src/smi_review/AGENTS.md` "only trusted Python activation … grant periodic source execution" | the text states that MC2 records an activation by the named operator, and that the runtime gates and the worker stay separate | AC17 |
| E48 | C4.2 | Version labels of the product | `docs/monitoring.md`, `docs/costs.md` and both owner `AGENTS.md` files name the two live-page versions as the product versions and version 1 as the omitted default | AC9, AC17 |
| E49 | C4.3 | `docs/monitoring.md:493` "The method is the configured `distinct-post-volume-v1`" | names `distinct-post-volume-live-page-v1` | AC17 |
| E50 | C4.4 | `git grep` of `not enabled`, `W02 is open`, `not assessable until W02` in `docs/`, `src/` and `implementation-roadmap/` | each hit has the new text; `implementation-roadmap/specs/19-monitoring-depth-and-timing.md` stays a planning snapshot of S19; the trace rows FR-C02, FR-C03, OFR-C01 and R2-STREAM change in `source/plan_source.json` and the rendered files | AC17 |
| E51 | C4.5 | Each command that the changed docs sections tell a developer to run | runs one time as written with the stated result; `git status` stays clean | AC17 |
| E52 | C4.6 | Numbers in the changed docs: 97 tables, 49 reasons, 15 routes, list caps 50 and 100 | equal to the code; a docs test reads each number | AC17 |
| E53 | C4.7 | The existing tests of the Risk flags list | changed only as listed there; each other existing test passes unchanged | AC18 |
| E54 | C4.8 | "never dispatches twice", "every window", "all assessments" in the changed docs sections | each sentence names its bound (100 attempts shown, page limits, one topic and end) | AC17 |
| E55 | C5.1 | Each code of `M1_REASONS` | one emitter, one `monitoring.reason.<code>` text in EN and KO; the client map and the Python tuple are equal | AC16 |
| E56 | C5.2 | An unknown attempt reason `future_code`; an unknown outcome `x`; an unknown limitation `<script>` | `monitoring.value.unknown` text; the raw code only in `data-value`; no element is made from it | AC16 |
| E57 | C5.3 | The Python code sets and the client maps | the test reads both with one shared reader and with a near-miss control (one code removed) that fails | AC16 |
| E58 | C5.4 | Each code that `run_due` stores in an attempt `reason`, the cost pause codes included | MR2 returns it unchanged; the screen shows its text | AC16 |
| E59 | C5.5 | `activation_blockers` against MC2, for each blocker and for an unusual valid query of 200 `_` characters | the action is offered exactly when MC2 answers `activated`; each blocker equals the MC2 reason | AC1, AC4 |
| E60 | C5.6 | Each code of each set of AC16 at each field, in EN and KO | the catalog text; no code token in an element text; the visited leaves equal the `MONITORING_DISPLAY` leaves | AC16 |
| E61 | C6.1 | Callers of `configure`, `activate`, `deactivate`, `poll`, `read_window`, `history` and `notifications` in the CLI, runtime, context, promotion, quality and inbox code | results equal to `f42c03f8` for equal arguments, except the method version of AC9 | AC4, AC5, AC9 |
| E62 | C6.1 | `/inbox` with a version 1 alert and a live-page alert with a lower bound | the version 1 message is unchanged; the second message holds `at least` and `(lower bound; more provider results were not collected)` | AC9, AC10 |
| E63 | C6.2 | MR1–MR9 on a database with readable rows and no policy loss | a digest of each table is equal before and after | AC1, AC6 |
| E64 | C6.2 | Start of the application with the new constructions | no connection, no request, no row | AC9 |
| E65 | C6.3 | Each refused command of this table | a digest of each table is equal before and after | AC4, AC5 |
| E66 | C6.4 | MC4 with a missing fixture file; an unreadable file; invalid file JSON; no offline route | each 503 `configuration_required`, reason `recent_x_fixture_unavailable`; no window and no capture row | AC5 |
| E67 | C6.4 | MC6: transport raises after the dispatch | 200, `status` `assessed`; MR8 `status` `transport_uncertain`, the cost link present; an equal replay makes no second call | AC5 |
| E68 | C6.5 | A version 1 assessment of a live pair (`not_assessable`, `collection_incomplete`); then MC5 for the same pair | the old row is unchanged; a new assessment ID with the live-page version; MR7 lists both | AC9 |
| E69 | C6.5 | An assessment with an unknown stored version | stored outcome; `comparison` null; `current_support` `unavailable`; limitation `method_version_unsupported` | AC3 |
| E70 | C6.6 | MR5 for these windows: with members; with 0 members; all members withdrawn; policy revoked | the same `data` keys in each; `members` `[]` and `member_count` 0 for the second | AC2, AC6 |
| E71 | C6.7 | MR1 and MR2 of one topic at one state; MR3 and MR5 of one window | `polling_state` and `last_collection` equal; the shared window fields equal | AC1, AC2 |
| E72 | C6.8 | Owner clock 10 ms and 1 s behind the database clock, and 1 s ahead | MR5 `governed` with its data in each case | AC6 |
| E73 | C6.8 | `retain_until` equal to `checked_at` | the body is purged; `state` `retention_expired`; the read is governed and not withheld | AC6 |
| E74 | C6.9 | MC1 equal replay after a later revision; the same ID with each setting changed; the same ID by MC2 | `duplicate` with the first version; `monitoring_topic_request_conflict` each time; MC2 is a new identity | AC4 |
| E75 | C6.9 | MC2 equal replay after a pause, a revision, a policy revocation and 8 days | `duplicate` with the first `activation_id`; the activation stays paused | AC4 |
| E76 | C6.9 | MC3 for activation A after a pause and a new activation B | `duplicate`; B stays enabled | AC4 |
| E77 | C6.9 | MC4 for an existing end with an old `expected_head` | `duplicate` with the window ID | AC5 |
| E78 | C6.9 | MC5 and MC6 equal replay after the support is withdrawn | `duplicate` with the saved IDs and outcome; no model call | AC5 |
| E79 | C6.9 | Bad CSRF, a foreign Origin, and an invalid body in one request | 403 before the body error | AC4 |
| E80 | C6.10 | Two MC2 calls with different request IDs pass the lock barrier at one time | one `activated`; the other `monitoring_poll_already_active`; one enabled row | AC4 |
| E81 | C6.10 | MC4 at version 1 while an MC1 to version 2 holds the lock | after the MC1 commit: 409 with `expected_head` 1 and `current_head` 2; no window | AC5 |
| E82 | C6.10 | MC3 while `run_due` waits in the provider call | `paused`; the response is `discarded` with `monitoring_poll_authority_changed`; the attempt and its cost row stay | AC4 |
| E83 | C6.11 | The parity map | each item has its M1 place or its drop decision | AC18 |
| E84 | C6.12 | With MR2, MR3, MR5, MR8 and MR7 views open, a second writer adds a revision, a window and an assessment, withdraws a post and pauses; fire the timer and focus | each view shows the new state after one read for each key; no page load | AC13 |
| E85 | C6.12 | One lease for each governed read kind (MR4, MR5, MR6, MR8) and each result (available, no body, withheld envelope, error, expired) | the lease ends at that response's `display_valid_until`; a withheld envelope clears the view; an error keeps the view until the lease ends | AC13 |
| E86 | C6.12 | A late MR5 response for page 1 after "Next"; after another window is selected; after the view closed | no change of the shown view | AC13 |
| E87 | C6.13 | Each pair of AC14 events in both orders | AC14 rules R1–R12 hold | AC14, AC15 |
| E88 | C6.13 | Topic A save is lost; the marketer opens topic B, saves it, and returns to A | A shows `uncertain` with its text; B is saved; no request of A is sent again without `resend` | AC14 |
| E89 | C6.13 | The confirmation is open for version 1; a second writer saves version 2; the timer fires | the confirmation closes; `monitoring.activation.versionChanged` shows; no MC2 is sent | AC14 |
| E90 | C6.13 | Two tabs save different settings from version 1 | the second gets the conflict with `current_head` 2 and keeps its text; `keepMine` saves version 3 | AC14 |
| E91 | C8.1 | Fixtures of periodic windows, attempts, assessments and alerts | made by `run_due` with the simulated HTTPS boundary, `poll`, `detect` and the S19 builder; a row names the producer of each hand-made SQL row | AC19 |
| E92 | C8.1 | The client stub | its bodies come from `monitoring-values.mjs`; a removed key or a changed list shape fails the Python comparison | AC19 |
| E93 | C8.2 | Expected counts, ratios and times in the S20 tests | literals | AC19 |
| E94 | C8.3 | Each S20 assertion over a list | the test also asserts the exact length of the list | AC19 |
| E95 | C8.4 | Each expected value of this table | one assertion, and a near-miss control for the count bound, sample kind and reason rows | AC19 |
| E96 | C8.5 | After an answer to S20-Q1 to S20-Q10 that changes a value | each row that states the old value is changed before the gate | AC19 |
| E97 | C8.6 | Each key that the M1 projections read from an owner value | a test runs the real producer and asserts a non-null value equal to the owner value | AC19 |
| E98 | S20-A01 | Empty database with no catalog, campaign or KB row; offline route; MC1; MC4 for a baseline window of 1 post and a detection window of 4 posts; MC5; MC6 with a simulated model of 2 concern and 2 counterposition posts | `significant_change` with 1, 4, 3 and ratio 4; `possible_controversy`; the inspector shows method, windows and coverage; campaign, task and KB tables have 0 rows | AC1–AC5, AC11 |
| E99 | S20-A02 | Activate version 1; collect; save version 2; run the worker; MC2 for version 2; MC3; MC2 again | no request after the save; MC2 `monitoring_poll_already_active`; `paused`; `activated` with `topic_version` 2; `polling_state` `active` | AC4 |
| E100 | S20-A02 | Resume with `first_window_end` of a collected interval, and of an uncertain interval | 409 `monitoring_poll_interval_attempted`; `suggested_first_window_end` is a boundary with no attempt; one window and one attempt for each end | AC1, AC4 |
| E101 | S20-A02 | Resume with the end of a window that only the offline collection made | `activated`; the next `run_due` returns `duplicate` and moves to the next interval with no request | AC4 |
| E102 | S20-A03 | S19 builder: baseline page of 2 posts (unsaturated), detection page of 10 posts with `pagination_remaining` true; MC5 with threshold 1/3/3 | `significant_change`; `count_bound` `lower_bound`; EN text `at least 10`, `at least 8`, `at least 5`; saturation, receipt time and `live_page_sample` text shown | AC9, AC10 |
| E103 | S20-A03 | The same pair with the saturated page as the baseline; then a saturated detection below the threshold | `not_assessable`; limitation `collection_saturated`; `comparison` null; no count text | AC9, AC10 |
| E104 | S20-A03 | A saturated window; MC6 with positions 2 and 2, then with a result below the threshold | `possible_controversy` with `at least 2` for both; then `status` `succeeded`, `not_assessable`, reason `collection_saturated`, no alert | AC9, AC10 |
| E105 | S20-A04 | Construct `ReviewApp` and `PilotComposition.runtime`; construct each owner with the argument omitted | the live-page versions; version 1 | AC9 |
| E106 | S20-A04 | A `method_version` key in an MC5 or MC6 payload, a query key, a `[monitoring]` configuration key and a CLI flag | 400 `invalid_monitoring_request`; 400 or ignored by the POST route with the product version saved; the installed configuration refusal; the installed argument refusal | AC9 |
| E107 | S20-A05 | MR5, MR8, MR6 and MR4 views open; revoke the policy; fire the timer one time | text, metrics, counts, excerpts, accessible names and live-region text are gone; IDs, outcome and states stay | AC13 |
| E108 | S20-A05 | The same, then a language switch, "Next", a late response and `pageshow` | no removed value comes back | AC13 |
| E109 | K1 focus | Escape with the focus on: the confirm button; the cancel button; the first-window field in the confirmation; the control that opened it; a settings field; a window row; the inspector heading | first four: the confirmation closes, the focus is on the opening control; last three: K1 also closes an open confirmation; with no open confirmation nothing changes | AC16 |
| E110 | K2 focus | Enter with the focus on: topic key field; query field; each number field; first-window field; window-end field; baseline select | no command starts and no page load | AC16 |
| E111 | Text | Topic key, query, caption, policy ID and actor ID that hold `<img src=x onerror=1>` where the owner accepts it | shown as text; no `IMG` or `SCRIPT` element; no `innerHTML` use in the three modules | AC16 |
| E112 | S20 §UI | On the topic view select a window, then an assessment, then its baseline window; use Back three times and Forward one time | one history entry for each selection; the inspector follows the URL; `popstate` pushes no entry | AC12 |
| E113 | C3.5 | `?window=abc`; `?window=<id>&window=<id>`; `?assessment=other:<id>`; `?assessment=volume:<id>&window=<id>`; `?lineage=<task_id>&window=<id>` | nothing selected and no request for the first three; the assessment; the task lineage | AC12 |
| E114 | C6.6 | Inspector on: a window with a promotion link; an assessment with an `alert_id`; an assessment with no alert | `monitoring.window.promoteLink`; `monitoring.alert.investigateLink` to `/monitoring/alerts/{id}` or `/monitoring/semantic-alerts/{id}`; no investigation link | AC12 |
| E115 | S20-A04 | The product before the recorded acceptance of S20-Q1 | `ReviewApp` and the runtime construct version 1 owners; MC5 for a live pair gives `not_assessable`; the screen shows the limitation text | AC9 |

C2.6 not applicable: S20 has no graph or seed input.
C3.8 not applicable: S20 reads no other language.
C7 not applicable: S20 starts no external program and adds no tool.

### Parity map

Pages: T = topics, D = topic detail, O = capture, V = volume history, W = volume assessment, S = controversy history, C = controversy assessment. T with a refused save and D with a refused save or poll are the pages 8 and 9.

| Item | Legacy render at `f42c03f8` | M1 place or decision | AC |
|---|---|---|---|
| P01 | T: Heading and title "Recent X monitoring topics" | `monitoring.topics.title`; navigation label `nav.monitoring` | AC18 |
| P02 | T: "Bounded offline fixture evidence, independent of scheduled KB keywords and frozen snapshot investigations." | `monitoring.topics.independentNote`; the sample kind shows for each window. Decision: the page no longer states that all evidence is offline | AC18 |
| P03 | T: Topic link and "revision N" | topic list link `/monitoring/topics/{key}` and `monitoring.field.version` | AC18 |
| P04 | T: No text for an empty list | `monitoring.topics.empty` (added) | AC18 |
| P05 | T: Panel "Configure a topic" (operator only) | `monitoring.form.newTopic`; `monitoring.operatorRequired` without the role | AC18 |
| P06 | T, D: Field "Stable topic key" | `monitoring.form.topicKey`; fixed text on an existing topic | AC18 |
| P07 | T, D: Field "Topic settings JSON" with the six keys and the defaults | six labelled fields `monitoring.form.<setting>` with the MR1 `defaults`. Decision: the JSON entry is dropped | AC18 |
| P08 | T, D: "The source policy must already be configured by a trusted operator. Cadence is an explicit UTC epoch boundary; collection is manually invoked." | `monitoring.form.policyNote` with a select of MR1 `policies`; `monitoring.form.cadenceNote`; `monitoring.collect.manualNote` | AC18 |
| P09 | T, D: Button "Save topic revision" | `monitoring.form.save` (MC1) | AC18 |
| P10 | T, D: Refused save: the error text; key, settings, version and request identity kept | `monitoring.reason.<code>`; the fields stay; F4 and F5 of AC14 keep the request | AC18 |
| P11 | D: Link "← Topics" | `monitoring.topic.back` | AC18 |
| P12 | D: Heading: the topic key | `monitoring.topic.title` with the key as data | AC18 |
| P13 | D: "Topic revision N. Current source policy:" and the policy JSON | `monitoring.field.version`; labelled policy fields. Decision: the raw JSON is dropped | AC18 |
| P14 | D: "Revise settings" | `monitoring.form.revise` | AC18 |
| P15 | D: Field "Window end (explicit UTC cadence boundary)" with the placeholder; button "Collect bounded offline window" | `monitoring.collect.windowEnd`, the same placeholder format; `monitoring.collect.action` (MC4) | AC18 |
| P16 | D: Refused poll: the error text and the window end kept | `monitoring.reason.<code>`; the field stays (R12) | AC18 |
| P17 | D: Links "Assess volume / retained assessment history" and "Assess possible controversy / semantic history" | the two history panels and the links `monitoring.assessments.volumeLink` and `monitoring.assessments.controversyLink` | AC18 |
| P18 | D: Heading "Periodic X polling" | `monitoring.polling.title` | AC18 |
| P19 | D: "Explicit trusted operator activation and a separately authorized worker are required. Runtime defaults disable live calls. Final charges remain unknown until reconciled." | `monitoring.polling.authorityNote`, `monitoring.polling.liveDisabledNote`, `monitoring.polling.chargesNote` | AC18 |
| P20 | D: Activation line: topic revision, enabled, next window, activated by | MR2 `activations` fields with labels | AC18 |
| P21 | D: No text when there is no activation | `monitoring.pollingState.not_activated` (added) | AC18 |
| P22 | D: Attempt line: window end, state, reason or "No failure recorded" | MR2 `attempts`; `monitoring.attempt.noFailure` | AC18 |
| P23 | D: Attempt link "Original window" | control `monitoring.attempt.openWindow` that selects `window` | AC18 |
| P24 | D: Attempt link "Cost / unresolved commitment" to `/costs/{id}` | link `monitoring.attempt.costLink`, the same address | AC18 |
| P25 | D: "Bounded attempt receipt" JSON | labelled fields `requests`, `bytes_read`, `response_status`, `cooldown_seconds`. Decision: the raw JSON is dropped | AC18 |
| P26 | D: Heading "Original collection windows"; "Latest 100 windows. Empty or partial coverage does not establish market absence." | `monitoring.windows.title`; `monitoring.windows.absenceNote`. Decision: each window is reachable by pages, so the 100 text is dropped | AC18 |
| P27 | D: Window link with start and end | control that selects `window` | AC18 |
| P28 | D: Heading "Retained capture timeline"; "Distinct captures; repeated windows do not refresh source or import times. This is not a trend or alert." | `monitoring.captures.title`; `monitoring.captures.note` | AC18 |
| P29 | D: "No captures retained." | `monitoring.captures.empty` | AC18 |
| P30 | D: Link "Next captures" | `monitoring.page.next` and `monitoring.page.first` | AC18 |
| P31 | D: "Configuration history" JSON of all revisions | revision list with labelled fields. Decision: the raw JSON is dropped | AC18 |
| P32 | O, D: Heading "X post N" | `monitoring.capture.title` | AC18 |
| P33 | O, D: Link "Capture detail" | link `/monitoring/observations/{id}` | AC18 |
| P34 | O, D: Link "Source reference" | `monitoring.capture.sourceLink` | AC18 |
| P35 | O, D: "Evidence unavailable: STATE" | `monitoring.captureState.<state>` | AC18 |
| P36 | O, D: Text and "Source metrics" JSON | `body.text`; one labelled field for each metric | AC18 |
| P37 | O, D: Five times, "Unknown" for a null | five labelled times; `monitoring.value.unknownTime` | AC18 |
| P38 | O, D: "Missing fields" or "None reported" | `monitoring.capture.missingFields`; `monitoring.capture.noneMissing` | AC18 |
| P39 | O, D: "Original capture: ID · policy: ID" | labelled `capture_id` and `policy_context_id` | AC18 |
| P40 | O, D: "Acquisition and metric meanings" JSON and the metric list | labelled acquisition fields; `monitoring.metric.<name>.meaning` | AC18 |
| P41 | V: Heading "Quantitative X assessments" | `monitoring.assessments.volumeTitle` | AC18 |
| P42 | V: "Distinct native posts in explicit comparable windows. Synthetic sample thresholds do not establish independent statistical proof or complete market coverage." | `monitoring.volume.note`, with no sample kind in it | AC18 |
| P43 | V: "Configured thresholds:" JSON | three labelled threshold values | AC18 |
| P44 | V: Field "Detection window ID" | `monitoring.volume.detection`, a window selection and an ID field | AC18 |
| P45 | V: Field "Baseline window ID (empty records missing baseline)" | `monitoring.volume.baseline` with the choice `monitoring.volume.noBaseline` | AC18 |
| P46 | V: Button "Assess volume" | `monitoring.volume.assess` (MC5) | AC18 |
| P47 | V: "Detection requires a trusted monitoring operator and explicit server threshold configuration." | `monitoring.operatorRequired`; `monitoring.volume.thresholdRequired` | AC18 |
| P48 | V: Refused form: the error text and both IDs kept | `monitoring.reason.<code>`; the IDs stay (R12) | AC18 |
| P49 | V: "Latest 100 assessments" lines: time, historical outcome, current support | MR7 rows and pages. Decision: the 100 text is dropped | AC18 |
| P50 | V, S: No text for an empty history | `monitoring.assessments.empty` (added) | AC18 |
| P51 | W, C: Links "← Assessment history" (volume, controversy) and "Inbox" | `monitoring.assessment.back`; link `/inbox` | AC18 |
| P52 | W: Heading "Quantitative X assessment" | `monitoring.assessment.volumeTitle` | AC18 |
| P53 | W: "Historical outcome" and "current support" | `monitoring.field.outcome`; `monitoring.field.currentSupport` | AC18 |
| P54 | W: "Scoped sample: A → B distinct X posts; increase; ratio" | `monitoring.volume.comparison` with the count bound | AC18 |
| P55 | W: "No current quantitative claim. Evidence or comparison is unavailable or insufficient." | `monitoring.volume.noClaim` | AC18 |
| P56 | W: "Limitations:" or "None for this configured sample comparison" | `monitoring.limitation.<code>`; `monitoring.volume.noLimitation` | AC18 |
| P57 | W: Method JSON | labelled method fields. Decision: the raw JSON is dropped | AC18 |
| P58 | W, C: "Recorded by A (kind) at T" | three labelled fields | AC18 |
| P59 | W: "Retained alert" link and "local notification" | `alert_id`, `notification_id` and `monitoring.alert.investigateLink` | AC18 |
| P60 | W: "Baseline window" and "Detection window" with the full window | window summaries and the control that selects `window` | AC18 |
| P61 | W: "Baseline missing." | `monitoring.volume.baselineMissing` | AC18 |
| P62 | S: Heading "Semantic X assessments" | `monitoring.assessments.controversyTitle` | AC18 |
| P63 | S: "One provisional automated product-quality controversy method. Mixed model positions are not independently verified controversy, sentiment, statistical significance or change over time." | `monitoring.controversy.note` | AC18 |
| P64 | S: "Configured distinct-post thresholds:" JSON | two labelled threshold values | AC18 |
| P65 | S: Field "Exact recent window ID"; button "Assess possible quality controversy" | `monitoring.controversy.window`; `monitoring.controversy.assess` (MC6) | AC18 |
| P66 | S: "New assessments require a trusted monitoring operator, explicit controversy thresholds and model configuration. Saved assessments reopen without model access." | `monitoring.operatorRequired`; `monitoring.controversy.configurationRequired`; `monitoring.controversy.reopenNote` | AC18 |
| P67 | S: Refused form: the error text and the window ID kept | `monitoring.reason.<code>`; the ID stays (R12) | AC18 |
| P68 | S: "Latest 100 assessments" lines: time, status, outcome, support | MR7 rows and pages. Decision: the 100 text is dropped | AC18 |
| P69 | C: Heading "Semantic X assessment" and the provisional paragraph | `monitoring.assessment.controversyTitle`; `monitoring.controversy.provisionalNote` | AC18 |
| P70 | C: Status, historical outcome, current support, usable finding, reason | five labelled fields | AC18 |
| P71 | C: "Comparison:" JSON | `monitoring.controversy.noBaseline` | AC18 |
| P72 | C: Judgment: "Provisional position", link "Exact source capture N" | `monitoring.position.<code>`; link `/monitoring/observations/{id}` | AC18 |
| P73 | C: Excerpt and "Exact source span [a, b); source claim remains unverified." | excerpt as data; `monitoring.controversy.span` | AC18 |
| P74 | C: "Derived finding unavailable. Interrupted claims are never automatically reissued; unavailable source dependencies cannot be restored by a retry." | `monitoring.controversy.findingUnavailable` | AC18 |
| P75 | C: "Limitations:" list | `monitoring.limitation.<code>` for each | AC18 |
| P76 | C: "Pinned method and model" JSON | labelled method and configuration fields. Decision: the raw JSON is dropped | AC18 |
| P77 | C: "Generated by A (automation)." | `monitoring.field.generatedBy` | AC18 |
| P78 | C: "Full prepared model-input capture IDs" and "exact input digest" | list of `input_observation_ids`; `monitoring.field.inputDigest` | AC18 |
| P79 | C: Link "Attributable model cost" and the usage JSON | link `/costs/{id}`; labelled usage fields | AC18 |
| P80 | C: "Retained semantic alert" link and "local notification" | `alert_id`, `notification_id` and `monitoring.alert.investigateLink` | AC18 |
| P81 | C: "Original collection window and current support" with the full window | window summary and the control that selects `window` | AC18 |

## Interfaces touched

- **`/api/v1`**: 15 new routes MR1–MR9 and MC1–MC6. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `M1_REASONS`.
- **Pages**: the seven shell URLs of AC11 replace the English pages. Five form POST routes are retired (AC18).
- **`src/smi_review`**: new `monitoring_reads.py`; `app.py`, `http.py` (`BUNDLED_ASSETS`), `views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`, `configuration/composition.py`; `static/client/`: new `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`; `entry.mjs`, `catalogs.mjs`, `static/review.css`.
- **`src/smi_monitoring/recent`**: bounded reads for windows, captures and policies; the validity port; tolerant decode; `poll(..., expected_version=None)`; the version conflict carries both heads.
- **`src/smi_monitoring/polling`**: `activate(..., refuse_attempted=False)`; `deactivate(..., activation_id=None)`; owner counts, polling state and blockers; codes `monitoring_poll_interval_attempted` and `monitoring_poll_activation_not_found`.
- **`src/smi_monitoring/alerts` and `semantic`**: bounded history page with an optional topic; validity port; `codes.py`; `PRODUCT_METHOD_VERSION`; tolerant decode.
- **`src/smi_monitoring/store.py`**: a bounded read of the newest 50 investigations with a count.
- **CLI**: none. **Tables**: none. **Configuration**: none.
- **Docs**: `docs/local-review.md`, `docs/monitoring.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/development.md`, `docs/costs.md`, `docs/client-review-checklist.md`, ADR 0019, ADR 0023, `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, the trace rows of row C4.4.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_monitoring/recent/`, `polling/`, `alerts/` and `semantic/`. Each `CLAUDE.md` link stays.

## Out of scope

- The chart, the history projection and method series (S21). Investigation, promotion and the retirement of their pages (S22). Engagement and semantic-shift methods (S23, S24).
- A browser command for a source policy, a native withdrawal, a threshold, a rate or a live gate.
- A change of `run_due` other than AC7. A provider request, a live-readiness claim or an automatic controversy assessment.
- Campaign actions in M1. A redesign of the snapshot pages. A shared-status or collaborator function.

## Risk flags

- **Migration/DDL**: no. The installed-table count stays 97.
- **Auth, secrets, credentials, live provider**: yes. MC2 records recurring collection authority from the browser for the configured monitoring operator (S20-Q7). No secret or credential is read. The worker gates stay.
- **Public `/api/v1` change**: yes. 15 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/` and CI no. Protected: the six `AGENTS.md` files above and the existing tests below (S20-Q8).
- **Method change**: yes. The product method versions change (S20-Q1).
- **Expected product diff size**: about 3,300 added and 450 removed lines in `src/`; about 4,500 lines of tests and fixtures; about 450 lines of docs. These numbers are estimates.

### Existing tests that S20 changes

| Test | Exact change |
|---|---|
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` | add the 15 S20 routes to the union and the count |
| `tests/test_graph_screen.py`, `STATIC_FILES` | add the three new client modules |
| `tests/test_task_reads_http.py:485-488` | count 6 → 7; add `smi_review/monitoring_reads.py` |
| `tests/test_recent_monitoring.py::test_http_topic_poll_restart_and_current_policy_detail` | save and poll through MC1 and MC4; read through MR2, MR5 and MR6; the same refusals, restart and withdrawal assertions |
| `tests/test_live_recent.py::test_periodic_status_and_window_reopen_over_http_without_live_credentials` | topic assertions read MR2; window page assertions stay |
| `tests/test_quantitative_alerts.py::test_process_denial_withholds_nested_alert_evidence_and_http_but_preserves_standalone_display` | assessment and capture page assertions read MR8 and MR6 |
| `tests/test_quantitative_alerts.py::test_http_detection_inbox_restart_and_withdrawal_keep_current_evidence_governed` | detect through MC5; read MR7 and MR8; inbox and alert page assertions stay |
| `tests/test_quantitative_alerts.py::test_protected_http_detection_preserves_retry_and_rejects_scope_or_actor_authority` | the same refusals through MC5 |
| `tests/test_semantic_alerts.py::test_http_semantic_journey_inbox_restart_and_current_policy_are_distinct_from_volume` | detect through MC6; read MR7 and MR8; inbox and alert page assertions stay |
| `tests/test_pilot_configuration.py:357-360` | read `defaults` of MR1; the same values 17 and 72 |
| `tests/test_h3_registries.py:651-669` | render the reason through the M1 display function and MR2 in place of `recent_views.topic` |
| `tests/test_h3_registries_db.py::test_stored_polling_occurrence_reasons_read_back_escaped_and_operator_fallback` | read the reason from MR2 |
| `tests/h3_registry_scan.py:80` | `polling` consumer `recent_views.py` → `monitoring_reads.py` |
| `tests/test_s19_live_volume.py::test_r69_no_source_construction_passes_method_version` | allow `method_version=PRODUCT_METHOD_VERSION` in `smi_review/app.py` and `smi_review/configuration/composition.py` only |
| `tests/test_s19_live_volume.py::test_r69_review_application_constructs_v1_owners_and_rejects_method_version_fields` | app owners have the live-page versions; the forged field is refused by MC5 |
| `tests/test_s19_live_volume.py::test_r86_installed_views_render_a_live_page_assessment` | read MR8 in place of the page; the inbox assertion stays |
| `tests/test_s19_r1_proofs.py::test_r69_semantic_form_and_query_method_version_are_rejected` | app owner has the live-page version; the forged field is refused by MC6 |
| `tests/test_s19_regression_docs.py::test_r15_r19_no_cli_flag_or_path_input_selects_a_method_version` | allow the keyword `method_version` in `app.py`; the other files stay |
| `tests/test_s19_regression_docs.py::test_r31_adr_0019_and_0023_are_unchanged` | the two new SHA-256 values |
| `tests/test_s19_regression_docs.py::test_r30_decision_file_holds_the_draft_and_keeps_its_status` | the accepted status and date |
| `tests/test_runtime_config.py:198` | `distinct-post-volume-live-page-v1` |

Each change to a live-page version, to an ADR hash or to the decision status applies only with an accepted S20-Q1. The change of a test from a retired form or page to an M1 route applies in both cases.

Expected without change (read at `f42c03f8`, not run for this plan): `tests/test_alert_investigations.py`, `tests/test_monitoring_promotion.py`, `tests/test_monitoring_planning.py`, `tests/test_s19_live_semantic.py`, `tests/test_runtime_monitoring.py`, `tests/test_runtime_tick.py`, `tests/test_runtime_docs.py`, `tests/test_s19_r1_proofs.py::test_r92_roadmap_states_the_trusted_constructor_selection`, the table counts in `tests/test_conversation_docs.py` and `tests/test_graph_pages.py`.

A needed edit of an existing test that is not in this table is a new owner question.
