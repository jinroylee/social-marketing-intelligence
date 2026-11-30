# S11 decided points (do not re-report unless you bring new evidence; say what)

Binding decisions: see S11-constraints.md (S11-L, S11-Q1..Q9, S11-Q5b, S11-G*, S11-GATE-P1..P4, S11-HG1..HG9).

## Known limits (recorded; no fix in S11)
- KL1 (S11-HG3): a number with more digits than the integer-string limit (for example 5,000 digits) anywhere in a stored observation's `coverage`, including `coverage.discovery.rank_inputs`, makes `AcquisitionTasks.read` raise. The cause is the pre-S11 `IngestedEvidence.read` path that the discovery history read calls. `IngestedEvidence.rank_inputs` itself does not raise (R34).
- KL2 (S11-HG9): a tiktok-web result is not retained under its installed policy, so it never makes a knowledge-graph entity; R66's graph check covers the retaining routes only.

## Expected guard result
- The records stop at the guard stage with exactly 9 diagnostics: 8 PROTECTED_CHANGE for the contract's protected-change list (src/smi_ingestion/AGENTS.md, src/smi_ingestion/adapters/AGENTS.md, src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md, src/smi_review/api/AGENTS.md, src/smi_review/configuration/AGENTS.md, src/smi_tasks/AGENTS.md, src/smi_tasks/discovery/AGENTS.md, src/smi_tasks/schedules/AGENTS.md) and 1 TEST_CHANGE at tests/test_runtime_health.py:250 (the contract's existing-test edit list: 'source_capability_changed' added to the task_codes set). These need the owner's sign-off at close; they are not findings. Any other guard diagnostic is a finding.

## Run notes
- One full serial run before gate fix 2 had one failure in tests/test_ranked_recommendations.py (`transport_uncertain` vs `invalid`, code S11 does not change); the file passed 43/43 when rerun, and the final full run at 5781c1e had 0 failures. Report it only with new evidence that S11 causes it.
