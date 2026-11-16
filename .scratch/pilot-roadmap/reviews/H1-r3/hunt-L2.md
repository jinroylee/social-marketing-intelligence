# H1 round 3 — hunt L2 (hostile input)

Review head `bfa2fa8`. Probes ran the real `tools.h1.guard.inspect` / `tools/h1/parser.mjs` from the repository checkout (read-only, `PYTHONDONTWRITEBYTECODE=1`) against synthetic Git repositories under my own scratch directory `.../scratchpad/L2x/`. The pre-round-3 comparison used `git archive 4b9fcdf tools` extracted into that scratch directory.

Findings: 3 (H1-R3-L2-1 and H1-R3-L2-2 are regressions introduced by `js_names.mjs`, new in `4b9fcdf..bfa2fa8`; H1-R3-L2-3 is PRE-EXISTING within the range, present at `4b9fcdf`, and is in the accepted text-matching class).

---

## H1-R3-L2-1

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

---

## H1-R3-L2-2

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

---

## H1-R3-L2-3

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

---

## Probes run that found nothing (for the record)

- Python resolver (`python_names.py`, `syntax.py`) over about 1566 stdlib and repository `.py` files: no exception other than `Invalid`; 29 hand-written constructs (match, PEP 695 type parameters, walrus in comprehensions and classes, `global`/`nonlocal` in classes, `except*`, async forms, star imports in functions and relative imports, NFKC full-width identifiers, bytes/float/None/bool subscripts, odd `setattr`/`vars`/`sys.modules`/`raise` forms): all handled with no crash.
- Python scaling: 40,000 statements 2.4 s, 10,000 functions 1.9 s, 10,000 aliases 0.9 s; essentially identical at `4b9fcdf` (linear, no regression). Recursion ceilings (about 1000 chain links, `elif` at 399, nesting at 100 `if`s, a 5000-digit integer) give `INPUT_INVALID` per Q10 and are identical before and after round 3.
- Ordinary Python additive code (local shadowing of baseline names, parameters, `self` writes in new classes, closures, comprehension and lambda parameters with baseline names, `mock.patch`, `monkeypatch`, new constants and fixtures): all exit 0; the only report was an alias of a baseline module-level object being written (`c2 = client; c2.x = 1`), which is the intended R98 behaviour.
- JS parser: 28 constructs (destructuring defaults, class fields and static blocks, optional chaining, `import.meta`, template literals, labels, getters, `Object.assign`/`defineProperties` with odd arguments, `Reflect`, test options of every shape, destructured subtest context, `process` destructuring, `require` variants, BOM, CRLF, `.cjs` versus `.mjs`): no internal error. Hashbang, regex `v` flag and HTML comments fail `INPUT_INVALID`, consistent with the documented ECMAScript 2022 boundary. Deep nesting of 3000 and 20000-term binary expressions fail `INPUT_INVALID` (resource ceiling, also at `4b9fcdf`).
- CLI abbreviation: `tools/check_record.py --rer`, `tools/check_test_integrity.py --ba x` both print `INPUT_INVALID` (`allow_abbrev=False`).
- Bare `'assert'` specifiers (no `node:` prefix) are not recognized by `imported()`, so a weakened `a.equal(1,1)` -> `a.equal(1,2)` is reported `TEST_CHANGE` rather than `ASSERTION_CHANGE`; the edit is still refused, so I did not raise it.
- JS comment marker regex uses ASCII-only `\b` while the Python one is Unicode-aware, so a marker glued to an accented or CJK character is treated differently per language (`// é type: ignore`-style adjacency only). Both languages flag the space-separated forms that R64 enumerates; I did not report this as it has no real-tool counterpart.
