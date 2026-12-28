# S24 sign-off preparation report

Goal: prepare the human sign-off of the protected-path changes and of the edits to existing tests of S24 (provisional semantic shift with a baseline). I installed no approval. Only the human product owner decides. I did not open, create or write the real trust store.

- Guard base: `b552ca933045fb33e94901b95754d109acc3104d` (the S24 ticket base).
- Code head of the review: `18f63e19`. Product code, tools and docs are unchanged after it: `git diff --quiet 18f63e19 c9907d36 -- src tools docs` is true.
- Sign-off head: `c9907d36323108068d39dfd58f07e2c929d9ffd3` on `integration/pilot-roadmap-b`, not pushed.
- Commits after `18f63e19`: `1b2ef862` (scratch only) and `c9907d36` (the new lost-check test of step 5, with the sign-off scripts and the mutation proof). This report is committed after the sign-off head, and it is scratch only.
- `<git-common-dir>`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The trust store is `<git-common-dir>/h1-trust/context.json`.

## Read this first

1. **The guard reports 90 diagnostics on 32 paths:** 53 TEST_CHANGE, 29 ASSERTION_CHANGE and 8 PROTECTED_CHANGE. These are the same 90 lines as the S24-r1corr record (line-by-line diff: no difference). No other rule or path appears.
2. **Eight protected paths:** seven `AGENTS.md` files and the new link `src/smi_monitoring/semantic/shift/CLAUDE.md` (mode `120000`). The guard reports no tool file.
3. **One base check became weaker, and now it has a new test.** T13 adds `semantic_shift` to the ID grammar (R12) of the M2 model checker for each profile. The earlier reports said "no assertion becomes weaker". That is not correct for this line. See "Lost checks".
4. **Three old facts are dropped by decisions** (T21, T22, T23). They are strict "no difference from the S22 base" pins. See "Dropped facts".
5. **The ticket has two opposite merge instructions.** Its first paragraph says "Do NOT merge coord/pilot-roadmap". Its last paragraph says `git merge --ff-only coord/pilot-roadmap`. I followed the first one, as in S23. At the start, `coord/pilot-roadmap` was 24 commits ahead of `1b2ef862`, and its product files were the same (scratch files only).
6. **The new test is in `tests/client/investigation-form-shift.test.mjs`,** not in a `tests/test_s24_*.py` file. The lost check is a rule of a JavaScript checker. The file is an S24 file and does not exist at the ticket base.
7. **Known issues V1 and V2 stay open** (`reviews/S24-known-issues.md`, S24-D9). The text that T23 pins (`S24_ADR_0021_AMENDMENT`) contains the false ordinal of V1. A later correction of V1 must thus change this constant too.

## Approval request

- Approval commit: `0b4bbb8bac40791f45540db193c343e1f51c4475` on the local branch `approval/S24-signoff-2026-12-28`. Its parent is the sign-off head `c9907d36`. It is not pushed. It adds only `tools/check_approvals.json`. I made it with Git plumbing and a temporary index (`S24-signoff-prep-evidence/make_approval.sh`). The branch of my worktree did not change.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S24-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af` (the hash of the blob in the approval commit).
- Schema: `schema_version` 1, one approvals entry, `ticket` `S24`, `base_sha` `b552ca933045fb33e94901b95754d109acc3104d`. Hashes and modes come from the Git objects of the base and the sign-off head (`build_manifest.py`). The two new shift files have `before_sha256` and `before_mode` null. There are no wildcards.

| Path | Rules (diagnostic counts) |
|---|---|
| `src/smi_monitoring/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/context/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/history/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/semantic/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/semantic/shift/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/semantic/shift/CLAUDE.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) |
| `tests/client/investigation-form-check.mjs` | TEST_CHANGE (7) |
| `tests/client/monitoring-form-check.mjs` | TEST_CHANGE (7) |
| `tests/client/monitoring-form.test.mjs` | ASSERTION_CHANGE (1), TEST_CHANGE (2) |
| `tests/client/monitoring-values.mjs` | TEST_CHANGE (1) |
| `tests/client/monitoring.test.mjs` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/s20_support.py` | TEST_CHANGE (3) |
| `tests/test_conversation_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_decisions_commands.py` | TEST_CHANGE (1) |
| `tests/test_graph_pages.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_s19_regression_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (2) |
| `tests/test_s20_client_display.py` | ASSERTION_CHANGE (1), TEST_CHANGE (3) |
| `tests/test_s20_client_values.py` | TEST_CHANGE (2) |
| `tests/test_s20_docs.py` | ASSERTION_CHANGE (4), TEST_CHANGE (3) |
| `tests/test_s20_monitoring_limits.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_s20_monitoring_reads.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s20_monitoring_routes.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_s21_client_display.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s21_docs.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_s21_history_read.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s21_history_routes.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s22_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (3) |
| `tests/test_s23_engagement_docs.py` | ASSERTION_CHANGE (5), TEST_CHANGE (3) |
| `tests/test_s23_m1_routes.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s27_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |

Totals: 32 paths, 90 diagnostics. `tests/client/investigation-form.test.mjs` also changed (one new test only). The guard does not report it, so the manifest does not cover it.

### The JSON object for the trust store

The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "0b4bbb8bac40791f45540db193c343e1f51c4475", "manifest_sha256": "8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af", "decision_id": "S24-signoff-2026-12-28"}
```

## Synthetic verification

`S24-signoff-prep-evidence/synthetic_verify.sh` clones the worktree into the session scratchpad. The clone has its own git-common-dir, and the script refuses to run if that directory is the real one or is outside the scratch directory. I ran it with the final approval commit. Output (`synthetic-verification.log`):

```
synthetic git-common-dir: <scratchpad>/signoff/synth/.git
== case 1: synthetic context absent (no S24 approval)
ls: <scratchpad>/signoff/synth/.git/h1-trust: No such file or directory
comparison base=b552ca933045fb33e94901b95754d109acc3104d head=c9907d36323108068d39dfd58f07e2c929d9ffd3
diagnostics: 90
  29 ASSERTION_CHANGE
   8 PROTECTED_CHANGE
  53 TEST_CHANGE
exit=1
== case 2: synthetic context with the S24 approval
{"schema_version": 1, "approvals": [{"approval_commit": "0b4bbb8bac40791f45540db193c343e1f51c4475", "manifest_sha256": "8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af", "decision_id": "S24-signoff-2026-12-28"}], "revoked": []}
comparison base=b552ca933045fb33e94901b95754d109acc3104d head=c9907d36323108068d39dfd58f07e2c929d9ffd3
diagnostics: 0
exit=0
== case 3: synthetic context with the S24 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "0b4bbb8bac40791f45540db193c343e1f51c4475", "manifest_sha256": "8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af", "decision_id": "S24-signoff-2026-12-28"}], "revoked": ["S24-signoff-2026-12-28"]}
comparison base=b552ca933045fb33e94901b95754d109acc3104d head=c9907d36323108068d39dfd58f07e2c929d9ffd3
diagnostics: 90
  29 ASSERTION_CHANGE
   8 PROTECTED_CHANGE
  53 TEST_CHANGE
exit=1
case 3 PROTECTED_CHANGE paths:
src/smi_monitoring/AGENTS.md
src/smi_monitoring/context/AGENTS.md
src/smi_monitoring/history/AGENTS.md
src/smi_monitoring/semantic/AGENTS.md
src/smi_monitoring/semantic/shift/AGENTS.md
src/smi_monitoring/semantic/shift/CLAUDE.md
src/smi_review/AGENTS.md
src/smi_review/static/client/AGENTS.md
```

The PROTECTED_CHANGE paths of case 3 are exactly the eight protected paths of the manifest. An earlier run of this step used a wrong manifest hash (a shell quoting error of mine: the hash of empty input). The guard refused it with `APPROVAL_INVALID` and exit 1. The approval commit did not change between the two runs.

## The test changes, by decision

Source: `git diff b552ca933045fb33e94901b95754d109acc3104d HEAD -- tests`, existing files only: 25 files, no file deleted. Each exact changed line is in `S24-signoff-prep-evidence/existing-test-diff.txt` (`git diff -U0`, 2383 lines). I read each line, and I compared the recorded envelopes as parsed values. The line numbers are head lines. Kinds: R = route-call change, X = text-source change, S = expected status or code change, C = count or set edit, O = something else.

| Decision | File and head lines | Kinds | What changed |
|---|---|---|---|
| T1 | `test_s20_monitoring_routes.py:81-82` | C | The M1 route list gets `('POST', '/monitoring/assessments/semantic_shift')` at the end. |
| T2 | `test_s20_monitoring_routes.py:101`; `test_s20_docs.py:131`; `test_s21_docs.py:101`; `test_s21_history_read.py:117`; `test_s20_client_display.py:120` | C | The M1 reason count goes from 54 to 55. |
| T3 | `test_s21_history_routes.py:19`; `test_s20_monitoring_limits.py:203` | C | The count of `/monitoring` routes goes from 23 to 24. |
| T4 | `test_s20_client_display.py:25, 35-36, 60, 65-67, 79-87, 90-91, 96-98` | C | `OWNER_SETS` and `STATEMENT_CODES` get the shift codes. Eight new sets. The exact equality with the client maps stays. |
| T5 | `test_s20_docs.py:41, 76-77` | C | `COMMANDS` gets MC8. The M1 screen list gets the two semantic-shift-assessment addresses. |
| T6 | none | - | No edit was necessary. `test_e65` passes with the base `TABLES`, because its fixture does not install the shift tables. |
| T7 | `tests/s20_support.py:137, 143-144` | O | `self.semantic_shift = None`, and the keyword `semantic_shift=self.semantic_shift` in the `MonitoringReads` call. |
| T8 | `test_s21_client_display.py:14, 31, 36` | C | The expected version set gets the shift product version, and its size goes from 3 to 4. The exact equality stays. |
| T9, T14 | `test_graph_pages.py:1268, 1836`; `test_conversation_docs.py:41`; `test_s20_docs.py:141`; `test_s21_docs.py:96`; `test_s22_docs.py:103` | C | The installed table count goes from 104 to 107 (three shift tables). |
| T10 | `test_s22_docs.py:34` | C | `ADDRESSES` gets `GET /monitoring/semantic-shift-alerts/{id}`. The exact list comparison stays. |
| T11 | `tests/client/monitoring-values.mjs` | O | The base has 39 envelopes and the head has 47. No envelope is removed. 33 are equal. 6 (`topicsEmptyHistory`, `topicNew`, `topicActive`, `topics`, `topic`, `topicsEngagement`) only get `data.methods.semantic_shift`. 8 are new (`topicsShift`, `topicShift`, `assessedSemanticShift`, `assessedShiftSnapshot`, `historySemanticShift`, `semanticShift`, `semanticShiftSnapshot`, `semanticShiftLost`). |
| T11 | `test_s20_client_values.py:18, 21, 36-40, 123-132, 141` | O | The new recordings: MR1, MR2, MC8 (pair and snapshot), MR7 and MR8 with a configured shift owner. |
| T12 | `tests/client/monitoring-form-check.mjs:27-30, 44, 47, 64, 77, 141-142, 289-292, 460, 514` | O, C | The model checker of the monitoring form gets the `assessSemanticShift` command. Each changed line keeps its base content. |
| T12 | `tests/client/monitoring-form.test.mjs:51-60, 64-65` | X, C | The source text of mutation E-M5 follows the new product line. It still removes `assessEngagement`. Five new mutations S-M1 to S-M5, and their names in the expected list. |
| T13 | `tests/client/investigation-form-check.mjs:31-33, 48-53, 241, 340-344, 347, 349-350, 696, 699-700` | O | The M2 checker gets the alert `A3`, the profile `semantic_shift` and the mutation S-M6. The default profile keeps its four targets. Line 241 widens the ID grammar for each profile. **Weaker.** See "Lost checks". |
| T13 | `tests/client/investigation-form.test.mjs:357-370` | O | One new test of the target key grammar. No base line changes. |
| T15 | `test_s20_docs.py:130` | C | The M1 route count goes from 16 to 17. |
| T16 | `test_s20_monitoring_limits.py:190` | S | The refusal status counts get one more 503 for the new route. |
| T17 | `test_s19_regression_docs.py:28` | X | `MONITORING_HEADINGS` gets `## Provisional semantic shift with a baseline`. The exact list comparison stays. |
| T18 (S24-D4) | `test_s20_monitoring_reads.py:50-51` | X | The exact MR1 `methods` object gets `semantic_shift`. The `==` and every other key stay. |
| T19 (S24-D4) | `test_s23_m1_routes.py:202` | C | The exact list of MR1 methods gets `semantic_shift`. |
| T20 (S24-D5) | `tests/client/monitoring.test.mjs:62` | C | The exact topic panel list gets `semantic-shift` after `controversy`. The operator-note count does not change. |
| T21 (S24-D6 Q1) | `test_s22_docs.py:241-246, 279, 285-288` | O | `src/smi_monitoring/semantic/AGENTS.md` leaves the `git diff` pin. The test removes exactly the S24 paragraph (it must occur once) and compares the rest with the S22 base. **Narrowed.** |
| T22 (S24-D6 Q2) | `test_s22_docs.py:234-240, 292` | O | The comparison of `docs/development.md` permits one more insertion (the `semantic_shift` table; it must occur once). **Narrowed.** |
| T23 (S24-D8) | `test_s22_docs.py:247-251, 279, 281-284` | O | `docs/adr/0021-pinned-local-alert-context.md` leaves the `git diff` pin. The test removes exactly the S24 amendment (it must occur once) and compares the rest with the S22 base. **Narrowed.** |
| S24-D3 | `test_decisions_commands.py:414-415` | C | `S20_ROUTES` gets MC8. |
| S24-D3 | `test_s19_regression_docs.py:85-86` | C | The `method_version` count goes from 3 to 4, and the owner tuple gets `shift`. |
| S24-D3 | `test_s23_engagement_docs.py:122-124, 128, 164, 192-193, 204` | C, X | The M1 reason count, the M1 route count, the installed table count and the ERD table count. |
| S24-D3 | `test_s27_docs.py:102` | X | The installed table count in the data model text. |

S24-D1, S24-D2, S24-D7 and S24-D9 change no line of an existing test. S24-D2 permits T14 to T17. No route call of a base test changed (kind R: none).

### Expected results that changed (old value to new value)

| Decision | Old | New |
|---|---|---|
| T1, S24-D3 | 16 M1 route pairs, ending with `engagement` | 17, ending with `('POST', '/monitoring/assessments/semantic_shift')` |
| T2, S24-D3 | 54 M1 reasons | 55 |
| T3 | 23 `/monitoring` routes | 24 |
| T4 | owner and statement sets without the shift codes | with the shift codes; 8 more sets |
| T5 | `COMMANDS` MC1 to MC7; 9 M1 screen addresses | MC1 to MC8; 11 addresses |
| T8 | 3 history method versions | 4 |
| T9, T14, S24-D3 | 104 installed tables | 107 |
| T10 | 5 M2 addresses | 6 |
| T11 | 39 envelopes | 47; 6 of the old ones with `methods.semantic_shift` |
| T12 | the expected mutation list ends with `E-M5`; E-M5 on `for (const kind of ['collect', 'assessVolume', …])` | the same names, then `S-M1` to `S-M5`; E-M5 on `'assessSemanticShift', 'assessVolume', …]) {` |
| T13 | ID grammar `alert:(?:volume\|controversy):` | `alert:(?:volume\|controversy\|semantic_shift):` |
| T15, S24-D3 | `serves the 16 routes below` | `serves the 17 routes below` |
| T16 | status counts `[6, 19, 19, 9]` | `[6, 19, 19, 10]` |
| T17 | headings without the shift section | with `## Provisional semantic shift with a baseline` after `## Matched-age native engagement` |
| T18 | MR1 `methods` without `semantic_shift` | with `{'version': 'coded-negative-share-shift-live-page-v1', 'definition': None, 'model_ready': False}` |
| T19 | `['volume', 'controversy', 'engagement']` | `['volume', 'controversy', 'engagement', 'semantic_shift']` |
| T20 | `…, 'controversy', 'windows', …` | `…, 'controversy', 'semantic-shift', 'windows', …` |
| S24-D3 | `method_version` 3; owners `('alerts', 'semantic', 'engagement')` | 4; `('alerts', 'semantic', 'engagement', 'shift')` |
| S24-D3 | `### Recent X evidence, alerts and context — 17 tables` | `— 20 tables` |

### Base assertions that are removed, weakened or made empty

No assertion is removed or made empty. Each count, list and set edit changes the expected value by exactly the S24 addition, and the comparison stays exact. Four base checks are less strict:

| Old assertion | Decision | Where the fact is now |
|---|---|---|
| `investigation-form-check.mjs:236` (R12): `const ID_TEXT = /^(?:(?:window:\|alert:(?:volume\|controversy):)?…` | T13 | **new test** `S24 AC14, T13: no state of the default profile holds a semantic shift key` |
| `test_s22_docs.py`: `src/smi_monitoring/semantic/AGENTS.md` in `pinned` | T21 | narrowed; the strict fact is **dropped** (D1) |
| `test_s22_docs.py`: the insertions that `docs/development.md` can have | T22 | narrowed; the strict fact is **dropped** (D2) |
| `test_s22_docs.py`: `docs/adr/0021-pinned-local-alert-context.md` in `pinned` | T23 | narrowed; the strict fact is **dropped** (D3) |

## Lost checks

| Test | Old fact | Proof |
|---|---|---|
| `tests/client/investigation-form-shift.test.mjs`, `S24 AC14, T13: no state of the default profile holds a semantic shift key` | At the base, R12 refused each state with a key or string `alert:semantic_shift:…`. T13 permits it in each profile, also in the default profile, which has no semantic shift alert. | The test runs the full default profile (depth 8) and compares each state that the reducer returns with the exact base grammar. A control shows that the same scan finds the key of `a3` in the profile `semantic_shift`. |

Mutation proof (`S24-signoff-prep-evidence/mutation-proof.log`). The mutation makes `closeOpen` of `investigation-form.mjs` keep a semantic shift key when a controversy alert closes.

- The base checker finds the mutation (R12).
- The head checker does not find it in the default profile (no violation).
- The new test fails on the mutation. After the revert with `git checkout`, it passes, and `git diff --quiet 18f63e19 -- src` is true.

The new test showed no product defect.

## Dropped facts

| # | Old assertion (exact words) | File | Decision |
|---|---|---|---|
| D1 | `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` (the part for `src/smi_monitoring/semantic/AGENTS.md`) | `tests/test_s22_docs.py` (S22 AC16) | T21, S24-D6 Q1. The file now has the S24 paragraph. The rest is still equal to the S22 base. |
| D2 | `for inserted, base_text in (*S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES):` with `assert development == git('show', f'{BASE}:docs/development.md')` (the fact "only the S23 and S27 texts differ") | `tests/test_s22_docs.py` (S22 AC16, S23-D9) | T22, S24-D6 Q2. The document now has the `semantic_shift` table too. The rest is still equal to the S22 base. |
| D3 | The same `pinned` assertion as D1 (the part for `docs/adr/0021-pinned-local-alert-context.md`) | `tests/test_s22_docs.py` (S22 AC16) | T23, S24-D8 (C5). The ADR now has the S24 amendment. The rest is still equal to the S22 base. The amendment has the false ordinal of known issue V1. |

These three facts are not true after S24, so no new test can hold them.

## Checks at the sign-off head

All checks ran at `c9907d36`. Python 3.13.9. Each database command ran through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`.

| Check | Result |
|---|---|
| ruff (`ruff check src tests tools`) | passed |
| mypy (the 16 changed files under `src/` and `tools/`, as the types stage does) | passed. Note: mypy on the changed test files reports 1 error outside the types stage: `tests/test_s24_execution.py:521` (conditional function variants). It is there since commit `b3b6ca4c`. I did not change it. |
| lint-imports | 11 contracts kept, 0 broken |
| `tools/check_docs.py` | passed |
| `tools/check_client` | passed (4668 keys, 1731 references) |
| Node stage (`node --test` over all `tests/client/*.test.mjs`) | exit 0: 1047 tests, 1047 pass, 0 fail, 0 cancelled, 0 skipped (2835 s, Node v25.2.1, `--test-concurrency=4`, at the same time as the full pytest run) |
| Recorder `check_record.py --base b552ca93… --label S24-signoff` | exit 1, `CHECK_FAILED` at the guard stage with the 90 expected diagnostics (no approval is installed). `valid` true, `source_unchanged` true. Its 90 lines are the same as those of the S24-r1corr record. Record: `.scratch/pilot-roadmap/harness/check-records/c9907d363231-1798420598182296000-3e48621077654352ba1b2bba1104c7c9.json`. The recorder must run again after the human installs the approval. |
| Full serial pytest (one run, 10:17 to 13:05 KST) | **exit 1: 8 failed, 10378 passed, 285 errors** (10105 s) |
| Rerun of the 20 affected files alone (13:06 to 13:35 KST) | **exit 1: 4 failed, 630 passed** (1739 s). The 4 failures are the known `depth10000` tests. |

### The failures of the full run

The full run is not green. 288 different tests failed or had an error (293 result lines: 4 tests have a failure and a teardown error, and 1 test has two error lines), in 20 files. S24 changes none of these files (`git diff --name-only b552ca93 c9907d36` is empty for them).

| Problem in the full run | Cause | Rerun alone |
|---|---|---|
| 285 errors, and the failures `test_conversation_journeys.py::test_e65…`, `test_conversation_reads.py::test_e108…`, `test_discovery_rows.py::test_e12_e19…` | Lost database connection: `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly` | all passed |
| `test_decisions_regeneration.py::test_b3_r15…` | 503 instead of 200 at line 271. The ticket names this test: it is flaky under load, and it also fails at the base. In this run it also lost the database connection at its teardown. | passed |
| `test_source_selection_gatefix2.py::test_gf7…[depth10000-policy_digest]`, `[depth10000-ranked]`, `[depth10000-omitted]`; `test_source_selection_tasks.py::test_r33…[depth10000]` | `AttributeError: 'str' object has no attribute 'get'` at `src/smi_tasks/plans/__init__.py:230`. The same 4 tests fail with the same error at the base `b552ca93` on Python 3.13.9 (`S24-r1-report.md`, "Full suite and Node stage"). S24 changes no file under `src/smi_tasks` or `src/smi_ingestion`. | **failed again** (4) |

Thus 284 of the 288 tests passed in the rerun, and the other 4 are the known base failures. No test failed only in the rerun. I did not run a second full run. I infer that the load makes the Docker forwarder on port 6543 close connections. I did not prove it. Summary with each test ID: `S24-signoff-prep-evidence/pytest-summary.log`.

### Process notes

- The first run of `synthetic_verify.sh` used a wrong manifest hash (a shell quoting error gave the hash of empty input). The guard refused it with `APPROVAL_INVALID`, exit 1. I corrected the hash and ran the script again. The approval commit did not change. The output in this report is from the second run.
- For the mutation proof I changed `src/smi_review/static/client/investigation-form.mjs` for a short time and restored it with `git checkout`.

## Files

- New test: `S24 AC14, T13: no state of the default profile holds a semantic shift key` in `tests/client/investigation-form-shift.test.mjs` (commit `c9907d36`).
- Evidence: `.scratch/pilot-roadmap/implementor/S24-signoff-prep-evidence/` (`build_manifest.py`, `make_approval.sh`, `synthetic_verify.sh`, `check_approvals.json`, `guard-head.log`, `guard-revoked.log`, `synthetic-verification.log`, `mutation-proof.log`, `existing-test-diff.txt`, `pytest-summary.log`).
- This task changed no product code, tool, protected file or test file that exists at the ticket base.

## Lessons applied

- IMPLEM-022: the new test takes the older grammar from a literal of the base, has a positive control and has one failing mutation.
- IMPLEM-007: each sign-off script ran for real on the final commits.
- IMPLEM-001: the new test ran with its whole file, and the full suites ran again at the sign-off head.

