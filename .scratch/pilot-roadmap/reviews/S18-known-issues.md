# S18 known issues (harness v2.1 sections 4.2 and 4.4: accepted MINOR findings, not corrected)

Round 2 findings that are MINOR (evidence in reviews/S18-r2/candidates.md and validator-vote.md):
- S18-R2-C6: a relationship whose endpoint is not held can still count against the 2,000 held relationship ID cap in a stress case (synthetic fixture; the contract says a held relationship ID needs two held endpoints).
Round 3 findings that are MINOR (evidence in reviews/S18-r3/):
- S18-R3-C2: at the client cap, admission follows the membership-ID order of a page, not the page order (synthetic input).
- S18-R3-C3: an uncut Reload keeps an obsolete held-ID bound and can hide Load more (synthetic input).
- S18-R3-C4: the installed promotion attribute reason has no graph catalog coverage (registry drift).
- S18-R3-C5: the documentation of blank filters overstates the saved-default behaviour.
- S18-R3-P3 (parity check V3): no "partial view" note for a hop bound (P30).
- S18-R3-P4 (parity check V4): the relationship heading of the inspector names more hops than the list holds (P36).
- S18-R3-P5 (parity check V5): the predicate filter needs codes that the screen does not show (P50, P51).
  (P3 to P5 had one Validator report and no blind votes; they stay known issues because they are MINOR. The parity finding V6, assertions that cannot fail in tests/test_graph.py, is corrected by the coordinator decision in S18-r3fix: it touches an owner check.)
- S18-R3CHK-V2 (focused check after round 3): the R10 frontier count of the model checker uses the reducer's own replay metadata, so a narrow mutation (drop a policy page's metadata only while another target is pending) survives depth 10; the unit test catches it, the product is correct.

Known limits (not findings):
- A damaged stored `queried_at` or `created_at` in the knowledge graph owner read (`KnowledgeGraph.read`, the page route) still gives a 503 for that read. This is S17 behaviour before S18 (PRE-EXISTING); S18 fixed the GR1 header. Round 2 candidate C5 was rejected by 2 of 3 votes for this reason.
