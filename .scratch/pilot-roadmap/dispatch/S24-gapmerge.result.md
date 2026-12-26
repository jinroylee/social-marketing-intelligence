QUESTION
S24-gapmerge. The merge is complete and committed. Two points need a decision: Q1 (S24-G16 does not match the composed pilot) and Q2 (four more existing-test entries need approval).

Writer: implementor, branch integration/pilot-roadmap. Nothing merged, nothing pushed. Scratch files only: no product code, test or tools/ change. No test suite and no database command ran. The S24 implementation did not start.
Head: 01186de5e5fe21c074580dd7d22db9338f6d979e (git status clean). Commit "chore(scratch): S24 contract with the plan-gate and gap decisions merged". Parent: 944f68e8.

Files modified:
- .scratch/pilot-roadmap/contracts/S24-contract.md
- .scratch/pilot-roadmap/implementor/S24-plan-notes.md (new section 11 "Gap merge")
- copied from coord: reviews/S24-constraints.md, reviews/S24-contract-gaps.md, answers/S24-g1a-ans-decisions.md, S24-g1b-ans-decisions.md, S24-gate-a-ans-decisions.md, S24-gate-b-ans-decisions.md

Counts: 18 ACs, 155 rows (113 before). E114 to E150 are G1 to G37, one row for each gap. E151 to E155 are five more rows. 17 test entries: T1 to T13 unchanged, T14 to T17 new. The 18 items that could not be tested as written are fixed. The 30 constraint lines are in the contract. For S24-G16, the contract also states the composed pilot case (Q1).

## Q1 - S24-G16 and the composed simulated pilot

The decision says: with FixtureResponsesTransport, MR2 offers the action and each submit ends transport_uncertain, "as the controversy method does". I ran both compositions with no database connection:
- ReviewApp built directly with the route and this transport: model_ready is true. The decision is correct here.
- compose() with the simulated model (the pilot): model_ready is false, model_route_unavailable. composition.py:141 passes semantic_model_enabled false, and app.py:94 then removes the route. The controversy method is not offered there today.

Options:
- (a) The decision applies to an owner that has the route. The composed pilot stays as installed: no action, MC8 gives 503 model_route_unavailable. The documents state both cases. No installed behaviour changes.
- (b) compose() gives the route to both semantic methods in simulated mode. The action is then offered, and each submit can only fail and hold a liability. It changes the installed controversy behaviour (against AC17) and docs/development.md:327.
- (c) Only the shift method gets the route in simulated mode. It breaks the one readiness rule of both methods.
Recommendation: (a). The contract already has this text (AC5 "Fixture transport", row E129).

## Q2 - Existing-test entries that S24-Q0 does not cover

S24-Q0 approves T1 to T13 as listed. The trace found more pins that must change. Each edit replaces a count or adds one list value, and no assertion becomes weaker. "Before" is the value that S23 leaves.
- T14 installed tables 101 to 104: test_conversation_docs.py:41, test_graph_pages.py:1268, test_s20_docs.py:138, test_s21_docs.py:96, test_s22_docs.py:103
- T15 M1 routes 16 to 17: test_s20_docs.py:127
- T16 status counts [6, 19, 19, 9] to [6, 19, 19, 10]: test_s20_monitoring_limits.py:190
- T17 one new heading in the exact heading list of docs/monitoring.md: test_s19_regression_docs.py:25

Options:
- (a) Approve T14 to T17 under the rule of S24-Q0 (each edit listed at sign-off prep).
- (b) Do not approve. T14 to T16 then fail for any S24 build. T17 can be avoided only if the shift text goes under an installed heading.
Recommendation: (a).

## For the coordinator (no answer needed)

- S23 reaches the pins of T14 to T17 first, and the T table of its contract does not list them.
- test_s19_live_volume.py:449 lets the text live-page-v1 occur only in alerts/ and semantic/. S24 avoids an edit (both literals go in semantic/codes.py). The engagement/ package of S23 will fail this test unless it does the same or gets an approved edit.
- S24-G32 names database time. The recent owner decides expiry by its own Python clock, so row E145 moves that clock.
- docs/costs.md will state max_output_tokens 4,000 as the minimum for 40 captures. This is an estimate, not a measurement. The response bound of 200,000 bytes comes from a computed worst case of 175,212 bytes.
- S26 code is in this tree, although the ticket says that it is not.
