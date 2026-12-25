# S26 round 1 candidates

Activation: pinned HEAD `87da1ea6bf8fcad61cc21fdaa747f5c088636832`. Product range: `7987374145f72e799e5345429368349ca5390016..a620e9f4` over the ticket product paths.

All four fresh lens reports were merged. L1-1 and L2-2 are duplicates and form C1; no other duplicates were found. No candidate was dropped as decided: the finite timestamp case extends the infinity probes; the instruction-count drift is new evidence after GF1; none challenges a binding product choice. Plan-gate intent gaps remain in plan-gate.md and are not product candidates. Detailed base snippets are in baseline-evidence.md. PRE-EXISTING tags conservatively record inherited damaged-input symptoms even where S26 introduces the tolerant-read obligation. No votes appear in this file.

## C1 — Finite stored SQL timestamps fail before tolerant decoding

- Lens(es): L1, L2.
- Tag: spec-intent; hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Inherited symptom exists at base for the six ledger-column instances: base store.py:186,358-363,390-395 fetches native timestamp columns and uses datetime.isoformat(). The new tolerant interfaces now promise markers, and the new cost_scope_requests replay instance did not exist at base (base schema has no such table). Tagged PRE-EXISTING conservatively for the inherited class, with that new instance explicitly distinguished.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: `spec-intent` / `hostile-input` (C3.7).
- Severity: **MINOR**. **Synthetic reproduction input:** SQL changes producer-created rows to PostgreSQL's finite year 10000 or 1 BC; the documented application producers do not generate those dates. The synthetic-only severity cap applies.
- Location: `src/smi_costs/store.py:839`; the separate claim selector repeats the same issue at `src/smi_costs/store.py:298`.
- Expected: contract **AC6** requires a stored value outside its producer/reader domain to become `UNREADABLE`, preserving the other values; a damaged value must not make the S1 read fail. `docs/costs.md:104` expressly says the rest of the record stays readable. Contract **AC7**, step (3), and **S26-G4** require an unreadable saved claim to give 409 `cost_scope_request_conflict`, keep the row and write nothing. The contract time reader uses `contracts.timestamp`, whose datetime domain excludes these dates.
- Actual: `_time` and `_claim` remove only PostgreSQL infinities. A finite PostgreSQL timestamptz outside years 1–9999 reaches psycopg as a native datetime and fails before the tolerant reader can return its marker. SR1–SR4 return 503 wherever they reach the damaged column. An exact replay of the damaged saved claim returns 503 `unavailable`, null reason, retry `unknown-external-response`, rather than 409 conflict. The claim stays unchanged.
- Decided-list overlap: none. This is additional finite out-of-range column-time evidence, not a report of the decided strict TR4 limit or the already-covered infinity case.

## Reproduction

Support file: `probe-l1-claim-time.py` in this output directory. It imports the installed `stack`/`db` fixtures and the real `S1` adapter. Claims are first created by SC1; the read ledger is first created by `s26_ledger.build` through the real producers. Only then does SQL change the named timestamp column. No provider calls occur.

Run from the source root through the authorized managed wrapper:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-l1-claim-time.py -k saved_claim --basetemp=/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/l1-pytest-tmp
```

The recorded claim run omitted `-k saved_claim` before the read tests were added; it ran exactly these two claim cases. Literal output from managed run `review-20261225100934-72884` (pytest prefixes the second print with `F`):

```text
{'stored_time': '10000-01-01 00:00:00+00', 'status': 503, 'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response', 'unchanged': True}
F{'stored_time': '0001-01-01 00:00:00 BC', 'status': 503, 'code': 'unavailable', 'reason': None, 'retry_kind': 'unknown-external-response', 'unchanged': True}
2 failed, 2 warnings in 3.23s
```

The failing assertion is `(status, error.get('reason')) == (409, 'cost_scope_request_conflict')`.

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/probe-l1-claim-time.py -k tolerant --basetemp=/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review/l1-read-pytest-tmp
```

Literal output from managed run `review-20261225101013-74078`:

```text
{'column': 'cost_scopes.created_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [503, 503, 503, 503, 503]}
F{'column': 'cost_ceilings.updated_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [503, 503, 503, 503, 503]}
F{'column': 'cost_operations.created_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [200, 503, 503, 503, 503]}
F{'column': 'cost_entries.recorded_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [200, 503, 503, 503, 503]}
F{'column': 'cost_reconciliations.recorded_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [200, 503, 200, 503, 200]}
F{'column': 'cost_meter_recoveries.recorded_at', 'statuses_SR1_SR2_SR3settled_SR3violated_SR4': [200, 503, 200, 503, 200]}
6 failed, 2 deselected, 2 warnings in 6.72s
```

The failing assertion is `statuses == [200] * len(paths)`. In order, the paths are SR1, SR2, SR3 for `settled`, SR3 for `violated`, and SR4 for the producer-created task. A 200 in a row means that view does not reach the modified table's row.

## All instances found

All are in `src/smi_costs/store.py` and were reproduced above:

| Stored column | Selector line | Affected new interface |
|---|---:|---|
| `cost_scope_requests.recorded_at` | 298 | SC1 saved claim/replay; `scope_request` |
| `cost_scopes.created_at` | 322 | SR1–SR4 through `_scope_view` |
| `cost_ceilings.updated_at` | 329 | SR1–SR4 through `_scope_view` |
| `cost_operations.created_at` | 391 | SR2–SR4 through `_operation_view` |
| `cost_entries.recorded_at` | 404 | SR2/SR3/SR4 when they reach the operation |
| `cost_reconciliations.recorded_at` | 409 | SR2/SR3/SR4 when they reach the operation |
| `cost_meter_recoveries.recorded_at` | 413 | SR2/SR3/SR4 when they reach the operation |



### Duplicate L2 reproduction (merged into C1)

- Class: hostile-input. Proposed severity: MINOR (**synthetic-only** SQL damage).
- Files: `src/smi_costs/store.py:839` (`_time`); `src/smi_costs/store.py:298` (claim timestamp).
- Expected: contract Definitions / unreadable marker and AC6 require a producer-invalid stored value to become the marker while the read remains usable. AC7 and S26-G4 require an unreadable saved claim to give 409 `cost_scope_request_conflict`, preserving the claim. This is new evidence beyond E118/E114's already-covered infinite timestamps: the timestamp here is **finite**.
- Actual: PostgreSQL accepts year 10000, so `isfinite()` passes it through to the driver's datetime decoder. Python cannot represent it; the real route gives 503 before field projection. The same failure affects the claim loader and changes exact replay into 503.
- Input: **synthetic-only**. Real producer-built rows are then SQL-tampered. No documented producer can write year 10000.
- All reproduced instances: `cost_entries.recorded_at`, `cost_operations.created_at`, `cost_scopes.created_at`, `cost_ceilings.updated_at`, `cost_reconciliations.recorded_at`, `cost_meter_recoveries.recorded_at`, `cost_scope_requests.recorded_at`. The first six share `_time`; the last duplicates its finite-only guard. Probe restores each first-six column after reading. The claim is created by SC1 before tampering.
- Reproduction: `sh "$OUT/l2-run.sh" -k test_sql_boundaries`.

Literal output from managed run `review-20261225100743-70329`:

```text
FINITE_OUT_OF_RANGE cost_entries.recorded_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_operations.created_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_scopes.created_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_ceilings.updated_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_reconciliations.recorded_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_meter_recoveries.recorded_at status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "request", "reason": null, "retry_kind": "unknown-external-response"}
FINITE_OUT_OF_RANGE cost_scope_requests.recorded_at exact replay status=503 error={"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"}
```

## C2 — A lone surrogate in decoded cursor loses the required reason

- Lens(es): L2.
- Tag: hostile-input; text-unicode.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Base git show of src/smi_review/spending_reads.py exits 128: module and S1 cursor endpoint do not exist. This parser/refusal behavior is new in the review range.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: hostile-input, text-unicode. Proposed severity: MINOR (rare reachable malformed request).
- File: `src/smi_review/spending_reads.py:175`.
- Expected: contract Definitions / Cursor and AC3 require every cursor failing the declared form to give HTTP 400 `invalid_spending_cursor`.
- Actual: a base64url cursor whose JSON includes an escaped lone surrogate reaches `canonical(value)` outside the decoding try block. UTF-8 encoding raises `UnicodeEncodeError`; the router substitutes a generic 400 with reason null. The ordinary bad-ID control receives the required reason.
- Input: **real request input**. Any HTTP caller can submit this short ASCII base64url query. No tampered database or synthetic row is involved. The probe runs the real ReviewApp/router/S1 adapter.
- All reproduced instances: surrogate in cursor time and in cursor operation ID.
- Reproduction: `sh "$OUT/l2-run.sh" -k test_cursor_boundary`.

Literal output from managed run `review-20261225100743-70329`:

```text
CURSOR ["0","\ud800"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
CURSOR ["\ud800","00000000-0000-0000-0000-000000000000"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": null, "retry_kind": "new-human-request"}
CURSOR ["0","x"] status=400 error={"code": "invalid_request", "next_action": "new-request", "phase": "request", "reason": "invalid_spending_cursor", "retry_kind": "new-human-request"}
LIMIT rejected 12 hostile spellings
```

## C3 — Tolerant admission max_units omits the producer decimal domain

- Lens(es): L2.
- Tag: hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Base store.py:358 reads max_units directly, and :396 displays amount(admission['max_units']) without contracts.decimal revalidation. The damaged-input value acceptance therefore exists in the strict predecessor. The S26 tolerant-marker obligation and its new reader are new; the inherited symptom is tagged PRE-EXISTING.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: hostile-input. Proposed severity: MINOR (**synthetic-only** SQL damage).
- File: `src/smi_costs/store.py:441`; reader `src/smi_costs/ledger.py:119`.
- Expected: AC6 Readers explicitly says `max_units` also passes `contracts.decimal`. That owner validator permits at most 10^18 and 12 decimal places; `admission.py:60` applies it in the real producer. A failing stored bound must show the unreadable marker.
- Actual: the tolerant admission loader calls the generic numeric reader, which accepts 37 integer digits and 24 fractional places without the `contracts.decimal` restriction. It displays both invalid bounds as ordinary decimal strings, and exposes the same value in `limits.known_unit_bound` through this loader.
- Input: **synthetic-only**. Producer-built admission row followed by SQL tampering. Both example bounds are impossible through its documented producer.
- All instances found: tolerant `cost_admissions.max_units`, its displayed bound, and bound comparison from the same decoded value. `reserved_amount` and ceiling need different product/amount domains and are not claimed as instances.
- Reproduction: `sh "$OUT/l2-run.sh" -k test_sql_boundaries`.

Literal output from managed run `review-20261225100743-70329`:

```text
MAX_UNITS 10000000000000000000 status=200 error=null
MAX_UNITS shown="10000000000000000000"
MAX_UNITS 0.0000000000001 status=200 error=null
MAX_UNITS shown="0.0000000000001"
```

## C4 — Tolerant identity columns bypass producer text validation

- Lens(es): L2.
- Tag: hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Base store.py:363 directly copies entry measurement_id; :391 copies reconciliation_id and measurement_id; :394 copies recovery_id. These invalid identity values therefore also pass through the strict predecessor. The S26 tolerant-marker obligation is new; the inherited symptom is tagged PRE-EXISTING.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: hostile-input. Proposed severity: MINOR (**synthetic-only** SQL damage).
- Files: `src/smi_costs/store.py:422`, `:429`, `:438`.
- Expected: contract Definitions / unreadable marker and AC6 require a stored value its producer does not write to read as the marker. AC6 Text includes `measurement_id`. The real producers use `contracts.text`: `_record` at `store.py:618`; `recover_meter` at `reconciliation.py:34`; reconciliation admission similarly validates its identifier. Blank or over-200-character IDs cannot be producer values.
- Actual: the tolerant loader validates body fields but copies these SQL identity columns directly into the output. Empty and 201-character IDs return HTTP 200 as ordinary strings.
- Input: **synthetic-only**. Producer-built rows followed by SQL tampering. No producer writes these ID values.
- All reproduced instances: `cost_entries.measurement_id`, `cost_reconciliations.reconciliation_id`, `cost_meter_recoveries.recovery_id`, each empty and 201 code points. The same direct-copy code also returns `cost_reconciliations.measurement_id`; its FK requires coordinated entry/reconciliation damage, so that fourth instance is code-confirmed, not independently SQL-probed.
- Reproduction: `sh "$OUT/l2-run.sh" -k test_identity_columns`.

Literal output from managed run `review-20261225100825-71206` (long strings retained literally):

```text
IDENTITY cost_entries.measurement_id length=0 status=200 error=null
IDENTITY returned=""
IDENTITY cost_entries.measurement_id length=201 status=200 error=null
IDENTITY returned="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
IDENTITY cost_reconciliations.reconciliation_id length=0 status=200 error=null
IDENTITY returned=""
IDENTITY cost_reconciliations.reconciliation_id length=201 status=200 error=null
IDENTITY returned="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
IDENTITY cost_meter_recoveries.recovery_id length=0 status=200 error=null
IDENTITY returned=""
IDENTITY cost_meter_recoveries.recovery_id length=201 status=200 error=null
IDENTITY returned="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

## C5 — Client instructions still say 25 mutations after M26

- Lens(es): L3.
- Tag: doc-drift.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Base src/smi_review/static/client/AGENTS.md contains neither S26 nor the 25 mutations sentence. The stale S26 sentence and the extra M26 check were added in this range.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: `doc-drift` (stale numeric prose, catalog C4.2/C4.6).
- Severity: MINOR.
- Location: `src/smi_review/static/client/AGENTS.md:33` (also exposed through its sibling `CLAUDE.md` symlink).
- Expected: Contract AC22 requires the instruction files to state the installed S26 behavior. AC17 specifies the original 25 mutations M01–M25 **and** the added M26 for e16/S26-GF1, making 26 mutation checks at the reviewed head.
- Actual: The installed client instructions still describe the reducer checker as “default depth 8, deep profile depth 12, 25 mutations.” Both the original 25 checks and M26 exist and pass at this head.
- Input: real, tracked instruction and test files. No fabricated stored value or API response is needed.
- Decided-list distinction: this does not reopen the decided GF1 behavior. The new evidence is the instruction-file number left behind after that fix added M26.
- Every instance found: this one sentence in `src/smi_review/static/client/AGENTS.md:33`, and the same source via `src/smi_review/static/client/CLAUDE.md`. The mentions of 25 inside `spending-form.test.mjs` correctly describe that file's own M01–M25 set and are not instances.

Reproduction, from the pinned source directory:

```sh
node --input-type=module <<'JS'
import {readFileSync, readlinkSync} from 'node:fs';
const docs = readFileSync('src/smi_review/static/client/AGENTS.md', 'utf8');
const base = readFileSync('tests/client/spending-form.test.mjs', 'utf8');
const gf1 = readFileSync('tests/client/spending-form-gf1.test.mjs', 'utf8');
const ids = [...base.matchAll(/\['(M\d\d)',/g)].map(match => match[1]);
if (gf1.includes("test('AC17, S26-GF1: the mutation M26")) ids.push('M26');
console.log('documented mutation count:', docs.match(/(\d+) mutations/)[1]);
console.log('implemented mutation count:', ids.length);
console.log('implemented IDs:', ids.join(' '));
console.log('CLAUDE.md target:', readlinkSync('src/smi_review/static/client/CLAUDE.md'));
JS
```

Literal output:

```text
documented mutation count: 25
implemented mutation count: 26
implemented IDs: M01 M02 M03 M04 M05 M06 M07 M08 M09 M10 M11 M12 M13 M14 M15 M16 M17 M18 M19 M20 M21 M22 M23 M24 M25 M26
CLAUDE.md target: AGENTS.md
```

## C6 — Cost-owner table count remains eight after ninth table ships

- Lens(es): L4.
- Tag: doc-drift.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): Base docs/costs.md:21 says eight tables and base smi_costs/schema.sql declares exactly eight. The statement was accurate at base; cost_scope_requests is new in this range.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: `doc-drift` (C4.6).
- Severity: MINOR.
- Location: `docs/costs.md:21`; implementation: `src/smi_costs/schema.sql:90`.
- Expected: AC22 requires `docs/costs.md` to state installed S26 behavior. AC7/S26-Q1 adds owner table `cost_scope_requests`; the owner therefore has nine tables, as `docs/data-model.md:1950` correctly says.
- Actual: the accounting owner documentation still says “owns eight tables.” Its independently idempotent migration now includes nine CREATE TABLE declarations. This gives incompatible descriptions of the installed persistence boundary.
- Input: real tracked source and documentation; no synthetic rows or external calls.
- All instances found: the only stale owner-table-count sentence is `docs/costs.md:21`. A tracked search for `eight tables`, `8 tables`, `97 installed` and `all 97` found no other stale S26 installed-table count in the reviewed docs/instruction paths. `docs/data-model.md` correctly gives nine cost tables and 98 installed tables.
- Not a decided finding; does not dispute the approved new table or expected guard result.

Reproduction (standard-library static probe; no database):

```sh
python -B - <<'PYPROBE'
from pathlib import Path
import re
schema = Path('src/smi_costs/schema.sql').read_text()
tables = re.findall(r'(?im)^CREATE TABLE IF NOT EXISTS (\w+)', schema)
for number, line in enumerate(Path('docs/costs.md').read_text().splitlines(), 1):
    if 'owns eight tables' in line:
        print(f'docs/costs.md:{number}: documented_table_count=8')
print(f'src/smi_costs/schema.sql: installed_table_count={len(tables)}')
print('tables=' + ','.join(tables))
PYPROBE
```

Literal output:

```text
docs/costs.md:21: documented_table_count=8
src/smi_costs/schema.sql: installed_table_count=9
tables=cost_scopes,cost_operations,cost_entries,cost_ceilings,cost_admissions,cost_route_controls,cost_reconciliations,cost_meter_recoveries,cost_scope_requests
```

## C7 — SC1 documented receipt omits request_id

- Lens(es): L4.
- Tag: doc-drift.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline comparison (`git show 7987374145f72e799e5345429368349ca5390016:<path>`): The SC1 route, new public receipt documentation and spending_reads.py are absent at base. This documented shape mismatch is new.

The file:line, expected/actual, real-or-synthetic input, all instances, and verbatim reproduction(s) follow. Reproduction support files are under OUT; the L2 shorthand `OUT` is `/Users/makinarocks/smi-h2/outputs/review/31bd4a1ee30c41299c7523208c77e14f/dispatches/S26-r1-review`.

- Class: `doc-drift` (C4.1, public wire shape).
- Severity: MINOR.
- Location: `docs/costs.md:102`; implementation: `src/smi_review/spending_reads.py:385`.
- Expected: AC7 specifies SC1 receipt `data` as `{status, request_id, definition, scope_id, definition_digest, recorded_at}`. AC22 requires the public guide to describe the installed behavior.
- Actual: the new SC1 route row says “The receipt is `{status, definition, scope_id, definition_digest, recorded_at}`”, omitting `request_id`. The adapter emits `request_id` in both `data` and the command receipt. This is documentation drift, not a request to remove the correct implementation field.
- Input: real tracked SC1 producer and documentation; no synthetic rows or external calls.
- All instances found: `docs/costs.md:102` is the only public-document receipt-key list for SC1. The helper receipt description in `spending_scopes.py` is not an instance: that internal helper intentionally returns a smaller result before the HTTP adapter adds the request ID.
- Not a decided finding; does not reopen GF2 or the error envelope.

Reproduction (standard-library AST comparison; no database):

```sh
python -B - <<'PYPROBE'
import ast
from pathlib import Path
import re
tree = ast.parse(Path('src/smi_review/spending_reads.py').read_text())
method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'configure')
assignment = next(n for n in ast.walk(method) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'receipt' for t in n.targets))
actual = {key.value for key in assignment.value.keys}
line = next(line for line in Path('docs/costs.md').read_text().splitlines() if 'The receipt is' in line)
documented = set(re.search(r'The receipt is `\{([^}]+)\}`', line).group(1).split(', '))
print('SC1 documented receipt keys=' + ','.join(sorted(documented)))
print('SC1 implemented receipt keys=' + ','.join(sorted(actual)))
print('omitted_from_doc=' + ','.join(sorted(actual - documented)))
PYPROBE
```

Literal output:

```text
SC1 documented receipt keys=definition,definition_digest,recorded_at,scope_id,status
SC1 implemented receipt keys=definition,definition_digest,recorded_at,request_id,scope_id,status
omitted_from_doc=request_id
```

