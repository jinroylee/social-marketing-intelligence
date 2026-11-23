# H3 round 3 candidates

Review head: a88e1457ca67d2cdf0fdeaf2781202f5da611c7b. Correction base: 2cc39e7. Ticket baseline: fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6.

All four lens reports merged. Duplicates: grouped concatenation from L1/L2/L3/L4 becomes C1; outer-expression false positives from L1/L2 become C2. C3 and C4 have distinct boundaries. No decided rule is challenged; only newly reproduced violations or unapproved grammar extension are candidates. No votes are included.

# C1 — Grouped concatenation operands bypass the client slot guard

Lens(es): L1, L2, L3, L4.
Tag: hostile-input; behaviour-change; spec-intent; test-gap.
Proposed severity: BLOCKER (AC13(a) agreement gate accepts forbidden run-time construction).
File:line: tests/h3_registry_scan.py:612; grouping skip at :574–576; documented behavior docs/development.md:348.
Expected: AC13(a), constraint 35 and binding H3-R2-C4 require a string concatenation at a recognized slot leaf to fail, recursively through grouping parentheses.
Actual: a concatenation operand is counted as a string only when it has one token. Parenthesizing its string or substituted-template operand makes the slot disappear; clause_a passes.
All instances: left/right/both grouped string operands and grouped substitution-template operands, for all three keys code/retry_kind/next_action; also in ?: branches and || / && operands. L3 additionally observed ?? nesting, recorded as evidence only; the approved ?? boundary is separately considered in C3.
New evidence: the C4 correction creates a missed concatenation by grouping one operand; this does not reopen the decided call/subscript exclusion.
PRE-EXISTING: no. `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exits 128: the path did not exist at baseline. See baseline-checks.md.

Reproduction (the probe copies only the real registry files to an isolated output fixture and invokes the real `clause_a`; `syntax=0` is a real `node --check`):

```sh
python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L2/probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L2
```

Literal relevant output (`left-group` = `('gone_') + suffix`, `right-group` = `prefix + ('gone_')`, `both-group` = `('gone_') + (suffix)`, `template-group` = ``(`gone_${x}`) + suffix``):

```text
plain-concat | syntax=0 | slots=[(1, 'code', None)] | findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
left-group | syntax=0 | slots=[] | findings=[]
right-group | syntax=0 | slots=[] | findings=[]
both-group | syntax=0 | slots=[] | findings=[]
template-group | syntax=0 | slots=[] | findings=[]
code "('gone_') + suffix" []
retry_kind "('gone_') + suffix" []
next_action "('gone_') + suffix" []
```


# C2 — Operators inside excluded outer expression forms are treated as slot leaves

Lens(es): L1, L2.
Tag: hostile-input; spec-intent; test-gap.
Proposed severity: MAJOR.
File:line: tests/h3_registry_scan.py:586 and :610.
Expected: binding H3-R2-C4 requires the same closed grammar as Python leaves: whole string/template/concatenation leaf, ?: branches, and || / && operands through grouping. An outer comparison or arrow function is outside this grammar, so strings inside it give no clause-(a) finding.
Actual: token-level operator splitting descends into comparisons containing concatenations and arrow-function bodies containing logical expressions, producing false failures. Grouping a concatenation before comparing it changes the check result.
All instances: `'transport-' + label === expected` and `() => value || 'transport-label'`, across code/retry_kind/next_action; L1 also reproduced `'label_' + suffix === label` versus grouped comparison control.
New evidence: the C4 outside-boundary defect persists for comparison and function-expression bodies, beyond the earlier call/subscript/condition reproductions.
PRE-EXISTING: no. `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exits 128: the path did not exist at baseline. See baseline-checks.md.

Reproduction: the same command above. Literal relevant output:

```text
compare-left | syntax=0 | slots=[(1, 'code', None)] | findings=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
arrow | syntax=0 | slots=[(1, 'code', 'transport-label')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
call | syntax=0 | slots=[] | findings=[]
logical | syntax=0 | slots=[(1, 'code', 'gone_code')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
ternary | syntax=0 | slots=[(1, 'code', 'gone_code')] | findings=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
retry_kind "'transport-' + label === expected" ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
retry_kind "() => value || 'transport-label'" ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
next_action "'transport-' + label === expected" ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
next_action "() => value || 'transport-label'" ["src/smi_review/static/client/api.mjs:1: unregistered API code 'transport-label'"]
```


# C3 — Nullish-coalescing operands widen the binding closed slot grammar

Lens(es): L1.
Tag: spec-intent; behaviour-change; doc-drift.
Proposed severity: MAJOR.
File:line: tests/h3_registry_scan.py:545, :552 and :586–601; docs/development.md:348.
Expected: the binding H3-R2-C4 correction explicitly lists the closed grammar as whole value, ?: branches, and || / && operands through grouping. Under that closed grammar `x ?? 'gone_code'` has no string leaf and clause_a returns [].
Actual: LOGICAL_PAIRS additionally contains ('?', '?'), causing a failure for the interior string of a nullish-coalescing expression. The helper docstring and changed docs repeat the extension.
All instances: shared grammar used by code/retry_kind/next_action; helper docstring and docs/development.md state it.
New evidence: this is a newly added grammar branch, not a challenge to the required C4 exclusions. The summary mentions ?? but no binding amendment adds it.
PRE-EXISTING: no. `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exits 128: the path did not exist at baseline. See baseline-checks.md. The companion docs paragraph's ?? text is also absent at baseline.

Reproduction command (verbatim from L1):

```sh
python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L1/slot_probe.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L1
```

Reproduction: run the same `slot_probe.py` command above. Literal relevant output:

```text
control-logical | x || 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
  slots=[(1, 'code', 'gone_code')]
null-coalescing | x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
  slots=[(1, 'code', 'gone_code')]
all-key-instances | code: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
all-key-instances | retry_kind: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
all-key-instances | next_action: x ?? 'gone_code' | ["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
```


# C4 — Nested substituted templates silently pass the client slot gate

Lens(es): L4.
Tag: registry-drift; behaviour-change; test-gap.
Proposed severity: BLOCKER (AC13(a) acceptance failure).
File:line: tests/h3_registry_scan.py:603–608, interacting with existing tokenization at :452–468; docs/development.md:348.
Expected: binding H3-R2-C4 requires a template with substitution at a slot leaf to yield None, and AC13(a)/constraint 35 reject run-time-built codes. A nested template within a substitution remains a substituted-template leaf.
Actual: for the value `gone_${`inner_${suffix}`}` (JavaScript backtick-delimited template), the lexer closes the outer token at the inner opening backtick. The new leaf walker requires a single token for a template and yields nothing for the resulting token sequence, so clause_a passes. Before the correction the same valid JavaScript fails with the required runtime-built finding, plus an extra spurious literal finding.
All instances: shared code/retry_kind/next_action walker; direct slot and conditional branch containing the nested template. The added tests cover only a non-nested substitution.
New evidence: an incomplete template token combines with the changed consumer to create a newly silent pass; the outer expression itself is the required template leaf, preserving the decided excluded-expression boundary.
PRE-EXISTING: no. `git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:tests/h3_registry_scan.py` exits 128 because the path did not exist at baseline. See baseline-checks.md.

Reproduction command (verbatim from L4):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L4/client_slots.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree
```

Reproduction: run the same `probes-L4/client_slots.py` command above. Literal output:

```text
control template substitution | node: 0 string | old slots: [(1, 'code', None)] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time'] | slots: [(1, 'code', None)] | clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
nested template substitution | node: 0 string | old slots: [(1, 'code', None), (1, 'code', '}')] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time', "src/smi_review/static/client/api.mjs:1: unregistered API code '}'"] | slots: [] | clause_a: []
condition nested template substitution | node: 0 string | old slots: [(1, 'code', None), (1, 'code', '}')] | old clause_a: ['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time', "src/smi_review/static/client/api.mjs:1: unregistered API code '}'"] | slots: [] | clause_a: []
```
