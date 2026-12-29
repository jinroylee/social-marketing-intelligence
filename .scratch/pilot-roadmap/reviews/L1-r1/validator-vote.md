# L1 round 1: Validator examination (round with no candidates)

Head `228bb037745595757ab2beedc3a08fb226eb9e91`, base `d5ebda816668d0c18d617730eabcd89be192923c`. I did my examination before I opened `candidates.md`.

Test files: M = `tests/test_l1_mapper.py`, V = `tests/test_l1_versions.py`, R = `tests/test_l1_requests.py`, D = `tests/test_l1_docs.py`, S = `tests/test_l1_display.py`. "Worker path" means submit, `OfflineTaskWorker`, real PostgreSQL and the scripted HTTP boundary.

## Own probes (`validator-probe.py` beside this file)

The probe loads the real adapter of the ticket base next to the adapter of the head.

- **P1, mapper differential**: 2500 rows with mixed wrong values. The v2 result equals the result of the base mapper on the same row with `profile_username` set to the value of `account_id`, and with `/video/` for `/photo/`. Counts: 655 mapped, 440 `discovery_identity_conflict`, 796 `discovery_native_identity_missing`, 511 `discovery_selection_unassessable`, 98 `invalid_discovery_metric`. The drafts of the two collectors are equal.
- **P2, collector differential**: 15 header values on 15 replies. Base and head differ in 13 cases only: the 202 of the start, `starting` and `running` with no header (10 s becomes 30 s), and `ready` with 10 header values that the base refused.
- **P3**: the real base mapper quarantines row R. A second run of that task changes nothing. A new task publishes under v2, and the old observation and its issue stay.
- **P4**: the real base mapper publishes a row with the locator `$[0].profile_username`. After the v2 task, each v1 row of six tables is still present with the same content, and the v1 publication reads the same.
- **P5**: a schedule that was activated under v1 runs to a v2 publication (202, `ready`, row R; 3 requests).

## Acceptance criteria

| AC | Result | Basis |
| --- | --- | --- |
| AC1 | Met | E1 to E16, E23 to E25; P1 |
| AC2 | Met | E17 to E22, E37 to E39, E41, E43, E44; P3, P4. The only writer of the key is `runner.py:66,289`, which uses the version of the mapper class |
| AC3 | Met | `tests/fixtures/s27` has no difference from the base; `tests/test_s27_legacy.py` passes; the added lines have only invented handles |
| AC4 | Met | E26 to E28; `capabilities.py` has no difference from the base |
| AC5 | Met | E29 to E34, E40; P2 |
| AC6 | Met | E35, E36; each old text was in its file at the base one time, so no "old text is absent" check is empty |
| AC7 | Met | E42; comparison of all exported catalog values with the base: exactly the four texts differ |

## Edge-case rows

| Row | Test | Real path | Can it pass on wrong code? |
| --- | --- | --- | --- |
| E1, E2, E3, E10, E11, E12 | M `test_e1_e2_e3_e10_e11_e12_…` | Worker path | No: all assertions with state, value and locator, and the key v2 |
| E4 | M `test_e4_…` | Worker path | No: absent and null, all assertions |
| E5, E6, E7, E13 | M `test_e5_e6_e7_e8_e13_…` | Worker path | No: code, no publication, `failed_records` 1, no derivation |
| E8, E9 | the same test and M `test_e8_e9_…` | Worker path | No |
| E14 | M `test_e14_…` | Worker path | No; the order of the checks is in P1 |
| E15 | M `test_e15_…` | Worker path | No |
| E16 | M `test_e16_…` | Worker path | No: 20000 and 65536 bytes |
| E17 | V `test_e17_…` | Recorded rows, reads, second migration | No: seven tables against the JSON file, three empty plan tables |
| E18, E19, E38 | V `test_e18_e19_e38_…` | Worker path | Weak point: the v1 state is the v2 mapper with the label v1. P4 with the real base mapper gives the same result |
| E20 | V `test_e20_…` | Worker path | Weak point: the v1 refusal is a stub. P3 with the real base mapper gives the same result |
| E21 | V `test_e21_…` | Worker path, stop at `canonical` | No |
| E22 | V `test_e22_…`, two cases | Recorded rows and worker | No: methods, addresses, step result, key |
| E23 | M `test_e23_…`, two kinds | Worker path with the detail route | No |
| E24, E25 | M `test_e24_e25_…` | Worker path | No |
| E26 | M `test_e26_…`, V `test_e26_…` (two) | Schedule tick | Case 1 stops at admission. P5 continues it to a publication |
| E27 | M `test_e27_…` | Real collector and mapper, no database | No; the stored fields are in E1 |
| E28 | M `test_e28_…` | Collector, then worker path | No |
| E29, E34 | R `test_e29_e34_…` | Worker path and the costs owner | No: delay, count of requests, commitments and units after each run |
| E30 | R `test_e30_…` | Worker path | No: both sides of each limit |
| E31 | R `test_e31_…`, 24 cases | Worker path | No |
| E32 | R `test_e32_…` | Recorded rows and worker | No: 1 s before, at the time, then 30 s |
| E33 | R `test_e33_…` | Worker path | No: five runs |
| E35, E36 | D | Files | Literal text only. I also read the full document difference for its meaning |
| E37 | V `test_e37_…` | Worker path and `revoke` | No |
| E39 | V `test_e39_…` | Worker path | No: one payload hash, two keys. The bytes are the same, so only the key gives the new member |
| E40 | R `test_e40_…`, six values | Worker path | No; more values in P2 |
| E41 | V `test_e41_…` | Worker path | No |
| E42 | S `test_e42_…` and `l1-display-name.test.mjs` | Real reads and the bundled display functions, EN and KO | The tests do not compare all other texts with the base. My comparison does |
| E43, E44 | V `test_e43_…`, `test_e44_…` | Schedule and worker path | No |

The weak points are properties of the tests. My probes show correct product behaviour for each one, so they are not findings.

## Edited existing tests and fixtures

No assertion is lost or weaker.

- `test_live_discovery.py`: `post()` now has a display name that differs from the handle, so its importers check more than before. The conflict case uses `account_id='other'`. Four waits are 30 s, and the second wait of the download test stays 10 s. The mapper key is v2.
- `test_live_schedules.py`, `test_s27_checkpoints.py`, `test_s27_reads.py`: only waits change to 30 s. The `provider_retry_not_due` check of the first file stays.
- `test_s27_avoidance.py`, `test_s27_plans.py`: the handle moves to `account_id`.
- `test_source_capability_receipts.py`, `test_source_namespaces.py`: `account_id` is added and the label is v2.
- `fixtures/s28/plans.json`: exactly eight values change, all `bounds.bytes` of step 2, 1048351 to 1048319. The reply of `post()` is 225 bytes at the base and 257 bytes at the head, so each value is correct.

## Test runs

| Managed run | Content | Result |
| --- | --- | --- |
| `validator-20261229210633-29309` | the five L1 test files | 112 passed |
| `validator-20261229210912-51539` | a try with `-n 3` | stopped before a test: the role cannot create worker databases. Not evidence |
| `validator-20261229210925-53734` | `validator-probe.py`, first version | 4 passed, 1 failed: P2 used a wrong attribute name of `CollectedBatch` (an error of the probe) |
| `validator-20261229211013-60689` | edited database tests (`test_live_discovery`, `test_live_schedules`, `test_s27_checkpoints`, `_plans`, `_avoidance`), `test_s27_legacy` and `test_e220_…` | 289 passed |
| `validator-20261229211521-1883` | `test_source_capability_receipts`, `test_source_namespaces`, `test_source_capabilities`, `test_s28_plans` | 279 passed, 2 failed (see below) |
| `validator-20261229212024-43715` | ten more files that use `post()`: `test_source_selection_live`, `test_supplementation`, `test_s28_reads`, `_review`, `_route`, `test_s27_reads`, `_reconcile`, `_recovery`, `_signoff_checks`, `test_discovery_api` | 853 passed |

Without a database: P1 and P2 of the corrected probe, 2 passed; `l1-display-name.test.mjs` and `s28-plan.test.mjs`, 10 passed.

**The two failures** are `test_snapshot_json_one_byte_above_the_limit_is_refused[…]`. The test copies `examples/curated` and writes to the copy. My managed worktree is read-only and the copy keeps that mode, so the write gives `PermissionError`. In a writable export of the same head the two cases pass. L1 changes neither this test nor the code that it uses. Not a finding.

**Not run**: the full suite (as instructed), and five more users of the helpers: `test_d1_campaign_command`, `test_pilot_configuration`, `test_research_features`, `test_runtime_process`, `test_task_status`. The recorded check of the group covers them.

## Conclusion

I then read `candidates.md`: NO CANDIDATES. That agrees with my own result. I raise no candidate.

**CLEAN CONFIRMED**
