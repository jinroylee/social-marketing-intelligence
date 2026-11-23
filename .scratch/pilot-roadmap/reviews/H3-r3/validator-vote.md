# H3 round 3 — Validator vote (blind third voter)

role: validator · generation: cf15383ecc9a4c7da8b8d5ef96378ee4 · dispatch_id: H3-r3-validate

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/cf15383ecc9a4c7da8b8d5ef96378ee4/tree`; `git rev-parse HEAD` = `a88e1457ca67d2cdf0fdeaf2781202f5da611c7b` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

## Own reproduction

All reproductions are my own. I did not use the hunters' probes. The probe imports the real `tests/h3_registry_scan.py` from the review tree and builds a fixture outside the tree, the same way `copy_tree` + `append` do (real `codes.py` of the five owners, real `api.mjs` plus one appended line `const e = {error: {<entry>}};`). It prints the `client_error_slots` leaves of the appended line and the `api.mjs` findings of the real `clause_a(root, [])`, with the finding line relative to the appended line. `node=0` means that `node --check` accepts the line as valid JavaScript. No database was used. Nothing was written in the tree (`git status --short` is empty after the runs).

```sh
SP=/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-cf15383ecc9a4c7da8b8d5ef96378ee4-tree/06e7b30f-d022-473a-acd4-b6e8a6e46f6f/scratchpad
python3 -B -I $SP/probe/vprobe.py "$PWD" $SP/probe $SP/probe/cases.txt     # client walker, real clause_a
python3 -B -I $SP/probe/pyleaves.py "$PWD"                                # the Python `leaves` grammar on the same shapes
python3 -B -I $SP/probe/pychain.py "$PWD"                                 # observation O1
```

The literal output is in `$SP/probe/out.txt`. The relevant lines are quoted under each candidate.

Python reference grammar (`scan.leaves`, which binding H3-R2-C4 says the client walk must apply):

```text
"('gone_') + suffix"                          -> [(1, None)]
"prefix + ('gone_')"                          -> [(1, None)]
"x or ('gone_') + suffix"                     -> [(1, None)]
"'transport-' + label == expected"            -> []
"lambda: value or 'transport-label'"          -> []
'f\'gone_{f"inner_{suffix}"}\''               -> [(1, None)]
"x if c else 'gone_code'"                     -> [(1, 'gone_code')]
```

---

## C1 — Grouped concatenation operands bypass the client slot guard

**Vote: REAL. Severity: MAJOR.**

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

Severity: AC13's slot rule says "An f-string or a string concatenation in a slot fails clause (a)", and constraint 35 says "An f-string or a concatenation in a slot fails". For this input the agreement test passes when it must fail. The input is valid JavaScript (`node --check` exit 0) but only synthetic: the real `api.mjs` slots use names (`ERROR.UNAVAILABLE`, `RETRY.*`, `NEXT.*`, lines 161–162), so AC13 on the real tree still passes. This is a wrong result on a reachable input that the contract covers, so the severity is MAJOR, not BLOCKER.

### CORRECTION INSTRUCTION (C1)
- Behaviour (binding: AC13 slot rule "a string concatenation in a slot fails clause (a)", constraint 35, H3-R2-C4 "same closed grammar that `leaves` applies"): in `_client_leaves`, in the concatenation step, remove the parentheses that only group from each `+` operand (use the existing `match` table, the same way as the whole-range strip at `:563-565`) before the operand test. A leaf whose top-level `+` chain has an operand that, after this strip, is one `string` or `template-expression` token yields `(line, None)` once. This applies at every leaf position: the whole value, `?:` branches, and `||`/`&&` (and `??`, see C3) operands. Nothing else changes: key recognition (C10), the end-of-value rule, `js_tokens`, `leaves` and the excluded forms of `C4_NOT_LEAVES`.
- Non-binding (Python `leaves` also gives nothing for these, see O1): a grouped inner concatenation used as an operand, for example `('gone_' + a) + b`.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c1_grouped_concatenation_operands_build_a_code`. Parametrize over the entries `code: ('gone_') + suffix`, `code: prefix + ('gone_')`, `code: ('gone_') + (suffix)`, ``code: (`gone_${x}`) + suffix``, `code: ((('gone_'))) + suffix`, `retry_kind: ('gone_') + suffix`, `'next_action': ('gone_') + suffix`, `code: x || ('gone_') + suffix`, `code: x ? ('gone_') + suffix : ERROR.UNAVAILABLE`. Use `root = copy_tree(tmp_path, 'src/smi_review/api')` and `line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')`. Expected: `scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]`.
- Scope: `_client_leaves` only, plus the slot-expression sentence of `docs/development.md:348` if its wording changes. Do not edit `js_tokens` (C4 owns that), `leaves`, `client_error_slots` or the existing rows of `C4_NOT_LEAVES`/`C4_LEAVES`. The real-tree `clause_a` test and the C4 depth/time tests must still pass. The walk stays iterative.

---

## C2 — Operators inside excluded outer expression forms are treated as slot leaves

**Vote: REAL. Severity: MINOR.**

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

Severity: the contract says "the checked literals are the slot expression and the string leaves of conditional expressions and of `or`/`and` expressions", and H3-R2-C4 says the client walk applies the grammar of `leaves`. The test gives a wrong result (a false failure) on a reachable input, but only on a synthetic one: no real slot holds a comparison or a function, and an error code that is a boolean or a function is rare. The failure is loud, not silent. So the severity is MINOR.

### CORRECTION INSTRUCTION (C2)
- Behaviour (binding: AC13 slot-expression rule, constraint 35, H3-R2-C4 grammar of `leaves`): in `_client_leaves`, a range (after the group strip) that contains a top-level arrow `=>` (the punct tokens `=` then `>`) yields nothing. Do this check before the `?:` and logical split, because the arrow has the lowest precedence. A range with no top-level `?:` or logical operator that contains a top-level equality, relational or membership operator (`==`, `===`, `!=`, `!==`, `<`, `>`, `<=`, `>=`, identifier `in` or `instanceof`) yields nothing. This is the same as Python `Compare`/`Lambda`, which give no leaf. The `?:`, `||`/`&&` and `+` leaves of H3-R2-C4 do not change.
- Non-binding: other binary operators at the top level of a `+` chain (`-`, `*`, `/`, `%`, bitwise operators, shifts, assignment). Python gives nothing when such an operator is the outermost one (`'a' + b - 1`), but JavaScript precedence for these is rare in a slot and the contract does not list them.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c2_comparisons_and_arrow_functions_are_not_slot_leaves`. Parametrize over `code: 'transport-' + label === expected`, `retry_kind: 'transport-' + label !== expected`, `next_action: 'transport-' + label < expected`, `code: () => value || 'transport-label'`, `code: () => x ? 'transport-label' : y`, `next_action: (v) => v && 'transport-label'`. Use the same `copy_tree`/`append` fixture as C1. Expected: `scan.clause_a(root, []) == []`. Add the control rows `code: x || ('gone_' + y)` → `[Finding(..., line, 'API slot builds a code at run time')]` and `code: x || 'gone_code'` → `"unregistered API code 'gone_code'"` to show that the leaves inside logical operands are still checked.
- Scope: `_client_leaves` only. Do not edit `js_tokens`, `leaves`, the key rule or the end-of-value rule. The existing C4 rows, the depth/time tests and the real-tree `clause_a` must still pass. If the C1 and C2 corrections are both accepted, make them in the same function as one change in the order C1, C2, each with its own failing test committed first. They have different root causes (C1: no group strip on `+` operands; C2: no handling of lower-precedence operators), so they are not one class.

---

## C3 — Nullish-coalescing operands widen the binding closed slot grammar

**Vote: NOT REAL. Severity: none.**

Evidence:
```text
ctl-or | code: x || 'gone_code' | node=0 | slots=[('code', 'gone_code')] | clause_a=["1:unregistered API code 'gone_code'"]
C3-nullish | code: x ?? 'gone_code' | node=0 | slots=[('code', 'gone_code')] | clause_a=["1:unregistered API code 'gone_code'"]
C3-nullish-retry | retry_kind: x ?? 'gone_code' | node=0 | slots=[('retry_kind', 'gone_code')] | clause_a=["1:unregistered API code 'gone_code'"]
C3-nullish-next | next_action: x ?? 'gone_code' | node=0 | slots=[('next_action', 'gone_code')] | clause_a=["1:unregistered API code 'gone_code'"]
C3-optional-chain | code: x?.y || 'gone_code' | node=0 | slots=[('code', 'gone_code')] | clause_a=["1:unregistered API code 'gone_code'"]
```
The behaviour is as the candidate describes. But the cited requirements do not make it a defect:
- AC13(a): "A test fails ... (a) a recognized emission site in an owner module uses a code that is not in its registry". `{code: x ?? 'gone_code'}` emits `gone_code` when `x` is nullish. So the finding is the result that AC13(a) requires, not a wrong result. If `??` were removed, a run-time unregistered code would pass, which is the C1 class of defect.
- The contract's slot rule names "`or`/`and` expressions" in Python terms. H3-R2-C4 maps the client walk onto "the same closed grammar that `leaves` applies to Python". Python has one `or` for both falsy and nullish defaults. JavaScript divides this between `||` and `??`, and both give the right operand as the value. The Python `BoolOp` leaf maps to both. H3-R2-C4's "is not yielded" list (calls, subscripts, array/object literals, member access, ternary condition) does not name `??`.
- No false failure is reachable on a correct slot: a `??` operand is a value that the slot emits, never an argument or a condition. `docs/development.md:348` states `??` and the code does the same thing, so there is no doc drift.

### CORRECTION INSTRUCTION (C3), only if the coordinator accepts against this vote
- Behaviour (follows the literal list of H3-R2-C4 only): remove `('?', '?')` from `LOGICAL_PAIRS` (`tests/h3_registry_scan.py:545`). The `?` neighbour test at `:575-576` stays, so that `??` is not read as a `?:`. Remove "`??`" from the `_client_leaves` docstring (`:551-552`) and from `docs/development.md:348`. Then `x ?? 'gone_code'` yields nothing.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c3_nullish_operands_are_not_slot_leaves`, entries `code: x ?? 'gone_code'`, `retry_kind: x ?? 'gone_code'`, `next_action: x ?? 'gone_code'` with the C1 fixture → `scan.clause_a(root, []) == []`. Control: `code: x || 'gone_code'` still gives `"unregistered API code 'gone_code'"`.
- Scope: `LOGICAL_PAIRS`, that docstring and that doc sentence only. Warning: this weakens AC13(a) for `??` defaults. I recommend that the coordinator records a product decision before accepting it.

---

## C4 — Nested substituted templates silently pass the client slot gate

**Vote: REAL. Severity: MAJOR.**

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

Severity: H3-R2-C4 (binding) says "A template string with a substitution in a leaf position yields `None`", and AC13 says "An f-string or a string concatenation in a slot fails clause (a)". For this valid JavaScript the gate passes silently. The input is only synthetic (the real slots use names), so this is a wrong result on a reachable, covered input: MAJOR.

### CORRECTION INSTRUCTION (C4)
- Behaviour (binding: AC13 slot rule, constraint 35, H3-R2-C4 "a template string with a substitution in a leaf position yields `None`"): in `js_tokens`, when a backtick template meets `${`, scan the substitution to its matching `}` as a balanced region. Inside it, `{`/`}` nest; quoted strings (`'`, `"`) and backtick templates (with their own substitutions, recursively) are skipped as whole units, with escapes honoured; and line counting continues. The outer template ends only at a backtick that is not inside a substitution. The outer template gives one token of kind `template-expression`, value `None`, at its start line. Use an explicit stack, not recursion (the C4 depth/time tests set this standard for the slot walk). Plain strings, plain templates, `js_unescape` decoding, comments, regex literals and identifiers do not change.
- Non-binding: whether a quoted string inside a substitution is an AC12 client literal. Today it is not tokenized (`` `a${'configuration-required'}` `` gives no literal), and this correction keeps that behaviour.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r3_c4_nested_templates_are_one_run_time_built_leaf`. Parametrize over ``code: `gone_${`inner_${suffix}`}` ``, ``code: `gone_${`inner`}` ``, ``code: `gone_${'`'}` ``, ``code: x ? `gone_${`inner_${suffix}`}` : ERROR.UNAVAILABLE``, ``retry_kind: `gone_${`i${suffix}`}` ``, ``next_action: `gone_${`i${suffix}`}` ``. Use the C1 fixture. Expected: exactly `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]` (one finding, no spurious `'}'` finding). Also add a lexer row: `list(scan.js_tokens("const v = `a${`b${c}`}`; const w = 'x';"))` contains exactly one `('template-expression', None, 1)` token and then the string token `('string', 'x', 1)`.
- Scope: the template branch of `js_tokens` only. Do not change `_client_leaves`, `client_error_slots`, `js_literals` or `js_unescape`. This is a separate root cause from C1 and C2 (the lexer layer, not the walker), so it is one class by itself. The real-tree `clause_a`, `client_literals`, the C3 decoding tests and the registry equality test must still pass.

---

## Observation O1 (not a candidate, no vote; for the coordinator)

The Python `leaves` (`tests/h3_registry_scan.py:114-130`) also misses a left-associated concatenation chain. It checks only the direct `left`/`right` children of the outermost `BinOp`:

```text
"'gone_' + a"             -> [(1, None)]
"'gone_' + a + b"         -> []
"a + b + 'gone_'"         -> [(1, None)]
"('gone_' + a) + b"       -> []
```

So `raise EvidenceError('cost_' + a + b)` in an owner module would pass clause (a), against "a string concatenation in a slot fails clause (a)". The client walk is stronger here: it splits the full `+` chain. This code was present before round 3 and is outside every round-3 candidate, so I do not vote on it. It is the Python layer of the same "concatenation in a slot" rule as C1, so the coordinator can raise it as a separate finding.

## Summary by kind

- REAL: C1 (MAJOR), C2 (MINOR), C4 (MAJOR)
- NOT REAL: C3
- PRODUCT DECISION: none

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
```
