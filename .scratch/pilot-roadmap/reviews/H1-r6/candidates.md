# H1 round 6 — merged candidates (no votes in this file)

Review head 06156b1; ticket baseline 4403f6c; scope: correction diff 7c72e7b..06156b1 (excl. .scratch) plus accepted classes across 4403f6c..06156b1.
Hunt files: `hunt-L1.md`..`hunt-L4.md` in this directory (full probe lists and literal outputs there).
Raw hunter findings: 9 (L1: 2, L2: 3, L3: 2, L4: 2). Merged into 6 candidates; 0 dropped as decided (new evidence stated per candidate).

**PRE-EXISTING test.** `tools/h1/`, `tools/check_test_integrity.py`, `tools/check_record.py`, the Node suppression/definition rules and the `docs/development.md` guard text do not exist at 4403f6c (`git ls-tree -r --name-only 4403f6c -- tools/h1 tools/check_test_integrity.py tools/check_record.py` = 0 files). At 4403f6c `tools/check.py` ran children with `subprocess.run(command, cwd=root, check=False)` (no pipe reader). Every candidate below therefore is PRE-EXISTING = **no**. Where a defect is also present at the round-5 head 7c72e7b that is stated separately.

Summary table

| ID | Lens(es) | Tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1 | spec-intent / behaviour-change | MAJOR | no |
| C2 | L1, L2, L3, L4 | doc-drift | MINOR | no |
| C3 | L2 | text-unicode / hostile-input | MINOR | no |
| C4 | L2 (L3 noted, did not raise) | text-unicode, regression of the round-6 C4 correction | MINOR | no |
| C5 | L4 | registry-drift | MINOR | no |
| C6 | L3 | composition-order (low confidence) | MINOR | no (present at 7c72e7b) |

---

## C1 — ES `default` spelling of `node:process` is not normalised; `process.exit` through it is not guarded
- Lens: L1 (S06-RK-L1-1). Tags: spec-intent, behaviour-change. Proposed severity: MAJOR. PRE-EXISTING: no.
- File:line: `tools/h1/js_names.mjs:85` (`imported()` `node:process`/`process` branch is `ref('api','process',member?[member]:[])`; no `default` normalisation as added at line 84 for `node:test`). Consumer: `tools/h1/parser.mjs:~121` (`['process.exit','process.reallyExit'].includes(target)`).
- Expected: contract Resolution clauses 1 and 5 (termination/replacement incl. "literal computed access and static destructured aliases", through imported names / `as` aliases / namespace / destructured bindings); H1-R2-C4 and H1-R4-C3 (termination at definition time) accepted; H1-R5-C1 accepted that ES `default` / `{default as X}` / `ns.default` / `{default:X}` spellings of a recognised API must resolve like the canonical spelling.
- Actual: `process.exit(0)` through the ES-default spelling of `node:process` exits 0 (no diagnostic) while the canonical spelling is refused. A module-level `process.exit(0)` makes `node --test` pass the file with zero tests.
- Reproduction (verbatim from hunt-L1; temp repo, base `tests/a.mjs` = `import test from 'node:test';` + `test('a',()=>{});` committed; candidate appends the line; command `.venv/bin/python tools/check_test_integrity.py --base HEAD`):
```
### import process from 'node:process';process.exit(0);        (control, canonical spelling)
"tests/a.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1
### import {default as p} from 'node:process';p.exit(0);
exit=0
### import * as p from 'node:process';p.default.exit(0);
exit=0
### import {default as p} from 'node:process';p.reallyExit(0);
exit=0
### import {default as p} from 'node:process';const {exit}=p;exit(0);
exit=0
### import {default as p} from 'node:process';p['exit'](0);   (after an ordinary added test)
exit=0
### tests/b.cjs (new file): const test=require('node:test');test('a',()=>{});const {default:p}=require('node:process');p.exit(0);
exit=0
### tests/b.cjs control: ... const p=require('node:process');p.exit(0);
"tests/b.cjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
control exit=1
```
- All instances: `node:process` default spellings only (named `{default as p}`, namespace `p.default`, CJS `{default:p}`, and derived aliases / destructuring `{exit}=p` / literal computed members / `reallyExit`). Also the same call inside an added describe/context callback (H1-R4-C3 spelling). `node:assert` and `node:test` default spellings verified correct by L1.
- Decided-list status: sibling of H1-R5-C1 (covered only `node:test`) and of H1-R2-C4 / H1-R4-C3. New evidence: the `node:process` default spelling the round-6 correction did not reach. Inside the closed scope (an `as` alias of an imported name for an already-listed termination API).

## C2 — docs never name the `suite` export / default-export spelling in the closed recognition boundary
- Lenses: L1 (S06-RK-L1-2), L2 (S06-RK-L2-3), L3 (S6-RK-L3-1), L4 (H1-R6-L4-2). Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `docs/development.md:235` ("Node definition overloads share one exact test/it/describe/context or subtest identity") and `docs/development.md:242` (table row "Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly …"), table headed "Closed recognition boundary" at :240; also `tools/h1/AGENTS.md:7` and `tools/AGENTS.md` do not name the finite export aliases.
- Expected: AC12 (docs state the structural detection policy), N4/R110 and G1–G2 (the `node:test` export `suite`, and the default-export member spelling, are part of the recognised definition category).
- Actual: the round-6 doc edit touched only the Client paragraph and install block; `suite` and the default spelling appear nowhere in the Node policy text, though the code guards them. At 7c72e7b the doc was accurate (the same inputs exited 0), so the correction made it incomplete.
- Reproduction (verbatim from hunts):
```
$ git grep -n -w "suite" -- docs/development.md tools/AGENTS.md tools/h1/AGENTS.md
docs/development.md:15, :38, :46 (generic English "test suite"/"suite processes"); tools/h1/AGENTS.md:7 generic "definition and suite consumers"
$ sed -n 242p docs/development.md
| Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly, including literal computed members and destructured subtest callbacks |
probe (new file tests/new.mjs): import {suite as S} from 'node:test'; S.skip('g',()=>{});   -> head: [('SUPPRESSION_ADDED', 1)], exit 1 ; at 7c72e7b: [], exit 0
probe: import {suite as S} from 'node:test';S('a',{skip:true},()=>{});  -> exit 1 SUPPRESSION_ADDED
probe: import test from 'node:test'; test.suite('s',…) + test.suite.skip('b');  -> exit 1 SUPPRESSION_ADDED
```
- All instances: docs/development.md:235, :242 (and :237 resolution paragraph per L1); tools/h1/AGENTS.md:7. No other doc lists the Node definition set.
- Decided-list status: not decided (H1-R5-C3 was the npm statement, fixed). New: doc drift introduced by the R110 `suite` correction.

## C3 — string-literal import specifiers resolve as plain `test`
- Lens: L2 (S06-RK-L2-1). Tags: text-unicode, hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/h1/js_names.mjs:84` (`imported`): `exportAliases.get(member)??member??'test'` where `member = s.imported?.name`; an acorn `Literal` specifier has no `.name`, so the `??'test'` fallback applies. Line 84 changed in the correction diff.
- Expected: contract N4 / closed scope clause 2 / R110: `suite`, `describe`, `context` recognised through named/aliased import forms with describe-equivalent results; a string-named import binds the same export as the identifier spelling.
- Actual: the binding is treated as `test`: duplicate titles across spellings missed; an additive test inside an existing suite refused where the identifier spelling is allowed; a hook import (`'before'`) is classed as a test definition (false `SUPPRESSION_ADDED`).
- Reproduction (verbatim from hunt-L2; `label: exit=N [(rule, line)]`):
```
str-import describe dup w/ ident describe: exit=0 []        # import {describe, 'describe' as D} from 'node:test';describe('d',()=>{});D('d',()=>{});
ident describe dup ident: exit=1 [('TEST_CHANGE', 1)]       # import {describe, describe as D} ...  same body
str-import suite dup w/ suite: exit=0 []                    # import {suite, 'suite' as S} ...; suite('d',()=>{});S('d',()=>{});
str-import before as hook skip(true): exit=1 [('SUPPRESSION_ADDED', 1)]   # import {'before' as B}; B(()=>{},{skip:true});
ident-import before hook: exit=0 []                         # import {before as B};     B(()=>{},{skip:true});
add-inside str: exit=1 [('TEST_CHANGE', 2)]   # base: import {'describe' as D}...; D('g',()=>{ const x = 1; });  candidate adds test('new') inside the body
add-inside ident: exit=0 []                   # same with import {describe as D}
```
- All instances: every string-literal named import of `describe`/`suite`/`context` and of any non-definition export (`before`, `mock`-family). `import {'default' as T}` and `{'test'/'it' as X}` resolve correctly only by fallback. CJS destructuring uses `p.key.value` and is correct.
- Scope note (from hunter): the miss direction is a named-import form of the closed list; if the owner reads string-named imports as outside the closed scope only the false-positive directions remain. Not on the decided list.

## C4 — valid multi-byte character split across pipe reads is displayed as U+FFFD on the text-only stdout fallback (regression of the R5-C4 correction)
- Lens: L2 (S06-RK-L2-2); L3 probe 6 observed the same display-only effect and did not report it. Tag: text-unicode, regression. Proposed severity: MINOR. PRE-EXISTING: no (at 4403f6c there was no pipe reader; at 7c72e7b `read(65536)` filled the chunk so the split was rare).
- File:line: `tools/h1/events.py:32-35` with `Runner.write` (lines 20-23, `output.write(data.decode('utf-8', errors='replace'))`); `tools/h1/recording.py:222-230` (`else` branch `sys.stdout.write(chunk.decode('utf-8', errors='replace'))`). Both now read with `read1`.
- Expected: contract N6 / AC11: exact child bytes preserved; replacement decoding "for display/parsing only" for bytes that are really invalid. A valid Hangul character is valid text.
- Actual: with a `sys.stdout` that has no `.buffer` (embedding, `redirect_stdout(io.StringIO())`, wrappers) each chunk is decoded separately, so a character split across two reads is displayed as `���`. Stored log bytes and hash stay exact; the real-stdout path (`.buffer` present, raw bytes) is unaffected.
- Reproduction (verbatim from hunt-L2; child writes the first byte of `한`, sleeps 0.5 s, writes the rest):
```
head 06156b1  (Runner, sys.stdout=io.StringIO()):   0 'ok ���\n' bytes offset 7
7c72e7b                                              0 'ok 한\n' bytes offset 7
recording.record, sys.stdout=io.StringIO(), same child:
head: 'ok ���\n' RECORD_INVALID      stored log bytes b'ok \xed\x95\x9c\n'
7c72e7b: 'ok 한\n' RECORD_INVALID    stored log bytes b'ok \xed\x95\x9c\n'
```
(RECORD_INVALID there only because the fake `check.py` emits no stage frames.)
- All instances: `events.py` Runner path and `recording.py` fallback path (both).
- Decided-list status: H1-R5-C4 is the streaming-latency finding this correction addresses; the split-character display is new evidence introduced by the correction.

## C5 — `globalThis.suite` write is accepted; `globalThis.describe` is refused
- Lens: L4 (H1-R6-L4-1). Tag: registry-drift. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/h1/parser.mjs:93` (`apiOwner` regex `^globalThis\.(assert|test|it|describe|context)(\.|$)`) vs `tools/h1/js_names.mjs:16-17` (round 6 made `suite` a canonical describe export).
- Expected: contract R110 ("Same results as the corresponding describe fixtures"), N4 / closed-scope clause 2: the one hard-coded test-API name list consumed by the mutation detector should treat `suite` like `describe`.
- Actual: write to `globalThis.describe` is TEST_CHANGE; the same write to `globalThis.suite` is accepted.
- Reproduction (verbatim from hunt-L4; baseline `import {suite} from 'node:test'; suite('s',()=>{});`, head appends one line):
```
python3 tools/check_test_integrity.py --repo <tmp> --base <base>
--- globalThis.describe=()=>{};
comparison base=<base> head=working-tree-and-index
"tests/a.test.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
--- globalThis.suite=()=>{};
comparison base=<base> head=working-tree-and-index
(exit 0, no violation)
```
- All instances: the regex at `parser.mjs:93` is the only enumerated test-API name list besides `definitions` (`js_names.mjs:16`, correct). Other `suite` write forms (`suite=…`, `suite.x=1`, `suite['skip']=1`, `Object.assign/defineProperty(suite,…)`, `Reflect.set(suite,…)`) all give TEST_CHANGE.
- Caveat (hunter): `globalThis.<name>` does not alias an imported node:test binding at runtime, so this is spelling parity with the existing `globalThis.describe` entry; no test in `tests/test_h1*.py` covers `globalThis.describe/it/context`.

## C6 — duplicate static titles are refused for `test`+`test` and `describe`+`describe`/`suite`, but not across `test`/`it` or `describe`/`context` (low confidence)
- Lens: L3 (S6-RK-L3-2). Tag: composition-order (alias canonicalisation asymmetry). Proposed severity: MINOR. PRE-EXISTING: no (at 4403f6c no guard; identical at round-5 head 7c72e7b).
- File:line: `tools/h1/parser.mjs:50` (scope key uses `name(n.callee)`) with `tools/h1/js_names.mjs:98-110` (display of the resolved definition).
- Expected: contract "Detect duplicate static test definitions/names"; R110: `suite` behaves as `describe` (so `describe('a')`+`suite('a')` is a duplicate). Other node:test aliases (`it`, `context`) are not folded the same way. G1 names only `suite` as an alias to add.
- Actual: refusal only when the callee canonical API is the same.
- Reproduction (verbatim from hunt-L3; `(violations as (rule, line), exit code)`):
```
base `import {test, it} from 'node:test';\ntest('a',()=>{});\n`, candidate appends `it('a',()=>{});`   -> [], 0
control: candidate appends `test('a',()=>{});`                                                          -> [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)], 1
base `import {describe, context} from 'node:test';\ndescribe('a',()=>{});\n`, candidate appends `context('a',()=>{});` -> [], 0
control: `import {describe, suite}`, candidate appends `suite('a',()=>{});`                              -> [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)], 1
```
- All instances: `it` after `test`; `context` after `describe`. Same results at 7c72e7b for the `it`/`context` cases.
- Hunter caveat: Node does not replace a test when a title repeats, so the rule is a conservative heuristic; if the Answerer treats `it`/`context` identity as outside the closed alias list (G1 names only `suite`), close this.

---

## Dropped / not raised
- Hunter-noted side effect (L1, L2, L3, L4): member chains that are not real node:test exports (`describe.it`, `it.suite`, `describe.describe`, `test.test.test`) are now classified as definitions. All four hunters judged this conservative (extra refusals only on code that would throw at runtime) and did not raise it; not a candidate.
- L1 test-gap note (no suite-specific position-zero unknown-options fixture or hook/mock control in `tests/test_h1_round6.py`): behaviour verified correct by probe; not a finding.
- L1: `const S={suite};S.suite.skip(...)` object-wrapper spelling exits 0 — outside the closed list (G4), out of scope.
- Hunter disclosure (L4): one repo-wide `git grep globalThis` printed lines from earlier review files; the hunter did not open them or use the output.
