# H3 round 5 — Validator vote (blind third voter)

role: validator · generation: 1dbdc4456c96458f9dbb1f46a743878f · dispatch_id: H3-r5-validate

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/1dbdc4456c96458f9dbb1f46a743878f/tree`; `git rev-parse HEAD` = `2bd05ba92a594cd5f9eb536752632d7032391865` (= pinned SHA); `git branch --show-current` = empty (detached HEAD).

Method: my own probes in the scratchpad (not the hunters' probes). Each probe builds a synthetic root as `copy_tree` does (all `codes.py`, `src/smi_review/api`, the real `api.mjs`). It appends the fixture to the copied `api.mjs` and runs `clause_a`/`client_literals` from the HEAD scanner and from `git show b6742de:tests/h3_registry_scan.py`. Node v25.2.1 gives `typeof` and `node --check`. No database is used and the full suite was not rerun (check record and run log exist: 4028 passed).

## C1 — client `-` classification (exponent sign, postfix `--`/`++`, trailing-dot number, regex operand)

**Vote: REAL. Severity: MINOR. own_repro: true. Reachability: synthetic.** The forms are valid ES-module code in the checked `api.mjs` with the real registries. No real client file has them: `git grep` finds no `[0-9][eE][-+]`, no `/` after an operator and no `++`/`--` next to `-` in the six client files. The real-tree `clause_a` stays empty.

Severity reason: on these inputs, AC13(a) and constraint 35 ("An f-string or a concatenation in a slot fails") give the wrong result, and so does H3-R4-C3 (subtraction "follows left associativity"). But each input is a rare form: a signed-exponent literal, a postfix update or a regex operand in an error-code slot. No real file has it and every contract row passes. REVIEW.md gives "wrong result on a rare reachable input" as MINOR. The false negatives are a regression from `b6742de`. The false positives were already present at `b6742de`.

Evidence (my probe `c1.py`; offset 0 = the appended line):
```text
code: 'gone_' + 1e-3                          node=0 typeof=string HEAD=[] b6742de=[(0, 'API slot builds a code at run time')]
code: 'gone_' + .1e-3                         node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
code: 'gone_' + 1.5e-3                        node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
code: 'gone_' + x--                           node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
retry_kind: 'gone_' + x--                     node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
next_action: 'gone_' + 1e-3                   node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
code: c ? 'gone_' + x-- : ERROR.UNAVAILABLE   node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
code: c || ('gone_' + x--)                    node=0 HEAD=[] b6742de=[(0, '…')]
code: 'gone_' + x-- + y                       node=0 typeof=string HEAD=[] b6742de=[(0, '…')]
code: 'gone_' + (1e-3)                        node=0 typeof=string HEAD=[(0, '…')]        <- grouping changes the result (H3-R2-C4)
code: 'gone_' + x++ - y                       node=0 typeof=number HEAD=[(0, 'API slot builds a code at run time')]
code: 'gone_' + 1. - y                        node=0 typeof=number HEAD=[(0, '…')]
code: 'gone_' + /x/ - y                       node=0 typeof=number HEAD=[(0, '…')]
next_action: 'gone_' + 1. - y                 node=0 typeof=number HEAD=[(0, '…')]
code: 'gone_' + (x++) - y                     node=0 typeof=number HEAD=[]                <- grouping changes the result
controls: 'gone_' + x - y → HEAD=[] (number); x - -y + 'gone_' → finding (string); 'gone_' + x - -y → [] (number);
          'gone_' + 0x1e-3 → [] (number, real subtraction); 'gone_' + 1e+3 → finding (string)
```
Cause (verified in code): `js_tokens` (`tests/h3_registry_scan.py:548`) yields each digit and `.` as its own `punct` token. It lexes `1e-3` as `1`, `e`, `-`, `3`, it yields `--`/`++` as two single `-`/`+` tokens, and it drops a regex literal in regex position (after `+`, `/x/` lexes as `/`, `x`, `/`). `_ends_operand` (`:701`) then judges the one token before `-`. Identifier `e` and the operand before `x--` count as operand ends, so a sign or an update becomes "binary". `++`, a trailing `.` and `/` do not count, so a real binary `-` is missed. The token stream itself is ambiguous: `x-- + y` and `x - -+y` give the same tokens. So `_top_level` alone cannot correct it; the lexer must give these units. All instances: one shared classifier serves `code`, `retry_kind` and `next_action`, at direct, `?:` and logical leaves. The row `x-- + 'gone_'` passes for the wrong reason, as the candidate says.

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

## C2 — member name `return` makes a division slash a regex opener

**Vote: REAL. Severity: MINOR. own_repro: true. Reachability: synthetic.** The input is valid JavaScript in the checked `api.mjs` with the real registries. No real client file has a member named `return`: `git grep -n "\.return\b"` over the client finds nothing. The real-tree tests stay clean.

Severity reason: on this input, AC12 / constraint 38 (a client literal "equal to an API error code … is a literal") and AC13(a) give the wrong result. The rest of the file is silently not checked. But the trigger `obj.return / n` is a rare form that no real file has. REVIEW.md gives "wrong result on a rare reachable input" as MINOR. In the template layer it is a regression from `b6742de`.

Evidence (my probe `c2.py`; the fixture is the prefix + `\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';`; offset 1/2 = the lines of `e`/`d`):
```text
prefix 'const obj = {return: 4}; const v = `a_${obj.return / 2}`;' node--check(full api.mjs)=0
  HEAD     clause_a=[] client_literals=[]
  b6742de  clause_a=[(1, "unregistered API code 'gone_code'")] client_literals=[(2, "client literal 'csrf_required' of the API registry")]
prefix '… `a_${obj?.return / 2}`;'          HEAD clause_a=[] client_literals=[]   b6742de: both findings
prefix '… `a_${obj.return / 2 + s}`;'       HEAD clause_a=[] client_literals=[]   b6742de: both findings
control '… `a_${obj.return_ / 2}`;'         HEAD and b6742de: both findings
top level 'const v = obj.return / 2;'  HEAD and b6742de: clause_a=[(0, …)] client_literals=[(1, …)]   <- each finding one line too early
js_tokens("const v = obj.return / 2;\nconst e = {code: 'gone_code'};") → … ('identifier','return',1), ('identifier','e',1), ('identifier','code',1), ('string','gone_code',1)
```
Cause (verified): `_js_template` (`:521`) and `js_tokens` (`:617`) set `previous = 'return'` for every identifier spelled `return`, also for a member name. `'return'` is in `JS_REGEX_PREFIXES` (`:439`), so the `/` after it opens a regex. In a substitution, `_js_regex_end` then consumes the closing `}` and backtick up to the line end, and the template swallows the rest of the file. At the top level (also present at `b6742de`; the scanner is new in H3), the false regex hides the later tokens of that line. Its `i = j + 1` also consumes the `\n` without counting it, so every later finding names the wrong line (AC13: "naming the file and line").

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

## Scope notes
- Checked to exist at HEAD: `js_tokens`, `_js_template`, `_js_regex_end`, `JS_REGEX_PREFIXES`, `JS_PREFIX_WORDS`, `_member_name`, `_ends_operand`, `_top_level`, `_client_leaves`, `_concatenation_line`, `client_error_slots`, `clause_a`, `client_literals`, `Finding(path, line, text)`, `CLIENT`; `copy_tree`/`append` in `tests/test_h3_registries.py`; `R4_C2_LEXER_SOURCES`.
- I did not open any vote, hunt or probe directory, and none of the isolation-list paths. Probes and outputs: the scratchpad `probe/` (`c1.py`, `c2.py`, `c1.out`, `c2.out`).

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
