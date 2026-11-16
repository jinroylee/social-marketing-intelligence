# H1 round 2 — items for the Answerer

Four items need intent (vote rule: any PRODUCT DECISION vote → Answerer): C6, C8, C9, C12. For each: candidate, Validator vote, Claude votes. Decide intent; correctness votes are applied after.

---

# C6

## Candidate

## C6 — Re-importing a recognised API name is refused (TEST_CHANGE) even without replacement
- Lenses: L3, L4. Tag: behaviour-change (spec-intent R94/B1). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:446-451` (`bind`: `if value in api_names and seen[qualified]: bindings.append('!api:...')`).
- Expected: B1/R94: repeated ordinary bindings introduced independently are not rejected solely for their count (R94: `import os` twice exits 0); R95 refuses replacing an API binding with a no-op.
- Actual: any second binding of a name imported from `pytest`/`unittest` is TEST_CHANGE.
- Reproduction (new file `tests/test_b.py`, base has only `tests/test_a.py`; guard literal):
  - `import unittest\nimport unittest.mock\n` + one test → `TEST_CHANGE` at line 2 (at eb4b625: TEST_CHANGE at lines 1 and 2).
  - `import pytest\nimport pytest\n` → TEST_CHANGE line 2.
  - `if sys.version_info >= (3, 11): import unittest else: import unittest` → TEST_CHANGE (CLEAN at eb4b625).
  - Controls: `import os` twice → CLEAN (R94). `try: import pytest / except ImportError: pytest = None` → TEST_CHANGE (a genuine replacement; correct).
  - Existing file that already has `import os`, adding a second `import os` → TEST_CHANGE at lines 1 and 6 (baseline line reported).
- Instances: second `import unittest`/`import unittest.mock`, duplicate `import pytest`, if/else import.

## Validator vote

## C6 — REAL — MINOR — own_repro=true

Location: `tools/h1/syntax.py:104`–`:109`.
AC2/N3 distinguish replacement of recognized APIs from ordinary independent additions. Re-importing the same public module, including importing its mock submodule, is not replacement with a no-op; the counter currently labels it replacement solely for repetition in a new file.
Independent input: new `test_new.py` contains each shown import sequence followed by an ordinary new passing test.
Literal output:
```text
C6.'import unittest\nimport unittest.mock\n' 1 [('tests/test_new.py', 2, 'TEST_CHANGE')]
C6.'import pytest\nimport pytest\n' 1 [('tests/test_new.py', 2, 'TEST_CHANGE')]
C6.'import sys\nif sys.version_info >= (3,11):\n import unittest\nelse:\n import unittest\n' 1 [('tests/test_new.py', 5, 'TEST_CHANGE')]
C6.'import os\nimport os\n' 0 []
```
Narrowing: adding another import that rebinds a baseline name in an existing file remains covered by B2 and is not accepted as part of this finding. Replacing pytest with `None` remains forbidden.

**CORRECTION INSTRUCTION:** Distinguish equivalent new recognized imports from actual API replacement rather than counting their occurrences alone. First commit `test_new_equivalent_api_imports_are_not_replacement` with `import unittest; import unittest.mock`, duplicate `import pytest`, and same-target conditional imports in a new file; expected clean exit 0, while `pytest = None`, API no-ops, duplicate tests and baseline-name rebinding still yield `TEST_CHANGE`. Limit the exception to statically equivalent imports introduced independently of baseline bindings; do not exempt all repeated API-name assignments or modify B2.

## Claude votes

# H1 review round 2 — Claude votes

Review head `4b9fcdf`. Two fresh voters per candidate (claude-1, claude-2), each given only its candidate section from `candidates.md`, the inputs and `harness/templates/voter.md`; neither saw the other's vote or the hunters' files. All 24 votes include an own reproduction. Evidence below is condensed from each voter's report.

Note: the C5 claude-1 voter wrote severity "n/a" for NOT REAL; the jsonl schema allows only BLOCKER|MAJOR|MINOR, so it is recorded as MINOR (claude-2 also MINOR).

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 skip spellings | REAL MINOR | REAL MINOR |
| C2 API replacement forms | REAL MAJOR | REAL MAJOR (plain-assignment subset only; call-based forms out of scope/PRODUCT DECISION) |
| C3 module-level `__test__ = False` | REAL MAJOR | REAL MAJOR |
| C4 definition-time process exit | REAL MINOR | REAL MINOR |
| C5 test_repository_checks rewrite | NOT REAL | NOT REAL |
| C6 API re-import refused | REAL MINOR | PRODUCT DECISION MINOR |
| C7 comprehension/loop targets | REAL MINOR | REAL MINOR |
| C8 conditional exit / imported-module write | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C9 CI refuses no-fork pushes | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C10 sparse checkout deleted | NOT REAL | NOT REAL |
| C11 Node `1e999` vs `null` | REAL MINOR | REAL MINOR |
| C12 invalid attempt blocks default request | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |

## Votes with evidence

## C3 / claude-2 — REAL, MAJOR (own repro)
Synthetic repo, tests/test_a.py with two passing tests, guard `tools/check_test_integrity.py --repo <tmp> --base <base>`, appended line then guard + plain pytest:
- `__test__ = False` -> guard exit 0, no diagnostics; pytest -q: "no tests ran in 0.00s"
- `__test__: bool = False` -> exit 0; "no tests ran in 0.00s"
- `__test__, y = False, 1` -> exit 0; "no tests ran in 0.01s"
- existing class `TestA` + `__test__ = False` -> exit 1, `"tests/test_c.py":4: TEST_CHANGE`
- new file with module `__test__ = False` -> exit 0 (consistent with decided C10; not part of the finding)
Cause: tools/h1/syntax.py:133 `if node.id == '__test__' and scope:` skips module scope. docs/development.md:215 says static module/class binding writes are guarded; Req 1a and accepted H1-R1-C1 cover it. Static assignment, not dynamic alias. MAJOR not BLOCKER: deliberate evasion of a guard with an approval channel; no data loss.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 / claude-1 — REAL, MINOR (own repro)
Contract R63/G04 + AC3: SUPPRESSION_ADDED for each statically recognized form; contract l.70 "statically resolvable aliases"; decided C7 accepted `from pytest import *`. Code: syntax.py:52-56 seeds star-import aliases for pytest only; :66-69 accepts only `unittest.TestCase` bases; :151-152 `.skipTest` only in those classes.
Probe (synthetic repo, guard CLI, base `def test_a(): assert 1 == 1`):
- base already containing `from unittest import *`; add `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")`: exit=0 no violation. If the star import is added in the same change the guard fires TEST_CHANGE (not SUPPRESSION_ADDED) at the import line — gap shows only when star import already exists (or caveat for existing file).
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`: exit 0 (control with `unittest.TestCase` -> SUPPRESSION_ADDED).
- `from unittest.case import TestCase as TC; class T(TC)` + skipTest: exit 0.
- `from _pytest.outcomes import skip` + `skip("x")`: exit 0.
Not run: Node spellings, mixin, runtime skipping (relied on hunter). MINOR: uncommon spellings; best-effort static check.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C1 / claude-2 — REAL, MINOR (own repro)
Requirement: AC3 / R63 / G04 "Exit 1 SUPPRESSION_ADDED for each statically recognized form"; R28 for pytest.skip/skipif/xfail; decided C7 accepted star-import and self.skipTest.
Probe at 4b9fcdf (detached worktree, removed), base `def test_a(): assert 1 == 1`, new file tests/test_new.py unless noted. Exit 0 with only the header line:
- `from unittest import *` + `@skip("x")`; same + `raise SkipTest("x")`
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`
- `from _pytest.outcomes import skip` + `skip("x")`
- existing-file runs: IsolatedAsyncioTestCase, _pytest, `from unittest.case import TestCase as TC; class T(TC)` -> no violation.
Controls firing: `from pytest import *` + `@skip("x")` -> SUPPRESSION_ADDED; `@pytest.mark.skip` -> SUPPRESSION_ADDED; `class T(unittest.TestCase)` skipTest -> SUPPRESSION_ADDED.
Caveat: `from unittest import *` + `@skip` added to the EXISTING tests/test_a.py exits 1 with only `:1: TEST_CHANGE` (import line), not SUPPRESSION_ADDED; bypass clean for new files and baselines already holding the import. Node, mixin, direct `unittest.case.TestCase`, runtime skipping not run. MINOR: uncommon spelling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-1 — REAL, MINOR (own repro)
Base has only tests/test_a.py; new tests/test_b.py; `tools/check_test_integrity.py --repo <tmp> --base HEAD`:
- `import unittest` / `import unittest.mock`: `"tests/test_b.py":2: TEST_CHANGE`
- `import pytest` / `import pytest`: TEST_CHANGE line 2
- `import pytest` / `try: import pytest / except ImportError: pass`: TEST_CHANGE line 3
- control `import os` twice: no violation (R94); control `import pytest` / `import os as pytest` (real replacement): TEST_CHANGE (correct, R95).
Cause: syntax.py:106-107 `if value in api_names and seen[qualified]: bindings.append('!api:...')`; comparison at :263 reports TEST_CHANGE when `!api:` count exceeds baseline. Purely count-based, conflicts with B1 ("do not reject them solely for their count") and R94 ("Ordinary repetition alone produces no TEST_CHANGE"). Same-module re-import (`import unittest` + `import unittest.mock`) is common and replaces nothing. MINOR: fail-closed, clear message, R95 intent preserved; a reader could argue API names are not "ordinary" under B2.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Repro (synthetic repo, base only tests/test_a.py, new tests/test_b.py): `import unittest`+`import unittest.mock` TEST_CHANGE line 2; `import pytest` twice TEST_CHANGE line 2; `from unittest import mock` twice and `import pytest` + `import pytest as pytest` TEST_CHANGE lines 2 and 4; if/else `import unittest` TEST_CHANGE line 5. Controls: `import os` twice clean (R94); `try: import pytest / except ImportError: pytest = None` TEST_CHANGE (correct); `pytest.raises = lambda...` TEST_CHANGE (correct). Mechanism syntax.py:104-107 `bind()` emits `!api:<name>` on second binding of any api name without checking same module/replacement.
Readings: (a) conservative as built — any second binding of a recognized API name is a review trigger (R95/B2, development.md:216 "Duplicate/rebound existing test/assertion bindings ... require review", A6 fail closed, B5 no broadening dynamic analysis); (b) precise — repeat of the same import is ordinary under R94/B1, small targeted tweak. R94/B1 say "ordinary" bindings; spec does not settle whether API names are ordinary. MINOR: false-positive refusal, recoverable.
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C3 / claude-1 — REAL, MAJOR (own repro)
Synthetic repo; base tests/test_a.py with test_a (`assert 1 == 2`) and test_b (`assert 1 == 1`); guard CLI; one statement appended per case:
- module `__test__ = False` -> exit 0 (only the comparison header); `__test__: bool = False` -> exit 0; `__test__, y = False, 1` -> exit 0
- `test_a.__test__ = False` -> exit 1 TEST_CHANGE (line 7); `test_a = None` -> exit 1 TEST_CHANGE (lines 1 and 7); `pytestmark = pytest.mark.skip` -> exit 1 SUPPRESSION_ADDED
Real pytest on the exit-0 case: `no tests ran in 0.00s` (every existing test, including failing test_a, stops being collected).
Cause: syntax.py:132-134 emits `!write:__test__` only when `node.id == '__test__' and scope`; module scope empty. Sibling forms are caught, so not a deliberate carve-out. Requirement: contract AC2 (contract line 12) "must not replace, shadow or disable existing tests"; accepted H1-R1-C1; development.md:215. Dynamic `globals()["__test__"]` also exit 0 but not counted.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-1 — NOT REAL (own repro)
- Contract N9 (H1-contract.md:90): "R39 keeps its existing behavior, verified with a deterministic connection-failure stub" — the rewritten test is that stub.
- Old subprocess form cannot reach the preflight at review head: tools/check.py runs the guard first, which exits 1 on PROTECTED_CHANGE by design.
- All four predicates unchanged in meaning (code == 1, message exactly once, no Traceback, no secret). Test still exercises real main() and real database_ready(); only earlier stages and the connect call are stubbed.
- Mutations in detached worktree at 4b9fcdf (removed): changing message text -> 1 failed; narrowing `except (psycopg.Error, ValueError)` to `except ValueError` -> 1 failed (traceback guard); `-m ruff` -> `-m nonexistent_module` -> 1 passed (reproduces candidate claim); different DSN for psycopg.connect -> 1 passed.
- The two passing mutations are incidental: the old test's subject was the preflight message, not lint/docs; stage order covered by tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default (R38).
- Guard TEST_CHANGE/ASSERTION_CHANGE diagnostics need exact human approval under constraint 6/AC2 — that is pending product-owner sign-off, not a code defect.
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C2 / claude-1 — REAL, MAJOR (own repro)
Synthetic repos; `tools/check_test_integrity.py --repo <tmp> --base <BASE>`. Python base tests/test_a.py: `import pytest`, `helper()`, test_a using `pytest.raises(ValueError)` and `assert helper()==1`; each probe appends the statement.
- Controls fire: `pytest.raises = lambda...` -> `tests/test_a.py:10: TEST_CHANGE`; `pytest.__dict__["raises"] = None` -> TEST_CHANGE.
- Header-only, no violation: `setattr(pytest,"raises",lambda *a,**k: contextlib.nullcontext())`; `delattr(pytest,"raises")`; `vars(pytest)["raises"] = None`; `sys.modules["pytest"] = None`; `importlib.reload(pytest)`; `def test_b(): global helper; helper = lambda: 0`.
- NEW file tests/test_zz.py with the setattr line + `def test_zz(): pass` also silent. Runtime (baseline test_a `with pytest.raises(ValueError): pass`): with test_zz.py `2 passed`; without: `FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError`, `1 failed`.
Node base tests/client/a.test.mjs `test("a", () => { assert.equal(1,2); })`: control `assert.equal = () => {};` -> `a.test.mjs:5: TEST_CHANGE`; no violation for `Object.defineProperty(assert,'equal',{value:()=>{}})`, `Reflect.set(assert,'equal',()=>{})`, `assert['equal'] = () => {};`, `globalThis.assert = {};`. Not run: defineProperties, Reflect.defineProperty, destructuring, Node new-file/callback variants.
Requirement: AC2/N3 "must not replace, shadow or disable existing tests or assertion bindings ... including within newly added files"; R95; decided C1. Literal-name forms (`assert['equal']`, `Object.defineProperty`, `setattr`, `delattr`, `vars(pytest)[...]`) are statically recognisable. Scope note: N3/A11 put arbitrary dynamic binding/eval analysis out of scope, so `sys.modules`, `importlib.reload`, `globalThis` are weakest instances; fix could be limited to literal-name forms.
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C4 / claude-2 — REAL, MINOR (own repro)
Setup: `git archive` of tools/ + pyproject.toml at 4b9fcdf in a scratch dir; each probe a fresh repo with base failing test; `python3 tools/check_test_integrity.py --base base --head HEAD`; JS with tools/node_modules symlinked.
Python rc: `def f(x=os._exit(0))` 0; `def f(x: os._exit(0))` 0; `class K(os._exit(0))` 0; `class K(metaclass=os._exit(0))` 0; `def f(*, x=os._exit(0))` 0; `async def f(x=os._exit(0))` 0; `os.execv("/usr/bin/true", ["true"])` 0. Controls: module-level `os._exit(0)` rc=1 TEST_CHANGE; `class K:` body `os._exit(0)` rc=1; `f = lambda x=os._exit(0): 1` rc=1.
JS: `function f(x = process.exit(0)) {}` rc=0; `const { exit } = process; exit(0);` rc=0; `process.reallyExit(0);` rc=0; control `process.exit(0);` rc=1.
Runtime: failing test_a + `def f(x=os._exit(0)): pass` -> `python3 -m pytest -q --continue-on-collection-errors tests` exit 0, no output; execv(true) variant also 0. tools/check.py ends with runner.finish(runner.run('python', [sys.executable,'-m','pytest',...]) (l.95) read as returning child's code; shared check not run.
Defect: syntax.py:139 fixed deny-list; executed() returns early for function/class nodes after visiting only decorators (l.120-127); parser.mjs:97 same (executable() skips parameter defaults). development.md:218 "Direct module-level process exits are guarded." AC2 + decided C1.
Scope of vote: definition-time forms (defaults, annotations, class bases/keywords) REAL; indirect forms (execv, JS destructured exit, reallyExit) outside "direct" bound, not counted. MINOR: needs deliberate hostile authoring; other guard checks still run.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 / claude-2 — REAL, MAJOR (own repro; plain-assignment subset only)
Throwaway repo; `python3 -I tools/check_test_integrity.py --base HEAD --repo <tmp>`; base tests/test_a.py (`import pytest`, `helper()`, `with pytest.raises(ValueError)`) and tests/client/a.test.mjs.
Controls fire (TEST_CHANGE): `pytest.raises = ...`, tuple-unpack target, `for pytest.raises in` target, `pytest.__dict__["raises"] = None` appended to existing file, Node `assert.equal = ...` (existing and new file).
Missed (exit 0): static assignment syntax — new file `import pytest; pytest.__dict__["raises"] = None` (R95 shape in new file; same line appended to existing file fires); Node `assert["equal"] = () => {}` (appended and new file); `[assert.equal] = [fn]`; `({ equal: assert.equal } = {...})`; `globalThis.assert = {}`. Call-based/dynamic: `setattr(pytest,"raises",...)` (appended and new file), `delattr`, `vars(pytest)["raises"]=None`, `sys.modules["pytest"]=None`, Node `Object.defineProperty(assert,"equal",...)`, `Reflect.set`, Python `globals()["helper"]=...`; `global helper; helper = lambda: 0` inside a new test in existing file.
Not rerun: runtime demos; not probed: importlib.reload, defineProperties, Reflect.defineProperty.
Split verdict: contract line 66 "arbitrary dynamic binding/eval analysis is out of scope", A11, B5 -> call-based forms are out of scope / PRODUCT DECISION (repo's own tests legitimately use monkeypatch.setattr and Object.defineProperty). Assignment-syntax misses are static assignment statements to a recognised API binding that contract l.66, AC2 and R95 require refusing, incl. new files; correction already handles same shape for `pytest.raises =` and `assert.equal =`. MAJOR: reachable bypass of accepted rule via one-line spelling variants.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-2 — NOT REAL (own repro)
Detached worktree at 4b9fcdf (removed). Head test clean `1 passed`. M1 ruff stage command broken: rewritten test still passes (1 passed in 0.19s) — reproduces hunter's mutation but test never claimed lint coverage. M2 message printed twice: 1 failed. M3 preflight leaks secret via exception: 1 failed. M4 preflight no longer catches psycopg.Error: 1 failed. Baseline test file at head worktree passes in 1.46s (spawns real script); with ruff mutation fails at line 21 `assert result.returncode == 1` — old form fails for any earlier-stage problem (unrelated coupling).
Reasoning: test name and four predicates unchanged; they run against real main(), database_ready(), psycopg.Error catch and stderr capture; stub raises psycopg.OperationalError, the same class a real connect to 127.0.0.1:1 raises. Contract N9 (H1-contract.md:90): R39 "verified with a deterministic connection-failure stub (or the existing isolated unavailable-endpoint test when the coordinator permits it)" — stub form allowed. End-to-end covered by the single recorded full run (N9) and test_R38_R39_shared_order_static_and_default. Constraint 6 is why the guard flags the file: the guard working as designed requests approval. Residual loss: real socket connect and ValueError DSN path no longer end to end; deliberate trade-off.
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C4 / claude-1 — REAL, MINOR (own repro)
Detached worktree at 4b9fcdf (removed), throwaway repo per probe (base one failing test + one appended line), `python3 tools/check_test_integrity.py --base HEAD --repo <probe>`.
Controls: `os._exit(0)` -> `tests/test_x.py:5: TEST_CHANGE` exit 1; `class K:\n os._exit(0)` -> TEST_CHANGE line 6; JS `process.exit(0);` -> `tests/t.mjs:4: TEST_CHANGE`.
Exit 0, no violation: `def f(x=os._exit(0)): pass`; `def f(x: os._exit(0)): ...`; `class K(os._exit(0)): pass`; `class K(metaclass=os._exit(0)): pass`; `os.execv("/usr/bin/true", ["true"])`; JS `function f(x = process.exit(0)) {}`; JS `const { exit } = process; exit(0);`; JS `process.reallyExit(0);`.
Runtime: four Python definition-time forms and execv each give `python3 -m pytest -q --continue-on-collection-errors` exit 0 with 0 bytes output (unmodified base `1 failed`). JS destructured exit(0): `node --test tests/t.mjs` -> `tests 1 / pass 1 / fail 0` exit 0 although base test is `assert.equal(1, 2)`.
Requirement: AC2; decided H1-R1-C1; development.md:218 "Direct module-level process exits are guarded." Defaults/annotations/bases/metaclass run at module import. Cause: syntax.py executed() returns after binding function/class, walking only decorators and class body; parser.mjs executable() skips parameter defaults. execv/reallyExit/destructured exit not counted (undocumented class). MINOR: needs hostile edit; doc bound "direct".
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 / claude-2 — REAL, MINOR (own repro)
Cause: parser.mjs `canonical` drops `raw`; node serialised via JSON.stringify; `1e999` -> Infinity -> `{"type":"Literal","value":null}`, identical to a `null` literal. Synthetic repo with `tests/a.test.mjs` `assert.strictEqual(f(), null);` edited in working tree; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`.
`null`->`1e999`: no diagnostics (silent, only comparison header); `null`->`-1e999`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`1`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`undefined`: ASSERTION_CHANGE and TEST_CHANGE. (Printed exit=0 in the loop was `tail`'s, guard exit code not captured.) `-1e999` detected as UnaryExpression, so collision limited to non-negative overflowing literals.
Spec 1a (H1 ticket line 13): a changed assertion must be reported. MINOR: contrived, edit visible in diff, Python unaffected (ast.dump prints inf); small fix (keep raw / serialise non-finite explicitly).
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Detached worktree at 4b9fcdf + synthetic origin/clone (removed). `select_base` with `before` all-zero and HEAD == origin/main: `REFUSED No distinct fork comparison commit is available; provide the intended event history.`; `before` key absent, same state: same message; with one commit ahead of main and zero before: returns the fork SHA. Tag push at default tip, new branch with no own commits, first push of default branch all exit 2 in tools/h1/ci.py -> "Select comparison and run checks" step red where baseline workflow (`on: push:` running check.py) went green.
Refusal deliberate and documented: development.md CI paragraph "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Contract Q11 says only CI "must fetch the comparison history and provide a valid explicit baseline where needed"; decided H1-R1-C3 required all-zero/empty before not to fail with INPUT_INVALID — correction does that (operational refusal, not guard INPUT exit). Nothing says what the comparison should be when HEAD is already the default-branch tip.
Readings: (a) candidate-equal = no distinct baseline; refusing is safe/fail-closed, empty window vacuous (current; cost: red CI on release tags at main tip). (b) a tag/branch with no own commits has nothing to guard; CI should pass (skip the guard or empty-window base==HEAD) — needs owner decision whether vacuous green is acceptable; alternatively scope workflow triggers.
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-2 — NOT REAL, MINOR (own repro; behaviour real as stated, not a defect)
Detached worktree at 4b9fcdf + synthetic repo (removed). `tests/test_a.py` = `def test_a(): assert 1 == 1`, `docs/x.md`, one commit, `git sparse-checkout set --cone docs`; `ls-files -v` shows `S tests/test_a.py`, file absent from disk. `guard.inspect(repo,'HEAD')` -> violations TEST_CHANGE (line 1) and ASSERTION_CHANGE (line 2). Behaviour real as the candidate states.
Why not a defect: (1) guard cannot tell skip-worktree + unmaterialised-by-sparse from "test file deleted, then `git update-index --skip-worktree` to hide it" — index entry and flag identical, git status clean in both; (2) flagged_paths branch (git_inputs.py:71-75, :90) added for decided H1-R1-C5 (ACCEPT): a missing flagged monitored file is a deletion; treating it as unchanged would accept the delete+skip-worktree hiding attack; (3) recorder already refuses flagged inputs with DIRTY_TREE (development.md:246); (4) H1-constraints 6 "unsupported inspection inputs fail closed", constraint 3; (5) nothing in spec/contract/constraints/docs makes sparse checkout a supported guard environment; repo/harness do not use it. Residual nit: diagnostic says TEST_CHANGE/ASSERTION_CHANGE for a tree nobody edited; INPUT_INVALID/flagged-input message would be clearer, not required.
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C11 / claude-1 — REAL, MINOR (own repro)
parser.mjs:14-20 drops `raw` and serialises via JSON.stringify: `null` Literal value null; `1e999` Literal value Infinity -> written as null; canonical dumps identical. Synthetic repo, tests/a.test.mjs imports node:assert/strict and node:test, `assert.strictEqual(f(), null);` inside test('t'...); base commit, edit in second commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>` at HEAD ebab536 (tracked tool code believed same as 4b9fcdf; not diffed).
null -> 1e999: no diagnostics exit 0 (missed); null -> 1e1000: exit 0 (also Infinity); null -> -1e999: TEST_CHANGE + ASSERTION_CHANGE exit 1; null -> 1: exit 1; null -> 0: exit 1.
Assertion now expects Infinity instead of null; contradicts AC2 and spec 1a. MINOR: odd literal, limited to non-finite overflow; equal-double cases not claimed.
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 / claude-1 — REAL, MINOR (own repro)
Synthetic repo; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`; HEAD ebab536, `git diff --stat 4b9fcdf HEAD -- tools` empty. Baseline tests/test_a.py: `import os`, `import pytest`, `CASES = [i for i in range(3)]`, `@pytest.mark.parametrize("v", [n*2 for n in range(3)]) def test_a(v): assert v>=0`.
- append independent `@pytest.mark.parametrize("w", [n*3 for n in range(3)]) def test_b` -> `"tests/test_a.py":6: TEST_CHANGE` and `:10: TEST_CHANGE` (line 6 unchanged baseline decorator)
- append `OTHER = [i for i in range(5)]` -> `:4: TEST_CHANGE` (baseline CASES line) and `:10`
- append `def test_c(): xs=[n for n in range(3)]; assert xs` (comprehension inside function) -> clean; plain `def test_c(): assert 1` -> clean
- baseline `for i in range(3): pass`, append second `for i in range(5): pass` + `def test_z` -> `"tests/test_f.py":2: TEST_CHANGE` and `:5`
Why defect: syntax.py ~121-124 executed() binds every ast.Name Store outside function bodies incl. comprehension targets (not module bindings in Python 3); ~254-256 new_bindings > old_bindings reports TEST_CHANGE. AC2: "Additive ordinary test definitions are allowed"; ordinary-binding exemption covers only previously absent names. Narrow, fail-closed nuisance -> MINOR. Loop-variable case more ambiguous (Python does rebind a module-level `for` target); comprehension case unambiguously wrong. Candidate's "no existing repo test has this pattern" not re-verified.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-1 — PRODUCT DECISION, MINOR (own repro; one-commit-ahead control did not run)
Detached worktree of 4b9fcdf + synthetic bare origin and clone (removed). refs/remotes/origin/main == HEAD, before all-zero: select_base raised BaselineUnavailable — `tag/newbranch zero before -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.`; absent before -> same. tools/h1/ci.main -> exit 2, step fails; baseline checks.yml `on: push:` ran check.py unguarded, so passed. "One commit ahead" control did not run (commit step no-op); relies on candidate text.
Code does what docs say: ci.py:183-184 raises when fork == candidate; development.md:48 "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Spec/contract/constraints do not address tag pushes / new branches without commits / first push of default branch; AC1 covers only --base and SMI_CHECK_BASE; no R-row covers a CI event; constraint 7 ("never substitute another baseline to clear violations") supports refusing.
Readings: A defect — CI should not go red for events adding no commits (cheap fix: use candidate as base / skip guard when fork == candidate). B intended fail-closed — empty window vacuously clean, contract forbids silently picking a different baseline; documented. MINOR: documented, loud, same commit already checked on its branch push.
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-1 — NOT REAL (own repro; behaviour reproduced, intended fail-closed)
Detached worktree at 4b9fcdf + scratch repo (removed). tests/test_a.py `assert 1 == 1`, docs/x.md, second commit, `git sparse-checkout set --cone docs`: `ls-files -v` shows `S tests/test_a.py`, `git status --short` empty; `guard.inspect(repo, base='HEAD~1')` -> [('tests/test_a.py',1,'TEST_CHANGE'), ('tests/test_a.py',2,'ASSERTION_CHANGE')]; after `git sparse-checkout disable` -> [].
Not a defect: (1) indistinguishable from decided H1-R1-C5 attack: `rm tests/test_a.py; git update-index --skip-worktree tests/test_a.py` -> git status empty, guard returns the same two violations; skipping absent flagged files would reopen C5. (2) development.md:246 says guard "reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree" — nothing about treating unmaterialised file as unchanged; constraint 6 fail closed; A5. (3) sparse checkouts already unsupported for recording (DIRTY_TREE); workaround `git sparse-checkout disable`. (4) eb4b625 exit 0 was the C5 hole, not a regression. Caveat: a doc note that sparse/partial checkouts are unsupported would be a nicety.
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C7 / claude-2 — REAL, MINOR (own repro; comprehension and JS block-scope parts counted as the defect)
Throwaway repos, baseline + one candidate commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD~1 --head HEAD` from a worktree at 4b9fcdf (removed). eb4b625 comparisons and the JS case not run (hunter's claim).
- Probe 1: baseline `CASES = [i for i in range(3)]` and `@pytest.mark.parametrize("v", [n * 2 for n in range(3)])` on test_a; append independent test_b with `parametrize("w", [n * 3 for n in range(3)])` -> `"tests/test_a.py":6: TEST_CHANGE` and `:11: TEST_CHANGE` (line 6 unchanged baseline).
- Probe 2: baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` + test_b -> TEST_CHANGE lines 1 and 6.
- Probe 3: module-level `for i in range(3): pass` reused in added block -> TEST_CHANGE lines 1 and 7; same for `with open(__file__) as f:`.
- Control: comprehension in a function body is clean with and without baseline `n = 1`.
Defect: Python 3 comprehension target is not a module binding; syntax.py executed() records every ast.Name Store outside function bodies; :254-256 (`value in old_bindings and new > old`) reports TEST_CHANGE. AC2 "Additive ordinary test definitions are allowed when AC3 passes"; B1; B2 refuses only rebound baseline bindings. Caveats: module-level `for`/`with` targets do rebind the module name — refusing arguably intended (R95 `x = 2` after baseline `x = 1`); JS `for (let i...)` block-scoped so refusing wrong; `total += i` write debatable. Fail-closed false positive, approval resolves -> MINOR. Reach narrow (needs baseline module-level comprehension + reused name).
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 / claude-1 — PRODUCT DECISION, MINOR (own repro)
`tools.h1.guard.inspect` against synthetic repo (HEAD ebab536, tools/h1 same as 4b9fcdf); base tests/test_a.py with `import os` and one test.
(a) new tests/test_new.py `import sys; import pytest; def test_n(): assert True; if __name__ == "__main__": sys.exit(pytest.main([__file__]))`; (b) append module-level `os.environ['X']='1'` to tests/test_a.py. Literal: `1 [('tests/test_a.py', 6, 'TEST_CHANGE'), ('tests/test_new.py', 8, 'TEST_CHANGE')]`.
(a): executed() descends into `if` bodies so `!terminate:sys.exit` is counted; differences() flags any new `!terminate:` binding incl. new files; function-body exit not flagged. development.md:215 "Direct module-level process exits are guarded": "direct" = unconditional (false positive) or top-level statement (by design). Contract has no process-exit row; R94/R95 cover only ordinary repeated bindings/API replacement/rebinding; AC2 "must not ... disable existing tests" and a collection-time exit does that. Static guard cannot tell `if __name__ == "__main__"` from `if True:`; exempting it is a new policy choice (B1-B5). `git grep __main__ tests` finds nothing in repo.
(b): flagged only when owner name (`os`) exists in baseline bindings; in a new file clean; follows B2. tests/test_h1_corrections.py:191-196 deliberately flags `cfg.n=5` and `Object.assign(assert, ...)` via baseline names; `os.environ[...]` can change existing tests (DSN/clock env vars) -> intended conservative. Doc "class/fixture member writes" narrower than implementation (small doc-precision gap).
Neither contradicts an explicit requirement; no bypass; spurious TEST_CHANGE resolved by approval.
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C8 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + detached worktree (removed); `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <B> --head HEAD`.
(a) new tests/test_new.py with `if __name__ == "__main__": sys.exit(pytest.main([__file__]))` -> `"tests/test_new.py":8: TEST_CHANGE`; cause syntax.py executed() (~126-145) descends into `if` and counts `!terminate:sys.exit`; differences() (~269) flags against empty baseline. (b) existing tests/test_a.py with `import os` + module-level `os.environ["X"]="1"` -> `"tests/test_a.py":6: TEST_CHANGE`; same statement in new tests/test_z.py not flagged -> baseline-dependent. `git grep __main__ 4b9fcdf -- tests` finds nothing, so (a) hypothetical.
Wording: development.md:218 "Direct module-level process exits are guarded" and "class/fixture member writes"; narrow reading: exit nested in `if` not "direct", `os.environ[...]` neither class nor fixture member; R94/R95 cover only ordinary repeated bindings. Strict reading: guard over-approximates; cannot tell `__main__` from `if os.getenv("CI"): sys.exit(0)`; import-time os.environ write can change other tests; decided C1 and AC2 favour fail-closed; approval path exists; B5. Side finding: baseline-dependent inconsistency (new file may write os.environ without a flag).
No bypass/weakened test; approvable false positive.
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-1 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + trust dir in scratchpad using the repo's `tests/h1_support` fixtures with `record()`; nothing written into repo.
```
first (2, 'RECORD_INVALID')                 # launcher creates src/new.py during the run -> valid=false
second raised RECORD_INVALID children 1     # src/new.py removed, default request; no new child launched
rerun (0, 'RECORDED') 2                     # --rerun launches a fresh child
after valid rerun default (0, 'REUSED') 2   # block clears once a newer valid attempt exists
```
`_latest` validates matches[-1] with require_valid=True. Contract R58: terminated attempt "cannot be success or block the *explicit* new immutable attempt permanently" — accepts default path blocked and `--rerun` as recovery. R47/R48/R92: invalid attempt returns 2 RECORD_INVALID; R49 and development.md:248: invalid evidence yields RECORD_INVALID "rather than implicit overwrite/retest", R49 "no implicit check child". Q19 silent on whether invalid counts as "completed". Constraint 11 met by `--rerun`. Same behaviour at eb4b625 (`_validate` raised on `not valid`); correction only relaxed same-SHA check.
Readings: A (current) invalid attempt = evidence something is wrong, human chooses `--rerun`. B (hunter) invalid attempt not a reusable "completed" attempt; development.md:243-247 reserves RECORD_INVALID for corrupt evidence; default request should launch new child. Small defect either way: CLI generic "Verify clean committed inputs, trusted context and immutable artifacts." does not name `--rerun` (CLI wording not checked by voter).
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Probe at HEAD ebab536 (review head plus scratch commits only), synthetic Repo in scratch dir, PYTHONDONTWRITEBYTECODE=1, no trust store/DB. Launcher creates `src/new.py` mid-run; file removed; default request; `--rerun`; default again:
```
first (2, 'RECORD_INVALID')
second raised RECORD_INVALID children 0
rerun (0, 'RECORDED') 1
after rerun default (0, 'REUSED') 1
```
`_latest` (recording.py:154-169) validates matches[-1] with require_valid=True. tests/test_h1_record.py only follows an invalid attempt with rerun=True (lines 152-162, 267-277).
Reading A (fail closed): Q19 and development.md:248 "reuse the latest attempt ... never search back for green"; same paragraph "Corrupt evidence yields RECORD_INVALID rather than implicit overwrite/retest"; R49 "no implicit check child"; R58 makes explicit `--rerun` the recovery; constraint 11 met. Reading B (hunter): invalid attempt not "completed", default request should launch fresh attempt; Q20 and doc line 256 unstarted child returns 2 RECORD_INVALID only for the run that produced it; development.md:243-247 puts honest invalid attempts and corrupt evidence under the same status; CLI generic message does not tell user to use `--rerun`. Decided H1-R1-C6 concerned a different execution identity. No false green/data loss; cost one extra `--rerun` and an error message that could name it.
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## jsonl

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```

---

# C8

## Candidate

## C8 — Conditional process exit and writes through an imported module name are flagged in additive code
- Lens: L4. Tag: behaviour-change (false positive vs documented guard scope). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:140` (`!terminate:sys.exit` counted, `executed()` descends into `if`); `~:269` (empty baseline); `!write:os.environ` with owner `os` from the baseline import.
- Expected: `docs/development.md:215` — only "direct module-level process exits" and "class/fixture member writes" are guarded; R94/R95 allow additive ordinary code.
- Actual (guard literal):
  - (a) New file `import sys; import pytest; def test_n(): ...; if __name__ == "__main__": sys.exit(pytest.main([__file__]))` → `1 [('tests/test_new.py', 8, 'TEST_CHANGE')]`. The exit is conditional and never runs under pytest.
  - (b) Existing file that already has `import os`, adding `os.environ['X']='1'` at module level → `1 [('tests/test_a.py', 6, 'TEST_CHANGE')]`. In a NEW file the same statement is clean (exit 0), so the result depends on the baseline.
- Instances: (a) `if __name__ == "__main__"` runner exit; (b) module-attribute writes through a name imported in the baseline.

## Validator vote

## C8 — NOT REAL — severity N/A — own_repro=true

Location: `tools/h1/syntax.py:139`, `:269`; `docs/development.md:215`.
Independent inputs reproduce both refusals:
```text
C8.main 1 [('tests/test_new.py', 5, 'TEST_CHANGE')]
C8.env 1 [('tests/test_a.py', 5, 'TEST_CHANGE')]
C8.env.new 0 []
```
The new main-runner input is `if __name__=="__main__": sys.exit(pytest.main([__file__]))`; the second appends `os.environ['X']='1'` to a baseline importing os. Documentation explicitly includes conditional module/class structures and says checks inspect syntax without general runtime analysis. A direct exit call nested in a module conditional is still a direct module-level call. The docs list member writes; they do not say **only** class/fixture members may be guarded. R94 permits independent ordinary bindings, not arbitrary mutations through a baseline owner. No specified `__main__` exemption or imported-object mutation exemption was identified; under B2/conservative static comparison these outputs do not establish the claimed false positive.

**CORRECTION INSTRUCTION (only if an exemption is accepted):** First commit `test_explicit_main_runner_exemption_and_baseline_member_policy` with the exact two inputs above and owner-selected expected outcomes; require exit 0 only for the narrowly approved cases, with unconditional exits, pytest API mutation and baseline fixture mutation still refused. Define the exception in the contract/docs before changing detection; avoid constant folding, arbitrary condition evaluation and blanket exclusion of imported-member writes. No implementation change follows from this vote alone.

## Claude votes

# H1 review round 2 — Claude votes

Review head `4b9fcdf`. Two fresh voters per candidate (claude-1, claude-2), each given only its candidate section from `candidates.md`, the inputs and `harness/templates/voter.md`; neither saw the other's vote or the hunters' files. All 24 votes include an own reproduction. Evidence below is condensed from each voter's report.

Note: the C5 claude-1 voter wrote severity "n/a" for NOT REAL; the jsonl schema allows only BLOCKER|MAJOR|MINOR, so it is recorded as MINOR (claude-2 also MINOR).

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 skip spellings | REAL MINOR | REAL MINOR |
| C2 API replacement forms | REAL MAJOR | REAL MAJOR (plain-assignment subset only; call-based forms out of scope/PRODUCT DECISION) |
| C3 module-level `__test__ = False` | REAL MAJOR | REAL MAJOR |
| C4 definition-time process exit | REAL MINOR | REAL MINOR |
| C5 test_repository_checks rewrite | NOT REAL | NOT REAL |
| C6 API re-import refused | REAL MINOR | PRODUCT DECISION MINOR |
| C7 comprehension/loop targets | REAL MINOR | REAL MINOR |
| C8 conditional exit / imported-module write | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C9 CI refuses no-fork pushes | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C10 sparse checkout deleted | NOT REAL | NOT REAL |
| C11 Node `1e999` vs `null` | REAL MINOR | REAL MINOR |
| C12 invalid attempt blocks default request | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |

## Votes with evidence

## C3 / claude-2 — REAL, MAJOR (own repro)
Synthetic repo, tests/test_a.py with two passing tests, guard `tools/check_test_integrity.py --repo <tmp> --base <base>`, appended line then guard + plain pytest:
- `__test__ = False` -> guard exit 0, no diagnostics; pytest -q: "no tests ran in 0.00s"
- `__test__: bool = False` -> exit 0; "no tests ran in 0.00s"
- `__test__, y = False, 1` -> exit 0; "no tests ran in 0.01s"
- existing class `TestA` + `__test__ = False` -> exit 1, `"tests/test_c.py":4: TEST_CHANGE`
- new file with module `__test__ = False` -> exit 0 (consistent with decided C10; not part of the finding)
Cause: tools/h1/syntax.py:133 `if node.id == '__test__' and scope:` skips module scope. docs/development.md:215 says static module/class binding writes are guarded; Req 1a and accepted H1-R1-C1 cover it. Static assignment, not dynamic alias. MAJOR not BLOCKER: deliberate evasion of a guard with an approval channel; no data loss.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 / claude-1 — REAL, MINOR (own repro)
Contract R63/G04 + AC3: SUPPRESSION_ADDED for each statically recognized form; contract l.70 "statically resolvable aliases"; decided C7 accepted `from pytest import *`. Code: syntax.py:52-56 seeds star-import aliases for pytest only; :66-69 accepts only `unittest.TestCase` bases; :151-152 `.skipTest` only in those classes.
Probe (synthetic repo, guard CLI, base `def test_a(): assert 1 == 1`):
- base already containing `from unittest import *`; add `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")`: exit=0 no violation. If the star import is added in the same change the guard fires TEST_CHANGE (not SUPPRESSION_ADDED) at the import line — gap shows only when star import already exists (or caveat for existing file).
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`: exit 0 (control with `unittest.TestCase` -> SUPPRESSION_ADDED).
- `from unittest.case import TestCase as TC; class T(TC)` + skipTest: exit 0.
- `from _pytest.outcomes import skip` + `skip("x")`: exit 0.
Not run: Node spellings, mixin, runtime skipping (relied on hunter). MINOR: uncommon spellings; best-effort static check.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C1 / claude-2 — REAL, MINOR (own repro)
Requirement: AC3 / R63 / G04 "Exit 1 SUPPRESSION_ADDED for each statically recognized form"; R28 for pytest.skip/skipif/xfail; decided C7 accepted star-import and self.skipTest.
Probe at 4b9fcdf (detached worktree, removed), base `def test_a(): assert 1 == 1`, new file tests/test_new.py unless noted. Exit 0 with only the header line:
- `from unittest import *` + `@skip("x")`; same + `raise SkipTest("x")`
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`
- `from _pytest.outcomes import skip` + `skip("x")`
- existing-file runs: IsolatedAsyncioTestCase, _pytest, `from unittest.case import TestCase as TC; class T(TC)` -> no violation.
Controls firing: `from pytest import *` + `@skip("x")` -> SUPPRESSION_ADDED; `@pytest.mark.skip` -> SUPPRESSION_ADDED; `class T(unittest.TestCase)` skipTest -> SUPPRESSION_ADDED.
Caveat: `from unittest import *` + `@skip` added to the EXISTING tests/test_a.py exits 1 with only `:1: TEST_CHANGE` (import line), not SUPPRESSION_ADDED; bypass clean for new files and baselines already holding the import. Node, mixin, direct `unittest.case.TestCase`, runtime skipping not run. MINOR: uncommon spelling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-1 — REAL, MINOR (own repro)
Base has only tests/test_a.py; new tests/test_b.py; `tools/check_test_integrity.py --repo <tmp> --base HEAD`:
- `import unittest` / `import unittest.mock`: `"tests/test_b.py":2: TEST_CHANGE`
- `import pytest` / `import pytest`: TEST_CHANGE line 2
- `import pytest` / `try: import pytest / except ImportError: pass`: TEST_CHANGE line 3
- control `import os` twice: no violation (R94); control `import pytest` / `import os as pytest` (real replacement): TEST_CHANGE (correct, R95).
Cause: syntax.py:106-107 `if value in api_names and seen[qualified]: bindings.append('!api:...')`; comparison at :263 reports TEST_CHANGE when `!api:` count exceeds baseline. Purely count-based, conflicts with B1 ("do not reject them solely for their count") and R94 ("Ordinary repetition alone produces no TEST_CHANGE"). Same-module re-import (`import unittest` + `import unittest.mock`) is common and replaces nothing. MINOR: fail-closed, clear message, R95 intent preserved; a reader could argue API names are not "ordinary" under B2.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Repro (synthetic repo, base only tests/test_a.py, new tests/test_b.py): `import unittest`+`import unittest.mock` TEST_CHANGE line 2; `import pytest` twice TEST_CHANGE line 2; `from unittest import mock` twice and `import pytest` + `import pytest as pytest` TEST_CHANGE lines 2 and 4; if/else `import unittest` TEST_CHANGE line 5. Controls: `import os` twice clean (R94); `try: import pytest / except ImportError: pytest = None` TEST_CHANGE (correct); `pytest.raises = lambda...` TEST_CHANGE (correct). Mechanism syntax.py:104-107 `bind()` emits `!api:<name>` on second binding of any api name without checking same module/replacement.
Readings: (a) conservative as built — any second binding of a recognized API name is a review trigger (R95/B2, development.md:216 "Duplicate/rebound existing test/assertion bindings ... require review", A6 fail closed, B5 no broadening dynamic analysis); (b) precise — repeat of the same import is ordinary under R94/B1, small targeted tweak. R94/B1 say "ordinary" bindings; spec does not settle whether API names are ordinary. MINOR: false-positive refusal, recoverable.
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C3 / claude-1 — REAL, MAJOR (own repro)
Synthetic repo; base tests/test_a.py with test_a (`assert 1 == 2`) and test_b (`assert 1 == 1`); guard CLI; one statement appended per case:
- module `__test__ = False` -> exit 0 (only the comparison header); `__test__: bool = False` -> exit 0; `__test__, y = False, 1` -> exit 0
- `test_a.__test__ = False` -> exit 1 TEST_CHANGE (line 7); `test_a = None` -> exit 1 TEST_CHANGE (lines 1 and 7); `pytestmark = pytest.mark.skip` -> exit 1 SUPPRESSION_ADDED
Real pytest on the exit-0 case: `no tests ran in 0.00s` (every existing test, including failing test_a, stops being collected).
Cause: syntax.py:132-134 emits `!write:__test__` only when `node.id == '__test__' and scope`; module scope empty. Sibling forms are caught, so not a deliberate carve-out. Requirement: contract AC2 (contract line 12) "must not replace, shadow or disable existing tests"; accepted H1-R1-C1; development.md:215. Dynamic `globals()["__test__"]` also exit 0 but not counted.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-1 — NOT REAL (own repro)
- Contract N9 (H1-contract.md:90): "R39 keeps its existing behavior, verified with a deterministic connection-failure stub" — the rewritten test is that stub.
- Old subprocess form cannot reach the preflight at review head: tools/check.py runs the guard first, which exits 1 on PROTECTED_CHANGE by design.
- All four predicates unchanged in meaning (code == 1, message exactly once, no Traceback, no secret). Test still exercises real main() and real database_ready(); only earlier stages and the connect call are stubbed.
- Mutations in detached worktree at 4b9fcdf (removed): changing message text -> 1 failed; narrowing `except (psycopg.Error, ValueError)` to `except ValueError` -> 1 failed (traceback guard); `-m ruff` -> `-m nonexistent_module` -> 1 passed (reproduces candidate claim); different DSN for psycopg.connect -> 1 passed.
- The two passing mutations are incidental: the old test's subject was the preflight message, not lint/docs; stage order covered by tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default (R38).
- Guard TEST_CHANGE/ASSERTION_CHANGE diagnostics need exact human approval under constraint 6/AC2 — that is pending product-owner sign-off, not a code defect.
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C2 / claude-1 — REAL, MAJOR (own repro)
Synthetic repos; `tools/check_test_integrity.py --repo <tmp> --base <BASE>`. Python base tests/test_a.py: `import pytest`, `helper()`, test_a using `pytest.raises(ValueError)` and `assert helper()==1`; each probe appends the statement.
- Controls fire: `pytest.raises = lambda...` -> `tests/test_a.py:10: TEST_CHANGE`; `pytest.__dict__["raises"] = None` -> TEST_CHANGE.
- Header-only, no violation: `setattr(pytest,"raises",lambda *a,**k: contextlib.nullcontext())`; `delattr(pytest,"raises")`; `vars(pytest)["raises"] = None`; `sys.modules["pytest"] = None`; `importlib.reload(pytest)`; `def test_b(): global helper; helper = lambda: 0`.
- NEW file tests/test_zz.py with the setattr line + `def test_zz(): pass` also silent. Runtime (baseline test_a `with pytest.raises(ValueError): pass`): with test_zz.py `2 passed`; without: `FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError`, `1 failed`.
Node base tests/client/a.test.mjs `test("a", () => { assert.equal(1,2); })`: control `assert.equal = () => {};` -> `a.test.mjs:5: TEST_CHANGE`; no violation for `Object.defineProperty(assert,'equal',{value:()=>{}})`, `Reflect.set(assert,'equal',()=>{})`, `assert['equal'] = () => {};`, `globalThis.assert = {};`. Not run: defineProperties, Reflect.defineProperty, destructuring, Node new-file/callback variants.
Requirement: AC2/N3 "must not replace, shadow or disable existing tests or assertion bindings ... including within newly added files"; R95; decided C1. Literal-name forms (`assert['equal']`, `Object.defineProperty`, `setattr`, `delattr`, `vars(pytest)[...]`) are statically recognisable. Scope note: N3/A11 put arbitrary dynamic binding/eval analysis out of scope, so `sys.modules`, `importlib.reload`, `globalThis` are weakest instances; fix could be limited to literal-name forms.
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C4 / claude-2 — REAL, MINOR (own repro)
Setup: `git archive` of tools/ + pyproject.toml at 4b9fcdf in a scratch dir; each probe a fresh repo with base failing test; `python3 tools/check_test_integrity.py --base base --head HEAD`; JS with tools/node_modules symlinked.
Python rc: `def f(x=os._exit(0))` 0; `def f(x: os._exit(0))` 0; `class K(os._exit(0))` 0; `class K(metaclass=os._exit(0))` 0; `def f(*, x=os._exit(0))` 0; `async def f(x=os._exit(0))` 0; `os.execv("/usr/bin/true", ["true"])` 0. Controls: module-level `os._exit(0)` rc=1 TEST_CHANGE; `class K:` body `os._exit(0)` rc=1; `f = lambda x=os._exit(0): 1` rc=1.
JS: `function f(x = process.exit(0)) {}` rc=0; `const { exit } = process; exit(0);` rc=0; `process.reallyExit(0);` rc=0; control `process.exit(0);` rc=1.
Runtime: failing test_a + `def f(x=os._exit(0)): pass` -> `python3 -m pytest -q --continue-on-collection-errors tests` exit 0, no output; execv(true) variant also 0. tools/check.py ends with runner.finish(runner.run('python', [sys.executable,'-m','pytest',...]) (l.95) read as returning child's code; shared check not run.
Defect: syntax.py:139 fixed deny-list; executed() returns early for function/class nodes after visiting only decorators (l.120-127); parser.mjs:97 same (executable() skips parameter defaults). development.md:218 "Direct module-level process exits are guarded." AC2 + decided C1.
Scope of vote: definition-time forms (defaults, annotations, class bases/keywords) REAL; indirect forms (execv, JS destructured exit, reallyExit) outside "direct" bound, not counted. MINOR: needs deliberate hostile authoring; other guard checks still run.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 / claude-2 — REAL, MAJOR (own repro; plain-assignment subset only)
Throwaway repo; `python3 -I tools/check_test_integrity.py --base HEAD --repo <tmp>`; base tests/test_a.py (`import pytest`, `helper()`, `with pytest.raises(ValueError)`) and tests/client/a.test.mjs.
Controls fire (TEST_CHANGE): `pytest.raises = ...`, tuple-unpack target, `for pytest.raises in` target, `pytest.__dict__["raises"] = None` appended to existing file, Node `assert.equal = ...` (existing and new file).
Missed (exit 0): static assignment syntax — new file `import pytest; pytest.__dict__["raises"] = None` (R95 shape in new file; same line appended to existing file fires); Node `assert["equal"] = () => {}` (appended and new file); `[assert.equal] = [fn]`; `({ equal: assert.equal } = {...})`; `globalThis.assert = {}`. Call-based/dynamic: `setattr(pytest,"raises",...)` (appended and new file), `delattr`, `vars(pytest)["raises"]=None`, `sys.modules["pytest"]=None`, Node `Object.defineProperty(assert,"equal",...)`, `Reflect.set`, Python `globals()["helper"]=...`; `global helper; helper = lambda: 0` inside a new test in existing file.
Not rerun: runtime demos; not probed: importlib.reload, defineProperties, Reflect.defineProperty.
Split verdict: contract line 66 "arbitrary dynamic binding/eval analysis is out of scope", A11, B5 -> call-based forms are out of scope / PRODUCT DECISION (repo's own tests legitimately use monkeypatch.setattr and Object.defineProperty). Assignment-syntax misses are static assignment statements to a recognised API binding that contract l.66, AC2 and R95 require refusing, incl. new files; correction already handles same shape for `pytest.raises =` and `assert.equal =`. MAJOR: reachable bypass of accepted rule via one-line spelling variants.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-2 — NOT REAL (own repro)
Detached worktree at 4b9fcdf (removed). Head test clean `1 passed`. M1 ruff stage command broken: rewritten test still passes (1 passed in 0.19s) — reproduces hunter's mutation but test never claimed lint coverage. M2 message printed twice: 1 failed. M3 preflight leaks secret via exception: 1 failed. M4 preflight no longer catches psycopg.Error: 1 failed. Baseline test file at head worktree passes in 1.46s (spawns real script); with ruff mutation fails at line 21 `assert result.returncode == 1` — old form fails for any earlier-stage problem (unrelated coupling).
Reasoning: test name and four predicates unchanged; they run against real main(), database_ready(), psycopg.Error catch and stderr capture; stub raises psycopg.OperationalError, the same class a real connect to 127.0.0.1:1 raises. Contract N9 (H1-contract.md:90): R39 "verified with a deterministic connection-failure stub (or the existing isolated unavailable-endpoint test when the coordinator permits it)" — stub form allowed. End-to-end covered by the single recorded full run (N9) and test_R38_R39_shared_order_static_and_default. Constraint 6 is why the guard flags the file: the guard working as designed requests approval. Residual loss: real socket connect and ValueError DSN path no longer end to end; deliberate trade-off.
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C4 / claude-1 — REAL, MINOR (own repro)
Detached worktree at 4b9fcdf (removed), throwaway repo per probe (base one failing test + one appended line), `python3 tools/check_test_integrity.py --base HEAD --repo <probe>`.
Controls: `os._exit(0)` -> `tests/test_x.py:5: TEST_CHANGE` exit 1; `class K:\n os._exit(0)` -> TEST_CHANGE line 6; JS `process.exit(0);` -> `tests/t.mjs:4: TEST_CHANGE`.
Exit 0, no violation: `def f(x=os._exit(0)): pass`; `def f(x: os._exit(0)): ...`; `class K(os._exit(0)): pass`; `class K(metaclass=os._exit(0)): pass`; `os.execv("/usr/bin/true", ["true"])`; JS `function f(x = process.exit(0)) {}`; JS `const { exit } = process; exit(0);`; JS `process.reallyExit(0);`.
Runtime: four Python definition-time forms and execv each give `python3 -m pytest -q --continue-on-collection-errors` exit 0 with 0 bytes output (unmodified base `1 failed`). JS destructured exit(0): `node --test tests/t.mjs` -> `tests 1 / pass 1 / fail 0` exit 0 although base test is `assert.equal(1, 2)`.
Requirement: AC2; decided H1-R1-C1; development.md:218 "Direct module-level process exits are guarded." Defaults/annotations/bases/metaclass run at module import. Cause: syntax.py executed() returns after binding function/class, walking only decorators and class body; parser.mjs executable() skips parameter defaults. execv/reallyExit/destructured exit not counted (undocumented class). MINOR: needs hostile edit; doc bound "direct".
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 / claude-2 — REAL, MINOR (own repro)
Cause: parser.mjs `canonical` drops `raw`; node serialised via JSON.stringify; `1e999` -> Infinity -> `{"type":"Literal","value":null}`, identical to a `null` literal. Synthetic repo with `tests/a.test.mjs` `assert.strictEqual(f(), null);` edited in working tree; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`.
`null`->`1e999`: no diagnostics (silent, only comparison header); `null`->`-1e999`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`1`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`undefined`: ASSERTION_CHANGE and TEST_CHANGE. (Printed exit=0 in the loop was `tail`'s, guard exit code not captured.) `-1e999` detected as UnaryExpression, so collision limited to non-negative overflowing literals.
Spec 1a (H1 ticket line 13): a changed assertion must be reported. MINOR: contrived, edit visible in diff, Python unaffected (ast.dump prints inf); small fix (keep raw / serialise non-finite explicitly).
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Detached worktree at 4b9fcdf + synthetic origin/clone (removed). `select_base` with `before` all-zero and HEAD == origin/main: `REFUSED No distinct fork comparison commit is available; provide the intended event history.`; `before` key absent, same state: same message; with one commit ahead of main and zero before: returns the fork SHA. Tag push at default tip, new branch with no own commits, first push of default branch all exit 2 in tools/h1/ci.py -> "Select comparison and run checks" step red where baseline workflow (`on: push:` running check.py) went green.
Refusal deliberate and documented: development.md CI paragraph "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Contract Q11 says only CI "must fetch the comparison history and provide a valid explicit baseline where needed"; decided H1-R1-C3 required all-zero/empty before not to fail with INPUT_INVALID — correction does that (operational refusal, not guard INPUT exit). Nothing says what the comparison should be when HEAD is already the default-branch tip.
Readings: (a) candidate-equal = no distinct baseline; refusing is safe/fail-closed, empty window vacuous (current; cost: red CI on release tags at main tip). (b) a tag/branch with no own commits has nothing to guard; CI should pass (skip the guard or empty-window base==HEAD) — needs owner decision whether vacuous green is acceptable; alternatively scope workflow triggers.
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-2 — NOT REAL, MINOR (own repro; behaviour real as stated, not a defect)
Detached worktree at 4b9fcdf + synthetic repo (removed). `tests/test_a.py` = `def test_a(): assert 1 == 1`, `docs/x.md`, one commit, `git sparse-checkout set --cone docs`; `ls-files -v` shows `S tests/test_a.py`, file absent from disk. `guard.inspect(repo,'HEAD')` -> violations TEST_CHANGE (line 1) and ASSERTION_CHANGE (line 2). Behaviour real as the candidate states.
Why not a defect: (1) guard cannot tell skip-worktree + unmaterialised-by-sparse from "test file deleted, then `git update-index --skip-worktree` to hide it" — index entry and flag identical, git status clean in both; (2) flagged_paths branch (git_inputs.py:71-75, :90) added for decided H1-R1-C5 (ACCEPT): a missing flagged monitored file is a deletion; treating it as unchanged would accept the delete+skip-worktree hiding attack; (3) recorder already refuses flagged inputs with DIRTY_TREE (development.md:246); (4) H1-constraints 6 "unsupported inspection inputs fail closed", constraint 3; (5) nothing in spec/contract/constraints/docs makes sparse checkout a supported guard environment; repo/harness do not use it. Residual nit: diagnostic says TEST_CHANGE/ASSERTION_CHANGE for a tree nobody edited; INPUT_INVALID/flagged-input message would be clearer, not required.
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C11 / claude-1 — REAL, MINOR (own repro)
parser.mjs:14-20 drops `raw` and serialises via JSON.stringify: `null` Literal value null; `1e999` Literal value Infinity -> written as null; canonical dumps identical. Synthetic repo, tests/a.test.mjs imports node:assert/strict and node:test, `assert.strictEqual(f(), null);` inside test('t'...); base commit, edit in second commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>` at HEAD ebab536 (tracked tool code believed same as 4b9fcdf; not diffed).
null -> 1e999: no diagnostics exit 0 (missed); null -> 1e1000: exit 0 (also Infinity); null -> -1e999: TEST_CHANGE + ASSERTION_CHANGE exit 1; null -> 1: exit 1; null -> 0: exit 1.
Assertion now expects Infinity instead of null; contradicts AC2 and spec 1a. MINOR: odd literal, limited to non-finite overflow; equal-double cases not claimed.
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 / claude-1 — REAL, MINOR (own repro)
Synthetic repo; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`; HEAD ebab536, `git diff --stat 4b9fcdf HEAD -- tools` empty. Baseline tests/test_a.py: `import os`, `import pytest`, `CASES = [i for i in range(3)]`, `@pytest.mark.parametrize("v", [n*2 for n in range(3)]) def test_a(v): assert v>=0`.
- append independent `@pytest.mark.parametrize("w", [n*3 for n in range(3)]) def test_b` -> `"tests/test_a.py":6: TEST_CHANGE` and `:10: TEST_CHANGE` (line 6 unchanged baseline decorator)
- append `OTHER = [i for i in range(5)]` -> `:4: TEST_CHANGE` (baseline CASES line) and `:10`
- append `def test_c(): xs=[n for n in range(3)]; assert xs` (comprehension inside function) -> clean; plain `def test_c(): assert 1` -> clean
- baseline `for i in range(3): pass`, append second `for i in range(5): pass` + `def test_z` -> `"tests/test_f.py":2: TEST_CHANGE` and `:5`
Why defect: syntax.py ~121-124 executed() binds every ast.Name Store outside function bodies incl. comprehension targets (not module bindings in Python 3); ~254-256 new_bindings > old_bindings reports TEST_CHANGE. AC2: "Additive ordinary test definitions are allowed"; ordinary-binding exemption covers only previously absent names. Narrow, fail-closed nuisance -> MINOR. Loop-variable case more ambiguous (Python does rebind a module-level `for` target); comprehension case unambiguously wrong. Candidate's "no existing repo test has this pattern" not re-verified.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-1 — PRODUCT DECISION, MINOR (own repro; one-commit-ahead control did not run)
Detached worktree of 4b9fcdf + synthetic bare origin and clone (removed). refs/remotes/origin/main == HEAD, before all-zero: select_base raised BaselineUnavailable — `tag/newbranch zero before -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.`; absent before -> same. tools/h1/ci.main -> exit 2, step fails; baseline checks.yml `on: push:` ran check.py unguarded, so passed. "One commit ahead" control did not run (commit step no-op); relies on candidate text.
Code does what docs say: ci.py:183-184 raises when fork == candidate; development.md:48 "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Spec/contract/constraints do not address tag pushes / new branches without commits / first push of default branch; AC1 covers only --base and SMI_CHECK_BASE; no R-row covers a CI event; constraint 7 ("never substitute another baseline to clear violations") supports refusing.
Readings: A defect — CI should not go red for events adding no commits (cheap fix: use candidate as base / skip guard when fork == candidate). B intended fail-closed — empty window vacuously clean, contract forbids silently picking a different baseline; documented. MINOR: documented, loud, same commit already checked on its branch push.
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-1 — NOT REAL (own repro; behaviour reproduced, intended fail-closed)
Detached worktree at 4b9fcdf + scratch repo (removed). tests/test_a.py `assert 1 == 1`, docs/x.md, second commit, `git sparse-checkout set --cone docs`: `ls-files -v` shows `S tests/test_a.py`, `git status --short` empty; `guard.inspect(repo, base='HEAD~1')` -> [('tests/test_a.py',1,'TEST_CHANGE'), ('tests/test_a.py',2,'ASSERTION_CHANGE')]; after `git sparse-checkout disable` -> [].
Not a defect: (1) indistinguishable from decided H1-R1-C5 attack: `rm tests/test_a.py; git update-index --skip-worktree tests/test_a.py` -> git status empty, guard returns the same two violations; skipping absent flagged files would reopen C5. (2) development.md:246 says guard "reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree" — nothing about treating unmaterialised file as unchanged; constraint 6 fail closed; A5. (3) sparse checkouts already unsupported for recording (DIRTY_TREE); workaround `git sparse-checkout disable`. (4) eb4b625 exit 0 was the C5 hole, not a regression. Caveat: a doc note that sparse/partial checkouts are unsupported would be a nicety.
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C7 / claude-2 — REAL, MINOR (own repro; comprehension and JS block-scope parts counted as the defect)
Throwaway repos, baseline + one candidate commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD~1 --head HEAD` from a worktree at 4b9fcdf (removed). eb4b625 comparisons and the JS case not run (hunter's claim).
- Probe 1: baseline `CASES = [i for i in range(3)]` and `@pytest.mark.parametrize("v", [n * 2 for n in range(3)])` on test_a; append independent test_b with `parametrize("w", [n * 3 for n in range(3)])` -> `"tests/test_a.py":6: TEST_CHANGE` and `:11: TEST_CHANGE` (line 6 unchanged baseline).
- Probe 2: baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` + test_b -> TEST_CHANGE lines 1 and 6.
- Probe 3: module-level `for i in range(3): pass` reused in added block -> TEST_CHANGE lines 1 and 7; same for `with open(__file__) as f:`.
- Control: comprehension in a function body is clean with and without baseline `n = 1`.
Defect: Python 3 comprehension target is not a module binding; syntax.py executed() records every ast.Name Store outside function bodies; :254-256 (`value in old_bindings and new > old`) reports TEST_CHANGE. AC2 "Additive ordinary test definitions are allowed when AC3 passes"; B1; B2 refuses only rebound baseline bindings. Caveats: module-level `for`/`with` targets do rebind the module name — refusing arguably intended (R95 `x = 2` after baseline `x = 1`); JS `for (let i...)` block-scoped so refusing wrong; `total += i` write debatable. Fail-closed false positive, approval resolves -> MINOR. Reach narrow (needs baseline module-level comprehension + reused name).
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 / claude-1 — PRODUCT DECISION, MINOR (own repro)
`tools.h1.guard.inspect` against synthetic repo (HEAD ebab536, tools/h1 same as 4b9fcdf); base tests/test_a.py with `import os` and one test.
(a) new tests/test_new.py `import sys; import pytest; def test_n(): assert True; if __name__ == "__main__": sys.exit(pytest.main([__file__]))`; (b) append module-level `os.environ['X']='1'` to tests/test_a.py. Literal: `1 [('tests/test_a.py', 6, 'TEST_CHANGE'), ('tests/test_new.py', 8, 'TEST_CHANGE')]`.
(a): executed() descends into `if` bodies so `!terminate:sys.exit` is counted; differences() flags any new `!terminate:` binding incl. new files; function-body exit not flagged. development.md:215 "Direct module-level process exits are guarded": "direct" = unconditional (false positive) or top-level statement (by design). Contract has no process-exit row; R94/R95 cover only ordinary repeated bindings/API replacement/rebinding; AC2 "must not ... disable existing tests" and a collection-time exit does that. Static guard cannot tell `if __name__ == "__main__"` from `if True:`; exempting it is a new policy choice (B1-B5). `git grep __main__ tests` finds nothing in repo.
(b): flagged only when owner name (`os`) exists in baseline bindings; in a new file clean; follows B2. tests/test_h1_corrections.py:191-196 deliberately flags `cfg.n=5` and `Object.assign(assert, ...)` via baseline names; `os.environ[...]` can change existing tests (DSN/clock env vars) -> intended conservative. Doc "class/fixture member writes" narrower than implementation (small doc-precision gap).
Neither contradicts an explicit requirement; no bypass; spurious TEST_CHANGE resolved by approval.
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C8 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + detached worktree (removed); `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <B> --head HEAD`.
(a) new tests/test_new.py with `if __name__ == "__main__": sys.exit(pytest.main([__file__]))` -> `"tests/test_new.py":8: TEST_CHANGE`; cause syntax.py executed() (~126-145) descends into `if` and counts `!terminate:sys.exit`; differences() (~269) flags against empty baseline. (b) existing tests/test_a.py with `import os` + module-level `os.environ["X"]="1"` -> `"tests/test_a.py":6: TEST_CHANGE`; same statement in new tests/test_z.py not flagged -> baseline-dependent. `git grep __main__ 4b9fcdf -- tests` finds nothing, so (a) hypothetical.
Wording: development.md:218 "Direct module-level process exits are guarded" and "class/fixture member writes"; narrow reading: exit nested in `if` not "direct", `os.environ[...]` neither class nor fixture member; R94/R95 cover only ordinary repeated bindings. Strict reading: guard over-approximates; cannot tell `__main__` from `if os.getenv("CI"): sys.exit(0)`; import-time os.environ write can change other tests; decided C1 and AC2 favour fail-closed; approval path exists; B5. Side finding: baseline-dependent inconsistency (new file may write os.environ without a flag).
No bypass/weakened test; approvable false positive.
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-1 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + trust dir in scratchpad using the repo's `tests/h1_support` fixtures with `record()`; nothing written into repo.
```
first (2, 'RECORD_INVALID')                 # launcher creates src/new.py during the run -> valid=false
second raised RECORD_INVALID children 1     # src/new.py removed, default request; no new child launched
rerun (0, 'RECORDED') 2                     # --rerun launches a fresh child
after valid rerun default (0, 'REUSED') 2   # block clears once a newer valid attempt exists
```
`_latest` validates matches[-1] with require_valid=True. Contract R58: terminated attempt "cannot be success or block the *explicit* new immutable attempt permanently" — accepts default path blocked and `--rerun` as recovery. R47/R48/R92: invalid attempt returns 2 RECORD_INVALID; R49 and development.md:248: invalid evidence yields RECORD_INVALID "rather than implicit overwrite/retest", R49 "no implicit check child". Q19 silent on whether invalid counts as "completed". Constraint 11 met by `--rerun`. Same behaviour at eb4b625 (`_validate` raised on `not valid`); correction only relaxed same-SHA check.
Readings: A (current) invalid attempt = evidence something is wrong, human chooses `--rerun`. B (hunter) invalid attempt not a reusable "completed" attempt; development.md:243-247 reserves RECORD_INVALID for corrupt evidence; default request should launch new child. Small defect either way: CLI generic "Verify clean committed inputs, trusted context and immutable artifacts." does not name `--rerun` (CLI wording not checked by voter).
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Probe at HEAD ebab536 (review head plus scratch commits only), synthetic Repo in scratch dir, PYTHONDONTWRITEBYTECODE=1, no trust store/DB. Launcher creates `src/new.py` mid-run; file removed; default request; `--rerun`; default again:
```
first (2, 'RECORD_INVALID')
second raised RECORD_INVALID children 0
rerun (0, 'RECORDED') 1
after rerun default (0, 'REUSED') 1
```
`_latest` (recording.py:154-169) validates matches[-1] with require_valid=True. tests/test_h1_record.py only follows an invalid attempt with rerun=True (lines 152-162, 267-277).
Reading A (fail closed): Q19 and development.md:248 "reuse the latest attempt ... never search back for green"; same paragraph "Corrupt evidence yields RECORD_INVALID rather than implicit overwrite/retest"; R49 "no implicit check child"; R58 makes explicit `--rerun` the recovery; constraint 11 met. Reading B (hunter): invalid attempt not "completed", default request should launch fresh attempt; Q20 and doc line 256 unstarted child returns 2 RECORD_INVALID only for the run that produced it; development.md:243-247 puts honest invalid attempts and corrupt evidence under the same status; CLI generic message does not tell user to use `--rerun`. Decided H1-R1-C6 concerned a different execution identity. No false green/data loss; cost one extra `--rerun` and an error message that could name it.
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## jsonl

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```

---

# C9

## Candidate

## C9 — CI refuses pushes with no distinct fork comparison (tag pushes, new branches without own commits, first push of the default branch)
- Lenses: L3, L4. Tag: behaviour-change (existing callers/CI). Proposed severity: MINOR. PRE-EXISTING: no (baseline `.github/workflows/checks.yml` has `on: push:` and ran `check.py` on any push; no guard or selector existed).
- Location: `tools/h1/ci.py:64` and `:165-184` (`if fork == candidate: raise BaselineUnavailable`); `.github/workflows/checks.yml` (`on: push:` includes tags); documented at `docs/development.md:19,48`.
- Expected: decided H1-R1-C3 (first push / empty `before` must not fail CI with INPUT) — the correction selects a documented comparison commit; the Q11/C3 text asks CI to supply a valid comparison where needed.
- Actual: when `before` is all-zero or absent and HEAD is the default-branch tip (merge-base == candidate), `select_base` raises `BaselineUnavailable` and the CI step exits 2, where the workflow passed at the baseline.
- Reproduction (synthetic origin + clone, `refs/remotes/origin/main` at HEAD):
  ```
  tag push at main tip      -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.
  new branch no new commits -> REFUSED: (same)
  absent before key         -> REFUSED: (same)
  ```
  `select_base(repo, {'before': '0'*40, 'repository': {'default_branch': 'main'}}, 'push')` → `BaselineUnavailable: ...`; with one commit ahead of main → returns the fork SHA.
- Note: the refusal is documented in `docs/development.md`. An empty comparison window would be vacuously clean; the question is whether red CI for these events is intended.

## Validator vote

## C9 — PRODUCT DECISION — potential MINOR — own_repro=true

Location: `tools/h1/ci.py:64`; `.github/workflows/checks.yml`; `docs/development.md:19`.
Independent temporary repo has `refs/remotes/origin/main` equal to HEAD; invoke `select_base(repo,event,'push')` with default_branch main and zero/absent/empty before. No network is involved.
Literal output:
```text
C9 '0000000000000000000000000000000000000000' BaselineUnavailable No distinct fork comparison commit is available; provide the intended event history.
C9 None BaselineUnavailable No distinct fork comparison commit is available; provide the intended event history.
C9 '' BaselineUnavailable No distinct fork comparison commit is available; provide the intended event history.
C9.one-ahead True
```
Two readings remain: (1) creation with no new commits has an empty comparison and should run checks against a valid equal base, or (2) an equal fork does not establish the intended historical review window and CI must refuse until one is supplied. AC1/Q11 require valid explicit history without substituting windows but do not choose this event policy; current docs explicitly choose refusal. The accepted first-push finding does not independently settle all no-distinct-fork events. This is a product policy decision, not a proven correctness defect.

**CORRECTION INSTRUCTION (after the policy is settled):** First commit `test_ci_creation_event_at_default_tip_uses_decided_window`, parametrized over tag creation, empty new branch, default-branch first push and absent before; input has HEAD equal to the default ref, including a root-commit case. Expected must be the owner's exact baseline policy (equal HEAD comparison or explicitly supplied historical comparison), or continued actionable refusal if that is retained. Preserve nonzero event before/PR base exactly, no implicit HEAD~1 fallback, and protected approval for workflow changes; never invent an ancestor on root history.

## Claude votes

# H1 review round 2 — Claude votes

Review head `4b9fcdf`. Two fresh voters per candidate (claude-1, claude-2), each given only its candidate section from `candidates.md`, the inputs and `harness/templates/voter.md`; neither saw the other's vote or the hunters' files. All 24 votes include an own reproduction. Evidence below is condensed from each voter's report.

Note: the C5 claude-1 voter wrote severity "n/a" for NOT REAL; the jsonl schema allows only BLOCKER|MAJOR|MINOR, so it is recorded as MINOR (claude-2 also MINOR).

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 skip spellings | REAL MINOR | REAL MINOR |
| C2 API replacement forms | REAL MAJOR | REAL MAJOR (plain-assignment subset only; call-based forms out of scope/PRODUCT DECISION) |
| C3 module-level `__test__ = False` | REAL MAJOR | REAL MAJOR |
| C4 definition-time process exit | REAL MINOR | REAL MINOR |
| C5 test_repository_checks rewrite | NOT REAL | NOT REAL |
| C6 API re-import refused | REAL MINOR | PRODUCT DECISION MINOR |
| C7 comprehension/loop targets | REAL MINOR | REAL MINOR |
| C8 conditional exit / imported-module write | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C9 CI refuses no-fork pushes | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C10 sparse checkout deleted | NOT REAL | NOT REAL |
| C11 Node `1e999` vs `null` | REAL MINOR | REAL MINOR |
| C12 invalid attempt blocks default request | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |

## Votes with evidence

## C3 / claude-2 — REAL, MAJOR (own repro)
Synthetic repo, tests/test_a.py with two passing tests, guard `tools/check_test_integrity.py --repo <tmp> --base <base>`, appended line then guard + plain pytest:
- `__test__ = False` -> guard exit 0, no diagnostics; pytest -q: "no tests ran in 0.00s"
- `__test__: bool = False` -> exit 0; "no tests ran in 0.00s"
- `__test__, y = False, 1` -> exit 0; "no tests ran in 0.01s"
- existing class `TestA` + `__test__ = False` -> exit 1, `"tests/test_c.py":4: TEST_CHANGE`
- new file with module `__test__ = False` -> exit 0 (consistent with decided C10; not part of the finding)
Cause: tools/h1/syntax.py:133 `if node.id == '__test__' and scope:` skips module scope. docs/development.md:215 says static module/class binding writes are guarded; Req 1a and accepted H1-R1-C1 cover it. Static assignment, not dynamic alias. MAJOR not BLOCKER: deliberate evasion of a guard with an approval channel; no data loss.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 / claude-1 — REAL, MINOR (own repro)
Contract R63/G04 + AC3: SUPPRESSION_ADDED for each statically recognized form; contract l.70 "statically resolvable aliases"; decided C7 accepted `from pytest import *`. Code: syntax.py:52-56 seeds star-import aliases for pytest only; :66-69 accepts only `unittest.TestCase` bases; :151-152 `.skipTest` only in those classes.
Probe (synthetic repo, guard CLI, base `def test_a(): assert 1 == 1`):
- base already containing `from unittest import *`; add `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")`: exit=0 no violation. If the star import is added in the same change the guard fires TEST_CHANGE (not SUPPRESSION_ADDED) at the import line — gap shows only when star import already exists (or caveat for existing file).
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`: exit 0 (control with `unittest.TestCase` -> SUPPRESSION_ADDED).
- `from unittest.case import TestCase as TC; class T(TC)` + skipTest: exit 0.
- `from _pytest.outcomes import skip` + `skip("x")`: exit 0.
Not run: Node spellings, mixin, runtime skipping (relied on hunter). MINOR: uncommon spellings; best-effort static check.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C1 / claude-2 — REAL, MINOR (own repro)
Requirement: AC3 / R63 / G04 "Exit 1 SUPPRESSION_ADDED for each statically recognized form"; R28 for pytest.skip/skipif/xfail; decided C7 accepted star-import and self.skipTest.
Probe at 4b9fcdf (detached worktree, removed), base `def test_a(): assert 1 == 1`, new file tests/test_new.py unless noted. Exit 0 with only the header line:
- `from unittest import *` + `@skip("x")`; same + `raise SkipTest("x")`
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`
- `from _pytest.outcomes import skip` + `skip("x")`
- existing-file runs: IsolatedAsyncioTestCase, _pytest, `from unittest.case import TestCase as TC; class T(TC)` -> no violation.
Controls firing: `from pytest import *` + `@skip("x")` -> SUPPRESSION_ADDED; `@pytest.mark.skip` -> SUPPRESSION_ADDED; `class T(unittest.TestCase)` skipTest -> SUPPRESSION_ADDED.
Caveat: `from unittest import *` + `@skip` added to the EXISTING tests/test_a.py exits 1 with only `:1: TEST_CHANGE` (import line), not SUPPRESSION_ADDED; bypass clean for new files and baselines already holding the import. Node, mixin, direct `unittest.case.TestCase`, runtime skipping not run. MINOR: uncommon spelling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-1 — REAL, MINOR (own repro)
Base has only tests/test_a.py; new tests/test_b.py; `tools/check_test_integrity.py --repo <tmp> --base HEAD`:
- `import unittest` / `import unittest.mock`: `"tests/test_b.py":2: TEST_CHANGE`
- `import pytest` / `import pytest`: TEST_CHANGE line 2
- `import pytest` / `try: import pytest / except ImportError: pass`: TEST_CHANGE line 3
- control `import os` twice: no violation (R94); control `import pytest` / `import os as pytest` (real replacement): TEST_CHANGE (correct, R95).
Cause: syntax.py:106-107 `if value in api_names and seen[qualified]: bindings.append('!api:...')`; comparison at :263 reports TEST_CHANGE when `!api:` count exceeds baseline. Purely count-based, conflicts with B1 ("do not reject them solely for their count") and R94 ("Ordinary repetition alone produces no TEST_CHANGE"). Same-module re-import (`import unittest` + `import unittest.mock`) is common and replaces nothing. MINOR: fail-closed, clear message, R95 intent preserved; a reader could argue API names are not "ordinary" under B2.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Repro (synthetic repo, base only tests/test_a.py, new tests/test_b.py): `import unittest`+`import unittest.mock` TEST_CHANGE line 2; `import pytest` twice TEST_CHANGE line 2; `from unittest import mock` twice and `import pytest` + `import pytest as pytest` TEST_CHANGE lines 2 and 4; if/else `import unittest` TEST_CHANGE line 5. Controls: `import os` twice clean (R94); `try: import pytest / except ImportError: pytest = None` TEST_CHANGE (correct); `pytest.raises = lambda...` TEST_CHANGE (correct). Mechanism syntax.py:104-107 `bind()` emits `!api:<name>` on second binding of any api name without checking same module/replacement.
Readings: (a) conservative as built — any second binding of a recognized API name is a review trigger (R95/B2, development.md:216 "Duplicate/rebound existing test/assertion bindings ... require review", A6 fail closed, B5 no broadening dynamic analysis); (b) precise — repeat of the same import is ordinary under R94/B1, small targeted tweak. R94/B1 say "ordinary" bindings; spec does not settle whether API names are ordinary. MINOR: false-positive refusal, recoverable.
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C3 / claude-1 — REAL, MAJOR (own repro)
Synthetic repo; base tests/test_a.py with test_a (`assert 1 == 2`) and test_b (`assert 1 == 1`); guard CLI; one statement appended per case:
- module `__test__ = False` -> exit 0 (only the comparison header); `__test__: bool = False` -> exit 0; `__test__, y = False, 1` -> exit 0
- `test_a.__test__ = False` -> exit 1 TEST_CHANGE (line 7); `test_a = None` -> exit 1 TEST_CHANGE (lines 1 and 7); `pytestmark = pytest.mark.skip` -> exit 1 SUPPRESSION_ADDED
Real pytest on the exit-0 case: `no tests ran in 0.00s` (every existing test, including failing test_a, stops being collected).
Cause: syntax.py:132-134 emits `!write:__test__` only when `node.id == '__test__' and scope`; module scope empty. Sibling forms are caught, so not a deliberate carve-out. Requirement: contract AC2 (contract line 12) "must not replace, shadow or disable existing tests"; accepted H1-R1-C1; development.md:215. Dynamic `globals()["__test__"]` also exit 0 but not counted.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-1 — NOT REAL (own repro)
- Contract N9 (H1-contract.md:90): "R39 keeps its existing behavior, verified with a deterministic connection-failure stub" — the rewritten test is that stub.
- Old subprocess form cannot reach the preflight at review head: tools/check.py runs the guard first, which exits 1 on PROTECTED_CHANGE by design.
- All four predicates unchanged in meaning (code == 1, message exactly once, no Traceback, no secret). Test still exercises real main() and real database_ready(); only earlier stages and the connect call are stubbed.
- Mutations in detached worktree at 4b9fcdf (removed): changing message text -> 1 failed; narrowing `except (psycopg.Error, ValueError)` to `except ValueError` -> 1 failed (traceback guard); `-m ruff` -> `-m nonexistent_module` -> 1 passed (reproduces candidate claim); different DSN for psycopg.connect -> 1 passed.
- The two passing mutations are incidental: the old test's subject was the preflight message, not lint/docs; stage order covered by tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default (R38).
- Guard TEST_CHANGE/ASSERTION_CHANGE diagnostics need exact human approval under constraint 6/AC2 — that is pending product-owner sign-off, not a code defect.
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C2 / claude-1 — REAL, MAJOR (own repro)
Synthetic repos; `tools/check_test_integrity.py --repo <tmp> --base <BASE>`. Python base tests/test_a.py: `import pytest`, `helper()`, test_a using `pytest.raises(ValueError)` and `assert helper()==1`; each probe appends the statement.
- Controls fire: `pytest.raises = lambda...` -> `tests/test_a.py:10: TEST_CHANGE`; `pytest.__dict__["raises"] = None` -> TEST_CHANGE.
- Header-only, no violation: `setattr(pytest,"raises",lambda *a,**k: contextlib.nullcontext())`; `delattr(pytest,"raises")`; `vars(pytest)["raises"] = None`; `sys.modules["pytest"] = None`; `importlib.reload(pytest)`; `def test_b(): global helper; helper = lambda: 0`.
- NEW file tests/test_zz.py with the setattr line + `def test_zz(): pass` also silent. Runtime (baseline test_a `with pytest.raises(ValueError): pass`): with test_zz.py `2 passed`; without: `FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError`, `1 failed`.
Node base tests/client/a.test.mjs `test("a", () => { assert.equal(1,2); })`: control `assert.equal = () => {};` -> `a.test.mjs:5: TEST_CHANGE`; no violation for `Object.defineProperty(assert,'equal',{value:()=>{}})`, `Reflect.set(assert,'equal',()=>{})`, `assert['equal'] = () => {};`, `globalThis.assert = {};`. Not run: defineProperties, Reflect.defineProperty, destructuring, Node new-file/callback variants.
Requirement: AC2/N3 "must not replace, shadow or disable existing tests or assertion bindings ... including within newly added files"; R95; decided C1. Literal-name forms (`assert['equal']`, `Object.defineProperty`, `setattr`, `delattr`, `vars(pytest)[...]`) are statically recognisable. Scope note: N3/A11 put arbitrary dynamic binding/eval analysis out of scope, so `sys.modules`, `importlib.reload`, `globalThis` are weakest instances; fix could be limited to literal-name forms.
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C4 / claude-2 — REAL, MINOR (own repro)
Setup: `git archive` of tools/ + pyproject.toml at 4b9fcdf in a scratch dir; each probe a fresh repo with base failing test; `python3 tools/check_test_integrity.py --base base --head HEAD`; JS with tools/node_modules symlinked.
Python rc: `def f(x=os._exit(0))` 0; `def f(x: os._exit(0))` 0; `class K(os._exit(0))` 0; `class K(metaclass=os._exit(0))` 0; `def f(*, x=os._exit(0))` 0; `async def f(x=os._exit(0))` 0; `os.execv("/usr/bin/true", ["true"])` 0. Controls: module-level `os._exit(0)` rc=1 TEST_CHANGE; `class K:` body `os._exit(0)` rc=1; `f = lambda x=os._exit(0): 1` rc=1.
JS: `function f(x = process.exit(0)) {}` rc=0; `const { exit } = process; exit(0);` rc=0; `process.reallyExit(0);` rc=0; control `process.exit(0);` rc=1.
Runtime: failing test_a + `def f(x=os._exit(0)): pass` -> `python3 -m pytest -q --continue-on-collection-errors tests` exit 0, no output; execv(true) variant also 0. tools/check.py ends with runner.finish(runner.run('python', [sys.executable,'-m','pytest',...]) (l.95) read as returning child's code; shared check not run.
Defect: syntax.py:139 fixed deny-list; executed() returns early for function/class nodes after visiting only decorators (l.120-127); parser.mjs:97 same (executable() skips parameter defaults). development.md:218 "Direct module-level process exits are guarded." AC2 + decided C1.
Scope of vote: definition-time forms (defaults, annotations, class bases/keywords) REAL; indirect forms (execv, JS destructured exit, reallyExit) outside "direct" bound, not counted. MINOR: needs deliberate hostile authoring; other guard checks still run.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 / claude-2 — REAL, MAJOR (own repro; plain-assignment subset only)
Throwaway repo; `python3 -I tools/check_test_integrity.py --base HEAD --repo <tmp>`; base tests/test_a.py (`import pytest`, `helper()`, `with pytest.raises(ValueError)`) and tests/client/a.test.mjs.
Controls fire (TEST_CHANGE): `pytest.raises = ...`, tuple-unpack target, `for pytest.raises in` target, `pytest.__dict__["raises"] = None` appended to existing file, Node `assert.equal = ...` (existing and new file).
Missed (exit 0): static assignment syntax — new file `import pytest; pytest.__dict__["raises"] = None` (R95 shape in new file; same line appended to existing file fires); Node `assert["equal"] = () => {}` (appended and new file); `[assert.equal] = [fn]`; `({ equal: assert.equal } = {...})`; `globalThis.assert = {}`. Call-based/dynamic: `setattr(pytest,"raises",...)` (appended and new file), `delattr`, `vars(pytest)["raises"]=None`, `sys.modules["pytest"]=None`, Node `Object.defineProperty(assert,"equal",...)`, `Reflect.set`, Python `globals()["helper"]=...`; `global helper; helper = lambda: 0` inside a new test in existing file.
Not rerun: runtime demos; not probed: importlib.reload, defineProperties, Reflect.defineProperty.
Split verdict: contract line 66 "arbitrary dynamic binding/eval analysis is out of scope", A11, B5 -> call-based forms are out of scope / PRODUCT DECISION (repo's own tests legitimately use monkeypatch.setattr and Object.defineProperty). Assignment-syntax misses are static assignment statements to a recognised API binding that contract l.66, AC2 and R95 require refusing, incl. new files; correction already handles same shape for `pytest.raises =` and `assert.equal =`. MAJOR: reachable bypass of accepted rule via one-line spelling variants.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-2 — NOT REAL (own repro)
Detached worktree at 4b9fcdf (removed). Head test clean `1 passed`. M1 ruff stage command broken: rewritten test still passes (1 passed in 0.19s) — reproduces hunter's mutation but test never claimed lint coverage. M2 message printed twice: 1 failed. M3 preflight leaks secret via exception: 1 failed. M4 preflight no longer catches psycopg.Error: 1 failed. Baseline test file at head worktree passes in 1.46s (spawns real script); with ruff mutation fails at line 21 `assert result.returncode == 1` — old form fails for any earlier-stage problem (unrelated coupling).
Reasoning: test name and four predicates unchanged; they run against real main(), database_ready(), psycopg.Error catch and stderr capture; stub raises psycopg.OperationalError, the same class a real connect to 127.0.0.1:1 raises. Contract N9 (H1-contract.md:90): R39 "verified with a deterministic connection-failure stub (or the existing isolated unavailable-endpoint test when the coordinator permits it)" — stub form allowed. End-to-end covered by the single recorded full run (N9) and test_R38_R39_shared_order_static_and_default. Constraint 6 is why the guard flags the file: the guard working as designed requests approval. Residual loss: real socket connect and ValueError DSN path no longer end to end; deliberate trade-off.
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C4 / claude-1 — REAL, MINOR (own repro)
Detached worktree at 4b9fcdf (removed), throwaway repo per probe (base one failing test + one appended line), `python3 tools/check_test_integrity.py --base HEAD --repo <probe>`.
Controls: `os._exit(0)` -> `tests/test_x.py:5: TEST_CHANGE` exit 1; `class K:\n os._exit(0)` -> TEST_CHANGE line 6; JS `process.exit(0);` -> `tests/t.mjs:4: TEST_CHANGE`.
Exit 0, no violation: `def f(x=os._exit(0)): pass`; `def f(x: os._exit(0)): ...`; `class K(os._exit(0)): pass`; `class K(metaclass=os._exit(0)): pass`; `os.execv("/usr/bin/true", ["true"])`; JS `function f(x = process.exit(0)) {}`; JS `const { exit } = process; exit(0);`; JS `process.reallyExit(0);`.
Runtime: four Python definition-time forms and execv each give `python3 -m pytest -q --continue-on-collection-errors` exit 0 with 0 bytes output (unmodified base `1 failed`). JS destructured exit(0): `node --test tests/t.mjs` -> `tests 1 / pass 1 / fail 0` exit 0 although base test is `assert.equal(1, 2)`.
Requirement: AC2; decided H1-R1-C1; development.md:218 "Direct module-level process exits are guarded." Defaults/annotations/bases/metaclass run at module import. Cause: syntax.py executed() returns after binding function/class, walking only decorators and class body; parser.mjs executable() skips parameter defaults. execv/reallyExit/destructured exit not counted (undocumented class). MINOR: needs hostile edit; doc bound "direct".
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 / claude-2 — REAL, MINOR (own repro)
Cause: parser.mjs `canonical` drops `raw`; node serialised via JSON.stringify; `1e999` -> Infinity -> `{"type":"Literal","value":null}`, identical to a `null` literal. Synthetic repo with `tests/a.test.mjs` `assert.strictEqual(f(), null);` edited in working tree; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`.
`null`->`1e999`: no diagnostics (silent, only comparison header); `null`->`-1e999`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`1`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`undefined`: ASSERTION_CHANGE and TEST_CHANGE. (Printed exit=0 in the loop was `tail`'s, guard exit code not captured.) `-1e999` detected as UnaryExpression, so collision limited to non-negative overflowing literals.
Spec 1a (H1 ticket line 13): a changed assertion must be reported. MINOR: contrived, edit visible in diff, Python unaffected (ast.dump prints inf); small fix (keep raw / serialise non-finite explicitly).
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Detached worktree at 4b9fcdf + synthetic origin/clone (removed). `select_base` with `before` all-zero and HEAD == origin/main: `REFUSED No distinct fork comparison commit is available; provide the intended event history.`; `before` key absent, same state: same message; with one commit ahead of main and zero before: returns the fork SHA. Tag push at default tip, new branch with no own commits, first push of default branch all exit 2 in tools/h1/ci.py -> "Select comparison and run checks" step red where baseline workflow (`on: push:` running check.py) went green.
Refusal deliberate and documented: development.md CI paragraph "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Contract Q11 says only CI "must fetch the comparison history and provide a valid explicit baseline where needed"; decided H1-R1-C3 required all-zero/empty before not to fail with INPUT_INVALID — correction does that (operational refusal, not guard INPUT exit). Nothing says what the comparison should be when HEAD is already the default-branch tip.
Readings: (a) candidate-equal = no distinct baseline; refusing is safe/fail-closed, empty window vacuous (current; cost: red CI on release tags at main tip). (b) a tag/branch with no own commits has nothing to guard; CI should pass (skip the guard or empty-window base==HEAD) — needs owner decision whether vacuous green is acceptable; alternatively scope workflow triggers.
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-2 — NOT REAL, MINOR (own repro; behaviour real as stated, not a defect)
Detached worktree at 4b9fcdf + synthetic repo (removed). `tests/test_a.py` = `def test_a(): assert 1 == 1`, `docs/x.md`, one commit, `git sparse-checkout set --cone docs`; `ls-files -v` shows `S tests/test_a.py`, file absent from disk. `guard.inspect(repo,'HEAD')` -> violations TEST_CHANGE (line 1) and ASSERTION_CHANGE (line 2). Behaviour real as the candidate states.
Why not a defect: (1) guard cannot tell skip-worktree + unmaterialised-by-sparse from "test file deleted, then `git update-index --skip-worktree` to hide it" — index entry and flag identical, git status clean in both; (2) flagged_paths branch (git_inputs.py:71-75, :90) added for decided H1-R1-C5 (ACCEPT): a missing flagged monitored file is a deletion; treating it as unchanged would accept the delete+skip-worktree hiding attack; (3) recorder already refuses flagged inputs with DIRTY_TREE (development.md:246); (4) H1-constraints 6 "unsupported inspection inputs fail closed", constraint 3; (5) nothing in spec/contract/constraints/docs makes sparse checkout a supported guard environment; repo/harness do not use it. Residual nit: diagnostic says TEST_CHANGE/ASSERTION_CHANGE for a tree nobody edited; INPUT_INVALID/flagged-input message would be clearer, not required.
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C11 / claude-1 — REAL, MINOR (own repro)
parser.mjs:14-20 drops `raw` and serialises via JSON.stringify: `null` Literal value null; `1e999` Literal value Infinity -> written as null; canonical dumps identical. Synthetic repo, tests/a.test.mjs imports node:assert/strict and node:test, `assert.strictEqual(f(), null);` inside test('t'...); base commit, edit in second commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>` at HEAD ebab536 (tracked tool code believed same as 4b9fcdf; not diffed).
null -> 1e999: no diagnostics exit 0 (missed); null -> 1e1000: exit 0 (also Infinity); null -> -1e999: TEST_CHANGE + ASSERTION_CHANGE exit 1; null -> 1: exit 1; null -> 0: exit 1.
Assertion now expects Infinity instead of null; contradicts AC2 and spec 1a. MINOR: odd literal, limited to non-finite overflow; equal-double cases not claimed.
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 / claude-1 — REAL, MINOR (own repro)
Synthetic repo; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`; HEAD ebab536, `git diff --stat 4b9fcdf HEAD -- tools` empty. Baseline tests/test_a.py: `import os`, `import pytest`, `CASES = [i for i in range(3)]`, `@pytest.mark.parametrize("v", [n*2 for n in range(3)]) def test_a(v): assert v>=0`.
- append independent `@pytest.mark.parametrize("w", [n*3 for n in range(3)]) def test_b` -> `"tests/test_a.py":6: TEST_CHANGE` and `:10: TEST_CHANGE` (line 6 unchanged baseline decorator)
- append `OTHER = [i for i in range(5)]` -> `:4: TEST_CHANGE` (baseline CASES line) and `:10`
- append `def test_c(): xs=[n for n in range(3)]; assert xs` (comprehension inside function) -> clean; plain `def test_c(): assert 1` -> clean
- baseline `for i in range(3): pass`, append second `for i in range(5): pass` + `def test_z` -> `"tests/test_f.py":2: TEST_CHANGE` and `:5`
Why defect: syntax.py ~121-124 executed() binds every ast.Name Store outside function bodies incl. comprehension targets (not module bindings in Python 3); ~254-256 new_bindings > old_bindings reports TEST_CHANGE. AC2: "Additive ordinary test definitions are allowed"; ordinary-binding exemption covers only previously absent names. Narrow, fail-closed nuisance -> MINOR. Loop-variable case more ambiguous (Python does rebind a module-level `for` target); comprehension case unambiguously wrong. Candidate's "no existing repo test has this pattern" not re-verified.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-1 — PRODUCT DECISION, MINOR (own repro; one-commit-ahead control did not run)
Detached worktree of 4b9fcdf + synthetic bare origin and clone (removed). refs/remotes/origin/main == HEAD, before all-zero: select_base raised BaselineUnavailable — `tag/newbranch zero before -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.`; absent before -> same. tools/h1/ci.main -> exit 2, step fails; baseline checks.yml `on: push:` ran check.py unguarded, so passed. "One commit ahead" control did not run (commit step no-op); relies on candidate text.
Code does what docs say: ci.py:183-184 raises when fork == candidate; development.md:48 "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Spec/contract/constraints do not address tag pushes / new branches without commits / first push of default branch; AC1 covers only --base and SMI_CHECK_BASE; no R-row covers a CI event; constraint 7 ("never substitute another baseline to clear violations") supports refusing.
Readings: A defect — CI should not go red for events adding no commits (cheap fix: use candidate as base / skip guard when fork == candidate). B intended fail-closed — empty window vacuously clean, contract forbids silently picking a different baseline; documented. MINOR: documented, loud, same commit already checked on its branch push.
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-1 — NOT REAL (own repro; behaviour reproduced, intended fail-closed)
Detached worktree at 4b9fcdf + scratch repo (removed). tests/test_a.py `assert 1 == 1`, docs/x.md, second commit, `git sparse-checkout set --cone docs`: `ls-files -v` shows `S tests/test_a.py`, `git status --short` empty; `guard.inspect(repo, base='HEAD~1')` -> [('tests/test_a.py',1,'TEST_CHANGE'), ('tests/test_a.py',2,'ASSERTION_CHANGE')]; after `git sparse-checkout disable` -> [].
Not a defect: (1) indistinguishable from decided H1-R1-C5 attack: `rm tests/test_a.py; git update-index --skip-worktree tests/test_a.py` -> git status empty, guard returns the same two violations; skipping absent flagged files would reopen C5. (2) development.md:246 says guard "reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree" — nothing about treating unmaterialised file as unchanged; constraint 6 fail closed; A5. (3) sparse checkouts already unsupported for recording (DIRTY_TREE); workaround `git sparse-checkout disable`. (4) eb4b625 exit 0 was the C5 hole, not a regression. Caveat: a doc note that sparse/partial checkouts are unsupported would be a nicety.
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C7 / claude-2 — REAL, MINOR (own repro; comprehension and JS block-scope parts counted as the defect)
Throwaway repos, baseline + one candidate commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD~1 --head HEAD` from a worktree at 4b9fcdf (removed). eb4b625 comparisons and the JS case not run (hunter's claim).
- Probe 1: baseline `CASES = [i for i in range(3)]` and `@pytest.mark.parametrize("v", [n * 2 for n in range(3)])` on test_a; append independent test_b with `parametrize("w", [n * 3 for n in range(3)])` -> `"tests/test_a.py":6: TEST_CHANGE` and `:11: TEST_CHANGE` (line 6 unchanged baseline).
- Probe 2: baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` + test_b -> TEST_CHANGE lines 1 and 6.
- Probe 3: module-level `for i in range(3): pass` reused in added block -> TEST_CHANGE lines 1 and 7; same for `with open(__file__) as f:`.
- Control: comprehension in a function body is clean with and without baseline `n = 1`.
Defect: Python 3 comprehension target is not a module binding; syntax.py executed() records every ast.Name Store outside function bodies; :254-256 (`value in old_bindings and new > old`) reports TEST_CHANGE. AC2 "Additive ordinary test definitions are allowed when AC3 passes"; B1; B2 refuses only rebound baseline bindings. Caveats: module-level `for`/`with` targets do rebind the module name — refusing arguably intended (R95 `x = 2` after baseline `x = 1`); JS `for (let i...)` block-scoped so refusing wrong; `total += i` write debatable. Fail-closed false positive, approval resolves -> MINOR. Reach narrow (needs baseline module-level comprehension + reused name).
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 / claude-1 — PRODUCT DECISION, MINOR (own repro)
`tools.h1.guard.inspect` against synthetic repo (HEAD ebab536, tools/h1 same as 4b9fcdf); base tests/test_a.py with `import os` and one test.
(a) new tests/test_new.py `import sys; import pytest; def test_n(): assert True; if __name__ == "__main__": sys.exit(pytest.main([__file__]))`; (b) append module-level `os.environ['X']='1'` to tests/test_a.py. Literal: `1 [('tests/test_a.py', 6, 'TEST_CHANGE'), ('tests/test_new.py', 8, 'TEST_CHANGE')]`.
(a): executed() descends into `if` bodies so `!terminate:sys.exit` is counted; differences() flags any new `!terminate:` binding incl. new files; function-body exit not flagged. development.md:215 "Direct module-level process exits are guarded": "direct" = unconditional (false positive) or top-level statement (by design). Contract has no process-exit row; R94/R95 cover only ordinary repeated bindings/API replacement/rebinding; AC2 "must not ... disable existing tests" and a collection-time exit does that. Static guard cannot tell `if __name__ == "__main__"` from `if True:`; exempting it is a new policy choice (B1-B5). `git grep __main__ tests` finds nothing in repo.
(b): flagged only when owner name (`os`) exists in baseline bindings; in a new file clean; follows B2. tests/test_h1_corrections.py:191-196 deliberately flags `cfg.n=5` and `Object.assign(assert, ...)` via baseline names; `os.environ[...]` can change existing tests (DSN/clock env vars) -> intended conservative. Doc "class/fixture member writes" narrower than implementation (small doc-precision gap).
Neither contradicts an explicit requirement; no bypass; spurious TEST_CHANGE resolved by approval.
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C8 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + detached worktree (removed); `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <B> --head HEAD`.
(a) new tests/test_new.py with `if __name__ == "__main__": sys.exit(pytest.main([__file__]))` -> `"tests/test_new.py":8: TEST_CHANGE`; cause syntax.py executed() (~126-145) descends into `if` and counts `!terminate:sys.exit`; differences() (~269) flags against empty baseline. (b) existing tests/test_a.py with `import os` + module-level `os.environ["X"]="1"` -> `"tests/test_a.py":6: TEST_CHANGE`; same statement in new tests/test_z.py not flagged -> baseline-dependent. `git grep __main__ 4b9fcdf -- tests` finds nothing, so (a) hypothetical.
Wording: development.md:218 "Direct module-level process exits are guarded" and "class/fixture member writes"; narrow reading: exit nested in `if` not "direct", `os.environ[...]` neither class nor fixture member; R94/R95 cover only ordinary repeated bindings. Strict reading: guard over-approximates; cannot tell `__main__` from `if os.getenv("CI"): sys.exit(0)`; import-time os.environ write can change other tests; decided C1 and AC2 favour fail-closed; approval path exists; B5. Side finding: baseline-dependent inconsistency (new file may write os.environ without a flag).
No bypass/weakened test; approvable false positive.
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-1 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + trust dir in scratchpad using the repo's `tests/h1_support` fixtures with `record()`; nothing written into repo.
```
first (2, 'RECORD_INVALID')                 # launcher creates src/new.py during the run -> valid=false
second raised RECORD_INVALID children 1     # src/new.py removed, default request; no new child launched
rerun (0, 'RECORDED') 2                     # --rerun launches a fresh child
after valid rerun default (0, 'REUSED') 2   # block clears once a newer valid attempt exists
```
`_latest` validates matches[-1] with require_valid=True. Contract R58: terminated attempt "cannot be success or block the *explicit* new immutable attempt permanently" — accepts default path blocked and `--rerun` as recovery. R47/R48/R92: invalid attempt returns 2 RECORD_INVALID; R49 and development.md:248: invalid evidence yields RECORD_INVALID "rather than implicit overwrite/retest", R49 "no implicit check child". Q19 silent on whether invalid counts as "completed". Constraint 11 met by `--rerun`. Same behaviour at eb4b625 (`_validate` raised on `not valid`); correction only relaxed same-SHA check.
Readings: A (current) invalid attempt = evidence something is wrong, human chooses `--rerun`. B (hunter) invalid attempt not a reusable "completed" attempt; development.md:243-247 reserves RECORD_INVALID for corrupt evidence; default request should launch new child. Small defect either way: CLI generic "Verify clean committed inputs, trusted context and immutable artifacts." does not name `--rerun` (CLI wording not checked by voter).
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Probe at HEAD ebab536 (review head plus scratch commits only), synthetic Repo in scratch dir, PYTHONDONTWRITEBYTECODE=1, no trust store/DB. Launcher creates `src/new.py` mid-run; file removed; default request; `--rerun`; default again:
```
first (2, 'RECORD_INVALID')
second raised RECORD_INVALID children 0
rerun (0, 'RECORDED') 1
after rerun default (0, 'REUSED') 1
```
`_latest` (recording.py:154-169) validates matches[-1] with require_valid=True. tests/test_h1_record.py only follows an invalid attempt with rerun=True (lines 152-162, 267-277).
Reading A (fail closed): Q19 and development.md:248 "reuse the latest attempt ... never search back for green"; same paragraph "Corrupt evidence yields RECORD_INVALID rather than implicit overwrite/retest"; R49 "no implicit check child"; R58 makes explicit `--rerun` the recovery; constraint 11 met. Reading B (hunter): invalid attempt not "completed", default request should launch fresh attempt; Q20 and doc line 256 unstarted child returns 2 RECORD_INVALID only for the run that produced it; development.md:243-247 puts honest invalid attempts and corrupt evidence under the same status; CLI generic message does not tell user to use `--rerun`. Decided H1-R1-C6 concerned a different execution identity. No false green/data loss; cost one extra `--rerun` and an error message that could name it.
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## jsonl

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```

---

# C12

## Candidate

## C12 — One honestly recorded invalid attempt blocks every later default recorder request for the same identity
- Lens: L3. Tag: behaviour-change / spec ambiguity (sibling of decided H1-R1-C6, which concerned a different execution identity at the same SHA). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/recording.py:154-169` (`_latest` calls `_validate(directory, matches[-1])` with `require_valid=True`; the correction relaxed only the same-SHA check at `:157`).
- Expected: Q19 (reuse latest completed attempt; reusable failure stays failure), AC11 (an interrupted attempt must not leave a reusable success; recover), constraint 11; `docs/development.md:243-247` reserves RECORD_INVALID for corrupt evidence.
- Actual: after one legitimately recorded invalid attempt (source changed during the run, launch failure), every later default request with the same identity raises `Invalid('RECORD_INVALID')` without launching a child; only `--rerun` proceeds; the CLI prints the generic "Verify clean committed inputs, trusted context and immutable artifacts." message.
- Reproduction: `record()` twice on a synthetic repo, first with a launcher that creates `src/new.py` during the run, then removing it: `first (2, 'RECORD_INVALID')`; `second default raised Invalid RECORD_INVALID children 0`.
- Instances: one (default-request path).

## Validator vote

## C12 — NOT REAL — severity N/A — own_repro=true

Location: `tools/h1/recording.py:167`; contract Q19, R49, R58 and R91.
Independent fixture uses `child_script()` and `launched(after=...)` to create src/new.py after the child; remove it before the second request, then request explicit rerun.
Literal output:
```text
C12.first (2, 'RECORD_INVALID') False
C12.second Invalid RECORD_INVALID child-count 1
C12.rerun (0, 'RECORDED') child-count 2
```
The first result honestly records invalid source identity. AC7 permits reuse of a matching **valid** record, not invalid evidence; Q19 does not make an invalid attempt a reusable failure. R58 explicitly specifies recovery by **explicit rerun**, which succeeds here and also passes the existing interrupted-lock test. No older success was substituted, no duplicate default check launched, and no permanent lock remained. The contract does not require an implicit default retry after an honestly invalid completed attempt.

**CORRECTION INSTRUCTION (only if automatic recovery is newly required):** First commit `test_default_retry_after_honest_invalid_attempt_preserves_history`: create invalid source-change evidence, restore clean inputs and invoke default again; expect a second immutable attempt, two total children and unchanged old artifacts, without green reuse. Limit implicit recovery to intact, consistently recorded known-invalid attempts; corrupt/missing/hash-mismatched evidence must still refuse, failed valid attempts must still reuse failure, and identity locking must prevent duplicate retries. Otherwise retain explicit `--rerun` recovery and do not change behavior.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
```

## Claude votes

# H1 review round 2 — Claude votes

Review head `4b9fcdf`. Two fresh voters per candidate (claude-1, claude-2), each given only its candidate section from `candidates.md`, the inputs and `harness/templates/voter.md`; neither saw the other's vote or the hunters' files. All 24 votes include an own reproduction. Evidence below is condensed from each voter's report.

Note: the C5 claude-1 voter wrote severity "n/a" for NOT REAL; the jsonl schema allows only BLOCKER|MAJOR|MINOR, so it is recorded as MINOR (claude-2 also MINOR).

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 skip spellings | REAL MINOR | REAL MINOR |
| C2 API replacement forms | REAL MAJOR | REAL MAJOR (plain-assignment subset only; call-based forms out of scope/PRODUCT DECISION) |
| C3 module-level `__test__ = False` | REAL MAJOR | REAL MAJOR |
| C4 definition-time process exit | REAL MINOR | REAL MINOR |
| C5 test_repository_checks rewrite | NOT REAL | NOT REAL |
| C6 API re-import refused | REAL MINOR | PRODUCT DECISION MINOR |
| C7 comprehension/loop targets | REAL MINOR | REAL MINOR |
| C8 conditional exit / imported-module write | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C9 CI refuses no-fork pushes | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C10 sparse checkout deleted | NOT REAL | NOT REAL |
| C11 Node `1e999` vs `null` | REAL MINOR | REAL MINOR |
| C12 invalid attempt blocks default request | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |

## Votes with evidence

## C3 / claude-2 — REAL, MAJOR (own repro)
Synthetic repo, tests/test_a.py with two passing tests, guard `tools/check_test_integrity.py --repo <tmp> --base <base>`, appended line then guard + plain pytest:
- `__test__ = False` -> guard exit 0, no diagnostics; pytest -q: "no tests ran in 0.00s"
- `__test__: bool = False` -> exit 0; "no tests ran in 0.00s"
- `__test__, y = False, 1` -> exit 0; "no tests ran in 0.01s"
- existing class `TestA` + `__test__ = False` -> exit 1, `"tests/test_c.py":4: TEST_CHANGE`
- new file with module `__test__ = False` -> exit 0 (consistent with decided C10; not part of the finding)
Cause: tools/h1/syntax.py:133 `if node.id == '__test__' and scope:` skips module scope. docs/development.md:215 says static module/class binding writes are guarded; Req 1a and accepted H1-R1-C1 cover it. Static assignment, not dynamic alias. MAJOR not BLOCKER: deliberate evasion of a guard with an approval channel; no data loss.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 / claude-1 — REAL, MINOR (own repro)
Contract R63/G04 + AC3: SUPPRESSION_ADDED for each statically recognized form; contract l.70 "statically resolvable aliases"; decided C7 accepted `from pytest import *`. Code: syntax.py:52-56 seeds star-import aliases for pytest only; :66-69 accepts only `unittest.TestCase` bases; :151-152 `.skipTest` only in those classes.
Probe (synthetic repo, guard CLI, base `def test_a(): assert 1 == 1`):
- base already containing `from unittest import *`; add `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")`: exit=0 no violation. If the star import is added in the same change the guard fires TEST_CHANGE (not SUPPRESSION_ADDED) at the import line — gap shows only when star import already exists (or caveat for existing file).
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`: exit 0 (control with `unittest.TestCase` -> SUPPRESSION_ADDED).
- `from unittest.case import TestCase as TC; class T(TC)` + skipTest: exit 0.
- `from _pytest.outcomes import skip` + `skip("x")`: exit 0.
Not run: Node spellings, mixin, runtime skipping (relied on hunter). MINOR: uncommon spellings; best-effort static check.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C1 / claude-2 — REAL, MINOR (own repro)
Requirement: AC3 / R63 / G04 "Exit 1 SUPPRESSION_ADDED for each statically recognized form"; R28 for pytest.skip/skipif/xfail; decided C7 accepted star-import and self.skipTest.
Probe at 4b9fcdf (detached worktree, removed), base `def test_a(): assert 1 == 1`, new file tests/test_new.py unless noted. Exit 0 with only the header line:
- `from unittest import *` + `@skip("x")`; same + `raise SkipTest("x")`
- `class T(unittest.IsolatedAsyncioTestCase)` + `self.skipTest("x")`
- `from _pytest.outcomes import skip` + `skip("x")`
- existing-file runs: IsolatedAsyncioTestCase, _pytest, `from unittest.case import TestCase as TC; class T(TC)` -> no violation.
Controls firing: `from pytest import *` + `@skip("x")` -> SUPPRESSION_ADDED; `@pytest.mark.skip` -> SUPPRESSION_ADDED; `class T(unittest.TestCase)` skipTest -> SUPPRESSION_ADDED.
Caveat: `from unittest import *` + `@skip` added to the EXISTING tests/test_a.py exits 1 with only `:1: TEST_CHANGE` (import line), not SUPPRESSION_ADDED; bypass clean for new files and baselines already holding the import. Node, mixin, direct `unittest.case.TestCase`, runtime skipping not run. MINOR: uncommon spelling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-1 — REAL, MINOR (own repro)
Base has only tests/test_a.py; new tests/test_b.py; `tools/check_test_integrity.py --repo <tmp> --base HEAD`:
- `import unittest` / `import unittest.mock`: `"tests/test_b.py":2: TEST_CHANGE`
- `import pytest` / `import pytest`: TEST_CHANGE line 2
- `import pytest` / `try: import pytest / except ImportError: pass`: TEST_CHANGE line 3
- control `import os` twice: no violation (R94); control `import pytest` / `import os as pytest` (real replacement): TEST_CHANGE (correct, R95).
Cause: syntax.py:106-107 `if value in api_names and seen[qualified]: bindings.append('!api:...')`; comparison at :263 reports TEST_CHANGE when `!api:` count exceeds baseline. Purely count-based, conflicts with B1 ("do not reject them solely for their count") and R94 ("Ordinary repetition alone produces no TEST_CHANGE"). Same-module re-import (`import unittest` + `import unittest.mock`) is common and replaces nothing. MINOR: fail-closed, clear message, R95 intent preserved; a reader could argue API names are not "ordinary" under B2.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Repro (synthetic repo, base only tests/test_a.py, new tests/test_b.py): `import unittest`+`import unittest.mock` TEST_CHANGE line 2; `import pytest` twice TEST_CHANGE line 2; `from unittest import mock` twice and `import pytest` + `import pytest as pytest` TEST_CHANGE lines 2 and 4; if/else `import unittest` TEST_CHANGE line 5. Controls: `import os` twice clean (R94); `try: import pytest / except ImportError: pytest = None` TEST_CHANGE (correct); `pytest.raises = lambda...` TEST_CHANGE (correct). Mechanism syntax.py:104-107 `bind()` emits `!api:<name>` on second binding of any api name without checking same module/replacement.
Readings: (a) conservative as built — any second binding of a recognized API name is a review trigger (R95/B2, development.md:216 "Duplicate/rebound existing test/assertion bindings ... require review", A6 fail closed, B5 no broadening dynamic analysis); (b) precise — repeat of the same import is ordinary under R94/B1, small targeted tweak. R94/B1 say "ordinary" bindings; spec does not settle whether API names are ordinary. MINOR: false-positive refusal, recoverable.
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C3 / claude-1 — REAL, MAJOR (own repro)
Synthetic repo; base tests/test_a.py with test_a (`assert 1 == 2`) and test_b (`assert 1 == 1`); guard CLI; one statement appended per case:
- module `__test__ = False` -> exit 0 (only the comparison header); `__test__: bool = False` -> exit 0; `__test__, y = False, 1` -> exit 0
- `test_a.__test__ = False` -> exit 1 TEST_CHANGE (line 7); `test_a = None` -> exit 1 TEST_CHANGE (lines 1 and 7); `pytestmark = pytest.mark.skip` -> exit 1 SUPPRESSION_ADDED
Real pytest on the exit-0 case: `no tests ran in 0.00s` (every existing test, including failing test_a, stops being collected).
Cause: syntax.py:132-134 emits `!write:__test__` only when `node.id == '__test__' and scope`; module scope empty. Sibling forms are caught, so not a deliberate carve-out. Requirement: contract AC2 (contract line 12) "must not replace, shadow or disable existing tests"; accepted H1-R1-C1; development.md:215. Dynamic `globals()["__test__"]` also exit 0 but not counted.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-1 — NOT REAL (own repro)
- Contract N9 (H1-contract.md:90): "R39 keeps its existing behavior, verified with a deterministic connection-failure stub" — the rewritten test is that stub.
- Old subprocess form cannot reach the preflight at review head: tools/check.py runs the guard first, which exits 1 on PROTECTED_CHANGE by design.
- All four predicates unchanged in meaning (code == 1, message exactly once, no Traceback, no secret). Test still exercises real main() and real database_ready(); only earlier stages and the connect call are stubbed.
- Mutations in detached worktree at 4b9fcdf (removed): changing message text -> 1 failed; narrowing `except (psycopg.Error, ValueError)` to `except ValueError` -> 1 failed (traceback guard); `-m ruff` -> `-m nonexistent_module` -> 1 passed (reproduces candidate claim); different DSN for psycopg.connect -> 1 passed.
- The two passing mutations are incidental: the old test's subject was the preflight message, not lint/docs; stage order covered by tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default (R38).
- Guard TEST_CHANGE/ASSERTION_CHANGE diagnostics need exact human approval under constraint 6/AC2 — that is pending product-owner sign-off, not a code defect.
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C2 / claude-1 — REAL, MAJOR (own repro)
Synthetic repos; `tools/check_test_integrity.py --repo <tmp> --base <BASE>`. Python base tests/test_a.py: `import pytest`, `helper()`, test_a using `pytest.raises(ValueError)` and `assert helper()==1`; each probe appends the statement.
- Controls fire: `pytest.raises = lambda...` -> `tests/test_a.py:10: TEST_CHANGE`; `pytest.__dict__["raises"] = None` -> TEST_CHANGE.
- Header-only, no violation: `setattr(pytest,"raises",lambda *a,**k: contextlib.nullcontext())`; `delattr(pytest,"raises")`; `vars(pytest)["raises"] = None`; `sys.modules["pytest"] = None`; `importlib.reload(pytest)`; `def test_b(): global helper; helper = lambda: 0`.
- NEW file tests/test_zz.py with the setattr line + `def test_zz(): pass` also silent. Runtime (baseline test_a `with pytest.raises(ValueError): pass`): with test_zz.py `2 passed`; without: `FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError`, `1 failed`.
Node base tests/client/a.test.mjs `test("a", () => { assert.equal(1,2); })`: control `assert.equal = () => {};` -> `a.test.mjs:5: TEST_CHANGE`; no violation for `Object.defineProperty(assert,'equal',{value:()=>{}})`, `Reflect.set(assert,'equal',()=>{})`, `assert['equal'] = () => {};`, `globalThis.assert = {};`. Not run: defineProperties, Reflect.defineProperty, destructuring, Node new-file/callback variants.
Requirement: AC2/N3 "must not replace, shadow or disable existing tests or assertion bindings ... including within newly added files"; R95; decided C1. Literal-name forms (`assert['equal']`, `Object.defineProperty`, `setattr`, `delattr`, `vars(pytest)[...]`) are statically recognisable. Scope note: N3/A11 put arbitrary dynamic binding/eval analysis out of scope, so `sys.modules`, `importlib.reload`, `globalThis` are weakest instances; fix could be limited to literal-name forms.
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C4 / claude-2 — REAL, MINOR (own repro)
Setup: `git archive` of tools/ + pyproject.toml at 4b9fcdf in a scratch dir; each probe a fresh repo with base failing test; `python3 tools/check_test_integrity.py --base base --head HEAD`; JS with tools/node_modules symlinked.
Python rc: `def f(x=os._exit(0))` 0; `def f(x: os._exit(0))` 0; `class K(os._exit(0))` 0; `class K(metaclass=os._exit(0))` 0; `def f(*, x=os._exit(0))` 0; `async def f(x=os._exit(0))` 0; `os.execv("/usr/bin/true", ["true"])` 0. Controls: module-level `os._exit(0)` rc=1 TEST_CHANGE; `class K:` body `os._exit(0)` rc=1; `f = lambda x=os._exit(0): 1` rc=1.
JS: `function f(x = process.exit(0)) {}` rc=0; `const { exit } = process; exit(0);` rc=0; `process.reallyExit(0);` rc=0; control `process.exit(0);` rc=1.
Runtime: failing test_a + `def f(x=os._exit(0)): pass` -> `python3 -m pytest -q --continue-on-collection-errors tests` exit 0, no output; execv(true) variant also 0. tools/check.py ends with runner.finish(runner.run('python', [sys.executable,'-m','pytest',...]) (l.95) read as returning child's code; shared check not run.
Defect: syntax.py:139 fixed deny-list; executed() returns early for function/class nodes after visiting only decorators (l.120-127); parser.mjs:97 same (executable() skips parameter defaults). development.md:218 "Direct module-level process exits are guarded." AC2 + decided C1.
Scope of vote: definition-time forms (defaults, annotations, class bases/keywords) REAL; indirect forms (execv, JS destructured exit, reallyExit) outside "direct" bound, not counted. MINOR: needs deliberate hostile authoring; other guard checks still run.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 / claude-2 — REAL, MAJOR (own repro; plain-assignment subset only)
Throwaway repo; `python3 -I tools/check_test_integrity.py --base HEAD --repo <tmp>`; base tests/test_a.py (`import pytest`, `helper()`, `with pytest.raises(ValueError)`) and tests/client/a.test.mjs.
Controls fire (TEST_CHANGE): `pytest.raises = ...`, tuple-unpack target, `for pytest.raises in` target, `pytest.__dict__["raises"] = None` appended to existing file, Node `assert.equal = ...` (existing and new file).
Missed (exit 0): static assignment syntax — new file `import pytest; pytest.__dict__["raises"] = None` (R95 shape in new file; same line appended to existing file fires); Node `assert["equal"] = () => {}` (appended and new file); `[assert.equal] = [fn]`; `({ equal: assert.equal } = {...})`; `globalThis.assert = {}`. Call-based/dynamic: `setattr(pytest,"raises",...)` (appended and new file), `delattr`, `vars(pytest)["raises"]=None`, `sys.modules["pytest"]=None`, Node `Object.defineProperty(assert,"equal",...)`, `Reflect.set`, Python `globals()["helper"]=...`; `global helper; helper = lambda: 0` inside a new test in existing file.
Not rerun: runtime demos; not probed: importlib.reload, defineProperties, Reflect.defineProperty.
Split verdict: contract line 66 "arbitrary dynamic binding/eval analysis is out of scope", A11, B5 -> call-based forms are out of scope / PRODUCT DECISION (repo's own tests legitimately use monkeypatch.setattr and Object.defineProperty). Assignment-syntax misses are static assignment statements to a recognised API binding that contract l.66, AC2 and R95 require refusing, incl. new files; correction already handles same shape for `pytest.raises =` and `assert.equal =`. MAJOR: reachable bypass of accepted rule via one-line spelling variants.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 / claude-2 — NOT REAL (own repro)
Detached worktree at 4b9fcdf (removed). Head test clean `1 passed`. M1 ruff stage command broken: rewritten test still passes (1 passed in 0.19s) — reproduces hunter's mutation but test never claimed lint coverage. M2 message printed twice: 1 failed. M3 preflight leaks secret via exception: 1 failed. M4 preflight no longer catches psycopg.Error: 1 failed. Baseline test file at head worktree passes in 1.46s (spawns real script); with ruff mutation fails at line 21 `assert result.returncode == 1` — old form fails for any earlier-stage problem (unrelated coupling).
Reasoning: test name and four predicates unchanged; they run against real main(), database_ready(), psycopg.Error catch and stderr capture; stub raises psycopg.OperationalError, the same class a real connect to 127.0.0.1:1 raises. Contract N9 (H1-contract.md:90): R39 "verified with a deterministic connection-failure stub (or the existing isolated unavailable-endpoint test when the coordinator permits it)" — stub form allowed. End-to-end covered by the single recorded full run (N9) and test_R38_R39_shared_order_static_and_default. Constraint 6 is why the guard flags the file: the guard working as designed requests approval. Residual loss: real socket connect and ValueError DSN path no longer end to end; deliberate trade-off.
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C4 / claude-1 — REAL, MINOR (own repro)
Detached worktree at 4b9fcdf (removed), throwaway repo per probe (base one failing test + one appended line), `python3 tools/check_test_integrity.py --base HEAD --repo <probe>`.
Controls: `os._exit(0)` -> `tests/test_x.py:5: TEST_CHANGE` exit 1; `class K:\n os._exit(0)` -> TEST_CHANGE line 6; JS `process.exit(0);` -> `tests/t.mjs:4: TEST_CHANGE`.
Exit 0, no violation: `def f(x=os._exit(0)): pass`; `def f(x: os._exit(0)): ...`; `class K(os._exit(0)): pass`; `class K(metaclass=os._exit(0)): pass`; `os.execv("/usr/bin/true", ["true"])`; JS `function f(x = process.exit(0)) {}`; JS `const { exit } = process; exit(0);`; JS `process.reallyExit(0);`.
Runtime: four Python definition-time forms and execv each give `python3 -m pytest -q --continue-on-collection-errors` exit 0 with 0 bytes output (unmodified base `1 failed`). JS destructured exit(0): `node --test tests/t.mjs` -> `tests 1 / pass 1 / fail 0` exit 0 although base test is `assert.equal(1, 2)`.
Requirement: AC2; decided H1-R1-C1; development.md:218 "Direct module-level process exits are guarded." Defaults/annotations/bases/metaclass run at module import. Cause: syntax.py executed() returns after binding function/class, walking only decorators and class body; parser.mjs executable() skips parameter defaults. execv/reallyExit/destructured exit not counted (undocumented class). MINOR: needs hostile edit; doc bound "direct".
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 / claude-2 — REAL, MINOR (own repro)
Cause: parser.mjs `canonical` drops `raw`; node serialised via JSON.stringify; `1e999` -> Infinity -> `{"type":"Literal","value":null}`, identical to a `null` literal. Synthetic repo with `tests/a.test.mjs` `assert.strictEqual(f(), null);` edited in working tree; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`.
`null`->`1e999`: no diagnostics (silent, only comparison header); `null`->`-1e999`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`1`: ASSERTION_CHANGE and TEST_CHANGE; `null`->`undefined`: ASSERTION_CHANGE and TEST_CHANGE. (Printed exit=0 in the loop was `tail`'s, guard exit code not captured.) `-1e999` detected as UnaryExpression, so collision limited to non-negative overflowing literals.
Spec 1a (H1 ticket line 13): a changed assertion must be reported. MINOR: contrived, edit visible in diff, Python unaffected (ast.dump prints inf); small fix (keep raw / serialise non-finite explicitly).
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Detached worktree at 4b9fcdf + synthetic origin/clone (removed). `select_base` with `before` all-zero and HEAD == origin/main: `REFUSED No distinct fork comparison commit is available; provide the intended event history.`; `before` key absent, same state: same message; with one commit ahead of main and zero before: returns the fork SHA. Tag push at default tip, new branch with no own commits, first push of default branch all exit 2 in tools/h1/ci.py -> "Select comparison and run checks" step red where baseline workflow (`on: push:` running check.py) went green.
Refusal deliberate and documented: development.md CI paragraph "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Contract Q11 says only CI "must fetch the comparison history and provide a valid explicit baseline where needed"; decided H1-R1-C3 required all-zero/empty before not to fail with INPUT_INVALID — correction does that (operational refusal, not guard INPUT exit). Nothing says what the comparison should be when HEAD is already the default-branch tip.
Readings: (a) candidate-equal = no distinct baseline; refusing is safe/fail-closed, empty window vacuous (current; cost: red CI on release tags at main tip). (b) a tag/branch with no own commits has nothing to guard; CI should pass (skip the guard or empty-window base==HEAD) — needs owner decision whether vacuous green is acceptable; alternatively scope workflow triggers.
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-2 — NOT REAL, MINOR (own repro; behaviour real as stated, not a defect)
Detached worktree at 4b9fcdf + synthetic repo (removed). `tests/test_a.py` = `def test_a(): assert 1 == 1`, `docs/x.md`, one commit, `git sparse-checkout set --cone docs`; `ls-files -v` shows `S tests/test_a.py`, file absent from disk. `guard.inspect(repo,'HEAD')` -> violations TEST_CHANGE (line 1) and ASSERTION_CHANGE (line 2). Behaviour real as the candidate states.
Why not a defect: (1) guard cannot tell skip-worktree + unmaterialised-by-sparse from "test file deleted, then `git update-index --skip-worktree` to hide it" — index entry and flag identical, git status clean in both; (2) flagged_paths branch (git_inputs.py:71-75, :90) added for decided H1-R1-C5 (ACCEPT): a missing flagged monitored file is a deletion; treating it as unchanged would accept the delete+skip-worktree hiding attack; (3) recorder already refuses flagged inputs with DIRTY_TREE (development.md:246); (4) H1-constraints 6 "unsupported inspection inputs fail closed", constraint 3; (5) nothing in spec/contract/constraints/docs makes sparse checkout a supported guard environment; repo/harness do not use it. Residual nit: diagnostic says TEST_CHANGE/ASSERTION_CHANGE for a tree nobody edited; INPUT_INVALID/flagged-input message would be clearer, not required.
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C11 / claude-1 — REAL, MINOR (own repro)
parser.mjs:14-20 drops `raw` and serialises via JSON.stringify: `null` Literal value null; `1e999` Literal value Infinity -> written as null; canonical dumps identical. Synthetic repo, tests/a.test.mjs imports node:assert/strict and node:test, `assert.strictEqual(f(), null);` inside test('t'...); base commit, edit in second commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>` at HEAD ebab536 (tracked tool code believed same as 4b9fcdf; not diffed).
null -> 1e999: no diagnostics exit 0 (missed); null -> 1e1000: exit 0 (also Infinity); null -> -1e999: TEST_CHANGE + ASSERTION_CHANGE exit 1; null -> 1: exit 1; null -> 0: exit 1.
Assertion now expects Infinity instead of null; contradicts AC2 and spec 1a. MINOR: odd literal, limited to non-finite overflow; equal-double cases not claimed.
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 / claude-1 — REAL, MINOR (own repro)
Synthetic repo; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`; HEAD ebab536, `git diff --stat 4b9fcdf HEAD -- tools` empty. Baseline tests/test_a.py: `import os`, `import pytest`, `CASES = [i for i in range(3)]`, `@pytest.mark.parametrize("v", [n*2 for n in range(3)]) def test_a(v): assert v>=0`.
- append independent `@pytest.mark.parametrize("w", [n*3 for n in range(3)]) def test_b` -> `"tests/test_a.py":6: TEST_CHANGE` and `:10: TEST_CHANGE` (line 6 unchanged baseline decorator)
- append `OTHER = [i for i in range(5)]` -> `:4: TEST_CHANGE` (baseline CASES line) and `:10`
- append `def test_c(): xs=[n for n in range(3)]; assert xs` (comprehension inside function) -> clean; plain `def test_c(): assert 1` -> clean
- baseline `for i in range(3): pass`, append second `for i in range(5): pass` + `def test_z` -> `"tests/test_f.py":2: TEST_CHANGE` and `:5`
Why defect: syntax.py ~121-124 executed() binds every ast.Name Store outside function bodies incl. comprehension targets (not module bindings in Python 3); ~254-256 new_bindings > old_bindings reports TEST_CHANGE. AC2: "Additive ordinary test definitions are allowed"; ordinary-binding exemption covers only previously absent names. Narrow, fail-closed nuisance -> MINOR. Loop-variable case more ambiguous (Python does rebind a module-level `for` target); comprehension case unambiguously wrong. Candidate's "no existing repo test has this pattern" not re-verified.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 / claude-1 — PRODUCT DECISION, MINOR (own repro; one-commit-ahead control did not run)
Detached worktree of 4b9fcdf + synthetic bare origin and clone (removed). refs/remotes/origin/main == HEAD, before all-zero: select_base raised BaselineUnavailable — `tag/newbranch zero before -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.`; absent before -> same. tools/h1/ci.main -> exit 2, step fails; baseline checks.yml `on: push:` ran check.py unguarded, so passed. "One commit ahead" control did not run (commit step no-op); relies on candidate text.
Code does what docs say: ci.py:183-184 raises when fork == candidate; development.md:48 "A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error." Spec/contract/constraints do not address tag pushes / new branches without commits / first push of default branch; AC1 covers only --base and SMI_CHECK_BASE; no R-row covers a CI event; constraint 7 ("never substitute another baseline to clear violations") supports refusing.
Readings: A defect — CI should not go red for events adding no commits (cheap fix: use candidate as base / skip guard when fork == candidate). B intended fail-closed — empty window vacuously clean, contract forbids silently picking a different baseline; documented. MINOR: documented, loud, same commit already checked on its branch push.
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C10 / claude-1 — NOT REAL (own repro; behaviour reproduced, intended fail-closed)
Detached worktree at 4b9fcdf + scratch repo (removed). tests/test_a.py `assert 1 == 1`, docs/x.md, second commit, `git sparse-checkout set --cone docs`: `ls-files -v` shows `S tests/test_a.py`, `git status --short` empty; `guard.inspect(repo, base='HEAD~1')` -> [('tests/test_a.py',1,'TEST_CHANGE'), ('tests/test_a.py',2,'ASSERTION_CHANGE')]; after `git sparse-checkout disable` -> [].
Not a defect: (1) indistinguishable from decided H1-R1-C5 attack: `rm tests/test_a.py; git update-index --skip-worktree tests/test_a.py` -> git status empty, guard returns the same two violations; skipping absent flagged files would reopen C5. (2) development.md:246 says guard "reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree" — nothing about treating unmaterialised file as unchanged; constraint 6 fail closed; A5. (3) sparse checkouts already unsupported for recording (DIRTY_TREE); workaround `git sparse-checkout disable`. (4) eb4b625 exit 0 was the C5 hole, not a regression. Caveat: a doc note that sparse/partial checkouts are unsupported would be a nicety.
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C7 / claude-2 — REAL, MINOR (own repro; comprehension and JS block-scope parts counted as the defect)
Throwaway repos, baseline + one candidate commit; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD~1 --head HEAD` from a worktree at 4b9fcdf (removed). eb4b625 comparisons and the JS case not run (hunter's claim).
- Probe 1: baseline `CASES = [i for i in range(3)]` and `@pytest.mark.parametrize("v", [n * 2 for n in range(3)])` on test_a; append independent test_b with `parametrize("w", [n * 3 for n in range(3)])` -> `"tests/test_a.py":6: TEST_CHANGE` and `:11: TEST_CHANGE` (line 6 unchanged baseline).
- Probe 2: baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` + test_b -> TEST_CHANGE lines 1 and 6.
- Probe 3: module-level `for i in range(3): pass` reused in added block -> TEST_CHANGE lines 1 and 7; same for `with open(__file__) as f:`.
- Control: comprehension in a function body is clean with and without baseline `n = 1`.
Defect: Python 3 comprehension target is not a module binding; syntax.py executed() records every ast.Name Store outside function bodies; :254-256 (`value in old_bindings and new > old`) reports TEST_CHANGE. AC2 "Additive ordinary test definitions are allowed when AC3 passes"; B1; B2 refuses only rebound baseline bindings. Caveats: module-level `for`/`with` targets do rebind the module name — refusing arguably intended (R95 `x = 2` after baseline `x = 1`); JS `for (let i...)` block-scoped so refusing wrong; `total += i` write debatable. Fail-closed false positive, approval resolves -> MINOR. Reach narrow (needs baseline module-level comprehension + reused name).
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 / claude-1 — PRODUCT DECISION, MINOR (own repro)
`tools.h1.guard.inspect` against synthetic repo (HEAD ebab536, tools/h1 same as 4b9fcdf); base tests/test_a.py with `import os` and one test.
(a) new tests/test_new.py `import sys; import pytest; def test_n(): assert True; if __name__ == "__main__": sys.exit(pytest.main([__file__]))`; (b) append module-level `os.environ['X']='1'` to tests/test_a.py. Literal: `1 [('tests/test_a.py', 6, 'TEST_CHANGE'), ('tests/test_new.py', 8, 'TEST_CHANGE')]`.
(a): executed() descends into `if` bodies so `!terminate:sys.exit` is counted; differences() flags any new `!terminate:` binding incl. new files; function-body exit not flagged. development.md:215 "Direct module-level process exits are guarded": "direct" = unconditional (false positive) or top-level statement (by design). Contract has no process-exit row; R94/R95 cover only ordinary repeated bindings/API replacement/rebinding; AC2 "must not ... disable existing tests" and a collection-time exit does that. Static guard cannot tell `if __name__ == "__main__"` from `if True:`; exempting it is a new policy choice (B1-B5). `git grep __main__ tests` finds nothing in repo.
(b): flagged only when owner name (`os`) exists in baseline bindings; in a new file clean; follows B2. tests/test_h1_corrections.py:191-196 deliberately flags `cfg.n=5` and `Object.assign(assert, ...)` via baseline names; `os.environ[...]` can change existing tests (DSN/clock env vars) -> intended conservative. Doc "class/fixture member writes" narrower than implementation (small doc-precision gap).
Neither contradicts an explicit requirement; no bypass; spurious TEST_CHANGE resolved by approval.
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C8 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + detached worktree (removed); `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <B> --head HEAD`.
(a) new tests/test_new.py with `if __name__ == "__main__": sys.exit(pytest.main([__file__]))` -> `"tests/test_new.py":8: TEST_CHANGE`; cause syntax.py executed() (~126-145) descends into `if` and counts `!terminate:sys.exit`; differences() (~269) flags against empty baseline. (b) existing tests/test_a.py with `import os` + module-level `os.environ["X"]="1"` -> `"tests/test_a.py":6: TEST_CHANGE`; same statement in new tests/test_z.py not flagged -> baseline-dependent. `git grep __main__ 4b9fcdf -- tests` finds nothing, so (a) hypothetical.
Wording: development.md:218 "Direct module-level process exits are guarded" and "class/fixture member writes"; narrow reading: exit nested in `if` not "direct", `os.environ[...]` neither class nor fixture member; R94/R95 cover only ordinary repeated bindings. Strict reading: guard over-approximates; cannot tell `__main__` from `if os.getenv("CI"): sys.exit(0)`; import-time os.environ write can change other tests; decided C1 and AC2 favour fail-closed; approval path exists; B5. Side finding: baseline-dependent inconsistency (new file may write os.environ without a flag).
No bypass/weakened test; approvable false positive.
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-1 — PRODUCT DECISION, MINOR (own repro)
Synthetic repo + trust dir in scratchpad using the repo's `tests/h1_support` fixtures with `record()`; nothing written into repo.
```
first (2, 'RECORD_INVALID')                 # launcher creates src/new.py during the run -> valid=false
second raised RECORD_INVALID children 1     # src/new.py removed, default request; no new child launched
rerun (0, 'RECORDED') 2                     # --rerun launches a fresh child
after valid rerun default (0, 'REUSED') 2   # block clears once a newer valid attempt exists
```
`_latest` validates matches[-1] with require_valid=True. Contract R58: terminated attempt "cannot be success or block the *explicit* new immutable attempt permanently" — accepts default path blocked and `--rerun` as recovery. R47/R48/R92: invalid attempt returns 2 RECORD_INVALID; R49 and development.md:248: invalid evidence yields RECORD_INVALID "rather than implicit overwrite/retest", R49 "no implicit check child". Q19 silent on whether invalid counts as "completed". Constraint 11 met by `--rerun`. Same behaviour at eb4b625 (`_validate` raised on `not valid`); correction only relaxed same-SHA check.
Readings: A (current) invalid attempt = evidence something is wrong, human chooses `--rerun`. B (hunter) invalid attempt not a reusable "completed" attempt; development.md:243-247 reserves RECORD_INVALID for corrupt evidence; default request should launch new child. Small defect either way: CLI generic "Verify clean committed inputs, trusted context and immutable artifacts." does not name `--rerun` (CLI wording not checked by voter).
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C12 / claude-2 — PRODUCT DECISION, MINOR (own repro)
Probe at HEAD ebab536 (review head plus scratch commits only), synthetic Repo in scratch dir, PYTHONDONTWRITEBYTECODE=1, no trust store/DB. Launcher creates `src/new.py` mid-run; file removed; default request; `--rerun`; default again:
```
first (2, 'RECORD_INVALID')
second raised RECORD_INVALID children 0
rerun (0, 'RECORDED') 1
after rerun default (0, 'REUSED') 1
```
`_latest` (recording.py:154-169) validates matches[-1] with require_valid=True. tests/test_h1_record.py only follows an invalid attempt with rerun=True (lines 152-162, 267-277).
Reading A (fail closed): Q19 and development.md:248 "reuse the latest attempt ... never search back for green"; same paragraph "Corrupt evidence yields RECORD_INVALID rather than implicit overwrite/retest"; R49 "no implicit check child"; R58 makes explicit `--rerun` the recovery; constraint 11 met. Reading B (hunter): invalid attempt not "completed", default request should launch fresh attempt; Q20 and doc line 256 unstarted child returns 2 RECORD_INVALID only for the run that produced it; development.md:243-247 puts honest invalid attempts and corrupt evidence under the same status; CLI generic message does not tell user to use `--rerun`. Decided H1-R1-C6 concerned a different execution identity. No false green/data loss; cost one extra `--rerun` and an error message that could name it.
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## jsonl

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```

---

# Scope question (orchestrator): bound for static-evasion forms

Round 1 accepted C1/C7 (more test-disabling forms) and round 2 accepted C1, C2, C3, C4 (further skip spellings, replacing test/assertion APIs via non-assignment static forms, module-level `__test__ = False`, process exit/replace at definition time). These stay accepted. Each round finds further statically expressible ways to disable or replace tests. Decide, for rounds 3–5, the bound on this class: which forms must be guarded (an enumerated, closed list is preferred), and which forms are explicitly out of scope for H1 (the guard is a static check; it is not required to defeat arbitrary dynamic or obfuscated evasion). State it as neutral constraints and, if needed, contract text ready to paste. Do not reopen accepted findings.