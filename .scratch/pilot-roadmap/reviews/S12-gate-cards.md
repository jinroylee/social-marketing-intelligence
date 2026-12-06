# S12 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S12: "Complete brief to saved recommendation and explicit regeneration". It adds the public /api/v1 commands and reads for the campaign journey, a C1 screen, and retires the old English-only forms. A recommendation is saved only after a separate human confirmation.

## S12-Q1 — What do we retire, and what happens to the frozen-dataset comparison form?
The old page `GET /campaigns/{id}` also has a form that compares against a frozen dataset. The spec composes only the "current knowledge base" comparison. The spec says the old journey forms are retired.
(a) Retire the current-KB journey routes. Keep the frozen-dataset form on a small old page; its result opens the new comparison screen.
(b) Add the frozen-dataset comparison to the new command and retire every old route.
(c) Retire nothing now.
Proposal: (a).

## S12-Q2 — Error detail for a refused command
(a) Add a `reason` key to the error envelope with a closed list of campaign codes. The shared code registry does not change.
(b) Add new API error codes to the protected registry.
(c) Generic codes only; the screen cannot say why a step failed.
Proposal: (a).

## S12-Q3 — Size bounds on brief text at the API
Today nothing is bounded, so an exact brief read can exceed 1 MiB.
(a) Objective, target market and each context value: 2,000 code points. Original input: 20,000. A criterion label or value: 500. At most 50 criteria, 50 products, 10 platforms, 100 known accounts.
(b) Other values.
(c) No bound.
Proposal: (a).

## S12-Q4 — History reads
The spec says "public paginated history only where needed".
(a) New paged reads for brief history and shortlist history (1 to 50, default 20). The S10 overview stays as it is.
(b) Also cap the S10 overview lists.
(c) No paged reads.
Proposal: (a).

## S12-Q5 — Link after an interrupted admission
A failure after the shortlist is saved can leave no admission record. The contract names this state `not_recorded`.
(a) A dedicated route on the shortlist ID to retry the admission.
(b) Resend the same save command only (not possible after a restart).
Proposal: (a).

## S12-Q6 — Meaning of "withdrawal of an unselected model input"
(a) A comparison candidate that is an actual input of the result (coverage or ranking) but is not in the selection. Its withdrawal makes coverage and the ranking assessment unavailable or `review_required`. The selected items stay unchanged.
(b) Another meaning.
Proposal: (a); it follows "All actual inputs influence a model result, including unselected findings."

## S12-Q7 — Agent tools
The spec says tools may request a recommendation under configured automation authority but cannot confirm human review.
(a) S12 adds no tool. The rule "confirmation is human only" is asserted; tools stay with S14 and S15.
(b) S12 adds a recommend tool.
Proposal: (a).

## S12-Q8 — Method choice (`deterministic` or `ranked`)
(a) The human chooses per request, as the two old buttons do.
(b) A server setting chooses.
Proposal: (a).

## S12-Q9 — Text cut in governed reads
(a) 500 code points, and 2,000 in source-free reads.
(b) The S10 values (2,000 in detail reads) with evidence-list truncation.
Proposal: (a).

## S12-Q10 — Confirmation of a recommendation
(a) `payload.confirmed` on the save command, as the old draft and confirm actions do.
(b) A separate confirm route.
Proposal: (a).
