# S27 round 1 independent blind votes

Pinned head: b489f0002e9ddbf234e640c61ca57ae3597516d7

Two independent fresh voters per candidate, without hunter reports, other candidates or other votes. All PostgreSQL probes used the managed review wrapper, one active database command at a time. Each voter independently reproduced its assigned candidate. Individual evidence and literal output follow; candidate records remain in candidates.md without votes.

## C1 / claude-1

Source: `vote-C1-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

AC6 requires times to compare as instants and `authorized` for equal steps; its malformed-time refusal names non-ISO or offset-free times. S27-G29 explicitly binds instant equality; contract gap Q16 clarifies that text spelling is free. AC18 retains admitted scope documents. No binding 64-character limit exists.

At head b489f000, `src/smi_tasks/plans/__init__.py:695` rejects a time over 64 characters, despite `validate_keyword_scope` admitting up to 100. My 76-character `2026-10-01T00:00:00.` + 50 zeroes + `+00:00` parses equal to the canonical short time and passes the installed public proposal save, human approval, and task submission on both routes. No row tampering or provider call is involved. The rare but publicly admitted spelling warrants MINOR.

Own probe: `probes-vote-C1-1/test_vote_timestamp.py`, run through `dbtest_lock.sh --managed review` using the managed interpreter, explicit source config/PYTHONPATH, disabled bytecode/cache and assigned basetemp. Run ID: `review-20261227023253-39931`. Full output: `probes-vote-C1-1/pytest-full.log`.

Literal output:
```text
route=live long_at=none length=76 saved_exact=True result={'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}]}
.route=offline long_at=none length=76 saved_exact=True result={'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}]}
.route=live long_at=proposed length=76 saved_exact=True result={'error': 'invalid_acquisition_plan_steps'}
Froute=offline long_at=proposed length=76 saved_exact=True result={'error': 'invalid_acquisition_plan_steps'}
Froute=live long_at=saved length=76 saved_exact=True result={'error': 'acquisition_plan_not_available'}
Froute=offline long_at=saved length=76 saved_exact=True result={'error': 'acquisition_plan_not_available'}
4 failed, 2 passed, 1 warning in 2.77s
```

---

## C1 / claude-2

Source: `vote-C1-claude-2.md`

# C1 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true
Input classification: REAL (public proposal save, human approval, task submission, and public `check_steps`; no SQL tampering or provider call).

Evidence:
- AC6 requires `published_from` and `published_before` to compare as instants and equal steps to return `authorized`; S27-G29 confirms this. AC18 preserves admitted scope documents.
- `src/smi_ingestion/adapters/keyword_fixture.py:36` admits timestamp strings through 100 characters; new `src/smi_tasks/plans/__init__.py:695` rejects lengths above 64 in `_instant`, shared by proposed and approved scope validation.
- Independent probe `probes-vote-C1-2/test_c1_independent.py` uses a canonical control plus both endpoints with 50 zero fractional digits (76 characters). Python ISO parsing confirms equality before public admission/checking.
- Ran the managed review interpreter via `dbtest_lock.sh --managed review -- ... python -m pytest -c "$SOURCE/pyproject.toml" -p conftest -p no:cacheprovider "$OUT/probes-vote-C1-2/test_c1_independent.py" --basetemp="$OUT/probes-vote-C1-2/tmp" --tb=short -q -s`, with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH="$SOURCE/src:$SOURCE/tests"`, and the lead's DB lease.
- Managed run: `review-20261227023418-41517`, pinned head `b489f0002e9ddbf234e640c61ca57ae3597516d7`. Full literal output: `probes-vote-C1-2/pytest-full.log`.
```text
control: {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
.key=published_from stored_length=20 proposed_length=76 result={'error': 'invalid_acquisition_plan_steps'}
Fkey=published_before stored_length=20 proposed_length=76 result={'error': 'invalid_acquisition_plan_steps'}
Fkey=published_from stored_length=76 proposed_length=25 result={'error': 'acquisition_plan_not_available'}
Fkey=published_before stored_length=76 proposed_length=25 result={'error': 'acquisition_plan_not_available'}
4 failed, 1 passed, 1 warning in 2.78s
```
- Both branches are reachable through legitimate public input. This is a rare valid spelling, so MINOR under REVIEW.md. The source remains clean and the DB lease was released.

---

## C2 / claude-1

Source: `vote-C2-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC6 requires `acquisition_plan_not_available` for “a task with a scope that is not readable”; binding S27-G29 says the same for a damaged scope. E206 gives examples, not an exclusive definition of damage.
- `validate_keyword_scope` rejects an empty query or an empty subject list (`src/smi_ingestion/adapters/keyword_fixture.py:23`); the existing proposal readability check also invokes that validator (`src/smi_tasks/proposals.py:114`). `_approved` instead accepts both at `src/smi_tasks/plans/__init__.py:736` because `_broad_scope` only checks their types.
- Independent probe: `probes-vote-C2-1/test_scope.py::test_scope_damage`; managed PostgreSQL run `review-20261227023338-40764`, pinned source head `b489f0002e9ddbf234e640c61ca57ae3597516d7`. It submits through `Live.submit`, captures exact steps, then changes each stored scope separately through SQL. No source request occurred.
- Literal output (`probes-vote-C2-1/stdout.log`):
```text
empty query: {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_query_not_approved']}, {'number': 2, 'reasons': []}]}
empty subjects: {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_subject_not_approved']}, {'number': 2, 'reasons': []}]}
empty policy route: {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_route_not_approved']}]}
missing points: {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
bad capability: {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
bad target: {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_identity_not_approved']}]}
1 failed, 1 warning in 1.29s
```
- The defect class is independently reproduced. All malformed scopes above require synthetic SQL damage; no documented producer was identified. REVIEW.md therefore caps severity at MINOR. Baseline `1ca76ac7` has no `src/smi_tasks/plans/__init__.py`; source status remained clean.

---

## C2 / claude-2

Source: `vote-C2-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At head `b489f0002e9ddbf234e640c61ca57ae3597516d7`, AC6 requires `acquisition_plan_not_available` for an unreadable scope; binding S27-G29 explicitly applies that result to damaged scope. `docs/tasks.md:681` states the same rule.
- `src/smi_tasks/plans/__init__.py:736` checks only partial shape: empty query/subjects and invalid policy route/target pass; policy points and capability are not inspected. Admission rejects empty query/subjects (`keyword_fixture.py:30–33`), empty policy route (`supplementation/policy.py:52`) and nonnumeric target (`:21`).
- My independent probe creates a real approved task through `Live.submit`, saves its original proposed steps, SQL-mutates each stored field separately, then calls public `AcquisitionPlan.check_steps`. Source files were unchanged.
- Probe: `probes-vote-C2-2/test_vote_c2.py::test_stored_scope_damage`; managed run `review-20261227023545-43656`; interpreter, `dbtest_lock.sh --managed review`, explicit source config, `-p no:cacheprovider -p conftest -s -q`, and assigned basetemp as required. Full literal log: `probes-vote-C2-2/stdout.log`.
```text
CONTROL {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
empty query => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_query_not_approved']}, {'number': 2, 'reasons': []}]}
empty subjects => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': ['step_subject_not_approved']}, {'number': 2, 'reasons': []}]}
empty policy route => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_route_not_approved']}]}
missing points => {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
bad capability => {'status': 'authorized', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': []}]}
bad target => {'status': 'successor_required', 'steps': [{'number': 1, 'reasons': []}, {'number': 2, 'reasons': ['step_identity_not_approved']}]}
query-list control => acquisition_plan_not_available
HTTP calls => 0
1 passed, 1 warning in 1.30s
```
- Synthetic classification: the damaged values were produced only by my SQL UPDATE, with no documented producer identified. REVIEW.md therefore caps severity at MINOR. The public read is reachable; its incorrect result does not itself dispatch a request.
- Baseline `1ca76ac785fa34728de4768471ac0b3a241f5586` has no `src/smi_tasks/plans/__init__.py`; the reviewed range adds this owner.

---

## C3 / claude-1

Source: `vote-C3-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

AC11/G23 requires a workspace-missing reference to make support and both counts unreadable, including decisions and legacy documents. Exact support includes assertion and metric IDs (AC1). `src/smi_tasks/plans/__init__.py:642`–667 instead checks only observation/derivation pairs. My independently written probe creates real task/evidence rows, replaces one ID with canonical nonexistent UUID `00000000-0000-0000-0000-00000000007b`, and confirms the support owner's `read` raises `invalid_support_reference` while plan reads accept it. This is synthetic stored damage, so MINOR.

Probe: `probes-vote-C3-1/test_own_c3.py::test_exact_support_reference`; managed run `review-20261227023615-44546`, pinned head `b489f0002e9ddbf234e640c61ca57ae3597516d7`. Command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -m pytest -c pyproject.toml -p no:cacheprovider -p conftest -s -q --basetemp="$OUT/probes-vote-C3-1/tmp" "$OUT/probes-vote-C3-1/test_own_c3.py"`.

Literal output (`probes-vote-C3-1/stdout.log`):
```text
C3 assertion_ids basis: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 assertion_ids matched: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 assertion_ids collected: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 assertion_ids legacy.basis: support_unreadable=False counts=1,1
C3 assertion_ids legacy.support: support_unreadable=False counts=1,1
.C3 metric_ids basis: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 metric_ids matched: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 metric_ids collected: owner=invalid_support_reference HTTP=200 support_unreadable=False decision_unreadable=False counts=1,1
C3 metric_ids legacy.basis: support_unreadable=False counts=1,1
C3 metric_ids legacy.support: support_unreadable=False counts=1,1
2 passed, 1 warning in 6.25s
```

---

## C3 / claude-2

Source: `vote-C3-claude-2.md`

# C3 — claude-2

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

AC11/G23 requires unreadable support and both counts for “a reference that the workspace does not have”; AC1 defines exact support references. This includes the assertion/metric IDs within those references. `_availability` at `src/smi_tasks/plans/__init__.py:642`–656 checks only observation/derivation pairs, and `_count_support` consequently counts the damaged reference at line 667. The recorded decision read and legacy step use the same check.

Independent reproduction at pinned head `b489f0002e9ddbf234e640c61ca57ae3597516d7`: `probes-vote-C3-2/test_missing_support.py` creates a broad/detail task through the real worker with scripted external I/O, then SQL replaces one assertion or metric ID with nonexistent UUID `00000000-0000-0000-0000-000000000123`. It checks zero matching source rows and the exact support owner's rejection, then reads the recorded step, completed decision, loopback HTTP TR2 and legacy step. The step and decision support remain readable. Source remained unchanged (`git status --short` empty).

Managed command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SRC/src:$SRC/tests" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -m pytest -c "$SRC/pyproject.toml" -p no:cacheprovider -p conftest -s -q --basetemp "$OUT/probes-vote-C3-2/tmp" "$OUT/probes-vote-C3-2/test_missing_support.py"` (SRC/OUT are the voter-control paths). Explicit DB lease granted by lead; managed run `review-20261227023657-45426`, exit 0. Literal output in `probes-vote-C3-2/probe.log`:

```text
RECORDED field=assertion_ids exact_owner_error=invalid_support_reference missing_rows=0 support_readable=True owner_counts=1,1 HTTP=200 http_counts=1,1
LEGACY field=assertion_ids support_readable=True counts=1,1
.RECORDED field=metric_ids exact_owner_error=invalid_support_reference missing_rows=0 support_readable=True owner_counts=1,1 HTTP=200 http_counts=1,1
LEGACY field=metric_ids support_readable=True counts=1,1
2 passed, 1 warning in 4.44s
```

The requirement is explicit, so this is not a product decision. The nonexistent IDs are introduced by synthetic SQL tampering; no documented producer path was established. MINOR follows the synthetic-input severity cap. Baseline `1ca76ac785fa34728de4768471ac0b3a241f5586` lacks `src/smi_tasks/plans/__init__.py`; the affected plan projection is introduced by the reviewed range.

---

## C4 / claude-1

Source: `vote-C4-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

AC11 and docs/tasks.md:673 require an unreadable marker at the smallest damaged member, preserving other members. SupplementationPolicy.validate bounds version to 100 characters. At store.py:404 only the policy object's type is checked; status.py:253-255 and 269-273 accept arbitrarily long version strings. The API reply budget then replaces the entire plan. No binding decision allows healthy plan steps to disappear for this damaged leaf.

Independent probe: probes-vote-C4-1/test_versions.py::test_plan_version_damage_isolation. It produces a completed broad/detail task through Live (simulated HTTP), changes one pinned version at a time via PostgreSQL to 200,000 U+0001 characters, and calls the real TR2 route. The original column is restored between cases. Managed run review-20261227023802-47251 used the required dbtest_lock.sh wrapper and pinned head b489f0002e9ddbf234e640c61ca57ae3597516d7.

Literal output (run log: probes-vote-C4-1/run.log):
```text
CONTROL http=200 plan=recorded steps=2
DAMAGE value_policy.version owner_state=recorded owner_steps=2 http=200 api_plan={'state': 'unreadable', 'code': 'task_status_unreadable'} api_task_status=completed
DAMAGE capability.registry_version owner_state=recorded owner_steps=2 http=200 api_plan={'state': 'unreadable', 'code': 'task_status_unreadable'} api_task_status=completed
DAMAGE selection_policy.version owner_state=recorded owner_steps=2 http=200 api_plan={'state': 'unreadable', 'code': 'task_status_unreadable'} api_task_status=completed
1 passed, 1 warning in 5.29s
```

The oversized values arise only from synthetic SQL damage; no documented producer path was established. REVIEW.md therefore caps severity at MINOR. Source git status remained clean.

---

## C4 / claude-2

Source: `vote-C4-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

AC11 requires the unreadable marker at the smallest damaged member and says the other members stay readable. docs/tasks.md:673 and plans/AGENTS.md repeat that requirement. At the pinned head, store.py:404 checks these pin objects only as objects; status.py:253–255 and 269–273 forward unrestricted version strings. The existing HTTP reply budget consequently discards the whole plan. The healthy step states, reasons, bounds, counts and other statement items are lost.

I independently created and completed a task using the scripted POST/PROFILE fixture boundary, confirmed its real HTTP TR2 had two steps and ten statement items, then replaced each of the three pin leaves separately with 200,000 U+0001 characters by SQL. The other pins were restored between cases. The owner read retained both steps for every case. This is synthetic damaged storage: no documented producer of these oversized pins was established, so REVIEW.md caps severity at MINOR.

Own probe: probes-vote-C4-2/test_version_budget.py::test_version_budget. Run through dbtest_lock.sh --managed review, with the managed interpreter, source src:tests PYTHONPATH, explicit source pyproject.toml, -p no:cacheprovider -p conftest and assigned OUT basetemp. Managed run review-20261227023846-48309, head b489f0002e9ddbf234e640c61ca57ae3597516d7, exit 0.

Literal evidence:
```text
BASELINE HTTP=200 plan=recorded steps=2 statement_items=10
value_policy.version: owner=recorded owner_steps=2 HTTP=200 plan={'state': 'unreadable', 'code': 'task_status_unreadable'} steps_preserved=False statement_preserved=False
capability.registry_version: owner=recorded owner_steps=2 HTTP=200 plan={'state': 'unreadable', 'code': 'task_status_unreadable'} steps_preserved=False statement_preserved=False
selection_policy.version: owner=recorded owner_steps=2 HTTP=200 plan={'state': 'unreadable', 'code': 'task_status_unreadable'} steps_preserved=False statement_preserved=False
1 passed, 1 warning in 4.96s
```

---

## C5 / claude-1

Source: `vote-C5-claude-1.md`

# C5 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `docs/knowledge.md:214` says “A second call returns 0” immediately after introducing the per-call limit, without limiting that statement to an exhausted backlog.
- Contract AC13 requires at most `limit` changed copies per call; E116 explicitly requires five purgeable copies and limit 2 to yield `2, 2, 1`.
- The new paragraph is absent at baseline `1ca76ac785fa34728de4768471ac0b3a241f5586` and added in the assigned diff. `docs/tasks.md:974` correctly distinguishes the unbounded command.
- My standalone probe uses `Copies.add` → `RetrievalFixture.batch` to ingest and publish five ordinary observations (`synthetic=False`), then withdraws retention and invokes the public method directly.
- Run command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python /Users/makinarocks/smi-h2/outputs/review/20fc131cf99a4eef8d9d725a82bb2474/dispatches/S27-r1-review/probes-vote-C5-1/reproduce.py`
- Managed run `review-20261227023928-49618`, pinned head `b489f0002e9ddbf234e640c61ca57ae3597516d7`, exit 0. Literal probe output:
```text
Normally ingested observations: 5; retained copies: 5
reconcile_support_runs(limit=2), four calls: [2, 2, 1, 0]
Retained copies after calls: 0
```
- The second call demonstrably returns 2. The implementation follows the approved bound; the documentation misstates that behavior. REVIEW.md assigns doc drift MINOR.

---

## C5 / claude-2

Source: `vote-C5-claude-2.md`

# C5 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `docs/knowledge.md:214` states without qualification: “A second call returns 0,” immediately after describing `limit`.
- AC13 bounds each call; E116 explicitly expects `2, 2, 1` for five purgeable copies and three calls with limit 2. REVIEW.md assigns doc drift MINOR.
- My independent probe used `Copies.add(..., synthetic=False, publish=True)` and the normal ingestion/publication fixture, then withdrew retention and called the public method four times.
- Probe: `probes-vote-C5-2/test_bounded_doc.py`; output is retained in `probes-vote-C5-2/probe.log`. Executed at pinned head through `dbtest_lock.sh --managed review --`, after explicit DB lease grant.
- Literal output:
  ```text
  five normally ingested/published observations; limit=2: [2, 2, 1, 0]
  1 passed, 1 warning in 1.38s
  ```
- The behavior is reachable and agrees with AC13/E116; the unconditional documentation claim differs from it. The second-call-zero statement needs an exhausted-backlog or unbounded-call qualification.
- The paragraph is added by the review range and absent at baseline `1ca76ac785fa34728de4768471ac0b3a241f5586`. `git status --short` remained empty.

---

## C6 / claude-1

Source: `vote-C6-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true
Input: REAL — restored pre-S27 persisted rows using the tracked legacy restoration helper; no synthetic plan rows.

AC10 and binding S27-G15 explicitly exempt an attempt with `publication_support` from plan creation; E185 covers both document variants.
The new ADR (`docs/adr/0028-finite-acquisition-plans.md:20`) promises every unfinished pre-S27 task a plan at its next run. The new data-model sentence (`docs/data-model.md:1639`) likewise claims a row for each keyword task a worker ran. Neither sentence names the exception. `prepare` at `src/smi_tasks/plans/__init__.py:141` implements the exception correctly.
The relevant diff adds both statements; the baseline data model has no acquisition plan persistence claim. This is documentation drift, not a request to change the accepted recovery behavior.

Independent probe: `probes-vote-C6-1/test_publication_exception.py`, run with the managed review interpreter through `dbtest_lock.sh --managed review --`, with bytecode and pytest cache disabled. The lead granted the DB lease; it was released after completion. Literal output in `probes-vote-C6-1/probe.log`:

```text
publishing-document {'before_status': 'publishing', 'before_outcome': None, 'outcome': 'usable_update', 'plan_state': 'legacy', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
.publishing {'before_status': 'publishing', 'before_outcome': None, 'outcome': 'usable_update', 'plan_state': 'not_recorded', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
2 passed, 1 warning in 1.29s
```

The warning is pytest's unknown `cache_dir` config option with the cache plugin disabled. Source status stayed clean.

---

## C6 / claude-2

Source: `vote-C6-claude-2.md`

# C6 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true

The added ADR and data-model prose omit an explicit, reachable legacy publication-recovery exception. This is doc drift, not an implementation failure or a request to change the accepted exception.

Evidence:
- `docs/adr/0028-finite-acquisition-plans.md:20` promises every unfinished pre-S27 task a plan at its next run; `docs/data-model.md:1639` says each worker-run keyword task has a plan row.
- Contract AC10 expressly says: “A task whose attempt has `publication_support` gets no plan.” E185 requires publication continuation and final projections `legacy` / `not_recorded`. Binding S27-G15 confirms this exception.
- `src/smi_tasks/plans/__init__.py:141` implements the exception. My probe restores the tracked base-recorded `publishing-document` and `publishing` fixtures, confirms prepared publication support and an unfinished task, then runs the public worker with an empty scripted HTTP boundary.
- Both descriptions are newly added in the specified commit range. ADR 0028 is also absent at baseline `1ca76ac785fa34728de4768471ac0b3a241f5586`.
- Reproduction command (DB lease granted; released after completion):
```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/smi-h2/environments/review/20fc131cf99a4eef8d9d725a82bb2474/bin/python -B /Users/makinarocks/smi-h2/outputs/review/20fc131cf99a4eef8d9d725a82bb2474/dispatches/S27-r1-review/probes-vote-C6-2/test_publication_recovery.py
```
Literal probe output (exit 0; `probes-vote-C6-2/recovery.log`):
```text
publishing-document {'before_status': 'publishing', 'before_outcome': None, 'prepared_support': True, 'outcome': 'usable_update', 'plan_state': 'legacy', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
.publishing {'before_status': 'publishing', 'before_outcome': None, 'prepared_support': True, 'outcome': 'usable_update', 'plan_state': 'not_recorded', 'plan_rows': {'acquisition_plans': 0, 'acquisition_plan_steps': 0, 'acquisition_plan_decisions': 0}, 'HTTP_requests': 0}
2 passed, 1 warning in 1.44s
```

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
