# S12 correction round 2 (S12-r2fix): implementor report

Start: the tree was clean at `e54bff0`; `git merge --ff-only coord/pilot-roadmap` gave `5b17394`. Code head: `42079b9`. Not pushed.
Run IDs are managed runs under `outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/`.
Inputs: `reviews/S12-r2/accepted.md` (lines marked "superseded" not followed: no date bound, no `check_brief` change, no date in the tests), `reviews/S12-r2/candidates.md` C2 and C3, constraint S12-R2-C2.
Lessons applied: IMPLEM-001, IMPLEM-011, IMPLEM-014, IMPLEM-017, IMPLEM-019, IMPLEM-020, IMPLEM-022.

## S12-R2-C2 and C3 (one root cause)

- Test commit `0b96fcd` ("test(S12): failing regression for S12-R2-C2"). Fix commit `7fa7820`. Contract commit `abd7b71`. Client test commit `42079b9`.
- Failing: `implementor-20261208022949-82854`, 3 failed. Each test got `500 response_too_large` (374 bytes): (a) 6-byte criteria at R13 `limit=23`; (b) the maximal selected interpretation at R13 `limit=23`; (c) both together at R13 with no `limit`.
- Passing: `implementor-20261208023058-84475`, the bounds file, 13 passed. The extended worst test: `implementor-20261208023520-92552`, 1 passed. Governed and shortlist files: `implementor-20261208023611-93707`, 65 passed.
- Root cause: R13 and R14 built a page of `limit` items and serialized it only in `json_response`. One budget did not cover the whole response, so a page of 20 or 23 large items passed 1,048,576 bytes.
- Fix (IMPLEM-011, one total boundary): `governed._fitted` runs on the composed governed data of R13 and R14. It keeps the longest prefix of `candidates` or `selected` that fits, and always at least one item. When it stops early, it sets `next_cursor` to the cursor of the last held item: the position for R13 and the rank index for R14 (a legacy human revision has no position). The budget is `contracts.read_data_budget(frontier, allowed_actions)`: 1,048,576 minus the envelope frame with the longest value of each other key. The size uses `contracts.encoded`, the same serialization that `json_response` uses. The header is measured with `next_cursor` `"99"`, which has the 4 bytes of `null`, so it is the largest for every cursor. A withheld read and a page that fits stay unchanged. The owner page reads, `limit` 1–23, the default 20, the cursor domain 0–99, the response keys, the cut rules, `_EXEMPT`, `REASONS` and the client code do not change.
- Tests (`tests/test_decisions_governed_bounds.py`, literal expected values, IMPLEM-022):
  - `test_r13_r14_pages_fit_for_six_byte_criteria` (C2): 50 criteria, IDs 98 × U+0001 plus 2 digits, labels and values 500 × U+0001.
  - `test_r13_r14_pages_fit_with_a_maximal_selected_interpretation` (C3): 50 AC6-worst emoji criteria and 20 generated criteria of 500 `z`. The interpretation runs through R3 on a simulated route at its bounds (10,000 output tokens, 1,000,000 response bytes). The shared test transport refuses more than 20,000 response bytes, so the test has its own transport.
  - `test_r13_r14_worst_admitted_profile_fits_one_item_and_the_header` (C2 and C3 together): 50 human criteria and 20 generated criteria, all in U+0001.
  - Each test reads R13 and R14 at `limit=1`, no `limit` and `limit=23`, from the first page until `next_cursor` is null. It asserts that each page is 200 and at most 1,048,576 bytes, holds 1 to `limit` items, and has a `next_cursor` equal to the cursor of its last item. It also asserts that the union holds positions 0 to n−1 in order, each item one time, with n ≥ 20 (non-empty). Each test also asserts that a first page stops early.
  - The worst test also asserts these:
    - R9 is 200 and at most 1,048,576 bytes.
    - The `limit=1` pages are at most 700,000 bytes.
    - At `cursor=0`, the page with `limit` one above its held count holds the same items, so the page is the longest that fits.
    - The real envelope around `data` is at most the frame that `read_data_budget` counts.
- Proof that one item and the header fit (the request's QUESTION condition did not occur). The current code was measured at `limit=1` with the worst admitted profile, before the fix (run `implementor-20261208022738-79468`):
  - R13: 618,729 bytes. The header is 521,032 bytes, of which the 70 criteria are 518,108. One item is 97,152 bytes, of which the judgments are 96,438.
  - R14: 628,915 bytes. The header is 526,615 bytes. One item is 101,762 bytes: the rationale is 96,680, the reason 2,687, the support manifest 987 and the evidence 796.
  - The margin to 1,048,576 bytes is about 420,000 bytes. The criteria are at the owner maximum: 70 items, and each text at its code-point bound in 6-byte characters. An item grows with the criteria only through `judgments` and `rationale`, which hold one reference for each criterion.
  - The AC6 worst values of one item at 6 bytes add at most about 14,000 bytes. These are 3 support IDs for each judgment (8,200), account-key fields of 100 code points (2,400) and a reason of 500 code points (3,000). So the header and one item stay below about 650,000 bytes.
- Pages at the worst input: about 5 items. The first R14 page at `limit=23` holds fewer than 23 items, and the test asserts this.
- Other lists of these reads (IMPLEM-020, the request's check):
  - `truncated_fields`: each object lists only its own cut keys, so the list is bounded by the fixed key set of that object.
  - `data.links`: R13 and R14 have no `links` key. Only the command receipts of `commands.py` have links.
  - `result_statement`: `uncertainty` holds the non-criterion unknown codes and diagnostics. The R14 `evidence` holds the evidence IDs of all available selected items: 100 items × 3 IDs in the E13 worst case, which E13 covers. The `time_window` dates are the known issue S12-R2-C1 and stay out of this round.
  - `coverage`: fixed keys, and the discovery seeds are counted, not copied.
  - `successor_shortlist_ids`: the curation successor and the offer successors, a few IDs.
  - The page fit measures the real header of each page. A larger header gives fewer items, but never fewer than one.
- Curation dialog (IMPLEM-019): `readAllSelected` asks for `limit=23` and follows `next_cursor` until it is not a string. It does not assume full pages, so its code does not change. A new Node test (`s12-r2-c2 readAllSelected follows pages that stop before 1 MiB with fewer than 23 items`) reads pages of 5, 5 and 3 items. The comparison and shortlist screens page with `next_cursor`, so they also need no change.
- My own S12 tests that assert exact page counts at a worst input, unchanged and passing: E69 `test_e69_worst_comparison_pages_of_23_fit_one_mebibyte` (23, 23, 23, 23, 8) and E78 `test_e13_r14_worst_pages_of_23_selected_items_fit_one_mebibyte` (23, 23, 23, 23, 8). The 4-byte input of these tests fits 23 items in each page (largest page 999,329 bytes), so the rule gives the same counts. E14 (20, 20, 5) is unchanged. No other existing test changed.
- Docs and AGENTS.md (IMPLEM-014):
  - `docs/local-review.md` replaces "A worst page of 23 items stays at or below 1 MiB" with the rule, and adds the rule to the R13 bounds line.
  - `docs/campaigns.md` adds the rule to the R13 bounds line.
  - `docs/user-guide.md` says "pages of at most 20 candidates", which are fewer when a page would pass 1 MiB.
  - `src/smi_review/AGENTS.md` (`governed`) and `src/smi_review/api/AGENTS.md` (`encoded`, `read_data_budget`) are updated.
  - `git grep` for "1 MiB", "1,048,576", "of 23" and "23 items" finds no other sentence that states a fixed page.

## Contract (`abd7b71`, chore(scratch))

- AC5 and AC6 state the page rule (S12-R2-C2) and the worst admitted profile: 50 human criteria at the AC8 bounds and 20 generated criteria at the owner bounds, all in 6-byte JSON characters. With that input, one item and the page header fit.
- E69 and E78 keep their counts (23, 23, 23, 23, 8). They now say that the page rule gives these counts because 23 items of that input fit.
- New row E81 covers the three inputs through the public routes. E49 covers E01–E81, so there are now 81 rows. The plan notes are appended.

## Checks

- `tools/check.py --static`: exit 0 with the default base `HEAD~1` and with `--base HEAD` at `42079b9` (ruff, mypy, import contracts, docs, Node).
- Recorder `--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-r2fix` at `42079b9`:
  - run `implementor-20261208023934-98350`;
  - record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/42079b91db47-1796665177201900000-b7e6d3ba1e7a4be58be103a011b59a85.json`;
  - exit code 1 (guard stop), valid true, source_unchanged true;
  - diagnostics: 5 PROTECTED_CHANGE (the AGENTS.md paths), 48 TEST_CHANGE and 199 ASSERTION_CHANGE in the approved files only. The per-file and per-kind counts are equal to the S12-gf2 record.
- Full serial managed pytest at `42079b9`: run `implementor-20261208023956-99593`, 5973 passed, 0 failed, 0 errors, 4233.29 s.
- Node (`node --test tests/client/*.test.mjs`) at `42079b9`: 100 passed, 0 failed.
- IMPLEM-001: the earlier accepted reproductions are in the suite and in the full run. These are the gate fix 1 and gate fix 2 regressions, the S12-r1fix regressions C1 to C10, E13, E66, E69, E78 and E79.
