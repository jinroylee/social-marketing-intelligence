# S20 contract

Lane: full — public /api/v1 change, protected files, method enablement, size L.

Status: plan. Checked against `494c827e` (S10, S16, S18 and S19 installed; `src/`, `tests/`, `tools/`, `docs/` and `implementation-roadmap/` equal to `f42c03f8`). Source spec: `implementation-roadmap/specs/20-monitoring-workspace.md`, cited as "S20 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization"). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Decision draft: `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, cited as "W02 draft". The marks S20-Q1 to S20-Q10 and S20-G1 to S20-G29 name binding decisions. Sources: `reviews/S20-constraints.md`; for S20-G11 to S20-G13 `answers/S20-g1-ans-decisions.md`; for S20-G1, G2, G25 and G27 the gap table of `reviews/S20-contract-gaps.md`. W02 is accepted (S20-Q1). ADR 0004, 0020, 0021 and 0022 stay in force. ADR 0019 and ADR 0023 stay in force with the text changes of AC17.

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
  - A GET accepts only its listed query keys, each at most one time. Another key or a repeated key is 400 `invalid_request`, reason null (S20-G17).
  - A bad path value and an unknown record give the same 404 with the reason of the read: MR2, MR3 and MR4 `monitoring_topic_not_found`; MR5 `monitoring_window_not_found`; MR6 `recent_x_observation_not_found`; MR8 `monitoring_assessment_not_found` for `volume` and for an unknown `method`, `monitoring_semantic_assessment_not_found` for `controversy`. In MR7 a missing or unknown `method` is 404 `monitoring_assessment_not_found`, and a `topic` that is unknown or outside its pattern is 404 `monitoring_topic_not_found` (S20-G17).
  - The check order of a GET is: query keys, path values and `method`, `limit`, `cursor`, `topic`. Only the first failure is returned.
  - The cursor of MR3 and MR7 names the order key of the last row of the page. It is opaque to the client. A cursor that the server cannot read is 400 `invalid_monitoring_cursor`.
  - Each ID is a canonical lowercase UUID. MR1, MR2, MR3, MR7 and MR9 are source-free.
- **M1 commands** (POST, `/api/v1`, CSRF and Origin required). Body keys: `request_id` (canonical lowercase UUID), `payload` (object) and, for MC1, MC2 and MC4, `expected_head` (the topic version, an integer 1–2,147,483,647). Only MC1 also accepts `expected_head` null, which means that the topic does not exist. No other key. The value 0 is `invalid_monitoring_head` on each of the three commands (S20-G4).
  - MC1 `POST /monitoring/topics/{topic_key}/revisions`: payload exactly the settings. `expected_head` null creates the topic; the owner call then passes `expected_version=0`, and a version conflict reports `expected_head` 0. Owner call `configure`.
  - MC2 `POST /monitoring/topics/{topic_key}/activation`: payload exactly `first_window_end` (string) and `confirmed` (must be `true`). Owner call `activate(..., require_runnable=True)`.
  - MC3 `POST /monitoring/topics/{topic_key}/pause`: payload exactly `activation_id` (canonical lowercase UUID). Owner call `deactivate(..., activation_id=...)`.
  - MC4 `POST /monitoring/topics/{topic_key}/collections`: payload exactly `window_end` (string). Owner call `poll(..., expected_version=...)`.
  - MC5 `POST /monitoring/assessments/volume`: payload exactly `detection_window_id` (UUID) and `baseline_window_id` (UUID or null). Owner call `QuantitativeAlerts.detect_with_disposition`.
  - MC6 `POST /monitoring/assessments/controversy`: payload exactly `window_id` (UUID). Owner call `SemanticAlerts.detect_with_disposition`.
- **Request identity**: the owner request ID is `m1:configure:<request_id>` (MC1), `m1:activation:<request_id>` (MC2), `m1:volume:<request_id>` (MC5) and `m1:controversy:<request_id>` (MC6). MC3 is idempotent by `activation_id` and MC4 by topic and window end (owner rule); their `request_id` is required and not stored (S20-Q4). For an owner request ID with the prefix `m1:configure:`, the owner looks for a saved revision in the full workspace, and the request digest includes the topic key (S20-G7). Each other owner request ID keeps the lookup and the digest of `f42c03f8`.
- **M1 receipt**: `{status, topic_key, version, activation_id, window_id, assessment_id, alert_id, outcome}`. `status` is one of `configured`, `activated`, `paused`, `collected`, `assessed`, `duplicate`. A receipt holds no query text and no source value. The values are (S20-G8):

  | Command | `status` | `topic_key` | `version` | `activation_id` | `window_id` | `assessment_id` | `alert_id` | `outcome` |
  |---|---|---|---|---|---|---|---|---|
  | MC1 | `configured` | path key | new version | null | null | null | null | null |
  | MC1 | `duplicate` | path key | version of the saved revision | null | null | null | null | null |
  | MC2 | `activated` | path key | `expected_head` | new ID | null | null | null | null |
  | MC2 | `duplicate` | path key | `expected_head` | saved ID | null | null | null | null |
  | MC3 | `paused` | path key | null | sent ID | null | null | null | null |
  | MC3 | `duplicate` | path key | null | sent ID | null | null | null | null |
  | MC4 | `collected` | path key | null | null | new ID | null | null | null |
  | MC4 | `duplicate` | path key | null | null | saved ID | null | null | null |
  | MC5 | `assessed`, `duplicate` | null | null | null | detection window ID | assessment ID | alert ID or null | stored outcome |
  | MC6 | `assessed`, `duplicate` | null | null | null | window ID | assessment ID | alert ID or null | stored outcome |

- **Polling state** (`polling_state` of MR1 and MR2, one server function):
  - `not_activated`: the topic has no activation.
  - `paused`: it has an activation and no enabled activation.
  - `reactivation_required`: the enabled activation names another topic version than the current one, its stored configuration differs from the installed polling configuration, or the current settings cannot be read.
  - `interval_blocked`: the enabled activation is current, and its `next_window_end` has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected`.
  - `stalled`: the enabled activation is current, and the run-time checks refuse its `next_window_end`. `stalled_reason` is the first code that they give (S20-G3).
  - `active`: every other enabled activation.
  - The first matching line in the order `not_activated`, `paused`, `reactivation_required`, `interval_blocked`, `stalled`, `active` applies. `stalled_reason` is null in each state other than `stalled`.
- **Run-time checks** of a window end: the collection checks of `run_due` at `f42c03f8`, in its order, evaluated at the later of the read clock and the end plus 30 seconds (the first instant at which `run_due` can collect that end):
  1. for an end with no window of the topic: `invalid_recent_x_window` (the end is older than 7 days or not on a boundary), `recent_x_window_limit` (1,000 windows), `recent_x_observation_limit` (the workspace observations plus the smaller of `max_records` and 10 are more than 20,000);
  2. the live validator with `activation=False`: `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`;
  3. for an end with no window and no attempt of the topic: `monitoring_poll_occurrence_limit` (1,000 attempts).
- **Next boundary** (`suggested_first_window_end`): the smallest instant later than `now` that is a multiple of `cadence_minutes` from the UTC epoch and has no attempt of this topic. `now` is the owner clock value of the read.
- **Activation blockers** (`activation_blockers`): the ordered list of codes that MC2 returns now for the current version and the next boundary, from the same owner validators, in the MC2 order: `monitoring_state_unreadable`, `recent_x_window_limit`, `recent_x_observation_limit`, `recent_x_collection_not_permitted`, `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`, `monitoring_poll_already_active`, `monitoring_poll_occurrence_limit`, `monitoring_poll_activation_limit`. Each code that applies is in the list. With `monitoring_state_unreadable` the list has only that code. The first code equals the MC2 reason (S20-G1, S20-G2, S20-G3).
- **Actions** (`allowed_actions`; each needs the monitoring operator role). Each predicate calls the same count check as its command (S20-G11 to S20-G13):
  - `configure_topic`: MR1 when at least one policy is stored and the workspace has fewer than 50 topics; MR2 when the topic has fewer than 100 revisions.
  - `activate_topic`: MR2 when `activation_blockers` is empty.
  - `pause_topic`: MR2 when an enabled activation exists.
  - `collect_offline`: MR2 when an offline route is composed, the current settings are readable, the policy permits process and retain, the topic has fewer than 1,000 windows and the workspace has fewer than 20,000 observations.
  - `assess_volume`: MR2 when a volume threshold is configured and the workspace has fewer than 5,000 volume assessments and fewer than 20,000 volume request rows.
  - `assess_controversy`: MR2 when a controversy threshold is configured, the model is ready and the workspace has fewer than 5,000 controversy assessments and fewer than 20,000 controversy request rows.
- **Model ready** (`model_ready`): a model route, a non-blank credential and a transport are composed, the execution mode of the transport equals that of the route, and a transport of mode `provider` is enabled. A simulated transport needs no enablement (S20-G14).
- **Sample kind** of a window, from the stored `acquisition.synthetic`: `true` gives `synthetic_sample`, `false` gives `live_page_sample`, another value gives the M1 unreadable value.
- **Count bound**: `exact` or `lower_bound`. For volume it is the stored rule `detection_count_bound` of the owner comparison; a comparison without that key is `exact`. For controversy it is `lower_bound` when the window class is `saturated_sample`, else `exact`.
- **Validity port**: each governed owner read returns `validity` `{checked_at, frontier, expiries}`. `checked_at` is one value of the owner clock, taken after the recent workspace lock; the same value decides reconciliation, permission and expiry in that read. `expiries` holds the `expires_at` of each policy that the read used and that permits the purpose, and the `retain_until` of each capture with an available body that the shown values depend on. `frontier` is the lowercase hex SHA-256 of the canonical JSON of the ordered member states (`observation_id`, body present, `purged_reason`, `retain_until`) and of the stored text of each policy that the read used.
- **M1 unreadable value**: `{state: "unreadable", code: "monitoring_value_unreadable"}`, for a stored value of a wrong type, a number outside its bound, an integer of more than 4,300 digits, a time that the reader cannot convert, or stored JSON deeper than 32 levels.
- **M1 reasons** (closed list `M1_REASONS`, the `error.reason` of an M1 route; 54 codes):
  - 404 `not_found` (6): `monitoring_topic_not_found`, `monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found`, `monitoring_semantic_assessment_not_found`, `monitoring_poll_activation_not_found`.
  - 409 `conflict`, retry `new-human-request` (19): `monitoring_topic_version_conflict` (carries `expected_head` and `current_head`), `monitoring_topic_request_conflict`, `monitoring_poll_activation_conflict`, `monitoring_poll_already_active`, `monitoring_poll_interval_attempted`, `detection_request_conflict`, `semantic_request_conflict`, `recent_x_capture_conflict`, `recent_x_collection_not_permitted`, `monitoring_topic_limit`, `monitoring_topic_revision_limit`, `monitoring_poll_activation_limit`, `monitoring_poll_occurrence_limit`, `recent_x_window_limit`, `recent_x_observation_limit`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `monitoring_semantic_assessment_limit`, `monitoring_semantic_request_limit`.
  - 409 `conflict`, retry `operator-reconciliation` (1): `monitoring_state_unreadable`.
  - 400 `invalid_request` (20): `invalid_monitoring_request`, `invalid_monitoring_head`, `invalid_monitoring_topic_key`, `invalid_monitoring_topic`, `invalid_monitoring_topic_query`, `invalid_monitoring_topic_cadence_minutes`, `invalid_monitoring_topic_window_minutes`, `invalid_monitoring_topic_max_records`, `invalid_monitoring_topic_retention_hours`, `invalid_recent_x_policy`, `monitoring_source_policy_not_found`, `invalid_recent_x_window`, `invalid_recent_x_time`, `recent_x_timezone_required`, `monitoring_activation_confirmation_required`, `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`, `invalid_monitoring_window_id`, `invalid_monitoring_cursor`.
  - 503 `configuration_required` (8): `monitoring_operator_required`, `recent_x_fixture_unavailable`, `volume_threshold_unconfigured`, `controversy_threshold_unconfigured`, `model_route_unavailable`, `model_credential_unavailable`, `model_transport_classification_mismatch`, `model_live_disabled`.
  - The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to `recent_x_fixture_unavailable`. Then another code that ends in `not_found` is 404 with reason null, another code that starts with `invalid_` is 400 with reason null, and every other code is 503 `unavailable` with reason null. A failure after the POST execution starts that is not an owner code is 503 `unavailable`, retry `unknown-external-response`, reason null.
- **M1 request errors**. The checks run in this order and only the first failure is returned:
  1. Router and shared parser (400 `invalid_request`, reason null; 403 for CSRF and Origin; 413 `invalid_request`, reason null, for an empty body and for a body above 1,048,576 bytes (S20-GF1)): the S16 list of `contracts.parse_json` and `contracts.request_identity`, and a string with U+0000 or a lone surrogate.
  2. Path of a POST: a topic key outside its pattern is `invalid_monitoring_topic_key`.
  3. Body shape: a key `target`, a missing or non-object `payload`, or an `expected_head` in an MC3, MC5 or MC6 body is `invalid_monitoring_request`. An MC1, MC2 or MC4 body with no `expected_head` or with a value outside 1–2,147,483,647 or of another type is `invalid_monitoring_head`; null is accepted only in MC1.
  4. Payload shape: a missing or extra key, or a value of the wrong JSON type, is `invalid_monitoring_request` (MC1: `invalid_monitoring_topic`). MC2 `confirmed` that is not a boolean is `invalid_monitoring_request`; the boolean `false` is `monitoring_activation_confirmation_required` (S20-G22). A window ID that is not a canonical lowercase UUID is `invalid_monitoring_window_id`.
  5. Then the owner order of AC4 and AC5.
- **Text codes** (S20-G24). An M1 body holds a code in place of a sentence that a producer stored. One registry selects the code by method version, record kind (route and route version) and count bound, and compares the stored sentence. A stored value with no registry entry, or with another sentence than its entry, is the M1 unreadable value. The client shows `monitoring.text.<code>` in EN and KO.

  | Stored field | Selected by | Code |
  |---|---|---|
  | `coverage.limits` | `offline-x-json` `offline-x-v1` | `limits_offline_fixture` |
  | `coverage.limits` | `x-recent-search` `x-recent-search-v1` | `limits_live_page` |
  | `method.metric` | each of the two volume versions | `metric_distinct_posts` |
  | `method.uncertainty` | `distinct-post-volume-v1` | `uncertainty_volume_fixture` |
  | `method.uncertainty` | `distinct-post-volume-live-page-v1` | `uncertainty_volume_live_page` |
  | `method.uncertainty` | each of the two controversy versions | `uncertainty_controversy` |

  `method.name`, `method.significance`, `method.version`, `method.schema_version`, `acquisition.route`, `acquisition.version`, `sampling.method` and `sampling.record_schema` are stored codes. Each installed value has a catalog text; another value is the M1 unreadable value.
- **Result statement** (`result_statement`): an object with exactly these ten keys. Each value is `{code, data}`. `data` has exactly the listed keys. The client shows `monitoring.statement.<key>.<code>` in EN and KO with the data (S20-G24).

  | Key | Codes | `data` keys |
  |---|---|---|
  | `decision` | the stored outcome: `significant_change`, `no_change`, `not_assessable`, `possible_controversy`, `no_signal`; `support_unavailable` when `current_support` is `unavailable` | `outcome` |
  | `population` | `distinct_x_posts` | `topic_key` |
  | `market_coverage` | `unknown` | none |
  | `source_coverage` | the `sample_class` of the detection window (volume) or the window (controversy) | `sample_kind`, `collection_status`, `baseline_sample_class` |
  | `time_window` | `baseline_and_detection`, `detection_only`, `single_window` | `baseline_start`, `baseline_end`, `start`, `end` |
  | `method_versions` | `registered`, `method_version_unsupported` | `version` |
  | `evidence` | `counts_exact`, `counts_lower_bound`, `counts_unavailable` | volume: `baseline_posts`, `detection_posts`, `increase_posts`, `ratio`; controversy: `quality_concern`, `quality_counterposition`, `unresolved` |
  | `uncertainty` | the `method.uncertainty` text code | none |
  | `freshness` | `receipt_upper_bound` when `metrics_retrieved_at` is not null, else `receipt_not_recorded` | `metrics_retrieved_at`, `retrieval_bound_seconds`, `recorded_at` |
  | `limits` | `listed` when `limitations` is not empty, else `none` | `limitations` |

  A `data` value that does not apply is null. With `counts_unavailable` each count is null. `uncertainty` is the M1 unreadable value when the stored sentence has no registry entry.
- **Existing English pages** that stay (S20-Q2): `GET /monitoring/windows/{id}`, `GET /monitoring/alerts/{id}`, `GET /monitoring/semantic-alerts/{id}`, `GET /monitoring/alert-investigations/{id}`, `GET /monitoring/promotions/{id}`, `POST /monitoring/windows/{id}/promote`, `POST /monitoring/(alerts|semantic-alerts)/{id}/investigations`, and the snapshot pages `/investigations*` and `/insights/{id}`.
- **Owner exceptions with no code**: `StateUnreadable` (recent owner), `IntervalAttempted` and `ActivationNotFound` (polling owner). The M1 adapter maps them to `monitoring_state_unreadable`, `monitoring_poll_interval_attempted` and `monitoring_poll_activation_not_found`. The registries `RECENT_X_CODES`, `POLLING_CODES` and `POLLING_STATUSES` do not change.
- **Client modules**: `monitoring.mjs` (DOM, events, effects, inspector kinds), `monitoring-form.mjs` (pure command and form reducer), `monitoring-display.mjs` (`MONITORING_DISPLAY` and its total render function).

## Acceptance criteria

1. **AC1 — Topic reads.** (S20 §Owners, §Scope; AT §Shared contract)
   - MR1 `data`: `topics` (at most 50, by key; each `{topic_key, version, query, polling_state, last_collection}`), `topic_count`, `topics_truncated`, `defaults` (the six settings: the installed suggestions with the configured topic defaults), `policies` (at most 50, by context ID; each `{context_id, version, can_process, can_display, can_retain, revoked, expires_at}`), `policy_count`, `policies_truncated`, `methods` (`volume` and `controversy`; each `{version, threshold}`; `threshold` null when unconfigured; `controversy` also has the boolean `model_ready`), `monitoring_operator` (boolean), `offline_route` (boolean), `campaign_required` (`false`).
   - MR2 `data`: `topic_key`, `version`, `current` (`{version, settings, request_id, recorded_by, recorded_at}`; `request_id` is the stored owner request ID, S20-G18), `revisions` (all, newest first, the same keys), `revision_count`, `revisions_truncated`, `policy` (the MR1 policy projection of the current `source_policy_id`), `methods` (the MR1 projection), `polling_state`, `stalled_reason`, `activations` (newest 100; each `{activation_id, topic_version, request_id, next_window_end, activated_by, activated_at, enabled, checked_at}`), `activation_count`, `activations_truncated`, `attempts` (newest 100; each `{occurrence_id, activation_id, window_end, topic_version, state, reason, operation_id, window_id, requests, bytes_read, response_status, cooldown_seconds, recorded_at}`), `attempt_count`, `attempts_truncated`, `blocking_attempt` (the attempt of `next_window_end` of the enabled activation in the same item shape while `polling_state` is `interval_blocked`, also when it is older than the newest 100; null in each other state; S20-R1-C1), `last_collection`, `suggested_first_window_end`, `activation_blockers`, `window_count`.
   - `last_collection` is null when the topic has no window. Else it is `{window_id, window_end, imported_at, metrics_retrieved_at, collection_saturated, sample_kind}` of the window with the latest `imported_at` (then the latest `window_end`).
   - `revision_count`, `activation_count`, `attempt_count`, `topic_count` and `policy_count` are owner counts of all rows. MR1 and MR2 write no row and need no operator role.
   - Orders: `topics` by `topic_key` ascending; `policies` by `context_id` ascending; `revisions` by `version` descending; `activations` by `activated_at` descending, then `activation_id` ascending; `attempts` by `window_end` descending (one attempt for each topic and end).
2. **AC2 — Window and capture reads.** (S20 §Owners, §UI; S20-A01, S20-A03; docs/monitoring.md §Reopen and lifecycle)
   - MR3 `data`: `topic_key`, `windows` (newest `window_end` first; a topic has one window for each end; each `{window_id, topic_version, window_start, window_end, imported_at, collected_by, collection_status, sample_kind, collection_saturated, metrics_retrieved_at, retrieval_bound_seconds, activation_id, baseline_state, baseline_window_id}`), `window_count`, `next_cursor`.
   - `baseline_state` is `not_periodic` for a window with no activation, `available` when a collected window of the same topic and activation ends exactly one pinned cadence earlier (`baseline_window_id` is its ID), else `unavailable`.
   - MR5 `data`: `window_id`, `topic_key`, `topic_version`, `configuration`, `window_start`, `window_end`, `coverage`, `acquisition`, `sample_kind`, `collected_by`, `imported_at`, `collection_saturated`, `metrics_retrieved_at`, `retrieval_bound_seconds`, `sample_class` (the `live_page_sample` value), `current_permissions`, `support_permitted`, `members`, `member_count`, `next_cursor`.
   - MR4 `data`: `topic_key`, `captures`, `next_cursor`. The order is `captured_at` descending with null last, then `observation_id` ascending. The order of MR5 `members` is `native_id` ascending, then `capture_id` ascending. MR6 `data`: one capture.
   - A capture is `{observation_id, native_id, capture_id, source_reference, state, body, captured_at, published_at, metric_measured_at, imported_at, retain_until, missing_fields, policy_context_id, acquisition, metric_definitions}`. `metric_definitions` is the list `like_count`, `repost_count`, `reply_count`, `view_count`; the client shows `monitoring.metric.<name>.meaning`. `body` is `{text, metrics}` or null. `state` is `available`, `source_withdrawn`, `retention_expired`, `source_retention_unavailable` or `permission_denied`.
   - The four times stay separate fields. `metrics_retrieved_at` is never copied into `captured_at` or `metric_measured_at`.
   - Each saved window, member and capture is reachable by following `next_cursor` from the first page.
3. **AC3 — Assessment reads.** (S20 §Owners, §Failure and recovery; S20-A01, S20-A03; AT §Shared contract, ten items)
   - MR7 `data`: `method`, `topic_key` (or null), `assessments` (`recorded_at` descending, then `assessment_id` descending; each `{assessment_id, alert_id, outcome, status, reason, current_support, method_version, limitations, window_id, baseline_window_id, recorded_by, actor_kind, recorded_at}`), `assessment_count`, `next_cursor`. For volume `status` and `reason` are null and `window_id` is the detection window. A row holds no count, no ratio, no excerpt and no source text. The `topic` filter matches the topic of the detection window (volume) or of the window (controversy) (S20-G16). `assessment_count` counts the rows of the method that the filter keeps.
   - MR8 `data` for both methods: `assessment_id`, `method`, `alert_id`, `notification_id`, `outcome`, `current_support`, `limitations`, `method_document`, `windows`, `recorded_by`, `actor_kind`, `recorded_at`, `result_statement`. `windows` is `{baseline, detection}` for volume (`baseline` null when the assessment has none) and `{window}` for controversy. Each window is the MR5 `data` without `members` and `next_cursor`.
   - Volume adds `comparison`: null or exactly `{baseline_posts, detection_posts, increase_posts, ratio, count_bound}` for both method versions. The owner comparison of version 1 has the first four keys, and that of the live-page version also has `detection_count_bound`. Controversy adds `status`, `reason`, `usable`, `support_purged`, `judgments`, `position_counts` (`{quality_concern, quality_counterposition, unresolved, count_bound}` or null), `input_observation_ids`, `input_digest`, `configuration`, `comparison` (`change_status` `not_assessed`, `baseline_window_id` null), `generated_by`, `operation_id`, `usage`, `finished_at`.
   - `result_statement` is the object of the definition. Each value is built from the other fields of the same body.
   - MR9 `data`: `investigations` (at most 50; `created_at` descending, then `investigation_id` ascending; each `{investigation_id, question, market_context, scope_version, insight_version, owner_id, created_at, truncated_fields}`), `investigation_count`, `investigations_truncated`. `question` and `market_context` are cut at 500 code points; `truncated_fields` lists each field that was cut.
   - When support is lost, `comparison`, `position_counts` and each judgment are null or empty, `current_support` is `unavailable`, and `assessment_id`, `alert_id`, `notification_id`, `outcome` and `recorded_at` stay (S20 §Failure and recovery).
4. **AC4 — Settings, activation and pause commands.** (S20 §Scope, §Owners, §Invariants, §Failure and recovery; S20-A02; ADR 0023)
   - MC1 owner order: operator role; setting rules; the saved request (an equal replay is `duplicate` with the saved version; the same ID with another body, actor or topic key is `monitoring_topic_request_conflict`, S20-G7); the version (`monitoring_topic_version_conflict` with both heads); the revision limit; the policy; the topic limit. Its receipt status is `configured`. MC1 changes no activation row and no attempt row.
   - MC2 order: operator role; `first_window_end` as a time; the saved request (`duplicate`, or `monitoring_poll_activation_conflict`); topic; readable settings (`monitoring_state_unreadable`; a policy that cannot be read permits no purpose, AC7); window end rules; `recent_x_window_limit`; `recent_x_observation_limit`; version (`monitoring_topic_version_conflict` with both heads); policy permission; the live validator with `activation=False` (`live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`); `monitoring_poll_already_active`; `monitoring_poll_interval_attempted` when the topic has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected` for `first_window_end` (S20-Q10); `monitoring_poll_occurrence_limit`; `monitoring_poll_activation_limit`. The run-time checks use the evaluation instant of the definition for `first_window_end` (S20-G3). Its receipt status is `activated`. All checks after the saved request and the insert hold the recent workspace lock.
   - `activate` without `require_runnable` keeps its results at `f42c03f8`. The CLI and Python callers do not pass it.
   - MC3 with the enabled activation sets `enabled` false and returns `paused`. With an activation that is already disabled it changes nothing and returns `duplicate`. With an ID that this topic does not hold it is 404 `monitoring_poll_activation_not_found`. MC3 changes no attempt, window or cost row. MC3 takes the recent workspace lock and reads only the activation row; it reads no settings and no policy, and it works when their documents are damaged (S20-G10). `deactivate` without `activation_id` keeps its result at `f42c03f8`.
   - No combined pause-and-activate command exists. No M1 command makes a provider request or runs the polling worker.
   - A refused command writes no row.
5. **AC5 — Collection and assessment commands.** (S20 §Owners; S20-A01)
   - MC4 order: operator role; `window_end` as a time; topic; an existing window for that topic and end (`duplicate` with its ID, also outside the window end rules and after a cadence edit, S20-G5); readable settings (`monitoring_state_unreadable`); window end rules; the window limit; the version (`monitoring_topic_version_conflict` with both heads); the offline route; policy permission; the file read; at the save the source time, the capture conflict and the observation limit for each new record (S20-G6). Its receipt status is `collected`. The version check and the save hold one recent workspace lock.
   - MC5 owner order at `f42c03f8` stays: operator role; threshold; window IDs; windows; the saved request; the saved pair; the assessment limit; the request limit. Its receipt status is `assessed` for a new assessment. A replay of a saved request and a new request for a saved pair give `duplicate` with the saved values.
   - MC6 order: operator role; threshold; window ID; window; the saved request; the saved window; model ready (`model_route_unavailable`, `model_credential_unavailable`, `model_transport_classification_mismatch`, `model_live_disabled`); the assessment limit; the request limit; the claim. A command that is refused for the model writes no claim row and no request row (S20-G14). The status rule is that of MC5.
   - An equal replay with unchanged configuration gives `duplicate`. The same request ID after a change of the threshold, the model route or the method version is `detection_request_conflict` (MC5) or `semantic_request_conflict` (MC6) (S20-G15).
   - `detect` of both owners keeps its results at `f42c03f8` for each other caller, also the `blocked` claims.
   - One MC6 makes at most one model call. An equal replay with unchanged configuration, a new request for the same window, method and configuration, and each read make none.
   - No M1 route creates a campaign, a task, a proposal, a KB row, a topic change by detection or an external search (S20-A01; PROP-06).
6. **AC6 — Governed validity.** (S20 §UI, S20-A05; AT §Shared contract)
   - MR4, MR5, MR6 and MR8 return `content_state` `governed` through one `compose_governed` call of `monitoring_reads` with the validity port values and `request_time` equal to `checked_at`. `display_valid_until` is not later than any value of `expiries` and not later than `checked_at` plus the configured maximum age.
   - One frontier key is used: `recent_x`.
   - A read whose window, captures or assessment holds no available body stays `governed` with the source-free fields and the states.
   - A read makes no source, model or KB call. The installed removal of expired, withdrawn or denied bodies and judgments during a read stays.
7. **AC7 — Damaged stored values.** (S20 §Failure and recovery; AT §Shared contract)
   - Each M1 read answers 200 when one stored JSON document, number or time on its path is damaged, and the damaged field is the M1 unreadable value. The other fields of the body keep their values.
   - A window with a member whose `captured_at`, `published_at` or `imported_at` cannot be read supports no finding, and the read purges no judgment (S20-R1-C4).
   - The older reads (`read_window`, `read_window_in_transaction`, `read_observation`, `timeline`, `read_alert`, `read_assessment`, `history` and `notifications`) hold text in place of a damaged value: the digits of an integer of more than 4,300 digits, and the stored text of a window or capture time that Python cannot hold. The kept window and alert pages show this text and answer 200 (S20-R1-C4).
   - A policy document that cannot be read permits no purpose, is never reconciled and purges no body. Each capture under it has `state` `permission_denied`.
   - A topic whose current settings, or an activation whose `configuration`, cannot be read offers no `activate_topic` and no `collect_offline`. MC2 and MC4 for it are 409 `monitoring_state_unreadable` and write nothing. MC1 and MC3 stay offered. `run_due` for it returns `waiting` with reason `monitoring_poll_reactivation_required` and makes no request.
   - An assessment with a damaged `method` keeps the installed `method_version_unsupported` result.
   - `recent.route.instant` gives `invalid_recent_x_time` for a time outside the UTC range of the reader, for each caller (S20-G25). Its other results do not change.
   - The result does not depend on the Python version (3.12, 3.13, 3.14): the depth check runs on the text before the decode.
8. **AC8 — Reply budget.** (AT §Shared contract)
   - Each M1 read fits 1,048,576 bytes through `reply.bounded`. MR3, MR4, MR5 (`members`) and MR7 are paged shapes. Capped lists: MR1 `topics` (identity `topic_key`) and `policies` (`context_id`); MR2 `revisions` (`version`), `activations` (`activation_id`) and `attempts` (`occurrence_id`); MR8 `judgments` (`observation_id`); MR9 `investigations` (`investigation_id`). Each capped list has its count and truncated key.
   - A value that cannot fit is the M1 unreadable value. No M1 read answers 500 for size.
9. **AC9 — Method versions of the product.** (S20 §Scope; S20-A04; W02 draft §Enablement; S20-Q1)
   - `ReviewApp` constructs `QuantitativeAlerts` with `distinct-post-volume-live-page-v1` and `SemanticAlerts` with `bounded-quality-controversy-live-page-v1`. `PilotComposition.runtime` constructs its volume owner with `distinct-post-volume-live-page-v1`. The runtime has no controversy component.
   - W02 is accepted by the product owner (2026-12-02, decision D8) for these two versions and for the versions that S23 and S24 define (S20-Q1). The change of the two compositions to the live-page versions, AC17 bullets 1 to 3 and the test entries that depend on them are one separate commit, the enablement commit. That commit may also add new test files whose subject is the enablement, for example `tests/test_s20_enablement.py`; it edits no other existing test (S20-GF3). In its parent commit the two compositions omit the argument.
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
    - The shell `views.monitoring_shell` with `[data-monitoring]` and `[data-workspace-detail]` serves `GET /monitoring/topics` (view `topics`), `GET /monitoring/topics/{key}` (`topic`), `GET /monitoring/observations/{id}` (`capture`), `GET /monitoring/assessments` and `GET /monitoring/semantic-assessments` (`assessments`, method `volume` and `controversy`), `GET /monitoring/assessments/{id}` and `GET /monitoring/semantic-assessments/{id}` (`assessment`). Each path of the five patterns with an ID answers 200 for any one non-empty segment without `/`, also `A`, `a%2Fb` and a segment of 81 characters. For an unknown or malformed ID the screen shows `monitoring.notFound`, and it sends no request for a malformed ID. An empty segment or an extra segment is 404 (S20-G29).
    - The topic view shows the settings form, the polling panel (state, activation, next interval, attempts, blockers), the last collection, the runtime health of the components `polling` and `volume` with the staleness rules of D1 (S16 AC9), the capability facets of `x-recent-search` as separate values, the window list, the capture list, both assessment histories filtered by the topic, and the collection form and the two assessment forms. These forms and the settings form of a saved topic exist only in the topic view (S20-G23). The new-topic form is in the topics view.
    - Each history view has no form. It has the link `monitoring.assessments.topicForms` to the topic view of the selected topic (to `/monitoring/topics` with no selected topic) and the filter control `monitoring.assessments.topicFilter` with the MR1 topics. The filter is the query key `topic` of the URL; a change pushes one history entry and starts one MR7 read.
    - A topic link in M1 pushes one history entry and loads no page. `openExisting` does the same.
    - `polling_state` `reactivation_required` shows the pause and then the activate steps. `interval_blocked` shows the state and the cost link of `blocking_attempt` (S20-R1-C1) and the steps pause and then activate a later interval. `stalled` shows `monitoring.stalled.<stalled_reason>` for each of the seven codes of the run-time checks (S20-G3).
    - A window with `baseline_state` `unavailable` shows `monitoring.window.baselineUnavailable`. The volume form takes the detection window and pre-selects `baseline_window_id` when `baseline_state` is `available`; the marketer can change it or select "no baseline".
    - The topics view shows the snapshot list (MR9) with links to `/investigations/{id}` and `/investigations` (S20-Q6).
    - The screen offers a control only when `allowed_actions` holds its action. Without the operator role it shows `monitoring.operatorRequired`, and no form control is enabled. With no stored policy the topics view shows `monitoring.form.noPolicy` in place of the topic form (S20-G11). With a controversy threshold absent or `model_ready` false the topic view shows `monitoring.controversy.configurationRequired` in place of the controversy form (S20-G14).
    - The navigation entry `monitoring` keeps `href` `/monitoring/topics` and its prefix.
12. **AC12 — Inspector selection kinds.** (S20 §Scope; S20-A05)
    - `monitoring.mjs` registers the inspector kinds `monitoring_window` and `monitoring_alert` with `registerInspectorKind`. The query keys are `window=<window_id>` and `assessment=<method>:<assessment_id>`. Both kinds exist only on pages with `[data-monitoring]`. When the query has both keys, `assessment` applies. The keys `lineage`, `scope`, `turn` and `candidate` keep their order before the M1 kinds.
    - A selection pushes one history entry. `popstate` applies the URL and pushes nothing. An invalid or repeated key selects nothing and sends no request.
    - `monitoring_window` shows the MR5 read. `monitoring_alert` shows the MR8 read, the alert and notification identity when present, and a control for each of its windows that selects `window`.
    - `monitoring_window` has the link `monitoring.window.promoteLink` to `/monitoring/windows/{id}`. `monitoring_alert` with an `alert_id` has the link `monitoring.alert.investigateLink` to its kept alert page. Both link texts state that the page is in English.
13. **AC13 — Freshness.** (S20 §UI; S20-A05; AT §Shared contract)
    - Each read of an open view goes through `freshness.open`. Keys: `monitoring-topics`, `monitoring-topic:<key>`, `monitoring-windows:<key>:<cursor>`, `monitoring-captures:<key>:<cursor>`, `monitoring-window:<id>:<cursor>`, `monitoring-capture:<id>`, `monitoring-assessments:<method>:<topic>:<cursor>`, `monitoring-assessment:<method>:<id>`, `monitoring-snapshots`, `runtime-health`, `source-capability:x-recent-search`.
    - Each list view shows one page. "Next" and "First page" replace the page. No M1 lease or envelope is built from two or more reads.
    - A revalidation (timer, focus, navigation) makes one read for each open key. Each `accepted` or `duplicate` receipt of a command with a topic starts one MR2 read of that topic; it is the revalidation of the key `monitoring-topic:<key>`. For MC5 and MC6 the topic is the topic view that sent the command. This read is the only exception; there is no other timer or poll (S20-G19). For a new topic this read is also the first read of the opened key: the navigation starts no second read of it (S20-R1-C2).
    - `openExisting` makes two MR2 reads of the opened key: the recovery read, and the navigation revalidation read of the topic view that opens (S20-GF2).
    - A withheld, expired or failed governed view removes each governed value of that view: text, metrics, counts, excerpts, copied labels, accessible names and announcements. A language switch after that shows none of them.
    - A late response for a closed or replaced key changes nothing.
14. **AC14 — Command and form state model.** (S20 §Invariants, §Failure and recovery; S20-A02; AT §Shared contract "conflicts preserve the human's draft")
    - State facts of `monitoring-form.mjs`, one state for each topic key and one for the new topic, kept in screen memory only:

      | Fact | Start event | End events |
      |---|---|---|
      | F1 `stored` (version, settings) and `allowed` | `loaded` with a read number not below `last_read` | the next applied `loaded` |
      | F2 `edited`, `base_version` | `edit` | `loadCurrent` when its read applies; `openExisting` for the state of the opened topic; an applied `loaded` whose settings equal `edited` |
      | F3 `in_flight` `{kind, request_id, body, topic_key}` (one topic key; the key field of the new-topic form is read-only while F3 or F4 is set) | `save`, `confirmActivation`, `pause`, `collect`, `assessVolume`, `assessControversy`, `resend`, a `keepMine` that sends | `accepted`, `duplicate`, `refused`, `conflict` or `uncertain` for that `request_id` |
      | F4 `uncertain` `{kind, request_id, body, topic_key}` | `uncertain` | `accepted`, `duplicate`, `refused` or `conflict` of the resend; for `save`, `activate` and `pause` a `checkSaved` read that proves the effect, or `discardUncertain` after a `checkSaved` read that does not prove it; for `collect` and the two assessment kinds `discardUncertain` |
      | F5 `conflict` `{kind, current_version, keep}` | `conflict` | `loadCurrent` when its read applies; `keepMine` when its command starts; `openExisting` or the next `save` for the new-topic state; for a kind other than `save`, an applied `loaded` with version ≥ `current_version` |
      | F6 `confirming` `{version, first_window_end}` | `openActivation` | `confirmActivation`; `cancelActivation`; an applied `loaded` with another version or without `activate_topic`; `leaveTopic` |
      | F7 `check` (`idle`, `pending`, `failed`) | `checkSaved`, `loadCurrent`, `keepMine`, `openExisting` | the end of that read; `leaveTopic` sets `idle` |
      | F8 `last_read` | the first `loaded` | never |
    - **Proof of effect** for `checkSaved`: `save`, an MR2 revision (or `current`) with `request_id` equal to `m1:configure:<request_id>`; `activate`, an activation with `m1:activation:<request_id>`; `pause`, that activation with `enabled` false. For `collect` and the two assessment kinds no read proves the effect (S20-G18).
    - **New-topic state**: an `accepted` or `duplicate` `save` opens the topic view of that key, gives the retained later edit to the state of that key and resets the new-topic state.
    - Rules (each has a positive oracle, and a mutation in the checker):
      - R1 A read with a number below `last_read` changes nothing.
      - R2 An applied read sets F1. When F2 is not dirty, it also sets `edited` and `base_version`. When F2 is dirty, both stay, and `monitoring.form.newerVersion` shows when the versions differ. Dirty means that the canonical JSON of `edited` differs from that of `stored.settings`.
      - R3 While F3 or F4 is set for a topic, no other command of that topic starts, except `resend`.
      - R4 `resend` sends the retained `request_id` and body unchanged.
      - R5 `conflict` of a save keeps `edited`. For a saved topic it offers `loadCurrent` and `keepMine`. `keepMine` starts one MR2 read and then sends MC1 with `edited`, the version of that read and a new `request_id`, only when `allowed` holds `configure_topic`; else F5 stays with `keep` true.
      - R6 `confirmActivation` sends MC2 with the version and the end that the confirmation showed. No other event sends MC2. An `accepted` save starts no activation.
      - R7 `accepted` and `duplicate` keep an edit that the marketer made after the send. For `save` they set `base_version` to the `version` of the receipt.
      - R8 `leaveTopic`, `localeChanged`, `readFailed`, focus and timer events change no F2, F3, F4 or F5 fact.
      - R9 An answer for topic A changes only the state of topic A, also when topic B is open.
      - R10 No reachable state has zero controls, except while F3 or a pending F7 is set; each such state ends with the end of that request.
      - R11 An assessment command never starts by a read, a resend is never automatic, and a control starts one command for each activation.
      - R12 `collect` and the two assessment commands keep their typed or selected inputs after `refused`, `conflict` and `uncertain`.
      - R13 Each `accepted` or `duplicate` starts exactly one MR2 read of that topic. `refused`, `conflict` and `uncertain` start none (S20-G19).
      - R14 A `monitoring_topic_version_conflict` on the new-topic state offers `openExisting` and no `keepMine`. `openExisting` makes two MR2 reads of that key (the recovery read, then the navigation revalidation read), opens the topic view of that key when the recovery read applies, shows the settings of the newest applied read, sends no command (S20-GF2), and keeps the new-topic draft (key and settings) in screen memory (S20-G20).
    - Controls (`offers(state)`, one pure function; the screen and the checker read it):

      | State | Offered |
      |---|---|
      | clean, no F3–F6 | `edit`, and each command of `allowed`; no `save` |
      | dirty, no F3–F6 | the same and `save`, `loadCurrent` |
      | F3 set | `edit` |
      | F4 set for `save`, `activate` or `pause`, `check` `idle` or `failed` | `edit`, `resend`, `checkSaved` |
      | F4 set for `save`, `activate` or `pause`, a `checkSaved` read did not prove the effect | `edit`, `resend`, `checkSaved`, `discardUncertain` |
      | F4 set for `collect` or an assessment kind | `edit`, `resend`, `discardUncertain` |
      | F5 set for `save` of a saved topic | `edit`, `loadCurrent`, `keepMine` |
      | F5 set for `save` of the new-topic state with `monitoring_topic_version_conflict` | `edit`, `openExisting` |
      | F5 set for `save` of the new-topic state with another reason | `edit`, `save` |
      | F5 set for another kind | `edit`, `reload` |
      | F6 set | `confirmActivation`, `cancelActivation` |
      | F7 `pending` | `edit` |
    - The confirmation shows the version and the first-window value as read-only text (S20-G21). It has no input for them.
    - The result text of an MC3 `duplicate` is `monitoring.pause.alreadyPaused` with the version and the start time of the named activation. The next MR2 read shows the true `polling_state` (S20-G9).
    - An event that the state does not offer changes nothing and has no effect.
    - Integer fields use the S16 rule `^(0|[1-9][0-9]*)$` with the setting range. A field with an error keeps its text, and `save` sends nothing.
    - While a form is dirty, `beforeunload` calls `preventDefault()`. The client uses no browser storage.
15. **AC15 — Model checker.** (S20 §UI; AT §Shared contract)
    - `tests/client/monitoring-form-check.mjs` explores each order of events of the reducer, up to the depth of the profile, against a model owner with two topics and a second writer. The alphabet has each event of AC14, each response kind, a lost response, a response that arrives after `leaveTopic`, an older read after a newer read, a second-writer revision, activation and pause, and a language change.
    - The model computes each expected fact from the events and the rule text, not from the reducer state. An exemption cites a rule ID of AC14.
    - The checker asserts R1–R14, the F1–F8 start and end events, the control table in each reached state, and that each event of the alphabet occurs in at least one path.
    - `tests/client/monitoring-form.test.mjs` runs the default profile and one mutation for each of R1–R14 and for each fact F2–F7 (a dropped end event); each mutation fails the checker.
    - Bounds: the default profile has depth 8 and at most 2,000,000 distinct states; the deep profile has depth 12 and at most 20,000,000. The checker returns `{states, transitions, depth, exhausted, seconds}`. The default test asserts `depth` 8, `exhausted` true (no state of depth 8 or less is unexplored) and at most 2,000,000 states. It asserts no time. `implementor/S20-report.md` records the five values of both profiles.
16. **AC16 — Text, languages and keys.** (S20 §UI; S20-A05; UD-03)
    - Each visible text of M1 comes from `catalogs.mjs` keys `monitoring.*` in EN and KO, through `MONITORING_DISPLAY` and one total display function. Null, unreadable, wrong type and unknown code each have a catalog text. `tools/check_client.mjs` passes.
    - New registries: `smi_monitoring/alerts/codes.py` (`VOLUME_OUTCOMES`, `VOLUME_LIMITATIONS`, `VOLUME_CODES`) and `smi_monitoring/semantic/codes.py` (`CONTROVERSY_STATUSES`, `CONTROVERSY_OUTCOMES`, `CONTROVERSY_REASONS`, `CONTROVERSY_LIMITATIONS`, `CONTROVERSY_CODES`). The owners import their codes from them. The string values do not change.
    - Each value that an owner can write to a field that M1 shows has a text in EN and KO: attempt states and reasons (`RECENT_X_CODES`, `POLLING_CODES`, the cost pause codes that polling stores), outcomes, statuses, limitations, positions, capture states, coverage values, missing fields, metric names, sampling methods, sample kinds, sample classes, polling states, stalled reasons, blockers, the 54 reasons, the text codes, the ten result-statement keys with each code, actor kinds, usage names, policy flags, `collection_status`, `declared_coverage` and `field_coverage`. No stored English sentence of a producer shows in M1.
    - Stored text (query, topic key, caption, excerpt, actor ID, policy ID) renders as text nodes. Source language stays unchanged. A source link shows only when `workspace.source_link` accepts it, with `rel="noreferrer"`.
    - Key rules: K1 Escape closes the open activation confirmation and puts the focus on the control that opened it, or on the polling panel heading when that control is not in the page. K2 Enter in a single-line field starts no command. No other M1 key handler exists. Enter and Space on a native control keep the browser behavior.
    - After each command result, a polite live region states the result one time. After each MC2 or MC3 result, success or refusal, the focus goes to the polling panel heading. When `cancelActivation` or a read closes the confirmation, the K1 focus rule applies (S20-G28).
17. **AC17 — Recorded W02 acceptance and documents.** (S20 §Data; S20-A04; W02 draft)
    - The new owner record file `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md` names the product owner, the date 2026-12-02, decision D8, the scope of AC9 and the three rules: (1) the receipt time is only an upper bound on capture and measurement time; (2) a page with no next token is a complete sample of the provider's results for the literal query, with market coverage unknown; (3) a saturated window supports only a lower-bound crossing claim, and saturated baselines and non-crossings stay not assessable.
    - The W02 decision file has the status `resolved`, the product owner, the date and the same scope, and it links the owner record file.
    - ADR 0019 and ADR 0023 each get the W02 draft paragraph as a new last paragraph; their other text does not change. `docs/monitoring.md` gets the W02 draft text in place of each sentence that states that the live-page versions are not enabled. Its heading list does not change.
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
| E15 | C2.5 | App with a volume threshold and no controversy threshold | MR1 `methods.controversy.threshold` null; `model_ready` as composed; MR2 has no `assess_controversy`; MC6 503 `controversy_threshold_unconfigured`; MC5 works | AC1, AC5 |
| E16 | C2.5 | App with topic defaults `cadence_minutes` 17 and `retention_hours` 72 only | MR1 `defaults` has 17 and 72 and the installed values `cushion`, 120, 50, `offline-x` for the others | AC1 |
| E17 | C2.7 | `[review]` maximum display age 10 s; a capture with `retain_until` 5 s after `checked_at`; then 60 s after | `display_valid_until` is `checked_at` + 5 s; then `checked_at` + 10 s | AC6 |
| E18 | C2.8 | 130 windows of one topic; follow MR3 with `limit=50` | pages of 50, 50 and 30; each of the 130 IDs occurs one time; `window_count` 130 | AC2 |
| E19 | C2.8 | 120 volume assessments; follow MR7 with `limit=50` | 50, 50 and 20 rows; each ID one time (the oldest 20 are behind the installed list of 100) | AC3 |
| E20 | C2.8 | 105 attempts of one topic; the uncertain attempt of `next_window_end` is older than the newest 100 | `attempts` 100, `attempt_count` 105, `attempts_truncated` true; `polling_state` `interval_blocked`; `blocking_attempt` is that uncertain attempt, and the polling panel shows its state and its cost link (S20-R1-C1) | AC1, AC11 |
| E21 | C2.9 | Feature pair: an MC1 edit while the topic has an enabled activation | `configured`; the activation row is unchanged; MR2 `polling_state` `reactivation_required`; `run_due` gives `waiting` with `monitoring_poll_reactivation_required` and sends no request | AC4 |
| E22 | C2.9 | Feature pair: live-page volume version with offline windows of 1 and 4 posts, threshold 1/3/3 | `significant_change`, `count_bound` `exact`, `sample_kind` `synthetic_sample`; M1 `comparison` has exactly the five keys of AC3; the outcome, the limitations and the four count values equal those of version 1; the version 1 owner comparison has no `detection_count_bound` | AC9, AC10 |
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
| E33 | C3.3, C3.11 | MC1 `cadence_minutes` as an integer of 5,000 digits; then on MC1, MC2 and MC4 `expected_head` 0, −1, 2,147,483,648, `true`, `1.0` and absent; `null` on MC2 and MC4; `null` on MC1 for a new key | 400 reason null; then 400 `invalid_monitoring_head` for each; then `configured` with `version` 1; no row for each refusal | AC4, AC5 |
| E34 | C3.4 | Topic key segment `..`, `%2e%2e`, `A`, 81 characters, `쿠션` (percent-encoded): MR2, MR3 and MR4; then MC1–MC4 | each GET 404 `monitoring_topic_not_found`; each POST 400 `invalid_monitoring_topic_key`; no row; no file access (the shell is E155) | AC1, AC4 |
| E35 | C3.5 | MC1 empty body; missing `payload`; `payload` `[]`; `payload` without `query`; with an extra key `method_version`; duplicate key `payload` | 413 with reason null (S20-GF1); `invalid_monitoring_request`; `invalid_monitoring_request`; `invalid_monitoring_topic`; `invalid_monitoring_topic`; 400 with reason null; no row | AC4 |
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
| E50 | C4.4, C4.7 | `git grep` of `not enabled`, `W02 is open`, `W02 is accepted and enabled` and `open decisions W01` in `docs/`, `src/` and `implementation-roadmap/` | new text: `docs/monitoring.md` (4 places), `docs/roadmap.md:59`, the docstrings `alerts/store.py:170` and `semantic/store.py:42`, the `AGENTS.md` files of `alerts/` and `semantic/`, `implementation-roadmap/README.md:15`, `decisions/002`, and the trace rows FR-C02 and FR-C03 in `source/plan_source.json`, `traceability.json` and `traceability.md`. Unchanged: spec 19 and its text in `plan_source.json` and `plan.json`, with the interface sentence that `test_r92` counts one time and `Live-page method versions are enabled only under an accepted W02.`; the texts of specs 05, 20, 23 and 32; the W02 planning entries of the plan sources, `implementation-sequence.md` and `verification-results.txt`; `decisions/003`. `docs/costs.md:292` states the product version | AC17 |
| E51 | C4.5 | Each command that the changed docs sections tell a developer to run | runs one time as written with the stated result; `git status` stays clean | AC17 |
| E52 | C4.6 | Numbers in the changed docs: 97 tables, 54 reasons, 15 routes, list caps 50 and 100 | equal to the code; a docs test reads each number | AC17 |
| E53 | C4.7 | The existing tests of the Risk flags list | changed only as listed there; each other existing test passes unchanged | AC18 |
| E54 | C4.8 | "never dispatches twice", "every window", "all assessments" in the changed docs sections | each sentence names its bound (100 attempts shown, page limits, one topic and end) | AC17 |
| E55 | C5.1 | Each code of `M1_REASONS` | one emitter, one `monitoring.reason.<code>` text in EN and KO; the client map and the Python tuple are equal | AC16 |
| E56 | C5.2 | An unknown attempt reason `future_code`; an unknown outcome `x`; an unknown limitation `<script>` | `monitoring.value.unknown` text; the raw code only in `data-value`; no element is made from it | AC16 |
| E57 | C5.3 | The Python code sets and the client maps | the test reads both with one shared reader and with a near-miss control (one code removed) that fails | AC16 |
| E58 | C5.4 | Each code that `run_due` stores in an attempt `reason`, the cost pause codes included | MR2 returns it unchanged; the screen shows its text | AC16 |
| E59 | C5.5 | `activation_blockers` against MC2 for `suggested_first_window_end`, for each of the ten blockers and for an unusual valid query of 200 `_` characters | `activate_topic` is offered exactly when MC2 answers `activated`; the first blocker equals the MC2 reason | AC1, AC4 |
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
| E75 | C6.9 | MC2 equal replay after a pause, a revision, a policy revocation and 8 days | `duplicate` with the first `activation_id` and the sent `expected_head` as `version`; the activation stays paused | AC4 |
| E76 | C6.9 | MC3 for activation A after a pause and a new activation B | `duplicate` with the ID of A; B stays enabled; the text is E130 | AC4 |
| E77 | C6.9 | MC4 for an existing end with an old `expected_head` | `duplicate` with the window ID | AC5 |
| E78 | C6.9 | MC5 and MC6 equal replay, unchanged configuration, after the support is withdrawn | `duplicate` with the saved IDs and outcome; no model call | AC5 |
| E79 | C6.9 | Bad CSRF, a foreign Origin, and an invalid body in one request | 403 before the body error | AC4 |
| E80 | C6.10 | Two MC2 calls with different request IDs pass the lock barrier at one time | one `activated`; the other `monitoring_poll_already_active`; one enabled row | AC4 |
| E81 | C6.10 | MC4 at version 1 while an MC1 to version 2 holds the lock | after the MC1 commit: 409 with `expected_head` 1 and `current_head` 2; no window | AC5 |
| E82 | C6.10 | MC3 while `run_due` waits in the provider call | `paused`; the response is `discarded` with `monitoring_poll_authority_changed`; the attempt and its cost row stay | AC4 |
| E83 | C6.11 | The parity map | each item has its M1 place or its drop decision | AC18 |
| E84 | C6.12 | With MR2, MR3, MR5, MR8 and MR7 views open, a second writer adds a revision, a window and an assessment, withdraws a post and pauses; fire the timer and focus | each view shows the new state after one read for each key; no page load | AC13 |
| E85 | C6.12 | One lease for each governed read kind (MR4, MR5, MR6, MR8) and each result (available, no body, withheld envelope, error, expired) | the lease ends at that response's `display_valid_until`; a withheld envelope clears the view; an error keeps the view until the lease ends | AC13 |
| E86 | C6.12 | A late MR5 response for page 1 after "Next"; after another window is selected; after the view closed | no change of the shown view | AC13 |
| E87 | C6.13 | Each pair of AC14 events in both orders | AC14 rules R1–R14 hold | AC14, AC15 |
| E88 | C6.13 | Topic A save is lost; the marketer opens topic B, saves it, and returns to A | A shows `uncertain` with its text; B is saved; no request of A is sent again without `resend` | AC14 |
| E89 | C6.13 | The confirmation is open for version 1; a second writer saves version 2; the timer fires | the confirmation closes; `monitoring.activation.versionChanged` shows; no MC2 is sent | AC14 |
| E90 | C6.13 | Two tabs save different settings from version 1 | the second gets the conflict with `current_head` 2 and keeps its text; `keepMine` saves version 3 | AC14 |
| E91 | C8.1 | Fixtures of periodic windows, attempts, assessments and alerts | made by `run_due` with the simulated HTTPS boundary, `poll`, `detect` and the S19 builder; a row names the producer of each hand-made SQL row | AC19 |
| E92 | C8.1 | The client stub | its bodies come from `monitoring-values.mjs`; a removed key or a changed list shape fails the Python comparison | AC19 |
| E93 | C8.2 | Expected counts, ratios and times in the S20 tests | literals | AC19 |
| E94 | C8.3 | Each S20 assertion over a list | the test also asserts the exact length of the list | AC19 |
| E95 | C8.4 | Each expected value of this table | one assertion, and a near-miss control for the count bound, sample kind and reason rows | AC19 |
| E96 | C8.5 | After a later decision that changes a value of this contract | each row that states the old value is changed before the gate | AC19 |
| E97 | C8.6 | Each key that the M1 projections read from an owner value | a test runs the real producer and asserts a non-null value equal to the owner value | AC19 |
| E98 | S20-A01 | Empty database with no catalog, campaign or KB row; offline route; MC1; MC4 for a baseline window of 1 post and a detection window of 4 posts; MC5; MC6 with a simulated model of 2 concern and 2 counterposition posts | `significant_change` with 1, 4, 3 and ratio 4; `possible_controversy`; the inspector shows method, windows and coverage; campaign, task and KB tables have 0 rows | AC1–AC5, AC11 |
| E99 | S20-A02 | Activate version 1; collect; save version 2; run the worker; MC2 for version 2; MC3; MC2 again | no request after the save; MC2 `monitoring_poll_already_active`; `paused`; `activated` with `topic_version` 2; `polling_state` `active` | AC4 |
| E100 | S20-A02 | Resume with `first_window_end` of a collected interval, and of an uncertain interval | 409 `monitoring_poll_interval_attempted`; `suggested_first_window_end` is a boundary with no attempt; one window and one attempt for each end | AC1, AC4 |
| E101 | S20-A02 | Resume with the end of a window that only the offline collection made | `activated`; the next `run_due` returns `duplicate` and moves to the next interval with no request | AC4 |
| E102 | S20-A03 | S19 builder: baseline page of 2 posts (unsaturated), detection page of 10 posts with `pagination_remaining` true; MC5 with threshold 1/3/3 | `significant_change`; `count_bound` `lower_bound`; EN text `at least 10`, `at least 8`, `at least 5`; saturation, receipt time and `live_page_sample` text shown | AC9, AC10 |
| E103 | S20-A03 | The same pair with the saturated page as the baseline; then a saturated detection below the threshold | `not_assessable`; limitation `collection_saturated`; `comparison` null; no count text | AC9, AC10 |
| E104 | S20-A03 | A saturated window; MC6 with positions 2 and 2, then with a result below the threshold | `possible_controversy` with `at least 2` for both; then `status` `succeeded`, `not_assessable`, reason `collection_saturated`, no alert | AC9, AC10 |
| E105 | S20-A04 | Construct `ReviewApp` and `PilotComposition.runtime`; construct each owner with the argument omitted | the live-page versions in both compositions; version 1 for each owner with the argument omitted; `MonitoringStore`, `AlertInvestigations` and `quality/store.py` build version 1 | AC9 |
| E106 | S20-A04 | A `method_version` key in an MC5 or MC6 payload, a query key, a `[monitoring]` configuration key and a CLI flag | 400 `invalid_monitoring_request`; 400 or ignored by the POST route with the product version saved; the installed configuration refusal; the installed argument refusal | AC9 |
| E107 | S20-A05 | MR5, MR8, MR6 and MR4 views open; revoke the policy; fire the timer one time | text, metrics, counts, excerpts, accessible names and live-region text are gone; IDs, outcome and states stay | AC13 |
| E108 | S20-A05 | The same, then a language switch, "Next", a late response and `pageshow` | no removed value comes back | AC13 |
| E109 | K1 focus | Escape with the focus on: the confirm button; the cancel button; the control that opened it; a settings field; a window row; the inspector heading | first three: the confirmation closes, the focus is on the opening control; last three: K1 also closes an open confirmation; with no open confirmation nothing changes | AC16 |
| E110 | K2 focus | Enter with the focus on: topic key field; query field; each number field; window-end field; topic filter; baseline select | no command starts and no page load | AC16 |
| E111 | Text | Topic key, query, caption, policy ID and actor ID that hold `<img src=x onerror=1>` where the owner accepts it | shown as text; no `IMG` or `SCRIPT` element; no `innerHTML` use in the three modules | AC16 |
| E112 | S20 §UI | On the topic view select a window, then an assessment, then its baseline window; use Back three times and Forward one time | one history entry for each selection; the inspector follows the URL; `popstate` pushes no entry | AC12 |
| E113 | C3.5 | `?window=abc`; `?window=<id>&window=<id>`; `?assessment=other:<id>`; `?assessment=volume:<id>&window=<id>`; `?lineage=<task_id>&window=<id>` | nothing selected and no request for the first three; the assessment; the task lineage | AC12 |
| E114 | C6.6 | Inspector on: a window with a promotion link; an assessment with an `alert_id`; an assessment with no alert | `monitoring.window.promoteLink`; `monitoring.alert.investigateLink` to `/monitoring/alerts/{id}` or `/monitoring/semantic-alerts/{id}`; no investigation link | AC12 |
| E115 | S20-A04, S20-Q1 | The enablement commit and its parent | the parent: both compositions omit the argument, and the version tests of the Risk flags table pass unedited; the enablement commit changes only the two compositions, the two `PRODUCT_METHOD_VERSION` constants, the files of AC17 bullets 1 to 3 and E50, and the test entries that depend on a version, an ADR hash or the decision status, and it may add new test files whose subject is the enablement, for example `tests/test_s20_enablement.py` (S20-GF3); the owner record file holds the product owner, 2026-12-02, D8, the scope and the three rules | AC9, AC17 |
| E116 | C5.5, S20-G1 | Topic with 1,000 windows; MR2; MC2 for `suggested_first_window_end` | `activation_blockers` `[recent_x_window_limit]`; no `activate_topic`; MC2 409 `recent_x_window_limit`; no row | AC1, AC4 |
| E117 | C5.5, S20-G2 | Enabled activation, policy `can_process` false, query `!!`; MR2 and MC2 | blockers `recent_x_collection_not_permitted`, `live_x_literal_query_required`, `monitoring_poll_already_active` in this order; MC2 409 `recent_x_collection_not_permitted` | AC1, AC4 |
| E118 | S20-G3 | Enabled current activation; the owner clock is 8 days after `next_window_end`; `run_due`; MR1 and MR2 | `waiting` with `invalid_recent_x_window`, no attempt row; `polling_state` `stalled` in both reads; `stalled_reason` `invalid_recent_x_window`; its text in EN and KO | AC1, AC11 |
| E119 | C2.4, S20-G3 | `window_minutes` 10,080, then 10,079: MC1, MR2, MC2 | both `configured`; 10,080: blockers `[live_x_recent_time_limit]` and MC2 400 `live_x_recent_time_limit`, no row; 10,079: no blocker and `activated` | AC1, AC4 |
| E120 | C6.1, S20-G3 | `window_minutes` 10,080 activated by the CLI; `run_due` 30 s after the end; MR2 before and after | the CLI result of `f42c03f8` (`activated`); `waiting` with `live_x_recent_time_limit`; `stalled` with that reason in both reads | AC1, AC4 |
| E121 | S20-G3 | Enabled current activation and 1,000 attempts of the topic, none for `next_window_end`; control with 999. Then paused: MR2 and MC2 | `stalled` with `monitoring_poll_occurrence_limit`; control `active`; blockers `[monitoring_poll_occurrence_limit]` and MC2 409 with that reason | AC1, AC4 |
| E122 | C2.4, S20-G3 | `max_records` 50; workspace with 19,991 observations, then with 19,990 | 19,991: an enabled activation is `stalled` with `recent_x_observation_limit`, and with no activation MC2 is 409 with that reason; 19,990: `active`, and MC2 `activated` | AC1, AC4 |
| E123 | S20-G3 | An enabled activation with 1,000 windows of the topic: `next_window_end` with no window; then with a window that the offline collection made | `stalled` with `recent_x_window_limit`; then `active`, and `run_due` gives `duplicate` | AC1 |
| E124 | S20-G4 | EN and KO render of the refusal `invalid_monitoring_head` | one catalog text `monitoring.reason.invalid_monitoring_head` in each language; one emitter in `monitoring_reads.py` | AC16 |
| E125 | C2.9, S20-G5 | Window for end T at cadence 60; MC4 for T 13 days later; MC4 for T after a cadence edit to 45; MC4 for another end of 13 days ago with no window | `duplicate` with the window ID two times; 400 `invalid_recent_x_window` | AC5 |
| E126 | C2.9, S20-G6 | MC4 with 20,000 observations: no offline route; a file whose 200 records all exist; a file with one new record | 503 `recent_x_fixture_unavailable`; `collected`; 409 `recent_x_observation_limit`, no window | AC5 |
| E127 | C6.9, S20-G7 | MC1 with ID R on topic `a`, then R and the same payload on topic `b`; a Python `configure` with the plain ID `r1` on `a` and on `b`; the stored digest of the plain ID | `configured`; 409 `monitoring_topic_request_conflict`, no topic `b`; `configured` two times; the digest equals that of `f42c03f8` | AC4 |
| E128 | S20-G8 | Each command with each status of the receipt table | each of the eight keys has the value of the table, one assertion for each cell; no other key | AC4, AC5 |
| E129 | C3.7, S20-G10 | MC3 with, set by SQL, the current revision `document` a list; the policy `document` a list; both | `paused` each time; `enabled` false; no other row changes | AC4, AC7 |
| E130 | C6.9, S20-G9 | Tab 1 pauses A and activates B; tab 2 sends MC3 for A | tab 2 shows `monitoring.pause.alreadyPaused` with the version of A, the live region states it one time, and the next read shows `active` with B | AC14, AC16 |
| E131 | C5.5, S20-G11 | 50 topics; then 49 topics; then a topic with 100 revisions | MR1 without `configure_topic`, and MC1 for a new key 409 `monitoring_topic_limit`; MR1 with it; MR2 without it, and MC1 409 `monitoring_topic_revision_limit` | AC1, AC4 |
| E132 | S20-G11, S20-A01 | Empty database, no policy; the topics view as operator; then one stored policy | no `configure_topic`; `monitoring.form.noPolicy` shows and no form; MC1 400 `monitoring_source_policy_not_found`; then the form shows | AC1, AC11 |
| E133 | C5.5, S20-G12 | A topic with 1,000 windows; then a workspace with 20,000 observations; controls 999 and 19,999 | MR2 without `collect_offline` for each limit; with it for each control; MC4 for a new end 409 `recent_x_window_limit` for the first | AC1, AC5 |
| E134 | C5.5, S20-G13 | 5,000 volume assessments; 20,000 volume request rows; the same two for controversy; controls one below | MR2 without the action of that method, with the action of the other; the command for a new pair or window is 409 `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `monitoring_semantic_assessment_limit`, `monitoring_semantic_request_limit`; each control offers the action | AC1, AC5 |
| E135 | C6.9, S20-G14 | MC6 for window W with: no route; credential absent; credential `"  "`; transport of another mode; `provider` transport with `enabled` false. Then the credential present and MC6 again | `model_ready` false, no `assess_controversy`, `monitoring.controversy.configurationRequired`; 503 `model_route_unavailable`, `model_credential_unavailable` two times, `model_transport_classification_mismatch`, `model_live_disabled`; no claim row and no request row; then `assessed` with one model call | AC1, AC5, AC11 |
| E136 | C6.1, S20-G14 | Python `SemanticAlerts.detect` with an absent credential | the `blocked` claim of `f42c03f8` with `model_credential_unavailable` | AC5 |
| E137 | C6.9, S20-G15 | MC5 request R at threshold 1/3/3, restart with 2/3/3, R again; MC6 request S, restart with another model route, S again | 409 `detection_request_conflict`; 409 `semantic_request_conflict`; no new row; no model call; the inputs stay | AC5, AC14 |
| E138 | C2.1, S20-G16 | MC5 with detection in `cushion` and baseline in `serum`; with baseline equal to detection; with a baseline later than the detection. MR7 `topic=cushion`, then `topic=serum` | `not_assessable` with `topic_incomparable`; `native_publication_incomparable` and `windows_incomparable`; `windows_incomparable`; the 3 rows for `cushion`; 0 rows for `serum` | AC3 |
| E139 | C3.5, S20-G17 | MR1 `?x=1`; MR3 `?limit=5&limit=6`; MR7 `?method=volume&method=volume`; MR5 `?topic=cushion` | each 400 `invalid_request`, reason null; no owner call | AC1–AC3 |
| E140 | C3.5, S20-G17 | MR7 with no `method`, `method=semantic`, `topic=Cushion`, `topic=unknown`; MR5, MR6 and MR8 with `not-a-uuid` and with an uppercase UUID; MR8 `/assessments/other/<id>` | 404 `monitoring_assessment_not_found` two times; `monitoring_topic_not_found` two times; `monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found` (volume), `monitoring_semantic_assessment_not_found` (controversy) two times each; `monitoring_assessment_not_found` | AC2, AC3 |
| E141 | C6.13, S20-G18 | The response of a `save` is lost; `checkSaved`: the revision holds the ID; then a case where only a second writer saved equal settings | MR2 `current.request_id` and the revision equal `m1:configure:<request_id>`, F4 ends; F4 stays and `discardUncertain` is offered | AC1, AC14 |
| E142 | C6.13, S20-G18 | The response of a `collect` of an old end is lost | `edit`, `resend` and `discardUncertain`, no `checkSaved`; `resend` gives `duplicate` with the window ID | AC14 |
| E143 | C6.13, S20-G19 | MC1 `accepted`, no timer; then an edit and `save`; then each other command `accepted`, `duplicate`, `refused` | one MR2 read after each `accepted` or `duplicate`, 0 after `refused`; the second `save` sends the new version and is `configured` | AC13, AC14 |
| E144 | C6.13, S20-G20 | New-topic form, key `cushion` that exists at head 3; `save`; `openExisting`; Back | 409 with `expected_head` 0 and `current_head` 3; `edit` and `openExisting` only; two MR2 reads of `cushion` (S20-GF2); the topic view shows the settings of version 3; no command is sent; the draft key and settings are still in the new-topic form | AC14 |
| E145 | C6.13, S20-G20 | The `save` of new key `a` is in flight; type `b` in the key field; the answer arrives | the key field is read-only and keeps `a`; the answer applies to the new-topic state | AC14 |
| E146 | S20-G21 | The open confirmation | the version and the first interval are text; no input, select or editable element holds them; MC2 sends exactly the two shown values | AC14 |
| E147 | C3.5, S20-G22 | MC2 `confirmed` `"true"`, `1`, `null`, `[]`, absent; then `false` | 400 `invalid_monitoring_request` for the first five; 400 `monitoring_activation_confirmation_required`; no row | AC4 |
| E148 | S20-G23 | `/monitoring/assessments` and `/monitoring/semantic-assessments` with 2 topics; select `cushion` in the filter; Back | no form element of MC5 or MC6; the link to `/monitoring/topics/cushion`; URL `?topic=cushion` and one MR7 read; then the unfiltered list | AC11, AC18 |
| E149 | C5.6, S20-G24 | EN and KO render of MR5 and MR8 for an offline and a live window and for each of the four method versions; then `coverage.limits`, `method.metric` and `method.uncertainty` changed by SQL to another sentence, and the version 1 sentence on a live-page row | the text of the text-code table; no stored English sentence in the KO page; then the M1 unreadable value in that field only | AC16, AC7 |
| E150 | C5.6, S20-G24 | `result_statement` of E98 (both methods), E102, E103 and of an assessment with lost support | ten keys; codes for the volume result of E98: `significant_change`, `distinct_x_posts`, `unknown`, `not_live`, `baseline_and_detection`, `registered`, `counts_exact`, `uncertainty_volume_live_page`, `receipt_not_recorded`, `none`; E102: `evidence` `counts_lower_bound` with 2, 10, 8, 5 and `limits` `listed`; E103: `decision` `not_assessable` and `counts_unavailable`; lost support: `support_unavailable` and each count null | AC3, AC16 |
| E151 | C3.7, C6.1, S20-G25 | `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00` in `instant()`, in `set_policy` `expires_at` and in the CLI `activate-x-topic`; controls: the times of `tests/test_s19_r1_fixes.py` | `invalid_recent_x_time` each time (the CLI: the failed result with that code); no row; the S19 receipt projection stays null for these times; each control is unchanged | AC7 |
| E152 | C3.12, S20-G26 | A fixture record with `captured_at` after the owner clock; MC4 | 503 `configuration_required`, reason `recent_x_fixture_unavailable`; no window and no capture row | AC5 |
| E153 | C4.7, S20-G27 | `test_r92`, `test_r26`, `test_r29`, `tests/test_graph_docs.py`, `tests/test_discovery_docs.py`, `tests/test_h1_round4.py`, `tests/test_h3_docs_freshness.py` and `tests/test_h3_registry_golden.py` after S20 | each passes with no edit | AC17 |
| E154 | K1 focus, S20-G28 | Escape after a re-render removed the opening control; a read that closes the confirmation and removes the opening control; MC2 `activated`; MC2 refused; MC3 `paused`; MC3 `duplicate`; MC3 refused | the focus is on the polling panel heading in each of the seven cases | AC16 |
| E155 | C3.4, S20-G29 | Shell GET `/monitoring/topics/A`, `/monitoring/topics/a%2Fb`, `/monitoring/topics/` + 81 characters, `/monitoring/observations/NOT-A-UUID`, `/monitoring/assessments/x`, `/monitoring/semantic-assessments/x`; then `/monitoring/topics/a/b`, `/monitoring/observations/x/y`, `/monitoring/topics/` | 200 shell with `monitoring.notFound` and no API request for the ID, six times; 404 three times | AC11 |
| E156 | C2.8 | 120 volume and 120 controversy assessments with one equal `recorded_at` (fixed clock); 3 activations with one equal `activated_at`; 3 captures with one equal `captured_at` and 2 with null | MR7 pages in descending `assessment_id`; activations in ascending `activation_id`; captures in ascending `observation_id`, the null times last; each ID one time | AC1–AC3 |
| E157 | C2.10 | MR9 with 51 investigations; one `question` of 501 code points; one `market_context` of 100,000 × U+0001 | 50 rows, `investigation_count` 51, `investigations_truncated` true; exactly the eight keys; each text 500 code points with its name in `truncated_fields`; HTTP 200 | AC3, AC8 |
| E158 | C5.1 | The five H3 registries after S20 | equal to `f42c03f8`; the three owner exceptions of the definition give their M1 reasons | AC16 |
| E159 | C2.9, S20-G3 | Cadence 60 and `window_minutes` 60; MC2 with a `first_window_end` on a boundary 6 days ago; then 8 days ago | `activated`; 400 `invalid_recent_x_window`, no row | AC4 |

C2.6 not applicable: S20 has no graph or seed input.
C3.8 not applicable: S20 reads no other language.
C7 not applicable: S20 starts no external program and adds no tool.

### Parity map

Pages: T = topics, D = topic detail, O = capture, V = volume history, W = volume assessment, S = controversy history, C = controversy assessment. T with a refused save and D with a refused save or poll are the pages 8 and 9.

| Item | Legacy render at `f42c03f8` | M1 place or decision | AC |
|---|---|---|---|
| P01 | T: Heading "Recent X monitoring topics" | `monitoring.topics.title`; navigation label `nav.monitoring` | AC18 |
| P02 | T: "Bounded offline fixture evidence, independent of scheduled KB keywords and frozen snapshot investigations." | `monitoring.topics.independentNote`; the sample kind shows for each window. Decision: the page no longer states that all evidence is offline | AC18 |
| P03 | T: Topic link and "revision N" | topic list link `/monitoring/topics/{key}` and `monitoring.field.version` | AC18 |
| P04 | T: No text for an empty list | `monitoring.topics.empty` (added) | AC18 |
| P05 | T: Panel "Configure a topic" (operator only) | `monitoring.form.newTopic` in the topics view; `monitoring.form.noPolicy` with no stored policy; `monitoring.operatorRequired` without the role | AC18 |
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
| P25 | D: "Bounded attempt receipt" JSON | labelled fields `requests`, `bytes_read`, `response_status`, `cooldown_seconds`. Decision: the raw JSON and its other keys (`route`, `bounds`, `request_bytes`, `elapsed_seconds`) are dropped from the attempt line; the window shows its own acquisition fields | AC18 |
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
| P44 | V: Field "Detection window ID" | Topic view: `monitoring.volume.detection`, a window selection and an ID field | AC18 |
| P45 | V: Field "Baseline window ID (empty records missing baseline)" | Topic view: `monitoring.volume.baseline` with the choice `monitoring.volume.noBaseline` | AC18 |
| P46 | V: Button "Assess volume" | Topic view: `monitoring.volume.assess` (MC5) | AC18 |
| P47 | V: "Detection requires a trusted monitoring operator and explicit server threshold configuration." | Topic view: `monitoring.operatorRequired`; `monitoring.volume.thresholdRequired` | AC18 |
| P48 | V: Refused form: the error text and both IDs kept | Topic view: `monitoring.reason.<code>`; the IDs stay (R12) | AC18 |
| P49 | V: "Latest 100 assessments" lines: time, historical outcome, current support | MR7 rows and pages. Decision: the 100 text is dropped | AC18 |
| P50 | V, S: No text for an empty history | `monitoring.assessments.empty` (added) | AC18 |
| P51 | W, C: Links "← Assessment history" (volume, controversy) and "Inbox" | `monitoring.assessment.back`; link `/inbox` | AC18 |
| P52 | W: Heading "Quantitative X assessment" | `monitoring.assessment.volumeTitle` | AC18 |
| P53 | W: "Historical outcome" and "current support" | `monitoring.field.outcome`; `monitoring.field.currentSupport` | AC18 |
| P54 | W: "Scoped sample: A → B distinct X posts; increase; ratio" | `monitoring.volume.comparison` with the count bound | AC18 |
| P55 | W: "No current quantitative claim. Evidence or comparison is unavailable or insufficient." | `monitoring.volume.noClaim` | AC18 |
| P56 | W: "Limitations:" or "None for this configured sample comparison" | `monitoring.limitation.<code>`; `monitoring.volume.noLimitation` | AC18 |
| P57 | W: Method JSON | labelled method fields. Decision: the raw JSON is dropped | AC18 |
| P58 | W, C: "Recorded by A (kind) at T" | three labelled fields; C says "Requested by", and M1 uses `monitoring.field.recordedBy` for both | AC18 |
| P59 | W: "Retained alert" link and "local notification" | `alert_id`, `notification_id` and `monitoring.alert.investigateLink` | AC18 |
| P60 | W: "Baseline window" and "Detection window" with the full window | window summaries and the control that selects `window` | AC18 |
| P61 | W: "Baseline missing." | `monitoring.volume.baselineMissing` | AC18 |
| P62 | S: Heading "Semantic X assessments" | `monitoring.assessments.controversyTitle` | AC18 |
| P63 | S: "One provisional automated product-quality controversy method. Mixed model positions are not independently verified controversy, sentiment, statistical significance or change over time." | `monitoring.controversy.note` | AC18 |
| P64 | S: "Configured distinct-post thresholds:" JSON | two labelled threshold values | AC18 |
| P65 | S: Field "Exact recent window ID"; button "Assess possible quality controversy" | Topic view: `monitoring.controversy.window`; `monitoring.controversy.assess` (MC6) | AC18 |
| P66 | S: "New assessments require a trusted monitoring operator, explicit controversy thresholds and model configuration. Saved assessments reopen without model access." | Topic view: `monitoring.operatorRequired`; `monitoring.controversy.configurationRequired`; `monitoring.controversy.reopenNote` | AC18 |
| P67 | S: Refused form: the error text and the window ID kept | Topic view: `monitoring.reason.<code>`; the ID stays (R12) | AC18 |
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
| P82 | All pages: browser titles "Recent X topics", "Recent X topic", "Recent X capture", "Quantitative X assessments", "Quantitative X assessment", "Semantic X assessments", "Semantic X assessment" | the title of each view from `monitoring.title.<view>` | AC18 |
| P83 | T: Topics in ascending key order | MR1 order | AC18 |
| P84 | T, D: Heading of the form panel and one form in it; V, S: one form in the history page | the topics view (new topic) and the topic view (all other forms); the history views have `monitoring.assessments.topicForms` | AC18 |
| P85 | T, D, V, S: Hidden fields `csrf` and `request_id` | the client sends the CSRF header and a new `request_id` for each command; F3 and F4 keep it for a resend | AC18 |
| P86 | T, D: Hidden field `expected_version` (0 on T, the current version on D) | `expected_head`: null for a new topic, `base_version` for a saved topic | AC18 |
| P87 | T, D, V, S: Required fields: topic key, settings, window end, detection window ID, window ID; the baseline is optional | the required mark `monitoring.form.required` on the same fields; the field error shows before a send | AC18 |
| P88 | D: The settings field holds the current settings; the panel is closed at first | MR2 `current.settings` fills the six fields. Decision: the panel is always open | AC18 |
| P89 | D: The posted key must equal the page key | the key is part of the path; the body has no key | AC18 |
| P90 | D: The query key `offset` for captures | the MR4 `cursor`. Decision: `offset` in an old link has no effect, and the first page shows | AC18 |
| P91 | D: Unknown topic: the 404 page with the not-found text and the link "Open campaign workspace" | the shell with `monitoring.notFound` and the navigation; the same for O, W and C | AC18 |
| P92 | T, D: `POST /monitoring/topics` and `POST /monitoring/topics/{key}`: a success opens the topic page | MC1; the topic view of the key and the live-region result (R13 reads the new revision) | AC18 |
| P93 | D: `POST /monitoring/topics/{key}/poll`: a success or a repeated end opens the window page | MC4; the result text with the control `monitoring.collect.openWindow` that selects `window` | AC18 |
| P94 | V: `POST /monitoring/assessments`: a success or a repeated request opens the assessment page | MC5; the result text with the link `monitoring.volume.openAssessment` | AC18 |
| P95 | S: `POST /monitoring/semantic-assessments`: a success or a repeated request opens the assessment page | MC6; the result text with the link `monitoring.controversy.openAssessment` | AC18 |
| P96 | T, D, V, S: Refused form notice: heading "Action needs attention", the text, the code, the link "Open campaign workspace" | `monitoring.result.refused` and the reason text at the form. Decision: the code shows only in `data-value`; the link is the navigation entry | AC18 |
| P97 | T, D, V, S: Recovery after a version conflict: the edits stay and the page asks for a new review of the inputs | `loadCurrent` and `keepMine`; on the new-topic form `openExisting` | AC18 |
| P98 | T, D, V, S: An unknown form field is refused with "The submitted form is invalid" | `monitoring.reason.invalid_monitoring_request`; M1 sends no other field | AC18 |
| P99 | All pages: a database failure gives the 503 page | the `unavailable` state of the view with the retry control of the freshness controller | AC18 |
| P100 | D: No text for zero attempts and zero windows | `monitoring.attempt.empty`; `monitoring.windows.empty` (added) | AC18 |
| P101 | D: The topic page without the operator role: no settings form and no collection form; all history shows | the same views with `monitoring.operatorRequired` | AC18 |
| P102 | V, S: Each history line is a link to the assessment | link to `/monitoring/assessments/{id}` or `/monitoring/semantic-assessments/{id}` in each row | AC18 |
| P103 | V, S: The form shows only with the role and a threshold; the threshold line shows only then | the threshold values show in the topic view for each reader; the form follows `allowed_actions` | AC18 |
| P104 | W, C: Embedded window: link "← Topic" | `monitoring.window.topicLink` to `/monitoring/topics/{key}` in the window summary | AC18 |
| P105 | W, C: Embedded window: heading "Recent X collection window" and "Window ID" | `monitoring.window.title`; `monitoring.field.windowId` | AC18 |
| P106 | W, C: Embedded window: link "Assess volume" | the link `monitoring.window.topicLink`; the volume form is in that topic view | AC18 |
| P107 | W, C: Embedded window: start and end | `monitoring.field.windowStart`; `monitoring.field.windowEnd` | AC18 |
| P108 | W, C: Embedded window: "Market coverage" | `monitoring.field.marketCoverage` with unknown | AC18 |
| P109 | W, C: Embedded window: JSON of coverage, acquisition, topic revision ID, collected by, imported at | labelled fields of the MR5 `data` in the inspector; the topic version in place of the topic revision ID. Decision: the raw JSON and the revision ID are dropped | AC18 |
| P110 | W, C: Embedded window: one panel for each capture | the MR5 `members` pages in the inspector with the fields of P32 to P40 | AC18 |
| P111 | W: Nested captures with lost support: no text, the state shows | the capture `state` text; `body` null | AC18 |
| P112 | O, D: Panel "Acquisition and metric meanings" is closed at first | a native `details` element with `monitoring.capture.acquisition` | AC18 |
| P113 | C: Usable finding "True" or "False" and a null reason "None" | `monitoring.value.yes`, `monitoring.value.no`; `monitoring.value.none` | AC18 |
| P114 | W: The words "Baseline window" and "Detection window" as headings | `monitoring.volume.baselineWindow`; `monitoring.volume.detectionWindow` | AC18 |

## Interfaces touched

- **`/api/v1`**: 15 new routes MR1–MR9 and MC1–MC6. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `M1_REASONS`.
- **Pages**: the seven shell URLs of AC11 replace the English pages. Five form POST routes are retired (AC18).
- **`src/smi_review`**: new `monitoring_reads.py`; `app.py`, `http.py` (`BUNDLED_ASSETS`), `views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`, `configuration/composition.py`; `static/client/`: new `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`; `entry.mjs`, `catalogs.mjs`, `static/review.css`.
- **`src/smi_monitoring/recent`**: bounded reads for windows, captures and policies; counts of topics, windows, observations and policies; the validity port; tolerant decode; `poll(..., expected_version=None)` with an existing window before the document reads; the version conflict carries both heads; a public port for the workspace lock; `StateUnreadable`.
  - `configure` (S20-G7): only for the prefix `m1:configure:`, the workspace lookup and the topic key in the digest (AC4, E127).
  - `route.instant` (S20-G25): an out-of-range time gives `invalid_recent_x_time` for each caller (AC7, E151). `polling`, `alerts`, `semantic` and `promotion` import this function.
- **`src/smi_monitoring/polling`**: owner counts, polling state, stalled reason and blockers; `IntervalAttempted`; `ActivationNotFound`. `codes.py` does not change.
  - `activate(..., require_runnable=False)` (S20-G1 to S20-G3, S20-Q10): with `True` the run-time checks and the attempt check run (AC4, E116–E122). The default keeps the results of `f42c03f8` (E61, E120).
  - `deactivate(..., activation_id=None)` (S20-G10): with an ID it reads only the activation row (AC4, E129). The default keeps the results of `f42c03f8` (E61).
- **`src/smi_monitoring/alerts` and `semantic`**: bounded history page with an optional topic; assessment and request counts; validity port; `codes.py`; `PRODUCT_METHOD_VERSION`; tolerant decode; `detect_with_disposition`, which returns the assessment and `assessed` or `duplicate`.
  - `SemanticAlerts.detect_with_disposition` refuses a model that is not ready before the claim (S20-G14; AC5, E135). `detect` of both owners keeps the results of `f42c03f8` (E61, E136).
- **`src/smi_monitoring/store.py`**: a bounded read of the newest 50 investigations with `created_at` and a count. `list_investigations` does not change.
- **`tools/registry_literal_exceptions.toml`**: one entry for each of the literals `conflict` and `unavailable` in a new client module that holds it as an event, a field or a stored state.
- **CLI**: no new command and no new flag. `activate-x-topic` gives `invalid_recent_x_time` for a time outside the range (S20-G25). **Tables**: none. **Configuration**: none.
- **Owner record**: new `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md`.
- **Docs**: `docs/local-review.md`, `docs/monitoring.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/development.md`, `docs/costs.md`, `docs/client-review-checklist.md`, ADR 0019, ADR 0023, `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, `implementation-roadmap/README.md` and the trace rows of E50.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_monitoring/recent/`, `polling/`, `alerts/` and `semantic/`. Each `CLAUDE.md` link stays.

## Out of scope

- The chart, the history projection and method series (S21). Investigation, promotion and the retirement of their pages (S22). Engagement and semantic-shift methods (S23, S24).
- A browser command for a source policy, a native withdrawal, a threshold, a rate or a live gate.
- A change of `run_due` other than AC7. A change of the three H3 registries of the recent and polling owners. A provider request, a live-readiness claim or an automatic controversy assessment.
- Campaign actions in M1. A redesign of the snapshot pages. A shared-status or collaborator function.

## Risk flags

- **Migration/DDL**: no. The installed-table count stays 97.
- **Auth, secrets, credentials, live provider**: yes. MC2 records recurring collection authority from the browser for the configured monitoring operator (S20-Q7). `model_ready` checks only that the composed credential is not blank; no value of a credential is returned, stored or logged. The worker gates stay.
- **Public `/api/v1` change**: yes. 15 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/check.py`, `tools/h1/` and CI no. `tools/registry_literal_exceptions.toml` gets the entries of Interfaces touched. Protected: the six `AGENTS.md` files above and the existing tests below (S20-Q8).
- **Owner behavior for other callers**: `recent.route.instant` (S20-G25) and `configure` for the prefix `m1:configure:` (S20-G7) change. Each other change is behind a new argument or a new method. E61, E120, E127, E136 and E151 assert the unchanged results.
- **Method change**: yes. The product method versions change (S20-Q1, accepted).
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

These 21 entries are the approved list of S20-Q8. No assertion becomes weaker. The Implementor lists each edit in the sign-off preparation, and the product owner approves the edits at sign-off. The entries that depend on a live-page version, an ADR hash or the decision status are in the enablement commit; the other entries are in the commit that retires the form or page.

Expected without change (read at `494c827e`, not run for this plan):

| Test | Reach of S20 |
|---|---|
| `tests/test_h3_registry_golden.py` | the owner registries keep their exact sets, and the CLI reasons stay 69 |
| `tests/test_h3_registries.py` other than `:651-669` | no unregistered code in the recent and polling owners; one spelling; the client exception entries are each used |
| `tests/test_s19_r1_proofs.py::test_r92_roadmap_states_the_trusted_constructor_selection` | E50 keeps the two pinned sentences |
| `tests/test_s19_regression_docs.py::test_r26_r27_r28_r32_r72_r73_monitoring_doc_states_the_installed_contract` | the headings and the fact words of `docs/monitoring.md` stay |
| `tests/test_s19_regression_docs.py::test_r29_module_instructions_name_the_new_interfaces` | the fact words of the `AGENTS.md` files stay |
| `tests/test_s19_r1_fixes.py`, `tests/test_s19_live_windows.py` | the receipt projection stays null for an out-of-range time after S20-G25 |
| `tests/test_graph_docs.py`, `tests/test_discovery_docs.py`, `tests/test_decisions_docs.py`, `tests/test_conversation_docs.py` | the pinned sentences, the stale-phrase file set and the table count of the edited docs stay |
| `tests/test_h1_round4.py`, `tests/test_h3_docs_freshness.py` | the roadmap and freshness rules hold for the edited docs |
| `tests/test_live_recent.py` other than the entry above, `tests/test_operator_commands.py`, `tests/test_runtime_acceptance.py`, `tests/test_runtime_monitoring.py`, `tests/test_runtime_tick.py`, `tests/test_runtime_docs.py` | `activate`, `deactivate` and `run_due` without the new arguments |
| `tests/test_recent_monitoring.py` other than the entry above | `configure` and `poll` for plain request IDs |
| `tests/test_semantic_alerts.py` other than the entry above, `tests/test_s19_live_semantic.py` | `detect` keeps its `blocked` claims; `semantic_views.detail` stays |
| `tests/test_alert_investigations.py`, `tests/test_monitoring_promotion.py`, `tests/test_monitoring_planning.py` | the kept pages and owners |
| `tests/test_graph_pages.py`, `tests/test_client_foundation.py`, `tests/test_workspace_http.py`, `tests/test_review.py` | the table count, the client assets and the kept legacy pages |

A needed edit of an existing test that is not in this table is a new owner question.
