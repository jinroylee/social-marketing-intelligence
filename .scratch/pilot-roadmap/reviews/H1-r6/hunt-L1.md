# H1 round 6 hunt, lens L1 (spec intent)

Review head 06156b1, baseline 4403f6c. Findings: 2 (S06-RK-L1-1 MAJOR, S06-RK-L1-2 MINOR).

## S06-RK-L1-1 — MAJOR — class: spec-intent / behaviour-change (default-export spelling, sibling of decided H1-R5-C1)

- Tags: spec-intent, behaviour-change.
- File:line: `tools/h1/js_names.mjs:85` (`imported()`: the `node:process` / `process` branch is `ref('api','process',member?[member]:[])`; no `default` normalisation as was added at line 84 for `node:test`). Consumer: `tools/h1/parser.mjs:~121` (`['process.exit','process.reallyExit'].includes(target)`).
- Expected: contract section "Resolution" clause 1 and clause 5 (Termination/replacement): "Node `process.exit` and `process.reallyExit`, including literal computed access and static destructured aliases", resolved through "direct imported names, `as` aliases ... Node namespace/named/destructured bindings"; findings H1-R2-C4 / H1-R4-C3 (termination at definition time) are accepted. Round 6 accepted H1-R5-C1 for exactly this reason: ES `default` / `{default as X}` / `ns.default` / `const {default:X}=...` spellings of a recognised API must resolve to the same identity as the canonical spelling. The fix normalised that only for `node:test`; the other recognised Node API with a default export, `node:process`, still resolves `default` as a literal member name `process.default`.
- Actual: a termination call written through the ES-default spelling of `node:process` is invisible to the guard (exit 0), while the canonical spelling is refused (TEST_CHANGE). A new `process.exit(0)` at module level makes `node --test` pass the file with zero tests, the disabling effect H1-R2-C4 was accepted for. Also affects the same call inside an added describe/context callback (H1-R4-C3 spelling) because the identity is wrong at the resolver.
- Reproduction (literal; temp repo with `tests/a.mjs` = `import test from 'node:test';` + `test('a',()=>{});` committed as base; candidate appends the line shown; command: `.venv/bin/python tools/check_test_integrity.py --base HEAD` run in the temp repo):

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
(each "exit=0" run printed only the `comparison base=... head=working-tree-and-index` line and no diagnostic.)

- All instances of the class found in the range: `node:process` default spellings only (named import alias `{default as p}`, namespace `p.default`, CJS destructure `{default:p}`, and anything derived from them: aliases, destructuring `{exit}=p`, literal computed members, reallyExit). `node:assert` default spellings are unaffected because every `assert.*` spelling is recorded as an assertion by prefix (`assert.default.equal` still starts with `assert.`), verified by reading `parser.mjs` expectation classifier; `node:test` default/suite are correct (differential below).
- Scope note: inside the closed scope (an `as` alias of an imported name for an already-listed termination API; no new mechanism). Fix shape is the same finite normalisation already applied to `node:test` (map `default` to no member for `node:process`/`process`, also for namespace members).
- New evidence versus decided list: H1-R5-C1 covered only `node:test`; H1-R2-C4 and H1-R4-C3 were accepted with other spellings. This is a spelling of an accepted class that the round-6 correction did not reach.

## S06-RK-L1-2 — MINOR — class: doc-drift

- File:line: `docs/development.md:235` and `docs/development.md:242` (the "Node suppression" row of the "Closed recognition boundary" table), also `docs/development.md:237` (resolution paragraph) and `tools/h1/AGENTS.md:7`.
- Expected: AC12 (docs state the structural detection policy) and contract N4/R110: the closed recognition boundary includes the `node:test` export `suite` (canonical `describe` category) and the default-export member spelling. The docs describe the boundary as closed and list only "test/it/describe/context".
- Actual: the documentation never mentions `suite` or the default-export spelling, so a reader of the "closed" list concludes `suite.skip(...)` / `T.skip(...)` (default import) are not guarded, while the code refuses them.
- Reproduction:

```
$ git grep -n -i "suite" -- docs/development.md tools/AGENTS.md tools/h1/AGENTS.md
docs/development.md:15:... a silently skipped test suite.
docs/development.md:38:... parallel suite processes can interfere.
docs/development.md:46:... run the whole suite without `--maxfail`.
(no line about the node:test `suite` export; line 242: "| Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly ... |")
probe: import {suite as S} from 'node:test';S.skip('d',()=>{});  -> exit=1 SUPPRESSION_ADDED@tests/n.mjs:1
```
- Instances: docs/development.md:235, :242; tools/h1/AGENTS.md:7 ("All definition and suite consumers use the same exact recognized-identity predicate" does not name the alias). Severity MINOR: documentation omission, behaviour is stricter than documented.

## Probes run (controls that held, no finding)

All with synthetic repos through `tools.h1.guard.inspect` (tests/h1_support.Repo) or the CLI `tools/check_test_integrity.py`; none touched the real trust store; no database tests; no provider calls.

1. Differential `describe` vs `suite` across 8 spellings (named, import alias, `{suite as describe}`, namespace member, default member, template-literal member, plus `describe` forms) x 17 fixtures (add independent nested test, duplicate nested static title, nested skip, nested suite, changed assertion, removed test, function-expression/async/options-in-middle callbacks, exit in suite, unknown options at position zero, shadowing `test`, suppression comment inside region, const added, context `t.skip()`, `t.diagnostic`, hook `before`): identical rule sets for every spelling ("OK" for all 17).
2. 28 further `suite`/default spellings (default+namespace import, assignment/local/function-scope aliases, nested destructuring, default value patterns, CJS destructure, computed `['suite']`/`` [`default`] ``, `suite.describe.skip`, context `t.test.skip`, `const {skip}=t`, `t['skip']()`, `runOnly`, template/concatenated/unknown titles, `process.exit` and destructured `exit` in suite): all refused as the corresponding describe/test fixture; only `const S={suite};S.suite.skip(...)` (object wrapper, outside the closed list) and `S(()=>{})` (no title, no options, clean per contract) exit 0.
3. R110 suite controls: `S(opts,..)`, `S(c.name,..)`, `S(makeTitle(),..)`, `S(1,..)`, `{skip:true}` refused; `{skip:false}`, `before`/`mock.fn`/`S.before`/`S.mock.fn`/`S.unlisted.describe(...)` clean.
4. Old (7c72e7b) vs new (06156b1) parser output on 29 snippets x 6 import headers and on every tracked `tests/**/*.mjs`: tests/client files identical; the only differences are the intended default/suite/template-title registration and the member-chain collapse (`test.test.test.skip` -> `test.test.skip`). Noted, not reported: the collapse also makes `describe.test(..)`, `it.it(..)`, `test.test.test(..)` look like definitions (conservative direction only; no evasion, no refusal of any real API).
5. Static duplicate titles: `test('k')`+``test(`k`)``, template vs string, unicode `café` vs `café` (distinct), interpolated/concatenated titles (clean, R108).
6. Streaming correction: read `events.py` / `recording.py`; no remaining `read(65536)` in `tools/` (git grep); `read1` returns only on data or EOF; frame offsets use `len(chunk)`. Ran `tests/test_h1_round2.py tests/test_h1_round4.py` with `-p no:cacheprovider`: 374 passed in 139s (regression check of earlier accepted reproductions). Did not rerun the full suite; the check record `harness/check-records/bceafd19de47.json` (exit 1 at the guard, 22 PROTECTED_CHANGE, expected until sign-off) was read only.
7. Docs C3: `docs/development.md:7,17,190,194,213`, `README.md:32`, `docs/user-guide.md:1014`, `.github/workflows/checks.yml:42,36` (package-manager-cache false, `npm ci --prefix tools --ignore-scripts`), `tools/package.json`/lock acorn 8.15.0: consistent.
8. Spec 1a-1c, 2 and CLI base precedence on a Python fixture (`assert x == 1` to `assert x`, removed `pytest.raises`, narrowed parametrize, deleted test, skip/skipif/xfail/`type: ignore`/`pragma: no cover`, bare/`Exception`/tuple/`builtins.BaseException`/`except*`, protected paths including `.claude/`, `.codex/`, `.cursor/`, `.agents/`, `.github/`, nested `AGENTS.md`/`CLAUDE.md`/`conftest.py`, `tools/check.py`): all refused; CLI default `HEAD~1`, `SMI_CHECK_BASE` env, `--base` over env, `--head` behave as the spec requires.
9. Test-gap, not reported as a finding (behaviour verified correct by probe 3): `tests/test_h1_round6.py` has no suite-specific position-zero unknown-options fixture and no suite hook/mock control, although R110 lists them (they pass when run by hand).
