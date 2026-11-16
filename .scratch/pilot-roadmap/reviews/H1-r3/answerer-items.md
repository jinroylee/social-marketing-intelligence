# H1 round 3 — items for the Answerer

Two items need intent (vote rule: any PRODUCT DECISION vote → Answerer): C7, C12. For each: candidate, Validator vote, Claude votes. Decide intent; correctness votes are applied after.

---

# C7

## Candidate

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

## Validator vote

## C7 — PRODUCT DECISION, potential MINOR

**Evidence (own_repro=true).** `tools/h1/syntax.py:123–132,205–212` and `tools/h1/parser.mjs:87–100` refuse the reported writes in added bodies. With PY_BASE, appending `def test_b():\n    os.environ["A"]="1"\n    assert True\n` returned exit 1, TEST_CHANGE at line 8. `CONFIG["b"]=2`, `del CONFIG["a"]`, `setattr(helper,"x",1)` and `helper.calls=1` gave the same result. Controls `CONFIG.update(b=1)` and a function-local new dictionary write returned exit 0. A new Node test writing a baseline `cfg.a` returned TEST_CHANGE too.

Two readings remain:

- Broad: clause 4's first sentence covers baseline owners as well as recognized APIs, without restricting body sites; conservative review may require approval for these writes. The new Node documentation explicitly includes baseline owners in new function bodies. Under this reading the code is correct, and Python documentation can make the same policy explicit.
- Narrow: the closing phrase expressly extends *recognized API* mutation into added bodies, while D2/R98 and the prior decided reproduction establish ordinary baseline-owner refusals at module/class sites. Ordinary independent test bodies remain additive unless mutating a recognized API or otherwise listed disabling operation. Under this reading the new refusal is overreach.

Clause 5's exclusion is specifically **termination**, so it does not itself establish an exemption for all ordinary body behavior. Conversely, the implementation's new documentation cannot alone resolve the product intent of clause 4. I leave that boundary to the product owner rather than treating either interpretation as an established bug or silently narrowing a prior decision.

**CORRECTION INSTRUCTION (conditional).** Obtain the scope decision before changing runtime behavior. **Commit first after that decision:** `test_new_test_body_baseline_owner_policy`, parameterized Python baseline module import/dictionary/helper and Node baseline object writes, with independent local/new-owner and recognized-API controls. For the broad policy expect TEST_CHANGE for baseline owners; for the narrow policy expect clean ordinary body writes while module/class and recognized-API mutation remain refused. Align both language documentation and the approved boundary with that chosen expectation. Do not reconsider the decided module/class policy or broaden dynamic analysis.

## Claude votes

## C7 claude-1: NOT REAL MINOR own_repro=true. Evidence: 4b9fcdf exit=0 vs bfa2fa8 exit=1 TEST_CHANGE for os.environ["A"]="1", CONFIG["b"]=2 in new function bodies; local dict write and CONFIG.update(b=1) exit 0 both. Behaviour change is real but intended: clause 4 not excluding function bodies for baseline owners, clause 5 limits only termination, docs :238 Node row says 'including in new function bodies', D2 + decided H1-R2-C8; Python docs row is a wording gap only.
## C7 claude-2: NOT REAL MINOR own_repro=true (Python half; 4b9fcdf compare and Node half not run). Evidence: py in new function bodies os.environ["A"]="1", CONFIG["b"]=2, sys.modules["fake"]=..., del CONFIG["a"], setattr(helper,..), helper.calls=1 -> TEST_CHANGE; controls local writes / CONFIG.update(b=1) / NEW["x"]=1 no violation; module-level os.environ write (R98) TEST_CHANGE. Clause 4 'for known assertion/test objects or baseline owners... inspect recognized API mutation also in added function bodies'; clause 5 contrasts termination; D2 retains baseline imported-owner mutation refusals; docs/development.md:238 Node row states function bodies; Python row (:237) silent = doc polish only.

---

# C12

## Candidate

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

## Validator vote

## C12 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/syntax.py:47` omits the canonical async-case base, and `tools/h1/python_names.py:7–8,171–173` limits known star exports to two root modules. Closed scope clauses 1/2 include direct imports, known pytest/unittest star imports and these recognized APIs; covering canonical spellings of the listed objects introduces no new reflection or inference mechanism.

```text
C12 from unittest.async_case import IsolatedAsyncioTestCase 0 []
C12 import unittest.async_case as a 0 []
C12 from unittest import IsolatedAsyncioTestCase 1 [('tests/a.py', 4, 'SUPPRESSION_ADDED')]
C12 from _pytest.outcomes import * skip("x") 0 []
C12 from _pytest.outcomes import * raise Skipped("x") 0 []
C12 from _pytest.outcomes import skip skip("x") 1 [('tests/a.py', 2, 'SUPPRESSION_ADDED')]
C12 from unittest.case import * @skip("x") 0 []
C12 from pytest import * skip("x") 1 [('tests/a.py', 2, 'SUPPRESSION_ADDED')]
```

The first three inputs were classes inheriting the imported base, with `async def test_a(self): self.skipTest("x")`. Running the canonical async_case variant in isolated pytest returned exit 0, `1 skipped in 0.01s`. The star-import probes used exactly the shown import and call/raise/decorator. The async base alone establishes a REAL candidate; the star-table omissions are the same bounded canonical-module coverage problem. I do not interpret “known” as arbitrary third-party export discovery.

**CORRECTION INSTRUCTION.** Add the canonical unittest.async_case base to the same-file inheritance resolution and statically enumerate only recognized exports from the already-known `_pytest.outcomes`/`unittest.case` modules. **Commit first:** `test_known_python_api_canonical_modules_require_approval`, parameterized direct/aliased async_case bases and the star forms above (including xfail); expect exit 1/SUPPRESSION_ADDED. Keep quoted strings, unrelated local names and unknown external-module exports clean unless another existing rule applies. Reuse the same bounded API registry for direct and star resolution where practical; do not import inspected modules or introduce generalized export/inheritance analysis.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```

## Claude votes

## C12 claude-1: REAL MINOR own_repro=true (borderline on star-import half). Evidence: `from unittest.async_case import IsolatedAsyncioTestCase; class T(...); self.skipTest("x")` -> no violation (control `from unittest import IsolatedAsyncioTestCase` -> SUPPRESSION_ADDED :4); `import unittest.async_case as a` same miss; `from _pytest.outcomes import *`+skip("x") no violation (control named import SUPPRESSION_ADDED :5); `from unittest.case import *`+@skip no violation. syntax.py:47 known_cases lacks unittest.async_case.IsolatedAsyncioTestCase; python_names.py:7-9 STARS only pytest/unittest. Clause 2 lists IsolatedAsyncioTestCase and _pytest.outcomes; async_case half clearly real; star-import half weaker (clause 1 'known pytest/unittest star imports' may mean exactly those modules). Voter did not capture exit codes.
## C12 claude-2: PRODUCT DECISION MINOR own_repro=true. Evidence: rc=0 no violation for `from unittest.async_case import IsolatedAsyncioTestCase` + skipTest, `import unittest.async_case as a`, `from _pytest.outcomes import *` + skip / raise Skipped, `from unittest.case import *` + @skip; controls rc=1 SUPPRESSION_ADDED for `from unittest import IsolatedAsyncioTestCase`, `import unittest.case; unittest.case.TestCase`, `from _pytest.outcomes import skip`, `from unittest.case import skip`. Cause: STARS only pytest/unittest keys (python_names.py), known_cases syntax.py:47. Two readings: (1) closed list is spelling-exact (clause 1 'known pytest/unittest star imports', clause 2 names only unittest.case.TestCase module variant; D6/clause 6 'document the limitation'); out-of-scope, at most a doc note; (2) IsolatedAsyncioTestCase and the _pytest.outcomes names are semantic targets, so canonical module paths and star imports should resolve (registries disagree: named import detected, star not). async_case half stronger; star-import half weaker.

