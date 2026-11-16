# H1 round 5 — blind Claude votes

Review head `7c72e7b`, baseline `4403f6c`, regression reference `aca807d`. Two fresh voters per candidate (`claude-1`, `claude-2`); each saw only the candidate text (hunter severity debates removed), the inputs and `harness/templates/voter.md`, and reproduced independently. Candidate text: `candidates.md`.

## Summary
| Candidate | claude-1 | claude-2 | own_repro |
|---|---|---|---|
| C1 test-definition set drops `suite` / ES `default` spellings | REAL MAJOR | REAL MINOR | true / true |
| C2 duplicate zero-substitution template titles not registered | REAL MINOR | REAL MINOR | true / true |
| C3 `docs/development.md:190` "without … npm dependencies" | REAL MINOR | REAL MINOR | true / true |
| C4 `read(65536)` withholds child output | REAL MINOR | REAL MINOR | true / true |

All 8 votes are REAL; no NOT REAL, no PRODUCT DECISION. Only C1 has a severity split (MAJOR vs MINOR).

## C1
**claude-1 — REAL, MAJOR (own repro).** The `default` spelling is clearly covered by the contract (clause 1 "named/destructured bindings of recognized APIs", R108 "supported named/default/namespace/CJS API imports", AC3/R101; R109 only asks mock exclusion). `suite` is a regression from `aca807d` not literally in the four-name list, so a stricter reader could rate it MINOR. Cause: `imported()` in `js_names.mjs` maps `{default as T}` to member `['default']` while `import T from` maps to `['test']`; the correction's `definitions = new Set(['test','it','describe','context'])` rejects `default` and `suite` — a second, inconsistent resolution of the same binding. Fail-open.
```
case                                        NEW (7c72e7b)  OLD (aca807d)
import {default as T}; T('c',{skip:true},fn)    0 []     1 [SUPPRESSION_ADDED]
import {default as T}; T.skip('c',fn)           0 []     1 [SUPPRESSION_ADDED]
import * as nt; nt.default('c',{skip:true},fn)  0 []     1 [SUPPRESSION_ADDED]
import * as nt; nt.default.skip('c',fn)         0 []     1 [SUPPRESSION_ADDED]
import {suite}; suite('c',{skip:true},fn)       0 []     1 [SUPPRESSION_ADDED]
import {suite}; suite.skip('c',fn)              0 []     1 [SUPPRESSION_ADDED]
const {suite}=require('node:test'); suite('c',{skip:true},fn)  0 []  1 [SUPPRESSION_ADDED]
controls (same at both, exit 1): import T from 'node:test'; const T=require('node:test'); import {describe}
```

**claude-2 — REAL, MINOR (own repro).** Narrowed to the `default` spellings. Contract scope clause 2 / line 74 enumerate `test/it/describe/context`; `suite` is not listed, so not held to it (D5/D6: no new evasion mechanisms). Clause 1 / R108 "supported named/default/namespace/CJS API imports" cover `default`: `import T from` maps to `test`, `{default as T}` to `default`, so the same recognized API is guarded under one spelling and ignored under the other. R101 and Q02/B2 are bypassed; reachable but rare → MINOR. Tests (`test_h1_round4.py` STYLES) never use `{default as}`, `.default` or `suite`.
```
suite.skip('y',()=>{});  (import {suite})     HEAD: clean   OLD: SUPPRESSION_ADDED
suite('y',{skip:true},fn)                     HEAD: clean   OLD: SUPPRESSION_ADDED
import {default as T}; T('y',{skip:true},fn)  HEAD: clean   OLD: SUPPRESSION_ADDED
import * as nt; nt.default.skip('y',fn)       HEAD: clean   OLD: SUPPRESSION_ADDED
control test.skip('y',fn) / import {describe}; describe('y',{skip:true},fn)   both: SUPPRESSION_ADDED
Duplicate title, baseline `import {default as T}...T('a',()=>{assert.equal(1,1);})`, candidate appends T('a',()=>{}):
  HEAD: clean   OLD: TEST_CHANGE x2 (lines 3 and 4)
Control, same with `import T from 'node:test'`:  HEAD: TEST_CHANGE x2   OLD: TEST_CHANGE x2
```

## C2
**claude-1 — REAL, MINOR (own repro).** Hunter table reproduced exactly. Cause: `parser.mjs:125` records a test only for a string `Literal`; a zero-substitution template never reaches `result.tests`, so the duplicate rule (`syntax.py:334-338`) never sees it. At `aca807d` these were refused only accidentally (title misread as options, H1-R4-C1). AC2/N3 "static … names", closed-scope item 3, R55/R95. Weakest point: F2/R105 literally say "member strings" (a possible PRODUCT DECISION reading), judged less persuasive than AC2's "static names". Low practical harm (node:test runs same-named tests).
```
case                                  head 7c72e7b           aca807d
str dup test('d');test('d')           1 :3,:4 TEST_CHANGE    1 :3,:4 TEST_CHANGE
tmpl dup test(`d`);test(`d`)          0 []                   1 :3,:4 SUPPRESSION_ADDED
tmpl dup of existing test('k')        0 []                   1 :3 SUPPRESSION_ADDED
str dup of existing test('k')         1 :2,:3 TEST_CHANGE    1 :2,:3 TEST_CHANGE
new file n.mjs tmpl dup (2x)          0 []                   1 :2,:3 SUPPRESSION_ADDED
new file n.mjs str dup (2x)           1 :2,:3 TEST_CHANGE    1 :2,:3 TEST_CHANGE
interp `d${1}` dup / 'a'+'b' dup      0 []                   1 SUPPRESSION_ADDED (incidental)
```

**claude-2 — REAL, MINOR (own repro).** Same cause (`parser.mjs:125`). Base `import test from 'node:test'; test('k',()=>{});`:
```
str dup           test('d')x2             -> [(a.test.mjs,3,TEST_CHANGE),(a.test.mjs,4,TEST_CHANGE)]
tpl dup           test(`d`)x2             -> []
tpl dup existing  add test(`k`)           -> []
str dup existing  add test('k')           -> [(2,TEST_CHANGE),(3,TEST_CHANGE)]
tpl vs str dup    test(`d`); test('d')    -> []
tpl subst dup     test(`d${1}`)x2         -> []   (out of scope, N4)
concat dup        test('a'+'b')x2         -> []   (out of scope, N4)
```
Swapping `'` for a backtick turns a refused duplicate/replacement into exit 0. Counter-reading noted (F2/N4 name only "member" strings) but AC2 "static … names" judged decisive. aca807d comparison relied on the hunter.

## C3
**claude-1 — REAL, MINOR (own repro).** `docs/development.md:190` "CI installs the same version … without package-manager caching or npm dependencies" was true at baseline (workflow had no `npm` step) and is false after H1 added `npm ci --prefix tools --ignore-scripts` (checks.yml:42); the same file says the opposite at lines 7, 17, 212. Counter-reading (only the `setup-node` step installs none) is weak; the sentence describes CI as a whole. Lines 193–199 omission not separately reproduced (weaker; line 7 gives the prerequisite).
```
$ git grep -n "npm dependencies\|npm ci" 7c72e7b -- docs/development.md | cut -c1-140
7c72e7b:docs/development.md:7:npm ci --prefix tools --ignore-scripts
7c72e7b:docs/development.md:17:The [CI workflow] ... installs the tools-only parser with `npm ci ...`
7c72e7b:docs/development.md:190:The shared command now requires Node.js 22 or newer ... "without package-manager caching or npm dependencies."
7c72e7b:docs/development.md:212:Install the locked tools-only parser with `npm ci --prefix tools --ignore-scripts` after `uv sync --locked`.
$ git show 4403f6c:.github/workflows/checks.yml | grep -n "npm\|setup-node"
36:      - uses: actions/setup-node@949feb... # v7.1.0      (baseline: no npm step)
$ git show 7c72e7b:.github/workflows/checks.yml   -> line 42: - run: npm ci --prefix tools --ignore-scripts
```

**claude-2 — REAL, MINOR (own repro).** Same drift; CLAUDE.md "keep docs aligned", contract AC12, catalog C4 row R23. Only line 190 is clearly false; the command-block omission is a weaker secondary note. Line unchanged between 7c72e7b and HEAD.
```
$ git grep -n -o "without package-manager caching or npm dependencies" 7c72e7b -- docs/development.md
7c72e7b:docs/development.md:190:without package-manager caching or npm dependencies
$ git grep -n "npm ci" 7c72e7b -- .github/workflows/checks.yml
7c72e7b:.github/workflows/checks.yml:42:      - run: npm ci --prefix tools --ignore-scripts
$ git grep -c "npm" 4403f6c -- .github/workflows/checks.yml
(no output: no match at baseline)
```

## C4
**claude-1 — REAL, MINOR (own repro).** Subclassed `Runner`, timestamped each `write()`, child printing `line i` with flush at t=0..3 s. Cause `events.py:32-33` and `recording.py:222` `process.stdout.read(65536)` on a `BufferedReader` blocks until 64 KiB or EOF; recorder stacks a second delay. Baseline `check.py` used `subprocess.run(command, cwd=root, check=False)` with inherited stdio (live). Contract N6 "Stream log bytes", R86 "bounded-memory streaming". Not PRODUCT DECISION: baseline behaviour documented in code, nothing supersedes it. Kill case taken from the hunter. Final log/hash/counts complete on normal finish → MINOR.
```
[+4.0s] b'line 0\nline 1\nline 2\nline 3\n'
```

**claude-2 — REAL, MINOR (own repro).** Loaded `events.py` via `git show 7c72e7b:...` into a scratch dir and called `Runner(None).run(...)`. Piping itself is needed for framed offsets (A7, N6); only the blocking `read(65536)` is incidental (`read1()`/`os.read` would keep byte-exactness). Only reason to downgrade to PRODUCT DECISION is whether N6 "stream" binds latency; baseline live behaviour plus the REVIEW.md "existing callers" class tips it to REAL.
```
Probe 1 (child prints "line i" with flush at t=0,1,2,3 s):
[+4.0s] b'line 0\nline 1\nline 2\nline 3\n'
Probe 2 (child prints "progress i" every second for 30 s; runner killed with timeout -s KILL 5):
(nothing printed)   exit=137
```

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
