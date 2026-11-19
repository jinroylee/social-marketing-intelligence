# S19 contract

Status: proposed after planning. Not approved. Source spec: `implementation-roadmap/specs/19-monitoring-depth-and-timing.md` (cited below as "S19 §<section>"). Decision premises: W02 is open (human answer pending) and U3 follows its default (c)+(d). The live-page method versions are implemented and selectable by trusted owner construction. No product composition, configuration, CLI or HTTP surface selects them in S19.

## Objective

Live X windows state their saturation and receipt-time bounds truthfully and, under an accepted W02, produce honest live volume and controversy outcomes inside ADR 0023's one-page rule. (S19 §User outcome.)

## Definitions used by this contract

- **Live window**: a saved window whose `acquisition.route` is `x-recent-search`.
- **Offline window**: any other saved window (installed `offline-x-json`).
- **v1**: installed methods `distinct-post-volume-v1` and `bounded-quality-controversy-v1`.
- **Live-page versions**: `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`.
- **Standard thresholds** for rows: `VolumeThreshold(minimum_baseline_posts=2, minimum_increase_posts=3, minimum_ratio=2)`; `ControversyThreshold(minimum_concern_posts=2, minimum_counterposition_posts=2)`.
- **Standard topic** for rows: `cushion`, settings `{query: 'cushion', cadence_minutes: 60, window_minutes: 120, max_records: 10, retention_hours: 24, source_policy_id: <permitted policy>}`. Baseline window end `2026-10-28T08:00:00Z`, detection window end `2026-10-28T10:00:00Z`, trusted clock `2026-10-28T10:01:00Z`.
- "N posts" means N distinct native posts that match the literal query and the publication window and are saved as members.

## Acceptance criteria

1. **AC1 — Saturation projection.** `RecentMonitoring.read_window` and `read_window_in_transaction` return a top-level `collection_saturated`. For a live window it is the stored `acquisition.pagination_remaining` when that value is a JSON boolean, otherwise `null`. For an offline window it is `null`. Nested windows in volume and semantic assessment reads carry the same field. [S19 §Scope (1); §Owners, interfaces and data shapes.]

2. **AC2 — Receipt-time projection.** The same window reads return top-level `metrics_retrieved_at` and `retrieval_bound_seconds`. For a live window, `metrics_retrieved_at` is the stored `acquisition.retrieved_at` normalized to a UTC ISO-8601 string when it is a timezone-aware timestamp, otherwise `null`. `retrieval_bound_seconds` is the stored `acquisition.elapsed_seconds` when it is a finite JSON number (not a boolean) from 0 to 20 inclusive, otherwise `null`. For an offline window both are `null`. [S19 §Scope (2); §Owners, interfaces and data shapes; §Acceptance S19-A03.]

3. **AC3 — Receipt time is not capture time; no schema change.** Saving or reading any window writes no new column, row or backfill. Observation `captured_at` and `metric_measured_at`, window `coverage`, window `acquisition` and timeline order are byte-identical to installed behavior. No read assigns `imported_at` or any other time to a `null` receipt projection. All `schema.sql` files are unchanged. [S19 §Scope (2); §Data migration and documentation; §Invariants and authorization; §Failure and recovery; §Acceptance S19-A03.]

4. **AC4 — Shared live-page sample rule.** The recent owner exposes one public function that classifies a read window as `complete_sample`, `saturated_sample`, `incomplete` or `not_live`. A live window is `complete_sample` or `saturated_sample` only when all of these are true: `acquisition.version` is `x-recent-search-v1`; `acquisition.synthetic` is `false`; `acquisition.declared_coverage` and `coverage.collection_status` are both `partial`; `collection_saturated`, `metrics_retrieved_at` and `retrieval_bound_seconds` are not `null`; `coverage.withdrawn_records` and `coverage.unassessable_records` are 0; `coverage.record_limit_reached` is `false`; `acquisition.returned_records` equals `coverage.scanned_records`. Otherwise a live window is `incomplete`. It is `saturated_sample` when `collection_saturated` is `true`. Both live-page versions use this function. [S19 §Scope (3); §UI reads, commands and agent integration.]

5. **AC5 — Live-page volume, unsaturated.** Under `distinct-post-volume-live-page-v1`, a comparable pair of `complete_sample` live windows has no `collection_incomplete` limitation and yields `significant_change` or `no_change` by the installed threshold rule. Its comparison has the v1 keys plus `detection_count_bound: 'exact'`. For offline windows, the outcome and limitations equal v1. [S19 §Scope (3); §Acceptance S19-A01.]

6. **AC6 — v1 unchanged.** Under v1, the same live pair is `not_assessable` with `collection_incomplete`. v1 method documents, pair digests, stored rows, recomputed limitations, comparisons and notification messages are unchanged for every window kind. A v1 assessment read does not add `collection_saturated` to `limitations`. [S19 §Owners, interfaces and data shapes; §Acceptance S19-A01.]

7. **AC7 — Live-page volume, saturated.** Under the live-page volume version, `collection_saturated` is in `limitations` when either assessed window is `saturated_sample`. A `saturated_sample` baseline is `not_assessable`. A `saturated_sample` detection over a `complete_sample` baseline is `significant_change` only when the detection count, read as a lower bound, meets both thresholds. The comparison then has `detection_count_bound: 'lower_bound'` and the notification message states a lower bound. A non-crossing saturated detection is `not_assessable` with limitations exactly `['collection_saturated']` and comparison `null`. [S19 §Scope (3); §Acceptance S19-A02.]

8. **AC8 — Live-page controversy.** Under `bounded-quality-controversy-live-page-v1`, a `complete_sample` window is eligible for the model call. Saturation is not a no-call limitation. A `saturated_sample` window makes one model call. A crossing yields `possible_controversy` with `collection_saturated` in `limitations`. A valid non-crossing result yields status `succeeded`, outcome `not_assessable`, reason `collection_saturated` and no alert. Under v1 every live window is a no-call `collection_incomplete` assessment. [S19 §Scope (3); §Acceptance S19-A02.]

9. **AC9 — Version pinning and selection.** `QuantitativeAlerts(..., method_version=...)` and `SemanticAlerts(..., method_version=...)` default to v1. Each accepts exactly its v1 and live-page version strings. Any other value raises `EvidenceError` `unsupported_volume_method_version` or `unsupported_controversy_method_version` before any read or write. The full method document, including `version`, is pinned on each assessment. Reads, history, alerts and notifications evaluate each row by its stored version. A stored unknown version reads with its stored outcome, `comparison: null` (volume), and `method_version_unsupported` added to `limitations`. The semantic cost operation records the selected method version. `smi_review` composition, `smi_review.configuration`, the CLI and context/quality readers construct v1 owners only. [S19 §Owners, interfaces and data shapes; §Configuration or actual-evidence prerequisites.]

10. **AC10 — Shared live-shaped fixture builder.** A test-support module provides one builder that saves a live window through the real `XRecentRoute.collect` (with simulated HTTP only) and the public `save_collection_in_transaction` port. It takes the posts and `pagination_remaining` (true or false). It returns the window ID. The saved acquisition key set equals the key set saved by `RecentPolling.run_due` for an equivalent simulated response. It has `declared_coverage: 'partial'`, `synthetic: false`, `retrieved_at`, `elapsed_seconds` and the given `pagination_remaining`, and every observation has `captured_at: null`. The builder makes no network or provider call and needs no live credential. [S19 §Scope (4); §UI reads, commands and agent integration.]

11. **AC11 — One page per window.** No path added by S19 issues a second source request, follows `next_token`, or stores the token. A saturated poll through `RecentPolling.run_due` still sends exactly one HTTP request. [S19 §Invariants and authorization; §Scope non-goals.]

12. **AC12 — Regression.** Cadence alignment (`invalid_recent_x_window`), revision pinning (window keeps its original revision configuration after a topic edit) and forced reactivation (`monitoring_poll_reactivation_required` after a topic edit) behave exactly as installed. Unknown poll responses keep their recorded liability and are not redispatched. All existing tests pass without modification through the shared check. [S19 §Acceptance S19-A04; §Failure and recovery.]

13. **AC13 — Documentation.** `docs/monitoring.md` and the `recent`, `alerts` and `semantic` AGENTS.md files describe the projections, the shared sample rule, both live-page versions, their selection and their non-enablement in product composition. The W02 amendment text for ADR 0019, ADR 0023 and `docs/monitoring.md` is drafted in `implementation-roadmap/decisions/002-x-metric-measurement-time.md` and marked not accepted. ADR 0019 and ADR 0023 are unchanged. [S19 §Scope (5); §Data migration and documentation.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 explicit filter + derived scope | v1 `QuantitativeAlerts` (default) assesses two `complete_sample` live windows (B 2 posts, D 5 posts) | outcome `not_assessable`, limitations `['collection_incomplete']`; method version `distinct-post-volume-v1` (not upgraded by window kind) | AC6, AC9 |
| R2 | C2.1 | Live-page volume owner, detection ID = live D, baseline ID = offline complete window | `not_assessable`; limitations include `route_incomparable`, `version_incomparable`, `synthetic_incomparable`, `sampling_incomparable` | AC5 |
| R3 | C2.2 cap + window filter | Live page returns 10 posts matching `cushion` inside the window; topic `max_records: 5` | window `coverage.record_limit_reached: true`, `selected_records: 5`; sample rule `incomplete`; live-page volume `not_assessable` with `collection_incomplete` | AC4 |
| R4 | C2.2 | Live page returns 10 posts; 4 published before `window_start`, 6 inside; `max_records: 10` | `selected_records: 6`, `record_limit_reached: false`; sample rule `complete_sample` (if no next_token) | AC4 |
| R5 | C2.3 metamorphic | Same B (2 posts, unsat) and D (5 posts); D unsaturated vs D saturated | unsat: `significant_change`, limitations `[]`; sat: `significant_change`, limitations `['collection_saturated']`; saturating never changes `no_change`/`not_assessable` into `significant_change` | AC7 |
| R6 | C2.3 | B 2 unsat; D 3 posts unsat vs D 3 posts saturated | unsat: `no_change`, comparison `{baseline_posts: 2, detection_posts: 3, increase_posts: 1, ratio: 1.5, detection_count_bound: 'exact'}`; sat: `not_assessable`, `['collection_saturated']`, comparison `null` | AC5, AC7 |
| R7 | C2.3 | Offline complete pair (B 2, D 5) under v1 and under live-page volume | both `significant_change`, limitations `[]`; counts equal; method versions differ; two distinct assessments (different pair digests) | AC5, AC9 |
| R8 | C2.4 input exceeds bound | Builder called with 11 posts | `EvidenceError` `live_x_response_record_limit`; no window saved | AC10 |
| R9 | C2.4 | B saturated (10 posts) + D unsat (5 posts), live-page volume | `not_assessable`; limitations include `collection_saturated`; no alert | AC7 |
| R10 | C2.4 | B 1 post unsat + D 10 posts saturated, live-page volume | `not_assessable`, limitations `['baseline_below_minimum', 'collection_saturated']` | AC7 |
| R11 | C2.5 partial configuration | `QuantitativeAlerts(recent, method_version='distinct-post-volume-live-page-v1')` with no threshold, then `detect` | `volume_threshold_unconfigured` (unchanged) | AC9 |
| R12 | C2.5 | `SemanticAlerts(recent, threshold=..., method_version='bounded-quality-controversy-live-page-v1')`, no model route | assessment status `blocked`, reason `model_route_unavailable` (unchanged), no alert | AC8, AC9 |
| R13 | C2.6 literal vs derived | B under topic revision 1 (`query: 'cushion'`); topic edited to `'cushion pad'`; D under revision 2 (requires successor activation) | live-page volume `not_assessable`, includes `query_incomparable` | AC12 |
| R14 | C3.1 deep nesting | `method_version={'v': {'v': {'v': 'distinct-post-volume-live-page-v1'}}}` | `EvidenceError` `unsupported_volume_method_version`; no read or write | AC9 |
| R15 | C3.2 abbreviated flags | S19 adds no CLI flag; `smi-ingest` argparse | unchanged | AC9 |
| R16 | C3.3 very large / out-of-range numbers | Stored `acquisition.elapsed_seconds` = `1e30`; `-1`; `20.5` | `retrieval_bound_seconds: null` for each; sample rule `incomplete` | AC2, AC4 |
| R17 | C3.3 | Stored `acquisition.elapsed_seconds` = `true` | `retrieval_bound_seconds: null` | AC2 |
| R18 | C3.3 | `method_version=1`; `method_version=''`; `method_version='distinct-post-volume-v2'` | `unsupported_volume_method_version` for each | AC9 |
| R19 | C3.4 paths | S19 adds no path input | unchanged | — |
| R20 | C3.5 missing key | Live window whose stored acquisition lacks `retrieved_at` (legacy) | `metrics_retrieved_at: null`; `imported_at` unchanged and not substituted; sample rule `incomplete` | AC2, AC3, AC4 |
| R21 | C3.5 wrong type | Stored `pagination_remaining: "true"` | `collection_saturated: null`; sample rule `incomplete`; live-page volume `collection_incomplete` | AC1, AC4 |
| R22 | C3.5 wrong type | Stored `retrieved_at: '2026-10-28T10:01:00'` (no offset); `retrieved_at: 'yesterday'`; `retrieved_at: 17` | `metrics_retrieved_at: null` for each; no exception | AC2 |
| R23 | C3.5 empty | Live page `data: []`, `meta: {result_count: 0}`, no next_token | window `selected_records: 0`; sample rule `complete_sample`; projections non-null; semantic live-page: no-call `no_recent_text` | AC4, AC8 |
| R24 | C3.5 duplicate key | JSONB storage keeps one value per key | not applicable within JSONB; unchanged | — |
| R25 | C3.6 large input | Live window read with 10 members (route maximum); semantic input limit 20 | live-page semantic has no `model_input_capture_limit_exceeded` | AC8 |
| R26 | C4.1 doc | `docs/monitoring.md` §Reopen and lifecycle | states `collection_saturated`, `metrics_retrieved_at`, `retrieval_bound_seconds`, `null` = unrecorded, receipt time is an upper bound and not a capture/source time | AC13 |
| R27 | C4.1 doc | `docs/monitoring.md` §Configured quantitative volume assessments and §Bounded provisional quality-controversy assessments | name both live-page versions, the AC4 rule, lower-bound rules, `detection_count_bound`, and that product composition uses v1 | AC13 |
| R28 | C4.1 doc | `docs/monitoring.md` §Gated periodic live recent X sentence "No new anomaly method or baseline claim is added." | replaced by text that links the live-page versions and says they are not enabled in product composition | AC13 |
| R29 | C4.1 doc | `src/smi_monitoring/{recent,alerts,semantic}/AGENTS.md` | name the projections, the shared sample function, `method_version` and its two accepted values | AC13 |
| R30 | C4.1 doc | `implementation-roadmap/decisions/002-x-metric-measurement-time.md` | new section with amendment text for ADR 0019, ADR 0023 and docs/monitoring.md, status "drafted, not accepted"; W02 Status line unchanged | AC13 |
| R31 | C4.1 doc | `docs/adr/0019-*.md`, `docs/adr/0023-*.md` | unchanged | AC13 |
| R32 | C4.2 version labels | Docs that repeat method versions (`docs/monitoring.md`, `docs/costs.md`) | v1 strings unchanged; live-page strings exactly `distinct-post-volume-live-page-v1`, `bounded-quality-controversy-live-page-v1` | AC13 |
| R33 | C5.1 new code | `collection_saturated`: emitters live-page volume evaluator and live-page semantic finalization; consumers `alert_views`, `semantic_views`, `smi_review.quality` packet, `smi_monitoring.context` | consumers show the code with the other limitations (escaped, verbatim); no consumer drops it | AC7, AC8 |
| R34 | C5.1 | New method versions: emitters the two owners; consumers each owner's `_read`/history/notifications, semantic cost operation `method_version` | each row evaluated by its stored version; cost operation records `bounded-quality-controversy-live-page-v1` for live-page semantic | AC9 |
| R35 | C5.1 | `detection_count_bound` values `exact`, `lower_bound` | present only in live-page volume comparisons; absent in v1 comparisons | AC5, AC6, AC7 |
| R36 | C5.1 | Live-page volume notification, unsaturated crossing | message exactly `X recent-search sample volume threshold crossed: 2 → 5 distinct X posts. Market coverage is unknown.` | AC5 |
| R37 | C5.1 | Live-page volume notification, saturated crossing (B 2, D 10) | message exactly `X recent-search sample volume threshold crossed: 2 → at least 10 distinct X posts (lower bound; more results remained). Market coverage is unknown.` | AC7 |
| R38 | C5.1 | v1 volume notification | message unchanged (`Synthetic sample volume threshold crossed: …`) | AC6 |
| R39 | C5.2 unknown code | Stored volume row with `method.version = 'distinct-post-volume-v9'` (set by test SQL) | `read_assessment` returns stored outcome, `comparison: null`, `limitations` contains `method_version_unsupported`; `history` still returns other rows | AC9 |
| R40 | C5.2 | Stored semantic row with unknown method version | `read_assessment` returns stored status/outcome, `limitations` contains `method_version_unsupported`; no exception | AC9 |
| R41 | C6.1 existing caller | `smi_review` app, `context`, `promotion`, `quality` callers of `read_window`/owners | each result gains only the three projection keys (window reads); every other key unchanged; owners remain v1 | AC1, AC2, AC6 |
| R42 | C6.1 | Existing v1 semantic assessment created before S19, reread after S19 | `input_digest` still matches; `current_support` and `support_purged` unchanged | AC6 |
| R43 | C6.1 | Existing v1 volume request retried with same `request_id` after S19 | returns the original assessment; no `detection_request_conflict` | AC6 |
| R44 | C6.1 | Same `request_id` reused for a live-page owner after a v1 request | `detection_request_conflict` / `semantic_request_conflict` | AC9 |
| R45 | C6.2 read side effects | `read_window` on any window | no INSERT/UPDATE beyond the installed reconciliation; no DDL; `migrate()` unchanged | AC3 |
| R46 | — projection | Live window saved with `retrieved_at '2026-10-28T10:01:00+00:00'`, `elapsed_seconds 0.25`, no next_token | `collection_saturated: false`, `metrics_retrieved_at: '2026-10-28T10:01:00+00:00'`, `retrieval_bound_seconds: 0.25`; observations `captured_at: null`, `metric_measured_at: null` | AC1, AC2, AC3 |
| R47 | — projection | Same with next_token present | `collection_saturated: true`; token absent from all read output | AC1, AC11 |
| R48 | — projection | Offline window (fixture coverage `complete`) | `collection_saturated: null`, `metrics_retrieved_at: null`, `retrieval_bound_seconds: null` | AC1, AC2 |
| R49 | — sample rule | Live window with one withdrawn native post | `incomplete` | AC4 |
| R50 | — sample rule | Live window with a record lacking `created_at` (unassessable) | `incomplete` | AC4 |
| R51 | — sample rule | Live page with one `withheld` record (returned 2, scanned 1) | `incomplete` | AC4 |
| R52 | — volume boundary | B 2 unsat; D 5 saturated (increase 3, ratio 2.5) | `significant_change`, `['collection_saturated']`, `detection_count_bound: 'lower_bound'`, one alert | AC7 |
| R53 | — volume boundary | B 2 unsat; D 4 saturated (increase 2) | `not_assessable`, `['collection_saturated']`, comparison `null`, no alert | AC7 |
| R54 | — volume | Baseline absent (`None`), D saturated, live-page volume | `not_assessable`, `['baseline_missing', 'collection_saturated']` | AC7 |
| R55 | — controversy | Live-page semantic, `complete_sample` window, model returns 2 concern + 2 counterposition distinct posts | `possible_controversy`, one alert; `collection_saturated` not in limitations | AC8 |
| R56 | — controversy | Same, 1 concern + 2 counterposition | `no_signal`, no alert | AC8 |
| R57 | — controversy | Live-page semantic, `saturated_sample`, 2 concern + 2 counterposition | `possible_controversy`, limitations include `collection_saturated`, one model call | AC8 |
| R58 | — controversy | Live-page semantic, `saturated_sample`, 1 concern + 2 counterposition | status `succeeded`, outcome `not_assessable`, reason `collection_saturated`, no alert, one model call | AC8 |
| R66 | C5.1 | Live-page semantic notification for R57 | message exactly `Provisional automated possible quality-controversy signal in the supplied X sample. No verified controversy or change-over-time claim. Counts are lower bounds; more results remained.`; unsaturated live-page and v1 messages unchanged | AC8 |
| R59 | — controversy | v1 semantic, `complete_sample` live window | status `not_assessable`, reason `collection_incomplete`, zero model calls | AC6, AC8 |
| R60 | — controversy | Live-page semantic, `incomplete` live window | reason `collection_incomplete`, zero model calls | AC8 |
| R61 | — builder parity | Builder window vs `RecentPolling.run_due` window from the same simulated response | `set(acquisition)` equal; `declared_coverage`, `synthetic`, `sampling`, `version`, `route` equal | AC10 |
| R62 | — one page | `run_due` with response `meta.next_token: 'opaque-token'` | exactly 1 HTTP request; window `collection_saturated: true` | AC11 |
| R63 | — regression | Window end `2026-10-28T10:30:00Z` for 60-minute cadence | `invalid_recent_x_window` (unchanged) | AC12 |
| R64 | — regression | Topic edited after activation, `run_due` | `waiting`, `monitoring_poll_reactivation_required` (unchanged) | AC12 |
| R65 | — regression | Pending/uncertain poll response, later `run_due` | no redispatch; liability unchanged | AC12 |

C1 not applicable: S19 adds or changes no text matching or normalization.

## Interfaces touched

- `smi_monitoring.recent`: `read_window`, `read_window_in_transaction` (three new top-level keys); one new public sample-classification function (AC4). `save_collection_in_transaction`, `poll`, `timeline`, `read_topic`, `read_observation` unchanged.
- `smi_monitoring.alerts`: `QuantitativeAlerts(..., method_version=...)`; version-dispatched evaluation in `detect`, `read_assessment`, `read_alert`, `history`, `notifications`.
- `smi_monitoring.semantic`: `SemanticAlerts(..., method_version=...)`; version-dispatched `eligible`/finalization/read; method document for the live-page version.
- `smi_monitoring.polling`: unchanged.
- Test support: one new module with the AC10 builder; new test modules.
- CLI: none. `/api/v1`: none. HTML views: none.
- Tables: none (no DDL, no backfill). Stored JSON shapes unchanged.
- Code lists: limitation `collection_saturated`, `method_version_unsupported`; errors `unsupported_volume_method_version`, `unsupported_controversy_method_version`; comparison key `detection_count_bound` (`exact`, `lower_bound`); the two live-page version strings.
- Docs: `docs/monitoring.md`, `docs/costs.md` (version mention only if changed), the three AGENTS.md files, `implementation-roadmap/decisions/002-x-metric-measurement-time.md`.

## Out of scope

Pagination and the counts endpoint (U3); global cadence configuration; rewriting stored coverage; recomputing existing assessments; enabling live-page versions in `smi_review`, configuration or CLI; ADR 0019/0023 edits; HTML/`/api/v1` rendering of the new fields (S20, S21); engagement (S23) and semantic shift (S24); live provider calls.

## Risk flags

- Migration/DDL: none.
- Auth/secrets/credentials/live provider: none. Simulated HTTP and a dummy bearer string only.
- Public `/api/v1` change: none.
- `tools/check.py`/CI/agent config/protected files: no change to `tools/` or CI. Three module AGENTS.md files change. New files under `tests/` are H1-monitored and need the exact human guard approval before the green record. No existing test file is modified.
- Expected product diff: about 200–300 lines in `src/smi_monitoring`, 400–600 lines of new tests and support, 60–120 lines of docs.
