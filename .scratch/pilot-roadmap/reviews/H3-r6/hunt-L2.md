# L2 hostile-input findings — H3 round 6

Reviewed pinned HEAD `a1de6144ca27bb4d38827274e531be6e6246f869`, the correction diff from `ad742d8`, and the complete two scanner helpers. Read the authorized spec, contract, constraints, fixed decisions, neutral summaries, check record and staged full-suite stdout. No database test, provider call or full-suite rerun was used. The worktree was not modified.

The reader tree has no installed Acorn package; its initial missing-package failure was correct. For successful-parser probes only, `tools/package.json` and `tools/package-lock.json` were copied into `OUT/L2-tools`, installed there with `npm ci --ignore-scripts`, and the imported scanner's `JS_TOOLS` was pointed to that scratch installation. The Python helper and Node script under test remain the files at pinned HEAD.

## H3-R6-L2-1 — The optional-keyword plugin rejects valid optional `class` / `function` member access

- Class: `hostile-input`, `behaviour-change`; correction defect and regression.
- Severity: **BLOCKER** — the replacement rejects covered, valid client text that both plain locked Acorn and the previous reader accept.
- File:line: `tests/h3_js_scan.mjs:131` (the unconditional keyword interception/early return at lines 131–133); consumed by `tests/h3_registry_scan.py:455`, `:490`, `:558` and `:569`.
- Expected: constraint 49 permits a plugin that **only** changes slash handling after `?.<keyword>`; constraint 48 requires the locked Acorn reader; R155 preserves earlier client behavior. AC12/AC13 require the line-2 unregistered slot and line-3 literal below to be reported. `obj?.class` and `obj?.function`, without a slash, are accepted by plain locked Acorn, so rejecting them changes behavior outside the authorized plugin exception.
- Actual: the plugin suppresses Acorn's keyword context update for `class` and `function`. Acorn's `parseIdentNode` still pops their context unless the preceding token was exactly the one-character `.`. Following `?.`, this pops the outer context instead. At top level the reader throws a `TypeError`; in a template substitution it reports a syntax rejection of valid text. The whole scan fails before producing findings.
- Reachability: synthetic ECMAScript module text, legal in every checked client module; not currently present in the six real scanned client files (`git grep` for `\?\.(class|function)` returned no match). Every reproducer in the focused keyword probe has `node --check=0`. This is not a request to change constraint 49; it is new evidence that its implementation changes unrelated accepted text.
- PRE-EXISTING: **no** at ticket baseline `fb3552c` (the scanner file does not exist there). It is a regression from `ad742d8`, demonstrated below.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L2-keyword-probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L2-consumer-probe.py
```

Literal output from the keyword probe (representative failure/control rows):

```text
obj?.class | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
obj?.class / 2 | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
`x${obj?.class}` | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:22)
obj.class | node-check=0 | plain-Acorn=parsed | HEAD=slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
obj?.function | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
obj?.function / 2 | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
`x${obj?.function}` | node-check=0 | plain-Acorn=parsed | HEAD=JavaScriptReadError: api.mjs: Acorn rejects the ECMAScript 2022 module text: Unexpected token (1:25)
```

Literal output from the consumer probe for one keyword; `function` has the identical consumer results:

```text
source='const v=obj?.class;\nconst e={code:"gone_code"};\nconst s="csrf_required";'
node --check=0
ad742d8 slots=[(2, 'code', 'gone_code')] literals=[(3, 'csrf_required')]
HEAD clause_a=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
HEAD client_literals=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
HEAD unused_exceptions=JavaScriptReadError: h3_js_scan.mjs failed with exit 1: TypeError: Cannot read properties of undefined (reading 'override')
fb3552c scanner absent=True
```

All instances found: optional access to the two Acorn context-pushing keywords `class` and `function`, as direct values, before division, and inside template substitutions. Dot-access controls and grouping/call controls remain accepted. The same single plugin affects `js_facts`, `js_literals`, `client_error_slots`, `clause_a`, `client_literals` and `unused_exceptions`; there is no separate sibling implementation. The 35-keyword sweep found no additional keyword failure.

## H3-R6-L2-2 — The literal reader excludes unquoted method, accessor and shorthand keys

- Class: `hostile-input`, `registry-drift`; incomplete AC12 literal detection.
- Severity: **MAJOR** — an explicitly covered unquoted key can bypass the agreement check.
- File:line: `tests/h3_registry_scan.py:476` (the `NOT_INIT` filter shared with slot recognition; definition at `:421`).
- Expected: AC12 and constraint 38 explicitly classify an **unquoted object key** equal to an API error code, retry kind or next-action value as a literal. They do not limit this to colon-valued properties. Thus an unquoted `csrf_required` key of an object method, getter, setter or shorthand property must be detected, just as the quoted equivalent is. Excluding these forms as *emission slots* does not exclude their keys from AC12.
- Actual: `_literals` rejects every identifier key flagged `shorthand`, `method` or `accessor`, although `h3_js_scan.mjs` correctly emits those key facts. Consequently `client_literals` returns `[]`; `unused_exceptions` also calls a matching exception unused. Quoting the exact same key makes detection work.
- Reachability: synthetic valid object literals that can occur in checked client files, for example an error-handler object keyed by a registry code. All nine forms in the focused probe pass `node --check`. No claim is made that these forbidden keys currently exist in the real client files; the real-tree scan is clean.
- PRE-EXISTING: **no** at ticket baseline `fb3552c` because the scanner is absent. The old `ad742d8` reader also missed these forms; this is an inherited contract violation in the replacement, not a regression. It is not a decided behavior listed in the brief.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L2-property-key-probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/89f694545e7a4d43bb852fb9f8e94db8/dispatches/H3-r6-review/L2-key-siblings-probe.py
```

The focused probe writes each form to a synthetic `api.mjs` with real copied registry definitions, calls the real `client_literals` and `unused_exceptions`, and prints:

```text
csrf_required: fn | node-check=0 | literals=["src/smi_review/static/client/api.mjs:1: client literal 'csrf_required' of the API registry"] | unused=False
csrf_required() {} | node-check=0 | literals=[] | unused=True
'csrf_required'() {} | node-check=0 | literals=["src/smi_review/static/client/api.mjs:1: client literal 'csrf_required' of the API registry"] | unused=False
get csrf_required() {return 1} | node-check=0 | literals=[] | unused=True
get 'csrf_required'() {return 1} | node-check=0 | literals=["src/smi_review/static/client/api.mjs:1: client literal 'csrf_required' of the API registry"] | unused=False
set csrf_required(x) {} | node-check=0 | literals=[] | unused=True
set 'csrf_required'(x) {} | node-check=0 | literals=["src/smi_review/static/client/api.mjs:1: client literal 'csrf_required' of the API registry"] | unused=False
csrf_required | node-check=0 | literals=[] | unused=True
csrf_required_extra() {} | node-check=0 | literals=[] | unused=True
```

All instances found: all four key forms for every API-registry value that is a legal unquoted identifier. Literal output of the sibling sweep:

```text
identifier-valued registered codes=['configuration_required', 'configure', 'conflict', 'csrf_required', 'inspect', 'invalid_request', 'not_found', 'reconcile', 'response_too_large', 'unavailable']
unquoted key variants=40 missed=40
```

The single `_literals` site serves `js_literals`, `client_literals` and `unused_exceptions` for all six scanned client files. Hyphenated values cannot be unquoted identifier keys. Computed keys are not part of this candidate; quoted strings continue to be detected. No change to the exclusion of methods/accessors/shorthands as AC13 emission slots is requested.

## Probe coverage and negative results

- `L2-probe.py`: 212 explicit cases; two reader errors, both captured by L2-1, and no other mismatch. Text cases cover adjacent CJK/Latin and particles in both directions, prefix/suffix fragments, NFC/NFD accents, full-width forms, case variants and case-folding examples, empty/whitespace/punctuation/emoji, and negation/exclusion strings. Registry matching remains exact, with no fragment false match. Escaped quoted/template literals and escaped slot keys are decoded correctly.
- Same probe: all three slot keys across concatenation, logical/nullish/conditional, subtraction/update/scientific/regex operands, nested/grouped forms, assignment/unary/arrow/comparison/sequence/call/member/array/object exclusions; object-pattern/label/method controls; properties inside template substitutions; CR/LF/CRLF/U+2028/U+2029 lines. The full keyword sweep includes `.` and `?.`.
- Same probe: 5,000-digit integer and bigint; a 1,048,614-character mixed CJK/Latin source; 10,000-deep templates, logical expressions, conditionals and concatenations; and a 1,000-file batch. Each produced the expected slot/literal facts. Three rejected files in multi-file batches raised errors naming the rejected file rather than returning partial/empty success.
- `L2-more-hostility-probe.py`: negative 5,000-digit integers/bigints, `1e400`/`-1e400`, lone high/low surrogates, astral emoji, U+202E and NUL escaped string values; facts preserved exact string values and numeric sources passed `node --check`.
- `L2-failclosed-probe.py`: missing Node, missing locked package, other-version package, missing Node script, and rejected sources named with a 5,004-character path, `..`, NFC/NFD CJK/Latin and a newline. All raised `JavaScriptReadError`; missing package/version named the install command, and error file names were retained exactly.
- `L2-keyword-probe.py` and `L2-consumer-probe.py`: L2-1 plain-Acorn comparison, real scanner consumer entry points, `node --check`, pre-correction behavior via `git show`, baseline absence via `git show`, and real-file occurrence search.
- `L2-property-key-probe.py` and `L2-key-siblings-probe.py`: L2-2 both quoting directions, normal property and fragment controls, all four affected property flags and all ten identifier-valued registry strings.
- With the scratch locked parser installed, real `clause_a()`, `client_literals()` and `unused_exceptions()` each returned `[]`. No unsupported timing claim is made. CLI abbreviation handling is not changed by this correction and no CLI flag parser is present in these two reader helpers.
- Final `git status --porcelain=v1 --untracked-files=no` was empty. Full-suite evidence was read from the authorized staged stdout (`4098 passed`); the suite was not rerun.

All probe scripts and literal stdout files are `OUT/L2-*`; no other hunter/plan-gate/voter artifacts were opened.
