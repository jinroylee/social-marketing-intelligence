# S11 contract

Lane: full — public /api/v1 read, protected AGENTS.md files, task scope pinning.

Status: plan, before the plan gate. Clauses marked [S11-Qn] depend on the product-owner question with that number. Source spec: `implementation-roadmap/specs/11-source-capabilities.md`, cited below as "S11 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract` ("AT §Shared contract"). S02 readiness: `src/smi_review/configuration/readiness.py` (`readiness(config)`).

## Objective

Operators and planners can distinguish a route's installed capability, actual access/use permission and field/time coverage before work is admitted. S11 adds a typed versioned capability registry and public readiness read, describes the installed fixture, Bright Data keyword/profile, official recent-X and other existing adapters truthfully, and adds bounded broad-discovery prioritization using available recency/engagement/trend evidence. It does not invent missing API/oEmbed/web routes. It describes the oEmbed and tiktok-web adapters as existing for supplied references but not task-integrated. The D1 screen is S16. (S11 §User outcome; §Scope and non-goals.)

## Definitions used by this contract

- **Registry**: the new module `smi_ingestion.adapters.capabilities`. It holds one frozen `RouteCapability` entry for each installed route and the registry version `source-capabilities-v1`. [S11-Q5]
- **Installed routes**: exactly these 11 route IDs, in this order: `fixture-json`, `fixture-html`, `snapshot-json`, `offline-keyword-json`, `brightdata-tiktok-keyword`, `brightdata-tiktok`, `brightdata-tiktok-profile`, `tiktok-oembed`, `tiktok-web`, `x-recent-search`, `monitoring-x`. [S11-Q6]
- **Entry digest**: the lowercase SHA-256 of `json.dumps(material, sort_keys=True, separators=(',', ':'))`, where `material` is the entry's `route_id`, `operations`, `platform`, `native_namespace`, `fields`, `unavailable_fields`, `metrics`, `time_semantics`, `limits`, `policy_basis`, `task_integration` and `supplement` values. Display labels are not material. [S11-Q3]
- **Capability pin**: the scope key `capability` = `{"registry_version": "source-capabilities-v1", "route": <route_id>, "entry_digest": <entry digest>}`.
- **Baseline digest**: the entry digest of each route at `source-capabilities-v1`. It is a literal constant in the registry module and is the comparison value for a task or schedule authority that has no capability pin (legacy). [S11-Q3]
- **Selection policy**: the new frozen `SelectionPolicy` in `smi_tasks.discovery`, with the keys `version` (operator label, 1–100 characters), `method` (`bounded-recency-engagement-v1`), `recency_rule` (`published_at_desc`), `recency_bucket_seconds` (integer 1–31,622,400), `engagement_rule` (`route_primary_metric_desc`), `trend_baseline` (`none`) and `unknown_disposition` (`after_known` or `exclude`). Every key is required. There is no default value. [S11-Q2]
- **Primary engagement metric**: the registry entry's `metrics[0]` for a discovery route: `synthetic.views.v1` for `offline-keyword-json` and `brightdata.tiktok.play_count.v1` for `brightdata-tiktok-keyword`. [S11-Q2]
- **Sample**: the records of the one pinned source response that the collector reads for a task (at most 100 records for `offline-keyword-json`; the one requested record for `brightdata-tiktok-keyword`).
- **Candidate**: a sample record with selection status `matched` or `unassessable` under the installed scope match.
- **Omission reason** (closed set): `outside_query_scope`, `selection_input_unknown`, `not_collected_run_limit`.
- **Readiness facets**: the five keys `installed`, `configuration`, `permission`, `access` and `activation` of one route's readiness object (AC4). [S11-Q1]
- **Standard fixture**: a synthetic `offline-keyword-json` corpus of 8 records, written in the shape the installed `KeywordFixtureCollector` reads, with query `serum`, subject `brand-a` and window `2026-10-01T00:00:00Z` to `2026-11-01T00:00:00Z`:
  - R1 matched, published `2026-10-30T10:00:00Z`, views 50;
  - R2 matched, published `2026-10-30T09:00:00Z`, views 900;
  - R3 matched, published `2026-10-10T00:00:00Z`, views 5000;
  - R4 matched, published `2026-10-30T11:00:00Z`, no `metrics`;
  - R5 outside the window (published `2026-09-01T00:00:00Z`);
  - R6 without the query term in the caption;
  - R7 with no `published_at` (unassessable);
  - R8 matched, published `2026-10-29T00:00:00Z`, views 10.
  - The selection policy is `recency_bucket_seconds = 86400`, `unknown_disposition = "after_known"`, `version = "pilot-selection-1"`, and the route limits are `max_records = 3`.

## Acceptance criteria

1. **AC1 — Registry entries.** `capabilities.entries()` returns the 11 installed routes in the Definitions order. Each entry has exactly these keys:
   - `route_id`; `registry_version` (`source-capabilities-v1`); `label`;
   - `operations`: a non-empty list from the closed set `keyword_discovery`, `reference_lookup`, `profile_lookup`, `profile_field_supplement`, `snapshot_import`, `recent_search`, `capture_promotion`;
   - `platform` (`tiktok` or `x`); `native_namespace` (the exact namespace string the route's mapper writes, or `null` when the mapper writes no entity, or `as_recorded` for `snapshot-json`);
   - `fields` and `unavailable_fields` (sorted lists of field names); `metrics` (list of metric keys, primary first);
   - `time_semantics`: `{"published_at": "returned" | "not_returned", "captured_at": "source_record" | "retrieval_clock" | "unknown", "measured_at": "captured_at" | "source_as_of_or_captured_at" | "unknown" | "not_applicable"}`;
   - `limits`: the fixed installed bounds of the route (integers);
   - `policy_basis`: `manifest` or the fixed installed policy context ID;
   - `task_integration`: one of `task_discovery`, `task_supplied_reference`, `task_supplementation`, `monitoring`, `not_task_integrated`;
   - `supplement`: `null`, or for `brightdata-tiktok-profile` exactly `{"field": "nickname", "subject": "account", "billing": "shared_cost_scope_with:brightdata-tiktok-keyword", "parent_scope": "original_run_remaining", "policy_version": "missing-nickname-v1"}`;
   - `entry_digest`.
   - Required values: `offline-keyword-json` and `brightdata-tiktok-keyword` are the only entries with `keyword_discovery`; `tiktok-oembed` and `tiktok-web` have `operations: ["reference_lookup"]` and `task_integration: "not_task_integrated"`; `tiktok-oembed` has `native_namespace: null` and `fields: []`; `brightdata-tiktok-keyword` has `time_semantics.captured_at: "unknown"`; `brightdata-tiktok` has `operations: ["profile_lookup"]`; `x-recent-search` has `platform: "x"` and `task_integration: "monitoring"`. (S11 §Scope; §Owners; §Invariants.)
2. **AC2 — Entries agree with actual collector receipts (S11-A01).** For each installed route that a collector can run with simulated I/O (`fixture-json`, `fixture-html`, `offline-keyword-json`, `brightdata-tiktok-keyword`, `brightdata-tiktok`, `brightdata-tiktok-profile`, `tiktok-oembed`, `tiktok-web`, `x-recent-search`), one real collector and mapper run with simulated HTTP or files produces a receipt, and:
   - every field name the mapper returns is in the entry's `fields`; every metric key is in `metrics`; every name in the receipt's `unavailable_fields` is in the entry's `unavailable_fields`;
   - every entity namespace written equals `native_namespace` (no entity when it is `null`);
   - the receipt's `captured_at` is `null` exactly when `time_semantics.captured_at` is `unknown`, and equals the simulated clock exactly when it is `retrieval_clock`;
   - the HTTP request count and record count are at most the entry's `limits`.
   - `snapshot-json` and `monitoring-x` are compared with their installed import and promotion paths. (S11-A01.)
3. **AC3 — `SourceCapabilities.read(route, actor)`.** The new `smi_ingestion.adapters.capabilities.SourceCapabilities(readiness)` takes a mapping from route ID to readiness facets, supplied by trusted composition.
   - `read(route, actor)` first applies `actor.require_workspace(workspace_id)` (`workspace_access_denied`), then returns the AC1 entry plus `readiness` (AC4).
   - A route ID outside the installed set raises `EvidenceError('unknown_source_route')`.
   - `read_all(actor)` returns the reads of all installed routes in Definitions order.
   - Neither read opens a file, a network connection or a database connection. (S11 §Owners.)
4. **AC4 — Readiness facets.** Each route's `readiness` is an object with exactly these keys, each from its own closed set: [S11-Q1]
   - `installed`: `true` for every installed route.
   - `configuration`: `not_configurable` (the route has no pilot configuration entry), `not_configured`, `disabled`, `blocked` or `local_prerequisites_satisfied`; plus `missing_prerequisites`, the sorted S02 code list (empty unless `blocked`). For `x-recent-search`, `brightdata-tiktok-keyword` and `brightdata-tiktok-profile` the value is the S02 `readiness(config)` state of `x_recent`, `brightdata_keyword` and `brightdata_profile`. For `offline-keyword-json` and `fixture-json` it is `local_prerequisites_satisfied` when `[offline].manifest` names a manifest of that adapter, otherwise `not_configured`.
   - `permission`: `denied` when the route is in provider mode and `operation_authorized` or `source_use_authorized` is false; `recorded` when both are true; `not_applicable` for simulated or offline mode; `unrecorded` for routes with `configuration: not_configurable`.
   - `access`: `unknown` for every provider-mode route; `not_applicable` for simulated or offline routes. No build-time value is `verified`.
   - `activation`: `activated` when the trusted runtime gate of the route is on (`live_discovery_enabled` for `brightdata-tiktok-keyword`; the profile supplementation authorization for `brightdata-tiktok-profile`; the enabled provider-mode `x_recent` route for `x-recent-search`); `not_activated` when it is off; `not_applicable` for offline, simulated and not-configurable routes.
   - The facets are independent: one route can be `configuration: local_prerequisites_satisfied`, `permission: recorded`, `access: unknown` and `activation: not_activated` at once. (S11 §UI reads.)
5. **AC5 — Public readiness read.** `GET /api/v1/sources` and `GET /api/v1/sources/{route_id}` (new `ReviewWorkspace` routes). [S11-Q7]
   - Neither accepts query keys. Any query key gives 400 `invalid_request` with retry kind `new-human-request`.
   - `route_id` must match `[a-z0-9-]{1,64}` and be an installed route; a non-matching value gives 400 `invalid_request`; a well-formed unknown ID gives 404 `not_found` with retry kind `same-read`.
   - The envelope has `kind: "read"`, `content_state: "source_free"`, `frontier: null`, `display_valid_until: null` and `allowed_actions: []`.
   - `data` for the list is `{"registry_version": "source-capabilities-v1", "configuration_digest": <S02 digest>, "routes": [<AC3 read>, ...]}`; for one route it is the AC3 read.
   - The response contains no credential value, no environment variable name, no provider dataset ID, snapshot ID or endpoint path, no manifest path, no cost scope ID, no keyword count and no day allowance value. (S11 §UI reads; §Owners; AT §Shared contract.)
6. **AC6 — Selection policy configuration.** The pilot TOML table `[offline.selection]` holds the selection policy keys. [S11-Q2]
   - All keys are required; a missing key, an unknown key, a wrong type, a value outside its closed set or range, or `recency_bucket_seconds` above 31,622,400 gives the installed configuration error with the field name `offline.selection` and code `invalid_selection_policy`, before any owner is constructed.
   - Without the table, `OfflineRoute.selection` is `None` and discovery keeps `priority: "source_response_order"` (AC9).
   - The effective policy is part of the S02 configuration digest when present.
7. **AC7 — Bounded deterministic ordering (S11-A02).** With a selection policy, the discovery collector orders the candidates of the sample before it emits the first record:
   - The sort key is: recency known before unknown; `floor(published_at_epoch / recency_bucket_seconds)` descending; primary engagement metric known before unknown; its value descending; source position ascending.
   - Trend input is `unknown_no_supported_baseline` for every candidate. No candidate is marked as trending.
   - `unassessable` candidates have unknown recency. With `after_known` they follow all known candidates in source order. With `exclude` they are omitted with `selection_input_unknown`.
   - Non-matching records are omitted with `outside_query_scope`. Candidates that the run limit stops are omitted with `not_collected_run_limit` when the run ends.
   - The collector emits the ordered candidates one per call, as installed. The run limits, the request count and the `num_of_posts: 1` / `limit_per_input: 1` request of the live route are unchanged. The policy never adds a record that the installed scope match rejects.
   - The same corpus, scope and policy give the same order on every run and after a restart. (S11 §Owners; §Invariants.)
8. **AC8 — Saved and reopened selection basis.**
   - Each emitted observation's `coverage.discovery` holds `priority: "selection_policy"`, `selection_policy: {"version", "method"}`, `selection_rank` (1-based) and `rank_inputs: {"published_at": <ISO UTC> | null, "recency_bucket": int | null, "engagement": {"metric": <key>, "value": int} | null, "trend": "unknown_no_supported_baseline", "unknowns": [<sorted names of the unknown inputs>]}`.
   - The run checkpoint holds `selection: {"policy_digest": <sha256 of the policy>, "ranked": [<source positions>], "omitted": [[<source position>, <omission reason>], ...]}`. It holds no caption, handle, URL or metric value.
   - `AcquisitionTasks.read(task_id, actor)` returns `selection`: `{"status": "recorded", "policy": <full policy>, "capability": <capability pin>, "ranked_count": int, "omissions": [{"source_position": int, "reason": <code>}, ...]}`, or `{"status": "source_response_order"}` for a task admitted without a policy, or `{"status": "legacy_unrecorded"}` for a task with no capability pin, or `{"status": "unreadable"}` when a stored selection or pin value cannot be read.
   - Rank inputs of admitted candidates are read only through the governed ingestion observation read; a currently unavailable observation shows no rank input values. Omitted records expose only source position and reason. [S11-Q4] (S11 §Owners; S11-A02.)
9. **AC9 — Scope pinning and legacy digests.**
   - A discovery task (route `offline-keyword-json` or `brightdata-tiktok-keyword`) admitted after S11 has the capability pin in `scope.capability`, and `scope.selection_policy` when a policy is configured. The execution digest and the proposal scope digest cover both keys.
   - A `fixture-json` supplied-reference task's scope is byte-identical to the installed serialization.
   - A proposal, approval, task or schedule authority saved before S11 keeps its stored digest and passes the installed digest checks unchanged.
   - A live schedule's recorded route authority includes the capability pin and the selection policy when it is activated after S11. (S11 §Data migration.) [S11-Q3]
10. **AC10 — Dispatch recheck without fallback (S11-A03).** Before any collector call, the worker compares the task's capability pin (or the baseline digest for a task without a pin) with the current registry entry of the scope route.
    - A different entry digest, a missing route, a registry version other than the pinned one, or a route without `keyword_discovery` for a discovery task ends the task with failure code `source_capability_changed` (phase `collection`) and no request, no cost operation, no ingestion run and no observation.
    - Removed access or permission keeps the installed live gates: `live_discovery_disabled`, `live_operation_authorization_required`, `live_source_use_authorization_required`, `live_discovery_credentials_required` and `source_policy_disallows_discovery` leave the task `waiting` with that reason and send no HTTP request.
    - A scheduled live tick whose recorded authority differs from the current authority (including the capability pin) is refused with the installed `live_schedule_route_configuration_changed`.
    - No refusal starts a task on another route. The current policy and monetary gates still recheck at dispatch. (S11 §Failure and recovery; §Invariants.)
11. **AC11 — Reference, profile, unknown-capture and namespace results (S11-A04).**
    - A proposal or schedule with a route whose entry lacks `keyword_discovery` (`fixture-json`, `brightdata-tiktok`, `tiktok-oembed`, `tiktok-web`) is refused with `keyword_discovery_unavailable_supplied_reference_route` before saving.
    - A minimal URL-only oEmbed result creates no entity, field or account. A profile-only Bright Data result creates entities only in `tiktok:public`.
    - An unknown-capture result (`captured_at` null) has `rank_inputs` with known `published_at` but establishes no freshness: discovery history decides `capture_time_unknown`, never `unchanged_fresh_published`.
    - Two results with the same handle and the same native number in different namespaces (`brightdata:tiktok-posts`, `tiktok:public`, `web:public`, `offline-keyword:public`) stay separate external identities; no read reports them as one creator. (S11 §Invariants; S11-A04.)
12. **AC12 — Existing consumers through the registry.**
    - `OfflineRoute.capability()` returns the same four keys and the same values for each manifest adapter as before S11, computed from the registry entry.
    - `proposal_views`, `task_views` and `smi_tasks.assistant` read route capability only through `OfflineRoute.capability()` or `SourceCapabilities.read`. No consumer imports an adapter module for capability facts.
    - S02 `readiness(config)`, `GET /readiness` and `smi-ingest readiness` output are unchanged. (S11 §UI reads: "The agent planner consumes this contract, never adapter internals.")
13. **AC13 — Documentation.** These documents state the installed behaviour of AC1–AC12 in the same change: `docs/source-integrations.md` (route table with operations, namespaces, time semantics and task integration; the oEmbed and tiktok-web rows say "existing for supplied references, not task-integrated"), `docs/tasks.md` (selection policy, omissions, capability pin, `source_capability_changed`), `docs/architecture.md`, `docs/data-model.md` (new JSON keys in `acquisition_tasks.scope`, `ingestion_runs.checkpoint` and `source_observations.coverage`), `docs/local-review.md` (the two routes), `docs/implementation-spec.md:42`, and the instruction files `src/smi_ingestion/adapters/AGENTS.md`, `src/smi_tasks/AGENTS.md`, `src/smi_tasks/discovery/AGENTS.md` and `src/smi_review/api/AGENTS.md`. (S11 §Data migration.)

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| R1 | C2.1 | Standard fixture with policy; query `serum`, subject `brand-a` | Admitted records ⊆ {R1, R2, R3, R4, R8}; R5, R6 omitted `outside_query_scope` | AC7 |
| R2 | C2.2 | Standard fixture, policy, `max_records = 3` | Order R2, R1, R4, R8, R3, R7 is computed first, then the cap: 3 admitted (R2, R1, R4); R8, R3, R7 omitted `not_collected_run_limit` | AC7, AC8 |
| R3 | C2.3 | Standard fixture run without policy and with policy, `max_records = 100` | Admitted set with policy ⊆ admitted set without policy; both have 6 records (5 matched + R7 quarantined) | AC7 |
| R4 | C2.3 | Same as R3 with `unknown_disposition = "exclude"` | 5 admitted; R7 omitted `selection_input_unknown`; set ⊆ the `after_known` set | AC7 |
| R5 | C2.4 | Corpus with 101 records | `invalid_discovery_response` (unchanged) | AC7 |
| R6 | C2.4 | `recency_bucket_seconds = 31622401` | Configuration error `offline.selection` / `invalid_selection_policy` | AC6 |
| R7 | C2.5 | `[offline.selection]` with only `version` and `method` | Configuration error `invalid_selection_policy`; no default filled in | AC6 |
| R8 | C2.5 | No `[offline.selection]` table | `priority: "source_response_order"`; coverage and scope byte-identical to the installed output | AC6, AC9 |
| R9 | C2.6 | Policy `trend_baseline = "none"`; any sample | Every `rank_inputs.trend` is `unknown_no_supported_baseline`; no key `trending` in any read | AC7, AC8 |
| R10 | C2.7 | Live keyword task, policy set, `max_records` 1, 10 and 100 | Each POST body has `num_of_posts: 1` and `limit_per_input: 1`; request count unchanged per limit | AC7 |
| R11 | C2.8 | Corpus with exactly 100 records, 60 matched, `max_records = 3`, the best-ranked record at source position 100 | Source position 100 is rank 1 and is admitted first | AC7 |
| R12 | C2.8 | Recovery after the run stops at the record limit with 57 candidates not collected | Task read `omissions` lists 57 entries `not_collected_run_limit` | AC8 |
| R13 | C2 | Two candidates in one day bucket with views 50 and 900 | 900 ranks before 50 | AC7 |
| R14 | C2 | Same bucket, same views, source positions 2 and 7 | Position 2 ranks first; 10 restarts give the same order | AC7 |
| R15 | C3.4 | `GET /api/v1/sources/..%2Fcampaigns` and `/api/v1/sources/a/b` | 400 `invalid_request` | AC5 |
| R16 | C3.4 | `GET /api/v1/sources/Brightdata-Tiktok-Keyword` | 400 `invalid_request` (no case alias) | AC5 |
| R17 | C3.4 | `GET /api/v1/sources/brightdata%E2%80%90tiktok-keyword` (U+2010 hyphen) and full-width `ｆｉｘｔｕｒｅ-json` | 400 `invalid_request` | AC5 |
| R18 | C3.6 | `route_id` of 65 characters and of 10,000 characters | 400 `invalid_request` | AC5 |
| R19 | C3.5 | `GET /api/v1/sources?x=1`, `?`, `?route=fixture-json` | 400 `invalid_request`, retry kind `new-human-request` | AC5 |
| R20 | C3.5 | `GET /api/v1/sources/x-recent-searc` (well-formed, not installed) | 404 `not_found`, retry kind `same-read` | AC5 |
| R21 | C3.3 | `recency_bucket_seconds` of 4,301 digits; `true`; `86400.0`; `-1`; `0` | Configuration error `invalid_selection_policy` for each | AC6 |
| R22 | C3.5 | `unknown_disposition = "AFTER_KNOWN"`; `method = "bounded-recency-engagement-v2"`; extra key `weight` | Configuration error `invalid_selection_policy` | AC6 |
| R23 | C3.5 | Fixture record with `metrics.views` = `true`, `-5`, `"900"` and `1e3` | That candidate's engagement is `null` with `engagement` in `unknowns`; no exception; mapper result unchanged | AC7, AC8 |
| R24 | C3.3 | Fixture record with `views` of 5,000 digits | `invalid_discovery_response` (unchanged JSON decode limit) | AC7 |
| R25 | C3.7 | SQL tamper of `acquisition_tasks.scope->'selection_policy'` on PostgreSQL with each catalog value (5000-digit integers both signs, 4300-digit control, `10**400`, `-10**400`, `1e400`, depth 10,000, depth-5,000 control, both out-of-range UTC strings, boolean, string) | `AcquisitionTasks.read` returns; `selection` is `{"status": "unreadable"}`; dispatch ends with `task_configuration_changed`; nothing raises | AC8, AC10 |
| R26 | C3.7 | The same tamper values in `ingestion_runs.checkpoint->'selection'` and in `source_observations.coverage->'discovery'->'rank_inputs'` | Task read returns with `selection.status = "unreadable"`; observation read returns with rank inputs null; resume ends with `invalid_discovery_checkpoint`; nothing raises | AC8 |
| R27 | C3.7 | The same tamper values in `scope->'capability'` | Read returns `selection.status = "unreadable"`; dispatch ends with `source_capability_changed`; no request | AC10 |
| R28 | C3.9 | Proposal with route `brightdata-tiktok` (near miss of `brightdata-tiktok-keyword`) and `fixture-json` (near miss of `offline-keyword-json`) | Refused `keyword_discovery_unavailable_supplied_reference_route` | AC11 |
| R29 | C3.9 | `SourceCapabilities.read('brightdata-tiktok-profile ')` (trailing space) and `'monitoring_x'` | `EvidenceError('unknown_source_route')` | AC3 |
| R30 | C4.1 | `docs/source-integrations.md` route table | One row per installed route with operations, namespace, `captured_at` semantics and task integration equal to the registry | AC13 |
| R31 | C4.1 | `docs/local-review.md` route table | Rows for `GET /api/v1/sources` and `GET /api/v1/sources/{route_id}` with the AC5 rules | AC13 |
| R32 | C4.2 | Version labels in docs | `source-capabilities-v1` and `bounded-recency-engagement-v1` appear with these exact spellings; the omission reasons and the five facets are listed in `docs/tasks.md` and `docs/source-integrations.md` | AC13 |
| R33 | C4.3 | `docs/tasks.md:193` `priority='source_response_order'` | The sentence states that this is the order without a selection policy, and names `priority='selection_policy'` for the policy | AC13 |
| R34 | C4.4 | `git grep` of `source order`, `stay explicit target policy`, `not task-integrated` and `Future beyond installed fixture/source-order selection` under `docs/` and `src/**/AGENTS.md` | One update per hit (`docs/implementation-spec.md:42` names the installed bounded selection and the unknown trend baseline), or a stated reason to keep it | AC13 |
| R35 | C4.5 | Each command added to the docs (`curl` of the two routes against a local server) | Run once as written; the documented output keys hold; `git status` clean | AC13 |
| R36 | C5.1 | New codes `unknown_source_route`, `invalid_selection_policy`, `source_capability_changed` and the three omission reasons | Each has its emitter and its consumer; `source_capability_changed` is in `lineage.TASK_FAILURE_CODES` and not in `RETRYABLE_WAIT_CODES` | AC3, AC6, AC10 |
| R37 | C5.2 | Checkpoint `omitted` entry with reason `future_reason` | Task read shows that entry with reason `unrecognized`; other entries unchanged | AC8 |
| R38 | C5.3 | `OfflineRoute.capability()` method values and registry `operations` | One source: the method value comes from the registry entry; a test compares all three manifest adapters | AC12 |
| R39 | C5.5 | `readiness.SOURCE_CONTRACTS` adapters, `smi_monitoring.polling.route.ROUTE` and `BOUNDS`, `tiktok_keyword.ROUTE`, `SupplementationPolicy.route` / `field` / `version` | Each equals the registry entry value; a changed copy fails a test | AC1 |
| R40 | C5.4 | All task failure and waiting codes the S11 paths emit | Round-trip through the task read unchanged | AC10 |
| R41 | C6.1 | Existing callers of `OfflineRoute.capability()` (`proposal_views.py`, `task_views.py`, `assistant/__init__.py`) | Rendered and returned values unchanged for `fixture-json`, `offline-keyword-json` and `brightdata-tiktok-keyword` | AC12 |
| R42 | C6.1 | Rows from `tests/fixtures/acquisition-v1.sql` and a task, proposal and schedule saved by the base commit | Stored digests unchanged; approval and dispatch succeed; `selection.status = "legacy_unrecorded"` | AC9 |
| R43 | C6.1 | S02 `readiness(config)`, `GET /readiness`, `smi-ingest readiness` with the standard pilot configuration | Byte-identical output before and after S11 | AC12 |
| R44 | C6.2 | `GET /api/v1/sources` with a missing manifest file and no credentials in the environment | 200; no file opened, no database write, no network call (asserted by patched `open`, `OpenerDirector.open` and a statement counter) | AC3, AC5 |
| R45 | C6.3 | `source_capability_changed` refusal | Task row status, coverage and attempt history change only by the failure fields; no `ingestion_runs`, `cost_operations` or `source_observations` row is added | AC10 |
| R46 | C8.1 | Standard fixture | Written in the shape `KeywordFixtureCollector` reads and run through the real worker; Bright Data, oEmbed and web receipts come from the real collectors with the installed simulated HTTP helpers (`tests/test_live_discovery.py` `http_boundary` style) | AC2, AC7 |
| R47 | C8.2 | Expected order of R2 | Literal list `[2, 1, 4, 8, 3, 7]` written in the test, not computed by the registry or the collector | AC7 |
| R48 | C8.3 | AC2 per-route field assertions | Each asserts the mapper returned at least one field or entity, except `tiktok-oembed`, which asserts zero entities and `native_namespace: null` | AC2 |
| R49 | C8.4 | Each literal expected value of R1–R48 | A near-miss control that changes the value fails the test | all |
| R50 | AC11 | oEmbed result for `https://www.tiktok.com/@brand/video/123`; web result with handle `brand` and video `123`; Bright Data keyword result with author `brand` and post `123` | Three distinct `external_identities` rows; no merged account in any read | AC11 |
| R51 | AC11 | Bright Data keyword result with `captured_at` null, a prior publication of the same post and a `DiscoveryPolicy` | Discovery history reason `capture_time_unknown`; task runs; rank input `published_at` known | AC11 |
| R52 | AC10 | Pinned task; registry entry of `offline-keyword-json` changed in `fields` by trusted test composition | `source_capability_changed`; 0 collector calls; no fallback to `fixture-json` | AC10 |
| R53 | AC10 | Live task; `source_use_authorized` set to false after approval | `waiting`, reason `live_source_use_authorization_required`; 0 HTTP requests | AC10 |
| R54 | AC4 | Provider-mode `brightdata_keyword` with all prerequisites, `live_discovery_enabled` false | `configuration: local_prerequisites_satisfied`, `permission: recorded`, `access: unknown`, `activation: not_activated` | AC4 |
| R55 | AC4 | Provider-mode `brightdata_keyword` with `source_use_authorized` false | `permission: denied`, `configuration: blocked` with `source_use_authorization_required` | AC4 |

- C1 not applicable: S11 adds no human-text matching; route IDs are ASCII codes.
- C3.1, C3.2 and C3.8: the selection table is read by the installed `tomllib` configuration loader; depth, abbreviation and language reading stay with that loader and its tests.
- C7 not applicable: S11 launches no external program and adds no tool entry.

## Interfaces touched

- Modules: new `smi_ingestion.adapters.capabilities` (`RouteCapability`, `SourceCapabilities`, `entries()`, baseline digests); `smi_ingestion.adapters.keyword_fixture` and `tiktok_keyword` (ordering, coverage keys, checkpoint); new `smi_tasks.discovery.SelectionPolicy`; `smi_tasks.contracts.OfflineRoute` (`selection`, `capability()` from the registry); `smi_tasks.store` (scope pin); `smi_tasks.worker` (dispatch recheck); `smi_tasks.lineage.TASK_FAILURE_CODES`; `smi_review.configuration.settings` (`[offline.selection]`) and `composition` (readiness facets into `SourceCapabilities`); `smi_review.workspace` (two routes).
- `/api/v1`: `GET /sources`, `GET /sources/{route_id}`. No new error code in `codes.py`.
- Tables: no DDL. New JSON keys in `acquisition_tasks.scope`, `ingestion_runs.checkpoint`, `source_observations.coverage`.
- Code lists: operations, task integration, readiness facet values, omission reasons, `source_capability_changed`, `unknown_source_route`, `invalid_selection_policy`.
- Docs: AC13 list.

## Out of scope

- The D1 screen and client code (S16).
- New API, oEmbed or web routes; task integration of `tiktok-oembed`, `tiktok-web` and `brightdata-tiktok`.
- Live provider calls, live acceptance and access verification (S05, S31); a `verified` access value.
- A trend baseline or any trending claim; a selection that requests more records than the installed bounds.
- Changes to the scheduled day allowance or the registered keyword count.
- Progressive acquisition plans (S27) and new supplemental capabilities (S28).

## Risk flags

- Migration/DDL: none (JSON keys only; legacy rows read as `legacy_unrecorded`).
- Auth/secrets/credentials/live-provider: the readiness read projects authorization flags; no credential or enablement change.
- Public /api/v1 change: yes, two new GET routes.
- tools/check.py/CI/agent config/protected file: protected AGENTS.md/CLAUDE.md files (AC13); possible TEST_CHANGE if an existing test asserts an exact discovery scope dict. [S11-Q9]
- Expected product diff size: about 900–1,400 changed lines.
