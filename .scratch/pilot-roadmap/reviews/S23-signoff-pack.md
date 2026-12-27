# S23 sign-off pack (2026-12-27)

1. Result: S23 is ready to close with known issues.
   - One review round. 4 findings: C1 MAJOR (real input), C2 to C4 MINOR. All 4 are fixed. The focused check of the fixes found 2 new MINOR findings (V1, V2). They are known issues. No BLOCKER or MAJOR finding is open.
   - The holdout gates found no product code defect. They found 68 defects in holdout tests, 1 defect in a product document sentence and 3 gaps in the contract (item 5).
   - The full pytest run at the sign-off head is not green: 3 failed, 88 errors (item 8). All are in 5 files that S23 does not change. 90 of the 91 problems are lost database connections. The 5 files pass when run alone (142 passed).
   - The trust entry is installed (item 17). The green record is running. Its result is pending.
2. Owner decision of 2026-12-24: you pre-approved every sign-off. The coordinator uses this pre-approval. This pack tells you what is approved. You can still revoke the decision id (item 22).
3. What S23 delivers. S23 is "matched-age native engagement anomalies". A marketer can now see when the likes of X posts rise in a way that is not only a rise in post volume. The method compares posts of the same age: it takes the "median" (the middle value) of the likes of the posts in an age band, in a baseline window (earlier) and in a detection window (later), and it reports a significant change only when the rise passes two configured limits. For a live page, the age of a post is an upper bound, so the result carries the label "young-age engagement". The result is source-free (no post text is kept) and it feeds a notification, a history series and a new part of the monitoring screen.
   - New package `src/smi_monitoring/engagement/` (the method owner) with three new tables: `monitoring_engagement_assessments`, `monitoring_engagement_requests`, `monitoring_engagement_alerts`. No installed table changes. The table count goes from 98 to 101.
   - New configuration table `[monitoring.engagement]` (ten keys). Without it, the method reads `unconfigured` with the code `engagement_definition_unconfigured`.
   - New command MC7 `POST /api/v1/monitoring/assessments/engagement`. The reads MR1, MR2, MR7 and MR8 gain the engagement method. The history series `matched_age_likes` (MR10) becomes available. The monitoring route count goes from 22 to 23. The list of reason codes (`M1_REASONS`) goes from 53 to 54.
   - The runtime gets a new component `engagement`, after `volume`. One failed item keeps the component `healthy` with `failed` 1 (decision S23-G24b). The inbox shows "X engagement alert" with a link to the detail view.
   - The screen has an engagement form, list and detail view, in English and Korean.
   - The volume and controversy methods, their history and M2 do not change (AC15). The contract has a recording step that proves it.
   - No live provider call, no credential, no price and no readiness claim.
4. The head and the range:
   - Guard base (the signed-off S22 head): `4daf748fb05e375a93d1c20d00dddacedb2e85ce`. Sign-off head: `7094243bcff078302ef44de7ab9158489a0609c4`, on `integration/pilot-roadmap-b` (not pushed). Branch head: `7413bf0ae07e225fb69266fd0847dd1b08b06880` (the sign-off head plus the report commit; scratch files only). Product code head: `7afe7c44` (S23-D11). I checked the heads with `git rev-parse`.
   - Between the product code head and the sign-off head, only one non-scratch file changes: `tests/test_s23_engagement_method.py` (one new test, item 12). I checked this with `git diff --name-only`.
   - Range base to sign-off head: 49 commits (41 without `.scratch`). Without `.scratch`: 81 files change (7,842 lines added, 353 removed). Of them: 27 under `src/` (7 new files, 20 changed; 1,659 added, 158 removed), 40 under `tests/` (14 new, 26 changed; 5,976 added, 154 removed), 11 under `docs/` (196 added, 34 removed) and 3 under `implementation-roadmap/`. The 11 documents include an amendment of `docs/adr/0019-source-free-quantitative-alert-history.md` (2 lines). No new ADR.
   - Existing test files changed: 26 (1,009 lines added, 154 removed; 888 added and 97 removed are in `tests/client/monitoring-values.mjs`). No test file is deleted or renamed. I checked these totals against `git diff --numstat`.
   - Scope: S23 stays on the branch of writer 2. It is not merged into `coord/pilot-roadmap`. S27 is also on a separate branch. See item 20.
5. Review and gate:
   - Plan: 16 acceptance criteria (AC1 to AC16, plus AC9a), 158 contract rows (E1 to E158) and 14 existing-test entries (T1 to T14). The plan gate had 13 questions (Q0 to Q12 and Q3b; all decided by the Answerer with option a; Q0 by the coordinator). The gap exam found 37 gaps. 13 gap decisions in 3 card sets were made (G2, G11, G14, G15, G18 to G22, G24, G32, G34 and G24b).
   - Holdout gates: 0 product code defects. 68 holdout-test defects (13 + 11 Python and 44 Node at gate 1). 1 product document defect (the E110 sentence in `docs/monitoring.md`). 3 contract points (decision S23-D10). Gate fix 1 made 2 product document fixes (head `beada6f7`). Gate 1: Python 681 tests with 28 failed, Node 118 with 44 failed. Gate 3 at the corrected head: Python 682 of 682, Node 118 of 118.
   - Round 1 (Codex Sol lead; generation f2eccdf0): 4 candidates. C1 MAJOR, C2 to C4 MINOR. No BLOCKER. 8 of 8 Claude votes said REAL. Validator: 4 of 4 REAL. The tally says ACCEPT for all 4. All 4 were corrected by writer 2, each with a failing test first (commits `f0b15e01` to `7afe7c44`).
     - C1 (MAJOR): an unrelated capture with an unknown time, or a lost body, hid the limitation `metric_value_missing`. This is a real input. The fix covers every trigger of the guard (class rule), in both windows and both method versions.
     - C2: a stored method name, significance or uncertainty text that is not the owner value now gives a null comparison on every read. The outcome, the limitations and the support state stay.
     - C3: a stored alert time that Python cannot hold no longer gives a database error. `/inbox` stays available and the notification shows the unreadable text.
     - C4: when the time budget of a tick ends at a page boundary, the engagement step now counts the unassessed pairs on later pages as waiting. It starts no assessment after the budget.
   - Plan gate PG1 (decision S23-D11): the MR8 `ratio` reader now admits 0 to 2×10^15 (the largest positive ratio with half-integer medians). A new real-producer test uses this maximum. PG2, PG3 and the null-point wording were contract text edits. PG4 to PG6 are backlog.
   - Focused Validator check of the correction (`reviews/S23-r1check/validator-vote.md`, generation 0e7aaa1f): BLOCKER 0, MAJOR 0, MINOR 2 (V1, V2). Both need a damaged stored method field that no producer writes. Decision S23-D12: known issues. There is no round 2.
6. Closure note: `reviews/S23-closure-note.md` is written. Its lines "sign-off prep ticket not yet sent", "pack pending", "trust entry pending" and "gate 3 Node pending" are old. This pack and the prep report replace them.
7. Tests and checks. Results are for the sign-off head, Python 3.13.9, Node v25.2.1.
   - Node, all client test files (`node --test tests/client/*.test.mjs`): 993 passed, 0 failed, 0 cancelled, 0 skipped (2,241 s).
   - ruff (`src tests tools`) passed. mypy on the 13 changed `src` and `tools` files (the types stage) passed. mypy on all changed Python files also shows errors outside that stage: `tests/s23_support.py:79` (an annotation, S23 helper) and `tests/test_s26_client_display.py:99, 130, 131` (the same lines are in the base), plus one scratch script.
   - Import contracts: 11 kept, 0 broken. `tools/check_docs.py` passed. Client catalog check passed (4,447 keys, 1,691 references).
   - Focused counts (from the reports; I did not rerun them): the 10 `tests/test_s23_*.py` files, 464 passed after the correction. The task tests, 468 passed. The runtime, read and docs siblings, 766 passed. The Validator ran the 4 changed S23 test files (233 passed) and a wider S23 set (332 passed) at head `85040188`. The new test of the sign-off step passes (1 passed).
   - Holdout gate 3: Python 682 of 682, Node 118 of 118.
   - Check record at the sign-off head (label `S23-signoff`, `7094243bcff0-1798316879090321000-f3fea5f2c9c349f087b031947b6e759b.json`): exit 1 at the guard, as expected before approval. `valid` true, `source_unchanged` true. 82 diagnostics: 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE. The Python and Node stages are `not_run` (the guard stops first), so the record has no test counts. These are the same 82 lines as in the records of rounds `S23-r1` and `S23-r1corr`. The new sign-off test adds no diagnostic. I counted the three rule names in the record log: 49, 25 and 8.
   - Green record: running. The result is pending. The coordinator reports it in the status message.
8. The full run and the known failures:
   - One full serial pytest run at the sign-off head (05:28 to 07:35 KST, 7,649 s, through the database wrapper): 9,223 passed, 3 failed, 88 errors. It is not green.
   - All 91 problems are in 5 files that S23 does not change (`git diff --stat 4daf748f 7094243b` is empty for them): `test_discovery_rows.py` (1 failed, 6 errors), `test_live_discovery.py` (1 failed, 12 errors), `test_live_recent.py` (35 errors), `test_live_schedules.py` (11 errors) and `test_lock_coordination_isolation.py` (1 failed, 24 errors).
   - 90 of the 91 problems have one message: `psycopg.OperationalError` "server closed the connection unexpectedly", from the database port 6543. The first one is at `test_e12_e19` in `test_discovery_rows.py`, the same test that lost the connection in the S22 sign-off run and the S27 run. The other problem is `test_A7_two_overlapping_runs_hold_and_release_within_deadlines` ("run A did not enter within 10s"). It ran between the lost connections of the same file.
   - Rerun of the 5 files alone (07:36 to 07:49 KST, 831 s): 142 passed, exit 0. Every test that failed or had an error in the full run passed in the rerun.
   - The probable cause is a high number of new connections in a short time (the Docker forwarder on port 6543). This cause is not proved. `test_b3_r15` (flaky under load; it also fails at the base) did not fail in this run.
   - No `test_s23_*` file has a failure or an error. Earlier writer runs: 9,204 passed, 7 failed, 67 errors (code head before the correction) and 8,310 passed, 8 failed, 969 errors (lost connections). None of the problems was in an S23 file.
   - I did not run a second full run.
9. Sign-off reasons: 8 protected paths (7 `AGENTS.md` and 1 `CLAUDE.md` symlink); edits of existing tests in 26 files; one widened assertion (item 12); one dropped fact (item 13); 3 new tables; a new public command (MC7) and a changed public read (MR1, MR2, MR7, MR8); a new runtime component; 82 guard diagnostics; more than 2,000 changed lines.
10. The 8 protected paths. Each is a path that the guard protects. Each was changed on purpose by the contract (AC14 lists the guidance files):
    - `src/smi_monitoring/AGENTS.md`: names the new `engagement/` owner; the `history/` sentence says that the review application registers the series `matched_age_likes`.
    - `src/smi_monitoring/engagement/AGENTS.md`: new file. It explains the engagement owner (responsibility, modules, interface, invariants). Native post identity is the exact string (decision S23-G15).
    - `src/smi_monitoring/engagement/CLAUDE.md`: new relative symlink to `AGENTS.md` (mode `120000`). I checked the mode in Git.
    - `src/smi_monitoring/history/AGENTS.md`: the registered series `matched_age_likes`, its unit `likes` and its reader `EngagementAlerts.points`. `POINT_REASONS` does not change.
    - `src/smi_review/AGENTS.md`: the engagement method in M1 (`METHODS` entry, MR1, MR2, MR7, MR8, MC7) and the inbox rule for engagement alerts. Line 64 still says "number reader for value, median_age_seconds and ratio". After decision S23-D11 the ratio has its own reader (`engagement_ratio`), so the sentence is only loosely true. The file is protected and the ticket keeps product files as they are, so the Implementor left the sentence. See item 19.
    - `src/smi_review/configuration/AGENTS.md`: the optional table `[monitoring.engagement]` and its runtime check.
    - `src/smi_review/static/client/AGENTS.md`: the reducer interface of `monitoring-form.mjs` with the new command `assessEngagement`.
    - `src/smi_runtime/AGENTS.md`: the new component `engagement` (tick order `schedule`, `tasks`, `polling`, `volume`, `engagement`, `maintenance`) and its owner calls.
11. Existing-test edits. Classes: R route call, X text source, S expected status or code, C count or set, O other. Decisions: S23-Q0 (T1 to T14), S23-D7 (count pins of the same class), S23-D8 (three more edits), S23-D9 (four document-test edits), AC12 and S23-D6 (the form checker). Each decision says: the Implementor lists every edit; no assertion becomes weaker; the product owner approves at sign-off. The coordinator accepted them under your delegation. The line numbers are from the prep report (`implementor/S23-signoff-prep-report.md`; `implementor/S23-signoff-prep-evidence/existing-test-diff.txt` has the exact lines). I checked the file list and the line totals, not each line.

    | Entry | File | Lines (head) | Class | What changed | Why | Weaker? |
    |---|---|---|---|---|---|---|
    | T1, T2 | `tests/test_s20_monitoring_routes.py` | 81, 100 | C | The M1 route list gets `('POST', '/monitoring/assessments/engagement')` (16 pairs; `routes[:9]` stays). The M1 reason count goes from 53 to 54 | New route MC7; one new reason code | No |
    | T3 | `tests/test_s21_history_routes.py` | 19 | C | The count of `/monitoring` routes goes from 22 to 23 | New route | No |
    | T4 | `tests/test_s20_client_display.py` | 19, 34, 63, 64, 73-76, 80, 86, 87, 108 | C | `OWNER_SETS` and `STATEMENT_CODES` get the engagement codes (limitations, method name, method versions, the `engagement` component, `ageBasis`, engagement labels). Reason count 53 to 54 | New client map values | No |
    | T5, S23-D7 | `tests/test_s20_docs.py` | 40-41, 75-76, 129, 130, 140 | C | `COMMANDS` gets MC7. The M1 screen list gets the two engagement-assessment addresses. Reason count 53 to 54. M1 route count 15 to 16. Installed table count 98 to 101 | New command, screens and tables | No |
    | T6, S23-D7 | `tests/test_s21_docs.py` | 96, 101 | C | `(50, 12, 200, 53)` becomes `(50, 12, 200, 54)`. Table count 98 to 101 | Same | No |
    | T7 | `tests/test_s21_history_read.py` | 117 | C | `len(M1_REASONS)` goes from 53 to 54 | One new reason code | No |
    | T8 | `tests/test_s21_client_display.py` | 10, 30, 35 | C | Import of `engagement`. The expected version set gets `engagement.PRODUCT_METHOD_VERSION`; its size goes from 2 to 3. The exact equality with the client version map stays | New method version | No |
    | T9 | `tests/test_runtime_health.py` | 197 | C | The component tuple gets `'engagement'` before `'maintenance'` | New runtime component | No |
    | T10 | `tests/test_runtime_tick.py` | 513-514, 523, 531, 599, 604 | C | `CALL_SITES` gets the three engagement call sites. `OWNERS` and the class-test owners get `engagement` | New runtime component | No |
    | T11 | `tests/test_s26_client_display.py` | 195, 197, 198 | C | Three digests and counts of code sets change: 208 to 210, 416 to 420, 466 to 470 | New stored reasons and client keys | No |
    | T12 | `tests/test_s20_client_values.py` | 16, 18-19, 30-33, 103-115, 122-123 | O | New recordings: MR1 with a configured engagement owner, MR7 `method=engagement`, MR8 engagement and the MC7 receipt (E107) | New reads | No |
    | T13 | `tests/client/monitoring-values.mjs` | whole file (888 added, 97 removed) | O | The recorded envelopes go from 34 to 39. 29 are equal. 5 (`topicsEmptyHistory`, `topicNew`, `topicActive`, `topics`, `topic`) only get `data.methods.engagement` = `{version: live-page-v1, definition: null, state: unconfigured, reason: engagement_definition_unconfigured}`. 5 are new (`assessedEngagement`, `engagement`, `engagementLost`, `historyEngagement`, `topicsEngagement`). The 97 removed lines are only alignment | New recordings (regenerated by T12). The Implementor compared the parsed envelopes of both revisions, not the text | No |
    | T14, S23-D8 (2) | `tests/s20_support.py` | 136, 142 | O | `self.engagement = None` in `M1.__init__`, and `engagement=self.engagement` in the `MonitoringReads` call | New keyword of `MonitoringReads` | No |
    | S23-D7 | `tests/test_conversation_docs.py` | 41 | C | Installed table count 98 to 101 | 3 new tables | No |
    | S23-D7 | `tests/test_graph_pages.py` | 1268, 1836 | C | Installed table count 98 to 101 | Same | No |
    | S23-D7 | `tests/test_s20_monitoring_limits.py` | 190, 203 | S, C | The refusal status counts `[6, 19, 19, 8]` become `[6, 19, 19, 9]` (one more 503 for the new route). The `/monitoring/` pattern count goes from 22 to 23 | New route | No |
    | S23-D7, S23-D8 | `tests/test_runtime_acceptance.py` | 76 | S | The health components get `'engagement': 'disabled'` | New runtime component | No |
    | S23-D7 | `tests/client/discovery.test.mjs` | 299 | C | The runtime component list: 6 to 7 last-recorded marks | New runtime component | No |
    | S23-D7 | `tests/client/discovery-display.test.mjs` | 34 | C | `CODE_LEAVES` gets the `engagement` state and reason | New runtime component | No |
    | S23-D7 | `tests/test_s19_live_volume.py` | 449 | C | The package allow-list for `live-page-v1` gets `('smi_monitoring', 'engagement')` | The engagement method module holds the live-page version | Yes: widened (item 12) |
    | S23-D7, S23-D9 (3) | `tests/test_s22_docs.py` | 100, 103, 227-235, 258, 261-266 | C, O | Table count 98 to 101 (and its comment). `docs/development.md` leaves the strict `git diff` pin. The test removes exactly the two S23 insertions (each must occur once) and compares the rest with the S22 base | S23 adds two sentences to `docs/development.md` | Yes: narrowed (item 13) |
    | S23-D8 (1) | `tests/test_s20_monitoring_reads.py` | 49-50 | X | The MR1 `methods` literal gets `engagement` (`unconfigured`). The `==` and every other key stay | New key in MR1 | No |
    | S23-D8 (3) | `tests/test_decisions_commands.py` | 414 | C | `S20_ROUTES` gets MC7 | New route | No |
    | S23-D9 (1, 2, 4) | `tests/test_s19_regression_docs.py` | 23, 28, 85-86 | X, C | The ADR 0019 SHA-256 pin takes the digest of the amended ADR (the ADR 0023 pin stays). `MONITORING_HEADINGS` gets `## Matched-age native engagement`. The `method_version` count goes from 2 to 3 and the owner tuple gets `engagement` | ADR 0019 amendment; new document section; new owner | No |
    | AC12, S23-D6 | `tests/client/monitoring-form-check.mjs` | whole file (16 added, 8 removed) | O | The model checker of the form gets the command `assessEngagement`. Each of the 8 removed lines comes back with `assessEngagement` added. A new check R11 says that each command effect names a kind of `KINDS` | New reducer command | No (R11 is stronger) |
    | AC12, S23-D6 | `tests/client/monitoring-form.test.mjs` | whole file (9 added, 2 removed) | C | The mutation table gets five mutations E-M1 to E-M5, one for each new reducer site, and the expected mutation list gets their names | New reducer command | No. No base mutation and no base check is removed |

    - The guard sees the 26 files as 34 paths together with the 8 protected paths of item 10 (item 16).
    - The contract entry T13 says "regenerated by T12". The Implementor wrote the five new envelopes and compared the parsed envelopes (29 equal).
    - Classes of change that matter to a product owner: counts and sets grow by exactly the S23 addition; two older checks are less strict (items 12 and 13).
12. Lost check and the new test that carries it. The contract says no assertion becomes weaker. The prep report found one base assertion that became weaker by a decision: `tests/test_s19_live_volume.py:449` (S23-D7).

    | ID | Old check | What is weaker now | New test | Mutations that make it fail |
    |---|---|---|---|---|
    | L1 | In the base, only the `alerts` and `semantic` packages of `smi_monitoring` could hold the text `live-page-v1`: `assert 'live-page-v1' not in text or path.parts[-3:-1] in {('smi_monitoring', 'alerts'), ('smi_monitoring', 'semantic')}, path` | The test now admits every module of `smi_monitoring/engagement` | `tests/test_s23_engagement_method.py::test_r69_class_only_the_method_module_names_the_engagement_live_page_version` (commit `7094243b`) | M1, M2 |

    - What the new test proves: only `smi_monitoring/engagement/method.py` holds the full engagement version `LIVE_PAGE`, and it is the only module of the package that holds `live-page-v1`. Each `EngagementAlerts(...)` call in `src` passes no `method_version`, or `PRODUCT_METHOD_VERSION`. The calls are exactly in `smi_monitoring/store.py`, `smi_review/app.py`, `smi_review/configuration/composition.py` and `smi_review/monitoring_reads.py`.
    - Mutation proof (`implementor/S23-signoff-prep-evidence/mutation-proof.log`): M1 makes `src/smi_monitoring/engagement/store.py` name the version; the test fails. M2 makes `src/smi_review/monitoring_reads.py:891` pass `method_version=engagement_method.LIVE_PAGE`; the test fails. After the revert (`git checkout`; `git diff --quiet 7afe7c44 -- src` was true), the test passes (1 passed). The new test found no product defect.
    - I did not rerun the mutations. I did not check that L1 is the only weaker check. I trust the prep report: it says it checked each changed line of the 26 files, and that no other base assertion is removed, weakened or made empty. Every count and set edit changes the expected value by exactly the S23 addition and keeps the exact comparison (`==`).
    - The test file `tests/test_s23_engagement_method.py` is a new S23 file. The prep step added one test to it and changed no existing test.
13. Dropped fact (the new test has no equal fact; you see it here):
    - D1: in `tests/test_s22_docs.py` (S22 AC16), `docs/development.md` was in the strict pin. The exact old words are: `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'docs/development.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` (the part for `docs/development.md`).
    - Now the test allows exactly two S23 insertions (the `engagement` definition sentence and the `engagement` runtime component), each once, and compares the rest of the file with the S22 base. The other five pinned files stay in the strict pin. The strict fact "`docs/development.md` has no difference from the S22 base" is dropped, because it is not true after S23 (decision S23-D9, item 3).
    - Recommendation: accept. The rest of the file stays pinned byte for byte, and each insertion must occur exactly once. It is a narrower pin, not a lost fact that the user sees.
14. Expected results that changed (all on purpose; old value to new value):
    - 15 M1 route pairs become 16, ending with `('POST', '/monitoring/assessments/engagement')` (T1). 22 `/monitoring` routes and patterns become 23 (T3, S23-D7).
    - 53 M1 reasons become 54 (T2, T4, T5, T6, T7).
    - M1 commands MC1 to MC6 become MC1 to MC7, and 7 M1 screen addresses become 9 (T5).
    - 2 history method versions become 3 (T8).
    - The runtime component tuple gets `engagement` before `maintenance` (T9). `CALL_SITES` and `OWNERS` get the engagement entries (T10). The health components get `'engagement': 'disabled'`. 6 discovery components become 7.
    - Code set digests and counts: `STORED_REASONS` 208 becomes 210 (`e97aef67…` to `3e47ca3b…`); `discovery.runtimeReason.` 416 becomes 420 (`29d3da40…` to `084e3c1d…`); `monitoring.storedReason.` 466 becomes 470 (`a9ad722f…` to `6597d288…`) (T11).
    - 98 installed tables become 101 (S23-D7). Refusal status counts `[6, 19, 19, 8]` become `[6, 19, 19, 9]`.
    - MR1 `methods` gets `engagement` with `{'version': 'matched-age-engagement-live-page-v1', 'definition': None, 'state': 'unconfigured', 'reason': 'engagement_definition_unconfigured'}` (S23-D8 (1)).
    - ADR 0019 SHA-256 pin: `dfc3a767b9e7fff2ee53df4b8ab92486abb13aa49ae9899a31e38c9709b686b7` becomes `c51f03f11235cf6f7a1f33cd76389cf04034d25f1e0d0070b9cdccf9fda180fd` (S23-D9 (1)). `method_version` count 2 becomes 3 and owners `('alerts', 'semantic')` become `('alerts', 'semantic', 'engagement')` (S23-D9 (4)).
    - The recorded envelopes: 34 become 39 (T13).
15. Decisions of the coordinator and the Answerer under your delegation (you approved none one by one). Full list: `reviews/S23-constraints.md`.
    - S23-Q0 to Q12 and Q3b (Answerer, all option a, Q0 by the coordinator), among them: Q1 (the statistic is the median of the configured metric over distinct posts in the age band; a significant change needs both a minimum increase and a minimum ratio), Q2 (only `like_count`), Q4 (a configured threshold signal; no statistical test), Q8 (M2 stays at two methods), Q9 (the definition comes from `[monitoring.engagement]`).
    - S23-G2, G11, G14, G15, G18 to G22, G24, G24b, G32 and G34 (Answerer; contract gaps).
    - S23-D6 (the mutation count in the contract is a defect of the contract; read it as "every installed mutation plus E-M1 to E-M5"), D7 to D9 (the existing-test edits of item 11), D10 (gate 1: an incomplete live window with no retrieval time gives `collection_incomplete` and `measurement_time_unknown`; the exclusion sentence names its method; the traceability state cells name S23), D11 (the ratio domain 0 to 2×10^15 and the contract text edits), D12 (V1 and V2 are known issues; no more rounds).
    - Owner decision W02 (2026-12-02): accepted; no more is needed for S23.
16. Approval request and ownership table:
    - Branch `approval/S23-signoff-2026-12-27` (local, not pushed). Approval commit `561f97b5539800757fbd091b7937af8608ac2be6`. Its parent is the sign-off head `7094243b…` (I checked this with `git rev-parse`). It adds only `tools/check_approvals.json` (369 lines). The Implementor made it with Git plumbing and a temporary index (`make_approval.sh`).
    - Manifest SHA-256 `25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504`. I computed it from `git show 561f97b5:tools/check_approvals.json`, and it matches. Schema 1, one entry `S23`, base `4daf748f…`, 34 exact paths (8 protected, 26 test files), no wildcard. The two new engagement files have `before_sha256` and `before_mode` null. Hashes and modes come from the Git objects.
    - Guard findings, 82 in all: 8 PROTECTED_CHANGE, 49 TEST_CHANGE, 25 ASSERTION_CHANGE. All belong to S23.

    | Path | Guard count | Entry |
    |---|---|---|
    | 8 protected paths (item 10) | PROTECTED_CHANGE 1 each | AC14 guidance files |
    | `tests/client/discovery-display.test.mjs` | T 1 | S23-D7 |
    | `tests/client/discovery.test.mjs` | A 1, T 1 | S23-D7 |
    | `tests/client/monitoring-form-check.mjs` | T 7 | AC12, S23-D6 |
    | `tests/client/monitoring-form.test.mjs` | A 1, T 2 | AC12, S23-D6 |
    | `tests/client/monitoring-values.mjs` | T 1 | T13 |
    | `tests/s20_support.py` | T 3 | T14, S23-D8 (2) |
    | `tests/test_conversation_docs.py` | A 1, T 1 | S23-D7 |
    | `tests/test_decisions_commands.py` | T 1 | S23-D8 (3) |
    | `tests/test_graph_pages.py` | A 2, T 2 | S23-D7 |
    | `tests/test_runtime_acceptance.py` | A 1, T 1 | S23-D7, D8 |
    | `tests/test_runtime_health.py` | A 1, T 1 | T9 |
    | `tests/test_runtime_tick.py` | T 3 | T10 |
    | `tests/test_s19_live_volume.py` | A 1, T 1 | S23-D7 (L1) |
    | `tests/test_s19_regression_docs.py` | A 1, T 3 | S23-D9 (1, 2, 4) |
    | `tests/test_s20_client_display.py` | A 1, T 3 | T4 |
    | `tests/test_s20_client_values.py` | T 2 | T12 |
    | `tests/test_s20_docs.py` | A 4, T 3 | T5, S23-D7 |
    | `tests/test_s20_monitoring_limits.py` | A 2, T 2 | S23-D7, D8 |
    | `tests/test_s20_monitoring_reads.py` | A 1, T 1 | S23-D8 (1) |
    | `tests/test_s20_monitoring_routes.py` | A 2, T 2 | T1, T2 |
    | `tests/test_s21_client_display.py` | A 1, T 1 | T8 |
    | `tests/test_s21_docs.py` | A 2, T 2 | T6, S23-D7 |
    | `tests/test_s21_history_read.py` | A 1, T 1 | T7 |
    | `tests/test_s21_history_routes.py` | A 1, T 1 | T3 |
    | `tests/test_s22_docs.py` | A 1, T 2 | S23-D7, S23-D9 (3) (D1) |
    | `tests/test_s26_client_display.py` | T 1 | T11 |

    - Totals: 34 paths, 82 diagnostics (8 + 49 + 25). The per-file counts add up to these totals (I added them).
    - Synthetic guard check (temporary clone with its own Git directory; the script refuses to run in the real Git directory; the real trust store was not used): no approval gives exit 1 (82 diagnostics); with the approval, exit 0 (0 diagnostics); with the decision id revoked, exit 1 (the same 82; the protected paths are exactly the 8 of the manifest). Log: `implementor/S23-signoff-prep-evidence/synthetic-verification.log`. I did not rerun it.
    - Per-path guard counts are from the prep report. I did not recount them from the check record. I counted only the three rule names in the record log (49, 25, 8) and read the record header.
17. Trust entry. The coordinator installed this object in `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json` on 2026-12-27 (backup first; earlier entries stay). The trust store now has 24 entries, including S27. The green record is running. Its result is pending. No edit of the trust store is allowed while a record runs.

    {"approval_commit": "561f97b5539800757fbd091b7937af8608ac2be6", "manifest_sha256": "25b7ecf46b4525e8e03825ea087b3965ad289f0823d01fba57e402d80064b504", "decision_id": "S23-signoff-2026-12-27"}

18. Texts of the ticket that name another ticket. The sign-off prep ticket says "new tests in `tests/test_s22_*.py`" for the S23 own test files. The Implementor read this as `tests/test_s23_*.py` (the files that do not exist at the ticket base). `tests/test_s22_*.py` files exist at the base, so a new test there would edit an existing file. The new lost-check test is in `tests/test_s23_engagement_method.py`. This reading fits the facts that I checked: `tests/test_s22_docs.py` is an existing file that S23 edits (item 11), and `tests/test_s23_engagement_method.py` is a new file. If the reading is wrong, tell the coordinator before you approve.
19. Known issues and limits (`reviews/S23-known-issues.md`). Two MINOR findings. Both are synthetic: they need a damaged stored method field that no producer writes.
    - V1: an unreadable stored method `name`, `significance` or `uncertainty` hides the limitation `assessment_input_changed`. Where: `src/smi_monitoring/engagement/store.py:248` (`_read`: `_fixed_fields_readable` gates the whole evaluation branch, so the digest comparison does not run). Effect: with such a field and a changed input, the read gives comparison null and limitations `[]`. It should keep `["assessment_input_changed"]` (AC6, G20). This is new in the C2 fix. Before the C2 fix, the limitation showed. Fix hint: evaluate whenever the definition is readable, and set only `comparison` to null for the unreadable field.
    - V2: the sentence at `docs/monitoring.md:437` says more than the code does. It lists keys that stay readable in cases where V1 hides one. The sentence also says the document as a whole is compared, while the code withholds the comparison only when the document or the definition cannot be read. Fix hint: fix with V1, or narrow the sentence.
    - Decision S23-D12: known issues, not fixed in S23 (the same pattern as S22 V1 to V4). No further review round.
    - Observation: `src/smi_review/AGENTS.md:64` is loosely true after D11 (item 10). It is protected, so it stays as it is. It is an observation for you.
    - Environment: lost database connections under load (item 8). `test_e12_e19` needs its own backlog ticket (also named in the S22 and S27 packs).
    - Process notes: one pytest run of the new test alone (`-k r69_class`, no database) ran without the database wrapper by mistake. The test opens no database connection. Every later run used the wrapper. In an earlier round, the Validator stopped once on a permission prompt for a long shell command. The coordinator told it to use short plain commands. No approval was given.
    - Not done: no real browser was run. The human checklist of AC16 (five outcomes) is delivered for S25 or S35 and is not a gate of this ticket. No live provider request. No readiness claim.
20. Open risks:
    - Integration. S23 and S27 live on separate branches. Neither is merged into `coord/pilot-roadmap`. The first merge of S27 conflicted with S23 in `tests/test_s26_client_display.py` (digests and counts). Both tickets edit the same count tests: `test_conversation_docs.py`, `test_graph_pages.py`, `test_s20_docs.py`, `test_s21_docs.py`, `test_runtime_health.py`, `test_runtime_tick.py` and `test_s26_client_display.py`. The later merge must edit these tests and set the sums. Both tickets move the table count from 98 to 101 on their own branch, so the merged count is 104 with both, and 107 after S24 (S27 pack, item 20). The code counts of `test_s26_client_display.py` are 210, 420 and 470 here and 209, 418 and 468 in S27, so the merged counts are 211, 422 and 472. `tests/test_s22_docs.py` also needs the count. This is a backlog item.
    - The manifest of this pack is valid only for the base `4daf748f`. A merge or a rebase may need a new approval.
    - S24 (semantic shift) and S29 follow. They build on the merged base. They need the sums above.
    - The full run is not green. If the green record also ends red, the cause is likely the lost connections. The coordinator reports it plainly.
    - V1 and V2 (item 19) stay open.
    - The live engagement result rests on an upper bound of the post age (`metrics_retrieved_at` minus `published_at`). The label says "young-age engagement". Actual X metric access and capture-age feasibility are out of scope (S31 readiness evidence). No live readiness is established.
    - The prep report ran all checks on Python 3.13.9. The S27 pack ran on Python 3.14.9. Counts are not comparable between the two packs.
21. NOT verified (I only read records and Git objects):
    - I ran no test, no mutation and no guard. All counts of tests, mutations and guard findings come from the prep report, the closure note, the review summaries and the check record.
    - I did not verify each changed line of the 26 test files. I verified the file list, the line totals (1,009 added, 154 removed) and the manifest hash. I read the diffs of `tests/test_s19_live_volume.py` and `tests/test_s22_docs.py` in Git.
    - I did not verify that L1 is the only weaker check.
    - I did not verify that the full run has no S23 defect hidden in the 5 files with lost connections. The rerun of these 5 files alone passed.
    - I did not verify that the 3 failures also fail at the guard base. The first lost connection is at the same test as in the S22 and S27 runs.
    - No full run after the last test addition other than the sign-off run. No second full run.
    - I did not verify that the final product code passes all 158 contract rows. The review and the gates give this evidence, not this pack.
    - Human checks are not done: no check of the Korean and English texts on the screen by a person, no real browser run, no run of the AC16 checklist. The screen is tested with the client module tests only.
    - No live provider request. No green record yet.
    - I did not open `.env`, any secret file or the holdout folder. I read the decision ids of the trust store, and no other content.
22. What you can do now: nothing is required. The entry is installed. A passing or known-issue green record closes S23 without a second question. To revoke, add the decision id `S23-signoff-2026-12-27` to `revoked` in `.git/h1-trust/context.json`. The guard then fails again with the 8 protected paths and 82 diagnostics.
23. Recommendation: APPROVE S23 for close with the known issues V1 and V2, the dropped fact D1 (a narrower pin of `docs/development.md`) and the widened assertion L1 (carried by a new tested check). Make no change to the trust store while a record runs.

## What you see now (S23)

- Open a monitoring topic on the M1 screen. When `[monitoring.engagement]` is configured, the topic offers an engagement form. A submitted pair opens the detail view with both samples (baseline and detection), the label ("matched age" or "young age") and the limitations.
- When a capture is withdrawn, the detail view shows the withheld comparison and the reason `source_support_unavailable`.
- The history chart can show the series `matched_age_likes` with the value, the unit (likes), the sample size and the age. A young-age point says so.
- The inbox shows "X engagement alert" with a link to the detail view.
- Without the configuration table, the method reads `unconfigured` and the form is not offered.

## What you may want to check by eye (not a gate)

- Open one topic with a significant engagement change and one with no change. Switch English and Korean.
- Check that "young-age" is read as an upper bound of the age and not as an exact age.
- Check that the text of the uncertainty ("a sample comparison does not establish population growth") reads clearly for a marketer.
- Check that a detail view shows no post text, profile handle or provider handle.

## Summary for the status message (paste)

- S23 sign-off pack: `.scratch/pilot-roadmap/reviews/S23-signoff-pack.md`. Owner pre-approval of 2026-12-24 used. Trust entry `S23-signoff-2026-12-27` installed on 2026-12-27 (approval commit `561f97b5`, manifest `25b7ecf4…b504`, base `4daf748f`). The trust store has 24 entries, including S27. The green record is running.
- Sign-off head `7094243b`, code head `7afe7c44`; 34 paths (8 protected, 26 test files), 82 guard findings (8 P, 49 T, 25 A); S23 only.
- Holdout gates: 0 product code defects (gate 3: Python 682 of 682, Node 118 of 118). Round 1: C1 MAJOR on real input, C2 to C4 MINOR, all corrected. Focused check: V1 and V2 (MINOR), known issues (D12). 1 widened assertion (L1) carried by a new test with mutation proof; 1 dropped fact (D1).
- Tests at the sign-off head on Python 3.13.9: Node 993 of 993; pytest 9,223 passed, 3 failed, 88 errors (all in 5 files that S23 does not change; lost database connections on port 6543; the 5 files alone: 142 passed).
- Green record: see the status message.
