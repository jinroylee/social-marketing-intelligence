# H3 round 6 candidates

Review HEAD: a1de6144ca27bb4d38827274e531be6e6246f869. Correction range: ad742d8..HEAD. Ticket baseline: fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6. Four fresh lens reports were merged into two candidates. The plan gate found no blocking contract gap.

Decided behavior was retained: these candidates allege implementation violations, not changes to the approved plugin or slot grammar. Neither has a corresponding defect at the ticket baseline, because both affected scanner paths are absent (lead-verified git show output in baseline-check.txt). C2 predates the correction at ad742d8 but is within the explicitly authorized whole-reader scope.

# C1 — Optional-member plugin corrupts Acorn's context for `class` and `function`

- Candidate ID: C1.
- Lenses: L1, L2, L3.
- Hunter IDs: H3-R6-L1-1; H3-R6-L2-1; H3-R6-L3-1.
- PRE-EXISTING: no. The lead independently ran git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:<path>; both affected scanner paths are absent (baseline-check.txt).
- Proposed severity: BLOCKER, because the claimed behavior fails the cited acceptance criterion (REVIEW.md scale).


- Class: behaviour-change; composition-order; replacement regression.
- Severity: BLOCKER (valid covered ECMAScript 2022 files cannot pass AC13/R155).
- Location: `tests/h3_js_scan.mjs:131–133` (`optionalMemberKeywords`). Consumers: `tests/h3_registry_scan.py:454`, `:487`, `:495`, `:565`, `:573` (`js_facts`, `js_literals`, `client_literals`, `client_error_slots`, `unused_exceptions`), and `clause_a` at `:347`.
- Expected: constraint 49 permits a plugin that **only** makes `/` after `?.<keyword>` division; other Acorn-accepted text must remain accepted. Constraint 48 / R155 require the locked parser and preservation of earlier client results. `docs/development.md:334` also says the plugin adds the division rule only. Both `obj?.class` and `obj?.function` are valid ES2022 member accesses; plain locked Acorn 8.15.0 accepts the complete sources below.
- Actual: the plugin returns before Acorn's keyword context updates for `class` / `function`, but Acorn's `parseIdentNode` still removes the context it assumes those keywords pushed. Its special exemption recognizes only a one-character `.` token, not `?.`. Therefore an optional member in a template substitution pops the substitution's real context and gives a false syntax error; a direct member pops the real outer context and can crash the worker with a TypeError. This fails every scanner consumer, even when the input uses **no division**.
- Reachability: synthetic sources which can appear in the repository's real checked `.mjs` files. No `?.class` / `?.function` occurs in the six current real scanned client files (`git grep -n -E '\?\.(class|function)' HEAD -- src/smi_review/static/client` returned exit 1). `node --input-type=module --check` accepts every reproduced source (exit 0). The scanner is absent at ticket baseline `fb3552c`; this defect is newly introduced in `ad742d8..HEAD`.
- New evidence relative to the decided plugin rule: this challenges its implementation, not permission to use the plugin. `class` and `function` have extra Acorn context machinery that `return`, `typeof` and `in` (the current regression-test cases) do not have. Plain Acorn accepts these exact complete sources, including their division variants; the plugin breaks them.

Reproduction (read-only source; locked dependency installed from the tracked package/lock files only under `OUT/L3-tools`; `JS_TOOLS` points there):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L3-plugin.py
```

The template fixture is:

```js
const v = `x${obj?.class}`;
const e = {code: "gone_code"};
const d = "csrf_required";
```

Literal representative output (complete output is `L3-plugin.stdout`):

```text
class/template node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: class/template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
class/template-division node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: class/template-division.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
class/direct node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
class/direct-division node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
function/template node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: function/template.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:27)
function/template-division node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: function/template-division.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:27)
function/direct node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
function/direct-division node-check=0 plain=ACCEPT old=[(2, 'code', 'gone_code')] head=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
clause_a JavaScriptReadError: src/smi_review/static/client/api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
client_literals JavaScriptReadError: src/smi_review/static/client/api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
unused_exceptions JavaScriptReadError: src/smi_review/static/client/api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:24)
```

`old` is `ad742d8:tests/h3_registry_scan.py`, loaded with `git show` without a checkout. `plain` runs the unmodified locked Acorn package on the same source. A 40-keyword sweep (`L3-composition.py`) found this context-pop failure for `class` and `function`; all other swept keywords retained the later slot. Grouping/call controls `(obj?.class)`, `f(obj?.class)`, `(obj?.function)` and `f(obj?.function)` also pass, demonstrating that this is context corruption rather than unsupported property spellings. All three consumer failures above use the real registry files copied into an OUT fixture, with the template fixture as its `api.mjs`. The staged 4098-pass full-suite evidence includes these defective implementations: the current optional-keyword tests exercise only `return`, `typeof` and `in`.



# C2 — Slot exclusions silently remove static object keys from the AC12 literal check

- Candidate ID: C2.
- Lenses: L1, L2, L3, L4.
- Hunter IDs: H3-R6-L1-2; H3-R6-L2-2; H3-R6-L3-2; H3-R6-L4-1.
- PRE-EXISTING: no. The lead independently ran git show fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:<path>; both affected scanner paths are absent (baseline-check.txt).
- Proposed severity: BLOCKER, because the claimed behavior fails the cited acceptance criterion (REVIEW.md scale).


- Class: composition-order; registry-drift; incomplete replacement.
- Severity: BLOCKER (AC12/AC13(b) does not fail for a required literal).
- Location: `tests/h3_registry_scan.py:475–476`, using `NOT_INIT` from `:421`. Sibling consumers: `js_literals` (`:487`), `client_literals` (`:498`) and `unused_exceptions` (`:584`).
- Expected: AC12 and constraint 38 count an **unquoted object key** equal to an API error code, retry kind or next-action value as a literal. Only the slot rule has a narrower boundary. Thus the static key `invalid_request` in `{invalid_request() {}}` counts just as `'invalid_request'` in `{'invalid_request'() {}}` does. R159/constraint 49 require the same inside template substitutions. An exception entry for an existing such literal must be used (R77).
- Actual: `_literals` shares the slot-only `NOT_INIT` flags, excluding static method keys, generator/async method keys, getter/setter keys and shorthand keys. Acorn prints their key facts correctly; Python drops them. `client_literals` returns `[]` for a checked `api.mjs` containing the method key, and `unused_exceptions` incorrectly reports an exception for that present key as unused. The quoted-key equivalent is found.
- Reachability: synthetic valid ES2022 code that can occur in any checked real client file; none of the reproduced forms currently occurs in those six files. Every source below is accepted by `node --input-type=module --check` (exit 0). It also existed at `ad742d8`; it is an incomplete replacement under the authorized whole-reader/AC12 scope, not a newly introduced round-6 regression. `git show fb3552c:tests/h3_registry_scan.py` returns `fatal: path 'tests/h3_registry_scan.py' exists on disk, but not in 'fb3552c'`, so it is not PRE-EXISTING under the brief's ticket-baseline definition. No earlier decided finding exempts method, accessor or shorthand keys from AC12.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L3-properties.py
```

Relevant literal output (complete output is `L3-properties.stdout`):

```text
colon node-check=0 old=[(1, 'invalid_request')] head=[(1, 'invalid_request')] properties=((11, 1, 'identifier', 'invalid_request', [], 0),)
shorthand node-check=0 old=[] head=[] properties=((38, 1, 'identifier', 'invalid_request', ['shorthand'], 0),)
method node-check=0 old=[] head=[] properties=((11, 1, 'identifier', 'invalid_request', ['method'], 0),)
generator node-check=0 old=[] head=[] properties=((11, 1, 'identifier', 'invalid_request', ['method'], 0),)
async node-check=0 old=[] head=[] properties=((11, 1, 'identifier', 'invalid_request', ['method'], 0),)
getter node-check=0 old=[] head=[] properties=((11, 1, 'identifier', 'invalid_request', ['accessor'], 0),)
setter node-check=0 old=[] head=[] properties=((11, 1, 'identifier', 'invalid_request', ['accessor'], 0),)
quoted-control node-check=0 old=[(1, 'invalid_request')] head=[(1, 'invalid_request')] properties=((11, 1, 'string', 'invalid_request', ['method'], 0),)
template-method node-check=0 old=[] head=[] properties=((15, 1, 'identifier', 'invalid_request', ['method'], 0),)
method client_literals: []
method unused_exceptions: [{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'invalid_request', 'reason': 'illustration'}]
test_client_literal_scanner_finds_every_spelling: PASS despite the method/shorthand/accessor misses
all affected identifier API keys: ['configuration_required', 'configure', 'conflict', 'csrf_required', 'inspect', 'invalid_request', 'not_found', 'reconcile', 'response_too_large', 'unavailable']
```

The complete source matrix is in the probe: `const o = {invalid_request: 1};`, `const invalid_request = 1; const o = {invalid_request};`, `const o = {invalid_request() {return 1;}};`, `const o = {*invalid_request() {yield 1;}};`, `const o = {async invalid_request() {return 1;}};`, getter and setter versions, the quoted-key method control, and ``const t = `x${{invalid_request() {}}}`;``. All ten current API values that are valid identifier keys have been reproduced as missing method keys. The same shared filter affects every client file and both direct scan and exception-use scan; there is no second implementation. The quoted strings / explicit `key: value` positive controls and computed-identifier negative control behave correctly.

The existing `test_client_literal_scanner_finds_every_spelling` is executed directly from its unchanged AST by the probe and passes on this concrete wrong code. Its only unquoted-key case is `invalid_request: 'x'`; it does not distinguish the AC12 object-key scope from the slot scope.

Additional independent L4 evidence: ordinary/async/generator methods, getters, setters, shorthand keys and the method inside a template all have node-check=0; client_literals returns [] and unused_exceptions incorrectly lists a matching exception. Concrete command: PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L4-probe.py. Verbatim report and stdout are retained in hunt-L4.md and L4-probe.stdout. This is duplicate evidence for C2, not another candidate.
