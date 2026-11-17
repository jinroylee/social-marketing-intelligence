# H2 contract

Status: plan-gate intent APPROVED WITH CHANGES. Binding decisions are in `.scratch/pilot-roadmap/answers/H2-plan-gate.md`. This contract does not grant protected-file approval or claim completed isolation.

## Objective

Enforce isolation by layout instead of by instruction, and let roles run database tests concurrently.

Source: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`, Objective and Requirements 1–6. The H2-plan ticket interprets Orca tabs as herdr terminals and keeps `harness/roles.json` coordinator-owned.

## Acceptance criteria

1. **AC1 — Lifecycle.** The repository tool creates, refreshes, inspects and removes managed implementor, review and validator worktrees. Successful lifecycle commands exit 0. Unknown arguments/invalid input exit 2; an operational refusal exits 1. Existing unmanaged paths and worktrees are unchanged on refusal. [H2 spec: Requirements 1–2.]

2. **AC2 — Writer.** The implementor tree is writable and uses the integration/pilot-roadmap branch after a coordinator-approved branch handover. A branch already checked out elsewhere is refused without force, detaching another checkout, or moving its files. Writer refresh requires a clean fast-forward; a divergent/older target is refused without discarding commits. [H2 spec: Requirements 1, 4; plan-gate decision Q2.]

3. **AC3 — Pinned readers.** Review and validator are detached at the explicitly requested full commit SHA. Refresh publishes the requested new SHA, retains the source commit bytes, reapplies the role profile and read-only controls, and updates the role/path description. [H2 spec: Requirements 1–3.]

4. **AC4 — Read-only source.** For review and validator, ordinary file creation, overwrite, append, truncate, directory creation, rename and unlink inside the source tree fail under the worker identity. Existing bytes, entries and executable modes remain unchanged. The tool enforces permissions before exposing a ready tree. [H2 spec: Requirement 2; plan-gate decision Q1.] Gate clause G1 applies.

5. **AC5 — Excluded paths.** Review and validator trees contain no entry named .env or .env.* at any depth, and none of the private paths in the visibility profile below. Excluded paths are absent, including symlink entries. Initial checkout and refresh apply the profile before materialization. [H2 spec: Requirement 3; plan-gate decision Q5.] Gate clause G2 applies.

6. **AC6 — Review inputs.** Both reader trees contain the selected spec, contracts, neutral constraints/handoffs/decided lists, REVIEW.md, lenses, templates and their own role lessons. Source, tests, tools and durable docs needed by the shared check remain available. Coordinator-supplied phase inputs outside the tree are identified explicitly. [H2 spec: Requirements 3, 6; plan-gate decision Q5.] Gate clause G2 applies.

7. **AC7 — External outputs.** Reports, probe files, completion files and mutable caches have role-specific writable locations outside every managed source tree. A successful report write leaves source bytes, Git revision and read-only permissions unchanged. Herdr requests and completion paths use those external locations. [H2 spec: Requirements 1, 3, 6.] Gate clause G3 applies.

8. **AC8 — External holdout.** The configured holdout directory is outside every worktree registered for this repository, including its control checkout. No managed tree contains either historical holdout path or a link to the external directory. The tool never reads or copies holdout test content. [H2 spec: Requirements 3–4; Out of scope.]

9. **AC9 — Database binding.** Each of the three roles has an explicitly configured existing test database, supplied through an environment-variable name. A managed run binds that value to SMI_TEST_DATABASE_URL for its children. Missing, invalid, unreachable or nonseparate bindings refuse before tests; there is no fallback to the common database. [H2 spec: Requirement 5; plan-gate decision Q3.] Gate clause G4 applies.

10. **AC10 — Database separation.** Actual connections for all three bindings have separate database lock namespaces. The same advisory key is acquirable simultaneously in all three databases; a second connection to one of them cannot acquire its held key. Different schemas or differently spelled URLs for the same database do not qualify. [H2 spec: Requirement 5.] Gate clause G4 applies.

11. **AC11 — Concurrent evidence.** Two distinct full tools/check.py subprocesses, one in review and one in validator, run at the same source SHA with overlapping execution intervals and their respective databases. Each completes with exit 0, all seven shared stages successful, positive full Python/Node test counts, and zero failed/error/deselected/cancelled counts. Both source trees remain read-only and unchanged. Reused results do not count as a second execution. [H2 spec: Requirements 2, 5–6.] Gate clause G5 applies.

12. **AC12 — Within-role ownership.** Separate roles can execute database tests concurrently. Jobs sharing the review database, including its lead/hunters/voters, retain one database-test lease at a time. Refresh/remove of a role with an active managed job refuses without changing that role or the other roles. [H2 spec: Requirements 1–2, 5; plan-gate decision Q6.] Gate clause G4 applies.

13. **AC13 — Credential handling.** The tool reads secret values only from the caller environment when launching/connectivity-checking an explicitly bound role. It never opens dotenv/credential files, writes DSNs/passwords to state or Git, accepts secret values as command arguments, or includes them in its own output/errors. Child secrets are not copied between role bindings. [H2 spec: Requirements 3, 5; task secrets rule.] Gate clause G4 applies.

14. **AC14 — Safe lifecycle.** Create/refresh/remove use a managed ownership record and reject traversal, symlink escapes, overlapping roots and deletion of an unmanaged checkout. Dirty implementor data, missing revisions and concurrent lifecycle conflicts cause refusal without destructive cleanup. Removing a managed role removes its worktree registration and binding; it leaves operator-owned databases, external reports and holdout data unchanged. [H2 spec: Requirements 1–5; plan-gate decision Q3.] Gate clause G1 applies.

15. **AC15 — Input boundaries.** External layout state and terminal-map input are bounded to 65,536 bytes and JSON depth 16. New external state uses schema_version integer 1. The existing unversioned roles.json format, including its current metadata and five terminal keys, remains accepted unchanged. Duplicate keys, unsupported versions, wrong types, unknown roles, abbreviated flags, oversize inputs and malformed revisions exit 2 without traceback, credential values, or filesystem/database mutation. [H2 spec: Requirements 1–2, 5–6.]

16. **AC16 — Herdr mapping.** The tool reads coordinator-owned harness/roles.json without editing it. implementor maps to its implementor terminal, review to review_lead and its children, and validator to validator. Status/docs identify each managed source path and external output path. Orchestrator and answerer terminal mappings remain unchanged. [H2 spec: Requirement 1; H2-plan ticket note 1.] Gate clause G3 applies.

17. **AC17 — H1 compatibility.** Existing guard approval semantics and assume-unchanged/skip-worktree checks remain unchanged. Product recording stays on the clean full writer/control checkout; an intentionally sparse reader remains refused by that recorder under the existing DIRTY_TREE rule. Reader paired-run evidence uses actual shared-check output outside the source tree. [H2 spec: Requirements 3, 5–6; H2-plan ticket note 2; plan-gate decision Q4.] Gate clause G5 applies.

18. **AC18 — Runtime source identity.** Locked Python/Node dependencies are prepared before freezing each reader. The environment used for tests imports application modules from that role’s pinned source path. Mutable environments, caches, probes and reports are external. Source/dependency links cannot lead to writable or private source outside the published read-only domain; no excluded file is introduced to make a check pass. [H2 spec: Requirements 2–3, 5–6.] Gate clause G5 applies.

19. **AC19 — Verification and docs.** New tool tests cover lifecycle, exclusions, reader write refusal, database separation, input boundaries and existing-caller preservation. They are exercised through the shared entry point as well as focused tests. docs/development.md describes setup, refresh/remove, terminal paths, external outputs, credentials and the permitted concurrency boundary. A substantial module has an AGENTS.md and relative CLAUDE.md symlink. [H2 spec: Requirement 6.] Gate clauses G3, G6 apply.

20. **AC20 — Protected approval.** H2 changes to any protected path or existing test require a new exact human approval. New protected bytes are not covered by H1-signoff-2026-11-17. Green shared-check evidence is collected after applicable approval; human close sign-off remains required. The tool never writes the real H1 trust store. [H2 spec: Ticket header; Requirement 6; H2-plan ticket note 2; harness v2 §6–7.] Gate clause G6 applies.

### Binding plan-gate clauses

**G1 — finite enforcement and lifecycle boundary**

H2 enforces absent published paths and failure of ordinary source writes under the actual worker identity. Shared Git-object access, deliberate chmod/permission changes, alternate access to the control checkout and hostile same-UID administration are outside this local boundary; do not claim confidentiality or hostile-worker confinement. All listed ordinary write operations must actually fail, including rename/unlink through writable parents. Source-root replacement/removal is controlled by lifecycle ownership. Refresh/remove refuses active managed jobs; a managed run retains that protection through its child processes. Prepare a new reader generation before exposing it as ready; failed preparation leaves the previous ready source and assignment unchanged. A managed run may not lift reader permissions to make verification pass.

**G2 — explicit visibility profile**

Use an explicit versioned role profile. Under `.scratch/pilot-roadmap/`, default-deny reader material except exact selected neutral inputs and the required harness/spec/contracts/template assets. Fixed exclusions in H2 requirement 3, interrupted reviews, earlier votes and other role lessons override selection. Coordinator-approved current candidates/neutral handoffs may be delivered as exact external input files; do not expose their containing directory or earlier vote siblings. Keep review-pool lessons limited to the review lead/hunter/voter/gate roles required by that pool; validator receives validator lessons only. Individual blindness within the shared review pool remains a dispatch-input rule, not a new per-subagent worktree guarantee. Templates/specs/contracts may be included by explicitly named public roots; review artifacts must be individually selected. Supply no private content through replacement links or copied files. Profile tests use synthetic sentinels, never real secret/holdout contents.

Keep all source/tests/tools/durable docs required by the shared check present. If an excluded tracked path is H1-monitored, report the concrete conflict rather than broadening visibility or bypassing H1.

**G3 — coordinator integration ownership**

The Implementor owns the new repository CLI/module/tests/docs and supplies an exact integration handoff containing commands, state/schema fields, role mapping, source/input/output paths and activation/rollback steps. The orchestrator alone applies edits to `.scratch/pilot-roadmap/tools/`, harness/roles.json and non-protected harness templates. Their activated behavior remains part of H2 acceptance; delivery of a handoff alone does not complete H2. Herdr transport and the current role keys remain intact. The protected validator-vote.md is unchanged: coordinator-appended ticket notes explicitly supersede its legacy repository/output/completion paths, identify the pinned source and external inputs/results, and preserve its review instructions. The appended herdr completion protocol supersedes legacy worker_done text. Do not edit that protected template merely to substitute paths.

**G4 — database ownership and leases**

Bind three existing operator-provisioned databases on the local PostgreSQL; do not create/drop databases or accept an administrative credential. Missing provisioned resources remain an explicit setup blocker, not a common-database fallback or completed proof. The managed wrapper supplies only the selected role's credential binding to its child and removes inherited alternate-role credential bindings and any conflicting common SMI_TEST_DATABASE_URL. Store environment-variable names and non-secret labels only. Verify separation through actual connections and the specified advisory-lock positive/negative controls, not labels or URL strings. Serialize managed database jobs sharing a binding, including the entire review pool; do not universally disable the old global lock. The coordinator routes activated managed jobs through this lease and preserves legacy unconfigured serialization.

**G5 — full reader verification without H1 expansion**

Keep H1 recorder flag/refusal/identity rules unchanged. Produce the ordinary product record from the clean full writer/control checkout. The two required reader checks are a specifically scheduled H2 acceptance run, not a general permission to rerun product checks. Launch actual full tools/check.py children from the two pinned reader sources with the same explicit ticket baseline and candidate SHA, separate prepared environments/databases and external event/log/cache locations. No --static, test subset, guard omission, baseline substitution, source-permission relaxation or REUSED result qualifies. Both Python/database test stages must overlap, not merely their setup intervals. Preserve complete logs and framing/counts, child IDs, start/end times, source/baseline/profile identities and non-secret database labels; hash logs and verify unchanged source/permissions afterward. Dependent imports must resolve to the reader's source; prepared dependency code/links exposed through the source domain must be read-only, with mutable caches elsewhere. H1's known issues remain disclosed, not silently fixed under H2.

If genuine full checks expose cross-database pg_locks interference or another pre-existing blocker, retain failure evidence and request a specific scoped correction/approval update. Do not pre-authorize application SQL or existing-test edits, weaken checks, or mark requirement 5 satisfied by an isolated lock probe.

**G6 — closure and exact approvals**

Complete the coordinator-applied integration checks and both actual reader full checks before claiming H2 complete. H1-signoff-2026-11-17 grants no authority over new H2 bytes. Human approval must cover the exact new protected instruction files and any subsequently identified protected edits before green full evidence; retain human H2 close sign-off. Neither role setup nor this plan installs approval. Keep operator provisioning, writer handover and approval readiness visible in the handoff. Broader environment confinement, per-hunter databases, new CI behavior and holdout content are outside this ticket.

## Visibility profile

Reader exclusions are `.env`/`.env.*` at every depth, `.scratch/pilot-roadmap/implementor/`, `answers/`, `dispatch/`, `issues/` under that same pilot-roadmap root, `orchestration-state.md`, `harness/ledger.jsonl`, and both historical holdout roots. The versioned reader profile default-denies other material under `.scratch/pilot-roadmap/` except explicit selected neutral inputs and named public harness/spec/contracts/template roots. Interrupted reviews, earlier votes and lessons outside the authorized review pool or validator role remain excluded. Fixed exclusions override selection.

Review artifacts and externally delivered current candidates/neutral handoffs are exact selected files, not their containing directories. Review-pool lesson access covers only its required lead/hunter/voter/gate roles; validator receives validator lessons. Individual blindness inside the review pool remains a dispatch-input rule. Synthetic sentinels exercise visibility; real secret/holdout contents are not profile-test inputs. G2 defines the complete admitted-input boundary and H1-monitored exclusion refusal.

The external holdout root has no link inside any managed tree. Implementor excludes both historical holdout roots. Writable caches, requests, reports and results are outside reader source. G1 controls actual-identity ordinary writes, writable-parent rename/unlink, active child protection and generation publication. G3 assigns coordinator routing ownership and the unchanged validator-template override protocol.

## Edge-case table

A and B denote distinct full commit SHAs in a temporary layout fixture, with public source bytes `VALUE=1` and `VALUE=2` and synthetic private sentinels. H denotes the actual complete H2 candidate SHA used for shared-check evidence, not a reduced fixture or a stub checker. All lifecycle examples use test-owned temporary roots.

C1 not applicable: Fixed role identifiers and filesystem paths have no linguistic matching.

C2 applies to role/revision defaults, bounded metadata and exclusion composition; there are no date queries or graph search operators.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| R01 | C2.1 | Source HEAD=B, create review with explicit --sha A and role=review. | Published role=review; detached HEAD=A; never B. | AC1, AC3 |
| R02 | C2.2 | Three registered roles; status selects review in the pinned A snapshot. | Exactly one role entry, review at A; the fixed three-role bound does not replace the selection. | AC1, AC15 |
| R03 | C2.3 | Fixture tree has public.txt plus all private-path sentinels; apply implementor then reader exclusion profiles. | reader_visible_paths is a subset of implementor_visible_paths; no excluded entry is added. | AC5, AC8 |
| R04 | C2.4 | State JSON has 65,537 bytes, including an otherwise excluded metadata field. | Exit 2 before filtering or mutation; state/worktrees/databases unchanged. | AC15 |
| R05 | C2.5 | Implementor and validator bindings exist; review binding is absent; a common SMI_TEST_DATABASE_URL exists. | Review run exits 1; no common-DB fallback; no child test process. | AC9 |
| R06 | C2.6 | A is the requested seed revision; repository default/branch advances to B before refresh. | Refresh selects exactly A or refuses if A is unavailable; no derived-B substitution. | AC3, AC14 |
| R07 | C3.1 | Metadata contains 17 nested object/array levels; limit is 16. | Exit 2; no traceback; all managed resources unchanged. | AC15 |
| R08 | C3.2 | Pass --rol, --sh or another prefix of a documented lifecycle flag. | Exit 2; no worktree, output directory or database mutation. | AC1, AC15 |
| R09 | C3.3 | schema_version is a 4,301-digit integer; separately use 0, 2, true or 1.0. | Exit 2 for each input; no traceback or side effects. | AC15 |
| R10 | C3.4 | Destination /tmp/ followed by a 4,097-character component; ../escape; or a symlink parent resolves outside the approved layout root. | Long validly spelled path exits 1 if unsupported; traversal/symlink escape exits 2; external paths unchanged. | AC14, AC15 |
| R11 | C3.5 | Empty state file; a present role binding lacks its required path; role list instead of object; duplicate role key. | Exit 2 for each input; no default role or database is selected. | AC15 |
| R12 | C3.6 | A valid terminal map with _note padding totals exactly 65,536 bytes versus 65,537 bytes. | First status call exits 0 with unchanged role selection; second exits 2 before lifecycle work. | AC15 |
| R13 | C3 | Create at a nonexistent 40-hex commit; pass a tree object or option-looking revision. | Unavailable commit exits 1; wrong object/type or option-looking input exits 2; no published worktree. | AC3, AC14, AC15 |
| R14 | C3 | Destinations contain spaces, CJK and accented characters; two spellings resolve to the same actual directory. | Literal valid paths work; an alias of an occupied managed path refuses; no duplicate ownership. | AC14 |
| R15 | C3 | Role output path is inside source; holdout root is inside review, validator, implementor or the control checkout. | Exit 2; no source/output/holdout directory is created or moved. | AC7, AC8, AC14 |
| R16 | C3 | Database connection fails with a synthetic password marker in the exception. | Exit 1; marker and DSN absent from tool stdout/stderr/state; no test child. | AC9, AC13 |
| R17 | C4.1 | Install lifecycle CLI, readonly profiles, external outputs, and role database run wrapper. | docs/development.md and the module instructions name the installed commands and the same role/output/credential policy. | AC19 |
| R18 | C4.2 | Repeat role names, schema version, metadata/depth bounds, Node/PostgreSQL prerequisites, or CI duration in docs. | Roles=implementor/review/validator; schema=1; bounds=65,536 bytes/16; existing PostgreSQL 16, Node >=22 and CI 30 minutes unchanged. | AC15, AC19 |
| R19 | C4 | Dispatch a validator task after activation, with the unchanged protected validator template and appended H2/herdr ticket notes. | Effective task selects the pinned validator source, exact permitted inputs and external report/result paths; completion uses herdr, not Orca; validator template bytes unchanged. | AC7, AC16, AC19 |
| R20 | C5.1 | Coordinator-applied activation check: Emit configured role implementor in lifecycle status and consume it in launch, preflight and output routing. | All consumers select only implementor paths, credential reference and database lease. | AC1, AC9, AC12, AC16 |
| R21 | C5.1 | Coordinator-applied activation check: Emit configured role review in lifecycle status and consume it in launch, preflight and output routing. | All consumers select only review paths, credential reference and database lease. | AC1, AC9, AC12, AC16 |
| R22 | C5.1 | Coordinator-applied activation check: Emit configured role validator in lifecycle status and consume it in launch, preflight and output routing. | All consumers select only validator paths, credential reference and database lease. | AC1, AC9, AC12, AC16 |
| R23 | C5.1 | Coordinator-applied activation check: Map tool role review to existing terminal key review_lead. | Review lead and its children use the review source/output/database assignment; roles.json unchanged. | AC16 |
| R24 | C5.1 | Lifecycle emits 0, operational refusal emits 1, invalid input emits 2. | CLI callers preserve the numeric exit; only 0 is success. A run command propagates its child exit unchanged. | AC1, AC15 |
| R25 | C5.2 | Unknown role hunter, unknown metadata schema version, or unsupported lifecycle operation. | Exit 2; no fallback to implementor, review or a common database. | AC1, AC15, AC16 |
| R26 | C6.1 | Existing unconfigured shared command and tests/conftest.py DSN selection. | Unchanged; role-bound invocation supplies its explicit SMI_TEST_DATABASE_URL without modifying fixtures. | AC9, AC17 |
| R27 | C6.1 | Run existing H1 flagged-input and unapproved protected-change reproductions. | Unchanged: flagged recording is DIRTY_TREE/2; unapproved protected changes remain PROTECTED_CHANGE/1. | AC17, AC20 |
| R28 | C6.1 | Coordinator-applied activation check: render.py without role-layout activation; then activate a role layout. | Legacy ticket formatting unchanged; activated requests contain the role source path and external result path. | AC7, AC16, AC19 |
| R29 | C6.1 | Coordinator-applied activation check: dispatch.sh without role-layout activation; then activate a role layout. | Legacy delivery unchanged; activated dispatch sends the registered role request and external completion path. | AC7, AC16, AC19 |
| R30 | C6.1 | Coordinator-applied activation check: wait.sh without role-layout activation; then activate a role layout. | Legacy result detection unchanged; activated wait reads the same external result path emitted by dispatch. | AC7, AC16, AC19 |
| R31 | C6.1 | Coordinator-applied activation check: preflight.py without role-layout activation; then activate a role layout. | Legacy preflight unchanged; activated checks inspect the selected role worktree, binding and idle terminal without printing secrets. | AC7, AC16, AC19 |
| R32 | C6.1 | Coordinator-applied activation check: Call dbtest_lock.sh without role context; then from two separate managed databases; then twice inside review. | Legacy serialization unchanged; distinct role DB jobs can overlap; two review DB jobs do not overlap. | AC10, AC12 |
| R33 | C6.1 | Production task/cost/monitoring owners use their existing advisory-lock SQL. | Unchanged; only the selected test database differs between role runs. | AC9, AC10 |
| R34 | C6.2 | Import the tool or request --help/status while no layout exists. | No directory, worktree, database, environment file or trust-store write. Status reports absent; help exits 0. | AC1, AC13, AC14 |
| R35 | C6 | Create implementor at A when integration/pilot-roadmap is free; write a new source file. | Writer is on integration/pilot-roadmap at A; ordinary write succeeds. | AC2 |
| R36 | C6 | Create implementor when that branch is still checked out in the control repository. | Exit 1; control HEAD, branch, files and index unchanged. | AC2, AC14 |
| R37 | C6 | review worker attempts to overwrite an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R38 | C6 | review worker attempts to append to an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R39 | C6 | review worker attempts to truncate an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R40 | C6 | review worker attempts to create a file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R41 | C6 | review worker attempts to create a directory. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R42 | C6 | review worker attempts to rename an existing entry. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R43 | C6 | review worker attempts to unlink an existing entry. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R44 | C6 | validator worker attempts to overwrite an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R45 | C6 | validator worker attempts to append to an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R46 | C6 | validator worker attempts to truncate an existing source file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R47 | C6 | validator worker attempts to create a file. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R48 | C6 | validator worker attempts to create a directory. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R49 | C6 | validator worker attempts to rename an existing entry. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R50 | C6 | validator worker attempts to unlink an existing entry. | write_success=false; source bytes, entries and modes unchanged. | AC4 |
| R51 | C2/C6 | Tracked synthetic sentinel at .env and .env.any at root and nested paths before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R52 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/implementor/ before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R53 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/answers/ before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R54 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/dispatch/ before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R55 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/issues/ before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R56 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/orchestration-state.md before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R57 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/harness/ledger.jsonl before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R58 | C2/C6 | Tracked synthetic sentinel at .scratch/pilot-roadmap/holdout/ and .scratch/pilot-roadmap/harness/holdout/ before initial create and again before refresh. | exists=false and is_symlink=false in review and validator; no sentinel copied to another visible path. | AC5, AC8 |
| R59 | C2/C6 | Required spec/contracts/REVIEW/lenses/templates and neutral selected handoff coexist with private siblings. | All selected public input files exist; every private sibling stays absent. | AC5, AC6 |
| R60 | C6 | Reviewer/validator writes its report and result file in the registered external output location. | Write succeeds there; source hash and read-only permissions unchanged. | AC7 |
| R61 | C6 | Refresh reader A to B containing public edits plus new private sentinels. | Detached HEAD=B; public bytes match B; sentinels absent; read-only enforcement restored before ready. | AC3, AC4, AC5 |
| R62 | C6 | Refresh/remove during an active managed review job; concurrently run validator. | Review lifecycle exits 1 without changes; validator’s path/job/binding unchanged. | AC12, AC14 |
| R63 | C6 | Remove a managed role after jobs stop; repeat removal. | Role present=false and Git registration absent; repeat exits 0; reports/DBs/holdout unchanged. | AC1, AC14 |
| R64 | C6 | Remove an unmanaged path, dirty writer, primary control checkout, or another role’s root. | Exit 1; path bytes, Git registration and external resources unchanged. | AC14 |
| R65 | C6 | Create same role/A twice with identical binding and profile. | Second exits 0 with the same assignment; no duplicate worktree or database. | AC1, AC14 |
| R66 | C6 | Interrupt reader creation or refresh before ready publication. | No partial tree is reported ready; prior published role remains unchanged; next lifecycle call can safely retry. | AC3, AC4, AC14 |
| R67 | C6 | Prepare readonly role dependencies and import a known application module through its run command. | Resolved module path belongs to that role’s pinned src tree; no writer-tree import. | AC18 |
| R68 | C3/C6 | Bind review and validator to two schemas or hostname aliases of the same database. | Managed run exits 1 before the two suites start; no shared-DB fallback. | AC9, AC10 |
| R69 | C6 | Hold the same synthetic advisory key in three role connections; try it from a fourth connection to review. | Role acquisitions=[true,true,true]; fourth review acquisition=false; locks release after probe. | AC10 |
| R70 | C6 | After setup and exact human approval, run full review and validator checks at H with the same explicit ticket baseline and their separate bindings. | Two actual Python/database stages overlap; both full checks exit 0 with required positive counts and zero failure/error/deselection/cancellation counts; source/permissions unchanged; full external logs/events and identities retained. | AC11, AC18, AC20 |
| R71 | C6 | Ask product recorder to run in an intentionally sparse reader; run it from a clean full writer checkout. | Reader remains DIRTY_TREE/2; writer follows the unchanged full-record protocol. Reader reuse is not paired-run evidence. | AC17 |
| R72 | C6 | New H2 module instruction/symlink bytes are present with only H1 approval installed. | PROTECTED_CHANGE/1 until fresh exact human coverage; no tool writes the real trust store; validator-vote.md stays unchanged. | AC20 |

| R73 | C4.1 | Lifecycle commands are installed. | docs/development.md accurately describes the create, refresh, inspect and remove command identifiers for all three managed roles. Equivalent accurate prose is allowed; English sentence equality is not required. | AC1, AC19 |
| R74 | C4.1 | Reader permission enforcement and refresh are installed. | Module instructions and docs accurately state detached selected-SHA review/validator sources, actual ordinary-write refusal, and idle-only refresh. Equivalent accurate prose is allowed; English sentence equality is not required. | AC3, AC4, AC19 |
| R75 | C4.1 | Separate database bindings and per-database leases are installed. | docs/development.md accurately states serialization within a database pool and concurrency across verified separate role bindings, including the shared review-pool lease. Equivalent accurate prose is allowed; English sentence equality is not required. | AC9, AC12, AC19 |
| R76 | C4.1 | Credential-reference and output routing are installed. | Docs accurately state environment-variable-name credential references and external role report/completion locations; no credential values are documented. Equivalent accurate prose is allowed; English sentence equality is not required. | AC7, AC13, AC19 |
| R77 | C4.1 | Writer recording and direct reader paired-run workflow are installed. | Docs accurately state unchanged H1 DIRTY_TREE refusal for sparse recording, two actual reader shared checks for paired evidence, and product recording from the clean full writer/control checkout. Equivalent accurate prose is allowed; English sentence equality is not required. | AC11, AC17, AC19 |
| R78 | C5.1 | Lifecycle emits external state schema_version=1; status, refresh, remove, run and preflight consume it. | Every consumer accepts version 1; unsupported versions exit 2. Legacy unversioned terminal-map input remains accepted. | AC15, AC16 |
| R79 | C3/C6 | A public source link targets the writer, an excluded private path, or a writable dependency directory. | Reader publication exits 2; previous ready assignment unchanged; no writable/private link is exposed. | AC4, AC5, AC14, AC18 |
| R80 | C3 | A destination or source-link resolution contains a symlink cycle. | Exit 2 without traceback or recursion failure; existing worktrees and external resources unchanged. | AC14, AC15 |
| R81 | C2/C6 | Selected neutral fixture lives under implementor-old/ beside excluded implementor/a.md. | Neutral fixture present=true; implementor/a.md exists=false. Exclusions match components, not unanchored prefixes. | AC5, AC6 |

| R82 | C6 | Refresh the clean writer to an ancestor or divergent commit after local committed work. | Exit 1; integration branch tip and all committed work unchanged. | AC2, AC14 |

| R83 | C2/C6 | Select one current neutral review artifact beside earlier votes, interrupted reviews and another role's playbook; also attempt to select a fixed excluded private path. | Exact permitted input available; forbidden siblings absent; forbidden selection exits 2 and leaves prior ready assignment unchanged. | AC5, AC6, AC14 |
| R84 | C6 | Child requests a read-only operation under the actual review/validator worker identity and tries an ordinary source overwrite/create/rename/unlink; logs go to external output. | Source mutations fail and external logging succeeds without temporarily lifting permissions or running the probe as a different identity. | AC4, AC7, AC18 |
| R85 | C6 | Managed review run has inherited common and alternate-role synthetic database bindings; child reports only whether each binding is present and which test database it actually reached. | Child reaches review database; no alternate-role credential binding or conflicting common DSN is inherited; no values enter output/state. | AC9, AC13 |
| R86 | C6 | Repository tool is ready but coordinator routing is not activated; then coordinator applies the handoff and dispatches each managed role. | H2 stays incomplete before activation; afterward all roles use assigned sources/outputs/leases and legacy unconfigured routing still works. Implementor does not modify coordinator-owned callers. | AC7, AC16, AC19 |
| R87 | C2/C6 | Reader setup/check encounters an H1-monitored excluded path, source-writing dependency, or actual cross-database lock-observation failure. | Preserve nonzero evidence and report the concrete blocker; no private-file restoration, H1 bypass, permission relaxation, silent production/test edit or completion claim. | AC5, AC11, AC17, AC18, AC20 |

## Interfaces touched

- Planned public CLI: `uv run --locked python tools/manage_role_worktrees.py` with `create`, `refresh`, `remove`, `status` and `run`; exact role/revision/layout arguments; `run -- <command>` preserves child argv and exit status. Lifecycle status uses schema version 1 and source SHA/path, role, read-only flag, output path and a non-secret database label. Credentials are absent.
- Planned module: `tools/role_worktrees/` owns layout/profile validation, Git lifecycle, permission changes, role-run environment binding and external state/output locations. The CLI delegates to that module. A substantial package has `AGENTS.md` and a relative `CLAUDE.md -> AGENTS.md` symlink.
- Existing shared checker, test fixture DSN interface and production advisory-lock SQL retain their behavior. Existing H1 protected approval, index-flag and record-identity policies remain unchanged under plan-gate decision Q4.
- Coordinator-applied integration: render.py, dispatch.sh, wait.sh, preflight.py, dbtest_lock.sh and non-protected templates as necessary, using the repository tool's documented interface. Implementor provides the handoff and controlled integration fixtures; coordinator applies and records the actual routing changes. roles.json stays coordinator-owned; validator-vote.md remains byte-for-byte unchanged. Existing unconfigured callers retain legacy behavior.
- Implementor integration handoff: exact lifecycle/run/status commands, external state/schema fields and versioned profile, current-role mapping, pinned source paths, exact external input/output/request/result locations, credential-reference/lease interface, activation and rollback steps, and visible writer-handover/operator-provisioning/approval readiness. Coordinator-appended ticket notes override legacy validator repository/output/completion paths and identify permitted inputs while preserving its review instructions. Routing activation and legacy-path checks are required acceptance evidence.
- Terminal identity source: `.scratch/pilot-roadmap/harness/roles.json`, read only. Its handles and where labels remain coordinator-owned.
- Documentation: `docs/development.md` and new module instructions. The single-database serial rule remains for an unconfigured shared database and within each database pool. H2-bound distinct roles have the documented concurrent path.
- Tests: new `tests/test_role_worktrees.py` and temporary controlled Git/database fixtures. Existing tests are retained without weakening. No current `/api/v1` module, product table, product reason code or owner SQL changes.

## Out of scope

Changes to herdr/Orca itself, per-role Codex accounts, holdout test content, product runtime behavior, application DDL, live providers, credential-file import/copying, a general secret scanner, arbitrary same-UID/Git-history isolation, H1 approval bypasses, automatic terminal reassignment, per-hunter worktrees/databases, new CI behavior and removal of operator-owned databases. The current plan performs no lifecycle, database, source, test or tool mutation.

## Risk flags

- **Migration/DDL:** no product migration or application-table change. Operator provisions three existing local test databases. The tool creates/drops no database and accepts no administrative credential; missing setup blocks evidence.
- **Auth/secrets/credentials/live-provider:** yes for test-credential binding and read-only role permissions; no live-provider activation. Environment names only are stored. The tool does not read secret files or provision H1 trust.
- **Public `/api/v1`:** unchanged.
- **Protected paths planned:** new `tools/role_worktrees/AGENTS.md` and new relative `tools/role_worktrees/CLAUDE.md -> AGENTS.md` symlink require fresh exact human approval. `.scratch/pilot-roadmap/harness/templates/validator-vote.md` remains byte-for-byte unchanged. Root `AGENTS.md`/`CLAUDE.md`, `tools/AGENTS.md`/`CLAUDE.md`, `tools/check.py`, `.github/workflows/checks.yml`, `tests/conftest.py`, dependency manifests and existing H1 tests remain unchanged.
- **Unapproved scope changes:** H1 approval/index-flag/record-identity policies, application SQL and existing tests are unchanged. A concrete incompatibility requires retained failure evidence and a specific contract/approval update before any such edit. Newly identified protected or existing-test edits require their exact path list and fresh human coverage; they are not pre-authorized.
- **Coordinator ownership:** the coordinator alone performs branch handover and edits herdr callers, `.scratch/pilot-roadmap/tools/`, `.scratch/pilot-roadmap/harness/roles.json` and non-protected harness templates. The Implementor provides the repository interface, controlled integration fixtures and exact handoff; activation evidence is still required. The protected validator template is unchanged and uses appended ticket notes.
- **Expected product diff size:** approximately 500–900 implementation lines, 300–600 new test lines, and 80–150 documentation/instruction lines; coordinator-applied harness integration is separate scratch code, not an Implementor edit scope. More than 2,000 changed product lines invokes the harness size sign-off flag. This is a planning estimate, not an increased scope limit.
- **Release:** human sign-off is required by the H2 ticket header and harness v2 §6–7. Applicable protected approval precedes green paired-run evidence. No plan-gate approval substitutes for installation of the new exact grant.
