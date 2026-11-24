# L1 spec-intent findings

Reviewed pinned HEAD `a1de6144ca27bb4d38827274e531be6e6246f869`, the correction diff `ad742d8..HEAD`, the full two reader files, and the authorized contract/constraints, fixed decisions, summaries, review rules and staged check evidence. The source tree was not changed. All fixtures and probe code are below this dispatch directory. No DB, live provider or full-suite run was used.

`OUT` below means `/Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review`. The sparse reader has no installed `tools/node_modules`: its unmodified scan correctly raised the missing-Acorn/install-command error. For substantive probes, the exact tracked `tools/package.json` and `tools/package-lock.json` were copied to `OUT/L1-tools`, installed there with `npm ci --prefix "$OUT/L1-tools" --ignore-scripts --cache "$OUT/L1-npm-cache" --no-audit --no-fund`, and the imported support module's `JS_TOOLS` was set to that directory. The parser script and Python implementation are the unmodified files at HEAD.

## H3-R6-L1-1 — Optional-member plugin corrupts Acorn context for `function` and `class`

- Class tags: `spec-intent`, `behaviour-change`, `hostile-input`; severity: **BLOCKER**.
- Location: `tests/h3_js_scan.mjs:131–133` (the keyword early return); surfaces through `tests/h3_registry_scan.py:454–466` and every reader caller.
- Expected: constraint 49 permits a small plugin that **only** makes `/` after `?.<keyword>` division and otherwise retains locked Acorn behavior. Constraint 48 / R155 require that parser to read accepted ECMAScript 2022 module text and keep the earlier client checks. Plain Acorn 8.15.0 accepts both `obj?.function` and `obj?.class`, with or without division, and their template-substitution spellings. The following slot/literal should therefore be scanned normally.
- Actual: the plugin suppresses Acorn's keyword context update for both names. Acorn's `parseIdentNode` nevertheless removes the context it expects `function`/`class` to have pushed after an optional member operator. The top-level context becomes empty, causing a worker `TypeError`; in a template it removes the template context and causes a false syntax rejection. This also changes text with no `/`, beyond the plugin's authorized behavior.
- Reachability: the examples are synthetic valid `.mjs` text that can occur in any checked client file; none of these optional members was found in the real six nonregistry client files. **`node --check` accepts every example below.** This is not PRE-EXISTING at `fb3552c` (the scanner/script did not exist), and is a regression from `ad742d8`.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B "$OUT/L1-plugin.py"
```

`L1-plugin.py` supplies this source for each value below, compares plain locked Acorn to the HEAD reader, and loads the old scanner only with `git show ad742d8:tests/h3_registry_scan.py`:

```js
const v = VALUE;
const e = {code:"gone_code"};
const d = "csrf_required";
```

Literal output (`OUT/L1-plugin.stdout`):

```text
obj?.function | node_check=0 | plain=parsed | HEAD=h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj?.function / 2 | node_check=0 | plain=parsed | HEAD=h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
`a_${obj?.function / 2}` | node_check=0 | plain=parsed | HEAD=api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:28)
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj.function / 2 | node_check=0 | plain=parsed | HEAD=[(2, 'code', 'gone_code')]; [(3, 'csrf_required')]
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj?.class | node_check=0 | plain=parsed | HEAD=h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj?.class / 2 | node_check=0 | plain=parsed | HEAD=h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
`a_${obj?.class / 2}` | node_check=0 | plain=parsed | HEAD=api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:25)
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj.class / 2 | node_check=0 | plain=parsed | HEAD=[(2, 'code', 'gone_code')]; [(3, 'csrf_required')]
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
baseline scanner present at fb3552c: False
```

All instances of the class found: `function` and `class`, standalone optional access, access followed by division, and access inside a template substitution. The ordinary-dot sibling works. A 46-name keyword/reserved-name probe found these two failing names and 44 passing names (including the existing `return`, `typeof`, `in` test cases). One shared plugin feeds `js_literals`, `client_error_slots`, `clause_a`, `client_literals`, and `unused_exceptions`; there is no second implementation to repair. The existing plugin tests exercise only `return`, `typeof`, and `in`, so they do not expose this actual wrong implementation.

New evidence relative to the decided plugin/rows: this does not dispute the division rule or the decision to use Acorn. It demonstrates extra behavior changes made by its implementation for two keyword names that plain Acorn already reads correctly, including input with no division.

## H3-R6-L1-2 — Literal filter excludes covered unquoted method/accessor/shorthand keys

- Class tags: `spec-intent`, `test-gap`, `registry-drift`; severity: **BLOCKER**.
- Location: `tests/h3_registry_scan.py:475–476`, using `NOT_INIT` at `:421`; sibling consumers at `:487–503` and `:576–597`.
- Expected: AC12, AC13(b), constraint 38 require an **unquoted object key** equal to an API code/retry-kind/next-action to count as a literal. No exception excludes method, accessor or shorthand object keys. The new reader emits their key names, and AC16 documentation at `docs/development.md:334` also states that each object property counts wherever it stands. An unquoted `csrf_required` key must therefore be reported just as a quoted key or ordinary colon property is.
- Actual: `_literals` reuses the slot-initializer filter `NOT_INIT`, discarding an identifier key when its flags include `shorthand`, `method` or `accessor`. These flags concern whether a value is an ordinary emission slot; they do not make the object's key cease to exist. The one-spelling agreement test returns `[]` for those covered keys. `unused_exceptions` reuses the same filter and incorrectly declares an exception unused when it matches such a key. Quoting a method's otherwise identical key causes it to be detected, confirming the spelling-dependent omission.
- Reachability: synthetic valid `.mjs` object literals in copies with real registry definitions; these forms can occur in any scanned nonregistry client file, but the real files currently have none of the demonstrated registered method/accessor keys and all real-tree scans remain clean. **Every example below passes `node --check`.** The scanner is absent at ticket baseline `fb3552c`, so this is not PRE-EXISTING under the brief's definition. The older handwritten reader also missed these forms; this is a remaining contract gap, not a claim of regression from `ad742d8`.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B "$OUT/L1-probe.py"
```

The cases are `const e = {csrf_required: 1};`, `const csrf_required = 1; const e = {csrf_required};`, `const e = {csrf_required() {}};`, its `async` and generator variants, getters/setters, and the quoted-method control. The fixture then writes each source to `src/smi_review/static/client/probe.mjs` in an OUT-only root with all real code registries and invokes both public scans. Literal output (`OUT/L1-probe.stdout`; relevant rows):

```text
colon node_check=0 properties=((11, 1, 'identifier', 'csrf_required', [], 0),) literals=[(1, 'csrf_required')]
shorthand node_check=0 properties=((36, 1, 'identifier', 'csrf_required', ['shorthand'], 0),) literals=[]
method node_check=0 properties=((11, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
async-method node_check=0 properties=((11, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
generator-method node_check=0 properties=((11, 1, 'identifier', 'csrf_required', ['method'], 0),) literals=[]
getter node_check=0 properties=((11, 1, 'identifier', 'csrf_required', ['accessor'], 0),) literals=[]
setter node_check=0 properties=((11, 1, 'identifier', 'csrf_required', ['accessor'], 0),) literals=[]
quoted-method node_check=0 properties=((11, 1, 'string', 'csrf_required', ['method'], 0),) literals=[(1, 'csrf_required')]
client_literals shorthand []
unused_exceptions shorthand [{'file': 'src/smi_review/static/client/probe.mjs', 'literal': 'csrf_required', 'reason': 'synthetic literal exception'}]
client_literals method []
unused_exceptions method [{'file': 'src/smi_review/static/client/probe.mjs', 'literal': 'csrf_required', 'reason': 'synthetic literal exception'}]
client_literals getter []
unused_exceptions getter [{'file': 'src/smi_review/static/client/probe.mjs', 'literal': 'csrf_required', 'reason': 'synthetic literal exception'}]
client_literals setter []
unused_exceptions setter [{'file': 'src/smi_review/static/client/probe.mjs', 'literal': 'csrf_required', 'reason': 'synthetic literal exception'}]
real_tree [] [] []
```

Expected `client_literals` for each case is one `src/smi_review/static/client/probe.mjs:1: client literal 'csrf_required' of the API registry` finding; expected `unused_exceptions` with its matching entry is `[]`.

All instances found: shorthand, ordinary method, async method, generator method, getter and setter keys, through the same `_literals` filter. A computed identifier control stays excluded; a quoted-method control is detected. The affected sibling APIs are `js_literals`, `client_literals` and `unused_exceptions`. No change to the separate emission-slot exclusion of functions/accessors is requested.

New evidence relative to prior decisions: none of the fixed decisions or closed rows exempts these unquoted key spellings. The examples are new covered property forms; they do not change the accepted escaped-key, quoted-key or nonleaf value rules.

## Probe list and other results

- `L1-probe.py` / `L1-probe.stdout`: syntax facts, all key forms above, public literal and exception scans, real-tree `clause_a`, `client_literals`, `unused_exceptions` (all three real-tree outputs `[]`).
- `L1-plugin.py` / `L1-plugin.stdout`: plain locked Acorn vs plugin, both failing keyword siblings, ordinary-dot controls, `node --check` for every source, and pre-correction results obtained only with `git show`.
- `L1-coverage.py` / `L1-coverage.stdout`: 81 parsed slot cases across all three keys, covering numeric/exponent/update/regex operands, nested/grouped concatenations, conditional/logical/nullish leaves, subtraction/shift/bitwise/comparison exclusions, call/subscript/member/array/object/arrow/assignment/unary exclusions and nested/plain templates; all 81 match the contract. Six Python `+`/`%` string/f-string-chain sibling cases pass.
- The coverage probe checks 46 keyword/reserved-name optional members, all Node-valid: 44 pass and `function`/`class` reproduce candidate 1. R159 string/property facts inside substitutions pass.
- Fail-closed probes pass for rejected `const = ;`, rejected ES2022 `/a/v`, missing Node, missing Acorn, Acorn 8.14.0 and a missing script. The missing/other-version package errors contain `npm ci --prefix tools --ignore-scripts`.
- Batch/stack probes: 1,000 files preserve every expected slot; template depths 3,000 and 16,000 each give exactly one runtime-build leaf. No timing claim is made.
- Read `docs/development.md` changes against AC16 and constraints 48–49: parser/version/install/script/precedence/leaf behavior are documented. Its broad property statement also supports candidate 2; no separate doc-only defect is reported.
- Read the staged shared-check record and complete suite stdout: only the expected protected/helper guard diagnostics; recorded full suite `4098 passed`. No full-suite rerun and no separate speculative or source-text-only test finding.
