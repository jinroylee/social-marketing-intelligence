# H3-R6-L4-1 — Unquoted method, accessor and shorthand keys bypass the one-spelling check

- Class: registry-drift; doc-drift; incomplete replacement.
- Severity: BLOCKER (AC12 and AC13(b) acceptance criterion fails).
- Location: `tests/h3_registry_scan.py:475–476`, shared exclusion set at `:421`; related consumers `:487`, `:498–502`, `:589`. The Node emitter correctly preserves these keys at `tests/h3_js_scan.mjs:92–106`.
- Expected: AC12 and binding constraint 38 say an unquoted object key equal to an API error code, retry kind or next-action value is a literal. AC13(b) requires the agreement test to reject that literal. Neither rule excludes shorthand keys, method names or accessor names. Constraint 49/R159 require object properties inside template substitutions to count, too. The newly changed `docs/development.md:334` says “Each string literal and each object property counts wherever it is, also inside a template substitution”. `:319` says the agreement test fails only for an exception that matches no literal.
- Actual: `_literals` reuses the slot-only `NOT_INIT` exclusion set, removing every unquoted property with `shorthand`, `method` or `accessor` flags from AC12. The parser has already returned the exact key; Python discards it. Quoting the same method name makes the required finding appear, demonstrating spelling-dependent handling of the same property key. `unused_exceptions` shares `_literals`, so an exception that matches this actual key is incorrectly considered unused.
- Reachability: synthetic valid ECMAScript 2022 module text in the normal scanned `api.mjs` location with copies of the real registries. All inputs below have `node --check --input-type=module` exit 0. These forms can occur in any of the six checked client modules. No affected key form was found in the current real files; the real-tree scans remain clean.
- PRE-EXISTING at `fb3552c`: no, `git show fb3552c:tests/h3_registry_scan.py` reports that this path does not exist at the baseline. The colon-only predecessor also missed these forms; this is an incomplete implementation of the replacement’s AC12 contract, not a claimed round-6 regression.
- Decided-list relationship: this does not challenge any accepted expression/slot rule or constraints 45–49. New evidence is the parser’s correctly emitted method/accessor/shorthand property fact being rejected by the AC12 consumer, plus the quoted-key asymmetry and the exception-consumer sibling.

Reproduction, run from the pinned source tree (the script imports the unchanged HEAD scanner with bytecode disabled):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L4-probe.py
```

The managed reader has no `tools/node_modules`; to respect the read-only source tree, the probe uses an identical tools-locked Acorn installation under `OUT/L4-tools` and assigns that directory to `scan.JS_TOOLS`. It was installed from exact copies of tracked `tools/package.json` and `tools/package-lock.json` with `npm ci --ignore-scripts`. No source file was edited.

Concrete inputs include:

```js
const o={csrf_required: 1};
const csrf_required=1; const o={csrf_required};
const o={csrf_required(){}};
const o={async csrf_required(){}};
const o={*csrf_required(){}};
const o={get csrf_required(){return 1}};
const o={set csrf_required(v){}};
const o={'csrf_required'(){}};
const t=`${{csrf_required(){}}}`;
const o={configure(){}};
```

Literal relevant output (complete output retained as `L4-probe.stdout`):

```text
colon node-check=0 properties=((9, 1, 'identifier', 'csrf_required', [], 0),) literals=[(1, 'csrf_required')]
shorthand node-check=0 properties=((32, 1, 'identifier', 'csrf_required', ['shorthand'], 0),) literals=[]
method node-check=0 properties=((9, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
async-method node-check=0 properties=((9, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
generator-method node-check=0 properties=((9, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
getter node-check=0 properties=((9, 1, 'identifier', 'csrf_required', ['accessor'], 0),) literals=[]
setter node-check=0 properties=((9, 1, 'identifier', 'csrf_required', ['accessor'], 0),) literals=[]
quoted-method-control node-check=0 properties=((9, 1, 'string', 'csrf_required', ['method'], 0),) literals=[(1, 'csrf_required')]
template-substitution-method node-check=0 properties=((12, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
configure-method node-check=0 properties=((9, 1, 'identifier', 'configure', ['method'], 0),) literals=[]
consumer colon client_literals=["src/smi_review/static/client/api.mjs:1: client literal 'csrf_required' of the API registry"] unused_exceptions=[]
consumer method client_literals=[] unused_exceptions=[{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'csrf_required', 'reason': 'synthetic probe'}]
consumer getter client_literals=[] unused_exceptions=[{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'csrf_required', 'reason': 'synthetic probe'}]
consumer shorthand client_literals=[] unused_exceptions=[{'file': 'src/smi_review/static/client/api.mjs', 'literal': 'csrf_required', 'reason': 'synthetic probe'}]
real-tree clause_a=[] client_literals=[] unused_exceptions=[]
```

All instances of this class found: ordinary, async and generator methods; getters and setters; shorthand object keys; the same method key inside a template substitution; API-error key `csrf_required` and next-action key `configure`. A destructuring shorthand has the same exclusion while its alias spelling is counted (the output includes both), but the finding does not rely on extending “object key” to an object pattern. All six checked `.mjs` files share `_literals`; `js_literals`, `client_literals` and `unused_exceptions` are its consumers. The exclusion is appropriate for emission slots at `_error_slots`; the defect is its reuse for AC12 literals.

Test weakness demonstrated, not a separate candidate: executing the exact AST-extracted body of `tests/test_h3_registries.py:105` against HEAD succeeds while `js_literals('const o={csrf_required(){}};', codes('api')) == []`. Its “every spelling” fixture tests only a colon property and misses this wrong-code behavior. Command and output are in the coverage probe below.

## Other probe coverage

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L4-coverage.py
```

Literal output is retained in `L4-coverage.stdout`:

```text
slot/literal/concatenation/logical/conditional/subtraction/regression rows: 13 passed (node --check=0 each)
rejected-file: invalid.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:6)
rejected-file: invalid.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:10)
missing-node: node is not on PATH: the client registry scan runs h3_js_scan.mjs with node
missing-acorn: the locked Acorn 8.15.0 package is missing from /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L4-missing-tools/node_modules; install it with npm ci --prefix tools --ignore-scripts
script-failure: JavaScriptReadError
optional keyword/division plugin: 6 passed (node --check=0 each)
R159 substitution strings/properties: passed
batch 100 files / worker grouping depth 5000: passed
test_client_literal_scanner_finds_every_spelling: PASSED while method-key guard returns []
client_files: ['src/smi_review/static/client/api.mjs', 'src/smi_review/static/client/catalogs.mjs', 'src/smi_review/static/client/entry.mjs', 'src/smi_review/static/client/freshness.mjs', 'src/smi_review/static/client/i18n.mjs', 'src/smi_review/static/client/shell.mjs']
documented real-tree: []
```

The coverage probe checks plain/nested templates, strings, grouped/nested concatenation, conditional/logical leaves, numeric exponent and postfix operators, excluded calls/assignment/unary/comparison/subtraction, R159 nested property/string collection, rejection/missing-node/missing-parser/script errors, optional-member keyword division, batch order and a 5,000-deep worker parse. No performance claim is made. The initial real launch also confirmed fail-closed missing Acorn with its documented install command. `git grep` cross-checked the `csrf_required`/`configure` registry definitions and current client uses. The r6 documentation diff and parser-lock/install statements were compared to the actual reader; no independent documentation mismatch was found beyond the property exclusion above. The staged check record/full-suite stdout were read; no full suite or database test was run. `git diff e1995b0 HEAD -- src tests tools docs implementation-roadmap` is empty and `git status --short` is empty.
