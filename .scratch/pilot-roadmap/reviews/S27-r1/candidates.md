# S27 review round 1 candidates

Pinned head: b489f0002e9ddbf234e640c61ca57ae3597516d7
Diff base: 4e1fd3027f19a5752535dc59ecb6999ec661068b
Required PRE-EXISTING comparison base: 1ca76ac785fa34728de4768471ac0b3a241f5586

Four fresh hunters completed. L3 reported NO CANDIDATES; its probe list is in hunt-L3.md. Six distinct candidates remain; no duplicate classes were merged, no decided finding was retained without new evidence, and no S21/S26-only candidate remains. Plan-gate intent questions are in plan-gate.md and are not findings. All proposals are MINOR: C1 is rare real input; C2-C4 are synthetic-only; C5-C6 are real doc drift. PRE-EXISTING count: 0. Votes are kept separately.

# C1

Lens(es): L1
Tag: spec-intent / hostile-input / behaviour-change / test-gap
Proposed severity: MINOR
Input classification: REAL
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_tasks/plans/__init__.py` reports the package absent; old supplementation owner has no check_steps or new plan projection. Evidence: `baseline-L1.txt`.
Decided-list check: no duplicate of S27-decided.md; not an S21/S26 finding.

## S27-R1-L1-1

- Class: `spec-intent`, `C3 hostile-input`, `C6 behaviour-change`, `test-gap`.
- Severity: MINOR (rare, reachable valid timestamp spelling).
- Location: `src/smi_tasks/plans/__init__.py:695`.
- Expected: Contract AC6 and S27-G29 require `published_from` and `published_before` to compare as instants, with authorized steps when they equal the approved scope. The malformed-time refusal applies to a time that is not ISO with an offset. AC18 preserves admitted scope documents. The installed admission validator, `src/smi_ingestion/adapters/keyword_fixture.py:36`, accepts these timestamp strings up to 100 characters.
- Actual: The new shared `_instant` refuses any timestamp over 64 characters. A valid 76-character ISO spelling (`2026-10-01T00:00:00.` + 50 zeroes + `+00:00`) is refused as `invalid_acquisition_plan_steps` even though it represents the exact approved instant. More consequentially, an ordinary proposal with that spelling successfully saves, receives human approval and submits a task, but `_approved` then classifies its legitimate saved scope as unavailable; even canonical short proposed times return `acquisition_plan_not_available`.
- Provenance: REAL public input. The probe uses `Live.submit` -> installed proposal save/approval/task submission and the public `AcquisitionPlan.check_steps`, against real isolated PostgreSQL. It does not edit SQL rows, stub the compared scope, or call a provider.
- All instances: `_instant` is shared by `_broad_scope` for proposed broad steps (`:725`) and saved approved scope (`:742`), and by `_refusals` (`:754`). Both `published_from` and `published_before` are affected, for both planned keyword routes. The existing instant-equivalence case in `tests/test_s27_reads.py` exercises short `Z`/offset spellings only.
- Reproduction: `probes-L1/test_time_spelling.py` contains three failing public-path tests. Run from the source checkout, with the lead's database lease:

```sh
S27_SOURCE=/Users/makinarocks/smi-h2/sources/review/20fc131cf99a4eef8d9d725a82bb2474/tree
S27_PROBES=/Users/makinarocks/smi-h2/outputs/review/20fc131cf99a4eef8d9d725a82bb2474/dispatches/S27-r1-review/probes-L1
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$S27_SOURCE/src:$S27_SOURCE/tests" /opt/miniconda3/bin/uv run --locked python -m pytest -c "$S27_SOURCE/pyproject.toml" -p no:cacheprovider "$S27_PROBES/test_time_spelling.py" -q -s --basetemp="$S27_PROBES/tmp"
```

Literal output (complete pytest output retained in `probes-L1/pytest-time-spelling.log`; managed run `review-20261227022535-32094`):

```text
long_scope= False timestamp_length= 76 result= {'error': 'invalid_acquisition_plan_steps'}
Flong_scope= True timestamp_length= 76 result= {'error': 'invalid_acquisition_plan_steps'}
Fstored_valid_timestamp_length= 76 canonical_steps_result= {'error': 'acquisition_plan_not_available'}
F
```

```text
3 failed, 1 warning in 2.12s
```

The expected status in all three tests is `authorized`. This finding is absent from the decided list.


---

# C2

Lens(es): L2
Tag: hostile-input
Proposed severity: MINOR
Input classification: SYNTHETIC
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_tasks/plans/__init__.py` reports the package absent; old supplementation owner has no check_steps or new plan projection. Evidence: `baseline-L2.txt`.
Decided-list check: no duplicate of S27-decided.md; not an S21/S26 finding.

# S27-RK-L2-1 — Damaged stored scopes remain available to `check_steps`

- Class: `hostile-input` (C3.7, C5.5).
- Severity: MINOR (synthetic-only damaged input).
- Location: `src/smi_tasks/plans/__init__.py:736` (`_approved`, especially lines 741–746).
- Expected: AC6 and S27-G29/G30 require `acquisition_plan_not_available` for an unreadable stored scope. `docs/tasks.md:681` repeats that a task without a readable planned scope raises this code. The existing admission owners reject empty discovery queries/subjects and invalid targets/policies.
- Actual: `_approved` checks a partial shape, accepts the damaged authority and returns `authorized` or compares against the damaged value to return `successor_required`. It does not use the admission validation rules. No source request is made by this read, but its authorization result is incorrect.
- Provenance/classification: **synthetic damaged input under REVIEW.md's definition**. A real task is created through the installed approved-proposal producer (`Live.submit`), but the damaged scope is produced only by this probe's SQL UPDATE. No tree file or documented caller/user path was identified that produces these malformed scope values. The public `AcquisitionPlan.check_steps` read is real. AC6/E206 and the hostile-input instructions explicitly require testing damaged storage, but that test requirement does not establish a production producer for the damaged input. Severity is therefore capped at MINOR.
- Reproduction: `probes-L2/test_hostile.py::test_damaged_authority`, first managed run `review-20261227022323-29065`. Literal output in `probes-L2/hostile-stdout.log`:

```text
AUTH empty query => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_query_not_approved']}, {'number': 2, 'reasons': []}]}
AUTH empty subjects => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_subject_not_approved']}, {'number': 2, 'reasons': []}]}
AUTH empty policy route => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_route_not_approved']}]}
AUTH missing points => {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
AUTH bad capability => {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
AUTH bad target => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_identity_not_approved']}]}
```

- All found instances: `discovery.query=''`; `discovery.subject_ids=[]`; `supplementation_policy.route=''`; removal of `supplementation_policy.expected_information_value`; `capability=5`; `profile_supplement.native_id='bad'`. The `version='future'` control is deliberately excluded: that bounded operator text is admitted by `SupplementationPolicy.validate`.

## Reproduction command

Run from the source cwd, with a review DB lease. Set `SRC` to this source tree and `OUT` to this dispatch directory. Each finding's test selector can be substituted for `SELECTOR`:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SRC/src:$SRC/tests" \
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- \
  /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -m pytest \
  -c "$SRC/pyproject.toml" -p no:cacheprovider -p conftest -s -q \
  "$OUT/probes-L2/test_hostile.py::SELECTOR"
```

Additional probes: 529 exact text comparisons across CJK/Latin attachment, fragments, NFC/NFD/accent forms, full-width text, case-folding controls, empty/whitespace/punctuation/emoji and exclusion/negation text; 16 invalid CLI forms including abbreviations, a 5,000-digit number and full-width digits; deep JSON and positive/negative huge integer controls; combined damaged-step worker recovery; legal-shape damaged knowledge support. These found no additional candidate. Real first-save filesystem errors passed `tests/test_s27_checkpoints.py::test_e134_a_failed_first_save_keeps_each_ranked_candidate` and `::test_e136_a_failed_live_save_keeps_the_ranked_record` in the first managed run. The first malformed knowledge-support probe was rejected at the schema CHECK before its read; the corrected legal-shape probe returned 0 without error. One follow-up launch failed to import the external conftest before running tests; the corrected invocation above completed. Source `git status --short` remained empty.


---

# C3

Lens(es): L2
Tag: hostile-input
Proposed severity: MINOR
Input classification: SYNTHETIC
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_tasks/plans/__init__.py` reports the package absent; old supplementation owner has no check_steps or new plan projection. Evidence: `baseline-L2.txt`.
Decided-list check: no duplicate of S27-decided.md; not an S21/S26 finding.

# S27-RK-L2-2 — Nonexistent assertion and metric references are counted as available support

- Class: `hostile-input` (C3.7).
- Severity: MINOR (synthetic-only damaged input).
- Location: `src/smi_tasks/plans/__init__.py:642`–650 (`_availability`); counts at line 667.
- Expected: AC11/G23 requires unreadable support and unreadable counts for “a reference that the workspace does not have”; the other step members remain readable. AC1 requires exact support references. A well-formed UUID does not establish ownership or existence of the referenced assertion/metric.
- Actual: `_availability` discards `assertion_ids` and `metric_ids` and validates only observation/derivation pairs. A saved reference naming a nonexistent assertion or metric passes and is reported as one available support member.
- Provenance/classification: **synthetic damaged input under REVIEW.md's definition**. The broad/detail task and saved observation/derivation come from real producers, but the nonexistent assertion/metric reference is produced only by this probe's SQL replacement with canonical UUID `00000000-0000-0000-0000-00000000007b`. No tree file or documented caller/user path was identified that produces such a false reference. Owner read and loopback HTTP TR2 are real; no source row or validity result is mocked. Severity is therefore capped at MINOR.
- Reproduction: `probes-L2/test_hostile.py::test_nonexistent_assertion_support`; managed run `review-20261227022615-32836`, exit 0. Literal output in `probes-L2/followup2-stdout.log`:

```text
SUPPORT_UNKNOWN assertion_ids owner_marker= None HTTP= 200 counts= 1 1
SUPPORT_UNKNOWN metric_ids owner_marker= None HTTP= 200 counts= 1 1
```

- All affected instances: every `basis`, `matched` and `collected` reference of a recorded step or decision row, and legacy `basis`/`support` references. The step and decision read loops, including a legacy step, all use the same `_availability` function; its cache key also excludes both ID lists, so an earlier valid pair cannot distinguish a later invalid reference. Both assertion and metric ID families were reproduced.

## Reproduction command

Run from the source cwd, with a review DB lease. Set `SRC` to this source tree and `OUT` to this dispatch directory. Each finding's test selector can be substituted for `SELECTOR`:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SRC/src:$SRC/tests" \
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- \
  /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -m pytest \
  -c "$SRC/pyproject.toml" -p no:cacheprovider -p conftest -s -q \
  "$OUT/probes-L2/test_hostile.py::SELECTOR"
```

Additional probes: 529 exact text comparisons across CJK/Latin attachment, fragments, NFC/NFD/accent forms, full-width text, case-folding controls, empty/whitespace/punctuation/emoji and exclusion/negation text; 16 invalid CLI forms including abbreviations, a 5,000-digit number and full-width digits; deep JSON and positive/negative huge integer controls; combined damaged-step worker recovery; legal-shape damaged knowledge support. These found no additional candidate. Real first-save filesystem errors passed `tests/test_s27_checkpoints.py::test_e134_a_failed_first_save_keeps_each_ranked_candidate` and `::test_e136_a_failed_live_save_keeps_the_ranked_record` in the first managed run. The first malformed knowledge-support probe was rejected at the schema CHECK before its read; the corrected legal-shape probe returned 0 without error. One follow-up launch failed to import the external conftest before running tests; the corrected invocation above completed. Source `git status --short` remained empty.


---

# C4

Lens(es): L2
Tag: hostile-input / response-size
Proposed severity: MINOR
Input classification: SYNTHETIC
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_tasks/plans/__init__.py` reports the package absent; old supplementation owner has no check_steps or new plan projection. Evidence: `baseline-L2.txt`.
Decided-list check: no duplicate of S27-decided.md; not an S21/S26 finding.

# S27-RK-L2-3 — Oversized pinned version values make the whole plan unreadable

- Class: `hostile-input` (C3.6/C3.7; response-size).
- Severity: MINOR (synthetic-only damaged input).
- Location: `src/smi_tasks/plans/store.py:404`; `src/smi_tasks/status.py:253`–255 and 269–273.
- Expected: AC11 and `docs/tasks.md:673` require an unreadable marker at the smallest member holding a damaged stored value, with other plan members and the task still readable. The source policy version is bounded to 100 characters by `SupplementationPolicy.validate`; capability and selection versions are pinned finite metadata.
- Actual: plan JSON policies are checked only as objects, and TR2 accepts an arbitrarily large string as each version. The existing reply budget subsequently replaces the entire `plan` with `task_status_unreadable`, losing both healthy steps, their reasons/counts/bounds and the other statement items.
- Provenance/classification: **synthetic damaged input under REVIEW.md's definition**. An actual completed broad/detail task is produced first, but the oversized version is produced only by this probe's SQL replacement with 200,000 U+0001 characters (1,200,000 bytes in escaped JSON). No tree file or documented caller/user path was identified that can produce these oversized version values; ordinary policy admission bounds the value-policy version. The HTTP TR2 route is real. AC11 requires tolerance of damaged storage, but no production producer of this damaged value was established. Severity is therefore capped at MINOR.
- Reproduction: `probes-L2/test_hostile.py::test_oversize_plan_version_http`; managed run `review-20261227022615-32836`, exit 0. Literal output:

```text
HTTP_OVERSIZE value_policy => 200 error= None plan_state= unreadable plan_keys= ['state', 'code'] json_bytes= 3607
HTTP_OVERSIZE capability => 200 error= None plan_state= unreadable plan_keys= ['state', 'code'] json_bytes= 3607
HTTP_OVERSIZE selection_policy => 200 error= None plan_state= unreadable plan_keys= ['state', 'code'] json_bytes= 3607
```

- All found leaf families: `value_policy.version` (echoed twice, including `value_policy_version`), `capability.registry_version`, and `selection_policy.version`. The legacy `value_policy` projection at `store.py:396` uses the same object-only guard. Smaller overlong values also pass unchanged through the owner/TR2 version projection (the first probe used 5,000 characters); the demonstrated whole-plan loss occurs when the reply budget is exceeded.

## Reproduction command

Run from the source cwd, with a review DB lease. Set `SRC` to this source tree and `OUT` to this dispatch directory. Each finding's test selector can be substituted for `SELECTOR`:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SRC/src:$SRC/tests" \
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- \
  /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -m pytest \
  -c "$SRC/pyproject.toml" -p no:cacheprovider -p conftest -s -q \
  "$OUT/probes-L2/test_hostile.py::SELECTOR"
```

Additional probes: 529 exact text comparisons across CJK/Latin attachment, fragments, NFC/NFD/accent forms, full-width text, case-folding controls, empty/whitespace/punctuation/emoji and exclusion/negation text; 16 invalid CLI forms including abbreviations, a 5,000-digit number and full-width digits; deep JSON and positive/negative huge integer controls; combined damaged-step worker recovery; legal-shape damaged knowledge support. These found no additional candidate. Real first-save filesystem errors passed `tests/test_s27_checkpoints.py::test_e134_a_failed_first_save_keeps_each_ranked_candidate` and `::test_e136_a_failed_live_save_keeps_the_ranked_record` in the first managed run. The first malformed knowledge-support probe was rejected at the schema CHECK before its read; the corrected legal-shape probe returned 0 without error. One follow-up launch failed to import the external conftest before running tests; the corrected invocation above completed. Source `git status --short` remained empty.


---

# C5

Lens(es): L4
Tag: doc-drift
Proposed severity: MINOR
Input classification: REAL
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:docs/knowledge.md` and `:docs/data-model.md` have no new reconcile_support_runs/plan claims; `:docs/adr/0028-finite-acquisition-plans.md` is absent. Evidence: `baseline-L4.txt`.
Decided-list check: new doc evidence conflicts with accepted behavior; no attempt to reopen bounded reconciliation or the publication_support exception.

## S27-R1-L4-1 — A bounded reconciliation is documented as exhausted after one call

- Class: `doc-drift` (C4.8).
- Severity: MINOR.
- Location: `docs/knowledge.md:214`; implementation: `src/smi_knowledge/store.py:284` and `src/smi_knowledge/store.py:298`.
- Expected: Contract AC13 permits a bound per call; E116 explicitly requires five purgeable copies with limit 2 to return `2, 2, 1`. The documentation must distinguish a bounded call from an exhausted backlog.
- Actual: The new method paragraph says, without qualification, “A second call returns 0,” immediately after describing `limit`. With more withdrawn copies than the limit, the second call purges another batch and returns 2.
- Provenance: REAL, using the repository's `Copies` / `RetrievalFixture.batch` producer, five normally ingested and published observations, and the public `KnowledgeStore.reconcile_support_runs` method on real PostgreSQL. `synthetic=False`; external data is simulated. The fixture's policy helper withdraws retention, an installed supported policy state. No hand-built knowledge assertion rows.
- Reproduction: run the saved `probes-L4/doc_behaviors.py` through the required managed wrapper:

  ```sh
  PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python /Users/makinarocks/smi-h2/outputs/review/20fc131cf99a4eef8d9d725a82bb2474/dispatches/S27-r1-review/probes-L4/doc_behaviors.py
  ```

  Literal output (exit 0; `probes-L4/doc-behaviors.log`):

  ```text
  reconcile_support_runs(limit=2), four calls: [2, 2, 1, 0]
  ```

- All instances found: the unconditional second-call-zero statement occurs at `docs/knowledge.md:214`. `docs/tasks.md:974` correctly distinguishes an unbounded call.
- Decided-list check: this is new documentation evidence, not a challenge to AC13/E116 or a decided finding. The code's bounded behavior agrees with the contract.


---

# C6

Lens(es): L4
Tag: doc-drift
Proposed severity: MINOR
Input classification: REAL
PRE-EXISTING: no
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:docs/knowledge.md` and `:docs/data-model.md` have no new reconcile_support_runs/plan claims; `:docs/adr/0028-finite-acquisition-plans.md` is absent. Evidence: `baseline-L4.txt`.
Decided-list check: new doc evidence conflicts with accepted behavior; no attempt to reopen bounded reconciliation or the publication_support exception.


## S27-R1-L4-2 — The new ADR omits the no-plan exception for legacy publication recovery

- Class: `doc-drift` (C4.3, C4.8).
- Severity: MINOR.
- Locations: `docs/adr/0028-finite-acquisition-plans.md:20`; also `docs/data-model.md:1639`. Implementation: `src/smi_tasks/plans/__init__.py:141`.
- Expected: Contract AC10 explicitly says “A task whose attempt has `publication_support` gets no plan.” E185 covers both a saved legacy document and no document. The documentation must retain this exception.
- Actual: ADR 0028 says “A task from before S27 that is not finished gets a plan at its next run.” The data-model description likewise says `acquisition_plans` holds a row for each keyword-scope task that a worker ran. An unfinished pre-S27 task already in publication recovery gets no plan rows on its next run; it finishes with a `legacy` or `not_recorded` plan projection.
- Provenance: REAL legacy persisted rows recorded by the base implementation, restored through `tests/s27_legacy.py:restore` from `tests/fixtures/s27/publishing-document.json` and `publishing.json`. The normal public worker finishes both tasks. The HTTP boundary rejects any unexpected source request; both make zero requests. No synthetic new plan row is inserted.
- Reproduction: the same managed command and saved probe above. Literal output (exit 0; `probes-L4/doc-behaviors.log`):

  ```text
  publishing-document {'before_status': 'publishing', 'before_outcome': None, 'outcome': 'usable_update', 'plan_state': 'legacy', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
  publishing {'before_status': 'publishing', 'before_outcome': None, 'outcome': 'usable_update', 'plan_state': 'not_recorded', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
  ```

- All instances found: the unqualified next-run promise at ADR 0028 line 20 and the unconditional worker-ran row description at `docs/data-model.md:1639`. The implementation docstring at `src/smi_tasks/plans/__init__.py:131` correctly states the exception.
- Decided-list check: this does not dispute S27-Q10/G15/AC10. It is new evidence that the active ADR and data-model prose do not describe that accepted exception.

Probes completed without other candidates: `tools/check_docs.py` (links, ERD, instruction symlinks and freshness all passed); selected no-DB doc/registry/schema tests in `tests/test_s27_docs.py` and `tests/test_task_parity.py` (22 passed, 17 deselected); `node --test tests/client/task-plan.test.mjs` (16 passed). Logs are under `probes-L4/`. No full suite or live-provider call was run. DB lease was released after the focused probe. Two initial managed probe launches failed at import before DB access because the wrapper clears `PYTHONPATH`; the saved successful probe sets its explicit tracked source/test import paths internally.
