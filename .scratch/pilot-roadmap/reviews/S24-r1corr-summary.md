# S24 correction round 1: summary

Branch `integration/pilot-roadmap-b`. Start head `60598d0d`. Code head `18f63e19`. Base `b552ca933045fb33e94901b95754d109acc3104d`.

## What changed

- C1 (`src/smi_monitoring/semantic/shift/store.py`, `_read`): when the stored judgment list of a pair is damaged, `comparison.state` is `withheld` with `change_points` and `direction` null, for each stored outcome. The `outcome` key keeps its stored value. The MR10 point comparison follows. An intact pair, a pair stopped before the call and a purged pair keep `not_assessable`. A snapshot keeps `not_assessed`.
- C2 (`shift/store.py`, `_candidate`): a finished assessment with a version in `METHOD_VERSIONS`, a readable definition and a method document that is not `method_document(definition, version)` is a history candidate and gives `assessment_not_usable`. An intact other version or definition and the unknown version `v9` keep `not_assessed`. An older usable candidate still wins.
- C3 (`shift/store.py`, `page`): the position of a row with a NULL `recorded_at` is `-Infinity`. The selected position, the cursor compare and the order use this one key. MR7 with `method=semantic_shift`, with and without `topic`, gives 200 and lists each row once.
- C4 and C5 (text only):
  - `src/smi_monitoring/history/AGENTS.md`: the sentence "`coded_negative_share` has no method." is removed.
  - `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` and a comment in `src/smi_review/static/client/monitoring.mjs`: "M2 keeps two methods" / "M2 has two methods" become "M2 has no engagement method".
  - `docs/adr/0021-pinned-local-alert-context.md`: one amendment paragraph at the end names three retained alert methods (volume, controversy, semantic shift) and links ADR 0029. The rest of the file is unchanged.
- Tests: new regression tests in `tests/test_s24_reads.py` (C1, C2), `tests/test_s24_app.py` (C3) and `tests/test_s24_docs.py` (C4, C5).
- Existing-test edit: entry T23 in `tests/test_s22_docs.py`. ADR 0021 leaves the strict pin list. The file must hold the S24 amendment once and must equal the S22 base without it. The other three pinned files keep the strict pin.

## Commits

`d5a7b3a2`, `f9ec0c9f` (C1); `cb2532ca`, `1bc91e3b` (C2); `85394288`, `9dcd538e` (C3); `eb9cf7e5`, `18f63e19` (C4, C5).

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/18f63e197b35-1798406317313808000-5264377b116e4e7abd5bbd2d167c5ad2.json` (head `18f63e19`), exit code 1, 8 `PROTECTED_CHANGE`, 53 `TEST_CHANGE`, 29 `ASSERTION_CHANGE`.
