# H3 round 4 independent blind votes

Review head: 55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c. Two independent fresh voters per candidate; no inherited context. Required voter labels are claude-1 and claude-2. Each supplied its own reproduction.

All eight votes are REAL. C1, C2 and C4 have two BLOCKER votes each; C3 has one MAJOR and one MINOR vote. The severity disagreement is retained without a review-lead vote.

## C1 — claude-1

REAL — BLOCKER

At pinned review head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c`, `tests/h3_registry_scan.py:126–129` checks only the immediate operands of an addition. A three-operand string concatenation with the string in either of the first two positions yields no leaf, so the agreement test silently accepts it.
AC13 (`inputs/H3-contract.md:118`) requires “An f-string or a string concatenation in a slot fails clause (a).” Constraint 35 repeats that requirement. The longer chain is still a string concatenation in the same recognized slot; no requirement restricts it to two operands. This is the explicitly authorized Python sibling of the R3 concatenation correction. Under REVIEW.md, an acceptance criterion failure is BLOCKER.

Own reproduction (no database, source writes or imports of product modules):
`python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/voter-probes-C1-1/probe.py`
Literal output:
```text
leaves('gone_' + left) = [(1, None)]
leaves('gone_' + left + right) = []
leaves(left + 'gone_' + right) = []
leaves(left + right + 'gone_') = [(1, None)]
leaves(('gone_' + left + right) if choice else KNOWN) = []
leaves(f'gone_{left}' + right + tail) = []
clause_a('gone_' + left) = ['src/smi_costs/probe.py:1: cost slot builds a code at run time', 'src/smi_costs/probe.py:2: cost text field is built at run time', 'src/smi_ingestion/probe.py:1: wait slot builds a code at run time', 'src/smi_monitoring/polling/probe.py:1: polling slot builds a code at run time', 'src/smi_monitoring/polling/probe.py:2: status slot builds a code at run time', 'src/smi_monitoring/recent/probe.py:1: recent slot builds a code at run time', 'src/smi_review/api/probe.py:1: API slot builds a code at run time', 'src/smi_review/api/probe.py:2: API slot builds a code at run time']
clause_a('gone_' + left + right) = []
JS chain = ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```
The end-to-end fixtures cover API code/retry, ingestion wait, cost/recent/polling reasons, polling status and the cost text field. Each two-operand control fails; extending it by one operand makes every finding disappear. The JavaScript equivalent remains caught.

## C1 — claude-2

Vote: REAL
Severity: BLOCKER
Evidence:
- AC13 (contract lines 107–118) requires a test failure for a string concatenation in a recognized slot; constraint 35 independently requires this. REVIEW.md classifies an acceptance-criterion failure as BLOCKER.
- At pinned head 55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c, tests/h3_registry_scan.py:126–129 checks only immediate BinOp operands. A nested addition containing the string therefore disappears from leaves().
- Scope is explicitly authorized as the Python sibling of R3-C1. git diff --name-status fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 HEAD -- tests/h3_registry_scan.py prints `A\ttests/h3_registry_scan.py`, confirming this scanner is new since baseline.
- Own no-database probe uses copied registries and synthetic sources solely under voter-probes-C1-2; it exercises API code/retry/reject, waits, cost/recent/polling errors, polling status, and cost text fields.
Command: python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/voter-probes-C1-2/probe.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree
Literal output:
```text
leaves 'gone_' + left => [(1, None)]
leaves 'gone_' + left + right => []
leaves left + 'gone_' + right => []
leaves left + right + 'gone_' => [(1, None)]
leaves flag and ('gone_' + left + right) => []
leaves f'gone_{left}' + right + tail => []
two-operand clause_a: 10 findings; ['API slot builds a code at run time', 'cost slot builds a code at run time', 'cost text field is built at run time', 'polling slot builds a code at run time', 'recent slot builds a code at run time', 'status slot builds a code at run time', 'wait slot builds a code at run time']
three-operand clause_a: []
JS same-chain control: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```

## C2 — claude-1

REAL — BLOCKER — own_repro=true

Evidence:
- Reviewed pinned head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c`; fault is the new substitution branch at `tests/h3_registry_scan.py:457–468` in `git diff 33a3ff2 HEAD`.
- AC13(a) requires unknown recognized slots to fail; AC12/AC13(b) and constraint 38 require a later quoted registered API code outside `registry.mjs` to fail. H3-R3-C4 requires the outer template to end outside substitutions and preserves comments/regex behavior.
- Independent probe: `python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/voter-probes-C2-1/probe.py`.
- Each tail fixture appends three unknown error-object slots and `const registered = 'csrf_required';`; all JavaScript fixtures pass real `node --check`. Literal output:
```text
control: node=0; slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; clause_a=["unregistered API code 'gone_action'", "unregistered API code 'gone_code'", "unregistered API code 'gone_retry'"]; AC12=["client literal 'csrf_required' of the API registry"]
block-brace: node=0; slots=[]; clause_a=[]; AC12=[]
line-brace: node=0; slots=[]; clause_a=[]; AC12=[]
block-backtick: node=0; slots=[]; clause_a=[]; AC12=[]
line-backtick: node=0; slots=[]; clause_a=[]; AC12=[]
regex-brace: node=0; slots=[]; clause_a=[]; AC12=[]
regex-class-brace: node=0; slots=[]; clause_a=[]; AC12=[]
regex-backtick: node=0; slots=[]; clause_a=[]; AC12=[]
leaf-control: node=0; slots=[(1, 'code', None)]; clause_a=['API slot builds a code at run time']; AC12=[]
leaf-block: node=0; slots=[]; clause_a=[]; AC12=[]
leaf-line: node=0; slots=[]; clause_a=[]; AC12=[]
leaf-regex: node=0; slots=[]; clause_a=[]; AC12=[]
```
- The scanner treats comment/regex contents as substitution structure, swallowing later source or ending a template prematurely. This is a reachable agreement-gate failure on covered JavaScript source; BLOCKER follows REVIEW.md's acceptance-criterion-failure scale.

## C2 — claude-2

REAL — BLOCKER

Evidence:
- At pinned head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c`, `tests/h3_registry_scan.py:457–468` treats braces/backticks in substitution comments and regexes as structure; it has no comment/regex skip there.
- AC13(a) requires failure for an unregistered recognized slot; AC12 and AC13(b), constraint 38, require reporting a later quoted registered API literal. R3-C4 and `docs/development.md:334` require a template to end outside its substitutions. These requirements settle the behavior.
- Independent reproduction: `python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/voter-probes-C2-2/probe.py` (real scanner; copied real registry definitions; fixtures only under OUT).
- Each prefix precedes `{error: {code: 'gone_code', retry_kind: 'gone_retry', next_action: 'gone_action'}}` and `const registered = 'csrf_required';`. Literal output:
```text
control: node=0; slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; clause_a=["unregistered API code 'gone_action'", "unregistered API code 'gone_code'", "unregistered API code 'gone_retry'"]; AC12=["client literal 'csrf_required' of the API registry"]
block-brace: node=0; slots=[]; clause_a=[]; AC12=[]
line-brace: node=0; slots=[]; clause_a=[]; AC12=[]
regex-brace: node=0; slots=[]; clause_a=[]; AC12=[]
regex-class: node=0; slots=[]; clause_a=[]; AC12=[]
block-backtick: node=0; slots=[]; clause_a=[]; AC12=[]
leaf-control: node=0; slots=[(1, 'code', None)]; clause_a=['API slot builds a code at run time']
leaf-block: node=0; slots=[]; clause_a=[]
leaf-line: node=0; slots=[]; clause_a=[]
leaf-regex: node=0; slots=[]; clause_a=[]
```
- Prefixes and leaf values are retained in `voter-probes-C2-2/probe.py` and `.mjs` fixtures. `node=0` verifies valid JavaScript, and the control confirms both agreement checks detect the same later sites without the delimiter-bearing comment/regex.
- This is a reachable false pass of explicit acceptance criteria, hence BLOCKER under REVIEW.md. No database, live calls or source writes were used.

## C3 — claude-1

REAL — MAJOR

The scanner produces a false clause-(a) failure for reachable client slot expressions covered by the binding closed grammar.
H3-R2-C4 requires the same closed grammar as Python `leaves`; H3-R3-C2 identifies lower-precedence outer operators as the reason inner concatenations are not slot leaves.
At `tests/h3_registry_scan.py:660–669`, shifts are skipped and bitwise/subtraction operators have no outer-expression handling; `:691–697` then treats the inner addition as the whole leaf.
Own reproduction at pinned head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c`:
`python3 -B OUT/voter-probes-C3-1/probe.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree`
Literal output (selected lines; probe contains all seven operators and both other keys):
```text
'gone_' + x - y | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x << 1 | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x >> 1 | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x >>> 1 | Python=N/A | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x | 1 | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x ^ 1 | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
'gone_' + x & 1 | Python=[] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
('gone_' + x) >> 1 | Python=[] | JS=[] | findings=[]
'gone_' + (x >> 1) | Python=[(1, None)] | JS=[(1, 'code', None)] | findings=['API slot builds a code at run time']
```
The grouping control proves an equivalent outer shift changes the gate result; the last control confirms a true outer concatenation is correctly rejected. The probe invokes the real `clause_a` with copied registry definitions in an isolated output fixture. No database, full-suite or live calls were used.

## C3 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true
Location: tests/h3_registry_scan.py:660–669,691–697.
Requirement: H3-R2-C4 requires the same closed leaf grammar as Python `leaves`; H3-R3-C2 identifies examining concatenation inside an excluded outer expression as the false-positive class. Python `leaves` excludes subtraction, shifts and bitwise operations. The whole numeric expression is therefore outside the string-leaf check.
Cause: `_client_leaves` skips shift tokens and ignores subtraction/bitwise operators, then splits any remaining top-level `+` as though it were the outer expression. Grouping the addition hides that split and changes the result despite preserving expression semantics.
Independent command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/voter-probes-C3-2/probe.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree`
Literal representative output:
```text
"'gone_' + x >> 1": Python=[]; JS=[(1, 'code', None)]; type=number; clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"('gone_' + x) >> 1": Python=[]; JS=[]; type=number; clause_a=[]
"'gone_' + (x >> 1)": Python=[(1, None)]; JS=[(1, 'code', None)]; type=string; clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
retry_kind conditional: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
next_action conditional: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```
The same probe independently reproduced false failures for subtraction, <<, >>>, |, ^ and & as well. Node confirms numeric outer values. The correct concatenation control remains rejected. No source writes, database tests or full suite were used.
MINOR because this is a false failure on rare numeric-valued API-code expressions, with no evidence of affected current client source.

## C4 — claude-1

REAL — BLOCKER — own_repro=true.
AC13 and constraint 35 require string concatenations in recognized slots to fail clause (a). H3-R3-C1 requires a top-level `+` chain with one string operand to yield `(line, None)`; H3-R3-C2 excludes comparison operators, not property names.
At `tests/h3_registry_scan.py:666-667`, an identifier named `in`/`instanceof` after `.` or `?.` sets `compare`, causing the early discard at lines 682-683. The range's actual outer operator is `+`.
Independent probe: `python3 -B OUT/voter-probes-C4-1/probe.py SOURCE` at pinned head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c`. It imports the scanner, copies only the real registries into an OUT fixture, checks valid JS using Node, and invokes `clause_a`.
Literal output (the full matrix additionally checks both optional-member spellings and all three keys):
```text
code/control | node=0 | slots=[(1, 'code', None)] | clause_a=['API slot builds a code at run time']
code/member-in | node=0 | slots=[] | clause_a=[]
code/member-instanceof | node=0 | slots=[] | clause_a=[]
code/optional-in | node=0 | slots=[] | clause_a=[]
code/optional-instanceof | node=0 | slots=[] | clause_a=[]
code/comparison | node=0 | slots=[] | clause_a=[]
retry_kind/control | node=0 | slots=[(1, 'retry_kind', None)] | clause_a=['API slot builds a code at run time']
retry_kind/member-in | node=0 | slots=[] | clause_a=[]
retry_kind/member-instanceof | node=0 | slots=[] | clause_a=[]
retry_kind/optional-in | node=0 | slots=[] | clause_a=[]
next_action/control | node=0 | slots=[(1, 'next_action', None)] | clause_a=['API slot builds a code at run time']
next_action/member-in | node=0 | slots=[] | clause_a=[]
next_action/member-instanceof | node=0 | slots=[] | clause_a=[]
next_action/optional-in | node=0 | slots=[] | clause_a=[]
```
The member expressions are `'gone_' + value.in`, `value.instanceof + 'gone_'`, and their optional-access equivalents, with `value` initialized to an object containing those string-valued properties. The control uses `value.name`; the comparison control actually uses the `in` operator and correctly produces no leaf.
Severity follows REVIEW.md: the reachable bypass fails acceptance criterion AC13.

## C4 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true
Evidence:
- AC13 requires a string concatenation in a recognized slot to fail clause (a); constraint 35 repeats that requirement.
- H3-R3-C1 explicitly requires a top-level `+` chain with one string operand to yield `(line, None)`; H3-R3-C2 excludes comparison operators. Property names `in` and `instanceof` are not comparison operators.
- At `tests/h3_registry_scan.py:666-667`, either identifier spelling sets `compare` even after `.` or `?.`; lines 682-683 then discard the whole concatenation.
- Independent command: `python3 -B OUT/voter-probes-C4-2/probe.py SOURCE` (OUT and SOURCE are the assigned review output directory and pinned source worktree).
- Fixtures contain copied registry definitions and a synthetic client `api.mjs`; no source writes, database tests or live calls.
Literal output excerpt:
```text
code: 'gone_' + value.suffix | node=0 | slots=[(1, 'code', None)] | clause_a=['API slot builds a code at run time']
code: 'gone_' + value.in | node=0 | slots=[] | clause_a=[]
code: value.instanceof + 'gone_' | node=0 | slots=[] | clause_a=[]
code: 'gone_' + value?.in | node=0 | slots=[] | clause_a=[]
code: value?.instanceof + 'gone_' | node=0 | slots=[] | clause_a=[]
code: 'gone_' + value.suffix === expected | node=0 | slots=[] | clause_a=[]
```
- The same probe reproduces all four member-access variants for `retry_kind` and `next_action`, with `node=0`, `slots=[]`, `clause_a=[]`; their ordinary-property controls each produce the expected runtime-build finding.
- The range adds the unqualified identifier check and early `compare` return; this is a defect in the R3-C2 correction. The acceptance-criterion failure makes it BLOCKER under REVIEW.md.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
