IMPLEMENTOR TASK — {T} correction round {R}. Use /poteto-mode.
Fix ONLY the accepted findings in harness/state/reviews/{T}-r{R}/accepted.md (each has a correction instruction; product decisions there are binding). Nothing else changes.
For each accepted finding: first commit a regression test that fails on the current head (commit message "test({T}): failing regression for <ID>"; run it and keep the failing output in your report), then commit the fix ("fix({T}): <ID> ..."). A finding may cover several instances; the test must cover all of them.
If a finding cannot be fixed without breaking the spec or the contract, return SPEC CONFLICT (a result file whose first line starts with "SPEC CONFLICT: <ID> ...").
If you think a finding is wrong, still do not change other behaviour; state it in the report under "Response: wrong|intentional|no effect" with evidence.
Then run `python3 harness/tools/check_record.py --label {T}-r{R}-fix` and wait. Write harness/state/implementor/{T}-r{R}-fix-report.md (per finding: test commit, fix commit, failing-then-passing output, response fixed|wrong|intentional|no effect) and the NEUTRAL harness/state/reviews/{T}-r{R}-fix-summary.md (what changed, no reasoning).
Result: DONE with head SHA and check record exit code.
