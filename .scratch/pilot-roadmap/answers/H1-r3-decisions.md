# H1 round-3 intent decisions

Intent only: correctness votes follow these decisions. Counts: 2 in-scope clarifications, 0 out-of-scope items, 2 added rows, 0 escalations. Preserve earlier accepted findings, Q02 whole-region suppression association and round-2 D1–D7; the limited resolution-table clarification below does not authorize new detection mechanisms.

## C7 — baseline-owner mutation inside added function bodies

**DECISION: intended behavior is conservative refusal for the listed baseline-owner mutations, including inside new function bodies.** Clause 4 covers baseline owners as well as recognized APIs; its final sentence was not intended to exempt baseline owners in function bodies. Scope clause 5's ordinary-function-body exclusion concerns termination only.

### Contract text — ready to paste

Append to closed-scope clause 4:

> The listed baseline-owner mutation forms are inspected in added function/test/callback bodies as well as module/class sites, in both Python and JavaScript. This includes literal member/subscript writes/deletes and the already-listed literal setattr/delattr/vars forms when their owner resolves to a baseline binding. A recognized test/assertion API is protected even without a baseline binding. A truly function-local or independently new ordinary owner is not a baseline owner; preserve lexical scope and existing alias-resolution bounds. This rule adds no new mutator-call family: ordinary CONFIG.update, monkeypatch.setenv and other unlisted mechanisms remain outside additive mutation detection unless another existing rule applies.

**CONSTRAINT (neutral):** Refuse the enumerated writes through baseline imports, objects and helpers in added bodies with TEST_CHANGE; retain local/new-owner controls and the closed operation list. Do not add Reflect.set or other unlisted calls solely from C7's instance description; separate already-accepted requirements remain binding.

### Rationale

A write to a shared baseline object can change existing tests whether it occurs during collection or when a new test runs. The conservative policy concerns that shared owner, not whether the new function itself is additive. This clarifies the broad reading of clause 4 and round-2 C8 without reversing either; it does not claim that unlisted method calls are safe or require analyzing their effects.

## C12 — explicit canonical modules and known star exports

**DECISION: in scope for the exact canonical async-case and star-import spellings in this item.** Recognize the named async-case base and statically enumerate the listed exports of `_pytest.outcomes` and `unittest.case`. Do not generalize this decision to arbitrary equivalent objects, every package submodule or export discovery.

### Contract text — ready to paste

Append to closed-scope clauses 1–2:

> The recognized IsolatedAsyncioTestCase bases are unittest.IsolatedAsyncioTestCase and unittest.async_case.IsolatedAsyncioTestCase, reached through direct module access, named imports or import aliases; retain same-file subclass/mixin resolution. In addition to the existing pytest/unittest root star tables, support these exact star-import tables: `_pytest.outcomes` → skip, Skipped, xfail; `unittest.case` → TestCase, skip, skipIf, skipUnless, expectedFailure, SkipTest. Resolve those names to the same recognized targets used by named imports. Do not import modules or enumerate their exports at runtime. Unknown modules/exports impose no new inference obligation; new canonical paths beyond this finite list require an explicit scope decision, not automatic expansion.

**CONSTRAINT (neutral):** The specified direct/aliased async-case bases and listed star exports must trigger SUPPRESSION_ADDED for the corresponding added skip/xfail behavior. Preserve unrelated-name, quoted-string and unknown-export controls, subject to other existing rules.

### Rationale

These are bounded import-resolution entries for test APIs already selected by the contract, using the existing mechanisms rather than new reflection or effect analysis. “Known pytest/unittest star imports” was ambiguous about submodules; the explicit tables settle it. To the extent that phrase was read as root-only, this finite clarification supersedes that reading; D6's prohibition on adding mechanisms and the remainder of the closed scope remain unchanged.

## Rows ready to paste

Append R102–R103 and extend AC12 retained-row coverage through R103.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R102 | C6 | Baseline defines/imports os, CONFIG, helper and Node cfg. Add ordinary test bodies containing os.environ['A']='1', CONFIG['b']=2, del CONFIG['a'], setattr(helper,'x',1), helper.calls=1, or cfg.a=1. Controls use truly local/new ordinary owners and CONFIG.update(b=1). | Listed baseline-owner writes exit 1 TEST_CHANGE; controls have no baseline-mutation violation and exit 0 if no other rule applies. Recognized API mutation still refuses in added bodies. | AC2 |
| R103 | C5 | Add self.skipTest in a same-file subclass using from unittest.async_case import IsolatedAsyncioTestCase or import unittest.async_case as a. Add from _pytest.outcomes import * followed by skip, raise Skipped or xfail; add from unittest.case import * followed by a listed skip decorator or SkipTest raise. | Each added recognized suppression exits 1 SUPPRESSION_ADDED. Named-import/root-module controls behave consistently; quoted strings and unrelated local names remain clean unless another rule applies. | AC3 |

## CONSTRAINTS (neutral) — additions only

1. Apply the existing listed baseline-owner mutation operations inside added bodies in both languages, respecting lexical ownership.
2. Do not infer arbitrary mutator effects or extend the operation list from C7.
3. Add only the explicit canonical base and star-export entries specified for C12; use static resolution without importing inspected modules.
4. Keep D1–D7, prior suppression-region policy, accepted findings and human approval requirements unchanged except for the stated finite root-only interpretation clarification.
5. Align both language documentation and regression expectations with R102–R103; these decisions are not correctness verdicts or approval grants.

## ESCALATE: none

No spec requirement changes. Only this report was written; no tests, benchmarks or credential-file reads were performed.
