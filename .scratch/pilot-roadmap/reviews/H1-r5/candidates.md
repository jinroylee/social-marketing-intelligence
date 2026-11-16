# H1 round 5 — merged candidates

Review head `7c72e7b` (product files last changed at `0b1cad3`; later commits are `.scratch`-only). Baseline `4403f6c`. Round-4 head (regression reference) `aca807d`.
Source hunter files (full probe detail, verbatim outputs): `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md` in this directory.
4 candidates: 1 MAJOR, 3 MINOR (proposed). No votes in this file.

## Baseline check (step 2)
- `git ls-tree -r 4403f6c --name-only | grep -c '^tools/h1/'` → `0`: the guard (`tools/h1/**`, `tools/check_test_integrity.py`) does not exist at the baseline, so no guard defect (C1, C2) can be present there.
- C3: `git show 4403f6c:docs/development.md` line 185 contains the sentence "without package-manager caching or npm dependencies" and `git show 4403f6c:.github/workflows/checks.yml` has no `npm` line, so the sentence was TRUE at the baseline and became false only through H1's CI change. Not pre-existing.
- C4: `tools/h1/events.py` / `recording.py` do not exist at the baseline. Baseline `tools/check.py` (lines 36, 55) used `subprocess.run(command, cwd=root, check=False)` with inherited stdout, i.e. live output. The claim is a behaviour change vs the baseline, not a defect present at the baseline.
**PRE-EXISTING: 0 of 4.** (L4 noted `implementation-roadmap/gap-analysis.md:31` "tools/check.py runs no client checks" is false but was already false at 4403f6c; it is not an H1 instance and was not made a candidate.)

## Decided-list screening
- C1 is related to H1-R4-C2 (ACCEPT r4: suite identity for default/`{test}`/CJS `describe`/`context`) and H1-R4-C1 (ACCEPT r4: title vs options). New evidence: a regression introduced by the round-4 correction itself (`definition()` exact name set in `js_names.mjs:89`) — spellings refused at `aca807d` are accepted at `7c72e7b` (OLD/NEW tables below). Kept.
- C2 relates to H1-R4-C1 (template titles now ordinary); new evidence: the duplicate-name registration in `parser.mjs:125` was not extended to zero-substitution template titles, so duplicates of them became clean after the correction. Kept.
- C3 relates to H1-R1-C8 / H1-R4-C8 (docs); new location `docs/development.md:190`, not covered. Kept.
- C4 not on the decided list. Kept.
Nothing dropped.

---

## C1 — Round-4 exact test-definition set drops `suite` and the ES `default` spellings; skip/todo/only and duplicate-title additions accepted
- Lens(es): L1 (H1-R5-L1-1, MINOR proposed), L2 (H1-R5-L2-1, MAJOR proposed), L3 (H1-R5-L3-1, MAJOR proposed). Tags: behaviour-change (regression vs `aca807d`), spec-intent, test-gap. Proposed severity: MAJOR (hunters disagree MINOR/MAJOR).
- Location: `tools/h1/js_names.mjs:89` (`definitions = new Set(['test','it','describe','context'])`), `:102` (`testCall = n => definition(n) !== null`); consumer `tools/h1/parser.mjs:123-135` (options / `.skip|todo|only` inspected only when `isTest`), `parser.mjs` `region()`/`result.tests`.
- Expected: Spec requirement 1b (adding skip is refused); contract R101 ("Unapproved recognized suppressions give SUPPRESSION_ADDED"), R108/R109 (only mock APIs are to be excluded from the definition-options classifier), contract scope clause 2 (Node skip calls/options; supported named/default/namespace imports of recognized APIs); Q02/H1-R1-C1 (additive statements must not shadow existing tests). Caveats stated by hunters: `suite` is not in the contract's enumerated four-name list (`test/it/describe/context`) — it counts as a regression of behaviour enforced at `aca807d`; the `default` spellings are the ES spelling of the default import the contract lists as supported.
- Actual: before the correction `testCall` accepted any `node:test` API member; the correction replaced it with an exact name list. `suite` (a real `node:test` export, alias of `describe`; present in `Object.keys(require('node:test'))` on local Node 25.2.1), `import {default as T}`, `nt.default(...)`/`nt.default.skip|describe|it` are no longer test definitions, so added skip/todo/only and duplicate titles are accepted (exit 0) where `aca807d` exited 1.
- Reproductions (verbatim from hunters; each row adds one file to a clean base; NEW = `7c72e7b`, OLD = `aca807d`):
  ```
  L2 (probe t3.py / t8.py):
  import {suite} from 'node:test';suite.skip('a',()=>{});                          NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import {suite} from 'node:test';suite('a',{skip:true},()=>{});                  NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';test.suite.skip('a',()=>{});                        NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';test.suite('a',{skip:true},()=>{});                 NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import * as nt from 'node:test';nt.suite('a',{skip:true},()=>{});                NEW 0 []   OLD 1 SUPPRESSION_ADDED
  const {suite}=require('node:test');suite('a',{skip:true},()=>{});                NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';const {suite}=test;suite('a',{skip:true},()=>{});   NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import {suite as describe} from 'node:test';describe('a',{skip:true},()=>{});    NEW 0 []   OLD 1 SUPPRESSION_ADDED
  control: import {describe as suite} from 'node:test';suite('a',{skip:true},()=>{});  refused at both heads
  head literal output:  suite.skip 0 []  /  suite-opts 0 []  /  test.suite.skip 0 []  /  test.suite-opts 0 []  /  cjs-suite 0 []
  aca807d literal output: suite.skip 1 [('SUPPRESSION_ADDED', 1)]  /  suite-opts 1 [...]  /  test.suite.skip 1 [...]  /  test.suite-opts 1 [...]  /  cjs-suite 1 [...]

  L3 (n8.py / n9.py; baseline has tests/keep.py; header import assert from 'node:assert'):
  import {default as T} from 'node:test'; T('a',{skip:true},fn)       NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import {default as T}; T.skip('a',fn)                              NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default('a',{skip:true},fn)                     NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default.skip('a',fn)                            NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default.it('a',{skip:true})                     NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import {suite}; suite('a',{skip:true},fn)                          NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.suite('a',{skip:true},fn)                       NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  test.suite('g',{skip:true},fn) | suite.skip('g',fn) | suite({skip:true},fn)   NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  const {suite}=require('node:test'); suite('g',{todo:true},fn)      NEW 0 []   OLD 1 [SUPPRESSION_ADDED]
  control: import test from 'node:test'; test.test.skip / test('a',{skip:true},fn)    1 [SUPPRESSION_ADDED]  (both heads)
  Duplicate title (baseline defines titles a and b with assert.equal; candidate appends a second 'a', or a skipped 'c'):
  T / nt.default / suite  duplicate a      NEW 0 []                                    OLD 1 [TEST_CHANGE n.mjs:3, TEST_CHANGE n.mjs:5]
  T / nt.default / suite  add skipped c    NEW 0 []                                    OLD 1 [SUPPRESSION_ADDED n.mjs:5]
  test (control)          duplicate a      NEW 1 [TEST_CHANGE 3, TEST_CHANGE 5]        OLD same
  test (control)          add skipped c    NEW 1 [SUPPRESSION_ADDED 5]                 OLD same

  L1 (CLI-equivalent: synthetic repo, `uv run --locked python <tools>/check_test_integrity.py --repo <fixture> --base HEAD`; base `import test, {suite} from 'node:test'; test('x',()=>{});`):
  suite.skip('y',()=>{});            head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  suite('y',{skip:true},()=>{});     head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  test.suite.skip('y',()=>{});       head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  ```
- PRE-EXISTING: no (guard new in H1; regression vs `aca807d`).
- All instances: `import {suite}`, `nt.suite`, `test.suite`, `suite.skip|todo|only`, destructured/CJS `{suite}` (`const {suite}=require('node:test')`, `const {suite}=test`), `suite as describe` alias; `import {default as X}`, `nt.default(...)`, `nt.default.skip|describe|it`; options (`{skip:true}`, `{todo:'x'}`, `{only:true}`, `{['skip']:true}`, `{...o}`, options as argument 0, `undefined`), callback-context suppressions inside `suite(...)` (`t.skip()`, `t.todo()`, `t.runOnly()`, `t.test('s',{skip:true},fn)`, `t.test.skip`, destructured `{skip}=t`), aliasing/computed (`suite['skip']`, `const {skip:S}=suite`, `const A=suite; A.skip(...)`, `const A=suite.skip`), nested `suite.describe.skip`, `suite.it.skip`; duplicate-title and skipped-addition shadowing for `default`/`suite` spellings. Secondary instance identical at `aca807d` (NOT a regression, fail-closed false positive): an ordinary additive test inside an existing `suite(...)` is refused TEST_CHANGE (`suiteCall`, `js_names.mjs:178`, knows only `describe`/`context`); L2 probe `t12.py`: `add-inside-describe 0 []`, `add-inside-suite 1 [('TEST_CHANGE', 2)]`. Hooks (`before`/`after`) and `mock.*` also dropped out of the classifier but carry no skip option (mock drop is the intended R109 change). Not affected: directly imported `skip`/`todo`/`only` (aliased, namespaced, destructured), `test.describe.skip`, `it.skip`, `describe(...,{skip:true})`, `t.test.skip`. Tests `tests/test_h1_round4.py` STYLES / R108–R109 cases never use `{default as}`, `.default` or `suite`.

## C2 — Duplicate static Node test names detected only for string-literal titles; zero-substitution template titles not registered
- Lens(es): L1 (H1-R5-L1-2). Tag: spec-intent. Proposed severity: MINOR.
- Location: `tools/h1/parser.mjs:125` (`if (n.arguments[0]?.type === 'Literal' && typeof n.arguments[0].value === 'string') result.tests.push(...)`); the new `literalMember()`/known-title classifier is not applied.
- Expected: AC2 / N3 "Detect duplicate static test definitions/names … including within newly added files"; contract closed scope item 3 (retained duplicate test rules); F2/item 1 treats a no-substitution template as a literal string for member names; N4 only excludes evaluating substitutions/concatenations.
- Actual: after the C1 (round-4) correction template titles are ordinary known titles (R108), so the previously refused (SUPPRESSION_ADDED) duplicates are now clean, while the same duplicates with string-literal titles are refused.
- Reproduction (verbatim, L1; base `import test from 'node:test'; test('k',()=>{})`):
  ```
  case                                                       head 7c72e7b                           aca807d
  add test('d',fn); test('d',fn)                             (1, [:3 TEST_CHANGE, :4 TEST_CHANGE])  same
  add test(`d`,fn); test(`d`,fn)                             (0, clean)                             (1, [:3,:4 SUPPRESSION_ADDED])
  add test(`k`,fn) duplicating the existing test('k')        (0, clean)                             (1, [:3 SUPPRESSION_ADDED])
  new file n.mjs with test(`d`) twice                        (0, clean)                             (1, [:2,:3 SUPPRESSION_ADDED])
  add test('k',fn) duplicating the existing test('k')        (1, [:2 TEST_CHANGE, :3 TEST_CHANGE])  same
  ```
- PRE-EXISTING: no.
- All instances: any `test`/`it`/`describe`/`context`/`t.test` call with a zero-substitution template title. Hunter caveat: node:test runs same-named tests, so practical harm is low; interpolated templates and `+` are correctly out of scope (N4).

## C3 — `docs/development.md:190` says CI runs "without … npm dependencies" but CI now runs `npm ci`
- Lens(es): L4 (H1-R5-L4-1). Tag: doc-drift. Proposed severity: MINOR.
- Location: `docs/development.md:190` vs `.github/workflows/checks.yml:42` (`- run: npm ci --prefix tools --ignore-scripts`), `tools/package.json`, `tools/package-lock.json`.
- Expected: CLAUDE.md "Keep `docs/` aligned with the current implementation"; contract AC12; catalog C4 row 1.
- Actual: line 190: "CI installs the same version with pinned setup-node v7.1.0, without package-manager caching or npm dependencies." H1 added the `npm ci` step (Acorn 8.15.0 is an npm dependency the guard needs). The same file states the opposite at lines 7, 17 and 212. The command block at lines 193–199 also omits the `npm ci` prerequisite the guard needs when Node test sources are in the diff.
- Reproduction (verbatim, L4):
  ```
  $ git show 4403f6c:docs/development.md | grep -c "without package-manager caching or npm dependencies"
  1
  $ git grep -n "without package-manager caching or npm dependencies" 7c72e7b -- docs/development.md | cut -c1-60
  7c72e7b:docs/development.md:190:The shared command now requires Node.js 22 or newer and runs the actual catalog checker …
  $ git grep -n "npm ci" 7c72e7b -- .github/workflows/checks.yml
  7c72e7b:.github/workflows/checks.yml:42:      - run: npm ci --prefix tools --ignore-scripts
  ```
- PRE-EXISTING: no (sentence true at 4403f6c, line 185 there; baseline workflow has no `npm`).
- All instances: `docs/development.md:190` only. `implementation-roadmap/gap-analysis.md:31` is false but pre-existing and not an H1 instance.

## C4 — Shared check and recorder read child output with `read(65536)`: output is withheld until 64 KiB or child exit
- Lens(es): L4 (H1-R5-L4-2). Tag: behaviour-change. Proposed severity: MINOR.
- Location: `tools/h1/events.py:32-33` (`Runner.run`: `while chunk := process.stdout.read(65536): self.write(chunk)`); `tools/h1/recording.py:222` (same `read(65536)`).
- Expected: REVIEW.md "existing callers whose behaviour changed without the spec asking for it"; catalog C6 row 1. Baseline `tools/check.py` (`git show 4403f6c:tools/check.py` lines 36, 55) ran each stage via `subprocess.run(command, cwd=root, check=False)` with inherited stdio (live output). Contract N6 says "Stream log bytes"; AC6 preserves the nonzero guard result and its diagnostic. Neither asks the shared check to withhold output until the child exits.
- Actual: `BufferedReader.read(65536)` on a pipe blocks until 65536 bytes accumulate or EOF; a `pytest -q` run prints a few KB, so nothing reaches the terminal, CI log, or the recorder's log file until the stage exits. If killed first (20-minute CI timeout, cancelled job, SIGKILL), the child's partial output is lost. Stages now merge stderr into stdout (`stderr=subprocess.STDOUT`); pytest sees a pipe rather than the terminal. The recorder reads `check.py`'s stdout with the same call, stacking two delays.
- Reproduction (verbatim, L4; probes `p6.py`, `p10.py` call `tools.h1.events.Runner(None).run(...)` directly; scratch dir `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/177303a4-eb1f-43bf-88e1-1ecf9caa6e7b/scratchpad/p/`):
  ```
  # child prints "line i" at t=0,1,2,3 s with flush; Runner.run copies to sys.stdout.buffer
  $ .venv/bin/python p6.py
  [+4.1s] b'line 0\nline 1\nline 2\nline 3\n'
  # child prints "progress i" every second for 30 s; runner killed after 5 s
  $ timeout -s KILL 5 .venv/bin/python p10.py; echo "exit=$?"
  exit=137      (nothing printed during the 5 seconds)
  ```
- PRE-EXISTING: no (new code; baseline streamed live).
- All instances: `tools/h1/events.py:33`, `tools/h1/recording.py:222`. Hunter note: the final log and counts are complete when the run finishes; defect is delayed/lost progress and lost partial output on abnormal end; suggested fix `read1()`/`os.read`.

## Observations not filed
- CI 20-minute budget: `.github/workflows/checks.yml:13` `timeout-minutes: 20`, `docs/development.md:190` "CI permits twenty minutes"; local full pytest 1195.40 s (`reviews/H1-evidence/r4-fix/H1-r4-fix-pytest-full.log`), margin ~4.6 s; no CI-runner measurement exists, so no breach shown (L4). 
- Fail-closed INPUT_INVALID outcomes (3000-term `+`, 5000/20000 alias chains, deep nesting) are documented parser-resource refusals, not filed (L1, L2, L3, L4).
- Lambda bodies at module level (iife, `key=lambda: sys.exit()`) went from refused to clean; contract scope clause 5 / R107 control says lambda bodies are ordinary function-body code (L3) — not raised.
- Not raised by L2: `.mjs` hashbang/HTML-comment → INPUT_INVALID (unsupported grammar), 100000-comment-line file (H1-R1-C13 REJECT), `eval` writes (outside D5–D6), uppercase `PRAGMA` (R105 control).

## Lens probe lists (for the record)
- L1: ~340 Node suite/test import-style × body cases, 60+ title/callback classification cases, 25 Python lambda-default sites, marker regexes, template-member operations, requirements 1a–1c, docs/roadmap wording; 649 focused tests passed.
- L2: ~250 probes: Node title/options classification (~120), template/escaped members, identifier escapes, Unicode and CJK markers (both directions, Python vs Node agreement, no ReDoS), ~55 lambda-default inputs, size/depth limits, CLI abbreviation/long-path/bad-ref diagnostics.
- L3: OLD/NEW differential over ~200 Node classifier cases, ~70 Python lambda-default cases, 31 marker spellings × 2 languages, template members, docs; 649 focused tests passed.
- L4: R108/R109 forms (40), template members, 45 lambda-default placements, markers, docs-vs-code agreement (rule IDs, star tables, stage order, Acorn version, limits, protected paths, `--maxfail=0`, CLAUDE.md symlinks); 801 focused tests passed.
