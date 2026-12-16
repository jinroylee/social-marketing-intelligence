# S15 known issues (CLOSED WITH KNOWN ISSUES under harness v2.1 sections 4.2 and 4.4)

Round 2 findings that are MINOR (evidence in reviews/S15-r2/candidates.md and validator-vote.md):
- S15-R2-C4: damaged values in query, publication and evidence rows give 503 on CR2, CR3 and CR4 (partly pre-existing; needs hand-edited rows; part of the round 1 class C4).
- S15-R2-C5: a damaged non-null `question_removed_at` on a kept question lets deletion and expiry keep the question words (needs hand-edited rows).
- S15-R2-C7: when the cursor conversation of the shown rail page is removed, the rail keeps old rows with no error until a page load.
- S15-R2-C4 to C7 above: see round 2. Also the false conflict message after a lost CC5 or CC2 response with no other tab (S15-G18 stops saves on every conflict).

Round 3 findings that are MINOR (evidence in reviews/S15-r3/candidates.md and validator-vote.md):
- S15-R3-C2: a text put back to the saved text while a CC5 is in flight is not saved.
- S15-R3-C3: a page leave during the "Keep my text" CR2 read is lost (`keepalive` false; outside the accepted class of round 2 C3).
- S15-R3-C4: the CR2 read of a conflict action that finds the thread gone does not clear the conflict.
- S15-R3-C5: a false "another window" head conflict on a quick second send.
- S15-R3-C6: a late delete refusal of thread A clears thread B and its unsent text.
- S15-R3-C7: the code `cost_scope_not_found` has no catalog text.
- S15-R3-C8: a duplicate CC2 receipt always has state `accepted` (the Validator voted NOT REAL: the contract allows it; tally 2 of 3 REAL).
- S15-R3-C10: damaged `selected_support_ids` gives 503 on CR2, CR3 and CR4 (synthetic input; pre-existing line).
- Two siblings of S15-R3-C2 that the extended composer checker finds (no text of another tab is lost): after a lost CC5 response, putting back the saved text leaves the older text as the stored draft; after a lost accepted-CC2 response, putting back the last saved text leaves the stored draft empty while the box holds that text.
- Limits recorded in S15-r3fix-report (the equal-text case was corrected in round 4): when tab B empties its draft between the CR2 read of a load and the CC2, the box keeps the old text with no conflict; no contract row names the order of a load with a send.

Parity check (reviews/S15-parity-check-vote.md; P1 was fixed before the sign-off; these are MINOR):
- S15-P2: fixed notes of the retired pages have no place on the new screens (the budget note, the 4,000-byte limit shown before typing, "reopening never reissues the model call", the no-gap recovery note). The values are in docs/local-review.md.
- S15-P3: the token counts of an answer (input, output, total, cached, reasoning) are not shown; the cost page gives only the weighted total.
- S15-P4 (PRODUCT DECISION, owner): the words of a private question stay readable on `GET /knowledge/results/{id}` for a person who knows the result ID; the page and the agent tool `knowledge.read` have no requester check (pre-existing); S15-G6 names only the single-answer page.
- S15-P5: a second person who reads an old answer sees "The follow-up status cannot be shown now" (AR3 gives `answer_requester_required`); no data is shown.
