# S21 round 1 — independent plan gate

Outcome: review may proceed. No item below establishes an implementation defect or overrides a binding decision. The report separates a remaining validation-rule ambiguity, a test-scope ambiguity, and an additional coverage row. None requires reopening G1–G32 or GF1–GF6b.

## Activation and scope

- cwd: `/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree`
- HEAD: `6bb85528747f1508ab888d6d723736630841a583` (matches the pinned SHA).
- `git branch --show-current`: empty (detached HEAD).
- Read: the request, all eight named staged inputs, `REVIEW.md`, and the edge-case catalog. One narrow tracked-schema check confirmed `monitoring_windows` has `UNIQUE (topic_id, window_end)`; therefore duplicate window ends are not reported as a gap.
- No implementation hunt, tests, database access, live providers, other agents' reports, or source writes. The staged full-suite log and check record are evidence supplied by the coordinator; their known results are not findings here.

## Gap table

References below are to `inputs/S21-contract.md` unless stated otherwise. These are contract/test-design observations, not review candidates with severities.

| ID / class | Concrete edge case | Existing requirement and remaining gap | Reachability / routing |
|---|---|---|---|
| PG1 / C8.5, C5.5 | A registered `percent` series returns a complete registered point with `value: null`, `reason: not_assessed`, `bound`, `numerator`, `denominator`, and `measurement_age_seconds` null, `support_ids: []`, and a `not_assessed` comparison. Repeat for unit `posts`. | Definition **Point** and AC7 line 118 require the null representation. AC7 lines 115 and 119 also say a valid point obeys **each** rule, that both counts are integers, and that numerator can be null only for `likes`. Taken literally, the explicit null representation cannot satisfy the count rule. E115 tests null **without** a reason; E116 tests omission, not an explicitly returned, well-formed null point. Add the positive explicit-null row and qualify the numeric-count rule with “with a value.” | The public registration interface admits callbacks that return null observations. A stub through that interface is a contract-test seam, not evidence that an installed producer currently emits this shape. Clarification of validation text; no implementation conclusion. |
| PG2 / C6.12, C8.5 | Open the selected window's evidence and history together. The history entry ends while the evidence entry still has a valid lease and contains the same support UUID. Apply E91's sentinel search. | AC14 and E90 expressly retain the independently leased evidence. E91 says to search **the document** and **the state of the controller as JSON**, with no such support ID anywhere. An unrestricted search would reject the permitted evidence entry. Specify that the negative assertion covers the history panel, its detached nodes and handlers, its reducer, and its own controller entry; separately assert that the evidence keeps its permitted values under E90. | Normal selection opens the independent evidence view. Existing AC14/E90 settle the product behavior; this is a scope correction for the acceptance oracle, not a new request to clear evidence. |
| PG3 / C6.2, C6.4, C8.4 | A registered callback writes a harmless probe row through the supplied moment and then returns a valid point successfully, rather than raising or returning a bad shape. | AC1 already forbids writes other than existing owner reconciliation/purge. AC7/E152 explicitly exercise rollback after failure, including a preceding SQL write, but there is no corresponding success-path row. Add a before/after assertion that the probe row is absent and the valid point is returned (or name a documented refusal if the interface intentionally rejects such a callback). | Fault-injection callback through the same registration seam that E152 authorizes. This is a coverage gap with an existing expected invariant, not an unresolved product rule or a claim that successful callbacks persist writes. |

## Questions of intent

1. **PG1:** Is an explicitly returned null registered point valid for each admitted unit when it has the exact null shape and a permitted reason? Recommended answer: yes; apply the numerator/denominator integer rule only when `value` is non-null. This follows the existing Point definition and AC7's explicit null clause, but avoids making a validator author choose between two literal rules.
2. **PG2:** No new owner decision is needed. AC14/E90 already decide that evidence has an independent lease. Narrow E91's search scope accordingly.
3. **PG3:** No new owner decision is needed to enforce AC1's no-write invariant. The added row should establish the successful-callback path, alongside the existing failure cases.

These questions do not prevent the four review lenses from proceeding. PG1 should be clarified before treating either acceptance or rejection of a well-formed explicit-null callback point as a product defect. PG2 must not be interpreted as authorization to erase independently valid evidence.

## Acceptance criteria not unambiguously testable as written

- **AC7 “obeys each rule” (PG1):** there is no single literal oracle for an explicit null `posts`/`percent` point until the count-rule qualification is stated. Add one positive null-point case per admitted unit, plus the existing malformed-null negative control.
- **E91's universal absence assertion (PG2):** it is testable in an isolated history-only fixture, but it is not a valid universal oracle for a screen with independently valid evidence. Name the governed entry and DOM subtree in the assertion. Keep E90 as the positive control for the other lease.
- **No other inherently unobservable acceptance criterion remains established by this gate.** The earlier gap report's clock, due-run size, coordinate rounding, key-set, check-order, documentation-scope and checker-rule concerns have concrete observable forms in the refreshed contract. They are not re-reported.

## Settled boundaries preserved

The review should use the binding decisions for the 53 reasons, 98 tables, registration signature, newest usable controversy assessment, unreadable pinned settings, first-failure order, cursor frontier, router target-size exception, lease-ending events, unknown-event no-op, attribute exceptions and legacy routes. The known lack of a real browser run and the staged suite/check evidence are already disclosed limits, not fresh plan-gate gaps.
