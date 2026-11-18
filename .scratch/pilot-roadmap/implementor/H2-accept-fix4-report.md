# H2-accept-fix4 report — H2-A5 and its existing-test approval request

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/20e6ab11eb9a4409bc6791eb9d92ca71/tree
$ git rev-parse HEAD
36b2e97f4f4aec58e067b8e22b4f263b01232021
$ git branch --show-current
integration/pilot-roadmap
```

## A. H2-A5 — Response: fixed (within R139 / constraint 39)
- Test commit: 85a846fe085b1cef4aa945fa73e6d12e10063fe2 — `test(H2): failing regression for A5`
- Fix commit: f177725 — `fix(H2): A5 confine lock-coordination observations to the test's own database`
- Contract merge: c4090c9b5324c4feebc1e174f120a676c4d95fbf — R139 appended under "### Acceptance binding row (A5)" in `.scratch/pilot-roadmap/contracts/H2-contract.md`; the A4 exception sentence in the "Unapproved scope changes" risk flag replaced verbatim by the A4/R138 + A5/R139 sentence; constraint 39 appended verbatim to `.scratch/pilot-roadmap/reviews/H2-constraints.md`.

Own-session filter used for every `pg_locks` probe:
`AND pid IN (SELECT pid FROM pg_stat_activity WHERE datname=current_database())`.
A `pg_locks.database` filter (as in A4) is not usable for the count-based sites: row-lock waits appear as `transactionid` locks, whose `database` is NULL. Every `pg_stat_activity` blocked check gains `datname=current_database() AND`.

### Per site (before → after)
| Site | Before | After |
|---|---|---|
| tests/test_quantitative_alerts.py:296 (key 937430) | `SELECT pid FROM pg_locks WHERE locktype='advisory' AND objid=937430 AND NOT granted`; shared 5 s deadline | same query + own-session filter; own 30 s bound |
| tests/test_quantitative_alerts.py:308 | `pg_stat_activity WHERE %s=ANY(pg_blocking_pids(pid))`, shared deadline | `WHERE datname=current_database() AND %s=ANY(...)`; own 30 s bound; the wait also ends when `policy_future.done()` (a write that finished before the gate commits was not held) |
| tests/test_semantic_alerts.py:521 (key 937431) | as above; shared 8 s deadline | own-session filter; own 30 s bound |
| tests/test_semantic_alerts.py:533 | as above, shared deadline | `datname=current_database()`; own 30 s bound; ends when `mutation.done()` |
| tests/test_alert_investigations.py:329 (key 937432) | as above; shared 5 s deadline | own-session filter; own 30 s bound |
| tests/test_alert_investigations.py:342 | as above, shared deadline | `datname=current_database()`; own 30 s bound; ends when `mutation.done()` |
| tests/test_current_comparisons.py:235 (key 140014) | `SELECT 1 FROM pg_locks WHERE locktype='advisory' AND objid=%s AND NOT granted` on the long-lived `blocker` connection | `SELECT pg_stat_clear_snapshot()` before each probe, then the same query + own-session filter. The blocker stays in one transaction, so its `pg_stat_activity` snapshot must be refreshed; this is the existing idiom at `test_alert_investigations.py:386` and `test_semantic_alerts.py:213`. The 10 s bound is unchanged. |
| tests/test_current_comparisons.py:244 | `SELECT locktype FROM pg_locks WHERE NOT granted AND pid<>pg_backend_pid()` (any session in the cluster) | snapshot refresh + own-session filter. `>= 3` and the advisory requirement are unchanged, as are the 10 s bound and `not withdrawing.done() and not publishing.done()`. |
| tests/test_recommendations.py:176 (key 150015) | as comparisons:235 | as comparisons:235 |
| tests/test_recommendations.py:186 | as comparisons:244 (`len(waits) >= 3`) | as comparisons:244. `>= 3` and `not revising.done() and not withdrawing.done()` are unchanged. |

All assertions, thresholds and failure messages are unchanged. No application SQL, fixture, conftest, checker, skip/xfail, retry, pid-anchored site (`test_alert_investigations.py:387`, `test_semantic_alerts.py:214`, etc.) or other test was changed.

### Regression — `tests/test_lock_coordination_isolation.py` (new)
It calls the five unchanged tests through aliases, using `foreign_waiters(key)`: a holder plus three waiters on the test's key in the server's `postgres` maintenance database. Three foreign waiters satisfy both an any-database advisory-waiter probe and an any-database "≥ 3 ungranted, one advisory" count. In-flight no-ops replace only calls made from worker threads, so main-thread setup is untouched.

Kinds of case:
- **Positive** (`*_pause_ignores_another_databases_waiters`): the test passes while foreign waiters exist.
- **Gate probe needs its own writer** (all five): the test's own paused writer never reaches the gate, and foreign waiters exist. The test must fail with its existing "did not reach …" message. On head, the foreign waiter short-circuits the probe instead.
- **Wait count needs its own writes** (the two count-based sites): the racing writes are replaced by in-flight no-ops that take no locks. The test must fail with "source/publication writes did not wait for comparison commit" / "brief/source updates did not wait for shortlist commit". On head, the three foreign waiters satisfy `>= 3` (plus advisory), the `not ….done()` check passes vacuously, and the test proceeds to unrelated assertions. This is the observation the foreign session short-circuits.
- **Unblocked control** (the three blocked-check sites): the racing policy/source write is a no-op. The existing "escaped …" assertion must still fail.

Failing at 85a846f (`H2-accept-fix4-A5-failing.log`): 14 failed, 10 passed.
- Deterministic failures on head, for every covered site:
  - quantitative, semantic and context (×4) gate probes
  - comparison and shortlist gate probes and wait counts
  - the comparison positive
- Blocked-check positives fail or pass depending on which `pg_locks` row is returned first. That race is the A4 mechanism.
- The controls pass.

Passing at f177725 (`H2-accept-fix4-A5-passing.log`): 32 passed (all 24 isolation cases plus each original test alone).

Final head c4090c9:
- Five files plus `tests/test_lock_coordination_isolation.py`: 119 passed (328.23 s).
- `tests/test_operational_reviews*.py`: 33 passed (25.87 s).
- `tests/test_role_worktrees*.py`: 850 passed (669.19 s).
- Run one pytest process at a time on the default local test database.

## B. Approval request
- Base b662c7a346cda5e62b6013fac5a0904d6905162c. Synthetic trust held H1-signoff-2026-11-17, H2-signoff-2026-11-18 and the pending H2-tests-2026-11-18. With those present, the guard at final head c4090c9 reports exactly the five A5 paths. `tests/test_operational_reviews.py` reports nothing new, so it is not included.
- Branch `approval/H2-tests-A5-2026-11-18`: new, local, not pushed, no checkout switched.
- Approval commit: 3ac9e17231007eeea1f9088c6ac8fe423fc0305d (parent c4090c9; the only diff is `tools/check_approvals.json`).
- Manifest SHA-256: 3f39a8116754cd598a1309586984b666d4674a0591fef77b673c6fb11c09f569 (bytes in `H2-accept-fix4-manifest.json`). One approval object, ticket H2, with these paths (all rules ["TEST_CHANGE"], modes 100644 → 100644):

| path | before_sha256 (b662c7a) | after_sha256 (c4090c9) |
|---|---|---|
| tests/test_alert_investigations.py | 645a0d6c791443bf85c9aecc1fc93ee25e848c1cc87dee6e807f8b02fd20df15 | f049435c277dcc5a1435ef0d759cd64842dcbe29176d2f5b0e2797b0adde2f37 |
| tests/test_current_comparisons.py | 53600cb40475679c520f1ca83f34d9d4c9ffb722ed4989ba517bdfed43f8c2cd | ab57fb56db355aa37042cd5a5850ab6bd7658405e17ed506e43a231951758531 |
| tests/test_quantitative_alerts.py | 8a82d7c56ec0f86caa9a7308bf63ee749eb8f6653ab1e84c1e269edaea088d32 | c76af72fec2fc376b55827f2825a974becf483edd5e1e775b506f2ad4d815eb9 |
| tests/test_recommendations.py | 1866c1b1674d029d38246025eb854e165a4e3a6d958d8f0744e0e3a66a7d828a | b57732ab06f6afe9992e0461ec679f14605ce412abd82781648fe13f9f13179e |
| tests/test_semantic_alerts.py | fd084de7c45d998017201db49fe6d96ba4799778449dca49efc2a84cf528ff2b | bdfc3fdb8394ca16d2dc6a01cd7eb1732bb8fa65a621bbebce891f53b0f6c8e9 |

- decision_id: H2-tests-A5-2026-11-18
- Exact JSON object to append to `approvals`:
```json
{"approval_commit": "3ac9e17231007eeea1f9088c6ac8fe423fc0305d", "manifest_sha256": "3f39a8116754cd598a1309586984b666d4674a0591fef77b673c6fb11c09f569", "decision_id": "H2-tests-A5-2026-11-18"}
```

### Synthetic verification
Run with `H2-accept-fix4-build.py`, derived from `H2-accept-fix3-build.py`, in a disposable `--no-hardlinks` clone that was removed afterwards. Full log: `H2-accept-fix4-synthetic.log`; evidence: `H2-accept-fix4-approval-evidence.json`.
```
[without-H2-tests-A5-approval] base=b662c7a head=c4090c9
"tests/test_alert_investigations.py":310: TEST_CHANGE
"tests/test_current_comparisons.py":211: TEST_CHANGE
"tests/test_quantitative_alerts.py":280: TEST_CHANGE
"tests/test_recommendations.py":157: TEST_CHANGE
"tests/test_semantic_alerts.py":507: TEST_CHANGE                     command_exit=1
[with-H2-tests-A5-approval] base=b662c7a head=c4090c9                command_exit=0
[approval-branch-is-not-execution-target] base=b662c7a head=3ac9e17
"tools/check_approvals.json":1: PROTECTED_CHANGE                       command_exit=1
[H2-tests-A5-revoked-prior-preserved] (same five TEST_CHANGE)         command_exit=1
```
The real `<git-common-dir>/h1-trust/` was never opened, created or written. `check_record.py` was not run.

The approval binds the exact bytes of the five files at c4090c9; any later edit needs new coverage. Both pending requests (H2-tests-2026-11-18 and H2-tests-A5-2026-11-18) are needed for a clean guard at base b662c7a.
