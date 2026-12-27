# S23 contract

Lane: full — migration, public /api/v1 change, protected files, runtime list.

Status: gap merge, written at `65f60f36` (S19, S20, S21 and S22 installed). The binding decisions are in `reviews/S23-constraints.md` (S23-Q0 to S23-Q12 and S23-G2, G11, G14, G15, G18, G19, G20, G21, G22, G24, G32, G34). The edge-case gaps G1 to G37 of `reviews/S23-contract-gaps.md` each have a row; the row names the gap as "(G<n>)". The plan reasons and the gap-merge changes are in `implementor/S23-plan-notes.md`.

base: set by the coordinator at implement time.

Source spec: `implementation-roadmap/specs/23-engagement-anomalies.md`, cited as "S23 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S23-A01 to S23-A05). W02: `implementation-roadmap/decisions/002-x-metric-measurement-time.md` and `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md` (accepted, D8). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract".

## Objective

A marketer can inspect an engagement spike based on comparable native metric observations rather than a volume proxy. S23 adds matched-age native engagement assessment and source-free alert and history integration. Metric, age tolerance, minimum sample and significance policy stay configured and versioned. For live X, the measurement age is `metrics_retrieved_at` minus `published_at` (an upper bound), comparable within a configured tolerance bounded by cadence and indexing delay, and the result is labelled young-age engagement. This method version is registered only under an accepted W02; otherwise live engagement reports `measurement_time_unknown`. (S23 §User outcome, §Scope)

## Definitions used by this contract

- **Engagement owner**: new class `EngagementAlerts` in new module `smi_monitoring/engagement/` (files `store.py`, `method.py`, `codes.py`, `schema.sql`, `__init__.py`, `AGENTS.md` with the sibling `CLAUDE.md` symlink).
- **Constructor**: `EngagementAlerts(recent, *, definition=None, clock=None, method_version=<omitted>, automations=frozenset())`. `definition` is an `EngagementDefinition` or None (unconfigured). `clock` gives the time of `recorded_at` (default: the UTC wall clock). `automations` names the automation actor IDs that may call `assess` beside the monitoring operator, as `QuantitativeAlerts` does (G23).
- **Versions**: `V1 = 'matched-age-engagement-v1'` and `LIVE_PAGE = 'matched-age-engagement-live-page-v1'`. `METHOD_VERSIONS = (V1, LIVE_PAGE)`. `PRODUCT_METHOD_VERSION = LIVE_PAGE`. An omitted `method_version` gives V1. Any other value, `None` included, raises `unsupported_engagement_method_version` in the constructor.
- **Definition**: the frozen dataclass `EngagementDefinition` with exactly these fields: `platform` (`"x"`), `metric` (`"like_count"`, Q2), `unit` (`"likes"`), `statistic` (`"median"`, Q1), `reference_age_seconds` (integer 60 to 604,800), `age_tolerance_seconds` (integer 0 to `reference_age_seconds`), `indexing_delay_seconds` (integer 0 to 3,600, Q3b), `minimum_sample_posts` (integer 1 to 100), `minimum_increase` (integer 1 to 10^15), `minimum_ratio` (integer 2 to 100), `missing_value_policy` (`"exclude"` or `"withhold"`, Q6). An integer field takes `type(value) is int` only (a bool is refused). A value outside these sets raises the `EvidenceError` `invalid_engagement_definition`. No field has a default.
- **Definition D** (the test definition of the rows): `x`, `like_count`, `likes`, `median`, reference 3,600, tolerance 900, indexing delay 600, minimum sample 3, minimum increase 5, minimum ratio 2, policy `exclude`.
- **Native post identity**: the exact `native_id` string. `0000123` and `123` are two posts (G15).
- **Measurement time** of a capture: V1, and a `not_live` window under LIVE_PAGE: `metric_measured_at`. LIVE_PAGE and a `complete_sample` live window (S19 `live_page_sample`): the window `metrics_retrieved_at` (an upper bound).
- **Measurement age** of a capture: measurement time − `published_at`, as an integer count of microseconds, computed from timezone-aware instants. It is not rounded (G12). The time-zone offset of the stored text and the database session time zone do not change it (G31). A negative age is a known age (G13).
- **Unknown time**: V1, and a `not_live` window under LIVE_PAGE: a member with a null `metric_measured_at` or a null `published_at`. LIVE_PAGE and a `complete_sample` window: a member with a null `published_at`. An unknown time on any member of a window gives `measurement_time_unknown` for that window (G14).
- **In band**: |age − `reference_age_seconds` × 10^6| ≤ `age_tolerance_seconds` × 10^6, in microseconds (Q3). As `age_tolerance_seconds` ≤ `reference_age_seconds`, a negative age is never in band (G13).
- **Chosen capture** of a native post (G14, G2): among the in-band captures of the post with a body, the capture with the newest measurement time. A tie takes the smallest `capture_id`, then the smallest observation UUID, both in Python code-point order of the text.
- **Sample of a window** (G14, G8): one member per native post that has a chosen capture whose `body.metrics` holds the key `like_count`; the value is that integer. `sample` is the count of members. `missing` is the count of native posts whose chosen capture has no key `like_count` in `body.metrics`. `out_of_band` is the count of native posts with a known age and no in-band capture. `missing_fields` is not read. A post is in at most one of `sample`, `missing` and `out_of_band`.
- **Number form** (G11): a median, an `increase`, a `ratio` and a `median_age_seconds` are a JSON integer when the value is whole, else a JSON float (for example `3`, `2.5`, `10.5`).
- **Statistic**: the median of the sample values. For an even count, the mean of the two middle values. `median_age_seconds` is the median of the ages of the sample members in microseconds, divided by 10^6, in the number form.
- **Decision** (Q1): with B = 2 × baseline median and T = 2 × detection median (integers), `significant_change` when T ≥ B + 2 × `minimum_increase` and T ≥ `minimum_ratio` × B; else `no_change`. `not_assessable` when a limitation of AC3 applies.
- **Comparison**: `{statistic, metric, unit, age_basis, label, baseline, detection, increase, ratio}`. `age_basis` is `measured` or `receipt_upper_bound`. `label` is `matched_age` or `young_age` (`young_age` exactly when `age_basis` is `receipt_upper_bound` in either window). `baseline` and `detection` are each `{value, sample, missing, out_of_band, support_ids, median_age_seconds}`. `support_ids` are the observation UUIDs of the chosen captures of the sample, sorted in Python code-point order (G1, G2). `increase` is detection value − baseline value. `ratio` is detection value / baseline value (computed as T / B), or null when the baseline value is 0.
- **Engagement damage** of a window (G4, G5, G6, G7): `window_damaged(window, moment.policy)` of the recent owner (S22, unchanged) is true, or `configuration.cadence_minutes` is not an integer 1 to 1,440 (`type(value) is int`), or `acquisition` holds the key `route` with a value that is not a string, or `acquisition` holds the key `synthetic` with a value that is not a boolean. `window_readable` does not change.
- **M1 rules**: the installed S20 parser rules, the error map `m1_fault`, the unreadable marker `{"state":"unreadable","code":"monitoring_value_unreadable"}`, page limits, cursor form and command envelope of MR7, MR8 and MC5.
- **Fixture F**: an offline topic with `cadence_minutes` 60 and `window_minutes` 60, collected through `RecentMonitoring.poll` with an offline fixture file. Baseline window B: five posts, each with age 3,600 s, likes 1, 2, 3, 4, 100. Detection window W (next window): five other posts, ages 3,600 s, likes 10, 12, 15, 20, 22.
- **Live pair L**: two neighbour windows from the S19 shared live-shaped fixture builder (`x-recent-search`, `synthetic` false, one page, no `next_token`, `metrics_retrieved_at` set, `metric_measured_at` null), three posts each, `metrics_retrieved_at − published_at` = 3,600 s, likes baseline 2, 3, 4 and detection 20, 30, 40.

## Acceptance criteria

### AC1 — Engagement configuration (S23 §UI, S02 extension)

- The configuration file accepts the table `[monitoring.engagement]` beside `[monitoring.volume]` and `[monitoring.controversy]`. Its keys are exactly the fields of the definition except `platform`, which is `"x"`.
- A missing key, an extra key (`platform` included), a wrong type (a bool for an integer included) or a value outside its set gives `ConfigurationError('invalid_engagement_definition', 'monitoring.engagement.<key>')` for the first such key in the field order of the definition (an extra key after the missing ones, in sorted order), and the application does not start. A value of `[monitoring.engagement]` that is not a table gives the installed `invalid_table` with `monitoring.engagement`.
- An integer of more than 4,300 digits and a duplicate key are TOML errors: the installed `configuration_unreadable` (G36).
- An absent table gives no definition. The engagement owner is then unconfigured. The effective configuration gets the key `engagement` (the definition fields) only when the table is present, so a file with no engagement table keeps the configuration digest that it had before S23 (G36).
- `ReviewApp` constructs `EngagementAlerts(recent, definition=..., clock=monitoring_clock, method_version=PRODUCT_METHOD_VERSION)`. `PilotComposition.runtime` constructs it with the same arguments and `automations=frozenset({automation})` (G23).

### AC2 — Owner, storage and requests (S23 §Owners, §Data, S23-A03)

- `EngagementAlerts.migrate()` creates three tables additively: `monitoring_engagement_assessments` (`id`, `workspace_id`, `detection_window_id` FK, `baseline_window_id` FK nullable, `pair_digest`, `method` JSONB, `input_digest`, `outcome` CHECK in the three outcomes, `limitations` JSONB, `recorded_by`, `actor_kind`, `recorded_at`, UNIQUE `(workspace_id, pair_digest)`), `monitoring_engagement_requests` (`workspace_id`, `request_id`, `request_digest`, `assessment_id`, PK `(workspace_id, request_id)`) and `monitoring_engagement_alerts` (`id`, `assessment_id` UNIQUE, `notification_id` UNIQUE, `created_at`). `MonitoringStore.migrate` calls it.
- `assess(detection_window_id, baseline_window_id, actor, *, request_id)` returns the assessment. `assess_with_disposition(...)` returns `{status: "assessed" | "duplicate", assessment}`. Other public methods: `accepts_assessment(moment)`, `requested(request_ids, actor)`, `assessment(moment, assessment_id)`, `newest_for_windows(moment, window_ids)`, `points(moment, topic, window_ids)`, `page(moment, *, topic=None, before=None, limit=25)`, `alert_assessment(connection, alert_id)`, `read_alert(alert_id, actor, *, connection=None)`, `notifications(actor)`.
- The order of `assess` is the order of the volume owner: actor (the monitoring operator, or an actor of kind `automation` whose ID is in `automations`: `monitoring_operator_required`), the definition (`engagement_definition_unconfigured`), arguments (`request_id` 1 to 200 characters: `invalid_detection_request`; window IDs UUIDs: `invalid_monitoring_window_id`), the workspace lock (`recent.snapshot(connection)`), the read of both windows with purpose `process` (`monitoring_window_not_found`, G17), the saved request (`detection_request_conflict`, or `duplicate`), the saved pair (`duplicate` with its assessment), engagement damage of a window (`StateUnreadable`), `monitoring_assessment_limit` (5,000 assessments), the evaluation and the insert, `monitoring_detection_request_limit` (20,000 requests), then the request row.
- `pair_digest` is the `fingerprint` of `{detection, baseline, method}`, where `method` is the method document of AC4. `request_digest` is the `fingerprint` of `{pair, actor, kind}`. A saved request ID with another digest raises `detection_request_conflict`; with the same digest it returns `duplicate`. A saved pair under a new request ID returns `duplicate` with the first assessment, while the request count is below 20,000 (G27).
- The returned assessment, also for `duplicate`, is the `assessment(moment, id)` document (marked values). It never calls `int`, `sorted` or the statistic on a text value (G3).
- One assessment and at most one alert exist for one pair digest, also for concurrent calls and a runtime restart (S23-A03). The workspace lock orders concurrent calls: the second call finds the saved pair and returns `duplicate` (G29).
- When a table of this owner is absent (a database migrated before S23), `requested` gives an empty set, `notifications` an empty list, `newest_for_windows` an empty map, `page` `([], 0)`, `accepts_assessment` false, `alert_assessment` None, `assessment` and `read_alert` the not-found refusal, and `points` the points with `not_assessed` comparisons. No read runs DDL (G26). `assess` on such a database is a database error (M1: the installed 503 `unavailable`).

### AC3 — Comparability and sample (S23 §Scope, §Invariants, §Failure, S23-A02)

The result is `not_assessable` with the sorted, distinct list of each limitation that applies, and `comparison` is null. Pair limitations:

- `baseline_missing`: the baseline is null.
- The installed comparability rule of the volume owner, called and not copied (one shared function): `native_publication_incomparable` (a `native_id` string is in both windows), `topic_incomparable`, `windows_incomparable` (unequal lengths, or the baseline ends after the detection starts: overlap, self pair and reversed pair, G16), each `<field>_incomparable` and `<field>_unrecorded` of the configuration and acquisition fields.

Window limitations (each window alone; these are the window-level codes of AC10):

- `source_support_unavailable`: the window read with purpose `process` has `support_permitted` false (process or retain denied), or a member has no body. A denial of display alone is not a limitation at assess time (G18).
- `collection_incomplete`: V1 and a window whose `collection_status` is not `complete`; LIVE_PAGE and a window that `live_page_sample` classifies `incomplete`.
- `collection_saturated` (Q5): LIVE_PAGE and a `saturated_sample` window, detection or baseline.
- `measurement_time_unknown` (Q7): an unknown time on a member of the window.
- Both together (S23-D10, AC3, E24): LIVE_PAGE and an `incomplete` live window with no recorded `metrics_retrieved_at` give `collection_incomplete` and `measurement_time_unknown` together. E24 gives only `collection_incomplete` because its window has a recorded `metrics_retrieved_at`.
- `metric_capability_absent` (Q7): `capabilities.entry(route)` of the window `acquisition.route` gives an S11 entry whose `metrics` do not hold `x_public_like_count`. `unknown_source_route` from `entry` gives no limitation.
- `age_tolerance_exceeds_cadence` (Q3b): `age_tolerance_seconds` > `cadence_minutes` × 60 + `indexing_delay_seconds` of the window.
- `metric_value_missing` (Q6): policy `withhold` and `missing` > 0 in the window.
- `engagement_sample_below_minimum`: `sample` < `minimum_sample_posts` in the window.

Stored-version limitation: `method_version_unsupported`: a stored version outside `METHOD_VERSIONS`.

A sample never pools two metric names, two acquisition routes or two age bands (S23 §Invariants). Engagement damage of a window is not a limitation: `assess` raises `StateUnreadable` and writes no row.

### AC4 — Statistic and result (S23 §Owners, S23-A01)

- An assessable pair gives `significant_change` or `no_change` by the decision rule. The values come only from the members of the two windows at the time of the read.
- `input_digest` is the SHA-256 hex digest of `json.dumps({"baseline": S_B, "detection": S_W}, sort_keys=True, separators=(",", ":"))`. Each S is `{"members": [[observation_id, value, age_microseconds], ...], "missing": n, "out_of_band": n}` with the members sorted by observation ID, or null for a null baseline. It holds no source text, time text or native ID (G31).
- The result has `assessment_id`, `alert_id`, `notification_id`, `outcome`, `current_support` (`available` or `unavailable`), `limitations`, `comparison`, `method`, `windows {baseline, detection}`, `recorded_by`, `actor_kind`, `recorded_at`.
- `method` (the pinned method document) is `{name: "matched_age_native_engagement", version, definition, significance: "configured_threshold_signal", uncertainty: "sample_not_population"}` (Q4). `definition` holds the eleven fields of the definition.

### AC5 — Method versions and W02 (S23 §Scope, S23-A05)

- LIVE_PAGE and live pair L give `significant_change` with `age_basis` `receipt_upper_bound` and `label` `young_age`.
- V1 (the rejected-decision configuration) and live pair L give `not_assessable` with `collection_incomplete` and `measurement_time_unknown`.
- V1 and LIVE_PAGE give the same result for fixture F (`age_basis` `measured`, `label` `matched_age`).
- An assessment keeps its pinned version and outcome after a change of the configured version or definition.

### AC6 — Source-free storage and current support (S23 §Data, §Failure, S23-A04)

- The tables store no metric value, text, author or native ID. A read computes the comparison again from the current windows. The read uses the windows with purpose `display` and with purpose `process`, as the volume read does.
- `current_support` is `unavailable` when a window lacks display, process or retain permission, or a member of either window has no body (G19). Then `comparison` is null and the stored outcome stays.
- Limitations of a read (G20): the stored list plus the computed list. When support is lost, the read adds only `source_support_unavailable`. When support is available and the computed input digest differs from the stored digest, the read adds `assessment_input_changed` and `comparison` is null (method invalidity).
- A stored version outside `METHOD_VERSIONS` gives `method_version_unsupported`, `current_support` `unavailable` and no evaluation, as the volume read does.
- A stored method document, limitations list or definition that cannot be read, or a stored definition that `EngagementDefinition` refuses (a correct type outside its set included, G35), gives the unreadable marker in its own key and a null comparison. A window with engagement damage gives a null comparison and no computed limitation except `source_support_unavailable`. A read never gives 503 for these values.

### AC7 — Alerts and notifications (S23 §UI, §Owners)

- Only `significant_change` inserts one alert row and one notification ID, in the same transaction as the assessment.
- `notifications(actor)` gives the newest 100: `{notification_id, alert_id, created_at, href, message, current_support, kind: "engagement"}`, `href` `/monitoring/engagement-assessments/<assessment_id>` (Q8).
- `message` is one of four fixed English sentences (G32). `{b}` and `{d}` are the baseline and detection values of the comparison in the number form (`3`, `2.5`):
  - comparison null: `Retained X engagement alert. Current support unavailable; no current engagement claim.`
  - else, version V1: `Synthetic sample matched-age engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.`
  - else, detection `acquisition.synthetic` is true: `Synthetic sample engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.`
  - else (a live window, `young_age`): `X recent-search sample young-age engagement threshold crossed: median likes {b} → {d} (age is an upper bound from the receipt time). Market coverage is unknown.`
- `/inbox` lists the engagement notifications after the volume and semantic notifications, with the label "X engagement alert".

### AC8 — Runtime component (S23 §UI, S09 extension, S23-A03)

- `COMPONENTS` gains `engagement` after `volume`. A runtime configuration that lists `engagement` with no `[monitoring.engagement]` table gives `ConfigurationError('engagement_definition_unconfigured', 'runtime.components')`.
- `LocalRuntime` takes the keyword `engagement=None` (the engagement owner). Each tick runs the components in the order of `COMPONENTS`.
- The engagement step walks the collected windows itself (the page walk of `polling.collected_windows`, `recent.read_topic` for the cadence), so it does not need the `volume` component (G25). It pairs a window with its previous window when the previous window end equals the window end − the cadence of the window revision. A cadence that is not an integer 1 to 1,440 gives no pair. A new collected window with no pair records the wait reason `engagement_baseline_unavailable` (new runtime code). The volume step does not change.
- For each pair whose request ID `runtime-engagement:{version}:{detection}:{baseline}` is not in `engagement.requested`, the step calls `engagement.assess` (Q11). Each `assess` that returns adds one to `attempted`.
- New `CALL_RULES` sites: `engagement.requested` (`NO_COUNT`) and `engagement.assess` (`ITEM`). The step reuses the sites `polling.collected_windows` and `recent.read_topic` (`NO_COUNT`).
- A raised `assess` fails that item only (G24): the item reason is the owner `EvidenceError` code when it is in `STORED_REASONS`, else `runtime_item_failed` (`StateUnreadable` included). A failed detection window goes into the in-memory set `_engagement_failed` and is not called again in this instance. The component state is then `failing`; the other components of the tick run.
- `STORED_REASONS` gains `ENGAGEMENT_ASSESS_REFUSAL_CODES` from `smi_monitoring.engagement.codes` (`engagement_definition_unconfigured`, beside the reused volume codes that `ALERT_DETECT_REFUSAL_CODES` already holds) and `engagement_baseline_unavailable`.
- Two runtime processes, or a restart between the call and the commit, give one assessment and at most one alert.

### AC9 — M1 reads and command (S23 §UI, AT §Shared contract)

- `METHODS` of `monitoring_reads` has `volume`, `controversy` and `engagement`. Each two-way method branch becomes one table entry.
- `MonitoringReads` takes the keyword `engagement=None`. With None, the engagement method is unconfigured.
- MR1 and MR2 `methods.engagement` is `{version, definition, state, reason}`: `version` is the owner version (`PRODUCT_METHOD_VERSION` when the owner is None), `definition` the configured fields or null, `state` `ready` or `unconfigured`, `reason` null or `engagement_definition_unconfigured`.
- MR7 `GET /monitoring/assessments?method=engagement` gives the paged history rows of the engagement owner with the installed row keys.
- MR8 `GET /monitoring/assessments/engagement/{assessment_id}` gives the installed MR8 keys, `method_document` (the method of AC4 with its codes), `comparison` (AC4 or null) and the ten `result_statement` items of AC9a. The keys `value` and `median_age_seconds` read with a number reader (a finite number from 0 to 10^15); `ratio` reads a finite number from 0 to 2×10^15, the maximum positive ratio of half-integer medians, or null for a zero baseline (S23-D11); `increase` reads any finite number; `sample`, `missing` and `out_of_band` read as counts; `support_ids` as a list of UUID texts (G11). The governed envelope uses the frontier key `recent_x`. Its selection kind is `monitoring_alert`.
- MC7 `POST /monitoring/assessments/engagement` with payload `{detection_window_id, baseline_window_id}` (baseline string or null). The owner request ID is `m1:engagement:` followed by the request ID. The receipt is the installed eight-key receipt with `outcome` and `alert_id`.
- `M1_REASONS` gains `engagement_definition_unconfigured` (53 → 54) in `CONFIGURATION_REASONS` (503, as `volume_threshold_unconfigured`) (Q10). The other refusals reuse `monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit` and `monitoring_detection_request_limit`.
- MR2 `allowed_actions` offers `assess_engagement` beside `assess_volume` only when `methods.engagement.state` is `ready` and `accepts_assessment(moment)` is true.

### AC9a — Result statement of an engagement assessment (G34)

The ten keys stay. Each item is `{code, data}`:

| Key | Code | Data |
| --- | --- | --- |
| `decision` | as installed (`support_unavailable` or the outcome) | `outcome` |
| `population` | `distinct_x_posts_in_age_band` | `topic_key`, `reference_age_seconds`, `age_tolerance_seconds` (from `method_document.definition`, or the unreadable marker) |
| `market_coverage` | `unknown` | — |
| `source_coverage` | as installed | as installed |
| `time_window` | `baseline_and_detection` or `detection_only` (the volume branch) | as installed |
| `method_versions` | as installed | as installed |
| `evidence` | `counts_unavailable` when `comparison` is null, else `counts_exact` | `baseline_sample`, `baseline_missing`, `baseline_out_of_band`, `detection_sample`, `detection_missing`, `detection_out_of_band` (each null when `comparison` is null) |
| `uncertainty` | the stored code `sample_not_population` (or the unreadable marker) | — |
| `freshness` | the age basis: `receipt_upper_bound` for LIVE_PAGE and a `complete_sample` detection window, else `measured` | `age_basis`, `metrics_retrieved_at`, `retrieval_bound_seconds`, `recorded_at` |
| `limits` | as installed | as installed |

### AC10 — History series (S23 §UI, S21 integration)

- `ReviewApp` registers `matched_age_likes` with version `PRODUCT_METHOD_VERSION`, unit `likes` and `read_points = engagement.points` when the owner is configured. MR10 `metrics` then gives it `state` `available`.
- `points(moment, topic, window_ids)` gives one point for each window. A window with engagement damage gives value null with `window_unreadable`. A window with one or more window-level limitations of AC3 gives value null with `assessment_not_usable` (Q12, G22). Any other window gives `{value: median, unit: "likes", bound: "exact", numerator: null, denominator: sample, support_ids, measurement_age_seconds: median age of the sample, reason: null, assessment_id, comparison}`. `bound` is `exact` for a point with a value and null for a point with value null (S23-D11).
- `assessment_id` and `comparison` name the newest assessment (by `recorded_at`, then the greatest ID) with this window as detection whose pinned `method.definition` equals the configured definition (G21). `comparison` is `{state, outcome, assessment_id, baseline_window_id}`: `available` with its outcome, `not_assessable`, or `withheld` when its `current_support` is `unavailable`. With no such assessment: `assessment_id` null and `comparison.state` `not_assessed`. `newest_for_windows` follows the same rule.
- The history owner keeps its rules: lost support gives `support_unavailable` and a damaged window document gives `window_unreadable` before the series point (S21). `POINT_REASONS` does not change.
- An unconfigured owner leaves `matched_age_likes` `unavailable` with `method_not_installed`.
- A point has no age label of its own. The client tells a young-age point by the `sample_kind` `live_page_sample` of its interval (S19); any other point of the series is a matched-age point (S23-D11, PG3).

### AC11 — Screen (S23 §UI)

- New shell addresses `/monitoring/engagement-assessments` and `/monitoring/engagement-assessments/{id}` serve `views.monitoring_shell` (`MONITORING_ADDRESS`), also for an unknown or malformed ID.
- The list view shows MR7 rows of `engagement`. The detail view shows MR8: outcome, both windows with their evidence, both samples (value, sample, missing, out of band, median age), `label`, the limitations and the result statement. The topic view offers the engagement form when `assess_engagement` is offered.
- The history chart offers `matched_age_likes`; a point shows the value, the unit, the sample and the measurement age; a young-age point (a point with a value whose interval `sample_kind` is `live_page_sample`, AC10) says so.
- Each shown value comes from a governed read; a withdrawn value shows the source-free placeholder; a damaged value shows the unreadable text.
- The engagement view shows no investigation section; M2 keeps two methods (Q8).

### AC12 — Command reducer and model checker (S23 §UI; rule 1)

- Reducer `monitoring-form.mjs`: `assessEngagement` joins `KINDS`, the control list, the offer map (`assess_engagement`), the offered-command filter of the topic view, the payload builder (`{detection_window_id, baseline_window_id}`, as `assessVolume`) and the command loop. It uses the rules R1 to R14 and the facts F1 to F8 of `assessVolume`.
- Checker `tests/client/monitoring-form-check.mjs`: `assessEngagement` joins `REQUESTING`, `ALL_CONTROLS` (thus `ALPHABET`), the oracle action (as `assessVolume`, with its payload), the topic-`b` exclusion list and `DEEP` with 0 (the default profile only). The control table of each reached state includes the new control.
- Mutations (`tests/client/monitoring-form.test.mjs`): the 34 installed mutations stay and still fail the checker. Five new mutations, one for each new reducer site, each fail the checker: E-M1 `assessEngagement` removed from `KINDS`; E-M2 its offer key mapped to `assess_volume`; E-M3 the offered-command filter that offers it without the offer; E-M4 its payload without `baseline_window_id`; E-M5 `assessEngagement` removed from the command loop.
- Report: the default profile (depth 8) and the deep profile (depth 12) each give states, transitions and seconds; the bound of each profile is the installed `limit` of 2,000,000 transitions, not a time.
- Focus rows: the new controls are native `select` and `button` elements with no key handler of their own; the focus table of the new controls has 0 rows. A test shows that the engagement code adds no `keydown` listener.
- Lease rows: the detail view is built from MR8 (governed) and MR1 (source-free). The closed table has six rows: MR8 loaded, MR8 withheld, MR8 lease ended, MR8 failed, MR1 loaded, MR1 failed. Each row states the installed M1 view outcome for that read kind and status, and a client test proves each row.
- Each state fact of the new action names its start event and each end event (response, lost response, page leave, policy withdrawal, language change).

### AC13 — Text in English and Korean (S23 §UI; rule 4)

Each new code has an EN and a KO catalog text: the method name, the two versions, each new limitation of AC3 and AC6, `young_age`, `matched_age`, `measured`, `receipt_upper_bound`, `sample_not_population`, `distinct_x_posts_in_age_band`, `engagement_definition_unconfigured`, the readiness states and reasons, the component `engagement` (`monitoring.component.` and `discovery.component.`), the runtime reasons `engagement_definition_unconfigured` and `engagement_baseline_unavailable` (`monitoring.storedReason.` and `discovery.runtimeReason.`), `assess_engagement`, the history version and the new history definition text. The definition values `x`, `like_count`, `likes`, `median`, `exclude` and `withhold` each have a text (G33). Each inherited limitation code that the engagement owner writes keeps its installed text. An unknown code shows the installed fallback text.

### AC14 — Documents (S23 §Data)

Each document states the sentence of its row:

| Document | Required statement |
| --- | --- |
| `docs/monitoring.md` | A section "Matched-age native engagement" with the definition, the band, the chosen capture, the limitations of AC3, the decision, the number form and the two versions (E109). |
| `docs/monitoring.md` | Each sentence that says the volume method "does not use engagement metrics" or "no combined engagement metric" names its method (E110); the interval history table names `matched_age_likes` as installed. |
| `docs/local-review.md` | MC7 in the M1 commands table, the two shell addresses in the M1 screen table, `M1_REASONS` (54 codes), `methods.engagement` and `assess_engagement`. |
| ADR 0019 | An amendment paragraph for the engagement versions. |
| physical ERD | The three new tables with their keys (E115). |
| `docs/evidence-sets.md` or the recent evidence section that names metric times | `metric_measured_at` and `metrics_retrieved_at` as the measurement times of AC3. |
| `docs/roadmap.md` | S23 installed; line 59 no longer says that no engagement method is installed. |
| the source document of the X recent route | the young-age label and the upper bound. |
| the evaluation document | the sample comparison is not population growth. |
| `implementation-roadmap/traceability.md` | FR-C02, PROP-33 and R2-STREAM name S23. |
| `docs/user-guide.md`, `docs/tasks.md`, `docs/architecture.md`, `docs/development.md`, `docs/data-model.md` | the runtime component list with `engagement` (the list of `COMPONENTS`). |
| AGENTS.md of `smi_monitoring`, `smi_monitoring/engagement` (new), `smi_monitoring/history`, `smi_review`, `smi_review/static/client`, `smi_runtime` | the interface of this contract; `smi_monitoring/engagement/AGENTS.md` states native post identity (G15). |

`git grep -n -i "does not use engagement\|no method is installed"` in `docs/` gives only hits that name their method or the series `coded_negative_share` (E111).

### AC15 — Installed behaviour (S23 §Data; rule 2)

- S23 retires no page, route or form. No parity rows apply.
- The volume and controversy methods, their history, MR7/MR8 results for `volume` and `controversy`, M2, the inbox entries of the two installed owners and the `posts` and `controversy_inputs` series are unchanged.
- Recording step (E92): before the first edit, at the base commit, a script records the MR7 `method=volume`, MR8 volume, MR10 `metric=posts` and MC5 bodies of one fixed database state (fixed clock). After S23 the same script records them again. The two records are equal as JSON except `correlation_id`, `checked_at`, `display_valid_until`, the time values inside `frontier`, and the IDs and times of the rows that MC5 creates.

### AC16 — Human checklist (S23 §UI; rule 6)

A short human browser checklist for the engagement views is delivered for S25 or S35. It is not a gate of this ticket. It has exactly these outcomes, and each is proved by a real client module test (E158):

1. The topic view offers the engagement form only when the method is ready.
2. A submitted pair opens the detail view with both samples, the label and the limitations.
3. A withdrawn capture changes the open detail view to the withheld comparison without a reload.
4. The history chart shows `matched_age_likes` with the value, the unit, the sample and the age, and a young-age point says so.
5. The inbox shows "X engagement alert" with a link to the detail view.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| E1 | C8.2 | Fixture F, definition D, V1, `assess(W, B)` | `significant_change`; baseline `{value: 3, sample: 5, missing: 0, out_of_band: 0, median_age_seconds: 3600}`; detection `{value: 15, sample: 5, ...}`; `increase` 12; `ratio` 5 | AC4 |
| E2 | C8.2 | Fixture F with detection likes 6, 7, 7, 8, 9 | `no_change`; detection value 7; `increase` 4 (below 5) | AC4 |
| E3 | C8.2 | Fixture F with detection likes 6, 7, 8, 9, 10 and minimum increase 5 | 8 ≥ 3+5 and 8 ≥ 2×3: `significant_change` | AC4 |
| E4 | C8.2 | Baseline likes 2, 3 (sample 2 with minimum 2), detection 10, 11 | baseline value 2.5; detection 10.5 (JSON floats); `increase` 8; `ratio` 4.2; `significant_change` | AC4 |
| E5 | C8.2 | Baseline likes all 0 (sample 3), detection 5, 5, 5 | `ratio` null; 10 ≥ 0+10 and 10 ≥ 0: `significant_change` | AC4 |
| E6 | C8.2 | Baseline likes 0, 0, 0, detection 4, 4, 4 | `no_change` (8 < 0+10) | AC4 |
| E7 | C8.4 | E1 with one detection value 21 in place of 20 | value unchanged (15); near-miss control of the median | AC4 |
| E8 | C2.3 | E1, then one baseline post moved out of band (age 5,000 s) | baseline sample 4, `out_of_band` 1; the sample set is a subset of E1 | AC3 |
| E9 | C2.1 | E1 with detection ages 2,700 s and 4,500 s (band edges) | both in band (|−900| ≤ 900) | AC3 |
| E10 | C2.1 | E1 with one detection age 4,501 s | that post out of band; `out_of_band` 1 | AC3 |
| E11 | C2.4 | Baseline with 2 in-band posts, minimum 3 | `not_assessable`, `["engagement_sample_below_minimum"]` | AC3 |
| E12 | C2.4 | A window of `max_records` 100 posts, all in band | sample 100; `support_ids` length 100 | AC3 |
| E13 | C2.2 | 5 posts in band and 5 out of band, minimum 5 | sample 5, `out_of_band` 5, assessable | AC3 |
| E14 | C2.9 | Same `native_id` in B and W | `["native_publication_incomparable"]` | AC3 |
| E15 | C2.9 | One `native_id` twice in W (two captures, likes 10 at 3,500 s and 12 at 3,600 s) | one sample member with value 12 (the newer measurement); sample 5 | AC3 |
| E16 | C2.9 | E15 with equal measurement times, `capture_id` `b` (likes 10) and `a` (likes 12) | the capture `a` counts (value 12) (G2) | AC3 |
| E17 | C2.9 | W from another topic | `["topic_incomparable"]` | AC3 |
| E18 | C2.9 | W window length 120 min, B 60 min | `["windows_incomparable"]` | AC3 |
| E19 | C2.9 | W acquisition route `x-recent-search`, B offline route | `route_incomparable` in the limitations | AC3 |
| E20 | C2.9 | `assess(W, null)` | `["baseline_missing"]`, no alert | AC3 |
| E21 | C2.9 | V1, B with `collection_status` `partial` | `["collection_incomplete"]` | AC3 |
| E22 | C2.9 | LIVE_PAGE, L with a `next_token` on W | `["collection_saturated"]` (Q5) | AC3 |
| E23 | C2.9 | LIVE_PAGE, L with a `next_token` on B | `["collection_saturated"]` | AC3 |
| E24 | C2.9 | LIVE_PAGE, L with `returned_records` ≠ `scanned_records` on W | `["collection_incomplete"]` | AC3 |
| E25 | C2.9 | V1, fixture F with one W member `metric_measured_at` null | `["measurement_time_unknown"]` | AC3 |
| E26 | C2.9 | V1, fixture F with one B member `published_at` set to null by SQL (no producer writes it: `save_collection` counts such a record as `unassessable`) | `["measurement_time_unknown"]` (G37) | AC3 |
| E27 | C2.9 | Policy `exclude`, one W in-band post whose `body.metrics` has no key `like_count` (the producer also lists it in `missing_fields`) | sample 4, `missing` 1, assessable | AC3 |
| E28 | C2.9 | E27 with policy `withhold` | `["metric_value_missing"]` | AC3 |
| E29 | C2.9 | W captures with `repost_count` and `reply_count` only | policy `exclude`: sample 0 → `["engagement_sample_below_minimum"]`; never a repost value in the sample | AC3 |
| E30 | C3.7 | `metric_measured_at` of a W member set by SQL to `9999-12-31T23:59:59-05:00` | engagement damage (`capture_readable` false); MC7 409 `monitoring_state_unreadable`, no row | AC3, AC9 |
| E31 | C3.7 | `metric_measured_at` of a W member set to `0001-01-01T00:00:00+05:00` | as E30 | AC3 |
| E32 | C3.7 | `body.metrics.like_count` of a W member set to 10^16, `"5"`, `-1`, `1e400`, a 5,000-digit integer | each: engagement damage; MC7 409 `monitoring_state_unreadable`; MR8 of a saved pair 200 with `comparison` null | AC3, AC6 |
| E33 | C2.9 | Topic cadence 10 min, tolerance 900, indexing delay 0 | 900 > 600: `["age_tolerance_exceeds_cadence"]` (Q3b) | AC3 |
| E34 | C2.9 | Cadence 10 min, tolerance 900, indexing delay 300 | 900 ≤ 900: no such limitation | AC3 |
| E35 | C2.9 | A test entry for the route of W (made with `replace_entry`, installed in the lookup of `capabilities.entry`) with `metrics` without `x_public_like_count` | `["metric_capability_absent"]` | AC3 |
| E36 | C2.9 | W route not in the S11 registry (offline route) | no capability limitation | AC3 |
| E37 | C2.9 | B source policy `can_process` false at assess time | `["source_support_unavailable"]`, `comparison` null (G18) | AC3 |
| E38 | C8.1 | Live pair L, LIVE_PAGE | `significant_change`; baseline value 3, detection 30; `age_basis` `receipt_upper_bound`; `label` `young_age`; median age 3600 | AC5 |
| E39 | C8.1 | Live pair L, V1 | `not_assessable`, `["collection_incomplete","measurement_time_unknown"]` | AC5 |
| E40 | C6.5 | Fixture F, LIVE_PAGE | same result as E1; `age_basis` `measured`, `label` `matched_age` | AC5 |
| E41 | C6.5 | E38 saved; the owner reconstructed with V1 | the read keeps version LIVE_PAGE and `significant_change` | AC5 |
| E42 | C6.5 | E1 saved; definition changes minimum increase to 6; same pair, new request ID | a second assessment (new pair digest); the first stays | AC2, AC5 |
| E43 | C6.9 | Request ID R saved for (W, B); same R with (W, B2) | 409 `detection_request_conflict`, no row | AC2 |
| E44 | C6.9 | Same R, same body, after W lost display permission | `duplicate`, the saved assessment ID | AC2 |
| E45 | C6.9 | Same R with another actor | 409 `detection_request_conflict` | AC2 |
| E46 | C6.9 | Same pair, new request ID R2 | `duplicate` with the first assessment | AC2 |
| E47 | C6.9 | Unconfigured owner, saved request R replayed | `engagement_definition_unconfigured` before the saved request (the configuration is checked first, as `volume_threshold_unconfigured` is) | AC2 |
| E48 | C6.10 | Two threads call `assess(W, B)` with R1 and R2; a barrier before the call, so both wait at the workspace lock | one assessment row, one alert row; one call `assessed`, the other `duplicate`; both give the same assessment ID | AC2 |
| E49 | C6.10 | Two runtime processes tick the same new window | one assessment and one alert (S23-A03) | AC8 |
| E50 | C6.4 | A fault-only trigger makes the INSERT into `monitoring_engagement_alerts` fail during a runtime tick; then the trigger is dropped and the runtime restarts | zero assessment rows after the rollback; after the restart one assessment and one alert | AC8 |
| E51 | C2.4 | 5,000 saved assessments; one more new pair | `monitoring_assessment_limit`, no row | AC2 |
| E52 | C2.4 | 20,000 saved requests; one more new request | `monitoring_detection_request_limit`, no row | AC2 |
| E53 | C3.12 | MC7 request ID with U+0000 | 400 with the installed MC5 reason for the same envelope; no row | AC9 |
| E54 | C3.5 | MC7 payload with an extra key `metric` | the MC5 status and reason for an extra key; no row | AC9 |
| E55 | C3.5 | MC7 payload `detection_window_id` 7 (number) | the MC5 status and reason for a wrong type | AC9 |
| E56 | C3.5 | MC7 `detection_window_id` `"ABC"` (not a UUID) | 400 `invalid_monitoring_window_id` | AC9 |
| E57 | C3.10 | MC7 `detection_window_id` in upper case | 400 `invalid_monitoring_window_id` (canonical form) | AC9 |
| E58 | C6.6 | MC7 with an unconfigured owner (and with `engagement=None`) | 503 `engagement_definition_unconfigured` (as MC5 `volume_threshold_unconfigured`), receipt absent, no row | AC9 |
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
| E72 | C8.6 | MR1 with no `[monitoring.engagement]` | `{version: LIVE_PAGE, definition: null, state: "unconfigured", reason: "engagement_definition_unconfigured"}`; MR2 offers no `assess_engagement` | AC9, AC11 |
| E73 | C2.5 | `[monitoring.volume]` present, `[monitoring.engagement]` absent | volume works unchanged; engagement unconfigured (no bound widened) | AC1 |
| E74 | C3.5 | `[monitoring.engagement]` without `minimum_sample_posts` | `invalid_engagement_definition`, `monitoring.engagement.minimum_sample_posts`; no start | AC1 |
| E75 | C3.5 | `minimum_sample_posts = true` | `invalid_engagement_definition`, `monitoring.engagement.minimum_sample_posts` | AC1 |
| E76 | C3.3 | `reference_age_seconds = -1`; `minimum_ratio = 1`; `minimum_increase` with 4,301 digits | the first two: `invalid_engagement_definition` with the key; the third: `configuration_unreadable` (TOML) | AC1 |
| E77 | C3.5 | `metric = "view_count"`; `statistic = "mean"`; `missing_value_policy = "drop"` | each `invalid_engagement_definition` with the key | AC1 |
| E78 | C3.5 | `age_tolerance_seconds = 3601` with reference 3,600 | `invalid_engagement_definition`, `monitoring.engagement.age_tolerance_seconds` | AC1 |
| E79 | C3.5 | An extra key `alpha = 0.05` | `invalid_engagement_definition`, `monitoring.engagement.alpha` | AC1 |
| E80 | C3.5 | Duplicate key in the table | `configuration_unreadable`; no start | AC1 |
| E81 | C2.9 | Runtime `components` with `engagement` and no engagement table | `engagement_definition_unconfigured`, `runtime.components` | AC8 |
| E82 | C6.1 | Runtime with `volume` and `engagement`, a new complete window W after B | one volume assessment and one engagement assessment, request ID `runtime-engagement:matched-age-engagement-live-page-v1:<W>:<B>` | AC8 |
| E83 | C6.4 | Runtime engagement `assess` raises `StateUnreadable` | component state `failing` with `runtime_item_failed`; the volume step ran (G24) | AC8 |
| E84 | C8.3 | Withdraw one counted W capture (`RecentMonitoring.withdraw`) after E1 | MR8 `current_support` `unavailable`, `comparison` null, `outcome` stays `significant_change`; notification `current_support` `unavailable` (S23-A04) | AC6, AC7 |
| E85 | C6.12 | E84 seen by the open detail view (focus, timer) | the view shows the withheld comparison and the source-free placeholder, without a reload | AC11 |
| E86 | C6.1 | E84 in MR10 `matched_age_likes` | the W point value null, `support_unavailable`; `comparison.state` `withheld` | AC10 |
| E87 | C6.1 | MR10 `metric=matched_age_likes`, fixture F, configured | B point `{value: 3, unit: "likes", bound: "exact", numerator: null, denominator: 5, measurement_age_seconds: 3600, reason: null}`; W point comparison `available` with the E1 outcome | AC10 |
| E88 | C6.1 | MR10 with a window of 2 in-band posts (minimum 3) | value null, `assessment_not_usable` (Q12) | AC10 |
| E89 | C6.1 | MR10 unconfigured | `matched_age_likes` `unavailable`, `method_not_installed` | AC10 |
| E90 | C6.1 | MR10 `metric=posts` and `controversy_inputs` after S23 | the recorded S21 answers, unchanged | AC15 |
| E91 | C2.11 | MR10 `matched_age_likes` cursor followed to the end | each next page, then null | AC10 |
| E92 | C6.1 | Volume MC5, MR7 `volume`, MR8 volume, MR10 `posts` after S23 | equal to the base record of AC15 except the listed read-time fields and new row IDs | AC15 |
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
| E106 | C6.13 | The 34 installed mutations and E-M1 to E-M5 | each mutation fails the checker | AC12 |
| E107 | C8.1 | Client test stubs of MR1, MR7, MR8 engagement and MC7 | copied from one recorded real response of each route (keys, list shapes, types) | AC11 |
| E108 | C8.3 | Each test that walks `support_ids` or the samples | asserts the exact list length, a non-empty set, and that each ID is an `observation_id` of a window member (G1) | AC4 |
| E109 | C4.1 | `docs/monitoring.md` | a section of the engagement method with the definition, the band, the limitations, the decision and the two versions | AC14 |
| E110 | C4.3 | Each sentence of `docs/monitoring.md` that says the volume method "does not use engagement metrics" or "no combined engagement metric" | names its method or carries the engagement exception | AC14 |
| E111 | C4.4 | `git grep -n -i "engagement method future\|No method is installed\|no method is installed"` in docs, roadmap and traceability, and catalog `monitoring.historyDefinition.matched_age_likes` | each hit states the installed method or names `coded_negative_share` | AC14 |
| E112 | C4.6 | The numbers 53 (M1_REASONS), 15 (M1 routes), 22 (monitoring patterns), 5 (runtime components) in docs and tests | each hit shows 54, 16, 23, 6, or states which set it names | AC14 |
| E113 | C4.7 | The existing tests of the table "Existing tests" | each edit is a table entry with its exact new line | AC14 |
| E114 | C4.8 | `docs/monitoring.md` sentences "every"/"never" about alert methods and the closed method list | each holds with three methods, or is corrected | AC14 |
| E115 | C4.2 | The ERD | the three new tables with their keys | AC14 |
| E116 | C4.5 | The documented configuration example of `[monitoring.engagement]` | loads once as written; `git status` stays clean | AC14 |
| E117 | C5.5 | MR10 `matched_age_likes` and MR8 `comparison` on fixture F whose `capture_id` labels are `cap-1` to `cap-5` | each `support_ids` entry is an observation UUID; `valid_point` accepts each point; no `point_unreadable` (G1) | AC4, AC10 |
| E118 | C2.9 | One sample with `capture_id` labels `B`, `a`, `_x`, `1` on four posts; and two captures of one post with the same label `a` and the same measurement time | `support_ids` sorted by observation UUID text; the tie of the equal labels takes the smaller observation UUID (G2) | AC3 |
| E119 | C6.9 | E1 saved with request R; then a W `body.metrics.like_count` set by SQL to a 5,000-digit integer, then to `"5"`; replay R; and `assess(W, B)` with a new request R2 | each `duplicate` with the saved assessment ID, `comparison` null, 200; no 503 (G3) | AC2, AC6 |
| E120 | C3.7 | W revision `document.cadence_minutes` set by SQL to `"60"`, `true`, `60.0`, `0`, `-1`, `1441`, `1e400`, a 5,000-digit integer | `assess`: 409 `monitoring_state_unreadable`, no row; MR8 of a saved pair 200, `comparison` null; MR10 W point `window_unreadable`; runtime engagement step: no pair, wait `engagement_baseline_unavailable`; never 503 (G4) | AC3, AC6, AC8, AC10 |
| E121 | C3.7 | W `acquisition.route` set by SQL to `[]`, `{}`, `5`, `true`; `acquisition.synthetic` set to `"false"`; and `route` set to a 5,000-character string | the first five: `assess` 409 `monitoring_state_unreadable`; MR8 200 `comparison` null; the long string: `route_incomparable` (a registered limitation); never 503 (G5) | AC3, AC6 |
| E122 | C6.1 | A W member `metric_measured_at` set by SQL to `9999-12-31T23:59:59-05:00`; volume `detect`, volume MR8 and MR10 `posts` | each equal to the answer before the change of this value (volume assesses, MR8 reads, the `posts` point stays); `window_readable` unchanged (G6) | AC15 |
| E123 | C3.7 | `like_count` set by SQL to `true`, `null`, `5.0`, `2.5`, `[5]`, `{}`; `body.metrics` set to `[]`, `null`, `"x"`; `body` without `metrics`; controls `10**15` and `10**15+1` | each damaged form: engagement damage (MC7 409; MR8 200 `comparison` null); `10**15` is a valid value; `10**15+1` is damage (G7) | AC3, AC6 |
| E124 | C3.7 | A capture with `like_count` 7 and `missing_fields` `["like_count"]` (SQL); a capture with no key `like_count` and `missing_fields` `[]` | the first counts in the sample with value 7; the second counts in `missing`; no 409 (G8) | AC3 |
| E125 | C8.2 | (a) Minimum increase 5, ratio 2; baseline 10, 10, 10, detection 16, 16, 16. (b) Increase 1, ratio 2, `minimum_sample_posts` 2; baseline 2, 3, detection 5, 5. (c) Increase 1, ratio 2, `minimum_sample_posts` 2; baseline 2, 3, detection 4, 5. The control at minimum 3 is E11 and E88 (S23-D11, PG2) | (a) `no_change` (32 < 2×20). (b) `significant_change` (10 ≥ 5+2 and 10 ≥ 2×5). (c) `no_change` (9 < 10) (G9) | AC4 |
| E126 | C8.2 | (a) Baseline 0, 0, 0, detection 0, 0, 0. (c) Baseline 0, 0, 0, detection 0, 0, 10 | (a) `no_change`, `increase` 0, `ratio` null. (c) detection value 0: `no_change` (G10) | AC4 |
| E127 | new | `minimum_sample_posts` 2; detection window likes 4, 6 and its baseline (counterpart) window likes 2, 3; MR8 of this pair and MR10 of both windows. The control at minimum 3 is E11 and E88 (S23-D11, PG2) | values `5` (JSON integer) and `2.5` (JSON float); MR8 shows `2.5`, not the unreadable marker; MR10 `valid_point` accepts both (G11) | AC4, AC9, AC10 |
| E128 | C2.1 | Reference 3,600, tolerance 900; detection `published_at` 12:00:00.000000 and measurement 13:15:00.000001 (age 4,500.000001 s); tolerance 0 with age 3,600.000001 s | each out of band, `out_of_band` 1 (G12) | AC3 |
| E129 | C2.1 | V1, `published_at` 13:00, `metric_measured_at` 12:30, `captured_at` 13:10; LIVE_PAGE with `published_at` after `metrics_retrieved_at` | known negative age, out of band, `out_of_band` +1; not `measurement_time_unknown`; `median_age_seconds` ≥ 0 (G13) | AC3 |
| E130 | C2.9 | Post 5 with capture a (age 3,600, like 10) and capture b (age 5,000, like 12) | post 5 in the sample with value 10; not in `out_of_band` (G14) | AC3 |
| E131 | C2.9 | Post 5 with capture a (age 3,600, like 10) and capture b (age 3,650, no key `like_count`) | b is the chosen capture: post 5 counts in `missing`, not in the sample (G14) | AC3 |
| E132 | C2.9 | V1, post 5 with capture a in band and capture b with `metric_measured_at` null | `["measurement_time_unknown"]` for the window (G14) | AC3 |
| E133 | new | W holds posts `0000123` and `123` (each in band) | two sample members; B holding `123` and W holding `0000123` is not `native_publication_incomparable` (G15) | AC3 |
| E134 | C2.9 | (a) Topic defaults (cadence 60, window 120): B and W overlap by 60 min. (b) `assess(W, W)`. (c) `assess(B, W)` | (a) `windows_incomparable`, plus `native_publication_incomparable` if a post is in both. (b) `native_publication_incomparable` and `windows_incomparable`. (c) `windows_incomparable`. Each row saved and counted (G16) | AC3 |
| E135 | C6.1 | MC7 with a well-formed UUID of no window as detection; as baseline; a window of another workspace | 404 `monitoring_window_not_found`, no assessment row, no request row; a replay of the same request gives the same 404 (G17) | AC2, AC9 |
| E136 | C6.9 | Source policy `can_process` true, `can_retain` true, `can_display` false; `assess(W, B)` for the E1 pair | the stored outcome is `significant_change`; MR8 `current_support` `unavailable`, `comparison` null (G18) | AC3, AC6 |
| E137 | C6.10 | W has 5 in-band and 2 out-of-band posts; withdraw one out-of-band native ID | MR8 `current_support` `unavailable`, `comparison` null; MR10 W `support_unavailable` (G19) | AC6, AC10 |
| E138 | C3.7 | A counted capture purged (body null) after E1, so the input digest differs | limitations: stored plus `source_support_unavailable` only; no `assessment_input_changed`; `comparison` null (G20) | AC6 |
| E139 | C6.9 | Two assessments with W as detection and equal `recorded_at` (fixed clock), one with baseline B and one with B2, both under the configured definition | the MR10 W point names the assessment with the greater ID (G21) | AC10 |
| E140 | C6.9 | E1 saved; the configured minimum increase changes to 6 (no new assessment) | the MR10 W point keeps its value; `assessment_id` null, `comparison.state` `not_assessed` (G21) | AC10 |
| E141 | C2.4 | MR10 `matched_age_likes` on: a live window with a `next_token`; a live window `incomplete`; an offline window `partial`; a window with `missing` 1 and policy `withhold`; a window of a route with `metric_capability_absent`; a window with tolerance above its cadence | each value null with `assessment_not_usable`; no point with `bound` `lower_bound` (G22) | AC10 |
| E142 | C5.5 | `PilotComposition.runtime` with configured D; the runtime calls `assess` as its automation | the call succeeds; an automation that is not in `automations` gets `monitoring_operator_required` (G23) | AC1, AC8 |
| E143 | C6.4 | Runtime engagement `assess` raises `monitoring_assessment_limit`; `monitoring_detection_request_limit`; `engagement_definition_unconfigured`; a `RuntimeError` | stored item reasons: the three codes as written; `runtime_item_failed` for the `RuntimeError`; the window is not called again in this instance (G24) | AC8 |
| E144 | C2.5 | `runtime.components = ["polling", "engagement"]`; a collected window with a previous window; a window with no previous window; a window after a skipped cadence | one engagement assessment and no volume row; the other two windows: wait `engagement_baseline_unavailable` (G25) | AC8 |
| E145 | C6.2 | A database with the volume tables only; `ReviewApp` without `migrate`; MR7 `method=engagement`, MR8 engagement, MR10 `matched_age_likes`, `/inbox`, `notifications`, `requested` | MR7 empty page; MR8 404 `monitoring_assessment_not_found`; MR10 points with `not_assessed`; `/inbox` without engagement entries; no 503; no table created (G26) | AC2 |
| E146 | C2.4 | 4,999 assessments: the 5,000th; 5,000 saved: a new pair, an exact replay, a new request ID for a saved pair; 20,000 requests: a new request ID for a saved pair | the 5,000th saved; new pair `monitoring_assessment_limit`; exact replay `duplicate`; new request for a saved pair `duplicate` below 20,000 requests, else `monitoring_detection_request_limit`, no row (G27) | AC2 |
| E147 | C6.9 | One request UUID U to MC5, then MC6, then MC7; U in upper case; Python `assess(..., request_id="m1:engagement:U")` with another pair after MC7 | MC7 `assessed` (own row `m1:engagement:U`); upper case: 400 before any owner call; the Python call: `detection_request_conflict` (G28) | AC2, AC9 |
| E148 | C6.10 | (a) MC7 and the runtime tick for (W, B) at once, different owner request IDs. (b) Two MC7 calls with the same UUID and bodies (W, B) and (W, B2) | (a) one assessment and one alert; one `assessed`, the other `duplicate` with the same IDs. (b) one `assessed`, the other 409 `detection_request_conflict`; one request row (G29) | AC2 |
| E149 | C6.8 | Source policy `expires_at` = the recent owner clock + 1 s; then the clock moves 2 s; MC7, MR8, MR10; and a member `retain_until` in the past by that clock | before: governed with data; after: `assess` `source_support_unavailable`, MR8 `current_support` `unavailable`, MR10 `support_unavailable` (G30) | AC3, AC6 |
| E150 | new | Fixture times written as `+09:00`, `-05:00` and `Z` for equal instants; database session `TimeZone` `Asia/Seoul` | the same samples, ages and `input_digest` for each spelling (G31) | AC4 |
| E151 | C5.6 | `/inbox` and `notifications` for: V1 fixture F; LIVE_PAGE live pair L; LIVE_PAGE fixture F; half median 2.5; `comparison` null | the four sentences of AC7, each exactly; the median as `3` or `2.5` (G32) | AC7 |
| E152 | C5.1 | MR8 `method_document.definition` of D in EN and KO | each shown value (`x`, `like_count`, `likes`, `median`, `exclude`, `withhold`) has a text; each inherited limitation that the owner writes has its text (G33) | AC13 |
| E153 | C5.6 | MR8 on E1, on a `not_assessable` pair (E11) and on E38 | the ten items of AC9a with their codes and data; E1 `evidence` `counts_exact` with the six counts; E11 `counts_unavailable`; E38 `freshness` `receipt_upper_bound` (G34) | AC9a |
| E154 | C3.7 | Stored `method.definition` set by SQL to `reference_age_seconds` 0; tolerance above reference; `minimum_ratio` 1; `metric` `view_count`; `missing_value_policy` `drop`; `minimum_sample_posts` 0 | MR8: `method_document.definition` unreadable marker, `comparison` null, 200; MR7 row 200; MR10 point keeps its value with `comparison.state` `not_assessed` (G21); no 503 (G35) | AC6, AC10 |
| E155 | C3.3 | `[monitoring.engagement]` edges: `reference_age_seconds` 59, 60, 604,800, 604,801; tolerance 0 and equal to reference; `indexing_delay_seconds` 0, 3,600, 3,601; `minimum_sample_posts` 0, 1, 100, 101; `minimum_increase` 0, 1, 10^15, 10^15+1; `minimum_ratio` 1, 2, 100, 101; `platform = "x"`; `engagement = 5`; `{}`; a file with no engagement table | the inner edges load; the outer edges and `platform` give `invalid_engagement_definition` with the key; `engagement = 5` gives `invalid_table`; `{}` gives `invalid_engagement_definition` for the first field; the file with no table keeps its digest from before S23 (G36) | AC1 |
| E156 | C6.13 | The engagement form code | adds no `keydown` listener; the focus table of AC12 has 0 rows | AC12 |
| E157 | C6.12 | The detail view with each of the six lease rows of AC12 | the installed M1 outcome of each row | AC12 |
| E158 | C8.1 | The five outcomes of the AC16 checklist | one client module test for each | AC16 |

C1 not applicable: S23 matches, splits or normalizes no human text.
C7 not applicable: S23 starts no external program and adds no launcher.

## Existing tests that change

Each edit adds values or replaces a count; no assertion becomes weaker (S23-Q0).

| # | File and lines | Current | New |
| --- | --- | --- | --- |
| T1 | `tests/test_s20_monitoring_routes.py:84` | the list ends with `('POST', '/monitoring/assessments/controversy')]` | `..., ('POST', '/monitoring/assessments/controversy'), ('POST', '/monitoring/assessments/engagement')]` (16 pairs; `routes[:9]` stays) |
| T2 | `tests/test_s20_monitoring_routes.py:100` | `== 53` | `== 54` |
| T3 | `tests/test_s21_history_routes.py:21` | `... startswith('/monitoring')]) == 22` | `... == 23` |
| T4 | `tests/test_s20_client_display.py:30-104` | `OWNER_SETS`, `STATEMENT_CODES`, `== 53` | `limitation` adds `engagement_codes.ENGAGEMENT_LIMITATIONS`; `methodName` adds `'matched_age_native_engagement'`; `methodVersion` adds `*engagement.METHOD_VERSIONS`; `component` becomes `{'polling', 'volume', 'engagement'}`; new keys `'ageBasis': {'measured', 'receipt_upper_bound'}`, `'engagementLabel': {'matched_age', 'young_age'}`, `'definitionValue': {'x', 'like_count', 'likes', 'median', 'exclude', 'withhold'}`; `population` adds `'distinct_x_posts_in_age_band'`; `uncertainty` adds `'sample_not_population'`; `freshness` adds `'measured'`; line 104 `== 53` → `== 54`; one import line for the engagement codes |
| T5 | `tests/test_s20_docs.py:40,73-74,128` | `COMMANDS` with MC1-MC6; the M1 screen list of 7 addresses; `== 53` | `COMMANDS` adds `'MC7': 'POST /api/v1/monitoring/assessments/engagement'`; the list adds `'GET /monitoring/engagement-assessments'` and `'GET /monitoring/engagement-assessments/{id}'`; `== 54` |
| T6 | `tests/test_s21_docs.py:101` | `(50, 12, 200, 53)` | `(50, 12, 200, 54)` |
| T7 | `tests/test_s21_history_read.py:117` | `len(M1_REASONS) == 53` | `len(M1_REASONS) == 54` |
| T8 | `tests/test_s21_client_display.py:28-33` | `versions = {...} - {None}`; `len(versions) == 2` | `versions = ({...} - {None}) \| {engagement.PRODUCT_METHOD_VERSION}`; `len(versions) == 3` |
| T9 | `tests/test_runtime_health.py:197` | `('schedule', 'tasks', 'polling', 'volume', 'maintenance')` | `('schedule', 'tasks', 'polling', 'volume', 'engagement', 'maintenance')` |
| T10 | `tests/test_runtime_tick.py:502-525,585-600` | `CALL_SITES`, `OWNERS`, the class-test owners and components | `CALL_SITES` adds `'engagement.requested': ('engagement', NONE, ...)`, `'engagement.assess': ('engagement', ITEM, ...)`, `'engagement.method_version': (None, LIFECYCLE, ...)`; `OWNERS` adds `'engagement'`; the class-test owners add `'engagement': _Owner('engagement', inject, requested=frozenset(), assess={})` and its components add `'engagement'` after `'volume'` |
| T11 | `tests/test_s26_client_display.py:195,197,198` | the digests and counts of `STORED_REASONS` (208), `discovery.runtimeReason.` (416) and `monitoring.storedReason.` (466) | the digests of the new sets; counts 210, 420 and 470 |
| T12 | `tests/test_s20_client_values.py` | the recorded M1 reads | adds the recordings of MR1 with a configured engagement owner, MR7 `method=engagement`, MR8 engagement and the MC7 receipt (E107) |
| T13 | `tests/client/monitoring-values.mjs` | the recorded envelopes | regenerated by T12 (MR1 and MR2 `methods.engagement`; the new recordings) |
| T14 | `tests/s20_support.py:140` | `MonitoringReads(self.recent, self.polling, self.volume, self.controversy, self.snapshots, ...)` | the same call with the keyword `engagement=self.engagement` (None unless a test sets it) |

Existing tests that the change reaches and that stay unchanged (each must pass as it is):

- `tests/test_runtime_config.py:13,48,80,122,171`, `tests/runtime_support.py:33`, `tests/test_runtime_tick.py:600` (except T10), `tests/test_runtime_monitoring.py:97,144`: they configure the five installed components, a valid subset.
- `tests/test_discovery_display.py:219,221`, `tests/test_runtime_health.py:204,266`, `tests/test_s20_registries.py:16`, `tests/test_discovery_owner.py:537`: they compare a client map or a subset with the registry at run time; the new catalog entries keep them true.
- `tests/test_s21_history_points.py:24,136-147,160`, `tests/client/monitoring-history-values.mjs`, `tests/test_s21_client_values.py`, `tests/client/monitoring-history.test.mjs:246`: the S21 harness builds `MonitoringHistory` with no engagement registration, and `notInstalled` uses `coded_negative_share`.
- `tests/test_s20_monitoring_reads.py:72`, `tests/test_s20_monitoring_commands.py:104,330-332,395`, `tests/test_s20_monitoring_limits.py:56-60`: the M1 helper has `engagement=None`, so no new action is offered and the volume and controversy method keys do not change.
- `tests/test_s19_live_volume.py:33`, `tests/test_s20_retirement.py:89,194`, `tests/test_s22_*.py` method lists, `tests/test_s22_docs.py:71`: the volume texts, the inbox count of "X volume alert" and M2 stay.
- `tests/test_graph_screen.py:467-479`, `tests/test_s21_client_display.py:18`, `tests/test_s21_docs.py:157`, `tests/client/monitoring-history.test.mjs:430`: S23 adds no client file.
- `tests/test_runtime_docs.py:89`: it reads `COMPONENTS`; the documents of AC14 add `engagement`.
- `tests/test_quantitative_alerts.py`, `tests/test_s20_alert_owners.py`, `tests/test_s19_live_volume.py`: the shared comparability function keeps the volume results (E99, E122).

## Interfaces touched

- New module `src/smi_monitoring/engagement/` (`EngagementAlerts`, `EngagementDefinition`, codes with `ENGAGEMENT_LIMITATIONS` and `ENGAGEMENT_ASSESS_REFUSAL_CODES`, schema, method).
- `src/smi_monitoring/alerts/store.py`: `_comparability` becomes one public function of the volume owner that both owners call; its result for volume does not change (E99, E122).
- `src/smi_monitoring/recent/documents.py`: no change. The engagement owner calls `window_damaged` and `capture_readable` as they are.
- `src/smi_monitoring/store.py` (`migrate`), `src/smi_monitoring/history/` (no change; `ReviewApp` calls `register`).
- `src/smi_review/monitoring_reads.py` (`METHODS`, MR1, MR2 actions, MR7, MR8, MC7, `M1_REASONS`, the number reader, `result_statement`), `src/smi_review/app.py` (construction, `MONITORING_ADDRESS`, inbox list, history registration), `src/smi_review/inbox_views.py`, `src/smi_review/configuration/settings.py` (`[monitoring.engagement]`, the effective key, the runtime check) and `composition.py` (G23).
- `src/smi_runtime/codes.py` (`COMPONENTS`, `ENGAGEMENT_BASELINE_UNAVAILABLE`, `STORED_REASONS`), `src/smi_runtime/runtime.py` (engagement step, `CALL_RULES`, `_engagement_failed`, the `engagement` keyword).
- Client: `static/client/monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`, `monitoring-history-view.mjs`, `monitoring-history-display.mjs`, `catalogs.mjs`; `tests/client/monitoring-form-check.mjs`, `tests/client/monitoring-form.test.mjs`.
- `/api/v1`: new route MC7 `POST /monitoring/assessments/engagement`; MR7 and MR8 accept `engagement`; MR1 and MR2 key `methods.engagement`; MR2 action `assess_engagement`; MR10 series `matched_age_likes` available.
- Tables: `monitoring_engagement_assessments`, `monitoring_engagement_requests`, `monitoring_engagement_alerts`.
- Code lists: `M1_REASONS` (+1), `COMPONENTS` (+1), `STORED_REASONS` (+2), engagement codes, client maps.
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

- Migration/DDL: yes. Three new tables, additive; no change to an installed table. Reads on a database without them run no DDL and give empty results (G26).
- Auth/secrets/credentials/live provider: no. Simulated external I/O only; no live gate changes. The runtime automation gets assess authority only through trusted composition (`automations`, G23).
- Public /api/v1 change: yes. One new route (MC7), one new value of the MR7 and MR8 method, one new MR1 and MR2 key, one new MR2 action, one new reason, one new available history series.
- tools/check.py, CI, agent configuration, protected files: protected files only: the AGENTS.md/CLAUDE.md pairs of `smi_monitoring`, `smi_monitoring/engagement` (new), `smi_monitoring/history`, `smi_review`, `smi_review/static/client` and `smi_runtime`. `smi_monitoring/recent/AGENTS.md` does not change. The S09 component list and the S02 monitoring section need owner sign-off at close (S23 §UI). No change to `tools/`, `conftest.py`, `pyproject.toml` or CI.
- Owner changes outside the new module: `alerts/store.py` (one shared comparability function), `settings.py` (a new table, an effective key that is present only with the table, a cross-table runtime check), `runtime.py` and `codes.py` (a new component, a new wait reason, two `CALL_RULES` sites, `STORED_REASONS` +2). Each has a test that the installed behaviour does not change: E99, E122 (volume), E73 and the digest part of E155 (configuration), E83 and E144 with the volume step and the unchanged runtime tests (runtime).
- Existing tests: the 14 entries T1 to T14; the unchanged tests are listed with them.
- Expected product diff: about 1,700 to 2,400 lines.
