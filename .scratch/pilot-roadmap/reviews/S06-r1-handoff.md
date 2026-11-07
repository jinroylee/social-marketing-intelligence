# S06 review handoff — round 1

Prepared by the orchestrator. It contains only what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/06-automated-interpretation.md`](../../../implementation-roadmap/specs/06-automated-interpretation.md).
- Branch `integration/pilot-roadmap`, commit range `8b205ca..d843e47`.
  - Product commits: `1fef7d2` (implementation), `cd8a61b` (test), `8b763bd` (fix), `901f28d` (test).
  - `d843e47` is an evidence-record commit that touches `.scratch/` only. `9929ae5`, `20f31e7`, `c689536` and `6f01501` are orchestrator commits that touch `.scratch/` only.
  - The product state at `8b205ca` equals completed S04 (`cb14b8b`).
- Review the product diff with `git diff 8b205ca..d843e47 -- . ':!.scratch'`. Paths under `.scratch/` are tracking artifacts and out of scope, except the evidence copies listed below.

## Acceptance criteria

These are the spec's S06-A01..A05, refined before implementation. A refinement may only make a criterion stricter.

1. **S06-A01:** a real-PostgreSQL keyword task over simulated retained captions that mention a registered brand/product commits supported provisional claims with exact caption assertion IDs and Unicode spans.
   - The public query returns those published claims and omits `caption_interpretations_not_published` for that member.
   - Existing graph mention projection and campaign support consume the same claims, with no new identity, endorsement or causation assertions.
   - No model or provider call is added.
   - Cover multiple catalogs, no catalog, no caption, zero matches, and workspace/synthetic isolation. Use the actual keyword worker → public publication → query path.
2. **S06-A02:** a forced deterministic interpretation failure, after some batch work, rolls back the whole catalog batch, commits the still-eligible source members, and exposes source-free `interpretation_failed` coverage with a `partial_update` outcome.
   - No subset of the failed batch's claims, runs or claim IDs is published.
   - Source publication permissions still apply. Existing collection failure context is preserved.
   - Ownership loss, database/session failure and observer interruptions remain recoverable interruptions, not interpretation failures.
3. **S06-A03:** explicit reinterpretation uses a new request identity and a successor publication.
   - New public searches return at most one member per `(observation_id, derivation_id)` and choose the newest current publication **before** claim/text and other query filters.
   - A newer zero-claim or nonmatching successor suppresses older matching claims.
   - Old pinned result membership and claims remain unchanged. Distinct observations and derivations remain distinct evidence. Ordering is deterministic.
   - No implicit acquisition or broad refresh command is added.
4. **S06-A04:** interrupting after the interpretation commit and before publication, then resuming with the same task/catalog/method request identity, keeps:
   - one interpretation run per catalog;
   - the exact original claim IDs;
   - one task publication and receipt;
   - the original producer;
   - exact support and run lineage.

   Also cover lost publication acknowledgment, repeated and concurrent preparation, changed-payload conflicts, receipt collision, and terminal/idempotent retries. Catalog registration after preparation cannot change the pinned selection. No duplicate claims, publications or events, and no blind acquisition.
5. **S06-A05:** after withdrawal, retention loss or expiry of supporting observations, reopening public interpretation, publication and query reads physically purges retained interpretation values and excerpts.
   - New reads return governed tombstones or exclude the member.
   - Retrying the same interpretation request never recreates purged copies.
   - Restored process/display permission alone cannot resurrect a tombstoned claim.
   - Cover both support-based and legacy frozen-dataset runs and independent publication/query consumers. Frozen-dataset behaviour is preserved.
6. **Verification and docs:** focused public-operation tests run sequentially against real PostgreSQL with simulated external I/O, then the complete shared check.
   - Knowledge/tasks contracts, physical ERD/dictionary, architecture and owner instructions are updated in the same change.
   - Existing assertions and policies are preserved.

## Product-owner constraints in force

These were decided before implementation and are binding refinements.

**Catalog selection**
- All registered catalogs in the task workspace are the automatic selection. No activation semantics are added, and S02's default catalog is not used as a filter.
- The sorted catalog IDs, with their immutable digest/method context, are read through the knowledge owner and pinned at the fenced preparation checkpoint, in the same transaction/frontier. Tasks do not query knowledge tables.
- An empty selection records `no_catalogs` and still permits eligible source publication.
- A catalog registered later cannot enter a resumed batch. It requires explicit new interpretation work.
- Per-catalog provenance, ambiguous literal matches and provisional status are kept. Catalog identities are not merged. Endorsement, Creator identity and causation are not inferred. The selection is never silently truncated and reported complete. Existing finite support/claim limits are preserved.

**Knowledge-owned storage extension (approved exception)**
- Allowed: nullable `knowledge_runs.dataset_id`, exact source-free support references on support-based runs, and an exclusive dataset-versus-support constraint.
- Existing frozen rows, IDs, foreign keys, request behaviour and their unique key are preserved.
- A new unique `(workspace, catalog, method_version, request_id)` key applies to support-based runs only.
- Exact ordered observation/derivation/assertion/metric membership is retained, with a stable comparison/digest for changed-input conflicts. Source values are never copied into run metadata.
- Task interpretation state uses the existing task coverage/prepared JSON. No new table, no task column, no unrelated schema cleanup and no generic run abstraction.
- Migration, physical ERD/dictionary, knowledge/tasks docs and owner instructions are updated together.
- A database containing frozen runs/publications/queries upgrades and reopens. Both input variants use their own public source readers and keep the same policy/retention cleanup guarantees.

**Request identity and recovery**
- The initial preparation identity is `request_id = task:{task_id}` plus catalog and extraction method.
- Pinned on the prepared attempt under `TaskExecution`: original support, catalog selection, method, run/claim IDs, producer, interpretation outcome and coverage. Retries compare exact inputs, and changed payloads conflict.
- A fresh explicit request identifies reinterpretation. Recovery does not discover new catalogs, remap support, or relabel the recovery worker as the original producer.
- Preparation and checkpoints join the caller's fenced ownership connection. Concurrent equal preparations yield one run per catalog.
- Successful interpretation work and its durable task linkage commit before the publication stage. An interruption afterwards reuses the same IDs.
- Members, selected claim IDs and the task-owned publication receipt publish atomically. Receipt recovery validates those exact IDs plus the original ordered support, run lineage and producer, including after a lost publication acknowledgment and after withdrawal.
- A matching request string or a public publication alone never establishes task ownership.
- A checkpointed failed interpretation is also an exact result and is not silently rerun as a different batch.
- Recovery and reinterpretation authorize no source/model acquisition, new capture freshness or additional paid dispatch.

**Failure scope and task outcome**
- A savepoint/transaction wraps the complete catalog batch. After rollback no successful-looking subset or phantom run/claim IDs are published, and the pinned selection plus a stable source-free failure code/counts are kept.
- Only enumerated interpretation-domain failures are caught at that boundary. `EvidenceError` and arbitrary exceptions are not broadly caught.
- Ownership, session and database errors, observer interruptions, source-policy loss and publication conflicts keep their ordinary recovery/refusal behaviour.
- Normal source permissions and derivation health are rechecked before publication. The partial-update promise covers still-eligible members only, never denied support.
- Without a committed usable subset, normal failure/no-update semantics apply. `partial_update` is not fabricated.
- Prior collection/mapping/limit failures keep their original phase/code, and interpretation status is added separately. If interpretation is the only execution failure, its explicit phase/code is kept. Task outcome documentation includes this partial-update cause.
- Successful processing with zero literal claims is not a failure. Coverage distinguishes `no_catalogs`, missing caption, zero matches, failed interpretation and published claims. Absence of claims must not imply that supported mentions were published.

**Successor selection**
- The owner's deterministic publication-time/ID order is used within the existing visible bounded publication sample.
- Workspace, synthetic, current-derivation and process/display checks, and explicit scan/result truncation, are preserved.
- There is no fallback to older claims when the chosen successor has zero, withdrawn or filter-nonmatching interpretations. Catalogs are never unioned, and assertion/metric/claim membership is never borrowed from another publication.
- Saved query manifests, answers, comparisons and shortlist histories reopen their original exact membership under current policy. Historical results are not deduplicated again, rewritten or silently refreshed.

**Operation and display surface**
- Explicit reinterpretation is the public `prepare_support` port followed by the existing `KnowledgePublications.publish`, with fresh request identities and selected claims. A runnable public-Python successor recipe is documented.
- The port keeps the exact-support/catalog/actor/request/caller-connection contract, explicit synthetic-use control and public read/purge behaviour.
- The existing task display adds only source-free status/count coverage labels, using S04 EN/KO catalog conventions. No excerpts, raw exceptions or support-debug dumps are exported. No governed display deadlines are invented.
- No new CLI/UI mutation, business screen or acquisition command.

**Out of scope for S06:** model interpretation, a catalog lifecycle, semantic identity merging, broad refresh/acquisition commands, generalized workflow storage and new UI mutations. Live-provider authority, credentials and human semantic/language acceptance are separate gates.

## Implementation summary (facts)

- `src/smi_knowledge/store.py`, `schema.sql`: `KnowledgeStore.prepare_support` and source-free `KnowledgeStore.preparation_metadata`. Runs accept either a frozen dataset or exact ingested support. `__init__.py` exports `InterpretationFailure`.
- `src/smi_knowledge/queries/store.py`: successor selection per observation/derivation before filters.
- `src/smi_tasks/worker.py`, `src/smi_tasks/store.py`: catalog pinning, interpretation before publication, batch failure handling, interpretation IDs in the publication and receipt, and receipt recovery.
- `src/smi_review/task_views.py`, `src/smi_review/static/client/catalogs.mjs`: EN/KO coverage status and count labels on the existing task display.
- Tests:
  - `tests/test_automated_interpretation.py` (new) and `tests/client/task-coverage.mjs` (new).
  - Changed: `tests/test_operational_reviews.py`, `tests/test_assistant_enrichment.py`, `tests/test_task_lineage.py`, `tests/test_task_concurrency.py`, `tests/test_tasks.py`.
- Docs: `docs/{architecture,data-model,knowledge,tasks}.md` and `AGENTS.md` for `smi_knowledge`, `smi_knowledge/queries` and `smi_tasks`.

`git diff --stat 8b205ca..d843e47 -- . ':!.scratch'` reports 22 files, 979 insertions and 78 deletions.

**Blast radius:**
- Knowledge run persistence, preparation, reads and retention cleanup, for frozen and support-based runs.
- Task worker execution, coverage, outcome and publication-receipt recovery.
- Current-KB search membership, and its graph, comparison and answer consumers.
- The task HTML coverage display.
- Knowledge, task, data-model and architecture documentation.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked python tools/check.py` at `901f28d` | exit 0: 1122 Python tests passed in 779.81s, and 49 Node tests passed. Lint, docs/ERD/symlinks and the 51-key / 54-reference catalog check passed. Logs: `S06-evidence/S06-shared-check-final.log`, `S06-evidence/S06-shared-check-final.json` |
| `uv run --locked pytest tests/test_automated_interpretation.py tests/test_knowledge.py tests/test_publications.py tests/test_knowledge_queries.py tests/test_tasks.py tests/test_task_concurrency.py tests/test_keyword_discovery.py -q --tb=short` | 160 passed in 110.50s. Log: `S06-evidence/S06-final-focused.log` |
| `uv run --locked pytest tests/test_operational_reviews.py -q --tb=short` | 29 passed. Log: `S06-evidence/S06-operational-consumer.log` |
| `uv run --locked pytest tests/test_assistant_enrichment.py tests/test_task_lineage.py -q --tb=short` | 24 passed. Log: `S06-evidence/S06-consumer-boundaries.log` |
| `uv run --locked python tools/check.py --static` | passed. Logs: `S06-evidence/S06-ui-static.log`, `S06-evidence/S06-precommit-static.log` |

Earlier full shared-check runs, before `cd8a61b`, `8b763bd` and `901f28d`, failed or were interrupted. They are not claimed as passes. The baseline suite had 1078 Python tests.

The Implementor maps the acceptance criteria to the following tests, all in `tests/test_automated_interpretation.py` unless noted:

| Criterion | Tests |
| --- | --- |
| A01 | `test_keyword_worker_publishes_exact_multicatalog_claims_for_query_graph_and_campaign`, `test_real_claim_subset_does_not_depend_on_unselected_synthetic_batch_member`, `test_no_catalog_missing_caption_zero_matches_and_no_retention_are_distinct`, `test_task_http_coverage_contains_labels_and_counts_without_recovery_ids` |
| A02 | `test_failure_after_first_catalog_rolls_back_all_claims_but_publishes_source`, plus failure-checkpoint recovery, claim-limit and observer/database/ownership/source-policy interruption tests |
| A03 | `test_successor_selection_precedes_filters_and_keeps_historical_results`; `tests/test_operational_reviews.py` span/successor test |
| A04 | `test_crash_recovery_keeps_catalogs_claims_receipt_producer_and_no_acquisition`, plus concurrent preparation, producer/input conflict, caller rollback, receipt collision/tampering and lost-acknowledgment withdrawal tests |
| A05 | `test_support_copy_purge_tombstones_survive_retry_and_policy_restoration`, plus concurrent disjoint claim reads and migration with partial legacy publication |

The Implementor states these limitations:
- Deterministic literal interpretations remain provisional. A mention does not establish stance, endorsement, Creator identity, efficacy or causation.
- Registered catalogs define the automatic selection because no catalog lifecycle exists.
- The existing 100-support / 1,000-claim and bounded publication/query limits remain. A claim overflow fails the batch explicitly.
- Explicit reinterpretation is the documented public-Python recipe only.
- No live provider execution, browser automation or human language/semantic validation was performed.

## Operational notes for running checks

- PostgreSQL runs locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas. Node is at `/opt/homebrew/bin/node` (v25.2.1).
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full shared check takes about 13 minutes. `tests/test_automated_interpretation.py` alone takes about a minute. Targeted runs are fine.
- Live external providers stay simulated. Make no live calls, and set no real provider secrets.
