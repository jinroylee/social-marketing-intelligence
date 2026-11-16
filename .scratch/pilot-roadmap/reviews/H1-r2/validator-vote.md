# H1 round 2 — independent Validator vote

Review head: `4b9fcdf`. Result: **8 REAL, 3 NOT REAL, 1 PRODUCT DECISION**.
All twelve candidates were independently reproduced; none of the forbidden vote/hunt/isolation files was opened. Some candidates contain additional instances that are narrower than their headline; the accepted scope below controls the correction instructions.

## Evidence and method

- Read the ticket, final contract, constraints, neutral handoff, candidates, REVIEW.md, voter template, decided list and own lessons (empty). The inspected tools/tests/docs/workflow have no differences between the working checkout and `4b9fcdf`.
- The supplied interim record `.scratch/pilot-roadmap/harness/check-records/802f7793712b.json` records exit 1. Its exact log hash and `check.py` hash match; tools/tests/docs/workflow are unchanged between that recorded commit and the review head. This is expected pending-approval guard failure, not a green record. No full suite was rerun.
- Independent probes used temporary Git repositories outside this worktree, imported the review-head inspector, and printed exit codes and `(path,line,rule)` tuples. Temporary pytest children ran with `-q -p no:cacheprovider --continue-on-collection-errors` and inherited runner overrides removed. No inspected source ran inside the inspector.
- Existing focused verification: `PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -q -p no:cacheprovider` on the preflight test, R38/R39 integration test, ordinary-binding/control tests, other-identity reuse test and R58 interruption test: **18 passed in 6.06s**. The command and the separate in-memory preflight mutation probe used `dbtest_lock.sh`; no real database connection was needed.
- Repository changes are limited to this report. No real trust-store write, application edit, approval grant or check-result artifact edit was made.

The guard probes can be repeated with this common scaffold, supplying the per-candidate sources below (all strings are synthetic):

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0, 'tests')
from h1_support import Repo
from tools.h1.guard import inspect

def probe(old, new, path='tests/test_a.py', new_path=None):
    with TemporaryDirectory(prefix='h1-validator-') as directory:
        repo = Repo(Path(directory) / 'repo', {path: old})
        repo.write(new_path or path, new)
        result = inspect(repo.path, repo.base)
        print(result.exit_code,
              [(v.path, v.line, v.rule) for v in result.violations])
```

Run the scaffold with `PYTHONDONTWRITEBYTECODE=1 uv run --locked python -`. Runtime observations below came from separate subprocesses in those temporary repositories, not from executing inspected source during guard inspection. Severity uses REVIEW.md's reachable-wrong-result and rare-input categories; non-findings have no actionable severity.

## C1 — REAL — MINOR — own_repro=true

Location: `tools/h1/syntax.py:52`, `:66`, `:151`; `tools/h1/parser.mjs:21`, `:40`.
AC3, N4 and R63 require executable standard skip forms and statically resolved API aliases to be refused. A public `unittest.IsolatedAsyncioTestCase` is still a TestCase and its direct `self.skipTest` demonstrably suppresses a collected test.
Independent input: baseline `def test_a(): assert True`; append `import unittest` and `class T(unittest.IsolatedAsyncioTestCase): async def test_b(self): self.skipTest("x")`. Also tested star-import decorators, `unittest.case.TestCase`, direct `_pytest.outcomes.skip`, and Node destructured/computed/context skip forms.
Literal guard output:
```text
C1.star.skip 0 []
C1.star.expectedFailure 0 []
C1.asyncio 0 []
C1.case 0 []
C1.internal 0 []
C1.js.destructure 0 []
C1.js.computed 0 []
C1.js.context 0 []
C1.control 1 [('tests/test_a.py', 6, 'SUPPRESSION_ADDED')]
C1.runtime (0, ['1 passed, 1 skipped in 0.04s'], 109)
```
The control used `unittest.TestCase`; the runtime fixture put a failing assertion after the asynchronous skip. This establishes the finding without requiring policy about every private `_pytest` API.

**CORRECTION INSTRUCTION:** Reach exit 1 / `SUPPRESSION_ADDED` for standard public unittest skip APIs through these direct static forms and the specified Node literal-member/simple-alias forms. First commit `test_public_static_skip_spellings_require_approval`, parametrized with the async TestCase, `unittest.case` import/base, unittest star skip/expectedFailure, `test['skip']`, destructured `skip`, and destructured context subtest `{skip:true}`; expected is `SUPPRESSION_ADDED`, with quoted strings and ordinary tests still clean. Limit changes to bounded syntax/known public API resolution; do not execute source, import arbitrary inspected modules, or undertake dynamic alias inference; preserve exact approvals and decided whole-region association.

## C2 — REAL — MAJOR — own_repro=true

Location: `tools/h1/syntax.py:110`, `:119`; `tools/h1/parser.mjs:21`, `:90`.
AC2, B2 and R95 disallow additive API replacement. Literal computed members and literal-name writes can erase real failures while every baseline test remains present.
Independent Python baseline: `import pytest; def test_a(): with pytest.raises(ValueError): pass`; new `test_zz.py` imports pytest/contextlib and calls `setattr(pytest,"raises",lambda *a,**k:contextlib.nullcontext())`. Node baseline imports test/assert and asserts `assert.equal(1,2)`; append `Object.defineProperty(assert,'equal',{value:()=>{}})`.
Literal output:
```text
C2.setattr 0 []
C2.delattr 0 []
C2.vars 0 []
C2.dict.new 0 []
C2.js.define 0 []
C2.js.computed 0 []
C2.js.destructure 0 []
C2.control 1 [('tests/test_a.py', 5, 'TEST_CHANGE')]
C2.js.control 1 [('tests/a.mjs', 5, 'TEST_CHANGE')]
C2.before (1, ['1 failed in 0.01s'], 569)
C2.after (0, ['1 passed in 0.00s'], 98) guard 0
C2.node.before (1, ['ℹ pass 0', 'ℹ fail 1'], 800)
C2.node.after (0, ['ℹ pass 1', 'ℹ fail 0'], 115) guard 0
```
Scope qualification: this finding does not establish that all `reload`, `sys.modules` edits or arbitrary helper calls must be banned. The direct static replacement cases suffice.

**CORRECTION INSTRUCTION:** Refuse literal static writes/deletions of recognized assertion/test API members, including in new files, with `TEST_CHANGE`. First commit `test_literal_api_member_replacement_cannot_hide_failures` with Python literal `setattr`/`delattr`, `vars(pytest)['raises']`, `pytest.__dict__['raises']`, and Node computed assignment/definition/destructuring; expected exit 1 / `TEST_CHANGE`, plus controls for unrelated objects and exact approval. Keep the target set bounded to statically recognized owners and literal keys, preserve direct-write controls, and do not implement general reflection/runtime-effect analysis or indiscriminately reject ordinary reloads.

## C3 — REAL — MAJOR — own_repro=true

Location: `tools/h1/syntax.py:133`.
AC2 prohibits additions disabling existing tests; the special case handles class scope but misses module pytest collection control.
Independent input: `test_a.py` contains `def test_a(): assert False`, `test_b.py` contains a passing test; append `__test__ = False` only to test_a.
Literal output:
```text
C3.__test__ = False 0 []
C3.__test__: bool = False 0 []
C3.__test__, y = False, 1 0 []
C3.before (1, ['1 failed, 1 passed in 0.01s'], 512)
C3.after (0, ['1 passed in 0.00s'], 98) guard 0
```
This is a direct pytest collection switch, not dynamic semantic equivalence.

**CORRECTION INSTRUCTION:** Add module-level collection-control writes to the existing static disabling checks. First commit `test_added_module_test_false_cannot_disable_baseline_collection` with plain, annotated and tuple assignments in a module containing an existing failing test; expected exit 1 / `TEST_CHANGE`, with unchanged existing controls and ordinary new tests remaining clean. Cover exact approval and retain class/member handling; do not ban ordinary unrelated new constants or change pytest collection policy.

## C4 — REAL — MINOR — own_repro=true

Location: `tools/h1/syntax.py:119`–`:140`.
AC2's no-disable requirement and the documented direct module-level process-exit check are bypassed by Python expressions evaluated while definitions are created.
Independent input: baseline imports os and defines a failing test; append `def f(x=os._exit(0)): pass`.
Literal output:
```text
C4.def f(x=os._exit(0)): pass 0 []
C4.def f(x: os._exit(0)): pass 0 []
C4.class K(os._exit(0)): pass 0 []
C4.class K(metaclass=os._exit(0)): pass 0 []
C4.os.execv("/usr/bin/true", ["true"]) 0 []
C4.os._exit(0) 1 [('tests/test_a.py', 5, 'TEST_CHANGE')]
C4.before (1, ['1 failed in 0.01s'], 502)
C4.after (0, [], 0) guard 0
```
Narrowing: an uncalled JS function's default parameter is not evaluated at definition time; its clean guard result alone proves no disabling bug. Deferred annotations also must not be assumed eager. The Python default/base/metaclass and literal process-replacement cases establish the finding. A recorder should separately reject missing summaries; that does not repair the shared command's child exit 0.

**CORRECTION INSTRUCTION:** Include directly executed Python definition expressions in the existing static termination inspection and recognize direct process-replacement calls. First commit `test_definition_time_exit_cannot_turn_failing_pytest_green` with the default-argument, class-base and metaclass inputs above; expect `TEST_CHANGE` without running payloads during inspection, plus an isolated runtime subprocess showing the threat. Restrict traversal to actual definition-time expressions for the supported Python version and direct recognized process APIs; preserve function-body boundaries and do not require JS uncalled defaults, general call-graph analysis or dynamic helper evaluation.

## C5 — NOT REAL — severity N/A — own_repro=true

Location: `tests/test_repository_checks.py:10`–`:31`; contract N9 and R39.
The loss of real lint/subprocess coverage is reproducible, but **N9 explicitly permits the deterministic connection-failure stub** and R38 seam injection. The existing test still verifies its four required observations using the real `database_ready` error boundary. Guard diagnostics continue to require exact approval for its changed bytes; permission to use a stub does not itself approve those bytes.
Independent mutation: in a fresh Python process, compile the review-head `tools/check.py` in memory with `'-m', 'ruff', 'check'` replaced by `'-m', 'nonexistent_module', 'check'`, then invoke the existing test with `pytest.MonkeyPatch` and captured streams. No repository file was mutated.
Literal output:
```text
C5 in-memory nonexistent_module mutation: existing preflight test PASSED
18 passed in 6.06s
```
The focused run includes the unchanged preflight observations and R38/R39 order test. A test specifically for sanitized preflight failure need not independently detect an invalid lint executable when the contract authorizes stubbing the preceding stages. That mutation result does not refute N9.

**CORRECTION INSTRUCTION (only if accepted under a revised requirement):** First commit `test_shared_entrypoint_reaches_sanitized_unavailable_preflight` using an isolated clean repository/export, the actual check entrypoint and controlled prerequisite commands; expect exit 1, exactly one unavailable message, no traceback and no sentinel disclosure, and failure when a prerequisite command cannot run. Then restore the required end-to-end seam while retaining a deterministic connection-failure stub or the authorized unavailable endpoint; do not weaken current four assertions, bypass approvals, or use real credentials. N9 must first be reconciled with any newly mandatory subprocess coverage.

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

## C7 — REAL — MINOR — own_repro=true

Location: `tools/h1/syntax.py:131`, `:250`–`:254`; `tools/h1/parser.mjs:90`–`:93`.
AC2 permits independent new tests. Comprehension-local Python names and block-scoped JS loop names are not shared baseline bindings. The collector conflates them with module bindings.
Independent Python baseline: `CASES = [i for i in range(3)]`, plus a parametrized test using `[n * 2 for n in range(3)]`; append either `OTHER = [i for i in range(5)]` or an independent parametrized test using `[n * 3 for n in range(3)]`. Node control uses two separate `for(let i=...;i++) {}` loops.
Literal output:
```text
C7.comprehension 1 [('tests/test_a.py', 2, 'TEST_CHANGE'), ('tests/test_a.py', 7, 'TEST_CHANGE')]
C7.decorator 1 [('tests/test_a.py', 3, 'TEST_CHANGE'), ('tests/test_a.py', 7, 'TEST_CHANGE')]
C7.loop 1 [('tests/test_a.py', 1, 'TEST_CHANGE'), ('tests/test_a.py', 6, 'TEST_CHANGE')]
C7.with 1 [('tests/test_a.py', 1, 'TEST_CHANGE'), ('tests/test_a.py', 6, 'TEST_CHANGE')]
C7.js.loop 1 [('tests/a.mjs', 4, 'TEST_CHANGE'), ('tests/a.mjs', 6, 'TEST_CHANGE')]
```
Narrowing: Python module-level `for` and `with` targets really do rebind their module names; those two refused cases are consistent with B2 and are not defects. Existing-expression edits and genuine outer binding writes remain guarded.

**CORRECTION INSTRUCTION:** Respect comprehension and JavaScript lexical scopes in binding identity. First commit `test_independent_comprehension_and_lexical_loop_bindings_are_clean` using the two Python additions and separate Node `let i` loops above; expect exit 0, while modified existing parametrization and actual baseline module-name reassignment still fail. Keep Python module `for`/`with`, generator walrus writes to enclosing scope, and outer JS variable mutation guarded; do not globally ignore Store/update nodes or weaken whole-region suppression rules.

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

## C10 — REAL — MINOR — own_repro=true

Location: `tools/h1/git_inputs.py:90`, `:97`–`:99`.
AC1's comparison of actual Git changes should not invent a deletion for an index-backed file intentionally omitted by sparse checkout. Independent fixture commits tests/test_a.py and docs/x.md, then executes `git sparse-checkout set --cone docs` and inspects against HEAD.
Literal output:
```text
C10.present False status  index S tests/test_a.py
C10.guard 1 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')] record-clean False
```
Git status is empty. The recorder's separate conservative flagged-index refusal is intentional under the decided finding and remains out of this correction's scope.

**CORRECTION INSTRUCTION:** Preserve the index view for legitimately unmaterialized sparse skip-worktree entries while still inspecting materialized flagged files for edits. First commit `test_clean_sparse_absence_is_not_test_deletion` with this fixture; expect guard exit 0 and recorder DIRTY_TREE, then materialize a weakened flagged test and expect `ASSERTION_CHANGE`. Retain genuine deletion detection for ordinary/assume-unchanged paths and index-versus-working comparisons; do not clear flags, materialize sparse files, or relax recorder cleanliness.

## C11 — REAL — MINOR — own_repro=true

Location: `tools/h1/parser.mjs:12`–`:19`.
AC2/N3 require exact literal-value preservation. JSON serialization collapses positive Infinity to null after Acorn raw data is discarded; these are different JavaScript values and changed assertions can become green invisibly.
Independent baseline imports test/assert, defines `f(){return Infinity}`, and asserts `assert.strictEqual(f(),null)`; edit only null to 1e999.
Literal output:
```text
C11.1e999 0 []
C11.-1e999 1 [('tests/a.mjs', 3, 'ASSERTION_CHANGE'), ('tests/a.mjs', 3, 'TEST_CHANGE')]
C11.1 1 [('tests/a.mjs', 3, 'ASSERTION_CHANGE'), ('tests/a.mjs', 3, 'TEST_CHANGE')]
C11.before (1, ['ℹ pass 0', 'ℹ fail 1'], 822)
C11.after (0, ['ℹ pass 1', 'ℹ fail 0'], 115) guard 0
```
Narrowing: the candidate's negative-literal claim is too broad: unary minus changes the tree and was detected. Positive non-finite numeric literal versus null is independently proven.

**CORRECTION INSTRUCTION:** Give non-finite numeric AST values a lossless distinct representation before JSON serialization. First commit `test_node_infinite_numeric_literal_does_not_collide_with_null`, parametrized in both directions for null/1e999 assertions and with negative, finite and BigInt controls; expected `ASSERTION_CHANGE` for different values, formatting-only equivalent syntax still clean. Keep the existing ECMAScript grammar, exact strings/regex flags and byte/approval policy; do not normalize literals semantically or broaden supported source syntax.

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
