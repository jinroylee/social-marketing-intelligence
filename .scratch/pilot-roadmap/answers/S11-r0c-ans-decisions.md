## S11-G15
DECISION: a
RULE: When the capability has changed and the live switch is off at the same time, fail the task as a capability change (terminal), not as a wait.
WHY: The task can never run under its approval, so a wait only delays the same failure.

## S11-G16
DECISION: a
RULE: A hand-edited stored scope fails as "task configuration changed" at the digest check, and "source capability changed" applies only when the installed registry differs from an intact pin.
WHY: The digest is the existing tamper guard, and each error names one real cause.

## S11-G18
DECISION: a
RULE: A live record outside the approved time window keeps its request and cost history, gets no rank and no rank inputs, and appears in the omission list as "outside query scope".
WHY: It was paid for, so its history stays, but it is not a valid candidate.

## S11-G23/G24
DECISION: a
RULE: Each source read uses the same readiness reader as /readiness, with no manifest reads; for fixture routes "configured" means a manifest path is set, and the read states that the file is checked when a task is admitted.
WHY: The facet stays current and consistent with /readiness, and the startup rule holds.

## S11-G25
DECISION: a
RULE: A request with an empty route ID gets the router's existing 404 not_found.
WHY: It matches every other path that matches no route.

## S11-G26
DECISION: a
RULE: Keep the existing "unsupported task route" refusal for profile, oEmbed and web manifests, and use the new "keyword discovery unavailable (supplied-reference route)" refusal only for fixture-json proposals with a publication window.
WHY: Existing public behaviour stays unchanged.
