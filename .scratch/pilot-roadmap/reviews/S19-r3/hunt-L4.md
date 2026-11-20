# S19 round 3 — lens L4 (contracts and drift) — hunt-L4

Head e1935e9. Scope: `git diff bf8894b HEAD -- src tests docs implementation-roadmap` plus the round-1/round-2 classes over `b1f744d..HEAD`.
One candidate (a test that passes on wrong code). No code defect, no docs drift and no roadmap drift found.

## S19-R3-L4-1 — MINOR — tests-assert-implementation (test passes on wrong loader) — `tests/test_s19_r2_fixes.py:41-50`

Expected (S19-R2-C1 correction instruction; contract class "integers of 4300 digits or fewer read exactly as before, type and value"): the controls prove that every integer of 4300 digits or fewer, of either sign, decodes as `int`.
The sign is part of the boundary: `int('-' + '9'*4300)` is accepted by the interpreter (limit counts digits only; checked with the review environment's CPython 3.12.12, limit 4300).

Actual: `test_r2_c1_integers_within_the_digit_limit_read_exactly_as_before` checks the raw `acquisition['elapsed_seconds']` type and value only for `repeat('9',4300)`.
The negative control is `'-1'`; there is no `-` plus 4300 digits control. The oversized cases (`'-'||repeat('9',5000)`) check only the projection (`None`, `incomplete`), never the raw stored value's type.
So a loader that treats a signed 4300-digit integer as oversized (the sign counted in the length) passes every test in the file, though it changes the read result for an in-limit integer (`int` becomes `str`).
The production code (`_int_or_digits`, store.py:41-45) is correct; the gap is in the proof only.

Reproduction (real PostgreSQL via the managed wrapper; mutation applied by an autouse monkeypatch in my scratchpad, nothing in the repo changed):
- Mutant: `store._int_or_digits = lambda s: s if len(s) > 4300 else int(s)`.
- Probe: `saved(stack, tmp_path, "('-'||repeat('9',4300))")` then `read_window(...)['acquisition']['elapsed_seconds']` type.
- Output without the mutant: `TYPE int`, `21 passed` (the 10 tests in the file plus the star-imported copies and the probe).
- Output with the mutant: `TYPE str`, `21 passed`. All 10 tests in `tests/test_s19_r2_fixes.py` still pass on the wrong loader.
Scratch files: `.../scratchpad/probe/mut.py`, `.../scratchpad/probe/neg_probe.py`.

Instances of the class: only the missing signed boundary control (a `-4300`-digit control with `type(...) is int` and equal value; the file has the positive one only).

## Probes that found nothing (all against real PostgreSQL through `dbtest_lock.sh --managed review`)

1. `tests/test_s19_r2_fixes.py`: 10 passed.
2. Oversized (5000-digit) stored integer in each other window-decoded field of a live window: `coverage.scanned_records`, `coverage.withdrawn_records`, `coverage.record_limit_reached`, `acquisition.returned_records`, `acquisition.max_records`, `acquisition.sampling`, and revision `configuration.max_records`.
   `read_window` returns for all; the value reads as `str` digit text; class is `incomplete` for the coverage/returned fields and `complete_sample` for `max_records`/`sampling`.
   `alerts(...).detect` under the live-page version returns `not_assessable` with `collection_incomplete`, `max_records_incomparable` or `sampling_incomparable`; no exception. No window read goes through a ValueError any more, and no consumer in `alerts/`, `semantic/`, `context/`, `promotion/` does arithmetic or formatting on these fields (checked with `git grep`).
3. Loader scope: `set_json_loads(..., cursor)` registers on the cursor's adapter map only; the test's assertions that the caller's connection still raises `ValueError` for a 5000-digit jsonb and decodes `{"n": 12}` pass. Each `read_window` uses a fresh `db.connect()`, so the shared `Database` is untouched. The cursor inherits the connection's `dict_row` factory (rows read by key).
4. Cursor use: `execute(...).fetchone()` runs before `cursor.close()`. On an error in `execute` (probe: non-UUID window id gives `InvalidTextRepresentation`) the cursor is not closed (no `try/finally`). It is a client-side cursor with no server resource and is released with the transaction/GC; no observable effect, so not raised.
5. Decode equivalence: `json.loads(data, parse_int=...)` is what psycopg's default jsonb loader calls with the default `parse_int=int`. Floats, exponents (`1e400` stored as a numeric integer text of 401 digits), strings and nested values are unaffected. `int()` of a signed value of 4300 digits is accepted and 4301 raises, so the `except ValueError` branch triggers exactly at the interpreter limit.
6. Docs (b): read all of docs/monitoring.md §Configured quantitative volume assessments (lines 185-253) and §Bounded provisional quality-controversy assessments (255-342). The new line 233 sentence matches the code (`live_page_sample` decides; live observations have no capture time and the receipt time is a separate field; offline windows under the live-page version keep v1, and the sentence says "live window"). Lines 230-236 now each state their version or are version-neutral. Remaining unscoped sentences are lines 195, 200, 232, 237 first half, 269 and 288 (`no_signal`); these were judged scoped by their surrounding live-page paragraph in round 1 or decided in round 2, and I found no new evidence, so I do not raise them.
7. Roadmap (c): `git grep "registered only when W02"` finds no copy in `implementation-roadmap/`. `plan_source.json:1675`, `plan.json:1057` and `specs/19-monitoring-depth-and-timing.md:35` carry the identical R92 sentence; the "enabled only under an accepted W02" sentence is unchanged in all three (plan_source.json:1658, plan.json:1040, spec line 11). The only remaining old-sentence copies are under `.scratch/` history (not in scope). `git diff b1f744d HEAD --stat -- implementation-roadmap` shows only those three files plus the W02 draft decision file.
8. Regressions (e): diff touches only `store.py`, one docs line and one new test file (no existing test edited, constraint 14); full-suite log has 3337 passed; no schema, route, `route.instant` or write-path change (constraint 30); `method_version` handling untouched.
9. Note: running `uv run` inside the read-only tree tried to create `.venv` and was refused by permissions; nothing was written to the repository.
