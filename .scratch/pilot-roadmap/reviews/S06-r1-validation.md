# S06 round 1 validation

## Verdict

ACCEPTED FINDINGS: S06-R1-F2

Counts: ACCEPT 0 / PARTIALLY ACCEPT 1 / REJECT 1. The accepted portion is minor: preserve installed failure codes in lineage and correct the withdrawal documentation. No additional Validator findings were found. Targeted verification supports S06-A01 through S06-A05.

## Per-finding judgments

### S06-R1-F1: REJECT

The reported behavior is real, but the proposed change is not required by the written product-owner constraints.

**Reading applied:** "Recovery does not ... relabel the recovery worker as the original producer" means that resuming a prepared logical batch must not replace its pinned producer with the successor's identity. The handoff binds support and catalogs to a fenced preparation frontier and explicitly pins the producer on the prepared attempt. It does not require producer to mean the process that eventually commits extraction. I apply the preparation-frontier reading because it fits those requirements together, including stable request inputs and original producer retention. Requiring a separate physical executor attribution for every later effect would add a requirement.

At `src/smi_tasks/worker.py:136`, the selection checkpoint pins support, catalog context, request, and producer together. At `:360`, the worker reconstructs that producer and passes it to preparation and publication. `src/smi_tasks/store.py:488` verifies the same producer against the receipt and interpretation recorder. The initial attempt producer and actual successor remain separately attributable through `producer`, `resumed_by`, and `recovery_count`.

My PostgreSQL probe interrupted at both `publication_prepared` and `interpretation_prepared`, deleted the response file, and resumed as `validator-successor`. Both cases completed without acquisition. The preparation recorder and publication producer remained `offline-task-worker`, while `resumed_by` named `validator-successor`. The existing recovery test also passed its earlier `canonical_committed` handoff, where the successor first prepares the selection and becomes its producer. Thus attribution changes at the preparation boundary, not at an arbitrary recovery boundary.

The changed test expectations reflect the new pinned preparation contract. The binding handoff provides the justification; the implementation's updated documentation alone would not establish it. Keep the current producer pinning and receipt checks. No Implementor action is required for F1.

### S06-R1-F2: PARTIALLY ACCEPT

**Accepted concern:** the new installed source-free codes are lost in the existing lineage projection, and `docs/tasks.md:41` overstates where withdrawal is detected.

`src/smi_tasks/lineage/__init__.py:17` omits the S06 codes, so `:89` replaces them with `unclassified_failure`. My independent PostgreSQL probe produced:

| Trigger | Task failure | Lineage failure | Publication stage |
| --- | --- | --- | --- |
| Forced invalid claim support | `interpretation / invalid_interpretation_support` | `interpretation / unclassified_failure` | `published`, with `partial_update` |
| Forced invalid claim value | `interpretation / invalid_interpretation_value` | `interpretation / unclassified_failure` | `published`, with `partial_update` |
| Revoke at `publication_prepared` | `interpretation / knowledge_support_changed` | `interpretation / unclassified_failure` | `not_reached`, with `failure` |
| Revoke at `interpretation_prepared` | `publication / publication_support_unavailable` | Same as task | `failed`, with `failure` |

These are fixed operational reasons, not provider exception text. Hiding them weakens the installed source-free diagnostic contract. The sentence "withdrawal after preparation fails at publication" is also inaccurate when preparation means the selection checkpoint described at `docs/tasks.md:31`.

**Rejected portion:** moving an earlier policy refusal back to phase `publication`, or requiring its old code, is unnecessary. `KnowledgeStore.prepare_support` checks current support before extraction at `src/smi_knowledge/store.py:180`. Its ordinary `EvidenceError` escapes the interpretation-domain catch, and the worker ends with failure and no publication. Refusal remains intact, as the handoff requires. A publication stage of `not_reached` accurately describes this path. The later boundary still yields the original publication refusal, as both my probe and the existing tests show.

**Modified correction:** extend the explicit lineage allow-list for installed S06 reasons and document both detection boundaries. Keep the worker's current failure phases, policy checks, and narrow exception handling. Adding interpretation coverage or a new stage to lineage is not required: the specified task coverage display already reports status and counts. Do not export the nested recovery manifest merely to address this finding.

### Acceptance spot checks

I read the product diff and surrounding worker, knowledge, publication/query, lineage, and test contracts, then ran the complete 44-case automated-interpretation module against real PostgreSQL with external I/O blocked.

| Criterion | Independently verified evidence |
| --- | --- |
| S06-A01 | Keyword worker publishes exact caption assertion IDs and Unicode spans across catalogs. Public query, graph, and campaign consume those claims. No-catalog, missing-caption, zero-match, retention, synthetic, and workspace cases pass. |
| S06-A02 | Failure on the second catalog rolls back all batch claims and runs while publishing eligible source members as `partial_update`. Prior ingestion failure survives. Claim bounds, failed-checkpoint resume, and observer/database/ownership interruptions pass. |
| S06-A03 | `queries/store.py:188` selects observation/derivation identity before filters. The successor test verifies deduplication, nonmatching and zero-claim suppression, and unchanged historical manifests and claims. |
| S06-A04 | Crash checkpoints, pinned catalogs, exact claim IDs, original producer, atomic receipt, lost acknowledgment after withdrawal, request conflicts, concurrent preparation, caller rollback, and terminal retries pass. My separate recovery probes confirm both preparation boundaries. |
| S06-A05 | Revocation, retention loss, and expiry purge stored values/excerpts through claim, publication, query, and run reads. Retries and restored policy do not resurrect tombstones. Concurrent copy cleanup and legacy frozen-run migration pass. |

The static check also passes documentation/ERD/symlink consistency, lint, client catalogs, and 49 Node tests. I did not rerun the full Python suite: the focused module, independent probes, and existing lineage/recovery tests cover these judgments proportionately. No live-provider or human semantic acceptance is claimed.

## Implementor instructions

Only F2 needs a correction:

1. In `src/smi_tasks/lineage/__init__.py`, add the installed S06 reasons to `_FAILURE_CODES`: `invalid_interpretation_support`, `invalid_interpretation_value`, `invalid_interpretation_caption`, `interpretation_selection_limit`, `knowledge_support_changed`, `knowledge_preparation_method_changed`, and `knowledge_preparation_request_conflict`. Keep explicit membership filtering and the `unclassified_failure` fallback for arbitrary codes.
2. Amend `docs/tasks.md:41` to say that withdrawal can be refused during interpretation with `knowledge_support_changed`, or at publication with `publication_support_unavailable`, depending on when it is detected. Neither refusal commits a usable update. Keep the distinction from deterministic interpretation failures that permit eligible source publication.
3. Add public worker-to-`TaskLineage.read` regression coverage in `tests/test_task_lineage.py` or `tests/test_automated_interpretation.py`. Force an enumerated interpretation failure through the extractor and assert the original phase/code survives lineage with `partial_update` and published members. Revoke support at `publication_prepared` and assert lineage keeps `interpretation / knowledge_support_changed`, no publication, and outcome `failure`. Retain the existing later-boundary publication refusal and arbitrary-code sanitization cases.
4. Run the changed tests and `tests/test_automated_interpretation.py` sequentially, then the required shared check. Evidence of the fix is exact task/lineage code equality for the new installed reasons, unchanged policy refusal outcomes, and continued sanitization of unknown codes.

Do not change producer ownership, receipt identity, the worker failure phase, or the policy exception boundary for this correction.

## Commands run

All PostgreSQL suites ran one at a time. Reads used the explicitly authorized handoff/review paths and tracked product files. No isolated orchestration/implementor/answers/issues/dispatch content or secret files were opened, and no environment values were printed.

| Command | Result |
| --- | --- |
| `git diff --stat 8b205ca..d843e47 -- . ':!.scratch'`, followed by the product diff in bounded file groups and surrounding source/tests/docs reads | Reviewed the 22-file product change. |
| `git diff --exit-code d843e47 -- . ':!.scratch'` | Exit 0; current product matches the reviewed revision. |
| `PATH=/opt/homebrew/bin:$PATH uv run --locked pytest tests/test_automated_interpretation.py -q --tb=short -p no:cacheprovider` | 44 passed in 32.68s. |
| `PATH=/opt/homebrew/bin:$PATH PYTHONPATH=tests uv run --locked pytest -p conftest /var/folders/k1/6clt98bn44v86twdnxh8cx180000gn/T/smi-s06-validation-dtfars24/test_s06_validation.py -q -s --tb=short -p no:cacheprovider` | 6 passed in 5.07s. External probe covers two claim-failure codes, two withdrawal boundaries, and two producer/recovery boundaries. It intentionally asserts the current diagnostic defect. |
| Initial focused lineage/task command with an incorrectly transcribed withdrawal test suffix `without_claiming_update` | Exit 4; no tests ran. Resolved the real name with tracked `git grep` and reran below. |
| `PATH=/opt/homebrew/bin:$PATH uv run --locked pytest tests/test_task_lineage.py tests/test_tasks.py::test_worker_recovers_canonical_and_publication_commits_with_exact_support tests/test_tasks.py::test_withdrawal_at_publication_boundary_reports_unpublished_support_without_query_visibility -q --tb=short -p no:cacheprovider` | 17 passed in 23.19s. |
| `PATH=/opt/homebrew/bin:$PATH uv run --locked python tools/check.py --static` | Exit 0; lint, docs/ERD/symlinks, 51-key/54-reference catalog check, and 49 Node tests pass. |
| `git status --short --untracked-files=no`, `git diff --exit-code`, and `git diff --cached --exit-code` | Tracked working tree and index clean. Full status contains pre-existing untracked logs and this report. Unrelated scratch status changed between snapshots, so an initial exact whole-status assertion failed; no contents of those isolated paths were inspected. Product diff against `d843e47` remains empty. |

The probe exists outside the repository. This report is the only repository file written by validation.
