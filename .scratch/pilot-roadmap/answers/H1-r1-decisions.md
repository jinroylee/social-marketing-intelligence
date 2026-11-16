# H1 round-1 intent decision

## C10 — repeated ordinary bindings in new test/helper code

**DECISION: in scope; ordinary repeated constants/imports in independent new code are allowed.** The guard must not emit `TEST_CHANGE` solely because a previously absent ordinary name is assigned or imported more than once. Duplicate test definitions and replacement/shadowing of recognized test/assertion bindings remain guarded, including in new files. This resolves intent only; the reviewers apply correctness votes afterward.

### Contract changes — ready to paste

In AC2/N3, replace “Detect duplicate static test names/bindings and modifications of existing imports/helpers; newly added code rebinding a known existing assertion/test binding requires approval” with:

> Detect duplicate static test definitions/names and shadowing or replacement of recognized test/assertion API bindings, including within newly added files. Preserve approval requirements for modifications of existing imports/helpers and added code that rebinds a baseline binding. A previously absent ordinary constant or ordinary import name may be assigned/imported repeatedly in independent new code without triggering TEST_CHANGE solely for repetition; this applies to new files and independently added names in existing files. Ordinary import fallback through `except ImportError` is allowed when no other rule applies. Do not infer a blanket exemption for new files: suppression, broad-handler, protected-path and test/assertion-binding rules still apply.

Add these rows and extend AC12's retained-row coverage through R95:

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| R94 | C6 behaviour-change | Add a new ordinary test/helper file containing `import os` twice, `x = 1` then `x = 2`, a `try: import tomllib` / `except ImportError: tomllib = None` fallback, and `def test_n(): assert x == 2`; also test the three ordinary-binding patterns separately. | Exit 0 with no violations, assuming no other guarded changes. Ordinary repetition alone produces no TEST_CHANGE. | AC2, AC3 |
| R95 | C6 behaviour-change | Controls: add duplicate `def test_n` definitions in a new file; import a recognized assertion/test API then replace its binding with a no-op; append `x = 2` to an existing helper whose baseline binds `x = 1`; separately add `pytest.skip()` or `except Exception` in a new file. | Each unapproved binding/test control exits 1 TEST_CHANGE; suppression and broad-handler controls exit 1 SUPPRESSION_ADDED and BROAD_EXCEPT_ADDED respectively. | AC2, AC3 |

### CONSTRAINTS (neutral)

1. Permit repeated ordinary bindings introduced independently of baseline bindings; do not reject them solely for their count.
2. Preserve refusals for duplicate tests, recognized test/assertion API replacement, and changed or rebound baseline bindings.
3. Apply suppression, broad-handler and protected-path rules to new files without exemption.
4. Keep rename/move/deletion and existing-helper modification rules unchanged; copying a helper does not exempt removal or alteration of its original.
5. Align the guard, regression evidence and development documentation with R94–R95; do not broaden dynamic-binding analysis or change other decided findings.

### Rationale

H1 protects test integrity, not a general single-assignment coding style. Repeated ordinary constants, duplicate ordinary imports and narrow import fallbacks can belong to valid additive tests without replacing any existing test behavior. My round-0 phrase “duplicate static test names/bindings” was too broad; the intended duplicate-binding protection concerns tests/assertion APIs and baseline behavior, not every new ordinary name.

The supplied voters disagree about whether the fallback subcase currently fails. That does not change its intended allowed result, and this decision does not claim an independently reproduced defect for that subcase. No new-file exemption or weakening of existing-binding protection follows from the clarification.

## ESCALATE: none

Counts: 1 in-scope intent clarification, 0 out-of-scope items, 2 added rows, 0 spec changes. Only this answer file was written; no tests or credential-file reads were performed.
