# S12 gate fix 1 report

Goal: fix the product defect and the missing bound that the independent acceptance tests found, and correct the stale contract text. One request ID must name one command. Command heads must stay safe integers for the client.

- Base of this round: `c6f5238` (after `git merge --ff-only coord/pilot-roadmap`). Ticket base: `5460afeec3b5c26901d48767cdc8d208e706d04f`. Final head: `0c9c029`.
- Constraints applied: `reviews/S12-constraints.md` S12-GC1 to S12-GC4.
- Lessons applied: IMPLEM-011 (one total boundary: every executor calls `_own_request` over one workspace read), IMPLEM-019 (sibling commands R1–R8 and a second campaign), IMPLEM-014 (docs and AGENTS.md in the same change), IMPLEM-021 (the head bound reuses `MAX_READABLE_COUNT`), IMPLEM-001 (the full suite reruns every earlier test), IMPLEM-017 (each new row has a named test), IMPLEM-022 (literal expected values and a near-miss control in each test).

## GF1: one request ID names one command (AC2)

- Test commit: `f3f569a test(S12): failing regression for GF1` (`tests/test_decisions_request_identity.py`).
- Fix commits:
  - `f9d33c2 fix(S12): one request ID names one command, R5 method and campaign (GF1)`
  - `0c9c029 fix(S12): read request records through smi_tasks.campaign_request_records (GF1)`
- Docs: `2af6ffc docs(S12): one request ID per command and the safe-integer head bound (GF1, GF2)`.

Cause: each owner keeps request IDs in its own table, keyed by campaign (`campaign_briefs`, `campaign_criteria_interpretations`, `comparison_drafts`, `shortlist_revisions`, `campaign_ranking_assessments`), by workspace (`campaigns`) or in the task-owned `campaign_regeneration_requests`. A deterministic R5 records its ID in `shortlist_revisions`, and a ranked R5 records its ID in `campaign_ranking_assessments`. So the other method found no earlier record and continued to the head check (stale heads: `shortlist_version_conflict`) or saved a new shortlist (current heads). In that second case, `recommend_with_disposition` reported `duplicate`, because it treated a record in either method namespace as a replay.

Fix:
- `smi_campaigns.reads.request_records(store, request_id)`: every `(kind, campaign_id)` of the workspace that holds the ID, over the six campaign tables. It is one literal SQL statement.
- `smi_tasks.campaign_request_records(campaigns, tasks, request_id)`: those records plus `('regeneration', None)` for a regeneration request.
- `Commands._own_request(request_id, reason, kinds, campaign_id)` runs first in each executor, before any head check, owner call or model call. A record of another kind, or of another campaign, gives 409 `conflict` with the reason of the command sent. The owner still decides a replay or a changed body of its own record.
- `recommend_with_disposition` reports a replay only for a record of the same method.
- The read does not go through the `recommendations` object, so a replaced owner (the E35 test double) still gets its own fault mapping. The first focused run after `f9d33c2` found that E35 regression (503 `unknown-external-response` instead of `same-read`). `0c9c029` fixed it.

Instances found by the class check (each has a test in `tests/test_decisions_request_identity.py`):

| Command sent | Earlier record of the same ID | Reason | Test |
|---|---|---|---|
| R5 `ranked` | R5 `deterministic`, stale and current heads | `ranking_request_conflict` | `test_gf1_r5_same_request_with_a_changed_method_is_a_request_conflict[*-deterministic-ranked-*]` |
| R5 `deterministic` | R5 `ranked`, stale and current heads | `shortlist_request_conflict` | `test_gf1_r5_same_request_with_a_changed_method_is_a_request_conflict[*-ranked-deterministic-*]` |
| R1 | R4 | `campaign_request_conflict` | `test_gf1_r1_with_a_request_id_of_a_comparison_is_a_campaign_request_conflict` |
| R2 | R4 | `campaign_request_conflict` | `test_gf1_r2_with_a_request_id_of_a_comparison_is_a_campaign_request_conflict` |
| R3 | R4 | `criteria_interpretation_request_conflict` | `test_gf1_r3_with_a_request_id_of_a_comparison_is_an_interpretation_request_conflict` |
| R4 | R5 | `comparison_request_conflict` | `test_gf1_r4_with_a_request_id_of_a_shortlist_is_a_comparison_request_conflict` |
| R5 (both methods) | R4 | `shortlist_request_conflict` / `ranking_request_conflict` | `test_gf1_r5_with_a_request_id_of_a_comparison_is_a_request_conflict` |
| R6 | R4 | `shortlist_request_conflict` | `test_gf1_r6_with_a_request_id_of_a_comparison_is_a_shortlist_request_conflict` |
| R7 | R5 | `shortlist_request_conflict` | `test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict` |
| R8 | R4 | `campaign_regeneration_request_conflict` | `test_gf1_r8_with_a_request_id_of_a_comparison_is_a_regeneration_request_conflict` |
| R5 | R8 | `shortlist_request_conflict` | `test_gf1_r5_with_a_request_id_of_a_regeneration_is_a_shortlist_request_conflict` |
| R2, R3, R4, R5 (both), R6 in campaign B | the same command in campaign A | the reason of the command | `test_gf1_the_same_request_id_in_a_second_campaign_is_a_request_conflict[r2,r3,r4,r5-deterministic,r5-ranked,r6]` |
| Control: R5 same method, same body | R5 | 200 `duplicate`, no new row, no model call | `test_gf1_r5_same_request_and_same_method_stays_a_duplicate[deterministic,ranked]` |

Each refusal test checks that the full database snapshot does not change and that the model transport has no new call. Each one has a control: the same command with a new request ID succeeds. R1 and R8 were already keyed by workspace in their owners. Reuse across campaigns of those two commands therefore already gave the owner conflict. R7 records no request. Any record of its ID belongs to another command, so R7 refuses it with `shortlist_request_conflict`.

## GF2: heads above the safe-integer bound (S12-GC1)

- Test commit: `813e560 test(S12): failing regression for GF2`.
- Fix commit: `336ae77 fix(S12): a command head above 9,007,199,254,740,991 is 400 invalid_request (GF2, S12-GC1)`.
- Fix: `commands._head` accepts only an integer from its minimum (1 for a brief head, 0 for a shortlist head) to `MAX_READABLE_COUNT` (9,007,199,254,740,991). Every command head goes through `_head`: R2, R3, R4, R6, and both heads of R5 and R8.

Instances (tests in `tests/test_decisions_request_identity.py`):
- R2, R3, R4, R5 `brief_version`, R5 `shortlist_version`, R6 with 9,007,199,254,740,992 and 10^20: 400 `invalid_request`, snapshot unchanged. Test: `test_gf2_each_head_above_the_safe_integer_bound_is_400_and_writes_nothing[safe-plus-one,ten-to-twenty]`.
- The same six heads at 9,007,199,254,740,991: 409 with `expected_head` 9007199254740991 and the integer `current_head`. Test: `test_gf2_a_head_at_the_safe_integer_bound_is_a_stale_head_with_integer_heads`.
- R8 `brief_version` and `shortlist_version`: the same rules. Test: `test_gf2_r8_heads_above_the_bound_are_400_and_at_the_bound_are_stale[brief_version,shortlist_version]`.
- R7 head must stay null. Test: `test_gf2_r7_head_must_stay_null`. This test passed before the fix.

Class check of other echoed integers:
- R10 and R11 version cursors are at most 2,147,483,647 (`history.page_query`).
- The R13 cursor is a position from 0 to 99, and every `limit` is at most 50.
- Path values are UUIDs, and no body field other than a head is an integer.
- Receipts echo stored versions only.
- No other instance was found.

Docs: `docs/local-review.md`, `docs/campaigns.md` (decision route limits) and `src/smi_review/AGENTS.md` state the bound.

## GF3: contract text

Commit `4646008 chore(scratch): S12 contract amendments for gate fix 1 (GC1-GC4, E13, E18, E66, E69, new E75-E76)`. The changes are listed in `implementor/S12-plan-notes.md` under "Gate fix 1".

- (a) AC7: `source_coverage` equals `data.coverage`, with the retrieval bound fields under `retrieval` (S12-GC2). The code already did this (`tests/test_decisions_governed.py:124`, `tests/test_decisions_governed_shortlist.py:98`).
- (b) AC4: the R8 receipt has five keys, and the fifth is `disposition`, in the same shape as in R5 and R7 (S12-GC3). The code already did this.
- (c) AC9: the action name `retry_discovery_admission` is in `allowed_actions`, and the R7 path is in `data.links.retry_discovery_admission`. This is true for the R5, R7 and R8 results (`tests/test_decisions_commands.py:458`). The R14 read has the action name only, as the AC1 table states (S12-GC4). See the open point.
- (d) AC2 and E18: the head bound and the 400 (S12-GC1). AC2 also states the GF1 rule.
- (e) E66: rewritten to a SQL tamper of the stored generated label (2,001 code points, cut to 2,000), with a legal 500-code-point label as the control. New test: `tests/test_decisions_history.py::test_e66_tampered_generated_label_of_2001_is_cut_to_2000_and_a_legal_500_label_is_whole`.
- (f) E13 and E69: the S07 query has `member_limit` 100 in total, so 100 real candidates have 1 member each. The 3-member case is 33 accounts. The E69 worst case keeps its SQL tamper for the byte bound only. New tests in `tests/test_decisions_governed_bounds.py`:
  - `test_e13_thirty_three_accounts_with_three_members_each_fit_one_mebibyte`;
  - `test_e69_thirty_three_accounts_with_three_members_page_within_one_mebibyte` (pages of 23 and 10);
  - `test_e69_one_hundred_real_candidates_have_one_member_each`.
  Test commit: `09ce523`.
- New rows: E75 (GF1, R5 method) and E76 (GF1, across commands and campaigns). E49 now covers E01–E76. The contract has 76 rows.

## Failing, then passing

- Before the fixes, `tests/test_decisions_request_identity.py` at `813e560` (run `implementor-20261207162950-95700`): 24 failed, 4 passed. The 4 that passed are controls: the same-method duplicate (2 methods), the head at the bound (409 with integer heads) and the R7 null head. Failure causes:
  - stale heads: `shortlist_version_conflict` instead of the request conflict;
  - current heads: 200 with `duplicate` or a new record;
  - each cross-command and cross-campaign reuse: 200 with a new record;
  - each head above the bound: 409 instead of 400.
- After `336ae77` (run `implementor-20261207163205-98610`): 28 passed.
- All S12 test files after `336ae77` (run `implementor-20261207163651-4796`): 267 passed, 1 failed (`test_e35_unlisted_owner_code_is_unavailable_with_reason_null`, a regression of `f9d33c2`).
- After `0c9c029` (run `implementor-20261207165126-24801`): `test_decisions_request_identity.py`, `test_decisions_commands.py`, `test_decisions_history.py` and `test_decisions_governed_bounds.py` 148 passed.

## Existing tests and protected paths

- No existing test, helper or fixture changed in this round. The changed test files are new S12 files: `tests/test_decisions_request_identity.py` (new), `tests/test_decisions_history.py` and `tests/test_decisions_governed_bounds.py` (both added by S12, not at the base).
- Protected paths changed in this round: `src/smi_review/AGENTS.md`, `src/smi_campaigns/AGENTS.md` and `src/smi_tasks/campaigns/AGENTS.md`, each with its intact `CLAUDE.md` symlink. They are in the same PROTECTED_CHANGE set as in r1.

## Check record

- Run `implementor-20261207165932-32693` at `0c9c029`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/0c9c0293faad-1796630376277237000-4d66ced71916436ebc567b0f46e986ae.json`.
- Exit code 1 (guard stop). `valid: true`, `source_unchanged: true`, and both stages are `not_run`.
- Diagnostics:
  - 5 PROTECTED_CHANGE (the five S12 AGENTS.md files);
  - 48 TEST_CHANGE and 199 ASSERTION_CHANGE, all in the 14 approved files (unchanged from r1).
- Stages after the guard, run one by one at the head:
  - ruff: no findings;
  - mypy: 19 changed files, no issues;
  - import contracts: 11 kept;
  - `tools/check_docs.py`: passes.

## Full suite and Node

Full serial managed run `implementor-20261207165955-33747` at `0c9c029` (one run, no `--parallel`): 5950 passed, 0 failed, 0 errors, in 5118.06 s (1:25:18).

Node (`node --test tests/client/*.test.mjs`) at `0c9c029`: 95 tests, 95 passed, 0 failed.

## Known limits and open points

- GC4 scope: the rule says "the shortlist read" puts the R7 path in `data.links`. The card's facts describe the R5, R7 and R8 results, which have `data.links` today. R14 has only the action name, and its `data` key set is fixed by AC5. I did not add `data.links` to R14. If R14 must carry it, the change is one key in `governed.py`.
- Concurrency: the request check reads before the owner writes. Two first submissions of one new request ID to two different commands at the same moment can both save. Within one owner table, the unique key `(campaign_id, request_id)` still keeps one record.
- `request_records` filters by `request_id` and the workspace, and no index starts with `request_id`. Each command reads the six tables in full. That is acceptable at local-review sizes. A large workspace would need indexes on `request_id`.
