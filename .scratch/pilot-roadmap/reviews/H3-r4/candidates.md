# H3 round 4 merged candidates

HEAD: 55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c. Correction base: 33a3ff2. Ticket baseline: fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6.

Four candidates merge nine hunter findings. All are new relative to the ticket baseline. They report violations or authorized sibling classes, preserving prior decided rules. No votes are included.

# C1 — Python concatenation chains bypass clause (a)

Lenses: L1, L3, L4

Tag: spec-intent; composition-order; registry-drift; doc-drift

Proposed severity: BLOCKER

File:line: tests/h3_registry_scan.py:126

Expected: AC13(a), constraint 35: string concatenation in a recognized slot fails clause (a).

Actual: Only immediate BinOp children are checked, so strings inside longer/nested chains disappear.

PRE-EXISTING: no. git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py returned exit 128: fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'. This scanner is new since the ticket baseline; see baseline-check.md.

All instances: All Python slot families, conditional/logical wrappers, nested additions, f-string and chained-formatting variants.

## Reproduction record L1

H3-R4-L1-1 — Python concatenation chains bypass clause (a)

- Class: spec-intent; C5 registry-drift.
- Location: `tests/h3_registry_scan.py:126–129` (`leaves`).
- Expected: AC13(a) and constraint 35 require a string concatenation in a recognized slot to fail. The round-4 routing explicitly permits this sibling of the R3-C1 concatenation correction. Adding another concatenation operand must not make the built code disappear from the agreement check.
- Actual: only the two immediate children of the outermost `ast.BinOp` are inspected. Python associates `+` to the left, so `'gone_' + suffix + other` has a `BinOp` left child and a name right child and yields nothing. The new client walk rejects the equivalent three-operand chain. The Python test suite covers a two-operand concatenation, so it does not expose this difference.
- New evidence relative to the decided R3-C1 finding: that finding concerned grouped JavaScript operands. This is the Python sibling, with a three-operand chain and end-to-end clause-(a) results across the owner/slot families; it does not challenge the required grouped-operand behavior.

Reproduction (no database; fixtures are under OUT):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/probes-L1/probe.py /Users/makinarocks/smi-h2/sources/review/9ea36437f0dd4216aaa89410b9b54e1e/tree
```

Literal output (relevant sections):

```text
PYTHON CONCATENATION
'gone_' + suffix -> [(1, None)]
'gone_' + suffix + other -> []
prefix + 'gone_' + suffix -> []
prefix + suffix + 'gone_' -> [(1, None)]
('gone_' + suffix) + other -> []
f'gone_{suffix}' + other + tail -> []
'gone_%s' % suffix + tail -> []
condition and ('gone_' + suffix + other) -> []
('gone_' + suffix + other) if condition else KNOWN -> []
PYTHON SLOT FAMILIES
api: ApiFault('gone_' + suffix + other) -> []
api: ApiFault(KNOWN, 503, 'gone_' + suffix + other) -> []
api: reject(response, 'gone_' + suffix + other) -> []
wait: wait('gone_' + suffix + other) -> []
wait: save(waiting='gone_' + suffix + other) -> []
cost: raise EvidenceError('gone_' + suffix + other) -> []
recent: raise EvidenceError('gone_' + suffix + other) -> []
polling: raise EvidenceError('gone_' + suffix + other) -> []
polling: finish(status='gone_' + suffix + other) -> []
cost: text(value, 'gone_' + suffix + other) -> []
CLIENT CONCATENATION CONTROL
['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```

All found instances share this `leaves` site: API code and retry-kind arguments, router `reject`, ingestion `wait` and `waiting=`, cost/recent/polling error codes, polling statuses, and the cost `text` field. The bypass survives enclosing conditional/logical leaf positions and a grouped left concatenation; a left f-string or formatting expression followed by another two additions also bypasses it. A string as the final operand remains caught, as the control shows.

## Reproduction record L3

H3-R4-L3-1 — Extending a Python string concatenation silently disables clause (a)

- Class: `composition-order` / `registry-drift`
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

## Reproduction record L4

SNN-RK-L4-3 — Python concatenation chains disagree with the corrected client walk

- Class: registry-drift (C5), doc-drift (C4).
- Code: `tests/h3_registry_scan.py:127`–`:130` (`leaves`); corresponding corrected client rule at `:691`–`:697`. Document: `docs/development.md:336` and `:348`.
- Expected: AC13 and constraint 35 require a string concatenation in a recognized slot to fail. The corrected client walk handles a top-level chain with a string operand. The Python sibling must likewise reject `'gone_' + left + right` and `left + 'gone_' + right`, rather than depending on the string being the final operand.
- Actual: Python builds these chains as nested `BinOp` nodes. `leaves` checks only the two immediate operands of the outer node; neither is a string for the first two forms, so it yields nothing. Only `left + right + 'gone_'` is caught. The closed emission-slot check passes for API, ingestion wait, cost, recent and polling owners.
- New evidence relative to H3-R3-C1: this is the explicitly authorized Python sibling of its concatenation class, not the decided grouped-client behavior. No Python counterpart correction was made.
- Every instance found: the shared `leaves` routine affects every Python slot passed to it: API code/retry/default slots, ingestion wait slots, cost/recent/polling code slots and polling status slots. Reproduced representative slots in all five owners. String prefixes at either of the first two positions in a three-operand chain bypass it; a final string operand is the control.

Reproduction: the same probe command, with literal output:

```text
python 'gone_' + left + right | leaves=[]
python left + 'gone_' + right | leaves=[]
python left + right + 'gone_' | leaves=[(1, None)]
api | clause_a=[]
wait | clause_a=[]
cost | clause_a=[]
recent | clause_a=[]
polling | clause_a=[]
```

The concrete representative source expressions are `ApiFault('gone_' + left + right)`, `def wait(code='gone_' + left + right): pass`, and `reason = 'gone_' + left + right` in each of the last three owners.


---

# C2 — Template substitution comments and regex corrupt token boundaries

Lenses: L1, L2, L4

Tag: spec-intent; hostile-input; behaviour-change; registry-drift; doc-drift

Proposed severity: BLOCKER

File:line: tests/h3_registry_scan.py:457

Expected: AC12/AC13(a), constraints 35/38 and R3-C4: templates remain single leaves, later slots/literals remain visible, and comment/regex handling does not change.

Actual: Comment/regex delimiters are read as structure, prematurely ending templates or absorbing later slots and duplicate registered literals.

PRE-EXISTING: no. git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py returned exit 128: fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'. This scanner is new since the ticket baseline; see baseline-check.md.

All instances: Block/line comments, regex bodies/classes; brace/backtick and combined delimiters; all client slot keys and literal consumers.

## Reproduction record L1

H3-R4-L1-2 — Comments and regex inside template substitutions break the new balanced scan

- Class: spec-intent; C1 text-unicode (tokenization), C5 registry-drift.
- Location: `tests/h3_registry_scan.py:457–468` (`_js_template`).
- Expected: AC13(a), constraint 35, the R2-C4 closed leaf rule and the R3-C4 correction require a substituted template in a slot leaf to yield `None` and fail clause (a). The R3-C4 required behavior and `docs/development.md:334` say a template ends at a backtick outside its substitutions. A brace/backtick inside a JavaScript comment or regex literal inside `${…}` is not the substitution delimiter.
- Actual: the new substitution branch handles quoted strings, nested templates and braces, but reads comment and regex bodies as syntax. A `}` in either body closes the substitution; a following backtick ends the template prematurely. These valid substituted templates then yield no slot and `clause_a == []`.
- New evidence relative to R3-C4: its nested-template and quoted-backtick rows are fixed; these are comment and regex delimiter instances within the same new substitution scanner. This does not ask to change any decided template leaf rule.

Reproduction: the same probe command above. Each row writes a complete `.mjs` fixture and invokes `node --check`; `node=0` confirms valid JavaScript. Literal output:

```text
TEMPLATE SUBSTITUTION LEXING
'`gone_${suffix}`' node=0 slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
'`gone_${/* }` */ suffix}`' node=0 slots=[] clause_a=[]
'`gone_${// }`\nsuffix}`' node=0 slots=[] clause_a=[]
'`gone_${/}`/.test(suffix)}`' node=0 slots=[] clause_a=[]
'`gone_${/* ` */ suffix}`' node=0 slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
'`gone_${/`/.test(suffix)}`' node=0 slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
```

All found instances: block-comment body, line-comment body and regex-literal body with the `}`-then-backtick sequence. They share the one substitution scanner; the last two rows isolate the combined delimiter requirement.

## Reproduction record L2

SNN-RK-L2-1

- Class: hostile-input (C3), behaviour-change (C6)
- Location: `tests/h3_registry_scan.py:457`–`468` (`_js_template` substitution walk; consumed by `js_tokens`, `client_error_slots` and `js_literals`).
- Expected: H3 AC13(a) requires failure for each recognized unregistered error-object value, and AC12/AC13(b), constraint 38 require finding a quoted registered API code outside `registry.mjs`. The H3-R3-C4 correction says comments and regex literals do not change. Valid comments/regex literals within an interpolation must not introduce actual substitution braces or templates, and must not hide later source. `docs/development.md:334` promises that a template ends at its first backtick outside the substitution.
- Actual: `_js_template` treats braces, quotes and backticks inside comments and regular expressions as JavaScript syntax. An unmatched opening brace in such a comment/regex leaves a phantom brace on the stack. It then interprets the real closing backtick as a nested template opener and absorbs the rest of the file. Consequently **both agreement checks return empty lists** even though three later recognized slots contain unregistered codes and a later plain string repeats `csrf_required`.
- New evidence relative to decided H3-R3-C4: this is not the previously corrected nested-template case. Three cases below regress from `33a3ff2`: ordinary block/line comments and a regex inside an interpolation hide later code at the review head, while the correction base detects all later slots. Backtick-bearing comments and regex are sibling instances of the same missing lexical-context handling.

Reproduction:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/9ea36437f0dd4216aaa89410b9b54e1e/dispatches/H3-r4-review/probes-L2/hostile_probe.py
```

The probe creates only its own OUT fixtures, loads the real scanner, compares its slot results with the correction base, and runs `node --check` on every fixture. Each fixture appends this source after its template prefix:

```js
const e = {error: {code: 'gone_code', retry_kind: 'gone_retry', next_action: 'gone_action'}};
const registered = 'csrf_required';
```

Literal output for all five failing instances:

```text
block-brace: node=0; baseline_slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
block-backtick: node=0; baseline_slots=[]; head_slots=[]; clause_a=[]; client_literals=[]
line-brace: node=0; baseline_slots=[(3, 'code', 'gone_code'), (3, 'retry_kind', 'gone_retry'), (3, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
regex-brace: node=0; baseline_slots=[(2, 'code', 'gone_code'), (2, 'retry_kind', 'gone_retry'), (2, 'next_action', 'gone_action')]; head_slots=[]; clause_a=[]; client_literals=[]
regex-backtick: node=0; baseline_slots=[]; head_slots=[]; clause_a=[]; client_literals=[]
```

All instances found in the scoped lexical class are:

| Probe | Template prefix |
|---|---|
| block-brace | ``const display = `label_${/* { */ suffix}`;`` |
| block-backtick | ``const display = `label_${/* ` */ suffix}`;`` |
| line-brace | ``const display = `label_${// {`` followed by newline and ``suffix}`;`` |
| regex-brace | ``const display = `label_${/{/.source}`;`` |
| regex-backtick | ``const display = `label_${/`/.source}`;`` |

The shared lexer makes the same failure reachable for every client module examined by `client_literals`; in `api.mjs` it additionally hides each of the three slot kinds, with quoted or unquoted keys. No instance currently occurs in the six tracked client modules; these are valid synthetic future edits the agreement gate is required to detect.

Additional probes run (no further candidates): `template_probe.py` exercises the same contexts in the code slot itself, a normal template control, and mixed CJK/Latin/accented nested templates. `hostile_probe.py` also exercises NFC/NFD accents, full-width forms, case-fold-sensitive characters, empty/whitespace and exclusion/negation strings, whole-code versus fragments in both directions including CJK adjacency, exact key boundaries, escaped registered literals, 10,000 grouping levels, 10,000 nested templates, a one-million-character code string, a 5,000-digit integer and a 5,000-digit Unicode escape. All complete without traceback. Long paths and abbreviated CLI flags do not enter the authorized changed lexer/slot-walk paths.

## Reproduction record L4

SNN-RK-L4-2 — Delimiters in substitution comments or regexes swallow later registry sites

- Class: registry-drift (C5), doc-drift (C4).
- Code: `tests/h3_registry_scan.py:457`–`:468` in `_js_template`. Document: `docs/development.md:334` says a template ends at the first backtick outside its substitutions; `:336`–`:337` promises failures for unknown slot codes and duplicate literals. The lexer docstring `tests/h3_registry_scan.py:479` also says comments and regular-expression literals are ignored.
- Expected: AC12/AC13, constraint 38 and H3-R3-C4 require the template to end at its actual closing backtick, without changing comment/regex handling. A following `{code: 'gone_code'}` must fail as an unregistered code; a following `'unavailable'` literal must be reported by the AC12 scan.
- Actual: `_js_template` treats `{`, backticks and quotes inside comments/regexes as structural delimiters. An unmatched opening brace in a harmless comment makes the lexer consume the rest of the file as one `template-expression`. Both later checks silently pass. A comment containing only `{` is a new regression from `33a3ff2`; comment/regex backtick variants are sibling instances of the corrected nested-template class.
- New evidence relative to decided H3-R3-C4: the original finding involved templates and quoted strings nested in a substitution. These reproductions involve lexical regions that are comments or regexes and a later independent slot, demonstrating omission of later emission sites and literals.
- Every instance found: block comments and line comments containing `{` or a backtick; regex literals containing a backtick or `{`, including `[{]`. All seven shapes hide each of `code`, `retry_kind` and `next_action`; all hide a following registered `'unavailable'` literal too. One shared lexer/helper causes both AC12 and clause-(a) failures.

Reproduction: the same `python3 -B OUT/probes-L4/probe.py SOURCE` command. Minimal source:

```js
const label = `id_${/* { */value}`; const e = {code: 'gone_code'};
```

Literal output excerpt:

```text
comment-brace | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', 'gone_code')]
  strings=[('template-expression', None, 1)]
template-plain-control | node=0 | slots=[(1, 'code', 'gone_code')] | clause_a=["unregistered API code 'gone_code'"]
  prior_slots=[(1, 'code', 'gone_code')]
  strings=[('template-expression', None, 1), ('string', 'gone_code', 1)]
block-comment-brace code | node=0 | clause_a=[] | AC12=[]
line-comment-brace code | node=0 | clause_a=[] | AC12=[]
regex-openbrace code | node=0 | clause_a=[] | AC12=[]
regex-class-brace code | node=0 | clause_a=[] | AC12=[]
```

The matrix sources append `const duplicate='unavailable';`; `AC12=[]` therefore demonstrates the independent one-spelling guard bypass. The complete 21-row matrix and other variants are recorded in `probes-L4/probe-output.txt`.


---

# C3 — Excluded outer numeric operators expose inner concatenation leaves

Lenses: L1, L3

Tag: spec-intent; composition-order; registry-drift

Proposed severity: BLOCKER

File:line: tests/h3_registry_scan.py:660

Expected: R2-C4 closed Python leaves grammar and R3-C2: excluded outer expressions do not expose inner concatenations as leaves.

Actual: An inner top-level + under subtraction/shift/bitwise operators yields a false runtime-built finding; grouping changes the result.

PRE-EXISTING: no. git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py returned exit 128: fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'. This scanner is new since the ticket baseline; see baseline-check.md.

All instances: Subtraction; <<, >>, >>>; |, ^, &; either operand; code/retry_kind/next_action; conditional/logical leaf positions.

## Reproduction record L1

H3-R4-L1-3 — Outer bitwise and shift expressions still become concatenation leaves

- Class: spec-intent; C2 composition-order, C5 registry-drift.
- Location: `tests/h3_registry_scan.py:660–669`, `691–697` (`_client_leaves`).
- Expected: the binding R2-C4 correction requires the client walk to use the same closed slot-leaf grammar as Python `leaves`. R3-C2 applies that rule to outer expression forms: a concatenation inside an excluded outer expression is not a concatenation leaf. Python outer `LShift`, `RShift`, `BitOr`, `BitAnd` and `BitXor` expressions have no leaf. JavaScript shifts and bitwise operators likewise bind less tightly than `+` and produce a numeric outer value. Grouping the left addition must not change whether it is a leaf.
- Actual: the correction skips `<<`, `>>` and `>>>` as comparisons, then recognizes any top-level `+` without accounting for the outer shift or bitwise operator. The ungrouped spelling fails clause (a); the equivalent spelling with parentheses around the addition passes.
- New evidence relative to R3-C2: comparisons and arrows are fixed. These are sibling outer operator forms handled by the same corrected walk, including the newly explicit shift branch; they do not dispute the required comparison/arrow exclusions.

Reproduction: the same probe command above. Literal output:

```text
OPERATOR LEAVES
"'transport-' + label >> 1" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"'transport-' + label << 1" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"'transport-' + label >>> 1" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"'transport-' + label | 0" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"'transport-' + label & 0" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"'transport-' + label ^ 0" slots=[(1, 'code', None)] clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
"('transport-' + label) >> 1" slots=[] clause_a=[]
"('transport-' + label) | 0" slots=[] clause_a=[]
PYTHON OUTER OPERATOR REFERENCE
"'transport-' + label >> 1" -> []
"'transport-' + label << 1" -> []
"'transport-' + label | 0" -> []
"'transport-' + label & 0" -> []
"'transport-' + label ^ 0" -> []
```

All found instances: the three JavaScript shift operators and the three bitwise operators. They share `_client_leaves`, which serves `code`, `retry_kind` and `next_action` entries.

## Reproduction record L3

H3-R4-L3-2 — Other outer numeric operators still expose inner concatenations as client slot leaves

- Class: `composition-order`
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


---

# C4 — Member names in and instanceof are mistaken for comparison operators

Lenses: L4

Tag: registry-drift; behaviour-change

Proposed severity: BLOCKER

File:line: tests/h3_registry_scan.py:666

Expected: AC13, constraint 35 and R3-C1: top-level + with a string operand yields a runtime-built leaf; R3-C2 excludes comparison operators.

Actual: Member names value.in/value.instanceof/value?.in set compare and discard concatenations that contain no comparison operator.

PRE-EXISTING: no. git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py returned exit 128: fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6'. This scanner is new since the ticket baseline; see baseline-check.md.

All instances: Both spellings with ordinary/optional member access; all three slot keys; regression from 33a3ff2.

## Reproduction record L4

SNN-RK-L4-1 — Member names are mistaken for comparison operators

- Class: registry-drift (C5), behaviour-change (C6).
- Code: `tests/h3_registry_scan.py:666`–`:667`, with the early return at `:682`–`:683`. Repeated contract: `docs/development.md:348`.
- Expected: AC13 and constraint 35 require a string concatenation in a recognized slot to fail. H3-R3-C1 requires a top-level `+` chain with a string operand to yield `(line, None)`. The new H3-R3-C2 exclusion is for comparison operators; `value.in`, `value.instanceof` and `value?.in` are member accesses, not comparisons.
- Actual: the walk sets `compare` for any top-level identifier spelling `in` or `instanceof`, including a member name. It then discards the concatenation without a finding. This is a regression: the same input at `33a3ff2` yields `(1, 'code', None)`.
- New evidence relative to the decided H3-R3-C2: these inputs contain no comparison operator. This reports an error in the correction, not a change to its required comparison exclusion.
- Every instance found: both keyword spellings, with ordinary member access and optional member access, affect the shared walk for `code`, `retry_kind` and `next_action`. The matrix reproduces all three keys for `value.in`, `value.instanceof` and `value?.in`.

Reproduction (fixtures are written only under OUT):

```sh
python3 -B OUT/probes-L4/probe.py SOURCE
```

Literal output excerpt:

```text
control | node=0 | slots=[(1, 'code', None)] | clause_a=['API slot builds a code at run time']
  prior_slots=[(1, 'code', None)]
member-in | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', None)]
member-instanceof | node=0 | slots=[] | clause_a=[]
  prior_slots=[(1, 'code', None)]
code optional-member-in | clause_a=[]
retry_kind member-in | clause_a=[]
retry_kind member-instanceof | clause_a=[]
retry_kind optional-member-in | clause_a=[]
next_action member-in | clause_a=[]
next_action member-instanceof | clause_a=[]
next_action optional-member-in | clause_a=[]
```

Sources are `const e = {code: 'gone_' + value.in};` and `const e = {code: value.instanceof + 'gone_'};`; Node accepts both.

