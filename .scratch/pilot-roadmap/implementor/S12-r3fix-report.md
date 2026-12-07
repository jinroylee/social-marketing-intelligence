# S12 correction round 3 (S12-r3fix): implementor report

Dispatch: S12-r3fix. Base of this round: `cbc338d` (coord/pilot-roadmap). Ticket base: `5460afe`.
Inputs: `reviews/S12-r3/accepted.md` (superseded lines not followed), `reviews/S12-constraints.md`, `implementor/S12-stepback.md`, `contracts/S12-contract.md`.

## Goal

Every S12 reply stays at or below 1,048,576 bytes for every input that a command admits, and no S12 read answers HTTP 500 for size. The step-back note found that each earlier round fixed one field at a time against one "worst profile" fixture. This round puts one rule in one place.

## What changed

### One reply budget (`src/smi_review/decisions/reply.py`, new)

- One measure: `contracts.encoded` (the response serialization) against `contracts.read_data_budget`. `read_data_budget` now also accepts the frontier `None` of a source-free read.
- Reader rule (`bounded`, `Bounded`):
  - The `data` of each S12 read fits the budget.
  - A paged read measures its header with an empty list and the longest cursor of its domain. It then holds items while they fit, at most `limit` and at least one. When it stops early, `next_cursor` names its last held item.
  - A value or item that cannot fit becomes `{"state": "unreadable", "code": <code>}`, the largest values first. Identity keys stay. (S12-R3-B1)
- Writer rule:
  - `Admitted` checks every string of a command body before the parser: U+0000 or a lone surrogate gives 400 `invalid_request` with `invalid_brief` (R1, R2), `invalid_selection` (R6) or null. (C6)
  - R6 refuses repeated `support_ids` or `acknowledged_unknowns` with `invalid_selection`. (C1)
  - R1 and R2 refuse a brief whose exact R9 read would not fit, with room for 20 interpretation outcomes at their longest and all other R9 values at their longest. The check uses `brief_data`, the same projection as R9. (C2)
- One registration path: `reply.read(pattern, parse, execute, shape)` and `reply.command(pattern, parse, execute, reason)`. Every S12 route uses one of them. The structural test fails on any other registration.
- Cursor domain: `reply.decimal_cursor` parses R10, R11, R13 and R14 cursors, from 0 (or 1) to 2,147,483,647. The owner `MAX_POSITION` is now 2,147,483,647. (B2)

### Removed

- `governed._fitted` (the R13/R14 page fit with the fixed `'99'` header guess) and `governed._POSITION`.
- `history._VERSION` and `history.MAX_VERSION` (replaced by `reply.decimal_cursor`).
- The R9 projection in `History.brief` (replaced by `reply.brief_data`, which the writer rule also uses).

There is now one measure. No page fit stays inside an executor.

### R15 caps (`History.offer`, B3)

R15 lists the 20 newest succeeded interpretations and the 20 newest actions, newest first. It adds `campaign.interpretation_count`, `campaign.interpretations_truncated`, `action_count` and `actions_truncated`. The successor still comes from all actions.

### Client (C4)

`readHeads` in `decision-ui.mjs` keeps its shape. It reads R10 `?limit=1` and R11 `?limit=1` in parallel, and it no longer reads the S10 campaign read.

### Docs (C10 and the new rules)

- `docs/tasks.md` and `docs/user-guide.md` say that `regeneration_href` is non-null while an offer is open, that it is not a link to open, and that the offer screen is `/?view=offer&offer=EVENT_ID`.
- `docs/local-review.md` and `docs/campaigns.md` state the reply budget, the writer rule, the R6 repeat rule, the brief total, the cursor domain and the R15 lists.
- `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md` and `src/smi_campaigns/AGENTS.md` are updated.
- `git grep` for "0 to 99", "0-99" and "at most 100 candidates" finds no S12 doc sentence. Each "1 MiB" hit is either another bound or one of the S12 sentences that this round wrote.

## Test-first commits

- `6b8c712` test(S12): failing regression for S12-R3-C1
- `1bde46c` test(S12): failing regression for S12-R3-C2
- `ce12c50` test(S12): failing regression for S12-R3-C5
- `b8b0f6d` test(S12): failing regression for S12-R3-B1
- `23a4c29` test(S12): failing regression for S12-R3-C3
- `90c719b` test(S12): failing regression for S12-R3-B3
- `99c906a` test(S12): failing regression for S12-R3-C6
- `d670987` test(S12): failing regression for S12-R3-B1
- `2befe33` test(S12): failing regression for S12-R3-C4
- `d5b0f75` fix(S12): read the campaign heads from R10 and R11 (S12-R3-C4)
- `1d6d397` test(S12): failing regression for S12-R3-C10
- `266d744` docs(S12): regeneration_href marks an open offer, not a link (S12-R3-C10)
- `4b4b652` fix(S12): one reply budget for every S12 reply (S12-R3-B1, B2, B3, C1, C2)
- `47ed054` chore(scratch): amend the S12 contract for correction round 3

Failing runs before the fix:

- `implementor-20261208055115-71763` and its rerun: 11 failed (503 in place of 400, 500 `response_too_large`, the cursor 400, the missing R15 keys).
- `implementor-20261208055612-78631`: the property test failed on explicit examples (the cursor-100 400 and a missing `error` key on a 5xx).
- Node before the C4 fix: the new test failed (the edit-brief form did not build).

## Test edits

- Approved: `tests/test_decisions_governed.py` (`cursor=100` becomes `cursor=2147483648`), `tests/test_decisions_governed_bounds.py` (the same), and `tests/test_decisions_regeneration.py` (the R15 count keys).
- My S12 client tests (both new in S12, not at the ticket base): `tests/client/decisions.test.mjs` (the `heads` fixture now gives the R10 and R11 `limit=1` routes) and `tests/client/decisions-retirement.test.mjs` (the same stub). They follow the C4 client contract.
- No test that exists at the ticket base changed apart from the approved lines.

## Verification

All at the code head `47ed054` with a clean tree, unless the line names an earlier commit.

- Full suite, one serial managed run: `implementor-20261208062738-18771`, 5989 passed, 0 failed, 1 warning (the existing `Unknown config option` warning), 5081.80 s.
- Decision tests on the code of `4b4b652`: run `implementor-20261208060154-85753`, 303 passed in 927 s.
- Property and structural tests on the code of `4b4b652`: run `implementor-20261208061737-6304`, 2 passed in 538 s.
- Docs tests: 27 passed.
- Node stage: 101 passed, 0 failed.
- `uv run --locked python tools/check.py --static`: exit 0.
- Recorder (`--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-r3fix`): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/47ed05442ffe-1796678831782874000-df00be9438d24846959340cf8ba53260.json`, exit 1 (CHECK_FAILED at the guard stage), `valid` true, `source_unchanged` true. The guard reports 5 PROTECTED_CHANGE, 48 TEST_CHANGE and 199 ASSERTION_CHANGE diagnostics. Per file and kind they are the same as in the r2fix record `42079b91db47`. This round adds no new guard diagnostic.

## MINOR findings that the reply budget closes with a test

- C3 (R10 page of 50 versions above 1 MiB): `tests/test_decisions_history.py::test_r10_page_of_fifty_six_byte_versions_fits`, and property example "R10 of 50 versions".
- C6 (NUL and lone surrogates give 503): `tests/test_decisions_commands.py::test_commands_refuse_nul_and_lone_surrogates`.
- C7 (oversized stored values give 500): `tests/test_decisions_governed_bounds.py::test_b1_oversized_stored_values_read_as_unreadable_within_one_mebibyte`, and the property tamper examples.
- C9 (R15 grows without bound): `tests/test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`.
- C8 and C11 stay known issues (outside this change).

## Correction of the step-back note

The step-back note says that the known issue S12-R2-C1 (long dates) "closes as a side effect: the brief share counts the dates". I did not build a header share for the governed reads. The binding decisions did not ask for one, and B1 already makes those reads answer 200. What is true now:

- A brief with dates of about 180,000 fractional digits is admitted when its R9 read fits.
- R13 and R14 then answer 200 and at most 1,048,576 bytes. Header values that cannot fit show as `comparison_unreadable` or `shortlist_unreadable`. The property test example "dates 180000" proves this.
- S12-R2-C1 is therefore no longer a 500, but it stays a known issue for display (the header values are unreadable, not shown).

## Lessons and catalog rows applied

- IMPLEM-001: every earlier reproduction is an explicit example of the property test, and the full suite ran at the final head.
- IMPLEM-011: the step-back note's one total boundary (`reply.py`) covers every S12 read and command.
- IMPLEM-014: docs and AGENTS.md change in the same commit set; `git grep` for each moved number.
- IMPLEM-015: the property inputs cover 6-byte, 4-byte and ASCII text, U+0000 and lone surrogates, stored JSON tampers and the client-chosen cursor.
- IMPLEM-017: each new contract row E82–E90 names its test (see the contract).
- IMPLEM-019: the B1 clause applies to every S12 read, not only R13 and R14; the structural test enforces it.
- IMPLEM-020: R15 now caps both lists, and R9, R10, R11 and R17 were already capped; each list has a count.
- IMPLEM-022: the B3 expected values come from SQL ordering in the test, not from the owner read.
- IMPLEM-023: R9 and the writer rule use one projection (`reply.brief_data`).
- Catalog C2.4 (bounded result, not an exception), C2.10 (every field that grows within the byte cap), C3.6 (very large input against the limit) and C3.11 (cursor state one above its bound).

## Known issues

- S12-R2-C1 (long dates): see above.
- C8 and C11: unchanged, outside this change.
- The admission check refuses U+0000 and lone surrogates in every command. Other control characters stay admitted, and the brief total covers their 6-byte JSON form.
