# SNN-RK-L1-1 — Character-based subtraction detection misreads numeric literals and update expressions

- Class tag: `spec-intent`, `behaviour-change` (C5 registry-drift).
- Severity: MAJOR.
- Location: `tests/h3_registry_scan.py:771` (also `_ends_operand`, lines 701–708, and the `+` branch at 773–774).
- Input status: synthetic valid JavaScript in a copied `src/smi_review/static/client/api.mjs`; the real client files do not currently contain these spellings. These are ordinary expressions that can occur in that checked file. No source file was modified.

**Expected.** AC13(a), constraint 35 and the binding H3-R4-C1 correction require a client concatenation with a string operand at a slot leaf to fail as a code built at run time. H3-R4-C3 requires an outer *binary subtraction* to yield no leaf, and H3-R2-C4 requires the same closed grammar as Python `leaves`, through parentheses that only group. Thus `'gone_' + 1e-3` and `'gone_' + x--` must produce the built-code finding; `'gone_' + x++ - y` and `'gone_' + 1. - y` must produce none. All three slot keys have the same rule.

**Actual.** The new subtraction step operates on character tokens. It treats the exponent sign of `1e-3` and the first character of postfix `--` as binary subtraction, discards the actual concatenation, and `clause_a` silently passes. It misses binary subtraction after postfix `++` or a trailing-dot numeric literal, giving the opposite false failure. Grouping just the numeric/update operand changes the answer. The exponent and postfix-decrement misses regress from `b6742de`; the two false positives are incompletely corrected instances of H3-R4-C3. This challenges implementation of that accepted correction, not its required behavior.

**Reproduction.** Run:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L1/operator_probe.py /Users/makinarocks/smi-h2/sources/review/6dda7b8d90b549c4bcc5800755aba047/tree
```

Literal output:

```text
'gone_' + 1e-3 | node=0 typeof=string | HEAD=[] | b6742de=[(1, 'code', None)]
'gone_' + 1.e-3 | node=0 typeof=string | HEAD=[] | b6742de=[(1, 'code', None)]
'gone_' + x-- | node=0 typeof=string | HEAD=[] | b6742de=[(1, 'code', None)]
('gone_' + x--) + y | node=0 typeof=string | HEAD=[] | b6742de=[]
'gone_' + x-- + y | node=0 typeof=string | HEAD=[] | b6742de=[(1, 'code', None)]
'gone_' + x++ - y | node=0 typeof=number | HEAD=[(1, 'code', None)] | b6742de=[(1, 'code', None)]
'gone_' + 1. - y | node=0 typeof=number | HEAD=[(1, 'code', None)] | b6742de=[(1, 'code', None)]
'gone_' + (1e-3) | node=0 typeof=string | HEAD=[(1, 'code', None)] | b6742de=[(1, 'code', None)]
'gone_' + (x--) | node=0 typeof=string | HEAD=[(1, 'code', None)] | b6742de=[(1, 'code', None)]
'gone_' + (x++) - y | node=0 typeof=number | HEAD=[] | b6742de=[(1, 'code', None)]
x-- + 'gone_' | node=0 typeof=string | HEAD=[(1, 'code', None)] | b6742de=[(1, 'code', None)]
ALL THREE SLOT KEYS:
code: 'gone_' + 1e-3 => []
code: 'gone_' + x-- => []
code: 'gone_' + x++ - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
code: 'gone_' + 1. - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
retry_kind: 'gone_' + 1e-3 => []
retry_kind: 'gone_' + x-- => []
retry_kind: 'gone_' + x++ - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
retry_kind: 'gone_' + 1. - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
next_action: 'gone_' + 1e-3 => []
next_action: 'gone_' + x-- => []
next_action: 'gone_' + x++ - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
next_action: 'gone_' + 1. - y => ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
PYTHON REFERENCE:
'gone_' + 1e-3 => [(1, None)]
'gone_' + 1. - y => []
```

**Instances and test gap.** One shared operator classifier serves `code`, `retry_kind` and `next_action`; the probe demonstrates both directions at each key. The same classifier is used by nested concatenations through `_concatenation_line`, demonstrated by `('gone_' + x--) + y`. `tests/test_h3_registries.py:1137–1145` tests postfix decrement only before a later string (`x-- + 'gone_'`), which passes even while postfix decrement after the string is misread. The correction tests contain no exponent-sign, trailing-dot or subtraction-after-update row. No separate source site implements this class.

Checks: pure scanner probes and Node execution only; no database or full-suite rerun. Staged check record and full-suite log read (4028 passed). No skipped or failed probe launch.
