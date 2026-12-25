# S23 contract

Lane: full — migration, public /api/v1 change, protected files, runtime list.

Status: plan, written at `a5e01948` (S19, S20, S21 and S22 installed). The open decisions S23-Q1 to S23-Q12 are in `implementor/S23-plan-notes.md`. Each row that depends on one names it as "(Qn)". The contract states the recommended option; an Answerer decision replaces the row text.

base: set by the coordinator at implement time.

Source spec: `implementation-roadmap/specs/23-engagement-anomalies.md`, cited as "S23 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S23-A01 to S23-A05). W02: `implementation-roadmap/decisions/002-x-metric-measurement-time.md` and `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md` (accepted, D8). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract".

## Objective

A marketer can inspect an engagement spike based on comparable native metric observations rather than a volume proxy. S23 adds matched-age native engagement assessment and source-free alert and history integration. Metric, age tolerance, minimum sample and significance policy stay configured and versioned. For live X, the measurement age is `metrics_retrieved_at` minus `published_at` (an upper bound), comparable within a configured tolerance bounded by cadence and indexing delay, and the result is labelled young-age engagement. This method version is registered only under an accepted W02; otherwise live engagement reports `measurement_time_unknown`. (S23 §User outcome, §Scope)

## Definitions used by this contract

- **Engagement owner**: new class `EngagementAlerts` in new module `smi_monitoring/engagement/` (files `store.py`, `method.py`, `codes.py`, `schema.sql`, `__init__.py`, `AGENTS.md` with the sibling `CLAUDE.md` symlink).
- **Versions**: `V1 = 'matched-age-engagement-v1'` and `LIVE_PAGE = 'matched-age-engagement-live-page-v1'`. `METHOD_VERSIONS = (V1, LIVE_PAGE)`. `PRODUCT_METHOD_VERSION = LIVE_PAGE`. An omitted `method_version` argument gives V1. Any other value raises `unsupported_engagement_method_version`.
- **Definition**: the frozen dataclass `EngagementDefinition` with exactly these fields: `platform` (`"x"`), `metric` (`"like_count"`, Q2), `unit` (`"likes"`), `statistic` (`"median"`, Q1), `reference_age_seconds` (integer 60 to 604,800), `age_tolerance_seconds` (integer 0 to `reference_age_seconds`), `indexing_delay_seconds` (integer 0 to 3,600, Q3b), `minimum_sample_posts` (integer 1 to 100), `minimum_increase` (integer 1 to 10^15), `minimum_ratio` (integer 2 to 100), `missing_value_policy` (`"exclude"` or `"withhold"`, Q6). A value outside these sets raises `invalid_engagement_definition`. No field has a default.
- **Definition D** (the test definition of the rows): `x`, `like_count`, `likes`, `median`, reference 3,600, tolerance 900, indexing delay 600, minimum sample 3, minimum increase 5, minimum ratio 2, policy `exclude`.
- **Measurement age** of a capture: V1 and a `not_live` window under LIVE_PAGE: `metric_measured_at − published_at` in seconds. LIVE_PAGE and a `complete_sample` live window (S19 `live_page_sample`): `metrics_retrieved_at − published_at` (an upper bound).
- **In band**: |measurement age − `reference_age_seconds`| ≤ `age_tolerance_seconds` (Q3).
- **Sample of a window**: one value per distinct `native_id` among the in-band members with a readable `body`. For a `native_id` with more than one in-band capture, the capture with the newest measurement time counts; a tie takes the smallest capture ID. `sample` is the count of the sample. `missing` is the count of in-band distinct posts with no value of the metric. `out_of_band` is the count of distinct posts with a known age outside the band.
- **Statistic**: the median of the sample values. For an even count, the mean of the two middle values (a JSON number, for example `2.5`).
- **Decision** (Q1): `significant_change` when 2×detection ≥ 2×baseline + 2×`minimum_increase` and 2×detection ≥ `minimum_ratio` × 2×baseline (integer arithmetic on twice the medians); else `no_change`. `not_assessable` when a limitation of AC3 applies.
- **Comparison**: `{statistic, metric, unit, age_basis, label, baseline, detection, increase, ratio}`. `age_basis` is `measured` or `receipt_upper_bound`. `label` is `matched_age` or `young_age`. `baseline` and `detection` are each `{value, sample, missing, out_of_band, support_ids, median_age_seconds}`. `support_ids` are the capture IDs of the sample in ascending order. `increase` is detection.value − baseline.value. `ratio` is detection.value / baseline.value, or null when baseline.value is 0.
- **M1 rules**: the installed S20 parser rules, the error map `m1_fault`, the unreadable marker `{"state":"unreadable","code":"monitoring_value_unreadable"}`, page limits, cursor form and command envelope of MR7, MR8 and MC5.
- **Fixture F**: an offline topic with `cadence_minutes` 60 and `window_minutes` 60, collected through `RecentMonitoring.poll` with an offline fixture file. Baseline window B: five posts, each with `metric_measured_at − published_at` = 3,600 s, likes 1, 2, 3, 4, 100. Detection window W (next window): five other posts, ages 3,600 s, likes 10, 12, 15, 20, 22.
- **Live pair L**: two neighbour windows from the S19 shared live-shaped fixture builder (`x-recent-search`, one page, no `next_token`, `metrics_retrieved_at` set, `metric_measured_at` null), three posts each, `metrics_retrieved_at − published_at` = 3,600 s, likes baseline 2, 3, 4 and detection 20, 30, 40.

## Acceptance criteria

### AC1 — Engagement configuration (S23 §UI, S02 extension)

- The configuration file accepts the table `[monitoring.engagement]` beside `[monitoring.volume]` and `[monitoring.controversy]`. Its keys are exactly the fields of the definition except `platform`, which is `"x"`. A missing key, an extra key, a wrong type (a bool for an integer included) or a value outside its set gives the configuration error `invalid_engagement_definition` with the key name, and the application does not start.
- An absent table gives no definition. The engagement owner is then unconfigured.
- `ReviewApp` and the runtime composition construct `EngagementAlerts(recent, definition=..., method_version=PRODUCT_METHOD_VERSION)`.

### AC2 — Owner, storage and requests (S23 §Owners, §Data, S23-A03)

- `EngagementAlerts.migrate()` creates three tables additively: `monitoring_engagement_assessments` (`id`, `workspace_id`, `detection_window_id` FK, `baseline_window_id` FK nullable, `pair_digest`, `method` JSONB, `input_digest`, `outcome` CHECK in the three outcomes, `limitations` JSONB, `recorded_by`, `actor_kind`, `recorded_at`, UNIQUE `(workspace_id, pair_digest)`), `monitoring_engagement_requests` (`workspace_id`, `request_id`, `request_digest`, `assessment_id`, PK `(workspace_id, request_id)`) and `monitoring_engagement_alerts` (`id`, `assessment_id` UNIQUE, `notification_id` UNIQUE, `created_at`). `MonitoringStore.migrate` calls it.
- `assess(detection_window_id, baseline_window_id, actor, *, request_id)` returns the assessment. `assess_with_disposition(...)` returns `{status: "assessed" | "duplicate", assessment}`. Other public methods: `accepts_assessment(moment)`, `requested(request_ids, actor)`, `assessment(moment, assessment_id)`, `newest_for_windows(moment, window_ids)`, `page(moment, *, topic=None, before=None, limit=25)`, `alert_assessment(connection, alert_id)`, `read_alert(alert_id, actor, *, connection=None)`, `notifications(actor)`.
- The order of `assess` is the order of the volume owner: actor (the operator or a configured automation), the definition (`engagement_definition_unconfigured`), arguments (`request_id` 1 to 200 characters: `invalid_detection_request`; window IDs UUIDs: `invalid_monitoring_window_id`), the workspace lock, the saved request, damaged windows (`StateUnreadable`), the limits (`monitoring_assessment_limit` at 5,000 assessments, `monitoring_detection_request_limit` at 20,000 requests), then the assessment.
- `pair_digest` is the fingerprint of the detection ID, the baseline ID, the version and the definition. `request_digest` is the fingerprint of the pair digest, the actor and the actor kind. A saved request ID with another digest raises `detection_request_conflict`; with the same digest it returns `duplicate`. A saved pair under a new request ID returns the first assessment.
- One assessment and at most one alert exist for one pair digest, also for concurrent calls and a runtime restart (S23-A03).

### AC3 — Comparability and sample (S23 §Scope, §Invariants, §Failure, S23-A02)

The result is `not_assessable` with the sorted list of each limitation that applies, and `comparison` is null:

- `baseline_missing`: the baseline is null.
- The installed comparability rule of the volume owner, called and not copied: `native_publication_incomparable` (a `native_id` is in both windows), `topic_incomparable`, `windows_incomparable`, each `<field>_incomparable` and `<field>_unrecorded` of the configuration and acquisition fields.
- `source_support_unavailable`: a window has no process and display permission, or a member has no body.
- `collection_incomplete`: V1 and a window whose `collection_status` is not `complete`; LIVE_PAGE and a window that `live_page_sample` classifies `incomplete`.
- `collection_saturated` (Q5): LIVE_PAGE and a `saturated_sample` window, detection or baseline.
- `measurement_time_unknown` (Q7): V1 (or a `not_live` window) and a member with a null `metric_measured_at` or null `published_at`; LIVE_PAGE and a `complete_sample` window with a member with a null `published_at`.
- `metric_capability_absent` (Q7): the acquisition route of a window is in the S11 registry, and its `metrics` do not hold `x_public_like_count`.
- `age_tolerance_exceeds_cadence` (Q3b): `age_tolerance_seconds` > `cadence_minutes` × 60 + `indexing_delay_seconds` of a window.
- `metric_value_missing` (Q6): policy `withhold` and `missing` > 0 in a window.
- `engagement_sample_below_minimum`: `sample` < `minimum_sample_posts` in a window.
- `method_version_unsupported`: a stored version outside `METHOD_VERSIONS`.

A sample never pools two metric names, two acquisition routes or two age bands (S23 §Invariants).

### AC4 — Statistic and result (S23 §Owners, S23-A01)

- An assessable pair gives `significant_change` or `no_change` by the decision rule and the comparison of the definitions. The values come only from the members of the two windows at the time of the read.
- `input_digest` is the SHA-256 of the canonical JSON of the two samples (capture ID, value and measurement age of each sample member, in order) and of the missing and out-of-band counts. It holds no source text.
- The result has `assessment_id`, `alert_id`, `notification_id`, `outcome`, `current_support` (`available` or `unavailable`), `limitations`, `comparison`, `method`, `windows {baseline, detection}`, `recorded_by`, `actor_kind`, `recorded_at`.
- `method` (the pinned method document) is `{name: "matched_age_native_engagement", version, definition, significance: "configured_threshold_signal", uncertainty}` (Q4). `uncertainty` is the code `sample_not_population`.

### AC5 — Method versions and W02 (S23 §Scope, S23-A05)

- LIVE_PAGE and live pair L give `significant_change` with `age_basis` `receipt_upper_bound` and `label` `young_age`.
- V1 (the rejected-decision configuration) and live pair L give `not_assessable` with `collection_incomplete` and `measurement_time_unknown`.
- V1 and LIVE_PAGE give the same result for fixture F (`age_basis` `measured`, `label` `matched_age`).
- An assessment keeps its pinned version and outcome after a change of the configured version or definition.

### AC6 — Source-free storage and current support (S23 §Data, §Failure, S23-A04)

- The tables store no metric value, text, author or native ID. A read computes the comparison again from the current windows.
- When a window loses process or display permission, or a counted capture is withdrawn or purged, `current_support` is `unavailable`, `comparison` is null and the stored outcome stays.
- When the computed input digest differs from the stored digest, the read adds `assessment_input_changed` to the limitations and `comparison` is null (method invalidity).
- A stored method document, limitations list or definition that cannot be read gives the unreadable marker in its own key and a null comparison; a read never gives 503 for it.

### AC7 — Alerts and notifications (S23 §UI, §Owners)

- Only `significant_change` inserts one alert row and one notification ID, in the same transaction as the assessment.
- `notifications(actor)` gives the newest 100: `{notification_id, alert_id, created_at, href, message, current_support, kind: "engagement"}`, `href` `/monitoring/engagement-assessments/<assessment_id>` (Q8). `message` follows the stored synthetic flag as the volume message does.
- `/inbox` lists the engagement notifications after the volume and semantic notifications, with the label "X engagement alert".

### AC8 — Runtime component (S23 §UI, S09 extension, S23-A03)

- `COMPONENTS` gains `engagement` after `volume`. The runtime configuration accepts it only when the engagement owner is configured; else the configuration error `engagement_definition_unconfigured`.
- After a new complete supported window, the component calls `assess` with the previous window of the topic as baseline and the request ID `runtime-engagement:{version}:{detection}:{baseline}`, after the volume step (Q11). A refusal is the component state and does not stop another component.
- Two runtime processes or a restart between the call and the commit give one assessment and at most one alert.

### AC9 — M1 reads and command (S23 §UI, AT §Shared contract)

- `METHODS` of `monitoring_reads` has `volume`, `controversy` and `engagement`. Each two-way method branch is one table entry.
- MR1 `methods.engagement` is `{version, definition, state, reason}`: `definition` is the configured fields or null; `state` `ready`, `unconfigured` or `capability_absent`; `reason` null, `engagement_definition_unconfigured` or `metric_capability_absent`.
- MR7 `GET /monitoring/assessments?method=engagement` gives the paged history rows of the engagement owner with the installed row keys.
- MR8 `GET /monitoring/assessments/engagement/{assessment_id}` gives the installed MR8 keys, `method_document` (the method of AC4 with codes), `comparison` (AC4 or null) and the ten `result_statement` items. The governed envelope uses the frontier key `recent_x`. Its selection kind is `monitoring_alert`.
- MC7 `POST /monitoring/assessments/engagement` with payload `{detection_window_id, baseline_window_id}` (baseline string or null). The owner request ID is `m1:engagement:` followed by the request ID. The receipt is the installed eight-key receipt with `outcome` and `alert_id`.
- `M1_REASONS` gains `engagement_definition_unconfigured` (53 → 54) (Q10). The other refusals reuse `monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit` and `monitoring_detection_request_limit`.
- `allowed_actions` of the window view offers `assess_engagement` only when MR1 `methods.engagement.state` is `ready` and the owner accepts the assessment.

### AC10 — History series (S23 §UI, S21 integration)

- `ReviewApp` registers `matched_age_likes` with version `PRODUCT_METHOD_VERSION` and unit `likes` when the owner is configured. MR10 `metrics` then gives it `state` `available`.
- A point of a window that meets the sample rule (AC3, one window alone) is `{value: median, unit: "likes", bound: "exact", numerator: null, denominator: sample, support_ids, measurement_age_seconds: median age of the sample, reason: null, assessment_id, comparison}`. `assessment_id` and `comparison` name the newest engagement assessment with this window as detection, or null and `not_assessed`.
- A window that does not meet the sample rule gives value null with `assessment_not_usable` (Q12). Lost support gives `support_unavailable`; a damaged window gives `window_unreadable`.
- An unconfigured owner leaves `matched_age_likes` `unavailable` with `method_not_installed`.

### AC11 — Screen (S23 §UI)

- New shell addresses `/monitoring/engagement-assessments` and `/monitoring/engagement-assessments/{id}` serve `views.monitoring_shell` (`MONITORING_ADDRESS`), also for an unknown or malformed ID.
- The list view shows MR7 rows of `engagement`. The detail view shows MR8: outcome, both windows with their evidence, both samples (value, sample, missing, out of band, median age), `label`, the limitations and the result statement. The window view offers the engagement form when `assess_engagement` is offered.
- The history chart offers `matched_age_likes`; a point shows the value, the unit, the sample and the measurement age; a young-age point says so.
- Each shown value comes from a governed read; a withdrawn value shows the source-free placeholder; a damaged value shows the unreadable text.
- The engagement view shows no investigation section; M2 keeps two methods (Q8).

### AC12 — Command reducer and model checker (S23 §UI; rule 1)

- The M1 command reducer gains the action kind `assessEngagement` with the rules of `assessVolume` (one pending command, the same request ID on retry, the unknown result after a lost response, the refusal reason kept until the next edit).
- `tests/client/monitoring-form-check.mjs` enables `assessEngagement` in its default budget, has a positive oracle for each rule that names a command kind, written from the rule text, and one mutation per rule for the new kind. Its report gives states, transitions and seconds. A table gives the controls offered per reached state of the engagement views, and one row per focus place for each key rule of the new controls. The lease of each new view built from several reads (MR8 with MR1) has one row per read kind and status.
- Each state fact of the new action names its start event and each end event (response, lost response, page leave, policy withdrawal, language change).

### AC13 — Text in English and Korean (S23 §UI; rule 4)

Each new code has an EN and a KO catalog text: the method name, the two versions, each new limitation of AC3 and AC6, `young_age`, `matched_age`, `measured`, `receipt_upper_bound`, `sample_not_population`, `engagement_definition_unconfigured`, the readiness states and reasons, the component `engagement`, the new statement codes, `assess_engagement`, the history version and the new history definition text. An unknown code shows the installed fallback text.

### AC14 — Documents (S23 §Data)

`docs/monitoring.md`, `docs/local-review.md`, ADR 0019 (an amendment paragraph for the engagement versions), the physical ERD, `docs/evidence-sets.md` or the recent evidence section that names metric times, `docs/roadmap.md`, the source integration document of the X recent route, the evaluation document, `implementation-roadmap/traceability.md` (FR-C02, PROP-33, R2-STREAM) and the AGENTS.md files of `smi_monitoring`, `smi_monitoring/engagement` (new), `smi_monitoring/history`, `smi_monitoring/recent` (when its predicate changes), `smi_review` and `smi_runtime` state the behaviour of AC1 to AC13.

### AC15 — Installed behaviour (S23 §Data; rule 2)

- S23 retires no page, route or form. No parity rows apply.
- The volume and controversy methods, their history, MR7/MR8 results for `volume` and `controversy`, M2, the inbox entries of the two installed owners and the `posts` and `controversy_inputs` series are unchanged.

### AC16 — Human checklist (S23 §UI; rule 6)

A short human browser checklist for the engagement views is delivered for S25 or S35. It is not a gate of this ticket. Each expected outcome of the checklist is proved by a real client module test.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| E1 | C8.2 | Fixture F, definition D, V1, `assess(W, B)` | `significant_change`; baseline `{value: 3, sample: 5, missing: 0, out_of_band: 0, median_age_seconds: 3600}`; detection `{value: 15, sample: 5, ...}`; `increase` 12; `ratio` 5.0 | AC4 |
| E2 | C8.2 | Fixture F with detection likes 6, 7, 7, 8, 9 | `no_change`; detection value 7; `increase` 4 (below 5) | AC4 |
| E3 | C8.2 | Fixture F with detection likes 6, 7, 8, 9, 10 and minimum increase 5 | 8 ≥ 3+5 and 8 ≥ 2×3: `significant_change` | AC4 |
| E4 | C8.2 | Baseline likes 2, 3 (sample 2 with minimum 2), detection 10, 11 | baseline value 2.5; detection 10.5; `significant_change` | AC4 |
| E5 | C8.2 | Baseline likes all 0 (sample 3), detection 5, 5, 5 | `ratio` null; 2×5 ≥ 0+10 and 10 ≥ 0: `significant_change` | AC4 |
| E6 | C8.2 | Baseline likes 0, 0, 0, detection 4, 4, 4 | `no_change` (4 < 0+5) | AC4 |
| E7 | C8.4 | E1 with one detection value 21 in place of 20 | value unchanged (15); near-miss control of the median | AC4 |
| E8 | C2.3 | E1, then one baseline post moved out of band (age 5,000 s) | baseline sample 4, `out_of_band` 1; the sample set is a subset of E1 | AC3 |
| E9 | C2.1 | E1 with detection ages 2,700 s and 4,500 s (band edges) | both in band (|−900| ≤ 900) | AC3 |
| E10 | C2.1 | E1 with one detection age 4,501 s | that post out of band; `out_of_band` 1 | AC3 |
| E11 | C2.4 | Baseline with 2 in-band posts, minimum 3 | `not_assessable`, `["engagement_sample_below_minimum"]` | AC3 |
| E12 | C2.4 | A window of `max_records` 100 posts, all in band | sample 100; `support_ids` length 100 | AC3 |
| E13 | C2.2 | 5 posts in band and 5 out of band, minimum 5 | sample 5, `out_of_band` 5, assessable | AC3 |
| E14 | C2.9 | Same `native_id` in B and W | `["native_publication_incomparable"]` | AC3 |
| E15 | C2.9 | One `native_id` twice in W (two captures, likes 10 at 3,500 s and 12 at 3,600 s) | one sample member with value 12; sample 5 | AC3 |
| E16 | C2.9 | E15 with equal measurement times | the capture with the smaller capture ID counts | AC3 |
| E17 | C2.9 | W from another topic | `["topic_incomparable"]` | AC3 |
| E18 | C2.9 | W window length 120 min, B 60 min | `["windows_incomparable"]` | AC3 |
| E19 | C2.9 | W acquisition route `x-recent-search`, B offline route | `route_incomparable` in the limitations | AC3 |
| E20 | C2.9 | `assess(W, null)` | `["baseline_missing"]`, no alert | AC3 |
| E21 | C2.9 | V1, B with `collection_status` `partial` | `["collection_incomplete"]` | AC3 |
| E22 | C2.9 | LIVE_PAGE, L with a `next_token` on W | `["collection_saturated"]` (Q5) | AC3 |
| E23 | C2.9 | LIVE_PAGE, L with a `next_token` on B | `["collection_saturated"]` | AC3 |
| E24 | C2.9 | LIVE_PAGE, L with `returned_records` ≠ `scanned_records` on W | `["collection_incomplete"]` | AC3 |
| E25 | C2.9 | V1, fixture F with one W member `metric_measured_at` null | `["measurement_time_unknown"]` | AC3 |
| E26 | C2.9 | V1, fixture F with one B member `published_at` null | `["measurement_time_unknown"]` | AC3 |
| E27 | C2.9 | Policy `exclude`, one W in-band post with no `like_count` (`missing_fields` holds it) | sample 4, `missing` 1, assessable | AC3 |
| E28 | C2.9 | E27 with policy `withhold` | `["metric_value_missing"]` | AC3 |
| E29 | C2.9 | W captures with `repost_count` and `reply_count` only | policy `exclude`: sample 0 → `["engagement_sample_below_minimum"]`; never a repost value in the sample | AC3 |
| E30 | C3.7 | `metric_measured_at` of a W member set by SQL to `9999-12-31T23:59:59-05:00` | `window_damaged` true; MC7 409 `monitoring_state_unreadable`, no row | AC3, AC9 |
| E31 | C3.7 | `metric_measured_at` of a W member set to year 1 minus offset `0001-01-01T00:00:00+05:00` | as E30 | AC3 |
| E32 | C3.7 | `body.metrics.like_count` of a W member set to 10^16, `"5"`, `-1`, `1e400`, a 5,000-digit integer | each: window damaged; MC7 409 `monitoring_state_unreadable`; MR8 200 with `comparison` null | AC3, AC6 |
| E33 | C2.9 | Topic cadence 10 min, tolerance 900, indexing delay 0 | 900 > 600: `["age_tolerance_exceeds_cadence"]` (Q3b) | AC3 |
| E34 | C2.9 | Cadence 10 min, tolerance 900, indexing delay 300 | 900 ≤ 900: no such limitation | AC3 |
| E35 | C2.9 | A test registry entry for the route of W with `metrics` without `x_public_like_count` | `["metric_capability_absent"]` | AC3 |
| E36 | C2.9 | W route not in the S11 registry (offline route) | no capability limitation | AC3 |
| E37 | C2.9 | B without display permission at assess time | `["source_support_unavailable"]`, `comparison` null | AC3 |
| E38 | C8.1 | Live pair L, LIVE_PAGE | `significant_change`; baseline value 3, detection 30; `age_basis` `receipt_upper_bound`; `label` `young_age`; median age 3,600 | AC5 |
| E39 | C8.1 | Live pair L, V1 | `not_assessable`, `["collection_incomplete","measurement_time_unknown"]` | AC5 |
| E40 | C6.5 | Fixture F, LIVE_PAGE | same result as E1; `age_basis` `measured`, `label` `matched_age` | AC5 |
| E41 | C6.5 | E38 saved; the owner reconstructed with V1 | the read keeps version LIVE_PAGE and `significant_change` | AC5 |
| E42 | C6.5 | E1 saved; definition changes minimum increase to 6; same pair, new request ID | a second assessment (new pair digest); the first stays | AC2, AC5 |
| E43 | C6.9 | Request ID R saved for (W, B); same R with (W, B2) | 409 `detection_request_conflict`, no row | AC2 |
| E44 | C6.9 | Same R, same body, after W lost display permission | `duplicate`, the saved assessment ID | AC2 |
| E45 | C6.9 | Same R with another actor | 409 `detection_request_conflict` | AC2 |
| E46 | C6.9 | Same pair, new request ID R2 | `duplicate` with the first assessment | AC2 |
| E47 | C6.9 | Unconfigured owner, saved request R replayed | `engagement_definition_unconfigured` before the saved request (the configuration is checked first, as `volume_threshold_unconfigured` is) | AC2 |
| E48 | C6.10 | Two concurrent `assess(W, B)` with R1 and R2 (barrier after the request check) | one assessment row, one alert row; both return the same assessment ID | AC2 |
| E49 | C6.10 | Two runtime processes tick the same new window | one assessment and one alert (S23-A03) | AC8 |
| E50 | C6.4 | Runtime stopped after the assessment insert and before commit; restart | one assessment after restart; no second alert | AC8 |
| E51 | C2.4 | 5,000 saved assessments; one more | `monitoring_assessment_limit`, no row | AC2 |
| E52 | C2.4 | 20,000 saved requests; one more new request | `monitoring_detection_request_limit`, no row | AC2 |
| E53 | C3.12 | MC7 request ID with U+0000 | 400 with the installed MC5 reason for the same envelope; no row | AC9 |
| E54 | C3.5 | MC7 payload with an extra key `metric` | the MC5 status and reason for an extra key; no row | AC9 |
| E55 | C3.5 | MC7 payload `detection_window_id` 7 (number) | the MC5 status and reason for a wrong type | AC9 |
| E56 | C3.5 | MC7 `detection_window_id` `"ABC"` (not a UUID) | 400 `invalid_monitoring_window_id` | AC9 |
| E57 | C3.10 | MC7 `detection_window_id` in upper case | 400 `invalid_monitoring_window_id` (canonical form) | AC9 |
| E58 | C6.6 | MC7 with an unconfigured owner | 409 `engagement_definition_unconfigured`, receipt absent, no row | AC9 |
| E59 | C6.6 | MC7 assessable pair | 200 receipt `{status: "assessed", outcome: "significant_change", alert_id, ...}`, eight keys | AC9 |
| E60 | C6.6 | MC7 replay | 200 receipt with `status` `duplicate` | AC9 |
| E61 | C2.11 | MR7 `method=engagement`, 30 rows, `limit` 10; follow each `next_cursor` | 30 distinct rows, then `next_cursor` null | AC9 |
| E62 | C2.11 | MR7 `method=engagement` cursor of the last row of page 1, then that row's `limitations` set by SQL to `"x"` | page 2 is served (200); the cursor holds no stored value | AC9 |
| E63 | C3.7 | MR7 row with `limitations` set by SQL to `"x"` and to a 10,000-deep list | the row shows the unreadable marker in `limitations`; 200 | AC6, AC9 |
| E64 | C3.7 | MR8 with `method` JSONB set to `true`, `{}`, a 5,000-digit number | `method_document` unreadable; `method_versions` statement `method_version_unsupported`; `comparison` null; 200 | AC6 |
| E65 | C3.7 | MR8 with `method.definition.reference_age_seconds` set to `"3600"` | `method_document.definition` unreadable marker; `comparison` null | AC6 |
| E66 | C3.7 | MR8 with `input_digest` set to `"z"` | limitations hold `assessment_input_changed`; `comparison` null | AC6 |
| E67 | C6.1 | MR8 `GET /monitoring/assessments/engagement/<unknown uuid>` | 404 `monitoring_assessment_not_found` | AC9 |
| E68 | C6.1 | MR8 `GET /monitoring/assessments/engagement/<volume assessment id>` | 404 `monitoring_assessment_not_found` | AC9 |
| E69 | C2.10 | MR8 with 100 + 100 support IDs and the longest topic key | reply ≤ 1,048,576 bytes; no cut list needed (bounded by `max_records`) | AC9 |
| E70 | C6.8 | MR8 read with the process clock 10 ms and 1 s behind the database clock, and 1 s ahead | governed with data each time | AC9 |
| E71 | C8.6 | MR1 with configured D | `methods.engagement` `{version: LIVE_PAGE, definition: D fields, state: "ready", reason: null}` | AC9 |
| E72 | C8.6 | MR1 with no `[monitoring.engagement]` | `{version: LIVE_PAGE, definition: null, state: "unconfigured", reason: "engagement_definition_unconfigured"}`; window view offers no `assess_engagement` | AC9, AC11 |
| E73 | C2.5 | `[monitoring.volume]` present, `[monitoring.engagement]` absent | volume works unchanged; engagement unconfigured (no bound widened) | AC1 |
| E74 | C3.5 | `[monitoring.engagement]` without `minimum_sample_posts` | `invalid_engagement_definition` naming `minimum_sample_posts`; no start | AC1 |
| E75 | C3.5 | `minimum_sample_posts = true` | `invalid_engagement_definition` | AC1 |
| E76 | C3.3 | `minimum_increase` with 4,301 digits; `reference_age_seconds = -1`; `minimum_ratio = 1` | each `invalid_engagement_definition` | AC1 |
| E77 | C3.5 | `metric = "view_count"`; `statistic = "mean"`; `missing_value_policy = "drop"` | each `invalid_engagement_definition` | AC1 |
| E78 | C3.5 | `age_tolerance_seconds = 3601` with reference 3,600 | `invalid_engagement_definition` | AC1 |
| E79 | C3.5 | An extra key `alpha = 0.05` | `invalid_engagement_definition` naming `alpha` | AC1 |
| E80 | C3.5 | Duplicate key in the table | the installed TOML duplicate-key error; no start | AC1 |
| E81 | C2.9 | Runtime `components` with `engagement` and no engagement table | configuration error `engagement_definition_unconfigured` | AC8 |
| E82 | C6.1 | Runtime with `volume` and `engagement`, a new complete window W after B | one volume assessment and one engagement assessment, request ID `runtime-engagement:matched-age-engagement-live-page-v1:<W>:<B>` | AC8 |
| E83 | C6.4 | Runtime engagement step raises `StateUnreadable` | component state names it; the volume step of the same tick has run | AC8 |
| E84 | C8.3 | Withdraw one counted W capture (`RecentMonitoring.withdraw`) after E1 | MR8 `current_support` `unavailable`, `comparison` null, `outcome` stays `significant_change`; notification `current_support` `unavailable` (S23-A04) | AC6, AC7 |
| E85 | C6.12 | E84 seen by the open detail view (focus, timer) | the view shows the withheld comparison and the source-free placeholder, without a reload | AC11 |
| E86 | C6.1 | E84 in MR10 `matched_age_likes` | the W point value null, `support_unavailable`; `comparison.state` `withheld` | AC10 |
| E87 | C6.1 | MR10 `metric=matched_age_likes`, fixture F, configured | B point `{value: 3, unit: "likes", bound: "exact", numerator: null, denominator: 5, measurement_age_seconds: 3600, reason: null}`; W point comparison `available` with E1 outcome | AC10 |
| E88 | C6.1 | MR10 with a window of 2 in-band posts (minimum 3) | value null, `assessment_not_usable` (Q12) | AC10 |
| E89 | C6.1 | MR10 unconfigured | `matched_age_likes` `unavailable`, `method_not_installed` | AC10 |
| E90 | C6.1 | MR10 `metric=posts` and `controversy_inputs` after S23 | the recorded S21 answers, unchanged | AC15 |
| E91 | C2.11 | MR10 `matched_age_likes` cursor followed to the end | each next page, then null | AC10 |
| E92 | C6.1 | Volume MC5, MR7 `volume`, MR8 volume after S23 | equal to the base answers for the same database, except the read-time fields (`checked_at`, lease times) | AC15 |
| E93 | C6.1 | IR1 `GET /monitoring/alerts/engagement/<alert id>/investigations` | 404 `monitoring_alert_not_found` (unchanged, Q8) | AC15 |
| E94 | C6.1 | `/inbox` with one volume, one semantic and one engagement notification | three entries; the third "X engagement alert" linking `/monitoring/engagement-assessments/<id>` | AC7 |
| E95 | C6.12 | Shell `GET /monitoring/engagement-assessments/not-a-uuid` | 200 monitoring shell; the view shows not found | AC11 |
| E96 | C5.1 | Each new code of AC13 | an EN and a KO catalog text; the client map key set equals the owner set | AC13 |
| E97 | C5.2 | MR8 with a limitation code `zzz_unknown` written by SQL | the installed unknown-code fallback text; no dropped code | AC13 |
| E98 | C5.2 | History point with `unit` `likes` and value null and reason unknown | the chart, the summary and the table show the unreadable text and no number | AC11 |
| E99 | C5.5 | Engagement comparability | the owner calls the volume comparability function; a test changes one shared field and both owners give the same limitation | AC3 |
| E100 | C5.4 | Each owner limitation code through MR8 `limitations` | each code arrives unchanged and has a catalog text | AC13 |
| E101 | C6.13 | `assessEngagement` pending, then language change | the pending state stays; the text changes language | AC12 |
| E102 | C6.13 | `assessEngagement` pending, lost response, retry | the same request ID; the receipt is `duplicate` or `assessed` | AC12 |
| E103 | C6.13 | `assessEngagement` refused, then the user edits a window choice | the refusal reason ends at the edit | AC12 |
| E104 | C6.13 | Two tabs submit the same engagement form with equal and with different window choices | equal: one assessment; different: two assessments | AC12 |
| E105 | C6.13 | Policy withdrawal of W while `assessEngagement` is pending | the response ends the pending state; the detail shows the withheld comparison | AC12 |
| E106 | C6.13 | Each M1 checker rule that names a command kind, with its mutation for `assessEngagement` | the mutation fails the checker | AC12 |
| E107 | C8.1 | Client test stubs of MR1, MR7, MR8 engagement | copied from one recorded real response of each route (keys, list shapes, types) | AC11 |
| E108 | C8.3 | Each test that walks `support_ids` or the samples | asserts the exact list length and a non-empty set | AC4 |
| E109 | C4.1 | `docs/monitoring.md` | a section of the engagement method with the definition, the bands, the limitations, the decision and the two versions | AC14 |
| E110 | C4.3 | Each sentence of `docs/monitoring.md` that says the volume method "does not use engagement metrics" (line 200) or "no combined engagement metric" (line 145) | names its method or carries the engagement exception | AC14 |
| E111 | C4.4 | `git grep -n -i "engagement method future\|No method is installed\|no method is installed"` in docs, roadmap and traceability (docs/roadmap.md:59, docs/monitoring.md history table, traceability FR-C02, catalog `monitoring.historyDefinition.matched_age_likes`) | each hit states the installed method or the reason to keep it | AC14 |
| E112 | C4.6 | The numbers 53 (M1_REASONS), 15 (M1 routes), 22 (monitoring patterns), 5 (runtime components) in docs and tests | each hit shows 54, 16, 23, 6, or states which set it names | AC14 |
| E113 | C4.7 | The existing tests of plan notes §6 | each is a contract-table entry with its exact new line | AC14 |
| E114 | C4.8 | `docs/monitoring.md` sentences "every"/"never" about alert methods and the closed method list | each holds with three methods, or is corrected | AC14 |
| E115 | C4.2 | The ERD | the three new tables with their keys | AC14 |
| E116 | C4.5 | The documented configuration example of `[monitoring.engagement]` | loads once as written; `git status` stays clean | AC14 |

C1 not applicable: S23 matches, splits or normalizes no human text.
C7 not applicable: S23 starts no external program and adds no launcher.

## Interfaces touched

- New module `src/smi_monitoring/engagement/` (`EngagementAlerts`, `EngagementDefinition`, codes, schema, method).
- `src/smi_monitoring/alerts/store.py`: the comparability rule becomes a function that both owners call (behaviour unchanged for volume).
- `src/smi_monitoring/recent/documents.py`: the readable-window predicate also checks `metric_measured_at`.
- `src/smi_monitoring/store.py` (`migrate`), `src/smi_monitoring/history/` (registration call only; the closed sets stay).
- `src/smi_review/monitoring_reads.py` (METHODS, MR1, MR7, MR8, MC7, `M1_REASONS`), `src/smi_review/app.py` (construction, `MONITORING_ADDRESS`, inbox list, history registration), `src/smi_review/inbox_views.py`, `src/smi_review/configuration/settings.py` and `composition.py`.
- `src/smi_runtime/codes.py` (`COMPONENTS`), `src/smi_runtime/runtime.py` (engagement step), runtime settings.
- Client: `static/client/monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`, `monitoring-history-view.mjs`, `monitoring-history-display.mjs`, `catalogs.mjs`; `tests/client/monitoring-form-check.mjs`.
- `/api/v1`: new route MC7 `POST /monitoring/assessments/engagement`; MR7 and MR8 accept `engagement`; MR1 key `methods.engagement`; MR10 series `matched_age_likes` available.
- Tables: `monitoring_engagement_assessments`, `monitoring_engagement_requests`, `monitoring_engagement_alerts`.
- Code lists: `M1_REASONS` (+1), `COMPONENTS` (+1), engagement codes, client maps.
- Documents of AC14.

## Out of scope

- Six-hour or any later re-measurement, and any extra acquisition operation (S23 §Scope).
- A live provider call, a credential or a cost scope.
- Metrics other than likes (Q2); a statistical significance test (Q4).
- Investigation and promotion of engagement alerts (M2 stays at two methods, Q8).
- A method registry across the alert owners.
- S24 (semantic shift) and the `coded_negative_share` series.
- Actual X metric access and capture-age feasibility (S31 readiness evidence, S23-A04).

## Risk flags

- Migration/DDL: yes. Three new tables, additive; no change to an installed table.
- Auth/secrets/credentials/live provider: no. Simulated external I/O only; no live gate changes.
- Public /api/v1 change: yes. One new route (MC7), one new value of the MR7 and MR8 method, one new MR1 key, one new reason, one new available history series.
- tools/check.py, CI, agent configuration, protected files: protected files only: the AGENTS.md/CLAUDE.md pairs of `smi_monitoring`, `smi_monitoring/engagement` (new), `smi_monitoring/history`, `smi_monitoring/recent` (if its predicate changes), `smi_review`, `smi_review/static/client` and `smi_runtime`. The S09 component list and the S02 monitoring section need owner sign-off at close (S23 §UI). No change to `tools/`, `conftest.py`, `pyproject.toml` or CI.
- Existing tests: the 16 items of plan notes §6 need contract-table entries before an edit.
- Expected product diff: about 1,500 to 2,200 lines.
