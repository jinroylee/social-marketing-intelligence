# S30 focused check of the lock fixes: Validator vote

- pwd: /Users/makinarocks/smi-h2/sources/validator/b59bfa0aee8a48bea672bfb33623646b/tree
- HEAD: 907e7ee26c8494af8e1d93db55cd24b3daab50e9; branch: none (detached)
- Range: 40358b47..f02bac27, S30 lock fixes only. Check record: none covers the fix, so focused tests were run (no full suite).

Counts: BLOCKER 0, MAJOR 1, MINOR 0.

## S30-V3 (MAJOR, REAL, class: concurrency / lock upgrade)

**After one source of a saved query loses retention, every two concurrent P1 reads deadlock and one gives 503.**

Where: `src/smi_knowledge/queries/store.py:200-211` (`_lock_support`) with `src/smi_knowledge/store.py:267-275` (`_purge_withdrawn`), called at `:442`.

Cause (the lock upgrade that the ticket asks for):
1. `_lock_support` takes `FOR SHARE` on all interpretation rows of the result, also the rows of an observation that lost retention.
2. Later in the same transaction `read_interpretations` calls `_purge_withdrawn`, which takes `FOR UPDATE` on the same rows.
3. `_purge_withdrawn` takes this lock also when each row is already `withdrawn`, so the condition does not end after the first purge: it stays for the life of the saved query.
4. Two readers hold the shared lock and each waits for the other. PostgreSQL stops one (`DeadlockDetected`), and P1 gives 503 `unavailable`.

Expected: contract row E179 ("no deadlock, no 503"; LR3 and LR5 on the same support; LR5 and a retention revoke), item "Lock order" (line 611: "two reads never wait for each other for these rows") and S30-D3.

Input: real. A retention withdrawal or an expired policy on one of several publications of a saved query is a normal product state. The probe sets `can_retain=false` on one source with the test helper `revoke`, then does one complete LR3 and LR5 read before the concurrent rounds.

Reproduction (`probe/test_probe_withdrawn.py`; copies left active: 0; source already purged):

| Pair | No barrier, both start together | Barrier after the first lock | Same, with `FOR UPDATE` (before S30-D3) |
|---|---|---|---|
| LR3 + LR3 | 60 of 60 rounds with 503 | 20 of 20 | 0 of 20 |
| LR3 + LR5 | 60 of 60 | 20 of 20 | 0 of 20 |
| LR5 + LR5 | 60 of 60 | 20 of 20 | 0 of 20 |
| Python `read` + LR3 | 60 of 60 | 20 of 20 | 0 of 20 |

So S30-D3 introduced it: the last column changes only the lock mode of the two statements.

Other instances of the class:
- LC2, LC3, `export` and `record` beside LR3 after the loss: LR3 gives 503 in 5 of 5 rounds for each (`probe/test_probe_loss_commands.py`). The four operations alone give their normal answer (LC2 and LC3 409, no 503).
- First purge: another read already purged the source (`retrieval_purged`), and the interpretation copies are still active. LR3 + LR5: (200, 503) (`probe/test_probe_first_purge.py`).
- Two lost sources whose member order is not their ID order: a plain `KnowledgeQueries.read` beside LR3 gives LR3 503 in 5 of 5 rounds (`probe/test_probe_correction.py`). This pair also failed before S30-D3 (5 of 5, with one and with two lost sources), so S30-D3 did not introduce it; it fails E179 all the same.

Why the new tests do not show it: `tests/test_s30_lock_ask.py` runs each concurrent pair on healthy support only.

### Correction instruction

One line: in `_lock_support`, purge the copies of the observations that lost retention before the `FOR SHARE` statement, and let `_purge_withdrawn` take no update lock on a row that is already `withdrawn`.

- Behaviour to reach: no transaction takes a shared lock on a `knowledge_assertions` row and then an update lock on the same row. A row that is already `withdrawn` gets no update lock from a read. A purge still waits for a reader, and a reader still shows no purged text.
- Both parts are necessary. The filter alone leaves the first-purge case. The order alone leaves the update locks in member order of the plain read.
- Failing test to commit first: `tests/test_s30_lock_ask.py::test_e179_two_p1_reads_after_a_retention_loss_do_not_deadlock`. Input: the fixture `saved`; `revoke(db, observation, can_retain=False)` for one member with interpretations; one LR3 and one LR5 read; then 20 rounds with a barrier for each pair LR3+LR3, LR3+LR5, LR5+LR5, and for LC2, LC3, `export`, `read` and `record` beside LR3. Expected: each P1 read 200, and each operation its answer without concurrency (LC2 and LC3 409); no `DeadlockDetected`. Add the first-purge case (one `IngestedEvidence.validity` call on the lost source in place of the two reads) and the case of two lost sources with a plain read beside LR3.
- Scope limits: `KnowledgeQueries._lock_support` and `KnowledgeStore._purge_withdrawn`. `reconcile(limit=...)` keeps its result. `FOR SHARE` stays (S30-D3); `ordered_locks` stays with the same callers (S30-D1, S30-D2); no existing test is edited; `test_e25` keeps one `validity` call. If the text of line 611 or `docs/planning.md:39` no longer matches the code, change it in the same commit.
- Trial (patched in the probe, not in the product): with both parts, 0 of 5 rounds fail for each of 5 pairs with one and with two lost sources, and the first-purge case gives (200, 200).
- Non-binding: `_lock_support` already receives `can_retain` for each member from its `validity` call, so no new read is necessary.

## Checked and correct (healthy support)

- 13 readers of `READERS` beside LR3 and beside LR5: at least 20 rounds for each pair, half in each direction. No 503, no `DeadlockDetected`, and no lock wait.
- LC2 and LC3 beside the plain query, the comparison, the R14 shortlist view, the publication, LR3 and LR5: 20 rounds each, all 200.
- The four concurrent calls of E179 (two LR3, one LC2, one LR5): 40 rounds without a barrier, all 200.
- Purge and reader: a purge waits for a reader, a reader waits for a running purge and shows no purged text, and a retention loss is seen by the next read (9 tests of `tests/test_s30_lock_ask.py` pass).
- Other paths that share the rows and write later (`save`, `publish`, `prepare_support`, search, graph pages, alert investigation), by code reading: only `_purge_withdrawn` and the search take an update lock, and only `_lock_support` takes the shared lock before it.
- The three type annotations of `src/smi_knowledge/store.py` change no behaviour.
- Existing tests: no existing test file is edited in the range. `tests/client/learning-render.mjs`, a render helper, gets one more output key.
- `tests/test_knowledge.py`, `test_knowledge_queries.py`, `test_publications.py`: 48 passed. `test_monitoring_planning.py`, `test_operational_reviews.py`, `test_operational_reviews_isolation.py`, `test_s30_owners.py`: 90 passed.
- `tests/test_graph_pages.py`: 178 passed, 2 failed (`test_e16...[depth_10000]`, `test_e53_e57...[depth_10000-knowledge_query_results-coverage]`), the 2 known Python 3.14 failures. `test_e25` passes.
@@QUEUE@@

The probes and their runner are in `probe/`; the run logs are in the `runs/` directory of the generation.
