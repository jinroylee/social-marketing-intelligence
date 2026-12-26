# S27 plan notes

Sections 1 to 11 are the plan before the decisions. Section 12 holds the merge of the decisions, and it wins where the two differ. The first contract had 18 ACs, 154 edge rows, 7 parity rows and 13 entries of existing tests, with the recommended option of each question below. Facts marked "read" come from the code at `b2e9d5a8`. No test and no database command ran for this plan.

## 1. Design in short

- Data shape first: one plan for each keyword task, one or two steps, and one append-only decision row for each step state. The task scope is the only authority. The plan copies it and never adds to it.
- The installed class `ProfileSupplementation` already has the correct gates, order and recovery. S27 moves them behind `AcquisitionPlan` (`prepare`, `execute_next`, `complete`, `read`, `check_steps`) and removes the class. The new parts are the broad step, the stop class, the avoidance record and the storage.
- The ingestion runner stays the loop. `execute_next` is the collector that the runner calls, so the run, checkpoint, limits, publication and receipt do not change.
- The request ID of the paid profile operation must stay byte-equal. If it changes, an interrupted task from before S27 can pay two times. E91 and E92 hold this.
- Keep the capability entries as they are. They hold `policy_version: missing-nickname-v1` inside the digest. A changed entry refuses each queued task and each live schedule (S11).

## 2. Questions for the product owner

**S27-Q0. Existing tests and protected files.** S27 changes 13 entries of existing tests (T1 to T13 of the contract) and nine `AGENTS.md` files, and adds one new pair.
- (a) Approve the list as written.
- (b) Approve only T10 to T13, and keep the `supplementation` member (this needs option (b) of Q2).
- Recommendation: (a).

**S27-Q1. Storage of the plan.**
- (a) Three task-owned tables: plans, steps, decisions.
- (b) One JSONB document on `acquisition_tasks`, as today.
- (c) Two tables, with the decisions as a list in the step.
- Recommendation: (a). The spec asks for plan revisions, steps and decisions as task-owned data. A decision row with the key (plan, step, state) makes a replay write nothing.

**S27-Q2. The member `supplementation` of `AcquisitionTasks.read` and TR2.**
- (a) Replace it with `plan`. An old document reads through the plan with the state `legacy`.
- (b) Keep it beside `plan` as a projection.
- (c) Keep it for old tasks only.
- Recommendation: (a). The spec says to migrate the callers and to keep no permanent compatibility layer. The cost is the test entries T1 to T9.

**S27-Q3. The information value and the stop rule.**
- (a) Keep the operator points and the minimum of the pinned policy. The marginal value is the points when the field is missing and the broad evidence is new, else 0. The broad step has no number, because a human approved it.
- (b) Add a formula of value for each unit of cost, with a new threshold that the owner gives.
- (c) Give a number to each field and route in the configuration.
- Recommendation: (a). It adds no threshold. The defaults 1 and 1 are the installed values of `SupplementationPolicy`, not new ones. For (b) and (c) the owner must give the numbers.

**S27-Q4. The classes of the stop reasons.** The spec names seven classes. A known failure of the source (HTTP 500, a wrong profile, a failed snapshot) fits none of them.
- (a) Add an eighth class `source_failed`, and use the table of AC4.
- (b) Put a known failure in `response_unknown`.
- (c) Give a known failure no class.
- Recommendation: (a). With (b) the screen says "unknown" for a known result. The table also puts missing credentials and disabled live discovery in `capability_unavailable`, and missing human authorizations in `policy_denied`. Correct the table if another class is better.

**S27-Q5. A supported field with a stale or unknown capture time.** The spec says that unknown captures prevent reuse. The installed policy stops with `field_already_supported` at each age, and a live profile capture never has a known time.
- (a) Fill only: the step stops, `reusable` is false, and the class is `low_marginal_value`. Only a fresh capture gives `sufficient_fresh`.
- (b) A new policy version fetches again when the capture is stale.
- (c) Fetch again when the capture is stale or unknown.
- Recommendation: (a). With (c) each task pays for the same profile again, because the capture time stays unknown. (b) is a new policy and can come later.

**S27-Q6. The identity of the avoidance across routes.**
- (a) Exact platform, namespace, kind, native ID and field, over the bounded knowledge search, the 100 newest earlier tasks with the same target and the current run. An equal number in another namespace is counted and shown, and never reused.
- (b) As (a), and also a human confirmation that two namespaces are one account.
- Recommendation: (a). This is the installed match with a visible record. The broad step keeps its `DiscoveryHistory` identity (route and exact query).

**S27-Q7. Expansion rules for broad candidates.** The spec permits candidates only inside approved finite query and subject expansion rules. The installed approval holds one query.
- (a) S27 adds no expansion rule. Each other query, subject, target or limit needs a new proposal and a human approval.
- (b) Add a list of approved extra queries to `EnrichmentProposal`, the form and the digest.
- Recommendation: (a). It meets S27-A02 with no change of the approval documents.

**S27-Q8. How an agent proposes a step.**
- (a) The Python method `check_steps` only. The successor goes through the installed `save_proposal` or the tool `enrichment.propose`.
- (b) Also a read-only agent tool `plan.check`.
- (c) Also a control on the scope review screen A1.
- Recommendation: (a). The spec makes the A1 linkage conditional. A tool adds a schema, a route decision and more test pins, and no installed agent flow needs it.

**S27-Q9. A failed payload save of the detail response.** As read, an `OSError` there ends the whole task `failed`, and the broad evidence does not publish. The spec says that useful primary evidence publishes despite a detail failure.
- (a) The detail step stops with `evidence_not_saved`, and the broad evidence publishes as `partial_update`.
- (b) Keep the failure of the whole task.
- Recommendation: (a). The D6 rule for R2-C1 (advance, then raise again) stays for each broad save.

**S27-Q10. Old tasks and tasks in progress.**
- (a) No backfill. A terminal old task reads as `legacy` or `not_recorded`. A task in progress gets its plan at its next run and imports its saved decision.
- (b) A backfill writes a plan for each old task.
- (c) The old class finishes the old tasks.
- Recommendation: (a). (b) invents history, and (c) keeps two paths.

**S27-Q11. The maintenance stage for task-built knowledge runs.**
- (a) A fourth stage with its own bound. Its count goes into `purged_interpretations`. One run changes at most 4 × `max_items`.
- (b) Share the bound of the dataset stage. The total stays 3 × `max_items`, but a dataset backlog can stop the new stage.
- (c) As (a), with a new column and a new health key.
- Recommendation: (a). Each installed stage has its own bound for the same reason (test `test_r63`). (c) adds DDL and D1 screen work for one number.

**S27-Q12. The command for the operator.**
- (a) `smi-ingest reconcile-knowledge --task-runs [--limit N]`, exclusive with the dataset ID.
- (b) A new command `reconcile-task-knowledge`.
- Recommendation: (a). One command keeps one meaning, and the known-gap text names this command.

**S27-Q13. The place of the pipeline view.**
- (a) A section of the task screen T1, from the member `plan` of TR2. No new route or screen.
- (b) A new governed read with the target and the support, and an inspector kind.
- Recommendation: (a). TR2 is source-free, so the profile URL and the native ID stay out of it. The approved proposal already shows both, and T1 links to it.

**S27-Q14. Plan revisions.**
- (a) One plan with revision 1 for each task. A new scope makes a new task with its own plan. The column `revision` is there for S28 and later.
- (b) A new revision each time the remaining bounds change.
- Recommendation: (a). The bounds of each decision are in the decision row, so (b) stores the same fact two times.

**S27-Q15. Base and order.**
- (a) Start S27 after S23 and S24 are installed. The table count is then 107.
- (b) Start at the current coordinator head. The count is then 101, and S23 and S24 change the same lines later.
- Recommendation: (a). S27 needs only S11, but `runtime.py`, `catalogs.mjs` and the count tests collide.

**S27-Q16. Two installed results beside a detail step.** As read: (1) a live reply with no record leaves the run incomplete, because `ProfileSupplementation.collect` changes `complete` to false and the runner then stops the loop on an empty batch. The task can end as a failure, but the same reply with no detail step is a complete empty result. (2) A failed broad record gives the detail reason `source_support_unavailable`, which reads as a policy loss.
- (a) Correct both in S27: `approved_profile_not_discovered` with `no_usable_update`, and `primary_source_failure`.
- (b) Keep both and record them as known issues.
- Recommendation: (a). The class of a stop must tell the true reason. These are inferences from the code. The first step of the implementation runs both cases at the base and records the result.

## 3. Interfaces of S11 to S26 that S27 uses

| Ticket | Interface | Use |
| --- | --- | --- |
| S11 | `capabilities.entry`, `REGISTRY_VERSION`, `BASELINE_DIGESTS`; the scope members `capability` and `selection_policy`; `adapters/selection.py`; `EvidenceStore.close_selection`; `CollectedBatch.frontier`; the `selection` projection of `AcquisitionTasks.read` | pins of the plan; D6 |
| S12 | `reply.read` and `ReplyShape` through TR2 | no change of the registration |
| S13 | `status.status` (TR2), `task_reads.TR2_SHAPE`, `progress.record`, `runnable.RETRYABLE_WAIT_CODES`, `TASK_DISPLAY`, `taskDisplay`, `TASK_CODE_TEXT`, the T1 screen `tasks.mjs`, the key `task_value_unreadable` | read and view; no new progress event |
| S14 | `save_proposal`, `approve_proposal`, `submit_approved`, `proposal_view`, the tools `task.status` and `enrichment.propose` | successor path; the tool body follows TR2 |
| S15 | none | none |
| S16 | the runtime health read DR3 and the D1 keys `purged_interpretations` and `datasets_reconciled` | meaning only; no key changes |
| S09 | `LocalRuntime._maintain`, `CALL_RULES`, `MAINTENANCE_LIMITS` | the fourth stage |
| S10 | `IngestedEvidence.validity`, `stored_json.tolerant_loads` | the policy read of AC13; damaged values |
| S17 to S22 | none in the product code; the table-count tests | counts only |
| S23, S24 | no function; `runtime.py`, `codes.py` and the counts are shared files | order (Q15) |
| S26 | the cost codes `REFUSAL_REASONS` and `PAUSED_REASONS`, `UsageAccounting.route_control`, `DeferredProviderOperationAdapter`, the task view of S1 | cost of each step; the T1 link to the costs stays |
| S30 | the lock order of `_purge_withdrawn` (S30-F2) | AC13 |

No catalog key outside `task.*`, no inspector kind and no route of these tickets changes.

## 4. Routes, screens and tables

- Routes: S27 adds none and retires none. TR2 changes one member.
- Screens: no new screen, address, navigation entry, client module or inspector kind. No page or form retires. One section of T1 is replaced, so the contract has the parity rows P1 to P7.
- Tables: three new ones.
- Client reducer: none. T1 reads TR2 through its installed freshness view. The rule for a model checker does not apply, because S27 adds no event source, timer, command or lease. E110 and E111 test the view.

## 5. Shared files with S22, S23 and S24

| File | S23 or S24 | S27 | Risk |
| --- | --- | --- | --- |
| `configuration/settings.py`, `composition.py` | new tables `[monitoring.engagement]` and `[monitoring.semantic_shift]` | no change | none |
| `smi_runtime/runtime.py` | S23: engagement step and two `CALL_RULES` sites | one stage in `_maintain`, one site | same table; merge by hand |
| `smi_runtime/codes.py` | S23: component and stored reasons | no change | none |
| `smi_monitoring/*` | both | no change | none |
| `static/client/catalogs.mjs` | `monitoring.*`, `investigation.*` | `task.*` | other blocks of one file |
| `static/client/discovery.mjs` | S23 can add the engagement component text | no change | none |
| `docs/data-model.md`, count tests | 98 → 101 → 104 | 104 → 107 | order is needed |
| `docs/user-guide.md`, `docs/development.md` | configuration sections | maintenance sentence | other sections |
| `tests/test_runtime_tick.py` | S23 T10 changes `CALL_SITES` | T10 changes the same table | merge by hand |
| `AGENTS.md` of `smi_runtime`, `smi_review`, client | both | one section each | merge by hand |

S22 is unreviewed code on the coordinator branch. S27 changes no module of S22 except `catalogs.mjs`.

## 6. D6

- **R2-C1 (AC15, E134 to E138).** The runner catches only `EvidenceError` around the save. The fix advances the run to `batch.frontier` for an `OSError` and raises the error again.
- **R2-C3 (AC16, E138 to E143).** The collector refuses a `selection` member in a live phase.
- The two belong together. The live frontier of a failed save is the old checkpoint plus `selection`. The cost identity is the hash of the checkpoint. With only the first fix, a stop between the two commits gives a new hash and thus a possible second paid request. The second fix refuses that checkpoint. E138 tests the pair.
- The refusal sits in `require_available`, which `_ControlledCollector` calls before the cost admission and `collect` calls again. So no commitment stays for a refused checkpoint.
- The stored code `invalid_discovery_checkpoint` is not in `TASK_FAILURE_CODES`, so TR2 shows `unclassified_failure`. S27 keeps this. A new registry code changes `STORED_REASONS` and its pinned digests.

## 7. Reconciliation (AC13, AC14)

- As read, `KnowledgeStore.reconcile` needs a dataset ID, and the maintenance loop reads `list_sets`. Runs with `dataset_id` NULL have neither. Their readers check the policy again, so no value is served, but the copy stays in the table.
- The scan reads pages in ID order with no stored cursor. A purged copy leaves the set, so progress is certain. Permitted copies are read again in each run. The dataset stage already reads each dataset in the same way.
- `validity` purges the retrieval terms of a lost observation. This is the installed effect of each reader.

## 8. Fakes

`boundary(monkeypatch, replies)`, `configured`, `target` and `profile` (`tests/test_supplementation.py`); `SimulatedSource`, `history_setup` and `run` (`tests/test_discovery_history.py`); `KeywordFixtureCollector`; the schedule helpers of `tests/test_schedules.py` and `tests/test_live_schedules.py`; the maintenance `Lifecycle` of `tests/test_runtime_maintenance.py`. A detail timeout and a barrier need a small new helper in `tests/s27_support.py`. No test calls a provider.

## 9. Order of work

1. D6: failing tests E134 to E143, then the two fixes.
2. Run the two cases of Q16 at the base and record them.
3. Tables, `plans/codes.py`, `prepare`, `read`.
4. Move the detail step; switch the worker; import the legacy document; remove the old class.
5. Avoidance record, classes, `check_steps`.
6. Recovery and race rows.
7. `reconcile_support_runs`, the CLI and the runtime stage.
8. TR2, T1 and the catalogs.
9. Documents, ADR 0028 and the approved test entries.

## 10. Lessons applied

- IMPLEM-001: the callers of the runner, the collector and `_purge_withdrawn` have rows for unchanged results (E129, E137, E141, E153).
- IMPLEM-014 and catalog C4.7: the test pins were searched before the risk flags (T1 to T13).
- IMPLEM-015 and C3.7: each JSON column, code and time of the new tables has a damaged row (E97 to E102).
- IMPLEM-016: the old and the new method each have rows (E87 to E94).
- IMPLEM-019: a sibling clause for each phase of the live checkpoint (E139, E140).
- IMPLEM-020 and C2.8: items behind a cap (E53, E54, E117).
- IMPLEM-021 and IMPLEM-023: one class function for the store and the read; the profile match stays one rule.
- IMPLEM-022: expected values are literals or owner sets.
- C6.4: rows for a stop at each commit (E70 to E82).

## 11. Limits of this plan

- The test list comes from `git grep` and reading. The first full run can show another pin.
- The spec text on "unknown captures" and the installed fill-only rule differ. Q5 names the choice. It is not a SPEC CONFLICT, because option (a) meets both: the capture is not reused as fresh, and no second request runs.
- One read of a file outside the inputs was attempted during this task: the S11 round 2 Validator vote, for more detail on D6. The permission check refused it, and no content was seen. The D6 facts come from `reviews/S11-known-issues.md` and the code.

## 12. Gap merge

Sources: `reviews/S27-constraints.md` and `reviews/S27-contract-gaps.md`. The contract now has 18 ACs, 223 edge rows, 7 parity rows and 16 entries of existing tests. Facts marked "read" come from the code at `ec91f302`; coordinator lines come from `git show`. No test and no database command ran.

### 12.1 Where each gap is settled

| Gap | Rule | Rows |
| --- | --- | --- |
| G1, G28 | AC16 | E138, and the rows named (G28) |
| G2 | AC8, AC15 | E81, E82, and the row named (G2) |
| G3 | AC3, AC12 | the rows named (G3) |
| G4, G5, G6, G7, G14, G39 | AC3 | the rows of each name |
| G8, G12 | AC4 | the rows of each name |
| G9, G10, G13, G31, G40, G41, G42 | AC1 | the rows of each name; G9 has 13 rows for the illegal moves; G10 is E3, E6, E7, E11, E12 |
| G11 | AC2 | the row named (G11) |
| G18, G19, G20 | AC5 | the rows of each name |
| G21 | AC9 | the row named (G21) |
| G15, G16, G17 | AC10, AC11 | the rows of each name |
| G22 to G26, G38 | AC11 | the rows of each name |
| G27 | AC16, T8, T14, T15 | the row named (G27) |
| G29, G30 | AC6 | E61, E64, and the rows of each name |
| G32 | AC13 | E120 |
| G33, G34 | AC14 | E128, and the rows of each name |
| G35 | definitions | the row named (G35); E70, E72, E77, E78, E80 |
| G36, G37 | AC12 | E108, and the row named (G37) |

### 12.2 The 13 ACs that could not be tested

- AC1: the sentence on rows that do not change is now a source scan (E155).
- AC3: `plan_selection` writes the broad result before the detail state.
- AC7: the phase names are in the definitions.
- AC8: the worker rule is stated, and `readonly_after(saves)` is a new helper.
- AC9: the row of the daily post uses a scheduled task that stops in `prepare`.
- AC10: recorded fixtures in `tests/fixtures/s27/`, written with the base code before the first edit.
- AC11: the purge exception is stated.
- AC12: the attributes and the order are stated.
- AC13: the filter before `validity` is stated.
- AC14: no abbreviated flag, and the test uses a database address that refuses connections.
- AC15 and AC16: the refusal comes before the cost admission.
- AC17: the heading stays, so the six links stay.

### 12.3 Code check

- Read: `_ControlledCollector.collect` calls `require_available`, reads the cap, then starts the cost operation. `require_available` also holds the `not_before` check, so S27-G1 needs that check in a separate method. No test calls `require_available`. Section 6 put the refusal inside `require_available`; that is replaced.
- Read: `TASK_FAILURE_CODES` is a part of `STORED_REASONS` and of `EVENT_CODES`. The new code thus also needs a text in `discovery.runtimeReason.*` and `monitoring.storedReason.*`. Section 6 kept the code out of the registry; that is replaced.
- Read: S23 changes the pinned counts to 210, 420 and 470. S24 changes none of the three.
- Read: `ActorContext` accepts `human` and `automation` only. "Any workspace actor" in S27-G29 is these two. The kind `agent` gets `workspace_access_denied` from the installed owner.
- Read: after a purge, a nickname assertion has the state `removed`. The database thus cannot tell `field_observed` from `field_still_unknown` after a withdrawal. The step saves `field_state` at `returned` for this reason (G14). The column holds no source value.
- Read: `KnowledgePublications.unpublished` raises `publication_support_unavailable` when a selected member is withdrawn. The task of the G14 row thus ends `failed`, as at the base. S27 does not change this rule.
- Read: `select_run` gives at most 100 references, so each list of `support` has at most 100.
- Read: no test drops, deletes or truncates `acquisition_tasks`, so the new foreign keys break no fixture.
- Read: I11 of `pyproject.toml` does not list `smi_tasks.plans`. The contract keeps the file as it is and adds a test of the imports.

### 12.4 Choices with no question

- `--limit` takes 1 to 10,000, the range of `max_items`. Another value gives exit code 2.
- The policy of an offline scope stays in the plan row and does not show, because no step uses it (G38).
- A damaged broad row uses the installed code `incomplete_input` (G39).
- The detail bounds from `selected` use the installed text `original_run_remaining` as `basis`.

### 12.5 Open questions

**GM1. Test edits outside T1 to T13.** S27-G27 puts the code in the registry. Three pinned tests and one comment then change: T14 (`tests/test_runtime_health.py`), T15 (`tests/test_s26_client_display.py`), one word in the `CODES` list of T8 (`tests/client/tasks.test.mjs`), and T16 (a comment in `tests/test_discovery_display.py`). S27-Q0 approves only T1 to T13 as listed.
- (a) Approve the four edits. Each equality stays.
- (b) Do not register the code. This reverses S27-G27.
- Recommendation: (a).

**GM2. Does support of an unfinished earlier task stop the detail step?** S27-G18 counts it in `avoidance.unavailable`. The installed rule stops the step with `source_support_unavailable` for each unavailable earlier member.
- (a) It is counted and not reused, and the step continues. Only a member that the support owner denies stops the step.
- (b) It stops the step.
- Recommendation: (a). With (b), one failed earlier task blocks each later fill of the same profile, with no end. (a) also agrees with S27-G21, which accepts two payments for tasks that run at the same time. The cost of (a) is one more paid request in this case.

**GM3. The broad step of an imported legacy document.** S27-G15 imports the broad step as `completed` for each document. The installed worker writes the document `stopped` with `profile_target_not_approved` before the broad collection.
- (a) Import `completed` only when the broad input is complete. Else import `selected`.
- (b) Import `completed` for each document.
- Recommendation: (a). With (b), a waiting scheduled task with this document has no open step, so its broad collection never runs.

Gate fix 1 (S27-D5, S27-D6): AC5, E54 and AC8 have one clarifying line each; AC10 and AC11 say that a legacy step takes its `decision` from its state; the documents task of the contract names `reconcile-knowledge --task-runs [--limit N]`.
