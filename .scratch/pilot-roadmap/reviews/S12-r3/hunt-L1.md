# S12 round 3 — hunter L1 (spec intent)

Scope read: correction range 6cc9225..42079b9 (`governed._fitted`, `contracts.encoded`/`read_data_budget`, docs), then the full S12 range 5460afe..42079b9 for AC1–AC17. Probes are under `OUT/probes/L1/`. Status: complete.

Summary:
- S12-R3-L1-1 MAJOR, REAL: R9 of a brief that R1 admits at every AC8 bound (6-byte text) is 500 `response_too_large`; the interpretation screen and AC16 reopen then fail for that brief.
- S12-R3-L1-2 MINOR, REAL: R10 at `limit` 44–50 over 6-byte objectives is 500 `response_too_large`.
- S12-R3-L1-3 MAJOR, REAL: the S12 screens read heads from the unbounded S10 detail; after R1 + R2 of the E15 brief, the edit-brief form does not open and R5/R6 are sent with `expected_head: null`.

Probes run: `estimate_sizes.py` (pure, no DB); `test_l1_sizes.py` (3 tests through `dbtest_lock.sh --managed review`, run `review-20261208045245-346`, all 3 reproduce); `heads_probe.test.mjs` (node, fake transport).

Checked without a finding (spec words against code and tests): the correction `_fitted` page rule (budget frame, cursor domain, R13 position / R14 rank-index cursors, stop at one item); AC1 parsers and query keys; AC2 replay/head/identity paths of R1–R8; AC3 `campaign_fault` map; AC4 receipts; AC9 save-first, `not_recorded`, R7 states; AC10 one successor per event; AC11 withdrawal gating; AC12 empty revisions; R12 `selectable`; R15 `accept_regeneration`.

## S12-R3-L1-1 — R9 cannot reopen an admitted brief at the AC8 bounds (500 `response_too_large`)

- Tag: spec-intent, test-gap. Severity: MAJOR. Input: REAL (public R1 body of 722,412 bytes, accepted with 200). Not PRE-EXISTING (R9 is new in S12).
- Where: `src/smi_review/decisions/history.py:68-78` (R9 returns `document` and `executable_profile`, and the human profile repeats all 50 criteria: `src/smi_campaigns/comparison.py:18-24`); `src/smi_campaigns/reads.py` `read_brief`. No size rule for R9.
- Expected: AC8 "With every bound at its maximum, the R9 response is at most 1,048,576 bytes"; S12-Q3 "bound any other brief list so that an exact brief read always stays at or below 1 MiB"; AC16 (reopen the same brief after restart). The round-2 instruction C2 also stated "for every brief that R1/R2 admit ... R9 ... never return `response_too_large`".
- Actual: R1 accepts a brief with every AC8 bound at its maximum where each free text is U+0001 (JSON writes it as the 6 bytes `\u0001`; the R2-C2 tests already treat this character as admitted input). R9 of that brief is HTTP 500 `response_too_large`. The R9 `data` alone is 1,058,596 bytes (pure estimate), because the 50 criteria come two times (document and executable profile). E15 (`test_e15_worst_brief_is_saved_and_reopened_unchanged_below_one_mebibyte`) uses 4-byte `😀` only (714,616 bytes of `data`), and the R2-fix R9 check (`test_r13_r14_worst_admitted_profile_fits_one_item_and_the_header`) uses only the 6-byte criteria with a short `original_input`, so no test covers the worst admitted R9. Effect: the interpretation screen loads R9 first (`decision-briefs.mjs:479`), so for this brief it shows only the error and builds no R3/R4/R5 action; the saved brief cannot be reopened (AC16). The overflow needs the 6-byte character class in the long fields; with 4-byte text the same brief fits.
- New versus the decided list: R2-C1 is about long publication dates; this input has no dates. The R2 fix changed only the R13/R14 page layer, not R9.
- Reproduction: `OUT/probes/L1/test_l1_sizes.py::test_l1_r9_of_an_admitted_six_byte_worst_brief` (run with the managed wrapper, `-c pyproject.toml --rootdir .`). Literal output:
  `R1 body bytes 722412 R1 status 200; R9 status 500 R9 bytes 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`
  Pure estimate: `OUT/probes/L1/estimate_sizes.py` → `u0001 R1 body 720915 R9 data 1058596 R10 data limit=50 1211131 cap 1048576` (`emoji ... R9 data 714616`).
- Instances of the class: R9 (this item) and R10 (S12-R3-L1-2). R12 (human criteria plus at most 20 generated criteria, ≈ 510 KB) and R11/R17 stay below the cap.

## S12-R3-L1-2 — R10 at a valid `limit=50` gives 500 `response_too_large`

- Tag: spec-intent, test-gap. Severity: MINOR (only `limit` 44–50 over 6-byte text; the default page works). Input: REAL (50 brief versions through R1 and R2, each `objective` and `target_market` of 2,000 U+0001, inside the AC8 bounds). Not PRE-EXISTING (R10 is new).
- Where: `src/smi_review/decisions/history.py:80-85` and `src/smi_campaigns/reads.py` `brief_page`: a page always holds `limit` items, with no byte rule.
- Expected: AC8 / S12-Q4 "`limit` is 1–50" for R10: every `limit` in 1–50 is a page (HTTP 200). With the 2,000-code-point cut of source-free reads, 50 items of two 2,000-code-point texts can need 50 × 24,000 bytes.
- Actual: `limit=43` is 200 with 1,041,808 bytes; `limit=50` is 500 `response_too_large`. E07/E04 test only short objectives.
- Reproduction: `OUT/probes/L1/test_l1_sizes.py::test_l1_r10_page_of_fifty_six_byte_brief_versions`. Literal output:
  `R10 by limit {20: (200, 484705, None), 40: (200, 969145, None), 43: (200, 1041808, None), 50: (500, 374, 'response_too_large')}`

## S12-R3-L1-3 — the S12 screens take the heads from the S10 detail, so a campaign with two E15 briefs cannot be revised, recommended or curated in the client

- Tag: spec-intent, behaviour-change. Severity: MAJOR. Input: REAL (the contract's own E15 worst brief through R1, then the same brief through R2). The S10 size limit is PRE-EXISTING and documented (checked: `git show 5460afe:docs/local-review.md` line 532, "A response that is still over 1 MiB after the cut fails with `response_too_large`. This is a known limit."); the S12 dependency on it is new.
- Where: `src/smi_review/static/client/decision-ui.mjs:177-183` (`readHeads` reads `GET /api/v1/campaigns/{id}`, the S10 detail that returns every brief version with its full document and profile: `src/smi_campaigns/reads.py:134-180`). Callers: `decision-briefs.mjs:192` (edit-brief form), `decision-briefs.mjs:426,472,479` (R5 heads), `decision-results.mjs:251,300` (R6 heads).
- Expected: AC13 "the brief form (create and revise) ... the recommend action ... the curation dialog"; AC2/AC13 "A 409 shows the current heads ... a reload button reads the current state"; S12 §Failure and recovery "Version conflicts preserve edits and exact retry IDs"; AC15 parity for the retired `GET /campaigns/{id}/edit`. All S12 commands need the heads.
- Actual: after R1 and one R2 of `worst_brief()`, `GET /api/v1/campaigns/{id}` is 500 `response_too_large` (the S12 reads R9 of both briefs stay 200). The edit-brief screen then shows only the error and no form, so the person cannot revise. The recommend action sends `expected_head: null`, which R5 refuses with 400 `invalid_request` (`commands.envelope`, head 'both'); the curation dialog sends `expectedHead: null` the same way for R6. The S12 public reads already carry the heads (R9 `current_brief_version`, R14 `current_shortlist_version`, R15 both), so the screens do not need the unbounded S10 detail.
- Reproduction:
  - DB: `OUT/probes/L1/test_l1_sizes.py::test_l1_s10_heads_read_after_two_e15_worst_briefs` → `S10 detail after R1 (200, 658271) after R2 (500, 360, {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}) R9 statuses [200, 200]`
  - Client: `node --test OUT/probes/L1/heads_probe.test.mjs` (run from the source tree) → `edit-brief: objective input present = false ; submit present = false ; error = response_too_large` and `recommend: POST count = 1 ; expected_head sent = null`.
- A smaller real input reaches the same state: many moderate brief versions (the detail holds every version, about 2 × the criteria bytes for each).
