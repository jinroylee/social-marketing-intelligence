# C3 — Enter on list action buttons selects the entity and cancels the button action

Lens: L1. Tag: spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: both graph client modules are absent at 6ae04fc7; entry.mjs mounts no graph screen.
- Class: `spec-intent`, `test-gap`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph.mjs:1007`, `:1020`, `:1033`; affected button producers `:822` and `:828`.
- Expected: AC10/S18-G35 confines graph navigation keys to focus on the canvas or list row; AC10/S18-G34 and AC16 require keyboard/list traversal, pin, collapse, Load more and retry controls. A focused labelled HTML action button must retain its Enter activation.
- Actual: the key handler walks from every focused button to its ancestor row, treating that button as row focus. Enter dispatches `select` and calls `preventDefault`, canceling native button activation. Thus Enter on Expand, Pin, Unpin, Collapse, Load more, Retry and Reload performs none of the advertised action; it selects the row entity instead. This also changes selection unexpectedly when using an action button.
- Real input: Tab to an offered list action button and press Enter. The probe dispatches a cancelable keydown through the real mounted handler and runs native Enter's click only when keydown has not been canceled. The literal `defaultPrevented:true` proves the native activation is suppressed; no browser-specific timing or synthetic state is needed. Actual browser execution was not performed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-row-enter.mjs
```

Literal output:

```text
{"control":"expand","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"pin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"unpin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":true,"pinnedAfter":true,"pageReads":1,"selected":true}
{"control":"collapse","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"loadMore","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"retry","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
{"control":"reload","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
```

- All instances: the seven entity-row action button kinds above share this handler; all seven were independently exercised. Entity Select and relationship Select are intercepted too, but their action happens to match the row selection and is not an additional failure. Inspector and target-panel action buttons have no row ancestor and avoid the defect. Space activation remains possible, which limits the impact but does not make Enter perform the promised action.
- Decided-list relationship: accepted C3 addressed arrows with actual entity-row focus. This new evidence is Enter with focus on a nested action button, across every list action kind, and does not re-report the fixed arrow reproduction.
