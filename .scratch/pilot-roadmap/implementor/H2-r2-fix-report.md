# H2 correction round 2 report

H2 supplies three managed role assignments with reader isolation and distinct-database verification. This dispatch corrects only the eight accepted round-2 findings and their binding product decisions. It does not activate managed callers, provision databases, install approval or close H2.

Entry SHA is 521537768943f5a435069a042d88f373823d799a. Contract rows R131–R133 were copied verbatim from answers/H2-r2-decisions.md in a1c02c5 before correction. The branch remains integration/pilot-roadmap and is never pushed. There are eight distinct items, one MAJOR and seven MINOR. Round-2 IDs are used throughout.

Sequence Work into Verifiable Units shaped the commit order. Each finding has committed current-head failure evidence before its fix. Model the Domain kept credential recognition and vote grammar with their existing owners; writer link resolution consumes Git metadata plus the source location. Test Behavior, Not Implementation shaped state/registration/output assertions. Prove It Works requires the final clean-tree product record rather than treating unit results as real acceptance.

Throughput checkpoint. C1–C8 scoped red/green units are complete at product head 333726c86244edb45886918e8f96990ef794935c. All standalone H2/H1/Node/product-scope static checks passed. The clean-tree product recorder completed with exactly the pending protected approvals. Final report/result publication remains. All checks run sequentially; no helper agents are used.

## Per-finding evidence

Regression functions below live in tests/test_role_worktrees_round2.py unless an earlier control is named. Per-finding logs retain full pytest summaries, including intentional focused selection counts. Final standalone suites run without selection or early stop.

### C1

Response: fixed. Recognize non-leading password assignments at argv/absolute/required/optional boundaries. Preserve finite URI spellings and literal bracketed test IDs; allow the no-password flag.

Tests: password_assignments_after_other_fields_refuse_before_launch, C1_ordinary_argument_controls.

- b53946594eb9bf628eb018824e313d093a9ff42b test(H2): failing regression for C1
- d2f6f9a9af0446544d52d49ebd8923b88839ddbf test(H2): C1 preserve raw URI spelling at path boundary
- ce6b1abb1e72522136adc38042ea95fa0f655435 fix(H2): C1 screen non-leading password assignments

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C1-failing.log. Exit 1.

```text
30 failed, 43 passed in 11.37s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'password_assignments or ordinary_argument or credential_token or safe_argument' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C1-passing.log. Exit 0.

```text
89 passed, 187 deselected in 14.53s
```

### C2

Response: fixed. Return and persist fixed child/signal statuses with unchanged origin and numeric codes.

Tests: child_and_signal_results_include_status, C2_launch_failure_and_refusal_status_controls.

- 4c3d5d95d5fc19547bcb8346b05060109cc020aa test(H2): failing regression for C2
- cae25b430bd47e57b080043116b68927aaea82d4 fix(H2): C2 include explicit child and signal statuses

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'child_and_signal or C2_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C2-failing.log. Exit 1.

```text
5 failed, 1 passed, 73 deselected in 5.33s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'child_and_signal or C2_launch or C21_execution' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C2-passing.log. Exit 0.

```text
9 passed, 273 deselected in 7.27s
```

### C3

Response: fixed. Resolve tracked writer links in Git metadata against the proposed or existing source. Refuse links into the reserved holdout before checkout/refresh and during status validation; preserve safe writer links, tracked secret-file behavior and historical-root exclusions.

Tests: writer_holdout_links_refuse_before_checkout, C3_writer_public_links_and_status_validation.

- ed4ed6787fa892d657bd3787ff46ff1ff1b032dd test(H2): failing regression for C3
- 97c61fb611f6c425aed0816cd947f0d818c481a5 fix(H2): C3 refuse writer links into the reserved holdout

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'writer_holdout or C3_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C3-failing.log. Exit 1.

```text
17 failed, 79 deselected in 9.18s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'writer_holdout or C3_writer or writer_secret or historical_holdout or writer_refresh_excluded' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C3-passing.log. Exit 0.

```text
25 passed, 274 deselected in 12.68s
```

### C4

Response: fixed. Check absent assignment before mutating admission, retaining the locked recheck. Cover every role and initialized/uninitialized layouts.

Tests: absent_refresh_preserves_layout_entries_and_modes.

- 12281ae4818fb036596ce192f32def742be865a8 test(H2): failing regression for C4
- 158fbec7a75a8c44ac41b1bcd03a5aa8218bcb5a fix(H2): C4 refuse absent refresh before admission

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'absent_refresh' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C4-failing.log. Exit 1.

```text
6 failed, 96 deselected in 2.20s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'absent_refresh or absent_run_and_remove' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C4-passing.log. Exit 0.

```text
18 passed, 287 deselected in 5.78s
```

### C5

Response: fixed. Refuse unsupported Git names and included durable-document encodings deterministically. Classify signature/preparation failures and remove only the owned unpublished checkout after partial preparation; preserve the previous ready assignment. Excluded blobs remain unread.

Tests: non_utf8_git_path_refuses_without_orphan, non_utf8_document_refuses_cleanly, C5_preparation_encoding_failure_cleans_registration, C5_supported_unicode_and_excluded_blob_controls.

- 2e4e79e3e68b701b01321405cc534cf4d83ff958 test(H2): failing regression for C5
- fa776b8ac03f99839e5ec21e5656a4aa9edbacf1 fix(H2): C5 classify unsupported encodings and clean owned preparation

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'non_utf8 or C5_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C5-failing.log. Exit 1.

```text
18 failed, 102 deselected in 9.35s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'non_utf8 or C5_ or excluded_doc_target' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C5-passing.log. Exit 0.

```text
24 passed, 299 deselected in 14.02s
```

### C6

Response: fixed. Keep the intended ENAMETOOLONG exit 1 and name it unsupported_path across layout/holdout/roles/external/persisted paths and acceptance. Syntax/policy failures stay exit 2.

Tests: unsupported_long_paths_follow_revised_exit_contract, C6_malformed_and_symlink_paths_remain_input_errors.

- 38c343aef7f2fa001f8cfae2e758d916d2989359 test(H2): failing regression for C6
- ae50a83114b14502cb62511169d040b82710a868 fix(H2): C6 classify host path limits as unsupported_path

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'unsupported_long or C6_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C6-failing.log. Exit 1.

```text
9 failed, 1 passed, 120 deselected in 3.15s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'unsupported_long or C6_malformed or C18_unicode' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C6-passing.log. Exit 0.

```text
11 passed, 322 deselected in 3.39s
```

### C7

Response: fixed. Use the binding NFC/casefold component grammar with exact vote/votes/voter/voters tokens separated by ASCII hyphen, underscore or dot only inside reviews. Preserve exclusion precedence and public generic templates/replay.

Tests: vote_artifact_grammar_overrides_explicit_selection, C7_neutral_and_public_vote_name_controls, C7_vote_document_and_symlink_boundaries.

- 7b0d82653b82fa35cabb92711a6e505b0051d098 test(H2): failing regression for C7
- 8415a8d61310496810c51eef8dc13de41127960a fix(H2): C7 enforce the finite review vote-token grammar

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'vote_artifact or C7_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C7-failing.log. Exit 1.

```text
36 failed, 22 passed, 130 deselected in 34.60s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'vote_artifact or C7_ or earlier_vote_selection' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C7-passing.log. Exit 0.

```text
70 passed, 321 deselected in 45.14s
```

### C8

Response: fixed. Clarify direct-run versus acceptance receipt retention in development and module guidance. Existing runtime retention and sticky recovery ownership remain unchanged; behavioral controls prove observed refusal receipts remain in acceptance evidence.

Tests: direct_run_refusal_and_acceptance_receipt_contract, C8_persisted_receipt_controls, C8_documented_direct_run_receipt_boundary.

- 740759ef1dc83524fb3a9ba85bd14e85d1a77427 test(H2): failing regression for C8
- 333726c86244edb45886918e8f96990ef794935c fix(H2): C8 document direct-run and acceptance receipt retention

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py -k 'receipt_contract or C8_' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C8-failing.log. Exit 1.

```text
2 failed, 5 passed, 188 deselected in 5.27s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'receipt_contract or C8_ or acceptance_retains_lock_probe or C21_execution' --tb=short`.

Log: .scratch/pilot-roadmap/implementor/H2-r2-fix-C8-passing.log. Exit 0.

```text
19 passed, 379 deselected in 21.82s
```

## Decision and scope notes

C1 initially constructed URI paths through Path, which normalizes double slashes. The supplementary test commit d2f6f9a preserves the raw boundary string and reruns all 73 regressions against the unmodified model before the fix. The authoritative failing log is that complete pre-fix reproduction. The earlier provisional URI-path failure is not claimed as a product failure.

C7's binding R133 grammar supersedes the prior neutral fixture name reviews/neutral/vote-analysis-neutral.md because vote is now a reserved ASCII token. All 12 earlier controls fail with the new grammar at that name; H2-r2-fix-C7-superseded-control.log records the conflict. The fix renames only that synthetic neutral path to candidate-analysis-neutral.md, retaining all assertions, vote reproductions and public template controls. No actual vote is copied or relabeled, and no exclusion is loosened. The behavior change is the explicit round-2 product decision.

C6's numeric exit 1 is intentional. The correction changes its fixed reason and validates persisted absolute paths before canonical-placement comparison; malformed/symlink paths remain input refusals. C8 runtime behavior is intentional; only its overbroad documentation changes. The two C8 documentation failures and five passing behavior controls are retained before the documentation fix.

C5 rejects unsupported path encodings from metadata before materialization. Its cleanup tests also inject encoding failures after a real partial worktree registration and after a full checkout at signature construction, across create/refresh and both readers. Only the current unpublished generation may use forced cleanup of an incomplete checkout; published/dirty writer retirement and stale process ownership remain protected. If cleanup cannot remove the owned registration, recovery_required is explicit rather than silently swallowing it.

## Final verification

All standalone product-scope checks passed. Base for these checks is b662c7a346cda5e62b6013fac5a0904d6905162c.

- focused. `uv run --locked pytest -q tests/test_role_worktrees.py tests/test_role_worktrees_entry.py tests/test_role_worktrees_round1.py tests/test_role_worktrees_round2.py --tb=short`. Exit 0, duration 484.886 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-focused.log.
- h1. `uv run --locked pytest -q tests/test_h1_corrections.py tests/test_h1_guard.py tests/test_h1_integration.py tests/test_h1_record.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_h1_round4.py tests/test_h1_round6.py --tb=short`. Exit 0, duration 305.453 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-h1.log.
- node. `node --test tests/client/api.test.mjs tests/client/freshness.test.mjs tests/client/i18n.test.mjs`. Exit 0, duration 0.101 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-node.log.
- ruff-wide. `uv run --locked ruff check .`. Exit 1, duration 0.109 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-ruff-wide.log.
- ruff. `uv run --locked python -m ruff check src tests tools`. Exit 0, duration 0.075 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-ruff.log.
- docs. `uv run --locked python tools/check_docs.py`. Exit 0, duration 0.107 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-docs.log.
- catalog. `node tools/check_client.mjs`. Exit 0, duration 0.051 seconds. Log .scratch/pilot-roadmap/implementor/H2-r2-fix-catalog.log.

H2 has 584 passed in 484.55s; H1 has 972 passed in 305.10s; both have zero failures/errors/skips/deselections. Node has 49 pass, zero fail/cancelled/skipped. Product-scope Ruff, documentation and client catalogs exit 0. The exploratory ruff-wide command used dot and found two existing F401 diagnostics only in coordinator-owned scratch tools playbook_merge.py and preflight.py. Those files are unchanged. The corrected lint command exactly matches tools/check.py. The client catalog command is node tools/check_client.mjs; no nonexistent catalog helper was executed.

Full process durations and command arrays are retained in H2-r2-fix-verification.json. The focused per-item runs deliberately select regressions; the final H2/H1 suites use no selection or early stop.

The product recorder ran on clean committed SHA 634ec9a22fc4ae25648461f453ed851b13277873 with `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked python tools/check_record.py --label H2-r2-fix`. Exit 1, CHECK_FAILED. Wrapper duration 1.259 seconds; recorded child duration 0.858183 seconds. Its only diagnostics are PROTECTED_CHANGE on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. There is no additional guard diagnostic for the binding C7 neutral-fixture rename. The real trust store is never written and no approval is installed or inferred.

Record: .scratch/pilot-roadmap/harness/check-records/634ec9a22fc4-1794930250845350000-cb65114452d04026a3d8ed8ab7396e83.json.

Identity: 9abefe24610bf78bd3b5279c56dcec43f632e4f0dc477a9a04df00cdf3878662.

Command capture: .scratch/pilot-roadmap/implementor/H2-r2-fix-record-command.log. Run metadata: .scratch/pilot-roadmap/implementor/H2-r2-fix-recorder-run.json.

The record has source_unchanged=true and valid=true. Validity describes a structurally valid failed attempt, not green verification. Shared Python and Node stages are not_run and their counts are null because the guard refused before those stages. Standalone counts above are separate evidence and are never written into this record.

Verified the raw log and frames SHA-256 against their files, the attempt digest against the index, matching identity-latest and SHA pointers, and exactly one appended index row with its prior byte prefix unchanged. Recorder files are committed as generated; none is hand-edited. Product files are unchanged since 333726c; later commits contain only evidence and completion artifacts.

## Limitations and remaining authority

Only temporary synthetic Git layouts, controlled process/connection ports and retained regression suites are used. No real managed role worktree, real database/holdout, provisioned-database run or two-reader acceptance run is attempted. The real trust store is never created or written. No coordinator-owned tools, roles.json or harness templates are edited. The integration handoff records the status/diagnostic, receipt and review-name caller facts; activation stays coordinator-owned.

Protected module instructions require fresh exact human approval at the final bytes. The pending guard result is evidence of withheld approval and cannot be counted as a green shared check. H2 also still requires operator provisioning, actual paired full-reader/database overlap evidence and human close sign-off.

## Product diff

```text
 docs/development.md                 |   8 +-
 tests/test_role_worktrees_round1.py |   2 +-
 tests/test_role_worktrees_round2.py | 388 ++++++++++++++++++++++++++++++++++++
 tools/role_worktrees/AGENTS.md      |   2 +-
 tools/role_worktrees/execution.py   |   2 +-
 tools/role_worktrees/layout.py      |  28 ++-
 tools/role_worktrees/model.py       |   8 +-
 tools/role_worktrees/projection.py  |  44 +++-
 8 files changed, 456 insertions(+), 26 deletions(-)
```

Only the neutral fixture path changes in the earlier round-1 suite. No assertion, decorator or expected refusal is removed or relaxed. The real holdout directory and trust store remain untouched.
