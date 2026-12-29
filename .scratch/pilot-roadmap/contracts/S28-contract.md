# S28 contract

Lane: full (migration, live-provider route, cost contract change, protected AGENTS.md files).

Status: contract after the plan gate and the contract-gap gate. Each question has a decision. The binding decisions are S28-Q1 to S28-Q15 and S28-G-Q1 to S28-G-Q13 in `reviews/S28-constraints.md`. "(S28-Q<n>)" and "(S28-G-Q<n>)" name the decision that a rule follows. "(P<n>)" names a provisional premise. "G<n>" in the edge-case table names a gap of `reviews/S28-contract-gaps.md`.

base: set by the coordinator at implement time. S11, S27 and S29 are installed at that base. "Installed" below means the state at that base.

Source spec: `implementation-roadmap/specs/28-supplementary-detail-route.md`, cited as "S28 §<section>" (§Outcome is "User outcome", §Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S28-A01 to S28-A04). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`. Result rule: `POPOSAL.md:89-99`.

## Objective

A plan step can collect one named kind of supplementary detail evidence for an approved subject within finite cost and request bounds. S28 task-integrates one named route: Bright Data profile and post detail fields (follower count, post metrics, post history window). `tiktok-web` stays unavailable, and oEmbed stays reference-only and supplies no retained facts. (S28 §Outcome, §Scope)

## Definitions used by this contract

- **Detail route**: the new route ID `brightdata-tiktok-detail`. The installed routes `brightdata-tiktok` (supplied-profile lookup) and `brightdata-tiktok-profile` (nickname) stay as they are.
- **Detail kind**: the value of `field` in the pinned `supplementation_policy`. The closed set is `nickname` (installed), `profile_metrics` and `post_history`.
- **Installed pairs** of field and route: (`nickname`, `brightdata-tiktok-profile`), (`profile_metrics`, `brightdata-tiktok-detail`), (`post_history`, `brightdata-tiktok-detail`).
- **Detail policy version**: `supplementary-detail-v1`, for `profile_metrics` and `post_history`.
- **Target**: the approved `profile_supplement` `{profile_url, native_id}`. Its shape and validation do not change.
- **Requested names** of a kind. A metric has its metric definition as its name. (S28-Q3)
  - `profile_metrics`: `brightdata.followers.v1`, `brightdata.following.v1`, `brightdata.likes.v1`, `brightdata.videos_count.v1`. (P1)
  - `post_history`: `author_account`, `post_url`, `published_at`, `brightdata.play_count.v1`, `brightdata.digg_count.v1`, `brightdata.comment_count.v1`, `brightdata.share_count.v1`, `brightdata.collect_count.v1`. (P2)
- **Five post metrics**: the five `brightdata.*_count.v1` names of `post_history`.
- **Kind bound**: 1 for `nickname` and `profile_metrics`; 10 for `post_history`.
- **Record bound** of a detail step: the smaller of the kind bound and the remaining records of the run. The remaining records are the task limit `max_records` minus `records_used` of the run. The step saves this number in `bounds.records` at `selected`. The record bound counts provider rows. `records_used` and the task coverage count saved responses. These are two separate limits. (S28-G-Q9)
- **Planned bound**: the smaller of the kind bound and `max_records` minus 1. The form and the readiness row use it, because no run exists at that time.
- **Canonical profile address**: the result of the installed `_profile_reference`: `https`, the host `tiktok.com`, `www.tiktok.com` or `m.tiktok.com`, one `@handle` part, no port, user or fragment; the query and a trailing slash are ignored. Two addresses agree when their handles are equal, with case. (S28-G-Q1)
- **Mapped record**: one account of `profile_metrics`, or one post of `post_history`, that the mapper accepts.
- **State of a requested name** in a mapped record: `observed` for a valid value; `not_returned` when the key is not in the row; `unavailable` when the key is in the row and its value is null or not valid. One rule applies to all the names of the two new kinds. (S28-G-Q4)
- **Field support**: `{requested, returned, records, fields, unresolved, unsupported}`.
  - `requested` is `bounds.records`. `returned` is the number of rows in the response. `records` is the number of mapped records.
  - `fields` has one item `{name, observed, not_returned, unavailable}` for each requested name, in the order of the definition. The three counts add up to `records`.
  - `unresolved` has one item `{reason, count}` for each reason that occurs, in the reason order of AC5. `returned` is `records` plus the sum of these counts.
  - `unsupported` is the `unavailable_fields` list of the capability entry of the route.
- **Owner constants**: `smi_tasks/supplementation/policy.py` has `DETAIL_NAMES` (policy version, then field, then the ordered requested names) and `INSTALLED_DETAILS` (the installed triples of version, field and route). `smi_tasks/plans/codes.py` has `DETAIL_FIELDS`, `DETAIL_ROUTES`, `FIELD_SUPPORT_STATES`, `UNRESOLVED_REASONS`, `SUPPORT_NAMES` and `UNSUPPORTED_NAMES`.
- **Fakes**: `boundary`, `configured`, `target` and `profile` of `tests/test_supplementation.py`; `post` and `enabled` of `tests/test_live_discovery.py`; `Live`, `work` and `interrupt` of `tests/s27_support.py`; `FakeTransport` of `tests/test_bright_data.py`. New helpers go in the new file `tests/s28_support.py`. No test calls a live provider.
- **Base replies** of the rows: the broad reply `(200, [post()])`; the target `https://www.tiktok.com/@example` with the native ID `9876`.
  - `PM`: `(200, [{"id": "9876", "account_id": "example", "url": "https://www.tiktok.com/@example", "followers": 100, "following": 3, "likes": 20, "videos_count": 2}])`.
  - `PH(n)`: `(200, rows)` with n rows. Row i has `post_id` `800<i>`, `profile_id` `9876`, `profile_url` equal to the target URL, `url` `https://www.tiktok.com/@example/video/800<i>`, `create_time` `2026-09-01T12:00:00Z`, `play_count` 10, `digg_count` 5, `comment_count` 2, `share_count` 1, `collect_count` 0.
- **Refused detail result** of a row: the step is `stopped`, `source_failure`, `response_not_eligible`, `source_failed`; `field_state` and `field_support` are null; the broad member publishes; the task ends `partial_update` with the failure phase `ingestion` and the code `normalization_failed`; `records_used` 2; `published_members` 1.

## Provisional premises

The Bright Data row of S05 does not exist, because U1 is not granted. P1 to P4 come from the installed adapter, its mapper, its fixtures and the redacted receipt `.scratch/brightdata-source-readiness/api-retry-2026-10-12T092701Z.json`. When the probe row exists, compare each premise with it and change the named rows. A change of the requested names needs a new policy version (AC2).

| Premise | Provisional text | Installed evidence | Rows that change |
| --- | --- | --- | --- |
| P1 | The profile dataset returns `followers`, `following`, `likes` and `videos_count`. | `BrightDataTikTokMapper._profile`; receipt, first request | AC1, AC4, AC6, E1, E2, E20, E40, E41, E60 |
| P2 | The posts dataset returns `post_id`, `profile_id`, `profile_url`, `url`, `create_time` and the five post counts. | `BrightDataTikTokMapper._post`; receipt, second request | AC1, AC4, AC6, E1, E3, E21, E42 to E50, E61 |
| P3 | The posts dataset accepts the object body with `input`, `num_of_posts`, `limit_per_input` and `custom_output_fields`. | `fetch_profile_field` and the keyword request use this body; `fetch` sends `num_of_posts` in an array body | AC4, E21, E22 |
| P4 | A response fits in 262,144 bytes. | `_MAX_RESPONSE_BYTES`; receipt: 21,974 and 40,211 bytes with no output filter | AC1, AC4, E24, E25 |

Two premises of the plan are now rules and are not provisional. P5: the order and the completeness of the returned posts are not established, and no text states them (S28-Q6). P6: the step reserves one unit for each requested record, and the final charge is unknown (S28-Q7).

## Acceptance criteria

### AC1 — Capability entry (S28 §Owners, S28-A04)

- `capabilities.entries()` has 12 entries. The new entry `brightdata-tiktok-detail` is directly after `brightdata-tiktok-profile`. (S28-Q2)
- Its material values are: operations `profile_field_supplement`; platform `tiktok`; native namespace `tiktok:public`; fields `author_account`, `post_url`, `published_at`; unavailable fields `account_equivalence_unestablished`, `biography`, `caption`, `comparison_grade_post_history`, `nickname`; metrics: the nine definitions of the two kinds in ascending order; time semantics published `returned`, captured `unknown`, measured `unknown`; limits `max_requests` 1, `max_records` 10, `max_response_bytes` 262,144; policy basis `manifest`; task integration `task_supplementation`; `acquires_task_records` true; supplement `{field: "profile_metrics|post_history", subject: "account", billing: "shared_cost_scope_with:brightdata-tiktok-keyword", parent_scope: "original_run_remaining", policy_version: "supplementary-detail-v1"}`. (P1, P2, P4)
- Its entry digest is `5c56354655c164e6a252cbc3d1ad74969a1e86990c9344d29b3bc0824d004160`, and `BASELINE_DIGESTS` holds it.
- `REGISTRY_VERSION` stays `source-capabilities-v1`. The other 11 entries and their digests do not change. `tiktok-web`, `tiktok-oembed` and `brightdata-tiktok` stay `not_task_integrated`.

### AC2 — Policy and approved scope (S28 §Owners, §Invariants)

- `SupplementationPolicy` keeps its six keys, their order and their defaults. `field` accepts the three detail kinds. A policy with `profile_metrics` or `post_history` is valid only with a version that `DETAIL_NAMES` has for this field. At this time that is `supplementary-detail-v1`. `nickname` accepts each version text of 1 to 100 characters, as at the base. Each other value gives `invalid_supplementation_policy`. (S28-Q11)
- A change of the requested names needs a new version in `DETAIL_NAMES`. The old version stays in it, and `validate` accepts it. Only the triples of `INSTALLED_DETAILS` can run. An approval under another version stops with `capability_unavailable` before a detail request. A stored field support is read with the names of its own version, which is `estimate.policy_version` of the step. (S28-G-Q5)
- The saved proposal pins the policy and the target in the installed scope keys `supplementation_policy` and `profile_supplement`. The human approval of the scope digest covers both.
- A form, a JSON body, an agent tool, a model or a source value cannot set `field`, `route` or `version`. The only tool that saves a proposal is `enrichment.propose`, and its input schema has none of these keys.
- One task has at most one detail step, in position 2, and the step collects one kind. A second kind needs a second proposal, approval and task. (S28-Q1)
- `check_steps` compares the `field` of a proposed detail step with the approved policy field. A difference gives `step_field_not_approved`.

### AC3 — Select the detail step (S28 §Invariants, S28-A01)

- The detail step stays step 2, with the kind `detail`, the purpose `fill_missing_field`, the `field` and `route` of the policy and the namespace `tiktok:public`. The step states, the legal moves, the transaction phases and `broad-detail-plan-v1` do not change.
- The step starts only after the canonical commit of the broad evidence. The installed checks run in their installed order, with the comparison of AC7. A policy whose version, field and route are not a triple of `INSTALLED_DETAILS` stops with `capability_unavailable`. For `nickname` this check ignores the version.
- The worker registers the detail mapper only for an installed triple. Thus a policy route that is equal to the broad route causes no second registration.
- `bounds` from `selected` is `original_run_remaining` with 1 request, 1 page, the record bound and the remaining bytes of the run. The request body, the cost commitment and `bounds.charge_units` use the saved `bounds.records`, also after a second worker takes the task.
- When the remaining bytes are 0, the step stops with `byte_limit_reached` and no request. When they are 1 or more, the step sends the request with this number as the strict byte bound.
- A detail step never increases a limit of the task, and it makes at most one HTTP request.
  - Amendment S28-D8: two workers that run one approved task at the same time give one detail HTTP request, one detail cost operation and no duplicate publication member.

### AC4 — One bounded request (S28 §Owners, §Failure, S28-A01)

- `BrightDataTransport.fetch_detail(kind, profile_url, records, token, max_bytes)` sends one `POST https://api.brightdata.com/datasets/v3/scrape` with `format=json`, `include_errors=true`, the strict byte bound and the timeout of 65 seconds. For a 3xx reply, zero requests go to the host of `Location`.
  - Amendment S28-D2: `fetch_detail` can have the optional keyword `names` with the requested names of the approved policy version.
- For `profile_metrics`: the dataset `gd_l1villgoiiidt09ci` and the body `{"input": [{"url": <target URL>}], "limit_per_input": 1, "custom_output_fields": "id|account_id|url|followers|following|likes|videos_count"}`. (P1)
- For `post_history`: the dataset `gd_m7n5v2gq296pex2f5m` and the body `{"input": [{"url": <target URL>, "num_of_posts": <record bound>}], "limit_per_input": <record bound>, "custom_output_fields": "post_id|profile_id|profile_url|url|create_time|play_count|digg_count|comment_count|share_count|collect_count"}`. (P2, P3)
- `max_bytes` is the smaller of 262,144 and the remaining bytes of the run.
- The class `BrightDataDetailCollector` (`adapter_id` `brightdata-tiktok-detail`, `format_version` `brightdata-tiktok-detail-v1`) returns at most one draft for the whole response. It never polls, resumes a snapshot, or starts a second dataset request.
- The draft holds the response body as received, under the source policy. The mapper makes facts only from the requested names. A key that was not requested causes no refusal. (S28-G-Q8)
  - Amendment S28-D9: the last value of a duplicate member name in one JSON object counts, as in the installed nickname decoder. This is a known limit.
- The draft has `captured_at` null and `source_as_of` null. (S28-Q5) Its coverage has these keys: `retrieved_at`; `capture_time` `unknown`; `returned_records` 1 and `returned_records_known` true for a body that is a list, else 0 and false; `eligible_records` 1 when the mapper accepts the response, else 0; `expected_native_id`; `supplementary_field`; `unavailable_fields` `account_equivalence_unestablished`, `biography`, `comparison_grade_post_history`, `nickname`. (S28-G-Q9)
- An empty list for `post_history` gives no draft. The step records its counts (AC6), and the run counts no record for it. (S28-G-Q3, S28-G-Q9)

### AC5 — Identity and namespace (S28 §Invariants, S28-A03)

- `BrightDataDetailMapper` (`detail-v1`) writes only the namespace `tiktok:public`. A handle alone never identifies the subject. (S28-Q4)
- For `profile_metrics`, the response must have exactly one row with no provider error, a `url` that agrees with the target URL, and the target native ID by the installed `_profile_identity`. Each other response is refused as a whole.
- For `post_history`, each row gets the first reason that applies, in this order (the constant `UNRESOLVED_REASONS`):
  1. `provider_error_row`: the row is not an object, or it has a provider error.
     - Amendment S28-D4: a row has a provider error when `error` or `error_code` has a true value, or when `status` is `error`. Null, an empty text and `false` are no error. The key `errors` is an ordinary key that was not requested.
  2. `missing_or_invalid_profile_url`: `profile_url` is not null and has no canonical profile address.
  3. `profile_reference_mismatch`: `profile_url` does not agree with the target URL.
     - Amendment S28-D5: this reason applies only to a returned address. An absent or null `profile_url` goes to reason 4.
  4. `profile_not_corroborated`: `profile_url` is absent or null, and `url` is not a permalink of the target handle, with case, and of `post_id`.
     - Amendment S28-D3: the permalink rule is the installed `_exact_permalink`. The hosts `tiktok.com`, `www.tiktok.com` and `m.tiktok.com` and a query are accepted. `http` and a fragment are not accepted.
  5. `missing_stable_id`: `post_id` is not a stable ID, or neither `profile_id` nor `author_id` is one.
  6. `conflicting_author_ids`: `profile_id` and `author_id` are two different stable IDs.
  7. `author_identity_mismatch`: the author ID is not equal to the target native ID.
  8. `ambiguous_stable_id`: two or more rows that pass the rules 1 to 7 have the same `post_id`. All these rows get this reason.
- A row with no reason is a mapped record. The other rows are unresolved candidates, and the mapped rows stay. (S28-Q13)
- A stable ID is a text or an integer of 1 to 30 ASCII digits. The integer 8001 and the text `8001` are the same ID. `08001` is a different ID.
- When `profile_url` agrees and `url` is not a permalink of the target handle and the post ID, the row is mapped and `post_url` is `unavailable`.
- A response with more rows than the record bound, with 1 or more rows and no mapped record, or that is not a list is refused as a whole. An empty list is refused for `profile_metrics` only.
- The mapper raises only `ValueError` for a refusal.
- No code states that an account or a post of `tiktok:public` is the same as one of `brightdata:tiktok-posts`. A post outside the publication window of the broad query is mapped. (S28-Q6)

### AC6 — Fields, metrics and field support (S28 §Failure, S28-A04)

- Each metric keeps its installed definition and unit, with `measured_at` null. The value rule is the installed `_number`, and the raw value is the decimal text of that number. An unmapped source value is never a fact and never a zero.
- For each name that is not observed, the mapper writes one assertion with the state of the definition above and no value. The field of the assertion is `metric:<provider key>` for a metric, for example `metric:share_count`, and `post_url` or `published_at` for the others.
- `field_state` of the step: (S28-G-Q2)
  - `profile_metrics`: `observed` when one of the four names has an `observed` count above 0, else `not_returned` when a `not_returned` count is above 0, else `unavailable`.
  - `post_history`: the same rule on the five post metrics only. `author_account`, `post_url` and `published_at` do not change it.
  - It is null when the mapper refuses the response.
- `observed` gives the reason `field_observed`. Each other state gives `field_still_unknown`.
- An empty list for `post_history` moves the step from `selected` to `completed` with `field_still_unknown`, the `field_state` `not_returned`, `returned` 0, `records` 0 and each count 0. (S28-G-Q3)
- The step stores the field support in the same transaction as `field_state`: at `returned`, or at `completed` for an empty list. A refused response stores no field support. The nickname step stores its field support with the one name `nickname`.
- An `unsupported` name is never requested, never mapped and never counted as `not_returned`.

### AC7 — Compare the retained support (S28 §Invariants, S28-A03)

- A retained member matches when it is `current` and available, and it holds this evidence for the exact identity, by exact text comparison: (S28-Q9, S28-G-Q6)
  - `profile_metrics`: an observed metric `brightdata.followers.v1` on the account `(tiktok, tiktok:public, account, <native ID>)`. `following`, `likes` and `videos_count` are no match;
  - `post_history`: a content entity of `tiktok:public`, from any route, that has an observed `author_account` equal to that account and at least one observed metric of the five post metrics.
- A post in `brightdata:tiktok-posts` is no match for `post_history`. A member of one kind never matches another kind. A nickname never matches a detail kind.
- The avoidance object, its reasons, their order and the rule of the capture age do not change. A comparison writes no row, and it changes no `captured_at`, `measured_at` or `retrieved_at`.
- A match stops the step with `field_already_supported` at any age. The class is `sufficient_fresh` for a fresh capture and `low_marginal_value` for a stale or an unknown one.

### AC8 — Stop and never retry (S28 §Failure, S28-A02)

The checks run in the order of this table.

| Response or fault | Reason | Source outcome | Stop class |
| --- | --- | --- | --- |
| each `Exception` that the transport raises after the dispatch, a timeout and a wrong content type included | `source_failure` | `provider_operation_ambiguous` | `response_unknown` |
| the strict byte bound is reached, with any HTTP status | `source_failure` | `response_byte_bound_reached` | `hard_bound_exhausted` |
| HTTP 202 | `source_failure` | `provider_pending_unresumed` | `response_unknown` |
| each other HTTP status that is not 200, a redirect included | `source_failure` | `source_http_failure` | `source_failed` |
| the payload cannot be saved | `source_failure` | `evidence_not_saved` | `source_failed` |
| the mapper refuses the response | `source_failure` | `response_not_eligible` | `source_failed` |

- No exception of the transport leaves `run_one`.
- After a dispatch, no later execution of the task sends the request again. A restart after a dispatch with no saved response stops with `cost_operation_in_flight_or_uncertain` and the class `response_unknown`.
- A new task with its own approval and its own cost admission can send the request after such a result. Its plan shows the earlier result in `earlier_unknown` (AC11). (S28-G-Q7)
- No 202 handle is stored in the plan, polled or resumed. (S28-Q8)
- Each stop keeps the broad evidence, its publication and the cost commitment. The provider requests of the task are exactly the broad request and at most one detail request with the URL and the dataset of AC4.
- The task outcome follows the installed rule: (S28-G-Q10)
  - `source_failure` from the collector (rows 1 to 4) or from a failed save: `partial_update`, phase `collection`, code `supplementary_source_failure`.
  - `source_failure` from a refused response: `partial_update`, phase `ingestion`, code `normalization_failed`.
  - each other stop reason: `usable_update` and no failure.
- S28 adds no reason, no source outcome, no stop class and no task failure code.

### AC9 — Cost scope and admission (S28 §Owners, §Invariants, S28-A01)

- `configure_route('brightdata-tiktok-detail', …)` accepts only `max_units` 10 and only a `provider_reported` scope of the provider `brightdata`, service `tiktok-keyword`, unit `declared-record-bound`. Each other value gives `unsupported_cost_route_contract`. (S28-Q7)
- The CHECK of `cost_route_controls` allows 10 units for `x-recent-search` and `brightdata-tiktok-detail`, and 1 unit for each other route.
- The binding must have the same scope as the binding of the broad route. Else the step stops with `shared_cost_configuration_required`.
- One detail request is one deferred operation with the method `brightdata-tiktok-detail-http-v1` and the request ID `task:<task_id>:detail:<checkpoint digest>`. Its commitment is the saved `bounds.records` in units. `bounds.charge_units` is this number as text.
- The commitment stays outstanding until an explicit final reconciliation. No count of returned rows settles it.
- Two tasks with one target can each send one detail request. No lock joins them. The ceiling of the scope bounds the spend.
- The nickname request keeps its method, its request ID and its one unit.

### AC10 — Storage and migration (S28 §Data)

- `acquisition_plan_steps` gets one nullable column `field_support jsonb`, by `ALTER TABLE … ADD COLUMN IF NOT EXISTS` and in the `CREATE TABLE` text. A second migration changes nothing. No row is backfilled. No table is added. (S28-Q12)
- A detail step with a stored `field_state`, or in the state `completed`, and with a null `field_support` reads as `legacy_unrecorded`. This includes an imported step from before S27 that the S28 worker completes from its saved response.
- Queued tasks and waiting tasks from before S28 run with no refusal, with their pinned policy and digest. An active schedule from before S28 runs with no refusal while the configured policy does not change.
- A change of the configured detail policy, also between `profile_metrics` and `post_history`, stops each active live schedule at its next tick with `live_schedule_route_configuration_changed`, until a person activates it again. (S28-G-Q11, S28-G-Q13)
- After the first cost binding of the detail route, the migration of a build before S28 fails on the CHECK of `cost_route_controls` and changes no row. The documents state that a rollback to such a build is not possible after this binding.
- The plan tables hold no source text, metric value, post ID, post address, publication time, provider handle, credential or amount of money.
- `repr`, `str` and `vars` of the collector and of the transport, each exception text, the run checkpoint, the task progress and the observation coverage hold no token and no `snapshot_id`.

### AC11 — Reads (S28 §UI)

- Each step of `AcquisitionPlan.read` and of TR2 has two new keys, `field_support` and `earlier_unknown`, directly after `source_outcome`.
- `field_support` is null for a broad step, and for a detail step with a null `field_state` that is not `completed`. Else it is `{state, requested, returned, records, fields, unresolved, unsupported}`. The closed set of `state` is: `recorded`; `no_rows_returned` when `returned` is 0; `legacy_unrecorded` with the six other keys null.
- `earlier_unknown` is null for a broad step and for a `nickname` step. For the two new kinds it is a count from 0 to 100: of the 100 newest earlier tasks of the workspace with the same approved native ID, those with the same policy field and a detail step with the stop class `response_unknown`. The read calculates it. No row stores it. (S28-G-Q7)
  - Amendment S28-D6: "earlier" is the order of (`submitted_at`, task ID). The read takes the 100 newest earlier tasks with the same native ID, and then counts those with the same field and the stop class `response_unknown`.
- The AR2 proposal read does not have this count, because it needs a new read. A person sees it in the plan after the approval. `docs/tasks.md` and `docs/user-guide.md` state this. (S28-G-Q13)
- The counts say what the response gave. `available_count` says what evidence is available now.
- A stored `field_support` that is not readable shows as the unreadable marker for this key only. The read gives 200.
  - Amendment S28-D7: it is readable only when `requested` is the saved record bound of the step and at least 1, `returned` is at most `requested`, and `unsupported` is the list of the capability entry of the route. A null or unreadable `bounds` skips the comparison with the bound.
- The reads make no request, and they show no metric value, post ID or post address.
- `/api/v1` gets no new route. `GET /source-capabilities` returns the 12 entries.

### AC12 — Screens (S28 §UI)

- T1 shows the detail step with its field, route, bounds, state, reason, stop class, source outcome, field support and `earlier_unknown`, in EN and KO. The order of the lines is the key order of AC11.
  - Amendment S28-D1: the lines of a step keep the installed order (`purpose` after `namespace`). The new members come directly after `source_outcome`, and "the key order of AC11" applies to the new members only.
- Each value that a producer can write has a catalog text in EN and KO. The maps and their owner sets are:

| Catalog prefix | Owner set |
| --- | --- |
| `task.planField.` | `codes.DETAIL_FIELDS` |
| `task.planRoute.` | the two keyword routes and `codes.DETAIL_ROUTES` |
| `task.planFieldSupport.` | `codes.FIELD_SUPPORT_STATES` |
| `task.planSupportName.` | `codes.SUPPORT_NAMES`: each requested name of each version, and `nickname` |
| `task.planUnsupportedName.` | `codes.UNSUPPORTED_NAMES`: the unavailable fields of the two detail routes |
| `task.planUnresolved.` | `codes.UNRESOLVED_REASONS` |
| `discovery.supplementationField.`, `discovery.supplementationRoute.` | `codes.DETAIL_FIELDS`, `codes.DETAIL_ROUTES` |

- An unknown name shows the installed unknown text.
- The EN text of `task.planField.post_history` is `Posts that the source returned (not a complete history; posts can be outside the publication window)`. The EN text of `task.planFieldSupport.no_rows_returned` is `The source returned no posts. This does not show that the account has no posts.` The KO texts have the same meaning. (S28-Q6, S28-G-Q3) The EN text of the route `brightdata-tiktok-detail` is `Bright Data TikTok read of profile counts or posts`. No new T1 text holds a code word, for example `detail`.
- The A1 proposal card shows the `field` and the `route` of the policy with the `discovery.supplementationField.` and `discovery.supplementationRoute.` texts, and not with raw codes. (S28-Q15)
- The discovery page shows the two new fields and the new route of a recorded authority with catalog texts.
- The conversation catalog gets `conversation.sourceField.share_count`, `.following` and `.videos_count`. The text of `followers` changes from `Follower list` to `Follower count` in the conversation catalog and in the graph catalog, and in KO from `팔로워 목록` to `팔로워 수`.
- The proposal form is English server text. It shows its two target inputs for each configured policy, with exactly one of these sentences. `<n>` is the planned bound. (S28-Q15)
  - `nickname` with its installed route: the installed sentence, with no change.
  - `profile_metrics`: `Optional profile counts: approve one exact profile URL and stable native ID. The plan requests one profile record with the follower, following, like and video counts. The returned identity must corroborate this target. Account equivalence remains unestablished.`
  - `post_history`: `Optional post history: approve one exact profile URL and stable native ID. The plan requests the posts of this profile. The record bound is <n>. The posts can be outside the publication window, and the list is not a complete history. The returned identity must corroborate this target. Account equivalence remains unestablished.`
  - a new kind with a planned bound of 0: `The configured limits leave no record for a detail request. The plan makes no detail request.`
  - a policy that is not an installed triple: `The configured detail kind and route are not an installed pair. The plan makes no detail request.`

### AC13 — Publication before use (S28 §UI, §Invariants)

- The detail observation belongs to the original run, attempt and publication, as one member. An answer, a campaign comparison, the graph and a search use it only after the publication commit.
- A metric of this route and a metric of the keyword route have different definitions. No reader compares them as one metric. The readers are: the campaign comparison (`smi_campaigns/comparison.py`, which compares no metric value), the engagement method (`smi_monitoring/engagement/method.py`, which reads only `like_count` of recent X windows), the discovery selection (`smi_tasks/discovery/selection.py`, which reads only the broad sample of the run) and the knowledge search (`smi_knowledge/queries`, which returns each metric with its definition).
- After a withdrawal, the readers show the installed source-free placeholder. The step keeps its decision and its counts, and `available_count` is 0.

### AC14 — Result rule (POPOSAL.md:89-99; S28 §UI)

TR2 and T1 state the ten items for each finished detail plan:

| Item | Where |
| --- | --- |
| decision | `result_statement.decision`; the step state, reason and stop class |
| observed population | `result_statement.population`; `requested`, `returned`, `records` and `unresolved` of `field_support` |
| market coverage | `result_statement.market_coverage` = `unknown` |
| source coverage | `result_statement.source_coverage`; `field_support.fields` |
| time window | `result_statement.time_window` with the installed code `publication_window` (the broad query); the text of the field `post_history` |
| metric versions and method versions | the metric definitions in `field_support.fields`; `result_statement.method_versions` |
| evidence | `result_statement.evidence` |
| uncertainty | `result_statement.uncertainty`; `field_support.unsupported` |
| freshness | `result_statement.freshness`; the avoidance reason |
| limits | `result_statement.limits`; the step bounds |

The literal values of `result_statement` for four rows:

| Item | E2 | E3 | E70, second task | E90 |
| --- | --- | --- | --- | --- |
| `decision` code | `plan_completed` | `plan_completed` | `plan_stopped` | `plan_stopped` |
| `decision.data.steps` (state, stop class) | 1 `completed` null; 2 `completed` null | as E2 | 1 `completed` null; 2 `stopped` `low_marginal_value` | 1 `completed` null; 2 `stopped` `response_unknown` |
| `population` | `approved_query_sample`; `brightdata-tiktok-keyword`; subject count 1 | as E2 | as E2 | as E2 |
| `market_coverage` | `unknown` | `unknown` | `unknown` | `unknown` |
| `source_coverage` `requests_used`, `returned_records`, `published_members` | 2, 2, 2 | 2, 2, 2 | 1, 1, 1 | 2, 1, 1 |
| `time_window` | `publication_window`; the two instants of the proposal | as E2 | as E2 | as E2 |
| `method_versions` | plan `broad-detail-plan-v1`; registry `source-capabilities-v1`; selection policy null; value policy `supplementary-detail-v1` | as E2 | as E2 | as E2 |
| `evidence` `support_count`, `available_count` | 2, 2 | 2, 2 | 2, 2 | 2, 2 |
| `uncertainty` | `estimate_not_measurement` | as E2 | as E2 | as E2 |
| `freshness` | `not_compared` | `not_compared` | `capture_unknown` | `not_compared` |
| `limits` `max_requests`, `max_pages`, `max_records` | 10, 10, 10 | 10, 10, 11 | 10, 10, 10 | 10, 10, 10 |

`limits.max_bytes` is the `max_bytes` of the task in each row.

### AC15 — Runtime permission and readiness (S28 §Invariants)

- The detail step uses the installed gates of the route `brightdata_profile`: enabled, provider mode, operation authorization, source-use authorization and credential reference. A missing permission stops the step with `profile_supplementation_authorization_required`. S28 adds no configuration key and no credential. (S28-Q10)
- The credential of a detail request is the profile key, or the keyword key when the profile key is not set. For the two new kinds it must pass the installed credential rule (not blank, at most 4,096 characters, ASCII, no whitespace). Else the step stops with `live_discovery_credentials_required` and the class `capability_unavailable` before the dispatch. The nickname step does not change.
- The `brightdata_profile` row of `/readiness` checks the cost binding of the route of the configured policy when the policy is an installed triple. Else it checks `brightdata-tiktok-profile`. It compares the available allowance with the planned bound of the configured kind (1 for `nickname` and `profile_metrics`), and not with the 10 units of the binding.
- For a policy that is not an installed triple, readiness adds no code. The proposal form shows the sentence of AC12, the A1 card shows the texts of the field and the route, and the step stops with `capability_unavailable`.
- In the source capability read, `brightdata-tiktok-detail` has the facets of `brightdata_profile` only when the configured policy is an installed triple of this route. Else its configuration is `not_configured`, its permission `unrecorded`, its access and activation `not_applicable`, with no missing prerequisite. When the configured policy is an installed triple of the detail route, `brightdata-tiktok-profile` has these values. The facets follow the configured policy only. A task with an older pinned policy can still use the other route. `docs/source-integrations.md` states this.
- No read or document states that live access exists. In the reads, `access` of the two detail routes is `unknown` or `not_applicable`, and `live_acceptance` of `brightdata_profile` is `unverified` or `not_applicable`. In the documents of AC16, no active sentence that names the detail route has one of these phrases: `live access is verified`, `access is verified`, `live-ready`, `is ready for live use`, `verified live`, `accepted live`.

### AC16 — Documents (S28 §Data)

Each document states its key phrases:

| Document | Key phrases |
| --- | --- |
| `docs/tasks.md` | `profile_metrics`; `post_history`; `supplementary-detail-v1`; `field_support`; `legacy_unrecorded`; `no_rows_returned`; `earlier_unknown`; `after the approval`; `The record bound is a second, separate limit`; `can each pay for one detail request of up to 10 units`; `not a complete history` |
| `docs/source-integrations.md` | `brightdata-tiktok-detail`; `BrightDataDetailCollector`; `BrightDataDetailMapper`; `stored as received`; `the capture time is unknown`; `follow the configured policy only` |
| `docs/costs.md` | `brightdata-tiktok-detail`; `brightdata-tiktok-detail-http-v1`; `max_units=10`; `up to 10 units`; `No rollback to a build before S28` |
| `docs/data-model.md` | `field_support` in the ERD block and in the table text; the two routes with 10 units |
| `docs/development.md` | the three values of `offline.supplementation.field`; `supplementary-detail-v1`; `not an installed pair` |
| `docs/user-guide.md` | `profile_metrics`; `post_history`; `activate each live schedule again`; `after the approval`; `No rollback to a build before S28` |
| `docs/local-review.md` | `field_support`; `earlier_unknown`; the form sentence for each kind |
| `docs/architecture.md` | `brightdata-tiktok-detail` |
| `docs/roadmap.md` | `S28`; `no live readiness` |
| `docs/functional-requirements.md` | `supplementary detail` |
| `docs/adr/0016-explicit-bounded-profile-supplementation.md` | `supplementary-detail-v1` |
| `docs/adr/0028-finite-acquisition-plans.md` | `can each pay for one detail request of up to 10 units`; `field_support` |
| `GLOSSARY.md` | the terms `Detail kind`, `Field support`, `Post history`, `Record bound` |
| `AGENTS.md` of `smi_tasks`, `smi_tasks/plans`, `smi_tasks/supplementation`, `smi_ingestion/adapters`, `smi_costs`, `smi_review`, `smi_review/static/client` | `S28` and the changed interface of the module |

- These active sentences state a nickname-only or a one-unit rule. Each one is edited, and it names the version or the route that it is about: `docs/tasks.md:659,695,707,713,717`; `docs/source-integrations.md:174-191`; `docs/costs.md:304,306,324`; `docs/data-model.md:1789,2186`; `docs/development.md:340`; `docs/local-review.md:608`; `docs/user-guide.md:1428,1640`; `docs/adr/0016-explicit-bounded-profile-supplementation.md:11`; `docs/adr/0028-finite-acquisition-plans.md:26`; `src/smi_tasks/AGENTS.md:28`; `src/smi_tasks/supplementation/AGENTS.md:1,3`; `src/smi_ingestion/adapters/AGENTS.md:15`; `src/smi_costs/AGENTS.md:19,23`; `src/smi_review/AGENTS.md:47`; `src/smi_costs/schema.sql:103`; the docstrings at `src/smi_tasks/supplementation/policy.py:33-47`, `src/smi_tasks/plans/__init__.py:240` and `src/smi_ingestion/adapters/bright_data.py:583-588` (this one stays about the nickname class and names it).
- The line numbers are those of `5ded9548`. The files below `implementation-roadmap/` are planning snapshots and do not change.
- `docs/tasks.md` keeps the heading `## One missing profile nickname` and the sentence part `can each pay for one profile request`, because `tests/test_s27_docs.py` reads them.

### AC17 — Unchanged behaviour (S28 §Scope)

- For a nickname policy, a policy-free scope and an offline scope, these stay equal to the base: the HTTP requests, the scope and execution digests, the reasons, the outcome, the publication members and the cost operations.
- The direct adapter `brightdata-tiktok` keeps its requests, limits, polling and mapping.
- No page, route, form, table or command is retired.

## Edge-case table

The row numbers have gaps. The column "Catalog class" also names the gap that a row closes. Each row uses the base replies and the limits of E2, if it states no other value.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C5.1 | `capabilities.entry('brightdata-tiktok-detail').document()` | the literal values and the digest of AC1 | AC1 |
| E2 | C8.1 | `post()` broad reply, then `PM`, policy `profile_metrics`, limits `max_requests`, `max_pages` and `max_records` 10 | task `usable_update`; HTTP requests 2; steps `completed`, `completed`; reason `field_observed`; 2 publication members; the detail member has 4 metrics (100, 3, 20, 2) of the account `9876` in `tiktok:public` and no `nickname` | AC3, AC5, AC6, AC13 |
| E3 | C8.1; G7 | the broad reply, then `PH(10)`, policy `post_history`, limits `max_requests` 10, `max_pages` 10, `max_records` 11, cost ceiling 20 | HTTP requests 2; 1 detail observation; 10 content entities; 50 metrics; `records_used` 2; reason `field_observed`; 2 publication members; coverage `returned_records` 2, `selection_eligible_records` 2, `eligible_records` 2, `admitted_records` 2, `failed_records` 0, `published_records` 2 | AC3, AC4, AC5, AC6, AC13 |
| E4 | C5.1 | the digests of the 11 installed entries and `REGISTRY_VERSION` | equal to the base | AC1 |
| E5 | C5.1 | `task_integration` of `tiktok-web`, `tiktok-oembed`, `brightdata-tiktok` | `not_task_integrated` for each | AC1 |
| E6 | C3.5 | policy field `caption`; `Profile_Metrics`; `profile_metrics ` with a space; `''`; null; `["post_history"]` | `invalid_supplementation_policy` for each | AC2 |
| E7 | C2.9 | `profile_metrics` with the version `missing-nickname-v1`; TOML `[offline.supplementation]` with only `field = "profile_metrics"` | `invalid_supplementation_policy` for each | AC2 |
| E8 | C2.9; G28 | the pairs (`post_history`, `brightdata-tiktok-profile`), (`nickname`, `brightdata-tiktok-detail`), (`profile_metrics`, `tiktok-web`), (`profile_metrics`, `tiktok-oembed`), (`profile_metrics`, `brightdata-tiktok`), (`profile_metrics`, `brightdata-tiktok-keyword`), (`post_history`, `offline-keyword-json`) | detail `stopped`, `capability_unavailable`; HTTP requests 1; the broad member publishes; `usable_update`; no `offline_input_unavailable`, for each | AC2, AC3 |
| E9 | C6.1 | the serialized scope and execution digest of a nickname policy and of a scope with no policy | equal to the base | AC2, AC17 |
| E10 | C2.1 | the server form `POST /proposals` with the extra keys `field`, `route`, `num_of_posts`; with the key `supplementation_policy` | the installed `invalid_form` refusal, status 422; no proposal row, for each | AC2 |
| E11 | C6.9 | the same proposal request ID, with the operator policy changed from `profile_metrics` to `post_history` | `proposal_request_conflict`; no second row | AC2 |
| E12 | C6.5; G33 | an approved proposal with `profile_metrics`, then the operator configures `post_history` before the submission and before the run; an approved `nickname` proposal, then the operator configures `post_history` | the first task runs with the pinned `profile_metrics`, and no request goes to the posts dataset; the second task sends the nickname request, and the facets of `brightdata-tiktok-profile` are `not_configured` and `not_applicable` | AC2, AC15 |
| E13 | C5.1 | `check_steps` with the detail `field` `post_history` on a task with `profile_metrics`; with `profile_metrics` | `step_field_not_approved`; `authorized` | AC2 |
| E14 | C2.4 | `check_steps` with two detail steps (`profile_metrics` and `post_history`) | `invalid_acquisition_plan_steps` | AC2 |
| E15 | C2.9 | detail policy and no `profile_supplement` | detail `stopped`, `profile_target_not_approved`; HTTP requests 1 | AC3 |
| E16 | C2.9 | an active live schedule that was activated with the present detail policy | the broad step runs; detail `stopped`, `profile_target_not_approved`; the daily post allowance counts only the broad post | AC2, AC3 |
| E17 | C2.9 | an `offline-keyword-json` task with a detail policy | no detail step; `value_policy` is the copy | AC3 |
| E18 | C2.1 | the broad reply has the native ID `5555` | detail `stopped`, `approved_profile_not_discovered`; HTTP requests 1 | AC3 |
| E19 | C2.7 | expected value 0; expected 1 and minimum 2 | `insufficient_information_value`; HTTP requests 1 | AC3 |
| E20 | C8.2 | E2, the second HTTP request | the literal URL, query, headers and body of AC4 for `profile_metrics`; one `Authorization` header; no token in the body | AC4 |
| E21 | C8.2 | E3, the second HTTP request | the literal body of AC4 for `post_history` with `num_of_posts` 10 and `limit_per_input` 10 | AC4 |
| E22 | C2.2 | `post_history` with `max_records` 2; 4; 10; 11; 100 | record bound 1; 3; 9; 10; 10; the request, `bounds.records` and `charge_units` have the same number | AC3, AC4 |
| E23 | C2.2 | `max_records` 1; `max_pages` 1; `max_requests` 1 | detail `stopped` with `record_limit_reached`; `record_limit_reached`; `request_limit_reached`; HTTP requests 1 | AC3 |
| E24 | C2.7; G9 | remaining bytes 300,000; 262,144; 5,000; 20; 1; 0 | read limit 262,144; 262,144; 5,000; 20; 1. With 20 and 1 the reply `PM` gives `response_byte_bound_reached`, `hard_bound_exhausted`, HTTP requests 2. With 0: `byte_limit_reached`, HTTP requests 1 | AC3, AC4 |
| E25 | C2.7 | a detail body of one byte below the read limit; equal to it; above it | mapped; `response_byte_bound_reached`; `response_byte_bound_reached` | AC4, AC8 |
| E26 | C3.4 | target URL with `..`, a query, a port, a second path part, the host `m.tiktok.com` | `invalid_profile_supplement_scope` for each | AC2 |
| E27 | C4.8; G38 | E2, E90 and E92: each stored row, each API body and each log line of the run; `repr`, `str` and `vars` of the collector and of the transport; each exception text; the run checkpoint, the task `progress` and the observation coverage | the token is absent; after E90 the `snapshot_id` is absent | AC4, AC10 |
| E40 | C3.5; G14 | `PM` with `followers` 0; `"250"`; `"00100"`; -0; 9223372036854775807; -1; 1.5; true; null; `"1,000"`; `"1e3"`; full-width `"１００"`; 9223372036854775808; 10**30; key absent | observed 0; 250; 100 with the raw value `100`; 0; 9223372036854775807; then `unavailable` for the next 9; `not_returned`. No case gives a zero that the source did not return | AC6 |
| E41 | C2.4 | `PM` with all four metrics absent; with all four invalid | `completed`, `field_still_unknown` with `field_state` `not_returned`; the same with `unavailable`; `usable_update` | AC6 |
| E42 | C3.5 | `PH(3)`, row 1 without `share_count`, row 2 with `share_count` `"x"` | `field_support` item `{name: "brightdata.share_count.v1", observed: 1, not_returned: 1, unavailable: 1}`; reason `field_observed` | AC6 |
| E43 | C1.4; G4 | `PH(2)`, row 1 with `profile_id` `09876`; `9876 ` with a space; full-width `９８７６`; the integer 9876 | `author_identity_mismatch`; `missing_stable_id`; `missing_stable_id`; mapped. Row 2 is mapped in each case | AC5 |
| E44 | C3.5; G7, G34 | `PH(4)`, one row with `profile_id` `5555`; one with `author_id` `9876` and `profile_id` `5555`; one with no `profile_id` and no `author_id` | unresolved `author_identity_mismatch`; `conflicting_author_ids`; `missing_stable_id`; the fourth row is mapped. `field_support`: `returned` 4, `records` 1, `unresolved` `missing_stable_id` 1, `conflicting_author_ids` 1, `author_identity_mismatch` 1. The coverage values of E3 | AC4, AC5, AC6 |
| E45 | C3.5 | `PH(2)`, row 1 with `profile_url` `https://www.tiktok.com/@other`; absent with a permalink of `@example`; absent with a permalink of `@other`; absent with a permalink of `@Example`; a value that is not a URL | `profile_reference_mismatch`; mapped; `profile_not_corroborated`; `profile_not_corroborated`; `missing_or_invalid_profile_url`; row 2 is mapped in each case | AC5 |
| E46 | C3.5 | `PH(3)` where 2 rows have the post ID `8001` and different `play_count` | both rows `ambiguous_stable_id`; 1 mapped record | AC5 |
| E47 | C2.4; G19 | `PH(11)` for the record bound 10; `PM` with 2 rows | the refused detail result; coverage `returned_records` 2, `failed_records` 1 | AC5, AC8 |
| E48 | C3.5; G19 | `profile_metrics` with the detail body `[]`; and each new kind with `{}`; `null`; `"x"`; not JSON; an empty body; a list with the nesting depth 10,000; an integer of 5,000 digits as a count; `[1]` | the refused detail result; coverage `returned_records` 2 for `[]` and `[1]`, null for each other body | AC5, AC8 |
| E49 | C3.5; G19 | `PH(3)` with one row `{"error": "x"}`; with 3 error rows | 2 mapped records and `provider_error_row` 1; the refused detail result | AC5, AC8 |
| E50 | C3.5; G11 | `PH(1)` with `create_time` absent; null; `"yesterday"`; the integer 1756728000; `2026-09-01T12:00:00` with no offset; `9999-12-31T23:59:59-05:00`; `url` absent; `url` `"x"` | `published_at` `not_returned`; `unavailable`; `unavailable`; `unavailable`; `unavailable`; observed `9999-12-31T23:59:59-05:00`; `post_url` `not_returned`; `unavailable`. The step is `completed`, `field_observed` and the task `usable_update` in each case | AC6 |
| E51 | C2.2; G35 | a post with `create_time` before `published_from` of the broad query; then TR2 and T1 | mapped; `result_statement.time_window` has `publication_window` and the window of the broad query; T1 shows the `post_history` text of AC12, which says that posts can be outside the window | AC5, AC12, AC14 |
| E52 | C3.12 | `PH(2)`, row 1 with `url` with U+0000; with a lone surrogate in `profile_url` | `post_url` `unavailable` and the row is mapped; `missing_or_invalid_profile_url`. The task ends; no row stays in progress | AC5 |
| E53 | C8.1; G39 | extra provider keys `nickname`, `description`, `biography`, `video_url` in a row of `PM` and of `PH(1)` | no refusal; no field, metric or entity for them; the stored payload is byte-equal to the response body | AC4, AC6 |
| E54 | C6.1 | `BrightDataTikTokMapper` and `BrightDataNicknameMapper` with their installed inputs | equal to the base | AC17 |
| E60 | C8.6 | E2, `field_support` in the database and in TR2 | `requested` 1; `returned` 1; `records` 1; 4 items with `observed` 1; `unresolved` empty; `unsupported` equal to the 5 names of AC1; `state` `recorded` in TR2 | AC6, AC11 |
| E61 | C8.6 | E3, `field_support` | `requested` 10; `returned` 10; `records` 10; 8 items with `observed` 10; `unresolved` empty | AC6, AC11 |
| E62 | C6.1 | the nickname step of the base fixture | reason, state and member as at the base; `field_support` `{requested: 1, returned: 1, records: 1, fields: [nickname 1/0/0], unresolved: [], unsupported: [account_equivalence_unestablished, biography, profile_metrics]}`; `earlier_unknown` null | AC6, AC11, AC17 |
| E63 | C6.7; G13 | E42 and E41, the counts in the plan and the assertions and metrics of the published member | equal; the assertion fields are `metric:share_count` in E42 and `metric:followers`, `metric:following`, `metric:likes`, `metric:videos_count` in E41 | AC6 |
| E70 | C6.1 | a second approved task with the same target and `profile_metrics` after E2, with new broad evidence | detail `stopped`, `field_already_supported`, `low_marginal_value`; avoidance `matched` 1, `capture_unknown`; HTTP requests of the task 1; `usable_update` | AC7 |
| E71 | C2.9 | each second task has new broad evidence: after E2, a task with `post_history`; after E3, a task with `profile_metrics`; after a nickname task, a task with each new kind | no match; the detail request runs | AC7 |
| E72 | C2.9 | after E2, a task with the nickname policy and new broad evidence | the installed nickname request runs | AC7, AC17 |
| E73 | C6.1; G26, G41 | a published run of the direct adapter `brightdata-tiktok` with the follower count of `9876`, then a `profile_metrics` task; with a post of `9876` that has `play_count` and `author_account`, then a `post_history` task. For each, `captured_at` 1 hour ago; 86,400 s ago; 86,401 s ago; 2 days ago; 10 s in the future | for both kinds: `fresh_support`, `sufficient_fresh`; the same; `capture_stale`, `low_marginal_value`; the same; `capture_unknown`, `low_marginal_value`; no detail request | AC7 |
| E74 | C1.3 | retained metrics of `9876` in `web:public`; the account `9876` of the platform `x`; an author `09876` | no match; `other_namespace` 1; 0; 0 | AC7 |
| E75 | C6.2 | each column of the retained observation and metric rows before and after E70 and E73 | equal; `captured_at` stays null in E70 | AC7 |
| E76 | C2.8 | more than 100 earlier tasks with the native ID and no match in the first 100 | `prior_support_scan_limit`; HTTP requests 1 | AC7 |
| E77 | C6.12 | the matched member of E70 is withdrawn before the check | avoidance `support_withdrawn`; `source_support_unavailable`; HTTP requests 1 | AC7 |
| E78 | C8.1 | a retained member where only `share_count` of one post is observed | match for `post_history` | AC7 |
| E80 | C2.7 | `configure_route('brightdata-tiktok-detail', scope, max_units=…)` with 10; 1; 9; 11; 0 | bound; `unsupported_cost_route_contract` for the other 4 | AC9 |
| E81 | C2.9 | the binding of the detail route to a scope of the unit `declared-post-bound`, of the provider `x`, of the synthetic basis | `unsupported_cost_route_contract` for each | AC9 |
| E82 | C5.1 | SQL insert of (`brightdata-tiktok-detail`, 1); (`brightdata-tiktok-profile`, 10) | the CHECK refuses both | AC9 |
| E83 | C8.2 | E2; E3; E3 with `max_records` 4. The allowance after each, with the rate 1 | outstanding 2; 11; 4. `charge_units` `1`; `10`; `3` | AC9 |
| E84 | C2.2; G19 | ceiling 10 for E3; ceiling 11 | detail `cost_allowance_exhausted`, `monetary_refusal`, HTTP requests 1, `usable_update`, no failure; then 2 requests | AC8, AC9 |
| E85 | C2.5 | no detail binding; a detail binding to another scope than the broad route; only the nickname binding | `shared_cost_configuration_required`; HTTP requests 1 | AC9 |
| E86 | C6.1 | `PH(4)` returned for the bound 10, then the final reconciliation of the detail operation with 4 units and `settle_admission` true; with 11 units | before it: `outstanding_amount` `11`, `actual_amount` `0`; after 4 units: the receipt `recorded`, `outstanding_amount` `1`, `actual_amount` `4`; with 11 units: `actual_amount` `11` and one entry of the kind `meter_failure` | AC9 |
| E87 | C6.10; G23 | two tasks with one target, `post_history`, at a barrier before the admission; the ceiling for one detail request; the ceiling 30 with `max_records` 11 | one detail request, and the other step ends `cost_allowance_exhausted`; two detail requests, and 20 units for them (`outstanding_amount` `22` with the two broad requests) | AC9 |
| E90 | C6.4 | detail reply 202 with a `snapshot_id`; then `run_one` again, two times | `source_failure`, `provider_pending_unresumed`, `response_unknown`; `partial_update`, `collection`, `supplementary_source_failure`; HTTP requests 2 in total; no request to `/progress` or `/snapshot`; no snapshot ID in the plan tables | AC8 |
| E91 | C6.4 | detail replies 400; 401; 402; 429; 500; then `run_one` | `source_http_failure`, `source_failed`; the outcome of E90; the request list of the task is exactly the keyword URL and the detail URL of AC4 | AC8 |
| E92 | C6.4; G15 | after the dispatch the transport raises `TimeoutError`; `URLError`; `ConnectionResetError`; `http.client.IncompleteRead`; `http.client.BadStatusLine`; `ssl.SSLError`; `UnicodeEncodeError`; `RecursionError`; `ValueError`; the content type is `text/html` | `provider_operation_ambiguous`, `response_unknown`; the outcome of E90; the broad member publishes; HTTP requests 2 in total; no exception leaves `run_one`, for each | AC8 |
| E93 | C6.4; G19 | the process stops after the dispatch commit and before the response; then `run_one` | detail `stopped`, `cost_operation_in_flight_or_uncertain`, `response_unknown`; `field_support` null; `usable_update`, no failure; no second detail request | AC8 |
| E94 | C6.4; G20 | E2 with a stop of the process at the detail commits `plan_decision` (the move to `returned`), `evidence`, `canonical`, `plan_result`, `publication` and `completion`; then `run_one` | `plan_decision`: `stopped`, `cost_operation_in_flight_or_uncertain`, `response_unknown`, `field_support` null. `evidence`: the same reason and class, `field_support` with the counts of E60 and `collected` empty. The other four: `completed`, `field_observed`. For each: `usable_update`, HTTP requests 2 in total, `outstanding_amount` `2` | AC8, AC11 |
| E95 | C6.4 | the evidence root is not writable at the detail save | `evidence_not_saved`, `source_failed`; `partial_update`, `collection`, `supplementary_source_failure`; the broad member publishes; `field_support` keeps the counts of the response; `collected` is empty | AC8, AC11 |
| E96 | C6.10; G8 | a second worker takes over after the state `selected` with `bounds.records` 3 and before the dispatch | exactly one detail request with `num_of_posts` 3; commitment 3 units; `charge_units` `3`; no `cost_admission_conflict` | AC3, AC8, AC9 |
| E97 | C6.1; G19 | each stop of E47, E84, E90 to E93 and E95 | the broad member is published. The commitment stays outstanding after each dispatch. Outcome `partial_update` for the reason `source_failure` and `usable_update` for each other reason | AC8, AC9 |
| E100 | C6.5 | migration of a base database with rows of each plan state, two times | one new nullable column; each old value equal; the second call changes nothing | AC10 |
| E101 | C6.5; G32 | base rows: a detail step `completed`; `stopped` with a `field_state`; `stopped` with no `field_state`; `planned`; a legacy document `completed`; an imported step `returned` with null `bounds` that the S28 worker completes | `legacy_unrecorded`; `legacy_unrecorded`; null; null; `legacy_unrecorded`; `legacy_unrecorded` | AC10, AC11 |
| E102 | C6.5 | a detail step that an S28 worker selected, in each state | never `legacy_unrecorded` | AC10 |
| E103 | C6.5 | the base fixtures `tests/fixtures/s27/` (queued, waiting, selected, dispatched, returned) run by the S28 code | the installed result of `tests/test_s27_legacy.py`; no refusal | AC10, AC17 |
| E104 | C4.8 | each column of the three plan tables after E2, E3, E44 and E90, searched for `8001`, `5555`, `2026-09-01`, `/video/`, `"followers": 100`, `sd_`, and the token | no match | AC10 |
| E110 | C3.7 | by SQL, `field_support` is `[]`; `"x"`; 5; `{}`; has an extra key; has no `returned`; `observed` true, -1, `"1"`, 1e400 and a 4,301-digit integer; `fields` with 101 items; the depth 5,000 | 200; the unreadable marker for `field_support` only; the other step members equal | AC11 |
| E111 | C3.7 | by SQL, counts that do not add up to `records`; `unresolved` counts that do not add up to `returned`; an unknown unresolved reason; a name that is not in the kind and version; two items with one name | 200; the unreadable marker for `field_support` | AC11 |
| E112 | C6.2 | TR2 two times after E2 | no row changes; no HTTP request | AC11 |
| E113 | C8.6 | one recorded TR2 response of E3, against the client stub | equal keys, types and list shapes | AC11, AC12 |
| E114 | C5.1 | the TR2 step key set | the 17 installed keys, `field_support` and `earlier_unknown` | AC11 |
| E115 | C2.10 | the TR2 body of E3 | below 1,048,576 bytes; 8 items in `fields` | AC11 |
| E116 | C5.1 | `GET /source-capabilities` and `GET /source-capabilities/brightdata-tiktok-detail` | 12 routes in registry order; 200 with the values of AC1 | AC11 |
| E120 | C5.6 | T1 for E2, E3, E42, E70, E90 and E101 in EN and KO | each member has a catalog text; no raw code, JSON, `undefined` or empty text; the lines have the order of AC12 | AC12 |
| E121 | C5.1 | the keys of each client map in the table of AC12, against its owner set | equal; EN and KO texts exist and are different | AC12 |
| E122 | C5.2 | T1 with the field `new_kind`, the route `new-route`, the support name `new_name`, the unsupported name `new_name` and the unresolved reason `new_reason` | the installed unknown text; no raw code | AC12 |
| E123 | C5.6 | the A1 card with each detail kind in EN and KO; with an unknown field | the catalog text of field and route; the unknown text | AC12 |
| E124 | C5.6 | the discovery page with a recorded authority of each detail kind | the catalog text; no unknown text | AC12 |
| E125 | C6.1; G10, G30 | the proposal form with no policy; `nickname`; `profile_metrics` with `max_records` 10; `post_history` with `max_records` 4, 10, 11 and 1; `profile_metrics` with the route `brightdata-tiktok-profile` | no target input; the base text; the `profile_metrics` sentence of AC12; the `post_history` sentence with the record bound 3, 9 and 10; the sentence for no record; the sentence for a pair that is not installed | AC12 |
| E126 | C6.12 | T1 is open while the step moves from `selected` to `completed`; a language change after it | the installed reload shows the new state; no old line stays; no new poll or timer | AC12 |
| E127 | C5.1 | each unavailable field name of the detail route in the conversation and graph views | an existing catalog text in EN and KO | AC12 |
| E130 | C6.4 | a knowledge search, a campaign comparison and an answer before and after the publication commit of E3 | no detail evidence before; the search finds the member after | AC13 |
| E131 | C2.3 | with and without E3 in the knowledge base: a campaign comparison; an engagement assessment of an X window; the discovery selection `views-desc` of a second keyword task; a search for `9876` | the judgments of the comparison are equal; the assessment is equal; the selection is equal; the search gives each metric with its own definition, and no result adds or ranks the two routes | AC13 |
| E132 | C6.12 | the source policy of the detail member of E2 is revoked; then T1, the publication page and a search | the source-free placeholder; `available_count` 0; `field_observed` and the counts stay; no metric value | AC13 |
| E133 | C8.3 | the graph of E3 | 10 content nodes with an author edge to the `tiktok:public` account; no edge to an identity of `brightdata:tiktok-posts` | AC5, AC13 |
| E134 | C6.1 | knowledge interpretation of the detail members of E2 and E3 | no claim from a missing caption; the task ends `usable_update` | AC13 |
| E140 | C8.4 | TR2 of E2, E3, E70 and E90; T1 of the same tasks | the literal table of AC14; T1 shows the ten items with the catalog text of each code | AC14 |
| E141 | C5.1 | `result_statement` of E3 | `value_policy` `supplementary-detail-v1`; plan `broad-detail-plan-v1`; market coverage `unknown`; no price and no rate | AC14 |
| E150 | C2.5 | the permission missing; the source use not authorized; no credential reference; the route disabled | `profile_supplementation_authorization_required`; HTTP requests 1; `usable_update` | AC15 |
| E151 | C2.9 | readiness with the detail policy and only the nickname binding; with the detail binding | `cost_route_binding_missing`; no missing prerequisite | AC15 |
| E152 | C6.1 | readiness and both route facets with no policy and with the nickname policy | equal to the base; the detail route has `not_configured` | AC15 |
| E153 | C6.6 | the key set of `readiness.routes` and of each facet; `access` and `live_acceptance` for the two detail routes in each configuration of E152 | equal to the base; `access` is `unknown` or `not_applicable`; `live_acceptance` is `unverified` or `not_applicable` | AC15 |
| E154 | C6.4 | the permission is withdrawn between `selected` and the dispatch | `profile_supplementation_authorization_required`; no detail request | AC15 |
| E160 | C4.1 | each document of the table of AC16 | each key phrase occurs in its document | AC16 |
| E161 | C4.4; G40 | `git grep` in `docs/`, `src/` and `GLOSSARY.md` for "maps no profile metrics", "It never goes on to posts", "only `nickname`", "only the authorized nickname", "one fixture/Bright Data unit", "The only field is the", "there are no profile metrics", "sole supported secondary capability", "the sole field", "at most one profile request", "can each pay for one profile request" | each line that stays names the nickname kind, its version or the route `brightdata-tiktok-profile`. `implementation-roadmap/` is not in the search | AC16 |
| E162 | C4.6 | the installed-table count 114 and the entry count of the registry table | 114; 12 rows | AC16 |
| E163 | C4.8 | the sentences about the billing, the capture time and the completeness of the post history; `git grep` for the live phrases of AC15 | "unknown" or "not a complete history"; no match in a sentence that names the detail route | AC15, AC16 |
| E164 | C4.2 | the ERD block of `acquisition_plan_steps` against the DDL | equal columns, with `field_support` | AC16 |
| E170 | C6.1 | `tests/test_supplementation.py`, `test_bright_data.py`, `test_costs.py`, `test_live_discovery.py`, `test_live_schedules.py` and `test_s27_*.py`, with only the listed edits | pass | AC17 |
| E171 | C6.1 | the HTTP requests, cost request ID, method and units of a nickname task | equal to the base | AC17 |
| E180 | C1.5, C3.5; G1 | `PM` with `url` `https://www.tiktok.com/@Example`; `https://www.tiktok.com/@example/`; `https://www.tiktok.com/@example?lang=en`; `https://m.tiktok.com/@example`; `http://www.tiktok.com/@example`. `PH(1)` with the same values in `profile_url` | `PM`: the refused detail result; mapped; mapped; mapped; the refused detail result. `PH(1)`: the refused detail result with `profile_reference_mismatch`; mapped; mapped; mapped; the refused detail result with `missing_or_invalid_profile_url` | AC5 |
| E181 | C3.5; G2 | `PH(1)` with `profile_url` of the target and `url` `https://www.tiktok.com/@other/video/8001`; `https://www.tiktok.com/@example/video/9999` | mapped, `post_url` `unavailable`, `field_observed`, for both | AC5, AC6 |
| E182 | C3.5; G3 | `PM` with no `id` and `account_id` `"9876"`; `id` the integer 9876; `id` `"9876"` with `account_id` `"other_name"`; the target `https://www.tiktok.com/@9876` with `id` `"9876"` and `account_id` `"9876"`; the same target with no `id` and `account_id` `"9876"` | mapped; mapped; the refused detail result; mapped; the refused detail result | AC5 |
| E183 | C5.1; G4 | `PH(3)`, row 1 `{"post_id": "8001", "profile_id": "5555", "profile_url": "https://www.tiktok.com/@other"}`; row 2 with no `post_id` and `profile_id` `5555` | row 1 `profile_reference_mismatch`; row 2 `missing_stable_id`; row 3 mapped; one reason for each row | AC5 |
| E184 | C3.5, C2.4; G5 | `PH(3)`, rows 1 and 2 with `post_id` 8001 as an integer and as `"8001"`; two byte-equal rows; row 1 with `post_id` true, `8001.0`, 31 digits; row 1 with `post_id` `"08001"` and the permalink of `8001`; row 1 valid with `8001` and row 2 with `8001` and `profile_id` `5555` | `ambiguous_stable_id` for both rows; the same; `missing_stable_id` for each; mapped as the ID `08001` with `post_url` `unavailable`; row 1 mapped and row 2 `author_identity_mismatch`. Row 3 is mapped in each case | AC5, AC6 |
| E185 | C2.4; G6 | `post_history` with the detail reply `(200, [])`, record bound 9 | step `completed`, `field_still_unknown`, `field_state` `not_returned`; TR2 `field_support` `state` `no_rows_returned`, `requested` 9, `returned` 0, `records` 0, 8 items with 0/0/0; no detail observation; `records_used` 1; coverage `returned_records` 1; `published_members` 1; `usable_update`, no failure; the commitment of 9 units stays; T1 shows the text of AC12 | AC4, AC6, AC11, AC12 |
| E186 | C6.7, C8.6; G7 | E2, the task coverage and `records_used` | `returned_records` 2, `selection_eligible_records` 2, `eligible_records` 2, `admitted_records` 2, `failed_records` 0, `published_records` 2; `records_used` 2; `source_missing_fields` `account_equivalence_unestablished`, `biography`, `collect_count`, `comment_count`, `comparison_grade_post_history`, `digg_count`, `nickname`, and no `caption` | AC4 |
| E187 | C8.1; G12 | `PH(10)` where each row has no count and no `create_time`; `PH(2)` where each row has only `share_count` `"x"`; `PH(2)` where one row has `play_count` 0 and no other count | `completed`, `field_still_unknown`, `field_state` `not_returned`; the same with `not_returned`, because the other four counts are absent; `field_observed`. In the first case a later task with new broad evidence has no match and sends its request | AC6, AC7 |
| E188 | C5.1, C5.6; G13 | the sources panel of a conversation and the graph view with the members of E41 and E42, in EN and KO | the texts of `share_count`, `following`, `videos_count` and `likes`; `Follower count` and `팔로워 수` for `metric:followers`; no unknown-field text | AC12 |
| E189 | C6.4; G16 | detail reply 302 with `Location: https://example.invalid/`; 301; 307 | `source_http_failure`, `source_failed`; the outcome of E90; zero requests to `example.invalid`; HTTP requests 2 in total | AC4, AC8 |
| E190 | C6.4, C2.7; G17 | detail reply 202 with a body of `max_bytes`; 500 with a body of `max_bytes`; 201; 204; 206; 200 with an empty body | `response_byte_bound_reached`, `hard_bound_exhausted` for the first 2; `source_http_failure`, `source_failed` for 201, 204 and 206; the refused detail result | AC8 |
| E191 | C3.5, C3.12; G18 | for `profile_metrics`, the profile key `""`; 2 spaces; text with CR LF; `é`; 4,097 characters; not set with a valid keyword key; the same 5 values for a `nickname` policy | `live_discovery_credentials_required`, `capability_unavailable`, HTTP requests 1, no cost operation for the detail, for the first 5; the request runs with the keyword key; the nickname results are equal to the base | AC15, AC17 |
| E192 | C6.9; G21 | task 1 ends as E90. A person approves task 2 for the same target and kind, with new broad evidence and the reply `PM`; a task 3 with `post_history` | task 2 sends one detail request and ends `field_observed`; its detail step has `earlier_unknown` 1 in the owner read, in TR2 and in T1; the commitment of task 1 stays outstanding. Task 3 has `earlier_unknown` 0. AR2 has no such key | AC8, AC11 |
| E193 | C5.5, C2.7; G22 | readiness with `profile_metrics`, the detail binding of 10 units and 5 available units; 0 available units; `post_history` with `max_records` 4 and 3 available units; 2 available units | no `cost_allowance_exhausted`; `cost_allowance_exhausted`; no `cost_allowance_exhausted`; `cost_allowance_exhausted` | AC15 |
| E194 | C6.5; G24 | a database with a detail binding of 10 units, then the migration text of `smi_costs` at the base | a check violation; each row and the installed CHECK stay; the migration text of S28 then runs with no change | AC10 |
| E195 | C8.5; G25 | task 1 with `PM`, `followers` `"1,000"` and `likes` 20; then a task with the same target and `profile_metrics` and new broad evidence | no match; the detail request runs | AC7 |
| E196 | C2.9, C6.5; G27 | TOML with `field = "nickname"` and `version = "supplementary-detail-v1"`; a stored base scope with `field` `nickname` and `version` `"x"` | both are valid, and the installed nickname request runs | AC2, AC10 |
| E197 | C6.5, C5.5; G29 | a test registers `supplementary-detail-v2` in `DETAIL_NAMES` with three names of `profile_metrics` and installs only v2. Then: a task that was approved with v1; a stored `field_support` of E2; a new approval with v2 | detail `stopped`, `capability_unavailable`, HTTP requests 1; the stored value reads `recorded` with its 4 names; the task requests 3 names | AC2, AC11 |
| E198 | C2.9, C5.5; G30 | TOML with `field = "profile_metrics"`, `version = "supplementary-detail-v1"` and no `route`: readiness; the facets; the form; the A1 card; the run | the row checks the binding of `brightdata-tiktok-profile` and has no new code; `brightdata-tiktok-detail` is `not_configured`; the sentence for a pair that is not installed; the texts of `profile_metrics` and `brightdata-tiktok-profile`; `capability_unavailable`, HTTP requests 1 | AC12, AC15 |
| E199 | C2.9; G31 | an active live schedule recorded with the nickname policy, then the operator sets `profile_metrics`, next tick; one recorded with `profile_metrics`, then `post_history`; one with an unchanged policy; a new activation after the change; a campaign discovery task with a detail policy | no task and the occurrence reason `live_schedule_route_configuration_changed`, with `live_authority.state` `out_of_date`, for the first 2; a task; a task; detail `stopped`, `profile_target_not_approved` | AC3, AC10 |
| E200 | C2.1; G34 | `PH(10)` with 9 rows of `profile_id` `5555` and 1 valid row | `requested` 10, `returned` 10, `records` 1, `unresolved` `author_identity_mismatch` 9, in TR2 and in T1 with the catalog text of the reason | AC6, AC11, AC12 |
| E201 | C4.7; G36, G37 | the no-network guards of `tests/s22_support.py` and `tests/test_alert_investigations.py` with a call of `BrightDataTransport.fetch_detail` | the guard raises, and its counter `acquisition` is 1 | AC4 |
| E202 | C2.1 | `POST /api/v1/answers/{id}/enrichments` with the payload key `supplementation_policy`; the tool `enrichment.propose` with the argument `field`, `route` or `version`; a broad provider row with `field` `post_history` and `route` `x` | `invalid_request` and no proposal row; `invalid_tool_arguments` and no proposal row; the pinned policy and the scope digest of the task do not change | AC2 |
| E203 | C5.6 | T1 of E2 and E3 in EN and KO: each element whose text holds the word `caption`; the line of the unsupported name `caption` | each such element has one of the installed texts `Processed caption/catalog pairs`, `Missing caption/catalog pairs`, `Pairs with no caption`, `A caption for interpretation is not valid.`; the line shows the catalog text of `task.planUnsupportedName.caption`, which does not hold the code | AC12 |

### Catalog classes that do not apply

- C1.1, C1.2 and C1.6 to C1.8 not applicable: no text is tokenized, folded or searched. C1.5 is E180.
- C2.6 and C2.11 not applicable: no graph seed and no paged read is added.
- C3.1 to C3.3, C3.6 and C3.8 to C3.11 not applicable: no parser, CLI flag, scanner, echo or cursor is added.
- C4.3, C4.5 and C4.7 have no row in the table: C4.3 is AC16, C4.5 has no new command, C4.7 is E201, E203 and the section "Existing tests that change".
- C6.3 not applicable: no refusal changes files. C6.8 is E73.
- C6.11 not applicable: S28 retires no page, route or form.
- C6.13 not applicable: no client reducer, timer, command or lease is added.
- C7 not applicable: no tool starts an external program.

## Interfaces touched

- `smi_ingestion.adapters`: `bright_data.py` (`BrightDataTransport.fetch_detail`, `BrightDataDetailCollector`, `BrightDataDetailMapper`), `capabilities.py` (one entry, one baseline digest).
- `smi_tasks`: `supplementation/policy.py` (accepted fields and versions, `DETAIL_NAMES`, `INSTALLED_DETAILS`), `plans/` (`codes.py` with the detail kinds and the owner sets of AC12, `__init__.py`, `store.py`, `schema.sql`), `status.py` (`PLAN_STEP_KEYS`), `worker.py` (mapper registration for an installed triple).
- `smi_costs`: `store.py` (`configure_route`), `schema.sql` (the CHECK of `cost_route_controls`).
- `smi_review`: `configuration/readiness.py`, `configuration/sources.py`, `proposal_views.py` (form sentences), client `catalogs.mjs`, `graph-display.mjs` and `tasks.mjs`. No new client module or asset.
- `/api/v1`: TR2 `GET /tasks/{task_id}` gets two step keys. `GET /source-capabilities` gets one entry. No route is added or removed. The tool `task.status` follows TR2.
- Tables: one nullable column of `acquisition_plan_steps`; one changed CHECK of `cost_route_controls`. No new table.
- CLI: no change. Configuration keys: no change; `offline.supplementation.field` accepts two more values.
- Code lists: detail kinds, detail routes, field support states, support names, unsupported names, unresolved reasons. Documents of AC16.

## Out of scope

- A second provider, a route catalog, `tiktok-web` and any retained fact from oEmbed.
- A second detail step, a poll or resume of a snapshot, a retry and an automatic fallback.
- A refresh of supported detail, a history of follower counts, a trend and a ranking by the new metrics.
- Captions, biographies, nicknames, comments, audience and sales data from the detail route.
- A live call, a credential, a price, a rate, a readiness claim and the S05 probe.
- An agent tool or a browser command for a detail step.

## Risk flags

- Migration/DDL: yes. One nullable column and one replaced CHECK. No backfill.
- Auth/secrets/credentials/live provider: yes. A new paid request path uses the installed permission gates and the installed credential reference. Tests use simulated HTTP only.
- Public /api/v1 change: yes. Two reads get additive content.
- tools/check.py, CI, agent configuration, protected files: the 7 `AGENTS.md` files of AC16. No change to `tools/`, `conftest.py`, `pyproject.toml` or CI.
- Existing tests: 13 entries (T1 to T13). T13 is approved in S28-G-Q15. T12 is not in S28-G-Q12 and adds one word to an exemption list.
- Limits to name at sign-off: a person sees an earlier unknown detail result only in the plan after the approval; each change of the one configured detail policy stops the active live schedules; a build before S28 cannot migrate a database with a detail binding; `field_observed` of `profile_metrics` accepts each of the four counts, and the match rule accepts only the follower count.
- Expected product diff size: about 800 to 1,200 lines without tests and documents.

### Existing tests that change

Found with `git grep` at `5ded9548`. The implementation may edit only these entries and the 7 `AGENTS.md` files. (S28-Q14, S28-G-Q12, S28-G-Q14, S28-G-Q15) Each edit is listed at sign-off.

| Entry | Test, helper or guard | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_source_capabilities.py:18-19,29-68,93,96,106,206` | 11 route IDs, 11 literal entries, the test name with "eleven", the count 11 in two places, one supplement | adds the route ID and the literal entry of AC1; the count 12 in both places; the name with "twelve"; the literal supplement of the new entry |
| T2 | `tests/test_s27_docs.py:203` | `len(capabilities.BASELINE_DIGESTS) == 11` | 12; the four literal base digests stay |
| T3 | `tests/test_s27_reads.py:28-29` and `test_e108_the_client_value_sets_are_the_owner_sets` | 17 step keys; one field and three routes | adds `field_support` and `earlier_unknown`; the literal three fields and four routes; the sets of the four new maps |
| T4 | `tests/test_task_parity.py:374-376` and the expected sets of `steps.field` and `steps.route` | 17 literal step keys; one field; the nickname route | adds the two keys; the owner sets of `plans/codes.py`; one expected entry for each new coded leaf |
| T5 | `tests/client/task-plan-values.mjs` | the stub `PLAN` and `SETS` | the stub gets `field_support` and `earlier_unknown` from one recorded response; the new values |
| T6 | `tests/client/task-plan.test.mjs:52-78,127-132` | the table of coded leaves; the line order | adds the new leaves and lines; each base line stays |
| T7 | `tests/test_discovery_display.py:232-235` | one field and one route, with a comment that only `nickname` is valid | three fields and two routes; the comment names the three kinds |
| T8 | `tests/client/research.test.mjs:279-285` | the literal list `E45_LEAVES` | adds `proposal.supplementation_policy.field` and `proposal.supplementation_policy.route` |
| T9 | `tests/test_s27_signoff_checks.py:112-113` | the exact other members of a TR2 detail step | adds `field_support` and `earlier_unknown` |
| T10 | `tests/s22_support.py:218-219` | the no-network guard patches 4 methods of `BrightDataTransport` | adds `fetch_detail` |
| T11 | `tests/test_alert_investigations.py:59-61` | the no-network guard patches 4 methods of `BrightDataTransport` | adds `fetch_detail` |
| T12 | `tests/client/tasks.test.mjs:644-663` | `CODE_WORDS`: the codes that are also ordinary words of a T1 text | adds the word `caption` with its reason, the installed text `Missing caption/catalog pairs`. The unsupported name `caption` is a new code of the T1 schema. E203 checks this word exactly |
| T13 | `tests/test_s22_docs.py:268-320`, `test_ac16_each_document_names_m2_and_the_pinned_files_stay` | `docs/development.md` equals the S22 base text without the listed S23, S24, S27 and S29 texts | adds the literal `S28_DEVELOPMENT_CHANGES` with two text pairs, its comment and its use in the loop. The rest of the document stays pinned byte for byte. (S28-G-Q15) |

No assertion becomes weaker. T12 exempts one word in one test, and E203 replaces the check for this word. T13 adds two exact text pairs to a pinned document. Another test that pins a document of AC16 byte for byte can get literal pairs in the same form, only for text that AC16 requires (S28-G-Q15).

### Existing tests and checks that the change reaches and that stay unchanged

| Test or check | Why the change reaches it | What keeps it |
| --- | --- | --- |
| `tests/test_source_capabilities.py:174,235-254` | the adapters of `SOURCE_CONTRACTS`; the default policy | `SOURCE_CONTRACTS` and the default policy do not change |
| `tests/test_source_capabilities.py:209-222` | `proposal_views.py`, `research_reads.py` and the tools import no adapter module | the form reads the kind and the bound from `smi_tasks`, not from an adapter |
| `tests/test_source_capabilities_api.py:16,142-222` | route order; the not-configurable routes; the readiness key set | the order is read at run time; the new route is `not_configured`; no readiness key is added |
| `tests/test_source_capability_docs.py:29-43` | the documentation table must equal the registry | AC16 adds the row |
| `tests/test_discovery_display.py:167-192,389-441` | the prerequisite codes of readiness; the policy key set; the field `caption` is refused; the literal nickname texts | no prerequisite code is added; six keys stay; `caption` stays refused; the texts stay |
| `tests/test_s27_docs.py:31-50,96-110,123-131,161,205-206` | the ERD columns, three `CREATE TABLE`, the digests, the method version | the column is in the DDL text and in the ERD; the versions do not change |
| `tests/test_s27_plans.py:397-399`, `tests/test_s27_signoff_checks.py:80-87`, `tests/test_task_parity.py:425` | 22 owner reasons and the shared reasons | no reason is added |
| `tests/test_s27_legacy.py`, `tests/fixtures/s27/` | the base rows run with the new column | the column is nullable (E103) |
| `tests/test_supplementation.py`, `tests/test_pilot_configuration.py:365-489` | the nickname request, the readiness of `brightdata_profile` | AC17, E152, E171 |
| `tests/client/tasks.test.mjs:62,309-357` (T12 changes other lines) | step stubs with no `field_support` | an absent member uses the installed text of an absent value |
| `tests/client/research.test.mjs:51-52,260-273,319-331` | the key order of the policy record; the stub route `profile-route`; no catalog text shows a code | the keys stay; the stub route shows the unknown text; no new text contains its code |
| `tests/test_research_reads.py:255-305`, `tests/test_research_features.py:68-78` | damaged and long policy values in AR2 | the AR2 projection does not change |
| `tests/test_operator_commands.py`, `tests/test_live_recent.py:51,231` | cost bindings of 1 and 10 units | the installed pairs of route and units stay |
| the installed-table counts of 114 (`tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1836` and others) | a table count | no table is added |
| `tests/test_s27_avoidance.py`, `tests/test_s27_reads.py:276` | the six keys of the avoidance object | `earlier_unknown` is a step key; the object does not change |
| `tests/test_supplementation.py:120-133`, `tests/test_research_retirement.py:50`, `tests/test_live_discovery.py:232`, `tests/test_tasks.py:521,568`, `tests/test_keyword_discovery.py:92` | the proposal form | the nickname sentence and the input names stay |
| `tests/test_source_capability_receipts.py:209-224` | the nickname collector and its mapper | the classes and their method names stay |
| `tests/client/conversations.test.mjs:171-189,263`, `tests/client/graph.test.mjs`, `tests/client/investigation-display.test.mjs:68-72` | the source field maps and texts | the tests read the maps; no test has the literal text of `followers` |
| `tests/client/discovery-display.test.mjs:21,30` | the coded leaves of the recorded authority | the leaves stay |
| `tests/test_s22_*.py`, `tests/test_alert_investigations.py`, other tests that use the guards | the guard has one more method | no installed path calls `fetch_detail` |
| `tests/test_h3_registry_golden.py`, `tests/h3_registry_scan.py` | cost and wait codes | no code is added |
