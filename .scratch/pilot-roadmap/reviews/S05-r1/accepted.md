# S05 documents: accepted findings of the focused check (head d7bbe78c)

| ID | Severity | Decision |
| --- | --- | --- |
| S05-RK-docs-1 | MINOR | accepted. S08 says "U1 is no longer a blocker", but the U1 grant covers the S05 caps only |
| S05-RK-docs-2 | MINOR | accepted. `docs/user-guide.md:1603` and `docs/local-review.md:509` contradict the seven successful model requests |
| S05-RK-docs-3 | MINOR | accepted, corrected by the Coordinator in `reviews/S05-probe-results.md` (diagnostic request: about USD 0.001 by calculation) |

Acceptance S05-A01 to S05-A05: met (Validator). Deviation of A02, for the sign-off pack: 11 windows needed more than one activation; each one has its deactivation and the calls stayed in the cap.

New fact for finding 1: on 2026-12-30 the owner approved up to 80 more live Bright Data keyword requests for the S08 corpus (total cap 132). Calls above this cap need a new authorization.

Correction instructions:
1. `source/plan_source.json`: replace the U1 statement of S08. The U1 grant of 2026-12-29 covers the S05 caps only. The user approved up to 80 more Bright Data keyword requests for the corpus on 2026-12-30. Each call above that needs a new authorization by the user. Put S08 back in the U1 "Affects" list. State the 80 requests also in the U1 row, and make "The grant covers no later call" of S05 agree with it. Do not give a count of published corpus posts that can become old: say that the corpus is not complete. Regenerate, and update `S05_SNAPSHOT_CHANGES` in `tests/test_s24_docs.py` with exact texts (full comparison stays).
2. The two model sentences: software tests use simulated connections; in the bounded live probe of 2026-12-29 and 2026-12-30 seven model requests of the product succeeded; live readiness and human model quality are not established. In local-review.md, the page itself still claims no account readiness and no human quality result. Add the two old sentences to the forbidden texts in `tests/test_l1_docs.py`.
