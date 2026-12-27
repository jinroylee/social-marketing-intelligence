# S27 contract

Lane: full (ticket size L, migration, public /api/v1 change, protected AGENTS.md files).

Status: plan with decisions. The decisions of `reviews/S27-constraints.md` (S27-Q0 to S27-Q16, D6 and the gap decisions S27-G1 to S27-G31) and the gap table of `reviews/S27-contract-gaps.md` are part of the rules below. "(G<n>)" names the gap that a rule or a row settles. Three points are open: GM1 (entries T14 to T16 and the added line of T8), GM2 (AC5, unfinished earlier work) and GM3 (AC10, state of an imported broad step). The rules below hold the recommended option of each.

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
- **Legal moves** of a step: `planned` to `selected` or `stopped`; `selected` to `returned`, `completed` or `stopped`; `returned` to `completed` or `stopped`. Each other pair of two different states is illegal. The insert of a step by `prepare` is not a move. A step with a stored state that is not readable can move only to `stopped`.
- **Transaction phases** (the names that `before_commit` gets): `prepare` writes in the installed phase `discovery_decision`; `plan_selection` writes the result of the broad step and reads the support for the detail checks; `plan_decision` writes the detail state `selected`, `returned` or `stopped`; `plan_permission` reads the support again before a dispatch; `plan_result` is the write of `complete`; `plan_save_failed` is the write after a failed payload save of the detail response; a failed end of the task writes the steps in the installed phase `completion`. No plan transaction has the name `cost_dispatch`, `cost_settlement`, `evidence` or `canonical`.
- **Broad input complete**: the saved run checkpoint has `supplementation_phase` with the value `select`, or the run has a complete input. This fact and the step state, not the issue list of the report, tell if the broad step got its input.
- **Finished earlier task**: another task of the workspace that is terminal and has a committed publication.
- **Provider handle**: a snapshot ID or an operation ID of a provider. The account handle inside the approved profile URL is a part of the human scope and is not a provider handle.
- **Reason codes** of the plan owner: the 18 installed reasons of the nickname fill (`approved_profile_not_discovered`, `awaiting_mapping`, `capability_unavailable`, `field_already_supported`, `field_observed`, `field_still_unknown`, `insufficient_information_value`, `knowledge_scan_limit`, `knowledge_support_unavailable`, `primary_source_failure`, `prior_support_scan_limit`, `profile_supplementation_authorization_required`, `profile_target_not_approved`, `shared_cost_configuration_required`, `source_failure`, `source_support_unavailable`, `unchanged_evidence`, `valuable_missing_field`) and four new reasons: `approved_scope`, `broad_sample_collected`, `broad_step_not_executed`, `broad_source_failure`.
- **Shared reason codes**: the discovery history reasons `unchanged_fresh_published` and `prior_support_unavailable`, `processing_not_permitted`, the run limit codes, the live gate codes and the cost codes. A step stores the code of the owner that made it.
- **Stop classes** (closed set of eight; the spec names the first seven, and S27 adds `source_failed`): `sufficient_fresh`, `low_marginal_value`, `capability_unavailable`, `policy_denied`, `hard_bound_exhausted`, `monetary_refusal`, `response_unknown`, `source_failed`.
- **Source outcomes** of the detail step: the installed values `provider_operation_ambiguous`, `provider_pending_unresumed`, `response_byte_bound_reached` and `source_http_failure`, and the new values `evidence_not_saved` and `response_not_eligible`.
- **Capture age state** of one support member: `fresh` (the capture time is known, not later than the worker clock, and at most `max_capture_age_seconds` old), `stale` (known and older) or `unknown` (null or later than the worker clock).
- **Support runs**: rows of `knowledge_runs` with `dataset_id` NULL. **Copy**: a row of `knowledge_assertions` with a value or an excerpt.
- **Fakes**: `boundary(monkeypatch, replies)`, `configured`, `target` and `profile` of `tests/test_supplementation.py`; `SimulatedSource`, `history_setup` and `run` of `tests/test_discovery_history.py`; the installed `KeywordFixtureCollector`; the keyword schedule helpers of `tests/test_schedules.py` and `tests/test_live_schedules.py`. New helpers go in the new file `tests/s27_support.py`. No test calls a live provider.

## Acceptance criteria

### AC1 — Plan storage (S27 §Owners, §Data)

- `AcquisitionPlan.migrate()` creates three tables additively. `AcquisitionTasks.migrate` calls it. A second call changes nothing.
  - `acquisition_plans`: `id` UUID PK, `workspace_id`, `task_id` FK, `revision` integer (1 or more), `method_version`, `scope_digest`, `capability` JSONB, `selection_policy` JSONB nullable, `value_policy` JSONB nullable, `recorded_by`, `actor_kind` (`automation`), `created_at`, UNIQUE `(task_id, revision)`.
  - `acquisition_plan_steps`: `plan_id` FK, `number` (1 or 2), `kind`, `route`, `purpose`, `field` nullable, `target` JSONB nullable, `state`, `reason` (null only for `planned`), `stop_class` nullable, `source_outcome` nullable, `field_state` nullable (`observed`, `not_returned`, `unavailable`), `estimate` JSONB, `bounds` JSONB nullable, `avoidance` JSONB nullable, `support` JSONB, `operation_id` nullable, `updated_at`, PK `(plan_id, number)`. A CHECK holds the closed sets of `kind`, `state`, `stop_class` and `field_state`. `bounds` is null only for an imported detail step.
  - `acquisition_plan_decisions`: `plan_id`, `step_number`, `state`, `reason` (null only for `planned`), `stop_class` nullable, `source_outcome` nullable, `estimate` JSONB, `avoidance` JSONB nullable, `bounds` JSONB nullable, `support` JSONB, `operation_id` nullable, `recorded_at`, PK `(plan_id, step_number, state)`, FK to the step.
- `scope_digest` is the `execution_digest` of the task scope. `capability`, `selection_policy` and `value_policy` are exact copies of the pinned members `capability`, `selection_policy` and `supplementation_policy` of the scope, or null when the scope has none.
- The three tables use `CREATE TABLE IF NOT EXISTS`. `smi_tasks.plans` imports neither `smi_tasks.store` nor `smi_tasks.worker`. (G41)
- One task has one plan with `revision` 1. `src/smi_tasks/plans/store.py` is the only product file that writes the three tables, and it has no `UPDATE` and no `DELETE` of `acquisition_plans` or `acquisition_plan_decisions`.
- `prepare` adds one decision row for each step, with the state that the step has after `prepare`. Each later move adds one decision row in the same transaction. (G10)
- The first writer wins. The decision insert is `ON CONFLICT DO NOTHING`, and the step row changes only when that insert wrote a row. A write of a state that the step already had, and an illegal move, write nothing and raise nothing. (G9)
- `support` is `{basis, matched, collected}`, three lists of exact references of at most 100 each. `basis` is the broad support that the detail step reopens, `matched` holds the members of AC5 and `collected` holds the references that the step collected. A list with no member is `[]`. (G13)
- `created_at`, `updated_at` and `recorded_at` are the database `now()`. The worker clock is only for the capture age. (G31)
- No table of this owner holds a source text, a nickname value, a provider handle, a credential or an amount of money. The approved target is a copy of the human scope.
- No installed table changes. `acquisition_tasks.supplementation` stays, and no product code writes it. It is NULL for each new task in each state. (G42)

### AC2 — Prepare (S27 §Owners, S27-A01)

- `prepare(execution, attempt, *, now, connection)` runs in the transaction in which the worker records the discovery decision, on the `TaskExecution` connection, after the capability check and the execution digest check. It returns the plan. A second call returns the saved plan and writes nothing.
- A plan has exactly the steps of the definitions: one broad step, and the detail step when the scope has a `supplementation_policy`. A scope gives the same steps in each run. No model, form, source value or handle adds or changes a step.
- After `prepare`, the broad step is `selected` with `approved_scope` when the discovery decision is `retrieve`. When the decision is `skip`, the broad step is `stopped` with the discovery history reason, and the detail step is `stopped` with `broad_step_not_executed`.
- When the decision is `skip` and the scope has no target, the reason of the detail step is `broad_step_not_executed`. (G11)
- A detail step with no target is `stopped` with `profile_target_not_approved` in the same transaction when the decision is `retrieve`. The primary collection does not change.
- A task that ends before its run starts (`source_capability_changed`, `task_configuration_changed`) has no plan.

### AC3 — Execute the next step (S27 §Owners, §Invariants, S27-A01)

- `execute_next(manifest, checkpoint, limits)` executes one collection call of the first step that is not terminal. The ingestion runner calls it as the collector of the task. A step never starts before each step with a lower number is terminal.
- After the canonical commit of the broad evidence, the next call of `execute_next` writes the terminal state of the broad step in the phase `plan_selection`. The detail state `selected` commits after it, in the phase `plan_decision`. (G4)
- The detail step starts only after the canonical commit of the broad evidence. It makes at most one HTTP request for one profile. It stays in the original run, attempt, publication and receipt.
- The run checkpoint keeps its installed keys (`primary`, `supplementation_phase`, `selection`, `phase`, `position`).
- `bounds` of a step is `{basis, requests, pages, records, bytes, charge_units, charge_basis}`. (G12)
  - For the broad step, and for the detail step before it is `selected`, `basis` is `task_limit` and the four counts are the hard limits of the task.
  - For the detail step from `selected`, `basis` is `original_run_remaining`, and the counts are one request, one page, one record and the remaining bytes, each not above the remaining run limit.
  - `charge_units` is the `max_units` of the cost route binding as text, and `charge_basis` is `operator_declared_commitment_final_charge_unknown`. Both are null with no binding and for a detail step that was not `selected`.
- `execute_next` keeps the I/O outside each transaction and checks the runtime, source, support and cost gates again before each dispatch.
- `complete(report)` records the result of each step that is not terminal, after a run that does not wait.
- The broad step is `completed` with `broad_sample_collected` when the broad input is complete and no broad record failed. Else it is `stopped` with the first of: the first limit code in the issue order of the report; `processing_not_permitted` when the report has this issue; `broad_source_failure`. The same rule applies in the phase `plan_selection`. (G5, G6)
- When the broad input is complete and a limit of the run ends the run before the detail step, the broad step is `completed` and the detail step is `stopped` with the limit code. When a limit ends the run before the broad input is complete, both steps are `stopped` with the limit code. (G5)
- At `returned`, the detail step stores `field_state`: the state that the nickname mapper gives for the response, or null when the mapper refuses the response. `complete` gives `completed` with `field_observed` for `observed`, `completed` with `field_still_unknown` for `not_returned` and `unavailable`, and `stopped` with `source_failure` and `response_not_eligible` for null. The current availability of the observation does not change this result. (G14)
- `support.collected` of a completed step holds the exact references that the step collected.
- A task that ends `failed` through `_finish` moves each step that is not terminal to `stopped` in the same transaction: the broad step with `broad_source_failure`, the detail step with `primary_source_failure`, both with the class `source_failed`. A terminal step does not change. The task keeps its own failure code. (G3)
- After `complete`, and on each terminal task that has a plan, each step is `completed` or `stopped`.
- A broad reply with no record is a complete broad input: the run ends `completed`, the broad step is `completed`, the detail step stops with `approved_profile_not_discovered`, and the task ends `no_usable_update` with no failure code.
- The detail reason is `approved_profile_not_discovered` when the run has no support member and no member is unavailable, also when the broad reply has a record outside the window or for another account. It is `source_support_unavailable` only when a member exists and is denied. (G7)
- Before a dispatch, `execute_next` reads the step row with the tolerant decoder. A detail row that is not readable stops the detail step with `source_support_unavailable` and no request. A broad row or a plan row that is not readable gives the run issue `incomplete_input` and no request. No damaged row raises out of `run_one`. (G39)

### AC4 — Value estimate and stop reasons (S27 §Scope, §Invariants, S27-A03)

- `estimate` is `{basis, policy_version, expected, minimum, marginal}`. For the detail step, `basis` is `operator_points`, `expected` and `minimum` are the integers of the pinned policy, and `marginal` is null until the information value check runs. The check sets it to `expected`. A stop with `field_already_supported` or `unchanged_evidence` sets it to 0. Each other stop keeps the value that the step has. (G12) For the broad step, `basis` is `human_approved_scope` and each other member is null.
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
- One function of `plans/codes.py` gives the class from the reason, the age state and the source outcome. The store and the read call it. At write time, a reason with no entry and `source_failure` with no outcome raise. At read time, `source_failure` with a null or unknown outcome has the class `source_failed`, and each other reason with no entry gives the unreadable marker for the reason and the class. A read does not raise. A test proves an entry for each producer code. (G8)
- A waiting task keeps its broad step `selected`. The read gives the class of the code that holds the task (AC11).

### AC5 — Avoidance across routes (S27 §Owners, §Failure, S27-A03)

- Before the detail step is selected, the plan owner compares the retained support of the field from each route: the members of the bounded knowledge search for the native ID, the support of the 100 newest earlier tasks with the same approved target, and the support of the current run. Two targets are the same when their `native_id` strings are equal. The profile URL is not compared. (G19)
- A member **matches** only when the platform `tiktok`, the namespace `tiktok:public`, the kind `account`, the native ID string and the field `nickname` are equal, the field state is `observed`, the support is available for `process`, and its derivation is current. The comparison is an exact string comparison. There is no case folding, no Unicode folding, no trim and no removal of a leading zero. A URL, a handle, a nickname or an equal native number in another namespace never makes a match. (G20)
- Support of an earlier task can match only when that task is a finished earlier task, or when the member is in the knowledge search. A member of an unfinished earlier task (in progress, `failed`, or with no committed publication) that has the exact identity and field counts in `unavailable`. No other member of an unfinished earlier task counts. (G18)
- An unfinished member is never reused, and it alone does not stop the detail step. A member that the support owner denies stops the step with `source_support_unavailable`. (GM2, open)
- `avoidance` is `{matched, other_namespace, unavailable, superseded, reusable, reason}`: four counts of distinct observations, a boolean and a code. `other_namespace` counts retained members of the knowledge search and of finished earlier tasks that have an entity with the platform `tiktok`, the kind `account` and an equal native ID text in another namespace. A post, another platform and another text form of the ID count nowhere. `unavailable` counts the members that the support owner denies and the unfinished members. `superseded` counts members with the exact identity and field whose derivation is not current. The support of the current run counts only in `matched`. The reason is the first that applies: `support_withdrawn` (a member that the support owner denies), `fresh_support`, `capture_stale`, `capture_unknown`, `support_superseded`, `namespace_differs`, `no_support`. For a set of matches, one `fresh` member gives `fresh_support`, else one `stale` member gives `capture_stale`, else `capture_unknown`.
- `reusable` is true only for `fresh_support`. A capture that is unknown or stale, incomplete earlier work, a superseded derivation (a changed mapper or processing revision) and withdrawn support give false.
- A match with the reason `capture_stale` or `capture_unknown` still stops the step with `field_already_supported`: the pinned policy fills a missing field and refreshes no field. No source call follows.
- A match that the knowledge search returns is not hidden by the limit of 100 earlier tasks. The scan limit applies only when no member matches. (S27-D5)
- `support.matched` of the step then holds the references of the matching members, at most 100 in the order of the observation ID. A reference gives no publication or receipt to the task.
- `avoidance` is null until the comparison runs: for the broad step, and for a detail step that stops with `profile_target_not_approved`, `broad_step_not_executed`, `primary_source_failure` or a run limit code. (G12)
- No comparison writes a source row, a canonical row, a capture time or a namespace. The capture time of a member is the time of its source and never the time of an import, a publication or a match.
- The avoidance of the broad step stays the installed `DiscoveryHistory` decision, with its installed identity (route and exact query) and reasons.

### AC6 — Step authority (S27 §Owners, §UI, §Invariants, S27-A02)

- `check_steps(task_id, steps, actor)` compares a proposed list of 1 or 2 steps with the immutable scope of a planned task of the workspace. It writes no row, makes no source call and starts no cost operation. It returns `{status, steps: [{number, reasons}]}`.
- A proposed step has exactly the keys `kind`, `route`, `query`, `subject_ids`, `published_from`, `published_before`, `field`, `target` and `limits`. A value that does not apply to the kind is null. `limits` has the four members of `RunLimits`.
- `query`, `route`, `field` and the two members of `target` are compared as exact strings. `subject_ids` is compared as a list in the order of the scope. `published_from` and `published_before` are compared as instants. `limits` of each step is compared with the limits of the task. A detail step with a null target is equal to a plan step that has a null target. (G29)
- Each actor of the workspace (`human` or `automation`, the two kinds of `ActorContext`) can call the method. (G30)
- `status` is `authorized` when each step is equal to the approved scope and no limit is above the limit of the task. Else it is `successor_required`, and each step has its sorted reasons from the closed set `step_route_not_approved`, `step_query_not_approved`, `step_subject_not_approved`, `step_window_not_approved`, `step_field_not_approved`, `step_identity_not_approved`, `step_limit_exceeded`.
- A list with a wrong shape, a wrong type, an unknown key, an unknown `kind`, a time that is not an ISO time with an offset, more than 2 steps or two steps of one kind raises `invalid_acquisition_plan_steps`. An unknown task, a task of another workspace, a task with no plan method and a task with a scope that is not readable raise `acquisition_plan_not_available`.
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
- A run limit that ends the run, and a run issue, keep the installed outcome and failure code: `partial_update` with the limit code or with the code of the first issue. `supplementary_source_failure` applies only when the report has no issue. (S27-D5)
- When `runner.resume` raises an `OSError`, the detail step is `returned` and no profile observation of the run is saved, the worker stops the detail step with `source_failure` and the source outcome `evidence_not_saved`, advances the run with `complete=True`, finishes the run, builds the report with `runner.inspect` and continues to the publication. The operation ID and its commitment stay, and the response is not requested again. (G2)
- Each other `OSError` of `runner.resume` goes to the installed failure path after the frontier of AC15. (G2)
- A withdrawal of a collected member before the publication keeps the installed result: the task ends `failed` with `publication_support_unavailable`.
- One plan that completes both steps gives one publication with the broad member and one supplementary member, each with its own namespace, mapper and capture time.
- Support that the detail step compared but did not collect never enters the publication of the task. A run with no new broad support gives `no_usable_update` and no publication.

### AC9 — Bounds, day cap and cost scope (S27 §Invariants, S27-A04)

- The sum of the requests, pages, records and bytes of all steps stays within the limits of the task. A detail step never resets a counter.
- Each dispatch of each step has its own admission in the one shared cost scope. The profile route and the broad route must have the same scope.
- Concurrent tasks never pass the ceiling of the scope or the daily cap of new posts. The cap counts new posts of the broad step only. A detail step uses no daily post. A scheduled task has no profile target, so its detail step stops in `prepare`.
- A refused admission makes no HTTP request.
- Two tasks with the same target that run at the same time can each pay for one profile request. No lock joins them. The ceiling of the cost scope bounds the spend. (G21)

### AC10 — Legacy documents and work in progress (S27 §Data)

- The migration writes no plan for an existing task and does not change `acquisition_tasks.supplementation`.
- A terminal task with a legacy document reads as a plan with the state `legacy` and the method `missing-nickname-v1`. Its one step has number 2 and the saved state, reason and policy. Its `decision` comes from its state by the rule of AC11; the saved decision is not read. (S27-D6) The class comes from the function of AC4. The broad step is not invented.
- A task that is not terminal and has no plan gets its plan at its next execution. A task whose attempt has `publication_support` gets no plan. After its end it reads `legacy` or `not_recorded`. (G15)
- When the task has a legacy document, `prepare` imports it. The document does not change, and later changes go only to the plan. (G15, G16)
  - The broad step is `completed` with `broad_sample_collected` and has two decision rows, `selected` and `completed`, with the import time as `recorded_at`. This applies when the broad input is complete. Else the broad step is `selected` with `approved_scope` and one decision row. (GM3, open)
  - The detail step has the saved state, reason, `source_outcome` and `operation_id`, and one decision row for that state with the saved `decided_at` as `recorded_at`. `basis` and `support` of the document give `support.basis` and `support.collected`.
  - `estimate` comes from `policy` and `checks`. `marginal` is `expected` for `selected` and `returned`, and null for each other state. `bounds` and `avoidance` are null. The class of a stopped step comes from the function of AC4.
  - An imported `returned` step has a null `field_state`. `complete` then reads the nickname state of the saved observation. An observation that is denied stops the step with `source_support_unavailable`.
  - A damaged document gives the detail step `stopped` with `source_support_unavailable`.
- The rows of tasks from before S27 come from recorded samples in `tests/fixtures/s27/`. A recorder writes them with the code of the base commit before the first product edit: the task, attempt, run, checkpoint, observation, legacy document and cost operation rows. The fixture holds the base commit SHA, and a test holds the SHA-256 of each file.
- A terminal planned task with no plan and no legacy document reads with the state `not_recorded`.

### AC11 — Reads (S27 §Owners, §UI)

- `AcquisitionPlan.read(task_id, actor, *, connection=None)` returns null for a `fixture-json` task, else `{state, method_version, revision, scope_digest, capability, selection_policy, value_policy, created_at, steps, decisions}`. `state` is `recorded`, `not_started` (a task that is not terminal and has no plan), `legacy`, `not_recorded` or `unreadable`. (G17)
- A read writes no row, except the lifecycle purge that the support owner does when a read finds a retention loss. (G25)
- The plan, its steps and its decisions of one read come from one database snapshot. (G22)
- `AcquisitionTasks.read` and TR2 have the member `plan`. They have no member `supplementation`.
- TR2 `plan` is null or `{state, method_version, revision, value_policy_version, steps, result_statement}`. `value_policy_version` is null when the plan has no detail step, also when the scope has a `supplementation_policy`. (G38) A step has exactly `number`, `kind`, `route`, `purpose`, `field`, `namespace`, `state`, `decision`, `reason`, `stop_class`, `source_outcome`, `estimate`, `bounds`, `avoidance`, `support_count`, `available_count`, `decided_at`. `decision` is `stop` for a stopped step, null for a planned step and `retrieve` for each other state, also for the step of a legacy plan (S27-D6). `decided_at` is the `recorded_at` of the decision row of the current state. `namespace` is `tiktok:public` for the detail step and null for the broad step.
- TR2 shows no target URL, no native ID, no operation ID, no support ID and no provider handle. The link to the approved proposal stays the installed one.
- When a task waits, the broad step of `read` and TR2 has the code that holds the task as `reason`, and the class of that code. The codes `provider_pending` and `provider_retry_not_due` have the class null. A code that is not known or not readable gives the reason `unclassified_wait` and the class null. The stored step does not change. The next execution ends this projection. (G26)
- `support_count` and `available_count` count `support.collected` when it has a member, else `support.matched`, else `support.basis`. They come from the current support owner. A withdrawal after the task changes `available_count` and not the saved state.
- A stored value that is not readable (a wrong type, an unknown code, a number outside its bound, a time that Python cannot hold, a value nested too deep) gives `{state: "unreadable", code: "task_value_unreadable"}` for the smallest member that holds it: the plan, a step or a step member. The other members and the task stay readable. No damaged value gives an exception or a 503.
- The member `support` of one step is unreadable when it has more than 100 entries, a repeated observation, a reference that the workspace does not have, or an ID that is not a UUID. The two counts of this step are then unreadable. The same rule applies to a decision row and to the legacy document. (G23)
- A damaged plan does not stop `AcquisitionTasks.resolve_cost_attribution` or a progress notification of the worker. (G24)
- `result_statement` is null before the task is terminal and for each plan state other than `recorded`. Else it has exactly the ten keys `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness` and `limits`, each `{code, data}`:

| Item | Code | Data |
| --- | --- | --- |
| `decision` | `plan_completed` when each step is `completed`, else `plan_stopped` | the state and the stop class of each step |
| `population` | `approved_query_sample` | the route and the count of subjects |
| `market_coverage` | `unknown` | `{}` |
| `source_coverage` | `bounded_sample` | the requests used, the returned records and the published members of the task coverage |
| `time_window` | `publication_window` | the two times of the scope |
| `method_versions` | `registered` | the plan method, the capability registry version, the selection policy version and the value policy version (null when the plan has no detail step) |
| `evidence` | `support_counts` | the sums of `support_count` and `available_count` |
| `uncertainty` | `estimate_not_measurement` | `{}` |
| `freshness` | `fresh_support`, `capture_stale`, `capture_unknown` or `not_compared` | `{}` |
| `limits` | `hard_limits` | the four limits of the task |

- No route is new. TR2 stays source-free, and the tool `task.status` gives the same body.

### AC12 — Task screen (S27 §UI)

- The task screen T1 shows the section "Acquisition plan" (`[data-task-plan]`) in place of the section "Selective supplementation". It shows the method, each step in order, and the ten items of the statement.
- The section is at the place of the retired section, after the daily allowance. Its attributes are (G37):
  - `data-plan-state` on the section holds the plan state.
  - `[data-plan-step="1"]` and `[data-plan-step="2"]` are the steps.
  - `[data-plan-field="<name>"]` in a step is one member, with the TR2 name of the member. The order is that of the next rule. A count of `avoidance`, a member of `estimate` and a member of `bounds` have the name `<member>.<key>`.
  - `[data-plan-statement="<item>"]` is one item of the statement, in the order of AC11.
- The section shows for each keyword task: offline, live, queued, running and terminal.
- A step shows its kind, route, field, purpose, state, decision, reason, stop class, estimate with the text that it is an operator estimate, bounds with the text that the final charge is unknown, avoidance counts, support count and available count.
- Each value shows through `taskDisplay` with its leaf in `TASK_DISPLAY` and a `task.plan*` key in EN and KO. These value sets have a text for each value in both languages (G36): kind (2), purpose (2), field (1), route (3 installed names), namespace (1), plan state (5), step state (5), decision (2), reason, stop class (8), source outcome (6), estimate basis (2), bounds basis (2), charge basis (1), avoidance reason (7), statement code and each coded data leaf. A route name that is not installed shows the installed unknown text and keeps its `data-value`. An unknown code shows the installed unknown text, and a damaged value shows the unreadable text.
- The texts of `broad_source_failure` and `primary_source_failure` say that the step did not finish. They do not say that the source failed. (G3)
- The states `not_started`, `not_recorded` and `legacy` each have a text. The text of `not_started` says that the plan starts at the next run of the worker. A null plan shows no section.
- The view uses the installed freshness view and TR2 read of T1. S27 adds no timer, no command, no reducer, no lease and no client module.
- Each fact of the retired section has its place in the new section (rows P1 to P7).

### AC13 — Reconcile task-built knowledge runs (S27 §Scope, S27-A05)

- `KnowledgeStore.reconcile_support_runs(actor, *, include_synthetic=False, limit=None)` purges each copy of a support run of the workspace whose observation no longer permits retention. It returns the number of purged copies.
- The method reads the current policy through `IngestedEvidence.validity`, in pages of at most 500 observations in the order of the observation ID, one transaction for each page. It reads each page until the limit is used or no copy is left. A copy that is behind any number of permitted copies is reached.
- The pair of a copy is its observation ID and the derivation ID in the support of its run. Before the call of `validity`, the method removes the pairs with no source row or derivation row, and the synthetic pairs when `include_synthetic` is false. A removed pair purges nothing and does not stop the other pairs of its page. (G32)
- A purge sets `value` and `excerpt` to NULL and `support_state` to `withdrawn`, with the installed lock order: source rows first, then the copies in the order of their ID. A purged copy never returns.
- `limit` is null or an integer of 1 or more (not a boolean), else `invalid_maintenance_limit`. At most `limit` copies change in one call.
- Without `include_synthetic`, the method reads and changes no synthetic observation. A denial of `process` or `display` alone and a policy that is not readable purge nothing.
- The lineage of the run (ID, support, catalog, method, producer) and the publication membership stay.
- `reconcile(dataset_id, ...)` does not change.

### AC14 — Command line and continuous maintenance (S27 §Scope, S27-A05)

- `smi-ingest reconcile-knowledge` takes exactly one of the installed argument `dataset_id` and the new flag `--task-runs`. Both or neither give exit code 2 before any database use. `--limit N` works only with `--task-runs`, and N is a decimal integer from 1 to 10,000. Each other value gives exit code 2 before any database use. The subcommand accepts no abbreviated flag. An empty text as `dataset_id` counts as a dataset ID. (G34) The output is `{"status": "reconciled", "purged_interpretations": N}`. The call with `dataset_id` does not change.
- The maintenance component of the runtime gets a fourth stage after the dataset stage: one call `knowledge.reconcile_support_runs(actor, include_synthetic=True, limit=max_items)`, with its own bound. One maintenance run changes at most 4 × `max_items` items.
- The count of the stage is added to `purged_interpretations`. `remaining` is true when any of the four stages used its whole bound. Each stage has its own counter for this rule. The fourth stage runs also when there is no dataset and when the dataset stage used its bound. (G33) `datasets_reconciled` and `dataset_cursor` keep their meaning. No runtime table or health key changes.
- The new call has an entry in `CALL_RULES` with the rule `COUNTS`.

### AC15 — D6: a failed payload save keeps the frontier (S11-R2-C1)

- When `EvidenceStore.save` raises an `OSError` in `IngestionRunner.resume`, the runner advances the run to `batch.frontier` in the failed-save transaction (when the batch has a frontier) and raises the same error again. It adds no issue row for the error.
- The rule holds for the first save and each later save, on the offline and the live keyword route. The task then ends `failed` with `offline_input_unavailable`, its selection is `recorded`, and each ranked candidate that was not collected has the omission `not_collected_run_failed`.
- The `EvidenceError` branch does not change.

### AC16 — D6: a live checkpoint with a selection is refused (S11-R2-C3)

- `TikTokKeywordCollector.check_checkpoint(checkpoint)` raises `invalid_discovery_checkpoint` for a checkpoint that has a member `selection` and the phase `start`, `progress` or `download`, or no phase. (G1)
- The order before a live keyword dispatch is: the gates of `require_available` (runtime, source policy, cost configuration), `check_checkpoint`, the `not_before` check, the daily cap, the cost admission, the HTTP request. `_ControlledCollector.collect` and `TikTokKeywordCollector.collect` both use this order. The `not_before` check moves out of `require_available` into a method that both call after `check_checkpoint`. (G1, G28)
- A refused checkpoint starts no cost operation.
- `invalid_discovery_checkpoint` is a member of `lineage.TASK_FAILURE_CODES` and thus of the runtime stored reasons. The catalogs have `task.code.`, `discovery.runtimeReason.` and `monitoring.storedReason.` texts for it in EN and KO. (G27)
- The presence of the member decides, also for null and each other value.
- After AC15 on the live route, a resume of the run finds this checkpoint and makes no second paid request.

### AC17 — Documentation (S27 §Data)

- New `docs/adr/0028-finite-acquisition-plans.md`. ADR 0016 gets a line that names ADR 0028 for the storage and the public path, and its authority rules stay.
- Changed documents: `docs/tasks.md` (a new section "Acquisition plans"; the section "One missing profile nickname" keeps its heading and its anchor and loses the storage text; the known gap of the runtime section names the command `smi-ingest reconcile-knowledge --task-runs [--limit N]`), `docs/source-integrations.md`, `docs/costs.md`, `docs/architecture.md`, `docs/data-model.md` (three tables, the table count, the legacy column), `docs/knowledge.md`, `docs/development.md`, `docs/user-guide.md`, `docs/local-review.md` (TR2 and T1), `docs/roadmap.md`, `docs/functional-requirements.md`.
- `AGENTS.md`: new pair `src/smi_tasks/plans/`; changed `smi_tasks`, `smi_tasks/supplementation`, `smi_tasks/discovery`, `smi_ingestion`, `smi_ingestion/adapters/tiktok_keyword`, `smi_knowledge`, `smi_runtime`, `smi_review`, `smi_review/static/client`.
- No active document says that task-built knowledge runs are not reconciled. The documents state that the value is an operator estimate, that trend stays deferred, that no live readiness is established, that two tasks with one target at the same time can each pay for one request inside the ceiling, and that the bound of a maintenance run is 4 × `max_items`.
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
| E1 | C6.5 | `migrate` on a database with tasks from before S27 (the three tables dropped), two times | three new empty tables; each installed row is byte-equal; the second call changes nothing | AC1, AC10 |
| E2 | C8.2 | live task with `target()`, replies `post()` and `profile()` | plan revision 1, method `broad-detail-plan-v1`, `scope_digest` equal to `scope.execution_digest`, steps 1 `broad` and 2 `detail` | AC1, AC2 |
| E3 | C8.1 | the decision rows of E2 | broad: `selected`, `completed`; detail: `planned`, `selected`, `returned`, `completed`; six rows, the reason is null only for `planned` | AC1 |
| E4 | C6.1 | offline keyword task with `SimulatedSource`, no supplementation policy | one broad step; `completed`, `broad_sample_collected`; no detail step | AC2, AC3 |
| E5 | C6.1 | `fixture-json` campaign task | no plan row; `read(...)['plan']` null; TR2 `plan` null | AC2, AC11 |
| E6 | C2.9 | live scheduled task, route with `SupplementationPolicy()`, no target | decision rows: broad `selected`, `completed`; detail `stopped`; detail `profile_target_not_approved`, `policy_denied`; one HTTP request; outcome `usable_update` | AC2, AC4 |
| E7 | C6.10 | `prepare` two times on one execution of E2 (G10) | the same plan ID; one plan row; the decision rows stay broad `selected` and detail `planned` | AC2 |
| E8 | C6.9 | two workers call `run_one` for one queued task at a barrier | one plan row; one worker gets the installed held result | AC2, AC7 |
| E9 | C6.3 | queued task with a changed capability entry digest | `source_capability_changed`; no plan row; plan state `not_recorded` | AC2, AC11 |
| E10 | C6.3 | queued task with an edited scope | `task_configuration_changed`; no plan row; no HTTP request | AC2 |
| E11 | C2.9 | offline task with a fresh complete earlier retrieval | one decision row, broad `stopped`; `unchanged_fresh_published`, `sufficient_fresh`; collector calls 0; cost operations 0 | AC2, AC4 |
| E12 | C2.9 | live task with a target after a withdrawal of an earlier capture of the same query | two decision rows, broad `stopped` and detail `stopped`; broad `prior_support_unavailable`, `policy_denied`; detail `broad_step_not_executed`, `policy_denied`; HTTP requests 0 | AC2, AC4 |
| E13 | C8.2 | E2, the HTTP requests | 2; the second body is `{'input': [{'url': 'https://www.tiktok.com/@example'}], 'limit_per_input': 1, 'custom_output_fields': 'id\|account_id\|url\|nickname'}` | AC3 |
| E14 | C8.2 | E2, the publication | 1 publication, 2 members; namespaces `brightdata:tiktok-posts` and `tiktok:public`; `captured_at` null for the second | AC3, AC8 |
| E15 | C2.2 | E2 with the default limits, `bounds` of the two steps | broad: `basis` `task_limit` and the four task limits; detail: `basis` `original_run_remaining`, requests 1, pages 1, records 1, bytes = `max_bytes` minus the used bytes; `charge_units` `'1'` | AC3 |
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
| E54 | C2.8 | the matching earlier task is number 100 (E53 is the scan-limit test) | `field_already_supported` | AC5 |
| E55 | C2.8 | the knowledge search reaches its result limit with no match | `knowledge_scan_limit`, `hard_bound_exhausted` | AC4, AC5 |
| E56 | C8.2 | the rows of `source_observations`, `canonical_entities` and `field_assertions` before and after E42 to E49 comparisons | no row of the compared support changes; `captured_at` is equal | AC5 |
| E57 | C8.2 | two matches: one stale, one unknown; then one fresh and one unknown | `capture_stale`; `fresh_support` | AC5 |
| E58 | C6.7 | `check_steps` with the exact steps of E2 | `authorized`; each `reasons` empty; row counts of each table unchanged | AC6 |
| E59 | C8.2 | a step with another subject; another query; another window start | `successor_required` with `step_subject_not_approved`; `step_query_not_approved`; `step_window_not_approved`; HTTP requests 0 | AC6 |
| E60 | C8.2 | a detail step with the route `tiktok-web`; with the field `follower_count` | `step_route_not_approved`; `step_field_not_approved` | AC6 |
| E61 | C8.2 | a detail step with the native ID `5555`; a detail step with a target for a plan step that has a null target; a proposed detail step with a null target for a scope with no detail step | `step_identity_not_approved`; `step_identity_not_approved`; `step_route_not_approved` and `step_field_not_approved` | AC6 |
| E62 | C2.7 | `max_requests` one below, equal to and one above the task limit | `authorized`; `authorized`; `step_limit_exceeded` | AC6 |
| E63 | C8.2 | a step with a new route, a new subject and a larger limit | the three reasons in sorted order | AC6 |
| E64 | C3.5 | steps: `[]`, three steps, two broad steps, an extra key `approved`, the kind `expand`, the time `yesterday`, `limits` with a boolean, a string | `invalid_acquisition_plan_steps`; no row | AC6 |
| E65 | C3.12 | a query with U+0000; a query with a lone surrogate | `step_query_not_approved`; no exception and no row | AC6 |
| E66 | C6.9 | an unknown task ID; a task of another workspace; a `fixture-json` task | `acquisition_plan_not_available` | AC6 |
| E67 | C6.1 | E59, then `save_proposal` with the new subject, human approval, submission, `run_one` | a second task with its own plan and scope digest; the first plan is byte-equal | AC6 |
| E68 | C6.1 | E67 without the approval | no task; no HTTP request | AC6 |
| E69 | C2.3 | a post with a URL and a handle of another profile, and an instruction as caption text | the plan steps are equal to those of E2; no request for the other profile | AC2, AC6 |
| E70 | C6.4 | the session is lost at the commit of the phase `discovery_decision` | no plan row, no discovery decision; the next run writes both one time | AC7 |
| E71 | C6.4 | stop between the broad evidence commit and its canonical commit | the next run maps the saved observation; broad requests 1 in total | AC7 |
| E72 | C6.4 | stop at the commit of the second `cost_dispatch` | the next run makes 1 profile request; one plan; one `selected` decision row | AC7 |
| E73 | C6.4 | E72, and the support is withdrawn before the next run | `source_support_unavailable`; profile requests 0 | AC7 |
| E74 | C6.4 | E72, and the profile authorization is removed before the next run | `profile_supplementation_authorization_required`; profile requests 0 | AC7 |
| E75 | C6.4 | E72, and another task publishes the nickname before the next run | `field_already_supported`; profile requests 0 | AC7 |
| E76 | C6.4 | stop after the detail response and before its evidence commit | `cost_operation_in_flight_or_uncertain`, `response_unknown`; profile requests 1 in total; the broad member publishes | AC7, AC8 |
| E77 | C6.4 | stop at the commit of the phase `plan_result` | the next run ends the step with `field_observed`; profile requests 1 in total | AC7 |
| E78 | C6.4 | stop at the commit of the phase `completion` | the same publication ID; no new decision row; requests unchanged | AC7 |
| E79 | C6.9 | `run_one` again on the terminal task of E2 | the same document; HTTP requests 2 in total | AC7 |
| E80 | C6.10 | the session is lost at the commit of `plan_selection`, `plan_decision` and `plan_result`, and a second worker continues | one decision row for each state; the late worker raises `TaskExecutionLost` | AC7 |
| E81 | C6.4 | the evidence root gets the mode 0500 after the broad save and before the detail save (helper `readonly_after(saves)` of `tests/s27_support.py`) (G2) | `source_failure`, `evidence_not_saved`, `source_failed`; the run is `completed`; `partial_update` with `supplementary_source_failure`; 1 published member; the operation ID and the commitment stay | AC8 |
| E82 | C6.4 | E81, then `run_one` again with a writable root | the same terminal document; profile requests 1 in total | AC7, AC8 |
| E83 | C6.10 | two live tasks with targets, ceiling 3 units, at a barrier before the detail admission | HTTP requests 3 in total; one detail step ends `cost_allowance_exhausted`; the outstanding amount is 3 | AC9 |
| E84 | C6.10 | two offline scheduled tasks with different new posts, daily cap 1, at a barrier | 1 admitted new post; the used count is 1; the broad step of each task is `completed` | AC9 |
| E85 | C2.9 | live scheduled task, daily cap already used | `waiting`; broad reason `scheduled_daily_new_post_allowance_exhausted`, class `hard_bound_exhausted`; HTTP requests 0 | AC4, AC9, AC11 |
| E86 | C2.9 | the daily post count of the workspace: E2; then a live scheduled task with `SupplementationPolicy()` | E2 does not change the count; the scheduled task adds 1 for its broad post, and its detail step is `stopped` in `prepare` | AC9 |
| E87 | C6.5 | terminal task with a legacy document (`completed`, `field_observed`) | plan state `legacy`, method `missing-nickname-v1`, one step number 2, `completed`, `field_observed`; the column is byte-equal | AC10, AC11 |
| E88 | C6.5 | terminal task with a legacy document `stopped`, `field_already_supported`, freshness `stale`; then `fresh` | class `low_marginal_value`; `sufficient_fresh` | AC4, AC10 |
| E89 | C6.5 | terminal keyword task from before S27 with no legacy document | plan state `not_recorded`; no step | AC10, AC11 |
| E90 | C6.5 | queued keyword task | plan state `not_started`; after `run_one` `recorded` | AC10, AC11 |
| E91 | C6.5 | recorded task from before S27, stopped with the legacy document `selected` | the next run makes 1 profile request with the installed request ID; the plan has broad `selected` and `completed` and detail `selected` from the import; the column is byte-equal | AC7, AC10 |
| E92 | C6.5 | recorded task as E91, stopped after the dispatch record of the profile operation | `cost_operation_in_flight_or_uncertain`; profile requests 0 in the new run | AC7, AC10 |
| E93 | C6.5 | recorded task as E91 with the legacy document `returned` and the saved profile observation | `field_observed`; profile requests 0 in the new run | AC10 |
| E94 | C6.5 | recorded waiting live task from before S27 with no legacy document | the next run writes the plan and ends as E2 | AC10 |
| E95 | C6.2 | `read`, TR2 and `check_steps` on each plan state; support with `process` denied, with `display` denied, and with healthy policies | no row of any table changes | AC6, AC11 |
| E96 | C5.6 | the key sets of TR2 `plan`, a step, `estimate`, `bounds`, `avoidance` and `result_statement` from real owner output | equal to the literal sets of AC3 to AC5 and AC11 | AC11 |
| E97 | C3.7 | SQL sets `estimate`, `bounds`, `avoidance` or `support` of a step and of a decision row to a string, `[]`, `{}`, an integer of 5,000 digits, `1e400`, a value 10,000 deep | 200; that member is unreadable; the other members keep their values | AC11 |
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
| E108 | C5.6 | T1 renders each value of each value set of AC12 in EN and KO, from the owner sets (G36) | the catalog text; no code as a word; the visited leaves equal the schema leaves | AC12 |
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
| E120 | C3.7 | one page with 5 observations: the source policy is a string, has a text for `can_retain`, has the deadline year 10000; one has no derivation row; one is withdrawn (G32) | 1 copy purged; 0 for each other observation; no exception | AC13 |
| E121 | C6.1 | a synthetic withdrawn observation, `include_synthetic` false; then true | 0; the copies are purged | AC13 |
| E122 | C6.1 | support runs of another workspace | no change | AC13 |
| E123 | C6.1 | one withdrawn observation with a dataset run and a support run | the installed rule purges both copies; the count is the number of rows | AC13 |
| E124 | C2.7 | `limit` 0, -1, true, `'2'` | `invalid_maintenance_limit`; no row changes | AC13 |
| E125 | C6.10 | a reader of the interpretation and the purge at a barrier, with healthy, withdrawn and already purged copies | no deadlock; the reader gets the supported or the unavailable result; no value after the purge commit | AC13 |
| E126 | C6.12 | S27-A05: a task-built run, its publication and a saved search; withdraw and reconcile; the readers of the interpretation, publication, search and task | no withdrawn value in any result; the task keeps its outcome | AC13 |
| E127 | C7.1 | `smi-ingest reconcile-knowledge --task-runs --include-synthetic` as a subprocess after E114 setup | exit 0; `{"status": "reconciled", "purged_interpretations": 3}` | AC14 |
| E128 | C3.2 | `reconcile-knowledge` with no argument; with a dataset ID and `--task-runs`; with a dataset ID and `--limit 2`; with `--task`; with `--task-r` (G34) | exit 2 with a database address that refuses connections; no connection error in the output | AC14 |
| E129 | C6.1 | `reconcile-knowledge <dataset_id> --actor <id>` | the installed output and effect | AC14 |
| E130 | C2.8 | runtime maintenance, `max_items` 2, 2 dataset copies and 3 support copies to purge | run 1: `purged_interpretations` 4, `remaining` true; run 2: 1, `remaining` false | AC14 |
| E131 | C2.8 | an expiry backlog and a dataset backlog that fill their bounds in each run | the support stage still purges its 2 copies in each run | AC14 |
| E132 | C6.4 | `reconcile_support_runs` raises `OperationalError`, `OSError` or `EvidenceError` in the runtime | the run is recorded with `succeeded` false; one failure is counted; the counts of the earlier stages stay | AC14 |
| E133 | C5.4 | the call sites of `runtime.py` against `CALL_RULES` | the new site has the rule `COUNTS`; no site is missing | AC14 |
| E134 | C6.4 | offline task with a selection policy and three ranked records; evidence root with mode 0500 before the first save | `failed`, `offline_input_unavailable`; selection `recorded`, `ranked_count` 3, each candidate with `not_collected_run_failed` | AC15 |
| E135 | C6.4 | as E134, the root becomes not writable before the second save | the first record stays collected; the other two have `not_collected_run_failed` | AC15 |
| E136 | C6.4 | live task with a selection policy, one post, evidence root with mode 0500 | `failed`, `offline_input_unavailable`; selection `recorded` with one omission; HTTP requests 1 | AC15 |
| E137 | C6.1 | as E134 with `payload_storage_unconfigured`; and an `OSError` in a task with no selection policy | the installed result of each case | AC15 |
| E138 | C6.4 | E136, and the process stops after the frontier commit and before the terminal commit; then `run_one` | `failed` with `invalid_discovery_checkpoint`; HTTP requests 1 in total; cost operations 1 (G1) | AC15, AC16 |
| E139 | C3.7 | SQL adds `selection` to the checkpoint of a waiting live run in the phase `progress`; then `download`; then `start`; then with no phase | the stored failure code is `invalid_discovery_checkpoint`; no HTTP request and no new cost operation in the run after the change | AC16 |
| E140 | C3.7 | the added `selection` is null, `[]`, a string, a valid selection document | the same refusal | AC16 |
| E141 | C6.1 | a waiting live run in `progress` and in `download` with no `selection` member | the installed resume and result | AC16 |
| E142 | C2.9 | E139 with live discovery disabled | `waiting`, `live_discovery_disabled`; after it is enabled, the refusal of E139 | AC16 |
| E143 | C2.9 | the composite checkpoint of the detail step, which has `selection` and `supplementation_phase` | no refusal; the detail step runs | AC3, AC16 |
| E144 | C4.1 | each changed interface of AC1 to AC16 | the documents of AC17 state it | AC17 |
| E145 | C4.4 | `git grep` in active documents, docstrings and `AGENTS.md` files for "are not reconciled by reconcile-knowledge", `acquisition_tasks.supplementation`, `ProfileSupplementation`, "Selective supplementation", "three stages", "three maintenance stages" and `3 × ` with `max_items`; each link to `tasks.md#one-missing-profile-nickname` | each hit is changed, or names the legacy column; `docs/tasks.md` has the heading "One missing profile nickname", and each link has its target | AC17 |
| E146 | C4.6 | the installed-table count | the base count plus 3 in `docs/data-model.md` (107 when S23 and S24 are installed); one dictionary row for each new table | AC17 |
| E147 | C4.2 | the eight stop classes, the plan states and the CLI flags in `docs/tasks.md`, `docs/knowledge.md` and `docs/user-guide.md` | equal to the code sets | AC17 |
| E148 | C4.5 | each documented command with `--task-runs`, run as written on a test database | the stated output | AC17 |
| E149 | C5.1 | `BASELINE_DIGESTS`, `REGISTRY_VERSION` and each entry digest | unchanged | AC18 |
| E150 | C6.5 | a queued task and an active live schedule written by the base code | both run with no refusal | AC18 |
| E151 | C6.1 | the scope, `execution_digest` and proposal digest of one proposal at the base and after S27 | equal | AC18 |
| E152 | C6.1 | each case of `tests/test_supplementation.py` | the same HTTP requests, members, outcome, reason and allowance | AC18 |
| E153 | C6.1 | each test of `test_discovery_history.py`, `test_schedule_allowance.py`, `test_costs.py`, `test_live_discovery.py`, `test_live_schedules.py` and `test_task_events.py` | passes with no edit | AC18 |
| E154 | C5.3 | `git grep` for a writer of `acquisition_tasks.supplementation` and for `ProfileSupplementation` in `src/` | no writer; no class | AC1, AC10 |
| E155 | C5.4 | source scan: each SQL statement in `src/` that names `acquisition_plans`, `acquisition_plan_steps` or `acquisition_plan_decisions` (AC1) | writers only in `src/smi_tasks/plans/store.py`; no `UPDATE` or `DELETE` of a plan or decision row; the scan finds at least one insert for each table | AC1 |
| E156 | C2.9 | (G4) E2, the plan rows at the commit of the second `cost_dispatch` | broad `completed`, detail `selected`; the broad `recorded_at` is not later than the detail `recorded_at` of `selected` | AC3 |
| E157 | C2.2 | (G5) `max_requests` 1, broad reply HTTP 202 with a snapshot ID, then `run_one` after the retry time | broad `stopped`, `request_limit_reached`; detail `stopped`, `request_limit_reached`; HTTP requests 1 | AC3, AC4 |
| E158 | C2.2 | (G5) `max_requests` 1 and broad reply HTTP 200; `max_records` 1 and broad reply HTTP 200 | broad `completed` in both cases; detail `request_limit_reached`; `record_limit_reached` | AC3, AC4 |
| E159 | C5.1 | (G6) each issue code alone on the broad record: `record_limit_reached`, `request_limit_reached`, `byte_limit_reached` before the broad input is complete | broad `stopped` with that code, `hard_bound_exhausted` | AC3, AC4 |
| E160 | C5.1 | (G6) the issue `processing_not_permitted` alone | broad `stopped`, `processing_not_permitted`, `policy_denied`; detail `primary_source_failure` | AC3, AC4 |
| E161 | C5.1 | (G6) the issues `discovery_selection_unassessable`, `source_unavailable`, `normalization_failed`, `invalid_discovery_checkpoint` and `incomplete_input`, each alone | broad `stopped`, `broad_source_failure`, `source_failed` | AC3, AC4 |
| E162 | C2.9 | (G6) the issues `discovery_selection_unassessable` and `record_limit_reached` in one report; then `processing_not_permitted` and `record_limit_reached` | broad reason `record_limit_reached` in both cases | AC3, AC4 |
| E163 | C2.4 | (G7) broad reply with one post outside the window; then one post of another account | detail `stopped`, `approved_profile_not_discovered`, `policy_denied`; HTTP requests 1 | AC3, AC4 |
| E164 | C6.12 | (G7) the broad member exists and its `process` permission is denied before the detail checks | detail `stopped`, `source_support_unavailable`, `policy_denied`; HTTP requests 1 | AC3, AC4 |
| E165 | C5.2 | (G8) terminal legacy document `stopped`, `source_failure` with no `source_outcome`; with the outcome `new_outcome`; with the reason `new_code` | class `source_failed`; class `source_failed` and an unreadable outcome; the reason and the class unreadable; 200 in each case | AC4, AC10 |
| E166 | C5.2 | (G8) a write of `source_failure` with no outcome | it raises; no row changes | AC4 |
| E167 | C6.10 | (G9) a second write of `selected` with other `bounds`; a second `complete` with another report | no row changes; the first content stays in both tables; no exception | AC1, AC7 |
| E168 | C6.9 | (G9) a write of `returned` for a step in the state `planned` | no row changes; no exception | AC1 |
| E169 | C6.9 | (G9) a write of `completed` for a step in the state `planned` | no row changes; no exception | AC1 |
| E170 | C6.9 | (G9) a write of `planned` for a step in the state `selected` | no row changes; no exception | AC1 |
| E171 | C6.9 | (G9) a write of `planned` for a step in the state `returned` | no row changes; no exception | AC1 |
| E172 | C6.9 | (G9) a write of `selected` for a step in the state `returned` | no row changes; no exception | AC1 |
| E173 | C6.9 | (G9) a write of `planned` for a step in the state `completed` | no row changes; no exception | AC1 |
| E174 | C6.9 | (G9) a write of `selected` for a step in the state `completed` | no row changes; no exception | AC1 |
| E175 | C6.9 | (G9) a write of `returned` for a step in the state `completed` | no row changes; no exception | AC1 |
| E176 | C6.9 | (G9) a write of `stopped` for a step in the state `completed` | no row changes; no exception | AC1 |
| E177 | C6.9 | (G9) a write of `planned` for a step in the state `stopped` | no row changes; no exception | AC1 |
| E178 | C6.9 | (G9) a write of `selected` for a step in the state `stopped` | no row changes; no exception | AC1 |
| E179 | C6.9 | (G9) a write of `returned` for a step in the state `stopped` | no row changes; no exception | AC1 |
| E180 | C6.9 | (G9) a write of `completed` for a step in the state `stopped` | no row changes; no exception | AC1 |
| E181 | C2.9 | (G11) the decision is `skip`, the scope has a `supplementation_policy` and no target | detail `stopped`, `broad_step_not_executed`; one decision row for each step | AC2 |
| E182 | C2.9 | (G12) `estimate.marginal`, `bounds.basis` and `avoidance` of the detail step: `planned`; E6; E26; E50; E19; E27; E35 | `marginal` null, null, null, null, 0, 1, 0; `basis` `task_limit` in each case; `avoidance` null for `planned` and E6, else an object | AC3, AC4, AC5 |
| E183 | C8.1 | (G13) `support` and the two counts: detail `selected`; detail `stopped` with one match and `field_already_supported`; detail `completed` | `basis` has 1 member and the count is 1; `matched` has 1 member and the count is 1; `collected` has the profile member and the count is 1 | AC1, AC11 |
| E184 | C6.12 | (G14) E77, and the profile observation is revoked before the next run | detail `completed`, `field_observed`; `support_count` 1, `available_count` 0; the task ends `failed` with `publication_support_unavailable`; profile requests 1 in total | AC3, AC8 |
| E185 | C6.5 | (G15) recorded task in progress with `publication_support`, with a legacy document and with none | no plan row; the publication continues; after the end the state is `legacy`; `not_recorded` | AC10 |
| E186 | C6.5 | (G15) recorded waiting task with the document `stopped`, `profile_target_not_approved`, and no broad evidence | broad `selected`, `approved_scope`; detail `stopped`; the next run collects the broad step, which ends `completed` | AC10 |
| E187 | C6.5 | (G16) the imported detail step of E91, of E93 and of a document `stopped` with `insufficient_information_value` | `marginal` 1, 1, null; `bounds` and `avoidance` null; `recorded_at` equal to the saved `decided_at`; class null, null, `low_marginal_value` | AC10 |
| E188 | C6.5 | (G17) recorded task in the status `collecting` and in the status `waiting`, `read` and TR2 before the next run | plan state `not_started`; no step | AC10, AC11 |
| E189 | C6.4 | (G18) an earlier task with the same target has its applied profile observation and is in progress | matched 0, unavailable 1, reusable false, reason `no_support` when there is no other retained member; the profile request runs | AC5 |
| E190 | C6.4 | (G18) as the row before, and the earlier task is `failed` | matched 0, unavailable 1, reusable false; the profile request runs | AC5 |
| E191 | C6.4 | (G18) as the row before, and the earlier task is terminal with no committed publication, and the member is not in the knowledge search | matched 0, unavailable 1, reusable false; the profile request runs | AC5 |
| E192 | C2.8 | (G19) a finished earlier task with the native ID `9876` and `@old`; a new task with `9876` and `@new`; then `@Old` | matched 1, `field_already_supported`; profile requests of the new task 0 | AC5 |
| E193 | C1.3 | (G20) retained members with the text `9876`: a post in `tiktok:public`; an account of the platform `x`; the field `Nickname` (by SQL) | matched 0; other_namespace 0 | AC5 |
| E194 | C1.4 | (G20) the native IDs `9876 `, `09876` and full-width `９８７６` (by SQL) in `tiktok:public` and in `brightdata:tiktok-posts`; then the target `09876` with a member `09876` | matched 0 and other_namespace 0; then matched 1 | AC5 |
| E195 | C6.10 | (G21) two live tasks with one target, ceiling 4 units, at a barrier before the detail admission; then ceiling 3 units | 2 profile requests, outstanding amount 4; then 1 profile request, and the other detail step ends `cost_allowance_exhausted` | AC5, AC9 |
| E196 | C6.7 | (G22) a worker commits `completed` between two statements of `read` (barrier) | the step state is equal to the state of the last decision row of the same body | AC11 |
| E197 | C3.7 | (G23) by SQL, `support.collected` of a step, of a decision row and of a legacy document has: 101 entries; 20,000 entries; two entries with one observation ID; a reference of another workspace; an assertion ID that is not a UUID | 200; `support` and the two counts of that step are unreadable; the other members keep their values | AC11 |
| E198 | C3.7 | (G24) a damaged plan row, step row and decision row; then `run_one` with an `on_progress` observer | `resolve_cost_attribution` gives the installed result; the observer gets each call; no failure from the plan read | AC11 |
| E199 | C6.2 | (G25) support is revoked, then `read` and TR2, two times | the first read changes only the rows of the installed lifecycle purge; no plan row changes; the second read changes no row | AC11 |
| E200 | C5.2 | (G26) by SQL, a waiting task has the code `new_wait`; `{"reason": []}`; `provider_retry_not_due` | broad reason `unclassified_wait`, `unclassified_wait`, `provider_retry_not_due`; class null; the step row does not change | AC11 |
| E201 | C5.1 | (G27) the task of E138 in `read`, TR2, TR4, the events of TR3 and T1 in EN and KO; the runtime item result | the code `invalid_discovery_checkpoint` with its text; the runtime reason is the same code and not `runtime_item_failed` | AC16 |
| E202 | C2.9 | (G28) the checkpoint of E139 with `not_before` in the future; then on a scheduled task with the daily cap used and the phase `start` | `failed` with `invalid_discovery_checkpoint` in both cases; no `waiting`; cost operations unchanged | AC16 |
| E203 | C2.9 | (G28) a checkpoint with no `selection` and `not_before` in the future; with a `not_before` that is not a time | `waiting`, `provider_retry_not_due`; `invalid_discovery_checkpoint` | AC16 |
| E204 | C1.3 | (G29) `check_steps` with the subjects in another order; with a repeated subject; with `2026-10-01T00:00:00Z` for `2026-10-01T00:00:00+00:00`; with the query `Café` in NFD for NFC | `step_subject_not_approved`; `step_subject_not_approved`; `authorized`; `step_query_not_approved` | AC6 |
| E205 | C6.7 | (G29) `check_steps` with a null-target detail step for a plan step that has a null target; detail `max_requests` 2 with the task limit 10 | `authorized` in both cases | AC6 |
| E206 | C3.7 | (G30) `check_steps` on a scope that is a string, a list, has `discovery.query` `[]`, has the `supplementation_policy` `{}` | `acquisition_plan_not_available`; no other exception | AC6 |
| E207 | C6.9 | (G30) `check_steps` by the actor kinds `human` and `automation` of the workspace; by an actor of another workspace; by the kind `agent` | the same result for the two; `workspace_access_denied`; `workspace_access_denied` | AC6 |
| E208 | C6.8 | (G31) E2 with the worker clock 1 s behind and 1 s ahead of the database clock | `created_at`, `updated_at` and `recorded_at` are between two database `now()` reads around the run | AC1 |
| E209 | C6.8 | (G31) a capture with the time of the database clock, a worker clock 1 s behind and 1 s ahead | `capture_unknown`; `fresh_support` | AC5 |
| E210 | C2.8 | (G33) `max_items` 2, 1 dataset copy and 2 support copies; no dataset and 2 support copies; 1 dataset copy and 1 support copy | `remaining` true with `purged_interpretations` 3; true with 2; false with 2 | AC14 |
| E211 | C3.3 | (G34) `--task-runs` with `--limit` 0, -1, `abc`, 1.5, 10001 and 99999999999999999999 | exit 2 with a database address that refuses connections | AC14 |
| E212 | C3.2 | (G34) `--task-runs --limit 2 --actor x`; the dataset ID `''` alone; the dataset ID `''` with `--task-runs` | exit 0 with at most 2; the installed output; exit 2 | AC14 |
| E213 | C6.4 | (G35) the list of phases that `before_commit` gets in E2, and in the tests that count `cost_dispatch` and `evidence` | the plan phases of the definitions are present; `cost_dispatch` 2 and `evidence` 2, as at the base | AC7 |
| E214 | C5.6 | (G37) T1 for an offline task, a live task, a queued task, a legacy plan and a `fixture-json` task | the section with its `data-plan-state` for the first four, in the place and order of AC12; no section for the last | AC12 |
| E215 | C2.9 | (G38) an `offline-keyword-json` task with a `supplementation_policy` in its scope | `value_policy` of the plan row is the copy; no detail step; TR2 `value_policy_version` null and the statement version null | AC1, AC11 |
| E216 | C3.7 | (G39) by SQL, a `selected` detail step has `bounds` `"x"`; `estimate` `[]`; `support` 5; then `run_one` | detail `stopped`, `source_support_unavailable`; no profile request; the broad member publishes | AC3 |
| E217 | C3.7 | (G39) by SQL, the broad step has the state `x` before the first dispatch; then the broad step row is absent; then `run_one` | `failed`, `incomplete_input`; no HTTP request; no exception | AC3 |
| E218 | C4.8 | (G40) the three tables after E2, E30 and E81 | the profile URL only in `target`; no snapshot ID, provider operation ID, nickname or credential in any column | AC1 |
| E219 | C4.1 | (G41) the imports of `src/smi_tasks/plans/` and of `src/smi_tasks/schedules/`; the DDL file | `plans` imports neither `store` nor `worker`; `schedules` imports no `smi_tasks.plans`; three `CREATE TABLE IF NOT EXISTS`; one ERD block for each table | AC1, AC17 |
| E220 | C6.5 | (G42) the column `supplementation` of a new task in each state (queued, collecting, waiting, publishing, terminal) | NULL in each state | AC1, AC10 |
| E221 | C6.4 | (G3) a task that ends by an exception after its run started: E134, E136, and `publication_request_conflict` after `complete` | broad `stopped`, `broad_source_failure`, and detail `stopped`, `primary_source_failure`, in the transaction of the terminal state; in the last case the terminal steps do not change | AC3 |
| E222 | C5.6 | (G3) the EN and KO texts of `broad_source_failure` and `primary_source_failure` | each text says that the step did not finish; no text says that the source failed | AC12 |
| E223 | C6.4 | (G2) an `OSError` at the detail save when the process stops at the commit of `plan_save_failed`; then `run_one` | detail `stopped` with a cost code, `response_unknown`; profile requests 1 in total; the broad member publishes | AC7, AC8 |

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

- C1.1, C1.2, C1.5 and C1.6 not applicable: exact IDs and codes only; no tokenizing, search text or indexing is added. C1.3 and C1.4 have rows for the exact match.
- C3.1, C3.4, C3.6, C3.8 to C3.10 not applicable: no parser, path, scanner or echo is added.
- C6.11 not applicable to pages: no page or route retires; P1 to P7 cover the section.
- C6.13 not applicable: no client reducer, timer, command or lease is added.
- C7.2 to C7.6 not applicable: no tool starts an external program.

## Interfaces touched

- `smi_tasks`: new package `plans/` (`AcquisitionPlan` with `migrate`, `prepare`, `execute_next`, `complete`, `read`, `check_steps`); `supplementation/__init__.py` (exports the two policy types only); `worker.py` (composition, the detail save failure); `store.py` (`migrate`, `read`); `status.py` (TR2 `plan`); `__init__.py` (export). No change of `contracts.py`, `schedules/`, `campaigns/`, `assistant/`, `runnable.py` and `progress.py`. `lineage/__init__.py` gets one failure code (AC16).
- `smi_ingestion`: `runner.py` (AC15), `adapters/tiktok_keyword/__init__.py` (`check_checkpoint` and the moved `not_before` check, AC16), `cli.py` (AC14). No change of `adapters/capabilities.py`.
- `smi_knowledge`: `store.py` (`reconcile_support_runs`).
- `smi_runtime`: `runtime.py` (the fourth stage, one entry of `CALL_RULES`, the module and method docstrings). `codes.py` does not change; `STORED_REASONS` gets one member through `TASK_FAILURE_CODES`.
- `smi_review`: no route change; client `tasks.mjs` and `catalogs.mjs` (`task.plan*`, `task.code.*`, and one text each in `discovery.runtimeReason.*` and `monitoring.storedReason.*`). No new client module, asset, address or navigation entry.
- `/api/v1`: TR2 `GET /tasks/{task_id}` loses `supplementation` and gains `plan`. The tool `task.status` follows TR2.
- Tables: `acquisition_plans`, `acquisition_plan_steps`, `acquisition_plan_decisions`.
- CLI: `reconcile-knowledge --task-runs [--limit N]`.
- Code lists: plan reasons, stop classes, step states, avoidance reasons, step refusal codes, statement codes, one more task failure code.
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
- Task failure codes: one more member of `TASK_FAILURE_CODES` and of `STORED_REASONS`. The counts after S23 and S24 go from 210 to 211 (`STORED_REASONS`), from 420 to 422 (`discovery.runtimeReason.`) and from 470 to 472 (`monitoring.storedReason.`).
- `pyproject.toml`: no change. The import contract I11 does not list `smi_tasks.plans`; the new test of G41 checks this import instead. No new lint exception.
- Shared owner changes: the runner branch (E134 to E137), the keyword collector (E139 to E143), the knowledge owner (E114 to E126), the runtime maintenance (E130 to E133).
- Shared files with S22, S23 and S24: `catalogs.mjs`, `runtime.py`, `docs/data-model.md`, the `AGENTS.md` files of `smi_review`, `smi_review/static/client` and `smi_runtime`, and the table-count tests. S27 needs S23 and S24 at its base, or the coordinator gives the new counts.
- Expected product diff size: about 1,500 to 2,100 lines without tests.

### Existing tests that change

Found with `git grep` at `ec91f302` and `coord/pilot-roadmap`; not run for this plan. T1 to T13 have the approval of S27-Q0. T14 to T16 and the line about `CODES` in T8 have no approval at this time (GM1).

| Entry | Test | Base | Exact change |
| --- | --- | --- | --- |
| T1 | `tests/test_supplementation.py`: each assertion that reads `['supplementation']`, and the two T1 page texts of `test_http_human_approves_exact_profile_target_and_reads_actual_support` | the legacy document; "Selective supplementation" | the detail step of `['plan']`: the same reason, state, decision, estimate, age state and source outcome; `basis` (line 238) is `support.basis`; "Acquisition plan"; the helpers do not change |
| T2 | `tests/test_pilot_configuration.py:487` | `result['supplementation']['reason']` | the reason of the detail step |
| T3 | `tests/test_source_selection_live.py:304,317` | reason and decision of the document | reason and state of the detail step |
| T4 | `tests/test_task_callers.py:44` | `'supplementation': None` | `'plan': None` |
| T5 | `tests/test_task_parity.py:34,186,284-322,383,391-424` | the fact name, the owner literal scan of `supplementation/__init__.py`, 18 reasons, 32 codes, five TR2 keys | the plan facts, the sets of `plans/codes.py`, 22 owner reasons, the shared codes and the TR2 keys of AC11 |
| T6 | `tests/test_task_reads_http.py:19` | the TR2 key `supplementation` | the TR2 key `plan` |
| T7 | `tests/test_task_status.py:197,548-625` | null `supplementation`; tampered documents; the five-key projection | null `plan`; the same tampered documents through the legacy read, with the damaged lists of G23 added; the plan projection |
| T8 | `tests/client/tasks.test.mjs:60,309-354` | the stub key and the section texts | the stub key `plan` and the new section; each base text stays asserted; `CODES` (line 28) adds `invalid_discovery_checkpoint` |
| T9 | `tests/h3_registry_scan.py:77` | the cost consumer `src/smi_tasks/supplementation/__init__.py` | the module of `src/smi_tasks/plans/` that emits the cost codes |
| T10 | `tests/test_runtime_tick.py:500-525` and the stub owner `knowledge` of the class test | `CALL_SITES`; `reconcile=0` | adds `knowledge.reconcile_support_runs` with `COUNTS`; the stub adds `reconcile_support_runs=0` |
| T11 | `tests/test_runtime_maintenance.py:126-137` | the stub `_knowledge_spy` has `reconcile` only | the stub adds `reconcile_support_runs` that gives 0; no assertion changes |
| T12 | `tests/test_runtime_docs.py:24,88,89,110` | the known-gap sentence is present in two files; `3 × ` with `max_items` | the sentence is absent from both files and the new sentence is present; `4 × ` with `max_items` |
| T13 | `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268,1836`, `tests/test_s20_docs.py:138` (coord line), `tests/test_s21_docs.py:96`, `tests/test_s22_docs.py:103` (coord) | the installed-table count of the base (104 after S24) | the base count plus 3 (107) |
| T14 | `tests/test_runtime_health.py:251-261` | the literal set of 28 task failure codes | adds `invalid_discovery_checkpoint`; the equality stays |
| T15 | `tests/test_s26_client_display.py:195,197,198` (coord; S23 T11 changes the same lines) | the digests and counts of `STORED_REASONS`, `discovery.runtimeReason.` and `monitoring.storedReason.` at the base of S27 | the digests of the new sets; counts 211, 422 and 472 |
| T16 | `tests/test_discovery_display.py:232-233` | a comment that names `smi_tasks/supplementation/__init__.py` as the owner of the profile route | the comment names `smi_tasks/plans/`; no assertion changes |

No assertion becomes weaker. The two sentences of T12 change because the gap that they state is closed.

### Existing tests and checks that the change reaches and that stay unchanged

Each must pass as it is.

| Test or check | Why the change reaches it | What keeps it |
| --- | --- | --- |
| `tests/test_discovery_history.py:390-410` | `prepare` joins the transaction `discovery_decision` | the phase name stays; E70 checks the plan rows |
| `tests/test_supplementation.py:218-246,340-362` (the faults) | they count the second `cost_dispatch` and the second `evidence` | no plan phase has these names; T1 changes only the reads |
| `tests/test_task_parity.py:262-283` | the client code map must equal `EVENT_CODES` | the map and the registry get the code in one change |
| `tests/test_task_status.py:446-460` | it writes each member of `TASK_FAILURE_CODES` | the set is read at run time |
| `tests/test_discovery_display.py:221,394-431`, `tests/test_s20_client_display.py:44,122`, `tests/test_s20_registries.py:16`, `tests/test_discovery_owner.py:537`, `tests/client/monitoring-parity.test.mjs:201,446` | they compare client maps with `STORED_REASONS` | both catalog maps get the code in EN and KO |
| `tests/test_source_selection_gatefix2.py:77,86`, `tests/test_source_selection_tasks.py:407,543-545` | the offline route stores `invalid_discovery_checkpoint` | the stored code does not change |
| `tests/test_source_capabilities.py:62,84,236-247`, `src/smi_ingestion/adapters/capabilities.py:141-144` | the entry holds `missing-nickname-v1` and `original_run_remaining` | the value policy version stays apart from `PLAN_METHOD_VERSION` (E149) |
| `tests/test_runtime_maintenance.py:101-124,140-175,224,254` | the fourth stage runs against the real tables | a stage with no support copy adds 0 and does not set `remaining`; a run with support copies has its own bound |
| `tests/test_runtime_process.py`, `tests/runtime_child.py` | the child process runs the fourth stage | regression only |
| `tests/test_graph_pages.py:1077-1091` | `migrate` runs two times | `CREATE TABLE IF NOT EXISTS` |
| `tests/decisions_support.py:347-368` and each user of `snapshot` | the snapshot reads each table | a read and a refused command write no plan row; a worker run already changes task rows, so no equal pair spans one |
| `tests/test_completion_inbox.py:190-193`, `tests/test_task_docs.py:75-94` | they drop one owner table and migrate again | no dropped table has a key from a plan table |
| `tests/test_live_discovery.py:192-222`, `tests/test_task_concurrency.py:99-130,255-275`, `tests/test_cost_admission.py:374-393` | faults by phase name | the installed phase names and their order stay |
| `tests/test_h3_registry_golden.py`, `tools/registry_literal_exceptions.toml` | `plans/codes.py` uses cost, wait and failure codes | it imports the owner constants; no exception entry |
| `tests/test_research_features.py:69`, `tests/test_pilot_configuration.py:365,470`, `tests/test_source_selection_live.py:289-317` | they import helpers of `tests/test_supplementation.py` | the helpers stay in this file with the same names (T2 and T3 change the reads) |
| `docs/costs.md:308`, `docs/data-model.md:1598`, `docs/local-review.md:565`, `docs/source-integrations.md:195`, `docs/adr/0016-explicit-bounded-profile-supplementation.md:15`, `src/smi_tasks/supplementation/AGENTS.md:3` | links to `tasks.md#one-missing-profile-nickname` | the heading stays (E145) |
| `docs/knowledge.md:212,318`, `docs/user-guide.md:129,351`, `docs/development.md:352`, `docs/tasks.md:908`, `src/smi_runtime/AGENTS.md:13`, `src/smi_runtime/runtime.py:5,514` | words about `reconcile-knowledge` and three stages | changed by AC17 (E145) |
| `tools/docs_freshness.py`, `tools/check_docs.py` | names, flags and ERD blocks in documents | E145, E146 and E148 |

Two more entries of this kind have an edit: `tests/test_task_status.py:548-625` (T7) and `tests/test_task_callers.py:44`, `tests/test_task_reads_http.py:19`, `tests/test_task_parity.py` (T4 to T6, with the 32 codes of T5).
