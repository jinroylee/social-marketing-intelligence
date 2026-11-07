# S06 plan-gate decisions

Reviewed the [questions](S06-plan-gate-question.md), [S06 spec](../../../implementation-roadmap/specs/06-automated-interpretation.md), issue, knowledge/task contracts, physical schema/ERD, extraction/publication/query/worker paths, relevant requirements and FR-A02/FR-A03/FR-G02/PROP-17 traceability. ADRs 0001/0002/0005 and earlier plan gates remain binding.
This approves the bounded implementation plan. It does not establish actual source/model readiness or human semantic usefulness.

## 1. Registered catalogs as the active selection

DECISION: approve with constraints.
With no installed active flag, all registered catalogs in the task workspace are the available deterministic interpretation configuration.
Do not add activation semantics or reinterpret S02's default catalog as a filter over existing registered catalogs.

- Read through the knowledge owner and pin the sorted catalog IDs with immutable digest/method context at the fenced preparation checkpoint. Selection and checkpoint must share the intended transaction/frontier; no task-owned query of knowledge tables.
- An empty selection records `no_catalogs` and still permits eligible source publication. Later catalog registration cannot enter a resumed batch; it requires explicit new interpretation work.
- Keep per-catalog provenance, ambiguous literal matches, and provisional status. Do not merge catalog identities, infer endorsement/Creator identity/causation, or silently truncate the selection and report it complete. Preserve existing finite support/claim limits with explicit limitations.

## 2. Knowledge-owned storage extension

DECISION: approve with constraints.
The schema sentence in the plan is too narrow for the required support-based port: existing non-null dataset runs cannot truthfully represent this input.
Approve the minimal knowledge-owned extension as an implementation necessity, without inventing datasets or new product/catalog semantics; no human policy decision is needed.

- Permit nullable `dataset_id`, exact source-free support references on support-based runs, and an exclusive dataset-versus-support constraint. Preserve existing frozen rows, IDs, foreign keys, request behavior, and their unique key.
- Scope the new unique `(workspace, catalog, method_version, request_id)` key to support-based runs. Retain exact ordered observation/derivation/assertion/metric membership and a stable comparison/digest for changed-input conflicts; never copy source values into run metadata.
- Use existing task coverage/prepared JSON for task interpretation state. No unrelated table, task column, schema cleanup, or generic run abstraction is authorized. Record this narrow plan exception in the issue and update migration, physical ERD/dictionary, knowledge/tasks docs, and owner instructions together.
- Upgrade and reopen a database containing frozen runs/publications/queries. Both input variants must use their own public source readers and retain the same policy/retention cleanup guarantees.

## 3. Request identity and fenced recovery

DECISION: approve with constraints.
`task:{task_id}` plus catalog and extraction method is an appropriate stable initial preparation identity.
Recovery must reopen the exact prepared work, not discover new catalogs, remap support, or relabel the recovery worker as its original producer.

- Pin the original support, catalog selection, method, run/claim IDs, producer, interpretation outcome, and coverage on the prepared attempt under `TaskExecution`. Compare exact inputs on retries; changed payloads conflict. A fresh explicit request identifies reinterpretation.
- Preparation and checkpoints join the caller's fenced ownership connection; concurrent equal preparations yield one run per catalog. Commit successful interpretation work and its durable task linkage before the publication stage; an interruption afterward reuses the same IDs.
- Publish members, selected claim IDs, and the task-owned publication receipt atomically. Extend receipt recovery to validate those exact IDs plus original ordered support/run lineage/producer, including lost publication acknowledgment and withdrawal. A matching request string or public publication alone never establishes task ownership.
- A checkpointed failed interpretation is also an exact result, not permission to silently rerun a different batch. No source/model acquisition, new capture freshness, or additional paid dispatch is authorized by recovery or reinterpretation.

## 4. All-or-nothing interpretation failure and task outcome

DECISION: approve with constraints.
Roll back the whole selected catalog batch on a deterministic extraction/claim-validation failure, then publish eligible source members with `interpretation_failed` and `partial_update`.
This is a usable source update with an explicitly failed interpretation stage, rather than a successful interpreted update or a wholly failed publication.

- Use a savepoint/transaction around the complete batch. After rollback, publish no successful-looking subset or phantom run/claim IDs from that batch; keep the pinned selection and stable source-free failure code/counts.
- Catch only enumerated interpretation-domain failures at that boundary. Ownership/session/database errors, observer interruptions, source-policy loss, and publication conflicts retain their ordinary recovery/refusal behavior; never broadly catch `EvidenceError` or every exception as an interpretation failure.
- Recheck normal source permissions and derivation health before publication. The promise applies to still-eligible members, never denied support. Without a committed usable subset, preserve normal failure/no-update semantics rather than fabricating `partial_update`.
- Preserve prior collection/mapping/limit failures and their original phase/code; add interpretation status separately. If interpretation is the only execution failure, retain its explicit phase/code. Update the task outcome documentation to include this partial-update cause.
- Successful processing with zero literal claims is not failure. Distinguish `no_catalogs`, missing caption, zero matches, failed interpretation, and published claims in truthful coverage; absence of claims must not imply that supported mentions were published.

## 5. Successor selection before filters

DECISION: approve with constraints.
For new searches, choose the newest current publication per `(observation_id, derivation_id)` before claim/text and other query filters.
Otherwise an older matching interpretation could reappear after an explicit zero-claim successor, defeating the requested replacement behavior.

- Use the owner's deterministic publication-time/ID order within the existing visible bounded publication sample. Preserve workspace, synthetic, current derivation, process/display checks, and explicit scan/result truncation.
- Do not fall back to older claims when the chosen successor has zero, withdrawn, or filter-nonmatching interpretations. Never union catalogs or borrow assertion/metric/claim membership from another publication. Distinct observations and derivations remain distinct evidence.
- Saved query manifests, answers, comparisons, and shortlist histories still reopen their original exact membership under current policy. No historical result is deduplicated again, rewritten, or silently refreshed.

## 6. Public operation and coverage surface

DECISION: approve with constraints.
The public `prepare_support` port followed by existing `KnowledgePublications.publish` is sufficient for explicit reinterpretation in S06.
The shipped worker supplies the automatic end-to-end path; a new CLI/UI mutation endpoint would add scope without being required here.

- Keep the pinned port's exact-support/catalog/actor/request/caller-connection contract, explicit synthetic-use control, and public read/purge behavior. Document a runnable public-Python successor recipe using fresh request identities, selected claims, and the existing publication operation.
- Add only source-free status/count coverage labels to the existing task display using S04 EN/KO/catalog conventions. Do not export excerpts, raw exceptions, support-debug dumps, or invent governed display deadlines. No new business screen or acquisition command.

## Acceptance coverage and required refinements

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
