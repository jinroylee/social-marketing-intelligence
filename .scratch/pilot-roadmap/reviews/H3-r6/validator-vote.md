# H3 round 6 — validator vote

Voter: validator (claude-opus-5-5). Review HEAD a1de6144ca27bb4d38827274e531be6e6246f869.

Activation:
```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/36b465fbd9a749f19fa5773934d3e561/tree
$ git rev-parse HEAD
a1de6144ca27bb4d38827274e531be6e6246f869
$ git branch --show-current
(empty: detached HEAD)
```

Own setup, outside the tree: the tracked `tools/package.json` and `tools/package-lock.json` were copied to `<scratchpad>/tools` and installed with `npm ci --prefix tools --ignore-scripts` (Acorn 8.15.0, node v25.2.1). My probes import `tests/h3_registry_scan.py` from the read-only tree with `python3 -B` and set `scan.JS_TOOLS` to that copy. Fixture trees are temporary copies of `src/` and `tools/` in the scratchpad. I did not use any database and did not run the hunters' probe scripts. `git status --short` is empty after all runs. Probe files: `<scratchpad>/probe/probe.py`, `real.py`, `fixcheck.py`, `plain.mjs` and `probe.stdout`. `<scratchpad>` = `/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-36b465fbd9a749f19fa5773934d3e561-tree/2c1cd7ce-97a8-4292-b7fa-75c32a5257dd/scratchpad`.

The two candidates have **different root causes** in different layers: C1 is in the Node plugin (`tests/h3_js_scan.mjs`) and C2 is in the Python filter (`tests/h3_registry_scan.py:_literals`). Each one gets its own instruction.

---

## C1 — optional-member plugin corrupts Acorn's context after `?.class` / `?.function`

**Vote: REAL. Severity: MAJOR. own_repro: true. Input: synthetic.** The input is valid ES2022 that a real client file could contain. It does not occur in the six real client files now: `git grep -n -E '\?\.(class|function)\b' HEAD -- src/smi_review/static/client` gives exit 1.

Severity: constraint 49 allows a plugin that "only makes a `/` after `?.<keyword>` division", and constraint 48 makes a read error apply only to "a file that the parser rejects". Here plain locked Acorn and `node --check` accept the text, but the plugin version rejects it or crashes. That is a wrong result on an input that the constraints cover explicitly, so it is MAJOR. It is not BLOCKER because no AC row input and no real-tree file fails, and the failure is loud (an error), never a hidden finding.

Evidence (own probe, literal output, shortened). Each source is followed by ``const e = {code: 'gone_code'};`` and ``const d = 'csrf_required';``:
```
class/template: node-check=0 plain=ACCEPT slots=JavaScriptReadError: class/template: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
class/direct: node-check=0 plain=ACCEPT  -> h3_js_scan.mjs exit 1: TypeError: Cannot read properties of undefined (reading 'override')
function/template: node-check=0 plain=ACCEPT -> Acorn rejects ... Unexpected token (1:27)
function/direct: node-check=0 plain=ACCEPT  -> exit 1 TypeError (same)
class/paren: slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]          (control)
return/template(control) and class/dot(control): same correct result
fixture api.mjs (real src copied) with first line `const v = `x${obj?.class}`;`:
  clause_a / client_literals / unused_exceptions: JavaScriptReadError: src/smi_review/static/client/api.mjs: Acorn rejects ... Unexpected token (1:24)
```
Root cause, read in the locked `acorn.mjs`: `_class`/`_function.updateContext` push an `f_stat`/`f_expr` context (line 2511). `parseIdentNode` (lines 3654–3661) pops that context for a keyword used as a property name, except after a one-character `.` token. The plugin (`tests/h3_js_scan.mjs:130–133`) returns before `super.updateContext` for every keyword after `?.`, so nothing is pushed. The pop then removes the template-substitution context, or the outer context, which gives the `Unexpected token` error or the TypeError. The H3-R5 tests cover only `return`, `typeof` and `in`, which have no context hook.

**CORRECTION INSTRUCTION (C1)**
- Behaviour to reach (binding: constraint 49 "only makes a `/` after `?.<keyword>` division"; constraint 48 / R155 "every earlier client row and constraint keeps its result", read error only for text the parser rejects; R156): in `optionalMemberKeywords` (`tests/h3_js_scan.mjs:128`), always call `super.updateContext(prevType)`. After that, when `this.type.keyword && prevType === acorn.tokTypes.questionDot`, set `this.exprAllowed = false`. This keeps Acorn's own context push for `class`/`function`, which `parseIdentNode` then pops. Non-binding: the exact code shape. I tested this shape on a scratch copy of the script. Each of `class`, `function`, `return`, `typeof`, `in`, `delete`, `new` and `this`, in the forms `` `x${obj?.K}` ``, `obj?.K`, `` `a_${obj?.K / 2}` ``, `obj?.K / 2` and `(obj?.K)`, gave `[(2,'code','gone_code')]` and `[(3,'csrf_required')]`. Plain Acorn still rejects `obj?.return / 2` (`Unterminated regular expression (1:23)`), and the facts of the six real client files are identical to HEAD.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r6_c1_optional_member_class_and_function_keep_later_findings`. Parametrize it over `name in ('class', 'function')` and four forms: `` const obj = {NAME: 4}; const v = `x${obj?.NAME}`; ``, `const v = obj?.NAME;`, `` const v = `a_${obj?.NAME / 2}`; ``, `const v = obj?.NAME / 2;`. Use the same setup as `test_h3r5_c2_optional_member_keyword_before_division_is_a_division`: `copy_tree(tmp_path, 'src/smi_review/api')`, then `append(root, f'{scan.CLIENT}/api.mjs', prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")`. Expected: `scan.clause_a(root, []) == [Finding(api, k, "unregistered API code 'gone_code'")]` and `scan.client_literals(root, []) == [Finding(api, k + 1, "client literal 'csrf_required' of the API registry")]`. At HEAD every case raises `JavaScriptReadError`.
- Scope limits: change only the plugin in `tests/h3_js_scan.mjs` and add the new test. Do not change the Python side, the slot grammar or the decided plugin rule. Do not edit the H3-R5 tests. `docs/development.md:334` ("adds one plugin … a `/` after `?.` and a keyword name … is a division") stays accurate, so no doc change is needed.

---

## C2 — `_literals` drops method, accessor and shorthand object keys from AC12

**Vote: REAL. Severity: MAJOR. own_repro: true. Input: synthetic.** The input is valid ES2022 that a real client file could contain, for example a method named `configure()`, `inspect()` or `reconcile()`, which are API next-action values. My `real.py` finds no such key in the six real client files, and `client_literals()` and `unused_exceptions()` of the real tree are `[]`.

Severity: AC12 and constraint 38 say that "an unquoted object key that equals an API error code, a retry kind or a next-action value is a literal". AC13(b) says the test fails when "an AC12 literal is found". For a reachable spelling, the scan passes silently. That is a wrong result on an input the contract covers, so it is MAJOR. It is not BLOCKER because R141 (`invalid_request:`) and the real tree still give the right result. No contract row, constraint or decided item limits the AC12 key scope to `key: value`. The method/shorthand/accessor exclusion is a slot rule (`client_error_slots` docstring) that `_literals` reuses through `NOT_INIT`.

Evidence (own probe, literal output; every source has node-check=0):
```
colon: literals=[(1, 'invalid_request')] props=[('identifier', 'invalid_request', [])]
quoted-method: literals=[(1, 'invalid_request')] props=[('string', 'invalid_request', ['method'])]
method / async / generator: literals=[] props=[('identifier', 'invalid_request', ['method'])]
getter / setter: literals=[] props=[('identifier', 'invalid_request', ['accessor'])]
shorthand: literals=[] props=[('identifier', 'invalid_request', ['shorthand'])]
pattern-colon: literals=[(1, 'invalid_request')]   pattern-shorthand: literals=[]
computed(neg): literals=[]   template-method: literals=[] props=[(... ['method'])]
fixture api.mjs + `const zz = {invalid_request() {return 1;}};`: client_literals has no api.mjs finding;
  unused_exceptions = [{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'invalid_request', 'reason': 'probe'}]
fixture control `{invalid_request: 1}`: client_literals has api.mjs:172 'invalid_request'; unused_exceptions = []
```
(The fixture's `freshness.mjs` 'unavailable' findings come from my passing `[]` exceptions. That is expected.) Cause: `tests/h3_registry_scan.py:475–476` filters with `NOT_INIT` (`:421`). The Acorn facts are correct. The candidate's statement that the filter is not PRE-EXISTING at ticket base `fb3552c` (the file does not exist there) is accepted as given.

**CORRECTION INSTRUCTION (C2)**
- Behaviour to reach (binding: AC12 and constraint 38 "an unquoted object key … is a literal"; R159 "each object property counts wherever it stands"; R77 "an entry that matches nothing fails"): in `_literals` (`tests/h3_registry_scan.py:472`), count every property whose key kind is `identifier` and whose key is in `values`, unless the flags contain `'computed'`. That covers method, async, generator, getter, setter and shorthand keys, and also these keys inside a template substitution. Keep `NOT_INIT` unchanged for `_error_slots`, because the slot rule is not in question. This one change fixes `js_literals`, `client_literals` and `unused_exceptions` together, since they all share `_literals`. Non-binding: an object-pattern shorthand key (`const {invalid_request} = o`) is also counted by this change. That matches HEAD, which already counts the pattern key `{invalid_request: x}`, but the contract does not say whether pattern keys are "object keys". I tested this filter on a scratch copy. Method, getter, shorthand, pattern shorthand and the template method each gave `[(1, <code>)]`. The computed key `{[invalid_request]: 1}` gave `[]`. The real tree stayed `client_literals == []` and `unused_exceptions == []`.
- Failing regression test to commit first: `tests/test_h3_registries.py::test_h3r6_c2_method_accessor_and_shorthand_keys_are_client_literals`. Parametrize it over `const o = {invalid_request() {return 1;}};`, `const o = {async invalid_request() {return 1;}};`, `const o = {*invalid_request() {yield 1;}};`, `const o = {get invalid_request() {return 1;}};`, `const o = {set invalid_request(v) {}};`, `const invalid_request = 1; const o = {invalid_request};` and ``const t = `x${{invalid_request() {}}}`;``. Use the setup of `test_h3r5_r159_strings_and_properties_inside_substitutions_count` (`copy_tree(tmp_path, 'src/smi_review/api')`, `append` to `f'{scan.CLIENT}/api.mjs'`). Expected: `scan.client_literals(root, []) == [Finding(path, line, "client literal 'invalid_request' of the API registry")]`, and `scan.unused_exceptions(root, [{'file': path, 'literal': 'invalid_request', 'reason': 'r'}]) == []`. Add the negative control `const o = {[invalid_request]: 1};`, which gives no finding. At HEAD the positive cases give `[]` and list the entry as unused.
- Scope limits: change only `_literals` and the new test. Do not change `_error_slots`, `SLOT_KEYS`, `NOT_INIT` or the Node script. `test_client_literal_scanner_finds_every_spelling` stays as it is. No doc change is needed, because `docs/development.md` and the docstrings already say "unquoted object key".

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
```
