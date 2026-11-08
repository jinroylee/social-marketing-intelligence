# S06 round 2 validation

## Verdict

**NO ACCEPTED FINDINGS**

The Reviewer's PASS is justified by independent inspection and targeted execution. Judgment counts are **ACCEPT 0 / PARTIALLY ACCEPT 0 / REJECT 1**, counting O1 only as a candidate required fix; the Reviewer raised no formal findings. No Validator finding is added.

Scope: cumulative product changes `8b205ca..19d5a72`, with particular attention to `27c7161`. At validation, HEAD was `ad85974`; its non-`.scratch` product diff from `27c7161` was empty. No product file was changed.

## Per-finding judgments

### O1 — REJECT as a required correction

**Observation confirmed:** with zero catalogs and withdrawal at `publication_prepared`, the task commits `no_catalogs`, then ends in ordinary `failure` with `publication/publication_support_unavailable`; lineage reports publication `failed`. With a registered catalog and the same withdrawal hook, it fails with `interpretation/knowledge_support_changed`, interpretation remains `pending`, and lineage reports publication `not_reached`.

**Evidence:** `KnowledgeStore.prepare_support` (`src/smi_knowledge/store.py:166-184`) validates the references through the ingestion reader in the empty-catalog branch, but performs no catalog extraction or extraction-eligibility check. For a new catalog run, unavailable or superseded support raises `knowledge_support_changed`. `KnowledgePublications.publish` (`src/smi_knowledge/publications/store.py:58-61`) independently refuses unavailable/currentness-lost members. My outside-repository probe reproduced both paths, plus withdrawal at `interpretation_prepared` with and without catalogs. All four cases had zero published members, no publication IDs and no task receipts; none fabricated an `interpretation_failed` partial update.

**Reasoning:** the handoff distinguishes the boundary that detects/refuses support from the time withdrawal occurs, and expressly retains the publication refusal for loss detected there. An empty catalog selection has no extraction to validate; `no_catalogs` describes that selection, not successful support publication. `docs/tasks.md:41` likewise states that loss can be refused during interpretation and retains the publication refusal at publication. Neither S06-A01..A05 nor the empty-selection constraint requires eager extraction-eligibility rejection when there is no selected catalog. Making the labels independent of catalog count would be optional consistency work, without correcting published data, recovery, authorization or an acceptance failure. Do not promote O1 into a required change.

### Independent confirmation of the clean review

| Requirement | Independently checked evidence and result |
| --- | --- |
| S06-A01 | The worker pins sorted workspace catalogs/digests through `KnowledgeStore.list_catalogs` on its selection transaction, prepares claims before publication, and publishes the exact IDs. `test_keyword_worker_publishes_exact_multicatalog_claims_for_query_graph_and_campaign` passed: exact Unicode caption spans/assertion IDs, provisional method provenance, query/graph/campaign consumption, and workspace/synthetic isolation. The no-catalog/missing-caption/zero-match/retention cases and HTTP EN/KO coverage test passed. |
| S06-A02 | The complete catalog loop is inside one savepoint; only enumerated claim failures become `InterpretationFailure`. The worker catches that subtype and keeps earlier collection/ingestion reasons. Both forced failures after first-catalog work passed, proving zero surviving runs/claims and source-only partial publication. Claim overflow and observer/database/ownership interruption cases passed. The early policy-loss probe and lineage test proved ordinary failure, no publication and publication `not_reached` when interpretation rejects support. |
| S06-A03 | `queries/store.py:188-196` records `(observation_id, derivation_id)` in `seen` before scope filtering, inside newest-first publication iteration. The successor-selection test passed for matching, nonmatching and zero-claim successors, one current member and unchanged historical manifest/claims. No acquisition or refresh command was introduced. |
| S06-A04 | `worker.py:364-377` writes the interpretation result and execution actor through the same fenced transaction/checkpoint. Selection alone records no producer, and in-memory committed coverage is assigned only after that transaction exits successfully. All nine handoff cases passed across `prepared`, `no_catalogs`, and `interpretation_failed`: successor authorship only before the interpretation commit, original authorship afterwards, exact IDs/receipt, pinned catalogs, separate acquisition/resume attribution and no reacquisition. Rolled-back observer/database/ownership cases also passed with no producer or claims before recovery. Concurrent preparation, changed-input/producer conflicts, receipt tampering/collision and lost acknowledgment after withdrawal passed. |
| S06-A05 | Support and frozen runs use their original public source readers. `_purge_withdrawn` clears all affected workspace copies in stable lock order; reads respect the persistent tombstone. All 12 support purge cases passed across revoke/retention/expiry and claims/publication/query/run reads, including retries and restored permission. Concurrent disjoint reads and legacy frozen migration/reopening also passed. |
| Latest lineage changes | The explicit map emits only installed interpretation status and seven named scalar counts. Counts require `type(count) is int` and `0 <= count <= 2**53 - 1`; the hostile-count test passed for nested values, booleans, negatives, oversized numbers and unapproved fields. My additional real-task probe confirmed all seven installed S06 failure codes survive lineage projection, while an arbitrary private code becomes `unclassified_failure` and its text is absent. |
| Documentation and surface | Inspected knowledge/tasks contracts, architecture, physical schema/ERD, owner instructions and task display changes. Static checks passed for links, physical ERD, instruction symlinks, EN/KO catalog completeness and 49 Node tests. The HTTP coverage test passed without caption or claim-ID disclosure. Existing-test edits follow the new commit boundary and successor behavior. |

## Implementor instructions

None. There are no accepted or partially accepted findings to implement. Preserve the validated product state; O1 does not require a correction for S06 completion.

## Commands run

All database tests ran sequentially against the local PostgreSQL test setup. External I/O was blocked by the existing `no_external_io` fixture for the automated suite and probe. No live provider call or real provider secret was used; no secret file or excluded orchestration/implementor/answers/issues/dispatch path was opened.

1. Read the specified spec, neutral handoff and Reviewer report; read tracked repository/development/domain guidance and relevant owner code/tests/docs using explicit paths.
2. `git diff --stat 8b205ca..19d5a72 -- . ':!.scratch'` and cumulative `git diff 8b205ca..19d5a72 -- <changed tracked paths>`; `git show 27c7161 -- <relevant task/knowledge/docs/tests paths>` and `git diff 901f28d..27c7161 -- <relevant paths>`: inspected cumulative behavior and the latest correction.
3. `git diff --stat 19d5a72..HEAD -- . ':!.scratch'` and `git diff --stat 27c7161..HEAD -- . ':!.scratch'`: empty product differences. `git rev-parse --short HEAD`: `ad85974`.
4. `uv run --locked pytest tests/test_automated_interpretation.py tests/test_task_lineage.py -q --tb=short -p no:cacheprovider`: **71 passed in 59.50s**.
5. Wrote probe code only at `/tmp/s06-r2-validator-jb8qqaob/test_validator_probe.py`, then ran `PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 PATH=/opt/homebrew/bin:$PATH uv run --locked pytest -p conftest -p no:cacheprovider --rootdir=. -c pyproject.toml /tmp/s06-r2-validator-jb8qqaob/test_validator_probe.py -q -s --tb=short`: **5 passed in 4.39s**. It covers four catalog/checkpoint policy-refusal combinations and the seven-code allowlist/unknown-code fallback. An initial probe run had four fixture/setup failures because its caption omitted the approved literal query's word `review` and therefore selected no support; corrected only the temporary probe caption before the reported successful run.
6. `PATH=/opt/homebrew/bin:$PATH uv run --locked python tools/check.py --static`: **exit 0**, Ruff, docs/ERD/symlinks, 51 EN/KO catalog keys / 54 references and **49 Node tests passed**.
7. `git status --short --untracked-files=no`: empty before and after checks. `git diff --exit-code -- . ':!.scratch'` and `git diff --cached --exit-code -- . ':!.scratch'`: exit 0. The tracked tree is clean; the only intentional repository edit is this report, and probe code remained outside the repository.

The full Python suite was not repeated: this validation directly reran the complete S06 interpretation suite, the lineage suite, the independent probes and static checks. The Reviewer's reported full-suite result remains separate evidence, not a Validator reproduction.
