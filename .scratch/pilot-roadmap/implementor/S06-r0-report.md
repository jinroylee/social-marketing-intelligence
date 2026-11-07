# S06 implementation report

## Implementation summary

Task-discovered posts need supported catalog-scoped caption claims so marketers can use brand/product evidence in queries, graph mentions and campaign criteria. The worker now prepares deterministic provisional claims before publication and preserves exact preparation/publication recovery.

The implementation follows the binding [plan-gate decisions](../answers/S06-plan-gate.md), recorded in the [execution issue](../issues/06-automated-interpretation.md). The coordinator explicitly released Phase 2 after the quota reset. No live-provider or human semantic acceptance is claimed.

The knowledge owner adds `prepare_support` and source-free `preparation_metadata`. Support runs retain exact ordered IDs and input/producer identity in existing run storage, with an exclusive dataset/support input constraint and a partial support-run unique key. Frozen datasets retain their existing identity and readers. Each catalog batch uses one savepoint, preserves the 1,000-claim bound and leaves caller-owned preparation uncommitted until the caller commits.

Tasks pin all registered workspace catalogs/digests, method, request and preparation producer with exact support. Successful run/claim IDs or the failed batch outcome commit in existing coverage JSON on the fenced execution connection. Eligible source members still publish after an enumerated deterministic failure as `partial_update` with `interpretation_failed`. Source-policy loss, database/session loss and observer interruptions retain refusal/recovery behavior. Publication and the task receipt commit together; receipt recovery checks exact source and knowledge lineage independently of current value availability.

New queries choose the newest current publication per observation/derivation before filters. A zero-claim or nonmatching successor suppresses older claims, while pinned historical results keep their original membership. Retention cleanup purges all workspace-owned copies of an affected observation, including claims omitted from a publication. The existing task display adds EN/KO status/count labels without exposing recovery claim IDs or source wording.

## Files changed

Captured with `git diff --stat 8b205ca..HEAD` at verification revision `901f28d`. Earlier coordinator-owned dispatch/answer/state commits appear in this baseline comparison; they were not staged or edited by the implementor. The final evidence commit adds this report, the execution issue and verification artifacts.

```text
 .../answers/S06-plan-gate-question.md              |  29 ++
 .scratch/pilot-roadmap/answers/S06-plan-gate.md    |  85 ++++
 .../dispatch/ctx_7cd4a9ebf9e4-S06-implementor.md   | 103 +++++
 .scratch/pilot-roadmap/orchestration-state.md      |  12 +-
 docs/architecture.md                               |   7 +-
 docs/data-model.md                                 |   9 +-
 docs/knowledge.md                                  |  48 +-
 docs/tasks.md                                      |  14 +-
 src/smi_knowledge/AGENTS.md                        |   4 +-
 src/smi_knowledge/__init__.py                      |   4 +-
 src/smi_knowledge/queries/AGENTS.md                |   2 +
 src/smi_knowledge/queries/store.py                 |   8 +-
 src/smi_knowledge/schema.sql                       |  10 +
 src/smi_knowledge/store.py                         | 230 ++++++++--
 src/smi_review/static/client/catalogs.mjs          |  22 +
 src/smi_review/task_views.py                       |  26 +-
 src/smi_tasks/AGENTS.md                            |   2 +
 src/smi_tasks/store.py                             |  30 +-
 src/smi_tasks/worker.py                            |  68 ++-
 tests/client/task-coverage.mjs                     |  33 ++
 tests/test_assistant_enrichment.py                 |   2 +-
 tests/test_automated_interpretation.py             | 503 +++++++++++++++++++++
 tests/test_operational_reviews.py                  |  25 +-
 tests/test_task_concurrency.py                     |   4 +-
 tests/test_task_lineage.py                         |   2 +-
 tests/test_tasks.py                                |   4 +-
 26 files changed, 1207 insertions(+), 79 deletions(-)
```

## Affected components and blast radius

- Knowledge persistence and public readers now support both frozen and exact ingested inputs. Migration coverage preserves frozen run/publication/query IDs and supports mixed claim reads.
- Worker preparation, task coverage and receipt recovery share the existing execution session. Source collection, canonical mapping, spending admission and live authority are unchanged.
- New current-KB searches, and their graph/comparison/answer consumers, use successor selection before filters. Historical manifest reads remain exact. The existing publication-scan/result bounds stay explicit.
- Knowledge-owned retention cleanup spans copies of an observation across runs in its workspace. Source policy and observations remain ingestion-owned.
- Task HTML adds only translated coverage status/counts. Node/loopback checks establish technical label behavior, not browser layout or translation quality.

## Acceptance criteria addressed

| Criterion | Evidence |
| --- | --- |
| S06-A01 | `test_keyword_worker_publishes_exact_multicatalog_claims_for_query_graph_and_campaign` executes keyword acquisition over simulated captions, automatic preparation/publication, public queries, exact Unicode spans/assertion IDs, graph relationships and satisfied campaign criteria. It checks two catalogs, provisional attribution, one source request and synthetic/workspace exclusion. `test_real_claim_subset_does_not_depend_on_unselected_synthetic_batch_member` verifies claim-local visibility without changing whole-run retry/receipt membership. `test_no_catalog_missing_caption_zero_matches_and_no_retention_are_distinct` covers honest zero-claim states. |
| S06-A02 | `test_failure_after_first_catalog_rolls_back_all_claims_but_publishes_source` fails after the first catalog produced work, checks zero persisted runs/claims, source publication and partial outcome, and preserves a preexisting ingestion failure. Failure-checkpoint recovery, claim-limit coverage, and observer/database/ownership/source-policy interruption tests exercise separate failure semantics. |
| S06-A03 | `test_successor_selection_precedes_filters_and_keeps_historical_results` publishes new selected claims, a nonmatching successor and a zero-claim successor; new queries contain one member and cannot resurrect the old product claim. Historical result membership/claims remain unchanged. Existing query/publication suites retain distinct capture, derivation, ordering and current-policy checks. |
| S06-A04 | `test_crash_recovery_keeps_catalogs_claims_receipt_producer_and_no_acquisition` interrupts three committed frontiers, registers a later catalog, removes the response file and recovers exact run/claim/support IDs with one receipt/event and one request. Concurrent preparation, producer/input conflicts, caller rollback, receipt collision/tampering and withdrawal after a lost publication acknowledgment have public-operation tests. |
| S06-A05 | `test_support_copy_purge_tombstones_survive_retry_and_policy_restoration` covers withdrawal/retention loss/expiry through four independent readers and checks physical NULL values/excerpts plus final tombstones. Concurrent disjoint claim reads and migration with partial legacy publication verify cleanup beyond selected claim IDs and across frozen/support runs. |
| Verification and docs | Focused real-PostgreSQL owner suites, Node/HTTP EN/KO labels, migration/docs/ERD/symlink checks and the complete shared check. The complete shared check exited 0; exact commands/results are recorded below. |

## Test results and verification evidence

All database checks use real local PostgreSQL with simulated external inputs. Test processes run sequentially. The new suite explicitly denies non-loopback sockets.

| Exact command | Result | Evidence |
| --- | --- | --- |
| `docker compose up -d --wait postgres` | Exit 0; existing container healthy. | Terminal run. |
| `uv run --locked ruff check src tests tools` | Exit 0. | Precommit terminal run; repeated by shared check. |
| `uv run --locked python tools/check_docs.py` | Exit 0; local links, physical ERD coverage and instruction symlinks pass. | Precommit terminal run; repeated by shared check. |
| `uv run --locked pytest tests/test_automated_interpretation.py tests/test_knowledge.py tests/test_publications.py tests/test_knowledge_queries.py tests/test_tasks.py tests/test_task_concurrency.py tests/test_keyword_discovery.py -q --tb=short` | Exit 0; **160 passed in 110.50s**. | `S06-final-focused.log` and `.exit`. |
| `uv run --locked pytest tests/test_automated_interpretation.py::test_task_http_coverage_contains_labels_and_counts_without_recovery_ids -q --tb=short` | Exit 0; **1 passed in 1.36s**. Its Node child fetches actual task HTML/bundled modules and applies EN/KO/EN with stable element identity. | `S06-ui-static.log` and `.exit`. The final focused run includes this harness too. |
| `uv run --locked python tools/check.py --static` | Exit 0; lint/docs pass, **51 EN/KO keys / 54 references**, **49 Node tests pass**. | `S06-ui-static.log`; final `S06-precommit-static.log`. |
| `uv run --locked pytest tests/test_assistant_enrichment.py tests/test_task_lineage.py -q --tb=short` | Exit 0; **24 passed in 34.74s**. | `S06-consumer-boundaries.log` and `.exit`. |
| `uv run --locked python tools/check.py` | Initial run exited 1 with **1 failed, 48 passed in 40.84s** at the old assistant withdrawal hook; its publication-refusal assertions are preserved after moving the hook to the final pre-publication checkpoint. | `S06-shared-check.log` and `.json`. |
| `uv run --locked python tools/check.py` | Deliberately interrupted, exit 2, after **262 passed in 234.41s** to fix the confirmed claim-local synthetic boundary before claiming completion. No test failure was hidden. | `S06-shared-check-interrupted.log` and `.json`. |
| `uv run --locked pytest tests/test_automated_interpretation.py tests/test_knowledge.py tests/test_publications.py tests/test_knowledge_queries.py -q --tb=short` | Exit 0; **92 passed in 56.75s** after the final claim-local fix, followed by a passing static check and 49 passing Node tests. | `S06-subset-after.log` and `.exit`. |
| `uv run --locked python tools/check.py` | Exit 1; **1 failed, 620 passed in 497.44s**. An operational review still expected duplicate same-observation publication bundles, contrary to approved S06 successor selection. | `S06-shared-check-before-consumer.log` and `.json`. |
| `uv run --locked pytest tests/test_operational_reviews.py -q --tb=short` | Exit 0; **29 passed in 18.00s** with the successor/span regression expanded. | `S06-operational-consumer.log` and `.exit`. |
| `uv run --locked python tools/check.py` | **Exit 0; 1,122 Python tests passed in 779.81s**, plus **49 Node tests passed**. Lint, documentation/ERD/symlinks and 51-key / 54-reference catalog checks pass. | `S06-shared-check-final.log` and `.json`, revision `901f28d4164547efcd8a74d795ac444009b45ffb`, own exit status 0. |

Regression evidence remains explicit. `S06-retry-before.log` shows one failed test because a changed producer did not conflict. After fixing producer binding, `S06-boundaries-before.log` shows two failed tests: idle-connection caller rollback left one committed run, and a partial legacy publication left other claim copies retained. The fixes pass in `S06-boundaries-after.log` (41 tests at that point) and in the final 160-test owner run, which adds disjoint concurrent cleanup and public workspace/synthetic boundaries. Production policies and test selection remain unchanged. Behavioral assertions track the approved successor contract without weakening publication refusal or exact span provenance. Initial adapter mistakes in new tests and checkpoint expectation corrections are retained in `S06-focused-initial.log` / `S06-focused.log`; the final logs supersede their failures.

The final check ran from `2026-11-07T23:23:01.624439+00:00` through `2026-11-07T23:36:02.270570+00:00`. The wrapper recorded the checked Git revision and exit code directly. The full run introduced no skips, xfails, deselection or weakened assertions. The baseline has 1,078 Python tests; S06 adds 44. No application changes follow the checked revision.

## Remaining limitations or concerns

- Deterministic literal interpretations remain provisional. A mention establishes neither stance, endorsement, Creator identity, efficacy nor causation.
- Registered catalogs define the automatic selection because no active/inactive catalog lifecycle exists. Later registration requires explicit new interpretation work.
- The existing 100-support/1,000-claim and bounded publication/query limits remain; a claim overflow fails the batch explicitly rather than truncating it.
- Explicit reinterpretation uses the documented public-Python preparation/publication recipe. No acquisition/refresh command, model interpretation or new UI mutation was added.
- No live-provider execution, actual browser automation or human language/semantic validation was performed. U5 remains in effect; the S25/S35 human work is separate.

## Commit SHAs

Implementation: `1fef7d212123f95f98c1e81734e7449730d170cb`.

Consumer test boundary correction: `cd8a61ba710b083f8729125703d9a30bb3d22f6c` (two hook changes, original assertions intact).

Claim-local source-selection correction: `8b763bd45d6150edfa60f040511eb3b7121a0d82` (public mixed-batch regression, reader narrowing and contract clarification).

Operational review successor/span test correction: `901f28d4164547efcd8a74d795ac444009b45ffb` (one current member, no borrowed spans, preserved historical packet).

Baseline: `8b205ca`. Phase 2 resumption observed `c689536`; the immediate implementation parent is `6f01501`, the coordinator's Phase 2 GO record. Both contain coordinator records only. The final report/issue/log commit is reported through `worker_done`; it contains only the report, issue and verification artifacts after those implementation commits.

## Implementor notes (private)

The approved storage exception avoids inventing frozen datasets for automated tasks. `Model the Domain` shaped the two exclusive run inputs and one pinned interpretation state in existing task coverage. `Test Behavior, Not Implementation` shaped checks through public keyword, publication, query, graph and campaign operations. `Prove It Works` shaped the real-PostgreSQL rollback/purge regressions and HTTP-fed production-module label checks. Those principles were read this session.

The final diff review found changed-producer retry identity, idle caller-transaction commit, partial-selection copy cleanup and claim-local synthetic visibility gaps. Retained before/after evidence records these findings. Existing recovery expectations change only at the new preparation boundary: pre-preparation handoffs can attribute work to the recovery worker; later recovery retains the pinned preparation producer. The existing task, assistant and lineage withdrawal tests still assert the same publication refusal, now interrupting at `interpretation_prepared`, the last checkpoint before publication.

`S06-subset-before.log` reproduces a real-only publication rejected because its preparation batch also contained unselected synthetic evidence. The support reader now narrows to the selected claims' original observation references while leaving full run retry/receipt membership unchanged. This is claim-local dependency handling under the approved publication contract, not new synthetic visibility authority.

The operational review span test now requires one newest member, excludes the older source-only publication, checks the exact interpreted publication/span/subject, then publishes a zero-claim successor and verifies that new packets borrow no old spans while the original packet stays pinned. Its old duplicate-member expectation was incompatible with S06-A03.
