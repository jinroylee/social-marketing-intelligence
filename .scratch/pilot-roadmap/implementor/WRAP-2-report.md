# WRAP-2: ticket names removed from the comments under `src/`

- BASE: `a2a7a4445899e932c915bd9ffbdfe58243613879`
- Source head: `b4e29c38` (five commits). The commit of this report follows it.
- Changed: 173 files under `src/` (94 Python, 38 JavaScript, 9 SQL, 1 CSS, 31 `AGENTS.md`). HTML needed no change.
- One test fails because of this ticket and stays red: `test_e162` of `tests/test_s29_docs.py` (see "For the next ticket").

## Lines with a history name

`WRAP-2-names.py BASE` counts them. `--list` prints each line that stays.

| Kind | Before | After |
| --- | --- | --- |
| Python comments and docstrings | 493 | 0 |
| JavaScript comments | 483 | 58 |
| SQL comments | 13 | 0 |
| CSS comments | 3 | 0 |
| `AGENTS.md` | 128 | 42 |
| Total | 1120 | 100 |
| Code lines (not changed) | 3 | 3 |

The count is by pattern. It does not include the short labels `R1`, `R3`, `R5`, `R6`, `R7`, `e3`, `e20` listed below, or names that `docs/` defines.

## Proof

`WRAP-2-proof.py BASE HEAD` (helper `WRAP-2-proof.mjs`) compares the syntax tree without docstrings (Python), the token list of the locked Acorn parser (JavaScript) and the text without comments (SQL, CSS). It also compares the tool comments such as `noqa`, and checks each link in the changed `AGENTS.md` files.

- BASE to `b4e29c38`: 142 of 142 code files equal, 0 other problems, exit 0.
- `--deliberate` puts one code change into a copy of one Python, JavaScript, SQL and CSS file: all four are reported as not equal, exit 1.

## Checks on the final text

| Check | Result |
| --- | --- |
| `tools/check.py --static --base BASE` | Exit 1 at its first stage, the guard: one `PROTECTED_CHANGE` for each changed `AGENTS.md`, and no other violation (33 files when it ran; 31 differ now). The later stages do not run after that |
| Lint, types, imports, client catalog, each started directly | Pass (94 files typed, 12 import contracts, 5088 keys) |
| `tools/check_docs.py` | Pass |
| Python files without a database, with `test_h3_registry_golden.py` | 249 passed |
| Python tests that read source text or an `AGENTS.md`, with `test_h3_registries.py` and `test_h3_registries_db.py` (one database run) | 1124 passed, 10 failed |
| All `*_docs.py` files and the instruction tests again, after the correction | 312 passed, 1 failed (`test_e162`) |
| Node: `learning-form`, `spending-form`, `spending-form-gf1`, `spending`, `spending-display-gf2`, `tasks`, `task-plan`, `workspace` | 143 passed |
| Node: `learning-screen`, `learning`, `learning-parity`, `learning-gate`, `learning-display` | 44 passed |
| Node: `schedule-form` | still running at the commit of this report; no result yet. The result goes into the WRAP-4 report |

The `node` stage of `check.py` did not run as a stage: the guard stops before it, and the coordinator cut the wide Node run. After the 1124/10 run only nine `AGENTS.md` files changed. The code comments stayed the same.

## Failures found and corrected

- `learning-form.test.mjs`, "each of the 32 mutations fails the checker": SyntaxError. My longer comment after `// R5` became code when the test removed the statement. `// e3` had the same defect. The reason is now on the line above. 37 of 37 pass.
- Nine Python tests: `test_e144` (client) of `test_s27_docs.py`, seven cases of `test_e160` of `test_s28_docs.py`, and `test_e54` of `test_task_docs.py`. They demand `S27`, `S28` or `S13` in an `AGENTS.md`. I put these labels back.

## Runs that I stopped (order of the coordinator)

- **Wide Node run**, one file at a time: 44 of 52 files finished, 43 passed. The one failure was `learning-form` above. `schedule-form` was in progress; its "Promise resolution is still pending" message comes from the stop. The other seven files had not started. The 44 files ran before the last comment edits; of those edits only `learning-form.mjs` is client code, and the six `learning*` files ran again (next to the other results above).
- **Wide database run**, 84 Python files: 308 tests passed, no failure, about 10 percent done. No exit status exists.
- An earlier Node run in this ticket overlapped with my edits. I stopped it, and its result counts for nothing.

## Places that stay, with the reason

**Files that a test compares as a whole:** `src/smi_monitoring/alerts/AGENTS.md`, `src/smi_monitoring/semantic/AGENTS.md` (`test_s22_docs.py`) and `src/smi_monitoring/recent/AGENTS.md` (`test_s23_engagement_docs.py`). They still have "W02 is accepted".

**`AGENTS.md` phrases that a test demands:**

- `smi_monitoring`: `S29:`; `context`: `S24 adds the third alert kind`; `history`: `(S23)`, `S24 adds the registered series`.
- `smi_notifications`: `S31`; `smi_runtime`: `S29: the component`; `smi_costs` and `smi_ingestion/adapters`: `S28`.
- `smi_tasks`: `S13`, `S28`; `lineage`: `S13`; `plans` and `supplementation`: `S28`.
- `smi_review`: `S13`, `S17`, `S18`, `S21`, `S22`, `S23`, `S24`, `S28`, `S29`; `api`: `S13`, `S18`; `configuration`: `S29`.
- `smi_review/static/client`: `S13`, `S18`, `S21`, `S21-GF6b`, `S22`, `S23`, `S24`, `S26`, `S27`, `S28`, and `(F2)` to `(F9)`.

**Client comments that a test quotes:**

- `investigation-form.mjs`: the facts `F1` to `F9` and the row and rule labels (`investigation-form-check.mjs`). The header of the file defines the facts.
- `monitoring-form.mjs:58`: `AC14` (`monitoring-form.test.mjs`).
- `learning-form.mjs`: `R1`, `R3`, `R5`, `e3`, `e20`; `inbox-form.mjs`: `R6`; `spending-form.mjs`: `R7`.

**Code, not changed:**

- The identifier `S02_ROUTES` (`src/smi_review/configuration/sources.py`, 3 lines).
- Identifiers and strings with a screen name: `A1_REASONS`, `D1_REASONS`, `K1_REASONS`, `M1_REASONS`, `M2_REASONS`, `P1_REASONS`, `S1_REASONS`, `m1_fault` and the like, `a1_value_unreadable`, `k1_value_unreadable`, `p1:packet:`, `d1:configure:`, `d1:activation:`.
- The row names `C1` to `C10` that `inbox-form.mjs` and `spending-form.mjs` return as values, and the comments that explain them.

**Names that are not history:** the routes, commands and screens that `docs/` defines (for example `R1` to `R19`, `AC1` to `AC3`, `MR1`, screen `M1`), the import contracts `I1` to `I12` of `pyproject.toml`, and names of test files such as `tests/test_s26_parity.py`.

No digest or golden file demanded that a comment stay.

## For the next ticket

1. `tests/test_s29_docs.py::test_e162_each_strong_sentence_of_s29_is_in_the_read_list` compares each sentence with "never", "every" or "always" with commit `60598d0d`. At BASE its list is equal. Now it finds 30 more sentences in 11 `AGENTS.md` files, because a ticket name left each of them. To pass, all 30 must get their old text back. I recommend to remove the test: it guards the S29 change, which is complete.
2. The labels above can go when the tests that demand them go.
3. `src/smi_review/AGENTS.md` links to `docs/local-review.md#task-routes-retired-by-s13`. If that heading changes, change the link in the same commit.
4. `check.py --static` with a base before this work stops at the guard until the owner's approval exists or the base is after the merge.
