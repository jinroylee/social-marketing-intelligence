# S26 gate fix 1 (S26-GF1) report

Rule (Answerer, binding, `reviews/S26-constraints.md` S26-GF1): an applied read in which the stored digest of the selected definition changed replaces F5 with the "digest changed" notice and row C5 (`acceptCurrent`), and the draft stays.

## Change

- `src/smi_review/static/client/spending-form.mjs`: `loaded` replaces an F5 of reason `cost_scope_conflict` or `cost_scope_request_conflict` (row C6) with the changed-read F5 `{reason: CHANGED_READ, current_digest}` when the read changes the digest of the selected definition. F2 stays. An F5 of `cost_definition_changed` or of a changed read stays as it was. No other behavior changes.
- Contract: AC16 F5 end event e16, rows C5 and C6; AC17 (three file versions, the S26-GF1 oracle, M26, `rules`); edge row E162. Plan notes: a "Gate fix 1" section.

## Checker

- `tests/client/spending-form-check.mjs`: the world allows two file changes (1 to 2 to 3), so that a read can change the digest after a `cost_scope_conflict`. The oracle has a positive rule `S26-GF1`, written from the rule text. The result lists the oracle rules that a transition exercised (`rules`).
- On the reducer before the fix, the default profile found the gap: `fileChanged > loaded(newer) > select(alpha) > submit > otherTabConfigures > conflict(cost_scope_conflict) > fileChanged > loaded(newer)`.
- M26 (the old guard `changed && state.conflict === null`) fails the checker with the one violation `S26-GF1: R5, e12-e14, e16 (F5) differs after loaded(newer)`.

## Commits

1. `b1701f82` test: the checker extension and `tests/client/spending-form-gf1.test.mjs` (7 tests; 4 failed on the reducer before the fix, 3 controls passed).
2. `68546549` chore(scratch): contract and plan notes.
3. `ad4a3889` fix: the reducer.

No existing test file changed. `tests/client/spending-form-check.mjs` is the committed checker that the ticket asks to extend.

## Checks (after the fix)

- `node --test tests/client/spending-form-gf1.test.mjs tests/client/spending-form.test.mjs`: 22 tests, 22 pass (7 new, 15 existing, M01-M25 included).
- Checker default profile: depth 8, 7,072 states, 26,620 transitions, exhausted, no broken rule, `S26-GF1` exercised (0.28 s).
- Checker deep profile (`--deep`, `fileChanged` budget 2): depth 12, 1,397,823 states, 4,324,159 transitions, exhausted, no broken rule (62.1 s).
- All client tests (`node --test tests/client/*.test.mjs`): 714 tests, 714 pass. `schedule-form.test.mjs` (S16, not changed) takes most of the run time.
- `node tools/check_client.mjs`: 3,710 keys in EN/KO, 1,397 references, pass.
- `ruff check src tests tools` (the `tools/check.py` lint stage): pass. A whole-tree `ruff check .` reports 430 findings, all in `.scratch/` and `implementation-roadmap/source/`, which the lint stage does not check.
- mypy: no Python file changed, so there is nothing to check.
- `tools/check_docs.py`: pass.
- No database command, no full pytest run and no recorder run (the ticket does not ask for them).
