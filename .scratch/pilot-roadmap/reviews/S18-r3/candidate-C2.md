## Candidate C2

Lens(es): L1. Primary class tag: `spec-intent`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The affected reducer (and, for C1, its checker) is absent at baseline.

# S18-R3-L1-2

Class: `spec-intent`, `composition-order`, `test-gap`. Severity: **MINOR**, synthetic-only evidence.

Location: `src/smi_review/static/client/graph-state.mjs:328` and `:335` (`admit`).

Expected: contract AC5 R12 requires entities to be admitted **in page order**, then relationships **in page order** with held endpoints. E21/E115 cover bounded admission. The real owner's `nodes`/`relationships` arrays have traversal order (`src/smi_knowledge/graph/pages.py:629`); membership ID lists are separately sorted at `:515` and `:521`.

Actual: `admit` iterates membership ID lists, rather than page-item order. When only one slot remains, it can retain the second page item and discard the first. The existing E21/E115 tests use identical item/membership orders and cannot distinguish the rules.

Input: **synthetic** large fixture using ordinary reducer open/expand/Load more events, then a final page with item order different from sorted membership order. Its whole population/page-boundary setup was not produced through an owner/public route; severity is capped at MINOR. The relationship probe has two held endpoints for every relationship, so this is distinct from known issue S18-R2-C6.

Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l1/page-order.mjs
```

Literal output:

```text
held before entities=1999 relationships=1999
{"pageNodeOrder":[90002,90001],"membershipOrder":[90001,90002],"expectedKept":90002,"actualKept":[90001],"heldAfter":2000,"bound":true}
{"pageRelationshipOrder":[1050000,1049999],"expectedKept":1050000,"actualKept":[1049999],"heldAfter":2000,"bound":true}
```

All instances found: both admission loops; ordinary page application calls this shared function at `applyPage:413`, and replay commits call it at `replaceWithReplay:442`. Thus first/more/retry/reload/filter application and replay commits share the ordering error. This is new ordering evidence, not the decided dangling-endpoint count issue.
