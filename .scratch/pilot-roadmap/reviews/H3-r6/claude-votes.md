# H3 round 6 blind votes

Each voter used a fresh agent with no inherited context and independently reproduced only its assigned candidate. Voters did not receive other votes or hunter reports. Three voters started first; the fourth started after one completed. Source HEAD: a1de6144ca27bb4d38827274e531be6e6246f869.

## C1 / claude-1

Vote: REAL
Severity: BLOCKER
Evidence:
- Pinned HEAD is a1de6144ca27bb4d38827274e531be6e6246f869; both scanner files remain unchanged.
- Constraint 49 permits a plugin that only changes slash handling after optional keyword members. Constraints 48 and 49 retain locked Acorn parsing and earlier client results; AC12/AC13 require the later literal and error slot to be reported.
- At tests/h3_js_scan.mjs:131–133, the plugin bypasses the normal keyword context push. Locked Acorn parseIdentNode still pops a context for class/function unless the prior token is a one-character dot. Optional chaining therefore pops a real context.
- Independent command: PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/C1-voter-1-probe.py
- The probe installs only the tracked locked dependency outside the source tree, runs node --input-type=module --check and unmodified Acorn on every complete concrete source, and imports the unchanged Python scanner with JS_TOOLS pointed to that isolated installation.
- Each source has const e = {code: "gone_code"}; and const d = "csrf_required"; on lines 2 and 3. Representative literal output:
```text
class-template.mjs node-check=0 plain=ACCEPT
  JavaScriptReadError: class-template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:29)
class-direct.mjs node-check=0 plain=ACCEPT
  JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
function-template.mjs node-check=0 plain=ACCEPT
  JavaScriptReadError: function-template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:32)
function-direct.mjs node-check=0 plain=ACCEPT
  JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
class-group-control.mjs node-check=0 plain=ACCEPT
  slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
```
- Full own output is C1-voter-1-probe.stdout: both keywords fail with and without division in templates and direct expressions; both grouped controls succeed. These are reachable valid client-module sources, not rejected language extensions.
- Severity follows REVIEW.md: the permitted-parser contract and AC13 acceptance behavior fail. The staged 4098-pass suite does not cover this context interaction.

## C1 / claude-2

Vote: REAL
Severity: BLOCKER

Evidence:
- Independently reproduced on unchanged pinned HEAD a1de6144ca27bb4d38827274e531be6e6246f869; `git status --porcelain` remained empty.
- Location: tests/h3_js_scan.mjs:131–133. Its early return prevents Acorn's class/function context push, while Acorn parseIdentNode still pops that context because the previous token is `?.`, not a single `.`.
- Constraint 49 permits only changing `/` after `?.<keyword>` to division. These fixtures contain no division: plain locked Acorn accepts them, but the plugin rejects/crashes. This exceeds the permitted extension and prevents AC12/AC13 checks of later covered literals/slots.
- Constraint 48 requires the locked parser and preservation of earlier client results; AC13(a)/(b), R155 and R159 require the later covered slots/literals to be inspected. Expected slots are [(2, 'code', 'gone_code')] and literals [(3, 'csrf_required')].
- Fresh fixture: `const record = {}; const answer = EXPR;` followed by `const failure = {code: "gone_code"};` and `const label = "csrf_required";` on lines 2 and 3. EXPR independently varies template, direct and grouped access for both keywords.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/C1-voter-2-probe.py`
- Literal output (also saved in C1-voter-2-probe.stdout):
```text
HEAD=a1de6144ca27bb4d38827274e531be6e6246f869
class/template: node-check=0; plain=ACCEPT; head=JavaScriptReadError: class-template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:53)
class/direct: node-check=0; plain=ACCEPT; head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
class/grouped: node-check=0; plain=ACCEPT; head=slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
function/template: node-check=0; plain=ACCEPT; head=JavaScriptReadError: function-template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:56)
function/direct: node-check=0; plain=ACCEPT; head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
function/grouped: node-check=0; plain=ACCEPT; head=slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
```
- Reachable in scanned .mjs source; the failure is syntactic and needs no execution or live service. Node --check exits 0 on each concrete fixture. The scanner files are absent at ticket baseline; the affected Node script is new in ad742d8..HEAD.
- BLOCKER follows REVIEW.md because the covered agreement acceptance criterion fails. The provided check record/full-suite result does not exercise these keyword-context cases; no full-suite rerun or database access was performed.

## C2 / claude-1

Vote: REAL
Severity: BLOCKER
Evidence:
- AC12 and constraint 38 expressly count an unquoted object key equal to an API code as a literal; AC13(b) requires a test failure. Neither restricts this to colon properties. R159/constraint 49 preserve that rule inside substitutions.
- `tests/h3_registry_scan.py:475–476` incorrectly applies `NOT_INIT` (`:421`) to AC12. Acorn supplies the static property name, but the shared filter drops `method`, `accessor`, and `shorthand` keys.
- Independently ran unchanged pinned HEAD `a1de6144ca27bb4d38827274e531be6e6246f869`; imported its scanner with only `JS_TOOLS` redirected to my isolated locked-package installation. No hunter probe was read or run.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/C2-voter-1-probe.py`
- Sources include `const table = {invalid_request() {return 1;}};`, its generator/async/getter/setter variants, `const invalid_request = 1; const table = {invalid_request};`, and a method inside a template substitution. Each concrete input passed `node --check`.
Literal output (full output: `C2-voter-1-stdout.txt`):
```text
colon: node-check=0 literals=[(1, 'invalid_request')] client=["src/smi_review/static/client/api.mjs:1: client literal 'invalid_request' of the API registry"] unused=False flags=[[]]
quoted_method: node-check=0 literals=[(1, 'invalid_request')] client=["src/smi_review/static/client/api.mjs:1: client literal 'invalid_request' of the API registry"] unused=False flags=[['method']]
method: node-check=0 literals=[] client=[] unused=True flags=[['method']]
generator: node-check=0 literals=[] client=[] unused=True flags=[['method']]
async: node-check=0 literals=[] client=[] unused=True flags=[['method']]
getter: node-check=0 literals=[] client=[] unused=True flags=[['accessor']]
setter: node-check=0 literals=[] client=[] unused=True flags=[['accessor']]
shorthand: node-check=0 literals=[] client=[] unused=True flags=[['shorthand']]
template_method: node-check=0 literals=[] client=[] unused=True flags=[['method']]
identifier_codes_missing_as_methods=['configuration_required', 'configure', 'conflict', 'csrf_required', 'inspect', 'invalid_request', 'not_found', 'reconcile', 'response_too_large', 'unavailable']
source_status=''
```
- The same `_literals` serves `js_literals`, every checked client in `client_literals` (`:498`), and exception-use detection (`:584`), so this covers the claimed class and the R77 false-unused consequence.
- Reachable valid ES2022 client syntax violates AC12/AC13(b), hence BLOCKER on REVIEW.md's acceptance-criterion scale. The scanner is absent at ticket baseline `fb3552c`; this is within the authorized whole-reader scope even if the omission predates round 6.

## C2 / claude-2

Vote: REAL
Severity: BLOCKER

Evidence:
- Independently reproduced on unchanged pinned HEAD `a1de6144ca27bb4d38827274e531be6e6246f869`; final `git status --short` was empty.
- AC12 and constraint 38 explicitly include an unquoted object key equal to an API code. They do not exclude methods, accessors or shorthand keys. AC13(b) requires a failure for an AC12 literal. R159/constraint 49 preserve this inside substitutions.
- `tests/h3_registry_scan.py:475–476` incorrectly applies slot-only `NOT_INIT` (`:421`) to these literal keys; Acorn supplies the key correctly. The same omission reaches `client_literals` and `unused_exceptions`.
- Probe: `PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/C2-voter-2-probe.py` (exit 0). Concrete sources and locked Acorn installation are isolated under the voter prefix outside the worktree. Literal output:
```text
colon: node_check=0 literals=[(1, 'invalid_request')] properties=((13, 1, 'identifier', 'invalid_request', [], 0),)
method: node_check=0 literals=[] properties=((13, 1, 'identifier', 'invalid_request', ['method'], 0),)
generator: node_check=0 literals=[] properties=((13, 1, 'identifier', 'invalid_request', ['method'], 0),)
async: node_check=0 literals=[] properties=((13, 1, 'identifier', 'invalid_request', ['method'], 0),)
getter: node_check=0 literals=[] properties=((13, 1, 'identifier', 'invalid_request', ['accessor'], 0),)
setter: node_check=0 literals=[] properties=((13, 1, 'identifier', 'invalid_request', ['accessor'], 0),)
shorthand: node_check=0 literals=[] properties=((40, 1, 'identifier', 'invalid_request', ['shorthand'], 0),)
template: node_check=0 literals=[] properties=((15, 1, 'identifier', 'invalid_request', ['method'], 0),)
quoted: node_check=0 literals=[(1, 'invalid_request')] properties=((13, 1, 'string', 'invalid_request', ['method'], 0),)
method client_literals: []
method unused_exceptions: [{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'invalid_request', 'reason': 'different object method meaning'}]
```
- For `const obj = {invalid_request() { return 1; }};` in checked `api.mjs`, expected one AC12 finding; actual none. This valid reachable input violates acceptance criteria, hence BLOCKER under REVIEW.md. The exception-use result also treats the present key as absent (R77).

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
