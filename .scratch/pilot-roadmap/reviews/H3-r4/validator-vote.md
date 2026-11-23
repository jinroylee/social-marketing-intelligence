# H3 round 4 — validator vote (blind third voter)

Review head `55f672fdd5e47b7e73d0a7a8284fbe81df2fb82c` (validator worktree). Correction base `33a3ff2`. Ticket base `fb3552c`.
Own probes are in the scratchpad and were run with `python3 -B -I` against the read-only tree. Fixtures were written only under the scratchpad. No database was used and the full suite was not rerun.
- `/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-abaf046171f8494a8ececb20a67563d1-tree/2cc5555c-8eea-466c-8781-c193d1e20500/scratchpad/vprobe.py` (output `vprobe-out.txt` in the same directory)
- `.../scratchpad/vreg.py` compares the head helper with `git show 33a3ff2:tests/h3_registry_scan.py`.
- `.../scratchpad/vsim.py` runs the real-tree `clause_a` with a simulated C1 fix.

All four candidates have a different root cause, so each one is its own class. C1 adds a JavaScript instance that the candidate does not list (a grouped nested chain). The C1 and C3 instructions both change the `+` step of `_client_leaves`, so I give an order for them below.

Severity standard used for each candidate: every contract row (R73–R77, R136–R148, R154) and the real tree still pass at the head. Each failure is on a synthetic input that a future edit can make in a tracked owner or client file. The input is covered by an AC sentence, but no row covers it. So I use "wrong result on a reachable input the spec or contract covers" (MAJOR) when the gate passes a built or unregistered code. I use MINOR when the input is rare or when the gate fails a value that it must not fail.

---

## C1 — Python concatenation chains bypass clause (a)

**Vote: REAL — MAJOR** (own_repro=true)

Severity: AC13 / constraint 35 say "An f-string or a string concatenation in a slot fails clause (a)". `raise EvidenceError('gone_' + s + t)` is a string concatenation in a cost slot, and clause (a) passes it. This is reachable by an ordinary edit: the baseline site `src/smi_monitoring/recent/store.py:124` was a concatenation of this kind. It is synthetic in the current tree, because the real-tree `clause_a` is `[]` before and after a fix.

Evidence (my probe):
```text
"'gone_' + s"                    leaves=[(1, None)]
"'gone_' + s + t"                leaves=[]
"p + 'gone_' + s"                leaves=[]
"p + s + 'gone_'"                leaves=[(1, None)]
"f'gone_{s}' + t + u"            leaves=[]
"'gone_%s' % s % t"              leaves=[]
"c and ('gone_' + s + t)"        leaves=[]
clause_a, synthetic src/smi_costs + src/smi_review/api files:
"'gone_' + s"      ['src/smi_costs/zz_probe.py:2: cost slot builds a code at run time', 'src/smi_review/api/zz_probe.py:2: API slot builds a code at run time']
"'gone_' + s + t"  []
client control: const e = {code: 'gone_' + s + t};  node --check=0  slots=[(1, 'code', None)]
validator-found JS sibling (head and 33a3ff2 both []; node typeof = string):
js-grouped-left    {code: ('gone_' + s) + t}                          head=[]
js-grouped-right   {code: t + ('gone_' + s)}                          head=[]
js-grouped-ternary {code: c ? (('gone_' + s) + t) : ERROR.UNAVAILABLE} head=[]
```
Cause: `leaves` (`tests/h3_registry_scan.py:126-129`) tests only the two immediate children of the outer `BinOp`. Python parses `a + b + c` as `(a + b) + c`. The JavaScript `+` step in `_client_leaves` (`:691-697`) has the same defect one level down: it ungroups an operand, but it accepts the operand only when it is exactly one `string`/`template-expression` token. A grouped operand that is itself a concatenation with a string is not seen. Root cause of the class: concatenation detection looks only at the immediate operands and not through nested concatenations.

### CORRECTION INSTRUCTION (C1)
- Behaviour. The binding sources are the AC13 slot paragraph ("An f-string or a string concatenation in a slot fails clause (a)"), constraint 35, H3-R2-C4 ("same closed grammar that `leaves` applies") and H3-R3-C1 (concatenation at every leaf position, also through grouping parentheses).
  - Python layer, `leaves`: a `BinOp` whose op is `Add` or `Mod` is a concatenation leaf. It yields `(node.lineno, None)` once when any operand of its flattened chain is a `str` `Constant` or a `JoinedStr`. The flattened chain is the chain of nested `BinOp` nodes whose op is `Add` or `Mod`, through the left and the right child. A `BinOp` with another op (`Sub`, `Mult`, …) inside the chain is one operand and is not flattened. The `IfExp`/`BoolOp`/`JoinedStr`/`Constant` branches are unchanged, so the rule applies at every conditional and logical leaf position.
  - Client layer, `_client_leaves` `+` step: an operand counts as a string operand when, after `_ungroup`, it is one `string`/`template-expression` token (as now), or when it is itself a top-level `+` chain that has a string operand by this same rule, recursively. The walk stays iterative: use an explicit stack, and do not use Python recursion. The C4 depth/time tests set this standard.
  - Non-binding: write the flatten with an explicit stack (my simulated version is in `vsim.py`). With that simulation the real-tree `scan.clause_a()` is still `[]`.
- Failing regression tests, to commit first:
  - `tests/test_h3_registries.py::test_h3r4_c1_concatenation_chains_build_a_code`. Fixture: `root = copy_tree(tmp_path, 'src/smi_costs')`, then `line = append(root, 'src/smi_costs/store.py', f'reason = {expr}')`. Parametrize `expr` over `'gone_' + s + t`, `p + 'gone_' + s`, `('gone_' + s) + t`, `f'gone_{s}' + t + u`, `'gone_%s' % s % t`, `c and ('gone_' + s + t)` and `('gone_' + s + t) if c else COST_SCOPE_PAUSED`. Expected for each: `scan.clause_a(root, []) == [scan.Finding('src/smi_costs/store.py', line, 'cost slot builds a code at run time')]`.
  - Add two control rows. `p + s + 'gone_'` keeps the same finding. `'gone_' + x - y` gives the finding list `[]`, because the outer op is `Sub`, as in C3.
  - Client part, in the same test file: `test_h3r4_c1_grouped_nested_client_concatenation_builds_a_code`. Use the H3-R3-C1 fixture (`copy_tree(tmp_path, 'src/smi_review/api')`, `append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')`). Entries: `code: ('gone_' + s) + t`, `code: t + ('gone_' + s)`, `retry_kind: (('gone_' + s)) + t`, `next_action: c ? (('gone_' + s) + t) : ERROR.UNAVAILABLE`. Expected for each: `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]`.
- Scope: `leaves` and the `+` step of `_client_leaves` only. You can reword the slot-expression sentence of `docs/development.md` (line ~348): "a concatenation … when one of its operands, also in a nested or grouped concatenation, is a string or a template string". Do not change `api_slots`, `wait_slots`, `code_slots`, `text_fields`, `js_tokens`, the key rule or the end-of-value rule. The real-tree `clause_a` test, the R146/R148 rows, `C4_LEAVES`/`C4_NOT_LEAVES` and all `test_h3r3_*` tests must still pass. If you also accept C3, make the C1 change first: C3 changes which tokens form the `+` chain, and C1 changes how an operand is judged.

---

## C2 — Template substitution comments and regex corrupt token boundaries

**Vote: REAL — MAJOR** (own_repro=true)

Severity: AC12 / constraint 38 ("a quoted string … that equals an API error code … is a literal") and AC13(a) ("A test fails, naming the file and line … a recognized emission site … uses a code that is not in its registry") both fail. One harmless comment or regex in a `${…}` hides every later slot and literal of the client file. For the `{` variants this is a regression from `33a3ff2`, so it contradicts the H3-R3-C4 limit "comments, regex literals … do not change". The input is synthetic: no tracked client file has a comment or regex in a substitution (`git grep` found none).

Evidence (each fixture is the prefix + `\nconst e = {code: 'gone_code'};\nconst d = 'csrf_required';`; `node --check` = 0 for all):
```text
plain           slots=[(2, 'code', 'gone_code')] clause_a=["…api.mjs:2: unregistered API code 'gone_code'"] lit=["…api.mjs:3: client literal 'csrf_required' of the API registry"]
block-brace     `a_${/* { */ s}`      slots=[] clause_a=[] lit=[]
block-close     `a_${/* }` */ s}`     slots=[] clause_a=[] lit=[]
line-brace      `a_${// {\ns}`        slots=[] clause_a=[] lit=[]
regex-brace     `a_${/{/.source}`     slots=[] clause_a=[] lit=[]
regex-class     `a_${/[{]/.source}`   slots=[] clause_a=[] lit=[]
regex-backtick  `a_${/`/.source}`     slots=[] clause_a=[] lit=[]
slot itself: {code: `gone_${/* }` */ s}`} slots=[];  {code: `gone_${/}`/.test(s)}`} slots=[]
head vs 33a3ff2: block-brace head=[] base=[(2,'code','gone_code')]; line-brace head=[] base=[(3,…)]; regex-brace head=[] base=[(2,…)]; block-close head=[] base=[]
```
Cause: `_js_template` (`tests/h3_registry_scan.py:457-468`, substitution branch) reads `{`, `}`, quotes and backticks inside a comment or regex body as structure. A phantom `{` stays on the stack, the real closing backtick opens a "nested" template, and the rest of the file becomes one `template-expression`. The `js_tokens` docstring (`:479`) says that comments and regex literals are ignored.

### CORRECTION INSTRUCTION (C2)
- Behaviour. The binding sources are `docs/development.md:334` ("A template string ends at the first backtick outside its substitutions"), H3-R3-C4 (comments, regex literals, plain strings and `js_unescape` do not change), AC12 / constraint 38 and AC13(a).
  - In the substitution branch of `_js_template`, skip comments and regex literals as whole units, with the same rules that `js_tokens` uses outside templates. `//` skips to the line end and does not consume the `\n`, so the line counting still happens. `/*` skips to `*/` and counts its newlines. An unclosed `/*` runs to the end.
  - A `/` in regex position starts a regex literal. Regex position means that the previous significant character of the substitution is in the `js_tokens` regex-prefix set, or that the `/` is the first significant character after `${`. Skip the regex body as `js_tokens` does: honour `\` escapes and `[…]` classes, stop at the line end, and skip the flags after the closing `/`.
  - Braces, quotes and backticks inside these units have no effect. Everything else in the substitution scan is unchanged, and the stack stays explicit.
  - Non-binding: move the regex-prefix tuple of `js_tokens` (`:524`) into one module constant that both functions use, so that the two lexers cannot drift apart.
- Failing regression tests, to commit first:
  - `tests/test_h3_registries.py::test_h3r4_c2_comments_and_regex_in_substitutions_do_not_hide_later_code`. Fixture: `root = copy_tree(tmp_path, 'src/smi_review/api')`, then `line = append(root, f'{scan.CLIENT}/api.mjs', prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")`.
  - Parametrize `prefix` over ``const v = `a_${/* { */ s}`;``, ``const v = `a_${/* }` */ s}`;``, ``const v = `a_${// {`` + `\n` + ``s}`;``, ``const v = `a_${/{/.source}`;``, ``const v = `a_${/[{]/.source}`;`` and ``const v = `a_${/`/.source}`;``.
  - Expected for each: `scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k, "unregistered API code 'gone_code'")]` and `scan.client_literals(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k + 1, "client literal 'csrf_required' of the API registry")]`. Here `k` is the line of `const e` (`line + 1`, or `line + 2` for the line-comment row).
  - Lexer row: ``list(scan.js_tokens("const v = `a${/* } */ b}`; const w = 'x';"))`` has exactly one `('template-expression', None, 1)` token, followed later by `('string', 'x', 1)`.
- Scope: the substitution branch of `_js_template` only, plus the optional shared constant. Do not change the top-level comment, regex or string branches of `js_tokens`, `js_unescape`, `_client_leaves` or `client_error_slots`. The real-tree token equality with `33a3ff2`, `client_literals`, the C3 decoding tests and all `test_h3r3_c4_*` tests (depth, time, line continuation) must still pass.

---

## C3 — Excluded outer numeric operators expose inner concatenation leaves

**Vote: REAL — MINOR** (own_repro=true)

Severity: H3-R2-C4 binds the client walk to "the same closed grammar that `leaves` applies to Python". Python `leaves` gives no leaf for an outer `Sub`/`LShift`/`RShift`/`BitOr`/`BitAnd`/`BitXor`. The client walk instead fails `'gone_' + x >> 1`, which Node evaluates to a number. The direction is a false failure (a stricter result) on a rare synthetic input: a numeric shift or bitwise value in an error-code slot. No row covers it, and the real tree is unaffected. So the severity is MINOR.

Evidence (`node --check`=0 for every value; typeof from Node):
```text
'gone_' + x - y      typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x >> 1     typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x << 1     typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x >>> 1    typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x | 1      typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x & 1      typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
'gone_' + x ^ 1      typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
('gone_' + x) >> 1   typeof=number js_slots=[]                  py_leaves=[]
x << y + 'gone_'     typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
x || ('gone_' + y | 1) typeof=number js_slots=[(1, 'code', None)] py_leaves=[]
controls: 'gone_' + x * y typeof=string js_slots=[(1,'code',None)] py=[(1,None)]; 'gone_' + (x >> 1) typeof=string js_slots=[(1,'code',None)] py=[(1,None)]
```
Cause: `_client_leaves` (`tests/h3_registry_scan.py:660-669`) skips runs of `<`/`>` (shifts) without recording them. It ignores a single `|`, `&` or `^` and a binary `-`, and then splits on any top-level `+`. The grouped spelling passes and the ungrouped one fails, so grouping changes the result. Parentheses that only group must not do that (H3-R2-C4).

### CORRECTION INSTRUCTION (C3)
- Behaviour. The binding sources are H3-R2-C4 (same closed grammar as `leaves`) and H3-R3-C2 (a top-level operator of an excluded outer expression hides its inner `+` in a range without `?:` or logical operators). In `_client_leaves`, when a range (after `_ungroup`) has no top-level `?:`, `||`, `&&` or `??`:
  - If the range has a top-level shift (`<<`, `>>`, `>>>`, the runs that the walk already skips) or a single bitwise `|`, `&` or `^` that is not part of a `LOGICAL_PAIRS` pair, the range yields nothing, as a comparison does. These operators bind looser than `+`, so the outer value is numeric.
  - A top-level binary `-` follows left associativity, as Python does. If the last top-level binary additive operator is `-`, the range yields nothing. Otherwise only the `+` operands after the last binary `-` are tested; the part before it is one non-string operand. A `-` is binary when the previous token ends an operand.
  - Non-binding: the previous token ends an operand when it is an identifier, a `string`, a `template-expression`, `)`, `]` or a digit punct token. A unary `-` (`'gone_' + -x`) does not change the result.
  - The `?:`, `||`/`&&`/`??` split (constraint 47, R154), the comparison and arrow rules of H3-R3-C2 and the `'gone_' + (x >> 1)` control (`R3_C2_PRECEDENCE_ROWS`) do not change.
- Failing regression test, to commit first: `tests/test_h3_registries.py::test_h3r4_c3_numeric_outer_operators_are_not_slot_leaves`. Use the H3-R3-C1 client fixture. Parametrize over:
  - `code: 'gone_' + x - y`, `code: 'gone_' + x << 1`, `code: 'gone_' + x >> 1`, `code: 'gone_' + x >>> 1`, `code: 'gone_' + x | 1`, `code: 'gone_' + x & 1`, `code: 'gone_' + x ^ 1`, `code: x << y + 'gone_'`, `retry_kind: 'gone_' + x >> 1`, `next_action: x || ('gone_' + y | 1)` and `code: x ? 'gone_' + y >> 1 : ERROR.UNAVAILABLE`. Expected for each: `scan.clause_a(root, []) == []`.
  - Controls, each with the expected `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]`: `code: x - y + 'gone_'`, `code: 'gone_' + x * y` and `code: 'gone_' + -x`.
- Scope: the top-level scan and the `+` step of `_client_leaves` only. Do not change `leaves`: Python already gives `[]` for these shapes. Do not change `js_tokens`, `LOGICAL_PAIRS`, the key rule or the end-of-value rule. Add one sentence to the slot-expression paragraph of `docs/development.md`, next to the comparison sentence: "a shift, a bitwise operator or a subtraction has no leaf". The walk stays iterative. If C1 is also accepted, do C1 first, then C3, each with its own failing test committed first. They are separate root causes: C1 is the operand depth, and C3 is the precedence of the outer operator.

---

## C4 — Member names `in` and `instanceof` are mistaken for comparison operators

**Vote: REAL — MINOR** (own_repro=true)

Severity: AC13 / constraint 35 say "a string concatenation in a slot fails clause (a)". H3-R3-C1 requires that a top-level `+` chain with a string operand yields `(line, None)`. `'gone_' + value.in` is such a chain, and it has no comparison operator, but it passes. This is a regression from `33a3ff2`. The input is reachable but rare: it needs a property named `in` or `instanceof`. It is synthetic in this tree.

Evidence (`const value = {}; const e = {<key>: <value>};`, `node --check`=0 for all):
```text
code/retry_kind/next_action  'gone_' + value.in          slots=[]   (33a3ff2: [(1, 'code', None)])
code/retry_kind/next_action  value.instanceof + 'gone_'  slots=[]   (33a3ff2: [(1, 'code', None)])
code/retry_kind/next_action  'gone_' + value?.in         slots=[]   (33a3ff2: [(1, 'code', None)])
control code/retry_kind/next_action 'gone_' + value  slots=[(1, '<key>', None)]
```
Cause: `_client_leaves` (`tests/h3_registry_scan.py:666-667`) sets `compare` for every top-level identifier token that spells `in` or `instanceof`, also when the token is a member name after `.` (`?.` lexes as `?`, `.`). The early `continue` at `:682-683` then drops the concatenation.

### CORRECTION INSTRUCTION (C4)
- Behaviour. The binding sources are H3-R3-C2 (only the membership operators `in` and `instanceof` make a comparison), H3-R3-C1 and AC13 / constraint 35. In `_client_leaves`, an identifier `in` or `instanceof` sets `compare` only when it is an operator. It is not an operator when the previous token is the punct `.`; this also covers `?.`. A member name `in` or `instanceof` is an ordinary operand. Non-binding: also treat the previous token `#` as a member name (`this.#in`). Nothing else changes: `'transport-label' in table` and `label instanceof Error` still yield nothing (`R3_C2_PRECEDENCE_ROWS`).
- Failing regression test, to commit first: `tests/test_h3_registries.py::test_h3r4_c4_member_names_in_and_instanceof_are_not_comparisons`. Use the H3-R3-C1 client fixture. Parametrize over `code: 'gone_' + value.in`, `code: value.instanceof + 'gone_'`, `code: 'gone_' + value?.in`, `retry_kind: 'gone_' + value.in` and `next_action: value.instanceof + 'gone_'`. Expected for each: `[scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]`. Control: `code: 'gone_' + value in table` gives `[]` (a real `in` comparison).
- Scope: the identifier branch of the top-level scan in `_client_leaves` only. Do not change `js_tokens`, the other C2 exclusions or `docs/development.md`, because its comparison sentence is already correct. All `test_h3r3_c2_*` rows and the real-tree `clause_a` must still pass. This is a different root cause from C1 and C3, so it is a separate class. Its edit is next to the C3 edit, so make it after C3 if both are accepted.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
