# H1 round 6, lens L2 (hostile input) hunt

Review head 06156b1, baseline 4403f6c. Probes: a driver in the session scratchpad that builds an isolated Git repo
(`tests/h1_support.Repo`), writes base/candidate files and calls `tools.h1.guard.inspect(path, base)`; a detached
worktree at 7c72e7b (removed afterwards) was used for before/after comparison. No database tests, no live calls.
`uv run --locked pytest tests/test_h1_round6.py tests/test_h1_round4.py` -> 387 passed (earlier accepted behaviour holds).

Findings: 3 (all MINOR).

## S06-RK-L2-1  text-unicode / hostile-input  MINOR
String-literal import specifiers (`import {'describe' as D} from 'node:test'`, also `'suite'`, `'context'`, `'before'`) resolve to the plain `test` definition, not to their own export.

- Location: `tools/h1/js_names.mjs:84` (`imported`): `exportAliases.get(member)??member??'test'`, where `member` comes from `s.imported?.name`. Acorn (ES2022) gives a `Literal` for a string import name, so `.name` is `undefined` and the `??'test'` fallback applies. Line 84 changed in the correction diff (the suite alias); the literal-specifier gap is also what makes the new `suite` named-import path unreliable.
- Expected: contract N4 / closed scope clause 2 / R110: `suite` (and `describe`, `context`) are recognised "through the already-supported named/aliased ... forms" with describe-equivalent results (duplicate titles, additive nested tests, hooks not classified as definitions). A string-named import binds the same export as the identifier spelling.
- Actual: the binding is treated as `test`. Duplicate titles across spellings are missed, an additive test inside an existing suite is refused where the identifier spelling is allowed, and a hook import is classified as a test definition.
- Reproduction (literal output of the probe; each line is `label: exit=N [(rule, line)]`):

```
str-import describe dup w/ ident describe: exit=0 []        # source: import {describe, 'describe' as D} from 'node:test';describe('d',()=>{});D('d',()=>{});
ident describe dup ident: exit=1 [('TEST_CHANGE', 1)]       # source: import {describe, describe as D} ...  same body
str-import suite dup w/ suite: exit=0 []                    # import {suite, 'suite' as S} ...; suite('d',()=>{});S('d',()=>{});
str-import before as hook skip(true): exit=1 [('SUPPRESSION_ADDED', 1)]   # import {'before' as B}; B(()=>{},{skip:true});
ident-import before hook: exit=0 []                         # import {before as B};     B(()=>{},{skip:true});
add-inside str: exit=1 [('TEST_CHANGE', 2)]   # base: import {'describe' as D}...; D('g',()=>{ const x = 1; });  candidate adds test('new') inside the body
add-inside ident: exit=0 []                   # same with import {describe as D}
```
- All instances: every string-literal named import of `describe`, `suite`, `context` (suite identity lost: duplicate-name miss, no body-shell comparison so additive-in-suite is refused) and of any non-definition export such as `before`/`mock`-family members that are not `test` (spuriously a definition). `import {'default' as T}` and `{'test'/'it' as X}` happen to resolve correctly only by fallback. CJS destructuring (`const {'suite':S}=require(...)`) uses `p.key.value` and is correct.
- Scope note: the miss direction (duplicate/shadowing via mixed spelling) is a named-import form of the closed list ("direct imported names, as aliases"); if the owner reads string-named imports as outside the closed scope, only the false-positive directions remain.

## S06-RK-L2-2  text-unicode (regression of behaviour from the C4 correction)  MINOR
Child output is forwarded to a text-only stdout one `read1` chunk at a time and decoded per chunk with `errors='replace'`, so a UTF-8 character split across two pipe reads is displayed as replacement characters. Before the correction (`read(65536)`) the chunk was filled to 64 KiB, so splits were rare.

- Location: `tools/h1/events.py:32-35` with `Runner.write` (`output.write(data.decode('utf-8', errors='replace'))`, lines 20-23); `tools/h1/recording.py:222-230` (the `else` branch `sys.stdout.write(chunk.decode('utf-8', errors='replace'))`).
- Expected: contract N6 / AC11: exact child bytes are preserved; invalid text is decoded with replacement "for display/parsing only" only when the bytes really are invalid. A valid Hangul character is valid text.
- Actual: valid text is corrupted on display when `sys.stdout` has no `.buffer` (embedding, `redirect_stdout(io.StringIO())`, some wrappers). Stored log bytes and the hash stay exact.
- Reproduction (child writes the first byte of `한`, sleeps 0.5s, writes the rest):

```
head 06156b1  (Runner, sys.stdout=io.StringIO()):   0 'ok ���\n' bytes offset 7
7c72e7b                                              0 'ok 한\n' bytes offset 7
recording.record, sys.stdout=io.StringIO(), same child:
head: 'ok ���\n' RECORD_INVALID      stored log bytes b'ok \xed\x95\x9c\n'
7c72e7b: 'ok 한\n' RECORD_INVALID    stored log bytes b'ok \xed\x95\x9c\n'
```
(RECORD_INVALID in the recorder probe is only because the fake `check.py` emits no stage frames.) With a real stdout (`.buffer` present) raw bytes are written and nothing is corrupted, so reach is limited to the text-only fallback branch. Both instances (events.py, recording.py) are affected; an incremental decoder would be needed to keep valid characters intact.

## S06-RK-L2-3  doc-drift (class accepted earlier)  MINOR
`docs/development.md:235` ("Node definition overloads share one exact test/it/describe/context or subtest identity") and `docs/development.md:242` (table row "Node suppression | test/it/describe/context skip/todo/only ...") list the recognised Node definition set without `suite`; the `default` export spelling is not mentioned either. The correction made `suite` a describe-equivalent definition (contract N4, closed scope clause 2, G1, R110; `tools/h1/js_names.mjs:17`), and AC12 requires the docs to state the structural detection policy. `tools/h1/AGENTS.md` also does not name the finite export aliases.
- Reproduction: `git grep -n -i "suite" -- docs/development.md tools/AGENTS.md tools/h1/AGENTS.md` shows no mention of the node:test `suite` export (only the unrelated "test suite" prose at docs/development.md:15, :38, :46). Behaviour at head: `import {suite as S} from 'node:test';S('a',{skip:true},()=>{});` -> exit 1 SUPPRESSION_ADDED.

## Probes run with no finding (summary)
- Hostile titles, duplicate detection (`tools/h1/parser.mjs` `staticTitle`): non-BMP, `\u`/`\x` escapes vs literal, lone surrogates, quotes/backslashes, CRLF and line continuation in templates, template vs string with identical cooked value (all detected as duplicates, TEST_CHANGE); NFC vs NFD, full-width, case differences, prefix/suffix titles (`新作Aster` vs `Aster`, `Aster는` vs `Aster`) and NFD vs NFC Hangul stay clean; numeric titles are options candidates per contract.
- Export alias collapse (`append`/`exportAliases`): chains of 50/500 `.default`/`.suite` resolve and flag; 3000-link chain returns exit 2 INPUT_INVALID (same as a non-alias chain, no hang); `__proto__`, `constructor`, `toString` tokens do not hit the Map lookup; shadowed parameters, local `suite` variable, other-module `suite`, `node:assert` default, plain object `.default` stay clean; destructured `default:{suite:S}`, computed/template keys, optional chaining, reassignment and API replacement (`T.default=`, `Object.assign`, `defineProperty`) behave per R101/R110.
- Before/after matrix at 7c72e7b vs head over 6 import spellings x 25 member chains: the changes are exactly the intended default/suite resolution. Side effect, not raised as a finding: chains such as `describe.it`, `it.suite` and `describe.default` (not real node:test exports) are now classified as definitions, which only produces extra refusals on code that would throw at runtime; G4 says no arbitrary chains are inferred, but this is a false positive on invalid code only.
- All 7 real `tests/**/*.mjs` files added as new files, and each alone: exit 0, no violations.
- Embedded CJK comment markers (`// 한국어type: ignore`, `// 新作pragma: no cover`) with default/suite/template-title forms: detected (R105 holds).
- `.read1` forwarding: arbitrary invalid bytes pass through the stored log unchanged; no other `read(65536)` pipe reads remain in `tools/` (remaining hits read files).
- docs/development.md install sequence and `.github/workflows/checks.yml` (`npm ci --prefix tools --ignore-scripts`, `package-manager-cache: false`), README, user-guide and tools/h1/common.py agree.
