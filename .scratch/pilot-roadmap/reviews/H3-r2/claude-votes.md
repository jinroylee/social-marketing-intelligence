# H3 round-2 blind votes

Review HEAD: `0d769533173303fda8db56deea750ebb835573f8`. Eight fresh agents judged one candidate each with no inherited context. The supplied candidate packets omitted severity discussions. Each report below preserves the voter's own evidence; the final block contains exactly eight votes.

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 | REAL / BLOCKER | REAL / BLOCKER |
| C2 | REAL / BLOCKER | REAL / BLOCKER |
| C3 | REAL / BLOCKER | REAL / BLOCKER |
| C4 | REAL / BLOCKER | REAL / BLOCKER |

## C1 / claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Head: `0d769533173303fda8db56deea750ebb835573f8`; location: `tests/h3_registry_scan.py:599–600`.
- AC13(e), its documented-list paragraph, constraint 39 and R60 require every region's code-span texts to equal the registry and every extra span to fail. AC2(a) permits multiline spans and requires equal delimiter lengths; R14 excludes escaped openings.
- Independently wrote `voter-C1-1/check_lists.py`, importing the head scanner and copying only the API registry into an output-directory fixture. Used API retry kinds with block-quote continuations, rather than the candidate's wait-code fixtures or scripts.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C1-1/check_lists.py` (exit 0); complete literal output: `voter-C1-1/output.txt`.
- Literal output for the invalid multiline case:
```text
multiline_unknown AC2= [(2, 'configuration-required'), (3, 'exact-local-resume'), (4, 'new-human-request'), (5, 'operator-reconciliation'), (6, 'same-read'), (7, 'unknown-external-response'), (8, 'ghost-retry')]
  listed= ['configuration-required', 'exact-local-resume', 'new-human-request', 'operator-reconciliation', 'same-read', 'unknown-external-response'] findings= []
multiline_registered AC2= [(2, 'configuration-required'), (5, 'exact-local-resume'), (8, 'new-human-request'), (11, 'operator-reconciliation'), (14, 'same-read'), (17, 'unknown-external-response')]
  listed= [] findings= ["docs/multiline_registered.md:1: api-retry-kinds list misses ['configuration-required', 'exact-local-resume', 'new-human-request', 'operator-reconciliation', 'same-read', 'unknown-external-response']"]
unequal_delimiters AC2= []
  listed= ['configuration-required', 'exact-local-resume', 'new-human-request', 'operator-reconciliation', 'same-read', 'unknown-external-response'] findings= []
```
- Ordinary complete-list control passed; an ordinary extra `ghost-retry` failed at line 8. Escaping that span's opening removed it from AC2 spans while the agreement scanner still rejected it as an extra code.
- This is reachable through the actual `scan.documented` used by `test_marked_documented_lists_equal_their_registries`; all markers share the faulty extraction. It follows the corrected C12 parsing class inside the same function. Current documents need not already use this formatting: detecting such future drift is the required checker behavior.
- BLOCKER follows REVIEW.md's explicit “an acceptance criterion fails” rule: AC13's mandated agreement check demonstrably accepts a list with an unknown code and rejects a valid list. No database, provider, full-suite run or source write was needed.

## C1 / claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence (independent, 21 lines):
- Review HEAD verified: `0d769533173303fda8db56deea750ebb835573f8`.
- AC13(e), its documented-list definition, constraint 39 and R60 require list membership/equality over code-span texts. AC2(a) allows multiline spans and requires equal delimiter lengths; R14 excludes escaped openings.
- `tests/h3_registry_scan.py:567` parses AC2 spans, but `:598-600` collects entries with a separate per-line regex. This common site handles all 11 MARKERS.
- Fresh fixture copies only the real ingestion registry; the probe uses two-backtick multiline spans and its own `retired_wait` value. No hunter script was run.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C1-2/independent_probe.py`
```text
control AC2=[(2, 'provider_operation_ambiguous'), (3, 'provider_pending')]
  listed=['provider_operation_ambiguous', 'provider_pending']; findings=[]
unknown_single AC2=[(2, 'provider_operation_ambiguous'), (3, 'provider_pending'), (4, 'retired_wait')]
  listed=['provider_operation_ambiguous', 'provider_pending', 'retired_wait']; findings=["docs/unknown_single.md:4: 'retired_wait' is not a code of ingestion-wait-codes"]
unknown_multiline AC2=[(2, 'provider_operation_ambiguous'), (3, 'provider_pending'), (4, 'retired_wait')]
  listed=['provider_operation_ambiguous', 'provider_pending']; findings=[]
valid_multiline AC2=[(2, 'provider_operation_ambiguous'), (5, 'provider_pending')]
  listed=[]; findings=["docs/valid_multiline.md:1: ingestion-wait-codes list misses ['provider_operation_ambiguous', 'provider_pending']"]
unequal_runs AC2=[]
  listed=['provider_operation_ambiguous', 'provider_pending']; findings=[]
escaped_unknown AC2=[(2, 'provider_operation_ambiguous'), (3, 'provider_pending')]
  listed=['provider_operation_ambiguous', 'provider_pending', 'retired_wait\\']; findings=["docs/escaped_unknown.md:4: 'retired_wait\\\\' is not a code of ingestion-wait-codes"]
```
- Unknown multiline content is silently omitted; valid multiline entries are omitted; non-spans become entries. These are explicit AC13(e) failures, hence BLOCKER under REVIEW.md's acceptance-criterion rule.
- In scope as the C12 sibling span-parsing class in the corrected function. Baseline `git cat-file -e fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exits 128 (path absent), so not PRE-EXISTING.
- Read the staged check record/full-suite log; no full suite, database or provider call was run. Source writes and bytecode were disabled.

## C2 / claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD: `0d769533173303fda8db56deea750ebb835573f8` (detached branch).
- `tools/docs_freshness.py:939` calls `.get('scripts', {})` on the unchecked `project` value; its exception handler does not catch `AttributeError`.
- AC5 says “No traceback is printed for any input”; constraint 5 says “No input gives a traceback.” AC4 requires undeclared console scripts to produce a missing-command failure.
- REVIEW.md assigns BLOCKER when an acceptance criterion fails; this directly violates AC5.
- Independently created tracked Git fixtures under `voter-C2-1/`, loaded the actual HEAD tool by file location, and called its public `run(root)` with bytecode disabled. No hunter script was opened or reused.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C2-1/reproduce.py`
- Literal output (full traceback retained in `voter-C2-1/output.txt`):
```text
missing-project (['Missing command in docs/input.md:1: "smi-ingest"', 'Missing command in docs/input.md:4: "smi-review"'], 1)
valid-script ([], 0)
integer-project AttributeError: 'int' object has no attribute 'get'
array-project AttributeError: 'list' object has no attribute 'get'
string-project AttributeError: 'str' object has no attribute 'get'
integer-scripts (['Missing command in docs/input.md:1: "smi-ingest"', 'Missing command in docs/input.md:4: "smi-review"'], 1)
```
- The traceback reaches `run → check_document → span → command → _program_entries → console_script:939`. These TOML documents parse successfully; failure occurs during metadata shape handling, before a missing-command result can return.
- This is within the corrected console-script resolver's hostile-configuration class. It does not challenge constraints 45–46.

## C2 / claude-2

Vote: REAL
Severity: BLOCKER

Evidence (independent reproduction; no hunter script used):
- At pinned HEAD `0d769533173303fda8db56deea750ebb835573f8`, `tools/docs_freshness.py:939` calls `.get('scripts', {})` on an unchecked `project` value; its exception handler omits `AttributeError`.
- AC5 and constraint 5 explicitly require no traceback for any input. AC4 requires an undeclared console script to give a missing-command diagnostic. Invalid project metadata is not an exception to these requirements.
- I copied the exact pinned checker into my own tracked synthetic repository and invoked its standalone entry point from another directory with bytecode disabled. The fixtures contain inline `smi-ingest` and fenced `smi-review` commands; six malformed-shape cases and four controls ran without databases or providers.
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C2-2/reproduce.py`
```text
head=0d769533173303fda8db56deea750ebb835573f8
checker_sha256=04a27d2a954de38edc718bc691d9204545d940d253144ad10e8efa36fc36db4a
smi-ingest integer: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'int' object has no attribute 'get'
smi-ingest array: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'list' object has no attribute 'get'
smi-ingest string: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'str' object has no attribute 'get'
smi-ingest scripts-scalar-control: exit=1; traceback=False; stdout='Missing command in docs/x.md:1: "smi-ingest"'; stderr_last=(none)
smi-ingest valid-function-control: exit=0; traceback=False; stdout='Documentation freshness passed.'; stderr_last=(none)
smi-review integer: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'int' object has no attribute 'get'
smi-review array: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'list' object has no attribute 'get'
smi-review string: exit=1; traceback=True; stdout=''; stderr_last=AttributeError: 'str' object has no attribute 'get'
smi-review scripts-scalar-control: exit=1; traceback=False; stdout='Missing command in docs/x.md:2: "smi-review"'; stderr_last=(none)
smi-review valid-function-control: exit=0; traceback=False; stdout='Documentation freshness passed.'; stderr_last=(none)
```
- The captured standalone traceback reaches `console_script`, line 939. Raw stderr/stdout files and the independent script are under `voter-C2-2/`.
- Scope: the same console-script metadata boundary corrected for H3-R1-C3. Baseline `git cat-file -e fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tools/docs_freshness.py` confirms the checker did not exist there. PRE-EXISTING: no.
- BLOCKER follows REVIEW.md's explicit rule that an acceptance-criterion failure is BLOCKER: AC5 fails, although the current real repository's valid metadata is unaffected.

## C3 / claude-1

Vote: REAL
Severity: BLOCKER

Evidence (independent reproduction; 20 lines):
AC13(a)'s API slot table requires unknown values of `code`, `retry_kind` and `next_action` in error objects to fail. H3-R1-C10 explicitly includes quoted string keys with those values; these are ordinary quoted keys, not computed keys.
At `tests/h3_registry_scan.py:441`, escape processing deletes the backslash instead of decoding JavaScript strings; the key comparison at line 511 consequently skips the slots. This is an incomplete C10 correction within round-2 scope.
I independently loaded the pinned scanner, copied the five registry definitions into my own fixture, and generated a function returning an error object. Node evaluated each generated function. Both escaped forms give the exact required key names at runtime, but clause (a) produces no finding. The plain control produces a finding; its three identical findings deduplicate.
Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C3-1/reproduce.py`
Literal output:
```text
HEAD=0d769533173303fda8db56deea750ebb835573f8
plain runtime_keys=["code","retry_kind","next_action"]
plain slots=[(1, 'code', 'independent_unregistered'), (1, 'retry_kind', 'independent_unregistered'), (1, 'next_action', 'independent_unregistered')]
plain findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'independent_unregistered'"]
unicode runtime_keys=["code","retry_kind","next_action"]
unicode slots=[]
unicode findings=[]
hex runtime_keys=["code","retry_kind","next_action"]
hex slots=[]
hex findings=[]
All independent probe assertions passed.
```
Severity follows REVIEW.md's explicit rule: an acceptance criterion fails. The observed impact is a scanner false negative on valid source; this reproduction does not claim an existing production emission uses escaped keys.

## C3 / claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

AC13(a) requires an agreement-test failure for an unregistered value in each API error-object slot. The binding C10 correction includes quoted string keys with these values; neither AC13 nor the constraints exclude JavaScript escapes. This acceptance criterion fails, which is BLOCKER under REVIEW.md.

At `tests/h3_registry_scan.py:441`, backslashes are removed instead of decoding JavaScript escapes. At `:511`, the resulting `u0063ode`/`x63ode` token cannot match `code` (likewise for the other two keys). This is an incomplete C10 correction in the scoped diff. My independently written fixture uses a nested error object and the five actual registry definitions, with no hunter scripts or database.

Evidence (independently obtained; 10 output lines):
Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C3-2/reproduce.py`
```text
HEAD=0d769533173303fda8db56deea750ebb835573f8
ordinary: node_keys=["code","retry_kind","next_action"]
ordinary: scanner_slots=[(1, 'code', 'c3_unknown_code'), (1, 'retry_kind', 'c3_unknown_retry'), (1, 'next_action', 'c3_unknown_action')]
ordinary: clause_a=["src/smi_review/static/client/api.mjs:1: unregistered API code 'c3_unknown_action'", "src/smi_review/static/client/api.mjs:1: unregistered API code 'c3_unknown_code'", "src/smi_review/static/client/api.mjs:1: unregistered API code 'c3_unknown_retry'"]
unicode: node_keys=["code","retry_kind","next_action"]
unicode: scanner_slots=[]
unicode: clause_a=[]
hex: node_keys=["code","retry_kind","next_action"]
hex: scanner_slots=[]
hex: clause_a=[]
```

## C4 / claude-1

Vote: REAL
Severity: BLOCKER

Evidence (independent reproduction):
- Pinned HEAD `0d769533173303fda8db56deea750ebb835573f8`; location `tests/h3_registry_scan.py:516-530`, consumed at `:329-331`.
- AC13 explicitly excludes “values from names, calls and `getattr`”; constraint 35 excludes helper positional arguments. These inputs therefore must produce no clause-(a) findings. The acceptance boundary fails, warranting BLOCKER under REVIEW.md; the current real tree itself passes.
- Independently constructed synthetic root copies only the five actual registry definitions and client registry. Helpers return registry constants. Node executes locally, with no network or provider calls. The complete `clause_a` check incorrectly rejects all three fields under all three key spellings.
- Scope: C10's newly recognized quoted keys expose this existing value-walk defect; its unquoted sibling shares the defect. C10's instruction to leave value scanning unchanged does not amend AC13's explicit exclusion. The scanner does not exist at ticket baseline `fb3552c` (independently verified by `git show`, exit 128).
- Command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/voter-C4-1/repro.py`
- Literal independently obtained output:
```text
HEAD: 0d769533173303fda8db56deea750ebb835573f8
real-tree clause_a: []
plain runtime: {"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
plain clause_a: ["src/smi_review/static/client/api.mjs:6: unregistered API code 'transport-code'", "src/smi_review/static/client/api.mjs:7: unregistered API code 'transport-retry_kind'", "src/smi_review/static/client/api.mjs:8: unregistered API code 'transport-next_action'"]
single runtime: {"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
single clause_a: ["src/smi_review/static/client/api.mjs:6: unregistered API code 'transport-code'", "src/smi_review/static/client/api.mjs:7: unregistered API code 'transport-retry_kind'", "src/smi_review/static/client/api.mjs:8: unregistered API code 'transport-next_action'"]
double runtime: {"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
double clause_a: ["src/smi_review/static/client/api.mjs:6: unregistered API code 'transport-code'", "src/smi_review/static/client/api.mjs:7: unregistered API code 'transport-retry_kind'", "src/smi_review/static/client/api.mjs:8: unregistered API code 'transport-next_action'"]
direct-literal positive controls: 9/9 rejected
registered-name negative control: []
```

## C4 / claude-2

Vote: REAL
Severity: BLOCKER
Own reproduction: true

Evidence (23 lines):
AC13 excludes “values from names, calls and `getattr`”; constraint 35 excludes helper positional arguments. The quoted-key correction reaches this same invalid value walk, so C4 is in round-2 scope.
`tests/h3_registry_scan.py:516-530` scans call arguments and `:329-331` reports them. This violates AC13’s closed boundary (BLOCKER under REVIEW.md’s acceptance-criterion scale).
Independent command: `python3 -B voter-C4-2/probe.py` (from this report’s directory). Fixtures copy only the five registries and generated client registry; Node runs local helpers returning those registry constants.
```text
HEAD=0d769533173303fda8db56deea750ebb835573f8
unquoted runtime={"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
unquoted src/smi_review/static/client/api.mjs:6: unregistered API code 'classifier-tag-code'
unquoted src/smi_review/static/client/api.mjs:7: unregistered API code 'classifier-tag-retry_kind'
unquoted src/smi_review/static/client/api.mjs:8: unregistered API code 'classifier-tag-next_action'
unquoted controls: registry-constant findings=0, direct-unknown findings=3
single runtime={"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
single src/smi_review/static/client/api.mjs:6: unregistered API code 'classifier-tag-code'
single src/smi_review/static/client/api.mjs:7: unregistered API code 'classifier-tag-retry_kind'
single src/smi_review/static/client/api.mjs:8: unregistered API code 'classifier-tag-next_action'
single controls: registry-constant findings=0, direct-unknown findings=3
double runtime={"code":"unavailable","retry_kind":"same-read","next_action":"retry-read"}
double src/smi_review/static/client/api.mjs:6: unregistered API code 'classifier-tag-code'
double src/smi_review/static/client/api.mjs:7: unregistered API code 'classifier-tag-retry_kind'
double src/smi_review/static/client/api.mjs:8: unregistered API code 'classifier-tag-next_action'
double controls: registry-constant findings=0, direct-unknown findings=3
independent cases: 9 call false positives; 9 constant passes; 9 direct-unknown detections
```

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
