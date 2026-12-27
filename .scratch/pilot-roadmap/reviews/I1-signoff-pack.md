# I1 sign-off pack (2026-12-27)

1. Result: I1 is ready to close with known limits.
   - I1 is a merge ticket. It delivers no feature and changes no product behavior.
   - The merge has 6 conflicts that git showed and 3 silent conflicts. All are settled. Each fix is a count or a pin, or a merge of two texts.
   - The full serial run has 9,962 passed and 7 failed. The 7 failures are the known Python 3.14 failures. There are 0 errors.
   - No record, no changed-line coverage stage and no review round ran (item 13).
   - No trust entry is installed for I1 (item 9).
2. Owner decision of 2026-12-24: you pre-approved every sign-off. The coordinator uses this pre-approval. This pack tells you what is approved. You can still revoke it.
3. What I1 does and why. Two lines of work grew in parallel. One line holds S27 (progressive acquisition) and S30. The other line (`coord/pilot-roadmap`) holds S22, S23 and S30. I1 joins the two lines into one base, `integration/m1`. All later tickets start from this base. I1 adds no feature. It settles the places where the two lines changed the same text, and it fixes the counts that only the sum of the two lines makes true (for example, 104 database tables).
4. The heads:
   - Branch: `integration/m1` (local, not pushed). It is now part of `coord/pilot-roadmap`. I checked this with `git merge-base --is-ancestor`.
   - Head: `b552ca933045fb33e94901b95754d109acc3104d`. It adds only the report `implementor/I1-report.md` to the tested head.
   - Tested head: `1c2ab255eb92a5f28afba3e2c557e8b3b2ca5c15`.
   - Merge commit: `37aed018885a495988ddbba2e8a0cb6ca7f9e14a`. First parent `ef1bb385` (S27 branch: S27 and S30). Second parent `a2209976` (coord: S22, S23 and S30). Merge base `2f598bf8`.
   - Between the merge commit and the tested head, one commit changes 9 files: `docs/data-model.md` and 8 test files. I checked this with `git diff 37aed018 1c2ab255 --stat`. It changes 21 lines added and 17 removed. No file under `src/` or `tools/` changes.
   - The merge commit itself holds the conflict resolutions, among them `tests/test_s26_client_display.py`.
5. The conflicts that git showed (6 files):

   | File | Resolution |
   |---|---|
   | `.scratch/pilot-roadmap/reviews/S27-constraints.md` | The version of coord, byte for byte. It is newer. |
   | `.scratch/pilot-roadmap/reviews/S29-constraints.md` | The version of coord, byte for byte. |
   | `docs/roadmap.md` | The row "Acquisition" is from S27. The row "Monitoring" is from S22 and S23. Each side changed only its own row. |
   | `src/smi_runtime/AGENTS.md` | One paragraph conflicted. It now names `EngagementAlerts.requested` and `assess` (S23), and `KnowledgeStore.reconcile` and `reconcile_support_runs` (S27). This is a protected path. The ticket names it as a known conflict. |
   | `src/smi_runtime/runtime.py` | Only the module docstring conflicted. It keeps both texts. The S23 engagement step and the fourth S27 maintenance stage are in different hunks. Git merged them. |
   | `tests/test_s26_client_display.py` | Three digests and counts take the sums of both sides (below). |

   - The three sums in `tests/test_s26_client_display.py` (lines 195, 197 and 198 of the merged file):

   | Key | S27 side | S23 side | Merged |
   |---|---|---|---|
   | `STORED_REASONS` | 209 | 210 | 211, digest `6efb90b9…` |
   | `discovery.runtimeReason.` | 418 | 420 | 422, digest `68e58cac…` |
   | `monitoring.storedReason.` | 468 | 470 | 472, digest `0198099c…` |

   - `CONTROVERSY_REASONS` stays at 87. The Implementor proved this: the merged set without `invalid_discovery_checkpoint` (an S27 code) has the exact digest and count of S23. The catalog keys are the union of the two sides. The S27 contract gives the same three sums. I read the merged file and the three merged values match.
   - Check for lost lines: the only added lines of one side that are not in the merged tree are the count lines and the combined `AGENTS.md` paragraph. A file that only one side changed equals that side, except the test files in item 7.
6. The silent conflicts (git showed no conflict, and the merge still breaks a check):
   - Table count. Each side changed `98` to `101` with the same text, so git saw no conflict. The merged code installs 104 tables (98, plus 3 of S23, plus 3 of S27). The Implementor derived this from the real code of the merged tree. The fix is in `docs/data-model.md:27` (`all 101 installed tables` becomes `all 104 installed tables`) and in 10 test lines (item 7).
   - `tests/test_s22_docs.py` pins `docs/development.md` to its S22 text. It permits only the S23 insertions. S27 changes two texts in the row `runtime.maintenance`. See item 8.
   - `tests/test_s27_signoff_checks.py` compares the client codes with the digests of the S27 base. The merged tree also has the S23 codes. The three base values are now the S23 values.
   - The Implementor compared these values with the merged code and found they need no change: M1 route count (16), `M1_REASONS` (54), `/monitoring/` pattern count (23), the runtime component list, the live-page package set, the callers of the task read (10), the code-word lists of `tests/client/tasks.test.mjs`, and the section headings of the table dictionary.
7. The edited existing tests. The ticket allows an edit of an existing test only to settle a merge conflict, or a count or pin that the merge changes. No assertion was removed. Lines are the lines at `1c2ab255`. Is a check weaker: no in every row.

   | File and lines | Old | New | Why | Weaker? |
   |---|---|---|---|---|
   | `tests/test_conversation_docs.py:41` | `len(installed) == 101` | `len(installed) == 104` | Table count of the merged tree | No |
   | `tests/test_graph_pages.py:1268` | `all 101 installed tables` | `all 104 installed tables` | Same | No |
   | `tests/test_graph_pages.py:1836` | `len(installed) == 101` | `len(installed) == 104` | Same | No |
   | `tests/test_s20_docs.py:140` | `len(installed) == 101` | `len(installed) == 104` | Same | No |
   | `tests/test_s21_docs.py:96` | `all 101 installed tables` | `all 104 installed tables` | Same | No |
   | `tests/test_s22_docs.py:100` (comment) | `101 installed tables (S23 adds three)` | `104 installed tables (S23 and S27 add three each)` | The comment follows the number | No |
   | `tests/test_s22_docs.py:103` | `== 101` and `all 101 installed tables` | `== 104` and `all 104 installed tables` | Same count | No |
   | `tests/test_s23_engagement_docs.py:124` | `found == '101'` | `found == '104'` | Same count | No |
   | `tests/test_s23_engagement_docs.py:128` | `all 101 installed tables` | `all 104 installed tables` | Same count | No |
   | `tests/test_s27_docs.py:102` | `all 101 installed tables` | `all 104 installed tables` | Same count | No |
   | `tests/test_s26_client_display.py:195, 197, 198` (in the merge commit) | S27 and S23 digests and counts | The three sums (item 5) | Merge conflict | No. The counts only grow, and each side keeps its codes |
   | `tests/test_s22_docs.py:234-236, 264-265, 267` | See item 8 | See item 8 | S27 changes two texts of the pinned document | No (item 8) |
   | `tests/test_s27_signoff_checks.py:125-128` | Digests and counts of the S27 base: 208, 416, 466 (`e97aef67…`, `29d3da40…`, `a9ad722f…`). Comment: `at the S27 base` | The S23 values: 210, 420, 470 (`3e47ca3b…`, `084e3c1d…`, `6597d288…`). Comment: `without S27: the S23 values, because the merged tree (I1) holds S23` | The "base" of this test is the tree without S27. In the merged tree, that tree holds S23. The test still proves that S27 adds only its own code. | No |

   - The S23 values in the last row are the values that S23 pinned in `tests/test_s26_client_display.py`. They are the same as the S23 side in item 5.
   - One document edit: `docs/data-model.md:27`, `all 101 installed tables` becomes `all 104 installed tables`. The count is the number of installed tables, so the change matches the code.
8. The permitted S27 text in `docs/development.md` (`tests/test_s22_docs.py:234-236, 264-265, 267`). This edit is more than a number. Read it first.
   - What the test does. S22 made `docs/development.md` a pinned document: the test compares the file with its S22 text. S23-D9 then allowed two named insertions. The test removes them, and the rest must equal the pinned text byte for byte.
   - What S27 did. S27 changes two texts in the row `runtime.maintenance` of that document. This is a result of the fourth maintenance stage of S27. This is the change in the merged file (line 352):
     - `Each of the three maintenance stages has` becomes `Each of the four maintenance stages has`.
     - ``up to 3 × `max_items` items`` becomes ``up to 4 × `max_items` items``.
   - What I1 changed in the test.
     - Lines 234 to 236: a new constant `S27_DEVELOPMENT_CHANGES` with a comment. It holds the two pairs of texts above, each as (S27 text, pinned text).
     - Lines 264 and 265 (comment). Old: `Only the two S23 insertions of the engagement component may differ.` New: `Only the two S23 insertions of the engagement component and the two S27 texts of the maintenance row may differ.`
     - Line 267. Old: `for inserted, base_text in S23_DEVELOPMENT_INSERTIONS:` New: `for inserted, base_text in (*S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES):`
   - Why it is not weaker. The method is the same as S23-D9. Each of the four texts must occur exactly one time. After the swap back, the document must equal the pinned document. Thus no other byte of the document can change. The permitted set grows by exactly the two texts that S27 owns. A third change in the document still fails the test. The test cannot permit more than these two texts.
   - What you accept. You accept that the pinned document may differ from its S22 text in these two named texts, and only in these.
9. The guard note.
   - `uv run --locked python tools/check.py --static` exits with code 1. It stops at the guard. It reports 19 findings: 10 `TEST_CHANGE` and 9 `ASSERTION_CHANGE`. All findings are the count and pin edits of items 7 and 8. There is no `PROTECTED_CHANGE` and no `PARAMETER_CHANGE` finding. The Implementor ran this command and reported the numbers. I did not rerun it.
   - You approve these 19 findings by approving this pack. There is no approval commit and no manifest for I1. The coordinator decided that a merge ticket needs no record and no guard approval.
   - No trust entry is installed for I1. The coordinator installs nothing in `.git/h1-trust/context.json` for I1.
   - Later tickets use the I1 head `b552ca93` as the guard base. At this base, the 19 findings are not new. A ticket with a base from before I1 would find them again.
   - The protected path `src/smi_runtime/AGENTS.md` changed in the merge (item 5). The merged paragraph is the union of the S23 text and the S27 text. The merge adds no new rule to it.
10. Test evidence. All results are for the tested head `1c2ab255`, Python 3.14.9. The Implementor ran each test through the managed wrapper.
    - Full serial run: 9,962 passed, 7 failed, 0 errors, 0 skipped. It took 11,216.85 s (3 h 07 min). No database connection was lost. `test_e12_e19`, `test_b3_r15` and `test_r52` passed. Run ID `implementor-20261227130647-60761`.
    - The 7 failures are the known Python 3.14 failures:
      - `test_graph_pages.py`: 2 (`test_e16_…[depth_10000]` and `test_e53_e57_…[depth_10000-knowledge_query_results-coverage]`).
      - `test_task_status.py`: 4 (`test_e71_…` with depth 10000: one for a coverage value, three for `publication_support`, `phases` and `resumed_by`).
      - `test_role_worktrees_round3.py`: 1 (`test_composed_and_derived_long_paths_keep_unsupported_path[status]`).
    - Rerun of these three files, each alone: the same 7 failures, 410 passed (178, 113 and 119). The runs are `implementor-20261227161413-77052`, `…162544-78369` and `…162702-86030`.
    - Focused runs, all passed:

      | Set | Passed |
      |---|---|
      | Docs, count pins, runtime and registries (28 files) | 1,272 |
      | S19 | 208 |
      | S20 | 622 |
      | S21 | 209 |
      | S22 | 376 |
      | S23 | 465 |
      | S30 | 372 |
      | S26 (14 files, each alone, serial) | 353 |
      | S27 (9 files, each alone, serial) | 533 |

    - The first runs of S26 and S27 used 2 processes. They lost database connections on port 6543 (S26: 191 errors; S27: 4 failures and 343 errors). One failure is a 503 answer in `test_t7_…[text]`, in the same block of lost connections. The Implementor infers the same cause. The second runs, each file alone, passed.
    - The second-run totals are smaller than the first-run totals (353 and 354 for S26, 533 and 537 for S27). The Implementor infers that pytest counts a teardown error as a second result of one test. This is an inference.
    - Node client tests: 43 files, 1,017 passed, 0 failed, 0 cancelled, 0 skipped. The Implementor ran them in four groups on the merge commit `37aed018`. The commit after it changes no client file and no Node test. One group (`schedule-form.test.mjs`, 120 tests) started in the managed worktree. The Implementor changed the branch of that worktree during the run. The test and the client files that it loads are the same on both branches.
    - Static checks (each stage as a separate command, because the guard stops the combined command):

      | Check | Result |
      |---|---|
      | `tools/check.py --static` | Exit 1 at the guard, 19 findings (item 9). Later stages do not run in this command. |
      | ruff on `src`, `tests` and `tools` | Passed |
      | mypy on the changed files | 20 files against `ef1bb385`, 15 files against `a2209976`, no issues |
      | Import contracts | 11 kept, 0 broken |
      | Docs (links, ERD, symlinks, freshness) | Passed |
      | Client catalogs | Passed. 4,551 keys in each language, 1,688 references |

11. No new test and no new defect. The Implementor found no defect that the merge causes. It wrote no new test. The ticket allows a new test only for a merge-specific defect.
12. Method note and a follow-up for the coordinator.
    - The managed tool accepts the managed worktree only on the branch `integration/pilot-roadmap`. On `integration/m1` it returns `drift`, and no test starts. The Implementor put the managed worktree back on `integration/pilot-roadmap` (`ef1bb385`). It checked out `integration/m1` in a temporary worktree, and the managed wrapper started each database command there, as in the S30 and S27 records. The field `source_sha` in each managed `result.json` is therefore `ef1bb385`, not the tested head. The Implementor read the head of the temporary worktree just before the full run and again after it. It was `1c2ab255` both times, and the worktree was clean after the run. The temporary worktree is removed.
    - Follow-up. Before the next ticket starts from the merged base, move `integration/pilot-roadmap` to `integration/m1` (a fast-forward), or change the branch rule of the managed tool.
13. NOT verified.
    - No recorder. The product recorder did not run. A merge ticket has no guard base.
    - No changed-line coverage stage.
    - No review round. No reviewer read the merge. The only reader is the Implementor, and this pack reads the report and Git.
    - Merge code only. I1 tests the merge. The S22, S23, S27 and S30 features have their own sign-offs. I1 does not retest them in depth.
    - No holdout rerun on the merged head. The holdout tests of S22, S23 and S27 ran on their own branches.
    - The source SHA of the managed results is `ef1bb385` (item 12). The test evidence rests on the Implementor's reading of the head of the temporary worktree.
    - I ran no test and no guard. I read the report, the result file, the ticket and Git. I checked these facts in Git: the four SHAs, the parents of the merge commit, the 9 files and the line numbers of the edits between `37aed018` and `1c2ab255`, the three merged values in `tests/test_s26_client_display.py`, the text of the new test code at lines 234 to 236, 264, 265 and 267, the text of line 352 of `docs/development.md`, and that `b552ca93` is part of `coord/pilot-roadmap`. The counts of tests, findings and static checks come from the Implementor.
    - I did not verify the claim "the merge changes no product behavior" line by line. I did not diff the merged `src/` tree against each parent.
    - No real browser run. No live provider request. No readiness claim.
    - I did not open `.env`, any secret file or the trust store.
14. Known issues and limits carried over. The 7 Python 3.14 failures stay. They are known from earlier tickets (S18 to S27), and the rerun shows the same 7. Lost database connections under load (port 6543) stay, with the flaky `test_e12_e19`. The first S26 and S27 runs show this. S27 has its own known issue F1 (see `reviews/S27-signoff-pack.md`). I1 does not change it.
15. What you can do now: nothing is required. The coordinator uses your pre-approval. To object, say so before the next ticket starts from `b552ca93`.
16. Recommendation: APPROVE I1 for close. It joins S22, S23, S27 and S30 in one base. It edits 9 existing test files in 13 places, all of them count or pin edits. The 19 guard findings and the one non-numeric edit (`tests/test_s22_docs.py:234-236, 264-265, 267`) are the ones you approve. Later tickets use `b552ca93` as the guard base. No trust entry is installed.
