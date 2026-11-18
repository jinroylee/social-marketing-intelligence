# H2 correction round 4 report

H2 supplies managed role assignments with reader boundaries and separately bound verification. This dispatch addresses only the six accepted round-4 MINOR findings and binding R135–R136 decisions. Activation, provisioning, protected approval and human close sign-off remain separate.

Entry SHA is cd0b69030bed55b6c9faecd071ca0b09750518c1. Product head is 4b98607159b25eaa33db59f41ae449ad4a56a134. Branch is integration/pilot-roadmap and is never pushed. R135–R136 were copied verbatim in dabfdbd before correction. No helper agents are used.

Sequence Work into Verifiable Units shaped the commit order; C2 and C4 both have committed failures before either shared-resolver fix. Model the Domain separates literal bracket spans from the finite credential screen and keeps host traversal in the writer resolver. Test Behavior, Not Implementation shaped target-byte, state/registration, phase/locking and receipt observations. Prove It Works requires the later clean-tree product record; controlled tests are not provisioned acceptance.

Throughput checkpoint. All six scoped units pass. All standalone H2/H1/Node/product-scope static checks passed. Clean-tree recording completed with exactly the pending protected approvals. Completion publication remains.

## Per-finding evidence

New regressions live in tests/test_role_worktrees_round4.py. Focused selections are intentional. The final standalone suites use no selection or early stop. All commands below use uv run --locked pytest -q and --tb=short.

### C1

Response: fixed. Screen finite password assignment forms attached to Unicode text outside literal bracket spans. Retain URI/keyword-DSN/flag controls, bracketed IDs and --no-password across helper, CLI/argv, absolute-path and isolated required/optional boundaries.

Tests: test_unicode_attached_password_assignments_refused; test_C1_bracket_and_word_controls.

- aa93b7bf0bebf308a92463760c9244d0b004abc1 test(H2): failing regression for C1
- 64fbbadb0a31b3e7a4dcff70a7874bfe4e773318 test(H2): C1 isolate required and optional credential boundaries
- a6f673be36adbb7591977d973ffece461f47a344 fix(H2): C1 screen Unicode-attached credentials outside literal brackets

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C1-failing.log.

```text
43 failed, 6 passed in 7.67s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'unicode_attached or C1_bracket or unicode_literal or password_assignments or ordinary_argument or credential_token or safe_argument' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C1-passing.log.

```text
143 passed, 418 deselected in 27.16s
49 passed in 9.65s
```

### C2

Response: fixed. Keep unrelated missing/inaccessible/looping/overlong writer targets compatible using bounded target-metadata error handling. Preserve exact committed target bytes. Refuse NUL link blobs with exit 2 unsafe_link before checkout; configured layout/holdout path validation is unchanged.

Tests: test_unrelated_writer_link_metadata_errors_preserve_lifecycle; test_C2_nul_link_blob_has_fixed_refusal.

- d7ce379d2c83b1b808d545d211ace8d57f45db3a test(H2): failing regression for C2
- a83d8e6151a85688c86e3204eb69a2d857973d6c fix(H2): C2 keep opaque unrelated link targets compatible

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py -k 'unrelated_writer or C2_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C2-failing.log.

```text
14 failed, 6 passed, 49 deselected in 10.82s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'unrelated_writer or C2_nul or holdout_aliases or writer_holdout_links or C3_writer or composed_and_derived or unsupported_long' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C2-passing.log.

```text
88 passed, 308 deselected in 42.92s
```

### C3

Response: fixed. Validate pure operation/argument presence, SHA format and command-token syntax before layout access. Preserve module checks and existing commit existence/type, help/status and parser outcomes after syntax succeeds.

Tests: test_invalid_operation_arguments_precede_layout_load; test_C3_resource_checks_after_valid_syntax.

- 7ac7a63371fd47f4fbacf76cbd3fef38363b334e test(H2): failing regression for C3
- 265e507bf744a3bc928a6d42ecc09aaa33c87e0a fix(H2): C3 validate invocation syntax before layout access

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py -k 'invalid_operation or C3_resource' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C3-failing.log.

```text
32 failed, 5 passed, 87 deselected in 6.77s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round1.py -k 'invalid_operation or C3_resource or composed_and_derived or cli_explicit_empty' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C3-passing.log.

```text
49 passed, 392 deselected in 8.67s
```

### C4

Response: fixed. Traverse supported host symlinks before subsequent parent components, retaining tracked-link traversal and missing reserved suffix handling. Cover absolute/relative/tracked-chain targets, descendants, create/refresh/status and earlier host/case/Unicode and unrelated-target controls.

Tests: test_writer_host_alias_dotdot_holdout_refused.

- 38b24a36b6be0e9f65deb3e7a188ebd61914df64 test(H2): failing regression for C4
- 8b55d411bbc163d3aed3f537e4897719ca5cb130 fix(H2): C4 follow host links before consuming parent traversal

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py -k 'host_alias_dotdot' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C4-failing.log.

```text
18 failed, 69 deselected in 10.42s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'host_alias_dotdot or unrelated_writer or C2_nul or holdout_aliases or writer_holdout_links or C3_writer' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C4-passing.log.

```text
91 passed, 305 deselected in 42.78s
```

### C5

Response: fixed. Hold a coherent read-only admission view for external status. Return busy during lifecycle preparation/publication/cleanup, retain idle drift/stale refusals and other-role independence, and permit stable managed-run inspection. Internal responses use their existing admission without reacquisition; no status artifact/schema is added.

Tests: test_status_during_reader_refresh_has_transient_semantics; test_C5_status_holds_a_coherent_readiness_lock; test_C5_status_preserves_absence_and_stale_ownership; test_C5_status_during_stable_managed_run.

- 4f50d56311d8e7185e4c212768ed22fc8a4d06ad test(H2): failing regression for C5
- 49d942c5b92a075908302d7b2f467aa68bf62131 fix(H2): C5 coordinate read-only status with lifecycle admission

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py -k 'status_during_reader or C5_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C5-failing.log.

```text
6 failed, 1 passed, 124 deselected in 13.87s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'status_during_reader or C5_status or generation_mkdir_failure or C5_readiness or absent_refresh or lifecycle_response_schema or receipt_contract' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C5-passing.log.

```text
41 passed, 399 deselected in 50.87s
```

### C6

Response: fixed. Attach already-observed receipts at the existing helper-readiness boundary for post-readiness errors. Cover EACCES/ENAMETOOLONG, partial output ancestors, direct/acceptance evidence, sibling ownership/stdout failures and pre-observation None. Preserve cleanup/recovery and acceptance completeness rules.

Tests: test_output_mkdir_refusal_retains_observed_receipt; test_C6_sibling_prechild_refusals_keep_receipts; test_C6_before_observation_receipt_remains_absent.

- 88c4e03f24f41f69a7879cdd47a6ff0ae6f99886 test(H2): failing regression for C6
- 2617ff28a8353e2c986be078565b6d547b06477c fix(H2): C6 retain observed receipts at helper readiness boundary

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py -k 'output_mkdir_refusal or C6_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C6-failing.log.

```text
9 failed, 2 passed, 131 deselected in 11.85s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round4.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'output_mkdir_refusal or C6_sibling or C6_before or C2_output or receipt_contract or C8_persisted or acceptance_retains_lock_probe or C21_execution' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r4-fix-C6-passing.log.

```text
30 passed, 624 deselected in 41.70s
```

## Evidence and design notes

C1's supplementary test commit isolates required from optional metadata, preventing a prior invalid required field from masking the optional check. Its authoritative red run uses the original pre-fix classifier. The passing log retains the 143-case combined control selection and a 49-case isolated rerun; these overlap and are not added as unique test counts.

C2 limits ignored metadata errors to the untrusted writer-target/alternate-alias observation sites. Configured layout and holdout anchor validation and R132 are unchanged. NUL targets cannot be represented as native symlink target bytes, so they receive fixed exit 2 unsafe_link before publication; no replacement target is written. C4 follows readable host link metadata in filesystem order and keeps committed target bytes unchanged. Neither fix reads holdout contents or broadens reader visibility.

C3 performs no object resolution in its early syntax checks. Well-formed missing commits stay operational and wrong object types remain invalid; those are exercised separately from pure argument errors.

C5 uses the existing admission file for a coherent shared status view. Lifecycle work holds its exclusive admission through cleanup. A stable managed run locks its existing active ownership inode before sharing source inspection; an unlocked retained ownership record requires recovery. This distinguishes live, stable inspection from orphan/uncertain ownership without a PID/age heuristic or new file/schema. Internal lifecycle responses remain under their existing admission and do not reacquire it. Permission checks remain intact. Tests inspect both the existing Layout and a new independent view during preparation/publication/cleanup, verify readiness validation remains protected, preserve other-role status and exercise stable runs and stale refusal.

C6 moves receipt attachment to starting_pool after readiness, covering sibling sites and context exit as well as output creation. Existing non-None receipts remain unchanged. Pre-readiness Refused cleanup remains as before, and unknown pre-readiness OS errors keep existing conservative ownership rules. Output mkdir failures retain safe unstarted release/empty-ancestor cleanup; ambiguous ownership-write/stdout failures retain recovery ownership. No receipt is fabricated before observation and no nonzero acceptance attempt becomes complete.

Shared matching documentation is committed in 4b98607 after the test/fix pairs. The integration handoff records caller facts only; no coordinator-owned integration file is edited.

## Final verification

All standalone product-scope checks passed sequentially with comparison base b662c7a346cda5e62b6013fac5a0904d6905162c. Exact commands, process durations and logs are retained in H2-r4-fix-verification.json.

- focused. `uv run --locked pytest -q tests/test_role_worktrees.py tests/test_role_worktrees_entry.py tests/test_role_worktrees_round1.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round3.py tests/test_role_worktrees_round4.py --tb=short`. Exit 0; duration 667.365 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-focused.log.
- h1. `uv run --locked pytest -q tests/test_h1_corrections.py tests/test_h1_guard.py tests/test_h1_integration.py tests/test_h1_record.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_h1_round4.py tests/test_h1_round6.py --tb=short`. Exit 0; duration 321.784 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-h1.log.
- node. `node --test tests/client/api.test.mjs tests/client/freshness.test.mjs tests/client/i18n.test.mjs`. Exit 0; duration 0.101 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-node.log.
- ruff. `uv run --locked python -m ruff check src tests tools`. Exit 0; duration 0.139 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-ruff.log.
- docs. `uv run --locked python tools/check_docs.py`. Exit 0; duration 0.11 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-docs.log.
- catalog. `node tools/check_client.mjs`. Exit 0; duration 0.041 seconds; log .scratch/pilot-roadmap/implementor/H2-r4-fix-catalog.log.

H2 has 840 passed in 666.98s and H1 has 972 passed in 321.40s. Both have zero failures/errors/skips/deselections. Node has 49 pass and zero fail/cancelled/skipped. Product-scope lint, documentation and client catalogs exit 0. Full standalone commands use no selection or early stop.

The product recorder ran on clean committed SHA 3c300a2ef70e82ec61f793b18ca3fef8849bb1c9 as `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked python tools/check_record.py --label H2-r4-fix`. Exit 1 CHECK_FAILED. Wrapper duration 1.529 seconds; recorded child duration 1.094628 seconds. Its only diagnostics are PROTECTED_CHANGE on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. No other guard diagnostic appeared and no approval was installed or inferred.

Record: .scratch/pilot-roadmap/harness/check-records/3c300a2ef70e-1794965712545197000-d2a5c33d303844279aac12e0985cbd34.json.

Identity: 0a9a4afcdfa688966847bb3e729898cacb3e1cd3d6bc7e80eb0a4fbf25e5edea.

Command capture: .scratch/pilot-roadmap/implementor/H2-r4-fix-record-command.log. Process metadata: .scratch/pilot-roadmap/implementor/H2-r4-fix-recorder-run.json. Integrity verification: .scratch/pilot-roadmap/implementor/H2-r4-fix-record-integrity.json.

The record has source_unchanged=true and valid=true. Validity describes a structurally valid failed attempt, not a green shared check. Shared Python/Node stages are not_run and their counts are null because the guard refused before those stages. Standalone counts are separate evidence and are never substituted into the record.

Verified raw-log/frame hashes, the attempt digest, matching identity-latest and SHA pointers, and exactly one appended index row with its prior byte prefix unchanged. Recorder artifacts are committed as generated, without hand editing. Product bytes remain unchanged since 4b98607; later commits contain evidence/completion artifacts only.

## Remaining authority and limits

Only synthetic temporary repositories, empty/reserved test targets and controlled process/connection ports are used. No real managed role worktree, real database/holdout, provisioned-database run or paired-reader acceptance is attempted. No real credential file is read and no environment values are printed. The real h1-trust store is never written. Application/H1/shared-checker and coordinator-owned tools/roles/templates remain unchanged.

Fresh exact human protected approval, coordinator activation, operator provisioning, actual full paired-reader/database overlap evidence and human close sign-off remain pending. A guarded approval refusal is not a green shared check and cannot close H2.

## Product diff from dispatch entry

```text
 docs/development.md                 |   8 +-
 tests/test_role_worktrees_round4.py | 308 ++++++++++++++++++++++++++++++++++++
 tools/role_worktrees/AGENTS.md      |   4 +
 tools/role_worktrees/cli.py         |   6 +-
 tools/role_worktrees/execution.py   |  66 ++++----
 tools/role_worktrees/layout.py      |  31 +++-
 tools/role_worktrees/model.py       |   3 +-
 tools/role_worktrees/projection.py  |  39 +++--
 8 files changed, 419 insertions(+), 46 deletions(-)
```
