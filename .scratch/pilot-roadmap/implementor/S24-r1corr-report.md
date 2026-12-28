# S24 correction round 1 (C1 to C5): implementor report

Goal: fix the five accepted review findings C1 to C5 of S24 round 1, narrowly, each root cause with a failing-test commit first, and fix every instance of each finding's class.

Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`. Start head 60598d0d (clean). End head 18f63e19 (clean). No merge, push or rebase. One local `git commit --amend` of the unpushed test commit of C4/C5 (see C4/C5).

## Commits

| SHA | Subject |
|---|---|
| d5a7b3a2 | test(S24): failing regression for C1 |
| f9ec0c9f | fix(S24): judgment damage of a pair gives a withheld comparison for each outcome (C1) |
| cb2532ca | test(S24): failing regression for C2 |
| 1bc91e3b | fix(S24): a damaged method field makes a history candidate of every owner (C2) |
| 85394288 | test(S24): failing regression for C3 |
| 9dcd538e | fix(S24): a NULL recorded_at keeps its row on the shift assessment page (C3) |
| eb9cf7e5 | test(S24): failing regression for C4 and C5 |
| 18f63e19 | docs(S24): no current text counts two M2 methods or denies the shift series (C4, C5) |

## C1: damaged judgments of a not_assessable pair

- Root cause: `src/smi_monitoring/semantic/shift/store.py` `_read` passed `row['outcome']` to `_comparison`, which returned `not_assessable` before it looked at the damage.
- Fix (f9ec0c9f, `store.py:445` area): `_read` passes the outcome only when the judgment list is intact (`row['outcome'] if intact else None`). The `outcome` key keeps the stored value. Nothing is purged. An intact not_assessable pair, a pair stopped by AC4 before the call (status `not_assessable`, judgments `[]`) and a purged pair keep `not_assessable` (their judgment list is `[]`, so `intact` is true).
- Failing test (d5a7b3a2): `tests/test_s24_reads.py::test_e143_damaged_judgments_of_a_not_assessable_pair_are_withheld[language_mix_incomparable|coded_sample_below_minimum|coding_unresolved_limit_exceeded]`. Each case: 4 damages (one item missing, one ID two times, code `angry`, `{}`); MR8 owner read gives `usable` false, both `coding` null, `comparison` `{withheld, b, null, null}`, `support_purged` false, `outcome` `not_assessable`; MR10 point `assessment_not_usable` with comparison `{withheld, outcome null}`; no notification. Controls: the restored intact pair is `not_assessable` (read and point); a snapshot (no baseline) with each damage is `not_assessed`. Before the fix: 3 failed (`not_assessable` != `withheld`).
- Sibling check (every S24 read that derives a state from the stored outcome): MR8 `assessment` (`store.py` `assessment` -> `_read`), MR10 point comparison (`_point` -> `_point_comparison(assessment)`, reads `assessment['comparison']`), IR1/IR2 alert snapshot (`context/store.py` `alert` -> `SemanticShift.assessment` -> `_read`; `read_alert` -> `_read`), inbox entry (`notifications` -> `_read` -> `message(assessment)`, which reads `comparison.state`), `newest_for_windows` and `page` (-> `_read`). `src/smi_review/monitoring_reads.py` `_shift_fields` and `_history_row` copy the owner `comparison` and `outcome`; the client reads `comparison.state`. One shared defect, one fix: every one of these reads goes through `_comparison` of `_read`. No other S24 code derives a state from the stored outcome.

## C2: damaged method field of another version or definition (S24-D8)

- Root cause: `_candidate` (`store.py`) used the version/definition equality filter whenever the version and the definition were readable, so a damaged other method field of an intact other version or definition was no candidate.
- Fix (1bc91e3b, `_candidate` only, plus the `newest_for_windows` docstring): a known version (`in codes.METHOD_VERSIONS`) with a readable definition and a document that differs from `method_document(definition, version)` is a candidate. Only an intact document is filtered by version and definition. `v9` (not in `METHOD_VERSIONS`) keeps the filter, so it keeps `not_assessed`.
- Failing tests (cb2532ca): `tests/test_s24_reads.py::test_e141_a_damaged_method_field_of_another_version_or_definition[name removed|prompt_digest 7|extra key|input_limit text]` (LIVE_PAGE owner, owner with `SemanticShiftDefinition(5, 25, 38, 10)` and the V1 owner each give value null, `assessment_not_usable` and the assessment ID; control before the damage: the intact V1/D assessment gives `not_assessed` to the two other owners) and `tests/test_s24_reads.py::test_e141_an_older_usable_candidate_wins_over_a_newer_damaged_method` (older usable LIVE_PAGE assessment wins over the newer damaged V1 one; then `v9` on the live row with the damaged V1 row gives `assessment_not_usable`; after the V1 row is intact again, `v9` gives `not_assessed`). Before the fix: 5 failed.
- Existing rows kept: E65 (`test_e65_unreadable_time_outcome_version_and_definition`), E84 (`tests/test_s24_app.py::test_e84_...`), E140 (reads and app), E141 (`test_e141_points_of_damaged_or_other_definitions` case 4 `21` -> `not_assessed`, app `test_e141_a_damaged_or_other_stored_definition`): `-k "e65 or e84 or e140 or e141"` over `test_s24_app.py` and `test_s24_m1_routes.py`: 7 passed; `test_s24_reads.py`: 96 passed.
- Class: the one `_candidate` filter is the only history-candidate filter of this owner; every method field (`name`, `vocabulary`, `schema_version`, `prompt_version`, `prompt_digest`, `validator_version`, `unresolved_limit_counts`, `significance`, `uncertainty`, `input_limit`, `context_byte_limit`, extra keys) now follows the same rule because the compare is against the whole pinned document.

## C3: NULL recorded_at on the shift assessment list

- Root cause: `page()` of `store.py` selected `trunc(extract(epoch FROM recorded_at)*1000000)::text`, which is NULL for a NULL time; MR7 (`monitoring_reads.py:1128`) concatenates the position and gave 503.
- Fix (9dcd538e, `page()` only): one subquery computes `COALESCE(trunc(extract(epoch FROM a.recorded_at)*1000000),'-Infinity'::numeric) AS position`; the selected position, the cursor compare and the `ORDER BY` all use `p.position` (then `p.id`). `-Infinity` matches `_POSITION` of `monitoring_reads.py` (`-?[0-9]{1,20}|-?Infinity`). A NULL row sorts last. No schema, shared MR7 or older-owner change.
- Failing test (85394288): `tests/test_s24_app.py::test_e142_mr7_lists_a_row_with_a_null_recorded_at`: 3 assessments (`mc8(app, w, b)`, `mc8(app, w, None)`, `mc8(app, b, None)`), `DROP NOT NULL` on `recorded_at`, NULL in 1, 2, 3 rows; MR7 whole and with `topic=cushion`: 200, 3 rows, `assessment_count` 3, the marker exactly in the damaged rows; the `limit=1` cursor walk gives 3 rows, 3 distinct IDs, then a null cursor. Before the fix: 503.
- S24 paging class list (S24 code only):
  - `src/smi_monitoring/semantic/shift/store.py` `page()` (MR7 `method=semantic_shift`, with and without topic): the defect; fixed.
  - Shift alerts: no S24 alert page exists. `notifications()` (`store.py`, top 100 by `l.created_at DESC, l.id DESC`) has no cursor and no position, so no NULL-position defect.
  - History points: MR10 pages intervals in the history owner (S21), which has no SQL; the shift owner only gives `points(...)` by window ID. No position from the shift table.
  - IR1 investigations of a shift alert page through `context/store.py:232` (S22 owner, pre-existing class, see below).
  - Note, not changed: `newest_for_windows` orders `recorded_at DESC` with the PostgreSQL default NULLS FIRST, so a row with a NULL time counts as newest among the candidates of its window. It is no page, makes no 503 and takes no cursor; outside the C3 scope (no other behaviour change).
- Pre-existing class (older owners, unchanged, same `trunc(extract(epoch ...))` position with no NULL fallback): `src/smi_monitoring/alerts/store.py:390`, `src/smi_monitoring/engagement/store.py:357`, `src/smi_monitoring/semantic/store.py:301`, `src/smi_monitoring/context/store.py:232`, `src/smi_monitoring/promotion/store.py:139`; also `src/smi_monitoring/recent/snapshot.py:23` (`_POSITION` of windows and captures; `window_end` and capture times).

## C4 and C5: stale counts (S24-D8 class)

- Search: `git grep -n -i` for "two retained", "two alert methods", "two methods", "has no method", "M2 keeps", "M2 has two" over tracked docs, AGENTS.md, src and the static client. Instances fixed:
  - `src/smi_monitoring/history/AGENTS.md:15`: removed "`coded_negative_share` has no method." (kept "The installed registered series is `matched_age_likes` (S23)").
  - `src/smi_review/AGENTS.md:64`: "M2 keeps two methods." -> "M2 has no engagement method."
  - `src/smi_review/static/client/AGENTS.md:35`: "because M2 keeps two methods." -> "because M2 has no engagement method."
  - `src/smi_review/static/client/monitoring.mjs:401` (comment): "(M2 has two methods)" -> "(M2 has no engagement method)".
  - `docs/adr/0021-pinned-local-alert-context.md`: one append-only amendment paragraph at the end: "Amendment (S24, semantic shift): S24 adds the third retained alert method. An alert investigation now composes one of three retained alert methods: volume, controversy and semantic shift. A semantic shift alert uses the same bounded literal query, the same pinned dependencies and the same lifecycle rules. See [ADR 0029](0029-jointly-coded-semantic-shift.md)." Nothing else in the file changes (form of the ADR 0019 amendments).
- Inspected and not changed: `docs/architecture.md:185` (dated "at S23"), `implementation-roadmap/traceability.md:11` (dated snapshot), `docs/adr/0020-...md:22` ("The two methods" = quantitative and semantic of that ADR's own paragraph), `docs/monitoring.md:403` (engagement section: the volume and engagement pair rule), `docs/local-review.md:325` (already qualified with the S24 sentence), `docs/monitoring.md:441` (already three), `docs/campaigns.md:354` (other subject).
- Failing test (eb9cf7e5): `tests/test_s24_docs.py::test_e106_no_current_text_counts_two_m2_methods_or_denies_the_shift_series`: scans every tracked, non-symlink `.md/.py/.mjs/.js/.html` file of `docs`, `src`, `GLOSSARY.md`, `README.md` (343 files) for "`coded_negative_share` has no method", "M2 keeps/has two methods" (not followed by " at S23") and "two retained alert methods"; asserts "M2 has no engagement method" in the three files, the S23 and S24 history phrases, and that ADR 0021 holds the amendment once, at the end, and equals its b552ca93 text without it. Before the fix: 5 instances found.
- Deviation (stated, not a blocker): the kickoff asks the test to check that ADR 0021 has no "two retained alert methods", and also that the amendment is append-only with nothing else in the file changed and the T23 compare with no other difference. Both cannot hold, because the phrase is in the accepted S22 sentence of line 5. S24-D8 (binding) chose the append-only amendment, so line 5 stays. The test therefore allows exactly one match, `(ADR 0021, 'two retained alert methods')`, the base sentence, and checks that the amendment states the three methods and has no stale phrase. I first wrote the stricter scan, saw that it cannot pass with an append-only ADR, and folded the corrected scan into the unpushed test commit with `git commit --amend` before the fix commit.
- T23 edit of `tests/test_s22_docs.py` (in eb9cf7e5; the only edit of a test file that exists at b552ca93):
  - Before (lines 274-276):
    ```
    pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md',
              'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md')
    assert git('diff', '--name-only', BASE, '--', *pinned) == ''
    ```
  - After (lines 279-284), plus the new constant `S24_ADR_0021_AMENDMENT` (lines 247-251, the exact amendment text):
    ```
    pinned = ('docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md')
    assert git('diff', '--name-only', BASE, '--', *pinned) == ''
    # S24-D8: docs/adr/0021-pinned-local-alert-context.md stays pinned. Only the one S24 amendment may differ.
    adr = read('docs/adr/0021-pinned-local-alert-context.md')
    assert adr.count(S24_ADR_0021_AMENDMENT) == 1
    assert adr.replace(S24_ADR_0021_AMENDMENT, '') == git('show', f'{BASE}:docs/adr/0021-pinned-local-alert-context.md')
    ```
    `BASE` there is the S22 base `1ca76ac7...`, the same form as the S24-D6 compare of `semantic/AGENTS.md`. No assertion becomes weaker: the other three files keep the strict pin, and ADR 0021 may differ only by the one amendment.

## Commands and counts

All database commands ran through `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python -m pytest -q -p no:cacheprovider ...`, one at a time. No full suite, no recorder.

| Command | Result |
|---|---|
| C1 failing test before the fix (`-k test_e143_damaged_judgments_of_a_not_assessable`) | 3 failed (expected) |
| `tests/test_s24_reads.py` after C1 | 91 passed |
| C2 failing tests before the fix | 5 failed (expected) |
| `tests/test_s24_reads.py` after C2 | 96 passed |
| `tests/test_s24_app.py tests/test_s24_m1_routes.py -k "e65 or e84 or e140 or e141"` | 7 passed |
| C3 failing test before the fix | 1 failed, 503 (expected) |
| `tests/test_s24_app.py` after C3 | 30 passed |
| `tests/test_s24_m1_routes.py` after C3 | 173 passed |
| C4/C5 test before the fix (no DB): `test_s24_docs.py -k denies`, `test_s22_docs.py -k test_ac16_each_document` | each 1 failed (expected) |
| All `tests/test_s24_*.py` together at 18f63e19 | 697 passed in 282 s (log `/private/tmp/claude-501/s/852982993132/scratchpad/s24/corr1-s24.log`) |
| `tests/test_s2*_docs.py` (s20, s21, s22, s23_engagement, s24, s26, s27) and `tests/test_conversation_docs.py` | 108 passed |
| `uv run --locked ruff check` on the store, the 4 changed test files | All checks passed |
| `uv run --locked mypy src/smi_monitoring/semantic/shift/store.py` | no issues in 1 source file |
| `uv run --locked python tools/check_docs.py` | links, ERD coverage, symlinks and freshness passed |
| `node tools/check_client.mjs` | 4668 keys EN/KO, 1731 references passed |
| `node --test tests/client/monitoring*.test.mjs` | 181 tests, 181 pass, 0 fail |

No database connection drop happened.

## Existing-test edits and QUESTIONs

- Only T23 above. No other edit of a test file that exists at b552ca93. New test lines are in `tests/test_s24_reads.py`, `tests/test_s24_app.py` and `tests/test_s24_docs.py` (new in S24).
- QUESTION: none.

## Lead verification at code head `18f63e19`

All database commands ran through `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- ...`, one at a time. This ticket runs no full pytest suite.

| Command | Result |
|---|---|
| `uv run --locked pytest -q --tb=short tests/test_s27_*.py tests/test_*client*.py tests/test_s22_docs.py` (9 S27 files, 10 client files, the T23 file) | 619 passed in 566.95 s |
| `uv run --locked ruff check` on `shift/store.py` and the 4 changed test files | All checks passed |
| `uv run --locked mypy src/smi_monitoring/semantic/shift/store.py` | no issues in 1 source file |
| `uv run --locked python tools/check_docs.py` | passed |
| `node tools/check_client.mjs` | 4668 keys in EN/KO; 1731 references |
| `node --test` on every `tests/client/*.test.mjs` (a comment in `monitoring.mjs` changed) | 1046 tests, 1046 pass, 0 fail; 2,324.8 s |
| `uv run --locked python tools/check_record.py --base b552ca933045fb33e94901b95754d109acc3104d --label S24-r1corr` | exit 1 `CHECK_FAILED`; it stops at the guard |

Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/18f63e197b35-1798406317313808000-5264377b116e4e7abd5bbd2d167c5ad2.json`. Diagnostic kinds: 8 `PROTECTED_CHANGE`, 53 `TEST_CHANGE`, 29 `ASSERTION_CHANGE`, and nothing else. These are the same kinds and counts as the S24-r1 record at `b34af4d7`. The T23 edit is inside the function at `tests/test_s22_docs.py:241`, which the guard already flags for T21. ADR 0021 is not a protected path. The three changed AGENTS.md files were already in the 8 protected paths.

The review of the product diff confirms the scope: the only product file changed is `src/smi_monitoring/semantic/shift/store.py` (`_read` one line, `_candidate`, `page`). The other changed files are text (three AGENTS.md files, one comment in `monitoring.mjs`, ADR 0021) and tests. The only changed test file that exists at `b552ca93` is `tests/test_s22_docs.py` (T23).

ADR 0021 decision: S24-D8 asks for an append-only amendment with no other difference from the S22 base. The accepted line 5 ("two retained alert methods") therefore stays. The amendment states the three methods. To change line 5 itself needs a new decision (the Validator's item 4).
