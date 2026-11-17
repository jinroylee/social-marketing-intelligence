# H1 round 6 hunt, lens L4 (contracts and drift)

Review head 06156b1 (product files last changed at faa8d34); baseline 4403f6c. Scope: `git diff 7c72e7b..06156b1 -- . ':!.scratch'` plus accepted classes across 4403f6c..06156b1. Probes ran against the tracked tools at the review head, over synthetic temp repositories (not inside the repo). No database test, no live call, no trust-store write, no secret file opened.

Disclosure: one `git grep` for `globalThis` was run over the whole tree (not only tracked product paths) and printed lines from earlier review files under `.scratch/pilot-roadmap/reviews/`. I did not open those files and did not use that output.

## Findings (2, both MINOR)

### H1-R6-L4-1 — registry-drift — MINOR
- Where: `tools/h1/parser.mjs:93` (`apiOwner` regex `^globalThis\.(assert|test|it|describe|context)(\.|$)`), against `tools/h1/js_names.mjs:16-17` (round 6 made `suite` a canonical describe export).
- Expected: contract R110 ("Same results as the corresponding describe fixtures"), N4/closed-scope clause 2 ("Canonicalize the known node:test export `suite` to the same suite-definition category as `describe`"). The one hard-coded list of test-API names consumed by the mutation detector was not extended, so the `suite` spelling of the same category gets a different result from `describe`.
- Actual: a write to `globalThis.describe` (and `.test`, `.it`, `.context`) is TEST_CHANGE; the same write to `globalThis.suite` is accepted.
- Reproduction (temp repo, baseline `import {suite} from 'node:test'; suite('s',()=>{});`, head appends one line):
  ```
  python3 tools/check_test_integrity.py --repo <tmp> --base <base>
  --- globalThis.describe=()=>{};
  comparison base=<base> head=working-tree-and-index
  "tests/a.test.mjs":3: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
  --- globalThis.suite=()=>{};
  comparison base=<base> head=working-tree-and-index
  (exit 0, no violation)
  ```
  All other `suite` write forms match describe (`suite=…`, `suite.x=1`, `suite['skip']=1`, `Object.assign/defineProperty(suite,…)`, `Reflect.set(suite,…)` each give TEST_CHANGE).
- Other instances of the class: the regex at `parser.mjs:93` is the only enumerated test-API name list besides `definitions` (`js_names.mjs:16`), which is correct. No Python-side list exists.
- Caveat for severity: `globalThis.<name>` does not alias an imported node:test binding at runtime, so this is spelling parity with the existing `globalThis.describe` entry, not a way to disable an imported suite. No test in `tests/test_h1*.py` covers `globalThis.describe/it/context` (only `globalThis.assert`), so the drift is unobservable to the suite.

### H1-R6-L4-2 — doc-drift — MINOR
- Where: `docs/development.md:242` (table row "Node suppression | test/it/describe/context skip/todo/only calls/options …") and `docs/development.md:235` ("Node definition overloads share one exact test/it/describe/context or subtest identity"); `tools/AGENTS.md` and `tools/h1/AGENTS.md` do not state it either.
- Expected: AC12 ("`docs/development.md` and `tools/AGENTS.md` state … structural detection policy") with the binding closed-scope clause 2, which now includes `suite` as a describe-equivalent recognized export (R110, constraints G1-G2). The doc presents the table as the "Closed recognition boundary" for additive operations.
- Actual: `git grep -n -w suite -- docs/development.md tools/AGENTS.md README.md` finds no mention of the `suite` export (the only hits are unrelated "test suite" prose). The code recognizes it in every spelling the doc lists for describe:
  ```
  import {suite} from 'node:test'; suite('s',()=>{});   + suite.skip('b',()=>{});        -> exit 1 SUPPRESSION_ADDED (line 3)
  import test from 'node:test';    test.suite('s',…);   + test.suite.skip('b');           -> exit 1 SUPPRESSION_ADDED
  import * as t from 'node:test';  t.suite('s',…);      + t.suite.skip('b');              -> exit 1 SUPPRESSION_ADDED
  const {suite}=require('node:test');                   + suite('b',{skip:true},…)        -> exit 1 SUPPRESSION_ADDED
  suite('s',()=>{test('a',…)}) + suite(`s`,()=>{test(`a`,…)})                             -> exit 1 TEST_CHANGE (duplicate)
  ```
  A reader of the closed boundary table would conclude `suite` additions are outside the detector. The round-6 doc edit touched only the Client paragraph (C3).
- Every instance: the two doc sentences above (table row line 242, overload sentence line 235).

## Checked and found consistent (no finding)

Rule registry: `common.RULES` (9 IDs) equals the set emitted in `guard.py`/`syntax.py`, the set in `docs/development.md:225` and `tools/AGENTS.md`; recorder statuses and `evidence.STAGES` match the stage names emitted by `tools/check.py`; counts keys `PYTHON`/`NODE` match the docs; protected path set in `git_inputs.protected` matches `docs/development.md` and contract N2/Q06/Q07; CLI abbreviations are refused in `check.py`, `check_test_integrity.py`, `check_record.py` (exit 2 INPUT_INVALID); diagnostic path escaping covers ESC, DEL, U+0085, U+009B, U+2028 (doc claim holds); `tools/CLAUDE.md` and `tools/h1/CLAUDE.md` are relative symlinks and `tools/check_docs.py` passes; ruff passes; CI workflow, `docs/development.md:7-21`, README and user-guide agree on `fetch-depth: 0`, `npm ci --prefix tools --ignore-scripts`, `SMI_CHECK_BASE` from `tools.h1.ci`, and the roadmap pages now say `--maxfail=0 --continue-on-collection-errors` (R4-C8 stays fixed). The round-6 C3 text ("package-manager caching disabled and the locked tools-only npm parser dependency installed") matches `.github/workflows/checks.yml`.

## Round-6 behaviour probes (all as expected)

- Suite/default identity: about 35 spellings (named, alias, namespace, `.default`, `{default as T}`, `t['suite']`, ``t[`suite`]``, CJS namespace/destructure/alias, local alias const) with `skip`/`todo`/`only`, options `{skip:true}`, position-zero unknown options, callback `t.skip()`: each gives SUPPRESSION_ADDED; ordinary additions inside or beside suites give exit 0; duplicate string/template titles give TEST_CHANGE on both lines; `describe` vs `suite` same title is a duplicate.
- Controls: 25 mock/hook spellings (`mock.fn`, `test.mock.*`, `ns.mock.*`, `cjs.mock.*`, `before/after/beforeEach`, `ns.default.mock.fn`, `mock.test(opts)`) all exit 0.
- Suppressed-region association (`// type: ignore` before describe/suite/context/test.suite/test.describe): test added inside gives SUPPRESSION_ADDED; outside or line shift gives exit 0, identical for all five spellings.
- C2 duplicate titles: `'a'` vs `` `a` `` vs `` `a` `` vs `'\x61'` are duplicates (TEST_CHANGE); interpolated template, numeric titles, `test` vs `it` same title are not registered as duplicates (numeric titles give SUPPRESSION_ADDED per R109).
- Doc-listed Python operations (30+: pytest/unittest skip forms, star imports, `skipTest`, exits/execs, `__dict__`, `vars`, `sys.modules`, `importlib.reload`, lambda/def defaults, broad handlers, markers) each fire the documented rule; ordinary additions and in-body `sys.exit` stay clean as documented.
- C1 `append` collapse: member-chain cost stays linear (2000-link chains in 1.5 s). Note, not raised: the collapse also lets nonexistent chains such as `test.describe.test.skip(…)` resolve as definitions (more detection, never less; no legitimate node:test API is affected).
- Marker regex parity: Python and JS agree on CJK/accent/word-boundary controls; they differ only on exotic whitespace between `type:` and `ignore` (U+001C vs U+FEFF), not a documented behaviour.
- Targeted tests at the head: `pytest tests/test_h1_round6.py tests/test_h1_round4.py` gives 387 passed in 167 s. Full suite not rerun (check record used).
