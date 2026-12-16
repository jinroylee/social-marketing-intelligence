# S15 known issues (CLOSED WITH KNOWN ISSUES under harness v2.1 sections 4.2 and 4.4)

Round 2 findings that are MINOR (evidence in reviews/S15-r2/candidates.md and validator-vote.md):
- S15-R2-C4: damaged values in query, publication and evidence rows give 503 on CR2, CR3 and CR4 (partly pre-existing; needs hand-edited rows; part of the round 1 class C4).
- S15-R2-C5: a damaged non-null `question_removed_at` on a kept question lets deletion and expiry keep the question words (needs hand-edited rows).
- S15-R2-C7: when the cursor conversation of the shown rail page is removed, the rail keeps old rows with no error until a page load.
