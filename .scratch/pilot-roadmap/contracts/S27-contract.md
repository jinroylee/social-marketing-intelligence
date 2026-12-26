# S27 contract

Lane: full (ticket size L, migration, public /api/v1 change, protected AGENTS.md files).

Status: plan. The rules below hold the recommended option of each open question S27-Q0 to S27-Q16 of `implementor/S27-plan-notes.md`. No question has a decision at this time.

base: set by the coordinator at implement time. S19 to S24, S26 and S30 are installed at that base. "Installed" below means the state at that base.

Source spec: `implementation-roadmap/specs/27-progressive-acquisition.md`, cited as "S27 §<section>" (§Outcome is "User outcome", §Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S27-A01 to S27-A05). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`. D6: the known issues S11-R2-C1 and S11-R2-C3 of `reviews/S11-known-issues.md`.

## Objective

A task plans finite broad-plus-detail steps over declared route capability, reuses eligible evidence and stops with a visible reason. S27 generalizes the installed one-nickname fill into an acquisition plan with steps, over the installed keyword and nickname routes. S27 also reconciles the task-built knowledge runs (`dataset_id` NULL) after a withdrawal or an expiry. (S27 §Outcome, §Scope)

## Definitions used by this contract

- **Plan owner**: new class `AcquisitionPlan` in new package `src/smi_tasks/plans/` (`__init__.py`, `codes.py`, `store.py`, `schema.sql`, `AGENTS.md` with the sibling `CLAUDE.md` symlink). The class `ProfileSupplementation` goes away. `src/smi_tasks/supplementation/policy.py` keeps `ProfileSupplement` and `SupplementationPolicy` with no change.
- **Planned task**: a task with the route `offline-keyword-json` or `brightdata-tiktok-keyword`. A `fixture-json` task has no plan.
- **Method**: `PLAN_METHOD_VERSION = 'broad-detail-plan-v1'`. **Legacy method**: `missing-nickname-v1`, the installed document in `acquisition_tasks.supplementation`.
- **Broad step**: step 1, kind `broad`, purpose `discover_scope`. Its route, query, subjects and publication window are those of the task scope.
- **Detail step**: step 2, kind `detail`, purpose `fill_missing_field`, field `nickname`, route of the pinned `supplementation_policy`, target of the approved `profile_supplement`. It exists only when a `brightdata-tiktok-keyword` scope has a `supplementation_policy`. Without a `profile_supplement`, its target is null.
- **Step states**: `planned`, `selected`, `returned`, `completed`, `stopped`. `completed` and `stopped` are terminal.
- **Reason codes** of the plan owner: the 18 installed reasons of the nickname fill (`approved_profile_not_discovered`, `awaiting_mapping`, `capability_unavailable`, `field_already_supported`, `field_observed`, `field_still_unknown`, `insufficient_information_value`, `knowledge_scan_limit`, `knowledge_support_unavailable`, `primary_source_failure`, `prior_support_scan_limit`, `profile_supplementation_authorization_required`, `profile_target_not_approved`, `shared_cost_configuration_required`, `source_failure`, `source_support_unavailable`, `unchanged_evidence`, `valuable_missing_field`) and four new reasons: `approved_scope`, `broad_sample_collected`, `broad_step_not_executed`, `broad_source_failure`.
- **Shared reason codes**: the discovery history reasons `unchanged_fresh_published` and `prior_support_unavailable`, the run limit codes, the live gate codes and the cost codes. A step stores the code of the owner that made it.
- **Stop classes** (closed set of eight): `sufficient_fresh`, `low_marginal_value`, `capability_unavailable`, `policy_denied`, `hard_bound_exhausted`, `monetary_refusal`, `response_unknown`, `source_failed`.
- **Source outcomes** of the detail step: the installed values `provider_operation_ambiguous`, `provider_pending_unresumed`, `response_byte_bound_reached` and `source_http_failure`, and the new values `evidence_not_saved` and `response_not_eligible`.
- **Capture age state** of one support member: `fresh` (the capture time is known, not later than the worker clock, and at most `max_capture_age_seconds` old), `stale` (known and older) or `unknown` (null or later than the worker clock).
- **Support runs**: rows of `knowledge_runs` with `dataset_id` NULL. **Copy**: a row of `knowledge_assertions` with a value or an excerpt.
- **Fakes**: `boundary(monkeypatch, replies)`, `configured`, `target` and `profile` of `tests/test_supplementation.py`; `SimulatedSource`, `history_setup` and `run` of `tests/test_discovery_history.py`; the installed `KeywordFixtureCollector`; the keyword schedule helpers of `tests/test_schedules.py` and `tests/test_live_schedules.py`. New helpers go in the new file `tests/s27_support.py`. No test calls a live provider.

## Acceptance criteria

### AC1 — Plan storage (S27 §Owners, §Data)

- `AcquisitionPlan.migrate()` creates three tables additively. `AcquisitionTasks.migrate` calls it. A second call changes nothing.
  - `acquisition_plans`: `id` UUID PK, `workspace_id`, `task_id` FK, `revision` integer (1 or more), `method_version`, `scope_digest`, `capability` JSONB, `selection_policy` JSONB nullable, `value_policy` JSONB nullable, `recorded_by`, `actor_kind` (`automation`), `created_at`, UNIQUE `(task_id, revision)`.
  - `acquisition_plan_steps`: `plan_id` FK, `number` (1 or 2), `kind`, `route`, `purpose`, `field` nullable, `target` JSONB nullable, `state`, `reason` (null only for `planned`), `stop_class` nullable, `source_outcome` nullable, `estimate` JSONB, `bounds` JSONB, `avoidance` JSONB nullable, `support` JSONB, `operation_id` nullable, `updated_at`, PK `(plan_id, number)`. A CHECK holds the closed sets of `kind`, `state` and `stop_class`.
  - `acquisition_plan_decisions`: `plan_id`, `step_number`, `state`, `reason` (null only for `planned`), `stop_class` nullable, `estimate` JSONB, `avoidance` JSONB nullable, `bounds` JSONB, `support` JSONB, `operation_id` nullable, `recorded_at`, PK `(plan_id, step_number, state)`, FK to the step.
- `scope_digest` is the `execution_digest` of the task scope. `capability`, `selection_policy` and `value_policy` are exact copies of the pinned members `capability`, `selection_policy` and `supplementation_policy` of the scope, or null when the scope has none.
- One task has one plan with `revision` 1. A plan row and a decision row do not change after their commit. Each change of a step state adds one decision row in the same transaction.
- No table of this owner holds a source text, a nickname value, a provider handle, a credential or an amount of money. The approved target is a copy of the human scope.
- No installed table changes. `acquisition_tasks.supplementation` stays, and no product code writes it.

### AC2 — Prepare (S27 §Owners, S27-A01)

- `prepare(execution, attempt, *, now, connection)` runs in the transaction in which the worker records the discovery decision, on the `TaskExecution` connection, after the capability check and the execution digest check. It returns the plan. A second call returns the saved plan and writes nothing.
- A plan has exactly the steps of the definitions: one broad step, and the detail step when the scope has a `supplementation_policy`. A scope gives the same steps in each run. No model, form, source value or handle adds or changes a step.
- After `prepare`, the broad step is `selected` with `approved_scope` when the discovery decision is `retrieve`. When the decision is `skip`, the broad step is `stopped` with the discovery history reason, and the detail step is `stopped` with `broad_step_not_executed`.
- A detail step with no target is `stopped` with `profile_target_not_approved` in the same transaction. The primary collection does not change.
- A task that ends before its run starts (`source_capability_changed`, `task_configuration_changed`) has no plan.

### AC3 — Execute the next step (S27 §Owners, §Invariants, S27-A01)

- `execute_next(manifest, checkpoint, limits)` executes one collection call of the first step that is not terminal. The ingestion runner calls it as the collector of the task. A step never starts before each step with a lower number is terminal.
- The detail step starts only after the canonical commit of the broad evidence. It makes at most one HTTP request for one profile. It stays in the original run, attempt, publication and receipt.
- The run checkpoint keeps its installed keys (`primary`, `supplementation_phase`, `selection`, `phase`, `position`).
- `bounds` of a step is `{requests, pages, records, bytes, charge_units, charge_basis}`. For the broad step the first four are the hard limits of the task. For the detail step they are the smaller of the remaining run limits and one request, one page and one record, with the remaining bytes. `charge_units` is the `max_units` of the cost route binding as text, or null with no binding. `charge_basis` is `operator_declared_commitment_final_charge_unknown`, or null with no binding.
- `execute_next` keeps the I/O outside each transaction and checks the runtime, source, support and cost gates again before each dispatch.
- `complete(report)` records the result of each step after a run that does not wait. The broad step gets `completed` with `broad_sample_collected` when the run collected its broad input and no broad record failed. Else it gets `stopped` with the limit code of the run or `broad_source_failure`. The detail step gets `completed` with `field_observed` or `field_still_unknown`, or `stopped`. `support` of a completed step holds the exact eligible references that the step collected.
- After `complete`, each step is `completed` or `stopped`.
- A broad reply with no record is a complete broad input: the run ends `completed`, the broad step is `completed`, the detail step stops with `approved_profile_not_discovered`, and the task ends `no_usable_update` with no failure code.

### AC4 — Value estimate and stop reasons (S27 §Scope, §Invariants, S27-A03)

- `estimate` is `{basis, policy_version, expected, minimum, marginal}`. For the detail step, `basis` is `operator_points`, `expected` and `minimum` are the integers of the pinned policy, and `marginal` is `expected` when the field is missing and the broad evidence is new, 0 when it is not, and null before the decision. For the broad step, `basis` is `human_approved_scope` and each other member is null.
- The detail step can be `selected` only when `marginal` is 1 or more and not smaller than `minimum`. S27 adds no threshold, no default and no configuration key. The value is an estimate of the operator and never a measured fact.
- No step selects by trend.
- The detail step makes its checks in this order, and the first failure stops the step: target, availability and permission of the support, the approved profile in the broad evidence, field support, denied or unavailable knowledge support, knowledge scan limit, unchanged evidence, earlier task limit (100), route capability, information value, runtime gates, shared cost binding, cost admission. Two rules come before these checks: a limit of the run stops the step with its code, and a broad step that is `stopped` for a failure stops the detail step with `primary_source_failure`.
- Each reason of a stopped step has exactly one stop class:

| Stop class | Reasons |
| --- | --- |
| `sufficient_fresh` | `unchanged_fresh_published`; `field_already_supported` with the age state `fresh` |
| `low_marginal_value` | `field_already_supported` with the age state `stale` or `unknown`; `unchanged_evidence`; `insufficient_information_value` |
| `capability_unavailable` | `capability_unavailable`; `live_discovery_disabled`; `live_discovery_credentials_required` |
| `policy_denied` | `profile_target_not_approved`; `approved_profile_not_discovered`; `source_support_unavailable`; `knowledge_support_unavailable`; `prior_support_unavailable`; `broad_step_not_executed`; `processing_not_permitted`; `live_operation_authorization_required`; `live_source_use_authorization_required`; `profile_supplementation_authorization_required`; `source_policy_disallows_discovery` |
| `hard_bound_exhausted` | `request_limit_reached`; `record_limit_reached`; `byte_limit_reached`; `knowledge_scan_limit`; `prior_support_scan_limit`; `scheduled_daily_new_post_allowance_exhausted`; `live_discovery_request_too_large`; `source_failure` with the source outcome `response_byte_bound_reached` |
| `monetary_refusal` | `shared_cost_configuration_required`; `live_discovery_cost_configuration_required`; each code of `smi_costs.codes.REFUSAL_REASONS` |
| `response_unknown` | `provider_operation_ambiguous`; each code of `smi_costs.codes.PAUSED_REASONS`; `source_failure` with the source outcome `provider_operation_ambiguous` or `provider_pending_unresumed` |
| `source_failed` | `source_failure` with `source_http_failure`, `response_not_eligible` or `evidence_not_saved`; `primary_source_failure`; `broad_source_failure` |

- `broad_step_not_executed` after the discovery reason `unchanged_fresh_published` has the class `sufficient_fresh`.
- One function of `plans/codes.py` gives the class from the reason, the age state and the source outcome. The store and the read call it. A reason with no entry raises at write time, and a test proves an entry for each producer code.
- A waiting task keeps its broad step `selected`. The read gives the class of the code that holds the task (AC11).

### AC5 — Avoidance across routes (S27 §Owners, §Failure, S27-A03)

- Before the detail step is selected, the plan owner compares the retained support of the field from each route: the members of the bounded knowledge search for the native ID, the support of the 100 newest earlier tasks with the same approved target, and the support of the current run.
- A member **matches** only when the platform `tiktok`, the namespace `tiktok:public`, the kind `account`, the native ID string and the field `nickname` are equal, the field state is `observed`, the support is available for `process`, and its derivation is current. The comparison is an exact string comparison. A URL, a handle, a nickname or an equal native number in another namespace never makes a match.
- `avoidance` is `{matched, other_namespace, unavailable, superseded, reusable, reason}`: four counts of distinct observations, a boolean and a code. `other_namespace` counts retained members of earlier work that have an account with an equal native ID text in another namespace. `unavailable` counts compared members that are not available. `superseded` counts members with the exact identity and field whose derivation is not current. The support of the current run counts only in `matched`. The reason is the first that applies: `support_withdrawn` (`unavailable` above 0), `fresh_support`, `capture_stale`, `capture_unknown`, `support_superseded`, `namespace_differs`, `no_support`. For a set of matches, one `fresh` member gives `fresh_support`, else one `stale` member gives `capture_stale`, else `capture_unknown`.
- `reusable` is true only for `fresh_support`. A capture that is unknown or stale, incomplete earlier work, a superseded derivation (a changed mapper or processing revision) and withdrawn support give false.
- A match with the reason `capture_stale` or `capture_unknown` still stops the step with `field_already_supported`: the pinned policy fills a missing field and refreshes no field. No source call follows.
- `support` of the step then holds the references of the matching members, at most 100 in the order of the observation ID. A reference gives no publication or receipt to the task.
- No comparison writes a source row, a canonical row, a capture time or a namespace. The capture time of a member is the time of its source and never the time of an import, a publication or a match.
- The avoidance of the broad step stays the installed `DiscoveryHistory` decision, with its installed identity (route and exact query) and reasons.

### AC6 — Step authority (S27 §Owners, §UI, §Invariants, S27-A02)

- `check_steps(task_id, steps, actor)` compares a proposed list of 1 or 2 steps with the immutable scope of a planned task of the workspace. It writes no row, makes no source call and starts no cost operation. It returns `{status, steps: [{number, reasons}]}`.
- A proposed step has exactly the keys `kind`, `route`, `query`, `subject_ids`, `published_from`, `published_before`, `field`, `target` and `limits`. A value that does not apply to the kind is null. `limits` has the four members of `RunLimits`.
- `status` is `authorized` when each step is equal to the approved scope and no limit is above the limit of the task. Else it is `successor_required`, and each step has its sorted reasons from the closed set `step_route_not_approved`, `step_query_not_approved`, `step_subject_not_approved`, `step_window_not_approved`, `step_field_not_approved`, `step_identity_not_approved`, `step_limit_exceeded`.
- A list with a wrong shape, a wrong type, an unknown key, more than 2 steps or two steps of one kind raises `invalid_acquisition_plan_steps`. An unknown task, a task of another workspace and a task with no plan method raise `acquisition_plan_not_available`.
- `authorized` gives no new authority: the plan of the task already has these steps, and the call executes nothing.
- The path for `successor_required` is the installed one: `save_proposal` with the new complete scope, a human approval of its exact digest and a new task. The new task has its own plan. The first plan does not change.
- An approved scope holds exactly one query, its subjects and at most one profile target. S27 adds no expansion rule and no field to `EnrichmentProposal`.

### AC7 — Recovery (S27 §Failure, S27-A04)

- After a stop of the process at any point, the next execution continues the saved plan, step, run, checkpoint and receipt.
- The request ID of the detail operation stays `task:<task_id>:profile:<SHA-256 of the checkpoint JSON with sorted keys>` and its method stays `brightdata-profile-nickname-http-v1`.
- A saved `selected` state gives the scope of the step and not the permission to dispatch. The next execution reads the exact support, the knowledge support, the runtime gates and the cost binding again.
- A detail operation with a dispatch record is never sent again. The step stops with the cost code, and its class is `response_unknown`.
- A stop after the publication commit gives no second publication and no change of a step. A terminal task gives the same result on each later `run_one`.
- A lost session rolls back the step change and its decision row together. The next worker writes them one time.

### AC8 — Useful broad evidence publishes (S27 §Failure, S27-A01)

- When the detail step stops for any reason, the eligible broad evidence publishes. The outcome is `usable_update` for a stop before the dispatch, and `partial_update` with the code `supplementary_source_failure` for `source_failure`.
- An `OSError` at the payload save of the detail response stops the detail step with `source_failure` and the source outcome `evidence_not_saved`. The operation ID and its commitment stay, and the response is not requested again.
- One plan that completes both steps gives one publication with the broad member and one supplementary member, each with its own namespace, mapper and capture time.
- Support that the detail step compared but did not collect never enters the publication of the task. A run with no new broad support gives `no_usable_update` and no publication.

### AC9 — Bounds, day cap and cost scope (S27 §Invariants, S27-A04)

- The sum of the requests, pages, records and bytes of all steps stays within the limits of the task. A detail step never resets a counter.
- Each dispatch of each step has its own admission in the one shared cost scope. The profile route and the broad route must have the same scope.
- Concurrent tasks never pass the ceiling of the scope or the daily cap of new posts. The cap counts new posts of the broad step only. A detail step uses no daily post.
- A refused admission makes no HTTP request.

### AC10 — Legacy documents and work in progress (S27 §Data)

- The migration writes no plan for an existing task and does not change `acquisition_tasks.supplementation`.
- A terminal task with a legacy document reads as a plan with the state `legacy` and the method `missing-nickname-v1`. Its one step has number 2 and the saved state, decision, reason and policy. The class comes from the function of AC4. The broad step is not invented.
- A task that is not terminal and has no plan gets its plan at its next execution. A legacy document of this task gives the detail step its saved state, reason, estimate, support and operation ID, with one decision row for that state. The document itself does not change, and later changes go only to the plan.
- A terminal planned task with no plan and no legacy document reads with the state `not_recorded`.

### AC11 — Reads (S27 §Owners, §UI)

- `AcquisitionPlan.read(task_id, actor, *, connection=None)` returns null for a `fixture-json` task, else `{state, method_version, revision, scope_digest, capability, selection_policy, value_policy, created_at, steps, decisions}`. `state` is `recorded`, `not_started` (a queued task with no plan), `legacy`, `not_recorded` or `unreadable`. A read writes no row.
- `AcquisitionTasks.read` and TR2 have the member `plan`. They have no member `supplementation`.
- TR2 `plan` is null or `{state, method_version, revision, value_policy_version, steps, result_statement}`. A step has exactly `number`, `kind`, `route`, `purpose`, `field`, `namespace`, `state`, `decision`, `reason`, `stop_class`, `source_outcome`, `estimate`, `bounds`, `avoidance`, `support_count`, `available_count`, `decided_at`. `decision` is `retrieve`, `stop` or null for a planned step. `namespace` is `tiktok:public` for the detail step and null for the broad step.
- TR2 shows no target URL, no native ID, no operation ID, no support ID and no provider handle. The link to the approved proposal stays the installed one.
- When a task waits, the broad step of `read` and TR2 has the code that holds the task as `reason`, and the class of that code. The codes `provider_pending` and `provider_retry_not_due` have the class null. The next execution ends this projection.
- `support_count` and `available_count` come from the current support owner. A withdrawal after the task changes `available_count` and not the saved state.
- A stored value that is not readable (a wrong type, an unknown code, a number outside its bound, a time that Python cannot hold, a value nested too deep) gives `{state: "unreadable", code: "task_value_unreadable"}` for the smallest member that holds it: the plan, a step or a step member. The other members and the task stay readable. No damaged value gives an exception or a 503.
- `result_statement` is null before the task is terminal and for each plan state other than `recorded`. Else it has exactly the ten keys `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness` and `limits`, each `{code, data}`:

| Item | Code | Data |
| --- | --- | --- |
| `decision` | `plan_completed` when each step is `completed`, else `plan_stopped` | the state and the stop class of each step |
| `population` | `approved_query_sample` | the route and the count of subjects |
| `market_coverage` | `unknown` | `{}` |
| `source_coverage` | `bounded_sample` | the requests used, the returned records and the published members of the task coverage |
| `time_window` | `publication_window` | the two times of the scope |
| `method_versions` | `registered` | the plan method, the capability registry version, the selection policy version and the value policy version |
| `evidence` | `support_counts` | the sums of `support_count` and `available_count` |
| `uncertainty` | `estimate_not_measurement` | `{}` |
| `freshness` | `fresh_support`, `capture_stale`, `capture_unknown` or `not_compared` | `{}` |
| `limits` | `hard_limits` | the four limits of the task |

- No route is new. TR2 stays source-free, and the tool `task.status` gives the same body.

### AC12 — Task screen (S27 §UI)

- The task screen T1 shows the section "Acquisition plan" (`[data-task-plan]`) in place of the section "Selective supplementation". It shows the method, each step in order, and the ten items of the statement.
- A step shows its kind, route, field, purpose, state, decision, reason, stop class, estimate with the text that it is an operator estimate, bounds with the text that the final charge is unknown, avoidance counts, support count and available count.
- Each value shows through `taskDisplay` with its leaf in `TASK_DISPLAY` and a `task.plan*` key in EN and KO. Each code that the plan owner or a shared owner can write has a text in both languages. An unknown code shows the installed unknown text, and a damaged value shows the unreadable text.
- The states `not_started`, `not_recorded` and `legacy` each have a text. A null plan shows no section.
- The view uses the installed freshness view and TR2 read of T1. S27 adds no timer, no command, no reducer, no lease and no client module.
- Each fact of the retired section has its place in the new section (rows P1 to P7).

### AC13 — Reconcile task-built knowledge runs (S27 §Scope, S27-A05)

- `KnowledgeStore.reconcile_support_runs(actor, *, include_synthetic=False, limit=None)` purges each copy of a support run of the workspace whose observation no longer permits retention. It returns the number of purged copies.
- The method reads the current policy through `IngestedEvidence.validity`, in pages of at most 500 observations in the order of the observation ID, one transaction for each page. It reads each page until the limit is used or no copy is left. A copy that is behind any number of permitted copies is reached.
- A purge sets `value` and `excerpt` to NULL and `support_state` to `withdrawn`, with the installed lock order: source rows first, then the copies in the order of their ID. A purged copy never returns.
- `limit` is null or an integer of 1 or more (not a boolean), else `invalid_maintenance_limit`. At most `limit` copies change in one call.
- Without `include_synthetic`, the method reads and changes no synthetic observation. A denial of `process` or `display` alone and a policy that is not readable purge nothing.
- The lineage of the run (ID, support, catalog, method, producer) and the publication membership stay.
- `reconcile(dataset_id, ...)` does not change.

### AC14 — Command line and continuous maintenance (S27 §Scope, S27-A05)

- `smi-ingest reconcile-knowledge` takes exactly one of the installed argument `dataset_id` and the new flag `--task-runs`. Both or neither give exit code 2 before any database use. `--limit N` works only with `--task-runs`. The output is `{"status": "reconciled", "purged_interpretations": N}`. The call with `dataset_id` does not change.
- The maintenance component of the runtime gets a fourth stage after the dataset stage: one call `knowledge.reconcile_support_runs(actor, include_synthetic=True, limit=max_items)`, with its own bound. One maintenance run changes at most 4 × `max_items` items.
- The count of the stage is added to `purged_interpretations`. `remaining` is true when any of the four stages used its whole bound. `datasets_reconciled` and `dataset_cursor` keep their meaning. No runtime table or health key changes.
- The new call has an entry in `CALL_RULES` with the rule `COUNTS`.

### AC15 — D6: a failed payload save keeps the frontier (S11-R2-C1)

- When `EvidenceStore.save` raises an `OSError` in `IngestionRunner.resume`, the runner advances the run to `batch.frontier` in the failed-save transaction (when the batch has a frontier) and raises the same error again. It adds no issue row for the error.
- The rule holds for the first save and each later save, on the offline and the live keyword route. The task then ends `failed` with `offline_input_unavailable`, its selection is `recorded`, and each ranked candidate that was not collected has the omission `not_collected_run_failed`.
- The `EvidenceError` branch does not change.

### AC16 — D6: a live checkpoint with a selection is refused (S11-R2-C3)

- `TikTokKeywordCollector` raises `invalid_discovery_checkpoint` for a checkpoint that has a member `selection` and the phase `start`, `progress` or `download`, or no phase. The refusal comes after the runtime gates and before the day allowance, the cost admission and the HTTP request.
- The presence of the member decides, also for null and each other value.
- After AC15 on the live route, a resume of the run finds this checkpoint and makes no second paid request.

### AC17 — Documentation (S27 §Data)

- New `docs/adr/0028-finite-acquisition-plans.md`. ADR 0016 gets a line that names ADR 0028 for the storage and the public path, and its authority rules stay.
- Changed documents: `docs/tasks.md` (plan contract in place of the storage text of "One missing profile nickname", the known gap of the runtime section), `docs/source-integrations.md`, `docs/costs.md`, `docs/architecture.md`, `docs/data-model.md` (three tables, the table count, the legacy column), `docs/knowledge.md`, `docs/development.md`, `docs/user-guide.md`, `docs/local-review.md` (TR2 and T1), `docs/roadmap.md`, `docs/functional-requirements.md`.
- `AGENTS.md`: new pair `src/smi_tasks/plans/`; changed `smi_tasks`, `smi_tasks/supplementation`, `smi_tasks/discovery`, `smi_ingestion`, `smi_ingestion/adapters/tiktok_keyword`, `smi_knowledge`, `smi_runtime`, `smi_review`, `smi_review/static/client`.
- No active document says that task-built knowledge runs are not reconciled. The documents state that the value is an operator estimate, that trend stays deferred, that no live readiness is established, and that the bound of a maintenance run is 4 × `max_items`.
- The rendered roadmap files (`implementation-roadmap/traceability.md`, `plan.json`) do not change.

### AC18 — Installed behaviour that stays (S27 §Data, §Invariants)

- The capability entries, their digests and `REGISTRY_VERSION` do not change. A queued task and a live schedule from before S27 are not refused for S27.
- The scope documents, `execution_digest`, proposal digests, approval rules, the proposal form and the configuration keys do not change.
- The result of the discovery history, the scheduled allowance, the cost records, the progress events and TR1, TR3 and TR4 do not change, except where AC4 to AC16 name a change.
- Each case of `tests/test_supplementation.py` keeps its HTTP requests, publication members, outcome, reason and allowance.
- Three installed results change on purpose: a broad reply with no record beside a detail step (AC3, E37), a failed broad record beside a detail step (AC4, E36), and a failed payload save of the detail response (AC8, E81).

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| E1 | C6.5 | `migrate` on a database with tasks from before S27, two times | three new empty tables; each installed row is byte-equal; the second call changes nothing | AC1, AC10 |
| E2 | C8.2 | live task with `target()`, replies `post()` and `profile()` | plan revision 1, method `broad-detail-plan-v1`, `scope_digest` equal to `scope.execution_digest`, steps 1 `broad` and 2 `detail` | AC1, AC2 |
| E3 | C8.1 | the decision rows of E2 | broad: `selected`, `completed`; detail: `planned`, `selected`, `returned`, `completed`; six rows, the reason is null only for `planned` | AC1 |
| E4 | C6.1 | offline keyword task with `SimulatedSource`, no supplementation policy | one broad step; `completed`, `broad_sample_collected`; no detail step | AC2, AC3 |
| E5 | C6.1 | `fixture-json` campaign task | no plan row; `read(...)['plan']` null; TR2 `plan` null | AC2, AC11 |
| E6 | C2.9 | live scheduled task, route with `SupplementationPolicy()`, no target | detail `stopped`, `profile_target_not_approved`, `policy_denied`; one HTTP request; outcome `usable_update` | AC2, AC4 |
| E7 | C6.10 | `prepare` two times on one execution | the same plan ID; one plan row; no new decision row | AC2 |
| E8 | C6.9 | two workers call `run_one` for one queued task at a barrier | one plan row; one worker gets the installed held result | AC2, AC7 |
| E9 | C6.3 | queued task with a changed capability entry digest | `source_capability_changed`; no plan row; plan state `not_recorded` | AC2, AC11 |
| E10 | C6.3 | queued task with an edited scope | `task_configuration_changed`; no plan row; no HTTP request | AC2 |
| E11 | C2.9 | offline task with a fresh complete earlier retrieval | broad `stopped`, `unchanged_fresh_published`, `sufficient_fresh`; collector calls 0; cost operations 0 | AC2, AC4 |
| E12 | C2.9 | live task with a target after a withdrawal of an earlier capture of the same query | broad `stopped`, `prior_support_unavailable`, `policy_denied`; detail `stopped`, `broad_step_not_executed`, `policy_denied`; HTTP requests 0 | AC2, AC4 |
| E13 | C8.2 | E2, the HTTP requests | 2; the second body is `{'input': [{'url': 'https://www.tiktok.com/@example'}], 'limit_per_input': 1, 'custom_output_fields': 'id\|account_id\|url\|nickname'}` | AC3 |
| E14 | C8.2 | E2, the publication | 1 publication, 2 members; namespaces `brightdata:tiktok-posts` and `tiktok:public`; `captured_at` null for the second | AC3, AC8 |
| E15 | C2.2 | E2 with the default limits, `bounds` of the two steps | broad: the four task limits; detail: requests 1, pages 1, records 1, bytes = `max_bytes` minus the used bytes; `charge_units` `'1'` | AC3 |
| E16 | C2.2 | `max_requests` 1 | broad `completed`; detail `stopped`, `request_limit_reached`, `hard_bound_exhausted`; HTTP requests 1 | AC3, AC9 |
| E17 | C2.2 | `max_records` 1, and `max_pages` 1 | detail `stopped`, `record_limit_reached`, `hard_bound_exhausted`; HTTP requests 1 | AC3, AC9 |
| E18 | C2.4 | `max_bytes` = bytes of the post response + 64 | the detail response is read with the bound 64; `source_failure`, `response_byte_bound_reached`, `hard_bound_exhausted`; `bytes_used` = `max_bytes` | AC4, AC9 |
| E19 | C2.7 | `expected` 0, `minimum` 0 | `insufficient_information_value`, `low_marginal_value`; HTTP requests 1 | AC4 |
| E20 | C2.7 | `expected` 4, `minimum` 5; then 5 and 5; then 6 and 5 | `insufficient_information_value`; `field_observed`; `field_observed` | AC4 |
| E21 | C2.7 | estimate of E2, and of a step with a supported field | `{basis: 'operator_points', policy_version: 'missing-nickname-v1', expected: 1, minimum: 1, marginal: 1}`; `marginal` 0 | AC4 |
| E22 | C5.1 | the broad step estimate of E2 | `basis` `human_approved_scope`; the other four members null | AC4 |
| E23 | C5.1 | each code that a plan step can store: the 22 owner reasons, the shared reasons, `REFUSAL_REASONS` and `PAUSED_REASONS`; read from the owner sets | each stop reason has exactly one class of AC4; the set is not empty; no code is left | AC4 |
| E24 | C5.2 | the class function with the reason `new_code` | it raises at write time; no step row changes | AC4 |
| E25 | C8.2 | policy route `tiktok-oembed` | `capability_unavailable`, class `capability_unavailable`; HTTP requests 1 | AC4 |
| E26 | C8.2 | target native ID `5555`, post author `9876` | `approved_profile_not_discovered`, `policy_denied`; HTTP requests 1 | AC4, AC6 |
| E27 | C8.2 | `profile_supplementation_authorized` false | `profile_supplementation_authorization_required`, `policy_denied`; HTTP requests 1 | AC4 |
| E28 | C8.2 | ceiling 1 USD, one unit for each step | `cost_allowance_exhausted`, `monetary_refusal`; HTTP requests 1; outcome `usable_update` | AC4, AC9 |
| E29 | C2.5 | no cost binding of the profile route; then a binding to another scope | `shared_cost_configuration_required`, `monetary_refusal` in both cases | AC4, AC9 |
| E30 | C8.2 | detail reply HTTP 202 with a snapshot ID | `source_failure`, `provider_pending_unresumed`, `response_unknown`; `partial_update`; the snapshot ID is in no read | AC4, AC8 |
| E31 | C8.2 | detail transport raises a timeout | `source_failure`, `provider_operation_ambiguous`, `response_unknown`; the commitment stays | AC4, AC7 |
| E32 | C8.2 | detail reply HTTP 500 | `source_failure`, `source_http_failure`, `source_failed`; `partial_update` | AC4, AC8 |
| E33 | C8.2 | detail replies `[]`, two profiles, a profile with ID `5555`, an object | `source_failure`, `response_not_eligible`, `source_failed`; the returned record counts are the installed ones | AC4, AC8 |
| E34 | C8.2 | detail profile with `nickname` null | `completed`, `field_still_unknown`, stop class null | AC3 |
| E35 | C8.2 | the same post published before; new task with the target | `unchanged_evidence`, `low_marginal_value`, `marginal` 0; HTTP requests 1; `no_usable_update` | AC4, AC8 |
| E36 | C8.2 | broad reply is a failed snapshot | broad `stopped`, `broad_source_failure`, `source_failed`; detail `stopped`, `primary_source_failure`, `source_failed` | AC3, AC4 |
| E37 | C2.4 | the broad reply has no record | broad `completed`, `broad_sample_collected`; detail `stopped`, `approved_profile_not_discovered`; outcome `no_usable_update`, no failure code, no publication | AC3, AC4 |
| E38 | C6.6 | live task with live discovery disabled | task `waiting`; broad step state `selected`, reason `live_discovery_disabled`, class `capability_unavailable`; HTTP requests 0 | AC4, AC11 |
| E39 | C6.6 | live task with a pending snapshot | broad reason `provider_pending`, class null | AC11 |
| E40 | C6.6 | live task with an ambiguous broad response | broad reason `provider_operation_ambiguous`, class `response_unknown`; a later `run_one` makes no request | AC4, AC7, AC11 |
| E41 | C6.6 | E38, then live discovery enabled and `run_one` | the broad step ends `completed`; no waiting reason is left | AC11 |
| E42 | C8.1 | ordinary Bright Data profile publication with the nickname, capture unknown; then the keyword task with the target | matched 1, reusable false, `capture_unknown`; `field_already_supported`, `low_marginal_value`; HTTP requests of the task 1 | AC5 |
| E43 | C8.1 | as E42, capture age 0 days at the worker clock | matched 1, reusable true, `fresh_support`; `sufficient_fresh` | AC5 |
| E44 | C8.1 | as E42, capture age 2 days, maximum 86,400 s | reusable false, `capture_stale`; `low_marginal_value`; no profile request | AC5 |
| E45 | C6.8 | capture age exactly 86,400 s; then 86,400 s and 1 µs | `fresh_support`; `capture_stale` | AC5 |
| E46 | C6.8 | capture 1 µs later than the worker clock | `capture_unknown`; reusable false | AC5 |
| E47 | C8.2 | support of the ID `9876` only in `brightdata:tiktok-posts` | matched 0, other_namespace 1, `namespace_differs`; the profile request runs | AC5 |
| E48 | C8.2 | support of the ID `09876` in `tiktok:public`, and no other retained support | the six members are 0, 0, 0, 0, false and `no_support`; the profile request runs | AC5 |
| E49 | C8.2 | support with the same handle and another native ID | matched 0; the profile request runs | AC5 |
| E50 | C6.12 | the supplementary observation of an earlier task with the same target is withdrawn before the task | unavailable 1, `support_withdrawn`; `source_support_unavailable`, `policy_denied`; no profile request | AC5 |
| E51 | C6.5 | the derivation of the earlier support is replaced by a mapper with no nickname | matched 0, superseded 1, `support_superseded`; the profile request runs | AC5 |
| E52 | C6.4 | an earlier task with the same target ended with E31; new broad evidence | matched 0, other_namespace 1, `namespace_differs`, reusable false; the new task makes its own one profile request | AC5, AC7 |
| E53 | C2.8 | 101 earlier tasks with the same target, no match | `prior_support_scan_limit`, `hard_bound_exhausted`; no profile request | AC4, AC5 |
| E54 | C2.8 | the matching earlier task is number 100; then number 101 | `field_already_supported`; `prior_support_scan_limit` | AC5 |
| E55 | C2.8 | the knowledge search reaches its result limit with no match | `knowledge_scan_limit`, `hard_bound_exhausted` | AC4, AC5 |
| E56 | C8.2 | the rows of `source_observations`, `canonical_entities` and `field_assertions` before and after E42 to E49 comparisons | no row of the compared support changes; `captured_at` is equal | AC5 |
| E57 | C8.2 | two matches: one stale, one unknown; then one fresh and one unknown | `capture_stale`; `fresh_support` | AC5 |
| E58 | C6.7 | `check_steps` with the exact steps of E2 | `authorized`; each `reasons` empty; row counts of each table unchanged | AC6 |
| E59 | C8.2 | a step with another subject; another query; another window start | `successor_required` with `step_subject_not_approved`; `step_query_not_approved`; `step_window_not_approved`; HTTP requests 0 | AC6 |
| E60 | C8.2 | a detail step with the route `tiktok-web`; with the field `follower_count` | `step_route_not_approved`; `step_field_not_approved` | AC6 |
| E61 | C8.2 | a detail step with the native ID `5555`; a detail step for a scope with no target | `step_identity_not_approved` in both cases | AC6 |
| E62 | C2.7 | `max_requests` one below, equal to and one above the task limit | `authorized`; `authorized`; `step_limit_exceeded` | AC6 |
| E63 | C8.2 | a step with a new route, a new subject and a larger limit | the three reasons in sorted order | AC6 |
| E64 | C3.5 | steps: `[]`, three steps, two broad steps, an extra key `approved`, `limits` with a boolean, a string | `invalid_acquisition_plan_steps`; no row | AC6 |
| E65 | C3.12 | a query with U+0000; a query with a lone surrogate | `step_query_not_approved`; no exception and no row | AC6 |
| E66 | C6.9 | an unknown task ID; a task of another workspace; a `fixture-json` task | `acquisition_plan_not_available` | AC6 |
| E67 | C6.1 | E59, then `save_proposal` with the new subject, human approval, submission, `run_one` | a second task with its own plan and scope digest; the first plan is byte-equal | AC6 |
| E68 | C6.1 | E67 without the approval | no task; no HTTP request | AC6 |
| E69 | C2.3 | a post with a URL and a handle of another profile, and an instruction as caption text | the plan steps are equal to those of E2; no request for the other profile | AC2, AC6 |
| E70 | C6.4 | stop before the commit of `prepare` | no plan row, no discovery decision; the next run writes both one time | AC7 |
| E71 | C6.4 | stop between the broad evidence commit and its canonical commit | the next run maps the saved observation; broad requests 1 in total | AC7 |
| E72 | C6.4 | stop after the detail step is `selected` and before its dispatch | the next run makes 1 profile request; one plan; one `selected` decision row | AC7 |
| E73 | C6.4 | E72, and the support is withdrawn before the next run | `source_support_unavailable`; profile requests 0 | AC7 |
| E74 | C6.4 | E72, and the profile authorization is removed before the next run | `profile_supplementation_authorization_required`; profile requests 0 | AC7 |
| E75 | C6.4 | E72, and another task publishes the nickname before the next run | `field_already_supported`; profile requests 0 | AC7 |
| E76 | C6.4 | stop after the detail response and before its evidence commit | `cost_operation_in_flight_or_uncertain`, `response_unknown`; profile requests 1 in total; the broad member publishes | AC7, AC8 |
| E77 | C6.4 | stop after the detail evidence commit and before `complete` | the next run ends the step with `field_observed`; profile requests 1 in total | AC7 |
| E78 | C6.4 | stop after the publication commit and before the terminal commit | the same publication ID; no new decision row; requests unchanged | AC7 |
| E79 | C6.9 | `run_one` again on the terminal task of E2 | the same document; HTTP requests 2 in total | AC7 |
| E80 | C6.10 | the session is lost in the transaction of a step change, and a second worker continues | one decision row for each state; the late worker raises `TaskExecutionLost` | AC7 |
| E81 | C6.4 | the evidence root is not writable at the detail save | `source_failure`, `evidence_not_saved`, `source_failed`; `partial_update`; 1 published member; the operation ID and the commitment stay | AC8 |
| E82 | C6.4 | E81, then `run_one` again with a writable root | the same terminal document; profile requests 1 in total | AC7, AC8 |
| E83 | C6.10 | two live tasks with targets, ceiling 3 units, at a barrier before the detail admission | HTTP requests 3 in total; one detail step ends `cost_allowance_exhausted`; the outstanding amount is 3 | AC9 |
| E84 | C6.10 | two offline scheduled tasks with different new posts, daily cap 1, at a barrier | 1 admitted new post; the used count is 1; the broad step of each task is `completed` | AC9 |
| E85 | C2.9 | live scheduled task, daily cap already used | `waiting`; broad reason `scheduled_daily_new_post_allowance_exhausted`, class `hard_bound_exhausted`; HTTP requests 0 | AC4, AC9, AC11 |
| E86 | C2.9 | E2, the daily post count of the workspace | unchanged by the detail step | AC9 |
| E87 | C6.5 | terminal task with a legacy document (`completed`, `field_observed`) | plan state `legacy`, method `missing-nickname-v1`, one step number 2, `completed`, `field_observed`; the column is byte-equal | AC10, AC11 |
| E88 | C6.5 | terminal task with a legacy document `stopped`, `field_already_supported`, freshness `stale`; then `fresh` | class `low_marginal_value`; `sufficient_fresh` | AC4, AC10 |
| E89 | C6.5 | terminal keyword task from before S27 with no legacy document | plan state `not_recorded`; no step | AC10, AC11 |
| E90 | C6.5 | queued keyword task | plan state `not_started`; after `run_one` `recorded` | AC10, AC11 |
| E91 | C6.5 | task from before S27, stopped with the legacy document `selected` (written by the base code) | the next run makes 1 profile request with the installed request ID; the plan has the imported `selected` decision; the column is byte-equal | AC7, AC10 |
| E92 | C6.5 | as E91, stopped after the dispatch record of the profile operation | `cost_operation_in_flight_or_uncertain`; profile requests 0 in the new run | AC7, AC10 |
| E93 | C6.5 | as E91 with the legacy document `returned` and the saved profile observation | `field_observed`; profile requests 0 in the new run | AC10 |
| E94 | C6.5 | waiting live task from before S27 with no legacy document | the next run writes the plan and ends as E2 | AC10 |
| E95 | C6.2 | `read`, TR2 and `check_steps` on each plan state | no row of any table changes | AC6, AC11 |
| E96 | C5.6 | the key sets of TR2 `plan`, a step, `estimate`, `bounds`, `avoidance` and `result_statement` from real owner output | equal to the literal sets of AC3 to AC5 and AC11 | AC11 |
| E97 | C3.7 | SQL sets `estimate`, `bounds`, `avoidance` or `support` of a step to a string, `[]`, `{}`, an integer of 5,000 digits, `1e400`, a value 10,000 deep | 200; that member is unreadable; the other members keep their values | AC11 |
| E98 | C3.7 | SQL drops the CHECK and sets `state`, `reason`, `stop_class`, `kind` or `source_outcome` to an unknown text | 200; the member is unreadable; no code of the text shows | AC11, AC12 |
| E99 | C3.7 | SQL sets `created_at`, `updated_at` or `recorded_at` to `infinity`, year 10000, 1 BC, and `9999-12-31T23:59:59-05:00`; session zones UTC, America/New_York and Asia/Seoul | 200; only that time is unreadable | AC11 |
| E100 | C3.7 | SQL sets the legacy document to a list, a string, and `{"state": [], "reason": {}}` | 200; the plan is unreadable, or the two step members are unreadable | AC10, AC11 |
| E101 | C3.7 | a damaged legacy document of a task that is not terminal, then `run_one` | the detail step stops with `source_support_unavailable`; no profile request; the column is byte-equal | AC10 |
| E102 | C3.11 | `estimate.expected` 31,536,000; then 31,536,001; then -1 | the value; unreadable; unreadable | AC11 |
| E103 | C6.12 | the supplementary support is withdrawn after the end of E2 | step `completed`, `field_observed`; `support_count` 1, `available_count` 0; the nickname is in no read | AC11 |
| E104 | C6.7 | `read(...)['plan']` and TR2 `plan` of one recoverable task | the same states, reasons and classes | AC11 |
| E105 | C8.3 | the text of TR2 for E2 and E30 | no profile URL, native ID, nickname, operation ID, support ID or snapshot ID | AC11 |
| E106 | C5.6 | `result_statement` of E2 | ten keys; `decision` `plan_completed`; `market_coverage` `unknown`; `method_versions` with `broad-detail-plan-v1`, `source-capabilities-v1`, null and `missing-nickname-v1` | AC11 |
| E107 | C5.6 | `result_statement` of E28, of a running task and of a legacy task | `plan_stopped` with `monetary_refusal`; null; null | AC11 |
| E108 | C5.6 | T1 renders each code of each coded leaf of the plan in EN and KO, from the owner sets | the catalog text; no code as a word; the visited leaves equal the schema leaves | AC12 |
| E109 | C5.2 | T1 with an unknown state, reason and class; with an unreadable plan, step and member | the unknown text; the unreadable text; no exception | AC12 |
| E110 | C6.12 | T1 is open on a running task; the detail step ends; focus and the timer fire | the section shows the new state with no page load and with the installed number of TR2 reads | AC12 |
| E111 | C6.12 | language change on T1 with a plan | the texts change; no read starts; `data-value` keeps the codes | AC12 |
| E112 | C5.6 | T1 with the plan states `not_started`, `not_recorded`, `legacy` and null | three texts; no section for null | AC12 |
| E113 | C8.1 | the client stub of TR2 `plan` | equal in keys, types and list shapes to one recorded real response of E2 | AC12 |
| E114 | C8.1 | a task-built run with 3 copies of one observation; `revoke`; then `reconcile_support_runs` with no limit | 3; `value` and `excerpt` NULL, `support_state` `withdrawn`; the run, support and publication rows are byte-equal | AC13 |
| E115 | C6.9 | E114 again | 0; no row changes | AC13 |
| E116 | C2.7 | 5 purgeable copies, `limit` 2, three calls | 2, 2, 1 | AC13 |
| E117 | C2.8 | 1,001 observations with permitted copies in ID order before the one withdrawn observation, `limit` 1 | 1 | AC13 |
| E118 | C6.8 | the retention deadline of the source is past in database time, with no `expire` run | the copies are purged | AC13 |
| E119 | C6.1 | `process` denied; `display` denied; `retain` denied | 0; 0; the copies are purged | AC13 |
| E120 | C3.7 | the source policy is a string, has a text for `can_retain`, or has the deadline year 10000 | 0 for that observation; no exception; the other observations are reconciled | AC13 |
| E121 | C6.1 | a synthetic withdrawn observation, `include_synthetic` false; then true | 0; the copies are purged | AC13 |
| E122 | C6.1 | support runs of another workspace | no change | AC13 |
| E123 | C6.1 | one withdrawn observation with a dataset run and a support run | the installed rule purges both copies; the count is the number of rows | AC13 |
| E124 | C2.7 | `limit` 0, -1, true, `'2'` | `invalid_maintenance_limit`; no row changes | AC13 |
| E125 | C6.10 | a reader of the interpretation and the purge at a barrier, with healthy, withdrawn and already purged copies | no deadlock; the reader gets the supported or the unavailable result; no value after the purge commit | AC13 |
| E126 | C6.12 | S27-A05: a task-built run, its publication and a saved search; withdraw and reconcile; the readers of the interpretation, publication, search and task | no withdrawn value in any result; the task keeps its outcome | AC13 |
| E127 | C7.1 | `smi-ingest reconcile-knowledge --task-runs --include-synthetic` as a subprocess after E114 setup | exit 0; `{"status": "reconciled", "purged_interpretations": 3}` | AC14 |
| E128 | C3.2 | `reconcile-knowledge` with no argument; with a dataset ID and `--task-runs`; with a dataset ID and `--limit 2`; with `--task` | exit 2; no database connection | AC14 |
| E129 | C6.1 | `reconcile-knowledge <dataset_id> --actor <id>` | the installed output and effect | AC14 |
| E130 | C2.8 | runtime maintenance, `max_items` 2, 2 dataset copies and 3 support copies to purge | run 1: `purged_interpretations` 4, `remaining` true; run 2: 1, `remaining` false | AC14 |
| E131 | C2.8 | an expiry backlog and a dataset backlog that fill their bounds in each run | the support stage still purges its 2 copies in each run | AC14 |
| E132 | C6.4 | `reconcile_support_runs` raises `OperationalError`, `OSError` or `EvidenceError` in the runtime | the run is recorded with `succeeded` false; one failure is counted; the counts of the earlier stages stay | AC14 |
| E133 | C5.4 | the call sites of `runtime.py` against `CALL_RULES` | the new site has the rule `COUNTS`; no site is missing | AC14 |
| E134 | C6.4 | offline task with a selection policy and three ranked records; evidence root with mode 0500 before the first save | `failed`, `offline_input_unavailable`; selection `recorded`, `ranked_count` 3, each candidate with `not_collected_run_failed` | AC15 |
| E135 | C6.4 | as E134, the root becomes not writable before the second save | the first record stays collected; the other two have `not_collected_run_failed` | AC15 |
| E136 | C6.4 | live task with a selection policy, one post, evidence root with mode 0500 | `failed`, `offline_input_unavailable`; selection `recorded` with one omission; HTTP requests 1 | AC15 |
| E137 | C6.1 | as E134 with `payload_storage_unconfigured`; and an `OSError` in a task with no selection policy | the installed result of each case | AC15 |
| E138 | C6.4 | E136, and the process stops after the frontier commit and before the terminal commit; then `run_one` | `invalid_discovery_checkpoint`; HTTP requests 1 in total; cost operations 1 | AC15, AC16 |
| E139 | C3.7 | SQL adds `selection` to the checkpoint of a waiting live run in the phase `progress`; then `download`; then `start`; then with no phase | the stored failure code is `invalid_discovery_checkpoint`; no HTTP request and no new cost operation in the run after the change | AC16 |
| E140 | C3.7 | the added `selection` is null, `[]`, a string, a valid selection document | the same refusal | AC16 |
| E141 | C6.1 | a waiting live run in `progress` and in `download` with no `selection` member | the installed resume and result | AC16 |
| E142 | C2.9 | E139 with live discovery disabled | `waiting`, `live_discovery_disabled`; after it is enabled, the refusal of E139 | AC16 |
| E143 | C2.9 | the composite checkpoint of the detail step, which has `selection` and `supplementation_phase` | no refusal; the detail step runs | AC3, AC16 |
| E144 | C4.1 | each changed interface of AC1 to AC16 | the documents of AC17 state it | AC17 |
| E145 | C4.4 | `git grep` in active documents and `AGENTS.md` files for "are not reconciled by reconcile-knowledge", `acquisition_tasks.supplementation`, `ProfileSupplementation`, "Selective supplementation", "three stages" and `3 × ` with `max_items` | each hit is changed, or names the legacy column | AC17 |
| E146 | C4.6 | the installed-table count | the base count plus 3 in `docs/data-model.md` (107 when S23 and S24 are installed); one dictionary row for each new table | AC17 |
| E147 | C4.2 | the eight stop classes, the plan states and the CLI flags in `docs/tasks.md`, `docs/knowledge.md` and `docs/user-guide.md` | equal to the code sets | AC17 |
| E148 | C4.5 | each documented command with `--task-runs`, run as written on a test database | the stated output | AC17 |
| E149 | C5.1 | `BASELINE_DIGESTS`, `REGISTRY_VERSION` and each entry digest | unchanged | AC18 |
| E150 | C6.5 | a queued task and an active live schedule written by the base code | both run with no refusal | AC18 |
| E151 | C6.1 | the scope, `execution_digest` and proposal digest of one proposal at the base and after S27 | equal | AC18 |
| E152 | C6.1 | each case of `tests/test_supplementation.py` | the same HTTP requests, members, outcome, reason and allowance | AC18 |
| E153 | C6.1 | each test of `test_discovery_history.py`, `test_schedule_allowance.py`, `test_costs.py`, `test_live_discovery.py`, `test_live_schedules.py` and `test_task_events.py` | passes with no edit | AC18 |
| E154 | C5.3 | `git grep` for a writer of `acquisition_tasks.supplementation` and for `ProfileSupplementation` in `src/` | no writer; no class | AC1, AC10 |

### Parity rows for the retired task section

The base section is `[data-task-supplementation]` of `src/smi_review/static/client/tasks.mjs`.

| Item | Base section | New section | AC |
| --- | --- | --- | --- |
| P1 | title "Selective supplementation" / "선택적 보충" | title "Acquisition plan" / its KO text | AC12 |
| P2 | state, with its text and `data-value` | state of the detail step, with its text and `data-value` | AC12 |
| P3 | decision (`retrieve`, `stop`) | decision of the detail step, the same two texts | AC12 |
| P4 | reason: 18 owner texts and the shared texts of `TASK_CODE_TEXT` | reason of each step; each base text stays; four new texts | AC12 |
| P5 | current support count and available count | the same two counts for each step | AC12 |
| P6 | null document: no section | `fixture-json` task: no section; keyword task: the plan or its state text | AC12 |
| P7 | unreadable document: the unreadable text | unreadable plan, step or member: the unreadable text | AC12 |

The base section has no link, control or recovery step.

### Catalog classes that do not apply

- C1 not applicable: exact IDs and codes only; no text matching or indexing.
- C3.1, C3.4, C3.6, C3.8 to C3.10 not applicable: no parser, path, scanner or echo is added.
- C6.11 not applicable to pages: no page or route retires; P1 to P7 cover the section.
- C6.13 not applicable: no client reducer, timer, command or lease is added.
- C7.2 to C7.6 not applicable: no tool starts an external program.

## Interfaces touched

- `smi_tasks`: new package `plans/` (`AcquisitionPlan` with `migrate`, `prepare`, `execute_next`, `complete`, `read`, `check_steps`); `supplementation/__init__.py` (exports the two policy types only); `worker.py` (composition, the detail save failure); `store.py` (`migrate`, `read`); `status.py` (TR2 `plan`); `__init__.py` (export). No change of `contracts.py`, `schedules/`, `campaigns/`, `assistant/`, `runnable.py`, `progress.py` and `lineage/`.
- `smi_ingestion`: `runner.py` (AC15), `adapters/tiktok_keyword/__init__.py` (AC16), `cli.py` (AC14). No change of `adapters/capabilities.py`.
- `smi_knowledge`: `store.py` (`reconcile_support_runs`).
- `smi_runtime`: `runtime.py` (the fourth stage, one entry of `CALL_RULES`).
- `smi_review`: no route change; client `tasks.mjs` and `catalogs.mjs`. No new client module, asset, address or navigation entry.
- `/api/v1`: TR2 `GET /tasks/{task_id}` loses `supplementation` and gains `plan`. The tool `task.status` follows TR2.
- Tables: `acquisition_plans`, `acquisition_plan_steps`, `acquisition_plan_decisions`.
- CLI: `reconcile-knowledge --task-runs [--limit N]`.
- Code lists: plan reasons, stop classes, step states, avoidance reasons, step refusal codes, statement codes.
- Documents of AC17.

## Out of scope

- A new supplementary route, field, provider or poll (S28).
- A refresh of a stale field, selection by trend, a learned or generated value estimate, and a new threshold.
- An expansion rule, a second query or a second profile target in one approval.
- An agent tool, a browser command or a form for plan steps. A configuration key.
- A change of a capability entry, a cost rule, an approval rule or a schedule rule.
- A live provider call, a credential, a price or a readiness claim.
- The other S11 known issues (R2-C2, R2-C4, R2-C5, R1-C12, HG3, HG9).
- The reconciliation of other retained copies and projections (S41).

## Risk flags

- Migration/DDL: yes. Three new tables, additive. No change of an installed table and no backfill.
- Auth/secrets/credentials/live provider: no new gate, credential or provider path. The paid profile request keeps its gates and its request identity. Tests use simulated HTTP only.
- Public /api/v1 change: yes. One TR2 member is replaced; no route is added or removed.
- tools/check.py, CI, agent configuration, protected files: the `AGENTS.md` and `CLAUDE.md` pairs of AC17 (one new pair, nine changed files). No change to `tools/`, `conftest.py`, `pyproject.toml` or CI.
- Shared owner changes: the runner branch (E134 to E137), the keyword collector (E139 to E143), the knowledge owner (E114 to E126), the runtime maintenance (E130 to E133).
- Shared files with S22, S23 and S24: `catalogs.mjs`, `runtime.py`, `docs/data-model.md`, the `AGENTS.md` files of `smi_review`, `smi_review/static/client` and `smi_runtime`, and the table-count tests. S27 needs S23 and S24 at its base, or the coordinator gives the new counts.
- Expected product diff size: about 1,500 to 2,100 lines without tests.

### Existing tests that change

Found with `git grep` at `b2e9d5a8`; not run for this plan.

| Entry | Test | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_supplementation.py`: each assertion that reads `['supplementation']`, and the two T1 page texts of `test_http_human_approves_exact_profile_target_and_reads_actual_support` | the legacy document; "Selective supplementation" | the detail step of `['plan']`: the same reason, state, decision, estimate, age state and source outcome; "Acquisition plan"; the helpers do not change |
| T2 | `tests/test_pilot_configuration.py:487` | `result['supplementation']['reason']` | the reason of the detail step |
| T3 | `tests/test_source_selection_live.py:304,317` | reason and decision of the document | reason and state of the detail step |
| T4 | `tests/test_task_callers.py:44` | `'supplementation': None` | `'plan': None` |
| T5 | `tests/test_task_parity.py:34,186,284-322,383,391-424` | the fact name, the owner literal scan of `supplementation/__init__.py`, 18 reasons, 32 codes, five TR2 keys | the plan facts, the sets of `plans/codes.py`, 22 owner reasons, the shared codes and the TR2 keys of AC11 |
| T6 | `tests/test_task_reads_http.py:19` | the TR2 key `supplementation` | the TR2 key `plan` |
| T7 | `tests/test_task_status.py:197,548-625` | null `supplementation`; tampered documents; the five-key projection | null `plan`; the same tampered documents through the legacy read; the plan projection |
| T8 | `tests/client/tasks.test.mjs:60,309-354` | the stub key and the section texts | the stub key `plan` and the new section; each base text stays asserted |
| T9 | `tests/h3_registry_scan.py:77` | the cost consumer `src/smi_tasks/supplementation/__init__.py` | the module of `src/smi_tasks/plans/` that emits the cost codes |
| T10 | `tests/test_runtime_tick.py:500-525` and the stub owner `knowledge` of the class test | `CALL_SITES`; `reconcile=0` | adds `knowledge.reconcile_support_runs` with `COUNTS`; the stub adds `reconcile_support_runs=0` |
| T11 | `tests/test_runtime_maintenance.py:126-137` | the stub `_knowledge_spy` has `reconcile` only | the stub adds `reconcile_support_runs` that gives 0; no assertion changes |
| T12 | `tests/test_runtime_docs.py:24,88,89,110` | the known-gap sentence is present in two files; `3 × ` with `max_items` | the sentence is absent from both files and the new sentence is present; `4 × ` with `max_items` |
| T13 | `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268,1836`, `tests/test_s20_docs.py:138` (coord line), `tests/test_s21_docs.py:96`, `tests/test_s22_docs.py:103` (coord) | the installed-table count of the base (104 after S24) | the base count plus 3 (107) |

No assertion becomes weaker. The two sentences of T12 change because the gap that they state is closed.
