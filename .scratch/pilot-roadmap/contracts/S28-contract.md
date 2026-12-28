# S28 contract

Lane: full (migration, live-provider route, cost contract change, protected AGENTS.md files).

Status: plan. The points S28-Q1 to S28-Q15 of `implementor/S28-plan-notes.md` have no decision at this time. The rules below hold the recommended option of each. "(Q<n>)" names the point that a rule or a row depends on. "(P<n>)" names a provisional premise of the section "Provisional premises".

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
- **Requested names** of a kind. A metric has its metric definition as its name. (Q3)
  - `profile_metrics`: `brightdata.followers.v1`, `brightdata.following.v1`, `brightdata.likes.v1`, `brightdata.videos_count.v1`. (P1)
  - `post_history`: `author_account`, `post_url`, `published_at`, `brightdata.play_count.v1`, `brightdata.digg_count.v1`, `brightdata.comment_count.v1`, `brightdata.share_count.v1`, `brightdata.collect_count.v1`. (P2)
- **Record bound** of a detail step: 1 for `nickname` and `profile_metrics`. For `post_history`, the smaller of 10 and the remaining records of the run. The remaining records are the task limit `max_records` minus `records_used` of the run.
- **Mapped record**: one account of `profile_metrics`, or one post of `post_history`, that the mapper accepts.
- **Field support**: `{requested, records, fields, unsupported}`. `requested` is the record bound. `records` is the number of mapped records. `fields` has one item `{name, observed, not_returned, unavailable}` for each requested name, in the order of the definition, and the three counts add up to `records`. `unsupported` is the `unavailable_fields` list of the capability entry of the route.
- **Fakes**: `boundary`, `configured`, `target` and `profile` of `tests/test_supplementation.py`; `post` and `enabled` of `tests/test_live_discovery.py`; `Live`, `work` and `interrupt` of `tests/s27_support.py`; `FakeTransport` of `tests/test_bright_data.py`. New helpers go in the new file `tests/s28_support.py`. No test calls a live provider.
- **Base replies** of the rows: the broad reply `(200, [post()])`; the target `https://www.tiktok.com/@example` with the native ID `9876`.
  - `PM`: `(200, [{"id": "9876", "account_id": "example", "url": "https://www.tiktok.com/@example", "followers": 100, "following": 3, "likes": 20, "videos_count": 2}])`.
  - `PH(n)`: `(200, rows)` with n rows. Row i has `post_id` `800<i>`, `profile_id` `9876`, `profile_url` equal to the target URL, `url` `https://www.tiktok.com/@example/video/800<i>`, `create_time` `2026-09-01T12:00:00Z`, `play_count` 10, `digg_count` 5, `comment_count` 2, `share_count` 1, `collect_count` 0.

## Provisional premises

The Bright Data row of S05 does not exist, because U1 is not granted. Each premise below comes from the installed adapter, its mapper, its fixtures and the redacted receipt `.scratch/brightdata-source-readiness/api-retry-2026-10-12T092701Z.json`. When the probe row exists, compare each premise with it and change the named rows.

| Premise | Provisional text | Installed evidence | Rows that change |
| --- | --- | --- | --- |
| P1 | The profile dataset returns `followers`, `following`, `likes` and `videos_count`. | `BrightDataTikTokMapper._profile`; receipt, first request | AC1, AC4, AC6, E1, E2, E20, E40, E41, E60 |
| P2 | The posts dataset returns `post_id`, `profile_id`, `profile_url`, `url`, `create_time` and the five post counts. | `BrightDataTikTokMapper._post`; receipt, second request | AC1, AC4, AC6, E1, E3, E21, E42 to E50, E61 |
| P3 | The posts dataset accepts the object body with `input`, `num_of_posts`, `limit_per_input` and `custom_output_fields`. | `fetch_profile_field` and the keyword request use this body; `fetch` sends `num_of_posts` in an array body | AC4, E21, E22 |
| P4 | A response fits in 262,144 bytes. | `_MAX_RESPONSE_BYTES`; receipt: 21,974 and 40,211 bytes with no output filter | AC1, AC4, E24, E25 |
| P5 | The posts that the provider returns are recent posts of the account. The order and the completeness are not established. | the capability token `comparison_grade_post_history` in `unavailable_fields` | AC1, AC5, AC14, E3, E51 |
| P6 | One returned row is one declared record unit. The final charge is unknown. | scope unit `declared-record-bound`; receipt: "Charges … not established" | AC9, E80 to E86 |

## Acceptance criteria

### AC1 — Capability entry (S28 §Owners, S28-A04)

- `capabilities.entries()` has 12 entries. The new entry `brightdata-tiktok-detail` is directly after `brightdata-tiktok-profile`. (Q2)
- Its material values are: operations `profile_field_supplement`; platform `tiktok`; native namespace `tiktok:public`; fields `author_account`, `post_url`, `published_at`; unavailable fields `account_equivalence_unestablished`, `biography`, `caption`, `comparison_grade_post_history`, `nickname`; metrics: the nine definitions of the two kinds in ascending order; time semantics published `returned`, captured `unknown`, measured `unknown`; limits `max_requests` 1, `max_records` 10, `max_response_bytes` 262,144; policy basis `manifest`; task integration `task_supplementation`; `acquires_task_records` true; supplement `{field: "profile_metrics|post_history", subject: "account", billing: "shared_cost_scope_with:brightdata-tiktok-keyword", parent_scope: "original_run_remaining", policy_version: "supplementary-detail-v1"}`. (P1, P2, P4, P5)
- Its entry digest is `5c56354655c164e6a252cbc3d1ad74969a1e86990c9344d29b3bc0824d004160`, and `BASELINE_DIGESTS` holds it.
- `REGISTRY_VERSION` stays `source-capabilities-v1`. The other 11 entries and their digests do not change. `tiktok-web`, `tiktok-oembed` and `brightdata-tiktok` stay `not_task_integrated`.

### AC2 — Policy and approved scope (S28 §Owners, §Invariants)

- `SupplementationPolicy` keeps its six keys, their order and their defaults. `field` accepts the three detail kinds. A policy with `profile_metrics` or `post_history` is valid only with the version `supplementary-detail-v1`. Each other value gives `invalid_supplementation_policy`. (Q11)
- The saved proposal pins the policy and the target in the installed scope keys `supplementation_policy` and `profile_supplement`. The human approval of the scope digest covers both. A form, an agent, a model or a source value cannot set `field`, `route` or `version`.
- One task has at most one detail step, and the step collects one kind. A second kind needs a second proposal, approval and task. (Q1)
- `check_steps` compares the `field` of a proposed detail step with the approved policy field. A difference gives `step_field_not_approved`.

### AC3 — Select the detail step (S28 §Invariants, S28-A01)

- The detail step stays step 2, with the kind `detail`, the purpose `fill_missing_field`, the `field` and `route` of the policy and the namespace `tiktok:public`. The step states, the legal moves, the transaction phases and `broad-detail-plan-v1` do not change.
- The step starts only after the canonical commit of the broad evidence. The installed checks run in their installed order, with the comparison of AC7. A policy with a pair of field and route that is not installed stops with `capability_unavailable`.
- `bounds` from `selected` is `original_run_remaining` with 1 request, 1 page, the record bound and the remaining bytes of the run.
- A detail step never increases a limit of the task, and it makes at most one HTTP request.

### AC4 — One bounded request (S28 §Owners, §Failure, S28-A01)

- `BrightDataTransport.fetch_detail(kind, profile_url, records, token, max_bytes)` sends one `POST https://api.brightdata.com/datasets/v3/scrape` with `format=json`, `include_errors=true`, the strict byte bound and the timeout of 65 seconds. No redirect is followed.
- For `profile_metrics`: the dataset `gd_l1villgoiiidt09ci` and the body `{"input": [{"url": <target URL>}], "limit_per_input": 1, "custom_output_fields": "id|account_id|url|followers|following|likes|videos_count"}`. (P1)
- For `post_history`: the dataset `gd_m7n5v2gq296pex2f5m` and the body `{"input": [{"url": <target URL>, "num_of_posts": <record bound>}], "limit_per_input": <record bound>, "custom_output_fields": "post_id|profile_id|profile_url|url|create_time|play_count|digg_count|comment_count|share_count|collect_count"}`. (P2, P3)
- `max_bytes` is the smaller of 262,144 and the remaining bytes of the run.
- The class `BrightDataDetailCollector` (`adapter_id` `brightdata-tiktok-detail`, `format_version` `brightdata-tiktok-detail-v1`) returns at most one draft for the whole response. It never polls, resumes a snapshot, or starts a second dataset request.
- The draft has `captured_at` null and `source_as_of` null. Its coverage has `retrieved_at`, `capture_time` `unknown`, `returned_records`, `returned_records_known`, `eligible_records`, `expected_native_id`, `supplementary_field` and `unavailable_fields`. (Q5)

### AC5 — Identity and namespace (S28 §Invariants, S28-A03)

- `BrightDataDetailMapper` (`detail-v1`) writes only the namespace `tiktok:public`.
- For `profile_metrics`, the response must have exactly one row with no provider error, the exact target URL and the exact target native ID. Each other response is refused as a whole.
- For `post_history`, a row is mapped only when all of these are true: it has no provider error; it has a stable `post_id` that occurs one time in the response; `profile_url` is equal to the target URL, or it is absent and `url` is a permalink of the target handle and that post ID; `profile_id` (or `author_id`) is equal to the target native ID, and the two do not conflict. (Q4)
- A row that is not mapped is an unresolved candidate with one of the installed reasons `provider_error_row`, `missing_or_invalid_profile_url`, `profile_reference_mismatch`, `profile_not_corroborated`, `missing_stable_id`, `ambiguous_stable_id`, `conflicting_author_ids`, `author_identity_mismatch`. The other rows are still mapped. (Q13)
- A response with more rows than the record bound, with no mapped record, or that is not a list is refused as a whole.
- No code states that an account or a post of `tiktok:public` is the same as one of `brightdata:tiktok-posts`. A post outside the publication window of the broad query is mapped. (Q6)

### AC6 — Fields, metrics and field support (S28 §Failure, S28-A04)

- Each metric keeps its installed definition, raw value and unit, with `measured_at` null. The value rule is the installed `_number`. A name that is not in the row is `not_returned`. A name with an invalid value is `unavailable`. An unmapped source value is never a fact and never a zero.
- `field_state` of the step is `observed` when a requested name has an `observed` count above 0, else `not_returned` when a `not_returned` count is above 0, else `unavailable`. It is null when the mapper refuses the response.
- The step stores the field support at `returned`, in the same transaction as `field_state`. The nickname step stores its field support with the one name `nickname`.
- An `unsupported` name is never requested, never mapped and never counted as `not_returned`.

### AC7 — Compare the retained support (S28 §Invariants, S28-A03)

- A retained member matches when it is `current` and available, and it holds at least one observed metric of the kind for the exact identity, by exact text comparison: (Q9)
  - `profile_metrics`: a metric of the four profile definitions on the account `(tiktok, tiktok:public, account, <native ID>)`;
  - `post_history`: a metric of the five post definitions on a content entity of `tiktok:public` with an observed `author_account` equal to that account.
- A member of one kind never matches another kind. A nickname never matches a detail kind.
- The avoidance object, its reasons, their order and the rule of the capture age do not change. A comparison writes no row, and it changes no `captured_at`, `measured_at` or `retrieved_at`.
- A match stops the step with `field_already_supported`. The class is `sufficient_fresh` for a fresh capture and `low_marginal_value` for a stale or an unknown one.

### AC8 — Stop and never retry (S28 §Failure, S28-A02)

| Response or fault | Reason | Source outcome | Stop class |
| --- | --- | --- | --- |
| exception, timeout, redirect or wrong content type after the dispatch | `source_failure` | `provider_operation_ambiguous` | `response_unknown` |
| HTTP 202 | `source_failure` | `provider_pending_unresumed` | `response_unknown` |
| the strict byte bound is reached | `source_failure` | `response_byte_bound_reached` | `hard_bound_exhausted` |
| another HTTP status | `source_failure` | `source_http_failure` | `source_failed` |
| the payload cannot be saved | `source_failure` | `evidence_not_saved` | `source_failed` |
| the mapper refuses the response | `source_failure` | `response_not_eligible` | `source_failed` |

- After a dispatch, no later execution of the task sends the request again. A restart after a dispatch with no saved response stops with the installed cost code and the class `response_unknown`.
- No 202 handle is stored in the plan, polled or resumed. (Q8)
- Each stop keeps the broad evidence, its publication and the cost commitment. No other route or dataset replaces the failed request.
- S28 adds no reason, no source outcome, no stop class and no task failure code.

### AC9 — Cost scope and admission (S28 §Owners, §Invariants, S28-A01)

- `configure_route('brightdata-tiktok-detail', …)` accepts only `max_units` 10 and only a `provider_reported` scope of the provider `brightdata`, service `tiktok-keyword`, unit `declared-record-bound`. Each other value gives `unsupported_cost_route_contract`. (Q7, P6)
- The CHECK of `cost_route_controls` allows 10 units for `x-recent-search` and `brightdata-tiktok-detail`, and 1 unit for each other route.
- The binding must have the same scope as the binding of the broad route. Else the step stops with `shared_cost_configuration_required`.
- One detail request is one deferred operation with the method `brightdata-tiktok-detail-http-v1` and the request ID `task:<task_id>:detail:<checkpoint digest>`. Its commitment is the record bound in units. `bounds.charge_units` is this number as text.
- The commitment stays outstanding until an explicit final reconciliation. No count of returned rows settles it.
- The nickname request keeps its method, its request ID and its one unit.

### AC10 — Storage and migration (S28 §Data)

- `acquisition_plan_steps` gets one nullable column `field_support jsonb`, by `ALTER TABLE … ADD COLUMN IF NOT EXISTS` and in the `CREATE TABLE` text. A second migration changes nothing. No row is backfilled. No table is added. (Q12)
- A detail step with a stored `field_state`, or in the state `completed`, and with a null `field_support` reads as `legacy_unrecorded`.
- Queued tasks, waiting tasks and active schedules from before S28 run with no refusal, with their pinned policy and digest.
- The plan tables hold no source text, metric value, post ID, post address, publication time, provider handle, credential or amount of money.

### AC11 — Reads (S28 §UI)

- Each step of `AcquisitionPlan.read` and of TR2 has the new key `field_support`, after `source_outcome`. Its value is null for a broad step and for a detail step with no recorded response. Else it is `{state, requested, records, fields, unsupported}`. `state` is `recorded`, or `legacy_unrecorded` with `requested`, `records`, `fields` and `unsupported` null.
- The counts say what the response gave. `available_count` says what evidence is available now.
- A stored `field_support` that is not readable shows as the unreadable marker for this key only. The read gives 200.
- The reads make no request, and they show no metric value, post ID or post address.
- `/api/v1` gets no new route. `GET /source-capabilities` returns the 12 entries.

### AC12 — Screens (S28 §UI)

- T1 shows the detail step with its field, route, bounds, state, reason, stop class, source outcome and field support, in EN and KO. The order of the lines is the key order of AC11.
- Each value that a producer can write has a catalog text in EN and KO: the two new fields, the new route, the two field support states, each requested name and each unsupported name. An unknown name shows the installed unknown text.
- The A1 proposal card shows the `field` and the `route` of the policy with catalog texts, and not with raw codes. (Q15)
- The discovery page shows the two new fields and the new route of a recorded authority with catalog texts.
- The proposal form shows its two target inputs for each detail kind, with a sentence that names the kind and its record bound. The nickname sentence does not change.

### AC13 — Publication before use (S28 §UI, §Invariants)

- The detail observation belongs to the original run, attempt and publication, as one member. An answer, a ranking, the graph and a search use it only after the publication commit.
- A metric of this route and a metric of the keyword route have different definitions, and no reader compares them as one metric.
- After a withdrawal, the readers show the installed source-free placeholder. The step keeps its decision and its counts, and `available_count` is 0.

### AC14 — Result rule (POPOSAL.md:89-99; S28 §UI)

TR2 and T1 state the ten items for each finished detail plan:

| Item | Where |
| --- | --- |
| decision | `result_statement.decision`; the step state, reason and stop class |
| observed population | `result_statement.population`; the requested and mapped records of `field_support` |
| market coverage | `result_statement.market_coverage` = `unknown` |
| source coverage | `result_statement.source_coverage`; `field_support.fields` |
| time window | `result_statement.time_window` (the broad query); the record bound of the post history |
| metric versions and method versions | the metric definitions in `field_support.fields`; `result_statement.method_versions` |
| evidence | `result_statement.evidence` |
| uncertainty | `result_statement.uncertainty`; `field_support.unsupported` |
| freshness | `result_statement.freshness`; the avoidance reason |
| limits | `result_statement.limits`; the step bounds |

### AC15 — Runtime permission and readiness (S28 §Invariants)

- The detail step uses the installed gates of the route `brightdata_profile`: enabled, provider mode, operation authorization, source-use authorization and credential reference. A missing permission stops the step with `profile_supplementation_authorization_required`. S28 adds no configuration key and no credential. (Q10)
- The `brightdata_profile` row of `/readiness` checks the cost binding of the route that the configured policy names, when that route is one of the two installed detail routes. Else it checks `brightdata-tiktok-profile`.
- In the source capability read, `brightdata-tiktok-detail` has the facets of `brightdata_profile` only when the configured policy names it. Else its configuration is `not_configured`, its permission `unrecorded`, its access and activation `not_applicable`, with no missing prerequisite. When the policy names the detail route, `brightdata-tiktok-profile` has these values.
- No read or document states that live access exists.

### AC16 — Documents (S28 §Data)

- These documents state the new behaviour: `docs/tasks.md`, `docs/source-integrations.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/user-guide.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/functional-requirements.md`, `docs/adr/0016-explicit-bounded-profile-supplementation.md`, `docs/adr/0028-finite-acquisition-plans.md`, and the `AGENTS.md` files of `smi_tasks`, `smi_tasks/plans`, `smi_tasks/supplementation`, `smi_ingestion/adapters`, `smi_costs`, `smi_review` and `smi_review/static/client`.
- Each sentence that says "only the nickname", "one unit" or "no profile metrics" names the version or the route that it is about.

### AC17 — Unchanged behaviour (S28 §Scope)

- For a nickname policy, a policy-free scope and an offline scope, these stay equal to the base: the HTTP requests, the scope and execution digests, the reasons, the outcome, the publication members and the cost operations.
- The direct adapter `brightdata-tiktok` keeps its requests, limits, polling and mapping.
- No page, route, form, table or command is retired.

## Edge-case table

The row numbers have gaps. Each row uses the base replies and the limits of E2, if it states no other value.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C5.1 | `capabilities.entry('brightdata-tiktok-detail').document()` | the literal values and the digest of AC1 | AC1 |
| E2 | C8.1 | `post()` broad reply, then `PM`, policy `profile_metrics`, limits `max_requests`, `max_pages` and `max_records` 10 | task `usable_update`; HTTP requests 2; steps `completed`, `completed`; reason `field_observed`; 2 publication members; the detail member has 4 metrics (100, 3, 20, 2) of the account `9876` in `tiktok:public` and no `nickname` | AC3, AC5, AC6, AC13 |
| E3 | C8.1 | the broad reply, then `PH(10)`, policy `post_history`, limits `max_requests` 10, `max_pages` 10, `max_records` 11, cost ceiling 20 | HTTP requests 2; 1 detail observation; 10 content entities; 50 metrics; `records_used` 2; reason `field_observed`; 2 publication members | AC3, AC5, AC6, AC13 |
| E4 | C5.1 | the digests of the 11 installed entries and `REGISTRY_VERSION` | equal to the base | AC1 |
| E5 | C5.1 | `task_integration` of `tiktok-web`, `tiktok-oembed`, `brightdata-tiktok` | `not_task_integrated` for each | AC1 |
| E6 | C3.5 | policy field `caption`; `Profile_Metrics`; `profile_metrics ` with a space; `''`; null; `["post_history"]` | `invalid_supplementation_policy` for each | AC2 |
| E7 | C2.9 | `profile_metrics` with the version `missing-nickname-v1`; TOML `[offline.supplementation]` with only `field = "profile_metrics"` | `invalid_supplementation_policy` for each | AC2 |
| E8 | C2.9 | the pairs (`post_history`, `brightdata-tiktok-profile`), (`nickname`, `brightdata-tiktok-detail`), (`profile_metrics`, `tiktok-web`), (`profile_metrics`, `tiktok-oembed`), (`profile_metrics`, `brightdata-tiktok`) | detail `stopped`, `capability_unavailable`; HTTP requests 1 for each | AC2, AC3 |
| E9 | C6.1 | the serialized scope and execution digest of a nickname policy and of a scope with no policy | equal to the base | AC2, AC17 |
| E10 | C2.1 | proposal form with the extra keys `field`, `route`, `num_of_posts` | the installed `invalid_form` refusal; no proposal row | AC2 |
| E11 | C6.9 | the same proposal request ID, with the operator policy changed from `profile_metrics` to `post_history` | `proposal_request_conflict`; no second row | AC2 |
| E12 | C6.5 | an approved proposal with `profile_metrics`; the operator configures `post_history` before the submission and before the run | the task runs with the pinned `profile_metrics`; no request goes to the posts dataset | AC2 |
| E13 | C5.1 | `check_steps` with the detail `field` `post_history` on a task with `profile_metrics`; with `profile_metrics` | `step_field_not_approved`; `authorized` | AC2 |
| E14 | C2.4 | `check_steps` with two detail steps (`profile_metrics` and `post_history`) | `invalid_acquisition_plan_steps` | AC2 |
| E15 | C2.9 | detail policy and no `profile_supplement` | detail `stopped`, `profile_target_not_approved`; HTTP requests 1 | AC3 |
| E16 | C2.9 | an active live schedule with a detail policy | the broad step runs; detail `stopped`, `profile_target_not_approved`; the daily post allowance counts only the broad post | AC2, AC3 |
| E17 | C2.9 | an `offline-keyword-json` task with a detail policy | no detail step; `value_policy` is the copy | AC3 |
| E18 | C2.1 | the broad reply has the native ID `5555` | detail `stopped`, `approved_profile_not_discovered`; HTTP requests 1 | AC3 |
| E19 | C2.7 | expected value 0; expected 1 and minimum 2 | `insufficient_information_value`; HTTP requests 1 | AC3 |
| E20 | C8.2 | E2, the second HTTP request | the literal URL, query, headers and body of AC4 for `profile_metrics`; one `Authorization` header; no token in the body | AC4 |
| E21 | C8.2 | E3, the second HTTP request | the literal body of AC4 for `post_history` with `num_of_posts` 10 and `limit_per_input` 10 | AC4 |
| E22 | C2.2 | `post_history` with `max_records` 2; 4; 10; 11; 100 | record bound 1; 3; 9; 10; 10; the request has the same number | AC3, AC4 |
| E23 | C2.2 | `max_records` 1; `max_pages` 1; `max_requests` 1 | detail `stopped` with `record_limit_reached`; `record_limit_reached`; `request_limit_reached`; HTTP requests 1 | AC3 |
| E24 | C2.7 | remaining bytes 300,000; 262,144; 5,000 | read limit 262,144; 262,144; 5,000 | AC4 |
| E25 | C2.7 | a detail body of one byte below the read limit; equal to it; above it | mapped; `response_byte_bound_reached`; `response_byte_bound_reached` | AC4, AC8 |
| E26 | C3.4 | target URL with `..`, a query, a port, a second path part, the host `m.tiktok.com` | `invalid_profile_supplement_scope` for each | AC2 |
| E27 | C4.8 | E2, each stored row, each API body and each log line of the run | the token is absent | AC4, AC10 |
| E40 | C3.5 | `PM` with `followers` 0; `"250"`; -1; 1.5; true; null; `"1,000"`; 10**30; absent | observed 0; observed 250; `unavailable` for the next 6; `not_returned`. No case gives a zero that the source did not return | AC6 |
| E41 | C2.4 | `PM` with all four metrics absent; with all four invalid | `completed`, `field_still_unknown`, `field_state` `not_returned`; `unavailable` | AC6 |
| E42 | C3.5 | `PH(3)`, row 1 without `share_count`, row 2 with `share_count` `"x"` | `field_support` item `{name: "brightdata.share_count.v1", observed: 1, not_returned: 1, unavailable: 1}`; reason `field_observed` | AC6 |
| E43 | C1.4 | row with `profile_id` `09876`; `9876 `; full-width `９８７６`; the integer 9876 | the first 3 are not mapped; the last is mapped | AC5 |
| E44 | C3.5 | `PH(4)`, one row with `profile_id` `5555`; one with `author_id` `9876` and `profile_id` `5555`; one with no `profile_id` and no `author_id` | unresolved `author_identity_mismatch`; `conflicting_author_ids`; `missing_stable_id`; the fourth row is mapped | AC5 |
| E45 | C3.5 | `PH(2)`, row 1 with `profile_url` `https://www.tiktok.com/@other`; absent with a permalink of `@example`; absent with a permalink of `@other`; a value that is not a URL | `profile_reference_mismatch`; mapped; `profile_not_corroborated`; `missing_or_invalid_profile_url`; row 2 is mapped in each case | AC5 |
| E46 | C3.5 | `PH(3)` where 2 rows have the post ID `8001` and different `play_count` | both rows `ambiguous_stable_id`; 1 mapped record | AC5 |
| E47 | C2.4 | `PH(11)` for the record bound 10; `PM` with 2 rows | refused; `response_not_eligible`; no detail member | AC5, AC8 |
| E48 | C3.5 | detail body `[]`; `{}`; `null`; `"x"`; not JSON; a list with the nesting depth 10,000; `[1]` | refused; `stopped`, `source_failure`, `response_not_eligible`; the broad member publishes | AC5, AC8 |
| E49 | C3.5 | `PH(3)` with one row `{"error": "x"}`; with 3 error rows | 2 mapped records and 1 `provider_error_row`; refused | AC5 |
| E50 | C3.5 | `create_time` absent; `"yesterday"`; with no offset; `9999-12-31T23:59:59-05:00` | `published_at` is `not_returned` for the first 3; for the last, no exception leaves the worker and the task ends | AC6 |
| E51 | C2.2 | a post with `create_time` before `published_from` of the broad query | mapped; `result_statement.time_window` shows the window of the broad query | AC5, AC14 |
| E52 | C3.12 | `url` with U+0000; a lone surrogate in `profile_url` | the row is not mapped; the task ends; no row stays in progress | AC5 |
| E53 | C8.1 | extra provider keys `nickname`, `description`, `biography`, `video_url` in a row | no field, metric or entity for them | AC6 |
| E54 | C6.1 | `BrightDataTikTokMapper` and `BrightDataNicknameMapper` with their installed inputs | equal to the base | AC17 |
| E60 | C8.6 | E2, `field_support` in the database and in TR2 | `requested` 1; `records` 1; 4 items with `observed` 1; `unsupported` equal to the 5 names of AC1 | AC6, AC11 |
| E61 | C8.6 | E3, `field_support` | `requested` 10; `records` 10; 8 items with `observed` 10 | AC6, AC11 |
| E62 | C6.1 | the nickname step of the base fixture | reason, state and member as at the base; `field_support` `{requested: 1, records: 1, fields: [nickname 1/0/0], unsupported: [account_equivalence_unestablished, biography, profile_metrics]}` | AC6, AC17 |
| E63 | C6.7 | E42, the counts in the plan and the assertions and metrics of the published member | equal | AC6 |
| E70 | C6.1 | a second approved task with the same target and `profile_metrics` after E2, with new broad evidence | detail `stopped`, `field_already_supported`, `low_marginal_value`; avoidance `matched` 1, `capture_unknown`; HTTP requests of the task 1 | AC7 |
| E71 | C2.9 | each second task has new broad evidence: after E2, a task with `post_history`; after E3, a task with `profile_metrics`; after a nickname task, a task with each new kind | no match; the detail request runs | AC7 |
| E72 | C2.9 | after E2, a task with the nickname policy and new broad evidence | the installed nickname request runs | AC7, AC17 |
| E73 | C6.1 | a published run of the direct adapter `brightdata-tiktok` with metrics of `9876` captured 1 hour ago; 2 days ago | `fresh_support`, `sufficient_fresh`; `capture_stale`, `low_marginal_value`; no detail request | AC7 |
| E74 | C1.3 | retained metrics of `9876` in `web:public`; the account `9876` of the platform `x`; an author `09876` | no match; `other_namespace` 1; 0; 0 | AC7 |
| E75 | C6.2 | each column of the retained observation and metric rows before and after E70 and E73 | equal; `captured_at` stays null in E70 | AC7 |
| E76 | C2.8 | more than 100 earlier tasks with the native ID and no match in the first 100 | `prior_support_scan_limit`; HTTP requests 1 | AC7 |
| E77 | C6.12 | the matched member of E70 is withdrawn before the check | avoidance `support_withdrawn`; `source_support_unavailable`; HTTP requests 1 | AC7 |
| E78 | C8.1 | a retained member where only `share_count` of one post is observed | match for `post_history` | AC7 |
| E80 | C2.7 | `configure_route('brightdata-tiktok-detail', scope, max_units=…)` with 10; 1; 9; 11; 0 | bound; `unsupported_cost_route_contract` for the other 4 | AC9 |
| E81 | C2.9 | the binding of the detail route to a scope of the unit `declared-post-bound`, of the provider `x`, of the synthetic basis | `unsupported_cost_route_contract` for each | AC9 |
| E82 | C5.1 | SQL insert of (`brightdata-tiktok-detail`, 1); (`brightdata-tiktok-profile`, 10) | the CHECK refuses both | AC9 |
| E83 | C8.2 | E2; E3; E3 with `max_records` 4. The allowance after each, with the rate 1 | outstanding 2; 11; 4. `charge_units` `1`; `10`; `3` | AC9 |
| E84 | C2.2 | ceiling 10 for E3; ceiling 11 | detail `cost_allowance_exhausted`, `monetary_refusal`, HTTP requests 1; then 2 requests | AC9 |
| E85 | C2.5 | no detail binding; a detail binding to another scope than the broad route; only the nickname binding | `shared_cost_configuration_required`; HTTP requests 1 | AC9 |
| E86 | C6.1 | `PH(4)` returned for the bound 10, then the final reconciliation with 4 units | outstanding stays 11 before it; the installed reconciliation result after it | AC9 |
| E87 | C6.10 | two tasks with one target at a barrier before the admission; ceiling for one detail request | one request; the other step ends `cost_allowance_exhausted` | AC9 |
| E90 | C6.4 | detail reply 202 with a `snapshot_id`; then `run_one` again, two times | `source_failure`, `provider_pending_unresumed`, `response_unknown`; HTTP requests 2 in total; no request to `/progress` or `/snapshot`; no snapshot ID in the plan tables | AC8 |
| E91 | C6.4 | detail replies 400; 401; 402; 429; 500; then `run_one` | `source_http_failure`, `source_failed`; HTTP requests 2 in total for each | AC8 |
| E92 | C6.4 | the transport raises `TimeoutError`; `URLError`; `ConnectionResetError`; a redirect; the content type `text/html` | `provider_operation_ambiguous`, `response_unknown`; HTTP requests 2 in total | AC8 |
| E93 | C6.4 | the process stops after the dispatch commit and before the response; then `run_one` | detail `stopped`, `cost_operation_in_flight_or_uncertain`, `response_unknown`; no second detail request | AC8 |
| E94 | C6.4 | the process stops at the commits `evidence`, `canonical`, `plan_result` and `completion` of the detail response; then `run_one` | the installed S27 result of each fault; HTTP requests 2 in total | AC8 |
| E95 | C6.4 | the evidence root is not writable at the detail save | `evidence_not_saved`, `source_failed`; the broad member publishes; `field_support` keeps the counts of the response; `collected` is empty | AC8, AC11 |
| E96 | C6.10 | a second worker takes over after the state `selected` and before the dispatch | exactly one detail request | AC8 |
| E97 | C6.1 | each stop of E90 to E95 | the broad member is published; the commitment stays outstanding; outcome `partial_update` | AC8, AC9 |
| E100 | C6.5 | migration of a base database with rows of each plan state, two times | one new nullable column; each old value equal; the second call changes nothing | AC10 |
| E101 | C6.5 | base rows: a detail step `completed`; `stopped` with a `field_state`; `stopped` with no `field_state`; `planned`; a legacy document `completed` | `legacy_unrecorded`; `legacy_unrecorded`; null; null; `legacy_unrecorded` | AC10, AC11 |
| E102 | C6.5 | a new detail step in each state | never `legacy_unrecorded` | AC10 |
| E103 | C6.5 | the base fixtures `tests/fixtures/s27/` (queued, waiting, selected, dispatched, returned) run by the S28 code | the installed result of `tests/test_s27_legacy.py`; no refusal | AC10, AC17 |
| E104 | C4.8 | the three plan tables after E2, E3, E44 and E90 | no metric value of a post, post ID, post address, publication time, snapshot ID or token | AC10 |
| E110 | C3.7 | by SQL, `field_support` is `[]`; `"x"`; 5; `{}`; has an extra key; `observed` true, -1, `"1"`, 1e400 and a 4,301-digit integer; `fields` with 101 items; the depth 5,000 | 200; the unreadable marker for `field_support` only; the other step members equal | AC11 |
| E111 | C3.7 | by SQL, counts that do not add up to `records`; a name that is not in the kind; two items with one name | 200; the unreadable marker for `field_support` | AC11 |
| E112 | C6.2 | TR2 two times after E2 | no row changes; no HTTP request | AC11 |
| E113 | C8.6 | one recorded TR2 response of E3, against the client stub | equal keys, types and list shapes | AC11, AC12 |
| E114 | C5.1 | the TR2 step key set | the 17 installed keys and `field_support` | AC11 |
| E115 | C2.10 | the TR2 body of E3 | below 1,048,576 bytes; 8 items in `fields` | AC11 |
| E116 | C5.1 | `GET /source-capabilities` and `GET /source-capabilities/brightdata-tiktok-detail` | 12 routes in registry order; 200 with the values of AC1 | AC11 |
| E120 | C5.6 | T1 for E2, E3, E42, E70, E90 and E101 in EN and KO | each member has a catalog text; no raw code, JSON, `undefined` or empty text; the lines have the order of AC12 | AC12 |
| E121 | C5.1 | the keys of the client maps for field, route, field support state and support name, against the owner sets | equal; EN and KO texts exist and are different | AC12 |
| E122 | C5.2 | T1 with the field `new_kind`, the route `new-route` and the support name `new_name` | the installed unknown text; no raw code | AC12 |
| E123 | C5.6 | the A1 card with each detail kind in EN and KO; with an unknown field | the catalog text of field and route; the unknown text | AC12 |
| E124 | C5.6 | the discovery page with a recorded authority of each detail kind | the catalog text; no unknown text | AC12 |
| E125 | C6.1 | the proposal form with no policy; `nickname`; `profile_metrics`; `post_history` | no target input; the base text; a text with the kind and 1 record; a text with the kind and 10 posts | AC12 |
| E126 | C6.12 | T1 is open while the step moves from `selected` to `completed`; a language change after it | the installed reload shows the new state; no old line stays; no new poll or timer | AC12 |
| E127 | C5.1 | each unavailable field name of the detail route in the conversation and graph views | an existing catalog text in EN and KO | AC12 |
| E130 | C6.4 | a search, a campaign ranking and an answer before and after the publication commit of E3 | no detail evidence before; the search finds the member after | AC13 |
| E131 | C2.3 | a ranking by `brightdata.tiktok.play_count.v1` with E3 in the knowledge base | equal to the ranking without E3 | AC13 |
| E132 | C6.12 | the source policy of the detail member of E2 is revoked; then T1, the publication page and a search | the source-free placeholder; `available_count` 0; `field_observed` and the counts stay; no metric value | AC13 |
| E133 | C8.3 | the graph of E3 | 10 content nodes with an author edge to the `tiktok:public` account; no edge to an identity of `brightdata:tiktok-posts` | AC5, AC13 |
| E134 | C6.1 | knowledge interpretation of the detail members of E2 and E3 | no claim from a missing caption; the task ends `usable_update` | AC13 |
| E140 | C8.4 | TR2 and T1 of E2, E3, E70 and E90 | each of the ten items of AC14 has its stated member with a value | AC14 |
| E141 | C5.1 | `result_statement` of E3 | `value_policy` `supplementary-detail-v1`; plan `broad-detail-plan-v1`; market coverage `unknown`; no price and no rate | AC14 |
| E150 | C2.5 | the permission missing; the source use not authorized; no credential reference; the route disabled | `profile_supplementation_authorization_required`; HTTP requests 1 | AC15 |
| E151 | C2.9 | readiness with the detail policy and only the nickname binding; with the detail binding | `cost_route_binding_missing`; no missing prerequisite | AC15 |
| E152 | C6.1 | readiness and both route facets with no policy and with the nickname policy | equal to the base; the detail route has `not_configured` | AC15 |
| E153 | C6.6 | the key set of `readiness.routes` and of each facet | equal to the base | AC15 |
| E154 | C6.4 | the permission is withdrawn between `selected` and the dispatch | `profile_supplementation_authorization_required`; no detail request | AC15 |
| E160 | C4.1 | each changed interface of AC1 to AC15 | the documents of AC16 state it | AC16 |
| E161 | C4.4 | `git grep` in `docs/`, `src/` and the `AGENTS.md` files for "maps no profile metrics", "It never goes on to posts", "only `nickname`", "one fixture/Bright Data unit" and "The only field is the" | no active sentence states the old rule for the detail route; the nickname sentences name their version | AC16 |
| E162 | C4.6 | the installed-table count 114 and the entry count of the registry table | 114; 12 rows | AC16 |
| E163 | C4.8 | the sentences about the billing, the capture time and the completeness of the post history | "unknown" for each; no live readiness claim | AC16 |
| E164 | C4.2 | the ERD block of `acquisition_plan_steps` against the DDL | equal columns, with `field_support` | AC16 |
| E170 | C6.1 | `tests/test_supplementation.py`, `test_bright_data.py`, `test_costs.py`, `test_live_discovery.py`, `test_live_schedules.py` and `test_s27_*.py`, with only the edits T2 and T3 | pass | AC17 |
| E171 | C6.1 | the HTTP requests, cost request ID, method and units of a nickname task | equal to the base | AC17 |

### Catalog classes that do not apply

- C1.1, C1.2 and C1.5 to C1.8 not applicable: no text is tokenized, folded or searched.
- C2.6 and C2.11 not applicable: no graph seed and no paged read is added.
- C3.1 to C3.3, C3.6 and C3.8 to C3.11 not applicable: no parser, CLI flag, scanner, echo or cursor is added.
- C4.3, C4.5 and C4.7 have no row in the table: C4.3 is AC16, C4.5 has no new command, C4.7 is the section "Existing tests that change".
- C6.3 and C6.8 not applicable: no refusal changes files; no database time comparison is added.
- C6.11 not applicable: S28 retires no page, route or form.
- C6.13 not applicable: no client reducer, timer, command or lease is added.
- C7 not applicable: no tool starts an external program.

## Interfaces touched

- `smi_ingestion.adapters`: `bright_data.py` (`BrightDataTransport.fetch_detail`, `BrightDataDetailCollector`, `BrightDataDetailMapper`), `capabilities.py` (one entry, one baseline digest).
- `smi_tasks`: `supplementation/policy.py` (accepted fields), `plans/` (`codes.py` with the detail kinds, `__init__.py`, `store.py`, `schema.sql`), `status.py` (`PLAN_STEP_KEYS`), `worker.py` (mapper registration by route).
- `smi_costs`: `store.py` (`configure_route`), `schema.sql` (the CHECK of `cost_route_controls`).
- `smi_review`: `configuration/readiness.py`, `configuration/sources.py`, `proposal_views.py` (form sentence), client `catalogs.mjs` and `tasks.mjs`. No new client module or asset.
- `/api/v1`: TR2 `GET /tasks/{task_id}` gets one step key. `GET /source-capabilities` gets one entry. No route is added or removed. The tool `task.status` follows TR2.
- Tables: one nullable column of `acquisition_plan_steps`; one changed CHECK of `cost_route_controls`. No new table.
- CLI: no change. Configuration keys: no change; `offline.supplementation.field` accepts two more values.
- Code lists: detail kinds, detail routes, field support states, support names. Documents of AC16.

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
- Existing tests: 7 entries (T1 to T7).
- Expected product diff size: about 600 to 900 lines without tests and documents.

### Existing tests that change

Found with `git grep` at `c77ffe89`. Not run for this plan. No entry has an approval at this time. (Q14)

| Entry | Test | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_source_capabilities.py:18-19,29-68,96,106` | 11 route IDs, 11 literal entries, the count 11, one supplement | adds the route ID and the literal entry of AC1; the count 12; the literal supplement of the new entry |
| T2 | `tests/test_s27_docs.py:203` | `len(capabilities.BASELINE_DIGESTS) == 11` | 12; the four literal base digests stay |
| T3 | `tests/test_s27_reads.py:28-29` and `test_e108_the_client_value_sets_are_the_owner_sets` | 17 step keys; one field and three routes | adds `field_support`; three fields, four routes and the two new sets |
| T4 | `tests/test_task_parity.py:374-376` and the expected sets of `steps.field` and `steps.route` | 17 literal step keys; one field; the nickname route | adds `field_support`; the owner sets of `plans/codes.py` |
| T5 | `tests/client/task-plan-values.mjs` | the stub `PLAN` and `SETS` | the stub gets `field_support` from one recorded response; the new values |
| T6 | `tests/client/task-plan.test.mjs:61-63,127-132` | the line order; the table of coded leaves | adds the `field_support` lines and leaves; each base line stays |
| T7 | `tests/test_discovery_display.py:232-235` | one field and one route, with a comment that only `nickname` is valid | three fields and two routes; the comment names the three kinds |

No assertion becomes weaker.

### Existing tests and checks that the change reaches and that stay unchanged

| Test or check | Why the change reaches it | What keeps it |
| --- | --- | --- |
| `tests/test_source_capabilities.py:235-247` | the adapters of `SOURCE_CONTRACTS`; the default policy | `SOURCE_CONTRACTS` and the default policy do not change |
| `tests/test_source_capabilities_api.py:16,142-222` | route order; the not-configurable routes; the readiness key set | the order is read at run time; the new route is `not_configured`; no readiness key is added |
| `tests/test_source_capability_docs.py:29-43` | the documentation table must equal the registry | AC16 adds the row |
| `tests/test_discovery_display.py:389-441` | the policy key set; the field `caption` is refused | six keys stay; `caption` stays refused |
| `tests/test_s27_docs.py:123-131,161,205-206` | the ERD columns, three `CREATE TABLE`, the digests, the method version | the column is in the DDL text and in the ERD; the versions do not change |
| `tests/test_s27_plans.py:397-399`, `tests/test_s27_signoff_checks.py:80-87`, `tests/test_task_parity.py:425` | 22 owner reasons and the shared reasons | no reason is added |
| `tests/test_s27_legacy.py`, `tests/fixtures/s27/` | the base rows run with the new column | the column is nullable (E103) |
| `tests/test_supplementation.py`, `tests/test_pilot_configuration.py:365-489` | the nickname request, the readiness of `brightdata_profile` | AC17, E152, E171 |
| `tests/client/tasks.test.mjs:62,309-357` | step stubs with no `field_support` | an absent member uses the installed text of an absent value |
| `tests/client/research.test.mjs:51-52,265-271` | the key order of the policy record; the stub route `profile-route` | the keys stay; the stub route shows the unknown text and no assertion reads it |
| `tests/test_research_reads.py:255-305`, `tests/test_research_features.py:68-78` | damaged and long policy values in AR2 | the AR2 projection does not change |
| `tests/test_operator_commands.py`, `tests/test_live_recent.py:51,231` | cost bindings of 1 and 10 units | the installed pairs of route and units stay |
| the installed-table counts of 114 (`tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1836` and others) | a table count | no table is added |
| `tests/test_h3_registry_golden.py`, `tests/h3_registry_scan.py` | cost and wait codes | no code is added |
