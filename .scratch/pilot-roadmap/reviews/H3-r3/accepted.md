# H3 review round 3 — accepted findings (binding: the correction instruction of each)

Order: C3 (guard test only), C1, C2, C4. Decided and not to be changed: constraints 45 and 46 and rows R150–R153; constraint 47 and row R154 are new decisions. Each finding has its own failing-regression commit first, then its fix commit (C3: one test commit, no fix commit, because the code already does the required behaviour). Severity labels are not repeated here.

## H3-R3-C3 — `??` operands of a client error object are slot leaves (decided)
The code already treats the operands of `??` like those of `||` and `&&`. Required behaviour (binding: constraint 47, row R154, the AC13 sentence): unchanged. Add the test `tests/test_h3_registries.py::test_h3r3_c3_nullish_operands_are_slot_leaves` over the five entries of row R154 (use the `copy_tree`/`append` fixture of the C4 tests, `copy_tree(tmp_path, 'src/smi_review/api')` and `append(root, f'{scan.CLIENT}/api.mjs', 'const e = {error: {<entry>}};')`). It passes at the current head; commit it as `test(H3): R3-C3 guard for ?? operands`. Do not remove `??` from `LOGICAL_PAIRS`, the `_client_leaves` docstring or `docs/development.md:348`.

## H3-R3-C1 — Grouped concatenation operands bypass the client slot guard

Evidence:
```text
ctl-concat | code: 'gone_' + suffix | node=0 | slots=[('code', None)] | clause_a=['1:API slot builds a code at run time']
C1-left-group | code: ('gone_') + suffix | node=0 | slots=[] | clause_a=[]
C1-right-group | code: prefix + ('gone_') | node=0 | slots=[] | clause_a=[]
C1-both-group | code: ('gone_') + (suffix) | node=0 | slots=[] | clause_a=[]
C1-template-group | code: (`gone_${x}`) + suffix | node=0 | slots=[] | clause_a=[]
C1-retry | retry_kind: ('gone_') + suffix | node=0 | slots=[] | clause_a=[]
C1-next | 'next_action': ('gone_') + suffix | node=0 | slots=[] | clause_a=[]
C1-in-or | code: x || ('gone_') + suffix | node=0 | slots=[] | clause_a=[]
C1-in-ternary | code: x ? ('gone_') + suffix : y | node=0 | slots=[] | clause_a=[]
C1-in-nullish | code: x ?? ('gone_') + suffix | node=0 | slots=[] | clause_a=[]
ctl-group-whole | code: ('gone_' + suffix) | node=0 | slots=[('code', None)] | clause_a=['1:API slot builds a code at run time']
```
Cause: `tests/h3_registry_scan.py:610-616` (`if plus:`). An operand counts as a string only when `b - a == 2`, which means that the operand is exactly one token. The walk removes grouping parentheses only from a whole range (`:563-565`). It does not remove them from a `+` operand. The Python `leaves` gives `None` for the same shapes (see the reference output), so the client walk does not apply "the same closed grammar that `leaves` applies to Python" (binding H3-R2-C4).

### CORRECTION INSTRUCTION (C1)
- Behaviour (binding: AC13 slot rule "a string concatenation in a slot fails clause (a)", constraint 35, H3-R2-C4 "same closed grammar that `leaves` applies"): in `_client_leaves`, in the concatenation step, remove the parentheses that only group from each `+` operand (use the existing `match` table, the same way as the whole-range strip at `:563-565`) before the operand test. A leaf whose top-level `+` chain has an operand that, after this strip, is one `string` or `template-expression` token yields `(line, None)` once. This applies at every leaf position: the whole value, `?:` branches, and `||`/`&&` (and `??`, which is decided: constraint 47) operands. Nothing else changes: key recognition (C10), the end-of-value rule, `js_tokens`, `leaves` and the excluded forms of `C4_NOT_LEAVES`.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c1_grouped_concatenation_operands_build_a_code`. Parametrize over the entries `code: ('gone_') + suffix`, `code: prefix + ('gone_')`, `code: ('gone_') + (suffix)`, ``code: (`gone_${x}`) + suffix``, `code: ((('gone_'))) + suffix`, `retry_kind: ('gone_') + suffix`, `'next_action': ('gone_') + suffix`, `code: x || ('gone_') + suffix`, `code: x ? ('gone_') + suffix : ERROR.UNAVAILABLE`. Use `root = copy_tree(tmp_path, 'src/smi_review/api')` and `line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')`. Expected: `scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]`.
- Scope: `_client_leaves` only, plus the slot-expression sentence of `docs/development.md:348` if its wording changes. Do not edit `js_tokens` (C4 owns that), `leaves`, `client_error_slots` or the existing rows of `C4_NOT_LEAVES`/`C4_LEAVES`. The real-tree `clause_a` test and the C4 depth/time tests must still pass. The walk stays iterative.


## H3-R3-C2 — Operators inside excluded outer expression forms are treated as slot leaves

Evidence:
```text
C2-compare | code: 'transport-' + label === expected | node=0 | slots=[('code', None)] | clause_a=['1:API slot builds a code at run time']
C2-compare-grouped | code: ('transport-' + label) === expected | node=0 | slots=[] | clause_a=[]
C2-compare-str | code: kind === 'gone_code' | node=0 | slots=[] | clause_a=[]
C2-arrow-or | code: () => value || 'transport-label' | node=0 | slots=[('code', 'transport-label')] | clause_a=["1:unregistered API code 'transport-label'"]
C2-arrow-ternary | code: () => x ? 'transport-label' : y | node=0 | slots=[('code', 'transport-label')] | clause_a=["1:unregistered API code 'transport-label'"]
C2-arrow-plain | code: () => 'transport-label' | node=0 | slots=[] | clause_a=[]
C2-retry | retry_kind: 'transport-' + label === expected | node=0 | slots=[('retry_kind', None)] | clause_a=['1:API slot builds a code at run time']
C2-next | next_action: () => value || 'transport-label' | node=0 | slots=[('next_action', 'transport-label')] | clause_a=["1:unregistered API code 'transport-label'"]
```
Python reference: `'transport-' + label == expected -> []` and `lambda: value or 'transport-label' -> []`.
Cause: `_client_leaves` (`tests/h3_registry_scan.py:575-616`) splits on `?`/`:`, `||`/`&&`/`??` and `+` at the top level, and it does not see `=>` or comparison operators. An arrow body is therefore split as if it were the slot value. A comparison whose left side is a concatenation is reported as a concatenation. The results are not consistent with each other: `kind === 'gone_code'` passes (existing row of `C4_NOT_LEAVES`) and the grouped comparison passes, but the ungrouped comparison fails. This is a false failure under the binding H3-R2-C4 grammar: the value is a boolean or a function, not a string leaf.

### CORRECTION INSTRUCTION (C2)
- Behaviour (binding: AC13 slot-expression rule, constraint 35, H3-R2-C4 grammar of `leaves`): in `_client_leaves`, a range (after the group strip) that contains a top-level arrow `=>` (the punct tokens `=` then `>`) yields nothing. Do this check before the `?:` and logical split, because the arrow has the lowest precedence. A range with no top-level `?:` or logical operator that contains a top-level equality, relational or membership operator (`==`, `===`, `!=`, `!==`, `<`, `>`, `<=`, `>=`, identifier `in` or `instanceof`) yields nothing. This is the same as Python `Compare`/`Lambda`, which give no leaf. The `?:`, `||`/`&&` and `+` leaves of H3-R2-C4 do not change.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c2_comparisons_and_arrow_functions_are_not_slot_leaves`. Parametrize over `code: 'transport-' + label === expected`, `retry_kind: 'transport-' + label !== expected`, `next_action: 'transport-' + label < expected`, `code: () => value || 'transport-label'`, `code: () => x ? 'transport-label' : y`, `next_action: (v) => v && 'transport-label'`. Use the same `copy_tree`/`append` fixture as C1. Expected: `scan.clause_a(root, []) == []`. Add the control rows `code: x || ('gone_' + y)` → `[Finding(..., line, 'API slot builds a code at run time')]` and `code: x || 'gone_code'` → `"unregistered API code 'gone_code'"` to show that the leaves inside logical operands are still checked.
- Scope: `_client_leaves` only. Do not edit `js_tokens`, `leaves`, the key rule or the end-of-value rule. The existing C4 rows, the depth/time tests and the real-tree `clause_a` must still pass. If the C1 and C2 corrections are both accepted, make them in the same function as one change in the order C1, C2, each with its own failing test committed first. They have different root causes (C1: no group strip on `+` operands; C2: no handling of lower-precedence operators), so they are not one class.


## H3-R3-C4 — Nested substituted templates silently pass the client slot gate

Evidence:
```text
ctl-template | code: `gone_${suffix}` | node=0 | slots=[('code', None)] | clause_a=['1:API slot builds a code at run time']
C4-nested | code: `gone_${`inner_${suffix}`}` | node=0 | slots=[] | clause_a=[]
C4-nested-plain-inner | code: `gone_${`inner`}` | node=0 | slots=[] | clause_a=[]
C4-backtick-in-string | code: `gone_${'`'}` | node=0 | slots=[] | clause_a=[]
C4-ternary | code: x ? `gone_${`inner_${suffix}`}` : ERROR.UNAVAILABLE | node=0 | slots=[] | clause_a=[]
C4-retry | retry_kind: `gone_${`i${suffix}`}` | node=0 | slots=[] | clause_a=[]
C4-next | next_action: `gone_${`i${suffix}`}` | node=0 | slots=[] | clause_a=[]
```
Python reference: the nested f-string `f'gone_{f"inner_{suffix}"}'` gives `[(1, None)]`.
Cause: `js_tokens` (`tests/h3_registry_scan.py:452-470`) ends a template at the first backtick of the same kind, also when that backtick is inside an open `${…}`. So the value lexes to several tokens: a `template-expression` for `gone_${`, then identifiers and punct, then a string `}`. `_client_leaves` (`:603-608`) needs one token for a template leaf, and the `+` step finds no `+`. So nothing is yielded. Two further instances that the candidate does not list have the same cause: a plain inner template (`` `gone_${`inner`}` ``) and a backtick inside a quoted string in a substitution (`` `gone_${'`'}` ``). Both also pass silently. The real client files have no nested template: my scan for a backtick after an open `${` in `src/smi_review/static/client/*.mjs` found none, so the real-tree tokens do not change.

### CORRECTION INSTRUCTION (C4)
- Behaviour (binding: AC13 slot rule, constraint 35, H3-R2-C4 "a template string with a substitution in a leaf position yields `None`"): in `js_tokens`, when a backtick template meets `${`, scan the substitution to its matching `}` as a balanced region. Inside it, `{`/`}` nest; quoted strings (`'`, `"`) and backtick templates (with their own substitutions, recursively) are skipped as whole units, with escapes honoured; and line counting continues. The outer template ends only at a backtick that is not inside a substitution. The outer template gives one token of kind `template-expression`, value `None`, at its start line. Use an explicit stack, not recursion (the C4 depth/time tests set this standard for the slot walk). Plain strings, plain templates, `js_unescape` decoding, comments, regex literals and identifiers do not change.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c4_nested_templates_are_one_run_time_built_leaf`. Parametrize over ``code: `gone_${`inner_${suffix}`}` ``, ``code: `gone_${`inner`}` ``, ``code: `gone_${'`'}` ``, ``code: x ? `gone_${`inner_${suffix}`}` : ERROR.UNAVAILABLE``, ``retry_kind: `gone_${`i${suffix}`}` ``, ``next_action: `gone_${`i${suffix}`}` ``. Use the C1 fixture. Expected: exactly `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]` (one finding, no spurious `'}'` finding). Also add a lexer row: `list(scan.js_tokens("const v = `a${`b${c}`}`; const w = 'x';"))` contains exactly one `('template-expression', None, 1)` token and then the string token `('string', 'x', 1)`.
- Scope: the template branch of `js_tokens` only. Do not change `_client_leaves`, `client_error_slots`, `js_literals` or `js_unescape`. This is a separate root cause from C1 and C2 (the lexer layer, not the walker), so it is one class by itself. The real-tree `clause_a`, `client_literals`, the C3 decoding tests and the registry equality test must still pass.

