# S24 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S24: "Detect provisional semantic shifts with a comparable baseline". A marketer inspects a provisional semantic/sentiment shift and a possible controversy without confusing either with verified public opinion. A baseline-aware semantic coding and change method is added next to the installed no-baseline controversy method; it uses a model call with an independent validator. Already decided: protected-file and existing-test edits that the contract lists are allowed by the coordinator. Answer each question with the letter and one line of reason; say if you want another option.

## S24-Q9 — No baseline
- A. The call runs, and the result is a snapshot: codes and counts with no change.
- B. No call. The result says only that the baseline is missing.

Recommendation: A. The spec says "No baseline yields snapshot only", and the first history point needs it. The form says that a snapshot costs one call. An incomparable baseline makes no call.

## S24-Q10 — Runtime component
- A. No component. A test proves that the runtime makes no semantic call.
- B. A registered component that always refuses.

Recommendation: A. The spec says that the pilot runtime starts no semantic assessment. The closed list then needs no extension, and this sentence of the spec has nothing to change.

## S24-Q11 — Investigation of a shift alert (M2)
- A. Add the kind `semantic_shift` to the context owner, IR1, IR2, IC1 and the alert view. It changes one CHECK and the M2 client.
- B. Keep M2 at two methods and link the notification to the M1 detail view, as S23-Q8 did. It is smaller by about 200 lines (a guess). The spec sentence "Extend context" is then not met.

Recommendation: A, because the S24 spec names the context extension.

## S24-Q12 — Error codes
- A. Reuse the installed semantic codes, make their texts general, and add only `semantic_shift_definition_unconfigured`.
- B. Add five new codes for this method. The texts are more exact, and `M1_REASONS` and `M2_REASONS` grow.

Recommendation: A, as S23-Q10.

## S24-Q13 — A pair that was blocked by the budget
- A. The saved claim stays, and a new request returns it. The same pair can run again only after a change of the definition or the model configuration. This is the installed rule.
- B. A claim that is `blocked` before any dispatch can be tried again with a new request.

Recommendation: A for this ticket, because it is one rule for both semantic methods. It has a real cost for the marketer: a pair that was refused once for its budget cannot be assessed after the budget is raised. If this is not acceptable, B needs a rule for a second operation of one assessment.

## S24-Q14 — Which assessments make the history point
- A. Only assessments with the window as detection window.
- B. Also assessments with the window as baseline. The chart fills faster, and one window can then get two different codings.

Recommendation: A.

## S24-Q15 — ADR and evaluation cases
- A. One new additive ADR, and the case design as a section of `docs/evaluation.md`. The named evaluation runs later (S32, S35).
- B. An amendment of ADR 0020, and no case design in this ticket.

Recommendation: A. The joint blind call and the model-coded language are trade-offs that a later reader will question. The spec names the case design as a decision to chart.
