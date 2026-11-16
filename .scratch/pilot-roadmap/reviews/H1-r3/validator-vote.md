# H1 round 3 — independent validator vote

Reviewed `bfa2fa8`, correction range `4b9fcdf..bfa2fa8`, and retained accepted classes across `4403f6c..bfa2fa8`. The checkout HEAD was `662b6841255011931dd997f687d1cd44086a7606`; `git diff bfa2fa8..HEAD --stat -- . ':!.scratch'` was empty, so the exercised product code is the review-head code.

Votes: **11 REAL, 0 NOT REAL, 1 PRODUCT DECISION**. REAL severity: five MAJOR (C1–C4, C10), six MINOR (C5, C6, C8, C9, C11, C12). C7 has potential MINOR severity pending the product decision. Every candidate was reproduced independently; no other votes or hunt files were opened. No product source, tests, approval context, or check-result artifacts in the repository were changed.

The handoff's script-written check record exists at `.scratch/pilot-roadmap/harness/check-records/9fe171958d12.json`. I independently verified its referenced log's SHA-256 and its expected exit 1 at the pending protected-change gate. It supplies no green full-suite result. Nothing in the focused reproductions contradicts that record; I did not rerun the full suite or shared guarded check. Existing focused controls passed: **18 passed in 4.34s**. No database tests or provider calls were used.

## Reproduction convention

The guard probes ran from the repository root with `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -`. Each comparison used a new temporary Git repository, its explicitly committed direct base, and the real review-head `inspect`. The shared preamble below reconstructs the probes without changing repository files:

```python
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path('tests').resolve()))
from h1_support import Repo, child_script, launched
from tools.h1.guard import inspect
from tools.h1.recording import record

def probe(path, old, new):
    with tempfile.TemporaryDirectory(prefix='h1-validator-') as tmp:
        repo = Repo(Path(tmp) / 'repo',
                    {path: old} if old is not None else {'README.md': 'base\n'})
        repo.write(path, new)
        result = inspect(repo.path, repo.base)
        return result.exit_code, [(v.path, v.line, v.rule) for v in result.violations]

JS_BASE = ("import test from 'node:test';\n"
           "import assert from 'node:assert/strict';\n"
           "test('base',()=>{assert.equal(1,1)});\n")
PY_BASE = ('import os\nCONFIG={"a":1}\ndef helper():\n'
           '    pass\ndef test_a():\n    assert True\n')
```

The focused existing-test command was:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_h1_round2.py::test_independent_comprehension_and_lexical_loop_bindings_are_clean \
  tests/test_h1_round2.py::test_C7_independent_node_block_locals_are_clean \
  tests/test_h1_round2.py::test_C7_actual_outer_writes_and_parameter_changes_stay_guarded \
  tests/test_h1_round2.py::test_C1_static_skip_controls_remain_clean \
  tests/test_h1_round2.py::test_R98_baseline_imported_owner_mutation_policy \
  tests/test_h1_round2.py::test_C7_local_namespace_paths_are_not_framework_objects
```

## C1 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/js_names.mjs:43–45` evaluates the same `name(n.object)` twice per member level. `tools/h1/syntax.py:266` launches the parser without a timeout. This is a new resource regression on tiny supported input, rather than the previously rejected near-limit quadratic claim. AC6/Q10/N3 and the documented resource-failure behavior require a result or controlled invalid-input refusal.

I instrumented only an in-memory copy of the exact resolver source to increment a counter at `name` entry, imported that copy through a data URL, parsed with the installed Acorn, and called `resolved.name` on the member expression. Literal output:

```text
C1 instrumented depth=8 name_calls=511 correct_output=true
C1 instrumented depth=12 name_calls=8191 correct_output=true
C1 instrumented depth=16 name_calls=131071 correct_output=true
C1 production depth 5 bytes 20 exit 0 units 1
C1 production depth 30 bytes 70 TIMEOUT after 2 seconds; child killed/reaped
C1 standalone guard TIMEOUT after 2 seconds; process group killed/reaped
```

The production-parser input was `('const x=a' + '.b'*depth + ';').encode()`, passed to `node tools/h1/parser.mjs .mjs`. The end-to-end guard appended that expression to a committed `tests/a.mjs` containing `import test from 'node:test';test('a',()=>{});`. Its subprocess group was explicitly killed/reaped after the bounded probe. The deterministic call count is `2^(depth+1)-1`; it identifies repeated resolver work independently of machine load. These are work-count and bounded-completion observations, not a throughput estimate. The same branch covers literal computed members and callee/member chains; there is one double-recursion site.

**CORRECTION INSTRUCTION.** Reach bounded inspection for supported member chains by resolving each object's name once per level, retaining exact canonical names and existing invalid-input behavior. **Commit first:** `test_node_long_member_chain_inspection_finishes`, an isolated-Git guard CLI regression with a new `tests/chain.mjs` containing a 30-member `a.b...` chain; expect exit 0/no violations within a generous subprocess timeout, and a parser result containing the complete unit. Parameterize direct, literal-computed and call chains. Limit the change to name resolution/resource handling; do not weaken input limits, suppress diagnostics, execute inspected source, or add a general performance framework.

## C2 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/js_names.mjs:46–51` recognizes the spelling `ctx` plus hexadecimal characters as API identity even when no test context created that identity. AC2, R94/R97 and constraints B1/B3 allow ordinary independent additions.

```python
probe('tests/a.mjs', JS_BASE, JS_BASE+'const ctx1={}; ctx1.value=5;\n')
# (1, [('tests/a.mjs', 4, 'TEST_CHANGE')])
probe('tests/a.mjs', JS_BASE, JS_BASE+'const cx={}; cx.value=5;\n')
# (0, [])
probe('tests/new.mjs', None, 'const ctx1={}; let y=ctx1; y=2;\n')
# (1, [('tests/new.mjs', 1, 'TEST_CHANGE')])
```

Independent `ctxface` and `ctxfeed` object-write probes also returned `TEST_CHANGE` at line 4. The affected class is ordinary names and aliases mistaken for the generated context sentinel, including direct/member mutation and replacement. Actual context suppression still needs protection.

**CORRECTION INSTRUCTION.** Classify contexts by identities actually produced by recognized test callbacks, using an internal representation ordinary source names cannot impersonate. **Commit first:** `test_ordinary_ctx_names_are_not_test_contexts`, parameterized `ctx1/ctxface/ctxfeed` in new and existing helper files, direct writes and alias reassignment; expect exit 0/no violations. Add a real imported-node:test callback context mutation/skip control expecting its existing refusal. Restrict changes to context identity/resolution; retain recognized API replacement and baseline-owner protections.

## C3 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/parser.mjs:108–112` only reads argument 1 as options. AC3/N4/R28/R62 and closed scope clause 2 include skip/todo/only options without a named-test restriction.

```python
src="import {test,describe,it} from 'node:test';\n"
probe('tests/a.mjs',None,src+"test({skip:true},()=>{throw Error('boom')});\n")
# (0, [])
probe('tests/a.mjs',None,src+"test('named',{skip:true},()=>{});\n")
# (1, [('tests/a.mjs', 2, 'SUPPRESSION_ADDED')])
```

Unnamed `describe({skip:true},...)`, `it({todo:true},...)`, `it({only:true},...)`, `t.test({skip:true},...)` and `const o={skip:true}; test({...o},...)` all independently returned `(0, [])`. Literal-false unnamed options also returned `(0, [])`, which is the required control. Running the unnamed throwing example through `node --test` returned exit 0 with `ℹ tests 1`, `ℹ pass 0`, `ℹ fail 0`, `ℹ skipped 1`.

**CORRECTION INSTRUCTION.** Inspect the options slot for both supported Node call signatures, including recognized subtests; retain the conservative unknown-options rule. **Commit first:** `test_unnamed_node_test_options_require_approval`, parameterized test/describe/it/subtest plus skip/todo/only and spread/unknown expressions; expect exit 1 with SUPPRESSION_ADDED. Literal-false options and ordinary unnamed callbacks must remain clean. Limit this to existing recognized APIs/signatures; no runtime option evaluation or new evasion mechanisms.

## C4 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/git_inputs.py:143–151` and `docs/development.md:255` omit two configuration files accepted by the locked runner. AC4 protects pytest gate settings; R70 includes alternate gate configuration. The additive-evasion closure does not exempt runner configuration.

```python
probe('pytest.toml',None,'[pytest]\naddopts=["--ignore=tests/test_failing.py"]\n')
# (0, [])
probe('.pytest.toml',None,'[pytest]\naddopts=["--ignore=tests/test_failing.py"]\n')
# (0, [])
probe('pytest.ini',None,'[pytest]\naddopts=["--ignore=tests/test_failing.py"]\n')
# (1, [('pytest.ini', 1, 'PROTECTED_CHANGE')])
```

Runtime proof used a temporary repo with pyproject testpaths `tests`, one passing test and one failing test. For each TOML name separately, the file above caused `.venv/bin/python -m pytest -q -p no:cacheprovider` to return exit 0, `1 passed in 0.00s`, omitting the failing file. No external documentation or version assumption is needed for that observed discovery behavior.

**CORRECTION INSTRUCTION.** Protect both root configuration names under the existing ASCII-case-insensitive policy and document them. **Commit first:** `test_pytest_toml_gate_config_requires_approval`, parameterized `pytest.toml/.pytest.toml`, addition/edit/deletion/rename and case variants; expect PROTECTED_CHANGE without exact approval. Include a controlled runner-discovery regression proving a skip-inducing config cannot pass the guard. Keep unrelated pyproject metadata allowed and preserve exact approval/path matching; do not grant H1 approval or change test selection.

## C5 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/python_names.py:101–107`, `tools/h1/syntax.py:192–195`, `tools/h1/js_names.mjs:43,53–56` and `tools/h1/parser.mjs:103` lose specific existing-test expectation diagnostics. This remains refused as TEST_CHANGE, so the impact is incomplete rule-specific review/approval, not a clean bypass. AC2's existing-test comparison is not bounded by the otherwise-additive evasion exclusions; AC5/Q15 and R26/R27/R37 retain specific expectation rules.

```python
probe('tests/a.py',
 'def test_a(m):\n    m.method().assert_called_once_with(1)\n',
 'def test_a(m):\n    pass\n')
# (1, [('tests/a.py', 1, 'TEST_CHANGE')])
probe('tests/a.cjs',
 "function check(){const assert=require('assert'); assert.equal(f(),1);}\n",
 "function check(){const assert=require('assert'); assert.ok(f());}\n")
# (1, [('tests/a.cjs', 1, 'TEST_CHANGE')])
```

Removing `self.cases()[0].assertEqual(1,1)` similarly emitted only TEST_CHANGE. Removing a `(lambda:pytest)().raises(ValueError)` context emitted only TEST_CHANGE. A function parameter named `assert` also lost the assertion rule. Changing the CommonJS import to `require('node:assert')` restored both ASSERTION_CHANGE and TEST_CHANGE in the control. Inspection still must not execute receivers or runtime imports to classify the existing syntax.

**CORRECTION INSTRUCTION.** Preserve specific structural assertion/exception diagnostics for existing recognized expectation spellings while keeping lexical ownership correct for additive-binding checks. **Commit first:** `test_existing_expectation_rules_survive_nonmodule_receivers`, parameterized changed/removed Python call/subscript receivers and Node function-local `require('assert')` plus throws/rejects; expect ASSERTION_CHANGE or EXCEPTION_GUARD_CHANGE at the base expectation line, alongside TEST_CHANGE where applicable. Preserve clean unchanged structures and local-binding controls. Scope to existing structural comparison/static known APIs; do not expand additive detection into interprocedural or dynamic-import analysis. Parameter-only or other unresolved cases must not be used to infer arbitrary API runtime identity.

## C6 — REAL, MINOR

**Evidence (own_repro=true).** `tools/check_record.py:26–28`, `tools/h1/recording.py:196–214,255–260` and `docs/development.md:267` advertise an ineffective remedy for index corruption. R100/D4 require explicit rerun recovery for matching-invalid attempts; AC11/R89 still require corrupt evidence to fail closed. Neither requires claiming every RECORD_INVALID is recoverable by rerun.

I seeded a temporary clean committed repo with `tools/check.py=child_script()`, recorded via `record(...,launch=launched(calls))`, then removed the final five bytes of its untracked runtime index. I routed the real CLI `main` through that controlled launch seam. Literal results:

```text
C6 seed (0, 'RECORDED')
C6 [] exit 2 children 1 logs 1
C6 ['--rerun'] exit 2 children 2 logs 2
C6 ['--rerun'] exit 2 children 3 logs 3
```

Every refusal printed `check_record: RECORD_INVALID: Verify clean committed inputs, trusted context and immutable artifacts; after restoring inputs, use --rerun to append a new attempt.` Thus each advertised retry launched another complete controlled child, then failed publication against the same torn index. An invalid base independently printed the identical advice. I did not create or alter a trust store to reproduce the separate malformed-trust subclaim; the single catch-all branch handles it too.

**CORRECTION INSTRUCTION.** Distinguish recoverable invalid attempts from invalid inputs/corrupt index infrastructure, and avoid launching an attempt whose publication is already known to be impossible. **Commit first:** `test_rerun_rejects_torn_index_before_launch`, input a valid seeded attempt followed by a five-byte-truncated index, then default and explicit rerun requests; expect RECORD_INVALID, zero additional child launches, retained bytes, and accurate recovery guidance. Retain R100's successful explicit-rerun recovery for intact indexes containing source-change/launch-failure attempts. Update the CLI/docs narrowly; do not silently repair, discard or overwrite corrupt historical evidence or weaken artifact verification.

## C7 — PRODUCT DECISION, potential MINOR

**Evidence (own_repro=true).** `tools/h1/syntax.py:123–132,205–212` and `tools/h1/parser.mjs:87–100` refuse the reported writes in added bodies. With PY_BASE, appending `def test_b():\n    os.environ["A"]="1"\n    assert True\n` returned exit 1, TEST_CHANGE at line 8. `CONFIG["b"]=2`, `del CONFIG["a"]`, `setattr(helper,"x",1)` and `helper.calls=1` gave the same result. Controls `CONFIG.update(b=1)` and a function-local new dictionary write returned exit 0. A new Node test writing a baseline `cfg.a` returned TEST_CHANGE too.

Two readings remain:

- Broad: clause 4's first sentence covers baseline owners as well as recognized APIs, without restricting body sites; conservative review may require approval for these writes. The new Node documentation explicitly includes baseline owners in new function bodies. Under this reading the code is correct, and Python documentation can make the same policy explicit.
- Narrow: the closing phrase expressly extends *recognized API* mutation into added bodies, while D2/R98 and the prior decided reproduction establish ordinary baseline-owner refusals at module/class sites. Ordinary independent test bodies remain additive unless mutating a recognized API or otherwise listed disabling operation. Under this reading the new refusal is overreach.

Clause 5's exclusion is specifically **termination**, so it does not itself establish an exemption for all ordinary body behavior. Conversely, the implementation's new documentation cannot alone resolve the product intent of clause 4. I leave that boundary to the product owner rather than treating either interpretation as an established bug or silently narrowing a prior decision.

**CORRECTION INSTRUCTION (conditional).** Obtain the scope decision before changing runtime behavior. **Commit first after that decision:** `test_new_test_body_baseline_owner_policy`, parameterized Python baseline module import/dictionary/helper and Node baseline object writes, with independent local/new-owner and recognized-API controls. For the broad policy expect TEST_CHANGE for baseline owners; for the narrow policy expect clean ordinary body writes while module/class and recognized-API mutation remain refused. Align both language documentation and the approved boundary with that chosen expectation. Do not reconsider the decided module/class policy or broaden dynamic analysis.

## C8 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/python_names.py:177–181` omits string-valued pattern capture binders. AC2/R94/R101 and closed scope clauses 1/3 require lexical locals to remain independent of baseline names.

Starting with `data={"a":1}\ndef test_a():\n    assert True\n`, I added `test_b` containing a match and write through its capture. The independently executed ordinary test completed with the module dictionary unchanged in every case; the guard still refused it:

```text
C8 data runtime=passed baseline_unchanged=True 1 [(7, 'TEST_CHANGE')]
C8 [*data] runtime=passed baseline_unchanged=True 1 [(7, 'TEST_CHANGE')]
C8 {**data} runtime=passed baseline_unchanged=True 1 [(7, 'TEST_CHANGE')]
```

The respective subjects/patterns/writes were `type("V",(),{})()` / `data` / `data.attr=1`; `[1]` / `[*data]` / `data[0]=1`; `{"k":1}` / `{**data}` / `data["x"]=1`. Thus these are reachable local writes, not baseline mutation. All three AST binder families named in the candidate reproduce.

**CORRECTION INSTRUCTION.** Declare MatchAs.name, MatchStar.name and MatchMapping.rest in their actual lexical scope, honoring existing global/nonlocal ownership. **Commit first:** `test_match_capture_owner_is_function_local`, parameterized the three inputs above over a same-named baseline dictionary; expect exit 0/no violations and retained baseline state. Add actual module/global-owner controls expecting TEST_CHANGE where the contract already requires it. Restrict the correction to binder ownership; do not evaluate match subjects/conditions or exempt genuine baseline mutation.

## C9 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/parser.mjs:88–94` handles AssignmentExpression/UpdateExpression/delete, but not identifier targets of ForInStatement/ForOfStatement. AC2 prohibits added replacement of baseline bindings. Closed scope clause 3 explicitly retains loop-target rules and does not make that requirement Python-only; a JavaScript undeclared loop target here writes the existing binding.

```python
old='let counter=0;\nfunction helper(){return 1;}\n'
probe('tests/a.mjs',old,old+'for (helper of [()=>2]);\n')
# (0, [])
probe('tests/a.mjs',old,old+'for (counter in {a:1});\n')
# (0, [])
probe('tests/a.mjs',old,old+'helper=()=>2;\n')
# (1, [('tests/a.mjs', 3, 'TEST_CHANGE')])
probe('tests/a.mjs',old,old+'for(let helper of [()=>2]);\n')
# (0, [])
```

The existing block-local controls pass, so adding ownership-aware target inspection must preserve their distinction. Both for-in and for-of missing-target forms belong to this class.

**CORRECTION INSTRUCTION.** Treat loop assignment targets as writes using lexical ownership and the existing target decomposition, distinguishing declarations from writes to outer names. **Commit first:** `test_node_for_in_of_cannot_rebind_baseline`, with the two outer-name inputs above expecting exit 1/TEST_CHANGE and `let`/`const` shadowing controls expecting exit 0. Include supported destructured targets without adding dynamic mechanisms. Preserve ordinary new names, context/API replacement rules and existing block-scope behavior.

## C10 — REAL, MAJOR

**Evidence (own_repro=true).** `tools/h1/recording.py:34–44,66–79,260` appends to the tracked active index. `git ls-tree bfa2fa8 .scratch/pilot-roadmap/harness/check-records/index.jsonl` independently confirmed it is mode 100644 at the review head. AC7/R50/R58/R90 promise reuse for a clean committed execution identity; Q17 correctly forbids tracked-output modifications, so the integration must preserve that invariant rather than relax cleanliness.

I created a temporary repo with an initially tracked empty index, a committed controlled `tools/check.py`, and explicit base, then called the real recorder twice:

```text
C10 seed (0, 'RECORDED')
C10 tracked status M .scratch/pilot-roadmap/harness/check-records/index.jsonl
C10 next (2, 'DIRTY_TREE')
```

The first append alone makes the next default ineligible. Committing that append changes SHA and cannot restore reuse of the original identity. MAJOR rather than proposed MINOR: this affects the normal repository recording/reuse path on every attempt, not only a rare input; it also prevents normal explicit reruns until the tracking conflict is resolved. The clean function's Q17 refusal is correct in isolation.

**CORRECTION INSTRUCTION.** Make the active runtime output index untracked while preserving historical bootstrap evidence and strict tracked-input cleanliness. **Commit first:** `test_repository_record_outputs_remain_eligible_for_reuse`, an integration fixture mirroring the repository's final tracking/ignore layout and historical evidence, with a counted controlled child; expect first RECORDED, second REUSED, one launch total and no tracked modifications. Include explicit rerun and failed-record reuse controls. Correct the repository artifact layout/tracking and associated documentation under the required approvals; do not exempt tracked index edits from Q17, hand-edit result evidence, discard history, or change the recorded SHA to conceal the issue.

## C11 — REAL, MINOR

**Evidence (own_repro=true).** `tools/h1/parser.mjs:41,61` uses unanchored `/test\.(describe|context)$/`, treating ordinary user helpers as recognized suite containers. AC2 requires existing executable helper edits to remain approved, and REVIEW.md explicitly identifies fragment-of-longer-name matching as a defect class.

```python
old=('const mytest={describe(n,f){f();}};\n'
     'mytest.describe("x",()=>{\n  setup();\n});\n')
probe('tests/a.mjs',old,old.replace('  setup();','  setup();\n  tearDownEarly();'))
# (0, [])
```

Independent `latest.context` and `contest.describe` probes returned `(0, [])` too. The otherwise identical `holder.run` control returned `(1, [('tests/a.mjs', 2, 'TEST_CHANGE')])`. Both regex sites must use the same exact recognized suite identity. This is an existing-helper structural-comparison hole, not a request to infer an arbitrary helper's runtime effects.

**CORRECTION INSTRUCTION.** Open additive suite regions only for exact resolved recognized describe/context APIs, using the same predicate for unit collection and executable-site handling. **Commit first:** `test_describe_suffix_helper_is_not_additive_suite`, parameterized mytest.describe/latest.context/contest.describe with the appended call above; expect TEST_CHANGE. Include real imported and aliased node:test suites where adding an independent test remains clean and ordinary helper edits remain refused. Limit the correction to recognized callee identity at both sites; preserve suppression association and avoid runtime helper inference.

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
