# S11 contract

Lane: full — public /api/v1 read, protected AGENTS.md files, task scope pinning.

Status: the plan gate and round-0 decisions are merged (S11-L, S11-Q1 to S11-Q9, S11-Q5b, S11-GATE-P1 to P4, S11-HG1 to S11-HG9, S11-G1, G6, G9, G10, G13 to G18, G21, G23/G24, G25, G26, G27). Gaps G2–G5, G7, G8, G11, G12, G19, G20, G22 and G28 are settled by the spec or a constraint. The binding rules are in `.scratch/pilot-roadmap/reviews/S11-constraints.md`. A tag such as [S11-Q2] or [S11-G1] cites the merged decision with that ID. Source spec: `implementation-roadmap/specs/11-source-capabilities.md`, cited below as "S11 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract` ("AT §Shared contract"). S02 readiness: `src/smi_review/configuration/readiness.py` (`readiness(config)`).

## Objective

Operators and planners can distinguish a route's installed capability, actual access/use permission and field/time coverage before work is admitted. S11 adds a typed versioned capability registry and public readiness read, describes the installed fixture, Bright Data keyword/profile, official recent-X and other existing adapters truthfully, and adds bounded broad-discovery prioritization using available recency/engagement/trend evidence. It does not invent missing API/oEmbed/web routes. It describes the oEmbed and tiktok-web adapters as existing for supplied references but not task-integrated. The D1 screen is S16. (S11 §User outcome; §Scope and non-goals.)

## Definitions used by this contract

- **Registry**: the new module `smi_ingestion.adapters.capabilities`. It holds one frozen `RouteCapability` entry for each installed route and the registry version `source-capabilities-v1`.
- **Installed routes**: exactly these 11 route IDs, in this order: `fixture-json`, `fixture-html`, `snapshot-json`, `offline-keyword-json`, `brightdata-tiktok-keyword`, `brightdata-tiktok`, `brightdata-tiktok-profile`, `tiktok-oembed`, `tiktok-web`, `x-recent-search`, `monitoring-x`. [S11-Q6]
- **Canonical JSON**: `json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)` encoded as UTF-8.
- **Entry digest**: the lowercase hex SHA-256 of the canonical JSON of the object with the entry's `route_id`, `operations`, `platform`, `native_namespace`, `fields`, `unavailable_fields`, `metrics`, `time_semantics`, `limits`, `policy_basis`, `task_integration`, `acquires_task_records` and `supplement` values. `label` and `registry_version` are not in it. [S11-Q3]
- **Material change**: a change of the entry digest or of the registry version. A change of `label` only is not material. [S11-Q3]
- **Capability pin**: the scope key `capability` = `{"registry_version": "source-capabilities-v1", "route": <route_id>, "entry_digest": <entry digest>}`.
- **Baseline digest**: the entry digest of each route at `source-capabilities-v1`, written as a literal constant in the registry module. A task, schedule authority or discovery-history entry without a capability pin is compared with it. [S11-Q3]
- **Expected registry key**: the optional pilot TOML key `[sources].capability_registry`. [S11-Q5, S11-Q5b]
- **Selection policy**: the new frozen `SelectionPolicy` in `smi_tasks.discovery` with exactly the keys `version` (operator label, 1–100 characters), `method` (`bounded-recency-engagement-v1`), `recency_rule` (`published_at_desc`), `recency_bucket_days` (integer 1–366), `engagement_rule` (`route_primary_metric_desc`), `trend_baseline` (`none`) and `unknown_disposition` (`after_known`). Every key is required and has no default. [S11-Q2, S11-G27]
- **Policy digest**: the lowercase hex SHA-256 of the canonical JSON of the seven-key policy object.
- **Primary engagement metric**: `metrics[0]` of the route entry: `synthetic.views.v1` for `offline-keyword-json` and `brightdata.tiktok.play_count.v1` for `brightdata-tiktok-keyword`.
- **Sample**: the records of the one pinned source response that the collector reads for a task (at most 100 records for `offline-keyword-json`; the one requested record for `brightdata-tiktok-keyword`).
- **Candidate**: a sample record with the installed selection status `matched` or `unassessable`.
- **Known candidate**: a `matched` candidate whose publication time parses and whose primary engagement metric is a non-negative integer that is not a boolean. Every other candidate is an **unknown-input candidate**.
- **Omission reason** (closed set): `outside_query_scope`, `not_collected_run_limit`, `not_collected_run_failed`. [S11-G17]
- **Selection status** (closed set): `recorded`, `not_started`, `source_response_order`, `not_applicable`, `legacy_unrecorded`, `unreadable`. [S11-G6, S11-R1-C6]
- **First dispatch**: the first collector call of a task. A task has had its first dispatch when its attempt has an ingestion run. [S11-G14]
- **Readiness facets**: the keys `installed`, `configuration`, `permission`, `access` and `activation` of one route's readiness object (AC4). [S11-Q1]
- **Standard fixture**: a synthetic `offline-keyword-json` corpus of 8 records, written in the shape that the installed `KeywordFixtureCollector` reads, with query `serum`, subject `brand-a` and window `2026-10-01T00:00:00Z` to `2026-11-01T00:00:00Z`:
  - R1 matched, published `2026-10-30T10:00:00Z`, views 50;
  - R2 matched, published `2026-10-30T09:00:00Z`, views 900;
  - R3 matched, published `2026-10-10T00:00:00Z`, views 5000;
  - R4 matched, published `2026-10-30T11:00:00Z`, no `metrics` object;
  - R5 outside the window (published `2026-09-01T00:00:00Z`);
  - R6 without the query term in the caption;
  - R7 with no `published_at` (unassessable);
  - R8 matched, published `2026-10-29T00:00:00Z`, views 10.
  - The policy has `version = "pilot-selection-1"` and `recency_bucket_days = 1`, and the route limits have `max_records = 3`.

## Acceptance criteria

1. **AC1 — Registry entries.** `capabilities.entries()` returns the 11 installed routes in the Definitions order. Each entry has exactly the keys `route_id`, `registry_version` (`source-capabilities-v1`), `label` (non-empty text), `operations`, `platform`, `native_namespace`, `fields`, `unavailable_fields`, `metrics`, `time_semantics`, `limits`, `policy_basis`, `task_integration`, `acquires_task_records`, `supplement` and `entry_digest`.
   - `fields`, `unavailable_fields` and all metric lists other than a discovery route's are sorted. A discovery route lists its primary metric first, then the others sorted.
   - `time_semantics` = `{"published_at": P, "captured_at": C, "measured_at": M}`.
   - `acquires_task_records` is `true` when the route acquires records for tasks, and `false` when the route only writes source observations outside tasks or writes monitoring captures. [S11-Q6]
   - The values are exactly these (`ops` = `operations`, `ns` = `native_namespace`, `integration` = `task_integration`, `tasks` = `acquires_task_records`):

   | route_id | ops | platform | ns | fields | unavailable_fields | metrics | P / C / M | limits | policy_basis | integration | tasks |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | `fixture-json` | `["reference_lookup"]` | `tiktok` | `fixture:public` | `author_account`, `caption`, `handle`, `published_at` | none | `synthetic.views.v1` | `returned` / `source_record` / `source_as_of_or_captured_at` | `{"max_manifest_items": 100, "max_manifest_bytes": 1048576}` | `manifest` | `task_supplied_reference` | `true` |
   | `fixture-html` | `["reference_lookup"]` | `tiktok` | `fixture:public` | `author_account`, `caption`, `handle`, `published_at` | none | `synthetic.views.v1` | `returned` / `source_record` / `source_as_of_or_captured_at` | `{}` | `manifest` | `not_task_integrated` | `false` |
   | `snapshot-json` | `["snapshot_import"]` | `tiktok` | `web:public` | `author_account`, `caption`, `handle`, `published_at`, `url` | none | `tiktok.web.comments.v1`, `tiktok.web.likes.v1`, `tiktok.web.shares.v1`, `tiktok.web.views.v1` | `returned` / `source_record` / `captured_at` | `{"max_snapshot_bytes": 16777216}` | `recorded_export` | `not_task_integrated` | `false` |
   | `offline-keyword-json` | `["keyword_discovery"]` | `tiktok` | `offline-keyword:public` | `author_account`, `caption`, `handle`, `published_at` | none | `synthetic.views.v1` | `returned` / `source_record` / `source_as_of_or_captured_at` | `{"max_corpus_records": 100, "max_corpus_bytes": 1048576, "records_per_request": 1}` | `manifest` | `task_discovery` | `true` |
   | `brightdata-tiktok-keyword` | `["keyword_discovery"]` | `tiktok` | `brightdata:tiktok-posts` | `author_account`, `caption`, `handle`, `published_at` | `collect_count`, `comment_count`, `create_time`, `description`, `digg_count`, `play_count`, `post_id`, `profile_id`, `profile_username` | `brightdata.tiktok.play_count.v1`, `brightdata.tiktok.collect_count.v1`, `brightdata.tiktok.comment_count.v1`, `brightdata.tiktok.digg_count.v1` | `returned` / `unknown` / `unknown` | `{"records_per_request": 1, "max_request_body_bytes": 8192, "max_response_bytes": 65536}` | `manifest` | `task_discovery` | `true` |
   | `brightdata-tiktok` | `["profile_lookup"]` | `tiktok` | `tiktok:public` | `author_account`, `biography`, `caption`, `handle`, `nickname`, `post_url`, `profile_url`, `published_at` | none | `brightdata.collect_count.v1`, `brightdata.comment_count.v1`, `brightdata.digg_count.v1`, `brightdata.followers.v1`, `brightdata.following.v1`, `brightdata.likes.v1`, `brightdata.play_count.v1`, `brightdata.share_count.v1`, `brightdata.videos_count.v1` | `returned` / `retrieval_clock` / `captured_at` | `{"max_profiles": 3, "max_posts": 10, "max_paid_requests": 6, "max_http_requests": 24, "max_response_bytes": 262144}` | `brightdata-unpublished-local-prototype-unverified` | `not_task_integrated` | `false` |
   | `brightdata-tiktok-profile` | `["profile_field_supplement"]` | `tiktok` | `tiktok:public` | `nickname` | `account_equivalence_unestablished`, `biography`, `profile_metrics` | none | `not_returned` / `unknown` / `not_applicable` | `{"max_requests": 1, "max_response_bytes": 262144}` | `manifest` | `task_supplementation` | `true` |
   | `tiktok-oembed` | `["reference_lookup"]` | `tiktok` | `null` | none | `audience_geography`, `engagement_counts`, `follower_count`, `post_history`, `sales_outcomes`, `view_count` | none | `not_returned` / `retrieval_clock` / `not_applicable` | `{"max_references": 10, "max_attempts_per_reference": 2, "max_http_attempts": 10, "max_response_bytes": 65536}` | `tiktok-oembed-reference-only` | `not_task_integrated` | `false` |
   | `tiktok-web` | `["reference_lookup"]` | `tiktok` | `web:public` | `author_account`, `caption`, `handle`, `published_at`, `url` | `comparison_grade_post_history` | `tiktok.web.comments.v1`, `tiktok.web.likes.v1`, `tiktok.web.saves.v1`, `tiktok.web.shares.v1`, `tiktok.web.views.v1` | `returned` / `retrieval_clock` / `captured_at` | `{"max_references": 10, "max_http_attempts": 10, "max_response_bytes": 1048576}` | `tiktok-web-local-experiment` | `not_task_integrated` | `false` |
   | `x-recent-search` | `["recent_search"]` | `x` | `public` | `caption`, `published_at` | `author_account`, `creator`, `product_association` | `x_public_like_count`, `x_public_reply_count`, `x_public_repost_count` | `returned` / `unknown` / `unknown` | `{"max_requests": 1, "max_records": 10, "max_request_bytes": 2048, "max_response_bytes": 65536, "max_window_days": 7}` | `monitoring_source_policy` | `monitoring` | `false` |
   | `monitoring-x` | `["capture_promotion"]` | `x` | `public` | `author_account`, `caption`, `published_at` | `author_account`, `creator`, `product_association` | `x_public_like_count`, `x_public_reply_count`, `x_public_repost_count` | `returned` / `source_record` / `source_record` | `{"max_records_per_run": 1}` | `monitoring_source_policy` | `monitoring` | `false` |

   - `supplement` is `null` for every route except `brightdata-tiktok-profile`, where it is exactly `{"field": "nickname", "subject": "account", "billing": "shared_cost_scope_with:brightdata-tiktok-keyword", "parent_scope": "original_run_remaining", "policy_version": "missing-nickname-v1"}`.
   - "none" in the table is the empty list `[]`; `null` is JSON null. (S11 §Scope; §Owners; §Invariants.)
2. **AC2 — Entries agree with actual collector receipts (S11-A01).** For each route in this table, one real collector and mapper run with simulated HTTP or files produces a receipt. The comparison uses only these limit keys:

   | route_id | limit keys compared with the receipt |
   | --- | --- |
   | `fixture-json` | `max_manifest_items` (manifest item count) |
   | `fixture-html` | none (run limits only) |
   | `snapshot-json` | `max_snapshot_bytes` (import file size) |
   | `offline-keyword-json` | `max_corpus_records`, `records_per_request` (observations per collect call) |
   | `brightdata-tiktok-keyword` | `records_per_request` (`num_of_posts` and `limit_per_input` of the POST body), `max_request_body_bytes`, `max_response_bytes` (byte cap passed to the transport) |
   | `brightdata-tiktok` | `max_profiles`, `max_paid_requests`, `max_http_requests`, `max_response_bytes` |
   | `brightdata-tiktok-profile` | `max_requests`, `max_response_bytes` |
   | `tiktok-oembed` | `max_references`, `max_attempts_per_reference`, `max_http_attempts`, `max_response_bytes` |
   | `tiktok-web` | `max_references`, `max_http_attempts`, `max_response_bytes` |
   | `x-recent-search` | `max_requests`, `max_records`, `max_request_bytes`, `max_response_bytes` |
   | `monitoring-x` | `max_records_per_run` (the promotion run limit) |

   For each receipt:
   - Every mapper field name that does not start with `metric:` is in `fields`. Every metric key is in `metrics`. Every name in the receipt's `unavailable_fields` is in `unavailable_fields`.
   - Every entity namespace written equals `native_namespace`, and the mapper writes no entity when it is `null`. For `x-recent-search` the comparison is made on its capture after promotion through `monitoring-x`.
   - `captured_at` rule [S11-G22]:
     - `unknown`: the receipt's `captured_at` is null;
     - `retrieval_clock`: it equals the simulated clock;
     - `source_record`: it equals the source record's capture time, or is null when the record has none.
     - `snapshot-json`: the import observation's `captured_at` equals the export record's `captured_at`, or is null when the record has none. [S11-HG6]
   - Each compared count is at most its limit value, and an input with one item more than the limit gives the installed refusal or truncation of that route. (S11-A01.)
3. **AC3 — `SourceCapabilities`.** The new `smi_ingestion.adapters.capabilities.SourceCapabilities(workspace_id, readiness)` takes a callable `readiness()` that returns a mapping from route ID to readiness facets. Trusted composition supplies it.
   - `read(route, actor)` first applies `actor.require_workspace(workspace_id)` (`workspace_access_denied`). It then calls `readiness()` once and returns the AC1 entry plus `readiness` (AC4).
   - A route ID outside the installed set raises `EvidenceError('unknown_source_route')` before `readiness()` is called.
   - `read_all(actor)` calls `readiness()` once and returns the reads of all installed routes in Definitions order.
   - The registry module opens no file, network connection or database connection itself. The only database access of a read is that of the supplied `readiness()`. (S11 §Owners; S11-G23/G24.)
4. **AC4 — Readiness facets.** Composition builds `readiness()` from the same reader that serves `GET /readiness` (`PilotComposition.readiness`). It calls that reader on every source read and reads no manifest file. Each route's `readiness` object has exactly these keys: [S11-Q1, S11-G23/G24]
   - `installed`: `true` for every installed route.
   - `configuration`:
     - For `x-recent-search`, `brightdata-tiktok-keyword` and `brightdata-tiktok-profile`, the S02 `state` of `x_recent`, `brightdata_keyword` and `brightdata_profile` (`disabled`, `uninstalled`, `blocked` or `local_prerequisites_satisfied`) in the same reader call.
     - For `offline-keyword-json` and `fixture-json`, `configured` when `[offline].manifest` is set and `not_configured` when it is not.
     - For the other six routes, `not_configurable`.
   - `missing_prerequisites`: the sorted S02 code list of the route for the three S02-backed routes, and `[]` for every other route.
   - `manifest_check`: `at_task_admission` for `offline-keyword-json` and `fixture-json` (the manifest file is checked when a task is admitted), and `not_applicable` for every other route.
   - `permission`:
     - For the three S02-backed routes in provider mode: `denied` when `operation_authorized` or `source_use_authorized` is false, and `recorded` when both are true.
     - `not_applicable` for simulated or offline mode, and for `offline-keyword-json` and `fixture-json`.
     - `unrecorded` for routes with `configuration: not_configurable`.
   - `access`: `unknown` for each S02-backed route in provider mode, and `not_applicable` for every other route. No build-time value is `verified`.
   - `activation`:
     - `activated` when the trusted runtime switch is on, and `not_activated` when it is off. The switch is `live_discovery_enabled` for `brightdata-tiktok-keyword`, the profile supplementation authorization for `brightdata-tiktok-profile`, and the enabled provider-mode `x_recent` route for `x-recent-search`.
     - `not_applicable` for every other route and for simulated mode.
   - The facets are independent of each other. For example, one route can be `configuration: local_prerequisites_satisfied`, `permission: recorded`, `access: unknown` and `activation: not_activated` at once. (S11 §UI reads.)
5. **AC5 — Public readiness read.** `GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/{route_id}` are new `ReviewWorkspace` routes. `/readiness` is unchanged. [S11-Q7]
   - Neither accepts query keys. Any query key gives 400 `invalid_request` with retry kind `new-human-request`.
   - `route_id`:
     - A non-empty value that does not match `[a-z0-9-]{1,64}` gives 400 `invalid_request`.
     - A well-formed ID that is not installed gives 404 `not_found` with retry kind `same-read`.
     - An empty segment (`/api/v1/source-capabilities/`) gives the router's existing 404 `not_found`. [S11-G25]
   - The envelope has `kind: "read"`, `content_state: "source_free"`, `frontier: null`, `display_valid_until: null` and `allowed_actions: []`.
   - `data`:
     - For the list: `{"registry_version": "source-capabilities-v1", "configuration_digest": <S02 digest>, "routes": [<AC3 read>, ...]}`.
     - For one route: the AC3 read.
   - The response contains none of these: a credential value, an environment variable name, a provider dataset ID, a snapshot ID, an endpoint path, a manifest path, a cost scope ID, a keyword count or a day allowance value. (S11 §UI reads; §Owners; AT §Shared contract.)
6. **AC6 — Operator configuration.**
   - **Registry key.**
     - `[sources].capability_registry` is optional.
     - A document without `[sources]` (or with `[sources]` and no `capability_registry`) loads as before S11, with no version check.
     - A value other than `source-capabilities-v1` (including a non-string value) gives `ConfigurationError('capability_registry_mismatch', 'sources.capability_registry')` at `PilotConfig.load` and `PilotConfig.from_document`, before any owner is constructed.
     - A document with another configuration error keeps that installed error.
     - `[sources]` accepts no other key (`unknown_key`). [S11-Q5, S11-Q5b]
   - **Selection table.**
     - `[offline.selection]` holds the seven selection policy keys, all required.
     - These give `ConfigurationError('invalid_selection_policy', 'offline.selection')` before any owner is constructed: a missing key, an unknown key, a wrong type (boolean, float, string for an integer), a value outside its closed set, or `recency_bucket_days` outside 1–366.
     - `unknown_disposition = "exclude"` is outside the closed set. [S11-Q2, S11-G27]
     - Without the table, `OfflineRoute.selection` is `None` and discovery keeps `priority: "source_response_order"` (AC9).
   - Both values are part of the S02 configuration digest.
7. **AC7 — Bounded deterministic ordering (S11-A02).** With a pinned selection policy, the discovery collector orders the candidates of the sample before it emits the first record:
   - **Known candidates** first. The sort key is `floor(published_at_epoch_seconds / (recency_bucket_days × 86400))` descending, then the primary engagement metric descending, then source position ascending.
   - **Unknown-input candidates** come after all known candidates, in source order. [S11-Q2, S11-G1, S11-G21]
   - **Trend.** The trend input is `unknown_no_supported_baseline` for every candidate. No read has a trending claim.
   - **Omissions.**
     - Non-matching records are omitted with `outside_query_scope`.
     - When the run ends at a run limit, each ranked candidate not collected is omitted with `not_collected_run_limit`.
     - When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`.
   - **Bounds unchanged.** The collector emits the ordered candidates one per call, as installed. The run limits, the request count and the live route's `num_of_posts: 1` / `limit_per_input: 1` request are unchanged. The policy never adds a record that the installed scope match rejects. [S11-Q8]
   - **Live route.** A live record with selection status `outside_scope` keeps its observation and request/cost history, gets no `selection_rank` and no `rank_inputs`, and is omitted with `outside_query_scope`. [S11-G18]
   - **Determinism.** The same corpus, scope and policy give the same order on every run, on every resume and after a restart. (S11 §Owners; §Invariants.)
8. **AC8 — Saved and reopened selection basis.** [S11-Q4]
   - **Observation coverage.** Each emitted ranked observation's `coverage.discovery` holds:
     - `priority: "selection_policy"`;
     - `selection_policy: {"version", "method", "policy_digest"}`;
     - `selection_rank` (1-based);
     - `rank_inputs: {"published_at": <ISO UTC> | null, "recency_bucket": int | null, "engagement": {"metric": <key>, "value": int} | null, "trend": "unknown_no_supported_baseline", "unknowns": [<sorted names of the unknown inputs among published_at, engagement>]}`.

     An unassessable candidate records the inputs that are present and lists only the missing ones in `unknowns`. [S11-G21]
   - **Run checkpoint.** It holds `selection: {"policy_digest": <policy digest>, "ranked": [<source positions in rank order>], "omitted": [[<source position>, <omission reason>], ...]}`. It holds no caption, handle, URL or metric value. [S11-HG1]
     - `omitted` holds every omission with its reason: `outside_query_scope` from the first collect; `not_collected_run_limit` for each ranked candidate not collected when the run stops at its record or request limit; `not_collected_run_failed` for each ranked candidate not collected when the run fails.
     - A run that stops at a limit or fails writes its checkpoint with these omissions at the end of the run.
     - This holds for every terminal failure after the first collect started: a failure at the first emission or at its first save, and a failure that the worker raises. The collector gives the run its ranked selection, with no extra request or record. [S11-R1-C2, S11-R1-C3]
     - `selection` stays at the top level of the run checkpoint, also for a supplemented live task. [S11-R1-C4]
     - The task read takes every omission reason from the checkpoint.
   - **Task read.** `AcquisitionTasks.read(task_id, actor)` returns `selection`, one of:
     - `{"status": "recorded", "policy": <policy>, "capability": <pin>, "ranked_count": int, "omissions": [{"source_position": int, "reason": <code>}, ...]}`, where `ranked_count` is the number of ranked candidates (the length of `ranked`), not the number admitted [S11-HG7];
     - `{"status": "not_started", "policy": <policy>, "capability": <pin>, "ranked_count": 0, "omissions": []}`, for a task with a pinned policy and no checkpoint `selection` (queued, waiting before its first collect, or skipped by discovery history) [S11-G6];
     - `{"status": "source_response_order", "capability": <pin>}`, for a task admitted after S11 without a policy;
     - `{"status": "not_applicable"}`, for every supplied-reference (`fixture-json`) task: queued, running and finished, admitted before or after S11. Its scope bytes do not change (AC9). [S11-R1-C6]
     - `{"status": "legacy_unrecorded"}`, for a discovery task without a capability pin (admitted before S11);
     - `{"status": "unreadable"}`, when a stored pin, policy or checkpoint selection value cannot be read. A stored pin is also unreadable when its `registry_version` is not a known registry version, its `route` differs from `scope.route`, or its `entry_digest` is not 64 lowercase hexadecimal digits. Dispatch of such a task still ends with `task_configuration_changed`. [S11-HG2]
   - **Rank inputs read.** The new governed read `IngestedEvidence.rank_inputs(observation_ids, actor, *, include_synthetic=False)` returns, for each requested observation ID, its `rank_inputs`, or `"legacy_unrecorded"` when the stored coverage has no `rank_inputs` object [S11-G5], or `"unavailable"` when the current source policy does not permit display.
     - Synthetic observations need the explicit opt-in `include_synthetic=True`; without it the read raises `synthetic_evidence_excluded`. Offline keyword results are synthetic, so their reads need the opt-in. [S11-HG8]
     - A stored `rank_inputs` object with one member that cannot be decoded or read keeps the other members and shows that member as null. [S11-GATE-P4]
   - Omitted records expose only their source position and reason.
   - An omission reason outside the closed set is shown as `unrecognized`. (S11 §Owners; S11-A02.)
9. **AC9 — Scope pinning and legacy digests.**
   - **New tasks.** Each discovery task (route `offline-keyword-json` or `brightdata-tiktok-keyword`) admitted after S11 has the capability pin in `scope.capability`, and `scope.selection_policy` when a policy is configured. This applies to all three admission paths: `save_proposal`/`submit_approved`, `submit_campaign_discovery` and `submit_scheduled`. The execution digest and the proposal scope digest cover both keys. [S11-Q9, S11-G12]
   - **Pinning.** A task orders by its pinned policy. A later configuration change or removal of `[offline.selection]` does not change a queued or running task. [S11-G8]
   - **Supplied-reference tasks.** A `fixture-json` task's scope is byte-identical to the installed serialization.
   - **Legacy rows.** A proposal, approval, task or schedule authority saved before S11 keeps its stored digest and passes the installed digest checks. A pre-S11 run in progress continues in source order from its saved position, with no duplicate or skipped record. [S11-G7]
   - **Offline schedules.** Each tick takes the current offline configuration, and its task pins the policy and capability it got. [S11-G9]
   - **Live schedules.**
     - A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority.
     - A live schedule activated before S11 (authority without `capability`) keeps running in source order with no policy until the operator activates it again. Its tick compares the current authority without `capability` and `selection_policy` with the recorded one, and requires the current entry digest of the route to equal the baseline digest. Its task pins the baseline capability. [S11-G10]
     - The worker rebuilds the scheduled live authority with `capability` and `selection_policy` exactly when the recorded authority has them. [S11-G11]
   - **Discovery history.**
     - The retrieval context includes `selection_policy` (or null) and the capability pin.
     - A difference in either gives a new retrieval, never `unchanged_fresh_published`.
     - A history entry recorded before S11 counts as no policy and the baseline digest of its route. [S11-G13]

   (S11 §Data migration.)
10. **AC10 — Dispatch recheck without fallback (S11-A03).**
    - **Order of checks.** Every `run_one` checks the execution digest first. A stored scope that a person edited (including `scope.capability`) ends the task with the installed `task_configuration_changed`. [S11-G16]
    - **Capability check.** Before the first dispatch only, the worker compares the intact capability pin (or the baseline digest when there is no pin) with the current registry entry of the scope route.
      - These end the task with failure code `source_capability_changed` (phase `collection`): a different entry digest, a missing route, a registry version other than the pinned one, or a discovery task whose route lacks `keyword_discovery`.
      - The task then has no request, no cost operation, no ingestion run and no observation.
      - This check comes before the live gates. A changed capability with the live switch off is `source_capability_changed`, not a wait. [S11-G15]
    - **After first dispatch.** A task that has had its first dispatch finishes under its pinned capability, and no capability check runs again. [S11-G14]
    - **Access and permission.** Removed access or permission keeps the installed live gates. `live_discovery_disabled`, `live_operation_authorization_required`, `live_source_use_authorization_required`, `live_discovery_credentials_required` and `source_policy_disallows_discovery` leave the task `waiting` with that reason, and no HTTP request is sent.
    - **Scheduled ticks.** A scheduled live tick whose recorded authority differs from the current authority (AC9 legacy rule included) is refused with the installed `live_schedule_route_configuration_changed`.
    - **No fallback.** No refusal starts a task on another route. The current policy and monetary gates still recheck at dispatch. (S11 §Failure and recovery; §Invariants.)
11. **AC11 — Reference, profile, unknown-capture and namespace results (S11-A04).**
    - **Non-discovery routes.** A `fixture-json` proposal with a publication window is refused with the new code `keyword_discovery_unavailable_supplied_reference_route` before anything is saved. A `fixture-json` proposal without a publication window is saved as an unchanged supplied-reference proposal. An operator manifest with adapter `brightdata-tiktok`, `tiktok-oembed` or `tiktok-web` keeps the installed `unsupported_task_route`. [S11-G26]
    - **Reference and profile results.** A minimal URL-only oEmbed result creates no entity, field or account. A profile-only Bright Data result creates entities only in `tiktok:public`.
    - **Unknown capture.** A result with `captured_at` null records `rank_inputs` with its known `published_at`, but establishes no freshness. Discovery history decides `capture_time_unknown`, never `unchanged_fresh_published`.
    - **Namespaces.** Results with the same handle and the same native number in the namespaces `brightdata:tiktok-posts`, `tiktok:public`, `web:public` and `offline-keyword:public` stay separate in these three reads:
      - the `external_identities` rows (one row per namespace);
      - `KnowledgeQueries.account_support` over a result that contains the observations (one account subject per namespace);
      - the entity list of `KnowledgeGraph.read` over the same observations (one entity per namespace, with no edge between them).

    (S11 §Invariants; S11-A04.)
12. **AC12 — Existing consumers through the registry.**
    - `OfflineRoute.capability()` returns the same four keys and the same values for each manifest adapter as before S11, and its `method` value is read from the registry entry.
    - `src/smi_review/proposal_views.py`, `src/smi_review/task_views.py` and `src/smi_tasks/assistant/__init__.py` import no module under `smi_ingestion.adapters`. A test checks this with the module AST.
    - **Readiness output.** Take a configuration document D that loads before S11, and D′ = D plus `[sources] capability_registry = "source-capabilities-v1"`. The S02 `readiness(D)`, `GET /readiness` and `smi-ingest readiness` outputs for D equal the literal pre-S11 outputs for D, including `configuration_digest`. The outputs for D′ equal them in every key except `configuration_digest`, and the `configuration_digest` of D′ differs from that of D. `readiness()` adds no key and no route row. (S11 §UI reads: "The agent planner consumes this contract, never adapter internals"; S11-Q5b, S11-Q7.)
13. **AC13 — Documentation.** These documents state the installed behaviour of AC1–AC12 in the same change:
    - `docs/source-integrations.md`: the route table with operations, namespaces, time semantics, task integration and `acquires_task_records`. The oEmbed and tiktok-web rows say "existing for supplied references, not task-integrated".
    - `docs/tasks.md`: the selection policy, omissions, the selection statuses, the capability pin, `source_capability_changed` and the legacy schedule rule.
    - `docs/architecture.md`.
    - `docs/data-model.md`: the new JSON keys in `acquisition_tasks.scope`, `ingestion_runs.checkpoint` and `source_observations.coverage`, and the discovery history retrieval context.
    - `docs/local-review.md`: the two routes.
    - `docs/development.md`: the `[sources]` and `[offline.selection]` keys in the configuration reference and examples.
    - `docs/implementation-spec.md:42`.
    - The live order ranks one record. This is stated in `docs/tasks.md` and `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`. [S11-Q8]
    - The instruction files in the protected-change list. (S11 §Data migration.)

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| R1 | C2.1 | Standard fixture with policy; query `serum`, subject `brand-a` | Admitted records ⊆ {R1, R2, R3, R4, R7, R8}; R5 and R6 are omitted `outside_query_scope` | AC7 |
| R2 | C2.2 | Standard fixture, policy, `max_records = 3` [G1] | Order R2, R1, R8, R3, R4, R7 is computed first, then the cap applies. 3 admitted (R2, R1, R8). R3, R4 and R7 are omitted `not_collected_run_limit`, in the run checkpoint itself and in the task read | AC7, AC8 |
| R3 | C2.3 | Standard fixture without policy and with policy, `max_records = 100` | Admitted set with policy ⊆ admitted set without policy; both have 6 records (5 matched + R7 quarantined) | AC7 |
| R4 | C2.4 | Corpus with 101 records | `invalid_discovery_response` (unchanged) | AC7 |
| R5 | C2.4 | `recency_bucket_days = 367` | `ConfigurationError('invalid_selection_policy', 'offline.selection')` | AC6 |
| R6 | C2.5 | `[offline.selection]` with only `version` and `method` | `invalid_selection_policy`; no default filled in | AC6 |
| R7 | C2.5 | No `[offline.selection]` table | `priority: "source_response_order"`; coverage byte-identical to the installed output; task `selection.status = "source_response_order"` | AC6, AC8, AC9 |
| R8 | C2.6 | Policy `trend_baseline = "none"`; any sample | Every `rank_inputs.trend` is `unknown_no_supported_baseline`; no key `trending` in any read | AC7, AC8 |
| R9 | C2.7 | Live keyword task with policy; `max_records` 1, 10 and 100 | Each POST body has `num_of_posts: 1` and `limit_per_input: 1`; request count unchanged per limit | AC7 |
| R10 | C2.8 | Corpus of 100 records, 60 matched known, `max_records = 3`; best-ranked record at source position 100 | Source position 100 is rank 1 and is admitted first | AC7 |
| R11 | C2.8 | Run of R10 stopped at the record limit, then reopened | Task read `omissions` has 57 entries `not_collected_run_limit` plus 40 `outside_query_scope` | AC8 |
| R12 | C2 | Two known candidates in one bucket with views 50 and 900 | 900 ranks before 50 | AC7 |
| R13 | C2 | Two known candidates, same bucket and same views, source positions 2 and 7 | Position 2 ranks first; 10 restarts give the same order | AC7 |
| R14 | C2 | R1 (`2026-10-30T10:00:00Z`, views 50) and R3 (`2026-10-10T00:00:00Z`, views 5000) with `recency_bucket_days` 1, 30 and 366 | Days 1: buckets 20756 and 20736, R1 ranks first. Days 30: both bucket 691, R3 ranks first. Days 366: both bucket 56, R3 ranks first. The bucket is the exact integer floor, also before 1970 and at year 9999 (`1969-12-31T23:59:59.5Z` gives -1, `9999-12-31T23:59:59.999999Z` gives 2932896) [S11-R1-C16] | AC7, AC8 |
| R15 | C2.3 | G1: unknown-input candidates R4 (source position 4) and R7 (source position 7) | R4 before R7; both after every known candidate | AC7 |
| R16 | C3.4 | `GET /api/v1/source-capabilities/..%2Fcampaigns` and `/api/v1/source-capabilities/a/b` | 400 `invalid_request` | AC5 |
| R17 | C3.4 | `GET /api/v1/source-capabilities/Brightdata-Tiktok-Keyword` | 400 `invalid_request` (no case alias) | AC5 |
| R18 | C3.4 | `brightdata%E2%80%90tiktok-keyword` (U+2010 hyphen) and full-width `ｆｉｘｔｕｒｅ-json` | 400 `invalid_request` | AC5 |
| R19 | C3.6 | `route_id` of 65 characters and of 10,000 characters | 400 `invalid_request` | AC5 |
| R20 | C3.5 | `GET /api/v1/source-capabilities?x=1`, `?` and `?route=fixture-json` | 400 `invalid_request`, retry kind `new-human-request` | AC5 |
| R21 | C3.5 | `GET /api/v1/source-capabilities/x-recent-searc` | 404 `not_found`, retry kind `same-read` | AC5 |
| R22 | C3.5 | G25: `GET /api/v1/source-capabilities/` | Router 404 `not_found` (unchanged router behaviour) | AC5 |
| R23 | C3.5 | G3: `GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/fixture-json`; `GET /api/v1/sources` | 200 with the AC5 data for the first two; 404 `not_found` for `/api/v1/sources` | AC5 |
| R24 | C3.3 | `recency_bucket_days` of 4,301 digits through `PilotConfig.from_document` (the validator path); `true`; `1.0`; `-1`; `0`; `"1"`; a TOML file with a 4,301-digit `recency_bucket_days` [S11-R1-C14] | `invalid_selection_policy` for each validator-path value; the TOML file, which the TOML reader cannot read, keeps the installed `configuration_unreadable` (AC6 installed error) | AC6 |
| R25 | C3.5 | G2: `unknown_disposition = "exclude"`; `"AFTER_KNOWN"`; `method = "bounded-recency-engagement-v2"`; extra key `weight` | `invalid_selection_policy` for each; no owner constructed | AC6 |
| R26 | C3.5 | G4: valid pilot TOML without `[sources]`; the same file with `[sources]` and no `capability_registry`; the same file with `capability_registry = "source-capabilities-v1"` | Each loads; no version check; the first two have the same `configuration_digest` as before S11 | AC6 |
| R27 | C3.5 | G4: `capability_registry = "source-capabilities-v2"`; `= ""`; `= 1`; `= true`; extra key `[sources].other = "x"` | `capability_registry_mismatch` for the first four; `unknown_key` for the extra key | AC6 |
| R28 | C3.5 | Document with `[review] port = "x"` and `capability_registry = "source-capabilities-v2"` | `invalid_bound` / `review.port` (installed error kept) | AC6 |
| R29 | C3.5 | Fixture record with `metrics.views` = `true`, `-5`, `"900"` and `1e3` | That candidate is unknown-input with `unknowns = ["engagement"]`; no collector exception; mapper result unchanged | AC7, AC8 |
| R30 | C3.5 | G20: matched record with `video.metrics` = `[900]`, `"900"` and `900` | Engagement null, `unknowns = ["engagement"]`, ordered among unknown-input candidates; no collector exception; mapper raises the installed `invalid_metrics_object` | AC7, AC8 |
| R31 | C3.3 | Fixture record with `views` of 5,000 digits | `invalid_discovery_response` (unchanged JSON decode limit) | AC7 |
| R32 | C3.7 | SQL tamper of `acquisition_tasks.scope->'selection_policy'` on PostgreSQL with each catalog value (5000-digit integers of both signs; 4300-digit control; `10**400`; `-10**400`; `1e400`; depth 10,000; depth-5,000 control; both out-of-range UTC strings; boolean; string) | `AcquisitionTasks.read` returns `selection.status = "unreadable"`; dispatch ends with `task_configuration_changed`; nothing raises | AC8, AC10 |
| R33 | C3.7 | The same tamper values in `ingestion_runs.checkpoint->'selection'` | Task read returns `selection.status = "unreadable"`; resume ends with `invalid_discovery_checkpoint`; nothing raises | AC8 |
| R34 | C3.7 | The same tamper values in `source_observations.coverage->'discovery'->'rank_inputs'` | `IngestedEvidence.rank_inputs` returns for each ID, with `"legacy_unrecorded"` for a non-object value; for each tamper value placed in one member (`published_at`, `recency_bucket`, `engagement`, `unknowns`), the object is returned with that member null and the other members kept [S11-GATE-P4]; nothing raises | AC8 |
| R35 | C3.7 | G16: the same tamper values in `scope->'capability'` | Task read returns `selection.status = "unreadable"`; dispatch ends with `task_configuration_changed`; no request | AC8, AC10 |
| R36 | C3.9 | G26 (b): operator manifest with adapter `brightdata-tiktok`, `tiktok-oembed` and `tiktok-web`; `save_proposal` | `unsupported_task_route` (unchanged) | AC11 |
| R37 | C3.9 | G26 (a): `fixture-json` proposal with `published_from`/`published_before`; the same proposal without them | `keyword_discovery_unavailable_supplied_reference_route` with nothing saved; the windowless proposal is saved with the installed serialization | AC11 |
| R38 | C3.9 | `SourceCapabilities.read('brightdata-tiktok-profile ')` (trailing space) and `read('monitoring_x')` | `EvidenceError('unknown_source_route')`; `readiness()` not called | AC3 |
| R39 | C4.1 | `docs/source-integrations.md` route table | One row per installed route with operations, namespace, `captured_at` semantics, task integration and `acquires_task_records` equal to the registry | AC13 |
| R40 | C4.1 | `docs/local-review.md` route table | Rows for `GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/{route_id}` with the AC5 rules | AC13 |
| R41 | C4.2 | Version labels and code lists in docs | `source-capabilities-v1` and `bounded-recency-engagement-v1` with these exact spellings; `docs/tasks.md` and `docs/source-integrations.md` list the three omission reasons, five selection statuses and five facets | AC13 |
| R42 | C4.3 | `docs/tasks.md:193` `priority='source_response_order'` | The sentence says that this is the order without a selection policy, and names `priority='selection_policy'` | AC13 |
| R43 | C4.4 | `git grep` of `source order`, `stay explicit target policy`, `not task-integrated` and `Future beyond installed fixture/source-order selection` under `docs/` and `src/**/AGENTS.md` | One update per hit (`docs/implementation-spec.md:42` names the installed bounded selection and the unknown trend baseline), or a stated reason to keep it | AC13 |
| R44 | C4.5 | Each documented command (the `curl` of both routes against a local server; the `[sources]` example in `docs/development.md` loaded by `smi-ingest --config <file> readiness`) | Run once as written; the documented output keys hold; `git status` clean | AC13 |
| R45 | C5.1 | New codes `unknown_source_route`, `invalid_selection_policy`, `capability_registry_mismatch`, `source_capability_changed`, `keyword_discovery_unavailable_supplied_reference_route` (as a refusal) and the three omission reasons | Each has its emitter and its consumer; `source_capability_changed` is in `lineage.TASK_FAILURE_CODES` and not in `RETRYABLE_WAIT_CODES` | AC3, AC6, AC10, AC11 |
| R46 | C5.2 | Checkpoint `omitted` entry with reason `future_reason` | Task read shows that entry with reason `unrecognized`; other entries unchanged | AC8 |
| R47 | C5.3 | `OfflineRoute.capability()` method value and registry entry | One source: the method value comes from one map in the registry module (`capabilities.TASK_METHODS`); the AC1 entry key set is unchanged; a test compares all three manifest adapters [S11-HG5] | AC12 |
| R48 | C5.5 | `readiness.SOURCE_CONTRACTS` adapters; `smi_monitoring.polling.route.ROUTE`, `MAX_RECORDS`, `MAX_BYTES` and `BOUNDS`; `tiktok_keyword.ROUTE`; `keyword_fixture.ROUTE`; `SupplementationPolicy.route`, `field` and `version`; `bright_data._MAX_*` | Each equals the registry entry value; a test fails when a copy changes | AC1 |
| R49 | C5.4 | All task failure and waiting codes the S11 paths emit | Round-trip through the task read unchanged | AC10 |
| R50 | C5.5 | G28: trusted test composition changes only the `label` of `offline-keyword-json`; pinned task | Entry digest unchanged; task dispatches normally; no `source_capability_changed` | AC10 |
| R51 | C6.1 | Existing callers of `OfflineRoute.capability()` | Rendered and returned values unchanged for `fixture-json`, `offline-keyword-json` and `brightdata-tiktok-keyword` | AC12 |
| R52 | C6.1 | Rows from `tests/fixtures/acquisition-v1.sql`, and a task, proposal and schedule saved by the base commit | Stored digests unchanged; approval and dispatch succeed; `selection.status = "not_applicable"` for the supplied-reference task [S11-R1-C6] | AC9 |
| R53 | C6.1 | G7: task admitted at the base commit (no pin, no policy) with run checkpoint `{"position": 2}`; `[offline.selection]` then configured; worker resumes | Continues in source order from selection position 3; no duplicate or skipped record; `selection.status = "legacy_unrecorded"` | AC9 |
| R54 | C6.1 | G5: `IngestedEvidence.rank_inputs` for an observation saved before S11 and one from a no-policy task | `"legacy_unrecorded"` for both | AC8 |
| R55 | C6.1 | G12: `submit_campaign_discovery` task and offline `submit_scheduled` task admitted after S11 with a policy | Each scope has `capability` and `selection_policy`; `execution_digest` covers them | AC9 |
| R56 | C6.1 | AC12 readiness output: the standard pilot document D, and D′ with `[sources] capability_registry = "source-capabilities-v1"` | `readiness(D)` equals the literal pre-S11 projection of D, digest included; `readiness(D′)` equals it except `configuration_digest`, which differs | AC12 |
| R57 | C6.2 | G23/G24: `GET /api/v1/source-capabilities` with `[offline].manifest` naming a missing file and no credentials | 200; offline routes show `configuration: configured`, `manifest_check: at_task_admission`; no manifest file opened, no network call, no database write; database statements equal those of one `GET /readiness` | AC3, AC4, AC5 |
| R58 | C6.2 | G24: provider-mode `brightdata_keyword` satisfied; then the cost allowance is exhausted; `GET /readiness` and the source read | Both show `blocked` with `cost_allowance_exhausted` on the next read; no stale value | AC4 |
| R59 | C6.3 | `source_capability_changed` refusal | Task row status, coverage and attempt history change only by the failure fields; no row in `ingestion_runs`, `cost_operations` or `source_observations` | AC10 |
| R60 | C8.1 | Standard fixture | Written in the shape `KeywordFixtureCollector` reads and run through the real worker; Bright Data, oEmbed and web receipts come from the real collectors with the installed simulated HTTP helpers (`tests/test_live_discovery.py` `http_boundary` style) | AC2, AC7 |
| R61 | C8.1 | G22: `offline-keyword-json` record with no `captured_at` | Receipt `captured_at` null is accepted under `source_record` | AC2 |
| R62 | C8.2 | Expected order of R2 | Literal list `[2, 1, 8, 3, 4, 7]` in the test, not computed by the registry or the collector | AC7 |
| R63 | C8.2 | Policy digest of `{"version": "pilot-selection-1", "method": "bounded-recency-engagement-v1", "recency_rule": "published_at_desc", "recency_bucket_days": 1, "engagement_rule": "route_primary_metric_desc", "trend_baseline": "none", "unknown_disposition": "after_known"}` | Literal hex digest in the test, computed once by `hashlib` over the canonical JSON written out | AC8 |
| R64 | C8.3 | AC2 per-route assertions | Each asserts that the mapper returned at least one field or entity, except `tiktok-oembed` (zero entities, `native_namespace: null`) | AC2 |
| R65 | C8.4 | Each literal expected value of R1–R64 | A near-miss control that changes the value fails the test | all |
| R66 | AC11 | oEmbed result for `https://www.tiktok.com/@brand/video/123`; web result with handle `brand` and video `123`; Bright Data keyword result with author `brand` and post `123`; offline-keyword result with the same IDs | Separate in the three AC11 reads: 3 `external_identities` content rows (oEmbed adds none), separate account subjects, and separate graph entities with no edge between them. The graph check covers only the routes whose policy retains data (the two keyword routes); S11 does not change web retention [S11-HG9] | AC11 |
| R67 | AC11 | Bright Data keyword result with `captured_at` null, a prior publication of the same post and a `DiscoveryPolicy` | Discovery history reason `capture_time_unknown`; task runs; rank input `published_at` known | AC11 |
| R68 | AC10 | Pinned task, not dispatched; trusted test composition changes the `fields` of `offline-keyword-json` | `source_capability_changed`; 0 collector calls; no fallback to `fixture-json` | AC10 |
| R69 | AC10 | Live task; `source_use_authorized` set to false after approval | `waiting`, reason `live_source_use_authorization_required`; 0 HTTP requests | AC10 |
| R70 | AC4 | A direct call of the facet function `source_facets` with provider-mode `brightdata_keyword`, a projection with all prerequisites and live discovery off (switch `false`) [S11-HG4] | `configuration: local_prerequisites_satisfied`, `permission: recorded`, `access: unknown`, `activation: not_activated` | AC4 |
| R71 | AC4 | Provider-mode `brightdata_keyword` with `source_use_authorized` false | `permission: denied`; `configuration: blocked` with `source_use_authorization_required` | AC4 |
| R72 | AC8 | G6: pinned-policy task read while `queued`, and while `waiting` on `provider_pending` before its first collect | `selection = {"status": "not_started", ..., "ranked_count": 0, "omissions": []}` | AC8 |
| R73 | AC8, AC9 | G6 with G13: prior task with policy P1 and fresh published captures; new task with the same P1, pin, query, manifest and limits | History `skip`; `retrieval_skipped: true`; `selection.status = "not_started"` | AC8, AC9 |
| R74 | AC9 | G13: as R73, but the new task has policy P2 (`recency_bucket_days = 7`), or the same policy and a different entry digest | New retrieval; reason `retrieval_or_processing_context_changed` | AC9 |
| R75 | AC9 | G13: history entry recorded before S11 (no policy keys), new task without policy and with the baseline pin | Same context; `unchanged_fresh_published` allowed | AC9 |
| R76 | AC9 | G8: task admitted with policy P1 (`recency_bucket_days = 1`); operator changes it to 7, or removes the table, before the worker runs | Run orders by P1; `execution_digest` passes; coverage `selection_policy.policy_digest` is the P1 digest | AC9 |
| R77 | AC9 | G9: offline schedule; tick on day 1 with P1; operator changes to P2; tick on day 2 | Day-1 task pins P1, day-2 task pins P2; no activation needed | AC9 |
| R78 | AC9, AC10 | G10 with G11: live schedule activated at the base commit; after S11 `[offline.selection]` is added; tick; worker dispatch | Tick admitted; task has the baseline pin and no `selection_policy`; worker authority rebuild without `capability`/`selection_policy` passes; source order | AC9, AC10 |
| R79 | AC9, AC10 | G11: live schedule activated after S11 with pin and P1; tick; worker dispatch | Authority includes `capability` and `selection_policy`; dispatch proceeds; order by P1 | AC9, AC10 |
| R80 | AC10 | G10: the R78 schedule after a material registry change of `brightdata-tiktok-keyword` | Tick refused `live_schedule_route_configuration_changed` | AC10 |
| R81 | AC10 | G14 with G15: live task with a dispatched snapshot (`waiting`, `provider_pending`); registry entry changed and `live_discovery_enabled` false | Capability not rechecked; `waiting`, reason `live_discovery_disabled`; no new POST | AC10 |
| R82 | AC10 | G15: live task not dispatched; entry digest changed and `live_discovery_enabled` false | Terminal `source_capability_changed`; not `waiting` | AC10 |
| R83 | AC10 | G14: offline task interrupted at checkpoint position 2; registry entry changed; resume | Run finishes under its pinned capability; no `source_capability_changed` | AC10 |
| R84 | AC10 | G16 with G14: dispatched task whose `scope.capability` is tampered with | `task_configuration_changed` at the digest check | AC10 |
| R85 | AC7 | G17: standard fixture, policy, `max_records = 100`; corpus file replaced after the second collect (`discovery_response_changed`) | Task fails `discovery_response_changed`; the 4 ranked candidates not collected are omitted `not_collected_run_failed`, in the run checkpoint itself and in the task read | AC7, AC8 |
| R86 | AC7 | G17: record at rank 2, or at rank 1 [S11-R1-C2], larger than the remaining `max_bytes` (`byte_limit_reached`) | The candidates not collected (ranks 2–6, or ranks 1–6) are omitted `not_collected_run_failed`, in the run checkpoint itself and in the task read | AC7, AC8 |
| R87 | AC7 | G18: live task with policy; one record with `create_time` outside the window | Observation and request/cost history kept; no `selection_rank`, no `rank_inputs`; omission `[1, "outside_query_scope"]`; `ranked_count = 0` | AC7, AC8 |
| R88 | AC7 | G19: live task with policy; progress returns `status: "failed"` and `"canceled"` | Task fails `provider_snapshot_failed` / `provider_snapshot_canceled`; no rank on the observation; `ranked_count = 0`, `omissions = []` | AC7, AC8 |
| R89 | AC7 | G21: record in subject scope with `video.published_at = "2026-10-30T12:00:00Z"` and no `caption` (unassessable), views 7 | `rank_inputs.published_at = "2026-10-30T12:00:00+00:00"`, `recency_bucket` 20756, `engagement` recorded, `unknowns = []`; status unassessable; ordered after all known candidates | AC7, AC8 |

| R90 | AC8 | HG1: one standard fixture, `max_records = 3`, run to its record limit; the same fixture with a run that fails after its second record | The limit run's checkpoint omits the not-collected ranks with `not_collected_run_limit`; the failed run's checkpoint omits them with `not_collected_run_failed`; the two reasons differ | AC8 |
| R91 | AC8 | HG2: stored pin with `registry_version` `"2026-10-01T00:00:00Z"`, `""` or `"source-capabilities-v2"`; `route` `"brightdata-tiktok-keyword"` on an offline task; `entry_digest` in uppercase hex, with 63 and with 65 hex digits, `""` and a date string | Task read `selection = {"status": "unreadable"}` for each; dispatch ends with `task_configuration_changed` | AC8, AC10 |
| R92 | AC8 | HG8: `IngestedEvidence.rank_inputs` for an offline keyword observation without and with `include_synthetic=True` | Without: `synthetic_evidence_excluded`; with: the recorded rank inputs | AC8 |
| R93 | AC8 | S11-R1-C6: a `fixture-json` task admitted now; a `fixture-json` task saved by the base commit (legacy schema), then migrated; a discovery task admitted before S11 | The two supplied-reference tasks read `selection = {"status": "not_applicable"}` while queued and after the run, and their scopes have no `capability` and no `selection_policy`; the discovery task reads `legacy_unrecorded` (R53) | AC8, AC9 |
| R94 | AC9, AC10 | S11-R1-C1: live schedule activated after S11 with no policy; `[offline.selection]` added; tick. Also a policy removed (R79) | Refused `live_schedule_route_configuration_changed`; no task and no request | AC9, AC10 |
| R95 | AC10 | S11-R1-C18: SQL update of the recorded `route_authority` to `5`, `true`, `1.5`; controls `"text"` and `[1]`; tick | One refused occurrence `live_schedule_route_configuration_changed` for each; no task; nothing raises | AC10 |
| R96 | AC7, AC8 | S11-R1-C2, C3 (class F): rank-1 record above `max_bytes`; first evidence save fails (`payload_storage_unconfigured`) on the offline and the live route; manifest changed after an interrupted run (`input_changed`, raised by the worker) | Each run checkpoint holds `selection` with the ranked candidates not collected omitted `not_collected_run_failed`; task read `recorded`; no extra request or record | AC7, AC8 |
| R97 | AC8 | S11-R1-C4: supplemented live task with a pinned policy and an approved profile target; the same with an out-of-window post (supplementation stopped) | The run checkpoint keeps a top-level `selection`; task read `recorded` with `ranked_count` 1 and no omission, or `ranked_count` 0 and `outside_query_scope` for position 1 | AC8 |
| R98 | AC7, AC8 | S11-R1-C5: publication time `0001-01-01T00:00:00+14:00` or `9999-12-31T23:59:59-14:00` (no UTC value) on the offline and the live route | Unknown input: `published_at` and `recency_bucket` null, `unknowns = ["published_at"]`, ordered among unknown-input candidates; the task ends as without a policy (`discovery_selection_unassessable`); no collector exception | AC7, AC8 |
| R99 | AC8 | S11-R1-C17: rank inputs written for `1969-06-01T00:00:00Z`, `0001-01-01T00:00:00Z` and year 9999, with engagement 0, `10**18 + 1` and `10**19` | The rank-inputs read returns the written object; an engagement value above `10**18` is an unknown input (`unknowns` lists `engagement`); the R34 tamper values stay null | AC8 |
- C1 not applicable: S11 adds no human-text matching; route IDs are ASCII codes.
- C3.1, C3.2 and C3.8: the `[sources]` and `[offline.selection]` tables are read by the installed `tomllib` configuration loader; depth, abbreviation and language reading stay with that loader and its tests.
- C7 not applicable: S11 launches no external program and adds no tool entry.

## Interfaces touched

- **Modules:**
  - `smi_ingestion.adapters.capabilities` (new): `RouteCapability`, `SourceCapabilities`, `entries()`, the baseline digests;
  - `smi_ingestion.adapters.keyword_fixture` and `tiktok_keyword`: ordering, coverage keys, checkpoint;
  - `smi_ingestion.support.reader.IngestedEvidence.rank_inputs` (new);
  - `smi_tasks.discovery.SelectionPolicy` (new) and `DiscoveryHistory` (retrieval context);
  - `smi_tasks.contracts.OfflineRoute`: `selection`, and `capability()` read from the registry;
  - `smi_tasks.store`: the scope pin on three admission paths and the proposal refusal;
  - `smi_tasks.schedules`: authority pin and legacy comparison;
  - `smi_tasks.worker`: dispatch recheck and authority rebuild;
  - `smi_tasks.lineage.TASK_FAILURE_CODES`;
  - `smi_review.configuration.settings` (`[sources]`, `[offline.selection]`) and `composition` (readiness callable);
  - `smi_review.workspace`: two routes.
- **`/api/v1`:** `GET /source-capabilities` and `GET /source-capabilities/{route_id}`. No new error code in `codes.py`.
- **Tables:** no DDL. New JSON keys in `acquisition_tasks.scope`, schedule route authority, `discovery_history` retrieval context, `ingestion_runs.checkpoint` and `source_observations.coverage`.
- **Code lists:** operations, task integration, readiness facet values, selection statuses, omission reasons, and the new codes of R45.
- **Docs:** the AC13 list.

## Out of scope

- The D1 screen and client code (S16).
- New API, oEmbed or web routes. Task integration of `tiktok-oembed`, `tiktok-web` and `brightdata-tiktok`.
- Live provider calls, live acceptance and access verification (S05, S31). A `verified` access value.
- A trend baseline or any trending claim. A selection that requests more records than the installed bounds. An `exclude` disposition.
- Changes to the scheduled day allowance or the registered keyword count.
- Progressive acquisition plans (S27) and new supplemental capabilities (S28).

## Risk flags

- **Migration/DDL:** none. JSON keys only. Legacy discovery rows read as `legacy_unrecorded`, and supplied-reference rows read as `not_applicable`.
- **Known issue (S11-HG3):** the older evidence read is unchanged in S11. A huge number in stored coverage that makes the task read raise is left for a later ticket. The same applies to `discovery_history.retrieval_context` (`DiscoveryHistory.read`): a stored number of more than 4,300 digits there makes the task read raise. [S11-R1-C11]
- **Known issue (S11-R1-C12, pre-existing):** `task_configuration_changed` is not in `lineage.TASK_FAILURE_CODES`, so the lineage read shows `unclassified_failure` for it. The failure-code registry is unchanged in S11; a later ticket adds the code.
- **Auth/secrets/credentials/live-provider:** the readiness read projects authorization flags. No credential or enablement change.
- **Public /api/v1 change:** yes, two new GET routes.
- **Operator configuration:** the optional key `[sources].capability_registry` changes nothing for an existing pilot TOML; a file that sets it to another version fails at load.
- **tools/check.py/CI/agent config/protected file:** protected instruction files and one existing-test edit, listed below. The owner approves them at sign-off. [S11-Q9]
- **Expected product diff size:** about 1,200–1,800 changed lines.

### Protected-change list (exact paths)

- `src/smi_ingestion/adapters/AGENTS.md`
- `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`
- `src/smi_ingestion/AGENTS.md`
- `src/smi_tasks/AGENTS.md`
- `src/smi_tasks/discovery/AGENTS.md`
- `src/smi_tasks/schedules/AGENTS.md`
- `src/smi_review/api/AGENTS.md`
- `src/smi_review/configuration/AGENTS.md`

The sibling `CLAUDE.md` symlinks are not changed.

### Existing-test edit list

- `tests/test_runtime_health.py`, `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`: the literal `task_codes` set gains `'source_capability_changed'` (AC10, R45).

No other existing test, helper or fixture is changed.
