# L1 contract

Lane: full (live-provider path that causes charges, stored evidence of two mapper versions, protected test files).

Status: the decisions of `reviews/L1-constraints.md` are in this text.

base: set by the coordinator at implement time, after the S28 merge and after M2 part B. "Installed" means the state at that base. Line numbers of tests are of `d5cf0e3d`. Documents are cited by their text.

Source spec: `briefs/L1-live-keyword-handle.md`, cited as "L1 §<section>" (§Outcome, §Facts, §R1 to §R3 are the three requirements, §B1 to §B3 are the three questions in their order).

## Objective

A live TikTok keyword task publishes a matching post when the display name of the creator differs from the handle. Results that the installed mapper wrote keep their values and their version. (L1 §Outcome)

## Definitions used by this contract

- **Route**: `brightdata-tiktok-keyword`. **v1** and **v2**: the mapper keys `brightdata-tiktok-keyword:v1` (installed) and `brightdata-tiktok-keyword:v2` (this ticket).
- **Handle form**: 1 to 64 characters from `A-Z`, `a-z`, `0-9`, `.` and `_`.
- **URL handle**: the text between `/@` and the next `/` in `url`.
- **Row R**: one returned row with the real field shape and invented values. The keys that this contract uses: `url` `https://www.tiktok.com/@example/video/1234`, `post_id` `"1234"`, `profile_id` `"9876"`, `account_id` `"example"`, `profile_username` `"試験 スタジオ ✿"`, `profile_url` `https://www.tiktok.com/@example`, `description` `"Daily sunscreen review"`, `create_time` `"2026-10-03T00:00:00Z"`, `play_count` 42, `digg_count` 5, `comment_count` 2, `collect_count` 1, `share_count` `"3"`, `num_share_count` 3, `profile_followers` 1200, `region` `"JP"`, `is_verified` false, `post_type` `"video"`, `timestamp` `"2026-10-23T04:00:00.000Z"`. Filler keys with invented values bring the row to 45 keys. Row R is in the new file `tests/l1_support.py`. A row of the table below gives only its changes to row R.
- **Task T**: an approved live keyword task with the query `sunscreen review` and the window 2026-10-01 to 2026-10-10, over the scripted HTTP boundary of `tests/test_live_discovery.py`, with one unit for each request at the rate 1.
- **Published**: `outcome` is `usable_update`, and one publication has one member. **Conflict**: `outcome` is `failure`, the failure code is `discovery_identity_conflict`, no publication exists, and `coverage.failed_records` is 1.
- **v1 state**: a stored state that v1 made. A test gets it from a file of `tests/fixtures/s27`, or it sets the version of the mapper class to `v1` for the first run only.
- **Pending**: a 202 reply with a snapshot ID, or a progress reply with `starting` or `running`.

## Acceptance criteria

### AC1 — The handle (L1 §R1)

- v2 reads the handle from `account_id`. The field assertion `handle` of the account has the locator `$[0].account_id`.
- A present `account_id` is a text in the handle form and equals the URL handle with the same letter case. Any other present value gives `discovery_identity_conflict`.
- An absent or null `account_id` gives the assertion `handle` with the state `not_returned` and no value. The post is published. The URL handle is not stored as the handle.
- `profile_username` and `profile_url` cause no conflict, for each value and type.
- `url` is accepted with the path form `/@<handle>/video/<post_id>` and `/@<handle>/photo/<post_id>`. The value of `post_type` has no effect.
- Each other check of the installed mapper, and its order, does not change.

### AC2 — Two versions (L1 §R2)

- The version of the installed mapper class is `v2`. No code writes a new derivation with the key v1.
- The upgrade and each read change no stored row: no derivation, assertion, metric, publication, plan, issue or history row of v1.
- A quarantined v1 observation stays quarantined. No code maps it again.
- A task that is open at the upgrade continues. An observation that has no derivation is mapped by v2.
- The first task that is decided after the upgrade with an equal query and equal limits has the history reason `retrieval_or_processing_context_changed` and the decision `retrieve`. A task that has a history row from before the upgrade keeps that row.
- Exception: when the source of an earlier retrieval with the equal query is withdrawn, the decision is `skip` with the reason `prior_support_unavailable`. The task sends no request and ends with `no_usable_update`.
- The content version of a member does not change its rule. It includes the bytes of the reply and the mapper key.

### AC3 — Fixtures (L1 §R3)

- The files of `tests/fixtures/s27` do not change, and their tests pass.
- Each new test row for v2 comes from row R. No file of the repository holds a real handle, name or post text of the probe.

### AC4 — No other field, pin or format (L1 §B1)

- The capability entry of the route, its digest `b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982`, `REGISTRY_VERSION` and the format `tiktok-posts-2026-10-23` do not change.
- v2 writes no assertion and no metric for these fields: `profile_username`, `profile_url`, `profile_followers`, `region`, `is_verified`, `post_type`, `share_count`, `num_share_count` and `timestamp`.
- `coverage.unavailable_fields` keeps its installed list.

### AC5 — Requests, delay and commitments (L1 §B2, §B3)

- Each HTTP request keeps its own commitment of one declared unit: start, progress and download.
- With no `Retry-After`, the delay is 30 seconds after the 202 reply of the start and after `starting` or `running`. It stays 10 seconds after a 202 reply of the download.
- For the two 202 replies, `starting` and `running`: a valid `Retry-After` (1 to 3600) is used without a change, and any other present value gives `provider_operation_ambiguous`.
- A valid `ready` reply does not read `Retry-After`. Each value of the header, and no header, permits the download with no delay.
- A task that has no request left while the snapshot is pending stays `waiting`. The next run of the worker ends it with `failure` and the code `request_limit_reached`. That run sends no request, and each commitment stays.

### AC6 — Documents (L1 §R1, §R2, §Facts)

- The documents of the table "Documents" have the new text. A sentence about v1 names v1.
- A text about the probe of 2026-12-29 states: five returned rows, no published post, charges not known. No document states a number of requests as a promise.

### AC7 — The text of `profile_username` on the screens (L1 §R1)

- In `catalogs.mjs`, `conversation.sourceField.profile_username` and `graph.sourceField.profile_username` have the text `Account display name` in EN and `계정 표시 이름` in KO.
- No key and no other text of the catalogs changes.

## Edge cases

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| E1 | C8.1 | Task T, reply 200 with row R | Published. `handle` is `observed`, `example`, locator `$[0].account_id`. The derivation has the key v2 | AC1, AC2 |
| E2 | C1 | `profile_username` = `"example"` (equal to the handle) | As E1 | AC1 |
| E3 | C3.5 | `profile_username`: key absent; null; `""`; 7; `"other"` | As E1, for each value | AC1 |
| E4 | C3.5 | `account_id`: key absent; null | Published. `handle` is `not_returned` with no value. The other assertions equal E1 | AC1 |
| E5 | C3.5 | `account_id`: `""`; 5; `true`; `["example"]`; `{}` | Conflict, for each value | AC1 |
| E6 | C3.9 | `account_id`: `"other"`; `"@example"`; `" example"`; `"example\n"`; 65 times `a` | Conflict, for each value | AC1 |
| E7 | C1 | `account_id` = `"試験"`; `"ｅｘａｍｐｌｅ"` (full-width letters) | Conflict, for each value | AC1 |
| E8 | C1 | `account_id` = `"Example"` and `url` with `@example`; then `account_id` = `"Example"` and `url` with `@Example` | Conflict; then Published with the handle `Example` | AC1 |
| E9 | C3.9 | `account_id` and the URL handle: 64 times `a`; `"a.b_1"` | Published with this handle, for each value | AC1 |
| E10 | C8.1 | `profile_url` = `https://www.tiktok.com/@other`; key absent | As E1, for each value | AC1 |
| E11 | C8.1 | `post_type` = `"images"` with the installed `url` | As E1 | AC1 |
| E12 | C3.9 | `post_type` = `"images"` and `url` = `https://www.tiktok.com/@example/photo/1234` | As E1 | AC1 |
| E13 | C3.9 | `url`: `…/@example/live/1234`; `…/@example/video/5555`; `…/@example/photo/1234?x=1`; `http://…` | Conflict, for each value | AC1 |
| E14 | C6.1 | `play_count` = `true`; `digg_count` = `"5"` | `failure` with `invalid_discovery_metric`; no publication (installed) | AC1 |
| E15 | C6.1 | Row R with `create_time` = `"2026-09-01T00:00:00Z"` and `account_id` = `"other"` | `no_usable_update`, `eligible_records` 0, `failed_records` 0 (installed: the scope check comes first) | AC1 |
| E16 | C3.6 | Row R with filler to 20000 bytes; a reply of 65536 bytes | As E1; then `provider_operation_ambiguous` with one request (installed) | AC1 |
| E17 | C6.5, C8.4 | The files `terminal`, `terminal-stale` and `terminal-fresh` of `tests/fixtures/s27`: restore, read the task, its plan and its publications, then migrate again | The rows of `derivations`, `field_assertions`, `metric_observations`, `knowledge_publications`, `knowledge_publication_support`, `discovery_history` and `ingestion_issues` equal the rows of the JSON file in each column that the file has. The three plan tables have no row | AC2, AC3 |
| E18 | C6.5 | A v1 publication (v1 state) with the handle `example`, then a second task T with an equal query after the upgrade, reply row R | The history reason is `retrieval_or_processing_context_changed`. The task publishes one new member. The v1 publication reads as before, `available` | AC2 |
| E19 | C6.5 | E18, then a third equal task with a byte-equal reply | `no_usable_update`, `unchanged_members` 1, reason `freshness_policy_unconfigured` | AC2 |
| E20 | C6.5 | An observation of v1 that is quarantined with `discovery_identity_conflict`; then a new task T with row R | The old observation and its issue do not change; it gets no derivation. The new task is Published | AC2 |
| E21 | C6.4 | The process stops after the evidence commit and before the canonical commit. The test sets the version of the mapper class to `v1` for this run and raises in `before_commit` at the phase `canonical`. The saved row has `profile_username` `"example"` and no `account_id`. The task has no approved profile target. It continues after the upgrade | Published with the key v2. `handle` is `not_returned`. No new request. The history row of the task keeps the key v1 | AC2 |
| E22 | C2.9, C8.5 | `waiting-snapshot` of `tests/fixtures/s27`, 20 s after its clock. Case 1: a worker with `profile_supplementation_authorized` true; replies `ready`, row R and a nickname row. Case 2: the same worker with this setting false; replies `ready` and row R | Both cases: `usable_update`, the keyword derivation has the key v2, one progress request, one download, and no second POST to the posts dataset. Case 1: three requests, the third is the POST for the nickname, and step 2 is `completed` with `field_observed`. Case 2: two requests, no POST, and step 2 is `stopped` with `profile_supplementation_authorization_required` | AC2, AC3 |
| E23 | C2.9 | Task with the approved target `https://www.tiktok.com/@example`, `9876` and a detail kind of S28; row R, then a detail reply | The detail step is selected and has the result `field_observed` | AC1 |
| E24 | C2.9 | E23 with `account_id` absent | Step 2 is `stopped` with `approved_profile_not_discovered`. One request. The post is published | AC1 |
| E25 | C2.9 | E23 with the approved target `@Example` and row R | Step 2 is `stopped` with `approved_profile_not_discovered` (installed: the comparison uses the letter case) | AC1 |
| E26 | C5.1 | The capability entry and its digest after the change; a schedule that was activated before the upgrade. Second case: the capability entry is changed after the activation (`records_per_request` 2) | The digest equals the literal of AC4. The due occurrence is admitted and gets a task; no `live_schedule_route_configuration_changed`. Second case: the occurrence is `refused` with `live_schedule_route_configuration_changed`, no task and no request | AC4 |
| E27 | C5.5 | The mapper and collector on row R, compared with the capability entry | The fields are a subset of `author_account`, `caption`, `handle`, `published_at`; the metrics are the four installed definitions; `unavailable_fields` is `[]` | AC4 |
| E28 | C5.5 | `profile_username` absent; `account_id` absent | `unavailable_fields` is `["profile_username"]`; then `[]`, and the missing handle shows as `handle`, `not_returned` in `missing_fields` | AC4 |
| E29 | C6.1 | Replies 202, `running`, `ready`, row R, with no `Retry-After` | Four requests, four commitments, 4 units outstanding. The not-before time is 30 s after each of the first two replies and 0 s after `ready` | AC5 |
| E30 | C2.7 | E29 at 29 s and at 30 s after the 202 reply; a 202 reply of the download, at 9 s and at 10 s | At 29 s and at 9 s: `provider_retry_not_due`, no request, no commitment. At 30 s and at 10 s: one request | AC5 |
| E31 | C3.3 | `Retry-After` on each of these replies: the 202 of the start, `starting`, `running`, the 202 of the download. Values: `1`; `3600`; `0`; `3601`; `soon`; empty text | 1 s; 3600 s; the other four give `provider_operation_ambiguous` and no more request (installed) | AC5 |
| E32 | C6.5 | A snapshot that is pending before the upgrade with a saved not-before time of 10 s | The saved time is used without a change. The next pending reply gives 30 s | AC5 |
| E33 | C2.4 | `max_requests` = 3; replies 202, `running`, `ready`; five runs of the worker, each one when it is due | After run 3: `waiting`, `provider_pending`, three requests. Run 4 ends the task: `failure` with `request_limit_reached`, no request. Run 5 changes nothing and sends nothing. 3 units outstanding, no publication, no download | AC5 |
| E34 | C2.4 | `max_requests` = 4; replies of E29 | Published with four requests | AC5 |
| E35 | C4.1 | Each row of the table "Documents" | The file has the new text. The file does not have the text of the column "Old text". A text with the mark "stays" is in the file | AC6 |
| E36 | C4.3 | `git grep` for `keyword:v1`, `returned username` and `the delay is ten seconds` in `docs`, `GLOSSARY.md` and the `AGENTS.md` files | Each hit is a sentence that names v1 as the earlier version, or no hit | AC6 |
| E37 | C6.5 | A v1 publication (v1 state); the policy of its source observation becomes revoked; then an equal task T after the upgrade | Decision `skip`, reason `prior_support_unavailable`. No request, `no_usable_update`, no new derivation | AC2 |
| E38 | C6.5, C8.1 | E19, then an equal task whose reply is row R with `timestamp` `"2026-10-24T04:00:00.000Z"` | `usable_update` with one new member. The reason is `freshness_policy_unconfigured` | AC2 |
| E39 | C8.4 | Row R with `profile_username` `"example"`: published in the v1 state, then the same bytes for an equal task after the upgrade | `usable_update` with one new member. One derivation has the key v1 and one has the key v2 | AC2 |
| E40 | C3.3 | A valid `ready` reply with `Retry-After`: absent; `0`; empty text; `Wed, 21 Oct 2026 07:28:00 GMT`; `60`; `3601` | `provider_pending`, the phase `download`, a not-before time equal to the time of the reply, for each value. The next run sends the download | AC5 |
| E41 | C6.4, C2.9 | E21 for a task with the approved target `https://www.tiktok.com/@example`, `9876` and the nickname policy | The post is published with the key v2. Step 2 is `stopped` with `approved_profile_not_discovered`. No detail request; one request in total. The history row keeps the key v1 | AC2 |
| E42 | C4.4, C5.6 | Row R with `profile_username` null; the evidence of the post on the conversation screen and on the graph screen, EN and KO | The handle is `observed`, `example`. The missing-field text is `Not supplied by the source: Account display name` and `출처가 제공하지 않음: 계정 표시 이름`. All other texts of the catalogs equal the base | AC7 |
| E43 | C2.9 | An active schedule with `daily_allowance` 1. Day 1: v1 published post `1234`. Day 2 has two occurrences A and B: A gets a 202 with a snapshot ID; B publishes the new post `5555`; then A gets `ready` and row R (post `1234`) | A is Published with the key v2. Its disposition is `known_refreshes` 1 and `new_posts` 0. `used` of day 2 stays 1 | AC2 |
| E44 | C2.9 | E43, but B publishes the post `5555` before the first request of A | A is `waiting` with `scheduled_daily_new_post_allowance_exhausted`. No request (installed) | AC2 |

## Documents

The column "Old text" is literal. The file does not have it after the change. The mark "stays" says that the quoted text is in the file before and after the change. A row with "none" adds text.

| File | Old text | New text states |
| --- | --- | --- |
| `docs/source-integrations.md` | "an HTTPS TikTok URL and any returned username that are consistent" | The URL is an HTTPS TikTok URL with the video or photo form, and a returned `account_id` equals its handle. `profile_username` is the display name and is not compared |
| `docs/source-integrations.md` | "If Retry-After is absent, the delay is ten seconds." | If Retry-After is absent, the delay is 30 seconds before a progress request and 10 seconds before a new download request. A `ready` reply does not use Retry-After. A task that has no request left while the snapshot is pending ends with no result, and its commitments stay |
| `docs/source-integrations.md` | "keeps the same download phase and its retry delay" | The reply keeps the same download phase and has the delay of a download request |
| `docs/source-integrations.md` | "There is no live receipt for this route." | A probe of 2026-12-29 returned five rows. It published no post, because v1 compared the display name. The charges are not known. No live receipt of v2 exists |
| `docs/source-integrations.md` | "The existing exact history of queries and context records the actual mapper and processing revision." | The history records the mapper and the processing revision at the decision. The derivation records the mapper that made the values. They differ when a task was decided before the upgrade |
| `docs/source-integrations.md` | "Get a bounded live verification, with its own authorization, for the installed keyword route below." | Get a bounded live verification of v2, with its own authorization. The probe of 2026-12-29 is not this verification |
| `docs/source-integrations.md` | "Its measured live behavior and the stop rule based on expected information value stay unverified." | The probe of 2026-12-29 measured requests and returned rows only. The live behavior of v2 and the stop rule stay unverified |
| `docs/source-integrations.md` | "current commercial bounds and rates, and a bounded live receipt" | The last item is a bounded live receipt of v2 |
| `docs/source-integrations.md` | none | New text at the end of the section of the route: which field v1 and v2 read as the handle; v1 results keep their values and their version |
| `docs/tasks.md` | "The actual mapper is `brightdata-tiktok-keyword:v1`." | The actual mapper is `brightdata-tiktok-keyword:v2`. Results before L1 name `brightdata-tiktok-keyword:v1` |
| `docs/tasks.md` | "A download 202 keeps the same pending GET phase and delay." | A download 202 keeps the same pending GET phase and has the delay of a download request |
| `docs/tasks.md` | "a separately authorized live receipt." | The last item is a separately authorized live receipt of v2. The probe of 2026-12-29 is not this receipt |
| `docs/data-model.md` | "`discovery_history.retrieval_context` keeps the actual live mapper key" | `discovery_history.retrieval_context` keeps the live mapper key at the decision. The derivation has the key of the mapper that made the values |
| `docs/user-guide.md` | "The actual requests, usable fields, final charges and live language quality are still not verified here." | The probe of 2026-12-29 returned five rows and published no post. The live behavior of v2, the final charges and the live language quality are not verified |
| `docs/costs.md` | stays: "GET attempts for progress or download also get independent conservative commitments." | Added after it: a result with N requests holds N units, also if the provider charges one record. Final evidence settles the difference |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | none | `account_id` is the handle, `profile_username` is a display name, and a change of the meaning of a field needs a new mapper version |

## Interfaces touched

- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: `TikTokKeywordMapper.version`, the handle and URL checks of `normalize`, and in the collector the default of `Retry-After` and its check on a `ready` reply. No signature changes.
- `src/smi_review/static/client/catalogs.mjs`: the four texts of AC7.
- No database table, API route, catalog key, cost record, capability entry or configuration key changes.

## Existing tests that change

Each file is protected. The owner approves the exact edits. The list is measured on a scratch copy that has S28 and the change.

| File | Test or helper | Edit |
| --- | --- | --- |
| `tests/test_live_discovery.py:76-79` | helper `post()` | Add `account_id` `"example"`; `profile_username` becomes `"Example Studio"`. 13 test files of the S28 branch import the helper. They need no edit for it, except the files below |
| `tests/test_live_discovery.py` | `test_minimal_schema_and_conflicting_records_…` | The value `post(profile_username='other')` becomes `post(account_id='other')` |
| `tests/test_live_discovery.py:321` | `test_unknown_capture_prevents_false_fresh_reuse_…` | `…:v1` becomes `…:v2` |
| `tests/test_live_discovery.py` | `test_pending_snapshot_resumes_…` (two waits), `test_pending_response_bytes_…` (one), `test_download_202_…` (the first of two) | Wait 30 s in place of 10 s |
| `tests/test_live_schedules.py:166,227` | `test_pending_snapshot_get_recovery_…`, `test_scheduled_live_work_uses_shared_money_ceiling_…` | Wait 30 s in place of 10 s |
| `tests/test_s27_checkpoints.py:126,158` | helper `pending()`, `test_e141_…` | Wait 30 s in place of 20 s |
| `tests/test_s27_reads.py`, S28 line 598 | `test_e220_the_retired_column_…` | Wait 30 s in place of 20 s |
| `tests/test_s27_avoidance.py:31` | helper `broad()` | `profile_username=handle` becomes `account_id=handle` |
| `tests/test_s27_plans.py:285` | `test_e163_a_post_of_another_account_…` | `profile_username='other'` becomes `account_id='other'` |
| `tests/fixtures/s28/plans.json` | eight plans, read also by `tests/client/s28-plan.test.mjs` | `bounds.bytes` of step 2: 1048351 becomes 1048319, because the row of `post()` is 32 bytes longer |
| `tests/test_source_namespaces.py:34,49` | helper `batches()` | Add `account_id`; the label `…:v1` becomes `…:v2`. The test passes without the edit, but the label is then false |
| `tests/test_source_capability_receipts.py:157` | `test_brightdata_keyword_receipt_and_request_bounds` | Add `account_id`. The test passes without the edit |

No edit:

- `tests/test_source_capabilities.py`, `tests/fixtures/s27/*`, `tests/client/discovery-values.mjs`.
- The four texts of AC7: no test, fixture or recorded value has the old text `Account username` or `계정 사용자 이름`. The tests that use a `sourceField` key read the catalog and name other fields: `tests/client/investigation-display.test.mjs`, `tests/client/conversations.test.mjs` and `tests/test_s30_client_display.py`.
- `Retry-After` on a `ready` reply: no installed test sends it. The installed tests send the header only with a 202 reply of the start: `tests/test_live_discovery.py:270,402` and `tests/test_source_selection_live.py:86,103,147`.

## Out of scope

- A second page, more than one post, a new provider (L1 §Out of scope).
- The fields of the list in AC4 as stored fields.
- A new mapping of a quarantined v1 observation.
- A change of the commitment rule, of a price or of a ceiling.
- The detail step of S28 and its comparison of the handle.

## Risk flags

- **Order of the build**: after the S28 merge and after M2 part B. The base of this contract does not have S28.
- **Shared files with S28**: `adapters/tiktok_keyword/__init__.py` (S28 adds `usable_credential`), `docs/source-integrations.md`, `docs/tasks.md`, `docs/costs.md`, `docs/data-model.md`, `docs/user-guide.md`, `src/smi_review/static/client/catalogs.mjs`, `tests/test_s27_reads.py`, and the S28 file `tests/fixtures/s28/plans.json`. L1 does not change `bright_data.py`, `capabilities.py` or the costs schema.
- **Shared files with M2 part B**: `docs/source-integrations.md`, `docs/costs.md`, `docs/user-guide.md` and `src/smi_review/static/client/catalogs.mjs`.
- **Protected files**: the test files above and `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`.
- **Counts**: in five of five returned rows of the probe, `play_count`, `digg_count`, `comment_count` and `collect_count` are integers.
- **Not known**: which requests the provider charges, and if a real row can have a `/photo/` URL.
- **Upgrade effect**: an equal post is published one more time under v2 (E39). A reply with another `timestamp` also gives a new member, under each version (E38). A scheduled post that is already known uses no new daily post (E43).
- **Equal texts**: after AC7, `profile_username` and `nickname` have the same text in each of the two catalogs. Both are display names.
- **Privacy**: the brief names one real display name and one real handle. No L1 file repeats them.
