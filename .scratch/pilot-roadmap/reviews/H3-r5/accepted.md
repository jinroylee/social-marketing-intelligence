# H3 review round 5 — accepted findings (C1, C2), and the decided method

Decision of the product owner: the hand-written JavaScript reading of `tests/h3_registry_scan.py` is replaced by the locked Acorn 8.15.0 parser (constraint 48, rows R155–R158). The findings below stay as the behaviour to reach: their failing-regression tests are committed first. The lexer layers named in the instructions (js_tokens, _js_template, regex prefixes, _ends_operand) are removed by the replacement; keep the behaviour, not the layers. The Scope lines of the two instructions are replaced by the ticket scope. Severity labels are not repeated here.

## H3-R5-C1 — Client minus classification confuses update operators and numeric/regex operand boundaries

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


### CORRECTION INSTRUCTION (C1) — one root cause, covers the whole of C1 (L1-1, L2-1, L3-1, L4-1)
- Behaviour (binding: AC13(a), constraint 35, H3-R4-C3 "A `-` is binary when the previous token ends an operand", H3-R2-C4 "grouping alone is irrelevant"). In a client slot range, a `-` is binary only when the JavaScript element before it ends an operand. These elements end an operand: a numeric literal (also with a leading dot, a trailing dot, a fraction or a signed exponent, as in `.1e-3`, `1.`, `1.5e-3` and `1E-2`), a regex literal, and a postfix `++`/`--` after an operand. The sign of an exponent is part of its literal and is not an operator. `++`/`--` is not a `+` or `-` operator of the chain. A grouped and an ungrouped spelling give the same result.
- Layers (all required for the class):
  1. `js_tokens` (lexer). Give a numeric literal as one token, and give `++` and `--` as one punct token each (maximal munch: only two adjacent characters; `x - -y` stays two tokens). Give a regex literal as one token instead of dropping it. Non-binding: the kinds `'number'`/`'regex'` with value `None`. Update the `js_tokens` docstring. The `string`, `template-expression` and `identifier` tokens, their values and their lines must not change.
  2. Regex position must include the `/` after a binary or unary operator punctuator (`+ - * % < > ~ ^`), but not after a postfix `++`/`--` (then `/` is division). Keep the one shared `JS_REGEX_PREFIXES` for `js_tokens` and `_js_template`. `_js_template` must apply the same `++`/`--` munch so that `x++ / 2` in a substitution stays division. Non-binding: this is how layer 1 can see `/x/` after `+`. Any implementation that gives the binding rows is acceptable.
  3. `_ends_operand` (`:701`). A numeric-literal token and a regex token end an operand. A `++`/`--` token ends an operand when the token before it ends an operand (postfix). Remove the `value.isdigit()` per-character test, which the number token replaces. `JS_PREFIX_WORDS` and `_member_name` stay.
- Failing regression test, to commit first: `tests/test_h3_registries.py::test_h3r5_c1_numeric_literals_and_update_operators_bound_operands`. Fixture as H3-R3-C1: `root = copy_tree(tmp_path, 'src/smi_review/api')`, `line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')`, then assert `scan.clause_a(root, [])`.
  - Expected `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]` for: `code: 'gone_' + 1e-3`, `code: 'gone_' + 1E-2`, `code: 'gone_' + .1e-3`, `code: 'gone_' + 1.5e-3`, `code: 'gone_' + x--`, `code: 'gone_' + obj.return--`, `code: 'gone_' + x-- + y`, `retry_kind: 'gone_' + x--`, `next_action: 'gone_' + 1e-3`, `code: c || ('gone_' + x--)`, `code: c ? 'gone_' + x-- : ERROR.UNAVAILABLE`; controls `code: x - -y + 'gone_'`, `code: 'gone_' + 1e+3`, `code: x-- + 'gone_'`.
  - Expected `[]` for: `code: 'gone_' + x++ - y`, `retry_kind: 'gone_' + x++ - y`, `code: 'gone_' + 1. - y`, `next_action: 'gone_' + 1. - y`, `code: 'gone_' + /x/ - y`; controls `code: 'gone_' + (x++) - y`, `code: 'gone_' + x - -y`, `code: 'gone_' + 0x1e-3` (hex has no exponent: real subtraction).
  - Node gives `typeof` string for each finding row (except the logical row, a slot leaf by R154) and number for each `[]` row (verified above).
- Scope: `js_tokens`, the shared regex-prefix rule, the `++`/`--` munch in `_js_template` and `_ends_operand` only. Do not change `_client_leaves`, `_concatenation_line`, `LOGICAL_PAIRS`, `js_unescape`, the key rule, the end-of-value rule or `leaves` (Python). The real-tree tests must still pass, and so must all `test_h3r3_*`/`test_h3r4_*` rows (C2 lexer rows included) and constraints 45–47 / R150–R154. The `string`/`identifier`/`template-expression` tokens of the six real client files must equal those at `b6742de`. Non-binding: add "a numeric literal, a regex literal or a postfix `++`/`--` ends an operand" to the subtraction sentence of `docs/development.md:348`.


## H3-R5-C2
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



### CORRECTION INSTRUCTION (C2) — one root cause in two layers, covers C2 (L3-2)
- Behaviour (binding: AC12 / constraint 38, AC13(a), H3-R4-C2 "regex position means that the previous significant character … is in the `js_tokens` regex-prefix set", `docs/development.md:334` "A template string ends at the first backtick outside its substitutions"). An identifier `return` that is a member name is an ordinary operand: a `/` after it is division. A member name is one whose previous significant character is `.` (this covers `?.`) or `#`, as `_member_name` defines for tokens. Only the keyword `return` puts a `/` in regex position.
- Layers (both required for the class):
  1. `_js_template` identifier branch (`:516–523`): set `previous = 'identifier'` for a member-name `return`. The template must then end on its own line.
  2. `js_tokens` identifier branch (`:611–619`): the same rule, so that a top-level `obj.return / 2` neither hides later same-line tokens nor shifts later line numbers.
  - Non-binding: the top-level regex branch's `i = j + 1` after an unterminated body skips a `\n` without `line += 1`. With layer 2, valid code no longer reaches it this way. Counting that newline is a safe hardening, not required here.
- Failing regression tests, to commit first:
  - `tests/test_h3_registries.py::test_h3r5_c2_member_return_before_division_does_not_hide_later_code`. Fixture as H3-R4-C2: `root = copy_tree(tmp_path, 'src/smi_review/api')`, `line = append(root, f'{scan.CLIENT}/api.mjs', prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")`, `k = line + 1`. Parametrize `prefix` over ``const obj = {return: 4}; const v = `a_${obj.return / 2}`;``, ``const obj = {return: 4}; const v = `a_${obj?.return / 2}`;``, ``const obj = {return: 4}, s = 1; const v = `a_${obj.return / 2 + s}`;``, ``const obj = {return: 4}; const v = `a_${obj.return /*c*/ / 2}`;`` and `const obj = {return: 4}; const v = obj.return / 2;`. Expected for each: `scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k, "unregistered API code 'gone_code'")]` and `scan.client_literals(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k + 1, "client literal 'csrf_required' of the API registry")]`.
  - Lexer row: `[t for t in scan.js_tokens("const v = obj.return / 2; const w = 'x';") if t[0] == 'string'] == [('string', 'x', 1)]`.
  - Control (must keep passing): the keyword case ``const f = () => { return /}`/.source; };`` keeps a regex, and `R4_C2_LEXER_SOURCES` is unchanged.
- Scope: the identifier branches of `_js_template` and `js_tokens` only (plus the optional newline count). Do not change `JS_REGEX_PREFIXES` values (C1 may add operator punctuators; if both are accepted, do C2 first, then C1, each with its own failing test). Do not change `_js_regex_end`, `js_unescape`, `_client_leaves` or `client_error_slots`. All `test_h3r4_c2_*`, `test_h3r3_c4_*` and real-tree tests must pass. The root cause is not the same as C1's: this one is about keyword versus member name; C1 is about operand-end tokens.

