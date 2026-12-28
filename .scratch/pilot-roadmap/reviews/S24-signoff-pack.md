# S24 sign-off pack (2026-12-28)

1. Result: S24 is ready to close with known issues.
   - One review round. 5 findings: C1 to C5, all MINOR. All 5 are fixed. The focused check of the fixes found 2 new MINOR findings (V1, V2). Both are documentation findings. They are known issues. No BLOCKER or MAJOR finding is open.
   - The holdout gates found no product code defect. They found 79 defects in holdout tests (Python) and 73 (Node), and 1 gap in the contract (item 5).
   - The full pytest run at the sign-off head is not green: 8 failed, 285 errors (item 8). 284 of the 288 problem tests pass on a rerun alone. The other 4 are the known `depth10000` tests. They also fail at the base on Python 3.13.9.
   - One base check became weaker (item 12). A new test now carries it. Earlier S24 reports said "no assertion becomes weaker". That is not correct for this one line.
   - Three strict "no difference from the S22 base" pins are dropped (item 13). The text that one of them pins contains a false sentence (known issue V1, item 19).
   - The trust entry is installed (item 17). The green record is about to run. Its result is pending.
2. Owner decision of 2026-12-24: you pre-approved every sign-off. The coordinator uses this pre-approval. This pack tells you what is approved. You can still revoke the decision id (item 22).
3. What S24 delivers. S24 is "provisional semantic shift with a baseline". A marketer can now see when the attitude of X posts to a topic changes between two windows. A "window" is a bounded time interval of collected posts. The earlier window is the "baseline". The later window is the "detection window". A model codes each post as `negative`, `positive`, `neutral`, `ambiguous` or `unresolved`, and it gives an exact quote as evidence. A separate checker (the "validator", plain code, no model) refuses output with a wrong quote or a missing post. The method then computes the "negative share" (the percent of `negative` posts among the resolved posts: negative, positive and neutral) of each window. It reports a possible shift when the difference passes a configured limit in percentage points. The result is a provisional model reading. It is not verified public opinion. It states no market coverage.
   - New package `src/smi_monitoring/semantic/shift/` (the method owner `SemanticShift`) with three new tables: `monitoring_semantic_shift_assessments`, `monitoring_semantic_shift_requests`, `monitoring_semantic_shift_alerts`. No installed table changes. The table count goes from 104 to 107.
   - New optional configuration (a definition with four whole numbers, for example the minimum number of resolved posts and the minimum change in points). Without it, the method reads as not configured (`semantic_shift_definition_unconfigured`).
   - New command MC8 `POST /api/v1/monitoring/assessments/semantic_shift`. The reads MR1, MR2, MR7, MR8 and MR10 gain the method. The history series `coded_negative_share` becomes available. The monitoring route count goes from 23 to 24 and the M1 route list from 16 to 17. The list of reason codes (`M1_REASONS`) goes from 54 to 55.
   - One command starts one paid model call in the name of the operator. Nothing starts a call by itself (AC2). With no baseline the result is a "snapshot" (codes and counts, no change), and the form says that it costs one call. The runtime has no semantic component, and a test proves that the runtime makes no semantic call (S24-Q10).
   - The alert investigation (M2) accepts a third alert kind, `semantic_shift`. The inbox shows "Semantic shift X alert" with a link to the detail view.
   - The screen has a shift form, a list and a detail view (English and Korean), and a shift panel in the topic view.
   - New ADR `docs/adr/0029-jointly-coded-semantic-shift.md` (one blind model call codes both windows). ADR 0021 gets an append-only amendment (items 13 and 19).
   - The volume, controversy and engagement methods, their history and their inbox entries do not change (AC17). The contract has a recording step that proves it.
   - The composed simulated pilot has no model route (decision S24-D1). There, MC8 gives 503 `model_route_unavailable`, as the controversy method does today.
   - No live provider call, no credential, no price and no readiness claim.
4. The head and the range. I checked all hashes with `git rev-parse`.
   - Guard base (the signed-off I1 integration head): `b552ca933045fb33e94901b95754d109acc3104d`. Sign-off head (the approval parent): `c9907d36323108068d39dfd58f07e2c929d9ffd3`, on `integration/pilot-roadmap-b`. Code head of the review: `18f63e19`. Branch head: `ff9ed87002dd67fd497e1f716b35a22c90849497` (the sign-off head plus the report commit; scratch files only).
   - Between the code head and the sign-off head, only one non-scratch file changes: `tests/client/investigation-form-shift.test.mjs` (the new lost-check test, item 12). Between the sign-off head and the branch head, no non-scratch file changes. I checked this with `git diff --name-only`. `git diff --quiet 18f63e19 c9907d36 -- src tools docs` is true.
   - Range base to sign-off head: 43 commits (40 of them change files outside `.scratch`). Without `.scratch`: 100 files change (12,770 lines added, 416 removed). Of them: 33 under `src/` (8 new, 25 changed; 2,105 added, 124 removed), 43 under `tests/` (18 new, 25 changed; 10,331 added, 232 removed), 17 under `docs/` (1 new, 16 changed; 310 added, 50 removed), 6 under `implementation-roadmap/` (11 added, 9 removed) and `GLOSSARY.md` (13 added, 1 removed). No file under `tools/` changes. The 8 new `src` files are the shift package (6 modules, `AGENTS.md` and the `CLAUDE.md` link). The new document is ADR 0029.
   - Existing test files changed: 25 (1,934 lines added, 232 removed; 1,759 added and 165 removed are in `tests/client/monitoring-values.mjs`). No test file is deleted or renamed. I checked these totals against `git diff --numstat`.
   - Integration: the branch `integration/pilot-roadmap-b` is not pushed. The coordinator merged the branch head `ff9ed870` into `coord/pilot-roadmap` (merge commit `ddc2ba18`). The product files of `coord/pilot-roadmap` equal the sign-off head (`git diff --stat c9907d36 coord/pilot-roadmap -- . ':!.scratch'` is empty). See item 18 for the two opposite merge instructions of the ticket.
5. Review and gate:
   - Plan: 18 acceptance criteria (AC1 to AC18), 155 contract rows (E1 to E155) and existing-test entries T1 to T23 (T1 to T17 in the contract; T18 to T22 added by decisions S24-D4 to D6; T23 added by S24-D8 in round 1). The plan gate had 16 questions (S24-Q0 to Q15, in 2 card sets; all decided by the Answerer with the recommended option; Q0 by the coordinator). The gap exam found 37 gaps (G1 to G37). 13 gap decisions in 2 card sets were made (G2, G3, G7, G13, G16, G20, G21, G23, G26, G27, G28, G30, G31).
   - Holdout gates: 0 product code defects. Gate 1 (2026-12-28): Python 800 tests with 80 failed, Node 159 tests with 73 failed. Four classifiers found 79 Python holdout-test defects (24 + 29 + 26), 73 Node holdout-test defects and 1 contract gap (PB-4: three owner codes with no catalog text; decision S24-D7). Main causes: the holdout assumed the window input names of the volume method; count pins assumed an older base; the limitation maps lacked the S23 codes. Gate 2 (holdout fixes only): Python 800 passed and 1 skipped (E86 needs the record files), Node 159 of 159. Gate 3 at the corrected head `1b2ef862`: Node 159 of 159; Python 751 passed, 1 skipped, 52 failed or errored with lost database connections (port 6543); the four affected files (150 tests) passed on a rerun alone.
   - Round 1 (Codex Sol lead; generation 1283e6ff): 5 candidates, all MINOR. No BLOCKER, no MAJOR. 10 of 10 Claude votes said REAL. Validator: 4 REAL and 1 NOT REAL (C2). The tally says ACCEPT for all 5. C2 passed by 2 REAL against 1 NOT REAL, as a clarification (decision S24-D8). Writer 2 corrected all 5, each with a failing test first (commits `d5a7b3a2` to `18f63e19`).
     - C1: a damaged list of judgments kept the outcome `not_assessable` in place of `withheld`.
     - C2: unreadable stored method metadata was filtered out of the history. It now gives `assessment_not_usable`. An intact other version or definition keeps `not_assessed`.
     - C3: a null `recorded_at` gave a 503 on the shift assessment list (MR7). It now lists the row.
     - C4: stale history guidance (text said that the shift series has no method). Every instance is fixed.
     - C5: stale ADR 0021 text. Option B of the Validator: an append-only amendment and the entry T23.
   - Plan gate of the lead: 10 gap rows (PG1 to PG10) and 3 intent questions (PG2 a lone surrogate in `request_id`, PG4 route precedence of MC8, PG5 marker or null per damaged leaf). All are non-blocking and stay as backlog.
   - Focused Validator check of the correction (`reviews/S24-r1check/validator-vote.md`, generation 0dec8736): BLOCKER 0, MAJOR 0, MINOR 2 (V1, V2). Both are documentation findings. Decision S24-D9: known issues. There is no round 2.
6. Closure note: `reviews/S24-closure-note.md` is written. Its lines "the sign-off prep ticket is pending" and "Green record: pending" are old. This pack and the prep report replace them.
7. Tests and checks. Results are for the sign-off head, Python 3.13.9, Node v25.2.1. They come from the prep report (`implementor/S24-signoff-prep-report.md`). I did not rerun them.
   - Node, all client test files (`node --test tests/client/*.test.mjs`): 1,047 passed, 0 failed, 0 cancelled, 0 skipped (2,835 s, run at the same time as the full pytest run).
   - ruff (`src tests tools`) passed. mypy on the 16 changed `src` and `tools` files (the types stage) passed. mypy on the changed test files shows 1 error outside that stage: `tests/test_s24_execution.py:521` (conditional function variants). It is there since commit `b3b6ca4c`. The prep step did not change it.
   - Import contracts: 11 kept, 0 broken. `tools/check_docs.py` passed. Client catalog check passed (4,668 keys, 1,731 references).
   - Earlier Implementor run at head `abee71cc`: 5 failed and 10,651 passed (4 base failures on Python 3.13.9 and one route-count pin, fixed in `b34af4d7`); Node 1,046 of 1,046. The Validator ran 117 + 203 + 117 + 44 Python tests and 28 client tests of S24 at head `1b2ef862`; all passed.
   - Holdout gate 3: Node 159 of 159; Python 751 passed, 1 skipped, 52 failed or errored with lost connections; the 4 affected files passed alone (150 tests).
   - Check record at the sign-off head (label `S24-signoff`, `harness/check-records/c9907d363231-1798420598182296000-3e48621077654352ba1b2bba1104c7c9.json`): exit 1 at the guard, as expected before approval. `valid` true, `source_unchanged` true. 90 diagnostics: 53 TEST_CHANGE, 29 ASSERTION_CHANGE, 8 PROTECTED_CHANGE. The Python and Node stages are not run (the guard stops first), so the record has no test counts. These are the same 90 lines as in the record of the round `S24-r1corr` (the prep report did a line-by-line diff). I counted the three rule names in the record log: 53, 29 and 8. I read `valid`, `source_unchanged` and `exit_code` from the record file.
   - Green record: about to run. The result is pending. The coordinator reports it in the status message.
8. The full run and the known failures:
   - One full serial pytest run at the sign-off head (10:17 to 13:05 KST, 10,105 s, through the database wrapper): 10,378 passed, 8 failed, 285 errors. It is not green.
   - 288 different tests failed or had an error (293 result lines: 4 tests have a failure and a teardown error, and 1 test has two error lines). They are in 20 files that S24 does not change (`git diff --name-only b552ca93 c9907d36` is empty for them, per the prep report).
   - 285 errors and 3 failures (`test_conversation_journeys.py::test_e65`, `test_conversation_reads.py::test_e108`, `test_discovery_rows.py::test_e12_e19`) have one message: `psycopg.OperationalError` "server closed the connection unexpectedly", from the database port 6543. All passed on the rerun alone. `test_e12_e19` is the same test that lost the connection in the S22, S23 and S27 runs.
   - `test_decisions_regeneration.py::test_b3_r15` gave 503 instead of 200. The ticket names it: it is flaky under load, and it also fails at the base. It passed on the rerun.
   - 4 tests fail with `AttributeError: 'str' object has no attribute 'get'` at `src/smi_tasks/plans/__init__.py:230`: `test_source_selection_gatefix2.py::test_gf7` (`depth10000-policy_digest`, `-ranked`, `-omitted`) and `test_source_selection_tasks.py::test_r33` (`depth10000`). They fail again on the rerun. They fail the same way at the base `b552ca93` on Python 3.13.9 (`implementor/S24-r1-report.md`, "Full suite and Node stage"). S24 changes no file under `src/smi_tasks` or `src/smi_ingestion`.
   - Rerun of the 20 files alone (13:06 to 13:35 KST, 1,739 s): 4 failed, 630 passed. The 4 failures are the `depth10000` tests. No test failed only in the rerun. So 284 of the 288 problem tests passed, and the other 4 are base failures.
   - The probable cause of the lost connections is a high number of new connections in a short time (the Docker forwarder on port 6543). This is not proved. The Node run took place at the same time.
   - I did not run a second full run.
9. Sign-off reasons: 8 protected paths (7 `AGENTS.md` and 1 `CLAUDE.md` symlink); edits of existing tests in 25 files; one weakened check (item 12); three dropped facts (item 13); 3 new tables; a new public command (MC8) and changed public reads (MR1, MR2, MR7, MR8, MR10); a new ADR; 90 guard diagnostics; more than 2,000 changed lines; a false sentence in approved text (V1, item 19).
10. The 8 protected paths. Each is a path that the guard protects. Each was changed on purpose by the contract (AC16 lists the guidance files):
    - `src/smi_monitoring/AGENTS.md`: names the new `shift/` owner; the `history/` sentence says that the review application registers the series `coded_negative_share` with `SemanticShift.points` when a definition is configured.
    - `src/smi_monitoring/context/AGENTS.md`: the context owner accepts the third alert kind `semantic_shift`; `migrate()` replaces the CHECK of `monitoring_alert_investigations.alert_kind` only when it does not hold `semantic_shift`.
    - `src/smi_monitoring/history/AGENTS.md`: the registered series `coded_negative_share`, its unit `percent` and its reader `SemanticShift.points`. `POINT_REASONS` does not change. The old sentence "`coded_negative_share` has no method" is removed.
    - `src/smi_monitoring/semantic/AGENTS.md`: one paragraph names the sibling owner `shift/`, the controversy sets it reuses and the two version literals in `codes.py` (decision S24-D6 Q1).
    - `src/smi_monitoring/semantic/shift/AGENTS.md`: new file (36 lines). It explains the shift owner: modules, interface, invariants. Native post identity is the exact string (decision S24-G20).
    - `src/smi_monitoring/semantic/shift/CLAUDE.md`: new relative symlink to `AGENTS.md` (mode `120000`). I checked the mode in Git.
    - `src/smi_review/AGENTS.md`: the shift method in M1 and M2 (`METHODS` entry, MR1, MR2, MR7, MR8, MC8, the inbox rule). Line 73 still lists three alert owners and omits `SemanticShift` (known issue V2, item 19).
    - `src/smi_review/static/client/AGENTS.md`: the reducer interface of `monitoring-form.mjs` with the new command `assessSemanticShift`.
11. Existing-test edits. Classes: R route call, X text source, S expected status or code, C count or set, O other. Decisions: S24-Q0 (T1 to T13), S24-D2 (T14 to T17), S24-D3 (count and pin lines read from the real base), S24-D4 (T18, T19), S24-D5 (T20), S24-D6 (T21, T22) and S24-D8 (T23). Each decision says: the Implementor lists every edit; no assertion becomes weaker; the product owner approves at sign-off. The coordinator accepted them under your delegation. The line numbers are from the prep report (`implementor/S24-signoff-prep-report.md`). `implementor/S24-signoff-prep-evidence/existing-test-diff.txt` has the exact changed lines (`git diff -U0`, 2,383 lines). I checked the file list and the line totals, not each line.
    - No edit changes a route call (class R: none). T6 needed no edit (`test_e65` passes with the base `TABLES`, because its fixture does not install the shift tables).

    | Entry | File | Lines (head) | Class | What changed | Why | Weaker? |
    |---|---|---|---|---|---|---|
    | T1 | `tests/test_s20_monitoring_routes.py` | 81-82 | C | The M1 route list gets `('POST', '/monitoring/assessments/semantic_shift')` at the end (17 pairs) | New route MC8 | No |
    | T2 | `tests/test_s20_monitoring_routes.py`, `test_s20_docs.py`, `test_s21_docs.py`, `test_s21_history_read.py`, `test_s20_client_display.py` | 101; 131; 101; 117; 120 | C | The M1 reason count goes from 54 to 55 | One new reason code | No |
    | T3 | `tests/test_s21_history_routes.py`, `tests/test_s20_monitoring_limits.py` | 19; 203 | C | The count of `/monitoring` routes and patterns goes from 23 to 24 | New route | No |
    | T4 | `tests/test_s20_client_display.py` | 25, 35-36, 60, 65-67, 79-87, 90-91, 96-98 | C | `OWNER_SETS` and `STATEMENT_CODES` get the shift codes (8 new sets). The exact equality with the client maps stays | New client map values | No |
    | T5 | `tests/test_s20_docs.py` | 41, 76-77 | C | `COMMANDS` gets MC8. The M1 screen list gets the two semantic-shift-assessment addresses (9 to 11) | New command and screens | No |
    | T7 | `tests/s20_support.py` | 137, 143-144 | O | `self.semantic_shift = None` in `M1.__init__`, and `semantic_shift=self.semantic_shift` in the `MonitoringReads` call | New keyword of `MonitoringReads` | No |
    | T8 | `tests/test_s21_client_display.py` | 14, 31, 36 | C | The expected version set gets the shift product version; its size goes from 3 to 4. The exact equality stays | New method version | No |
    | T9, T14, S24-D3 | `tests/test_graph_pages.py`, `test_conversation_docs.py`, `test_s20_docs.py`, `test_s21_docs.py`, `test_s22_docs.py` | 1268, 1836; 41; 141; 96; 103 | C | The installed table count goes from 104 to 107 | 3 new tables | No |
    | T10 | `tests/test_s22_docs.py` | 34 | C | `ADDRESSES` gets `GET /monitoring/semantic-shift-alerts/{id}` (5 to 6 M2 addresses). The exact list comparison stays | New alert address | No |
    | T11 | `tests/client/monitoring-values.mjs` | whole file (1,759 added, 165 removed) | O | The recorded envelopes go from 39 to 47. No envelope is removed. 33 are equal. 6 (`topicsEmptyHistory`, `topicNew`, `topicActive`, `topics`, `topic`, `topicsEngagement`) only get `data.methods.semantic_shift`. 8 are new (`topicsShift`, `topicShift`, `assessedSemanticShift`, `assessedShiftSnapshot`, `historySemanticShift`, `semanticShift`, `semanticShiftSnapshot`, `semanticShiftLost`) | New recordings. The Implementor compared the parsed envelopes of both revisions, not the text | No |
    | T11 | `tests/test_s20_client_values.py` | 18, 21, 36-40, 123-132, 141 | O | New recordings: MR1, MR2, MC8 (pair and snapshot), MR7 and MR8 with a configured shift owner | New reads | No |
    | T12 | `tests/client/monitoring-form-check.mjs` | 27-30, 44, 47, 64, 77, 141-142, 289-292, 460, 514 | O, C | The model checker of the monitoring form gets the command `assessSemanticShift`. Each changed line keeps its base content | New reducer command | No |
    | T12 | `tests/client/monitoring-form.test.mjs` | 51-60, 64-65 | X, C | The source text of mutation E-M5 follows the new product line (it still removes `assessEngagement`). Five new mutations S-M1 to S-M5 and their names in the expected list | New reducer command | No. No base mutation is removed |
    | T13 | `tests/client/investigation-form-check.mjs` | 31-33, 48-53, 241, 340-344, 347, 349-350, 696, 699-700 | O | The M2 checker gets the alert `A3`, the profile `semantic_shift` and the mutation S-M6. The default profile keeps its four targets. Line 241 widens the ID grammar (rule R12) for each profile | New alert kind in M2 | Yes: widened (item 12) |
    | T13 | `tests/client/investigation-form.test.mjs` | 357-370 | O | One new test of the target key grammar. No base line changes. The guard does not report this file, so the manifest does not cover it | New alert kind in M2 | No |
    | T15, S24-D3 | `tests/test_s20_docs.py` | 130 | C | The M1 route count goes from 16 to 17 (`serves the 17 routes below`) | New route | No |
    | T16 | `tests/test_s20_monitoring_limits.py` | 190 | S | The refusal status counts `[6, 19, 19, 9]` become `[6, 19, 19, 10]` (one more 503 for the new route) | New route | No |
    | T17 | `tests/test_s19_regression_docs.py` | 28 | X | `MONITORING_HEADINGS` gets `## Provisional semantic shift with a baseline` after `## Matched-age native engagement`. The exact list comparison stays | New document section | No |
    | T18, S24-D4 | `tests/test_s20_monitoring_reads.py` | 50-51 | X | The exact MR1 `methods` object gets `semantic_shift` = `{'version': 'coded-negative-share-shift-live-page-v1', 'definition': None, 'model_ready': False}`. The `==` and every other key stay | New key in MR1 | No |
    | T19, S24-D4 | `tests/test_s23_m1_routes.py` | 202 | C | The exact list of MR1 methods becomes `['volume', 'controversy', 'engagement', 'semantic_shift']` | New method | No |
    | T20, S24-D5 | `tests/client/monitoring.test.mjs` | 62 | C | The exact topic panel list gets `semantic-shift` after `controversy`. The operator-note count does not change | New panel | No |
    | T21, S24-D6 Q1 | `tests/test_s22_docs.py` | 241-246, 279, 285-288 | O | `src/smi_monitoring/semantic/AGENTS.md` leaves the strict `git diff` pin. The test removes exactly the S24 paragraph (it must occur once) and compares the rest with the S22 base | S24 adds one paragraph | Yes: narrowed (D1, item 13) |
    | T22, S24-D6 Q2 | `tests/test_s22_docs.py` | 234-240, 292 | O | The comparison of `docs/development.md` permits one more insertion (the optional `semantic_shift` table; it must occur once) | S24 adds one sentence to `docs/development.md` | Yes: narrowed (D2, item 13) |
    | T23, S24-D8 | `tests/test_s22_docs.py` | 247-251, 279, 281-284 | O | `docs/adr/0021-pinned-local-alert-context.md` leaves the strict `git diff` pin. The test removes exactly the S24 amendment (it must occur once) and compares the rest with the S22 base | S24 adds an amendment to ADR 0021 | Yes: narrowed (D3, item 13) |
    | S24-D3 | `tests/test_decisions_commands.py` | 414-415 | C | `S20_ROUTES` gets MC8 | New route | No |
    | S24-D3 | `tests/test_s19_regression_docs.py` | 85-86 | C | The `method_version` count goes from 3 to 4. The owner tuple gets `shift` | New owner | No |
    | S24-D3 | `tests/test_s23_engagement_docs.py` | 122-124, 128, 164, 192-193, 204 | C, X | The M1 reason count, the M1 route count, the installed table count and the ERD table count | Sums of S23 and S24 | No |
    | S24-D3 | `tests/test_s27_docs.py` | 102 | X | The installed table count in the data model text | 3 new tables | No |

    - S24-D1, S24-D7 and S24-D9 change no line of an existing test. S24-D2 permits T14 to T17 (they are in the rows above).
    - The guard sees 24 of the 25 files as 24 paths, together with the 8 protected paths of item 10 (32 paths, item 16).
    - Classes of change that matter to a product owner: counts and sets grow by exactly the S24 addition; four older checks are less strict (items 12 and 13).
12. Lost check and the new test that carries it. The contract and the earlier reports say that no assertion becomes weaker. The prep report found one base assertion that became weaker (entry T13).

    | ID | Old check | What is weaker now | New test | Mutation that makes it fail |
    |---|---|---|---|---|
    | L1 | Base `tests/client/investigation-form-check.mjs:236` (rule R12 of the M2 model checker): `const ID_TEXT = /^(?:(?:window:\|alert:(?:volume\|controversy):)?…`. At the base, rule R12 refused each state that holds a key or a string `alert:semantic_shift:…` | T13 changes the grammar (head line 241) to `alert:(?:volume\|controversy\|semantic_shift):` in each profile. The default profile has no semantic shift alert, but it no longer refuses such a key | `tests/client/investigation-form-shift.test.mjs`, test "S24 AC14, T13: no state of the default profile holds a semantic shift key" (commit `c9907d36`) | One mutation (below) |

    - What the new test proves: it runs the full default profile (depth 8). It compares each state that the reducer returns with the exact base grammar, taken as a literal of the base. A control shows that the same scan finds the key of `a3` in the profile `semantic_shift`.
    - Mutation proof (`implementor/S24-signoff-prep-evidence/mutation-proof.log`): the mutation makes `closeOpen` of `src/smi_review/static/client/investigation-form.mjs` keep a semantic shift key when a controversy alert closes. The base checker finds it in the default profile (`R12`: 1 violation). The head checker finds nothing (`{}`). The new test fails. After the revert (`git checkout`; `git diff --quiet 18f63e19 -- src` was true), the test file passes (3 of 3). The new test found no product defect.
    - I did not rerun the mutation. I did not check that L1 is the only weaker check in a JavaScript checker. I trust the prep report: it says it read each changed line of the 25 files, and that no base assertion is removed or made empty. Every count and set edit changes the expected value by exactly the S24 addition and keeps the exact comparison (`==`).
    - The test file `tests/client/investigation-form-shift.test.mjs` is a new S24 file (it does not exist at the base; it already held the tests of the profile `semantic_shift` and of the mutation S-M6). The prep step added one test to it and changed no existing test.
13. Dropped facts. The three facts below are not true after S24, so no new test can hold them. Each is a strict "no difference from the S22 base" pin in `tests/test_s22_docs.py` (S22 AC16). You see the exact old words here. In each case the rest of the file is still compared with the S22 base, and the S24 text must occur exactly once.
    - D1 (T21, S24-D6 Q1), file `src/smi_monitoring/semantic/AGENTS.md`. The exact old words are: `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` (the part for `src/smi_monitoring/semantic/AGENTS.md`). The file now has the S24 paragraph.
    - D2 (T22, S24-D6 Q2), file `docs/development.md`. The exact old words are: `for inserted, base_text in (*S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES):` with `assert development == git('show', f'{BASE}:docs/development.md')` (the fact "only the S23 and S27 texts differ"). The document now has the `semantic_shift` table sentence too.
    - D3 (T23, S24-D8), file `docs/adr/0021-pinned-local-alert-context.md`. The exact old words are the same `pinned` assertion as in D1 (the part for `docs/adr/0021-pinned-local-alert-context.md`): `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''`. The ADR now has the S24 amendment.
    - The constant that T23 pins (`S24_ADR_0021_AMENDMENT`, in `tests/test_s22_docs.py` and in `tests/test_s24_docs.py`) contains a false ordinal: "S24 adds the third retained alert method". The engagement method (S23) also keeps alerts, so shift is the fourth retained alert method. It is the third method that an alert investigation accepts. This is known issue V1 (item 19). If you approve, you also approve this sentence and the test that pins it.
    - The other three files of the old `pinned` tuple stay in the strict pin: ADR 0022, `src/smi_monitoring/recent/AGENTS.md` and `src/smi_monitoring/alerts/AGENTS.md`.
    - Recommendation: accept. Each pin is narrower, and it is not a lost fact that the user sees.
14. Expected results that changed (all on purpose; old value to new value):
    - 16 M1 route pairs become 17, ending with `('POST', '/monitoring/assessments/semantic_shift')` (T1, S24-D3). 23 `/monitoring` routes and patterns become 24 (T3). The text `serves the 16 routes below` becomes `serves the 17 routes below` (T15).
    - 54 M1 reasons become 55 (T2).
    - M1 commands MC1 to MC7 become MC1 to MC8, and 9 M1 screen addresses become 11 (T5). 5 M2 addresses become 6 (T10).
    - 3 history method versions become 4 (T8). `method_version` count 3 becomes 4 and the owner tuple `('alerts', 'semantic', 'engagement')` becomes `('alerts', 'semantic', 'engagement', 'shift')` (S24-D3).
    - The owner and statement sets of the client get the shift codes, 8 more sets (T4).
    - 104 installed tables become 107 (T9, T14, S24-D3). The ERD heading `### Recent X evidence, alerts and context — 17 tables` becomes `— 20 tables`.
    - Refusal status counts `[6, 19, 19, 9]` become `[6, 19, 19, 10]` (T16).
    - MR1 `methods` gets `semantic_shift` with `{'version': 'coded-negative-share-shift-live-page-v1', 'definition': None, 'model_ready': False}` (T18). The exact list of MR1 methods becomes `['volume', 'controversy', 'engagement', 'semantic_shift']` (T19).
    - The topic panel list `…, 'controversy', 'windows', …` becomes `…, 'controversy', 'semantic-shift', 'windows', …` (T20).
    - The expected mutation list of the monitoring form ends with `E-M5`; it now continues with `S-M1` to `S-M5`. E-M5 is on `'assessSemanticShift', 'assessVolume', …]) {` in place of `for (const kind of ['collect', 'assessVolume', …])` (T12).
    - The M2 ID grammar `alert:(?:volume|controversy):` becomes `alert:(?:volume|controversy|semantic_shift):` (T13).
    - `MONITORING_HEADINGS` gets `## Provisional semantic shift with a baseline` (T17).
    - The recorded envelopes: 39 become 47, and 6 of the old ones gain `methods.semantic_shift` (T11).
15. Decisions of the coordinator and the Answerer under your delegation (you approved none one by one). Full list: `reviews/S24-constraints.md`.
    - S24-Q0 to Q15 (Answerer, all the recommended option, Q0 by the coordinator), among them: Q1 (five codes: `negative`, `positive`, `neutral`, `ambiguous`, `unresolved`), Q2 (the share uses resolved posts only, with a configured maximum of unresolved posts), Q3 (a shift in either direction that reaches the configured minimum in percentage points gives an alert), Q4 (one model call codes the posts of both windows without telling the model which window a post belongs to), Q5 (the model gives offsets and the exact quote; the validator refuses a mismatch; the quote is not stored), Q6 (a difference of the language mix above a configured maximum makes the pair not assessable), Q9 (no baseline gives a snapshot and costs one call), Q10 (the runtime has no semantic component), Q15 (one new ADR; the evaluation case design is a section of `docs/evaluation.md`; the evaluation runs later, in S32 and S35).
    - S24-G2, G3, G7, G13, G16, G20, G21, G23, G26, G27, G28, G30 and G31 (Answerer; contract gaps).
    - S24-D1 (the composed pilot gives no model route), D2 (entries T14 to T17), D3 (count and pin lines read from the real base: 107 tables, 17 M1 routes, 55 reasons), D4 (T18, T19), D5 (T20 and two one-line map additions in `investigation.mjs` and `monitoring-history-view.mjs`), D6 (T21, T22), D7 (three owner codes that no wire answer carries need no catalog text), D8 (C2 clarification, C5 ADR 0021 amendment as T23, and the class rule for stale text), D9 (V1 and V2 are known issues; no more rounds).
    - W02 (the X metric measurement time) does not apply to S24: no rule of this method reads a metric or a measurement time.
16. Approval request and ownership table:
    - Branch `approval/S24-signoff-2026-12-28` (local, not pushed). Approval commit `0b4bbb8bac40791f45540db193c343e1f51c4475`. Its parent is the sign-off head `c9907d36…` (I checked this with `git rev-parse`). It adds only `tools/check_approvals.json` (349 lines). The Implementor made it with Git plumbing and a temporary index (`make_approval.sh`).
    - Manifest SHA-256 `8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af`. I computed it from `git show 0b4bbb8b:tools/check_approvals.json`, and it matches. Schema 1, one entry `S24`, base `b552ca93…`, 32 exact paths (8 protected, 24 test files), no wildcard. The two new shift files have `before_sha256` and `before_mode` null. Hashes and modes come from the Git objects.
    - Guard findings, 90 in all: 8 PROTECTED_CHANGE, 53 TEST_CHANGE, 29 ASSERTION_CHANGE. All belong to S24.

    | Path | Guard count | Entry |
    |---|---|---|
    | 8 protected paths (item 10) | PROTECTED_CHANGE 1 each | AC16 guidance files |
    | `tests/client/investigation-form-check.mjs` | T 7 | T13 (L1) |
    | `tests/client/monitoring-form-check.mjs` | T 7 | T12 |
    | `tests/client/monitoring-form.test.mjs` | A 1, T 2 | T12 |
    | `tests/client/monitoring-values.mjs` | T 1 | T11 |
    | `tests/client/monitoring.test.mjs` | A 1, T 1 | T20 |
    | `tests/s20_support.py` | T 3 | T7 |
    | `tests/test_conversation_docs.py` | A 1, T 1 | T9, T14 |
    | `tests/test_decisions_commands.py` | T 1 | S24-D3 |
    | `tests/test_graph_pages.py` | A 2, T 2 | T9, T14 |
    | `tests/test_s19_regression_docs.py` | A 1, T 2 | T17, S24-D3 |
    | `tests/test_s20_client_display.py` | A 1, T 3 | T2, T4 |
    | `tests/test_s20_client_values.py` | T 2 | T11 |
    | `tests/test_s20_docs.py` | A 4, T 3 | T2, T5, T9, T14, T15 |
    | `tests/test_s20_monitoring_limits.py` | A 2, T 2 | T3, T16 |
    | `tests/test_s20_monitoring_reads.py` | A 1, T 1 | T18 |
    | `tests/test_s20_monitoring_routes.py` | A 2, T 2 | T1, T2 |
    | `tests/test_s21_client_display.py` | A 1, T 1 | T8 |
    | `tests/test_s21_docs.py` | A 2, T 2 | T2, T9, T14 |
    | `tests/test_s21_history_read.py` | A 1, T 1 | T2 |
    | `tests/test_s21_history_routes.py` | A 1, T 1 | T3 |
    | `tests/test_s22_docs.py` | A 1, T 3 | T9, T10, T21, T22, T23 (D1, D2, D3) |
    | `tests/test_s23_engagement_docs.py` | A 5, T 3 | S24-D3 |
    | `tests/test_s23_m1_routes.py` | A 1, T 1 | T19 |
    | `tests/test_s27_docs.py` | A 1, T 1 | S24-D3 |

    - Totals: 32 paths, 90 diagnostics (8 + 53 + 29). The per-file counts add up to these totals (I added them).
    - Synthetic guard check (temporary clone with its own Git directory; the script refuses to run in the real Git directory; the real trust store was not used): no approval gives exit 1 (90 diagnostics); with the approval, exit 0 (0 diagnostics); with the decision id revoked, exit 1 (the same 90; the protected paths are exactly the 8 of the manifest). Log: `implementor/S24-signoff-prep-evidence/synthetic-verification.log`. I did not rerun it. The first run of this step used a wrong manifest hash (a shell quoting error: the hash of empty input). The guard refused it with `APPROVAL_INVALID` and exit 1. The approval commit did not change between the two runs.
    - Per-path guard counts are from the prep report. I did not recount them from the check record. I counted only the three rule names in the record log (53, 29, 8) and read the record header.
17. Trust entry. The coordinator installed this object in `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json` on 2026-12-28 (backup first: `.git/h1-trust/context.json.bak-20261228-133642`; earlier entries stay). The trust store now has 25 entries, and `revoked` is empty. I read the count and the decision ids only. The green record is about to run. Its result is pending. No edit of the trust store is allowed while a record runs.

    {"approval_commit": "0b4bbb8bac40791f45540db193c343e1f51c4475", "manifest_sha256": "8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af", "decision_id": "S24-signoff-2026-12-28"}

18. Texts of the ticket and the reports that you should know.
    - Two opposite merge instructions. The sign-off prep ticket says in its first paragraph "Do NOT merge coord/pilot-roadmap". Its last paragraph says `git merge --ff-only coord/pilot-roadmap`. The Implementor followed the first one, as in S23. It did not merge `coord/pilot-roadmap` into the writer branch. At the start, `coord/pilot-roadmap` was 24 commits ahead of `1b2ef862`, and its product files were the same (scratch files only). The coordinator then merged the writer branch (`ff9ed870`) into `coord/pilot-roadmap` (`ddc2ba18`). The facts that I checked are in item 4. If you want the other order, tell the coordinator before you approve.
    - Place of the new test. The ticket expects new tests in `tests/test_s24_*.py`. The lost check is a rule of a JavaScript checker. So the new test is in `tests/client/investigation-form-shift.test.mjs`, an S24 file that does not exist at the ticket base. The file is new, so the guard does not see it as an edit of an existing test.
    - "No assertion becomes weaker". The contract and the earlier reports said this. It is not correct for the line L1 (item 12). The Implementor corrected the claim and added the new test.
19. Known issues and limits (`reviews/S24-known-issues.md`). Two MINOR findings. Both are documentation statements. Neither changes behaviour.
    - V1: `docs/adr/0021-pinned-local-alert-context.md:20` (the append-only S24 amendment) says "S24 adds the third retained alert method". This is false. Volume, controversy and engagement (S23) kept alerts before S24, so shift is the fourth retained alert method. It is the third alert method that an investigation accepts. Fix hint: say "the third alert method that an alert investigation accepts" in the ADR, and make the same change in the constant `S24_ADR_0021_AMENDMENT` of `tests/test_s22_docs.py` and `tests/test_s24_docs.py`. The T23 test removes exactly the amendment, so the rest of the ADR stays. A later fix changes an existing test file, so it likely needs a new approval (item 20).
    - V2: `src/smi_review/AGENTS.md:73` says that `/inbox` composes the notifications of "each alert owner (`QuantitativeAlerts`, `SemanticAlerts`, `EngagementAlerts`)". It omits `SemanticShift`. The sentence was true at the base. S24 made it false. Line 66 of the same file states the shift notifications. Fix hint: add `SemanticShift` to the list (put it before `EngagementAlerts`, because `tests/test_s23_engagement_docs.py` requires the text "`EngagementAlerts`) beside the `CompletionInbox`"). The file is protected.
    - Decision S24-D9: known issues, not fixed in S24 (the same pattern as S22 V1 to V4 and S23 V1, V2). No further review round.
    - Plan gate backlog: PG1 to PG10 (10 gap rows) and the three intent questions PG2, PG4 and PG5 (item 5). No change now.
    - Observation, not a finding (Validator): `newest_for_windows` in `shift/store.py:561` orders by `recorded_at DESC`, so a null time sorts first there and last in MR7. No row is lost and there is no 503. The contract gives no order for a null time, and the input is synthetic.
    - Environment: lost database connections under load (item 8). `test_e12_e19` needs its own backlog ticket (also named in the S22, S23 and S27 packs). The 4 `depth10000` tests fail at the base on Python 3.13.9.
    - Process notes: the machine rebooted on 2026-12-28 at about 08:50 during the correction wait (Docker, PostgreSQL, terminals and the scratchpad were lost). The coordinator recovered all agents; about one hour was lost. One stale managed lease of writer 1 (the S29 full run, killed by the reboot) was archived after every process group in it was verified dead. This does not touch the S24 code. For the mutation proof, the prep step changed `src/smi_review/static/client/investigation-form.mjs` for a short time and restored it with `git checkout`.
    - Not done: no real browser was run. The human checklist of AC18 (a section of `docs/client-review-checklist.md`) is delivered for S25 or S35 and is not a gate of this ticket. No live provider request. No model quality evaluation (the evaluation runs later, S32 and S35). No readiness claim.
20. Open risks:
    - Integration. The product files of S24 are now in `coord/pilot-roadmap`, and nothing is pushed. The manifest of this pack is valid only for the base `b552ca93`. A merge or a rebase may need a new approval.
    - A later fix of V1 changes `tests/test_s22_docs.py` and `tests/test_s24_docs.py`. The first file is in the manifest with a fixed hash, so the fix needs a new approval.
    - The full run is not green. If the green record also ends red, the cause is likely the lost connections or the 4 `depth10000` base failures. The coordinator reports it plainly.
    - V1 and V2 (item 19) stay open.
    - The method rests on model codes of a bounded sample with provisional language labels. It has no measured quality (no evaluation run). The screen and the texts say "provisional" and "not public opinion". The model transport is simulated in all tests. No live readiness is established.
    - In the composed simulated pilot, the action is not offered and MC8 gives 503 `model_route_unavailable` (decision S24-D1). A real model route needs configuration that no test covers.
    - The prep report ran all checks on Python 3.13.9. The I1 pack ran on Python 3.14. Counts are not comparable between the two packs.
21. NOT verified (I only read records and Git objects):
    - I ran no test, no mutation and no guard. All counts of tests, mutations and guard findings come from the prep report, the closure note, the review summaries and the check record.
    - I did not verify each changed line of the 25 test files. I verified the file list, the line totals (1,934 added, 232 removed), the manifest hash, the new-file status of the lost-check test, and line 236 of the base and line 241 of the sign-off head of `investigation-form-check.mjs`.
    - I did not verify that L1 is the only weaker check.
    - I did not verify that the full run has no S24 defect hidden in the 20 files with lost connections. The rerun of these files alone passed, except for the 4 base failures.
    - I did not verify the claim that the 4 `depth10000` tests fail at the base. I read it in the prep report and the round report.
    - No full run after the last test addition other than the sign-off run. No second full run.
    - I did not verify that the final product code passes all 155 contract rows. The review and the gates give this evidence, not this pack.
    - Human checks are not done: no check of the Korean and English texts on the screen by a person, no real browser run, no run of the AC18 checklist. The screen is tested with the client module tests only.
    - No live provider request. No green record yet.
    - I did not open `.env`, any secret file or the holdout folder. I read the count and the decision ids of the trust store, and no other content.
22. What you can do now: nothing is required. The entry is installed. A passing or known-issue green record closes S24 without a second question. To revoke, add the decision id `S24-signoff-2026-12-28` to `revoked` in `.git/h1-trust/context.json` (the same step as for S23). The guard then fails again with the 8 protected paths and 90 diagnostics.
23. Recommendation: APPROVE S24 for close with the known issues V1 and V2, the three dropped facts D1 to D3 (narrower pins of `semantic/AGENTS.md`, `docs/development.md` and ADR 0021, one of them pinning the false sentence of V1) and the widened check L1 (carried by a new tested check). Make no change to the trust store while a record runs.

## What you see now (S24)

- Open a monitoring topic on the M1 screen. When the shift definition is configured and a model route is ready, the topic offers a shift form with a detection window and an optional baseline window. The form says that a submit starts one paid model call in your name, and that no baseline gives a snapshot only. Without a definition or a ready model, the panel shows only the configuration text.
- A submitted pair opens the detail view with the provisional note, the outcome, both shares and denominators, the change in points and its direction, both samples with the language mix, the validation checks, each judgment with its code, language and quote, and the limitations. A snapshot says that no change was assessed.
- When an input is withdrawn, the detail view removes every code and the change, with no page load, and it shows the withheld comparison.
- The history chart can show the series `coded_negative_share` with the numerator, the denominator and the unit.
- The inbox shows "Semantic shift X alert" with a link to the detail view `/monitoring/semantic-shift-alerts/{alert_id}`. An alert investigation (M2) accepts this alert.
- Without the configuration, the method reads `semantic_shift_definition_unconfigured`. In the composed simulated pilot, the action is not offered.

## What you may want to check by eye (not a gate)

- Open one topic with a possible shift and one with no shift, and one snapshot. Switch English and Korean.
- Check that the provisional note ("The codes and the languages are provisional model output ... They are not public opinion.") reads clearly for a marketer.
- Check that the cost note ("This action starts one paid model call in your name ...") is clear before a submit.
- Check that a detail view shows the quote only as a governed excerpt, and no profile handle or provider handle.
- Check that the text of the setting "Largest percent of ambiguous and unresolved posts" is clear.

## Summary for the status message (paste)

- S24 sign-off pack: `.scratch/pilot-roadmap/reviews/S24-signoff-pack.md`. Owner pre-approval of 2026-12-24 used. Trust entry `S24-signoff-2026-12-28` installed on 2026-12-28 (approval commit `0b4bbb8b`, manifest `8fdb24e8…dc96af`, base `b552ca93`). The trust store has 25 entries. The green record is about to run (result pending).
- Sign-off head `c9907d36`, code head `18f63e19`, branch head `ff9ed870` (merged into `coord/pilot-roadmap`, not pushed); 32 paths (8 protected, 24 test files), 90 guard findings (8 P, 53 T, 29 A); S24 only.
- Holdout gates: 0 product code defects (gate 3: Node 159 of 159; Python 751 passed, 1 skipped, 52 failed or errored with lost connections; the 4 affected files passed alone). Round 1: 5 MINOR findings, all corrected. Focused check: V1 and V2 (MINOR, documentation), known issues (D9). 1 weakened check (L1, T13) carried by a new test with mutation proof; 3 dropped facts (D1 to D3); the T23 pin includes the false ordinal of V1. The ticket gave two opposite merge instructions (not merged into the writer branch; the coordinator merged the writer branch into coord).
- Tests at the sign-off head on Python 3.13.9: Node 1,047 of 1,047; pytest 10,378 passed, 8 failed, 285 errors (284 of the 288 problem tests pass on a rerun alone; the other 4 are the base `depth10000` failures on Python 3.13.9; lost database connections on port 6543).
- Green record: see the status message.
