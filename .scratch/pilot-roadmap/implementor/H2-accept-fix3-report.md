# H2-accept-fix3 report — H2-A4 and the combined existing-test approval request

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/20e6ab11eb9a4409bc6791eb9d92ca71/tree
$ git rev-parse HEAD
e397da0e87b3a4f9d5f52e96379a1328ff50cf13
$ git branch --show-current
integration/pilot-roadmap
```

## A. H2-A4 — Response: fixed (within R138 / constraint 38)
- Test commit: 744cc0ac50cff4ad94ec2e27c549f185f55f5585 — `test(H2): failing regression for A4`. New file `tests/test_operational_reviews_isolation.py`:
  - It calls the unchanged `test_record_holds_full_input_policy_through_its_commit` through an alias (so it isn't collected twice) for both parameters.
  - Meanwhile a holder and a waiter on advisory key 937438 sit in a different database of the same server: `postgres`, the maintenance database no role suite uses.
  - Control `test_A4_unblocked_mutation_still_fails`: with `stack[1].revoke` replaced by a no-op, the test must still raise `AssertionError: source policy mutation escaped the review commit`.
- Fix commit: 0e9344691b6c27a7e3e5ed1c3e80ed55e1fc6ac5 — `fix(H2): A4 observe the review-commit pause only in the test's own database`. Only the named test's observation and waiting changed:
  - The `pg_locks` waiter query gains `AND database=(SELECT oid FROM pg_database WHERE datname=current_database())`.
  - The `pg_stat_activity` blocked query gains `datname=current_database() AND`.
  - Each wait phase has its own bounded 30 s deadline instead of one shared 5 s deadline.
  - The blocked wait also ends once the mutation has finished: a mutation that finishes before the gate commits was not held.
  - The `assert blocked, 'source policy mutation escaped the review commit'` assertion and all business assertions are unchanged.
  - No application SQL, fixture, conftest, checker, skip/xfail, retry or other test changed.
- Failing at 744cc0a: `H2-accept-fix3-A4-failing.log`. Both A4 regression cases fail at `tests/test_operational_reviews.py:403` with `AssertionError: source policy mutation escaped the review commit`; the controls pass (2 failed, 2 passed).
- Passing at 0e93446: `H2-accept-fix3-A4-passing.log`. The 4 isolation tests plus the original test alone pass (6 passed).
- Final product head 195a3ec:
  - `tests/test_role_worktrees*.py`: 850 passed in 722.26s.
  - `tests/test_operational_reviews.py` + `tests/test_operational_reviews_isolation.py`: 33 passed in 39.89s, run in a single sequential pytest process.

### Mechanism (as far as evidence allows)
- Attempt 2 failed at line 403: the first phase found a waiter pid, then "blocked" never became true. The test took that pid from cluster-wide `pg_locks` (`objid=937438 AND NOT granted`, no database filter). The review reader suite was running the same test against its own database on the same server, started within a millisecond of the validator's suite.
  - If the validator's query returned the review database's waiter, its own revoke could never be blocked by that pid, so it failed with exactly "escaped the review commit".
  - The cross-database regression reproduces that exact signature (line 403, pid found, blocked never true) deterministically.
- The shared 5 s deadline under two concurrent full suites is a second sufficient explanation. The retained evidence (failure log, events, result JSON) has no per-test timing or pid data to separate the two.
- Conclusion: the cross-database observation is demonstrated to produce the failure; load may have contributed and cannot be excluded. The fix removes both: own-database filters, plus separate bounded deadlines that end early on an unheld mutation.

### Related tests (not edited; routed separately)
| Test | Location | Exposure |
|---|---|---|
| tests/test_quantitative_alerts.py::test_policy_mutation_waits_until_atomic_alert_commit_then_hides_the_claim | :296 (pg_locks, key 937430, no db filter), :308 (pg_stat_activity blocked-by pid) | Same as A4 |
| tests/test_semantic_alerts.py::test_policy_mutation_waits_until_semantic_final_alert_commit | :521 (pg_locks, key 937431), :533 | Same as A4 |
| tests/test_alert_investigations.py::test_source_mutation_waits_for_context_commit_then_withholds_explanation | :329 (pg_locks, key 937432), :342 | Same as A4 |
| tests/test_current_comparisons.py::test_publication_and_withdrawal_cannot_pass_a_comparison_commit_in_flight | :235 (pg_locks key 140014, no db filter), :244 (`pg_locks WHERE NOT granted AND pid<>pg_backend_pid()`: any ungranted lock in the cluster counts) | Related, broader: the waiter count can include other databases' waits |
| tests/test_recommendations.py::test_recommendation_holds_source_and_brief_locks_until_shortlist_commit | :176 (pg_locks key 150015), :186 (same cluster-wide ungranted count) | Related, broader (as above) |
| tests/test_alert_investigations.py::test_investigation_and_promotion_complete_concurrently_with_atomic_policy_inheritance | :387 (blocked-by chain starting from `gate.info.backend_pid`) | Not exposed: anchored to the test's own session |
| tests/test_semantic_alerts.py::test_policy_is_checked_after_shared_accounting_contention_before_dispatch | :214 (`pg_backend_pid() = ANY(pg_blocking_pids(pid))`) | Not exposed: anchored to the test's own session |

### Contract merge
- Commit 195a3ec77dc96c34c8549fb4fdb4810692b9d6d0 — `chore(scratch): merge H2 R138, A4 contract amendment and constraint 38`.
- R138 was appended under "### Acceptance binding row (A4)" in `.scratch/pilot-roadmap/contracts/H2-contract.md`.
- The amendment sentence was appended verbatim to the "Unapproved scope changes" risk flag.
- Constraint 38 was appended verbatim to `.scratch/pilot-roadmap/reviews/H2-constraints.md`.

## B. Approval request (coordinator answer: option 1)
- Base: b662c7a346cda5e62b6013fac5a0904d6905162c, the H2 ticket base; product records for H2 use `--base b662c7a346cda5e62b6013fac5a0904d6905162c`. Against that base the guard at the final product head 195a3ec reports exactly one diagnostic: `"tests/test_operational_reviews.py":357: TEST_CHANGE`.
- The R70 hunk (56179b6) is not reported against b662c7a because `tests/test_role_worktrees.py` does not exist there, so the manifest does not list it. H2-signoff already covers `tools/role_worktrees/AGENTS.md`/`CLAUDE.md`, which are unchanged since.
- Approval branch: `approval/H2-tests-2026-11-18`. It is new, created with `update-ref` against an all-zero old value, and nothing is pushed.
- Approval commit: 1fe6cbc9b15f7a098613ea988655aa518bed3aad (parent 195a3ec). It was built with plumbing (`hash-object`, `read-tree`/`update-index` on a temporary index, `write-tree`, `commit-tree`, `update-ref`), with no checkout switched. Its diff from 195a3ec is only `tools/check_approvals.json`.
- Manifest SHA-256: bfbc84b1127d92716e5c8490b47d40c014302b719e2a9fa7ec491fc828f0fd93. The manifest bytes are in `H2-accept-fix3-manifest.json`:
  - path `tests/test_operational_reviews.py`
  - before_sha256 2022346d162f5279527f9ee601f003b3b41112c44a5709840826579cd7cb2439 (b662c7a), after_sha256 a818aaa4c3e087e62f04eeb6b0eac897bfe20ccb2bfb38cc84e5f44bd73c101e (195a3ec)
  - modes 100644 → 100644
  - rules ["TEST_CHANGE"], no wildcards
- decision_id: H2-tests-2026-11-18
- Exact JSON object to append to `approvals` in the human-controlled context:
```json
{"approval_commit": "1fe6cbc9b15f7a098613ea988655aa518bed3aad", "manifest_sha256": "bfbc84b1127d92716e5c8490b47d40c014302b719e2a9fa7ec491fc828f0fd93", "decision_id": "H2-tests-2026-11-18"}
```
- The approval binds the exact bytes of `tests/test_operational_reviews.py` at 195a3ec. Any later edit to that file needs new coverage.

### Synthetic verification
Run with `H2-accept-fix3-build.py`, which is derived from `H2-signoff-prep-build.py`. It used a disposable `--no-hardlinks` clone with its own common dir and no alternates. The synthetic context held the H1-signoff and H2-signoff references, then the new one; the clone was removed afterwards. Full log: `H2-accept-fix3-synthetic.log`; evidence: `H2-accept-fix3-approval-evidence.json`.
```
[without-H2-tests-approval] base=b662c7a head=195a3ec
"tests/test_operational_reviews.py":357: TEST_CHANGE: ...            command_exit=1
[with-H2-tests-approval] base=b662c7a head=195a3ec                    command_exit=0
[approval-branch-is-not-execution-target] base=b662c7a head=1fe6cbc
"tools/check_approvals.json":1: PROTECTED_CHANGE: ...                 command_exit=1
[H2-tests-revoked-prior-preserved] base=b662c7a head=195a3ec
"tests/test_operational_reviews.py":357: TEST_CHANGE: ...            command_exit=1
```
The real `<git-common-dir>/h1-trust/` was never opened, created or written. `check_record.py` was not run after the approval request, as instructed.

## Limits
- Not pushed; no checkout switched; coordinator-owned paths untouched.
- No H2_*_DB values read or printed.
- Database tests ran sequentially on the default local test database.
- The A4 regression's foreign sessions run only in the `postgres` maintenance database and release their locks.
