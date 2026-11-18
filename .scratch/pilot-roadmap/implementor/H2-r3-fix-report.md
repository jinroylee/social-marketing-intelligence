# H2 correction round 3 report

H2 gives the coordinator managed role assignments with reader boundaries and separately bound verification. This dispatch addresses only the six accepted round-3 MINOR findings and binding R134 decision; it does not activate callers, provision databases, grant approval or close H2.

Entry SHA is 1d7bf7d9c69ecfca7dbec50237572ad85feaedae. Product head is f45de31a43e194ee52d0ea97313424a21d20fd08. Branch is integration/pilot-roadmap and is never pushed. R134 was copied verbatim from answers/H2-r3-decisions.md in 78f5ad7 before correction. No helper agents are used.

Sequence Work into Verifiable Units shaped the test/fix commit order. C2 and C5 regressions were both committed before shared lifecycle changes. Model the Domain kept errno classification at existing operation boundaries and writer identity/suffix comparison in projection. Test Behavior, Not Implementation shaped source/state/registration/permission and actual child controls. Prove It Works requires the later clean-tree product record; controlled tests never substitute for provisioned acceptance.

Throughput checkpoint. All six scoped units have passing evidence. All standalone H2/H1/Node/product-scope static checks passed. The clean-tree product recorder completed with exactly the pending protected approvals. Completion publication remains.

## Per-finding evidence

New regressions live in tests/test_role_worktrees_round3.py. Commands use uv run --locked pytest -q, the named file(s)/nodes and --tb=short. Per-item selections are intentional; final standalone suites have no selection or early stop.

### C1

Response: fixed. Use existing ancestor identities and the reserved suffix for writer holdout comparison. Resolve supported host aliases and tracked case/directory chains without opening holdout content. Cover create, refresh and status, absent/empty targets, descendants, dot/relative paths and Unicode spellings; retain public/unrelated link controls.

Tests: test_writer_holdout_aliases_refuse_before_publication.

- 41aabfb259a92de356f7b98b09d91f5798cbe9d0 test(H2): failing regression for C1
- 1861c74b1122256630aaf45e27319b8ef471f502 fix(H2): C1 resolve writer holdout aliases by host identity

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C1-failing.log.

```text
30 failed, 6 passed in 22.91s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'holdout_aliases or writer_holdout or C3_writer or writer_secret or reader_public_directory' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C1-passing.log.

```text
62 passed, 372 deselected in 35.61s
```

### C2

Response: fixed. Preserve ENAMETOOLONG as exit 1 unsupported_path at existing metadata, lifecycle, runtime, execution and acceptance boundaries. Preflight planned generations/output paths; release known unstarted ownership on output-path failure. Preserve other error classes and ordinary revision-refusal initialization behavior.

Tests: test_composed_and_derived_long_paths_keep_unsupported_path; test_C2_metadata_open_errno_is_operational; test_C2_generation_errno_preserves_resources; test_C2_output_errno_releases_unstarted_ownership; test_C2_host_derived_generation_refuses_before_initialization.

- a94f4dd1506bf6b424a85c14149c5b48bf816297 test(H2): failing regression for C2
- 10dccb6e8e9e207577b42e25e533c8da004c2986 fix(H2): C2 preserve host path-limit refusals across derived operations
- 4dec30709c50334f45869377ab9ec15c0bdf9a7a test(H2): failing regression for C2 output probes and prior refusals
- f45de31a43e194ee52d0ea97313424a21d20fd08 fix(H2): C2 preserve prior refusal boundaries and release unstarted output probes

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'composed_and_derived or C2_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C2-failing.log.

```text
14 failed, 36 deselected in 4.77s
9 failed, 9 passed in 10.41s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'composed_and_derived or C2_ or unsupported_long or C6_malformed or generation_mkdir_failure or writer_holdout_links or hidden_raw' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C2-passing.log.

```text
45 passed, 226 deselected in 38.90s
86 passed, 223 deselected in 64.99s (0:01:04)
```

### C3

Response: fixed. Normalize literal spelling to NFC and use a Unicode word boundary for the existing hyphen/bracket exemption. Preserve supported credential URI/assignment/flag recognition and --no-password controls across argv, absolute paths and required/optional profile declarations.

Tests: test_unicode_literal_password_ids_match_ascii_controls.

- 907804d7ee2b82124fb29ade9b9b51818e4a9a7b test(H2): failing regression for C3
- 4ecfe83f64fcec43bf2418a66ec51f27c1560a1b fix(H2): C3 preserve literal ID exemptions across Unicode scripts

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'unicode_literal' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C3-failing.log.

```text
4 failed, 1 passed, 76 deselected in 1.34s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round1.py -k 'unicode_literal or password_assignments or ordinary_argument or credential_token or safe_argument' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C3-passing.log.

```text
94 passed, 385 deselected in 17.90s
```

### C4

Response: fixed. State the writer create/refresh/status link-refusal policy, exit 1 excluded_revision, host aliases/chains and no holdout-content reads in development docs and module instructions. Behavior-first tests verify each refusal and unchanged state/registration before checking the documented policy relationships.

Tests: test_documented_writer_holdout_link_refusal.

- ed6f21adbaea46f3c16e823bc82eab09700873e7 test(H2): failing regression for C4
- e752d19cd6c311ce4dbc85b03b6b2156d7af3224 fix(H2): C4 document writer holdout link refusal and aliases

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'documented_writer' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C4-failing.log.

```text
6 failed, 81 deselected in 3.48s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'documented_writer or holdout_aliases' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C4-passing.log.

```text
42 passed, 45 deselected in 19.60s
```

### C5

Response: fixed. Seal source parents on generation mkdir failure and before readiness validation. Clean up only a generation created by the current attempt. Validate role/source/root placement ancestors. Cover both readers, absent create/refresh, ENOSPC/EDQUOT/EIO/ENAMETOOLONG/collision, old-generation rename refusal, retries and downstream controls.

Tests: test_generation_mkdir_failure_preserves_ready_parent; test_C5_readiness_refuses_writable_placement_ancestor.

- a2f2f9b47c806047c0b93bc203b171bdb4f42fbb test(H2): failing regression for C5
- b4a4a78ed02424e64b256b676b8c6bfbb2177590 fix(H2): C5 reseal generation parents before readiness and on failure

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'generation_mkdir_failure or C5_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C5-failing.log.

```text
26 failed, 50 deselected in 21.69s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'generation_mkdir_failure or C5_ or preparation_encoding' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C5-passing.log.

```text
36 passed, 235 deselected in 38.59s
```

### C6

Response: fixed. Document the intended strict UTF-8 requirement for the entire tracked tree, including hidden and fixed-excluded entries. Preserve runtime refusal, excluded-blob isolation and older ready assignment validation. Synthetic raw-tree cases span all roles and create/refresh with visible, unselected review, answers and implementor paths.

Tests: test_hidden_raw_git_names_follow_approved_policy; test_C6_whole_tree_path_encoding_documentation.

- fe1c312aea0c35254f59409811a82305c8f3c4e8 test(H2): failing regression for C6
- 22c3a96f06764cff2d8b475dfea8c46fdc5bb3c7 fix(H2): C6 document the whole-tree UTF-8 pathname boundary

Failing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py -k 'hidden_raw or C6_' --tb=short`. Exit 1.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C6-failing.log.

```text
2 failed, 24 passed, 87 deselected in 18.90s
```

Passing command: `uv run --locked pytest -q tests/test_role_worktrees_round3.py tests/test_role_worktrees_round2.py -k 'hidden_raw or C6_whole or non_utf8 or C5_supported' --tb=short`. Exit 0.

Log: .scratch/pilot-roadmap/implementor/H2-r3-fix-C6-passing.log.

```text
36 passed, 272 deselected in 24.36s
```

## Evidence and scope notes

C2 has two red/green brackets. The initial command selected composed_and_derived or C2_; its first passing selection additionally included unsupported_long, C6_malformed and generation_mkdir_failure. The supplemental failing command explicitly ran tests/test_role_worktrees_round3.py::test_C2_output_errno_releases_unstarted_ownership and tests/test_role_worktrees_round2.py::test_writer_holdout_links_refuse_before_checkout. It exposed one unstarted output-probe ownership case and eight earlier create-refusal initialization cases. The supplemental test commit precedes the final C2 fix. Both summaries remain in the committed C2 logs. The final passing command listed above includes those controls plus hidden-name preservation.

C5's failing tests precede both lifecycle fixes. Its errno matrix focuses on rollback/permissions and accepts the old sanitized or OS exception shape; the independent C2 matrix asserts exact path-limit code/reason. The role parent is resealed before readiness validation as well as in finally. A collision directory is never considered created by this attempt and its sentinel remains intact. No unmanaged path is force-cleaned.

C6 runtime refusal is intentional. Its authoritative pre-fix run has 24 passing behavior cases and two documentation failures. The blob observation excludes the candidate's synthetic blob while allowing validation to read public blobs from supported A; requiring zero public reads would contradict the older-assignment validation contract. Create cases also cover an initialized absent assignment, and refresh cases demonstrate that supported A still runs after rejecting B. No excluded content is opened.

C4 checks behavior first and then operation/refusal/code/metadata/content-read relationships in the policy paragraph, rather than requiring an exact sentence. C1's matching documentation is delivered in C4's separately tested doc commit. Module instruction bytes remain subject to exact human protected approval; no approval is inferred.

## Final verification

All standalone product-scope checks passed sequentially with comparison base b662c7a346cda5e62b6013fac5a0904d6905162c. Exact commands, process durations and logs are retained in H2-r3-fix-verification.json.

- focused. `uv run --locked pytest -q tests/test_role_worktrees.py tests/test_role_worktrees_entry.py tests/test_role_worktrees_round1.py tests/test_role_worktrees_round2.py tests/test_role_worktrees_round3.py --tb=short`. Exit 0; duration 585.591 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-focused.log.
- h1. `uv run --locked pytest -q tests/test_h1_corrections.py tests/test_h1_guard.py tests/test_h1_integration.py tests/test_h1_record.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_h1_round4.py tests/test_h1_round6.py --tb=short`. Exit 0; duration 309.768 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-h1.log.
- node. `node --test tests/client/api.test.mjs tests/client/freshness.test.mjs tests/client/i18n.test.mjs`. Exit 0; duration 0.1 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-node.log.
- ruff. `uv run --locked python -m ruff check src tests tools`. Exit 0; duration 0.139 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-ruff.log.
- docs. `uv run --locked python tools/check_docs.py`. Exit 0; duration 0.107 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-docs.log.
- catalog. `node tools/check_client.mjs`. Exit 0; duration 0.038 seconds; log .scratch/pilot-roadmap/implementor/H2-r3-fix-catalog.log.

The H2 suite has 698 passed in 585.22s and the H1 suite has 972 passed in 309.38s. Both have zero failures/errors/skips/deselections. Node has 49 pass, zero fail/cancelled/skipped. Product-scope lint, documentation and client catalogs exit 0. No full suite is filtered, stopped early or replaced by a reused result.

The product recorder ran on clean committed SHA 87ddbff5b9dae4dc3ec4bdfe609ddd2ec8c0391e as `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked python tools/check_record.py --label H2-r3-fix`. Exit 1 CHECK_FAILED. Wrapper duration 1.519 seconds; recorded child duration 1.052943 seconds. Its only diagnostics are PROTECTED_CHANGE on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. No other guard diagnostic appeared. No approval was installed or inferred.

Record: .scratch/pilot-roadmap/harness/check-records/87ddbff5b9da-1794961294903798000-9bfc498eefa3491d907221575c72d484.json.

Identity: 612a2e9342790f9b37f87209b7b823c3828424c4b8ef6179fbedf406f412fe34.

Command capture: .scratch/pilot-roadmap/implementor/H2-r3-fix-record-command.log. Process metadata: .scratch/pilot-roadmap/implementor/H2-r3-fix-recorder-run.json. Integrity verification: .scratch/pilot-roadmap/implementor/H2-r3-fix-record-integrity.json.

The record has source_unchanged=true and valid=true. Validity describes a structurally valid failed attempt, not a green shared check. Shared Python/Node stages are not_run and their counts are null because the guard refused before those stages. Standalone counts remain separate evidence and are never substituted into the record.

Verified actual raw-log/frame hashes, the attempt digest, matching identity-latest and SHA pointers, and exactly one appended index row with the prior byte prefix unchanged. All recorder artifacts are committed as generated, without hand editing. Product bytes remain unchanged since f45de31; subsequent commits contain evidence/completion artifacts only.

## Remaining authority and limits

No real managed role worktree, real database/holdout, provisioned-database run or paired-reader acceptance is attempted. Fixtures use temporary repositories and controlled connections/processes. No real credential file or environment value is printed. The real h1-trust store is never written. Coordinator-owned tools, roles.json and templates remain unchanged; the integration handoff contains caller facts only.

Fresh exact human protected approval, coordinator activation, operator database provisioning, actual full paired-reader database/overlap acceptance and human close sign-off remain pending. A known protected guard refusal is not a green shared check and cannot close H2.

## Product diff from dispatch entry

```text
 docs/development.md                 |   6 +-
 tests/test_role_worktrees_round3.py | 288 ++++++++++++++++++++++++++++++++++++
 tools/role_worktrees/AGENTS.md      |   4 +
 tools/role_worktrees/acceptance.py  |   4 +-
 tools/role_worktrees/cli.py         |   7 +-
 tools/role_worktrees/execution.py   |  23 ++-
 tools/role_worktrees/layout.py      |  32 +++-
 tools/role_worktrees/model.py       |  34 ++++-
 tools/role_worktrees/permissions.py |  10 +-
 tools/role_worktrees/projection.py  |  41 ++++-
 tools/role_worktrees/runtime.py     |   5 +-
 11 files changed, 425 insertions(+), 29 deletions(-)
```
