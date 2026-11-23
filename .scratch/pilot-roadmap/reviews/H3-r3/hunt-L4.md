# H3-R3-L4-1 — Grouping a concatenation operand bypasses the registry agreement test

- Class: `registry-drift` (also contradicts `docs/development.md:348`). Severity: **BLOCKER** (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:612-615`.
- Expected: AC13(a), constraint 35 and the binding H3-R2-C4 correction require a string concatenation in a slot leaf to fail. Grouping parentheses preserve the expression's meaning. The new documentation at `docs/development.md:348` expressly describes grouping parentheses and concatenations with a string in a leaf. Each example below must produce `API slot builds a code at run time`.
- Actual: `_client_leaves` recognizes a concatenation operand only when its token range is exactly one string/template token (`b - a == 2`). Parenthesizing that operand makes its range longer, so a runtime-built code passes clause (a). It strips parentheses around the entire slot, but not around either concatenation operand.
- New evidence relative to decided H3-R2-C4: these are string/template operands of a concatenation that is itself the slot leaf, rather than strings inside an excluded call/subscript/condition. The correction newly changes these inputs from failing to passing. The probe loads the scanner at `2cc39e7` from `git show` into OUT and compares it with HEAD. Node executes the examples successfully as ES modules and returns a string.

Reproduction (source remains read-only; the script copies registry files into OUT):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L4/client_slots.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree
```

Literal output excerpts:

```text
control bare concatenation | node: 0 string | old slots: [(1, 'code', 'gone_')] | old clause_a: ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_'"] | slots: [(1, 'code', None)] | clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
left grouped string | node: 0 string | old slots: [(1, 'code', 'gone_')] | old clause_a: ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_'"] | slots: [] | clause_a: []
right grouped string | node: 0 string | old slots: [(1, 'code', '_gone')] | old clause_a: ["src/smi_review/static/client/api.mjs:1: unregistered API code '_gone'"] | slots: [] | clause_a: []
left grouped template | node: 0 string | old slots: [(1, 'code', None)] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] | slots: [] | clause_a: []
```

All instances found: one shared concatenation-operand check covers `code`, `retry_kind` and `next_action`. For each of those three keys, the probe confirms empty clause-(a) findings for `('gone_') + suffix`, `prefix + ('_gone')`, a grouped interpolated template operand, the concatenation inside a ternary branch, and the concatenation as a logical operand. Both operands grouped and multiple grouping layers also bypass it. These share the same lines above. The added tests at `tests/test_h3_registries.py:877` cover only the bare-string concatenation and therefore pass despite this regression.

# H3-R3-L4-2 — A nested template in a slot is silently accepted after the new leaf walk

- Class: `registry-drift` (also contradicts `docs/development.md:348`). Severity: **BLOCKER** (AC13(a) fails).
- Location: `tests/h3_registry_scan.py:603-608`, interacting with the existing template tokenization at `tests/h3_registry_scan.py:452-468`.
- Expected: the binding H3-R2-C4 correction explicitly requires a template string with a substitution in a slot leaf to yield `None`; AC13(a)/constraint 35 require rejection of runtime-built codes. `docs/development.md:348` states that a template string with a substitution builds a code at run time. A nested template inside that substitution is valid JavaScript and remains a substituted template leaf.
- Actual: for the slot value `` `gone_${`inner_${suffix}`}` ``, the lexer ends the outer token at the inner opening backtick. It yields `template-expression`, identifier/bracket tokens and a trailing string token. The new leaf walk only accepts a template when the entire leaf has exactly one token, so it now yields nothing and `clause_a` passes. Before this correction, the same source failed with the required runtime-built-code finding. This is a regression in the changed leaf consumer, even though the tokenizer limitation predates the correction.
- New evidence relative to decided H3-R2-C4: nested template substitution was not in that finding's inputs or prescribed regression cases. This preserves its required exclusion boundary; the outer expression itself is the template leaf, not a call argument or a subscript.

Reproduction: run the same `probes-L4/client_slots.py` command above. Literal output:

```text
control template substitution | node: 0 string | old slots: [(1, 'code', None)] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] | slots: [(1, 'code', None)] | clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
nested template substitution | node: 0 string | old slots: [(1, 'code', None), (1, 'code', '}')] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time', "src/smi_review/static/client/api.mjs:1: unregistered API code '}'"] | slots: [] | clause_a: []
condition nested template substitution | node: 0 string | old slots: [(1, 'code', None), (1, 'code', '}')] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time', "src/smi_review/static/client/api.mjs:1: unregistered API code '}'"] | slots: [] | clause_a: []
```

All instances found: the shared leaf check silently accepts the nested template for each of `code`, `retry_kind` and `next_action` (the script prints `all-slots` rows with `[]` for all three); it also misses the same template in a conditional branch. The added template test at `tests/test_h3_registries.py:876` has only a non-nested substitution.

## Other verification

Read the staged check record and full-suite stdout; did not rerun the suite or use a database. A read-only real-tree scan (`python3 -B .../probes-L4/real_scan.py <source>`) returned:

```text
clause_a: []
documented regions: 4 | findings: []
client_literals: []
```

Inspected the five-file correction diff, relevant caller/test/doc text, the round-1 and round-2 fixed lists, and all repeated registry/marker/runtime-build spellings in the changed scanner and its tests using `git grep`. No source files were written.
