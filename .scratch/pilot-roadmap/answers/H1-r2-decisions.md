# H1 round-2 intent decisions

These decisions settle intent for C6, C8, C9, C12 and the static-evasion scope question. They do not replace correctness votes or grant protected-change approval. Earlier accepted findings remain accepted. Counts: 1 narrow behavioral clarification requiring equivalent-import allowance; 3 retained behaviors; 1 bounded-scope decision; 0 escalations.

## C6 — equivalent recognized imports

**DECISION: in scope; allow statically equivalent imports of an independently introduced API binding.** In a new file, `import pytest; import pytest`, `import unittest; import unittest.mock`, and conditional branches importing the same target are not API replacement. Adding another binding of a baseline name remains subject to the existing conservative rule.

**Contract text (append AC2/N3):** “For names absent from the baseline, repeated imports are allowed when they statically bind the same canonical module/API object to the same local name. A dotted import without `as` binds its top-level module; `import unittest.mock` therefore does not replace the `unittest` binding established by `import unittest`. This exception includes equivalent conditional imports but excludes arbitrary assignments, different import targets, replacement with None/no-ops and rebinding baseline names.”

**CONSTRAINT:** Permit only the stated static import equivalence; preserve API mutation, duplicate-test and baseline-binding refusals.

**Rationale:** Counting identical imports as replacement goes beyond protecting a test API's identity. Static import-target comparison is bounded and needs no runtime equivalence analysis. This narrows the ambiguity left by round-1 C10 without relaxing its baseline protection.

## C8 — conditional exits and imported-owner writes

**DECISION: intended behavior is the existing conservative refusal for both examples.** A direct process exit in a module/class conditional, including an `if __name__ == '__main__'` runner, requires approval. An added static member/subscript write through a baseline owner such as `os.environ['X'] = '1'` also requires approval.

**Contract text (append AC2/N3):** “Definition-level syntax inspection includes conditional module/class branches without evaluating their conditions; there is no __main__ exemption. Existing-owner mutation includes imported objects, not only fixtures/classes. An ordinary imported-owner write in a wholly new file is not automatically a baseline mutation, but recognized API replacement and the explicitly listed disablers remain guarded there.”

**CONSTRAINT:** Retain both refusals; do not introduce condition evaluation or a blanket imported-object exemption.

**Rationale:** The guard intentionally overapproximates definition-level execution and baseline-owner mutation. Repeated new ordinary bindings are a different operation from mutating existing shared objects. Extending analysis to every possible effect of a new file is outside H1.

## C9 — CI without a distinct comparison fork

**DECISION: intended behavior is actionable refusal when no intended historical window is available.** Tag/new-branch/default-branch creation with an absent/zero before and a candidate-equal default-branch fork does not authorize automatically using candidate as base. Keep the operational comparison-history error and exit 2; an explicitly supplied valid intended comparison can resolve it.

**Contract text (append AC1/Q11):** “CI creation events with absent/zero before may use their documented distinct historical fork when available. A missing, unrelated or candidate-equal fork refuses with an operational comparison-history error until the intended comparison is supplied; do not silently use equal candidate, HEAD~1, an empty tree or skip the guard. Preserve real event before and PR comparison inputs. Root history with no such comparison remains explicitly blocked.”

**CONSTRAINT:** Do not synthesize a vacuous CI comparison; preserve the accepted first-push correction wherever a valid distinct fork exists.

**Rationale:** Equality with a current remote tip does not prove that the commit's changes were previously reviewed. The existing policy is conservative and documented; a green empty diff would claim a window the event did not supply. This does not reopen the accepted handling of first pushes with available comparison history, or prohibit a deliberately supplied equal base in the standalone direct-comparison interface.

## C12 — latest invalid attempt

**DECISION: intended behavior is explicit --rerun recovery.** An intact attempt with `valid=false` is evidence of an invalid run, not a reusable failed check; a default request for that same identity returns RECORD_INVALID without launching a child. After inputs are restored, explicit rerun creates a new immutable attempt; subsequent defaults may reuse that newer valid attempt.

**Contract text (append AC7/AC11/Q19):** “The latest same-identity invalid attempt blocks default reuse/retest even when its invalidity was honestly recorded. Return RECORD_INVALID and direct the operator to restore valid inputs and use --rerun; preserve the invalid evidence. Do not fall back to an earlier green attempt. Valid failed attempts still reuse their actual failure; different execution identities are not blocked by this rule.”

**CONSTRAINT:** Preserve zero implicit children after invalid evidence and working explicit rerun recovery; clarify the diagnostic without changing failure/identity semantics.

**Rationale:** This matches R49/R58's explicit recovery and avoids repeated expensive runs triggered by default requests. No permanent lock exists when deliberate rerun succeeds. An actionable rerun instruction resolves operator ambiguity without a new automatic retry policy.

## Scope question — closed static-evasion boundary for rounds 3–5

**DECISION: in scope as the finite set below; new evasive mechanisms outside this set are out of scope for H1.** Apply the existing exact-syntax integrity rules to old code regardless of this list. The list bounds additional detection in otherwise additive code; it does not exempt edits/removals of existing assertions, tests, helpers or protected files. No accepted finding is reversed.

**Contract text (append AC2/AC3/N3/N4):**

1. **Resolution:** support direct imported names, `as` aliases, simple same-file assignment aliases, literal member/subscript names, known pytest/unittest star imports, and Node namespace/named/destructured bindings of recognized APIs and test contexts. Respect lexical scopes (including Python comprehension and JS block-local names). Resolve same-file unittest inheritance/mixins for `skipTest`; do not execute imports or infer arbitrary third-party exports.
2. **Suppressions:** retain comment rules and `except`/`except*` broad-handler forms already enumerated in the contract. Python API set: pytest `skip`, `importorskip`, `xfail`, `mark.skip`, `mark.skipif`, `mark.xfail`, `pytestmark`, and `param(..., marks=...)`; unittest `skip`, `skipIf`, `skipUnless`, `expectedFailure`, `SkipTest` and `skipTest` on TestCase/IsolatedAsyncioTestCase (including `unittest.case.TestCase` and same-file subclasses/mixins); `_pytest.outcomes.skip`, `Skipped` and `xfail`. Node set remains test/it/describe/context `skip`, `todo`, `only`, option properties, and context `skip`, `todo`, `runOnly`, including destructured subtest callbacks and literal computed members. No new semantic skip taxonomy is required.
3. **Bindings/collection:** retain existing static assignment, annotated/augmented/destructuring assignment, update/delete, named-expression, loop/with target, conditional definition, duplicate test/class-member and fixture-owner write rules. Include module/class/test `__test__` changes disabling baseline tests, and explicit `global`/`nonlocal` writes to baseline bindings from added function bodies. A new unrelated local binding is not a baseline write. Preserve C6's equivalent-import exception.
4. **API/object mutation:** for known assertion/test objects or baseline owners, cover direct attribute and literal subscript writes/deletes, `__dict__` writes, literal-name `setattr`/`delattr`, and `vars(owner)[literal]` writes. Also cover literal recognized-module entries in `sys.modules`, `importlib.reload(known_test_module)`, and JS `Object.assign`, `Object.defineProperty` and literal computed-member writes on recognized test/assertion objects. These specifically enumerated operations remain in scope even though they are calls; inspect recognized API mutation also in added function bodies. Do not infer whether the replacement value is harmless.
5. **Termination/replacement:** detect direct `sys.exit`, `os._exit`, `raise SystemExit`, and os `execl`, `execle`, `execlp`, `execlpe`, `execv`, `execve`, `execvp`, `execvpe`; Node `process.exit` and `process.reallyExit`, including literal computed access and static destructured aliases. Inspect module/class conditional branches, decorators, bases/metaclass expressions, annotations, defaults and class fields/static blocks; include the accepted JS parameter-default case conservatively. Do not evaluate conditions or model annotation/default execution timing to exempt these sites. Ordinary function-body termination without such a listed definition/default site is not newly required by H1.
6. **Excluded new mechanisms:** arbitrary eval/exec/generated code, computed nonliteral names, `getattr`-based indirect dispatch, runtime imports, helper-call/interprocedural effect inference, external inheritance/module resolution, arbitrary monkeypatch frameworks, import hooks, bytecode manipulation, and additional process-signal/crash APIs (`abort`, `kill`) are outside this additive-evasion detector. Unsupported source grammar still fails INPUT_INVALID; supported but out-of-scope dynamic behavior must not be represented as statically proved safe. Document the limitation rather than adding a new mechanism each round.

**CONSTRAINT:** Review omissions and regressions within this closed list and accepted reproductions; ledger new outside-list mechanisms as out of scope, not new H1 blockers. Existing test-edit/protected-file rules remain binding.

**Rationale:** Accepted findings already name finite syntactic families, including particular reflective operations; “all static evasion” has no useful finite completion criterion. This preserves those findings while excluding an unbounded Python/JavaScript security analyzer. The guard remains a conservative review trigger, not proof that additive code cannot undermine tests.

## Rows ready to paste

Append after R96 and extend AC12 row coverage through R101. Controls assume no other violation and no approval.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R97 | C6 | In new files: duplicate pytest import; unittest then unittest.mock; if/else same-target imports. Controls: pytest=None, different-module alias replacing pytest, duplicate tests, extra binding of a baseline name. | Equivalent new imports exit 0; controls exit 1 TEST_CHANGE. | AC2 |
| R98 | C6 | New __main__ conditional containing sys.exit; added os.environ literal write through baseline os import; same ordinary write in a new file. | First two exit 1 TEST_CHANGE; third has no baseline-mutation violation unless another listed rule applies. | AC2 |
| R99 | C2 | Creation/tag/default-branch first push with absent/zero before and fork equal candidate, including root commit; control with valid distinct fork. | Equal/missing window: exit 2 operational comparison-history error, no invented base; distinct valid fork: select that documented comparison and run checks. | AC1 |
| R100 | C6 | Record source-change/launch-failure invalid attempt; restore inputs; default request; explicit rerun; subsequent default. | Default returns 2 RECORD_INVALID with --rerun guidance and zero new children; explicit rerun appends immutable attempt; later default reuses newest valid evidence. Different identities and valid failed attempts retain their existing behavior. | AC7, AC11 |
| R101 | C5 | Parameterize the accepted round-1 C1/C7 and round-2 C1–C4 reproductions over the enumerated static forms above, with independent ordinary-addition controls. | Unapproved recognized suppressions give SUPPRESSION_ADDED; recognized disabling/replacement writes and termination sites give TEST_CHANGE; controls exit 0. New mechanisms outside the closed list impose no additional detection requirement. | AC2, AC3 |

## CONSTRAINTS (neutral) — additions only

1. Apply C6's narrow equivalent-import allowance only to independently introduced names; retain baseline and actual replacement protections.
2. Retain C8's module/class conditional-exit and baseline imported-owner mutation refusals.
3. Retain C9's actionable refusal for an unavailable intended CI window; do not substitute a vacuous comparison.
4. Retain C12's explicit rerun recovery and distinguish invalid evidence from a valid failed check.
5. Use the six numbered scope clauses as the closed additive-evasion contract for remaining H1 rounds; preserve every accepted reproduction and existing integrity/protected-file rule.
6. Do not add dynamic execution, generalized semantic analysis or further reflective/process mechanisms to H1 based only on a new evasion example.
7. Incorporate R97–R101 and accurate scope/operation documentation; these decisions confer no human approval or correctness verdict.

## ESCALATE: none

No spec requirement changes. Only this answer file was written; no tests, benchmarks, credential-file reads or environment-value output were performed.
