# H3-R4-L1-1 — Python concatenation chains bypass clause (a)

- Class: spec-intent; C5 registry-drift.
- Severity: MAJOR.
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

# H3-R4-L1-2 — Comments and regex inside template substitutions break the new balanced scan

- Class: spec-intent; C1 text-unicode (tokenization), C5 registry-drift.
- Severity: MAJOR.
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

# H3-R4-L1-3 — Outer bitwise and shift expressions still become concatenation leaves

- Class: spec-intent; C2 composition-order, C5 registry-drift.
- Severity: MAJOR.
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

Probe coverage and limits: read the spec objective, ACs, consumer table, contract edge rows, constraints, neutral correction summaries and binding fixed findings. Inspected the authorized three-file correction diff and relevant scanner callers/tests. Ran only the saved Python scanner probe and `node --check` on its synthetic template fixtures; no database calls, provider calls, full-suite rerun or source writes. Passed controls are retained in the probe output. Complete literal output is `probes-L1/probe-output.txt`.
