QUESTION
S27-gapmerge. The merge is complete and committed. Three points need a decision: GM1 (four test edits outside T1 to T13), GM2 (support of an unfinished earlier task) and GM3 (the broad step of an imported legacy document). The contract holds the recommended option of each and marks it as open.

Writer: implementor, branch integration/pilot-roadmap. Nothing merged, nothing pushed. Scratch files only: no product code, test or tools/ change. No test suite and no database command ran. The S27 implementation did not start.
Head: 2f598bf80b807cba5cd3233719a988787ff4701a (git status clean). Commit "chore(scratch): S27 contract with the plan-gate and gap decisions merged". Parent: ec91f302.

Files modified:
- .scratch/pilot-roadmap/contracts/S27-contract.md
- .scratch/pilot-roadmap/implementor/S27-plan-notes.md (new section 12 "Gap merge")
- copied from coord with no change: reviews/S27-constraints.md, reviews/S27-contract-gaps.md, answers/S27-g1a-ans-decisions.md, S27-g1b-ans-decisions.md, S27-gate-a-ans-decisions.md, S27-gate-b-ans-decisions.md

Counts: 18 ACs, 223 rows (154 before; E155 to E223 are new). Each gap G1 to G42 is named in at least one row. 7 parity rows. 16 entries of existing tests (T1 to T13, and T14 to T16 new). The 13 ACs that could not be tested as written are fixed. The 19 unlisted tests and checks are in the contract: most in a new table "stay unchanged", the others in T1 to T8 and T16.
Check: a script confirmed that the row numbers have no hole, each AC has a row, each reference exists and each gap has a row.

## GM1 - test edits outside T1 to T13

S27-G27 puts invalid_discovery_checkpoint in TASK_FAILURE_CODES. That set is a part of STORED_REASONS, so pinned tests change. S27-Q0 approves only T1 to T13 as listed.
- T14 tests/test_runtime_health.py:251-261: the literal set gets one code. The equality stays.
- T15 tests/test_s26_client_display.py:195,197,198: digests, and counts 211, 422 and 472 after S23.
- T8 tests/client/tasks.test.mjs:28: the list CODES gets one code.
- T16 tests/test_discovery_display.py:232-233: a comment only.
Options: (a) approve the four edits; (b) do not register the code, which reverses S27-G27.
Recommendation: (a). No assertion becomes weaker.

## GM2 - does support of an unfinished earlier task stop the detail step?

S27-G18 counts this support in avoidance.unavailable. It does not say if the step stops. The installed rule stops the step with source_support_unavailable for each unavailable earlier member.
Options: (a) it is counted and not reused, and the step continues; only a member that the support owner denies stops the step. (b) It stops the step.
Recommendation: (a). With (b), one failed earlier task blocks each later fill of the same profile, with no end. (a) agrees with S27-G21. Its cost is one more paid request in this case.

## GM3 - the broad step of an imported legacy document

S27-G15 imports the broad step as completed for each document. The installed worker writes the document stopped / profile_target_not_approved before the broad collection.
Options: (a) import completed only when the broad input is complete, else import selected; (b) import completed for each document.
Recommendation: (a). With (b), a waiting scheduled task with this document has no open step, so its broad collection never runs. (a) is an exception to the text of S27-G15.

## Facts from the code check

- S27-G1: the not_before check is inside require_available at this time. It moves to a separate method, so that check_checkpoint can come before it.
- S27-G29: ActorContext accepts human and automation only. "Any workspace actor" is these two. The kind agent gets workspace_access_denied.
- G14: a purge removes the state of the nickname assertion. The step thus saves a source-free field_state when the response returns. The task of this case still ends failed with publication_support_unavailable, as at the base.
- G41: pyproject.toml does not change. A new test checks that schedules/ does not import smi_tasks.plans.
- G34: --limit takes 1 to 10,000. Each other value gives exit code 2.
- The recorded fixtures of AC10 must be written with the base code before the first product edit.
