# H3-R4-L3-1 — Extending a Python string concatenation silently disables clause (a)

- Class: `composition-order` / `registry-drift`
- Severity: BLOCKER
- Location: `tests/h3_registry_scan.py:126` (the immediate-child predicate at lines 126–128).
- Expected: AC13's slot-expression paragraph and constraint 35 require an f-string or string concatenation in a recognized slot to fail clause (a). H3-R3-C1 also requires the concatenation rule at every conditional/logical leaf position. Adding another concatenated name must not make a built code pass. The routing note explicitly authorizes checking the Python sibling `leaves` for longer chains.
- Actual: `leaves` tests only the immediate children of the outer `Add`/`Mod`. Python parses a three-operand chain as nested `BinOp`s. When the string is in an inner addition, neither outer child is a string/f-string, so the entire slot produces no leaf and `clause_a` returns no finding. A trailing string still fails, making the guard depend on operand order. The corrected JavaScript counterpart detects the same three-operand chain.
- Instances: the single `leaves` predicate serves API error/retry arguments and defaults (`api_slots`), waits (`wait_slots`), every cost/recent/polling code slot (`code_slots`), polling statuses, and cost `text` field arguments (`text_fields`). The probe exercises API code and retry kind, wait, cost/recent/polling reasons, polling status and cost text field. Conditional and boolean leaf wrappers have the same bypass. Left-associated chains, explicitly right-grouped chains and chains containing an inner f-string all reproduce it. Chained `%` formatting also has this immediate-child defect, as shown below. This scanner did not exist at ticket baseline `fb3552c`; this is the authorized sibling of the corrected C1 concatenation class, rather than a request to reverse a decided behavior.

Reproduction (writes only under `OUT/probes-L3`):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/probes-L3/concat.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree
```

Literal output:

```text
leaves('gone_' + first) = [(1, None)]
leaves('gone_' + first + second) = []
leaves(first + 'gone_' + second) = []
leaves(first + second + 'gone_') = [(1, None)]
leaves(first + ('gone_' + second)) = []
leaves(('gone_' + first) + (second + third)) = []
leaves(('gone_' + first + second) if choice else API.UNAVAILABLE) = []
leaves(unknown or ('gone_' + first + second)) = []
leaves(f'gone_{first}' + second + third) = []
leaves('gone_%s' % first % second) = []
clause_a Python 'gone_' + first: ['src/smi_costs/probe.py:1: cost slot builds a code at run time', 'src/smi_costs/probe.py:2: cost text field is built at run time', 'src/smi_ingestion/probe.py:1: wait slot builds a code at run time', 'src/smi_monitoring/polling/probe.py:1: polling slot builds a code at run time', 'src/smi_monitoring/polling/probe.py:2: status slot builds a code at run time', 'src/smi_monitoring/recent/probe.py:1: recent slot builds a code at run time', 'src/smi_review/api/probe.py:1: API slot builds a code at run time', 'src/smi_review/api/probe.py:2: API slot builds a code at run time']
clause_a Python 'gone_' + first + second: []
clause_a JS long chain: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```

# H3-R4-L3-2 — Other outer numeric operators still expose inner concatenations as client slot leaves

- Class: `composition-order`
- Severity: BLOCKER
- Location: `tests/h3_registry_scan.py:660` and `:691` (only comparisons/arrows suppress the otherwise unconditional top-level `+` split).
- Expected: H3-R2-C4's binding correction requires the same closed slot-leaf grammar as Python `leaves`. H3-R3-C2's binding root cause is inspecting an operator inside an excluded outer expression as though it were the slot value. A whole subtraction/shift/bitwise expression has no string leaf under that grammar, just as an outer comparison has none. A parenthesized shift used as an operand of an outer concatenation must continue to fail.
- Actual: the correction excludes comparisons but skips over shift operators and ignores subtraction/bitwise operators. The walk then finds an inner `+` and returns `None`, wrongly failing clause (a). Node confirms these whole expressions evaluate to numbers, and Python's corresponding `leaves` returns no leaf. The `===` correction control passes, while the grouped-shift-in-concatenation control correctly fails.
- Instances: subtraction, `<<`, `>>`, `>>>`, `|`, `^`, and `&`; an inner concatenation on either side of the outer operator; all three keys (`code`, `retry_kind`, `next_action`); whole values, `?:` branches and logical operands. These are sibling operator forms of H3-R3-C2, with new evidence beyond its decided comparison/arrow examples. No change to the decided `||`/`&&`/`??` leaf rule is requested.

Reproduction (run `concat.py` first to create the isolated registry fixture):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/probes-L3/operators.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree
```

Literal output:

```text
'gone_' + x - y | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x << 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x >> 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x >>> 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x | 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x ^ 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x & 1 | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
x << y + 'gone_' | Python leaves=[] | JS slots=[(1, 'code', None)] | node=0:number
'gone_' + x === y | Python leaves=[] | JS slots=[] | node=0:boolean
'gone_' + (x >> 1) | Python leaves=[(1, None)] | JS slots=[(1, 'code', None)] | node=0:string
clause_a code: 'gone_' + x - y = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a code: x ? 'gone_' + y >> 1 : ERROR.UNAVAILABLE = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a code: x || ('gone_' + y | 1) = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a retry_kind: 'gone_' + x - y = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a retry_kind: x ? 'gone_' + y >> 1 : ERROR.UNAVAILABLE = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a retry_kind: x || ('gone_' + y | 1) = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a next_action: 'gone_' + x - y = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a next_action: x ? 'gone_' + y >> 1 : ERROR.UNAVAILABLE = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
clause_a next_action: x || ('gone_' + y | 1) = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```

Regression probe: `python3 -B OUT/probes-L3/compare.py <source>` loads the helper at `33a3ff2` via `git show` and compares both consumers of the changed lexer. All six real client files have byte-for-byte equal token tuples and equal slot tuples before/after; both heads give `clause_a=[]; client_literals=[]`. No database or full-suite tests were run, and no source file was written.
