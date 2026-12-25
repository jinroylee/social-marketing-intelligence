# S21 correction round 1 report

Goal: correct C1, C2, C4, C5, C6, C7 and C8 of S21 round 1 at the root, fix the equal-clock behaviour of C3 in a test, and correct each other instance of the same class.

- Start: `ba7464b7`, after a clean fast-forward to `coord/pilot-roadmap`. Code head: `517fcbf063b7`. The commit of this report changes only `.scratch`.
- No existing test outside the S21 test files changed. The 11 approved entries stay as they are. No S22, S26 or S30 file changed.

## Findings

| ID | Test commit | Fix commit | Before the fix | After the fix |
|---|---|---|---|---|
| C1 | `f2edcf3c` | `7131ba97` | `HF4 lease ended unavailable: undefined {}` (the mutation is not found) | the checker names `HF4 page entry: unavailable` |
| C2 | `89146fb2` | `26b5952a` | no `controlTable` in the result | 9 lines, sum 146,654 states |
| C3 | `56f4f192` (behaviour, passes), `d36d1ed0` (documents, fails) | `46fd9e20` | the documents do not state the limit | they state it |
| C4 | `d96478ac`, `517fcbf0` (a lint name only) | `a4217087` | stored `topic_key` is `changed` after the read | no row of any monitoring table changes |
| C5 | `b5ae73bf` | `8fe8160f` | number 2, marker `lower`, `at least 2 posts` | number null, marker `none`, unreadable text |
| C6 | `ef5b0632` | `fdf5f70f` | the old sentence is in the document | the FR1 to FR4 rules are in the document |
| C7 | `53fc0dbb` | `634b3824` | the document gives no key list | the ten keys, with no `method_version` |
| C8 | `2c91bdf6` | `3db92554` | the sentence names `data-value` only | it names both exceptions |

### C1: the lease end with the reason `unavailable`

- Fix: `REASONS` of the checker has the four reasons of S21-GF2. `ALPHABET` takes them from `REASONS`.
- New mutation: `HF4 lease ended unavailable`. The reducer, the oracle rules and the depth did not change. States: 146,654 as before. Transitions: 1,439,943 (before: 1,414,250).
- Class check: `REASONS` was the one list with a missing event of S21-GF2. The checker sends the four reasons only in a state with a page, as before. I did not change this.

### C2: the offered controls for each class of state

- Fix: `checkHistory` returns `controlTable`, and the command prints one line for each item. The classes are `closed`, `loading`, `page` and `failure`. The check in each state and the total per control stay, with the same numbers.
- The count is now made when a state is entered, so the sum is the number of reached states, the start state included.
- Contract AC16 states this form.

Output of `node tests/client/monitoring-history-check.mjs`:

```text
{"states":146654,"transitions":1439943,"depth":9,"exhausted":true,"seconds":9.78158675,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
closed: no control: 448 states
failure: metric, size, table, newest, retry: 16468 states
failure: metric, size, table, retry: 43613 states
loading: metric, size, table, newest: 12998 states
loading: metric, size, table: 21969 states
page: metric, size, table, newest, rows, points: 196 states
page: metric, size, table, newest: 1014 states
page: metric, size, table, older, newest, rows, points: 8614 states
page: metric, size, table, older, rows, points: 41334 states
```

### C3: an import at the clock value of the cursor

- No product behaviour changed. `test_e138_an_import_at_the_clock_value_of_the_cursor_is_covered` has two cases. At the same clock value the cursor is refused with `invalid_monitoring_cursor`. One microsecond later it is followed. In both cases a new first page gives a cursor that works.
- The limit is in `docs/monitoring.md` (Page position) and in the contract (History frontier and AC3).
- Class check: two more statements of the frontier rule now name the limit: the docstring of `history_frontier` and `src/smi_monitoring/recent/AGENTS.md`.

### C4: a write of a series with an invalid point

- Cause: `valid_point` ran after the savepoint of the series had ended.
- Fix: `_called` checks each point inside the savepoint and rolls it back when a point is refused. The valid points of the same result stay.
- Instances: `valid_point` has one caller, so each kind of refused point is corrected at one place. The test uses a list for each window and each of the 37 bad points of E115, with a write in each call.
- A write of a series that returns only valid points stays as it was (accepted list, C4).
- Statements corrected: `docs/monitoring.md`, `src/smi_monitoring/history/AGENTS.md` and contract AC7.

### C5: a row with an unknown status

- Cause: `valueOf` did not read the status of the row.
- Fix: `chartRows` gives no number for a row whose status is not a code of `HISTORY_MAPS.status`. A null point keeps its reason, and a row with no point keeps the reason of the row.
- Instance that the finding names: the number, with its marker, its value text, its point in the chart and its accessible name.
- **Found by the class check:** the numerator, the denominator, the count of supporting captures and the measurement age of the same point. They showed `2`, `2` and `2 captures support this value` for the row of the probe. They now show the unreadable text.
- The status text was already correct in each place. The chart, the summary, the table and the accessible names read only `chartRows`, and no other S21 module reads the status of a row.
- Tests: seven status values on the rows (an unknown code, `constructor`, a number, an object, null, no key and a list), and one test of the full panel.

### C6: a refused read with a live lease

- `docs/local-review.md`: the Removal bullet now covers only a read that fails without a 400. The new bullet "Refused read" gives FR1, FR2 and FR3. It replaces "Restart", which gave FR1 only.
- **Found by the class check:** contract rows E21 and E89 said "fails" and "error" with no exception. They now name FR4. AC13, E79, E165, E166, the header of the reducer and the client `AGENTS.md` were already correct.

### C7: the point that a series returns

- `docs/monitoring.md` lists the ten keys and says that the history owner adds the version. The test compares the list with a point that `valid_point` accepts, and checks that the same point with `method_version` is refused.
- **Found by the class check:** `src/smi_monitoring/history/AGENTS.md` and the docstring of `register` did not say it. The contract was already correct.

### C8: the outer marker of the panel

- The client `AGENTS.md` names `data-value` and `data-monitoring-panel`. `CLAUDE.md` is still the link.
- **Found by the class check:** contract AC10 bullet 7 had the same omission.

## Checks at `517fcbf063b7`

- Python, managed wrapper: all `tests/test_s21_*.py` with `test_s20_docs`, `test_s19_regression_docs`, `test_graph_docs` and `test_graph_screen`: 374 passed (run `implementor-20261225153342-16026`). This run started at `70348d17`. `517fcbf0` then changed one loop variable in the new C4 test. The E115 and E152 tests ran again at `517fcbf0`: 10 passed (run `implementor-20261225153844-19675`).
- Node, all `tests/client/*.test.mjs`: 840 tests, **839 passed, 1 failed**, 0 skipped, exit 1 (2,338 s). The run started at `70348d17`; `517fcbf0` changes no client file.
  - The failure is `E46: null, the unreadable value, a number and an unknown code ...` at `tests/client/research.test.mjs:375` (S14): `receipt.status=4242 (ko): 4242`.
  - Cause: the test requires that no element holds the text `4242`, and the receipt page shows a random request ID. The test fails when this ID contains `4242`. Proof with a scratch copy of the test: a fixed ID that contains `4242` fails with the same assertion, and a fixed ID without it passes.
  - The full file ran again: 23 of 23 passed. The complete Node suite did not run a second time.
  - This correction changes no file of that test or of the research screen. I did not edit the test, because the ticket forbids another existing-test edit without a question. It can fail at random again.
- History checker, default profile: 146,654 states, 1,439,943 transitions, depth 9, exhausted, no broken rule. Every older mutation, the new C1 mutation and the two mutations of S21-GF3 are found.
- `tools/check_client.mjs`, ruff (`src tests tools`), import contracts (11 kept) and `tools/check_docs.py`: pass. mypy: no issue in 21 files, which are the Python files changed since the S21 base.
- `tools/check.py --static`: exit 1 at the guard.
- Recorder `S21-r1corr` with base `747f505b`: exit 1 at the guard, 56 findings (15 PROTECTED_CHANGE, 20 TEST_CHANGE, 21 ASSERTION_CHANGE). Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/517fcbf063b7-1798180453995775000-3480fc7c25d8459c879bb901776df661.json`.
  - 30 are the approved S21 entries: 9 protected files and 21 findings on the 11 test entries.
  - 26 are not S21 entries. They come from the S26 and S30 commits that the merge brought in: 6 protected files and 20 test findings. The ticket expected S21 entries only. This correction adds no finding.
  - The guard stops the later stages, so they ran one by one, as above.
- Full pytest did not run (ticket).

## Lessons applied

IMPLEM-001 (the older regressions ran again), IMPLEM-007 (the checker command ran as documented), IMPLEM-009 (the document tests do not read `.scratch`, so the contract text was compared by hand), IMPLEM-011 and IMPLEM-017 (one mutation and one oracle for the new event), IMPLEM-014 (each statement of a corrected rule), IMPLEM-019 (sibling fields of the same point), IMPLEM-022 (positive controls in the C3, C5 and C7 tests).
