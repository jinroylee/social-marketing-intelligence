# S19 round 1 — intent decision

Counts: one item decided, in scope as a documentation change; one sentence replaced in three roadmap files; one added contract row (R92); one neutral constraint (32); zero escalations; no earlier decision revised. Intent only: this is not a correctness or severity vote.

## C3

### DECISION: change the roadmap files

The three instances change so that they agree with the built behavior and with plan-gate decisions Q1 and Q2. The spec requirement does not change: product enablement still waits for an accepted W02. Only the one sentence changes. The sentence "Live-page method versions are enabled only under an accepted W02" (`plan.json:1040` and the spec's prerequisites line) is true and stays.

Scope of the change:

- Edit the sentence in `implementation-roadmap/source/plan_source.json`, which is the roadmap's only editable source. The two rendered files (`implementation-roadmap/plan.json` and `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`) carry the same sentence as the generator writes it.
- Nothing else under `implementation-roadmap/` changes: not the S19 Status line, not another spec, not the W02 decision file beyond the draft section that S19 already adds.
- If regeneration changes any other rendered content, that content stays out of this correction and is reported to the coordinator.

### Exact replacement wording (the same for all three instances)

Replace

> The live-page versions are registered only when W02 is accepted; installed v1 behavior is unchanged.

with

> The live-page versions exist in the owners and are selectable only by a trusted constructor argument; no product composition, configuration, CLI or HTTP path selects them, and product enablement waits for an accepted W02. Installed v1 behavior is unchanged.

Instances:

| File | Place | Form |
|---|---|---|
| `implementation-roadmap/source/plan_source.json` | S19 `interface` value (line 1675) | inside the JSON string; the two sentences before it stay |
| `implementation-roadmap/plan.json` | S19 `interface` value (line 1057) | the same JSON string as the source |
| `implementation-roadmap/specs/19-monitoring-depth-and-timing.md` | section "Owners, interfaces and data shapes" (line 35) | the same text as the paragraph |

### Contract row (ready to paste)

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R92 | C4.1 doc | `git grep -n "registered only when W02" -- implementation-roadmap`; then the S19 `interface` text in `source/plan_source.json`, `plan.json` and `specs/19-monitoring-depth-and-timing.md` | no match for the old sentence; all three contain exactly `The live-page versions exist in the owners and are selectable only by a trusted constructor argument; no product composition, configuration, CLI or HTTP path selects them, and product enablement waits for an accepted W02. Installed v1 behavior is unchanged.`; the sentence `Live-page method versions are enabled only under an accepted W02.` is unchanged; no other content under `implementation-roadmap/` differs from the pre-correction head, except the W02 draft section that S19 already added | AC9, AC13 |

### CONSTRAINT (neutral)

32. The S19 `interface` text in `implementation-roadmap/source/plan_source.json`, `implementation-roadmap/plan.json` and `implementation-roadmap/specs/19-monitoring-depth-and-timing.md` states that the live-page versions exist in the owners, are selectable only by a trusted constructor argument, are selected by no product composition, configuration, CLI or HTTP path, and that product enablement waits for an accepted W02. The sentence "registered only when W02 is accepted" is absent. The edit is made in `plan_source.json`, and the two rendered files carry the same sentence. The sentence "Live-page method versions are enabled only under an accepted W02" is unchanged. No other roadmap content changes in this correction; other changes that regeneration produces are left out and reported.

### Rationale

The old sentence can be read in two ways, and the plan gate had to settle which one applies (Q2). The gate chose "no product path selects them", and constraint 1 and AC9 fix that reading. The roadmap sentence still supports the other reading, that the versions do not exist in code while W02 is open. That reading is now false: both versions are in the owners' accepted values.

The cost of leaving it is carried by later tickets. S20, S21, S23 and S24 are blocked on S19 and consume its live-page rule; their planners read this section of the S19 spec. The same question would come back at each of those plan gates, and a planner could conclude that live-page outcomes cannot be produced for tests before W02. One sentence removes that.

The change is small on purpose. It restates an approved decision in the spec's own place, it changes no requirement, and it rides in the correction that is already being made. The source file is edited because the roadmap README names it as the only file to edit and says that regeneration overwrites the rendered files; a hand edit to a rendered file alone would be lost at the next regeneration. The Status line and other specs are left to the normal close process, so the correction does not grow.

### ESCALATE: none

No spec requirement changes. W02 stays an open human decision. No tests were run, no file other than this answer file and the completion file was written, and the hunt and vote files in `reviews/S19-r1/` were not opened.
