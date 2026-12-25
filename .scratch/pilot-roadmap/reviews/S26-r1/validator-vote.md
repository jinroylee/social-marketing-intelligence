# S26 round 1 — Validator vote (blind third voter)

role: validator · generation: 6839a6ee93e644bcb7a9c86e344e3baa · dispatch_id: S26-r1-validate

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/6839a6ee93e644bcb7a9c86e344e3baa/tree`; `git rev-parse HEAD` = `87da1ea6bf8fcad61cc21fdaa747f5c088636832` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD). The product files equal `a620e9f4`.

Inputs read: candidates.md, S26-spec.md, S26-contract.md (Definitions, AC1–AC22, the edge rows I cite), S26-constraints.md, S26-decided.md, S26-r1-summary.md, the check record, S26-full-suite.log, REVIEW.md, edge-case-catalog.md (C3), templates/voter.md. I did not open any vote, hunt, plan-gate, implementor, answers or isolation-list file, and I did not use the reviewers' probe files.

Own probes (written in OUT, run through `dbtest_lock.sh --managed validator`):
- `OUT/probe_validator.py`, managed run `validator-20261225103056-99063`. It covers C1 reads, C3 and C4. Its two `test_c1_claim` cases failed at set-up because the owner table was not migrated. Probe 2 repeats them.
- `OUT/probe_validator2.py`, managed run `validator-20261225103159-99801`. It covers the C1 claim replay with the owner migrated, the C1 scope time and C2. Result: 4 passed.

Every probe builds rows through the real producers (`s26_ledger.build`, SC1). Only after that does SQL change one value. Every request goes through the real `ReviewApp` router (`s26_support.S1`). The tests make no provider calls.

The full suite was not rerun: the check record and the run log exist and nothing contradicts them.

---

## C1 — Finite out-of-range stored timestamps give 503 instead of the marker

**Vote: REAL. Severity: MINOR** (synthetic input only).

Severity reason: AC6 says "Each S1 read returns HTTP 200 for each damaged value of C3.7". Catalog C3.7 names "out-of-range UTC conversions `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00`". AC7 and S26-G4 say "a claim that `scope_request` cannot read, gives `cost_scope_request_conflict` and writes nothing". The reads give 503 and the replay gives 503. The input is synthetic, because no producer writes such a time, so the cap is MINOR.

Evidence. Literal output of my own reproduction:
```text
STORED 10000-01-01 04:59:59+00
C1 9999-12-31T23:59:59-05:00 /spending 200 ok            (SR1 does not read entry recorded_at)
C1 9999-12-31T23:59:59-05:00 /spending/operations 503 {'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response'}
C1 9999-12-31T23:59:59-05:00 /spending/operations/<id> 503 {'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response'}
STORED 0001-12-31 19:00:00+00 BC
C1 0001-01-01T00:00:00+05:00 /spending/operations 503 ... ; /spending/operations/<id> 503 ...
C1-SCOPE SR1 503 {'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response'}   (cost_scopes.created_at)
C1-CLAIM 9999-12-31T23:59:59-05:00 503 {'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response'} unchanged True
C1-CLAIM 0001-01-01T00:00:00+05:00 503 {'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response'} unchanged True
```

Cause: `src/smi_costs/store.py:837-840` (`_time`) and the claim selector at `store.py:298` (`_claim`) exclude only non-finite times. psycopg then decodes a finite timestamptz outside the Python `datetime` range and raises, before `_time_value` or `ledger.time` can return `UNREADABLE`.

The contract fetch rule ("`CASE WHEN isfinite(col) THEN col END` with `isfinite(col)`") does not by itself permit a 503: the AC6 outcome rows and C3.7 bind the result.

There are seven instances with one root cause. All are `_time` users in `store.py`, plus `_claim`:
- `cost_scope_requests.recorded_at` (:298)
- `cost_scopes.created_at` (:322)
- `cost_ceilings.updated_at` (:329)
- `cost_operations.created_at` (:391)
- `cost_entries.recorded_at` (:404)
- `cost_reconciliations.recorded_at` (:409)
- `cost_meter_recoveries.recorded_at` (:413)

I reproduced the entry, scope and claim instances myself. The other four share `_time` and I confirmed them in the code.

**CORRECTION INSTRUCTION (class; covers C1 only):**
- **Behaviour to reach (binding: AC6 Time reader "finite", AC6 "HTTP 200 for each damaged value of C3.7", Definitions/Unreadable marker, AC7 step (3), S26-G4, AC7 `scope_request` "`recorded_at` finite"):**
  - A stored time column whose value the driver cannot decode reads as `ledger.UNREADABLE`, so S1 writes the marker. This covers any finite value outside the `datetime` range. SR1–SR4 still give 200, and only that time field is the marker.
  - `scope_request` gives `UNREADABLE` for such a `recorded_at`. An exact SC1 replay then gives 409 `cost_scope_request_conflict`, writes nothing and keeps the claim row unchanged.
  - Fix both layers: the shared `_time` helper with its `_time_value` flag, and the separate `_claim` selector.
- **Non-binding mechanism:** extend the guard so that only decodable values reach the driver. For example, add a bound to both the `CASE` and the `_finite` flag, such as `isfinite(c) AND c >= '0001-01-02 00:00:00+00' AND c < '9999-12-31 00:00:00+00'`. The margin of one day covers any session time zone, because `smi_ingestion/db.py` sets no session time zone. Another option is to select the text `to_char(c AT TIME ZONE 'UTC', …)||'+00:00'` and read it with `ledger.time`. Keep the SR2 order and the cursor on the raw column (AC6 fetch rule). Changing the cursor or `_ORDER_MICROS` is out of scope.
- **Failing regression tests to commit first:**
  1. `tests/test_s26_damage.py::test_c37_out_of_range_finite_times_are_the_marker`. Parametrise it over `'9999-12-31T23:59:59-05:00'` and `'0001-01-01T00:00:00+05:00'`.
     - Input: after `build`, SQL sets `cost_entries.recorded_at` (usage entry of `settled`) to the value. Separately, it sets `cost_scopes.created_at` and `cost_ceilings.updated_at` of `fixture-oct`, `cost_operations.created_at` of `settled`, `cost_reconciliations.recorded_at` and `cost_meter_recoveries.recorded_at` of `violated`.
     - Expected: SR1, SR2 (`?limit=100`), SR3 of the affected operation and SR4 give 200. The damaged field is `{"state": "unreadable", "code": "spending_value_unreadable"}`, for example `usage(detail)['recorded_at']`, `allowance['updated_at']` and `scope['configured_at']`. The other fields still read.
  2. `tests/test_s26_scope_command.py::test_e114_unreadable_claim_is_a_request_conflict_and_keeps_the_row`. Add the cases `('recorded_at', "'9999-12-31T23:59:59-05:00'::timestamptz")` and `('recorded_at', "'0001-01-01T00:00:00+05:00'::timestamptz")`. Expected: 409 `cost_scope_request_conflict`, `state(db)` unchanged, `scope_request(...) is UNREADABLE`.
- **Scope limits:**
  - Do not change the strict reads (`read`, `list`, `allowance`, `task_operations`). TR4 stays strict (S26-G15).
  - Do not change the SR2 order or the cursor encoding.
  - Do not change the strict fail-closed behaviour.
  - Do not change any producer.

---

## C2 — A cursor whose JSON holds an escaped lone surrogate loses `invalid_spending_cursor`

**Vote: REAL. Severity: MINOR** (real input, rare).

Severity reason: the contract Definitions/Cursor say "A cursor that fails this form … is 400 `invalid_spending_cursor`". Catalog C3.12 expects "400 with its named reason". Any HTTP caller can send this short ASCII query, so the input is real. It is rare and hand-crafted: no client builds it. The HTTP status and `code` are correct, and only the reason is null.

Evidence. Literal output of my own reproduction (the real router; the control passes):
```text
C2 ["0","\ud800"] WyIwIiwiXHVkODAwIl0 400 {'code': 'invalid_request', 'reason': None, 'retry_kind': 'new-human-request'}
C2 ["\ud800","00000000-0000-0000-0000-000000000000"] WyJcdWQ4MDAiLCIwMDAwMDAwMC0wMDAwLTAwMDAtMDAwMC0wMDAwMDAwMDAwMDAiXQ 400 {'code': 'invalid_request', 'reason': None, 'retry_kind': 'new-human-request'}
C2 ["0","x"] WyIwIiwieCJd 400 {'code': 'invalid_request', 'reason': 'invalid_spending_cursor', 'retry_kind': 'new-human-request'}
```

Cause: `src/smi_review/spending_reads.py:175` (`decode_cursor`) calls `canonical(value)` outside the `try` block. `canonical` is the function at `spending_scopes.py:21`. It encodes with `ensure_ascii=False` and `.encode()`. A lone surrogate raises `UnicodeEncodeError`, and the router changes that into a generic 400 with reason null. There are two instances, one in each cursor position, and both reproduced.

**CORRECTION INSTRUCTION:**
- **Behaviour to reach (binding: Definitions/Cursor, AC3, E18/E40 pattern):** every cursor whose decoded JSON holds a string that does not encode to UTF-8 gives 400 `invalid_request` with reason `invalid_spending_cursor`, before any owner call.
- **Non-binding mechanism:** in `decode_cursor`, catch `UnicodeEncodeError` around the `canonical(value)` comparison and raise `refused`. Another option is to reject a lone surrogate first.
- **Failing regression test to commit first:** `tests/test_s26_reads.py::test_e18_e40_cursor_refusals`. Add the cursors `base64url('["0","\\ud800"]')` and `base64url('["\\ud800","00000000-0000-0000-0000-000000000000"]')`, written without padding. Expected for each: 400, `error.reason == 'invalid_spending_cursor'`.
- **Scope limits:**
  - Do not change the cursor form, the bounds or the check order (query keys, path, `scope`, `limit`, `cursor`).
  - Do not change `canonical` itself, because SC1 digests use it.

---

## C3 — Tolerant `max_units` skips the `contracts.decimal` domain

**Vote: REAL. Severity: MINOR** (synthetic input only).

Severity reason: AC6 Readers say "`units`, `unit_rate` and `max_units` also pass `contracts.decimal`", and "A stored value that its producer does not write reads as this marker". The view shows 10^19 and a 13-place fraction as ordinary values. The input is synthetic, because only SQL damage after the producer can make it. `admission.py:60` writes `amount(decimal(max_units))`.

Evidence. Literal output of my own reproduction (SR3 of `settled`; `admission.max_units`, `limits.known_unit_bound`):
```text
C3 10000000000000000000 200 "10000000000000000000" "10000000000000000000"
C3 0.0000000000001 200 "0.0000000000001" "0.0000000000001"
```

Cause: `src/smi_costs/store.py:441` uses `ledger.numeric`, which checks only 37/24 digits (`ledger.py:118-126`). The `contract=True` check exists only in `ledger.stored_decimal` (`ledger.py:102`). There is one stored instance, `cost_admissions.max_units` in `_operation_view`. It reaches `admission.max_units`, `limits.known_unit_bound` (`store.py:456`) and the bound comparison in `operation_figures` (`ledger.py:503`). `reserved_amount` and the ceiling are not instances, because AC6 does not require `contracts.decimal` for them.

**CORRECTION INSTRUCTION:**
- **Behaviour to reach (binding: AC6 Readers, Definitions/Unreadable marker, AC6 propagation rule):**
  - A stored `cost_admissions.max_units` that fails `smi_costs.contracts.decimal` decodes as `UNREADABLE` in the tolerant reads. Such a value is above 10^18, has more than 12 decimal places or is negative.
  - SR3 and the SR2/SR4 summaries then show the marker for `admission.max_units`. They show the marker for `limits.known_unit_bound` and for each figure that reads the bound (for example `bound_status`, `known_charge_bound`), and still give 200.
- **Non-binding mechanism:** give `ledger.numeric` a `contract` flag that mirrors `stored_decimal`, and pass it at `store.py:441`.
- **Failing regression test to commit first:** `tests/test_s26_damage.py::test_e117_max_units_outside_the_producer_domain`. Parametrise it over `'10000000000000000000'` and `'0.0000000000001'`.
  - Input: after `build`, `UPDATE cost_admissions SET max_units=<value> WHERE operation_id=<settled>`.
  - Expected: SR3 gives 200, `admission.max_units == MARK` and `limits.known_unit_bound == MARK`. Use the control `'1'`, which the producer writes: it is shown as `"1"`.
- **Scope limits:**
  - Do not change the strict `_strict_numeric` path or `configure_route`.
  - Do not add `contracts.decimal` to `reserved_amount` or `ceiling`, which are not in the AC6 list.

---

## C4 — Tolerant identity columns skip the producer text rule

**Vote: REAL. Severity: MINOR** (synthetic input only).

Severity reason: AC6 Readers, Text, list "`measurement_id`" under "the rule of `contracts.text` (a string, not blank, at most 200 code points)". Definitions say "A stored value that its producer does not write reads as this marker". The producers validate `reconciliation_id` and `recovery_id` with `contracts.text` at `reconciliation.py:85` and `:34`. Empty, blank and 201-code-point IDs are shown as plain strings. The input is synthetic: only SQL damage after the producer can make it.

Evidence. Literal output of my own reproduction (SR3; the shown value type and length):
```text
C4 cost_entries.measurement_id len 0 200 ['str(len=0)']
C4 cost_reconciliations.reconciliation_id len 0 200 ['str(len=0)']
C4 cost_meter_recoveries.recovery_id len 0 200 ['str(len=0)']
C4 cost_entries.measurement_id len 201 200 ['str(len=201)']
C4 cost_reconciliations.reconciliation_id len 201 200 ['str(len=201)']
C4 cost_meter_recoveries.recovery_id len 201 200 ['str(len=201)']
C4 cost_entries.measurement_id len 3 200 ['str(len=3)']          (value '   ', blank)
C4 cost_reconciliations.reconciliation_id len 3 200 ['str(len=3)']
C4 cost_meter_recoveries.recovery_id len 3 200 ['str(len=3)']
```

Cause: `src/smi_costs/store.py:422`, `:429` and `:438` copy `e['measurement_id']`, `r['reconciliation_id']`, `r['measurement_id']` and `r['recovery_id']` directly. `cost_reconciliations.measurement_id` is a fourth instance in the same code. I confirmed it in the code; it is not probed, because the FK needs both rows damaged.

I see the same root as C3 ("a tolerant column read without the producer's single-field validator"), but the readers and fields differ. I give separate instructions.

**CORRECTION INSTRUCTION:**
- **Behaviour to reach (binding: AC6 Text reader for `measurement_id`, Definitions/Unreadable marker, S26-G11 "each single-field rule of the producer"):**
  - In the tolerant views, a stored `cost_entries.measurement_id`, `cost_reconciliations.reconciliation_id`, `cost_reconciliations.measurement_id` or `cost_meter_recoveries.recovery_id` that fails `ledger.text` shows the marker in its field. A failing value is a non-string, blank or above 200 code points.
  - The read still gives 200, and the other fields of the row still read.
- **Must not raise:** `ledger.py:386` sorts the `measurement_id` values and `:406`/`:537` match on them. The fix must not put the `UNREADABLE` sentinel into a sort or into a membership key in a way that raises.
- **Non-binding mechanism:** keep the raw key for the internal matching and project `ledger.shown(ledger.text(_column(value)))` only into the displayed field. Another option is to make the figures that use the damaged ID the marker, under the AC6 propagation rule.
- **Failing regression test to commit first:** `tests/test_s26_damage.py::test_e120_identity_columns_follow_the_text_rule`. Parametrise it over (`cost_entries`, `measurement_id`, `settled`, usage row), (`cost_reconciliations`, `reconciliation_id`, `violated`) and (`cost_meter_recoveries`, `recovery_id`, `violated`), with the values `''`, `'   '` and `'x'*201`.
  - Expected: SR3 gives 200. The field in `entries` / `reconciliations` / `meter_recoveries` is `MARK`. SR1 for `fixture-oct` still gives 200.
- **Scope limits:**
  - Do not change the strict reads, the producers or the schema.
  - Do not add new constraints to the database.

---

## C5 — Client instructions say 25 mutations; the checker has 26

**Vote: REAL. Severity: MINOR** (doc drift; real tracked files).

Severity reason: AC22 says that "the instruction files of Interfaces touched state the installed S26 behaviour". AC17 adds M26 for e16 to the 25 checks M01–M25. `src/smi_review/static/client/AGENTS.md:33` still ties "25 mutations" to the checker, so it misstates the installed check. This is MINOR doc drift.

Evidence (own commands):
- `sed -n 33p …/AGENTS.md` contains "(default depth 8, deep profile depth 12, 25 mutations)".
- `grep -c "\['M[0-9][0-9]'," tests/client/spending-form.test.mjs` gives `25`.
- `tests/client/spending-form-gf1.test.mjs:81` is "test('AC17, S26-GF1: the mutation M26 …".
- `CLAUDE.md -> AGENTS.md` is a symlink.
- `git grep "25 mutations"` finds only this line.

The GF1 behaviour itself is decided. This candidate concerns only the number in the instruction file.

**CORRECTION INSTRUCTION:** see the shared doc instruction below.

## C6 — `docs/costs.md` says the cost owner has eight tables; the schema has nine

**Vote: REAL. Severity: MINOR** (doc drift).

Severity reason: AC22 says "`docs/costs.md` … state the installed S26 behaviour". S26-Q1 adds `cost_scope_requests`. `docs/costs.md:21` "owns eight tables" now misstates the persistence boundary, so this is MINOR doc drift.

Evidence:
- `sed -n 21p docs/costs.md` contains "owns eight tables".
- `grep -c "^CREATE TABLE IF NOT EXISTS" src/smi_costs/schema.sql` gives `9`.
- `docs/data-model.md:27` says "all 98 installed tables", which is correct.
- `git grep "eight tables"` finds only `docs/costs.md:21`.

## C7 — The SC1 receipt in `docs/costs.md` omits `request_id`

**Vote: REAL. Severity: MINOR** (doc drift).

Severity reason: AC7 says "Receipt `data`: `{status, request_id, definition, scope_id, definition_digest, recorded_at}`", and AC22 requires that the docs state the installed behaviour. `docs/costs.md:102` gives the receipt without `request_id`, so this is MINOR doc drift.

Evidence:
- `sed -n 102p docs/costs.md` contains "The receipt is `{status, definition, scope_id, definition_digest, recorded_at}`".
- `src/smi_review/spending_reads.py:385-386` builds the receipt with `'request_id': command['request_id']`.
- `git grep "spending/scopes" -- docs` finds no other list of receipt keys. `local-review.md:365` and ADR 0026:11 do not list the keys.

**CORRECTION INSTRUCTION (doc-drift class; covers C5, C6, C7):**
- **Behaviour to reach (binding: AC22, AC7 receipt row, AC17, S26-Q1):** the documents state the installed behaviour.
  - C5: change `src/smi_review/static/client/AGENTS.md:33` to "25 mutations (M01–M25) plus M26 (`tests/client/spending-form-gf1.test.mjs`)" or "26 mutations". Edit `AGENTS.md` only and keep the `CLAUDE.md` symlink. This is a protected file under S26-Q5: list it in the sign-off prep.
  - C6: change `docs/costs.md:21` "owns eight tables" to "owns nine tables". Optionally name `cost_scope_requests`.
  - C7: change `docs/costs.md:102` to "The receipt is `{status, request_id, definition, scope_id, definition_digest, recorded_at}`".
- **Failing regression test to commit first (non-binding placement; `tests/test_s26_docs.py` exists):** `tests/test_s26_docs.py::test_doc_counts_and_sc1_receipt_match_the_code`.
  - Input: the tracked files.
  - Expected:
    - The owner table count stated in `docs/costs.md` equals the number of `CREATE TABLE IF NOT EXISTS` lines in `src/smi_costs/schema.sql` (9).
    - The SC1 receipt key set parsed from `docs/costs.md` equals the key set of the `receipt` dict in `SpendingReads.configure` (AST), with `request_id` included.
    - The mutation count stated in the client `AGENTS.md` equals the `['Mnn',` entries of `spending-form.test.mjs` plus M26 (26).
  - At the head it fails on all three.
- **Scope limits:**
  - Change text only, with no product code change.
  - Do not change the 25-mutation set of `spending-form.test.mjs`, which AC17 fixes.
  - Do not edit the other protected `AGENTS.md` files.

---

Votes by kind: REAL 7 (C1–C7, each MINOR); NOT REAL 0; PRODUCT DECISION 0. Shared roots: C1 is one class with seven column instances. C3 and C4 are related ("tolerant column read without the producer validator") but have separate instructions. C5, C6 and C7 share one doc-drift instruction.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
