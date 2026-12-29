# L1 contract

Lane: full (live-provider path that causes charges, stored evidence of two mapper versions, protected test files).

Status: before the plan gate. A text with the mark (Qn) has the recommended answer to question n of `implementor/L1-plan-notes.md`. An answer that differs changes the text.

base: set by the coordinator at implement time, after the S28 merge and after M2 part B. "Installed" means the state at that base. Line numbers are of `d5cf0e3d`.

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
- **Pending**: a 202 reply with a snapshot ID, or a progress reply with `starting` or `running`.

## Acceptance criteria

### AC1 — The handle (L1 §R1)

- v2 reads the handle from `account_id`. The field assertion `handle` of the account has the locator `$[0].account_id`.
- A present `account_id` is a text in the handle form and equals the URL handle with the same letter case (Q3). Any other present value gives `discovery_identity_conflict`.
- An absent or null `account_id` gives the assertion `handle` with the state `not_returned` and no value. The post is published. The URL handle is not stored as the handle. (Q2)
- `profile_username` and `profile_url` cause no conflict, for each value and type. (Q4)
- `url` is accepted with the path form `/@<handle>/video/<post_id>` and `/@<handle>/photo/<post_id>`. The value of `post_type` has no effect. (Q5)
- Each other check of the installed mapper, and its order, does not change.

### AC2 — Two versions (L1 §R2)

- The version of the installed mapper class is `v2`. No code writes a new derivation with the key v1.
- The upgrade and each read change no stored row: no derivation, assertion, metric, publication, plan, issue or history row of v1.
- A quarantined v1 observation stays quarantined. No code maps it again.
- A task that is open at the upgrade continues. An observation that has no derivation is mapped by v2.
- The first task after the upgrade with an equal query and equal limits has the history reason `retrieval_or_processing_context_changed` and the decision `retrieve`.

### AC3 — Fixtures (L1 §R3)

- The files of `tests/fixtures/s27` do not change, and their tests pass.
- Each new test row for v2 comes from row R. No file holds a real handle, name or post text.

### AC4 — No other field, pin or format (L1 §B1)

- The capability entry of the route, its digest `b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982`, `REGISTRY_VERSION` and the format `tiktok-posts-2026-10-23` do not change. (Q1, Q6)
- v2 writes no assertion and no metric for the display name, `profile_followers`, `region`, `is_verified`, `num_share_count` or `timestamp`. (Q1)
- `coverage.unavailable_fields` keeps its installed list. (Q6)

### AC5 — Requests, delay and commitments (L1 §B2, §B3)

- Each HTTP request keeps its own commitment of one declared unit: start, progress and download. (Q7)
- With no `Retry-After`, the delay is 30 seconds after the 202 reply of the start and after `starting` or `running`. It stays 10 seconds after a 202 reply of the download. A valid `Retry-After` (1 to 3600) of the provider is used without a change. A `ready` reply gives no delay. (Q8)
- A task that has no request left while the snapshot is pending ends with `failure` and the code `request_limit_reached`. It sends no more request, and each commitment stays.

### AC6 — Documents (L1 §R1, §R2, §Facts)

- The documents of the table "Documents" have the new text. A sentence about v1 names v1.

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
| E17 | C6.5 | Each terminal file of `tests/fixtures/s27` with a v1 derivation: restore, migrate, read the task, its plan and its publication | The rows of `derivations`, `field_assertions`, `metric_observations` and `knowledge_publications` are equal before and after | AC2, AC3 |
| E18 | C6.5 | An installed v1 publication with the handle `example`, then a second task T with an equal query after the upgrade, reply row R | The history reason is `retrieval_or_processing_context_changed`. The task publishes one new member. The v1 publication reads as before, `available` | AC2 |
| E19 | C6.5 | E18, then a third equal task | `no_usable_update`, `unchanged_members` 1, reason `freshness_policy_unconfigured` | AC2 |
| E20 | C6.5 | An observation of v1 that is quarantined with `discovery_identity_conflict`; then a new task T with row R | The old observation and its issue do not change; it gets no derivation. The new task is Published | AC2 |
| E21 | C6.4 | The process stops after the evidence commit and before the canonical commit, with v1. The saved row has `profile_username` `"example"` and no `account_id`. The task continues after the upgrade | Published with the key v2. `handle` is `not_returned`. No new request. The history row of the task keeps the key v1 | AC2 |
| E22 | C2.9 | `waiting-snapshot` of `tests/fixtures/s27`, replies `ready` and row R | Published with the key v2. The snapshot is downloaded one time. No second POST | AC2, AC3 |
| E23 | C2.9 | Task with the approved target `https://www.tiktok.com/@example`, `9876` and a detail kind of S28; row R, then a detail reply | The detail step is selected and has the result `field_observed` | AC1 |
| E24 | C2.9 | E23 with `account_id` absent | Step 2 is `stopped` with `approved_profile_not_discovered`. One request. The post is published | AC1 |
| E25 | C2.9 | E23 with the approved target `@Example` and row R | Step 2 is `stopped` with `approved_profile_not_discovered` (installed: the comparison uses the letter case) | AC1 |
| E26 | C5.1 | The capability entry and its digest after the change; a schedule that was activated before the upgrade | The digest equals the literal of AC4. The due occurrence is admitted and starts; no `source_capability_changed` | AC4 |
| E27 | C5.5 | The mapper and collector on row R, compared with the capability entry | The fields are a subset of `author_account`, `caption`, `handle`, `published_at`; the metrics are the four installed definitions; `unavailable_fields` is `[]` | AC4 |
| E28 | C5.5 | `profile_username` absent; `account_id` absent | `unavailable_fields` is `["profile_username"]`; then `[]`, and the missing handle shows as `handle`, `not_returned` in `missing_fields` | AC4 |
| E29 | C6.1 | Replies 202, `running`, `ready`, row R, with no `Retry-After` | Four requests, four commitments, 4 units outstanding. The not-before time is 30 s after each of the first two replies and 0 s after `ready` | AC5 |
| E30 | C2.7 | E29 at 29 s and at 30 s after the 202 reply; a 202 reply of the download, at 9 s and at 10 s | At 29 s and at 9 s: `provider_retry_not_due`, no request, no commitment. At 30 s and at 10 s: one request | AC5 |
| E31 | C3.3 | `Retry-After`: `1`; `3600`; `0`; `3601`; `soon`; empty text | 1 s; 3600 s; the other four give `provider_operation_ambiguous` and no more request (installed) | AC5 |
| E32 | C6.5 | A snapshot that is pending before the upgrade with a saved not-before time of 10 s | The saved time is used without a change. The next pending reply gives 30 s | AC5 |
| E33 | C2.4 | `max_requests` = 3; replies 202, `running`, `ready` | `failure` with `request_limit_reached`. Three requests, 3 units outstanding, no publication, no download. One more run of the worker sends nothing | AC5 |
| E34 | C2.4 | `max_requests` = 4; replies of E29 | Published with four requests | AC5 |
| E35 | C4.1 | Each row of the table "Documents" | The file has the new text and does not have the old text | AC6 |
| E36 | C4.3 | `git grep` for `keyword:v1`, `returned username` and `ten seconds` in `docs`, `GLOSSARY.md` and the `AGENTS.md` files | Each hit is a sentence that names v1 as the earlier version, or no hit | AC6 |

## Documents

| File | Installed text | New text states |
| --- | --- | --- |
| `docs/source-integrations.md:136` | "an HTTPS TikTok URL and any returned username that are consistent" | The URL has the video or photo form, and a returned `account_id` equals its handle. `profile_username` is the display name and is not compared |
| `docs/source-integrations.md`, section of the route | "If Retry-After is absent, the delay is ten seconds." | 30 seconds before a progress request and ten seconds before a new download request. A task that has no request left while the snapshot is pending ends with no result, and its commitments stay |
| `docs/source-integrations.md:119` | "There is no live receipt for this route." | A probe of 2026-12-29 returned five rows. It published no post, because v1 compared the display name. No live receipt of v2 exists |
| `docs/source-integrations.md`, end of the section | (no text) | The mapper versions: what v1 and v2 read as the handle; v1 results stay |
| `docs/tasks.md`, "Gated live on-demand keyword tasks" | "The actual mapper is `brightdata-tiktok-keyword:v1`." | v2 is the actual mapper. Results before L1 name v1 |
| `docs/costs.md`, "Deferred live source commitments" | "GET attempts for progress or download also get independent conservative commitments." | The same rule, and: a result with N requests holds N units, also if the provider charges one record. Final evidence settles the difference |
| `docs/adr/0014-…` | (rule of the commitment) | No change (Q7) |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | (no handle rule) | `account_id` is the handle, `profile_username` is a display name, and a change of the meaning needs a new mapper version. Needs the approval of the owner |

## Interfaces touched

- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: `TikTokKeywordMapper.version`, the handle and URL checks of `normalize`, and the default of `Retry-After` in the collector. No signature changes.
- No database table, API route, client file, cost record, capability entry or configuration key changes.

## Existing tests that change

Each file is protected. The owner approves the exact edits. The list is measured on a scratch copy that has S28 and the change.

| File | Test or helper | Edit |
| --- | --- | --- |
| `tests/test_live_discovery.py:76-79` | helper `post()` | Add `account_id` `"example"`; `profile_username` becomes `"Example Studio"`. 13 test files of the S28 branch import the helper. They need no edit for it, except the files below |
| `tests/test_live_discovery.py` | `test_minimal_schema_and_conflicting_records_…` | The value `post(profile_username='other')` becomes `post(account_id='other')` |
| `tests/test_live_discovery.py:321` | `test_unknown_capture_prevents_false_fresh_reuse_…` | `…:v1` becomes `…:v2` |
| `tests/test_live_discovery.py` | `test_pending_snapshot_resumes_…` (two waits), `test_pending_response_bytes_…` (one), `test_download_202_…` (the first of two) | Wait 30 s in place of 10 s (Q8) |
| `tests/test_live_schedules.py:166,227` | `test_pending_snapshot_get_recovery_…`, `test_scheduled_live_work_uses_shared_money_ceiling_…` | Wait 30 s in place of 10 s (Q8) |
| `tests/test_s27_checkpoints.py:126,158` | helper `pending()`, `test_e141_…` | Wait 30 s in place of 20 s (Q8) |
| `tests/test_s27_reads.py`, S28 line 598 | `test_e220_the_retired_column_…` | Wait 30 s in place of 20 s (Q8) |
| `tests/test_s27_avoidance.py:31` | helper `broad()` | `profile_username=handle` becomes `account_id=handle` |
| `tests/test_s27_plans.py:285` | `test_e163_a_post_of_another_account_…` | `profile_username='other'` becomes `account_id='other'` |
| `tests/fixtures/s28/plans.json` | eight plans, read also by `tests/client/s28-plan.test.mjs` | `bounds.bytes` of step 2: 1048351 becomes 1048319, because the row of `post()` is 32 bytes longer |
| `tests/test_source_namespaces.py:34,49` | helper `batches()` | Add `account_id`; the label `…:v1` becomes `…:v2`. The test passes without the edit, but the label is then false |
| `tests/test_source_capability_receipts.py:157` | `test_brightdata_keyword_receipt_and_request_bounds` | Add `account_id`. The test passes without the edit |

No edit: `tests/test_source_capabilities.py`, `tests/fixtures/s27/*`, `tests/client/discovery-values.mjs`.

## Out of scope

- A second page, more than one post, a new provider (L1 §Out of scope).
- The display name, `profile_followers`, `region` and the share count as stored fields. (Q1)
- A new mapping of a quarantined v1 observation.
- A change of the commitment rule, of a price or of a ceiling. (Q7)
- The detail step of S28 and its comparison of the handle.

## Risk flags

- **Order of the build**: after the S28 merge and after M2 part B. The base of this contract does not have S28.
- **Shared files with S28**: `adapters/tiktok_keyword/__init__.py` (S28 adds `usable_credential`), `docs/source-integrations.md`, `docs/tasks.md`, `docs/costs.md`, `tests/test_s27_reads.py`, and the S28 file `tests/fixtures/s28/plans.json`. L1 does not change `bright_data.py`, `capabilities.py`, `catalogs.mjs` or the costs schema.
- **Shared files with M2 part B**: `docs/source-integrations.md` and `docs/costs.md`.
- **Protected files**: the test files above and `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`.
- **Not proved by the probe**: the types of the four counts in a real row (Q9). The installed mapper checks them after the handle.
- **Not known**: which requests the provider charges (Q7), and if a real row can have a `/photo/` URL (Q5).
- **Upgrade effect**: an equal post is published one more time under v2 (E18). A scheduled post that is already known uses no new daily post; the allowance counts the content ID and not the mapper.
- **Privacy**: the brief names one real display name and one real handle. No L1 file repeats them.
