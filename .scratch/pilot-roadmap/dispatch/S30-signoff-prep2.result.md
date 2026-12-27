DONE

S30-signoff-prep2, IMPLEMENTOR (Claude Code, claude-opus-5-6, first writer). Outcome: the S30 approval request is ready for the human decision. No approval is installed. The real trust store was not opened.

- Sign-off code head: `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Branch head with the report: `944f68e8db24fe9bbc6729a5384c13d0bb785e80` (differs only in `.scratch`). Branch `integration/pilot-roadmap`, not pushed. Worktree clean.
- Guard base: `abd984c62c624a011584f69b9d28534042027945`.
- Approval commit: `a6551fc0083f11d9e3facbcbd278414cc15ce6bd` on the local branch `approval/S30-signoff-2026-12-26`, parent `4e1fd3027f19a5752535dc59ecb6999ec661068b`, adds only `tools/check_approvals.json`.
- Manifest SHA-256: `2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4` (13 exact paths; 8 PROTECTED_CHANGE, 6 TEST_CHANGE, 12 ASSERTION_CHANGE; all S30).
- Synthetic verification with this commit: exit 1 without the approval, exit 0 with it, exit 1 after revocation (exactly the 13 manifest paths).
- Trust entry for `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json` (the existing entries stay):

```json
{"approval_commit": "a6551fc0083f11d9e3facbcbd278414cc15ce6bd", "manifest_sha256": "2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4", "decision_id": "S30-signoff-2026-12-26"}
```

- Report: `.scratch/pilot-roadmap/implementor/S30-signoff-prep-report.md`. Evidence: `.scratch/pilot-roadmap/implementor/S30-signoff-prep-evidence/`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4e1fd3027f19-1798245389929778000-3f4e912152a046a6b9b2e733bf86cd26.json` (exit 1 at the guard, as expected before the approval: 26 findings).
- Files modified: only the report and its evidence. No product code and no test changed in this ticket.

## Counts

- Full serial pytest, one run (`implementor-20261226093700-91836`): **exit 1**, 8528 passed, 9 failed, 50 errors.
  - 7 failures: the known Python 3.14 tests, not S30.
  - 50 errors: database connection drops on port 6543. The other 2 failures: 503 answers (`test_e13` in test_discovery_rows.py, `test_b3_r15` in test_decisions_regeneration.py).
- First rerun of the 7 files (`implementor-20261226114641-21777`): **exit 1**, 87 passed, 2 failed, 56 errors. Drops again, and one time race in `test_e70` of test_discovery_rows.py (it passed in the full run and in the second rerun).
- Second rerun without `test_b3_r15` (`implementor-20261226115726-30220`): exit 0, 143 passed.
- `test_b3_r15` alone, three times: **1 pass (257 s), 2 failures**.
- Node: 853 passed, 0 failed, 0 skipped. I ran it as three parts at the same time.
- ruff, mypy (src and tools), lint-imports, check_docs, check_client: passed. mypy on the changed test files, outside the scope of tools/check.py: 3 known errors.

## Read before the sign-off

1. Three old checks became weaker and one became empty in `test_monitoring_planning.py` and `test_decisions_retirement.py`. New tests in `tests/test_s30_signoff_checks.py` hold all four. Five mutations make them fail.
2. Dropped fact D1 (contract row P60): `"decision_note_support_unavailable" in html`. The screen shows the sentence for the reason; the raw code is only in `error.reason`.
3. Known issues 1 to 5 stay open.
4. `test_b3_r15` is unreliable, and S30 did not cause it. The command under test reads each of 10,000 interpretations alone. The number of statements at the base and at the head is equal (measured at 250, 500 and 1,000 rows, not at 10,000). I infer that it causes part of the connection drops. It needs its own ticket.
5. The old approval commit `f442d632` is on `approval/S30-signoff-2026-12-25`, not on the `2026-12-26` branch as the ticket says. Do not install it.
