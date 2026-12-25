# S21 gate fix 1 report

Goal: remove the three differences that the acceptance check found (S21-GF2, S21-GF3, S21-GF6), with no other change of behavior.

- Start: `4d09b446`. Code head: `0615930a`. The commit of this report changes only `.scratch`.
- Failing tests: `b2992363`.

| Decision | Commit | Change |
|---|---|---|
| S21-GF3 | `77e2c669` | `reduceHistory` gives the same state object and no effect for an unknown event type. The guard uses `Object.hasOwn`, so `constructor`, `toString` and `__proto__` are also unknown |
| S21-GF6 | `db47c2bb` | the evidence control of the panel has `data-history-window-id`; contract AC10 bullet 7 and the client `AGENTS.md` name the exception `data-value` |
| S21-GF2 | `0615930a` | the event list is in the header of `monitoring-history.mjs` and in the client `AGENTS.md`; no change of behavior |

`implementor/S21-plan-notes.md` has the section "Gate fix 1". `CLAUDE.md` is still the link to `AGENTS.md`.

## Tests

- **Before the fixes:** the two tests of S21-GF3 failed (`EVENTS[event.type] is not a function`, and no guard for the mutation). The new attribute test failed with `data-window-id` as the only wrong name. The two renamed lines failed with it (E08 and E81 tests).
- **Checker:** one new oracle. In each reached state, each type of `UNKNOWN` (six types) changes nothing. Its own test has two mutations: no guard, and a new state object. The checker finds both, and it still finds each mutation of the existing table, which did not change.
- **S21-GF2:** one test shows that each of the four reasons of `ended` sets the failure state with a retry, and that `failed` with a page shown changes nothing. It passed before the fixes, because the behavior did not change.
- **Edited lines:** `tests/client/monitoring-history-screen.test.mjs:109` and `:247`, the new attribute name only, as the ticket says. No other existing assertion changed.

## Attributes of the panel

The new test reads each `data-` attribute below the panel section in four states: a page, a selected window, a window that is not loaded, and a failure. After the fix, each one starts with `data-history` or is `data-value`.

The panel section itself has `data-monitoring-panel="stream"`. I did not change it. It is the S20 mark of each M1 panel, and the existing test `tests/client/monitoring.test.mjs:61` reads the list of panels from it. The attribute `data-window-id` in `monitoring.mjs` belongs to the S20 panels and also stays.

## Checks at the code head

| Check | Result |
|---|---|
| `tests/client/monitoring*.test.mjs` | 130 passed |
| History checker, default profile | 146,654 states, 1,414,250 transitions, depth 9, exhausted, no broken rule, 15.6 s |
| Node stage (the files and the command of `tools/check.py`) | 766 passed, 0 failed, 0 skipped, exit 0, 2,347 s |
| `tests/test_s21_client_display.py`, `test_s21_client_values.py`, `test_s21_docs.py`, `test_graph_docs.py`, `test_graph_screen.py` | 150 passed (run `implementor-20261225133943-57740`). No Python test names the renamed attribute; these name the panel or its modules |
| ruff, import contracts (11 kept), `tools/check_client.mjs`, `tools/check_docs.py` | pass |
| mypy, the `types` stage | no Python file changed |
| `tools/check.py --static` against `4d09b446` | exit 1 at the guard, 7 findings: the client `AGENTS.md` and the three S21 test files that the ticket names. The later stages ran directly |

The full pytest suite and the recorder did not run, as the ticket says.

Lessons applied: IMPLEM-011, 014, 015, 019 and 022.
