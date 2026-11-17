# H2 implementation report

H2 gives the coordinator three managed source assignments, separates writable outputs from reader source, and binds managed jobs to separate operator-provisioned test databases. This dispatch implements the repository interface and controlled verification. H2 closure still requires coordinator activation, human approval and real provisioned acceptance.

Entry/base: b662c7a346cda5e62b6013fac5a0904d6905162c. Branch: integration/pilot-roadmap. No push.

## Implementation

- tools/manage_role_worktrees.py exposes create, status, refresh, remove and run. tools/accept_role_worktrees.py is the separate explicit provisioned acceptance entry point.
- tools/role_worktrees/model.py validates bounded non-secret schema-1 layout/state and existing herdr terminal metadata. projection.py selects exact Git entries before checkout, applies finite NFC/casefold exclusions, checks required docs/monitored inputs and safe links, and uses per-worktree skip flags without shared configuration changes.
- layout.py owns publication, clean writer fast-forwards, detached reader generations and fail-fast role admission. permissions.py probes ordinary writes under the actual identity and validates source/index/modes plus exposed Node dependency identity. Runtime dependencies and all managed caches are external.
- database.py accepts finite explicit local connection parameters, scrubs conflicting bindings and holds a real database lease through a private helper. The helper checks three lock namespaces and the fourth review-connection negative control. It prints no connection values.
- execution.py distinguishes tool/launch/child/signal results, retains external logs and ownership through descendants, and preserves uncertain starting/active leases. routing.py emits exact source/input/output/generation/dispatch facts and matches completion identity without editing coordinator callers.
- acceptance.py invokes two actual full shared-check commands at the requested candidate/base, observes live pytest processes in both open Python stages, requires valid complete counts and all stage exits, hashes logs/events and verifies unchanged source. Missing prerequisites or incomplete evidence is nonzero. Controlled tests of this evaluator are not real acceptance.
- docs/development.md adds setup and operational boundaries. The new module has AGENTS.md and a relative CLAUDE.md symlink. The coordinator handoff is H2-integration-handoff.md.

Model the Domain shaped the explicit role/generation/profile records and admission ownership. Prove It Works kept actual write probes and separately identified controlled evidence, pending activation and pending real acceptance.

## Acceptance evidence map

Primary row-by-row collected coverage for all 125 rows is in H2-r1-row-map.md. Names below refer to tests/test_role_worktrees.py unless stated otherwise. Pending real obligations remain pending even where a controlled case exists.

| AC | Tests and evidence | Remaining acceptance |
| --- | --- | --- |
| AC1 | test_layout_roundtrip; test_cli_and_paths; test_refusal_preserves_owned_state | Coordinator lifecycle use after activation |
| AC2 | test_layout_roundtrip[R35]; test_R112_writer_branch_preconditions; test_R82_R112_R113_writer_preservation | Actual writer handover |
| AC3 | test_layout_roundtrip[R01/R06/R61]; test_literal_unicode_paths; failed-refresh preservation | Real pinned reader setup |
| AC4 | test_actual_identity_read_only covers both roles and all seven operations; enforcement also probes source-root rename; test_refusal_preserves_owned_state[R115] | Repeat under deployed worker identity during setup |
| AC5 | test_projection_inputs; test_R51_R58_R90_R93_initial_refresh_exclusion_matrix; literal/collision Unicode controls | Actual selected candidate visibility |
| AC6 | test_projection_inputs; test_R88_R89_R93_missing_required_and_monitored_conflicts | Coordinator's exact phase-input configuration |
| AC7 | test_R19_R20_R23_R28_R31_R86_routing_port; test_actual_identity_read_only; external run logs and cache tests | Activated request/result routing |
| AC8 | Root/holdout boundary and historical-holdout refusal cases; synthetic content-read spy | External operator holdout reservation |
| AC9 | test_connection_boundaries; test_R05_missing_binding_refuses_before_process; managed command ports | Three actual bindings |
| AC10 | test_connection_boundaries; test_R16_R69_R99_private_helper_failure_and_lease | Real positive/negative advisory-lock evidence |
| AC11 | test_R70_R116_acceptance_evaluator_uses_full_commands rejects missing overlap, failed child, zero counts and failed stage | Two full actual overlapping reader suites |
| AC12 | test_R62_R97_run_owns_admission_until_child_stops; test_R99_database_lease_busy_starts_no_child; sticky lease cases | Activated review-pool routing |
| AC13 | Strict parser, finite DSN/environment cases, missing binding and helper-failure secrecy controls | Operator supplies values privately |
| AC14 | Native temporary Git lifecycle, dirty/stash/branch preservation, path/alias and failed-preparation cases; descendant/start interruption cases | Operator/coordinator recovery where needed |
| AC15 | Bounded metadata, JSON depth/byte/number/schema cases; literal Unicode names/collisions; state-version drift | None specific beyond real setup |
| AC16 | test_R19_R20_R23_R28_R31_R86_routing_port maps all three roles and retains terminal metadata; generation/dispatch completion matching | Actual render/dispatch/wait/preflight integration |
| AC17 | Sparse reader remains unrecordable; H1 suites retained; test_role_worktrees_entry.py runs all new H2 units through actual shared Python/recorder boundaries in a synthetic fixture | Product record after fresh approval; no reader recorder exception |
| AC18 | test_R67_R114_pinned_python_and_external_cache; dependency link/mode/signature drift; pinned commit byte checks | Locked dependency setup and full reader source checks in provisioned acceptance |
| AC19 | Default controlled tests require no extra DB or skips; docs checks and instruction symlink checks; exact handoff | Coordinator activation and mandatory separate acceptance |
| AC20 | Synthetic protected-file refusal plus the actual product recorder's expected two-path refusal | Human grants for the exact two new instruction files and H2 close sign-off |

## Verification

- `uv run --locked ruff check src tests tools`: exit 0; H2-r1-lint.log.
- `uv run --locked python tools/check_docs.py`: exit 0; H2-r1-docs.log.
- `node tools/check_client.mjs`: exit 0; H2-r1-catalog.log.
- `node --test tests/client/*.test.mjs`, expanded to the sorted explicit file list: exit 0, 49 passed, zero failed/cancelled/skipped; H2-r1-node.log.
- `uv run --locked pytest -q tests/test_h1_*.py --tb=short`, expanded to the explicit file list: exit 0, 972 passed in 302.99s; H2-r1-h1.log. Exact commands/durations are in H2-r1-verification.json.

- `uv run --locked pytest -q tests/test_role_worktrees.py tests/test_role_worktrees_entry.py --tb=short`: exit 0, 186 passed in 207.31s; H2-r1-unit.log. This includes the controlled shared-check/recorder execution of the new H2 units. Lint and docs checks were repeated after the final runtime/doc additions and passed.

Implementation commit: 058ea0e95eb524ac31ec230c6858ab4711c0be70, 18 product files and 1,989 additions. All changed product files are new except the 36-line append to docs/development.md. Existing tests were unchanged.

Controlled evidence/handoff commit: 0367fea9eaf545f17cd8118bd3dcc6e22178d992. This is the exact SHA executed by the product recorder. Later commits contain scratch evidence/completion only. No record was hand-authored or altered.

The earlier failing boundary run is retained in H2-r1-boundary-regression.log. It exposed a bytes/text error in process-group state inspection; the current code uses bytes consistently. Subsequent tests also cover interruption before database-helper readiness, writer-tip attribution and inherited import/runner/uv-dotenv sanitation.

## Boundaries and handoff

No real managed role worktree, real database or real holdout directory was created. Default tests use temporary repositories, synthetic sentinel names/content and controlled connection/process ports. No real dotenv/credential file or real holdout content was opened, no environment values were printed, and the real H1 trust store was not written.

Existing application owners, SQL, tests/conftest.py, existing tests, H1 code/checker, CI, dependency manifests, roles.json, harness templates and coordinator-owned tools remain unchanged. Existing H1/client development text remains intact before the appended H2 section.

Actual coordinator-owned activation rows R19–R23, R28–R32 and R86 are not completed by the controlled routing fixtures. Actual R68–R70/R85/R87/R116 provisioned lock/source/paired-suite evidence is not claimed. Locked dependency commands are installed but were not run in real managed sources. If real checks expose the known cross-database pg_locks observation problem or another incompatibility, retain the failed attempt and request specific scope/approval; no application SQL or existing test was changed here.

Sparse readers continue to fail the product recorder's DIRTY_TREE rule. The two new instruction files require fresh exact human approval. Product recording must use the full writer/control checkout; paired acceptance must use actual full reader checks and cannot reuse a record.

## Product recorder

Command: `SMI_CHECK_BASE=b662c7a346cda5e62b6013fac5a0904d6905162c uv run --locked python tools/check_record.py --label H2-r1`. The explicit dispatch baseline compares the entire H2 implementation, including the new protected files. No HEAD~1 metadata-only comparison was substituted.

Result: CHECK_FAILED, process exit 1, recorded child exit 1. The guard reports exactly PROTECTED_CHANGE on tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md. No other diagnostic occurred. This is the dispatched expected pending-human-approval refusal, not a green shared check.

Attempt: .scratch/pilot-roadmap/harness/check-records/0367fea9eaf5-1794912373747935000-5922d2b5d3bd42e39995cf2930d54a5d.json

Command capture: .scratch/pilot-roadmap/implementor/H2-r1-record-command.log. The immutable attempt names its raw log and frames. SHA is 0367fea9eaf545f17cd8118bd3dcc6e22178d992; baseline is b662c7a346cda5e62b6013fac5a0904d6905162c. Duration is 0.5563745829858817 seconds. valid=true means the failed attempt is structurally valid, not that checks passed; source_unchanged=true. Python and Node stage states are not_run and all their product-record counters are null. Independent direct-test counts above are not substituted into the record.

Verified actual log/frame SHA-256 values, the index attempt digest, and the unchanged previous index byte prefix plus exactly one new row. All generated attempt/frame/log/latest/pointer/lock/index files are retained and committed. The real trust store was never written. Fresh exact human approval, operator provisioning, coordinator activation and the actual two-reader acceptance remain outstanding.
