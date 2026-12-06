# S17 correction round 2 report

## Context

- Ticket: `S17-r2-fix` (harness v2.1 section 4.2, full lane, round 2 of at most 3). Generation `1a05a042635841a6b68b635b5f453d4c`. Branch `integration/pilot-roadmap`.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved it from `daf7779` to `b867e1c`. The code head before this round was `29c0fa3`. The code head after this round is `a3f8623`.
- Inputs:
  - `reviews/S17-r2/accepted.md` (C1 only; C2 is a known issue and is not fixed);
  - `reviews/S17-r2/candidates.md` (C1);
  - `answers/S17-r2-ans-decisions.md` (S17-R2-C1, decision (a));
  - `reviews/S17-constraints.md`, with every line applied, including S17-R1-C5 and S17-R2-C1.
- Superseded instruction that was not applied: a separate N for `omitted_oversize`. The Answerer rule replaces it with one shared ID budget.
- Lessons applied (all read from the control checkout):
  - IMPLEM-001: the full suite reruns the rows of the earlier rounds (E01 to E62, GF1 to GF4, R1 C1 to C6) at the new head.
  - IMPLEM-003: every test run and the recorder used the managed wrapper.
  - IMPLEM-011: this is the second correction of one class (the response cap: S17-R1-C5, then S17-R2-C1). See "Step-back note".
  - IMPLEM-014: every docs sentence about the cap changed in this round (`docs/knowledge.md` byte rule and ID-list cap, `docs/local-review.md`). No AGENTS.md sentence states the cap, so no AGENTS.md changed.
  - IMPLEM-017: each changed AC clause and row maps to an assertion (see "Contract edits").
  - IMPLEM-019: the sibling clauses of AC9 also changed. AC6 (unavailable lists) and AC2 (repeated list) now take their share of the same budget.
  - IMPLEM-020: the tests use more IDs than each cap: 4,000 and 2,500 omitted IDs, 500 repeated IDs against a share of 499, and 2,100 seed pairs.
  - IMPLEM-022: the expected IDs come from the identity rule (`sha256` of the identity key) or from literals. `listed_ids(data) == 2500` checks a non-empty set.
- Catalog classes: C2.4 (a bounded result with a count), C2.8 (more items than the cap), C4 (docs and contract sentences), C6.1 (the changed result of E62(d)), C8.2 to C8.4 (literal oracles, non-empty sets, one assertion for each stated value).

## Commits

| Kind | Commit |
|---|---|
| Contract | `48a420a` chore(scratch): S17 contract AC2, AC6-AC9 omitted_oversize cap, page ID budget and row E63 (S17-R2-C1) |
| Test | `d914f43` test(S17): failing regression for S17-R2-C1 |
| Fix | `007a6f9` fix(S17): cap omitted_oversize and share one 2,500-ID budget across the page ID lists (S17-R2-C1) |
| Docs | `a3f8623` docs(S17): the ID-list cap paragraph states the page ID budget, its order and its arithmetic (S17-R2-C1) |

## C1: `omitted_oversize` had no cap

Response: fixed (Answerer decision (a)).

- `src/smi_knowledge/graph/pages.py`:
  - new `ID_BUDGET = 2_500`;
  - new `BUDGET_ORDER`;
  - new `budgeted(lists, used)`, which replaces `_capped`.
- `_result`, which every page kind uses, cuts these lists with `budgeted`: `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids`.
- The IDs in `memberships` use the budget first. A branch page has at most 149 of them (`node_limit` - 1 plus `relationship_limit`), so they are never cut.
- Then each list, in that order, keeps the first IDs of its sorted list: at most 2,000 (`ID_LIST_CAP`, unchanged) and at most what the budget has left.
- `list_truncation` now has five keys: `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_entity_ids` and `unavailable_relationship_ids`. Each is `{count, truncated}`, and `truncated` is true when an ID of the list is not listed.
- `result_statement.evidence.omitted_oversize` keeps the full count.
- The manifest `state` (`issued`, `page_issued`) still holds every oversize ID, so an unlisted oversize ID stays issued.
- Not changed: `api/codes.py`, `MAX_BYTES`, `ITEM_CAP`, the byte-rule order, the client registry and branch traversal.

Byte arithmetic (installed values): one ID takes at most 67 bytes of JSON (a 64-hex ID with quotes and a comma; a seed pair `[n,"uuid"]` takes less). 2,500 IDs take at most 167,500 bytes. Items take at most 786,432 bytes. That makes 953,932 bytes, and 94,644 bytes stay for the other fields and the API envelope.

Order: binding data first (`seed_query_results`), then the items of this page that are not returned (`omitted_oversize`), then IDs that earlier pages issued (`repeated_entity_ids`), then the `unavailable_ids` of a restart.

Tests (all in `tests/test_graph_pages.py`):
- `test_r2_c1_seed_omitted_oversize_ids_fit_the_api_response_cap` (the accepted reproduction; real producers only). The 8 observations each have an admitted 800,000-character coverage, and 1 older observation has a 784,000-character caption. It uses `GraphScope(member_limit=9, entity_limit=1, kinds=('content',))`, with an HTTP seed page at `byte_limit` 4,096, the default and 786,432. Expected: HTTP 200, at most 1,048,576 bytes, `nodes == [near]`, `omitted_oversize` = the first 2,000 of the 4,000 sorted IDs, `{4000, true}`, `evidence.omitted_oversize == 4000`, and `seed_query_results` `{1, false}`.
- `test_r2_c1_worst_seed_page_fits_at_every_byte_limit`: a full budget, with 1 seed pair, 2,000 of 2,500 omitted IDs and 499 of 500 repeated IDs, beside the near-cap item on ordinal 1, at the same three byte limits. `listed_ids(data) == 2500`.
- `test_r2_c1_id_budget_fills_in_the_documented_order`: the rule on literal lists (100 membership IDs, 2,100 seed pairs, 2 omitted, 1 repeated, 600 unavailable entity IDs and 1 unavailable relationship ID), with the exact five `list_truncation` entries. A branch page with more than 2,000 seed ordinals needs more than 2,000 seed-page calls, so this case is tested on literals.
- `test_c5_branch_restart_caps_both_unavailable_lists` (E62(d), changed; see "Existing-test edits"): `seed_query_results` has 1 pair, and `relationship_ids` = the first 499 of the 10,001 IDs.

Failing and passing output (`implementor/S17-r2-fix-evidence/`):

| Log | Run | Result |
|---|---|---|
| `c1-before.log` | `implementor-20261206232453-2218`, at `b867e1c` plus the uncommitted tests (the same tests as `d914f43`) | 4 failed. Reproduction: `assert (500 == 200)`, HTTP 500, 360 bytes at `byte_limit=4096`. Worst page: `omitted_oversize` has 500 more items (2,500 listed), 990,136 bytes. E62(d): the relationship list has 1,501 more items (2,000 listed). Budget test: `ImportError: cannot import name 'budgeted'`. |
| `c1-after.log` | `implementor-20261206232914-7330`, at `a3f8623` | `tests/test_graph_pages.py`, `tests/test_graph.py` and `tests/test_h3_docs_freshness.py`: 539 passed. |

Response sizes measured in `c1-after.log` (all HTTP 200):

| Page | `byte_limit` 4,096 | default (262,144) | 786,432 |
|---|---|---|---|
| Reproduction (seed ordinal 0) | 923,236 | 923,238 | 923,239 |
| Worst seed page (ordinal 1, full budget) | 956,670 | 956,672 | 956,673 |

The worst page is 91,903 bytes below the 1,048,576-byte limit.

## Class instances (every list of a seed or branch page with a variable number of IDs)

| List | Page kinds | Bound before this round | Now |
|---|---|---|---|
| `omitted_oversize` | seed | none (the finding) | in the budget, at most 2,000 |
| `omitted_oversize` | branch | at most 149 (walk limits) | in the budget; never cut |
| `repeated_entity_ids` | seed | 2,000 | in the budget, at most 2,000 |
| `unavailable_ids.entity_ids` | seed restart, branch restart, `root_unavailable` (1 ID) | 2,000 | in the budget, at most 2,000 |
| `unavailable_ids.relationship_ids` | branch restart | 2,000 | in the budget, at most 2,000 |
| `seed_query_results` | branch (one pair for each used seed ordinal; seed pages have 1) | none: it grows with `seed_pages`, and a seed chain can pin many ordinals | in the budget, at most 2,000 |
| `memberships.<branch_id>` entity and relationship IDs | branch | at most 149 (traversal limits) | counted first; never cut |

Variable lists that hold no ID, outside the ID budget. They are recorded here, with no change in this round:
- `expiries`: one ISO time for each distinct deadline of a displayed observation, at most the number of used members (seed: `member_limit` at most 100; branch: `projection_member_limit` at most 1,000), about 28 bytes each. This is inferred from the code, not measured.
- `result_statement.uncertainty`: the sorted union of the `unknowns` of the used query results. Its size comes from the query owner. This was not measured. Tampered stored values belong to known issue S17-R2-C2.
- `nodes` and `relationships`: bounded by the byte rule and the item cap.

## Step-back note (IMPLEM-011)

S17-R1-C5 capped two named lists, one at a time. S17-R2-C1 found a third list with the same failure. A third patch for each list would leave the next list open. So this round fixes one total boundary: `budgeted` in `_result`, the single exit of every page kind, covers every list with a variable number of IDs (the class table above). The byte arithmetic is then a property of the page, not of each list. The non-ID lists above are the remaining risk in this class.

## Existing-test edits

- None at the ticket base `d952b3d`. `tests/test_graph_pages.py` does not exist at that base.
- Two edits are to tests that this ticket added in earlier rounds. The static guard from the round base `b867e1c` reports them (`tests/test_graph_pages.py`:92 TEST_CHANGE, :1663 TEST_CHANGE, :1682 ASSERTION_CHANGE):
  1. Helper `Builder.post` gets the keyword `coverage=None`, which passes the observation coverage to `ObservationDraft`. The default `{}` is the value that the helper passed before, so no existing caller changes.
  2. `test_c5_branch_restart_caps_both_unavailable_lists` (E62(d)): `relationship_ids` changed from the first 2,000 to the first 499 of the 10,001 IDs, and an assertion that `seed_query_results` has 1 pair was added. The page ID budget of S17-R2-C1 causes this change.

## Contract edits (`contracts/S17-contract.md`, commit `48a420a`)

| Clause or row | Change | Assertion |
|---|---|---|
| Definition "Issued IDs" | An ID put in `omitted_oversize` is issued also when the budget does not list it | no new test; `_seed` state code did not change in this round (gap) |
| AC2 `repeated_entity_ids` | share of the page ID budget; `truncated` = an ID is not listed | worst test: 499 of 500, `{500, true}` |
| AC6 restart `unavailable_ids` | share of the page ID budget | E62(d): 499 relationship IDs; budget test |
| AC7 byte rule | `omitted_oversize` at most 2,000 and the budget share; `list_truncation.omitted_oversize`; `evidence.omitted_oversize` full count | reproduction and worst tests |
| AC8 response fields | `seed_query_results` named; `list_truncation` has five keys | reproduction and worst tests (`seed_query_results` entry); budget test (all five entries) |
| AC9 response limit | budget of 2,500, the fill order, HTTP 200 at every `byte_limit` from 4,096 to 786,432 | reproduction and worst tests at 4,096, default, 786,432; `listed_ids == 2500`; budget test |
| E62(d) | `relationship_ids` = the first 499; `seed_query_results` 1 pair | `test_c5_branch_restart_caps_both_unavailable_lists` |
| E63 (new) | (a) reproduction, (b) worst seed page, (c) budget rule on literal lists | the three `test_r2_c1_*` tests |
| C8 sentence | names E01–E63 | n/a |

Rows whose behaviour the correction changes:
- E62(d) is amended.
- E62(a) to (c) are unchanged, because 1 seed pair plus 2,000 IDs fits the budget.
- E51 and E52 are unchanged (one omitted ID).
- No other row lists more than 2,000 IDs.

## Checks

- `uv run --locked python tools/check.py --static`:
  - default base `HEAD~1` at `a3f8623`: exit 0 (Node: 0 fail, 0 cancelled);
  - `--base d952b3d…`: exit 1, with only the two PROTECTED_CHANGE lines (`src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/api/AGENTS.md`). No AGENTS.md changed in this round;
  - `--base b867e1c` (round start): exit 1, with the TEST_CHANGE and ASSERTION_CHANGE lines of the two edits above.
  - `mypy src/smi_knowledge/graph/pages.py tests/test_graph_pages.py`: no issues. `ruff check src tests tools`: passed.
- Recorder: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base d952b3da4ddb3351559a86db174db381552596ea --label S17-r2-fix` at `a3f8623`, managed run `implementor-20261206233934-19713`:
  - exit 1, CHECK_FAILED;
  - record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/a3f86235f83c-1796567976815652000-d76bb3ad27094bb19792abd4566c62ce.json`;
  - diagnostics: only `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md` PROTECTED_CHANGE.
- Full suite: run `implementor-20261206233943-20103` at `a3f8623`: 5682 passed, 0 failed, 0 errors, 0 skipped, in 3540.48 s; wrapper exit 0.
