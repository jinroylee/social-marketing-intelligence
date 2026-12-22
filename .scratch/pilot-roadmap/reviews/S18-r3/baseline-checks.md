# S18 round 3 baseline checks

Baseline: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`.

For both L1 candidates, the affected reducer and model checker are new in the product range. No equivalent client replay/admission path existed at the baseline. PRE-EXISTING: no.

```text
$ git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_review/static/client/graph-state.mjs
fatal: path 'src/smi_review/static/client/graph-state.mjs' exists on disk, but not in '6ae04fc7d86b72dc17950848e80fb9cbfa996219'
(exit 128)
$ git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:tests/client/graph-state-check.mjs
fatal: path 'tests/client/graph-state-check.mjs' exists on disk, but not in '6ae04fc7d86b72dc17950848e80fb9cbfa996219'
(exit 128)
```

Decided-list check: replay policy metadata is distinct from R2 C1's ordinary-page lease correction. Admission ordering with held endpoints is distinct from the known synthetic dangling-endpoint relationship-cap issue S18-R2-C6. Both bring the reproduction evidence in hunt-L1.md and remain candidates pending blind votes.

C3 also affects the same absent-at-baseline reducer.

C4: `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_review/static/client/graph-display.mjs` exits 128: path exists on disk but not in baseline. The new graph map causes the missing-reason presentation, not the existing producer. PRE-EXISTING: no.

C5: `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:docs/local-review.md` inspected the old Knowledge graph section (lines 619–655); the blank-filter/saved-default sentence is absent. The scoped diff adds it in the new screen paragraph at current line 636. PRE-EXISTING: no.
