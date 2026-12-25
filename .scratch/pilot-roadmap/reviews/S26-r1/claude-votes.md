# S26 round 1 blind votes

Each candidate received two fresh independent voters with no inherited context. Voters saw only their candidate, authorized neutral inputs and the voter brief; no other votes or hunter reports. The lead coordinated access and did not vote. All managed-wrapper commands were serialized. Individual vote artifacts retain the original evidence.

## C1 — claude-1

# C1 — claude-1
Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
- Verified review HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`; source stayed clean.
- AC6 requires unreadable producer-invalid values to preserve HTTP 200; its time reader uses `contracts.timestamp`. AC7 step (3) and S26-G4 require unreadable saved claims to return 409 `cost_scope_request_conflict`, without a write. `docs/costs.md:104` promises the rest of the record stays readable.
- `src/smi_costs/store.py:839` and `:298` pass every finite native timestamp to psycopg. The driver rejects year 10000 before `_time_value`/`_claim` can mark it unreadable.
- Independent probe: `c1-claude-1-probe.py`, using real producer-built ledger/SC1 claims, then SQL mutation. The mutation is synthetic, so MINOR. Base `store.py` already fetched the six ledger timestamps natively; the saved-claim instance is new.
- Command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c1-claude-1-probe.py --basetemp=/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c1-claude-1-tmp`
- Run `review-20261225101713-79885`, exit 1; full output copied to `c1-claude-1-pytest.log`. Literal output (pytest prefixes subsequent prints with `F`):
```text
OWN_READ cost_scopes.created_at finite=True statuses=[503, 503, 503, 503, 503] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_READ cost_ceilings.updated_at finite=True statuses=[503, 503, 503, 503, 503] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_READ cost_operations.created_at finite=True statuses=[200, 503, 503, 503, 503] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_READ cost_entries.recorded_at finite=True statuses=[200, 503, 503, 503, 503] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_READ cost_reconciliations.recorded_at finite=True statuses=[200, 503, 200, 503, 200] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_READ cost_meter_recoveries.recorded_at finite=True statuses=[200, 503, 200, 503, 200] native=DataError: timestamp too large (after year 10K): '10000-01-02 00:00:00+00'
FOWN_CLAIM 10000-01-02 00:00:00+00 finite=True status=503 reason=None code=unavailable retry=unknown-external-response unchanged=True
FOWN_CLAIM 0001-01-02 00:00:00 BC finite=True status=503 reason=None code=unavailable retry=unknown-external-response unchanged=True
8 failed, 1 warning in 6.59s
```
- Status order: SR1, SR2, SR3 settled, SR3 violated, SR4. All six read cases failed the required all-200 assertion; both claim cases failed the required 409/conflict assertion. No skips; warning: unknown pytest `cache_dir` option with cache provider disabled. Database slot released after the run.

## C1 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true
Activation: cwd `/Users/makinarocks/smi-h2/sources/review/31bd4a1ee30c41299c7523208c77e14f/tree`; HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`; branch output empty (detached).
AC6 and the unreadable-marker definition require producer-invalid values to remain readable as markers; docs/costs.md:104 explicitly preserves the rest of the record. AC7(3)/S26-G4 requires an unreadable saved claim to give 409 `cost_scope_request_conflict` without changes.
Independent probe `probe-C1-claude-2.py` uses `s26_ledger.build` and SC1 to create records, confirms undamaged reads/replay, then SQL-damages timestamps. Six SR3 fields fail; each ledger field is restored and its route returns 200 again. Claim rows remain identical across failed replays.
Run (after explicit lead slot grant):
`PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-C1-claude-2.py --basetemp=/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c1-claude-2-pytest --tb=short`
Literal output, managed run `review-20261225101748-80764`:
```text
{"code": "unavailable", "column": "cost_scopes.created_at", "reason": null, "status": 503}
{"code": "unavailable", "column": "cost_ceilings.updated_at", "reason": null, "status": 503}
{"code": "unavailable", "column": "cost_operations.created_at", "reason": null, "status": 503}
{"code": "unavailable", "column": "cost_entries.recorded_at", "reason": null, "status": 503}
{"code": "unavailable", "column": "cost_reconciliations.recorded_at", "reason": null, "status": 503}
{"code": "unavailable", "column": "cost_meter_recoveries.recorded_at", "reason": null, "status": 503}
F{"claim_time": "10000-01-01 00:00:00+00", "code": "unavailable", "reason": null, "retry_kind": "unknown-external-response", "status": 503, "unchanged": true}
F{"claim_time": "0001-01-01 00:00:00 BC", "code": "unavailable", "reason": null, "retry_kind": "unknown-external-response", "status": 503, "unchanged": true}
3 failed, 1 warning in 2.33s
```
`src/smi_costs/store.py:839` and `:298` fetch finite native timestamps before Python's tolerant reader. Their finite guard admits dates outside Python datetime's range. The six ledger instances inherit a baseline symptom; the claim instance is new. This remains within the new tolerant-read/replay promises. No documented producer generates the damaged dates, so the synthetic-only MINOR cap applies. No full suite or live calls; tracked source status stayed clean; DB slot released.

## C2 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Reviewed HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832` (detached branch).
- Contract Definitions / Cursor (line 28) requires every cursor failing its declared form to return 400 `invalid_spending_cursor`; no constraint exempts escaped lone surrogates.
- `src/smi_review/spending_reads.py:175` calls `canonical(value)` outside the decode try block. Its UTF-8 encoding raises `UnicodeEncodeError`, caught by `ApiRouter.handle` as a generic pre-dispatch 400.
- Independently exercised `decode_cursor` and the real `SpendingReads.routes()` through `ApiRouter`, supplying no owners. Both malformed values stop before owner I/O. These are short ASCII HTTP query inputs, not synthetic database state.
- Initial system `python3 -B` dependency check failed with `ModuleNotFoundError: No module named 'psycopg'`; the subsequent approved managed run succeeded (exit 0).
- Reproduction: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c2-claude1-probe.py`
- Managed run `review-20261225101816-82151`, literal probe output:
```text
FUNCTION ["0","\ud800"] UnicodeEncodeError
ROUTE ["0","\ud800"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
FUNCTION ["\ud800","00000000-0000-0000-0000-000000000000"] UnicodeEncodeError
ROUTE ["\ud800","00000000-0000-0000-0000-000000000000"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
FUNCTION ["0","x"] ApiFault
ROUTE ["0","x"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": "invalid_spending_cursor", "retry_kind": "new-human-request"}
No database or owner methods used.
```
- MINOR: rare reachable malformed input loses the required reason; the request is still refused with HTTP 400.

## C2 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Independently reproduced at pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832` through the real `ReviewApp` and API router.
- Contract Definitions / Cursor says a cursor that fails the declared form is 400 `invalid_spending_cursor`; the S1 reason table requires that named reason.
- `src/smi_review/spending_reads.py:175` calls `canonical(value)` after the decoding exception boundary. An escaped lone surrogate decodes to a Python string, then UTF-8 encoding raises `UnicodeEncodeError` before the named refusal.
- Both cursor members reproduce. The ordinary malformed-ID control returns the required reason. The router catches the Unicode error and returns a generic 400.
- This is rare reachable HTTP input: the submitted target is short ASCII base64url. No stored-row damage is needed. MINOR follows REVIEW.md's rare-input rule; status and refusal remain correct.
- Probe: `c2-claude-2-probe.py`; capture: `c2-claude-2-probe.log`. Executed through the granted managed wrapper with `uv run --locked --no-sync python -B`; run `review-20261225102013-84791`, exit 0. The probe rejects any attempted DB access.
- Literal output:
```text
surrogate-id status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
surrogate-id parser_exception=UnicodeEncodeError
surrogate-time status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
surrogate-time parser_exception=UnicodeEncodeError
ordinary-bad-id status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": "invalid_spending_cursor", "retry_kind": "new-human-request"}
ordinary-bad-id parser_exception=ApiFault
all 3 malformed requests refused before database access
```
- Base comparison: `git show 7987374145f72e799e5345429368349ca5390016:src/smi_review/spending_reads.py` exits 128 because the module does not exist at base; the parser is new in the reviewed range.

## C3 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Review HEAD: `87da1ea6bf8fcad61cc21fdaa747f5c088636832`; cwd is the assigned read-only source; branch name is empty (detached HEAD).
- Contract AC6, Readers: `units`, `unit_rate` and `max_units` also pass `contracts.decimal`; a failing value is `UNREADABLE`.
- `contracts.decimal` rejects numbers above 10^18 or with more than 12 fractional places. `SyntheticOperationAdapter.__init__` applies it before producing an admission.
- At `src/smi_costs/store.py:441`, tolerant `max_units` uses only `ledger.numeric`; `src/smi_costs/ledger.py:119` allows 37 integer and 24 fractional digits. The decoded value feeds both admission and `limits.known_unit_bound`.
- Independent probe: `c3-claude1-probe.py` creates an isolated schema and one settled admission through the real adapter, then changes only its SQL `max_units` and reads SR3 through the real router.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c3-claude1-probe.py`
- Managed run `review-20261225102033-85532`, exit 0. Literal probe output:
```text
{"admission_max_units": "1000000000000000000", "bound_status": "within_bound", "http": 200, "input": "1000000000000000000", "known_unit_bound": "1000000000000000000", "producer_validator": "accepted"}
{"admission_max_units": "10000000000000000000", "bound_status": "within_bound", "http": 200, "input": "10000000000000000000", "known_unit_bound": "10000000000000000000", "producer_validator": "invalid_cost_decimal"}
{"admission_max_units": "0.0000000000001", "bound_status": "violated", "http": 200, "input": "0.0000000000001", "known_unit_bound": "0.0000000000001", "producer_validator": "invalid_cost_decimal"}
```
- Both invalid bounds should be the unreadable marker; the bound comparison should also be unreadable. This is synthetic-only SQL damage, so MINOR under REVIEW.md.
- PRE-EXISTING display symptom confirmed by base `store.py`: `read` fetches `max_units` without domain validation and renders it with `amount()`. S26 adds the explicit tolerant-reader obligation.
- No failed or skipped independent check; no full suite was run.

## C3 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

AC6 Readers explicitly requires `max_units` to pass `contracts.decimal`; the producer applies it at `src/smi_costs/admission.py:60`.
`contracts.decimal` rejects values above 10^18 or with more than 12 decimal places. `src/smi_costs/store.py:441` instead uses `ledger.numeric`, whose domain is wider (`ledger.py:119`).
Independent probe: `c3-claude-2-probe.py` creates the admission with the real adapter, changes only stored `max_units`, then reads SR3 through the real S1 router.
Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked --no-sync python -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/c3-claude-2-probe.py`
Run `review-20261225102112-86954`, source `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, exit 0. Literal output:
```text
PRODUCER admission_status=refused
{"admission.max_units": "1", "bound": "1", "error": null, "limits.known_unit_bound": "1", "producer_accepts": true, "status": 200}
{"admission.max_units": "10000000000000000000", "bound": "10000000000000000000", "error": null, "limits.known_unit_bound": "10000000000000000000", "producer_accepts": false, "status": 200}
{"admission.max_units": "0.0000000000001", "bound": "0.0000000000001", "error": null, "limits.known_unit_bound": "0.0000000000001", "producer_accepts": false, "status": 200}
```
Expected both invalid values to be the unreadable marker. Actual values remain ordinary decimal strings in both fields.
Synthetic-only SQL damage; no documented producer can create the two invalid bounds. MINOR follows REVIEW.md's synthetic-input cap.
PRE-EXISTING symptom confirmed by base `store.py:358,396`: the strict predecessor fetched the numeric directly and displayed `amount(admission['max_units'])`. S26 adds the explicit tolerant-marker obligation.
First probe run `review-20261225102053-86120` exited 1 on my logging `response['error']` for a successful envelope; changed to `.get('error')` and reran. No full suite or provider call run.

## C4 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Pinned HEAD: `87da1ea6bf8fcad61cc21fdaa747f5c088636832`.
- Contract Definitions requires a stored value its producer cannot write to become the unreadable marker; AC6 explicitly includes `measurement_id` in text validation. Binding S26-G11 requires each producer single-field rule, including `text()`.
- `store.py:422,429,438` copies the entry, reconciliation and recovery identity columns directly; the new tolerant path skips the producer text validator. `reconciliation.measurement_id` is likewise copied at :429 (code-confirmed, not SQL-probed here).
- Independent probe `c4-claude-1-probe.py` builds the tracked real-producer ledger, checks `contracts.text` rejects each damaged value, changes one SQL identity at a time, calls real SR3, and restores the value.
- Invocation: managed wrapper `--managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:src uv run --locked --no-sync python -B -m pytest -p no:cacheprovider --basetemp=<OUT>/c4-claude-1-tmp -q -s <OUT>/c4-claude-1-probe.py`.
- Managed run `review-20261225102201-88582`: exit 0; `1 passed, 1 warning in 2.11s` (unknown pytest `cache_dir` because cacheprovider was disabled). Full own output: `c4-claude-1-output.txt`.
- Literal output:
```text
REPRO cost_entries.measurement_id producer_rejects=true length=0 HTTP=200 returned=""
REPRO cost_entries.measurement_id producer_rejects=true length=201 HTTP=200 returned="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz"
REPRO cost_reconciliations.reconciliation_id producer_rejects=true length=0 HTTP=200 returned=""
REPRO cost_reconciliations.reconciliation_id producer_rejects=true length=201 HTTP=200 returned="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz"
REPRO cost_meter_recoveries.recovery_id producer_rejects=true length=0 HTTP=200 returned=""
REPRO cost_meter_recoveries.recovery_id producer_rejects=true length=201 HTTP=200 returned="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz"
```
- All six claimed variants returned ordinary strings instead of `{"state":"unreadable","code":"spending_value_unreadable"}`. This requires synthetic SQL corruption, so MINOR; the strict predecessor's pass-through does not discharge the new S26 tolerant-reader requirement.

## C4 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, `src/smi_costs/store.py:422,429,438` copies the identity columns directly into tolerant views.
- Contract Definitions requires the unreadable marker for stored values a producer does not write; AC6 explicitly includes `measurement_id` under `contracts.text`; binding S26-G11 requires each producer single-field rule.
- Independently built real producer rows with `s26_ledger.build`, then changed only each identity column by SQL. `contracts.text` rejected both inputs for every tested field.
- Exact invocation is preserved in `c4-claude-2-run.sh`; probe `c4-claude-2-probe.py`; complete output `c4-claude-2-probe.log`. Managed run `review-20261225102239-89550` exited 0:
```text
cost_entries.measurement_id input_length=0 producer_rejects=True http=200 returned_raw=True marker=False
cost_entries.measurement_id input_length=201 producer_rejects=True http=200 returned_raw=True marker=False
cost_reconciliations.reconciliation_id input_length=0 producer_rejects=True http=200 returned_raw=True marker=False
cost_reconciliations.reconciliation_id input_length=201 producer_rejects=True http=200 returned_raw=True marker=False
cost_meter_recoveries.recovery_id input_length=0 producer_rejects=True http=200 returned_raw=True marker=False
cost_meter_recoveries.recovery_id input_length=201 producer_rejects=True http=200 returned_raw=True marker=False
1 passed, 1 warning in 2.30s
```
- The warning was pytest's unknown `cache_dir` configuration option with the cache plugin disabled. No failed or skipped test.
- Synthetic-only SQL damage warrants MINOR. Base `store.py:363,391,394` also directly copies these IDs; PRE-EXISTING is accurate, but S26 adds an explicit tolerant-marker obligation.
- The fourth claimed instance, reconciliation `measurement_id`, is supported by the same direct-copy line and producer validation; it was not SQL-probed in this independent reproduction.

## C5 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Head: `87da1ea6bf8fcad61cc21fdaa747f5c088636832`.
- `src/smi_review/static/client/AGENTS.md:33` states "25 mutations" for the spending reducer checker; its `CLAUDE.md` points to this file.
- AC17 expressly requires M01–M25 plus M26 in `spending-form-gf1.test.mjs`; AC22 requires the touched instruction files to state installed behavior.
- Independent probe: `node OUT/probe-C5-claude-1.mjs` (OUT is this artifact's directory). Literal output:
```text
instruction count = 25
base mutation IDs = 25 (M01–M25)
additional M26 test registered = true
total mutation checks = 26
CLAUDE.md symlink = AGENTS.md
```
- Independent execution: `node --test tests/client/spending-form.test.mjs tests/client/spending-form-gf1.test.mjs`, exit 0; literal summary: `ℹ tests 22`, `ℹ pass 22`, `ℹ fail 0`.
- The test output explicitly passes both "each of the 25 mutations fails the checker" and "the mutation M26 ... fails the checker". Full output: `probe-C5-claude-1-tests.log`.
- The range adds both the inaccurate S26 sentence and M26; this is new documentation drift over tracked, real inputs. The 25-specific test title correctly refers to its own subset.
- MINOR follows REVIEW.md's explicit category for documentation that misstates behavior. No database, managed-wrapper command, or full suite was needed.

## C5 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

At pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, `src/smi_review/static/client/AGENTS.md:33` says the checker has “25 mutations.” AC17 explicitly requires M01–M25 plus M26; AC22 requires touched instruction files to state installed S26 behavior. The unqualified total is stale doc drift under REVIEW.md, with no unsettled product intent. These are real tracked inputs. The S26 paragraph is absent at the product base, so this is not pre-existing.
Independent probe: `node OUT/probe-C5-claude-2.mjs` from the source root (OUT is this artifact's directory), exit 0. Literal output:
```text
Instruction count: 25
Main mutation IDs: M01,M02,M03,M04,M05,M06,M07,M08,M09,M10,M11,M12,M13,M14,M15,M16,M17,M18,M19,M20,M21,M22,M23,M24,M25
Additional tested mutation: M26
Combined mutation count: 26
CLAUDE.md link: AGENTS.md
```
Independent execution: `node --test --test-name-pattern='mutations|mutation M26' tests/client/spending-form.test.mjs tests/client/spending-form-gf1.test.mjs`, exit 0; full literal output in `probe-C5-claude-2-tests.log`:
```text
✔ AC17, S26-GF1: the mutation M26 (F5 of row C6 stays after a changed digest) fails the checker (209.564041ms)
✔ AC17: each of the 25 mutations fails the checker (246.263167ms)
ℹ tests 2
ℹ suites 0
ℹ pass 2
ℹ fail 0
```
The sibling CLAUDE.md exposes the same source. The 25-mutation title in the main test correctly describes that file's own subset. No database or managed-wrapper command was used; the full suite was not rerun.

## C6 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

AC22 requires `docs/costs.md` to state installed S26 behavior; S26-Q1 and AC7 add `cost_scope_requests` to the cost owner.
At the pinned review head `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, `docs/costs.md:21` still says the owner “owns eight tables”.
`src/smi_costs/store.py:39` executes the entire owner schema, which now declares nine tables, including `cost_scope_requests` at `schema.sql:90`.
`docs/data-model.md:1950` also states nine. This is real tracked documentation drift, MINOR under REVIEW.md; no product-intent ambiguity is needed.
The base had eight declarations, so the mismatch is introduced in the review range. A tracked search of docs, planning files and source AGENTS.md files found only this stale owner-count sentence.
Independent probe: `python3 -B <OUT>/probe-C6-claude-1.py` (standard library only; exit 0; no database or managed-wrapper test).
Literal output (`probe-C6-claude-1.txt`):
```text
base: docs/costs.md:21 says owns eight tables; schema declares 8 tables
base: cost_scope_requests present=False
head: docs/costs.md:21 says owns eight tables; schema declares 9 tables
head: cost_scope_requests present=True
head migration executes owner schema=True
### Cost accounting — 9 tables
```

## C6 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

AC22 requires `docs/costs.md` to state installed S26 behaviour; S26-Q1 explicitly adds owner table `cost_scope_requests`.
At pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, `docs/costs.md:21` still says eight tables, although `src/smi_costs/schema.sql:90` defines the ninth.
`UsageAccounting.migrate()` executes this schema (`src/smi_costs/store.py:36–39`), so this is the installed owner boundary, not an unrelated SQL declaration.
The tracked source/document input is real. The baseline was consistent; this drift is introduced by S26. REVIEW.md assigns doc drift MINOR.
Independent probe: `python3 -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-C6-claude-2.py`
Literal output (also in `probe-C6-claude-2.txt`):
```text
HEAD docs/costs.md:21: owns eight tables
HEAD owner schema: 9 tables
HEAD added owner tables: cost_scope_requests
HEAD docs/data-model.md:1950: ### Cost accounting — 9 tables
BASE costs documentation: eight; owner schema: 8 tables
HEAD schema installed by UsageAccounting.migrate(): True
```
No database, managed-wrapper command, provider call or full suite was needed or run.

## C7 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, AC7 explicitly requires receipt data `{status, request_id, definition, scope_id, definition_digest, recorded_at}`; AC22 requires `docs/costs.md` to state installed behavior.
- `docs/costs.md:102` presents the SC1 receipt as a complete five-key object and omits `request_id`.
- `src/smi_review/spending_reads.py:385-387` always includes `request_id` from the accepted command and passes the same receipt to response data and receipt. The documented operator path reaches this projection on successful SC1 calls.
- Independent standard-library source probe: `python3 -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-C7-claude-1.py` (exit 0).
- Literal output, also saved in `probe-C7-claude-1.log`:
```text
docs/costs.md:102 receipt: status, definition, scope_id, definition_digest, recorded_at
src/smi_review/spending_reads.py:385 receipt: status, request_id, definition, scope_id, definition_digest, recorded_at
response projection: ApiRead(receipt, receipt=receipt)
undocumented response keys: request_id
request_id value: command['request_id']
```
- This compares real tracked documentation and the unconditional installed producer projection, with no synthetic stored rows. No database test was needed or run.
- The range diff adds the SC1 documentation and adapter; this omission is new. No binding decision permits it. MINOR follows REVIEW.md's explicit doc-drift severity; the implementation already has the correct field.

## C7 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

AC7 requires receipt `data` keys `{status, request_id, definition, scope_id, definition_digest, recorded_at}`; AC22 requires `docs/costs.md` to state installed behavior.
At pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`, `docs/costs.md:102` says “The receipt is” and lists five keys, omitting `request_id`.
`SpendingReads.configure` (`src/smi_review/spending_reads.py:385`) builds six keys and returns the same dictionary as both data and receipt. The implementation agrees with AC7.
The reviewed diff adds this guide row and adapter; the omission is new. This is public interface documentation drift on tracked source, with no synthetic records.
Independent probe: `python3 -B /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-C7-claude-2.py` (exit 0).
Literal output:
```text
Public guide: docs/costs.md:102
Contract receipt keys: definition, definition_digest, recorded_at, request_id, scope_id, status
Adapter returned data/receipt keys: definition, definition_digest, recorded_at, request_id, scope_id, status
Public guide receipt keys: definition, definition_digest, recorded_at, scope_id, status
Contract equals implementation: True
Missing public guide keys: request_id
```
The probe independently compares the contract, public guide and returned adapter AST; no dependencies, database, managed wrapper or full suite were needed.
REVIEW.md assigns MINOR to doc drift that misstates behavior; this does not show a runtime failure.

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
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
