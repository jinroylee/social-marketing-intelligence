# S19 round-0 intent decisions

All 19 gaps and all 10 not-testable items are decided. Counts: 10 questions of intent decided (9 by reading (a), 1 by reading (b)); 10 acceptance criteria given an intended verification or new wording; 9 remaining gaps decided (7 with rows, 2 out of scope in whole or in part). 17 added rows (R75–R91), 6 changed rows, 5 AC wording changes (AC4, AC7, AC8, AC9, AC10), 15 added constraints (17–31), 0 escalations. Seven earlier constraints have words replaced (6, 7, 8, 9, 10, 12, 14); three have their verification or scope stated (3, 5, 11). Constraint 14 and plan-gate decision 6 are revised on the coordinator's note (see the revision section before ESCALATE). Intent only. No tests were run.

The plan-gate decisions and constraints 1–16 stay binding. Where a constraint below says "replaces the words", that is the only revision.

## Part A — questions of intent

| Item | DECISION | Rows | Constraint |
|---|---|---|---|
| G1 | Reading (a). The limitation follows the class. An `incomplete` window gives `collection_incomplete` only; `collection_saturated` is not listed. The window field `collection_saturated` still returns the stored value. In scope. | R75 | 17 |
| G7 | Reading (a). No call, status `not_assessable`, reason `no_recent_text`. `collection_saturated` is in the stored `limitations`. The "exactly one model call" rule applies only after the installed no-call checks pass. In scope. | R81 | 19 |
| G8 | Reading (a). `source_support_unavailable` takes precedence and there is no call. `collection_saturated` is also in `limitations`. In scope. | R82 | 19, 20 |
| G9 | Reading (a). `collection_saturated` is stored in `limitations` at claim time for every live-page assessment of a `saturated_sample` window, whatever the later status. `reason` is `collection_saturated` only for a valid non-crossing result; other outcomes keep their installed status and reason. In scope. | R83 | 19 |
| G12 | Reading (a). Limitations are exactly `['collection_saturated']`. A saturated baseline is rejected before the minimum check. R10 is unchanged (its baseline is unsaturated). In scope. | R87 | 18 |
| G14 | Reading (a). The class comes from the stored coverage and acquisition only, so it stays `complete_sample`. The lost body gives `source_support_unavailable`. "A withdrawn record" means a record counted in stored `coverage.withdrawn_records`, which is a withdrawal before save. In scope. | R89, R49 (changed) | 20 |
| G15 | Reading (a). Reuse the installed fallback messages; add no message string. For volume, `current_support` is `unavailable`. For semantic, `usable` is `false`. The read writes nothing because of the version. In scope. | R90 | 21 |
| G16 | Reading (a). `None` is an unsupported value. Only the exact strings are accepted; the default applies only when the argument is omitted. The constructor raises. In scope. | R91 | 22 |
| G18 | Reading (b). **Ruling: "creates no cost rows" governs.** The builder does not write `operation_id`. Its saved key set equals `run_due`'s except `operation_id`. In scope (wording change to AC10 and constraint 12). | R61 (changed) | 23 |
| G19 | Reading (a). **Ruling: constraint 14 (no HTML view change) governs.** Constraint 9 covers only text that the alerts and semantic owners produce: notification messages and method-document text. Truthful lower-bound labels in HTML belong to S20. In S19 the existing views must render a live-page row without error and show its limitations and pinned method. | R86 | 24 |

## Part B — acceptance criteria not testable as written

| Item | DECISION (intended verification or new wording) | Rows | Constraint |
|---|---|---|---|
| AC10 / C12 key-set equality | Wording changes: equality excludes `operation_id` (G18). "Equivalent response" means the same simulated HTTP status, headers and body for the same topic revision and window end. The test compares the key sets and the values of `route`, `version`, `synthetic`, `sampling` and `declared_coverage`. | R61 (changed) | 23 |
| C12 "each sample class" through `run_due` | Wording changes: the real `run_due` path is required for `complete_sample` and `saturated_sample` only (R68). `incomplete` and `not_live` are verified through the builder, the trusted save port or an offline fixture. | R68 (unchanged) | 23 |
| AC2 / C5 universal negatives | Scope is the text and keys that S19 adds. Verification has three closed parts: R46 and R48; the exact notification strings; and a review reading of the S19-added documentation sentences against the list in constraint 26. It is not an automated phrase scan. | R72 (unchanged) | 26 |
| AC13 writing rule | Automated part: heading lines unchanged and the docs link stage of `tools/check.py`. The writing rule is verified by review reading of the changed sentences only. A finding cites the sentence. | — | 28 |
| C9 "every message and label" | Narrowed to a closed list: the two owners' notification messages and the live-page volume method `uncertainty` text. HTML is excluded (G19). | R7, R36–R38, R66 (unchanged) | 24 |
| AC9 "raises before any read or write" | The constructor raises. The test constructs the owner and expects the error with no database connection opened. | R91 | 22 |
| AC4 versus C6 (withdrawn) | Same ruling as G14: stored `coverage.withdrawn_records` decides. R49 is a withdrawal before save. | R49 (changed), R89 | 20 |
| AC11 scope | The scan list is closed: named tables and named read outputs. The test uses a distinctive token string and looks for it there. | R62 (changed) | 25 |
| R69 unknown field | Expected result is the installed `invalid_form` error and no new assessment or request row. | R69 (changed) | 29 |
| AC6 "unchanged" | Verified by: existing tests passing unmodified; literal v1 method documents and messages in new tests; the v1 model input key set at the simulated transport; R1, R38 and R84. No golden database rows are required. | R42, R43 (changed), R84 | 27 |

## Part C — remaining gaps

| Item | DECISION | Rows | Constraint |
|---|---|---|---|
| G2 | In scope. Truncation needs strictly more members than the cap. | R76 | — |
| G3 | In scope. The publication window is half-open; the excluded record does not change the class. | R77 | — |
| G4 | In scope. `0`, `0.0`, `20` and `20.0` are valid bounds; a value above 20 is `null`. | R78 | — |
| G5 | In scope. Type and format table for the three projections. | R79 | — |
| G6 | In scope for `meta.next_token: null` only. The empty-token rejection and the absent-`data` case are installed route behavior that S19 does not change: out of scope, no new row. | R80 | 30 |
| G10 | In scope. v1 on a saturated live window is unchanged and never lists `collection_saturated`. | R84 | — |
| G11 | In scope. A v1-constructed owner reads a live-page row by the row's stored version. | R85 | — |
| G13 | In scope. Empty complete windows follow the installed rule. | R88 | — |
| G17 | Out of scope. The repeat-window-end rule is the installed topic/end identity, which S19 does not change. Projections are computed at read time from stored JSON and cannot change on a repeat. Existing tests under AC12 cover it. | — | 30 |

## Contract changes (ready to paste)

### AC wording

**AC7 — replace** "`collection_saturated` is in `limitations` when either assessed window is `saturated_sample`" **with:**

> `collection_saturated` is in `limitations` exactly when the class of an assessed window is `saturated_sample`. A window of class `incomplete` gives `collection_incomplete` only. A `saturated_sample` baseline is rejected before the minimum-baseline check, and `baseline_below_minimum` is stated only for a baseline whose count is exact.

**AC8 — replace** "A `saturated_sample` window makes one model call." **with:**

> A `saturated_sample` window that has none of the installed no-call limitations (`source_support_unavailable`, `no_recent_text`, `model_input_capture_limit_exceeded`) makes exactly one model call. Those limitations keep their installed precedence and reasons. For every live-page assessment of a `saturated_sample` window, `collection_saturated` is in the stored `limitations` from claim time, whatever the later status. It is the `reason` only for a valid non-crossing result.

**AC9 — replace** "Any other value raises `EvidenceError` … before any read or write." **with:**

> Any other value, including `None`, the other owner's version string and case or whitespace variants, makes the constructor raise `EvidenceError` `unsupported_volume_method_version` or `unsupported_controversy_method_version`. No database connection is opened. The default applies only when the argument is omitted.

**AC10 — replace** "The saved acquisition key set equals the key set saved by `RecentPolling.run_due` for an equivalent simulated response." **with:**

> The saved acquisition key set equals the key set saved by `RecentPolling.run_due` for the same simulated HTTP status, headers and body, the same topic revision and the same window end, except `operation_id`. The builder does not write `operation_id`.

**AC4 — append:**

> The class is computed from the stored `coverage` and `acquisition` only. A change after save (withdrawal, expiry or a permission change) does not change the class.

### Changed rows

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R42 | C6.1 | v1 semantic `detect` on an offline complete window, with the simulated transport capturing the request; then a read | the window object in the model input has exactly the keys `window_id`, `topic_key`, `topic_revision_id`, `configuration`, `window_start`, `window_end`, `coverage`, `acquisition`, `imported_at`, `comparison`, `observations`; none of the three projection keys; the read has `current_support: 'available'` and `support_purged: false` | AC6 |
| R43 | C6.1 | v1 volume `detect`; the same `request_id` again; a new `request_id` for the same pair | all three return the same assessment, with no `detection_request_conflict`; `method` equals the v1 method document of the ticket base commit, written as a literal in the test (name, version `distinct-post-volume-v1`, metric, configuration, significance, and uncertainty `Synthetic fixture sample only; not independent statistical proof or complete market coverage.`). The same literal check applies to the v1 semantic method document | AC6 |
| R49 | — sample rule | Native post withdrawn first; then a live page that returns that post is saved | `coverage.withdrawn_records: 1`; class `incomplete` | AC4 |
| R61 | — builder parity | Builder window versus `RecentPolling.run_due` window for the same simulated status, headers and body, topic revision and window end | `set(acquisition)` of the builder equals `set(acquisition)` of `run_due` minus `{'operation_id'}`; the builder has no `operation_id`; `declared_coverage`, `synthetic`, `sampling`, `version`, `route` equal; the builder creates no cost row | AC10 |
| R62 | — one page | `run_due` with response `meta.next_token: 'opaque-token-S19'` | exactly 1 HTTP request; window `collection_saturated: true`; the string `opaque-token-S19` is absent from every JSON and text column of `monitoring_windows`, `monitoring_poll_occurrences`, `recent_x_observations`, `monitoring_volume_assessments` and `monitoring_semantic_assessments`, and from the output of `read_window`, `timeline`, the polling occurrence read, and volume and semantic `read_assessment`, `history` and `notifications` for that window | AC11 |
| R69 | C5.1 selection | Every construction of `QuantitativeAlerts` and `SemanticAlerts` under `src/` (`smi_review/app.py`, `smi_monitoring/context/store.py`, `smi_monitoring/store.py`, `smi_review/quality/store.py`); the review application built from the pilot configuration; POST `/monitoring/assessments` and POST `/monitoring/semantic-assessments` with an extra form field `method_version`; the same POSTs with a `method_version` query parameter | no call site passes `method_version`; new assessments made through the application have versions `distinct-post-volume-v1` and `bounded-quality-controversy-v1`; the extra form field gives the installed `invalid_form` error and creates no assessment or request row; the query parameter never yields a live-page assessment | AC9 |

### Added rows

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R75 | new (G1) | Live page: 10 records returned, one `withheld`, `next_token` present; saved as D. B: 2 posts, `complete_sample`. Live-page volume, then live-page semantic on D | D: `collection_saturated: true`, class `incomplete`. Volume: `not_assessable`, limitations exactly `['collection_incomplete']`, no alert. Semantic: zero model calls, reason `collection_incomplete`, `collection_saturated` not in limitations | AC4, AC7, AC8 |
| R76 | C2.2 (G2) | Topic `max_records: 5`. (i) five in-window matches, no `next_token`; (ii) six matches, no `next_token`; (iii) five matches, `next_token` present | (i) `record_limit_reached: false`, `complete_sample`; (ii) `record_limit_reached: true`, `selected_records: 5`, `incomplete`; (iii) `saturated_sample` | AC4 |
| R77 | C2.2 (G3) | Two records, no `next_token`: one published exactly at `window_start`, one exactly at `window_end` | `scanned_records: 2`, `selected_records: 1` (the `window_start` record); class `complete_sample` | AC4 |
| R78 | C3.3 (G4) | Stored `acquisition.elapsed_seconds` of `0.0`, `0`, `20`, `20.0`, `20.000001` | `retrieval_bound_seconds` numerically equal to 0, 0, 20, 20 for the first four (not `null`); `null` for the fifth. With the other conditions met, the first four give `complete_sample` | AC2, AC4 |
| R79 | C3.5 (G5) | Stored `retrieved_at`: `2026-10-28T10:01:00Z`; `2026-10-28T19:01:00+09:00`; `2026-10-28T10:01:00.250000+00:00`; `2026-10-28`. Stored `elapsed_seconds: "0.25"`. Stored `pagination_remaining`: `1`; `0`; `null` | `metrics_retrieved_at`: `2026-10-28T10:01:00+00:00`; `2026-10-28T10:01:00+00:00`; `2026-10-28T10:01:00.250000+00:00`; `null`. `retrieval_bound_seconds: null`. `collection_saturated: null` for each of the three. Each `null` gives class `incomplete`; no exception | AC1, AC2, AC4 |
| R80 | C3.5 (G6) | Simulated response with `meta.next_token: null` | saved `pagination_remaining: false`; `collection_saturated: false`; class `complete_sample` | AC1, AC4 |
| R81 | new (G7) | Live page with `next_token` and no record inside the window (class `saturated_sample`, zero members). Live-page semantic; live-page volume with this window as D over B 2 `complete_sample`; then as B under D 5 `complete_sample` | Semantic: zero model calls, status `not_assessable`, reason `no_recent_text`, `collection_saturated` in limitations. Volume as D: `not_assessable`, `['collection_saturated']`, comparison `null`. Volume as B: `not_assessable`, limitations exactly `['collection_saturated']` | AC7, AC8 |
| R82 | new (G8) | `saturated_sample` window with 3 members; one member withdrawn after save. Live-page semantic `detect`; live-page volume with it as D over B 2 `complete_sample` | class still `saturated_sample`. Semantic: zero model calls, reason `source_support_unavailable`, limitations include `collection_saturated` and `source_support_unavailable`. Volume: `not_assessable`, limitations exactly `['collection_saturated', 'source_support_unavailable']`, no alert | AC4, AC7, AC8 |
| R83 | new (G9) | Live-page semantic on a `saturated_sample` window: (1) the R58 result; (2) no model route; (3) the model returns invalid output; (4) the transport raises. Each read again. Separately the same four on a `complete_sample` window | (1) reason `collection_saturated`; (2) status `blocked`, reason `model_route_unavailable`; (3) the installed status and reason for invalid output, no alert; (4) status `transport_uncertain`, reason `model_transport_outcome_unknown`, no second call. In all four, outcome `not_assessable` and `collection_saturated` in limitations. For the `complete_sample` window, `collection_saturated` is in no limitations list | AC8 |
| R84 | C6.1 (G10) | v1 volume owner: B `complete_sample`, D `saturated_sample`. v1 semantic owner: a `saturated_sample` window | Volume: `not_assessable`, limitations exactly `['collection_incomplete']`, comparison `null`. Semantic: zero model calls, reason `collection_incomplete`. `collection_saturated` in neither limitations list | AC6 |
| R85 | C6.1 (G11) | The R37 and R57 assessments created by live-page owners; then `read_assessment`, `read_alert`, `history` and `notifications` through v1-constructed owners on the same database, which also holds one v1 assessment | each live-page row has `collection_saturated` in limitations, its pinned live-page method document, and (volume) `detection_count_bound: 'lower_bound'`; notification messages exactly R37 and R66; the v1 row reads as v1; `history` returns both kinds | AC9 |
| R86 | C5.1 (G19) | GET `/monitoring/assessments/<id>` and GET `/inbox` in the v1-constructed review application for the R37 assessment | status 200; the detail page shows `collection_saturated` in its limitations line and the pinned method JSON with version `distinct-post-volume-live-page-v1`; the inbox shows the exact R37 message; no file `src/smi_review/*_views.py` is changed | AC7, AC9 |
| R87 | new (G12) | B: 1 member, `saturated_sample`. D: 5 members, `complete_sample`. Live-page volume | `not_assessable`, limitations exactly `['collection_saturated']`, comparison `null`, no alert | AC7 |
| R88 | C3.5 (G13) | Live-page volume, all windows `complete_sample`: (i) B 0 posts, D 5; (ii) B 2, D 0 | (i) `not_assessable`, `['baseline_below_minimum']`, comparison `null`, no exception; (ii) `no_change`, comparison `{baseline_posts: 2, detection_posts: 0, increase_posts: -2, ratio: 0.0, detection_count_bound: 'exact'}` | AC5 |
| R89 | new (G14) | `complete_sample` live window D (5 posts) saved; then one member withdrawn; then classify, live-page volume over B 2 `complete_sample`, live-page semantic | stored `coverage.withdrawn_records: 0`; class `complete_sample`. Volume: `not_assessable`, `['source_support_unavailable']`, no alert. Semantic: zero model calls, reason `source_support_unavailable` | AC4 |
| R90 | C5.2 (G15) | Stored volume row with outcome `significant_change`, an alert, and `method.version = 'distinct-post-volume-v9'` (test SQL). Stored semantic alert row with an unknown version. `notifications` and `read_alert` for each; then the semantic version is restored by test SQL and read again | Volume: message exactly `Retained X volume alert. Current support unavailable; no current quantitative claim.`; `current_support: 'unavailable'`; `read_alert` gives the stored outcome, comparison `null`, `method_version_unsupported`. Semantic: message exactly `Retained semantic X alert. Current derived finding unavailable; original input support was lost.`; `usable: false`; no exception. After the restore, the original judgments are returned (the earlier read cleared nothing) | AC9 |
| R91 | C3.3 (G16) | `QuantitativeAlerts(recent, method_version=X)` for X in `'bounded-quality-controversy-v1'`, `None`, `' distinct-post-volume-live-page-v1'`, `'DISTINCT-POST-VOLUME-V1'`; `SemanticAlerts(recent, method_version='distinct-post-volume-v1')` and `method_version=None` | the constructor raises `unsupported_volume_method_version` (first four) or `unsupported_controversy_method_version` (last two); no database connection is opened | AC9 |

## CONSTRAINTS (neutral; additions ready to paste)

17. `collection_saturated` is in an assessment's `limitations` exactly when the class of an assessed window is `saturated_sample`. A window of class `incomplete` gives `collection_incomplete` only, also when its `collection_saturated` field is `true`. The window field always returns the stored value. In constraint 7, the words "whenever an assessed window is saturated" are replaced by "exactly when the class of an assessed window is `saturated_sample`".
18. Live-page volume rejects a `saturated_sample` baseline before the minimum-baseline check, with limitations exactly `['collection_saturated']` when no other blocking limitation applies. `baseline_below_minimum` is stated only for a baseline whose count is exact.
19. Live-page controversy keeps the installed no-call limitations, their precedence and their reasons (`source_support_unavailable`, `no_recent_text`, `model_input_capture_limit_exceeded`). A `saturated_sample` window with none of them makes exactly one model call. `collection_saturated` is in the stored `limitations` from claim time for every live-page assessment of a `saturated_sample` window, whatever the later status, and for no other window. It is never a no-call reason. It is the `reason` only for a valid non-crossing result. Blocked, invalid-output and uncertain outcomes keep their installed status and reason. In constraint 8, the words "A `saturated_sample` window makes exactly one model call" are replaced by the second sentence of this constraint.
20. The sample class is computed from the stored `coverage` and `acquisition` only. A withdrawal, expiry or permission change after save does not change the class; it gives `source_support_unavailable`. In constraint 6, the words "A withdrawn record" are replaced by "A record counted in the stored `coverage.withdrawn_records`".
21. A row with an unknown stored method version uses the installed fallback notification message of its owner. No message string is added for it. A volume read of such a row has `current_support: 'unavailable'`; a semantic read has `usable: false`. The read clears no judgment and writes nothing because of the version.
22. `method_version` accepts only the exact version strings of its own owner. `None`, the other owner's strings and case or whitespace variants are unsupported. The default applies only when the argument is omitted. The constructor raises, with no database connection opened. In constraint 10, the words "raises before any read or write" are replaced by "makes the constructor raise".
23. The builder does not write `operation_id` and creates no cost row. Its saved acquisition key set equals that of `RecentPolling.run_due` for the same simulated HTTP status, headers and body, topic revision and window end, except `operation_id`. In constraint 12, the words "Its saved acquisition key set equals that of `RecentPolling.run_due` for an equivalent response" are replaced by the second sentence of this constraint, and the words "for each sample class" are replaced by "for `complete_sample` and for `saturated_sample`".
24. No HTML view file changes. The existing views render a live-page assessment without error and show its limitations and its pinned method document. In constraint 9, the words "Every message and label that names the kind of sample" are replaced by "Every notification message and method-document text that the alerts and semantic owners produce and that names the kind of sample". Lower-bound and sample-kind labels in HTML are outside S19.
25. Constraint 11 is verified on this closed list: every JSON and text column of `monitoring_windows`, `monitoring_poll_occurrences`, `recent_x_observations`, `monitoring_volume_assessments` and `monitoring_semantic_assessments`; and the output of `read_window`, `timeline`, the polling occurrence read, and volume and semantic `read_assessment`, `history` and `notifications`. The token string is absent from each, and exactly one HTTP request is sent per window.
26. Constraint 5 covers the read keys, notification messages and documentation sentences that S19 adds. It is verified by R46 and R48, by the exact notification strings, and by review reading of the S19-added sentences in `docs/monitoring.md`, the three AGENTS.md files and the W02 draft. Those sentences do not call `metrics_retrieved_at` a capture time, a measurement time or a source timestamp; do not give an earliest or "no earlier than" time; and mention freshness only to deny it.
27. Constraint 3 is verified by: existing tests passing unmodified; v1 method documents equal to the base-commit documents written as literals; the exact v1 notification messages; the v1 model input key set at the simulated transport (R42); and R1, R38, R43 and R84. No golden database rows are required.
28. Constraint 15's writing rule is verified by review reading of the changed sentences only; a finding cites the sentence. The automated checks are unchanged heading lines and the docs stage of `tools/check.py`.
29. A browser detect request with an extra form field `method_version` gives the installed `invalid_form` error and creates no assessment or request row.
30. S19 changes no route parsing rule and no topic/window-end identity rule. The empty-token rejection, the absent-`data` response and a repeated window end keep their installed behavior and need no new row.

## Rationale

- **G1, G12 (constraints 17, 18).** One rule is simpler than two: the limitation follows the class. An incomplete page is already not assessable, and the window field still reports the token fact. For a saturated baseline the count is only a lower bound, so "below minimum" is not established; stating it would be an unsupported claim about the market sample.
- **G7, G8, G9 (constraint 19).** A call without readable text is impossible, so the installed no-call checks must come first. Recording `collection_saturated` at claim time for every outcome is one write at one place, and it keeps the saturation fact visible when the call is blocked or uncertain. Using it as `reason` only for a valid non-crossing keeps the installed reasons meaningful for operators.
- **G14 (constraint 20).** Coverage is frozen at save, and the installed owners already handle later loss as `source_support_unavailable` with their own lifecycle. A second, read-time meaning of "withdrawn" would make the class change under a caller and duplicate that lifecycle.
- **G15 (constraint 21).** The row is reachable only after a rollback or by test SQL. The installed fallback text is enough, and `current_support: 'unavailable'` keeps the message and the field consistent. The no-write clause matters because the semantic read purges judgments when support is lost; an unknown version is not lost support.
- **G16 (constraint 22).** Exact strings leave no second way to select a version. Raising in the constructor makes the test unambiguous and stops a wrong composition at start, not at the first request.
- **G18 (constraint 23).** The spec asks the builder to reproduce the route's receipt, and the route does not produce `operation_id`; the polling owner adds it from cost accounting. A fabricated identifier would point at a cost operation that does not exist. No reader of a window uses that key, so leaving it out costs nothing.
- **G19 (constraint 24).** No product path creates a live-page row in S19, so the existing HTML cannot show one to a user. The spec gives rendering to S20, which is blocked on S19. An HTML change here would duplicate S20 and break the "no HTML change" bound that keeps S19 at size M. The owner-produced messages, which the inbox shows, are already truthful. R86 only makes sure the installed views do not fail on the new keys.
- **Part B.** Each item is turned into a closed list or a named procedure (lesson ANSWER-001). The two universal negatives (constraints 26, 28) stay review readings because a phrase scan would either miss paraphrases or forbid the correct denial "not proof of freshness". AC6 is verified through public outputs and literals, because rows "created before S19" cannot exist inside a test run.
- **Part C.** G2–G5, G10, G11 and G13 are cheap parameter rows on rules the contract already states; they fix boundaries that a falsy check or a strict-greater comparison gets wrong. G6's other two cases and G17 are installed behavior of code that S19 does not touch; new rows there would test H-level regression that existing suites already cover (constraint 30).

## Revision of plan-gate constraint 14 and decision 6 (coordinator note)

DECISION: revised. The sentence "New `tests/` files need the exact human guard approval before the green record" was wrong and is withdrawn, in constraint 14 and in plan-gate decision 6 (Q6). A new file under `tests/` needs no approval. An edit to a test file, helper or fixture that exists at the base needs exact human approval. An added or edited AGENTS.md or CLAUDE.md is a protected-path change that needs the product owner's exact approval. Nothing else in constraint 14 or decision 6 changes: the builder stays `tests/live_x_support.py`, and existing tests still pass unmodified.

The same wrong sentence is in the contract's Risk flags ("New files under `tests/` are H1-monitored and need the exact human guard approval before the green record"). Replace it there with the text of constraint 31, second and third sentences.

### CONSTRAINT (neutral)

31. In constraint 14, the sentence "New `tests/` files need the exact human guard approval before the green record." is replaced by: "New test files are added without an edit to any test file, helper or fixture that exists at the base, and need no approval. An edit to a file that exists at the base under `tests/` needs exact human approval. The changes to the `recent`, `alerts` and `semantic` AGENTS.md files are protected-path changes and need the product owner's exact approval under the existing rule."

### Rationale

The coordinator's two observations are correct and I confirmed the rule in `docs/development.md`: the guard compares existing tests and helpers, permits independent additions, and requires exact approval for edits to existing tests or helpers, deletions and protected files. H2 added new test files with approvals only for its edited existing tests and its protected instruction files. I took the sentence from the Implementor's plan notes without checking it against the guard's documented rule. The S19 plan adds new test files only and edits three module AGENTS.md files, so the approval that S19 needs is for those three protected files, not for its tests.

## ESCALATE: none

No item shows that a spec requirement cannot hold. W02 stays an open human decision and is not raised again here.
