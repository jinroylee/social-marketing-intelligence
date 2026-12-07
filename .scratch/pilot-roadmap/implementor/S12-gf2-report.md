# S12 gate fix 2 (S12-gatefix2): implementor report

Start: the tree was clean at `85a0d9b`; `git merge --ff-only coord/pilot-roadmap` gave `bc49703`. Code head: `6cc9225`. Not pushed.
Run IDs are managed runs under `outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/`.
Lessons applied: IMPLEM-001, IMPLEM-014, IMPLEM-017, IMPLEM-019, IMPLEM-020, IMPLEM-022, IMPLEM-023.

## GF1 (S12-R1-C8, AC5, E78): R14 `data.criteria`

- Test commit `44d86ab`. Fix commit `94ba0d0`.
- Failing: `implementor-20261207231643-30366`, 1 failed. R14 `data` had no `criteria` key, and R13 of the same comparison had a non-empty `criteria`.
- Passing: `implementor-20261207232251-37708`, 1 passed. R14, bounds and governed files: `implementor-20261207231727-31560`, 75 passed.
- Fix: `read_shortlist_view` builds `criteria` with `_criteria`, the projection that R13 uses (IMPLEM-023). `executable_profile` keeps its other keys and has no `criteria` (`_profile_without_criteria`). An unreadable profile gives the unreadable value and a legacy null profile gives null, the same as R13.
- The test compares R14 `data.criteria` with R13 `data.criteria` (equal), checks the literal item keys `{criterion_id, label, kind, value, required, operator, unknown_handling, importance}`, checks that each `rationale` refers by `criterion_id` in criteria order, and checks that no other key of the page holds a `criteria` list (IMPLEM-019 sibling clause).
- Client: the shortlist screen takes its labels and its constraint list from `data.criteria` (keyed `criterion_id`). The client R14 fixture moved to the new shape. Node 99 passed.
- Page bound (IMPLEM-020), measured with the E13 worst shortlist (50 criteria of 500 4-byte characters, 100 selected items): pages of 23 are 999,322, 999,329, 999,329, 999,323 and 514,472 bytes. The `criteria` list is 228,250 bytes. Every page is at or below 1,048,576 bytes.
- S12 test assertions moved to the new shape: `tests/test_decisions_governed.py` (2 lines), `tests/test_decisions_governed_bounds.py` (2 places), `tests/test_decisions_governed_shortlist.py` (`DATA_KEYS`). All are S12 files that did not exist at `5460afe`. No other existing test file changed.
- Docs (IMPLEM-014): `docs/local-review.md` (R14 sentence with the item shape), `src/smi_campaigns/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.

## GF2 (contract row E79)

- Contract commit `1e57c93` (`chore(scratch)`, no code). E79 now pairs each tampered column with the read that returns a value from it:
  - `campaign_briefs.document`: R9 `data.document` and R12 `data.human_criteria`, `campaign_brief_unreadable`.
  - `campaign_briefs.executable_profile`: R9 `data.executable_profile`, `campaign_brief_unreadable`. R12 returns nothing from this column and stays unchanged.
  - `campaign_criteria_interpretations.executable_profile` (5,000-digit integer and `{"criteria": null}`): R12 `data.generated_criteria`, `campaign_brief_unreadable`.
  - `campaign_criteria_interpretations.configuration` and `usage`: no S12 read returns a value from them. The row states that R12 stays equal to the untampered read.
  - R15 `data` and the R14 `successor_shortlist_ids` stay unchanged for every tamper.
- AC5 and E78 state the `data.criteria` item shape and that `executable_profile` has no `criteria`.
- IMPLEM-017: the C6 test already proved each pair except R9 `executable_profile` on that fixture. Commit `6cc9225` adds that assertion. Run `implementor-20261207232408-39602`: 1 passed.
- Plan notes appended to `.scratch/pilot-roadmap/implementor/S12-plan-notes.md`. 80 rows.

## Checks

- `tools/check.py --static` with the default base `HEAD~1` stops at the guard on one line of my own S12 test (`tests/test_decisions_history.py:340`, a file that did not exist at `5460afe`). The static stages with `--base HEAD` at `6cc9225`: exit 0 (ruff, mypy, import contracts, docs, Node).
- Recorder `--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-gf2` at `6cc9225`: run `implementor-20261207232435-40654`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/6cc92258862a-1796653478004173000-572b122f3b164edfbbe9c050bfc0a54b.json`, exit code 1 (guard stop), valid true, source_unchanged true. Diagnostics: PROTECTED_CHANGE for the 5 AGENTS.md paths and TEST_CHANGE / ASSERTION_CHANGE in the approved files only. The per-file counts are equal to the S12-r1fix record.
- Full serial managed pytest at `6cc9225`: run `implementor-20261207232454-41253`, 5970 passed, 0 failed, 0 errors, 4155.59 s.
- Node (`node --test tests/client/*.test.mjs`) at `6cc9225`: 99 passed, 0 failed.
- IMPLEM-001: the earlier accepted reproductions (GF1 and GF2 of gate fix 1, the S12-r1fix regressions C1 to C10, E13, E66, E69) are in the suite and in the full run.
