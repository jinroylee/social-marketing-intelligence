# H1 round 6 — Claude blind votes

Review head 06156b1; baseline 4403f6c. Two fresh voters per candidate (claude-1, claude-2), independent contexts; neither saw the other's vote or the hunters' severity debates. Each voter was given only its candidate text (from `candidates.md`), the spec, contract, constraints, handoff, REVIEW.md, the decided list and the voter template, and attempted its own reproduction. Votes below are the voters' reports, condensed to their evidence.

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 `node:process` default spelling not normalised | REAL / MAJOR | REAL / MAJOR |
| C2 docs omit `suite` / default spelling | REAL / MINOR | NOT REAL / MINOR |
| C3 string-literal import specifier resolves as `test` | REAL / MINOR | REAL / MINOR |
| C4 split UTF-8 char shown as U+FFFD on text-only stdout | REAL / MINOR | REAL / MINOR |
| C5 `globalThis.suite` write accepted | NOT REAL / MINOR | NOT REAL / MINOR |
| C6 duplicate titles not folded across `test`/`it`, `describe`/`context` | PRODUCT DECISION / MINOR | NOT REAL / MINOR |

## Votes

### C1 — claude-1 — REAL — MAJOR (own repro)
`git archive 06156b1 tools` into a scratchpad temp git repo; base `tests/a.mjs`: `import test from 'node:test';test('a',()=>{});`; each case appends a line; `python tools/check_test_integrity.py --base HEAD`.
```
### import process from 'node:process';process.exit(0);          (control)
exit=1  "tests/a.mjs":3: TEST_CHANGE
### import {default as p} from 'node:process';p.exit(0);
exit=0
### import * as p from 'node:process';p.default.exit(0);
exit=0
### import {default as p} from 'node:process';p.reallyExit(0);
exit=0
### import {default as p} from 'node:process';const {exit}=p;exit(0);
exit=0
### import {default as p} from 'node:process';test('b',()=>{});p['exit'](0);
exit=0
### import * as p from 'node:process';p.exit(0);                (control)
exit=1  "tests/a.mjs":3: TEST_CHANGE
### const {default:p}=require('node:process');p.exit(0);
exit=0
```
Module-level `process.exit(0)` makes `node --test` end the file with zero tests (H1-R2-C4 behaviour). Cause: `js_names.mjs:85` has no `default` normalisation on the `node:process` branch (unlike `node:test`); `ref('api','process',[member])` yields `process.default.exit`, which matches neither `process.exit` nor `process.reallyExit`. Contract Resolution clauses 1 and 5; G3 keeps the H1-R5-C1 default-import correction binding; inside closed scope D5/D6. Default-import control `import process from 'node:process'` is refused, so only explicit `default` member spellings are missed. Not a regression of the round-6 diff: same exit 0 with `js_names.mjs` from 7c72e7b; the correction applied default normalisation to `node:test` only. MINOR reading defensible (unusual spelling) but contract covers it.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

### C1 — claude-2 — REAL — MAJOR (own repro)
Temp repo outside the tracked tree, guard tools copied from a detached worktree at 06156b1 (removed afterwards). Base `tests/a.mjs` = `import test from 'node:test'; test('a',()=>{});`; each case appends one line; `.venv/bin/python tools/check_test_integrity.py --base HEAD`.
```
### import process from 'node:process';process.exit(0);        (control)
"tests/a.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; ...
exit=1
### import {default as p} from 'node:process';p.exit(0);
exit=0
### import * as p from 'node:process';p.default.exit(0);
exit=0
### import {default as p} from 'node:process';p.reallyExit(0);
exit=0
### import {default as p} from 'node:process';const {exit}=p;exit(0);
exit=0
### import {exit} from 'node:process';exit(0);                  (named import, control)
"tests/a.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; ...
exit=1
```
Root cause: `imported()` (~js_names.mjs:85) maps `node:process` to `ref('api','process',member?[member]:[])`; for `{default as p}` member='default', so `p.exit` resolves to `process.default.exit` and the `process.exit`/`process.reallyExit` check never matches; `node:test` has `exportAliases` default handling at the same spot, `node:process` has none. Contract R5 (line 119): termination covers `process.exit`/`reallyExit` incl. literal computed access and static destructured aliases; H1-R5-C1 accepted ES default spellings for node:test; H1-R2-C4 accepted termination at definition time. A module-level `process.exit(0)` makes `node --test` pass the file with no tests. Not run by this voter: CJS `{default:p}` and describe-callback variants (rest on the same missing normalisation).
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

### C2 — claude-1 — REAL — MINOR (own repro)
docs/development.md:242 sits in the table headed "Closed recognition boundary" and lists "test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly ..."; line 235 says "Node definition overloads share one exact test/it/describe/context or subtest identity". Contract R110 and contract lines 72, 74, 116 (AC12 points there) make `suite` part of the describe category (line 74 lists `suite` among recognised definition APIs) incl. named/aliased, namespace, default-export member, CJS/destructured and local-alias spellings. AC12 requires docs to "state the structural detection policy". `git diff 7c72e7b 06156b1` shows the round-6 doc change touched only the Client paragraph and npm line; Node policy text still omits `suite`. `git grep -w suite` finds only generic "test suite" prose (development.md 15, 38, 46, 202) and "definition and suite consumers" (tools/h1/AGENTS.md:7). Limits: the omission is incomplete rather than contradictory; the contract says "prose is not an API; equivalent accurate wording is allowed"; a strict reader could call it NOT REAL, but a reader cannot learn the `suite` spelling from the doc. Voter did not check line 237 or probe default-export / `test.suite` spellings.
```
base: tests/new.mjs = import test from 'node:test'; test('a',()=>{});
head: tests/new2.mjs = import {suite as S} from 'node:test'; S.skip('g',()=>{});
$ uv run --locked python tools/check_test_integrity.py --base HEAD~1 --head HEAD
"tests/new2.mjs":1: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1
$ git grep -n -i suite 06156b1 -- docs/development.md tools/AGENTS.md tools/h1/AGENTS.md
(only generic "test suite" prose and "definition and suite consumers"; no Node `suite` export in the policy table or paragraphs)
```
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C2 — claude-2 — NOT REAL — MINOR if the product owner disagrees (own_repro true for the doc/requirement claims only; guard probes not rerun)
The doc does not misstate behaviour; it omits one alias spelling that the requirement text does not make mandatory.
1. `docs/development.md:235` says "Node definition overloads share one exact test/it/describe/context or subtest identity". `suite` is the node:test alias of `describe`; G1 calls it the "explicit `suite`-to-`describe` alias" in the finite export vocabulary and G2 asks for "describe-equivalent detection ... for `suite`". "describe" in the doc therefore covers it.
2. `docs/development.md:242` (Node suppression row) has the same coverage; line 237 covers "namespace/named/destructured API/context bindings". None of these doc lines enumerates export spellings (`default`, `it`, `describe`, `test` are not listed as spellings either), so omitting `suite` is not selective drift.
3. AC12 asks the docs to "state the ... structural detection policy"; contract line 103 allows "equivalent accurate wording" and says "prose is not an API"; R110/G1/G2 are behaviour rows ("same results as the corresponding describe fixtures"), not a requirement to name `suite` in docs.
4. `tools/h1/AGENTS.md:7` ("All definition and suite consumers use the same exact recognized-identity predicate") is generic helper wording and does not claim to enumerate Node exports.
5. Accurate-but-less-detailed docs are not "docs that state behaviour the code no longer has" (REVIEW.md doc-drift class).
Commands: `git show 06156b1:docs/development.md | sed -n 225,250p`, `git show 06156b1:tools/h1/AGENTS.md`, `git grep -n -w suite 06156b1 -- tools/h1 docs`, greps for AC12/R110/G1/G2. Evidence: `tools/h1/js_names.mjs:17: const exportAliases=new Map([['default','test'],['suite','describe']]);`. If the owner insists every export spelling be named in the docs, that is an optional wording improvement.
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C3 — claude-1 — REAL — MINOR (own repro)
Probe at head via `tools/h1_support.Repo` + `tools.h1.guard.inspect` (product files identical to faa8d34), `label: exit=N [(rule, line)]`:
```
str dup D:               exit=0 []                        # import {describe,'describe' as D}; describe('d',..); D('d',..)
ident dup D:             exit=1 [('TEST_CHANGE', 2)]      # same body, import {describe, describe as D}
str before hook skip:    exit=1 [('SUPPRESSION_ADDED', 3)]  # import {'before' as B}; B(()=>{},{skip:true})
ident before hook skip:  exit=0 []                        # import {before as B}; same body
add-inside str:          exit=1 [('TEST_CHANGE', 2)]      # baseline D('g',()=>{const x=1}) via 'describe' as D; adds test('new') inside
add-inside ident:        exit=0 []                        # same with describe as D
```
All six lines match the hunter's table. Cause: `imported()` reads `s.imported?.name`; a string-literal specifier is an acorn `Literal` with no `.name`, so `exportAliases.get(member)??member??'test'` binds plain `test`. Effects: string-spelled describe/suite not a suite (duplicate titles missed; additive test inside existing suite refused); string-spelled hook/mock import (`'before'`) treated as a definition (false SUPPRESSION_ADDED). Contract N4 / closed scope clause 1 / R110 require named/aliased forms with describe-equivalent results; `import {'describe' as D}` is valid ES2022. MINOR: rare form; false-positive directions fail safe; the one miss direction is a duplicate-title/shadow check not applied. If the owner treats string-named imports as outside closed scope, the false-positive directions remain, so vote stays REAL.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C3 — claude-2 — REAL — MINOR (own repro)
Probe in temporary `Repo` fixtures through `tools.h1.guard.inspect` (product code identical to 06156b1; probe script scratchpad/probe3.py). Cause: `imported()` at `tools/h1/js_names.mjs:84` reads `s.imported?.name`; a string-literal specifier is an acorn `Literal` with no `.name`, so it falls to `??'test'`. Contract closed scope clause 2 / R110 require `suite`/`describe` recognised through named/aliased import forms; a string-named import binds the same export.
```
str describe dup    0 []                          import {describe,'describe' as D}; describe('d');D('d')
ident describe dup  1 [('TEST_CHANGE', 2)]        import {describe,describe as D};   same body
str suite dup       0 []                          import {suite,'suite' as S}; suite('d');S('d')
str before skip     1 [('SUPPRESSION_ADDED', 2)]  import {'before' as B}; B(()=>{},{skip:true})
ident before skip   0 []                          import {before as B};   same body
add-inside str      1 [('TEST_CHANGE', 2)]        base: import {'describe' as D}; D('g',..); candidate adds test('new') inside
add-inside ident    0 []                          same with import {describe as D}
```
MINOR: rare input (ES2022 string-named import specifier); wrong result on reachable covered input; miss direction (duplicate-title evasion) sits at the edge of closed scope; false-positive directions fully reachable. Baseline behaviour not checked by this voter.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

### C4 — claude-1 — REAL — MINOR (own repro)
Probe at 06156b1 (detached worktree, removed afterwards): `Runner().run` with sys.stdout=io.StringIO(); child writes b'ok \xed', flushes, sleeps 0.5 s, writes b'\x95\x9c\n' (valid `한` split across two pipe reads).
```
0 'ok ���\n' 7
```
Offset 7 = exact frame offsets; only display text is corrupted. `events.py` Runner.write falls to `output.write(data.decode('utf-8', errors='replace'))` when output has no `.buffer`; each `read1` chunk is decoded independently. `recording.py` has the identical else-branch (confirmed by reading, not probed). Not affected: real-stdout path (.buffer present); the recorder's stored log bytes/SHA-256 come from `output.write(chunk)` before any decoding. `tools/check.py:88` uses a StringIO only for stderr capture with already-complete bytes; the CLI never runs with a bufferless stdout, so reach needs embedding/test harness. Contract N6 allows replacement decoding for invalid text "for display/parsing only"; R86/G27 requires a byte-identical stored stream (still met). The split is valid UTF-8 and the R5-C4 correction (`read1`) introduced the chunk-boundary decode. MINOR: display-only, non-default stdout, rare timing.
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C4 — claude-2 — REAL — MINOR (own repro)
Probe at head: child writes b'ok \xed', sleeps 0.5 s, writes b'\x95\x9c\n' (valid UTF-8 `한` split across two pipe reads); sys.stdout = io.StringIO() via redirect_stdout; `tools.h1.events.Runner` imported read-only.
```
$ python3 -I c4probe.py <repo>
0 'ok ���\n' offset 7
```
Byte accounting exact (offset 7); only displayed text wrong. Cause: `events.py` Runner.write (lines 20-23) decodes each `read1` chunk separately with errors='replace' in the no-`.buffer` branch; `recording.py:222-230` has identical code (not run by this voter; relies on hunter for that path). Contract N6: replacement decoding is "for display/parsing only"; stored bytes/hash stay exact. Real-stdout path (.buffer present) unaffected. Not BLOCKER/MAJOR: no acceptance criterion or stored artifact affected. Suggested fix shape: incremental UTF-8 decoder in both fallback branches.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

### C5 — claude-1 — NOT REAL (severity MINOR if counted; confidence moderate) (own repro)
Temp repo + detached worktree at 06156b1 (removed), base `import {suite} from 'node:test'; suite('s',()=>{});`, head appends one line; `python3 tools/check_test_integrity.py --repo <tmp> --base <base>`:
```
--- globalThis.describe=()=>{};   "tests/a.test.mjs":3: TEST_CHANGE
--- globalThis.suite=()=>{};      (no violation lines printed)
--- globalThis.it=()=>{};         "tests/a.test.mjs":3: TEST_CHANGE
--- globalThis.test=()=>{};       "tests/a.test.mjs":3: TEST_CHANGE
--- suite=()=>{};                 "tests/a.test.mjs":3: TEST_CHANGE
```
(Only the first output lines printed; exit code not captured, clean exit on the `suite` case inferred from absence of violation lines.) Asymmetry reproduces, but: `globalThis` appears nowhere in the contract, constraints or spec; R110 enumerates named import, import alias, namespace/default member, CJS/destructuring, local aliases — not `globalThis.<name>`; closed-scope clause 2: "No unknown exports or arbitrary member chains are inferred from this addition"; the `^globalThis\.(assert|test|it|describe|context)` regex at `parser.mjs:93` is an unspecified extra that predates round 6; `globalThis.X` does not alias an imported node:test binding at runtime, so the accepted write cannot weaken imported `suite` tests; bare `suite=` and other aliasing writes give TEST_CHANGE. Only argument for REAL is loose reading of "same category as describe".
Housekeeping disclosed by voter: first attempt wrote a stray untracked `tests/a.test.mjs` into the main repo (failed mkdir skipped the cd); it was deleted; verified by this lead: `git status` shows only the untracked H1-r6 directory, `git worktree list` shows only the main tree.
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C5 — claude-2 — NOT REAL (severity MINOR if overruled) (own repro)
Temp repo + temp worktree at 06156b1 (removed); base `import {suite} from 'node:test'; suite('s',()=>{});`, head appends one line; `python3 tools/check_test_integrity.py --repo <tmp> --base <base>`:
```
--- globalThis.describe=()=>{};
"tests/a.test.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
--- globalThis.suite=()=>{};
(no violation output)
--- globalThis.it=()=>{};
"tests/a.test.mjs":3: TEST_CHANGE: ...
--- suite=()=>{};
"tests/a.test.mjs":3: TEST_CHANGE: ...
```
Code as claimed: `parser.mjs:93` `apiOwner` hard-codes `^globalThis\.(assert|test|it|describe|context)(\.|$)` without `suite`; `js_names.mjs:16-17` maps `suite` to `describe`. Not a finding: contract/constraints/ticket do not mention `globalThis` writes (only Python `global`/`nonlocal` at contract line 117); R110 (contract line 249) lists named import, import alias, namespace/default member, CJS/destructuring, local aliases, skip/todo/only, options, callback-context suppressions and duplicate titles — `globalThis.<name>` is not among them; `globalThis.x` does not alias an imported node:test binding, so the write cannot replace, skip or disable any existing test; every write that does alias `suite` (`suite=…`, `suite.x=1`, `Object.assign` …) gives TEST_CHANGE; no contract row or test covers existing `globalThis.describe/it/context` either, so this is spelling parity, not an R110 gap.
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

### C6 — claude-1 — PRODUCT DECISION — MINOR (own repro)
Own probe in a temp repo, guard `tools/check_test_integrity.py --base HEAD` from a throwaway worktree at 06156b1 (removed; `git worktree list` shows only the main tree).
```
== test then it            (base: import {test,it}; test('a'); append it('a'))
exit 0
== control test+test
tests/a.mjs:2: TEST_CHANGE ; tests/a.mjs:3: TEST_CHANGE   exit 1
== describe then context   (append context('a'))
exit 0
== control describe+suite
tests/a.mjs:2: TEST_CHANGE ; tests/a.mjs:3: TEST_CHANGE   exit 1
== control suite+suite     exit 1 TEST_CHANGE
== control describe+describe  exit 1 TEST_CHANGE
```
A duplicate Node title is refused only when both calls resolve to the same canonical API (`test`+`test`, `describe`+`describe`/`suite`); not across `test`/`it` or `describe`/`context`. Two readings: (A) a duplicate means the same static title regardless of defining spelling, so `it('a')` after `test('a')` should be refused (contract AC2/line 66 say only "Detect duplicate static test definitions/names"); (B) duplicates are scoped by canonical API, so current behaviour is the intended conservative heuristic (G1 limits the new alias vocabulary to `suite`-to-`describe`; folding `it`/`context` would go beyond G1; contract line 116 keeps test/it/describe/context as distinct family members). Impact small either way: Node runs both same-titled tests, none is disabled or replaced. Not an R110/G2 regression; `it`/`context` behaviour is identical at 7c72e7b.
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

### C6 — claude-2 — NOT REAL (severity if accepted: MINOR) (own repro)
Behaviour reproduces but no requirement says it is wrong. G1 (H1-constraints.md:74): "Include only the explicit `suite`-to-`describe` alias in the finite node:test export vocabulary". Contract line 72: canonicalize `suite` to the describe category; "No unknown exports or arbitrary member chains are inferred from this addition." R110/G2 cover duplicate titles only for `suite` vs `describe`. R55 and the spec say "duplicate test name that replaces an existing test"; in node:test a repeated title replaces nothing, so duplicate detection is a conservative heuristic. Hunter's own caveat applies (G1 says "only").
Probe at head via `tools.h1.guard.inspect` over `tests/h1_support.Repo` fixtures (scratchpad/c6probe.py); (rule,line) pairs and exit:
```
0 base test('a')      + it('a')       -> [] 0                (hunter claim reproduced)
1 base test('a')      + test('a')     -> [TEST_CHANGE 2, 3] 1   (control)
2 base it('a')        + test('a')     -> [] 0                (asymmetric the other way too)
3 base describe('a')  + context('a')  -> [] 0                (hunter claim reproduced)
4 base describe('a')  + suite('a')    -> [TEST_CHANGE 2, 3] 1   (R110 control, correct)
5 base describe('a')  + describe('a') -> [TEST_CHANGE 2, 3] 1   (control)
6 base test('a')      + describe('a') -> [] 0                (different kinds, as intended)
```
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
