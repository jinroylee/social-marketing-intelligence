DONE
implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b (not pushed; coord/pilot-roadmap not merged)

- Sign-off head (approval parent): c9907d36323108068d39dfd58f07e2c929d9ffd3. Code head 18f63e19: `git diff --quiet 18f63e19 c9907d36 -- src tools docs` is true.
- Branch head: ff9ed87002dd67fd497e1f716b35a22c90849497 = the sign-off head + the report commit (chore(scratch), scratch files only). Worktree clean.
- Approval commit: 0b4bbb8bac40791f45540db193c343e1f51c4475 on the local branch approval/S24-signoff-2026-12-28 (parent c9907d36; adds only tools/check_approvals.json; made with plumbing; not pushed).
- Manifest SHA-256: 8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af (schema_version 1, ticket S24, base_sha b552ca933045fb33e94901b95754d109acc3104d, 32 paths, no wildcards).
- <git-common-dir>: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git
- Trust JSON (add to `approvals` in <git-common-dir>/h1-trust/context.json; the existing entries stay):
  {"approval_commit": "0b4bbb8bac40791f45540db193c343e1f51c4475", "manifest_sha256": "8fdb24e81eb86a50c55bc01d0230225705d8081cc38f75825b9916a6dfdc96af", "decision_id": "S24-signoff-2026-12-28"}
- Report: .scratch/pilot-roadmap/implementor/S24-signoff-prep-report.md (evidence in S24-signoff-prep-evidence/)

Read first:
1. The full pytest run is not green (exit 1). 284 of its 288 problem tests passed in a rerun alone. The other 4 are the known depth10000 tests that also fail at the base. See "Checks".
2. One base check became weaker (T13). The earlier S24 reports said "no assertion becomes weaker"; that is not correct for this line. A new test now carries the lost check.
3. The ticket has two opposite merge instructions. Its first paragraph says "Do NOT merge coord/pilot-roadmap"; its last paragraph says `git merge --ff-only coord/pilot-roadmap`. I did not merge, as in S23.

Guard (base b552ca93, head c9907d36): 90 diagnostics on 32 paths: 53 TEST_CHANGE, 29 ASSERTION_CHANGE, 8 PROTECTED_CHANGE. These are the same 90 lines as the S24-r1corr record. No other rule or path.
Synthetic verification with the final approval commit (clone with its own git-common-dir; the real h1-trust was not touched): no approval exit 1 (90); approval exit 0 (0); revoked exit 1 (90), and the 8 PROTECTED_CHANGE paths are exactly those of the manifest.

Lost checks (step 5): T13 widens the ID grammar (R12) in tests/client/investigation-form-check.mjs for every profile, so the default profile no longer refuses a semantic shift key. New test: tests/client/investigation-form-shift.test.mjs, "S24 AC14, T13: no state of the default profile holds a semantic shift key" (commit c9907d36). It is in this S24 client test file, not in tests/test_s24_*.py, because the lost check is a rule of a JavaScript checker. Mutation proof: on one temporary product mutation the base checker reports R12, the head checker reports nothing and the new test fails; reverted: passes. No product defect. No base assertion is removed or made empty.

Dropped facts (each is a strict "no difference from the S22 base" pin in tests/test_s22_docs.py; the rest of each file is still compared with the S22 base):
- D1 (T21, S24-D6 Q1), src/smi_monitoring/semantic/AGENTS.md. Exact old words: `pinned = ('docs/adr/0021-pinned-local-alert-context.md', 'docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md', 'src/smi_monitoring/alerts/AGENTS.md', 'src/smi_monitoring/semantic/AGENTS.md')` and `assert git('diff', '--name-only', BASE, '--', *pinned) == ''` (the part for this file).
- D2 (T22, S24-D6 Q2), docs/development.md. Exact old words: `for inserted, base_text in (*S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES):` with `assert development == git('show', f'{BASE}:docs/development.md')` (the fact "only the S23 and S27 texts differ").
- D3 (T23, S24-D8), docs/adr/0021-pinned-local-alert-context.md. The same `pinned` assertion as D1 (the part for this file). The constant that T23 pins contains the false ordinal of known issue V1, so a later correction of V1 must change this constant too.

Checks at c9907d36:
- ruff check src tests tools: passed. mypy (16 changed src/tools files, as the types stage): passed (outside the stage: 1 error at tests/test_s24_execution.py:521, there since b3b6ca4c, not changed). lint-imports: 11 kept, 0 broken. check_docs: passed. check_client: passed (4668 keys, 1731 references).
- Recorder --base b552ca93… --label S24-signoff: exit 1 CHECK_FAILED at the guard (90 expected diagnostics; no approval installed), valid true, source_unchanged true. Record: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/c9907d363231-1798420598182296000-3e48621077654352ba1b2bba1104c7c9.json. Run the recorder again after the approval is installed.
- Full pytest (one run, 10:17 to 13:05 KST, through the wrapper): exit 1: 8 failed, 10378 passed, 285 errors (10105 s). 288 different tests in 20 files; S24 changes none of these files.
  - 285 errors and 3 failures (test_e65, test_e108, test_e12_e19): lost database connections (port 6543, "server closed the connection unexpectedly").
  - test_b3_r15: 503 instead of 200 (flaky under load; also fails at the base).
  - 4 depth10000 tests (gf7 x3, r33): AttributeError at src/smi_tasks/plans/__init__.py:230. They fail at the base too on Python 3.13.9; S24 changes no file under src/smi_tasks or src/smi_ingestion.
- Rerun of the 20 files alone (13:06 to 13:35 KST, wrapper): exit 1: 4 failed, 630 passed (1739 s). The 4 failures are the depth10000 tests. test_b3_r15 passed. No test failed only in the rerun. No second full run.
- Node stage (node --test, all tests/client/*.test.mjs): exit 0, 1047 tests, 1047 pass, 0 fail, 0 cancelled, 0 skipped (2835 s, Node v25.2.1).

Files modified: tests/client/investigation-form-shift.test.mjs (one new test; S24 own file, absent at the base); scratch: S24-signoff-prep-report.md and S24-signoff-prep-evidence/. This task changed no product code, tool, protected file or test file that exists at the base.
Process notes: the first synthetic run used a wrong manifest hash (my shell quoting error) and the guard refused it; I corrected the hash and ran it again, and the approval commit did not change. For the mutation proof I changed src/smi_review/static/client/investigation-form.mjs for a short time and restored it. Known issues V1 and V2 stay open.
