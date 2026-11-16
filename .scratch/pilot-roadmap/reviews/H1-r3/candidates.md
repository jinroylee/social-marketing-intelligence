# H1 review round 3 — merged candidates

Review head `bfa2fa8`; round-3 scope: correction diff `4b9fcdf..bfa2fa8` (excluding `.scratch`) plus the accepted classes across `4403f6c..bfa2fa8` (handoff, harness v2 4.4).
Merged from four lens hunts (L1–L4; files `hunt-L1.md`..`hunt-L4.md` in this directory). No votes in this file.

**Baseline check (4403f6c).** `git ls-tree -r --name-only 4403f6c` contains no `tools/h1/`, no `tools/check_test_integrity.py`, no `tools/check_record.py`, no `pytest.toml` / `.pytest.toml` and nothing under `.scratch/pilot-roadmap/harness/check-records/`; `tools/` holds 8 pre-H1 files only. The guard, parser, resolver, recorder and its tracked index therefore do not exist at the baseline: every candidate concerns code introduced by H1 (round 1, round 2 or the round-3 correction). PRE-EXISTING count: 0. Where a candidate is present at the round-2 head 4b9fcdf too, it says so (C3, C4, C9, C10, C11, C12); C1, C2, C5, C7, C8 are regressions new in 4b9fcdf..bfa2fa8 per the hunters' before/after probes.

**Dropped / not raised.**
- L1-4 (`require('node:test').skip(...)` / `require('node:assert').equal = ...` as call receivers; Python `unittest.TestCase().skipTest`): not a binding of a recognised API; closed-scope clause 1 lists bindings only, clause 6/D6 excludes new mechanisms. Dropped as out of scope (static evasion outside the closed scope).
- Hunter notes not raised by the hunters themselves (bare `assert` specifier giving TEST_CHANGE without ASSERTION_CHANGE; JS vs Python comment-marker `\b` adjacency; `except ... as` / `match` captures as baseline rebinding in the opposite direction): not candidates; L3-5/C8 is the false-positive direction and is retained.
- No candidate repeats a decided claim without new evidence; C3, C7, C8, C9, C12 are siblings of decided H1-R2-C1/C8/C7 and each says what is new.

| ID | Lens(es) | Tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L2, L3 | hostile-input / composition-order regression | MAJOR | no |
| C2 | L2 | text-unicode / behaviour-change regression | MAJOR | no |
| C3 | L1 | spec-intent / test-gap (new shape of accepted H1-R2-C1) | MAJOR | no |
| C4 | L4 | registry-drift / spec-intent (AC4/R70) | MAJOR | no |
| C5 | L3 | behaviour-change | MINOR | no |
| C6 | L3 | composition-order / doc-drift | MINOR | no |
| C7 | L3 | behaviour-change (possible spec over-reach) | MINOR | no |
| C8 | L3 | behaviour-change (false positive; new binder of accepted H1-R2-C7) | MINOR | no |
| C9 | L1 | spec-intent (miss; counterpart of accepted H1-R2-C7) | MINOR | no |
| C10 | L4 | doc-drift / behaviour-change (recorder integration) | MINOR | no |
| C11 | L2 | text matching (unanchored fragment) | MINOR | no |
| C12 | L1, L4 | spec-intent (canonical-module spellings of accepted H1-R2-C1; lower confidence, L4 part borderline vs D6) | MINOR | no |

Count: 12 candidates — MAJOR 4 (C1, C2, C3, C4), MINOR 8 (C5, C6, C7, C8, C9, C10, C11, C12); BLOCKER 0; PRE-EXISTING 0.

## C1

- Lens(es): L2, L3
- Tag: hostile-input / composition-order regression
- Proposed severity: MAJOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L2-1, H1-R3-L3-1
- Summary: Node `name()` in `tools/h1/js_names.mjs:43-45` calls `name(n.object)` twice per member level: exponential time on a plain member chain. New in 4b9fcdf..bfa2fa8. Not on decided list (H1-R1-C13 was quadratic near 8 MiB).

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L2-1 (verbatim)

#### H1-R3-L2-1

- ID: H1-R3-L2-1
- Class tag: hostile-input (resource blow-up, exponential time), C3 row 6
- Severity: MAJOR
- Location: `tools/h1/js_names.mjs:43-45` (the `name` function)
- Expected: AC6/Q10 and C3 row 6: a monitored source inside the documented limits (8 MiB per file) is inspected, or fails with a documented `INPUT_INVALID`; it does not hang the guard. At `4b9fcdf` (old `name` in `parser.mjs`) a 28-segment member chain parsed in 0.05 s.
- Actual: `name` evaluates `name(n.object)` twice for every `MemberExpression` level (once as the truthiness test, once for the concatenation), so run time is 2^depth in the length of a plain property chain. `javascript_source` calls `node` through `subprocess.run` with no timeout, so a ~60 byte test file stalls `tools/check_test_integrity.py`, `tools/check.py` (also under `--static`) and the recorder for minutes to effectively forever (depth 40 is about 2^12 times the 55 s measured at depth 28). The input is also reachable without hostile intent, for example a long `a.b.c...` access or `assert.x.y...` in an ordinary test, but only above about 20 segments.
- Reproduction (parser alone, wall-clock seconds, `node tools/h1/parser.mjs .mjs` with `x=a` followed by N times `.b;`):

```
head bfa2fa8:                       4b9fcdf (before):
chain 10 ok 0.06                    chain 10 ok 0.05
chain 15 ok 0.07                    chain 15 ok 0.05
chain 20 ok 0.27                    chain 20 ok 0.05
chain 22 ok 0.92                    chain 22 ok 0.05
chain 24 ok 3.39                    chain 24 ok 0.05
chain 26 ok 13.55                   chain 26 ok 0.05
chain 28 ok 55.63                   chain 28 ok 0.05
```

  Through the guard (`inspect(repo, base)`, base commit contains only `test('a',()=>{})`, candidate adds `x=a` plus N times `.b` and `;`):

```
depth 20 (0, []) 0.58 s
depth 24 (0, []) 4.2 s
```

  Other shapes that hit the same function (seconds): computed-literal chain `a['b']` x24 = 4.21; `assert.a.b...v` (22 segments) = 1.73; callee chain `a.b.c...z()` (26 segments) = 14.78; `test('a',(t)=>{t.b x24 .c();})` = 9.7.
- Every instance of the class in the range: the double call is in `name` only. Other recursive helpers I timed are linear or bounded by recursion limits: Python `Names.name`/`binding` (single recursive call; 900-link alias chains run in under 3 s), JS alias chains (1500 links, 0.2 s), JS `objectModule` (guarded by `seen`). Python `Names` recursion limits (about 1000 binop/alias links, about 400 `elif` links) end in `INPUT_INVALID` per Q10 and are identical at `4b9fcdf`, so they are not findings.
- What is new: not on the decided list; C13 (REJECT, r1) concerned quadratic inputs near 8 MiB, this is exponential on a tiny input and is new in round 3.

### Source H1-R3-L3-1 (verbatim)

#### H1-R3-L3-1  Exponential time in the Node name resolver
- Class: composition-order / hostile-input regression. Severity: MAJOR.
- Location: `tools/h1/js_names.mjs:43-45` (`name`): the `MemberExpression` branch evaluates `name(n.object)` twice (`name(n.object)?name(n.object)+...`). New in the 4b9fcdf..bfa2fa8 diff; the replaced code in `parser.mjs` called it once.
- Expected: AC6/Q10/R15 and N3: monitored input that is within the documented limits (8 MiB) gives a diagnostic or a bounded INPUT_INVALID, never an unbounded wait. Round-2 behaviour (single call) was linear.
- Actual: time doubles with every `.member` or literal `[0]` of a pure member chain. An 80-byte line stalls the guard (and therefore `tools/check.py`, which runs the guard first).
- Reproduction (`echo "const x = a.b.b...;" | node tools/h1/parser.mjs .mjs`, depth = number of `.b`):

```
depth=20 4b9fcdf 0.06s   bfa2fa8 0.26s
depth=24 4b9fcdf 0.08s   bfa2fa8 3.63s
depth=26 4b9fcdf 0.08s   bfa2fa8 15.36s
depth=28 4b9fcdf 0.07s   bfa2fa8 60.08s      (about x2 per level: depth 32 about 16 min, depth 40 about days)
```
  End to end through the guard (new file `tests/chain.test.mjs` containing `const x = a` + `.b`*24 + `;`):
```
4b9fcdf  exit 0  0.3 s
bfa2fa8  exit 0  4.5 s      (depth 28 about 60 s)
```
  The same blow-up applies to computed literal chains: `const z = a` + `[0]`*20 takes 0.32 s vs 0.06 s.
- Every instance of the class: only the Node `name` helper recurses twice. Python `Names.name` (`python_names.py:86-103`) calls its base once (probed: 200-deep attribute chain 0.01 s). Python alias chains of about 330 or more hops hit `RecursionError`, which `syntax()` maps to INPUT_INVALID; that is the documented result, so it is not a finding.

## C2

- Lens(es): L2
- Tag: text-unicode / behaviour-change regression
- Proposed severity: MAJOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L2-2
- Summary: `apiValue` in `tools/h1/js_names.mjs:46` treats any `ctx[0-9a-f]+` identifier as a subtest-context API: writes to ordinary names such as `ctx1` give TEST_CHANGE. New in round 3.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L2-2 (verbatim)

#### H1-R3-L2-2

- ID: H1-R3-L2-2
- Class tag: text-unicode / text matching (fragment of a longer identifier accepted), also behaviour-change
- Severity: MAJOR (rare-looking but idiomatic names `ctx1`, `ctx2`, `ctxa`)
- Location: `tools/h1/js_names.mjs:46` (`apiValue`: `/^ctx[0-9a-f]+(?:\.|$)/`), consumed at `tools/h1/js_names.mjs:48-52` (`set`/`firstApi`), `tools/h1/parser.mjs:72,84,92`
- Expected: R94/R97/R98 and B1/B3: ordinary additive code, including an ordinary new object written to in a new file or at module level, produces no `TEST_CHANGE`; only recognized test/assertion APIs and baseline owners do. At `4b9fcdf` the same inputs exit 0.
- Actual: the synthetic subtest-context sentinel is `'ctx' + sha256hex`, but `apiValue` accepts any identifier consisting of `ctx` followed by one or more lowercase hex characters. An ordinary module-level variable named `ctx1`, `ctx2`, `ctxa`, `ctxface`, `ctxfeed` and so on is therefore classified as a recognized test/assertion API, and any write to it or alias reassignment is reported `TEST_CHANGE`. The variable `ctxbad` (no write) and `cx` (not hex-prefixed) are clean, which shows the name pattern is the cause.
- Reproduction (base `import test from 'node:test'; import assert from 'node:assert/strict'; test('a',...)`, candidate adds only the lines shown; `(exit, [(rule, line)])`):

```
head bfa2fa8                                         4b9fcdf
ctx1 obj write   const ctx1={}; ctx1.value=5;  (1, [('TEST_CHANGE', 5)])   (0, [])
ctxface write    const ctxface={}; ctxface.value=5;   (1, [('TEST_CHANGE', 5)])   (0, [])
ctx2 assign      const ctx2={}; Object.assign(ctx2,{a:1}); (1, [('TEST_CHANGE', 5)])   (0, [])
ctxfeed var      var ctxfeed={a:1}; ctxfeed.a=2;       (1, [('TEST_CHANGE', 5)])   (0, [])
plain control    const cx={}; cx.value=5;              (0, [])             (0, [])
new file tests/new.test.mjs: const ctx1={n:0}; ctx1.n=1; test(...)            (1, [('TEST_CHANGE', 4)])
new helper tests/helper.mjs: const ctx1={n:0}; ctx1.n=1; delete ctx1.n; Object.defineProperty(ctx1,'z',{value:1})
                                                       (1, [('TEST_CHANGE', 2), ('TEST_CHANGE', 3), ('TEST_CHANGE', 4)])
inside a function body: const ctx1={n:0}; function f(){ctx1.n=1;}  (1, [('TEST_CHANGE', 2)])
update:  const ctxa={n:0}; ctxa.n++;                   (1, [('TEST_CHANGE', 2)])
alias:   const ctx1={n:0}; let y=ctx1; y=2;            (1, [('TEST_CHANGE', 3)])
```

- Every instance of the class in the range: only `apiValue` in `js_names.mjs`. The Python side marks local names with a `@local:` prefix and has no equivalent sentinel pattern; `/^(assert|test)(\.|$)/` is anchored and requires a dot or end of string, so `assertion` and `testing` do not match. A root-level unresolved JS identifier literally named `test` or `assert` (not imported) is still treated as the API, which is consistent with the stated resolution boundary and not reported.
- What is new: not on the decided list. Introduced by the round-3 name resolver.

## C3

- Lens(es): L1
- Tag: spec-intent / test-gap (new shape of accepted H1-R2-C1)
- Proposed severity: MAJOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L1-1
- Summary: Node test/describe/it/subtest options object in argument position 0 (`test({skip:true}, fn)`) is not inspected. New evidence vs H1-R2-C1: a different, runtime-skipping spelling inside clause 2's `option properties`.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L1-1 (verbatim)

#### H1-R3-L1-1  [spec-intent, MAJOR]  Node test/describe/it options in first position are not inspected
- Location: `tools/h1/parser.mjs` (the `options = n.arguments[1]` read in the `isTest` block, ~line 105 at bfa2fa8).
- Expected: AC3 / N4 / closed scope clause 2: "Node test/it/describe/context ... skip, todo, only ... option properties", unknown
  option expressions fail conservatively as SUPPRESSION_ADDED, R28/R62 "Node `{skip: true}`" exit 1 SUPPRESSION_ADDED.
  node:test's signature is `test([name][, options][, fn])`; name is optional, so options can be argument 0.
- Actual: only `arguments[1]` is treated as options. `test({skip: true}, fn)`, `describe({skip:true}, fn)`,
  `it({todo:true}|{only:true}, fn)` and subtest `t.test({skip:true}, fn)` are accepted with exit 0. The criterion is met for
  one argument position only. The same shape with a name (`test('named', {skip: true}, fn)`) is correctly flagged.
- Reproduction (synthetic repo, base = README only):
  ```
  tests/new.test.mjs: import test from 'node:test';
                      test({skip: true}, () => { throw new Error('boom'); });
  $ python tools/check_test_integrity.py --repo <repo> --base base
  comparison base=a8adbec7... head=working-tree-and-index
  rc=0
  ```
  Control with a name:
  ```
  test('named', {skip: true}, () => { throw new Error('boom'); });
  "tests/new.test.mjs":2: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; ...
  rc=1
  ```
  describe/it unnamed (`describe({skip: true}, ...)`, `it({todo: true}, ...)`, `it({only: true}, ...)`) -> rc=0;
  subtest `await t.test({skip: true}, ...)` -> rc=0. Runtime proof that it really skips:
  `node --test t.mjs` on `test({skip:true}, () => { throw new Error('boom'); })` prints `ℹ fail 0` / `ℹ skipped 1`.
  Also not flagged: `const o={skip:true}; test({...o}, fn)` (spread in position 0).
- Instances of the class found: test, describe, it, context-subtest `t.test`, spread-object options, in position 0.
- Test gap: tests/test_h1_round2.py `test_public_static_skip_spellings_require_approval` and the earlier skip tests only use
  the `(name, options, fn)` shape.

## C4

- Lens(es): L4
- Tag: registry-drift / spec-intent (AC4/R70)
- Proposed severity: MAJOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L4-1
- Summary: `protected()` (`tools/h1/git_inputs.py:143-151`) omits root `pytest.toml` and `.pytest.toml`, which the locked pytest 9.1.1 reads before pyproject.toml. Not in the correction diff; raised under the accepted spec-intent class.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L4-1 (verbatim)

#### H1-R3-L4-1 — pytest.toml / .pytest.toml gate configuration is not protected
- Tag: registry-drift (spec-intent). Severity: MAJOR.
- Location: `tools/h1/git_inputs.py:143-151` (`protected()`); the same list is documented at `docs/development.md:255`.
  Not in the 4b9fcdf..bfa2fa8 diff; present since the ticket baseline range, found under the accepted spec-intent class.
- Expected: AC4 "Protected configuration includes ... pytest gate settings"; Q06/N2 protect the gate-config files so that
  a diff cannot change which tests the shared check runs; R70/G11 "add alternate gate config" -> exit 1 PROTECTED_CHANGE.
  The code list covers pytest.ini, .pytest.ini, tox.ini, setup.cfg, ruff.toml, .ruff.toml and the pyproject subtrees.
- Actual: the locked pytest (uv.lock: pytest 9.1.1) also reads root `pytest.toml` and `.pytest.toml` (precedence:
  pytest.ini, .pytest.ini, pytest.toml, .pytest.toml, pyproject.toml, tox.ini, setup.cfg). Neither name is in
  `protected()`, so adding one is an unapproved, unreported change of the gate; the guard exits 0.
- Reproduction (literal):
  - Guard, synthetic repo, base = one test, candidate adds the file (same content for each name):
    `pytest.toml (0, [])`, `.pytest.toml (0, [])`, control `pytest.ini (1, [('pytest.ini', 1, 'PROTECTED_CHANGE')])`,
    control `conftest.py (1, [('conftest.py', 1, 'PROTECTED_CHANGE')])`.
  - Effect on pytest 9.1.1 with a `pyproject.toml` that has `[tool.pytest.ini_options] testpaths=["tests"]`, a root
    `.pytest.toml` containing `[pytest]` / `addopts = ["--ignore=tests"]`, and one failing test:
    `no tests ran in 0.00s` (pytest picks `.pytest.toml` over pyproject). With `addopts = ["-k","nomatch"]` in
    `pytest.toml`: `1 deselected in 0.00s`. `--ignore=<one failing file>` while other tests still run removes that file
    from the run with a green exit: it is not counted as deselected, so the recorder's deselected/zero-collected
    checks (evidence.py outcomes) do not catch it either.
- Instances: `pytest.toml`, `.pytest.toml` (root). Nothing else found in the pytest/ruff discovery order
  (ruff.toml/.ruff.toml/pyproject are covered).

## C5

- Lens(es): L3
- Tag: behaviour-change
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L3-2
- Summary: Existing assertions/`raises` whose receiver the new name resolver cannot spell are reported TEST_CHANGE only, not ASSERTION_CHANGE / EXCEPTION_GUARD_CHANGE (4b9fcdf reported both). Rule-scoped approvals can miss them.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L3-2 (verbatim)

#### H1-R3-L3-2  Assertion and exception-guard rule lost for receivers the new name resolver cannot spell
- Class: behaviour-change. Severity: MINOR (the edit is still refused as TEST_CHANGE, but under the wrong rule, and approvals are rule-scoped).
- Location: Python `tools/h1/python_names.py:103` (`return base + '.' + node.attr if base else ''`) consumed at `tools/h1/syntax.py:192-195` (`.raises`, `.assert*` by suffix); Node `tools/h1/js_names.mjs:43` (`'@local:'+n.name` for non-root identifiers) consumed at `parser.mjs` (`target === 'assert' || target.startsWith('assert.')`).
- Expected: R26/R27/R37 and AC2: removing or weakening an existing assertion or `raises`/`throws` is `ASSERTION_CHANGE` / `EXCEPTION_GUARD_CHANGE` (existing detection was not asked to shrink in round 2; the correction was about additive evasion and lexical locals).
- Actual: forms that 4b9fcdf classified are no longer recorded as assertions/raises:
  - Python: an assertion call whose receiver is a call, subscript-of-call or other non-name expression (old `name()` returned `'' + '.' + attr`, new returns `''`).
  - Node: `assert` bound inside a function (not at module level) from `require('assert')` (no `node:` prefix), from `await import(...)`, or received as a parameter (`function check(assert){...}`).
- Reproduction (4b9fcdf vs bfa2fa8, synthetic base/candidate pairs, diagnostics trimmed):

```
[Py  m.method().assert_called_once_with(1) removed]
  4b9f: tests/test_a.py:4 TEST_CHANGE, tests/test_a.py:7 ASSERTION_CHANGE
  bfa2: tests/test_a.py:4 TEST_CHANGE
[Py  self.cases()[0].assertEqual(1,1) removed]      4b9f: TEST_CHANGE + ASSERTION_CHANGE   bfa2: TEST_CHANGE
[Py  (self or self).assertEqual(1,1) removed]       4b9f: TEST_CHANGE + ASSERTION_CHANGE   bfa2: TEST_CHANGE
[Py  (lambda: pytest)().raises(ValueError) removed] 4b9f: TEST_CHANGE + EXCEPTION_GUARD_CHANGE   bfa2: TEST_CHANGE
[cjs fn-scope  const assert=require('assert'); assert.equal(f(),1) -> assert.ok(f())]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
[cjs fn-scope  require('assert'); assert.throws(()=>f()) -> f()]
  4b9f: TEST_CHANGE + EXCEPTION_GUARD_CHANGE   bfa2: TEST_CHANGE
[cjs  function check(assert){assert.equal(f(),1)} -> assert.ok(f())]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
[mjs  const {default: assert} = await import('node:assert/strict') inside a test, equal -> ok]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
```
  Controls that stayed the same: `self.assertEqual` removal, module-level `const assert = require('assert')`, function-scope `require('node:assert')`, `const {strict: assert} = require('node:assert')`.
- Why it matters: approvals name rules (AC5). A human shown only TEST_CHANGE can approve a weakened assertion without the ASSERTION_CHANGE row being surfaced or covered.
- Every instance: the two helper modules above (Python non-name receivers; Node non-root `assert` bindings and parameters). No such pattern exists in current `tests/**` (`git grep` of `)\.assert`, `require('assert')`), so exposure is for future tests.

## C6

- Lens(es): L3
- Tag: composition-order / doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L3-3
- Summary: The new `--rerun` advice (`tools/check_record.py:27-28`, `docs/development.md`) is printed for every RECORD_INVALID, including torn index tails, bad `--base`, malformed trust context, where `--rerun` cannot help (and a torn index makes each `--rerun` burn a full child run).

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L3-3 (verbatim)

#### H1-R3-L3-3  `--rerun` advice is attached to failures `--rerun` cannot fix, and a torn index is never recovered by it
- Class: composition-order / doc-drift (explicit input `--rerun` versus validation order). Severity: MINOR.
- Location: `tools/check_record.py:27-28` (new text), `docs/development.md` "Corrupt or matching-invalid evidence yields RECORD_INVALID ... explicitly use `--rerun` to append a fresh attempt" (changed in this range), with `tools/h1/recording.py:196-215,256-260` (`--rerun` skips `_latest`, runs the child, and only afterwards calls `_index(directory)` inside the index lock).
- Expected: contract R100 requires `--rerun` guidance for the invalid-attempt recovery (source change, launch failure); AC11 says corrupt evidence is not silently overwritten or retested. The new message and the docs sentence promise that `--rerun` appends a fresh attempt for "corrupt or matching-invalid evidence".
- Actual: one catch-all message is printed for every `Invalid`/`OSError`/`ValueError`/`KeyError`/`TypeError`, including cases where `--rerun` repeats the same refusal. For a torn `index.jsonl` tail (R89 shape) each `--rerun` first runs a full check child, writes a log and attempt file, then raises RECORD_INVALID without indexing it, so the advertised remedy loops and spends a full run each time.
- Reproduction (synthetic repo, controlled child, `check_record.py` CLI; index tail torn by 5 bytes after a valid first record):

```
seed record (0, 'RECORDED')                         logs before 1
[]          exit 2 | check_record: RECORD_INVALID: Verify clean committed inputs, trusted context and immutable artifacts; after restoring inputs, use --rerun to append a new attempt. | logs 1
['--rerun'] exit 2 | (same line)                                               | logs 2
['--rerun'] exit 2 | (same line)                                               | logs 3
```
  Other cases printing the same advice where `--rerun` cannot help:
```
check_record.py --base nosuchrev          -> exit 2, same "use --rerun" text
malformed <git-common-dir>/h1-trust/context.json, default and --rerun -> exit 2, same text both times
```
  (A tampered log or latest pointer is recovered by `--rerun`; only the index-format failure, an invalid base and an invalid trust context are not.)
- Every instance: the single `except` in `tools/check_record.py`; the docs sentence in `docs/development.md` (reuse section).

## C7

- Lens(es): L3
- Tag: behaviour-change (possible spec over-reach)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L3-4
- Summary: Writes through baseline owners inside ordinary new function bodies are now TEST_CHANGE (4b9fcdf accepted). Decided H1-R2-C8 covered module/class-level writes only; new evidence: function-body sites.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L3-4 (verbatim)

#### H1-R3-L3-4  Function-body writes through baseline owners are now refused in ordinary additive tests (Python and Node)
- Class: behaviour-change (possible spec over-reach; contract wording ambiguous, see below). Severity: MINOR.
- Location: Python `tools/h1/syntax.py:123-133` (`mutation`) and `:205-212` (called from the whole-tree `ast.walk`, so it includes function bodies); Node `tools/h1/parser.mjs:93` (`!write:` no longer requires `executed.has(n)`).
- Expected: closed scope clause 4 says recognised API mutation is inspected "also in added function bodies"; clause 5 says ordinary function-body behaviour is "not newly required"; R98 is stated for `os.environ` through a baseline import (its test is module level). H1-R2-C8 closed "writes through an imported module name are flagged in additive code" as intended, but that finding concerned module and class sites. Nothing in the contract or docs says an ordinary new test that assigns into a baseline module-level object is refused (docs row "Python mutation" does not mention function bodies; the Node row does).
- Actual: 4b9fcdf accepted these additive tests; bfa2fa8 refuses them with TEST_CHANGE (baseline `import os`, `CONFIG = {...}`, `def helper`):
```
def test_b():  os.environ["A"]="1"; assert os.environ["A"]     4b9f=0 bfa2=1 TEST_CHANGE
def test_c():  CONFIG["b"]=2; assert CONFIG                    4b9f=0 bfa2=1
def test_d():  sys.modules["fake"]=object()                    4b9f=0 bfa2=1
def test_e():  del CONFIG["a"]                                 4b9f=0 bfa2=1
def test_f():  setattr(helper,"x",1)                           4b9f=0 bfa2=1
def test_p():  helper.calls = 1                                4b9f=0 bfa2=1
Node (baseline const cfg/function helper/import json): test('x',()=>{ cfg.a = 1 }) -> 4b9f=0 bfa2=1
Controls unchanged: CONFIG.update(b=1), local dict writes, monkeypatch.setenv, new-owner writes -> 0
```
- Every instance: the five Python forms above plus the Node `Object.assign`, `Reflect.set`, literal-member and alias writes on baseline module-level owners from inside new function bodies. If the contract intends this, the docs row for Python mutation should say so; if it does not, the function-body arm should be limited to recognised API objects. I report it as a behaviour change the spec text does not clearly ask for.

## C8

- Lens(es): L3
- Tag: behaviour-change (false positive; new binder of accepted H1-R2-C7)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L3-5
- Summary: Python `match` capture names (`MatchAs`, `MatchStar`, `MatchMapping.rest`) are not lexical locals, so writes through a capture named like a baseline name give a false TEST_CHANGE (not given at 4b9fcdf).

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L3-5 (verbatim)

#### H1-R3-L3-5  Python `match` capture patterns are not lexical locals (new instance of accepted class H1-R2-C7)
- Class: behaviour-change (false positive for an independent local; same class as accepted H1-R2-C7, new binder). Severity: MINOR.
- Location: `tools/h1/python_names.py:177-181` (`_visit` declares only `ast.Name` Store/Del and `ExceptHandler.name`); `MatchAs`, `MatchStar` and `MatchMapping.rest` names are never declared, so they resolve to the module owner, then `syntax.py:123-133` records `!owner:<module name>|...`.
- Expected: contract clause 1 (respect lexical scopes) and the C7 correction: a function-local binding named like a baseline module name is not a baseline write; R94/R101 ordinary-addition controls exit 0.
- Reproduction (baseline module has `data = {"a": 1}`; candidate appends a test):

```
def test_m():
    match {"k": object()}:
        case {"k": data}:
            data.attr = 1            4b9f=0  bfa2=1  tests/test_a.py:9: TEST_CHANGE
def test_m2():
    match [1]:
        case [*data]:
            data[0] = 1              4b9f=0  bfa2=1  tests/test_a.py:9: TEST_CHANGE
```
  Control (class attribute named like baseline, written through its own class) exits 0 in both.
- Every instance: `MatchAs`, `MatchStar`, `MatchMapping(rest=...)` binders. The 448 other binder shapes probed (local assign, comprehension, lambda param, for, with, except-as, nested-def param, attribute write on local) are clean, as are the JS block/param/catch/for/switch/class/destructure locals (the only JS diagnostics came from my own mistaken probes that wrote through the first parameter of a `test()` callback, which is the test context and is refused by design).

## C9

- Lens(es): L1
- Tag: spec-intent (miss; counterpart of accepted H1-R2-C7)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L1-3
- Summary: JavaScript `for (helper of ...)` / `for (counter in ...)` identifier targets over baseline bindings are accepted, while Python loop targets and JS plain assignment are flagged. Hunter notes: discard if clause 3 is read as Python-only.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L1-3 (verbatim)

#### H1-R3-L1-3  [spec-intent, MINOR]  JavaScript for-in / for-of identifier targets are not baseline writes
- Location: `tools/h1/parser.mjs` binding-write loop (`targets(n.left ?? n.argument)` handles only AssignmentExpression,
  UpdateExpression and `delete`).
- Expected: closed scope clause 3 retains "loop/with target" among the write rules; Python `for n in [2]: pass` re-binding a
  baseline name is TEST_CHANGE (tested in test_C7_actual_outer_writes_and_parameter_changes_stay_guarded). AC2: added code
  must not replace baseline bindings.
- Actual: `for (helper of [() => 2]);` and `for (counter in {a:1});` assign to the baseline module binding but are accepted.
  The equivalent plain assignment `helper = () => 2;` is flagged.
- Reproduction (base2 = `let counter=0; function helper(){return 1;} assert.equal(helper(),1);`):
  ```
  appended: for (helper of [() => 2]);  for (counter in {a:1});
  $ python tools/check_test_integrity.py --repo <repo> --base base2   -> rc=0
  control appended: helper = () => 2;
  "tests/b.mjs":5: TEST_CHANGE: ...   rc=1
  ```
- Note: the loop-target rule was never implemented for JavaScript at 4403f6c or 4b9fcdf either; I count it as a partly done
  criterion (Python-only reading of a language-neutral clause). If the lead reads clause 3 as Python-only, discard.

## C10

- Lens(es): L4
- Tag: doc-drift / behaviour-change (recorder integration)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L4-3
- Summary: `.scratch/pilot-roadmap/harness/check-records/index.jsonl` is tracked; every recording rewrites it, so the next default request returns DIRTY_TREE instead of reusing. Unit tests leave the index untracked.

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L4-3 (verbatim)

#### H1-R3-L4-3 — recorded-run reuse cannot occur in this repository because `check-records/index.jsonl` is tracked
- Tag: doc-drift / behaviour-change (contract integration). Severity: MINOR.
- Location: `tools/h1/recording.py:34-47` (`clean`: any non-`??` status entry -> not clean) and `recording.py:66,260`
  (`_append_index` rewrites `index.jsonl`); docs `docs/development.md:261-267` ("Reuse only the latest completed matching
  attempt", "first repository-recorder attempt appends its new entry while retaining that index byte prefix");
  `tools/AGENTS.md:15` ("Reuse latest matching evidence").
- Expected: AC7/R50/R58/R90: a default request for a clean SHA with a matching valid (or valid failed) record reuses it
  without a child. Q17 makes tracked artifact modification DIRTY_TREE.
- Actual: at bfa2fa8 `.scratch/pilot-roadmap/harness/check-records/index.jsonl` is a tracked file
  (`git ls-files .scratch/pilot-roadmap/harness/check-records | grep index` -> the index). Every schema-1 attempt rewrites
  it, so the working tree is dirty immediately after the first recording and the next default request returns
  `DIRTY_TREE` (exit 2) instead of reusing; committing the evidence changes HEAD, so the recorded SHA is no longer the
  requested one. The unit tests hide this because their synthetic repos leave the index untracked.
- Reproduction (synthetic repo with tracked, initially empty `.scratch/pilot-roadmap/harness/check-records/index.jsonl`,
  controlled child from tests/h1_support):
  `first : (0, 'RECORDED')` ; `git status --porcelain` -> ` M .scratch/pilot-roadmap/harness/check-records/index.jsonl`
  plus `??` artifacts ; `second: (2, 'DIRTY_TREE')`.
- Impact: documented reuse/serialization behaviour is unreachable in the real repository; reuse needs either an untracked
  index or a documented step (the docs do not say that committing artifacts forfeits reuse). Decide whether this is
  intended under Q17; if so the docs should say reuse applies only while the index stays untracked.

## C11

- Lens(es): L2
- Tag: text matching (unanchored fragment)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L2-3
- Summary: `/test\.(describe|context)$/` in `tools/h1/parser.mjs:41,61` matches `mytest.describe`; an executable statement appended inside an existing user-helper callback is accepted. Lines unchanged since 4b9fcdf (not new in round 3, not at 4403f6c).

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L2-3 (verbatim)

#### H1-R3-L2-3

- ID: H1-R3-L2-3
- Class tag: text-unicode / text matching (unanchored fragment match of a longer name), hostile-input; PRE-EXISTING within the range (the two regex lines are identical at `4b9fcdf`; the guard did not exist at `4403f6c`)
- Severity: MINOR
- Location: `tools/h1/parser.mjs:41` and `tools/h1/parser.mjs:61`: `/test\.(describe|context)$/.test(name(...))` (no `^` or word boundary)
- Expected: AC2 "Existing executable test-body or test-helper edits also require approval"; REVIEW.md "text matching that accepts a fragment of a longer word". Only the recognized node:test `describe`/`context` should have their callback bodies treated as additive-region test containers. A user helper whose callee name merely ends with `test.describe` (`mytest.describe`, `latest.context`, `contest.describe`) is an ordinary executable helper.
- Actual: the unanchored regex matches `mytest.describe`, so the callback of that user helper is split out of the existing unit (shell emptied, body collected separately), and an executable statement appended inside an existing helper callback is accepted as an additive unit (exit 0). The control, a differently named helper `holder.run`, correctly reports `TEST_CHANGE`.
- Reproduction (base and candidate both define a user helper; candidate appends `tearDownEarly();` inside the existing callback):

```
base:      const mytest={describe(n,f){f();}};
           mytest.describe('x',()=>{
             setup();
           });
cand:      ... setup();\n  tearDownEarly();\n ...
fragment describe  mytest.describe  -> (0, [])
control non-describe holder.run     -> (1, [('TEST_CHANGE', 5)])
```

  (Edits that change an assertion inside the same fragment-matched callback still report `ASSERTION_CHANGE` and `TEST_CHANGE`, so the miss is for non-assertion executable edits such as an early `return`, a guard or a removed call.)
- Every instance of the class in the range: the two lines above, the same regex used in `collect` and `executable`. Other JS name tests (`startsWith('test.')`, `^ctx...`, `^globalThis\.(...)`) are anchored. Python equivalents use exact set membership.
- What is new: not on the decided list (H1-R2-C2/C6/C7 concern binding forms, not callee-name matching).

## C12

- Lens(es): L1, L4
- Tag: spec-intent (canonical-module spellings of accepted H1-R2-C1; lower confidence, L4 part borderline vs D6)
- Proposed severity: MINOR
- PRE-EXISTING: no (guard code absent at 4403f6c)
- Hunter finding(s): H1-R3-L1-2, H1-R3-L4-2
- Summary: Known skip APIs reached through a canonical module path the resolver tables omit: `unittest.async_case.IsolatedAsyncioTestCase` base for `skipTest`; `from _pytest.outcomes import *` and `from unittest.case import *`. Merged from L1-2 and L4-2 (same class: module-path coverage of the contract's own API list).

The hunters' text below is reproduced verbatim (file:line, expected, actual, reproduction, instances); hunter severity wording is theirs.

### Source H1-R3-L1-2 (verbatim)

#### H1-R3-L1-2  [spec-intent, MINOR]  `unittest.async_case.IsolatedAsyncioTestCase` is not a recognised skipTest base
- Location: `tools/h1/syntax.py` `known_cases = {'unittest.TestCase','unittest.case.TestCase','unittest.IsolatedAsyncioTestCase'}` (~line 40).
- Expected: closed scope clause 2: "`skipTest` on TestCase/IsolatedAsyncioTestCase (including `unittest.case.TestCase` and
  same-file subclasses/mixins)". IsolatedAsyncioTestCase is defined in `unittest.async_case`; its canonical module path is
  the exact analogue of `unittest.case.TestCase`, which is accepted.
- Actual: a same-file subclass of `unittest.async_case.IsolatedAsyncioTestCase` (module-import or from-import) calling
  `self.skipTest(...)` is not recognised.
- Reproduction:
  ```
  tests/test_async.py:
    from unittest.async_case import IsolatedAsyncioTestCase
    class T(IsolatedAsyncioTestCase):
        async def test_a(self):
            self.skipTest("x")
  $ python tools/check_test_integrity.py --repo <repo> --base base   -> comparison ... ; rc=0
  control (from unittest import IsolatedAsyncioTestCase, same body):
  "tests/test_async.py":4: SUPPRESSION_ADDED: ...   rc=1
  ```
  `pytest -q test_s.py` on the first file: `1 skipped`.
- Instances: `from unittest.async_case import ...` and `import unittest.async_case as a; a.IsolatedAsyncioTestCase`.

### Source H1-R3-L4-2 (verbatim)

#### H1-R3-L4-2 — closed-scope star-import table omits the listed `_pytest.outcomes` (and `unittest.case`) modules
- Tag: registry-drift. Severity: MINOR (lower confidence: depends on reading "known pytest/unittest star imports").
- Location: `tools/h1/python_names.py:7-9` (`STARS` has keys `pytest` and `unittest` only); consumer
  `tools/h1/syntax.py:83-84` (`is_api`) and the skip-name set at `syntax.py` (`'_pytest.outcomes.skip'`, `Skipped`, `xfail`).
- Expected: contract "Closed additive detection scope" clause 1 (known pytest/unittest star imports) with clause 2, whose
  Python API set explicitly lists `_pytest.outcomes.skip`, `Skipped`, `xfail`; docs/development.md:230 and the table row
  "Python suppression" repeat that set. A skip spelled through a star import of a module the contract lists is then
  unrecognised although the same names via `from _pytest.outcomes import skip` are recognised (the two registries disagree).
- Actual (guard on synthetic repos; base has one passing test, candidate adds `test_b`):
  - `from pytest import *` + `skip("x")` -> exit 1 SUPPRESSION_ADDED (control).
  - `from _pytest.outcomes import skip` + `skip("x")` -> exit 1 SUPPRESSION_ADDED (control).
  - `from _pytest.outcomes import *` + `skip("x")` -> `(0, [])`; same with `raise Skipped("x")` -> `(0, [])`.
  - `from unittest.case import *` + `@skip("x")` -> `(0, [])` (`import unittest.case as uc; @uc.skip` is detected).
- Note: contract D6 forbids adding mechanisms for a new evasion example; this is raised only because the omitted module is
  one the closed API list itself names. Drop if the Answerer reads "known star imports" as exactly pytest and unittest.

