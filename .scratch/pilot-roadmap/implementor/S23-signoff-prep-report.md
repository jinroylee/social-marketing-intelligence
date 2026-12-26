# S23 sign-off preparation report

Goal: prepare the human sign-off of the protected-path changes and of the edits to existing tests of S23 (matched-age native engagement anomalies). I installed no approval. Only the human product owner decides. I did not open, create or write the real trust store.

- Guard base: `4daf748fb05e375a93d1c20d00dddacedb2e85ce` (the S23 ticket base).
- Code head of the review: `7afe7c44` (S23-D11). Product code is unchanged after it: `git diff --quiet 7afe7c44 7094243b -- src` is true.
- Sign-off head: `7094243bcff078302ef44de7ab9158489a0609c4` on `integration/pilot-roadmap-b`, not pushed. I did not merge `coord/pilot-roadmap` (the ticket forbids it).
- Commits after `7afe7c44`: `388f7067` (contract text of S23-D11, scratch only), `85040188` (S23-r1corr report and summary, scratch only), `7094243b` (the new lost-check test of step 5, with the sign-off scripts and the mutation proof). This report is committed after the sign-off head, and it is scratch only.
- `<git-common-dir>`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The trust store is `<git-common-dir>/h1-trust/context.json`.

## Read this first

1. **The guard reports 82 diagnostics on 34 paths:** 49 TEST_CHANGE, 25 ASSERTION_CHANGE and 8 PROTECTED_CHANGE. These are the same 82 lines as the S23-r1 and S23-r1corr records (line-by-line diff: no difference). No other rule or path appears. The new test of step 5 adds no finding.
2. **Eight protected paths:** seven `AGENTS.md` files and the new `src/smi_monitoring/engagement/CLAUDE.md` link (mode `120000`). The guard reports no tool file. The manifest covers exactly these 34 paths.
3. **One base assertion is widened by a decision and now has a new test.** `tests/test_s19_live_volume.py:449` admits the whole engagement package (S23-D7). The new test `test_r69_class_only_the_method_module_names_the_engagement_live_page_version` keeps the base strictness for that package. A mutation makes it fail. See "Lost checks".
4. **One old fact is dropped by a decision.** The strict byte-equal pin of `docs/development.md` (S22 AC16) now allows exactly the two S23 insertions (S23-D9 item 3). See "Dropped facts". The coordinator shows it to the owner.
5. **The ticket names the S23 own test files as `tests/test_s22_*.py`.** I read this as `tests/test_s23_*.py` (the files that do not exist at the ticket base). `tests/test_s22_*.py` files exist at the base, so a new test there would edit an existing file. The new test is in `tests/test_s23_engagement_method.py`.
6. **Known issues V1 and V2 stay open** (`reviews/S23-known-issues.md`, S23-D12). I did not fix them.

## Approval request

- Approval commit: `561f97b5539800757fbd091b7937af8608ac2be6` on the local branch `approval/S23-signoff-2026-12-27`. Its parent is the sign-off head `7094243b`. It is not pushed. It adds only `tools/check_approvals.json`. I made it with Git plumbing and a temporary index (`S23-signoff-prep-evidence/make_approval.sh`), as for S15 and S22. The branch of my worktree did not change.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S23-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504` (the same as the hash of the blob in the approval commit).
- Schema: `schema_version` 1, one approvals entry, `ticket` `S23`, `base_sha` `4daf748fb05e375a93d1c20d00dddacedb2e85ce`. Hashes and modes come from the Git objects of the base and the sign-off head (`build_manifest.py`). The two new engagement files have `before_sha256` and `before_mode` null. There are no wildcards.

| Path | Rules (diagnostic counts) |
|---|---|
| `src/smi_monitoring/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/engagement/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/engagement/CLAUDE.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/history/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/configuration/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_runtime/AGENTS.md` | PROTECTED_CHANGE (1) |
| `tests/client/discovery-display.test.mjs` | TEST_CHANGE (1) |
| `tests/client/discovery.test.mjs` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/client/monitoring-form-check.mjs` | TEST_CHANGE (7) |
| `tests/client/monitoring-form.test.mjs` | ASSERTION_CHANGE (1), TEST_CHANGE (2) |
| `tests/client/monitoring-values.mjs` | TEST_CHANGE (1) |
| `tests/s20_support.py` | TEST_CHANGE (3) |
| `tests/test_conversation_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_decisions_commands.py` | TEST_CHANGE (1) |
| `tests/test_graph_pages.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_runtime_acceptance.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_runtime_health.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_runtime_tick.py` | TEST_CHANGE (3) |
| `tests/test_s19_live_volume.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s19_regression_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (3) |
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
| `tests/test_s22_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (2) |
| `tests/test_s26_client_display.py` | TEST_CHANGE (1) |

Totals: 34 paths, 82 diagnostics.

### The JSON object for the trust store

The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "561f97b5539800757fbd091b7937af8608ac2be6", "manifest_sha256": "25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504", "decision_id": "S23-signoff-2026-12-27"}
```

## Synthetic verification

`S23-signoff-prep-evidence/synthetic_verify.sh` clones the worktree into the session scratchpad. The clone has its own git-common-dir, and the script refuses to run if that directory is the real one or is outside the scratch directory. The guard runs with `--repo <clone> --base 4daf748f… --head 7094243b…`. I ran it with the final approval commit. Output (`synthetic-verification.log`):

```
synthetic git-common-dir: <scratchpad>/signoff/synth/.git
== case 1: synthetic context absent (no S23 approval)
ls: <scratchpad>/signoff/synth/.git/h1-trust: No such file or directory
comparison base=4daf748fb05e375a93d1c20d00dddacedb2e85ce head=7094243bcff078302ef44de7ab9158489a0609c4
diagnostics: 82
  25 ASSERTION_CHANGE
   8 PROTECTED_CHANGE
  49 TEST_CHANGE
exit=1
== case 2: synthetic context with the S23 approval
{"schema_version": 1, "approvals": [{"approval_commit": "561f97b5539800757fbd091b7937af8608ac2be6", "manifest_sha256": "25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504", "decision_id": "S23-signoff-2026-12-27"}], "revoked": []}
comparison base=4daf748fb05e375a93d1c20d00dddacedb2e85ce head=7094243bcff078302ef44de7ab9158489a0609c4
diagnostics: 0
exit=0
== case 3: synthetic context with the S23 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "561f97b5539800757fbd091b7937af8608ac2be6", "manifest_sha256": "25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504", "decision_id": "S23-signoff-2026-12-27"}], "revoked": ["S23-signoff-2026-12-27"]}
comparison base=4daf748fb05e375a93d1c20d00dddacedb2e85ce head=7094243bcff078302ef44de7ab9158489a0609c4
diagnostics: 82
  25 ASSERTION_CHANGE
   8 PROTECTED_CHANGE
  49 TEST_CHANGE
exit=1
case 3 PROTECTED_CHANGE paths:
src/smi_monitoring/AGENTS.md
src/smi_monitoring/engagement/AGENTS.md
src/smi_monitoring/engagement/CLAUDE.md
src/smi_monitoring/history/AGENTS.md
src/smi_review/AGENTS.md
src/smi_review/configuration/AGENTS.md
src/smi_review/static/client/AGENTS.md
src/smi_runtime/AGENTS.md
```

The PROTECTED_CHANGE paths of case 3 are exactly the eight protected paths of the manifest. The guard logs of case 1 and case 3 are `guard-head.log` and `guard-revoked.log`.

## The test changes, by decision

Source: `git diff 4daf748fb05e375a93d1c20d00dddacedb2e85ce HEAD -- tests`, existing files only: 26 files, no file deleted. The exact changed lines are in `S23-signoff-prep-evidence/existing-test-diff.txt` (`git diff -U0`, 1391 lines). These 26 files did not change after the S23-r1 head `ad94f8d5`, so the line numbers below are the same as in `S23-r1-report.md`. Kinds: R = route-call change, X = text-source change, S = expected status or code change, C = count or set edit, O = something else.

| Decision | File and head lines | Kinds | What changed |
|---|---|---|---|
| T1 | `test_s20_monitoring_routes.py:81` | C | The M1 route list gets `('POST', '/monitoring/assessments/engagement')` at the end (16 pairs; `routes[:9]` stays). |
| T2 | `test_s20_monitoring_routes.py:100` | C | The M1 reason count goes from 53 to 54. |
| T3 | `test_s21_history_routes.py:19` | C | The count of `/monitoring` routes goes from 22 to 23. |
| T4 | `test_s20_client_display.py:19, 34, 63, 64, 73-76, 80, 86, 87, 108` | C | `OWNER_SETS` and `STATEMENT_CODES` get the engagement codes (limitations, method name, method versions, the `engagement` component, `ageBasis`, the engagement labels). The reason count goes from 53 to 54. |
| T5 | `test_s20_docs.py:40-41, 75-76, 130` | C | `COMMANDS` gets MC7 `POST /api/v1/monitoring/assessments/engagement`. The M1 screen list gets the two engagement-assessment addresses. The reason count goes from 53 to 54. |
| T6 | `test_s21_docs.py:101` | C | `(50, 12, 200, 53)` becomes `(50, 12, 200, 54)`. |
| T7 | `test_s21_history_read.py:117` | C | `len(M1_REASONS)` goes from 53 to 54. |
| T8 | `test_s21_client_display.py:10, 30, 35` | C | The import of `engagement`. The expected version set gets `engagement.PRODUCT_METHOD_VERSION`, and its size goes from 2 to 3. The exact equality with the client version map stays. |
| T9 | `test_runtime_health.py:197` | C | The component tuple gets `'engagement'` before `'maintenance'`. |
| T10 | `test_runtime_tick.py:513-514, 523, 531, 599, 604` | C | `CALL_SITES` gets the three engagement call sites. `OWNERS` and the class-test owners get `engagement`. |
| T11 | `test_s26_client_display.py:195, 197, 198` | C | The digests and counts of the three code sets are pinned again: 208 → 210, 416 → 420, 466 → 470. |
| T12 | `test_s20_client_values.py:16, 18-19, 30-33, 103-115, 122-123` | O | New recordings: MR1 with a configured engagement owner, MR7 `method=engagement`, MR8 engagement and the MC7 receipt (E107). |
| T13 | `tests/client/monitoring-values.mjs` (the recorded envelopes) | O | The base has 34 envelopes and the head has 39. 29 are equal. 5 (`topicsEmptyHistory`, `topicNew`, `topicActive`, `topics`, `topic`) only get `data.methods.engagement` = `{version: live-page-v1, definition: null, state: unconfigured, reason: engagement_definition_unconfigured}`. 5 are new (`assessedEngagement`, `engagement`, `engagementLost`, `historyEngagement`, `topicsEngagement`). The 97 removed diff lines are only alignment. I compared the parsed envelopes of both revisions, not the text. |
| T14 and S23-D8 (2) | `tests/s20_support.py:136, 142` | O | `self.engagement = None` in `M1.__init__`, and `engagement=self.engagement` in the `MonitoringReads` call. |
| S23-D7 | `test_s20_docs.py:129, 140`; `test_s21_docs.py:96`; `test_conversation_docs.py:41`; `test_graph_pages.py:1268, 1836`; `test_s22_docs.py:100, 103` | C | The installed table count goes from 98 to 101 (and the comment). The M1 route count goes from 15 to 16 (`test_s20_docs.py:129`). |
| S23-D7 | `test_s20_monitoring_limits.py:203` | C | The `/monitoring/` pattern count goes from 22 to 23. |
| S23-D7 | `test_s19_live_volume.py:449` | C | The package allow-list for `live-page-v1` gets `('smi_monitoring', 'engagement')`. **Widened.** See "Lost checks". |
| S23-D7 | `tests/client/discovery.test.mjs:299`; `tests/client/discovery-display.test.mjs:34` | C | The runtime component list: 6 → 7 last-recorded marks, and `CODE_LEAVES` gets the `engagement` state and reason. |
| S23-D7, S23-D8 | `test_s20_monitoring_limits.py:190` | S | The refusal status counts `[6, 19, 19, 8]` become `[6, 19, 19, 9]` (one more 503 for the new route). |
| S23-D7, S23-D8 | `test_runtime_acceptance.py:76` | S | The health components get `'engagement': 'disabled'`. |
| S23-D8 (1) | `test_s20_monitoring_reads.py:49-50` | X | The MR1 `methods` literal gets `engagement` (unconfigured). The `==` and every other key stay. |
| S23-D8 (3) | `test_decisions_commands.py:414` | C | `S20_ROUTES` gets MC7. |
| S23-D9 (1) | `test_s19_regression_docs.py:23` | X | The ADR 0019 SHA-256 pin takes the digest of the amended ADR. The ADR 0023 pin stays. |
| S23-D9 (2) | `test_s19_regression_docs.py:28` | X | `MONITORING_HEADINGS` gets `## Matched-age native engagement`. |
| S23-D9 (3) | `test_s22_docs.py:227-235, 258, 261-266` | O | `docs/development.md` leaves the `git diff` pin. The test removes exactly the two S23 insertions (each must occur once) and compares the rest with the S22 base. **Narrowed.** See "Dropped facts". |
| S23-D9 (4) | `test_s19_regression_docs.py:85-86` | C | The `method_version` count goes from 2 to 3, and the owner tuple gets `engagement`. |
| AC12, S23-D6 | `tests/client/monitoring-form-check.mjs`; `tests/client/monitoring-form.test.mjs` | O, C | The model checker of the monitoring form gets the `assessEngagement` command. The mutation table gets five mutations E-M1 to E-M5, one for each new reducer site, and the expected mutation list gets their names. Each of the 8 removed lines of the checker comes back with `assessEngagement` added (16 added lines). A new check R11 says that each command effect names a kind of `KINDS` (stronger). No base mutation and no base check is removed. |

### Expected results that changed (old value to new value)

| Decision | Old | New |
|---|---|---|
| T1 | 15 M1 route pairs, ending with `controversy` | 16, ending with `('POST', '/monitoring/assessments/engagement')` |
| T2, T4, T5, T6, T7 | 53 M1 reasons | 54 |
| T3, S23-D7 | 22 `/monitoring` routes (and patterns) | 23 |
| T5 | `COMMANDS` MC1 to MC6; 7 M1 screen addresses | MC1 to MC7; 9 addresses |
| T8 | 2 history method versions | 3 (with `engagement.PRODUCT_METHOD_VERSION`) |
| T9 | `('schedule', 'tasks', 'polling', 'volume', 'maintenance')` | `('schedule', 'tasks', 'polling', 'volume', 'engagement', 'maintenance')` |
| T10 | `CALL_SITES` and `OWNERS` without engagement | with `engagement.requested`, `engagement.assess`, `engagement.method_version` and the owner `engagement` |
| T11 | `STORED_REASONS` `e97aef67…` 208; `discovery.runtimeReason.` `29d3da40…` 416; `monitoring.storedReason.` `a9ad722f…` 466 | `3e47ca3b…` 210; `084e3c1d…` 420; `6597d288…` 470 |
| T13 | 34 envelopes; 5 without `methods.engagement` | 39 envelopes; the 5 with `methods.engagement` unconfigured |
| S23-D7 | 98 installed tables | 101 |
| S23-D7 | 15 M1 routes (`test_s20_docs.py:129`) | 16 |
| S23-D7 | 6 discovery components | 7 |
| S23-D7, S23-D8 | status counts `[6, 19, 19, 8]` | `[6, 19, 19, 9]` |
| S23-D7, S23-D8 | health components without `engagement` | `'engagement': 'disabled'` |
| S23-D8 (1) | MR1 `methods` without `engagement` | with `{'version': 'matched-age-engagement-live-page-v1', 'definition': None, 'state': 'unconfigured', 'reason': 'engagement_definition_unconfigured'}` |
| S23-D9 (1) | ADR 0019 `dfc3a767b9e7fff2ee53df4b8ab92486abb13aa49ae9899a31e38c9709b686b7` | `c51f03f11235cf6f7a1f33cd76389cf04034d25f1e0d0070b9cdccf9fda180fd` |
| S23-D9 (4) | `method_version` 2; owners `('alerts', 'semantic')` | 3; `('alerts', 'semantic', 'engagement')` |

### Base assertions that are removed, weakened or made empty

I checked each changed line of the 26 files. No assertion is removed or made empty. Every count and set edit changes the expected value by exactly the S23 addition, and the comparison stays exact (`==`). Two base assertions are less strict, both by a decision:

| Old assertion | Decision | Where the fact is now |
|---|---|---|
| `test_s19_live_volume.py:449`: `assert 'live-page-v1' not in text or path.parts[-3:-1] in {('smi_monitoring', 'alerts'), ('smi_monitoring', 'semantic')}, path` | S23-D7 | **new test** `test_r69_class_only_the_method_module_names_the_engagement_live_page_version` |
| `test_s22_docs.py`: `docs/development.md` in `pinned`, with `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` | S23-D9 (3) | narrowed to "no difference except the two named S23 insertions, each once"; the strict fact is **dropped** |

## Lost checks

| Test | Old fact | Proof |
|---|---|---|
| `tests/test_s23_engagement_method.py::test_r69_class_only_the_method_module_names_the_engagement_live_page_version` | In the base, only the `alerts` and `semantic` packages could hold `live-page-v1`. S23-D7 admits every module of `smi_monitoring/engagement`. | Only `smi_monitoring/engagement/method.py` holds the full engagement version `LIVE_PAGE`, and it is the only module of the package that holds `live-page-v1`. Each `EngagementAlerts(...)` call in `src` passes no `method_version` or `PRODUCT_METHOD_VERSION`. The calls are exactly in `smi_monitoring/store.py`, `smi_review/app.py`, `smi_review/configuration/composition.py` and `smi_review/monitoring_reads.py`. |

Mutation proof (`S23-signoff-prep-evidence/mutation-proof.log`; each mutation was reverted with `git checkout`, and `git diff --quiet 7afe7c44 -- src` was true after):

- M1: `src/smi_monitoring/engagement/store.py` gets `_MUTATION = 'matched-age-engagement-live-page-v1'`. Result: the test fails (`['…engagement/store.py'] == ['…engagement/method.py']`).
- M2: `src/smi_review/monitoring_reads.py:891` passes `method_version=engagement_method.LIVE_PAGE`. Result: the test fails at `monitoring_reads.py`.
- After the revert: 1 passed.

The new test showed no product defect. No other base assertion is lost, so no other new test is necessary.

## Dropped facts

| # | Old assertion (exact words) | File | Decision |
|---|---|---|---|
| D1 | `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'docs/development.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` (the part for `docs/development.md`) | `tests/test_s22_docs.py` (S22 AC16) | S23-D9 item 3: S23 adds the `engagement` definition sentence and the `engagement` runtime component to `docs/development.md`. The test removes exactly these two insertions and compares the rest with the S22 base. The fact "`docs/development.md` has no difference from the S22 base" is not true after S23. The other five pinned files stay in the strict pin. |

## Checks at the sign-off head

All checks ran at `7094243b`. Python 3.13.9. Each database command ran through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`.

| Check | Result |
|---|---|
| ruff (`ruff check src tests tools`) | passed |
| mypy (the 13 changed files under `src/` and `tools/`, as the types stage does) | passed. The new test file also passes. Note: mypy on all changed Python files also reports errors outside the types stage: `tests/s23_support.py:79` (`topics` needs an annotation; an S23 helper), `tests/test_s26_client_display.py:99, 130, 131` (they occur at the base too) and the scratch script `build_manifest.py`. |
| lint-imports | 11 contracts kept, 0 broken |
| `tools/check_docs.py` | passed |
| `tools/check_client` | passed (4447 keys, 1691 references) |
| Node stage (`node --test` over all `tests/client/*.test.mjs`) | exit 0: 993 tests, 993 pass, 0 fail, 0 cancelled, 0 skipped (2241 s, Node v25.2.1) |
| Recorder `check_record.py --base 4daf748f… --label S23-signoff` | exit 1, `CHECK_FAILED` at the guard stage with the 82 expected diagnostics (no approval is installed). `valid` true, `source_unchanged` true. Its 82 lines are the same as those of the S23-r1corr record. Record: `.scratch/pilot-roadmap/harness/check-records/7094243bcff0-1798316879090321000-f3fea5f2c9c349f087b031947b6e759b.json`. The recorder must run again after the human installs the approval. |
| Full serial pytest (one run, 05:28 to 07:35 KST) | 3 failed, 9223 passed, 88 errors (7649 s) |

### The failures of the full run

All 91 problems are in 5 files, and S23 changes none of them (`git diff --stat 4daf748f 7094243b` is empty for them). 90 of the error lines are lost database connections: `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly`. The first one is at the teardown of `test_discovery_rows.py::test_e12_e19…`, the same test where the S22 sign-off run and the S21-S26 record lost the connection. The third failure, `test_A7_two_overlapping_runs_hold_and_release_within_deadlines`, says `run A did not enter within 10s`. It ran between the lost connections of the same file.

| Run | Files | Result |
|---|---|---|
| Full run (05:28 to 07:35 KST) | all | 3 failed, 9223 passed, 88 errors. Errors: `test_discovery_rows.py` 6, `test_live_discovery.py` 12, `test_live_recent.py` 35, `test_live_schedules.py` 11, `test_lock_coordination_isolation.py` 24. Failed: `test_discovery_rows.py::test_e12_e19…`, `test_live_discovery.py::test_exhausted_shared_ceiling_and_source_policy_both_stop_before_https`, `test_lock_coordination_isolation.py::test_A7…` |
| Rerun of the 5 files alone (07:36 to 07:49 KST) | the 5 files | 142 passed, exit 0 (831 s) |

Each test that failed or had an error in the full run passed in the rerun. I did not run a second full run. `test_b3_r15…` (flaky under load, and it also fails at the base) did not fail in this run. I infer that the load makes the Docker forwarder on port 6543 close connections. I did not prove it. Summary: `S23-signoff-prep-evidence/pytest-summary.log`.

### Process notes

- One pytest run of the new test alone (`-k r69_class`, no database) ran without the wrapper by mistake. The test opens no database connection. Every later pytest run used the wrapper.
- `src/smi_review/AGENTS.md:64` still says "number reader for value, median_age_seconds and ratio". After S23-D11 the ratio has its own reader (`engagement_ratio`). The sentence is loosely true. The file is protected, and the ticket keeps product files as they are, so I did not change it. It is an observation for the owner.

## Files

- New test: `tests/test_s23_engagement_method.py::test_r69_class_only_the_method_module_names_the_engagement_live_page_version` (commit `7094243b`).
- Evidence: `.scratch/pilot-roadmap/implementor/S23-signoff-prep-evidence/` (`build_manifest.py`, `make_approval.sh`, `synthetic_verify.sh`, `check_approvals.json`, `guard-head.log`, `guard-revoked.log`, `synthetic-verification.log`, `mutation-proof.log`, `existing-test-diff.txt`, `pytest-summary.log`).
- No product code, existing test, tool or protected file changed.
