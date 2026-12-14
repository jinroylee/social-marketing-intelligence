# S14 known issues (CLOSED WITH KNOWN ISSUES under harness v2.1 sections 4.2 and 4.4)

All are MINOR. Round 2 (reviews/S14-r2/candidates.md has the reproductions):
- S14-R2-C1: the synthetic-choice pre-check of a tool command can answer before the saved-request conflict (part of the round 1 class C4).
- S14-R2-C2: a damaged raw stored time still makes some S14 journey reads unavailable (part of the round 1 class C7, C8, C10; needs hand-edited rows).
- S14-R2-C3: the intact gate is still broader than the executable admission rules for some hand-edited values (part of the round 1 class C11; synthetic only).
- S14-R2-C4: docs/tasks.md (near line 492) still says that the approval POST creates a task.
- S14-R2-C5: docs/client-review-checklist.md (lines 46 and 47) asks for two outcomes that the A1 screen cannot show.

Recorded outside S14: the S12 R5 `_own_request` pre-check has a two-campaign race (the same shape as S14 round 1 C1).

Parity check before the sign-off pack (reviews/S14-parity-check-vote.md; MINOR, new in S14):
- S14-PC-F1: an interrupted journey save cannot be resumed from the new screen after a reload. The old retry form kept the request identity; the pending note asks the user to send the scope again, and that saves a second journey while the first stays pending.
- S14-PC-F2: the answer page labels an approved but unsubmitted journey "Awaiting exact proposal approval".
- S14-PC-F3: the answer link of the scope review drops `?include_synthetic=yes` for a synthetic journey, so the answer page gives 422.
- S14-PC-F4: the new proposal list has no link to `/proposals/new`.
(S14-PC-F5, weak edited test assertions, is corrected in the sign-off preparation, together with four more weak lines that the Implementor flagged.)
