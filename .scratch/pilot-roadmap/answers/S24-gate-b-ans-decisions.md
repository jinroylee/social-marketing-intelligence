# S24 plan-gate decisions, part B (Answerer)

## S24-Q9
DECISION: A
RULE: With no baseline the call runs and the result is a snapshot (codes and counts, no change), the form says that a snapshot costs one call, and an incomparable baseline makes no call.
WHY: The spec says "No baseline yields snapshot only", and the first history point needs it.

## S24-Q10
DECISION: A
RULE: The runtime has no semantic component, and a test proves that the runtime makes no semantic call.
WHY: The spec says the pilot runtime starts no semantic assessment.

## S24-Q11
DECISION: A
RULE: The kind `semantic_shift` is added to the context owner, IR1, IR2, IC1 and the M2 alert view.
WHY: The S24 spec names the context extension, unlike S23.

## S24-Q12
DECISION: A
RULE: The method reuses the installed semantic codes with general texts and adds only `semantic_shift_definition_unconfigured`.
WHY: The same cause keeps the same code, as in S23-Q10.

## S24-Q13
DECISION: A for this ticket
RULE: A budget-blocked claim stays saved, a new request returns it, and the same pair runs again only after a change of the definition or the model configuration.
WHY: One rule for both semantic methods now; a retry after a budget raise must come as one later change for both methods.

## S24-Q14
DECISION: A
RULE: Only assessments that have the window as detection window make its history point.
WHY: One window never gets two different codings on the chart.

## S24-Q15
DECISION: A
RULE: S24 adds one new additive ADR and the evaluation case design as a section of `docs/evaluation.md`, and the named evaluation runs later (S32, S35).
WHY: The joint blind call and the model-coded language are trade-offs that a later reader will question.
