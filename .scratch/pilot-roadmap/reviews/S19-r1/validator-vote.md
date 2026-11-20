# S19 round 1 — validator vote (blind third vote)

Identity: role validator, generation 549c51437dd544dd881f73f211b36ad3, dispatch S19-r1-validate.
Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/549c51437dd544dd881f73f211b36ad3/tree; `git rev-parse HEAD` = 357833f91512955861d348f7aefbb26875a8d2d8 (equals pinned SHA); `git branch --show-current` = (empty, detached HEAD).
Scope: `git diff b1f744d HEAD -- src tests docs implementation-roadmap`. Inputs read: candidates.md, S19-contract.md, S19-constraints.md, S19-r1-summary.md, check record, run log, harness/REVIEW.md, harness/templates/voter.md, the spec. I did not open claude-votes.md, hunt-*.md, probes-* or any isolation-list path. I did not rerun the full suite. The check record (exit 1, three expected PROTECTED_CHANGE) and the run log (3307 passed) agree with each other and with what I found.

Own probes are in the scratchpad (outside the worktree): `.../scratchpad/c1probe.py` (pure function) and `.../scratchpad/c1db/test_validator_c1.py` (real PostgreSQL through the managed wrapper, run `validator-20261120110246-70407`). Nothing was written in the worktree.

---

## C1 — `receipt_projection` raises `OverflowError` — REAL, MINOR (own_repro=true)

Evidence. I ran it against real PostgreSQL with the managed wrapper (`dbtest_lock.sh --managed validator -- uv run --locked python -m pytest -s -q <scratch>/c1db/test_validator_c1.py`). The test saves a live window with `save_live_window` and then rewrites one acquisition value with the same `tamper` SQL that `tests/test_s19_live_windows.py` uses. Then it calls `recent.read_window`. Literal output (run validator-20261120110246-70407):
```
STORED elapsed_seconds=10000000000000000000... len=401
READ RAISES OverflowError int too large to convert to float
STORED elapsed_seconds=-1000000000000000000... len=402
READ RAISES OverflowError int too large to convert to float
STORED retrieved_at=9999-12-31T23:59:59-... len=25
READ RAISES OverflowError date value out of range
STORED retrieved_at=0001-01-01T00:00:00+... len=25
READ RAISES OverflowError date value out of range
STORED elapsed_seconds=10000000000000000000... len=31
READ OK {... 'retrieval_bound_seconds': None} class incomplete
4 failed, 1 passed
```
Traceback: `store.py:343` `**receipt_projection(row['acquisition'])` → `sample.py:36` → `route.py:28` `result.astimezone(timezone.utc)`. The `except` at `route.py:29` catches only ValueError/AttributeError/TypeError. `sample.py:40` `math.isfinite(bound)` raises on an int that is too large for a float. PostgreSQL JSONB keeps the 401-digit number, and psycopg decodes it as a Python int, so a stored row can hold this value. The pure probe `c1probe.py` gives the same result for `receipt_projection` and `live_page_sample`.
Requirement. R22/R79 require "no exception" for unusable `retrieved_at`. AC2 requires `null` for any `elapsed_seconds` that is not a finite number from 0 to 20. The `sample.py:3-4` docstring says it never raises for malformed values. At b1f744d a window with these values reads correctly, so the S19 change makes the whole window unreadable. That also breaks every composed read of it (volume/semantic detect and reads, promotion).
Severity is MINOR: the input is rare (legacy or hand-edited acquisition JSON only). The trusted writer cannot produce these values.

**Correction instruction (if accepted).**
- Behaviour to reach (AC2, R16, R22, R79, constraint 4): `receipt_projection` and therefore `live_page_sample`, `read_window` and `read_window_in_transaction` never raise for any stored `elapsed_seconds` or `retrieved_at`. A huge int (positive or negative) gives `retrieval_bound_seconds: null`. A timezone-aware `retrieved_at` whose UTC conversion is out of range gives `metrics_retrieved_at: null`. Each of these windows is class `incomplete`. All other values give the same result as today.
- Regression test to commit first: a new test file, for example `tests/test_s19_receipt_overflow.py` (constraint 14: do not edit an existing test file). Test `test_r16_r22_overflowing_receipt_values_are_unrecorded`, parametrized over `('elapsed_seconds', 10**400)`, `('elapsed_seconds', -10**400)`, `('retrieved_at', '9999-12-31T23:59:59-05:00')` and `('retrieved_at', '0001-01-01T00:00:00+05:00')`. Build the window with `save_live_window` plus the tamper SQL. Expected: `read_window` returns, the affected projection is `None`, and `live_page_sample(window) == 'incomplete'`. Also add a pure-function case for `receipt_projection` with the same inputs.
- Scope limits: change only `src/smi_monitoring/recent/sample.py`. Possible fixes are to catch `OverflowError` around the `instant` call, and to check the range before `math.isfinite` or catch `OverflowError` there. Do not change `route.instant`. Its write-path behaviour is installed and outside S19 (constraint 30), and the root cause there is pre-existing. No schema, write or doc change is needed. Non-binding: the hardening of `route.instant` on the write path could be a separate ticket.

## C2 — unscoped v1-only sentences next to the live-page text — REAL, MINOR (own_repro=true, by reading)

Evidence. I read `docs/monitoring.md:214-237` and `:256-299` at the review head.
- Instances 1 and 2 are real. They come after the live-page paragraphs (`:214-226`) and use the general subject "The assessment": `:231` "The collection is partial or missing." (listed as a `not_assessable` condition) and `:237` "A valid comparison below the threshold saves `no_change`." Under `distinct-post-volume-live-page-v1`, a pair of live windows always has partial collection and can be assessable (`recent/sample.py:65`). A saturated non-crossing gives `not_assessable` with comparison `null` (R6, R53), not `no_change`. A reader of that section gets a wrong rule for the live-page version.
- Instances 3, 4 and 5 are adequately scoped. `:288` and `:269` are the v1 description. The live-page paragraph that follows (`:290-297`) says it "replaces only the complete-collection check" and states the saturated non-crossing rule explicitly. `:195` and `:200` are in the list that names `distinct-post-volume-v1`. These sentences are true for v1 and do not misstate behaviour.
- Instance 6 (`alerts/AGENTS.md:5`) has the same general-rule-then-exception structure as 3-5, and the added paragraph `:15` states the replacement. This alone is a weak instance (non-binding to fix).
Requirement: AC13, constraint 15 (docs/monitoring.md describes both versions) and REVIEW.md "Docs ... that state behaviour the code no longer has". Severity MINOR (doc drift).

**Correction instruction (if accepted).**
- Behaviour to reach (AC13, R27, constraint 15): in `docs/monitoring.md` §Configured quantitative volume assessments, scope the `not_assessable` condition list and the `no_change` sentence to `distinct-post-volume-v1`, or add the live-page exception next to them. For example: "Under `distinct-post-volume-v1`, ..." and "Under the live-page version, a saturated detection below the threshold is `not_assessable` (see above)." Keep the headings. Use ASD-STE100 (short sentences). Make no claim about freshness or an earliest time (constraint 26).
- Regression test to commit first: none is binding (constraint 28 makes the writing rule a review-reading check). Optional and non-binding: a new-file doc test that checks that the paragraph with "A valid comparison below the threshold saves `no_change`" names `distinct-post-volume-v1`.
- Scope limits: only `docs/monitoring.md:228-237`. Optionally change `alerts/AGENTS.md:5` (protected path: product owner approval needed). Do not rewrite instances 3-5. Do not change headings or code.

## C3 — spec/plan say live-page versions are "registered only when W02 is accepted" — PRODUCT DECISION (own_repro=true)

Evidence: `git grep -n "registered only when W02" 357833f -- implementation-roadmap` gives `specs/19-monitoring-depth-and-timing.md:35`, `plan.json:1057` and `source/plan_source.json:1675`. The text is unchanged from b1f744d. The code has both versions in the constructor allowlists. The approved contract (Status line and AC9) says "implemented and selectable by trusted owner construction".
Two readings. (a) The roadmap spec and plan are living documents. "Registered" then means present in the owner allowlists, so the text is now stale and must change with the S19 approval (MINOR doc drift). (b) The spec is the input requirement. The plan gate approved it with changes, and the contract records the change. "Registered" can also mean "registered in product composition", which is still true (no product path selects the versions, constraint 1). In that reading, the implementor must not edit the requirement text. The constraints and REVIEW.md do not say whether implementation-roadmap specs must follow the contract. CLAUDE.md's alignment rule covers `docs/`.

**Correction instruction (if the product owner selects reading (a)).**
- Behaviour to reach: the three sentences say the same thing as the contract. For example: "The live-page versions are implemented and selectable only by trusted owner construction; no product path selects them until W02 is accepted; installed v1 behavior is unchanged." Change `plan.json` and `source/plan_source.json` together. Use the repository's generator for `plan.json`, if one exists.
- Regression test: none (text only). Run the docs stage of `tools/check.py`.
- Scope limits: only those three sentences. Do not change `plan.json:1040` or spec `:11` ("enabled only under an accepted W02"), which are still true. No code change.

## C4 — contract rows with no test proof — REAL, MINOR, narrowed (own_repro=true, by reading)

Evidence by instance:
1. R69 semantic form field: REAL gap. `git grep -n "semantic-assessments" -- 'tests/test_s19_*.py'` has no output. R69 names POST `/monitoring/semantic-assessments` with an extra `method_version` field as a row input. The code is correct by reading (`smi_review/app.py:506-507` key-set check gives `invalid_form`), but nothing verifies the contract row.
2. R69 query parameter: NOT a gap for volume. `tests/test_s19_live_volume.py:482` accepts 303, but `:486-487` then asserts that the volume `history` versions equal `{V1}`. A live-page assessment created by the query parameter would therefore fail the test. The semantic query parameter is not tested, the same as instance 1.
3. R33: the semantic quality packet is tested (`test_s19_live_semantic.py:366-377`). The volume quality packet and `smi_monitoring.context` investigation over a live-page alert are untested: the grep for `investigate|AlertInvestigations` in S19 tests has no output. R33 names these consumers. This is a REAL gap.
4. R41: only the key set of `read_window` and `read_window_in_transaction` is tested. By reading, `promotion/store.py:51-70` uses only `observations` and `support_permitted`, so the new keys are harmless. The row still names the `smi_review`, context, promotion and quality callers. This is a weak gap (MINOR at most).
5. R62: NOT a gap. The two tests together cover the full closed list of constraint 25. The volume test covers the windows, poll occurrences, observations and volume tables, plus `read_window`, `timeline`, the poll read and the volume reads. The semantic test covers the semantic table and the semantic reads. A table that has no rows for that test's path cannot hold the token.
None of the instances shows wrong behaviour. The defect is missing contract-row proof (REVIEW.md: tests must verify the contract). Severity MINOR.

**Correction instruction (if accepted).** Add new test files only (constraint 14).
- `test_r69_semantic_form_and_query_method_version_are_rejected`. Input: the review app with a live window (the R69 setup). POST `/monitoring/semantic-assessments` with the valid form plus `method_version` set to `bounded-quality-controversy-live-page-v1` and then to v1. After that, the same POST without the field but with `?method_version=<live>`. Expected: 422 with `invalid_form` and zero rows in `monitoring_semantic_assessments` and its request table for the field cases. The query case creates no assessment whose version is the live-page version, and every version in semantic `history` is `bounded-quality-controversy-v1`.
- `test_r33_volume_consumers_show_collection_saturated`. Input: an R37 live-page volume assessment with its alert. Run `OperationalReviews.export('alert' ...)` (the volume packet kind the code uses) and `AlertInvestigations.investigate('quantitative', alert_id, ...)` with simulated I/O only. Expected: `collection_saturated` appears verbatim in the packet and in the investigation's alert projection. Add a semantic `investigate` case as well.
- Optional and non-binding for R41: a promotion over a live window gives the same result as for an offline window with the same selection.
- Scope limits: tests only, no `src/` change. Do not add a test for R62. Do not edit the existing S19 test files: they are new in this range, but treat them as fixed after review unless the coordinator allows a change.

## C5 — acquisition constants duplicated in `sample.py` — NOT REAL (own_repro=true)

Evidence: `git grep -n "MAX_SECONDS\|MAX_RETRIEVAL_SECONDS\|'x-recent-search-v1'"` shows `polling/route.py:19,23,153` (`'x-recent-search'`, 20, `'x-recent-search-v1'`). These are equal to `recent/sample.py:14-16`. Nothing differs at the review head, so no wrong result exists. The dependency direction (polling depends on recent) prevents the import, and the hunter agrees. AC4 defines the literal `x-recent-search-v1` and AC2 the literal 20 as contract values, so `sample.py` implements the contract directly. It does not copy an emitter detail. REVIEW.md lists cleanup and speculative risk as "not a finding". Non-binding suggestion: a new-file test that asserts `polling.route.MAX_SECONDS == recent.sample.MAX_RETRIEVAL_SECONDS` and checks the version literal would guard against drift.

**Correction instruction (only if accepted against this vote).** Add a new test file with `test_sample_constants_match_live_route` (asserts on the route, version and seconds constants). Make no `src/` change.

## C6 — one long sentence in `docs/costs.md:289` — NOT REAL (own_repro=true)

Evidence: the changed sentence is "Its cost operation records the human monitoring operator who started it, the selected method version (`bounded-quality-controversy-v1` in the product; the implemented `bounded-quality-controversy-live-page-v1` is not enabled), the configured scope and rates, and the final token usage." It is accurate: the cost operation records the selected version (constraint 10), and the product uses v1 (constraint 1). The binding writing rule in constraint 15/28 covers `docs/monitoring.md` and the decision file only, not `docs/costs.md`. REVIEW.md says style is not a finding, and the sentence misstates nothing. The base sentence was already a long list sentence. Non-binding suggestion: split it into "Its cost operation records ... and the final token usage. The product uses `bounded-quality-controversy-v1`; the implemented `...-live-page-v1` is not enabled."

**Correction instruction (only if accepted against this vote).** In `docs/costs.md:289`, split the parenthesis into a separate short sentence. Keep both version strings exactly (R32). Do not change headings and add no test.

---

Votes by kind: REAL 3 (C1, C2, C4; all MINOR), NOT REAL 2 (C5, C6), PRODUCT DECISION 1 (C3).

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
```
