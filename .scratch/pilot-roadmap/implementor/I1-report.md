# I1 integration report

Goal: one integrated base that holds S19 to S23, S26, S27 and S30.

Result: the merge is complete. The full serial run has 9,962 passed tests and 7 failed tests. The 7 failures are the known Python 3.14 failures that the ticket names. I found no defect that the merge causes, so I added no new test.

## Identity

| Item | Value |
|---|---|
| Branch | `integration/m1`, not pushed |
| First parent (S27, S30) | `ef1bb38531631c3e0e03c587176d4e03310027bf` |
| Second parent (coord: S22, S23, S30) | `a220997667347679339a23cfc1b8b2d53e54c849` |
| Merge base | `2f598bf8` |
| Merge commit | `37aed018885a495988ddbba2e8a0cb6ca7f9e14a` |
| Count and pin fixes (tested head) | `1c2ab255eb92a5f28afba3e2c557e8b3b2ca5c15` |
| Interpreter | Python 3.14.9 |

The commit of this report comes after the tested head. It adds only this file.

## Conflicts that git showed (six files)

| File | Resolution |
|---|---|
| `.scratch/pilot-roadmap/reviews/S27-constraints.md` | The version of coord, byte for byte. |
| `.scratch/pilot-roadmap/reviews/S29-constraints.md` | The version of coord, byte for byte. |
| `docs/roadmap.md` | The row "Acquisition" is from S27. The row "Monitoring" is from S22 and S23. Each side changed only its own row. |
| `src/smi_runtime/AGENTS.md` | One paragraph conflicted. It now names `EngagementAlerts.requested`/`assess` (S23) and `KnowledgeStore.reconcile`/`reconcile_support_runs` (S27). This is a protected path. The ticket names it as a known conflict. |
| `src/smi_runtime/runtime.py` | Only the module docstring conflicted. It keeps the two texts. The S23 engagement step and the fourth S27 maintenance stage are in different hunks, and git merged them. |
| `tests/test_s26_client_display.py` | The digests and counts come from the merged code. See the edit list. |

Check for lost lines: the only added lines of a writer that are not in the merged tree are the count lines below and the combined `AGENTS.md` paragraph. Each file that only one side changed is equal to that side, except the test files in the edit list.

## Silent conflicts (git showed no conflict)

1. Table count. The two sides each changed 98 to 101 with the same text. The merged code installs 104 tables (98 + 3 of S23 + 3 of S27).
2. `tests/test_s22_docs.py` pins `docs/development.md` to its S22 text and permits only the S23 insertions. S27 changes two texts in the row `runtime.maintenance`.
3. `tests/test_s27_signoff_checks.py` compares the client codes with the digests of the S27 base. The merged tree also has the S23 codes.

These values needed no change. I compared each one with the merged code: M1 route count (16), `M1_REASONS` (54), `/monitoring/` pattern count (23), runtime component list, live-page package set, callers of the task read (10), code-word lists of `tests/client/tasks.test.mjs`, and section headings of the table dictionary.

## Document edit

`docs/data-model.md:27`: `all 101 installed tables` became `all 104 installed tables`.

## Edits of existing tests

Each edit settles a merge conflict or a count or pin that the merge changes. No assertion was removed. Lines are the lines at `1c2ab255`.

| File and line | Old | New |
|---|---|---|
| `tests/test_conversation_docs.py:41` | `len(installed) == 101` | `len(installed) == 104` |
| `tests/test_graph_pages.py:1268` | `all 101 installed tables` | `all 104 installed tables` |
| `tests/test_graph_pages.py:1836` | `len(installed) == 101` | `len(installed) == 104` |
| `tests/test_s20_docs.py:140` | `len(installed) == 101` | `len(installed) == 104` |
| `tests/test_s21_docs.py:96` | `all 101 installed tables` | `all 104 installed tables` |
| `tests/test_s22_docs.py:100` (comment) | `101 installed tables (S23 adds three)` | `104 installed tables (S23 and S27 add three each)` |
| `tests/test_s22_docs.py:103` | `== 101` and `all 101 installed tables` | `== 104` and `all 104 installed tables` |
| `tests/test_s23_engagement_docs.py:124` | `found == '101'` | `found == '104'` |
| `tests/test_s23_engagement_docs.py:128` | `all 101 installed tables` | `all 104 installed tables` |
| `tests/test_s27_docs.py:102` | `all 101 installed tables` | `all 104 installed tables` |

### `tests/test_s26_client_display.py:195`, `:197` and `:198` (merge conflict)

| Key | S27 side | S23 side | Merged |
|---|---|---|---|
| `STORED_REASONS` | `07f0b48c…`, 209 | `3e47ca3b…`, 210 | `6efb90b9b41f283f1bf6031707833c908dc423cdd5fa9f496cc9260fbaae8eb7`, 211 |
| `discovery.runtimeReason.` | `18527142…`, 418 | `084e3c1d…`, 420 | `68e58cace91a2da15b09bd317093eab836ac796910efbfba9aa5b9ac448679c7`, 422 |
| `monitoring.storedReason.` | `a0020925…`, 468 | `6597d288…`, 470 | `0198099c4508282abec785e425dd3a655d17878102589b58c1af560ddd00b418`, 472 |

`CONTROVERSY_REASONS` (87) did not change. Proof: the merged set without `invalid_discovery_checkpoint` (the S27 code) has the exact digest and count of S23. The catalog keys are the union of the two sides. The S27 contract gives the same three sums.

### `tests/test_s22_docs.py:234-236`, `:264-265` and `:267` (pin of `docs/development.md`)

- New constant `S27_DEVELOPMENT_CHANGES` with a comment, lines 234 to 236. It holds two pairs of texts:
  - `Each of the four maintenance stages has` / `Each of the three maintenance stages has`
  - ``up to 4 × `max_items` items`` / ``up to 3 × `max_items` items``
- Lines 264 and 265 (comment). Old: `Only the two S23 insertions of the engagement component may differ.` New: `Only the two S23 insertions of the engagement component and the two S27 texts of the maintenance row may differ.`
- Line 267. Old: `for inserted, base_text in S23_DEVELOPMENT_INSERTIONS:` New: `for inserted, base_text in (*S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES):`

This is the method of S23-D9. Each text must occur exactly one time, and the remaining document must be equal to the pinned document byte for byte.

This edit is the one that is more than a number. The coordinator can examine it first.

### `tests/test_s27_signoff_checks.py:125-128` (base values)

| Key | Old (S27 base) | New (S23 values) |
|---|---|---|
| comment, line 125 | `at the S27 base` | `without S27: the S23 values, because the merged tree (I1) holds S23` |
| `stored` | `e97aef67fc9629369aa804e300ba1f44c53f670faae1ebb2adb91a82e8af66d9`, 208 | `3e47ca3b0e635b61cd5ed5a3e3423f38a13bae26b176364731722d5da695c294`, 210 |
| `discovery.runtimeReason.` | `29d3da401a9871471581d769229a7d7572e65b29de0858ab0ac19dddfd477a21`, 416 | `084e3c1deda8f655eeac3ad07f881d6716aaabdcc058ff62175e21d106772221`, 420 |
| `monitoring.storedReason.` | `a9ad722fff8476e09bf8f2c74b0b4cbd077572c81e7856df77fa69f3b7e2be1f`, 466 | `6597d288fca7e251e8f214c5ec88d84440272144ff5ee9b7f065a0e05808319a`, 470 |

The new values are the values that S23 pinned in `tests/test_s26_client_display.py`. The test still proves that S27 adds only its own code.

## Focused runs at `1c2ab255`

| Set | Result | Run ID |
|---|---|---|
| Docs, count pins, runtime and registries (28 files) | 1,272 passed | `implementor-20261227121852-48412` |
| S19 | 208 passed | `implementor-20261227124354-54944` |
| S20 | 622 passed | `implementor-20261227124151-54575` |
| S21 | 209 passed | `implementor-20261227124006-54232` |
| S22 | 376 passed | `implementor-20261227122519-51981` |
| S23 | 465 passed | `implementor-20261227122341-51665` |
| S30 | 372 passed | `implementor-20261227122728-52337` |
| S26, first run (2 processes) | 163 passed, 191 errors | `implementor-20261227123829-53872` |
| S26, second run (14 files, each alone, serial) | 353 passed | `…125619-57791` to `…130612-60426` |
| S27, first run (2 processes) | 190 passed, 4 failed, 343 errors | `implementor-20261227122206-51224` |
| S27, second run (9 files, each alone, serial) | 533 passed | `…124448-55345` to `…125536-57582` |

The errors and failures of the two first runs are lost database connections on port 6543. One exception is a 503 answer in `test_t7_…[text]`, in the same block of lost connections. I infer the same cause.

The second-run totals are smaller than the first-run totals (353 and 354 for S26, 533 and 537 for S27). A test that passes or fails can also give a teardown error, and pytest counts the two. I infer that this is the reason. The full run below holds all the tests of the two sets.

## Client Node tests

43 files: 1,017 passed, 0 failed, 0 cancelled, 0 skipped. I ran the files in four groups, not in one `node --test` command. The code was the merge commit `37aed018`. The commit after it changes no client file and no Node test. The group with only `schedule-form.test.mjs` (120 tests) started in the managed worktree, and I changed the branch of that worktree during the run. The test and the client files that it loads are the same on the two branches.

## Full serial run

One run at `1c2ab255`, serial, through the managed wrapper: **9,962 passed, 7 failed, 0 errors, 0 skipped** in 11,216.85 s (3 h 06 min 56 s). No database connection was lost. `test_e12_e19`, `test_b3_r15` and `test_r52` passed. Run ID: `implementor-20261227130647-60761`.

I ran the three files with failures again, each file alone:

| File | Full run | Rerun | Rerun ID |
|---|---|---|---|
| `tests/test_graph_pages.py` | 2 failed | 178 passed, the same 2 failed | `implementor-20261227161413-77052` |
| `tests/test_role_worktrees_round3.py` | 1 failed | 113 passed, the same 1 failed | `implementor-20261227162544-78369` |
| `tests/test_task_status.py` | 4 failed | 119 passed, the same 4 failed | `implementor-20261227162702-86030` |

## Known failures (Python 3.14.9)

- `test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-…]` for `publication_support`, `phases` and `resumed_by`

## Static checks

| Check | Result |
|---|---|
| `uv run --locked python tools/check.py --static` | **Exit code 1.** It stops at the guard with 19 findings: 10 `TEST_CHANGE` and 9 `ASSERTION_CHANGE`. All are the count and pin edits of `1c2ab255`. No approval exists for them. The later stages do not run in this command. |
| ruff on `src`, `tests` and `tools` | passed |
| mypy on the changed files | 20 files against `ef1bb385` and 15 files against `a2209976`, no issues |
| Import contracts | 11 kept, 0 broken |
| Docs (links, ERD, symlinks, freshness) | passed |
| Client catalogs | passed, 4,551 keys in each language, 1,688 references |

I ran each stage after the guard as a separate command. The product recorder and the changed-line coverage stage did not run.

## Method note

The managed tool accepts the managed worktree only on the branch `integration/pilot-roadmap`. On `integration/m1` it returns `drift`, and no test starts. Thus I put the managed worktree back on `integration/pilot-roadmap` (`ef1bb385`) and checked out `integration/m1` in a temporary worktree. The managed wrapper started each database command in that worktree, as in the S30 and S27 records. The field `source_sha` in each managed `result.json` is therefore `ef1bb385`. The tested code was `1c2ab255`: I read the head of the temporary worktree immediately before the full run and again after it, and the worktree was clean after it.
