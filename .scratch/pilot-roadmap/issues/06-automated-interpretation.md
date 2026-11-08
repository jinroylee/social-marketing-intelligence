# S06. Automated catalog-scoped caption interpretation

Status: resolved
Assignee: Implementor (Agent 1), `term_6dcfd528-36b5-453d-9965-44c3ae910b2b`
Task: `task_37dd90191b32`
Dispatch: `ctx_7cd4a9ebf9e4`
Branch: `integration/pilot-roadmap`
Baseline: `8b205ca`; claim-time HEAD `9929ae5` adds coordinator scratch records only.

## Contract and blockers

Implement [S06](../../../implementation-roadmap/specs/06-automated-interpretation.md) for marketers who need task-discovered posts to carry supported brand/product claims through existing queries, campaign comparison and graph reads. Keep the deterministic rules, provisional attribution and exact source dependencies.

Read [accepted requirements](../../../docs/functional-requirements.md), [interface contract](../../../docs/implementation-spec.md), [requirement trace](../../../implementation-roadmap/traceability.md), [shared adapter contract](../../../implementation-roadmap/architecture-target.md#shared-contract), [knowledge contract](../../../docs/knowledge.md), [task contract](../../../docs/tasks.md), [domain rules](../../../docs/agents/domain.md), [pinned-support ADR](../../../docs/adr/0002-pinned-support-current-policy.md) and [task-session ADR](../../../docs/adr/0005-task-session-effect-ownership.md). Follow `/poteto-mode` and owner instructions.

The only direct blocker is [S01](01-stable-verification-clock.md), resolved with a complete real-PostgreSQL shared check of 911 tests and no production policy changes. S04 subsequently completed with 1,078 Python tests and 49 Node tests in its shared check. These are recorded prerequisite results, not S06 verification. External provider and human validation remain separate. S05 is not a dependency of this task.

## Gap analysis

- `KnowledgeStore.prepare` only accepts frozen datasets. `knowledge_runs.dataset_id` is mandatory and references `evidence_sets`; `read_interpretations` resolves policy and support through that dataset. There is no support-based run storage. Creating fake datasets would violate the publication boundary.
- `IngestedEvidence.read` already accepts exact `SupportReference` selections and caller connections, applies workspace/synthetic/current-policy checks and retains owner locks. Reuse it rather than querying ingestion tables from knowledge.
- The worker persists exact prepared support on its attempt before publication, but publishes no `interpretation_ids`. Its publication receipt validation currently rejects any interpretation IDs, so recovery must pin and validate the new IDs as well as the existing run/support/receipt.
- Catalogs are immutable registered workspace configuration. There is no active/inactive lifecycle. `list_catalogs` needs a caller-transaction option if used during fenced preparation.
- Queries scan newest publications first, but deduplicate a bundle including interpretation IDs after matching. Reinterpretation therefore produces duplicate members and can allow older claims to satisfy a query even when a newer current publication supersedes them.
- Existing task coverage is JSON. It can persist source-free catalog/method/claim IDs, counts and interpretation status without a dedicated task column. Failure boundaries must not swallow ownership/session loss or observer interruptions.

## Acceptance criteria

1. **S06-A01.** A real-PostgreSQL keyword task over simulated retained captions mentioning a registered brand/product commits supported provisional claims with exact caption assertion IDs and Unicode spans. The public query returns those published claims and omits `caption_interpretations_not_published` for that member. Existing graph mention projection and campaign support consume the same claims without new identity/endorsement/causation assertions. No model/provider call is added. Cover multiple catalogs, no catalog, no caption, zero matches and workspace/synthetic isolation.
2. **S06-A02.** A forced deterministic interpretation failure rolls back incomplete claim work, commits the eligible source members, and exposes source-free `interpretation_failed` coverage with the approved outcome semantics. Source publication permissions still apply. Ownership loss, database/session failure and observer interruptions remain recoverable interruptions rather than interpreted failures. Successful catalogs/claim IDs and failures follow the approved all-or-nothing policy.
3. **S06-A03.** Explicit reinterpretation uses a new request identity and successor publication. New public searches return at most one member for the same observation/derivation and prefer the newest current publication before evaluating claim filters. Old pinned result membership/claims remain unchanged. Reinterpretation of a separate observation remains distinct evidence. No implicit acquisition or broad refresh command is added.
4. **S06-A04.** Interrupt after interpretation commit and before publication, then resume with the same task/catalog/method request identity. Keep one interpretation run per catalog, the exact original claim IDs, one task publication/receipt, the original producer and exact support/run lineage. Also test lost publication acknowledgment, repeated/concurrent preparation, changed-payload conflicts and terminal/idempotent retries. Catalog registration after preparation cannot silently change the pinned selection.
5. **S06-A05.** Withdraw or remove retention on supporting observations, then reopen public interpretation/publication/query reads. Retained interpretation values and excerpts are physically purged and new reads return governed tombstones or exclude the member. Retrying the same interpretation request never recreates purged copies. Restored process/display permission alone cannot resurrect a tombstoned claim. Preserve frozen-dataset behavior.
6. Run focused public-operation tests sequentially against real PostgreSQL with simulated external I/O, then `uv run --locked python tools/check.py` to completion. Update knowledge/tasks contracts, physical ERD, architecture as needed and owner instructions in the same change. Provide exact commands, outputs, commit SHAs and limitations in the S06 report.

## Plan-gate questions

1. **Catalog selection.** With no active flag installed and new catalog semantics excluded, may “active catalogs” mean all registered catalogs in the task workspace? I propose pinning their sorted IDs when support is prepared, inside the execution transaction. Empty selection records `no_catalogs`; catalogs registered after that checkpoint require explicit reinterpretation.
2. **Storage exception.** The spec says schema change only if task coverage needs a column, but existing runs cannot represent non-dataset support. Approve a minimal knowledge-owned schema extension instead of fake datasets: nullable `dataset_id`, source-free exact support on support-based runs, an exclusive dataset/support constraint and a unique support-run key `(workspace, catalog, method_version, request_id)`. Existing frozen runs and their unique key remain unchanged. Task interpretation state can use existing coverage JSON without a task column.
3. **Request identity and recovery.** Approve `request_id=task:{task_id}` for initial work, catalog ID and extraction method as the other unique-key components, and exact support validation on retries. Pin catalog IDs, method, claim IDs and coverage durably on the task's prepared attempt/coverage and validate them in the task-owned publication receipt. An explicit caller-supplied fresh request is required for reinterpretation; recovery retains the original producer and prepared selection.
4. **Failure scope and outcome.** Should deterministic extraction/validation failure roll back the whole catalog batch and publish source members with `interpretation_failed` and `partial_update` (my proposal), preserving collection failures if already present? This avoids a silent mixed catalog result. I propose catching bounded interpretation-domain failures around a transaction/savepoint, never ownership loss, database errors or observer interruption, and storing only stable failure codes rather than source text/raw exceptions. Successful zero-claim processing remains successful interpretation coverage.
5. **Successor selection.** Approve deduplication by `(observation_id, derivation_id)` at the newest current publication before applying query filters. Thus a newer zero-claim publication can replace old claims in new searches; historical pinned results retain old exact claims. Distinct derivations and observations stay distinct. Existing publication scan/result bounds remain explicit; no new semantic merging or catalog union is introduced.
6. **Explicit operation and coverage surface.** Is composing the new public `prepare_support` port with existing `KnowledgePublications.publish` using new request IDs sufficient for explicit reinterpretation in this ticket, exercised in public-operation tests and documented? I propose no new CLI/UI mutation endpoint. Existing task coverage reads will display the new status/counts through the bilingual coverage component, with no source-copy/debug fields.

## Planned approach

Extend knowledge-owned preparation and reads to accept exact ingested support on the caller's fenced connection, retaining immutable catalog/method/request identity and current policy cleanup. Persist the worker's catalog and interpretation frontier with prepared support, run the deterministic extraction batch before publication, isolate domain failures and publish the saved interpretation IDs atomically with members and the task receipt. Adapt receipt recovery to compare those IDs and preserve original attribution. Change only new query selection to prefer the newest current observation/derivation publication. Verify the five behaviors through public owners and simulated keyword work, keep frozen preparation/withdrawal/recovery tests intact, update owner docs/ERD and coverage labels, then run the shared check and commit explicit paths.

## Throughput checkpoint

- Blocking first steps. Submit this plan and wait for the coordinator's decision before any application edit or S06 test run.
- Independent workstreams. Grounding, implementation and tests remain in this one implementor; the coordinator owns separate review and validation.
- Shared mutable state. One code writer and one PostgreSQL test process. Task mutations stay on their execution connection; immutable publications/results keep historical state separate.
- Smallest safe decomposition. One coupled knowledge/worker/recovery/query change; avoid competing implementation writers or a broad architecture exercise for the pinned single-pass contract.

## Decisions

The coordinator returned `PLAN APPROVED WITH CONSTRAINTS` for this task/dispatch. The full binding [Answerer decision](../answers/S06-plan-gate.md) is copied below. The narrow knowledge storage exception is explicitly approved; task state stays in existing JSON. The coordinator separately placed Phase 2 on HOLD until an explicit go after the 07:38 KST quota reset. No application changes or S06 tests have been performed. Re-check git state when re-engaged.

### Binding S06 plan-gate decisions

Reviewed the [questions](S06-plan-gate-question.md), [S06 spec](../../../implementation-roadmap/specs/06-automated-interpretation.md), issue, knowledge/task contracts, physical schema/ERD, extraction/publication/query/worker paths, relevant requirements and FR-A02/FR-A03/FR-G02/PROP-17 traceability. ADRs 0001/0002/0005 and earlier plan gates remain binding.
This approves the bounded implementation plan. It does not establish actual source/model readiness or human semantic usefulness.

#### 1. Registered catalogs as the active selection

DECISION: approve with constraints.
With no installed active flag, all registered catalogs in the task workspace are the available deterministic interpretation configuration.
Do not add activation semantics or reinterpret S02's default catalog as a filter over existing registered catalogs.

- Read through the knowledge owner and pin the sorted catalog IDs with immutable digest/method context at the fenced preparation checkpoint. Selection and checkpoint must share the intended transaction/frontier; no task-owned query of knowledge tables.
- An empty selection records `no_catalogs` and still permits eligible source publication. Later catalog registration cannot enter a resumed batch; it requires explicit new interpretation work.
- Keep per-catalog provenance, ambiguous literal matches, and provisional status. Do not merge catalog identities, infer endorsement/Creator identity/causation, or silently truncate the selection and report it complete. Preserve existing finite support/claim limits with explicit limitations.

#### 2. Knowledge-owned storage extension

DECISION: approve with constraints.
The schema sentence in the plan is too narrow for the required support-based port: existing non-null dataset runs cannot truthfully represent this input.
Approve the minimal knowledge-owned extension as an implementation necessity, without inventing datasets or new product/catalog semantics; no human policy decision is needed.

- Permit nullable `dataset_id`, exact source-free support references on support-based runs, and an exclusive dataset-versus-support constraint. Preserve existing frozen rows, IDs, foreign keys, request behavior, and their unique key.
- Scope the new unique `(workspace, catalog, method_version, request_id)` key to support-based runs. Retain exact ordered observation/derivation/assertion/metric membership and a stable comparison/digest for changed-input conflicts; never copy source values into run metadata.
- Use existing task coverage/prepared JSON for task interpretation state. No unrelated table, task column, schema cleanup, or generic run abstraction is authorized. Record this narrow plan exception in the issue and update migration, physical ERD/dictionary, knowledge/tasks docs, and owner instructions together.
- Upgrade and reopen a database containing frozen runs/publications/queries. Both input variants must use their own public source readers and retain the same policy/retention cleanup guarantees.

#### 3. Request identity and fenced recovery

DECISION: approve with constraints.
`task:{task_id}` plus catalog and extraction method is an appropriate stable initial preparation identity.
Recovery must reopen the exact prepared work, not discover new catalogs, remap support, or relabel the recovery worker as its original producer.

- Pin the original support, catalog selection, method, run/claim IDs, producer, interpretation outcome, and coverage on the prepared attempt under `TaskExecution`. Compare exact inputs on retries; changed payloads conflict. A fresh explicit request identifies reinterpretation.
- Preparation and checkpoints join the caller's fenced ownership connection; concurrent equal preparations yield one run per catalog. Commit successful interpretation work and its durable task linkage before the publication stage; an interruption afterward reuses the same IDs.
- Publish members, selected claim IDs, and the task-owned publication receipt atomically. Extend receipt recovery to validate those exact IDs plus original ordered support/run lineage/producer, including lost publication acknowledgment and withdrawal. A matching request string or public publication alone never establishes task ownership.
- A checkpointed failed interpretation is also an exact result, not permission to silently rerun a different batch. No source/model acquisition, new capture freshness, or additional paid dispatch is authorized by recovery or reinterpretation.

#### 4. All-or-nothing interpretation failure and task outcome

DECISION: approve with constraints.
Roll back the whole selected catalog batch on a deterministic extraction/claim-validation failure, then publish eligible source members with `interpretation_failed` and `partial_update`.
This is a usable source update with an explicitly failed interpretation stage, rather than a successful interpreted update or a wholly failed publication.

- Use a savepoint/transaction around the complete batch. After rollback, publish no successful-looking subset or phantom run/claim IDs from that batch; keep the pinned selection and stable source-free failure code/counts.
- Catch only enumerated interpretation-domain failures at that boundary. Ownership/session/database errors, observer interruptions, source-policy loss, and publication conflicts retain their ordinary recovery/refusal behavior; never broadly catch `EvidenceError` or every exception as an interpretation failure.
- Recheck normal source permissions and derivation health before publication. The promise applies to still-eligible members, never denied support. Without a committed usable subset, preserve normal failure/no-update semantics rather than fabricating `partial_update`.
- Preserve prior collection/mapping/limit failures and their original phase/code; add interpretation status separately. If interpretation is the only execution failure, retain its explicit phase/code. Update the task outcome documentation to include this partial-update cause.
- Successful processing with zero literal claims is not failure. Distinguish `no_catalogs`, missing caption, zero matches, failed interpretation, and published claims in truthful coverage; absence of claims must not imply that supported mentions were published.

#### 5. Successor selection before filters

DECISION: approve with constraints.
For new searches, choose the newest current publication per `(observation_id, derivation_id)` before claim/text and other query filters.
Otherwise an older matching interpretation could reappear after an explicit zero-claim successor, defeating the requested replacement behavior.

- Use the owner's deterministic publication-time/ID order within the existing visible bounded publication sample. Preserve workspace, synthetic, current derivation, process/display checks, and explicit scan/result truncation.
- Do not fall back to older claims when the chosen successor has zero, withdrawn, or filter-nonmatching interpretations. Never union catalogs or borrow assertion/metric/claim membership from another publication. Distinct observations and derivations remain distinct evidence.
- Saved query manifests, answers, comparisons, and shortlist histories still reopen their original exact membership under current policy. No historical result is deduplicated again, rewritten, or silently refreshed.

#### 6. Public operation and coverage surface

DECISION: approve with constraints.
The public `prepare_support` port followed by existing `KnowledgePublications.publish` is sufficient for explicit reinterpretation in S06.
The shipped worker supplies the automatic end-to-end path; a new CLI/UI mutation endpoint would add scope without being required here.

- Keep the pinned port's exact-support/catalog/actor/request/caller-connection contract, explicit synthetic-use control, and public read/purge behavior. Document a runnable public-Python successor recipe using fresh request identities, selected claims, and the existing publication operation.
- Add only source-free status/count coverage labels to the existing task display using S04 EN/KO/catalog conventions. Do not export excerpts, raw exceptions, support-debug dumps, or invent governed display deadlines. No new business screen or acquisition command.

#### Acceptance coverage and required refinements

The five proposed behavioral criteria cover S06-A01 through A05 without weakening them; the sixth verification item remains required.

| ID | Required evidence or correction |
| --- | --- |
| A01 | Use the actual keyword worker/public publication/query path for exact Unicode spans, caption assertion IDs, catalog provenance, graph mentions, and campaign support. Matching supported claims remove the absent-interpretation flag; no-catalog/no-caption/zero-match cases remain honest. Include multiple catalogs, workspace/synthetic boundaries, and zero added model/source calls. |
| A02 | Force failure after some batch work to prove full rollback, no published subset of claims, source-member publication, `interpretation_failed`, and `partial_update`. Preserve existing collection failure context; separately prove observer/ownership/database interruptions are not classified as deterministic failure. |
| A03 | Show a newer zero-claim/nonmatching successor suppresses older matching claims before filtering, with one current member per observation/derivation and unchanged old pinned results. Include distinct captures/derivations and deterministic ordering. |
| A04 | Cover post-interpretation crash, new catalog registration before resume, concurrent equal preparation, changed-input conflict, lost publication acknowledgment, receipt collision, original producer, and exact support/run/claim lineage. No duplicate claims/publications/events or blind acquisition. |
| A05 | Check physical null/purge of retained interpretation values/excerpts through public read-triggered reconciliation after withdrawal, retention loss, and expiry. Same-request retries and permission restoration cannot reconstruct tombstoned copies. Include support-based and legacy frozen runs and independent publication/query consumers. |

Run focused real-PostgreSQL checks and the complete shared check sequentially with simulated external I/O, preserving all existing assertions and policies. Keep migration/ERD/contracts, bounded coverage translation checks, commands/results/commit evidence, and genuine limitations in the completion report.
Drop model interpretation, new catalog lifecycle, semantic identity merging, broad refresh/acquisition commands, generalized workflow storage, and new UI mutations. Existing product requirements remain intact.
ESCALATE: none. The narrow storage exception and outcome clarification are within this required local implementation; live authority, credentials, and human semantic acceptance remain separate gates.

PLAN APPROVED WITH CONSTRAINTS


## Phase 2 execution

The coordinator gave explicit GO after the 07:38 KST reset. Rechecked HEAD `c689536`; changes since baseline are coordinator scratch records only. The approved knowledge storage exception and all binding constraints above govern implementation. The issue was the only new S06 file at resumption.

## Completion

Implemented and verified on `integration/pilot-roadmap`. The application implementation is `1fef7d212123f95f98c1e81734e7449730d170cb`; claim-local source reading is corrected in `8b763bd45d6150edfa60f040511eb3b7121a0d82`. Consumer boundary/provenance tests are aligned in `cd8a61ba710b083f8729125703d9a30bb3d22f6c` and `901f28d4164547efcd8a74d795ac444009b45ffb` without weakening publication refusal or historical span checks.

The complete `uv run --locked python tools/check.py` run at `901f28d4164547efcd8a74d795ac444009b45ffb` exited **0**. It reported **1,122 Python tests passed in 779.81s** and **49 Node tests passed**, plus passing lint, local links, ERD coverage, instruction symlinks and catalog checks (51 EN/KO keys, 54 references). Its own revision/timestamp/exit record is `../implementor/S06-shared-check-final.json`. There are no skips, xfails or deselection in that complete run.

All S06-A01–A05 criteria are addressed by the public-operation evidence in [the final report](../implementor/S06-r0-report.md). Focused runs pass 160 owner tests, 24 assistant/lineage tests, 92 knowledge tests after the final claim-local fix, and 29 operational review tests. The HTTP-fed Node coverage harness checks actual bundled EN/KO labels and stable element identity. These are separate overlapping commands, not an additive test total.

The report retains initial failures and the intentionally interrupted run alongside their corrections. Reproducers cover producer retry identity, caller-owned rollback, copy cleanup outside selected claim IDs and claim-local synthetic visibility. Deterministic batch failure publishes still-eligible members with explicit partial interpretation coverage; current source policy and task ownership retain their ordinary refusal/recovery semantics.

Knowledge/tasks contracts, architecture, physical ERD/dictionary, and owner instructions are updated with the approved storage exception. Interpretation uses all registered workspace catalogs without new catalog lifecycle semantics, performs no model/provider I/O, and retains provisional exact source support. No push, live-provider execution, browser automation or actual human semantic/language acceptance was performed. Independent coordinator review/validation and the separately assigned human/live readiness work remain outside this implementor ticket.


### Correction round 1

Task `task_672415273d6b`, dispatch `ctx_21f67f2bd724`, starts at `d7608ef`; product baseline remains `901f28d`. The binding [product-owner clarification](../answers/S06-r1-clarification.md) overrides the Validator's F1 rejection and governs both corrections. F1 attributes interpretation to the execution that commits its outcome, not to the earlier input selection. F2 preserves the seven installed lineage failure codes, projects only approved scalar interpretation status/counts, and documents interpretation versus publication policy refusal. Exact source/catalog/method/request pinning, receipt validation, failure phases, policy exception handling and committed historical outcomes remain intact.

Both S06-R1-F1 and S06-R1-F2 are implemented in `27c716191b6fb014c4bd5ee8c384536e2b6907cb`. Producer attribution now commits with successful, no-catalog or deterministic-failure interpretation outcomes; selection and rollback establish no new producer, and later publication/recovery retains the committed actor. Exact input/receipt identity and separate acquisition/resume attribution remain intact. Lineage preserves the seven installed S06 reasons and projects a finite whitelist of interpretation status and nonnegative JSON-safe scalar counts, with no recovery manifest. Both policy detection boundaries are documented and retain their original refusal phases.

Before the product fix, the new regressions reproduced the defects with **12 failed, 6 passed in 13.03s**. Sequential focused verification then passed **76 changed task/concurrency/lineage tests**, **50 automated-interpretation tests**, and static checks with **49 Node tests**. The required complete `uv run --locked python tools/check.py` ran once to completion and exited **0**, reporting **1,137 Python tests passed in 795.97s**, plus **49 Node tests** and passing lint/docs/ERD/symlink/catalog checks. Its own revision/timestamp/exit record is `../implementor/S06-r1-shared-check.json`.

The correction report is [S06-r1-fix-report.md](../implementor/S06-r1-fix-report.md). No schema, audit table, new stage/timeline, policy exception-boundary change, historical rewrite, push or live/human execution was introduced. Independent review round 2 and separately assigned human/live readiness remain outside this implementor correction.
