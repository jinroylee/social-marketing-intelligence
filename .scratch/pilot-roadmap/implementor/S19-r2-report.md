# S19 round-2 correction report (S19-R1-C1 to C4)

Input: `.scratch/pilot-roadmap/reviews/S19-r1/accepted.md` (control checkout). The C3 decision is in `answers/S19-r1-decisions.md`, section "C3". No other file under `reviews/S19-r1/` was opened. Base `b1f744d27dc1ad14905acaeede913fd83a0e022c`; previous round head `f1b2749`; final code head `bf8894b223cd2b7ed1070e5a39cfdf24b80fc24e`.

W02 is open. No product path selects a live-page version. No live provider call was made; only simulated HTTPS and simulated model I/O were used. No live alert, live readiness or product enablement is claimed.

## Commits

| SHA | Subject |
|---|---|
| c6c69b8 | test(S19): failing regression for R1-C1 |
| ccc2ce9 | fix(S19): R1-C1 receipt_projection never raises for out-of-range stored values |
| e8a445a | docs(S19): R1-C2 scope the partial-collection and no_change rules to distinct-post-volume-v1 |
| 6d64320 | docs(S19): R1-C3 state that the live-page versions exist and are selectable only by a trusted constructor argument |
| bf8894b | test(S19): proof for R1-C4 |

The commit after `bf8894b` adds this report and the neutral summary.

## S19-R1-C1 (source fix)

- **Regression test:** new file `tests/test_s19_r1_fixes.py`. It covers the parameters the instruction names: `elapsed_seconds` `10**400` and `-10**400`, and `retrieved_at` `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00`.
  - Window path: builder plus tamper SQL; `read_window` and `read_window_in_transaction` return, the affected projection is `None`, `live_page_sample` is `incomplete`, and the other projections are unchanged.
  - Pure `receipt_projection` cases with the same inputs.
  - Six in-range controls.
- **Failing:** at `c6c69b8`, run `implementor-20261120110905-76058`: 8 failed (`OverflowError: int too large to convert to float` at `sample.py:40`; `OverflowError: date value out of range` at `route.py:28`) and 6 passed. Log: `.scratch/pilot-roadmap/implementor/S19-r2-fix-C1-failing.log`.
- **Fix:** in `src/smi_monitoring/recent/sample.py` only, `OverflowError` is caught around the `instant` conversion and around the finite check. Docstring updated. `route.instant`, every write path, the schema and the docs are unchanged.
- **Passing:** `tests/test_s19_r1_fixes.py` with `tests/test_s19_live_windows.py`: 87 passed. Log: `.scratch/pilot-roadmap/implementor/S19-r2-fix-C1-passing.log`.

## S19-R1-C2 (docs)

In `docs/monitoring.md` §Configured quantitative volume assessments (lines 228–237), two sentences now carry the live-page exception:
- "The collection is partial or missing." is scoped to `distinct-post-volume-v1`. A new sentence states that under `distinct-post-volume-live-page-v1` a live window with partial collection can be assessable when its class is `complete_sample` or `saturated_sample`.
- After "A valid comparison below the threshold saves `no_change`." a new sentence states that under the live-page version a saturated detection below the threshold saves `not_assessable` with `collection_saturated` and no comparison.

Headings are unchanged. No AGENTS.md or CLAUDE.md file was edited, and no freshness or earliest-time claim was added. No test is required (constraint 28). The `tools/check_docs.py` stage passed.

## S19-R1-C3 (roadmap text)

I edited `implementation-roadmap/source/plan_source.json` first: in the S19 `interface` value, the old sentence was replaced with the Answerer's wording, exactly.

**Regeneration:** I ran the documented commands from the README, `python implementation-roadmap/source/build_plan.py` and `python implementation-roadmap/source/write_sequence.py` (via `uv run --locked`). Neither printed output.
- `git diff --stat` after regeneration: `plan.json`, `source/plan_source.json` and `specs/19-monitoring-depth-and-timing.md`, 1 line each (3 insertions, 3 deletions).
- `git diff --word-diff`: in every file, the only change is in that one sentence.
- No other rendered content changed, so nothing had to be left out.
- The verifier and static-check output files (`verify_plan.py`, `check.py --static` redirections) were not regenerated, because that would change other content.

**Checks after the edit:**
- `git grep -n "registered only when W02" -- implementation-roadmap` has no match.
- "Live-page method versions are enabled only under an accepted W02." is unchanged (1 occurrence in each file).

Contract row R92 was added to `contracts/S19-contract.md` (now 92 rows), and constraint 32 to `reviews/S19-constraints.md` (now 32), exactly as decided. Proof: `test_r92_roadmap_states_the_trusted_constructor_selection` in `tests/test_s19_r1_proofs.py`.

## S19-R1-C4 (proof tests, current code)

New file `tests/test_s19_r1_proofs.py`. All six tests pass on the current code (run `implementor-20261120111159-79088`: 6 passed). Log: `.scratch/pilot-roadmap/implementor/S19-r2-fix-C4-proof.log`.

- `test_r69_semantic_form_and_query_method_version_are_rejected`:
  - In the review application, POST `/monitoring/semantic-assessments` with `method_version` set to the live-page version, then to v1, gives 422 `invalid_form`, with zero rows in `monitoring_semantic_assessments` and `monitoring_semantic_requests`.
  - The same POST with `?method_version=<live version>` creates no live-page assessment; every semantic `history` version is v1.
  - No model call is made.
- `test_r33_volume_consumers_show_collection_saturated`: an R37 live-page volume alert run through `AlertInvestigations.investigate('quantitative', …)` and `read`. The investigation's alert projection has `limitations == ['collection_saturated']`, the live-page method version and `detection_count_bound: 'lower_bound'`. The nested detection window has `collection_saturated: true`.
- `test_r33_semantic_investigation_shows_collection_saturated`: the same for a saturated live-page semantic alert, with no second model call.
- `test_r33_live_volume_unsaturated_investigation_lists_no_saturation`: the control case.
- `test_r92_…` and `test_r92_builder_still_saves_a_live_window_for_later_specs`.

**Deviation from the instruction text.** The instruction asks for "the volume quality-packet export". No such export exists: `OperationalReviews.export` accepts only `answer`, `recommendation` and `semantic_alert`, and `docs/evaluation.md` says the packet tool supports only those three. The volume consumer proof therefore uses the alert investigation. The test also pins the installed packet boundary: `export('quantitative_alert' | 'volume_alert' | 'alert', …)` raises `invalid_operational_review_kind`, so the packet tool never drops a volume limitation silently. The semantic packet case was already proven in round 1 (`test_r33_semantic_consumers_show_collection_saturated`). No `src/` change was made for C4.

## Verification

- **Product recorder**, through the managed wrapper, label `S19-r2`, base `b1f744d`:
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/bf8894b223cd-1795140767657781000-98a6581eb84b4729a11720c0435d365a.json`.
  - `valid: true`, `source_unchanged: true`, `exit_code: 1` (`CHECK_FAILED`); run `implementor-20261120111234-79637`.
  - The only diagnostics are three `PROTECTED_CHANGE` lines, for `src/smi_monitoring/{alerts,recent,semantic}/AGENTS.md`. Stages: python `not_run`, node `not_run`.
- **Full managed pytest** at `bf8894b`: run `implementor-20261120111310-80238`, **3327 passed in 2662.94 s**, child exit 0, no failures, errors or skips.
- **Static checks:** `ruff check src tests tools` passed; `tools/check_docs.py` passed.

## Files modified in this round

- `src/smi_monitoring/recent/sample.py`
- `docs/monitoring.md`
- `implementation-roadmap/source/plan_source.json`
- `implementation-roadmap/plan.json`
- `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`
- `.scratch/pilot-roadmap/contracts/S19-contract.md`
- `.scratch/pilot-roadmap/reviews/S19-constraints.md`
- New tests: `tests/test_s19_r1_fixes.py`, `tests/test_s19_r1_proofs.py`
- Logs: `.scratch/pilot-roadmap/implementor/S19-r2-fix-C1-failing.log`, `S19-r2-fix-C1-passing.log` and `S19-r2-fix-C4-proof.log` (same directory)

No existing test file, helper, fixture, `tools/`, `conftest.py`, CI, AGENTS.md or CLAUDE.md file was edited in this round.
