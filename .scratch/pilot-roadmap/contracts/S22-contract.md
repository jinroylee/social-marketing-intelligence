# S22 contract

Lane: full — public /api/v1 change, retired pages, protected files.

Status: plan with the merged gap decisions, refreshed against `53b63288` (S18, S19, S20, S21, S26 and S30 installed). Each count, line, file, function and route set below agrees with the code at `53b63288`. A statement "at `d51020e7`" that the refresh did not run again says so. The refresh changes are in `implementor/S22-refresh-notes.md`.

base: set by the coordinator at implement time.

Source spec: `implementation-roadmap/specs/22-alert-investigation-promotion.md`, cited as "S22 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S22-A01 to S22-A03). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". The marks S22-Q1, S22-Q2 and S22-G<n> name the binding lines of `reviews/S22-constraints.md`. The marks G1 to G17 name the gaps of `reviews/S22-contract-gaps.md`.

## Objective

A marketer investigates an alert using only existing KB context and selectively promotes useful observations through normal ingestion. S22 delivers KB-only investigation and exact promotion review over the installed context and promotion owners. It uses the S20 window and alert selection kinds of the shared inspector. It retires the English pages that this screen replaces. (S22 §User outcome, §Scope, §UI)

## Definitions used by this contract

- **Owners**: context owner `AlertInvestigations` (`smi_monitoring/context`); promotion owner `MonitoringPromotion` (`smi_monitoring/promotion`); recent owner `RecentMonitoring`; alert owners `QuantitativeAlerts` and `SemanticAlerts`; knowledge query owner `KnowledgeQueries`; ingestion reader `IngestedEvidence`.
- **M2**: four views in the installed monitoring shell. **Window view**: `/monitoring/windows/{id}`. **Alert view**: `/monitoring/alerts/{id}` (volume) and `/monitoring/semantic-alerts/{id}` (controversy). **Investigation view**: `/monitoring/alert-investigations/{id}`. **Promotion view**: `/monitoring/promotions/{id}`.
- **Method**: `volume` or `controversy` on the wire. The context owner stores `quantitative` for `volume` and `semantic` for `controversy`.
- **IR1 to IR4** (reads) and **IC1, IC2** (commands): the routes of AC1 to AC6. **M2 adapter**: new module `smi_review/investigation_reads.py`, class `InvestigationReads`. It registers the routes with `decisions.reply.read` and `decisions.reply.command`.
- **M1 rules**: the installed parser rules, error mapping, unreadable marker `{"state":"unreadable","code":"monitoring_value_unreadable"}`, page limits, cursor form `<microseconds>.<uuid>` and command envelope of S20 (MR7, MC5, MC6).
- **Alert summary**: `{method, alert_id, notification_id, assessment_id, outcome, current_support, usable, recorded_at, topic_key, query, detection_window_id, baseline_window_id}`. `query` is the frozen topic wording of the detection window (volume) or of the window (controversy). `query` is null when `support_permitted` of that window is false for the purpose display. `usable` is true for volume. `baseline_window_id` is null for controversy.
- **Original dependency** of an investigation: the retained alert with its windows, each member of the pinned KB result, and each pinned caption interpretation.
- **Lost support**: a readable permission, retention, withdrawal, expiry, derivation or interpretation state that denies an original dependency. A stored value that cannot be decoded or that does not have the form that its owner writes is **damaged**. Damaged is not lost support.
- **Readable capture**: each stored value of the capture row has the form that the recent owner writes. `native_id` has 1 to 24 digits. `source_reference` is `https://x.com/i/status/<native_id>`. `body` is null after a purge, or has a string `text` and an object `metrics`. `metrics` has only the four installed names, and each value is an integer from 0 to 10^15. `acquisition` is an object with a string `route` and a boolean `synthetic`. `missing_fields` is a list of strings. Each time is null or a time that Python can hold; `imported_at` and `retain_until` are not null. The installed `window_readable` (`recent/documents.py:46`) already refuses a damaged member `captured_at`, `published_at` or `imported_at` (S20 r1). The new predicate adds the other fields of this definition (S22-D2).
- **Damaged window**: a window with a damaged topic configuration, a damaged source policy document or one or more captures that are not readable. One predicate of the recent owner gives this value to IC1, IC2 and IR2. The predicate composes `window_readable(recorded_window(window))` (S22-D2); a damaged window time (`window_start`, `window_end`, `imported_at`), a missing or damaged `coverage.collection_status` or a whole `configuration`, `coverage` or `acquisition` document that cannot be read also makes the window damaged. One damage rule applies to MR8, MR10, IC1 and IC2. A single damaged number inside the `coverage` or the `acquisition` of the window row does not make the window damaged (`recorded_window` drops it).
- **Alert windows**: the detection window and the baseline window of a volume alert, or the one window of a controversy alert.
- **Shown KB member**: a member with `availability` `available` and process, display, retain and current all true. Each other member is a **source-free member**.
- **Canonical ID**: the text of a UUID in lower case with hyphens, equal to `str(uuid.UUID(value))`.
- **Promotable capture**: a member of the shown MR5 page with `state` `available` and a readable `body`.
- **Request ID**: the UUID in the command envelope. The owner request ID is `m2:investigation:<uuid>` for IC1 and `m2:promotion:<uuid>` for IC2.

## Acceptance criteria

### AC1 — Alert and its investigations (IR1) (S22 §Owners, §Data)

`GET /api/v1/monitoring/alerts/{method}/{alert_id}/investigations`. Query keys `cursor` and `limit` (1–50, default 25). Governed.

- `data`: `{alert, investigations, investigation_count, next_cursor}`. `alert` is the alert summary.
- Each row: `{investigation_id, recorded_at, recorded_by, actor_kind, method_version, include_synthetic, explanation_state}`. `explanation_state` is `withheld` when the stored flag is true, else `not_checked`. The list starts no KB read and writes nothing to the context tables.
- Order: `recorded_at` descending, then ID descending. The ID decides between equal times. `investigation_count` counts all rows of this alert.
- `allowed_actions` is `["investigate_alert"]` when `current_support` is `available` and `usable` is true. Else it is empty. The action needs no operator role.
- An alert that lost support gives HTTP 200: `alert.current_support` is not `available`, `allowed_actions` is `[]`, and the rows and the count stay (S22-G13).
- An alert with a damaged window gives HTTP 200 with the unreadable marker in each damaged field that IR1 shows. `allowed_actions` makes no statement about a damaged window; IC1 checks it (S22-G6).
- Since S20 r1, a capture time of a controversy alert window that Python cannot hold gives `usable` false and `current_support` `unavailable` in MR8 and in `SemanticAlerts.read_alert`, with no purge (`tests/test_s20_monitoring_reads.py:388`). IR1 then has `allowed_actions` `[]`. AC4 says how IR2 reads this state.

### AC2 — Investigate with existing knowledge (IC1) (S22 §Scope, §Invariants, S22-A01)

`POST /api/v1/monitoring/alerts/{method}/{alert_id}/investigations`. Payload: exactly `{include_synthetic: boolean}`.

- The check order is: router checks (CSRF token, body length, envelope keys, canonical request ID), path, payload, alert existence, saved request, damaged alert windows, alert support, workspace limit of 5,000.
- The existence check and the saved-request check read no window, capture, policy or KB value. An exact replay thus gives `duplicate` when an alert window is damaged or withdrawn.
- When one or more alert windows are damaged, a new request gives 409 `conflict`, reason `monitoring_state_unreadable`, and writes no row. This applies also when the damaged capture is one of many (S22-G6).
- The saved request belongs to one actor ID, one actor kind, one alert and one `include_synthetic` value. The same request ID with another value gives 409 `alert_investigation_request_conflict`.
- A new request saves one investigation, one KB query result and the exact window and capture IDs in one transaction. The query text is the frozen topic wording with no change. The KB query owner alone interprets it. The query has at most 20 members.
- Receipt `data`: `{status, method, alert_id, investigation_id, include_synthetic}`. `status` is `recorded` for a new row and `duplicate` for an exact replay. A replay makes no KB query and does not read the KB result.
- A command makes zero source, transport and model calls. It writes no campaign, task, topic, activation or window.
- An empty KB result saves the investigation. It is a gap, not an error.
- The advisory lock `alert-context:<workspace>` holds the request check and the write.

### AC3 — Read one investigation (IR2) (S22 §UI, §Owners)

`GET /api/v1/monitoring/alert-investigations/{investigation_id}`. Query key `synthetic` (`true` or `false`, default `false`). Governed.

- `data` keys: `investigation_id, include_synthetic, method_version, recorded_by, actor_kind, recorded_at, alert, recent_dependencies, explanation_state, explanation, gaps, uncertainty, knowledge`.
- `alert` is the alert summary. `recent_dependencies` is a list of `{window_id, observation_ids, observation_count}` in the stored order.
- `explanation_state` is `shown`, `withheld` or `unreadable`. `explanation` is null unless the state is `shown`. It has `{basis, finding, selected_context_members, alert_outcome}`.
- `finding` is the code `existing_support_matches` or `no_matching_support`. `uncertainty` is the code `literal_context_only`. `basis` is the code `bounded_literal_context_juxtaposition`. An owner sentence that the adapter does not know is the unreadable marker.
- `gaps` is `["existing_kb_context_missing"]` for an empty KB selection, else empty. A wording that the KB query reads as insufficient has the same one gap code (S22-G14).
- `knowledge` keys: `result_id, queried_at, producer_id, producer_kind, method_version, purpose, scope {text, limit}, coverage, current_coverage, unknowns, members, member_count, support, support_count, support_truncated, assertions, assertion_count, assertions_truncated, metrics, metric_count, metrics_truncated, claims, claim_count, claims_truncated`.
- `coverage` keys: `publications_scanned, publication_limit, publication_limit_reached, metadata_inspections, candidate_inspections, matched_members, materialized_members, unavailable_members, process_denied_members, superseded_members, duplicate_members, nonmatching_members, index_limited_members, member_limit, result_limit_reached, diagnostics`. `diagnostics` is the stored list of the query owner. `knowledge.unknowns` is the stored list of the query owner, then each code of `diagnostics` that is not in it. `current_coverage` keys: `available_members, unavailable_members, superseded_members`.
- A shown KB member has `{observation_id, publication_id, derivation_id, availability, support_status, freshness {state, reason}, unknowns, unknown_count, source_reference, provider, synthetic, captured_at, source_as_of, ingested_at, mapper_key, policy_version, derived_at}`. `unknowns` holds at most 50 distinct values. `unknown_count` is the count before the cut.
- `support` lists each pinned identity: `{observation_id, kind, id}` with `kind` `assertion`, `metric` or `interpretation`. It includes source-free members.
- Order: `members` has the stored position. `support`, `assertions`, `metrics` and `claims` have the member position, then the kind in the order `assertion`, `metric`, `interpretation`, then the ID ascending. A cut keeps the first rows of this order.
- `assertions`: `{observation_id, assertion_id, subject_kind, native_id, field, state, value}`. `metrics`: `{observation_id, metric_id, definition, value, measured_at}`. `claims`: `{observation_id, claim_id, run_id, method_version, catalog_id, state, reason, predicate, value, span_text, review_status, basis}`. These three lists have rows for shown KB members only. A claim that is not `supported` has null for `predicate`, `value`, `span_text`, `review_status` and `basis`.
- Each text of `value`, `native_id` and `span_text` is cut at 2,000 code points. A cut row has `truncated: true`.
- A record with `include_synthetic` true needs `synthetic=true`. Else the answer is 409 `conflict`, reason `synthetic_evidence_excluded`.

### AC4 — Lost support and source-free history (S22 §Failure)

- `explanation_state` has this order. First: the stored flag is true, or IR2 finds lost support of one or more original dependencies; the state is `withheld`. Second: the support of a dependency cannot be checked because of a damaged value; the state is `unreadable`. Else the state is `shown`.
- For lost support, `explanation` is null and the owner stores the withheld flag, also when another dependency is damaged or `knowledge` is the unreadable marker (S22-G8). The flag stays true after a permission returns.
- A source-free member has only `observation_id, publication_id, derivation_id, availability, support_status, freshness, unknowns, unknown_count`. `freshness` is `{state: "unknown", reason: null}` and `unknowns` is `["context_support_unavailable"]`. It has no row in `assertions`, `metrics` or `claims`.
- A withheld investigation keeps its ID, recorder, time, method version, alert summary, `recent_dependencies`, `result_id` and `support`.
- IR2 tests the alert windows for damage before it takes the alert state as lost support. When an alert window is damaged, `current_support` other than `available` and `usable` false of that alert are not lost support of the alert, because the alert owner gives these values for a damaged capture time (AC1). Lost support of another dependency still gives `withheld` (S22-G8).
- A damaged alert window, and a damaged value that the knowledge owner needs, are the cases of `unreadable`. `explanation` is null. IR2 writes no withheld flag for this state. When the damaged value is repaired, the state is `shown` again.
- When the knowledge owner cannot decode a value that it needs to read the pinned result or to check a member, `knowledge` is the unreadable marker, and the state is `unreadable` when no lost support is found. The other keys stay. A damaged value that is only shown is the marker in its own field and does not change the state.
- A read never searches again and never adds a newer publication.

### AC5 — Promotions of a window (IR3) and one promotion (IR4) (S22 §Data, §Failure)

IR3: `GET /api/v1/monitoring/windows/{window_id}/promotions`. Query keys `cursor` and `limit` (1–50, default 25). Governed.

- `data`: `{window_id, monitoring_operator, promotions, promotion_count, next_cursor}`. Each row: `{promotion_id, recorded_at, recorded_by, status, item_count}`. Order as in AC1.
- `allowed_actions` is `["promote_captures"]` when the server has the monitoring operator role and the current policy permits process, display and retain for the window. Else it is empty.
- `allowed_actions` is the offer of the screen. It is not the check of IC2: the owner needs process and retain, and does not check display (S22-G4). `allowed_actions` makes no statement about a damaged window.

IR4: `GET /api/v1/monitoring/promotions/{promotion_id}`. No query key. It holds no source value and is not governed, as MR9.

- `data`: `{promotion_id, window_id, status, recorded_by, recorded_at, items, item_count}`. Each item: `{monitoring_observation_id, state, run_id, observation_id, publication_id}`. A key that the owner did not write is null.
- `status` is `published`, `partial` or `unavailable`. `state` is `published`, `publication_reused`, `publication_unavailable`, `source_unavailable`, `quarantined` or `not_in_window`.
- The items keep the selection order. The values are the original result. They make no statement about current support.
- A promotion whose every item failed has `status` `unavailable` and shows as each other promotion (S22-G3).

### AC6 — Promote exact captures (IC2) (S22 §Scope, §Invariants, S22-A02)

`POST /api/v1/monitoring/windows/{window_id}/promotions`. Payload: exactly `{observation_ids: [1 to 20 different canonical UUIDs]}`.

- The check order is: router checks, path, payload, operator role, window existence, saved request, damaged window, workspace limit of 5,000, then each capture in the given order.
- The existence check and the saved-request check read no window document, capture, policy or stored `items` value. An exact replay thus gives `duplicate` when the window or a capture is damaged or withdrawn.
- IC2 publishes a capture when the current policy permits process and retain, also when display is denied. Each reader of the copy checks display (S22-G4).
- A selection whose every item fails saves its row with outcome `unavailable`. The receipt `status` is `recorded`. The row counts toward the limit of 5,000, and an exact replay gives `duplicate` (S22-G3).
- The saved request belongs to one actor ID, one actor kind, one window and one ordered list of IDs. The same request ID with another value gives 409 `promotion_request_conflict`.
- Receipt `data`: `{status, window_id, promotion_id, outcome}`. `status` is `recorded` or `duplicate`. `outcome` is the stored status of the promotion.
- The published copy keeps the source reference, capture time, publication time, measurement time, import time, `synthetic` value, policy and the earlier of the retention end and the policy end. `source_as_of` stays null. The copy records author account, creator and product association as unavailable fields.
- A command makes zero source and model calls. It writes no campaign, creator account or product association.
- When the window is damaged, a new request gives 409 `conflict`, reason `monitoring_state_unreadable`, also when the damaged capture is not selected (S22-G6). A damaged stored value of the publication of a selected capture that was promoted before gives the same answer. The full command writes no row.
- The knowledge frontier lock and the recent workspace lock hold the request check and the write.

### AC7 — Inherited denial in independent readers (S22-A02, S22 §Failure)

After a native withdrawal, a revoked policy, a retention end or a policy end of the original, each reader below denies the promoted copy. No call of the promotion owner comes before the read.

- Publication read: the member is `unavailable` and has no assertion.
- A new KB search: no member for the copy. A saved KB result: the member is `unavailable`.
- Graph read of a search that holds the copy: no node or edge has a value from the copy.
- Campaign read: a comparison over current knowledge whose pinned result holds the copy has no candidate that names the copy, and the pinned member has no display permission.
- After a permission returns, a purged copy stays unavailable. A new promotion of the same capture gives `publication_unavailable` with the original publication ID.

### AC8 — Requests, reasons, bounds and damaged values (AT §Shared contract)

- A request ID that is not a canonical ID gives 400 `invalid_request` with reason null, before an owner call. An unknown query key, a repeated query key, a `limit` out of range and a `synthetic` value other than `true` or `false` give 400 `invalid_request`. A cursor out of its form gives reason `invalid_monitoring_cursor`.
- A malformed ID in the path gives 404 with the not-found reason of the record. A method other than `volume` and `controversy` gives 404 `monitoring_alert_not_found`.
- A wrong payload shape or type gives 400 `invalid_monitoring_request`. A selection of 0 or more than 20, a repeated ID or a non-canonical ID gives 400 `invalid_promotion_selection`.
- `M2_REASONS` is the closed list of 17 reasons, in this order:
  - 404 `not_found`: `monitoring_alert_not_found`, `monitoring_semantic_alert_not_found`, `alert_investigation_not_found`, `monitoring_window_not_found`, `monitoring_promotion_not_found`.
  - 409 `conflict`: `alert_investigation_request_conflict`, `alert_context_support_unavailable`, `alert_investigation_limit`, `retrieval_support_changed`, `synthetic_evidence_excluded`, `promotion_request_conflict`, `monitoring_promotion_limit`.
  - 409 `conflict` with operator reconciliation: `monitoring_state_unreadable`.
  - 400 `invalid_request`: `invalid_monitoring_request`, `invalid_monitoring_cursor`, `invalid_promotion_selection`.
  - 503 `configuration_required`: `monitoring_operator_required`.
- Another owner code ending in `not_found` gives 404 with reason null. Another code starting with `invalid_` gives 400 with reason null. A database failure of a read gives 503 with reason null. A database failure of a command gives 503 with retry kind `unknown-external-response`.
- Each reply has at most 1,048,576 bytes. IR2 can cut `support`, `assertions`, `metrics` and `claims`. Each cut list keeps its full count and a true truncated flag.
- A damaged stored value never gives 500 or 503. The field shows the unreadable marker, and the other fields stay.
- Each read accepts every `next_cursor` that it gave.

### AC9 — One envelope for each governed read (S22 §UI, AT §Shared contract)

| Read | Owners in the envelope | Expiries | Withheld metadata |
|---|---|---|---|
| IR1 | `recent_x` | those of the alert windows | `{kind: "monitoring_alert_investigations", method, alert_id}` |
| IR2, state `shown` | `recent_x`; `ingestion` with one or more shown KB members; `knowledge` with one or more supported claims | the alert windows, each shown KB member, each supported claim | `{kind: "alert_investigation", investigation_id}` |
| IR2, state `withheld` or `unreadable` | as above, for the values that stay | as above, for the values that stay | the same |
| IR3 | `recent_x` | those of the window | `{kind: "monitoring_window_promotions", window_id}` |
| IR4 | none | none | not applicable |

- `display_valid_until` is not later than the earliest expiry of the table and not later than the oldest owner check time plus the installed maximum age. `checked_at` is the oldest owner check time.

The fields that use the lease of each owner:

| Read | `recent_x` | `ingestion` | `knowledge` |
|---|---|---|---|
| IR1 | `alert.query`, `alert.current_support`, `alert.usable`, `allowed_actions` | none | none |
| IR2 | `alert.query`, `alert.current_support`, `alert.usable`, `explanation_state`, `explanation` | each key of a shown KB member that a source-free member does not have; `assertions`; `metrics`; `current_coverage` | `claims` |
| IR3 | `allowed_actions` | none | none |

- Each other field is source-free. It holds IDs, codes, times, counts, the recorder or the topic key.
- When the lease of IR1 or IR3 ends in the open view, the fields of the table leave the document and the controls that need them are not offered. The saved rows and the count stay (S22-G13).
- When the lease of IR2 ends in the open view, all IR2 values leave the document and the investigation ID stays.
- All owners of one envelope use one database transaction. The request time is the owner transaction time.
- The lock order is: knowledge frontier, recent workspace, investigation or promotion, query and source.

### AC10 — Views and selection kinds (S22 §UI, §Scope)

- **Window view**: one MR5 page with a checkbox for each promotable capture and the state text for each other capture, the list "Selected captures" with each selected ID, the promote control, and one IR3 page.
- **Alert view**: IR1, the MR8 assessment of `assessment_id`, the investigate control and one IR1 page of saved investigations.
- **Investigation view**: IR2, and the MR8 assessment of `alert.assessment_id` in its own section. The sections "Original alert", "Existing knowledge" and "Derived explanation" are separate.
- **Promotion view**: IR4.
- The inspector kind `monitoring_window` has a link "Select captures for promotion" to the window view. The kind `monitoring_alert` has a link "Investigate with existing knowledge" to the alert view. Both links open in the shell with no page load. The S20 parameters `?window=` and `?assessment=` work on the four addresses.
- The investigation view reads `include_synthetic=yes` from its address and sends `synthetic=true`. Only one parameter with the exact value `yes` has this effect. Each other form is the same as no parameter. The other three views ignore the parameter. A link to a record with `include_synthetic` true has this parameter. On `synthetic_evidence_excluded` the view shows the reason and a link with the parameter.
- An accepted or duplicate IC1 receipt opens the investigation view. An accepted or duplicate IC2 receipt opens the promotion view. Each adds one history entry. A receipt that opens a view makes no second read of the key of that view: the first read of the opened key is the read of the receipt. This is the same rule as R13 of M1, which `monitoring.mjs` keeps in `receiptRead` and `openedSeq`; each effect handler of `monitoring.mjs` gets `(effect, effects)`.
- Each read uses the shared freshness utility with one key for each record and page. The window view and the inspector use the same MR5 key, and the alert view and the inspector use the same MR8 key.
- While a command is uncertain, the view shows its pending body beside `resend`: the count and the list of the capture IDs, or the value of `include_synthetic`. This applies also after leave and return, when the selection and the synthetic choice are empty (S22-G15).
- When a read is withheld, its values leave the document and the state text shows with the record ID. When a lease ends, the values that AC9 names leave the document.
- No reference in screen memory holds a withheld value. The screen object of `investigation.mjs` has one property `state`. It holds each value that the screen keeps between two events: the reducer state, the applied answers and the label functions. The probe is a test function that visits each own property of `state` recursively, calls each label function in EN and KO, and reads the text and the attributes of the document. It must find no withheld string.

### AC11 — Command and selection reducer (S22 §Owners, §UI)

`reduceInvestigation(state, event)` in `investigation-form.mjs` is pure and gives `{state, effects}`. A **target** is one window ID or one method and alert ID. Each target has its own state in screen memory.

| Fact | Start | End |
|---|---|---|
| F1 open target | the view opens | another view opens; the screen closes |
| F2 selected ID (window) | `select` of a promotable capture | `unselect`; `clear`; an applied MR5 page of the window has the ID and shows it as not promotable; an accepted or duplicate answer to a body that holds the ID; F1 ends |
| F3 synthetic choice (alert) | `setSynthetic` true | `setSynthetic` false; an accepted or duplicate answer; F1 ends |
| F4 open command | `promote` or `investigate`; `resend` | accepted, duplicate, refused or uncertain answer with the same request ID |
| F5 uncertain command with its body | an uncertain answer to F4 | `resend` (F4 starts again); `discardUncertain` |
| F6 refusal | a refused answer | a command starts; `select`; `unselect`; `clear`; `setSynthetic`; F1 ends |
| F7 permitted action | an applied IR1 or IR3 answer that allows it | a newer applied answer that does not allow it; the read is withheld; its lease ends; F1 ends |
| F8 shown captures (window) | an applied MR5 page | the page is withheld; its lease ends; another page opens; F1 ends |
| F9 removed notice | F2 ends for an ID because an applied page shows it as not promotable | a command starts; `select`; `clear`; F1 ends |

- The table has 34 fact ends: F1 2 (another view, close), F2 5, F3 3, F4 4, F5 2, F6 6, F7 4, F8 4, F9 4. "A command starts" is `promote`, `investigate` or `resend`.
- R1: a read answer applies only when it belongs to the open target and has the highest read number of its key.
- R2: the selection has at most 20 IDs, each one time, in selection order. It stays when another member page opens. An applied page that does not have a selected ID changes nothing for that ID. The server decides the state of such an ID, and the accepted answer ends F2 for each ID of the body.
- R3: `promote` sends the selected IDs in selection order. `investigate` sends F3. Each new command gets a new request ID.
- R4: while F4 or F5 is true for a target, no new command of that target starts.
- R5: `resend` sends the same request ID and the same body.
- R6: F4 and F5 stay with their body when F1 ends. The view shows them and the pending body when the target opens again.
- R7: an answer to a command of a target that is not open changes only that target. It opens no view and announces the result with the target ID.
- R8: each answer gives one result. A second answer with the same request ID changes nothing.
- R9: a language change changes no fact and sends nothing.
- R10: a withheld or expired read changes no F2 ID. It removes the controls that need F7 or F8: `select`, `promote`, `setSynthetic` and `investigate`. `unselect`, `clear`, `resend` and `discardUncertain` do not need F7 or F8.
- R11: `discardUncertain` sends nothing and removes no F2 ID.
- R12: no state holds a source value. The state holds IDs, codes, flags and numbers only.

The first row of this table that matches the state of the target applies. The rows after it do not apply.

| Reached state of the target | Controls offered |
|---|---|
| F4 | none |
| F5, with F7 and F8 true or false | `resend`, `discardUncertain` |
| Window; F7 and F8; no selected ID | `select` |
| Window; F7 and F8; 1 to 19 selected IDs | `select`, `unselect`, `clear`, `promote` |
| Window; F7 and F8; 20 selected IDs | `unselect`, `clear`, `promote` |
| Window; F7 false or F8 false; one or more selected IDs | `unselect`, `clear` |
| Window; F7 false or F8 false; no selected ID | none |
| Alert; F7 | `setSynthetic`, `investigate` |
| Alert; F7 false | none |

The reducer ignores an event of a control that the table does not offer.

### AC12 — Model checker (S22 §UI)

`tests/client/investigation-form-check.mjs` explores the reducer with two windows, two alerts, three captures, two member pages and two languages. The events include late reads, lost answers, answers in both orders, policy withdrawal, lease end, language change, open, leave and return.

- One positive oracle for each rule R1 to R12 and for the offer table. Each oracle comes from the text of AC11. An exemption names its rule ID.
- One no-stuck oracle: from each reached state, a path ends F4 and F5.
- One never-returns oracle: an ID that F2 lost by an applied page returns only by `select`. One stays oracle: a selected ID that no applied page has since its `select` stays in F2 until one of the other four ends of F2.
- 55 mutations: one for each of the 12 rules, the 34 fact ends and the 9 offer rows. The checker exports the list with the name of the rule, end or row. A test asserts the three counts and that each mutation fails the checker.
- The report gives states, transitions, depth, `exhausted` and seconds. The default profile has `exhausted` true to depth 8 or more with at most 3,000,000 transitions. The seconds are information only.

### AC13 — Text in English and Korean (S22 §UI, S22-A03)

- One display schema in `investigation-display.mjs` declares each field of IR1 to IR4 and of the two receipts. The shared engine `createDisplay` shows each leaf.
- Each value that a producer can write has an EN text and a KO text: the codes of AC3 to AC6, the 17 reasons, freshness states and reasons, support states, claim states and reasons, result unknowns, the query diagnostic `insufficient_single_character_cjk` and member unknowns.
- Null, damaged, wrong type and unknown code each have a text. An unknown code shows in `data-value` and never as the visible text.
- Source text and marketer input show unchanged. Times show with the installed UTC form.
- The S04 catalog completeness check passes. The catalogs have no S22 key that no view uses.

### AC14 — Focus and keyboard (S22 §UI)

| Focus place | Key | Result |
|---|---|---|
| capture checkbox | Space | selects or removes the capture; focus stays |
| Remove button in "Selected captures" | Enter, Space | removes the ID; focus goes to the Remove button of the next ID, else of the ID before, else to the heading of the list |
| Clear | Enter, Space | removes all IDs; focus goes to the heading of the list |
| Promote, Investigate | Enter, Space | sends one command; focus stays until the new view opens, then goes to its heading |
| synthetic checkbox | Space | changes F3; focus stays |
| Resend | Enter, Space | sends the same command; focus stays |
| Discard | Enter, Space | ends F5; focus goes to the heading of the form |
| page buttons | Enter, Space | opens the page; focus goes to the heading of the list |
| links in rows, view links, inspector links | Enter | opens the address; focus goes to the heading of the view |

- S22 adds no key handler. A button that loses its offer while it has the focus keeps the focus and has `aria-disabled="true"`.
- A read that rebuilds a panel keeps the focus on the control with the same `data-key`. Each control has one key in its view: `select-<observation_id>`, `remove-<observation_id>`, `clear`, `promote`, `synthetic`, `investigate`, `resend`, `discard`, `investigation-<investigation_id>`, `promotion-<promotion_id>`, `item-<monitoring_observation_id>`, `publication-<publication_id>`, `dependency-<window_id>`, `capture-<observation_id>`, `first-<list>` and `next-<list>`. `<list>` is `members`, `investigations` or `promotions`.
- When no control has the key after the rebuild, the focus goes to the heading of the panel.
- One polite live region gives each command result one time. A read announces nothing.

### AC15 — Retired pages and parity (S22 §UI, S22-A03; S22-Q1)

- S22 retires all five English pages: the window page, the two alert pages, the saved investigation page and the promotion result page. Each of the five old addresses stays and opens the matching view of M2.
- The five GET addresses of M2 serve the monitoring shell. The server renders no source value on them.
- The three form routes `POST /monitoring/windows/{id}/promote`, `POST /monitoring/alerts/{id}/investigations` and `POST /monitoring/semantic-alerts/{id}/investigations` give 404 after the shared request checks. A missing, wrong or repeated CSRF token and a repeated `request_id` give 422 `invalid_form` before the 404. They write no row.
- `GET` on the three form routes gives 404. `POST` with a valid token on the five addresses gives 404. `HEAD`, `PUT` and `DELETE` on each address give 501, as on each other address of the server. None of them writes a row.
- The modules `context_views.py`, `recent_views.py`, `alert_views.py` and `semantic_views.py` are removed. No other module imports them.
- The `/inbox` links to both alert addresses stay and open the alert view.
- `/investigations`, `/investigations/{id}`, `/insights/{id}`, `/knowledge/results/{id}` and `/knowledge/publications/{id}` stay.
- The parity tests are in the history before the pages are removed. The check is `git merge-base --is-ancestor <commit that adds the parity tests> <commit that removes context_views.py>`, and the two commits are different. The implementation report has the two SHAs and the result of the parity tests at the first one.
- The parity map below is mandatory. A test extracts each text node, link, field, control and empty state of each legacy fixture and maps it to one P row. An item with no P row fails the test.

### AC16 — Documents (S22 §Data)

`docs/local-review.md`, `docs/monitoring.md`, `docs/knowledge.md` (the sentence about promotion), `docs/implementation-spec.md` (row T27), `docs/architecture.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/roadmap.md`, `docs/client-review-checklist.md`, `implementation-roadmap/traceability.md` and the four `AGENTS.md` files of Interfaces touched describe M2. The table "Monitoring pages that stay in English" lists only `/investigations`, `/investigations/{id}` and `/insights/{id}`. ADR 0021 and ADR 0022 stay unchanged.

- Each file of the list names M2 or one of its routes, or links to the section of `docs/monitoring.md` or `docs/local-review.md` that does so. The four `AGENTS.md` files name the new functions and the damaged-window rule of their module.
- These active lines describe a kept page and S22 rewrites them: `docs/local-review.md:771` ("On a kept window page and on each window that a kept alert page shows, **Assess volume** opens the topic view") and `docs/user-guide.md:880` ("The M1 screen and the kept window page label the publication, capture, measurement, import and deadline times separately"). The phrases that `tests/test_s20_docs.py::test_user_guide_states_m1_pages_not_retired_pages` pins stay.
- `docs/development.md` has no sentence about the five pages, investigation or promotion at `53b63288`. It stays unchanged, unless a new code list needs an entry in its table of code lists.

### AC17 — Human checklist and installed behavior (S22 §UI)

- `docs/client-review-checklist.md` has the section "S22 investigation and promotion (M2)" with the state "not run". It is for S25 or S35. It is not a build gate. Each step names one existing node test.
- `investigate`, `read` and `promote` keep their arguments, results, codes and order for each installed caller when no stored value is damaged. The three differences for damaged values are in Risk flags.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C1.1 | Topic query `Aster는`, then `Asterの新作`; KB caption `신작 Aster는 좋다`; IC1 for each alert, then IR2 | `knowledge.scope.text` equals each stored query; the members equal those of `KnowledgeQueries.search` with the same text | AC2, AC3 |
| E02 | C1.2 | Topic query `aster`; KB captions `asterisk` and `aster` | the members equal those of the installed query owner; S22 adds no match rule | AC2 |
| E03 | C1.3, C1.4 | KB caption `Café` in NFD and `ＡＳＴＥＲ`; IR2 | each `value` has the stored code points | AC3, AC13 |
| E04 | C1.7 | KB caption with only `🙂` in a shown member | `value` is `🙂` | AC3 |
| E05 | C2.1, C2.3 | One alert with 3 investigations, a second alert with 2; IR1 of the first | 3 rows, `investigation_count` 3; no row of the second alert | AC1 |
| E06 | C2.2 | 60 promotions of window A and 5 newer ones of window B; IR3 of A with `limit=50` | 50 rows of A, `promotion_count` 60, `next_cursor` set; the next page has 10 rows and `next_cursor` null | AC5 |
| E07 | C2.4 | IC2 with 20 IDs, then 21 IDs | 20: receipt with `item_count` 20 in IR4; 21: 400 `invalid_promotion_selection`, no row | AC6, AC8 |
| E08 | C2.4 | 25 matching KB members; IC1, IR2 | `member_count` 20, `coverage.result_limit_reached` true | AC2, AC3 |
| E09 | C2.8 | 5,000 stored investigations; new IC1; then the exact replay of a saved IC1 | 409 `alert_investigation_limit`, no row; the replay gives `duplicate` | AC2 |
| E10 | C2.8 | 5,000 stored promotions; new IC2; then the exact replay of a saved IC2 | 409 `monitoring_promotion_limit`, no row; the replay gives `duplicate` | AC6 |
| E11 | C2.9 | An alert of a live-page volume version (saturated detection window); IC1, IR2 | receipt `recorded`; `alert.outcome` equals the stored outcome; MR8 shows "at least" | AC2, AC10 |
| E12 | C2.9 | An alert of the version 1 method and one of the live-page method, each investigated through the same server | both give `recorded`; each reads by its stored version | AC2, AC17 |
| E13 | C2.9 | A promoted capture is a KB member of a later investigation of the same alert | the member shows `provider` and `synthetic` of the copy; a withdrawal of the capture makes the state `withheld` | AC3, AC4 |
| E14 | C2.10 | IR2 with 20 members, 400 assertions, 400 metrics and 400 claims, each text 2,000 × U+0001 | HTTP 200, at most 1,048,576 bytes; each cut list has its full count and a true truncated flag | AC3, AC8 |
| E15 | C2.10 | One member with 300 assertions that are not observed, each with a different field | `unknowns` 50 values, `unknown_count` the count of distinct values before the cut | AC3 |
| E16 | C2.10 | IR3 with 50 rows, each `recorded_by` 200 × U+0001 | HTTP 200, at most 1,048,576 bytes | AC8 |
| E17 | C2.11 | Each `next_cursor` of IR1 and IR3, also when the cursor row has a damaged `recent_dependencies` or `items` | the next page with HTTP 200 | AC8 |
| E18 | C2.11 | IR1 and IR3 `cursor` `abc`, `""`, `1.2` and a position of 30 digits | 400 `invalid_monitoring_cursor`; no owner call | AC8 |
| E19 | C3.1, C3.3 | IC2 body with nesting depth 10,000; IC2 body with an integer of 5,000 digits | 400 `invalid_request`; no row | AC8 |
| E20 | C3.5 | IC1 payload `{}`, `{"include_synthetic":1}`, `{"include_synthetic":false,"query":"x"}`, `[]`, null; an envelope with `expected_head` or `target` | each 400 `invalid_monitoring_request`; no row | AC2, AC8 |
| E21 | C3.5 | IC2 payload with an added key, one for each of `actor_id`, `source_policy`, `route`, `clock`, `campaign_id` | each 400 `invalid_monitoring_request`; no row | AC6, AC8 |
| E22 | C3.5 | IC2 `observation_ids`: `[]`, a string, `[1]`, a repeated ID, an uppercase UUID | string: 400 `invalid_monitoring_request`; each other: 400 `invalid_promotion_selection`; no row | AC8 |
| E23 | C3.5 | IR2 `synthetic=yes`, `synthetic=`, `synthetic=true&synthetic=true`, `include_synthetic=yes` | each 400 `invalid_request`, reason null | AC8 |
| E24 | C3.4 | IR1, IR2, IR3, IR4 with the IDs `x`, an uppercase UUID and `..%2f..` | 404 with the reason of each record; no owner call | AC8 |
| E25 | C3.7 | `recent_dependencies` set to `null`, `[]`, `{"a":1}`, an integer of 5,000 digits, `1e400`, nesting depth 10,000; IR2 | HTTP 200; `recent_dependencies` is `[]` for `[]` and the unreadable marker for each other value; `explanation_state` stays `shown`; the stored flag does not change | AC4, AC8 |
| E26 | C3.7 | `knowledge_query_results.query_scope`, `coverage` and `unknowns`, each set to the values of E25; IR2 | HTTP 200. For the integer of 5,000 digits and the nesting depth: `knowledge` is the marker and the state is `unreadable`. For each other wrong form: only that field is the marker and the state is `shown`. The stored flag does not change | AC4, AC8 |
| E27 | C3.7 | Stored policy, observation coverage and assertion value of one KB member, each set to the values of E25; IR2 | HTTP 200. Policy, integer of 5,000 digits and nesting depth: `knowledge` is the marker and the state is `unreadable`. Other wrong forms of coverage and value: only that value is the marker and the state is `shown`. The stored flag does not change | AC4, AC8 |
| E28 | C3.7 | `monitoring_promotions.items` set to the values of E25, then an item with a state `other` and an item without `state`; IR3, IR4 | HTTP 200; `item_count` or `items` is the unreadable marker; an unknown state shows the unknown text | AC5, AC8, AC13 |
| E29 | C3.7 | Alert window with a damaged `configuration`; IR1, IC1 | IR1: HTTP 200, `alert.query` the unreadable marker; IC1: 409 `monitoring_state_unreadable`, no row and no KB result row | AC1, AC2 |
| E30 | C3.7 | Selected capture with a damaged `body` or `acquisition`, or a window with a damaged source policy; IC2 with this ID and one good ID | 409 `monitoring_state_unreadable`; no row in the promotion, ingestion or knowledge tables | AC6 |
| E31 | C3.7 | The damaged value of E27 is repaired; IR2 | `explanation_state` `shown` with the original values | AC4 |
| E32 | C3.7 | A stored flag that is true together with the damage of E26 | `explanation_state` `withheld` | AC4 |
| E33 | C3.11 | `recorded_at` `infinity` in one IR1 row and one IR3 row | HTTP 200; the time is the unreadable marker; the page and its cursor work | AC8 |
| E34 | C3.12 | IC1 and IC2 with U+0000 and a lone surrogate in the request ID | 400 `invalid_request` from the router; no row | AC8 |
| E35 | C4.1 | `docs/local-review.md`: route tables, retired routes, the sections of alert investigations and promotion | the tables have IR1–IR4, IC1, IC2 and the five addresses; the three form routes are in a retired table only | AC16 |
| E36 | C4.2, C4.6 | `git grep` for the counts that S22 changes or quotes: 17 reasons, 20 members, 20 captures, 5,000 records, 98 tables | each document shows the same value as the code; 98 stays | AC16 |
| E37 | C4.4 | `git grep` in `docs` and `implementation-roadmap` for "stay in English", "kept alert page", "kept window page", "until S22" | no active sentence says that these pages exist (the lines of AC16 included); planning text of S20 and S22 stays | AC16 |
| E38 | C4.5 | Each command and code step of `docs/user-guide.md` section 18, run one time as written | the stated outcome; `git status` stays clean | AC16 |
| E39 | C4.5 | Each step of the checklist "S22 investigation and promotion (M2)" | one existing node test proves the expected outcome of the step | AC17 |
| E40 | C4.8 | The changed sections: each sentence with "every", "all", "never" or "permanent" about a dependency, retry or copy | the sentence has its bound; "permanently withheld" names a read that found lost support | AC16 |
| E41 | C5.1 | Each code of `M2_REASONS` | one emitter, one HTTP status of AC8, one EN text and one KO text | AC8, AC13 |
| E42 | C5.1 | Owner code `knowledge_query_result_not_found` during IR2 | 404 `not_found`, reason null; the view shows the generic not-found text | AC8 |
| E43 | C5.2 | A reason, item state, finding and freshness state that no map has | the unknown text; the code only in `data-value` | AC13 |
| E44 | C5.4 | Each item state of the promotion owner, made by the real owner: `published`, `publication_reused`, `publication_unavailable`, `source_unavailable`, `quarantined`, `not_in_window` | IR4 gives the same code; the view shows its text | AC5, AC13 |
| E45 | C5.5 | A capture that MR5 shows as `available` and one that it shows as `permission_denied`; IC2 with both | item states `published` and `source_unavailable`; the client uses the MR5 state and has no second permission rule | AC6, AC11 |
| E46 | C5.6 | Each leaf of IR1–IR4 as null, wrong type, unreadable marker and unknown code, in EN and KO | each gives one catalog text; no exception | AC13 |
| E47 | C5.6 | Each member unknown of the installed mappers: `<field>:<state>`, a declared unavailable field, `source_as_of_unknown`, `caption_interpretations_not_published` | EN and KO text for each; another field name shows the "another source field" text | AC13 |
| E48 | C6.1 | `AlertInvestigations.investigate` and `read`, `MonitoringPromotion.promote` and `read` for each installed caller and test | unchanged results, codes and order | AC17 |
| E49 | C6.2 | IR1, IR3 and IR4 on a workspace with lost support of one saved investigation | no row changes in the context, promotion and knowledge tables | AC1, AC5 |
| E50 | C6.2 | IR2 of an investigation with all support, two times | no row changes | AC3 |
| E51 | C6.3 | Each refusal of IC1 and IC2 in E07, E09, E10, E20–E22, E29, E30, E126, E127, E130–E135 | the digest of the monitoring, ingestion, knowledge and campaign tables is unchanged | AC2, AC6 |
| E52 | C6.4 | IC1 fails after the KB result is saved and before commit; then the exact resend | 503 with retry kind `unknown-external-response` and no row; the resend gives `recorded` | AC2 |
| E53 | C6.4 | IC2 fails after the second of three publications; then the exact resend | 503 as E52 and no row; the resend gives `recorded` with 3 `published` items | AC6 |
| E54 | C6.5 | A promotion and an investigation that the English forms saved with the request ID `browser-context` | IR1, IR2, IR3 and IR4 show them; IC1 with any UUID never matches their request ID | AC1, AC5 |
| E55 | C6.6 | IR2 in the states `shown`, `withheld`, `unreadable` and with an empty KB result | each answer has all keys of AC3; empty lists have count 0 and a false truncated flag | AC3, AC4 |
| E56 | C6.7 | IR2 `alert.current_support` and the recent-support input of `explanation_state` in one body, during a policy change | both come from one transaction and agree | AC3, AC9 |
| E57 | C6.8 | Process clock 10 ms and 1 s behind the database clock, and 1 s ahead; IR1, IR2, IR3 | governed with data | AC9 |
| E58 | C6.9 | IC1: the same request ID with the other `include_synthetic`, with another alert, and with lost support at that time | each 409 `alert_investigation_request_conflict`; no row | AC2 |
| E59 | C6.9 | IC1: exact replay after the alert lost support, and exact replay after a newer matching publication | `duplicate` with the original `investigation_id`; the pinned members do not change | AC2, AC4 |
| E60 | C6.9 | IC2: the same request ID with another order of the IDs, with one ID less, and with another window | each 409 `promotion_request_conflict`; no row | AC6 |
| E61 | C6.9 | IC2: exact replay after the original is withdrawn | `duplicate`; `outcome` and IR4 items equal the first result | AC6 |
| E62 | C6.9 | IC2 without the operator role: a new request, an exact replay, an unknown window | each 503 `configuration_required`, reason `monitoring_operator_required`; no row | AC6 |
| E63 | C6.9 | IC2 with a wrong payload and no operator role; IC1 with a wrong payload and an unknown alert | 400 for each: the payload check comes first | AC2, AC6 |
| E64 | C6.10 | Two concurrent IC1 calls with one request ID; both start before the first commit | one row; answers `recorded` and `duplicate` with one ID | AC2 |
| E65 | C6.10 | Two concurrent IC2 calls with one request ID; then two with different request IDs and the same capture | one row with `recorded` and `duplicate`; then two rows, one publication and one `publication_reused` | AC6 |
| E66 | C6.10 | Concurrent IR2 and IC2 of the same window, and concurrent IC1 and IC2, 20 times each | all complete; no deadlock | AC9 |
| E67 | C6.10 | 4,999 stored investigations; two concurrent IC1 calls with different request IDs | one `recorded` and one 409 `alert_investigation_limit` | AC2 |
| E125 | C6.10 | A KB source is withdrawn between the selection and the save of the KB result of IC1 | 409 `retrieval_support_changed`, no row; the same request ID can then give `recorded` | AC2, AC8 |
| E68 | C6.12 | Open investigation view, state `shown`; the owner withdraws one KB source; the timer fires | the values of the member and the explanation leave the document; the withheld text and the IDs show; no page load | AC4, AC10 |
| E69 | C6.12 | Open window view with 2 selected captures; one is withdrawn; the focus event fires | its text leaves the document; its ID leaves the selection; F9 shows; the other ID stays | AC10, AC11 |
| E70 | C6.12 | Open alert view; the alert loses support; the timer fires | the investigate control is not offered; the support text shows; saved rows stay | AC1, AC10 |
| E71 | C6.12 | Open promotion view; the original is withdrawn; the timer fires | unchanged original result; the note about current support shows | AC5, AC10 |
| E72 | C6.12 | A second tab saves an investigation of the open alert; the timer fires | the new row shows | AC10 |
| E73 | C6.12 | IR2 returns first with an expiry in 60 s, then MR8 with an expiry in 10 s | after 10 s only the values of MR8 leave; after 60 s those of IR2 leave | AC9, AC10 |
| E74 | C6.12 | First page, next page, retry and explicit reload of IR1, IR2, IR3 and MR5, each with the statuses ok, empty, withheld, not found, configuration and failed | each status shows its state text; a failed reload does not make the lease longer | AC9, AC10 |
| E75 | C6.12 | Withheld IR2; then a language change, a rebuild and a focus event | the probe of AC10 finds no withheld string in `state`, in the label functions or in the document | AC10 |
| E76 | C6.13 | An MR5 page that started before a capture was removed answers after the page that removed it | the older answer changes nothing; the ID stays removed | AC11 (R1) |
| E77 | C6.13 | 20 selected IDs over two member pages; a 21st `select` | ignored; 20 IDs in selection order; the text states the limit | AC11 (R2) |
| E78 | C6.13 | Select A, then B, then unselect A, then select A; `promote` | the body is `[B, A]` | AC11 (R3) |
| E79 | C6.13 | `promote` two times before the answer | one command | AC11 (R4) |
| E80 | C6.13 | A lost answer; then `resend`; the server saved the first one | the same request ID and body; `duplicate`; the promotion view opens one time | AC11 (R5) |
| E81 | C6.13 | A lost answer; leave the window view; return | `resend` and `discardUncertain` show; the pending body shows as in E150; the selection is empty | AC11 (R6) |
| E82 | C6.13 | `promote` in window A; open window B; the answer of A comes | no view opens; the live region gives the result with the ID of A; the selection of B stays | AC11 (R7) |
| E83 | C6.13 | An accepted answer and then a late uncertain result for one request ID, and the opposite order after `resend` | one result; F5 does not start again after the accepted answer | AC11 (R8) |
| E84 | C6.13 | A language change while F4 is true, while F5 is true and with 3 selected IDs | all facts stay; no command and no extra read | AC11 (R9) |
| E85 | C6.13 | The MR5 lease ends with 3 selected IDs; then the next read shows all three | the IDs stay; `promote` is not offered between; it is offered again after the read | AC11 (R10) |
| E86 | C6.13 | `discardUncertain` with 2 selected IDs, then `promote` | a new request ID; the same IDs | AC11 (R11) |
| E87 | C6.13 | A dump of the reducer state in each reached state of the checker | IDs, codes, flags and numbers only | AC11 (R12) |
| E88 | C6.13 | An uncertain IC1; the alert loses support; `resend` | the saved request gives `duplicate`; an unsaved request gives 409 `alert_context_support_unavailable` and F6 | AC11 |
| E89 | C6.13 | Each row of the offer table in the screen with real elements | exactly the listed controls are enabled | AC11 |
| E90 | C6.13 | The checker with its default profile, and each of the 55 mutations | no violation in the default profile; `exhausted` true; depth 8 or more; at most 3,000,000 transitions; each mutation gives one or more violations; the counts are 12 rules, 34 ends and 9 offer rows | AC12 |
| E91 | C6.11 | Each P row of the parity map; each text node, link, field and control of each legacy fixture | the fact, link, control or text of the row shows in M2, or the row has a decision; no legacy item is without a P row | AC15 |
| E92 | C8.1 | `tests/fixtures/s22/m2.json`: recorded real answers of IR1–IR4, IC1, IC2, MR5 and MR8 | the client stubs use these bodies; a test compares the key sets and list shapes with the live routes | AC10, AC12 |
| E93 | C8.1 | Each legacy page of the parity map | made by the server at the S22 base commit (the base line above) before the pages are removed; the file names that commit | AC15 |
| E94 | C8.2, C8.3 | IR2 for one alert with 2 KB members, one with a caption and one metric | literal expected values in the test; the test first asserts 2 members, 1 or more assertions and 1 metric | AC3 |
| E95 | C8.4 | Each expected value of this table | one assertion in a test, listed in the row map of the implementation report | AC1–AC17 |
| E96 | C8.6 | Each key that the M2 adapter reads from the context, promotion, alert and query owners | a run of the real owner gives a value that is not null for one or more states | AC1–AC5 |
| E97 | S22-A01 | IC1 with an empty KB; publish matching KB support; IC1 with a new request ID; IR2 for both | first: `gaps` `["existing_kb_context_missing"]`, finding `no_matching_support`, `member_count` 0, also after the publication; second: finding `existing_support_matches`, `member_count` 1 or more | AC2, AC3 |
| E98 | S22-A01 | Forbidden source, transport and model ports during E97 | zero calls; no row in the campaign, task, topic, activation and window tables | AC2 |
| E99 | S22-A02 | Promote 2 captures; then, in separate runs, native withdrawal, `revoked` true, `can_retain` false and the policy end | each reader of AC7 denies the copy; no call of the promotion owner comes first | AC7 |
| E100 | S22-A02 | The database clock passes `retain_until` of the original | each reader of AC7 denies the copy | AC7 |
| E101 | S22-A02 | The permission returns after `can_process` false; and after `revoked` true | first: the copy is available; second: it stays unavailable, and a new IC2 gives `publication_unavailable` with the original publication ID | AC7 |
| E102 | S22-A02 | A comparison over current knowledge whose pinned result holds one account and the copy; then a native withdrawal | HTTP 200; the account candidate stays; no candidate names the copy before or after | AC7 |
| E103 | S22 §Invariants | A capture with a null `captured_at` and a null `metric_measured_at`; IC2 and the publication read | both stay null; `source_as_of` null; `ingested_at` is a separate value | AC6 |
| E104 | S22 §Invariants | A synthetic capture; IC2; the publication read without and with synthetic input | without: `synthetic_evidence_excluded`; with: the member has `synthetic` true | AC6 |
| E105 | S22 §Failure | IR2 after can_display false, and again after can_display true | `withheld` both times | AC4 |
| E106 | S22 §Failure | IR2 with one superseded derivation; one claim withdrawn; one alert window withdrawn (three records) | each `withheld`; `support` keeps all pinned IDs; no newer publication | AC4 |
| E107 | S22 §UI | IR2 of a record with synthetic input, without and with `synthetic=true` | 409 `synthetic_evidence_excluded`; then HTTP 200 | AC3 |
| E108 | S22 §UI | The address `/monitoring/alert-investigations/{id}?include_synthetic=yes`, and the same without the parameter for a synthetic record | the record; the reason text and a link that has the parameter | AC10 |
| E109 | AC15 | GET of the five addresses with a known ID, an unknown ID and a malformed ID | HTTP 200 and the monitoring shell; no source value in the page; the view shows the not-found text; a malformed ID starts no read | AC15 |
| E110 | AC15 | GET with a second segment, an empty ID, and `/monitoring/windows`, `/monitoring/promotions` | 404 | AC15 |
| E111 | AC15 | The three form routes with a valid CSRF token and the old fields | 404; no row | AC15 |
| E112 | AC15 | `/inbox` with one alert of each method; each link | the alert view of the correct method | AC15 |
| E113 | AC15 | `git grep` for the four removed modules and their functions in `src`, `tests` and `tools` | no import; the test edits of Risk flags only | AC15 |
| E114 | AC10 | The inspector link of a window and of an alert, by click and by Ctrl-click | click: one history entry, no page load, focus on the view heading; Ctrl-click: the browser default | AC10, AC14 |
| E115 | AC10 | Browser Back from the promotion view to the window view | the window view reads again; the selection is empty | AC10, AC11 |
| E116 | AC10 | A reader without the operator role opens the window view | all captures and saved promotions show; no checkbox and no promote control; the operator text shows | AC5, AC10 |
| E117 | AC10 | A window with zero captures; an alert with zero investigations; a window with zero promotions | one empty text for each | AC10, AC13 |
| E118 | AC14 | One row for each line of the focus table, in the DOM test | the result of the line | AC14 |
| E119 | AC14 | Remove the last, the middle and the only selected ID | focus on the ID before; on the next ID; on the list heading | AC14 |
| E120 | AC14 | The promote button has the focus and the lease ends | focus stays; `aria-disabled="true"`; Enter sends nothing | AC11, AC14 |
| E121 | AC14 | A revalidation with equal data while a checkbox, a Remove button and a row link have the focus | the focus stays on the same control; the live region does not change | AC14 |
| E122 | AC13 | The M2 views in KO with one record of each state | no English catalog text; source text unchanged | AC13 |
| E123 | AC9 | IR2 with a KB member that expires in 5 s and an alert window that expires in 60 s | `display_valid_until` is not later than the 5 s expiry | AC9 |
| E124 | AC9 | The member expires between the owner read and the composition | the envelope is withheld with the metadata of AC9 only; the next read gives the source-free answer | AC4, AC9 |
| E126 | C6.9, G1 | IC1 saved by actor A; the same request ID and body from actor B, and at the owner from A with the actor kind `automation`. IC2 saved by operator A; the same from operator B, and from A with the kind `automation` | IC1: each 409 `alert_investigation_request_conflict`. IC2: operator B 409 `promotion_request_conflict`; the kind `automation` 503 `monitoring_operator_required`, because the role check comes first. No row | AC2, AC6 |
| E127 | C6.9, G2 | (a) IC1 with UUID U, then IC2 with U; (b) IC1 with U on a volume alert, then on a controversy alert; (c) `request_id` in upper case | (a) both `recorded`; (b) 409 `alert_investigation_request_conflict`, no row; (c) 400 `invalid_request`, reason null, no owner call | AC2, AC6, AC8 |
| E128 | G3, S22-G3 | IC2 with 3 random UUIDs; IC2 with a real capture of a window whose policy expired; then the exact replay of each; then 4,999 stored promotions and one such IC2, then another | `recorded`, outcome `unavailable`; item states `not_in_window` × 3 and `source_unavailable`; one row each; the replay gives `duplicate`; the row number 5,000 is `recorded` and the next request gives 409 `monitoring_promotion_limit` | AC5, AC6 |
| E129 | G4, S22-G4 | Policy with `can_process` true, `can_retain` true, `can_display` false; IR3; IC2 for one capture; the publication read with purpose display | IR3 `allowed_actions` `[]`; IC2 `recorded`, outcome `published`; the member of the publication is `unavailable` | AC5, AC6 |
| E130 | C3.7, G5 | One run for each of `body.text`, each of the four `body.metrics` values, `acquisition.route`, `acquisition.synthetic`, `missing_fields` and the source policy `expires_at`, set to: an integer of 5,000 digits, `1e400`, nesting depth 10,000, `true`, and a string for a number or `5` for a string or a boolean. A value that is a readable form of the field is not a case (`true` for `synthetic`). IC2 for that capture | each 409 `monitoring_state_unreadable`, retry kind operator reconciliation; no row in the promotion, run, observation, publication or knowledge tables | AC6, AC8 |
| E131 | C3.7, C3.11, G5 | One run for each of `retain_until`, `captured_at`, `published_at`, `metric_measured_at` and `imported_at`, set to `9999-12-31T23:59:59-05:00`; IC2 for that capture | as E130 | AC6, AC8 |
| E132 | C3.7, G5 | `native_id` `true` and `source_reference` `5` (text columns); IC2 for that capture. `metric_definitions` is a constant of the recent owner with no stored value and has no case | as E130 | AC6, AC8 |
| E133 | C3.7, G5 | A capture that was promoted before, with an integer of 5,000 digits in a stored JSON value that the publication read needs; IC2 with a new request ID. And three selected IDs of which the second is damaged as in E130 | each as E130; the first capture of the three is not published | AC6 |
| E134 | C3.7, G6, S22-G6 | Window with 25 captures; one capture that is not selected has the `body` `5`; IC2 for 2 good IDs; MR5; IR3 | IC2: 409 `monitoring_state_unreadable`, no row; MR5 and IR3: HTTP 200, MR5 with the marker for that capture | AC6 |
| E135 | C3.7, G6, S22-G6 | A volume alert and a controversy alert; one capture of an alert window has the `body` `5`, and in a second run `captured_at` `9999-12-31T23:59:59-05:00`; IC1, IR1, IR2 of an earlier investigation | IC1: 409 `monitoring_state_unreadable`, no row; IR1: HTTP 200 with its rows; IR2: HTTP 200, `explanation_state` `unreadable`, the stored flag does not change | AC1, AC2, AC4 |
| E136 | C6.9, G7 | IC1 saved for each method; then, in separate runs, a damaged alert window `configuration`, `body`, `captured_at` and source policy; the exact replay | `duplicate` with the original `investigation_id`; the stored flag does not change | AC2 |
| E137 | C6.9, G7 | IC2 saved; then each damaged value of E130 and E131 in a capture of the window; the exact replay | `duplicate` with the original `promotion_id` and `outcome`; no new row | AC6 |
| E138 | C6.9, G7 | The saved row itself is damaged: `recent_dependencies` of IC1 and `items` of IC2 hold an integer of 5,000 digits; the exact replay | `duplicate` with the original ID; IC2 `outcome` is the stored one | AC2, AC6 |
| E139 | C3.7, G8, S22-G8 | One capture of an alert window is withdrawn, and (a) the stored policy of another KB member is damaged, (b) `query_scope` holds an integer of 5,000 digits; IR2; then the damaged value is repaired; IR2 | (a), (b): `withheld`, `explanation` null, the stored flag is true; in (b) `knowledge` is the marker; after the repair: `withheld` | AC4 |
| E140 | C6.10, G9 | 20 concurrent pairs of each: IR2 with IC1; IR1 with IC1; IR1 with IC2; IR3 with IC1; IR3 with IC2; IC1 and IC2, each with MC4, MC5, MC6 for volume, MC6 for controversy and the poll tick | all complete; no deadlock; each `recorded` answer has its row | AC9 |
| E141 | C6.3, G10 | The three form routes: no `csrf`, a `csrf` value from before a restart, two `request_id` fields, then a valid token with the old fields | 422 `invalid_form` for the first three; 404 for the last; no row | AC15 |
| E142 | C6.3, G10 | `GET` and `HEAD` on the three form routes; `POST` with a valid token on the five addresses; `HEAD`, `PUT` and `DELETE` on the five addresses | `GET` 404; `POST` 404; `HEAD`, `PUT` and `DELETE` 501; no row | AC15 |
| E143 | C6.11, G11 | `/monitoring/alerts/{controversy alert ID}`, `/monitoring/semantic-alerts/{volume alert ID}`, `/monitoring/alerts/{assessment ID}`; IR1 and IC1 with the method of the address and the same ID | shell HTTP 200 with no source value; IR1 and IC1: 404 `monitoring_alert_not_found` for `volume`, 404 `monitoring_semantic_alert_not_found` for `controversy`; the view shows the not-found text; no redirect | AC8, AC15 |
| E144 | C3.5, G12 | The address of a synthetic investigation with `?include_synthetic=yes`, `=true`, `=1`, `=`, `=yes&include_synthetic=yes`; `?include_synthetic=yes` on the window, alert and promotion addresses | shell HTTP 200 for each; only the first sends `synthetic=true`; each other form of the investigation address shows the text of `synthetic_evidence_excluded` and the link with the parameter; the other views send no `synthetic` key | AC10 |
| E145 | C6.12, G13, S22-G13 | A volume alert with 3 saved investigations; a capture of the detection window is withdrawn; IR1 | HTTP 200; `current_support` `unavailable`; `query` the stored wording, because the policy permits display; 3 rows; `investigation_count` 3; `allowed_actions` `[]` | AC1, AC9 |
| E146 | C6.12, G13, S22-G13 | The alert of E145 with `can_display` false, and in a second run `revoked` true; IR1; IR2 of one of the investigations | HTTP 200; `alert.query` null; `current_support` `unavailable`; 3 rows; `investigation_count` 3; `allowed_actions` `[]`; IR2 `alert.query` null | AC1, AC3, AC9 |
| E147 | C6.12, G13, S22-G13 | Open alert view with 3 rows; `display_valid_until` of IR1 passes and the next read fails | the topic wording and the support value leave the document; `investigate` is not offered; the 3 rows and the count stay | AC9, AC10 |
| E148 | C1.7, C1.8, G14, S22-G14 | Topic wording `🙂`, `!!!`, `show posts`, `aster -asterisk`, `not aster` and 200 characters; KB captions `aster` and, in a second run, one that has the full wording; IC1; IR2 | each `recorded`; `knowledge.scope.text` equals the stored wording; the members equal those of `KnowledgeQueries.search` with the same text. With only `aster`: `member_count` 0, `gaps` `["existing_kb_context_missing"]`, `unknowns` has `no_matching_permitted_published_support`, `coverage.diagnostics` `[]`. With the full wording: `member_count` 1, `gaps` `[]` | AC2, AC3 |
| E149 | C1.7, G14, S22-G14 | Topic wording `신` (one CJK character, which the KB query reads as insufficient); KB caption `신작`; IC1; IR2 in EN and KO | `recorded`; `member_count` 0; `gaps` `["existing_kb_context_missing"]`; `coverage.diagnostics` `["insufficient_single_character_cjk"]`; `unknowns` has the same code one time; the view shows its EN and KO text | AC2, AC3, AC13 |
| E150 | C6.13, G15, S22-G15 | IC1 with `include_synthetic` true is uncertain; leave; return; `resend`. IC2 with 3 IDs is uncertain; leave; return; `resend` | beside `resend`: the text that synthetic inputs are included; the count 3 and the 3 IDs in order. The synthetic checkbox is not checked and the selection is empty. `resend` sends the original request ID and body | AC10, AC11 (R5, R6) |
| E151 | C6.13, G16 | Two member pages; X selected on page 1 and Y on page 2; page 2 is open; X is withdrawn; page 2 loads again; `promote` | X stays selected after the page load; the body has X and Y; X is `source_unavailable`, Y is `published`, outcome `partial`; the answer ends F2 for X and Y; the promotion view shows both items | AC6, AC11 (R2) |
| E152 | C3.7, G17 | MR5 member with `state` `available` and `body` the unreadable marker; the window view; Space on its row; IC2 with its ID | no checkbox; the unreadable text shows; the selection stays empty; IC2: 409 `monitoring_state_unreadable`, no row | AC6, AC10, AC14 |
| E153 | C6.8 | IR2 composition with the owner check times T for `recent_x`, T − 5 s for `ingestion` and T − 10 s for `knowledge`, no expiry, and the installed maximum age of 30 s | `checked_at` T − 10 s; `display_valid_until` T + 20 s | AC9 |
| E154 | AC15 | The two commits of the parity rule of AC15 | `git merge-base --is-ancestor` gives exit code 0; the SHAs are different; `context_views.py` exists at the first one | AC15 |
| E155 | C2.8 | Three investigations of one alert and three promotions of one window, each set with one equal `recorded_at`; IR1 and IR3 with `limit=1`, three pages | descending ID; each ID one time; the last `next_cursor` is null | AC1, AC5, AC8 |
| E156 | C2.10 | IR2 with two members whose pinned IDs were stored in descending order | `support`, `assertions`, `metrics` and `claims` have the order of AC3 | AC3 |

- C1.5, C1.6 not applicable: the installed query owner does all matching.
- C1.8 is in E148 and E149: S22 gives the topic wording to the KB query owner. The owner matches the full wording as one literal text and has no exclusion for it.
- C2.5, C2.6, C2.7 not applicable: S22 adds no setting, seed or per-call bound.
- C3.2, C3.6, C3.8, C3.9, C3.10 not applicable: no CLI, file, grammar or echoed free text.
- C4.3 not applicable: S22 adds no second version or mode.
- C4.7 is in Risk flags, "Existing tests that S22 changes".
- C5.3 not applicable: no test helper and tool share a grammar.
- C7 not applicable: S22 starts no external program.
- C8.5 applies when an answer or a constraint changes a row.

### Parity map

Pages at the base: W is the window page, A the volume alert page, C the controversy alert page, F the refused investigation form page, I the saved investigation page, R the promotion result page. Fixtures in `tests/fixtures/s22/`: `legacy-window-operator`, `-window-reader`, `-window-lost`, `-window-refused`, `-volume-alert`, `-volume-alert-lost`, `-volume-refused`, `-controversy-alert`, `-controversy-refused`, `-investigation-empty`, `-investigation-populated`, `-investigation-synthetic`, `-investigation-withheld`, `-investigation-controversy`, `-promotion-published`, `-promotion-partial`, `-promotion-unavailable`, `-window-empty`, `-not-found`, `-synthetic-excluded`, `-database` (`.html`). X is the error page of a refused or unknown request. Rows P84 to P111 list the alert detail of A and C and of the section "Recent monitoring evidence" of I. Their M2 place is the MR8 section of the alert view and of the investigation view; each names the S20 parity row that has the same item.

Rows for each page: W P01–P27, P81–P83, P112–P114, P123–P125. A P28, P30–P38, P82–P102, P125. C P29–P38, P82–P85, P95–P111, P125. F P37, P112–P114. I P39–P71, P82, P84–P111, P118–P121, P125. R P72–P80, P82, P122, P125. X P112–P117.

| Item | Legacy render at the S22 base | M2 place or decision | AC |
|---|---|---|---|
| P01 | W: Page title "Recent X window" | view title `promotion.title.window` | AC15 |
| P02 | W: Link "← Topic" | `monitoring.window.topicLink` to `/monitoring/topics/{key}` | AC15 |
| P03 | W: Heading "Recent X collection window" and "Window ID" | view heading; `monitoring.field.windowId` | AC15 |
| P04 | W: Link "Assess volume" | the topic link; the volume form is in the topic view (S20 P106) | AC15 |
| P05 | W: Start → end | `monitoring.field.windowStart`, `monitoring.field.windowEnd` | AC15 |
| P06 | W: "Market coverage" | `monitoring.field.marketCoverage` | AC15 |
| P07 | W: JSON of coverage, acquisition, topic revision ID, collected by, imported at | labelled MR5 fields. Decision: the raw JSON and the revision ID are dropped, as in S20 P109 | AC15 |
| P08 | W: Heading "Promote selected observations" | `promotion.form.title` | AC15 |
| P09 | W: "Choose at most twenty retained captures for normal knowledge ingestion/publication." | `promotion.form.limit` | AC15 |
| P10 | W: "Original synthetic status and source restrictions remain applicable." | `promotion.form.inherited` | AC15 |
| P11 | W: "No new source request is made." | `promotion.form.noRequest` | AC15 |
| P12 | W: One checkbox for each capture with a body; label "X post N · captured time" | checkbox in each promotable capture with the same post ID and time | AC15 |
| P13 | W: "Unknown capture time" in the label | `monitoring.value.unknownTime` | AC15 |
| P14 | W: No checkbox for a capture with no body | no checkbox; the state text shows | AC15 |
| P15 | W: No checkbox is checked at first | empty selection | AC15 |
| P16 | W: Button "Promote selected" | `promotion.form.submit` | AC15 |
| P17 | W: No form without the operator role; all captures show | the same; `monitoring.operatorRequired` added | AC15 |
| P18 | W refused: The error text with the kept request ID and the kept selection | `promotion.reason.<code>`; the selection stays; a new `promote` has a new request ID; `resend` keeps the ID | AC15 |
| P19 | W: Panel "X post N" for each capture, in window order | capture article in MR5 order | AC15 |
| P20 | W: Links "Capture detail" and "Source reference" | `monitoring.capture.detailLink`; `monitoring.capture.sourceLink` | AC15 |
| P21 | W: "Evidence unavailable: STATE" | `monitoring.captureState.<code>` | AC15 |
| P22 | W: Text and "Source metrics" | text as data; four labelled metrics | AC15 |
| P23 | W: Five times, "Unknown" for null | five labelled times; `monitoring.value.unknownTime` | AC15 |
| P24 | W: "Missing fields" or "None reported" | `monitoring.capture.missingFields`; `monitoring.capture.noneMissing` | AC15 |
| P25 | W: "Original capture" and "policy" | `capture_id`, `policy_context_id` | AC15 |
| P26 | W: Closed panel "Acquisition and metric meanings" | `monitoring.capture.acquisition`, closed at first | AC15 |
| P27 | W: All captures on one page | MR5 pages of 25. The selection stays over the pages | AC15 |
| P28 | A: Page title "Quantitative X assessment" | view title `investigation.title.volumeAlert`; the alert detail is in P84 to P102 | AC15 |
| P29 | C: Page title "Semantic X assessment" | view title `investigation.title.controversyAlert`; the alert detail is in P84, P85 and P95 to P111 | AC15 |
| P30 | A, C: Form heading "Investigate using existing KB" | `investigation.form.title` | AC15 |
| P31 | A, C: "Save a bounded literal match to the frozen topic wording, with exact context and source dates." | `investigation.form.note` with the topic wording `query` | AC15 |
| P32 | A, C: "Missing context remains a gap." | `investigation.form.gapNote` | AC15 |
| P33 | A, C: Checkbox "Include synthetic development KB inputs", not checked at first | `investigation.form.synthetic`, not checked | AC15 |
| P34 | A, C: Button "Save existing KB investigation" | `investigation.form.submit` | AC15 |
| P35 | A, C: The form shows for each reader | the same; no operator role is necessary | AC15 |
| P36 | A, C with lost support: the form shows and the server refuses it | Decision: the control is not offered; `investigation.reason.alert_context_support_unavailable` shows | AC15 |
| P37 | F: Page title, error text, kept request ID and kept checkbox | `investigation.reason.<code>` in the alert view; the alert stays visible; F3 stays | AC15 |
| P38 | A, C: No link to a saved investigation | IR1 rows (added) | AC15 |
| P39 | I: Page title and heading "Saved alert investigation" | `investigation.title.record` | AC15 |
| P40 | I: "Saved T by A (kind). Method M." | labelled `recorded_at`, `recorded_by`, `actor_kind`, `method_version` | AC15 |
| P41 | I: Heading "Derived explanation" with the finding | `investigation.explanation.title`; `investigation.finding.<code>` | AC15 |
| P42 | I: "Selected context members: N" | `selected_context_members` | AC15 |
| P43 | I: "Historical alert outcome: X" | `alert_outcome` with the text of `monitoring.outcome.<code>` | AC15 |
| P44 | I: "Source-dependent explanation unavailable. An original dependency was lost; reopening does not reconstruct it." | `investigation.explanation.withheld` | AC15 |
| P45 | I: Uncertainty sentence | `investigation.uncertainty.literal_context_only` with the same statements | AC15 |
| P46 | I: "Gaps:" with the code, or "None established by this bounded selection; other unknowns remain." | `investigation.gap.<code>`; `investigation.gap.none` | AC15 |
| P47 | I: Heading "Recent monitoring evidence" with the full alert detail | section "Original alert" with the MR8 content | AC15 |
| P48 | I: Heading "Original recent dependencies" with JSON | labelled windows and capture IDs; each window ID selects `window`, each capture ID opens its capture view | AC15 |
| P49 | I: Heading "Existing KB context" and "Saved knowledge search" with the result ID | section "Existing knowledge"; `result_id` as a link to `/knowledge/results/{id}` | AC15 |
| P50 | I: Link "New search" | link to `/knowledge/search` | AC15 |
| P51 | I: "Queried T by A (kind)", "Method", "Purpose" | five labelled fields | AC15 |
| P52 | I: "Filters:" JSON | `scope.text`, `scope.limit`. Decision: the empty filters are dropped | AC15 |
| P53 | I: "Original coverage:" JSON | the labelled fields of `coverage`. `diagnostics` shows as `investigation.unknown.<code>`. Decision: the digests, the frontier and the continuation are dropped; the result page has them | AC15 |
| P54 | I: "Current support:" JSON | the three labelled fields of `current_coverage` | AC15 |
| P55 | I: "Unknowns:" JSON | `investigation.unknown.<code>` for each | AC15 |
| P56 | I: "Synthetic development inputs explicitly enabled." | `investigation.syntheticEnabled` | AC15 |
| P57 | I: "No matching permitted published support. Unknown information remains unknown." | `investigation.members.empty` | AC15 |
| P58 | I: For each member: observation ID, freshness, unknowns | labelled fields; one text for each unknown | AC15 |
| P59 | I: Heading "Actual support manifest" with JSON | the list `support`. Decision: the raw JSON is dropped | AC15 |
| P60 | I: Member panel "Observation", "Derivation", "Assertion IDs", "Metric IDs" | labelled fields and the list `support` | AC15 |
| P61 | I: "Source support unavailable under current policy." | `investigation.member.unavailable` | AC15 |
| P62 | I: "Superseded support — review required." | `investigation.member.superseded` | AC15 |
| P63 | I: Source link; "Captured", "Source as of", "Ingested"; "Unknown" for null | labelled fields; `monitoring.value.unknownTime` | AC15 |
| P64 | I: "Source method" JSON | `mapper_key`, `policy_version`, `derived_at` | AC15 |
| P65 | I: "Source coverage" JSON | link to `/knowledge/publications/{publication_id}`. Decision: the raw JSON is dropped here; the publication page has it | AC15 |
| P66 | I: Assertion line: kind, native ID, field, value or "Unknown (state)", assertion ID | the fields of `assertions`; the state text for each state other than `observed` | AC15 |
| P67 | I: Metric line: definition, value, time or "Unknown", metric ID | the fields of `metrics` | AC15 |
| P68 | I: Heading "Caption interpretations"; "Unknown — no caption interpretations were published." | `investigation.claims.title`; `investigation.claims.empty` | AC15 |
| P69 | I: Claim: ID, run, method, catalog; predicate, value, span text, review status, basis | the fields of `claims` | AC15 |
| P70 | I: Claim not supported: state and reason | `investigation.claimState.<code>`; `investigation.claimReason.<code>` | AC15 |
| P71 | I: Address with `?include_synthetic=yes` | the same address and parameter | AC15 |
| P72 | R: Page title and heading "Monitoring promotion result" | `promotion.title.record` | AC15 |
| P73 | R: "Original outcome: S · selected by A at T" | `promotion.status.<code>`, `recorded_by`, `recorded_at` | AC15 |
| P74 | R: Link "Original monitoring window" | link to the window view | AC15 |
| P75 | R: "Historical publication links do not establish current support permission. Open the publication to inspect current availability." | `promotion.record.historyNote` | AC15 |
| P76 | R: "Synthetic evidence requires explicit development visibility." | `promotion.record.syntheticNote` | AC15 |
| P77 | R: For each item: capture link and "original result: STATE", in selection order | capture link; `promotion.itemState.<code>` | AC15 |
| P78 | R: Link "Knowledge publication (include synthetic)" to `/knowledge/publications/{id}?include_synthetic=yes` | the same link; `promotion.record.publicationLink` | AC15 |
| P79 | R: "ingestion run" and "source observation" | labelled `run_id`, `observation_id` | AC15 |
| P80 | R: No publication link for `not_in_window`, `source_unavailable` and `quarantined` | the same. A quarantined item shows its run ID and observation ID (added) | AC15 |
| P81 | W: No list of earlier promotions | IR3 rows (added) | AC15 |
| P82 | W, A, C, I, R: The notice "This workflow is currently in English. …" | Decision: dropped, because M2 has EN and KO text | AC15 |
| P83 | W, A, C: Hidden CSRF token and request ID | the client command envelope | AC15 |
| P84 | A: Link "← Assessment history"; C: link "← Semantic assessment history" | `monitoring.assessment.back` to the history of the method (S20 P51) | AC15 |
| P85 | A, C: Link "Inbox" | link `/inbox` (S20 P51) | AC15 |
| P86 | A: Heading "Quantitative X assessment" | `monitoring.assessment.volumeTitle` (S20 P52) | AC15 |
| P87 | A: "Historical outcome" and "current support" | `monitoring.field.outcome`; `monitoring.field.currentSupport` (S20 P53) | AC15 |
| P88 | A: "Scoped sample: A → B distinct X posts; increase; ratio", with "at least" for a lower bound | `monitoring.volume.comparison` with the count bound (S20 P54) | AC15 |
| P89 | A: "No current quantitative claim. Evidence or comparison is unavailable or insufficient." | `monitoring.volume.noClaim` (S20 P55) | AC15 |
| P90 | A: "Limitations:" with the codes, or "None for this configured sample comparison" | `monitoring.limitation.<code>`; `monitoring.volume.noLimitation` (S20 P56) | AC15 |
| P91 | A: Method JSON | labelled method fields. Decision: the raw JSON is dropped (S20 P57) | AC15 |
| P92 | A: "Retained alert:" link to the same page and "local notification" | `alert_id` and `notification_id` in the alert summary. Decision: the link of the page to itself is dropped; I has the link to the alert view | AC15 |
| P93 | A: Headings "Baseline window" and "Detection window" | `monitoring.volume.baselineWindow`; `monitoring.volume.detectionWindow` (S20 P60, P114) | AC15 |
| P94 | A: "Baseline missing." | `monitoring.volume.baselineMissing` (S20 P61) | AC15 |
| P95 | A: "Recorded by A (kind) at T"; C: "Requested by A (kind) at T" | three labelled fields; `monitoring.field.recordedBy` for both (S20 P58) | AC15 |
| P96 | A, C: Embedded window: link "← Topic" | `monitoring.window.topicLink` (S20 P104) | AC15 |
| P97 | A, C: Embedded window: heading "Recent X collection window" and "Window ID" | `monitoring.window.title`; `monitoring.field.windowId` (S20 P105) | AC15 |
| P98 | A, C: Embedded window: link "Assess volume" | the topic link; the volume form is in the topic view (S20 P106) | AC15 |
| P99 | A, C: Embedded window: start, end and "Market coverage" | `monitoring.field.windowStart`; `monitoring.field.windowEnd`; `monitoring.field.marketCoverage` (S20 P107, P108) | AC15 |
| P100 | A, C: Embedded window: JSON of coverage, acquisition, topic revision ID, collected by, imported at | the labelled MR5 fields in the inspector. Decision: as P07 (S20 P109) | AC15 |
| P101 | A, C: Embedded window: one panel for each capture with the items of P19 to P26 | the control that selects `window`; the MR5 pages of the inspector (S20 P60, P81, P110) | AC15 |
| P102 | A, C: Embedded capture with lost support: "Evidence unavailable: STATE" and no text | `monitoring.captureState.<code>`; no text (S20 P111) | AC15 |
| P103 | C: Heading "Semantic X assessment" and the paragraph "Provisional automated interpretation. …" | `monitoring.assessment.controversyTitle`; `monitoring.controversy.provisionalNote` (S20 P69) | AC15 |
| P104 | C: "Status", "historical outcome", "current support", "usable finding", "reason" | five labelled fields; `monitoring.value.none` for a null reason (S20 P70, P113) | AC15 |
| P105 | C: "Comparison:" JSON | `monitoring.controversy.noBaseline` (S20 P71) | AC15 |
| P106 | C: For each judgment: "Provisional position", link "Exact source capture N", the excerpt, "Exact source span [a, b); source claim remains unverified." | `monitoring.position.<code>`; link to the capture view; excerpt as data; `monitoring.controversy.span` (S20 P72, P73) | AC15 |
| P107 | C: "Derived finding unavailable. Interrupted claims are never automatically reissued; unavailable source dependencies cannot be restored by a retry." | `monitoring.controversy.findingUnavailable` (S20 P74) | AC15 |
| P108 | C: "Limitations:" with the codes; heading "Pinned method and model" with JSON | `monitoring.limitation.<code>`; labelled method and configuration fields. Decision: the raw JSON is dropped (S20 P75, P76) | AC15 |
| P109 | C: "Generated by A (automation)."; "Full prepared model-input capture IDs"; "exact input digest" | `monitoring.field.generatedBy`; the list of `input_observation_ids`; `monitoring.field.inputDigest` (S20 P77, P78) | AC15 |
| P110 | C: Link "Attributable model cost" and the usage JSON | link `/costs/{id}`; labelled usage fields (S20 P79) | AC15 |
| P111 | C: "Retained semantic alert:" link to the same page and "local notification"; heading "Original collection window and current support" | as P92; the window summary and the control that selects `window` (S20 P80, P81) | AC15 |
| P112 | W, F, X: Error notice "Action needs attention" with a sentence | the text of `promotion.reason.<code>` or `investigation.reason.<code>` in the open view | AC15 |
| P113 | W, F, X: The error code in small text | `data-value`. Decision: the code is not visible text | AC15 |
| P114 | W, F, X: Recovery link "Open campaign workspace" | the installed navigation link of the shell to `/`; the view also has `monitoring.view.retry` for a failed read | AC15 |
| P115 | X: Page title "Action needs attention"; "This record or reference was not found." for an unknown or malformed ID | the state text `monitoring.notFound` with the ID in the matching view | AC15 |
| P116 | X: "The local database is unavailable or needs setup. …" | the failed state text and `monitoring.view.retry` | AC15 |
| P117 | X: The saved investigation with synthetic input and no parameter: "The action could not be completed. …" | `investigation.reason.synthetic_evidence_excluded` and the link with the parameter (added) | AC15 |
| P118 | I: Link text "Open original source ↗", or "Source link unavailable" for an address that is not http or https | `monitoring.capture.sourceLink`; `investigation.member.sourceUnavailable` | AC15 |
| P119 | I: Heading "Observation ID" of each member panel; heading of each claim with its ID | `observation_id` and `claim_id` as the headings of their articles | AC15 |
| P120 | I: No link back to the alert page other than "Retained alert" | link to the alert view (P92) | AC15 |
| P121 | I: No link to a publication | link to `/knowledge/publications/{publication_id}` (added, P65) | AC15 |
| P122 | R: No text for a promotion with no successful item other than "Original outcome: unavailable" | `promotion.status.unavailable` and one item state for each ID | AC15 |
| P123 | W: The form with no promotable capture shows the button and no checkbox | Decision: `promotion.form.empty` shows and `promote` is not offered | AC15 |
| P124 | W: Metric names and meanings in "Acquisition and metric meanings" | the four metric texts of the closed panel (P26) | AC15 |
| P125 | W, A, C, I, R: Page frame: navigation, workspace, reviewer, language buttons, "Evidence" panel, footer | the same shell frame | AC15 |

## Interfaces touched

- **Recent owner**: one new pure predicate in `recent/documents.py` for a readable capture, and one for a damaged window. `window_readable` and `body_readable` do not change. Since S20 r1, `window_readable` (`recent/documents.py:46`) also gives false for a damaged member `captured_at`, `published_at` or `imported_at`; the damaged-window predicate composes it (S22-D2).
- **Reads that give text**: `RecentMonitoring.read_window_in_transaction` (`recent/store.py:392`) reads with `as_text=True` (`recent/store.py:407`). It gives digits for an integer that is too long and the stored text for a time that Python cannot hold, never the damaged marker. The alert owners' `read_alert`, `read_assessment`, `history` and `notifications` go through `_text` (`alerts/store.py:295`, `semantic/store.py:212`). No S22 decision about damage uses these reads. The damaged-window decision uses `RecentMonitoring.snapshot(connection).window(...)` with marked rows, and the alert damage comes from `assessment(moment, id)` (`alerts/store.py:354`, `semantic/store.py:270`). Publishing can keep the text document of `read_window_in_transaction`.
- **Alert owners**: one new read in each of `QuantitativeAlerts` and `SemanticAlerts` that gives the existence of an alert ID and reads no window.
- **Context owner**: new `AlertInvestigations.save(...)`, which returns the ID and whether the row is new; `investigate` calls it. It checks the existence and the saved request before it reads the alert windows (G7), and it refuses a damaged alert window (S22-G6). IC1, IR1 and IR2 find damage through `assessment(moment, id)` of the alert owner and the damaged-window predicate over `snapshot(connection)`, not through `read_alert`, which gives text (the current `_alert`, `context/store.py:47`, calls `read_alert`). `read`, `record` and `investigate` use one function for the order of AC4 (S22-G8). New `page(moment, kind, alert_id, before, limit)` and `record(moment, investigation_id, actor, include_synthetic)`. No SQL of this owner moves to another module.
- **Promotion owner**: new `promote_with_disposition(...)`; `promote` calls it. New `page(moment, window_id, before, limit)`. `read` stays. A damaged window, or a damaged publication of a selected capture, raises `StateUnreadable` after the saved-request check (S22-G6, G5). The saved-request check reads no `items` value. The promotion owner stays the one caller of `recent.read_window_in_transaction(` (`tests/test_s20_docs.py:155`, `test_composition_interface_named_as_snapshot`). The context owner and `investigation_reads.py` add no call of it; they use `snapshot(connection)`.
- **New modules**: `smi_review/investigation_reads.py`; client `investigation.mjs` (views), `investigation-form.mjs` (reducer), `investigation-display.mjs` (schema and maps).
- **M1 client**: `monitoring.mjs` gets the four addresses, the two changed inspector links and the M2 views. `catalogs.mjs` gets `investigation.*` and `promotion.*`; the texts of `monitoring.window.promoteLink` and `monitoring.alert.investigateLink` change.
- **Composition**: `smi_review/app.py` (shell addresses, removed form routes and error branches; `InvestigationReads` registers beside `MonitoringReads` and `HistoryReads` in the route tuple of `ReviewApp`); `smi_review/http.py` (three client modules in `BUNDLED_ASSETS`).
- **Removed**: `context_views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`.
- **`/api/v1`**: IR1–IR4, IC1, IC2. No installed route changes.
- **Tables, CLI**: none.
- **Code lists**: `M2_REASONS`; the finding, uncertainty and explanation-state codes.
- **Docs**: the files of AC16. No `AGENTS.md` of the recent and alert owners changes. `AGENTS.md`: `smi_review`, `smi_review/static/client`, `smi_monitoring/context`, `smi_monitoring/promotion`.

## Out of scope

- Generated or richer contextual prose, a model call, a source request and a wider KB scan.
- A workspace list of all investigations or all promotions.
- The snapshot pages `/investigations`, `/investigations/{id}` and `/insights/{id}`, and the knowledge pages.
- An edit or deletion of a saved investigation or promotion, and a copy that is restored after a purge.
- A change of matching, ranking, promotion mapping, retention, permission or method version.
- A change of the S21 history chart (MR10, `history_reads.py`, the `monitoring-history*.mjs` modules), the methods of S23 and S24, and the human checklist run (S25 or S35).

## Risk flags

- **Migration/DDL**: no. The installed-table count stays 98.
- **Auth, secrets, credentials, live provider**: no. IC2 keeps the installed operator role.
- **Public `/api/v1` change**: yes. Six new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/`, CI and agent configuration no. `tools/registry_literal_exceptions.toml` gets no entry; an entry is a new owner question. Protected: the four `AGENTS.md` files above and the existing tests below (S22-Q2). Entry 18 is named by the S22-gapmerge ticket and is not in the S22-Q2 line.
- **Owner behavior for other callers**: E48 asserts that the installed methods do not change for stored values that are not damaged. The other tests of `test_alert_investigations.py`, `test_monitoring_promotion.py`, `test_quantitative_alerts.py` and `test_semantic_alerts.py` pass with no edit. Differences for damaged values only:
  1. `promote` and `investigate` raise `StateUnreadable` for a damaged window. At `53b63288`, `promote` raises `EvidenceError` `invalid_recent_x_time` for a capture time that Python cannot hold, and publishes a capture with an integer of 5,000 digits in `acquisition` as its digits (`tests/test_s20_retirement.py:146`). At `d51020e7`, and not run again, they save the row for a value with a wrong type (E130–E135).
  2. `investigate` with a saved request does not need a readable alert window for the match of the request (E136). `promote` with a saved request already has this order (E137).
  3. `read` and `investigate` do not store the withheld flag for damage alone. At `d51020e7`, and not run again, a damaged source policy stores it (E135, E136). At `53b63288`, `_read` (`context/store.py:104`) stores the flag when the alert is not `usable`, and a damaged controversy capture time makes the alert not `usable` (AC1).
- **Topic wording and the KB query (C1.8, G14)**: IC1 gives the frozen wording to `QueryScope(text=…)`. The function words and exclusion words of the compiler apply to a human brief only, which S22 does not give. E148 and E149 hold the installed result of each special wording.
- **Test harness**: `tests/client/monitoring-harness.mjs` builds the `/monitoring/` stub routes in `routes()`. S22 does not edit it. The new file `tests/client/investigation-harness.mjs` calls its `setup` with the M2 answers in the option `server` and the M2 commands in the option `command`.
- **Shared files of S21, S26 and S30**: these tickets are installed. S22 adds to `monitoring.mjs`, `app.py`, `http.py`, `catalogs.mjs`, the four `AGENTS.md` files and the route sets of the tests below; it keeps each S21, S26 and S30 entry. The four M2 addresses are under the installed monitoring entry of `navigation.json`, so S22 does not change that file.
- **Expected product diff size**: about 2,250 added and 420 removed lines in `src/`; about 4,200 lines of tests and fixtures; about 320 lines of docs. These numbers are estimates.

### Existing tests that S22 changes

| Test | Exact change |
|---|---|
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` | add an `S22_ROUTES` set of the six S22 routes to the union and the count, beside `S20_ROUTES`, `S21_ROUTES`, `S26_ROUTES` and `S30_ROUTES` (lines 431–432) |
| `tests/test_graph_screen.py:468`, `STATIC_FILES` | add the three new client modules to the 39 files |
| `tests/test_task_reads_http.py:485-489` | count 9 → 10; add `smi_review/investigation_reads.py` to the path set |
| `tests/test_alert_investigations.py::test_http_alert_opens_bounded_investigation_and_preserves_restart_and_errors` | save through IC1; read through IR2; the same refusals, restart, source text and no-campaign assertions |
| `tests/test_monitoring_promotion.py::test_http_explicit_selection_retry_protections_result_and_restart` | promote through IC2; read through IR3 and IR4; the same refusals, retry and restart assertions |
| `tests/test_monitoring_promotion.py::test_promotion_cannot_collect_source_or_call_configured_model_transport` | promote through IC2; the same zero-call assertions |
| `tests/test_quantitative_alerts.py::test_process_denial_withholds_nested_alert_evidence_and_http_but_preserves_standalone_display` | alert page → IR1; window page → MR5; the same withheld and shown values |
| `tests/test_quantitative_alerts.py::test_http_detection_inbox_restart_and_withdrawal_keep_current_evidence_governed` | alert page → IR1 and MR8; the inbox assertion stays |
| `tests/test_semantic_alerts.py::test_http_semantic_journey_inbox_restart_and_current_policy_are_distinct_from_volume` | alert page → IR1 and MR8; the inbox assertion stays |
| `tests/test_live_recent.py::test_periodic_status_and_window_reopen_over_http_without_live_credentials` | window page → MR5; the same capture text |
| `tests/test_recent_monitoring.py::test_http_topic_poll_restart_and_current_policy_detail` | window page → MR5; the same text and the same withheld state |
| `tests/test_s19_live_semantic.py::test_r33_semantic_consumers_show_collection_saturated` | `semantic_views.detail` → the `limitations` of MR8 |
| `tests/test_s20_retirement.py::test_ac18_the_retired_view_functions_are_gone_and_the_kept_functions_stay` | the four view modules do not exist |
| `tests/test_s20_retirement.py::test_e62_the_inbox_and_the_alert_page_name_the_lower_bound` | alert page → MR8 `count_bound`; the inbox assertion stays |
| `tests/test_s20_retirement.py::test_ac18_the_kept_window_page_still_opens` | the address serves the shell; MR5 has the capture |
| `tests/test_s20_docs.py::test_e46_the_route_tables_list_the_reads_the_commands_the_shells_and_the_kept_pages` | the table of English pages has three entries |
| `tests/client/monitoring.test.mjs`, test `E114` | the two links open in the shell and have the new text |

These 17 entries are the list of S22-Q2. No assertion becomes weaker.

Entries 19 to 21 are the S20 r1 tests of S22-Q2c. They read the retired pages or the old promotion result:

| Entry | Test | Exact change |
|---|---|---|
| 19 | `tests/test_s20_recent_owner.py` (import at line 15; `test_kept_window_page_renders_an_over_limit_integer` :320, `test_the_older_reads_give_the_text_of_a_time_that_python_cannot_hold` :335, `test_the_kept_window_page_renders_each_damaged_capture_document` :353) | remove `from smi_review import recent_views`; each `recent_views.window(...)` assertion goes to the window view over MR5 or to the shell address; the owner assertions stay |
| 20 | `tests/test_s20_retirement.py`, fixture `alerts` :104, `test_s20_r1_c3_the_assess_volume_link_of_each_kept_page_opens_the_topic_view` :114, `test_s20_r1_c4_the_kept_alert_pages_render_damaged_values` :125 | the five addresses serve the shell; the page assertions go to MR5, MR8, IR1 and IR2; the C3 link rule goes to the topic link of the window and alert views; the `/inbox` assertions stay |
| 21 | `tests/test_s20_retirement.py::test_s20_r1_c4_a_promotion_keeps_the_digits_and_refuses_an_unreadable_time` :146 | promote the capture with the digits before the second capture gets `captured_at` `infinity` (after that the window is damaged, S22-G6); the time case raises `StateUnreadable` (IC2: 409 `monitoring_state_unreadable`) in place of `EvidenceError` `invalid_recent_x_time`; the `digest` assertion stays. No assertion is removed |

The count line: S22 changes 22 existing test entries (17 of S22-Q2, entry 18, entries 19 to 21 of S22-Q2c, entry 22 of S22-Q1).

| Entry 18 | Exact change |
|---|---|
| `tests/test_s20_monitoring_limits.py:203`, `test_e64_the_application_starts_with_no_connection` | the number of routes that start with `/monitoring/`: 16 → 22 (IR1–IR4, IC1, IC2; the 16 include MR10 of S21) |

Entry 22 is the S21 test of S22-Q1 (the decision of the question S22-r1-Q1, option A):

| Entry 22 | Exact change |
|---|---|
| `tests/test_s21_history_routes.py::test_e01_e76_the_application_serves_mr10_and_keeps_the_installed_pages` | line 21: the number of routes that start with `/monitoring`: 16 → 22 (the same count as entry 18); line 28: `'<form' in page` → `'<section data-monitoring ' in page` (the shell, AC15); one MR5 read of the same window (`GET /monitoring/windows/<id>` through the existing client) asserts `body['data']['topic_key'] == 'cushion'`, so the topic link fact of the old page stays as a fact of MR5 (the C3 topic link stays proven by entry 20); the `import re` of line 3 goes with the `re.search` that moves to the MR5 fact. No assertion is removed without a replacement |

Expected without change (read at `53b63288`, not run for this plan; "stays" means unchanged from the S22 base):

| Test | Reach of S22 |
|---|---|
| `tests/test_s20_monitoring_routes.py`, `tests/test_s20_client_display.py` | `MonitoringReads` keeps 15 routes and 53 reasons (`test_s20_monitoring_routes.py:100`, `test_s20_client_display.py:104`); the M2 routes and maps are in their own modules |
| `tests/test_decisions_reply_budget.py` | S22 uses `reply.read` and `reply.command` and does not change them |
| `tests/client/monitoring-harness.mjs` and the tests that use it | the stub routes and `setup` stay; the M2 stubs are in a new file |
| `tests/test_s20_alert_owners.py`, `tests/test_s20_monitoring_reads.py`, the tests of `tests/test_s20_recent_owner.py` other than entry 19 | the installed predicates and the results for their damaged values stay |
| `tests/client/monitoring-parity.test.mjs` | the link addresses of P59 and P80 stay |
| `tests/test_s20_enablement.py::test_e105…` | the context owner keeps its alert owners |
| the other tests of `test_alert_investigations.py` and `test_monitoring_promotion.py` | the installed methods keep their results |
| `tests/test_lock_coordination_isolation.py`, `tests/test_s19_r1_proofs.py`, `tests/test_source_capability_receipts.py`, `tests/test_verification_clock.py` | owner calls only |
| `tests/test_conversation_docs.py`, `tests/test_graph_pages.py`, `tests/test_s20_docs.py::test_e52…` | the installed-table count stays 98 (`test_conversation_docs.py:41`, `test_graph_pages.py:1836`, `test_s20_docs.py:140`) |
| `tests/test_s19_regression_docs.py` | the headings of `docs/monitoring.md` and the two pinned ADRs stay |
| `tests/test_graph_docs.py` | the sentence of the S22 spec stays |
