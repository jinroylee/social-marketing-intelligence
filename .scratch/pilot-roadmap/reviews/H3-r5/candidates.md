# H3 round 5 candidates

Review head: 2bd05ba92a594cd5f9eb536752632d7032391865. Correction base: b6742de. Ticket baseline: fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6.

Merged five hunter findings into two candidates. C1 merges L1-1, L2-1, L3-1 and L4-1; C2 is L3-2. No votes appear in this file.

## C1 — Client minus classification confuses update operators and numeric/regex operand boundaries

- Lenses: L1, L2, L3, L4.
- Hunter IDs: SNN-RK-L1-1; H3-R5-L2-1; H3-R5-L3-1; H3-R5-L4-1.
- Tag: behaviour-change; hostile-input; spec-intent; correction defect/regression.
- Proposed severity: BLOCKER (AC13(a) fails for valid covered slot expressions).
- File:line: tests/h3_registry_scan.py:771; related _ends_operand at :701–708, additive handling at :773–779, _concatenation_line at :805–809, leaf exclusion at :841.
- PRE-EXISTING: no. The affected scanner is absent at fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6. See baseline-check.txt.
- Input reachability: synthetic valid ES-module expressions inserted into copies of the real checked api.mjs with real registries. They can occur in that checked file, but hunters found none of these forms in the six real client modules at HEAD. Real-tree checks remain clean.

Expected: AC13(a), constraint 35, H3-R4-C1 and H3-R3-C1 require a string concatenation at a client slot leaf (also grouped/nested, logical and conditional leaves) to yield one runtime-build finding. H3-R4-C3 excludes outer binary subtraction and follows additive left associativity. An exponent sign or postfix decrement is not binary subtraction; postfix increment, a trailing-dot number, or a regex literal can end an operand before a binary subtraction. H3-R2-C4 makes grouping alone irrelevant. The corresponding behavior is documented in docs/development.md:348.

Actual: the new scan classifies individual punctuation using the immediately preceding retained token. It mistakes the minus in scientific notation and postfix -- for binary subtraction, suppressing required findings. It misses binary subtraction after postfix ++, a trailing-dot numeric literal, or an omitted regex token, producing false findings. The scientific/postfix-decrement bypasses regress from b6742de. The opposite-direction cases are incomplete corrections of the accepted numeric-outer-expression class.

Reproduction 1 (verbatim command and output from L1):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L1/operator_probe.py /Users/makinarocks/smi-h2/sources/review/6dda7b8d90b549c4bcc5800755aba047/tree
```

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
```

Reproduction 2 (verbatim L2 command; representative literal rows, complete output in probes-L2/operator-output.txt):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L2/operator_probe.py /Users/makinarocks/smi-h2/sources/review/6dda7b8d90b549c4bcc5800755aba047/tree | sed -n '1,12p'
```

```text
code: 'gone_' + x-- | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=[]
code: 'gone_' + (x--) | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: ('gone_' + x--) + y | node_check=0 typeof=string | expected=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time'] actual=[]
code: 'gone_' + x++ - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: ('gone_' + x++) - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + 1. - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: 'gone_' + (1.) - y | node_check=0 typeof=number | expected=[] actual=[]
code: 'gone_' + /x/ - y | node_check=0 typeof=number | expected=[] actual=['src/smi_review/static/client/api.mjs:2: API slot builds a code at run time']
code: 'gone_' + (/x/) - y | node_check=0 typeof=number | expected=[] actual=[]
```

All instances: the shared _top_level classifier serves code, retry_kind and next_action. L1 checks exponent/decrement bypasses and update/trailing-dot false positives at each key; L2 checks the five mismatching expression classes at each key, including regex and grouped nested concatenation. L3 additionally reproduces 1E-2, 1.5e-2, obj.return--, x || ('gone_' + x--), and x ? 'gone_' + x-- : ERROR.UNAVAILABLE. Complete literal outputs are retained in probes-L1/operator_probe.py output quoted in hunt-L1.md, probes-L2/operator-output.txt, and probes-L3/composition.stdout. No separate source implementation of this classifier was found.

Test weakness: the correction row x-- + 'gone_' passes despite the misclassification, because a later + still exposes the string. It does not verify recognition of postfix decrement after the string operand.

New evidence relative to decided findings: signed exponent literals, postfix update operators, trailing-dot numbers, and regex operand endings were not the accepted subtraction rows; this finding reports violations of the binding correction, not a change to its numeric/logical-leaf rules.

L4 independently reproduced the same class through all three keys, direct/logical/ternary leaves and continued/grouped chains, adding .1e-3 and 1.5e-3 examples. Its command and literal output are retained verbatim in hunt-L4.md and probes-L4/probe.py output; these are duplicate evidence for C1, not a separate candidate.

## C2 — A member named return makes template division hide later checked code

- Lenses: L3.
- Hunter ID: H3-R5-L3-2.
- Tag: behaviour-change; correction defect/regression; lexer/member-name composition.
- Proposed severity: BLOCKER (AC12 and AC13(a)/(b) fail).
- File:line: tests/h3_registry_scan.py:521, consumed by regex handling at :512–516.
- PRE-EXISTING: no. The affected scanner is absent at fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6. See baseline-check.txt.
- Input reachability: synthetic valid JavaScript in copies of the checked api.mjs with real registries. Such member access/division can occur in that file, but no return member was found in the real six client files at HEAD.

Expected: AC12 and constraint 38 require a client literal equal to a registry code to fail; AC13(a) requires a later unregistered client slot to fail. H3-R4-C2 requires actual regex/comment units in a substitution to be skipped without corrupting token boundaries. docs/development.md:334 says a template ends at the first backtick outside its substitutions. In obj.return or obj?.return the property name is an ordinary operand and the following / 2 is division. The template must end on line 1 so the line-2 slot and line-3 literal remain visible.

Actual: every identifier spelling return, including a property name, sets previous = 'return'. The following division slash is treated as a regex opener; _js_regex_end consumes the closing substitution brace and template backtick through the line end. The rest of the file is swallowed into the template token, silently hiding both checks. At b6742de both findings are present.

Reproduction (verbatim command from L3):

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/6dda7b8d90b549c4bcc5800755aba047/dispatches/H3-r5-review/probes-L3/composition.py
```

Concrete fixture:

```js
const obj={return:4}, s=1; const v = `a_${obj.return / 2}`;
const e = {code: 'gone_code'};
const d = 'csrf_required';
```

Literal output:

```text
template obj.return / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj?.return / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj.return /*c*/ / 2 node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
template obj.return / 2 + s node-check=0
base slots=[(2, 'code', 'gone_code')] clause_a=["src/smi_review/static/client/api.mjs:2: unregistered API code 'gone_code'"] literals=["src/smi_review/static/client/api.mjs:3: client literal 'csrf_required' of the API registry"]
head slots=[] clause_a=[] literals=[]
```

All instances found: dot access, optional member access, comment between member and division, and division followed by addition. The sibling heuristic in top-level js_tokens (:597, :622–626) can also hide later tokens on the same line after const v = obj.return / 2; that behavior predates round 5 but is absent at the ticket baseline because the scanner itself is new in H3. Both clause_a and client_literals consume affected tokens; unused_exceptions consumes js_literals. Full probe output is probes-L3/composition.stdout.

New evidence relative to decided findings: actual division after the member name return, rather than an actual regex or the in/instanceof member names in earlier correction rows. This claim concerns a violation in classifying the property token; voters must assess it against the binding R4-C2 regex-position rule.

