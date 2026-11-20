DONE

Task: S19-r0-ans — S19 plan gate, gap decisions (G1–G19 and 10 not-testable acceptance criteria).
Outcome: succeeded.
Head SHA (control checkout, unchanged by me): 39696296cda3d76e5060b7553b6e014263144156. Review head per the gaps file: 503f88b1d81e34e18cfbbb3ee637b07825fd5519.
Report: .scratch/pilot-roadmap/answers/S19-r0-decisions.md (new file; nothing committed).

## Counts by decision

- Questions of intent: 10 decided — reading (a): 9 (G1, G7, G8, G9, G12, G14, G15, G16, G19); reading (b): 1 (G18).
- Not-testable acceptance criteria: 10 decided — wording changed: 5 (AC10/C12 key set, C12 sample classes, C9 scope, AC9 raise point, AC4/C6 withdrawn); intended verification stated: 5 (AC2/C5, AC13, AC11, R69, AC6).
- Remaining gaps: 9 decided — in scope with a row: 7 (G2, G3, G4, G5, G10, G11, G13); in scope in part: 1 (G6, `next_token: null` only); out of scope: 1 (G17).
- Contract: 17 added rows (R75–R91), 6 changed rows (R42, R43, R49, R61, R62, R69), 5 AC wording changes (AC4, AC7, AC8, AC9, AC10).
- Constraints: 15 added (17–31). Words replaced in constraints 6, 7, 8, 9, 10, 12 and 14; scope or verification stated for 3, 5 and 11.
- Escalations: 0.

## The two explicit rulings

- G18 — "creates no cost rows" governs. The builder does not write `operation_id`; its key set equals `run_due`'s except `operation_id` (AC10, R61, constraint 23).
- G19 — constraint 14 (no HTML view change) governs. Constraint 9 now covers only notification messages and method-document text that the alerts and semantic owners produce. Truthful lower-bound HTML labels belong to S20. R86 requires only that the existing views render a live-page row without error and show its limitations and pinned method.

## Coordinator note on constraint 14 — revised

Accepted. The sentence "New `tests/` files need the exact human guard approval before the green record" is withdrawn from constraint 14 and from plan-gate decision 6. Replacement wording is constraint 31: new test files need no approval; an edit to a file that exists at the base under `tests/` needs exact human approval; the three module AGENTS.md changes are protected-path changes that need the product owner's exact approval. I confirmed the rule in `docs/development.md` (independent additions are permitted; edits to existing tests or helpers and protected files need exact approval). The same wrong sentence is in the contract's Risk flags and should be replaced there.

## Other decisions worth knowing

- G1, G12: the limitation follows the sample class. An `incomplete` window never lists `collection_saturated`; a saturated baseline is rejected before the minimum check and does not claim `baseline_below_minimum`.
- G7, G8, G9: the installed no-call checks come first; `collection_saturated` is stored in the semantic `limitations` at claim time for every assessment of a saturated window, and is the `reason` only for a valid non-crossing.
- G14: the class comes from stored coverage only; a withdrawal after save gives `source_support_unavailable`, not `incomplete`.
- G16: `method_version=None` is unsupported; the constructor raises with no database connection.
- Out of scope: G17 and two of G6's three cases are installed behavior of code that S19 does not change (constraint 30).

## Files modified

- .scratch/pilot-roadmap/answers/S19-r0-decisions.md (new)
- .scratch/pilot-roadmap/dispatch/S19-r0-ans.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool or docs file edited. No database or provider call. No `.env` or credential file opened. No `orca` command run. Nothing committed.
