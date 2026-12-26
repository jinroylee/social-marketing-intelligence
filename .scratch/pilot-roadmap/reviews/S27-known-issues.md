# S27 known issues (MINOR, left open at close)

## F1 — the execution path still accepts a saved support reference that the read calls unreadable (MINOR, synthetic input; also in the code before the corrections)
- Source: focused Validator check of the round 1 corrections (reviews/S27-r1check/validator-vote.md).
- Where: `src/smi_tasks/plans/__init__.py` `_permitted_control` (basis of a selected step) and `_earlier` (`publication_support` of an earlier task). Both take a list that `store.references` accepts; then `SupportReference` or `IngestedEvidence.read` raises.
- Effect: a selected step with such a basis stops with `primary_source_failure` in place of `source_support_unavailable`; a damaged earlier task with the same target makes a new task end `failed`. No profile request is made; the broad evidence still publishes.
- Why open: only an SQL edit makes the input (an unknown assertion ID, no ID or a repeated ID in a saved reference); no product path writes it. The class rule of round 1 names the read and admission paths.
- Decision S27-D7 (coordinator): known issue, not fixed in S27.
