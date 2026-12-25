# S21 round 1 report

Goal: a marketer sees the interval history of one monitored topic as a chart, a summary and a table, with a reason for each missing value.

- Ticket base: `747f505bb0b7d0706a203d44afdca66a5838e9c7`. Final code head: `5e7433cff68f67851f55b25515b1a969a793ce82`. The commit of this report changes only `.scratch`.
- ACs: 17 of 17 have tests. Rows: 171 of 172 are named in a test. The other row is E111 (see the row table).

## Commits

- `9e975cbd` chore(scratch): S30 gap decisions B and S21 implement ticket
- `61ce26dc` chore(scratch): S21 decisions D2 D3 and continue ticket
- `ffbe2b89` chore(scratch): S21 contract follows decisions D2 and D3
- `b5472df9` test: S21 interval history owner and MR10 route
- `8857933f` feat: S21 interval history read MR10 over the monitoring owners
- `953fd4d4` test: S21 interval history panel, reducer checker and recorded answers
- `9d39130f` feat: S21 interval history panel in the M1 topic view
- `501750a1` docs: S21 interval history, MR10 and the panel
- `5ff00761` test: S21 a window with no start keeps the chart focus on a drawn point
- `c8f29a70` fix: S21 the chart focus uses only rows that have a point
- `f40394f1` test: S21 the concurrent stop test raises the error of each thread
- `4bc49299` fix: S21 the router keeps its rule for a long target
- `429c5c7c` chore(scratch): S21 decisions D4 D5 and continue ticket
- `c342f0eb` test: S21 the installed route count and heading list include the interval history (S21-D4)
- `5e7433cf` chore(scratch): S21 contract follows decisions D4 and D5

The list has the commits that name S21; the `chore(scratch)` lines hold tickets, decisions and the contract. The range from the ticket base also has commits of S26 and S30, which came with the fast-forward merges of `coord/pilot-roadmap`. They are not work of S21.

## Files

Product code:
- `src/smi_monitoring/history/` (new): `store.py`, `intervals.py`, `codes.py`, `__init__.py`, `AGENTS.md`, `CLAUDE.md`.
- `src/smi_monitoring/recent/snapshot.py`: `window_spans` and `history_frontier`.
- `src/smi_monitoring/polling/schema.sql`, `store.py`: the nullable column `disabled_at` and the read `schedule`.
- `src/smi_monitoring/alerts/store.py`, `semantic/store.py`: `newest_for_windows`.
- `src/smi_review/history_reads.py` (new), `app.py`, `http.py`, `monitoring_reads.py`.
- `src/smi_review/static/client/`: new `monitoring-history.mjs`, `monitoring-history-view.mjs`, `monitoring-history-display.mjs`; changed `monitoring.mjs`, `catalogs.mjs`; `static/review.css`.

Documentation:
- `docs/`: `monitoring.md`, `local-review.md`, `architecture.md`, `data-model.md`, `roadmap.md`, `user-guide.md`, `client-review-checklist.md`.
- Seven existing `AGENTS.md` files (protected) and one new `AGENTS.md`/`CLAUDE.md` pair.

Tests:
- New: `tests/test_s21_*.py` (7 files), `tests/s21_support.py`, `tests/client/monitoring-history*.mjs` (5 files).
- Changed: `tests/test_decisions_commands.py`, `tests/test_graph_screen.py`, `tests/test_s19_regression_docs.py`, `tests/test_s20_monitoring_limits.py`, `tests/test_task_reads_http.py`, `tests/client/monitoring-harness.mjs`, `tests/client/monitoring.test.mjs`.

One column is added. No table, configuration key, CLI command or dependency is added. The count of installed tables is 98.

## Checks

| Check | Result |
|---|---|
| Recorder `S21-r1b` | `harness/check-records/5e7433cff68f-1798161478399752000-a87cc11a32d3403bae0a34868b0c39a8.json` (control checkout), exit 1 at the guard, `valid` true, `source_unchanged` true. 36 findings. S21: 9 PROTECTED_CHANGE, 11 TEST_CHANGE, 10 ASSERTION_CHANGE. S26, from the merge: 4 TEST_CHANGE and 2 ASSERTION_CHANGE in `tests/client/spending-values.mjs`, `tests/test_s26_client_display.py`, `tests/test_s26_damage.py` and `tests/test_s26_rules.py`. The part of `src/smi_review/AGENTS.md` that S26 changed is in the same PROTECTED_CHANGE finding. The stages after the guard did not run in the recorder |
| Full managed pytest at the code head | 8,108 passed, 7 failed, exit 1, 7,226 s (run `implementor-20261225101813-82046`). The 7 failures are the known Python 3.14 failures. No server connection was lost. |
| Node stage (all `tests/client/*.test.mjs`) | 762 tests: 762 passed, 0 failed, 0 cancelled, 0 skipped, exit 0, 2,409 s, at the final code head. |
| ruff on `src`, `tests` and `tools` | pass |
| mypy, the `types` stage against the ticket base | 16 changed Python files, no issue (3 are of S26) |
| Import contracts | 11 kept, 0 broken |
| `tools/check_client.mjs`, `tools/check_docs.py` | pass: 3,841 keys in EN and KO, 1,480 references |

`tools/check.py --static` stops at the guard, so the stages after the guard ran one by one with the same commands. The baselines in `pyproject.toml` did not change.

Two earlier records have the label `S21-r1`: `c8f29a70061d-1798153683978081000-d86ae059e7a249b5aedb7bd8da91f047.json` and `f40394f10315-1798153714441137000-2d5154d5d93f4ef290a46ac72f9a5a6e.json`. The first also had one BROAD_EXCEPT_ADDED finding in the new file `tests/test_s21_history_rows.py`. `f40394f1` removes that `except`.

The full run in the table is the second of the two permitted full runs. The seven known Python 3.14 failures (not edited): `tests/test_graph_pages.py` x2, `tests/test_task_status.py` x4, `tests/test_role_worktrees_round3.py` x1.

The first full run, at `f40394f1`, had 8,097 passed and 10 failed (run `implementor-20261225080851-39856`, 7,013 s). Seven were the known failures. S21 caused the other three, and the focused runs before it did not find them: the two tests of S21-D4, and the S26 test that the router change broke (see "Points for the reviewer"). A second full run was necessary because the router file changed after run 1, and the merge of `coord/pilot-roadmap` brought S26 changes of product code and of two client modules. For the same reason the Node stage ran again (758 passed at `c8f29a70` before that).

Focused run at the final code head: 768 passed (run `implementor-20261225101050-75596`): all S21 tests and the changed S19, S20 and S26 areas.

## Model checker (AC16)

Default depth 9: 146,654 states, 1,414,250 transitions, exhausted, 9.2 s in one run, no rule broken, each of the 31 events occurs. The test writes these numbers and the number of states that offer each control. `monitoring-history.test.mjs` has one mutation for each start and each end of HF1 to HF8, for FR1 to FR4, for the rule of another read key and for each control. The checker finds each one and names its rule. 16 more mutations of the view, in scratch copies, all fail a screen test. They are not committed.

## Evidence for each AC

| AC | Main tests |
|---|---|
| AC1 | `test_s21_history_read.py` (E45 to E48, E60, E61, E117, E118, E145), `test_s21_history_routes.py` |
| AC2 | `test_s21_history_rows.py` |
| AC3 | `test_s21_history_read.py` (E07, E38, E54, E56 to E59, E138 to E143), `test_s21_history_rows.py` (E43, E44, E51, E52) |
| AC4 | `test_s21_history_read.py` (E50, E55, E74, E119), `test_s21_history_routes.py` |
| AC5 | `test_s21_history_read.py` (E19, E22 to E25, E67, E73), `test_s21_history_points.py` |
| AC6 | `test_s21_history_points.py` (E11, E26 to E28, E49, E144, E146, E147), `test_s21_history_read.py` (E10, E12, E13, E148, E149) |
| AC7 | `test_s21_history_points.py` (E16 to E18, E114 to E116, E152 to E155) |
| AC8 | `test_s21_history_points.py` (E62, E63, E129, E132, E133, E172), `test_s21_history_rows.py` (E64, E130, E131, E134, E135) |
| AC9 | `test_s21_history_read.py` (E14, E72, the retention test), `monitoring-history-screen.test.mjs` (E15, E20, E91) |
| AC10 | `monitoring-history.test.mjs` (geometry), `monitoring-history-screen.test.mjs` (AC10, E101, E156, E161, E168) |
| AC11 | `monitoring-history.test.mjs` (E02, E19, E65, E66, E68, E112, E158, E159), `monitoring-history-screen.test.mjs` (E02, E18, E84, E120), `test_s21_client_display.py` |
| AC12 | `monitoring-history-screen.test.mjs` (E06, E81, E82, E90, E163, E164) |
| AC13 | `monitoring-history.test.mjs` (E77 to E80, E85 to E87), `monitoring-history-check.mjs` |
| AC14 | `monitoring-history-screen.test.mjs` (E78, E85, E88, E89, E121, the close test) |
| AC15 | `monitoring-history-screen.test.mjs` (E83, E92 to E98, E131, E162, E167) |
| AC16 | `monitoring-history-check.mjs`, `monitoring-history.test.mjs`, `test_s21_client_values.py` (E110) |
| AC17 | `test_s21_docs.py`, `test_s21_history_routes.py` (E76), `test_s21_history_rows.py` (E69 to E71, E137), `test_s21_client_display.py` (E169) |

## Rows

A file name stands for a test or a header of that file that names the row.

| Rows | Files |
|---|---|
| E01 | `test_s21_client_values.py`, `test_s21_history_routes.py`, `test_s21_history_rows.py` |
| E02, E08, E78–E80, E85, E101 | `monitoring-history-screen.test.mjs`, `monitoring-history.test.mjs` |
| E03–E05, E41, E66, E77, E86–E87, E99–E100, E102, E112–E113, E157–E160 | `monitoring-history.test.mjs` |
| E06, E09, E15, E20–E21, E81–E84, E88–E98, E120–E121, E156, E161–E168 | `monitoring-history-screen.test.mjs` |
| E07, E10, E12–E14, E22–E25, E38, E46–E48, E50, E54–E61, E67, E72–E74, E117–E119, E138–E143, E145, E148–E149 | `test_s21_history_read.py` |
| E11, E16–E17, E26–E28, E49, E62–E63, E114–E116, E132–E133, E144, E146–E147, E152–E155, E172 | `test_s21_history_points.py` |
| E18 | `monitoring-history-screen.test.mjs`, `monitoring-history.test.mjs`, `test_s21_history_points.py` |
| E19 | `monitoring-history.test.mjs`, `test_s21_history_read.py` |
| E29–E37, E39–E40, E42–E44, E51–E53, E64, E70–E71, E75, E122–E128, E134–E137, E150–E151, E170–E171 | `test_s21_history_rows.py` |
| E45, E69 | `test_s21_history_read.py`, `test_s21_history_rows.py` |
| E65, E68 | `monitoring-history.test.mjs`, `test_s21_client_display.py` |
| E76 | `test_s21_history_routes.py` |
| E103–E109 | `test_s21_docs.py` |
| E110 | `test_s21_client_values.py` |
| E111 | see the note below |
| E129 | `monitoring-history.test.mjs`, `test_s21_history_points.py` |
| E130 | `monitoring-history.test.mjs`, `test_s21_history_rows.py` |
| E131 | `monitoring-history-screen.test.mjs`, `test_s21_history_rows.py` |
| E169 | `test_s21_client_display.py` |

E111 asks for expected values that are literals of the contract. The tests of E01, E04, E99 and E157 hold them as literals (`H1_TABLE` in `tests/s21_support.py`, and `tests/client/monitoring-history.test.mjs`).

## Edits of existing tests

All edits are entries of the contract table (S21-Q5, Q5b, Q5c, Q5d, D4). Line numbers are those of the code head.

| File | Lines | Change |
|---|---|---|
| `tests/test_decisions_commands.py` | 415, 427, 428 | `S21_ROUTES` with the MR10 route, added to the count and the union |
| `tests/test_graph_screen.py` | 476 | the three new client modules in `STATIC_FILES` |
| `tests/test_task_reads_http.py` | 485, 488, 489 | count 7 to 8, and `smi_review/history_reads.py` |
| `tests/test_s20_monitoring_limits.py` | 203 | 15 to 16 routes that start with `/monitoring/` (S21-D4) |
| `tests/test_s19_regression_docs.py` | 29 | the five new headings of `docs/monitoring.md` (S21-D4) |
| `tests/client/monitoring-harness.mjs` | 14, 42 | import of the recorded answers, and the MR10 stub route |
| `tests/client/monitoring.test.mjs` | 12 | import of the recorded answers |
| same | 59, 60 | the MR10 read in the exact list of reads |
| same | 62 | `stream` after `attempts` in the exact list of panels |
| same | 142 to 150 | AC11: exactly the two S21 selectors are enabled without the operator role, and a change of them sends no command and changes no form state |
| same | 375 | E107, E108: the MR10 answer is also the revoked one |
| same | 479 | read count 8 to 9 |
| same | 582 | R13: the one MR10 read of `lip-tint` |

## Protected paths

`AGENTS.md` of `src/smi_monitoring`, `src/smi_monitoring/recent`, `polling`, `alerts` and `semantic`, `src/smi_review`, `src/smi_review/static/client`, and the new pair `src/smi_monitoring/history/AGENTS.md` and `CLAUDE.md`.

## Points for the reviewer

- **A router change that I removed.** To give E47 a null reason for a target over 8,192 bytes, I first changed `src/smi_review/api/router.py`. It broke `tests/test_s26_reads.py::test_e134_e135_scope_and_cursor_refusals_and_repeated_keys`. `4bc49299` puts the file back to its text at the ticket base, and S21-D5 gives the reading of E47.
- **A gap that the self-review found.** A window whose stored start cannot be read has a row and no marker (E131). The first version could give it the focus, and the chart then had no tab stop. `5ff00761` is the failing test and `c8f29a70` the change. The control table has one more entry, `points`: the rows that have a marker.
- **Docs tests.** `tests/test_s21_docs.py` is in the same commit as the docs. I wrote it before the docs, but I did not run it against the old docs.

## Known limits

- MR10 does not name the method of an assessment. A series that a later spec registers therefore shows its comparison state, but the summary has no control that opens the assessment. `posts` and `controversy_inputs` have the control.
- The Node tests use an element stub. They do not prove the layout, the colours on a screen or the behavior of a real browser. The checklist for S25/S35 has the state "not run".
- No live provider call was made.

## Lessons applied

IMPLEM-001, 002, 003, 004, 007, 010, 011, 014 to 017 and 019 to 023. In practice: each hand-made row names its producer, each list that a test indexes has a length check, the client stub is a recorded real answer that a Python test makes again (E110), and each structural rule has a mutation.
