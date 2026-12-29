# D1 part A report (implementor2)

Goal: an operator who follows the guide on a new local database gets screens that answer, and a campaign task command that works with a configuration file.

- Ticket base: `76d255601910399cf3f18b4ffd88f44f37c83fb1`. Branch `integration/pilot-roadmap-b`. Not pushed.
- Scope: AC1 and AC2 of `contracts/D1-contract.md`, rows E1 to E22, E38 and E39.

## Commits

| Commit | Content |
| --- | --- |
| `0b100e21` | AC1: `smi-ingest migrate` installs the review tables; the sentence in `docs/evaluation.md`; the tests of E1 to E11 |
| `dc8fb3b2` | AC2: `submit-campaign-task` with a simulated keyword file; the tests of E12 to E22, E38 and E39 |

The report has its own commit.

## Files

| File | Change |
| --- | --- |
| `src/smi_ingestion/cli.py` | One line: the command `migrate` also calls `app.reviews.migrate()` |
| `src/smi_review/configuration/entrypoints.py` | `effective_config` turns the keyword route off for `submit-campaign-task` with an explicit manifest, when the resolved route is enabled and simulated |
| `docs/evaluation.md` | `smi-ingest migrate` installs the two review tables. The tool keeps its own `migrate()` call |
| `tests/d1_support.py` | New: an empty workspace, the command, and the reader of the page addresses |
| `tests/test_d1_setup.py` | New: 16 tests |
| `tests/test_d1_campaign_command.py` | New: 21 tests |

No installed test, helper or fixture changed. No SQL, `AGENTS.md` or other protected file changed. `compose` did not change.

## Evidence for each AC and row

I ran each test file before its product change. The rows with the mark "red" failed at that time with the installed defect. The other rows are controls that hold the installed behavior.

| AC | Row | Test | Before |
| --- | --- | --- | --- |
| AC1 | E1 | `test_e1_…` (a real process) | red |
| AC1 | E2 | `test_e2_…` (both directions of the comparison) | red |
| AC1 | E3 | `test_e3_no_page_answers_503_after_the_setup`, and four tests of the address reader | control: the pages are shells |
| AC1 | E4 | `test_e4_…` | red |
| AC1 | E5 | `test_e5_…` (the three conversation reads) | control |
| AC1 | E6 | `test_e6_…` | red |
| AC1 | E7 | `test_e7_…` | red |
| AC1 | E8 | `test_e8_…` (the packet and the record come from the tool) | control |
| AC1 | E9 | `test_e9_…` | control |
| AC1 | E10 | `test_e10_…` | red |
| AC1 | E11 | `test_e11_…` | red |
| AC2 | E12 | `test_e12_e14_e38_…[E12-config-s]`, `test_e12_the_shipped_process_…` (a real process) | red |
| AC2 | E13 | `test_e13_…[True]`, `[False]` | red |
| AC2 | E14 | `test_e12_e14_e38_…[E14-…]` (three cases) | control |
| AC2 | E15 | `test_e15_…` | red |
| AC2 | E16 | `test_e16_…` | red |
| AC2 | E17 | `test_e17_…` | red |
| AC2 | E18 | `test_e18_…[flag]`, `[no-flag]` | control |
| AC2 | E19 | `test_e19_…[absent]`, `[damaged]` | control |
| AC2 | E20 | `test_e20_save_proposal_…`, `test_e20_the_server_…` | control |
| AC2 | E21 | `test_e21_…` | control |
| AC2 | E22 | `test_e22_…` | control |
| AC2 | E38 | `test_e12_e14_e38_…[E38-no-mode-key]` | red |
| AC2 | E39 | `test_e39_…` | red |
| AC2 | rule | `test_only_this_command_with_the_flag_turns_the_route_off` | written after the first red run |

I added the real-process test of E12 after the product change. I did not see it fail.

Notes about the evidence:

- **E3.** The test reads 52 address forms from `_get` and from the mount functions of `views.py`. The earlier trial did not find the literal address `/inbox`, which is in `inbox_mount`; this reader finds it. A new address with no sample fails, and a use of the path in a form that the reader does not know also fails. The test has a row for each of these two results. The campaign, publication and query pages use saved IDs. The other pages with an ID use an unknown UUID. E6 reads the page of a saved packet.
- **E7 and E8.** The installed schema is the result of the new command with the review step off.
- **E9, E7.** The comparison has all columns, constraints, indexes and complete rows.

## Rows that need S28

None. No output of these rows is different with S28. A scratch merge of this branch with S28 (`79efeaa4`) had no conflict, and the 37 new tests passed there. Run them again at the base of part B, because E2, E3 and E4 read the tables, addresses and reads of that base.

## What is left for part B

- AC3: E23 to E26.
- AC4: E27 to E36, E40 and E41.
- AC5: E37, with the other seven rows of the table "Documents". The documents still do not state the rule of AC2.
- Files: `catalogs.mjs`, `discovery.mjs`, `docs/user-guide.md`, `docs/tasks.md`, `docs/local-review.md`.

## Checks

All runs used the final product code. After the long runs, only `tests/d1_support.py` and `tests/test_d1_setup.py` changed. After these changes I ran the new tests, mypy and the stages guard, lint, types, imports and docs again, with the ticket base as the comparison base. I did not run the client tests again, because no client file changed.

| Check | Result |
| --- | --- |
| New tests | 37 passed (16 and 21), in 2 files |
| `tools/check.py --static`, complete run | it reached the last stage, which starts only after each earlier stage passes; client tests: 1,125 passed, 0 failed. It took 43 minutes, because the machine had a high load and `schedule-form.test.mjs` examines many event orders. This run compared only with the commit before the head |
| Guard, lint, types, imports and docs with the base `76d25560` | passed. The first guard run with this base refused two type suppressions in `tests/d1_support.py`. I removed them: the helper now has its own small pattern reader |
| mypy on the five changed Python files | passed, after a correction of three errors in `tests/d1_support.py`. The types stage of the shared check does not read test files |
| Pilot configuration, CLI, costs, runtime CLI, publications, knowledge, S29 notifications, discovery documents, operator commands, conversation retention, pilot retrieval, S20 and task documents, with the new tests | 456 passed |
| Operational reviews, decisions retirement, monitoring planning, the S22, S24, S29 and S30 documents, docs freshness, with the new tests | 491 passed |
| Graph pages, S30 reads | 240 passed |
| S30 commands, S30 owners | 72 passed |
| New tests on a scratch merge with S28 | 37 passed |
| S23 documents | 12 passed |
| Recorder, full pytest | not run, as the ticket says |

Two runs reached my time limit and gave no result. I ran their files again in full; the table has the complete runs.

## Known limits

- The address reader knows only the pattern constructs that the source uses now. A pattern with another construct fails the test; it does not pass without a check. The test has nine such patterns.
- With Config S and no `--offline-route-version`, the task records the version `offline-keyword-v1` of the file, as the contract states.
