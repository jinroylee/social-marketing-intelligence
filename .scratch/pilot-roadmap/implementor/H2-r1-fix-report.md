# H2 correction round 1 report

H2 gives the coordinator three managed source assignments, enforces reader boundaries and supplies separate-database verification. This correction dispatch addresses only the accepted round-1 findings and binding product decisions. Actual activation/provisioned acceptance and human protected approval remain pending.

Entry SHA: 3921a45. Contract rows R126–R130 were copied verbatim from answers/H2-r1-decisions.md in 56c8fdd before code changes. The ticket counts 20 items because C5 also carries a product decision; there are 19 distinct accepted finding IDs. C13/C15 remain rejected and unchanged. No subagents, push, real managed worktrees, databases or holdout were used.

TDD and Sequence Work into Verifiable Units shaped the delivery: committed current-head failures precede each scoped correction; committed logs preserve the before/after results. Final standalone results and the script-written product record are recorded below.

## Per-finding evidence

### C1

Regression functions in tests/test_role_worktrees_round1.py: test_writer_secret_named_tracked_paths, test_C1_historical_holdout_still_refused. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Writer projection now reserves only historical holdout roots; tracked secret-named writer files remain usable and absent in readers.

Test commit(s): dbfc4b7126ef7b46a883bcce5f19448fae69fde1.

Fix commit(s): a9172d030c50d34d87bb812c104a73dfc626abb1.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C1-failing.log:

```text
1 failed, 2 passed in 0.90s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C1-passing.log:

```text
3 passed in 2.43s
```

### C2

Regression functions in tests/test_role_worktrees_round1.py: test_reader_public_directory_symlink, test_C2_unsafe_links_remain_refused, test_C2_non_utf8_link_is_input_refusal. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Resolve public directory/file links and chains through Git metadata, reject unsafe/cyclic/missing/non-UTF-8 links without host traversal.

Test commit(s): d917d3e0fdf1f57af496199cf1c144b09e1471b8.

Fix commit(s): ef4946b7c35e7a525360557d958416ffb79bd001.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C2-failing.log:

```text
5 failed, 9 passed, 3 deselected in 5.11s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C2-passing.log:

```text
18 passed, 184 deselected in 8.59s
```

### C3

Regression functions in tests/test_role_worktrees_round1.py: test_default_h2_tests_without_private_handoff. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. All 18 legacy rows and the recorder-entry test execute in a public-only synthetic source with no private handoff dependency.

Test commit(s): 6dd6efd278c5d99d0bfbed7409bac8bcaad624e2.

Fix commit(s): 01c9ae97c2a5fb66af97d1bfe35ed9ec531bcf03.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C3-failing.log:

```text
1 failed in 3.60s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C3-passing.log:

```text
1 passed in 103.58s (0:01:43)
```

### C4

Regression functions in tests/test_role_worktrees_round1.py: test_runtime_npm_config_isolation, test_C4_dependency_failure_still_refuses. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Real npm resolves distinct empty user/global config files; locked install, ignored scripts, external cache and failure refusal remain.

Test commit(s): 714b01a98d981e1f32eeffccc8caa667ac7e6b58.

Fix commit(s): 40b0e92cc4b9552e51355e86dc85f303197331eb.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C4-failing.log:

```text
1 failed, 2 passed, 18 deselected in 0.22s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C4-passing.log:

```text
3 passed, 18 deselected in 0.76s
```

### C14

Regression functions in tests/test_role_worktrees_round1.py: test_layout_rejects_filesystem_alias_overlap. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. All eight actual case/normalization alias placements failed before correction and pass after filesystem-identity ancestry checks.

Test commit(s): 7f01b3378b6ee49d0dcbb3750e5e69c3b6e0c0c7.

Fix commit(s): d6a5fe9a1f3128b7fb2a515144fb72be6c33b009.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C14-failing.log:

```text
8 failed in 3.44s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C14-passing.log:

```text
43 passed, 171 deselected in 13.65s
```

### C5

Regression functions in tests/test_role_worktrees_round1.py: test_excluded_doc_target_reports_conflict, test_C5_ADR_retains_benchmark_provenance_without_private_link. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Report document and normalized target before publication; narrowly replace ADR 0024 private hyperlink with historical provenance while preserving facts/qualifications.

Test commit(s): 7cad48e44af9cd3f83b2620cf483ea6e96b1b9ac.

Fix commit(s): fbb8611ceae92a90ec1facd732bf78e564cbc3f1.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C5-failing.log:

```text
5 failed, 29 deselected in 3.05s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C5-passing.log:

```text
5 passed, 29 deselected in 3.43s
```

### C6

Regression functions in tests/test_role_worktrees_round1.py: test_writer_refresh_excluded_target_preserves_ready_state. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Validate every requested writer snapshot before fast-forward: both historical holdout roots, collisions and gitlinks preserve A on refusal; tracked secret-name control succeeds.

Test commit(s): 152375268893d9a1fdcfe6b2b5e564a59318e780.

Fix commit(s): 3434be79652f11bc3cdef06dc56b1ce2b6832ed4.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C6-failing.log:

```text
4 failed, 1 passed in 3.60s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C6-passing.log:

```text
8 passed, 31 deselected in 5.63s
```

### C8

Regression functions in tests/test_role_worktrees_round1.py: test_absent_run_and_remove_preserve_uninitialized_layout. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Absent run/remove preserve entries, modes and bytes for all roles in initialized/uninitialized layouts; run is absent/1 and removal is idempotent/0.

Test commit(s): 287d278cab7a287e815a9749c1c41cea5054f511.

Fix commit(s): 05a2c9b5f78426af67198a64db79a5c2d794d8d8.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C8-failing.log:

```text
12 failed in 3.83s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C8-passing.log:

```text
12 passed in 3.79s
```

### C16

Regression functions in tests/test_role_worktrees_round1.py: test_credential_token_spellings, test_C16_safe_argument_policy. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Shared finite screening handles password assignments/options and URI case/driver spellings across argv and metadata; literal pytest node IDs remain allowed.

Test commit(s): 507d529b75e1f9debc43da1b37e848655e50dd10.

Fix commit(s): 7d3df7f811f2304161c89ff65d1a84e9ad4e32f8.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C16-failing.log:

```text
14 failed, 2 passed, 51 deselected in 2.81s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C16-passing.log:

```text
16 passed, 51 deselected in 2.63s
```

### C17

Regression functions in tests/test_role_worktrees_round1.py: test_cli_explicit_empty_run_id. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Only an omitted run ID gets a UUID; explicit empty/invalid input never reaches execution and valid IDs survive exactly.

Test commit(s): e2ffec82f52a8e97ea2a8e8c3c396739cb49ca45.

Fix commit(s): 4d4dd1f9f674e6af18495209fa53baea5be1f69e.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C17-failing.log:

```text
4 failed, 2 passed in 1.11s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C17-passing.log:

```text
6 passed in 1.06s
```

### C18

Regression functions in tests/test_role_worktrees_round1.py: test_metadata_lone_surrogates_exit_two, test_C18_unicode_controls_and_long_path. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Reject lone high/low surrogates in every path/selection/terminal string and JSON keys with input/2; valid Unicode and operational long-path behavior remain.

Test commit(s): 89b36a417bcf5558573e1ea86dc6a1e1c3617ed4.

Fix commit(s): 785b7b8061e4a862fff62b5613ffdcd45d60bbfe.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C18-failing.log:

```text
21 failed, 73 deselected in 3.39s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C18-passing.log:

```text
21 passed, 73 deselected in 3.20s
```

### C19

Regression functions in tests/test_role_worktrees_round1.py: test_metadata_fifo_refused_promptly. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Metadata opens use no-follow/nonblocking descriptors and validate regular-file type; all layout/state/roles FIFO probes now finish within the bounded subprocess timeout.

Test commit(s): a524e55a4398d821402f4eb2fc20b0dee42fd487.

Fix commit(s): 8bfcf513a54abb625289b9ccc31d13bd232aebaa.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C19-failing.log:

```text
3 failed, 9 passed in 11.97s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C19-passing.log:

```text
12 passed in 3.20s
```

### C20

Regression functions in tests/test_role_worktrees_round1.py: test_earlier_vote_selection_refused. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Votes directory components and the finite canonical/legacy vote basenames override selection in both readers; neutral vote-analysis handoffs and public voter templates remain allowed.

Test commit(s): 5a5bd7754b51ad227bb5f407d8143cf53f4442f1.

Fix commit(s): aac4cab2f9a1560f38cb15685b8d6dbde84f073f.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C20-failing.log:

```text
6 failed, 6 passed in 6.85s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C20-passing.log:

```text
12 passed in 6.80s
```

### C21

Regression functions in tests/test_role_worktrees_round1.py: test_lifecycle_response_schema, test_C21_execution_response_schema. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. All successful lifecycle present/absent forms emit integer schema_version 1; launch responses are versioned and child/signal origin/exit mappings remain intact without duplicate status fields.

Test commit(s): d40a542bfc095a0ea84ebf9cca7292109298bb61.

Fix commit(s): f1a81d505d1ca75a229129c9f7168110ca3675a8.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C21-failing.log:

```text
25 failed, 2 passed, 118 deselected in 12.87s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C21-passing.log:

```text
45 passed, 285 deselected in 37.50s
```

### C7

Regression functions in tests/test_role_worktrees_round1.py: test_explicit_profile_reconfigure. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: intentional. Configuration drift refusal is intentional. All applicable input/label/reference classes demonstrate saved-old-config validated retirement, retained outputs, busy/stale refusal and a new generation; document that sequence.

Test commit(s): 9e074822189d0ca506ddc8533391d29121176368.

Fix commit(s): ab44331d1da1b9989e90a0bd6916e83b829f48b9.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C7-failing.log:

```text
12 failed in 13.61s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C7-passing.log:

```text
12 passed in 13.25s
```

### C9

Regression functions in tests/test_role_worktrees_round1.py: test_dispatch_and_managed_run_composition, test_C9_acceptance_uses_execution_namespace. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Separate dispatches/ and runs/ namespaces in routing, execution, acceptance and the coordinator handoff; equal IDs work, duplicate runs refuse and old completions do not settle new generations.

Test commit(s): 53aced72b63969e9416d53b53cbd18643260f2a3.

Fix commit(s): 19ed824b18fef34209235930612cec86f4f5d1bf.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C9-failing.log:

```text
4 failed, 157 deselected in 3.45s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C9-passing.log:

```text
12 passed, 334 deselected in 15.49s
```

### C12

Regression functions in tests/test_role_worktrees_round1.py: test_acceptance_retains_lock_probe_attestation, test_C12_helper_emits_actual_probe_receipt. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Retain actual probe observations, cleanup, attempt/request-role and non-secret binding identities through helper, execution and acceptance; reject missing/failed/mismatched receipts independently of child success.

Test commit(s): 71884de1829b96711039ac95ef6285b53bb9d38d, fdc635e17291bbb1d6a281ce1eedc437e710ded3, 6391f69ae7491c09d791b294250d0a8bebe6b8ab.

Fix commit(s): 6475442bfc25cc38a36dbeb25dfd85e056709e1d.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C12-failing-complete.log:

```text
9 failed, 2 passed, 161 deselected in 15.98s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C12-passing.log:

```text
23 passed, 334 deselected in 23.30s
```

### C10

Regression functions in tests/test_role_worktrees_round1.py: test_C10_documentation_contract, test_C10_documentation_mutation_controls. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Durable docs/module instructions now cover all command flags, role-terminal-source-output mapping, paths, bounded schema, pool concurrency and coordinator stale/drift recovery.

Test commit(s): 12823be027d2351253d7329b49538968832ede17.

Fix commit(s): 1e3abb1f9717a7b267ac0c3b1f5692c264dfa106.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C10-failing.log:

```text
2 failed, 1 passed, 172 deselected in 0.13s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C10-passing.log:

```text
3 passed, 199 deselected in 0.06s
```

### C11

Regression functions in tests/test_role_worktrees_round1.py: test_C11_documentation_rows_reject_missing_contract, test_C11_template_policy_is_preserved. Run with `uv run --locked pytest -q <file>::<function> --tb=short` at the listed test/fix revisions; passing logs also retain the named adjacent controls.

Response: fixed. Independent documented-contract checks replace keyword attestations; all 27 command/mapping/shared-pool mutations and the unchanged-template mutation are rejected, with valid prose/table controls.

Test commit(s): fe3f479fd08035c548e5466e3527c8b9bbf5b525, 1deeb2f46265ed47c7395badd91956fde5039e52.

Fix commit(s): df9ff9aa0db69d048e1da10b43b7e0a757c4d58d, f196ac068bf6393c684066a5ec879c0beb4636d2.

Failing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C11-failing.log:

```text
27 failed, 175 deselected in 4.52s
```

Passing output, verbatim terminal summary from .scratch/pilot-roadmap/implementor/H2-r1-fix-C11-passing.log:

```text
31 passed, 171 deselected in 108.48s (0:01:48)
```

C11 also has a separate failing/passing template-policy log pair. C12's initial controlled child reused an H1-only environment assertion; it was corrected to require the managed reader cache redirect before production changes. The authoritative clean-head reproduction is C12-failing-complete.log at 6391f69, including launch failure; C12-port-failure.log retains the old fake connection's incorrect unlock return, corrected to model PostgreSQL's Boolean result. All earlier logs remain retained rather than relabeled as production proof.

## Limits and remaining authority

Default tests use temporary repositories, synthetic sentinels and controlled connection/process ports. The npm isolation case invokes real npm in a temporary generation. No real credentials or holdout contents are opened/printed; the real h1-trust store is never written. Existing application SQL, H1/checker code, CI, conftest.py, roles.json, harness templates and coordinator-owned tools remain unchanged. The protected Validator template remains byte-for-byte unchanged.

The coordinator handoff now specifies distinct dispatches/runs namespaces. Actual coordinator activation, old unconfigured caller execution, operator database setup, real lock separation and two actual overlapping full reader suites still require later authorized acceptance. Controlled receipts and synthetic framed child checks are mechanism tests, not that acceptance. C7 adds no automatic repair/reconfiguration API.

## New contract row coverage

| Row | Regression |
| --- | --- |
| R126 | test_excluded_doc_target_reports_conflict; test_C5_ADR_retains_benchmark_provenance_without_private_link |
| R127 | test_explicit_profile_reconfigure |
| R128 | test_absent_run_and_remove_preserve_uninitialized_layout |
| R129 | test_dispatch_and_managed_run_composition; test_C9_acceptance_uses_execution_namespace |
| R130 | test_acceptance_retains_lock_probe_attestation; test_C12_helper_emits_actual_probe_receipt |

## Standalone verification

The unfiltered H2 command was `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked pytest -q tests/test_role_worktrees.py tests/test_role_worktrees_entry.py tests/test_role_worktrees_round1.py --tb=short`: exit 0, 389 passed in 401.10s, with no failed/error/skipped/deselected results. Log: H2-r1-fix-focused.log. Lint, docs, catalog and all 49 Node tests passed. H1 completed with 972 passed in 297.22s, exit 0; H2-r1-fix-h1.log. Exact batch commands and durations are retained in H2-r1-fix-verification.json. All standalone checks used the full H2 comparison baseline where applicable.

Read-only candidate projection passed at f196ac068bf6393c684066a5ec879c0beb4636d2: 1,665 tracked entries, writer 1,665 visible, review 627 and validator 622. Both reader sets are subsets of the writer set. No materialization occurred. Log: H2-r1-fix-projection.log. This verifies metadata/profile composition, not runtime setup or provisioned acceptance.

All 19 unique finding IDs are addressed; C7 retains its intended runtime refusal and adds the required documented demonstration. The coordinator quota-stop commit adds scratch metadata only. The product recorder ran on the committed evidence snapshot with SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c, covering the entire H2 change rather than a metadata-only HEAD~1 comparison.

Size sign-off flag: the cumulative H2 product diff covers 23 paths and 2,879 added/deleted lines, above the contract’s 2,000-line flag. Human close/sign-off remains required; this report grants no approval.

## Product recorder result

Command: `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked python tools/check_record.py --label H2-r1-fix`. The tree was clean before launch.

Result: CHECK_FAILED, process/child exit 1, with exactly PROTECTED_CHANGE on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. No other guard diagnostic occurred, including from the ADR correction. This is the expected pending-human-approval refusal, not a green shared check.

Record: .scratch/pilot-roadmap/harness/check-records/5022f4bbee8d-1794926352032086000-67ddbf2df8d94260b116b9a3b8eeb769.json

Recorded SHA: 5022f4bbee8d87909717d0ee13c4cfddc9c5fddb. Duration: 0.802313166030217 seconds. valid=true denotes a structurally valid failed attempt; source_unchanged=true. Python and Node were not_run with null counts. Independent standalone results above are not substituted into this record. Raw log/frame hashes, attempt/index digest, matching latest/SHA pointers and append-only index prefix were verified. All recorder-generated files and command capture are committed without editing them.

Evidence snapshot commit: 5022f4bbee8d87909717d0ee13c4cfddc9c5fddb. Later commits contain scratch reports, record artifacts and completion only. Actual coordinator activation, operator setup, exact human protected approval and two real overlapping reader checks remain required; H2 is not closed.
