# H3-R3-L3-1 — Grouping a concatenation operand bypasses the client slot check

- **Class:** composition-order / behaviour-change
- **Severity:** BLOCKER (AC13(a) acceptance failure)
- **Location:** `tests/h3_registry_scan.py:612` (also the bracket skip at lines 574–576)
- **Expected:** AC13(a) says a string concatenation in a recognized slot fails. The binding H3-R2-C4 correction requires the closed leaf grammar through grouping parentheses. The changed `docs/development.md:348` likewise says a concatenation with a string in a leaf builds a code at run time. Parentheses that only group a string operand must preserve that outcome.
- **Actual:** `_client_leaves` skips bracketed operand contents while finding operators and then recognizes a string operand only when the operand range contains exactly one token (`b - a == 2`). Consequently, adding grouping parentheses around either string operand makes the whole concatenation disappear. `clause_a` then passes the run-time-built code. This is a regression: the scanner at `2cc39e7` found these strings/templates; the correction drops them. The new C4 regression cases cover grouping of the entire value but not grouping of an operand.
- **All instances found:** one implementation site serves all three API slots (`code`, `retry_kind`, `next_action`). It loses grouped literal operands on either side of `+`, grouped substitution-template operands, and the same concatenations inside either a conditional branch or a `||`, `&&`, or `??` operand. Real-tree `clause_a`, `client_literals`, and `documented` still return no findings; none of today's real slots needs this spelling.
- **New evidence relative to decided H3-R2-C4:** C4's call/subscript boundary examples still pass. This evidence shows an unintended regression introduced by that correction, using required in-boundary concatenations with grouping parentheses. It does not ask to expand the approved slot grammar.

Reproduction (stdlib-only, no database/provider calls; creates its fixtures only in `OUT/probes-L3/`):

```sh
python3 -B -I /Users/makinarocks/smi-h2/outputs/review/e02e3e4d197c46e1b2c09df84946bbd2/dispatches/H3-r3-review/probes-L3/grouping.py /Users/makinarocks/smi-h2/sources/review/e02e3e4d197c46e1b2c09df84946bbd2/tree
```

Literal output:

```text
'gone_' + x | before=[(1, 'code', 'gone_')] | after=[(1, 'code', None)] | clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
('gone_') + x | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
x + 'gone_' | before=[(1, 'code', 'gone_')] | after=[(1, 'code', None)] | clause_a=['src/smi_review/static/client/api.mjs:1: API slot builds a code at run time']
x + ('gone_') | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
x + ((`gone_${y}`)) | before=[(1, 'code', None)] | after=[] | clause_a=[]
flag ? (('gone_') + x) : ERROR.UNAVAILABLE | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
x || (('gone_') + y) | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
x && (('gone_') + y) | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
x ?? (('gone_') + y) | before=[(1, 'code', 'gone_')] | after=[] | clause_a=[]
classify('transport-label') | before=[(1, 'code', 'transport-label')] | after=[] | clause_a=[]
table['transport-label'] | before=[(1, 'code', 'transport-label')] | after=[] | clause_a=[]
x ? 'gone_code' : ERROR.UNAVAILABLE | before=[(1, 'code', 'gone_code')] | after=[(1, 'code', 'gone_code')] | clause_a=["src/smi_review/static/client/api.mjs:1: unregistered API code 'gone_code'"]
real clause_a: []
real client_literals: []
real documented: []
code: ('gone_') + x | clause_a=[]
code: x + ('gone_') | clause_a=[]
code: x + ((`gone_${y}`)) | clause_a=[]
retry_kind: ('gone_') + x | clause_a=[]
retry_kind: x + ('gone_') | clause_a=[]
retry_kind: x + ((`gone_${y}`)) | clause_a=[]
next_action: ('gone_') + x | clause_a=[]
next_action: x + ('gone_') | clause_a=[]
next_action: x + ((`gone_${y}`)) | clause_a=[]
```

A real Node launch confirms the grouped and ungrouped expressions have the same result:

```sh
node -e 'for (const expression of ["\"gone_\" + x", "(\"gone_\") + x", "x + \"gone_\"", "x + (\"gone_\")"]) { const x = "suffix"; console.log(expression + " => " + eval(expression)); }'
```

```text
"gone_" + x => gone_suffix
("gone_") + x => gone_suffix
x + "gone_" => suffixgone_
x + ("gone_") => suffixgone_
```
