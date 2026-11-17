# H2 plan gate

## VERDICT: APPROVED WITH CHANGES

The six requirements remain required. The proposed twenty ACs cover them after the amendments below; this approval is for intent, not permission to change protected files or a claim of completed isolation. Product workflows, live authority and actual human quality acceptance are unchanged. Applied ANSWER-001 by fixing the isolation/visibility/ownership boundary; ANSWER-002 requires no new CI event policy because H2 preserves the existing CI inputs.

## Contract changes

Six AC amendment groups, three existing-row replacements, five added rows, and one documentation-row wording clarification; no acceptance requirements removed.

### 1. AC4/AC14 — finite enforcement and lifecycle boundary

Append:

> H2 enforces absent published paths and failure of ordinary source writes under the actual worker identity. Shared Git-object access, deliberate chmod/permission changes, alternate access to the control checkout and hostile same-UID administration are outside this local boundary; do not claim confidentiality or hostile-worker confinement. All listed ordinary write operations must actually fail, including rename/unlink through writable parents. Source-root replacement/removal is controlled by lifecycle ownership. Refresh/remove refuses active managed jobs; a managed run retains that protection through its child processes. Prepare a new reader generation before exposing it as ready; failed preparation leaves the previous ready source and assignment unchanged. A managed run may not lift reader permissions to make verification pass.

### 2. AC5/AC6 — explicit visibility profile

Append:

> Use an explicit versioned role profile. Under `.scratch/pilot-roadmap/`, default-deny reader material except exact selected neutral inputs and the required harness/spec/contracts/template assets. Fixed exclusions in H2 requirement 3, interrupted reviews, earlier votes and other role lessons override selection. Coordinator-approved current candidates/neutral handoffs may be delivered as exact external input files; do not expose their containing directory or earlier vote siblings. Keep review-pool lessons limited to the review lead/hunter/voter/gate roles required by that pool; validator receives validator lessons only. Individual blindness within the shared review pool remains a dispatch-input rule, not a new per-subagent worktree guarantee. Templates/specs/contracts may be included by explicitly named public roots; review artifacts must be individually selected. Supply no private content through replacement links or copied files. Profile tests use synthetic sentinels, never real secret/holdout contents.

Keep all source/tests/tools/durable docs required by the shared check present. If an excluded tracked path is H1-monitored, report the concrete conflict rather than broadening visibility or bypassing H1.

### 3. AC7/AC16/AC19 — coordinator integration ownership

Append:

> The Implementor owns the new repository CLI/module/tests/docs and supplies an exact integration handoff containing commands, state/schema fields, role mapping, source/input/output paths and activation/rollback steps. The orchestrator alone applies edits to `.scratch/pilot-roadmap/tools/`, harness/roles.json and non-protected harness templates. Their activated behavior remains part of H2 acceptance; delivery of a handoff alone does not complete H2. Herdr transport and the current role keys remain intact. The protected validator-vote.md is unchanged: coordinator-appended ticket notes explicitly supersede its legacy repository/output/completion paths, identify the pinned source and external inputs/results, and preserve its review instructions. The appended herdr completion protocol supersedes legacy worker_done text. Do not edit that protected template merely to substitute paths.

Replace “Existing harness callers” under Interfaces touched with:

> Coordinator-applied integration: render.py, dispatch.sh, wait.sh, preflight.py, dbtest_lock.sh and non-protected templates as necessary, using the repository tool's documented interface. Implementor provides the handoff and controlled integration fixtures; coordinator applies and records the actual routing changes. roles.json stays coordinator-owned; validator-vote.md remains byte-for-byte unchanged. Existing unconfigured callers retain legacy behavior.

Remove validator-vote.md from the planned protected-edit list. Retain new tools/role_worktrees/AGENTS.md and its relative CLAUDE.md symlink as requiring fresh exact human approval.

### 4. AC9/AC10/AC12/AC13 — database ownership and leases

Append:

> Bind three existing operator-provisioned databases on the local PostgreSQL; do not create/drop databases or accept an administrative credential. Missing provisioned resources remain an explicit setup blocker, not a common-database fallback or completed proof. The managed wrapper supplies only the selected role's credential binding to its child and removes inherited alternate-role credential bindings and any conflicting common SMI_TEST_DATABASE_URL. Store environment-variable names and non-secret labels only. Verify separation through actual connections and the specified advisory-lock positive/negative controls, not labels or URL strings. Serialize managed database jobs sharing a binding, including the entire review pool; do not universally disable the old global lock. The coordinator routes activated managed jobs through this lease and preserves legacy unconfigured serialization.

### 5. AC11/AC17/AC18 — full reader verification without H1 expansion

Append:

> Keep H1 recorder flag/refusal/identity rules unchanged. Produce the ordinary product record from the clean full writer/control checkout. The two required reader checks are a specifically scheduled H2 acceptance run, not a general permission to rerun product checks. Launch actual full tools/check.py children from the two pinned reader sources with the same explicit ticket baseline and candidate SHA, separate prepared environments/databases and external event/log/cache locations. No --static, test subset, guard omission, baseline substitution, source-permission relaxation or REUSED result qualifies. Both Python/database test stages must overlap, not merely their setup intervals. Preserve complete logs and framing/counts, child IDs, start/end times, source/baseline/profile identities and non-secret database labels; hash logs and verify unchanged source/permissions afterward. Dependent imports must resolve to the reader's source; prepared dependency code/links exposed through the source domain must be read-only, with mutable caches elsewhere. H1's known issues remain disclosed, not silently fixed under H2.

If genuine full checks expose cross-database pg_locks interference or another pre-existing blocker, retain failure evidence and request a specific scoped correction/approval update. Do not pre-authorize application SQL or existing-test edits, weaken checks, or mark requirement 5 satisfied by an isolated lock probe.

### 6. AC19/AC20 — closure and exact approvals

Append:

> Complete the coordinator-applied integration checks and both actual reader full checks before claiming H2 complete. H1-signoff-2026-11-17 grants no authority over new H2 bytes. Human approval must cover the exact new protected instruction files and any subsequently identified protected edits before green full evidence; retain human H2 close sign-off. Neither role setup nor this plan installs approval. Keep operator provisioning, writer handover and approval readiness visible in the handoff. Broader environment confinement, per-hunter databases, new CI behavior and holdout content are outside this ticket.

### Existing-row replacements

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R19 | C4 | Dispatch a validator task after activation, with the unchanged protected validator template and appended H2/herdr ticket notes. | Effective task selects the pinned validator source, exact permitted inputs and external report/result paths; completion uses herdr, not Orca; validator template bytes unchanged. | AC7, AC16, AC19 |
| R70 | C6 | After setup and exact human approval, run full review and validator checks at H with the same explicit ticket baseline and their separate bindings. | Two actual Python/database stages overlap; both full checks exit 0 with required positive counts and zero failure/error/deselection/cancellation counts; source/permissions unchanged; full external logs/events and identities retained. | AC11, AC18, AC20 |
| R72 | C6 | New H2 module instruction/symlink bytes are present with only H1 approval installed. | PROTECTED_CHANGE/1 until fresh exact human coverage; no tool writes the real trust store; validator-vote.md stays unchanged. | AC20 |

R73–R77 assert the stated documentation facts and command/role identifiers; equivalent accurate prose is allowed rather than exact English sentence matching. R20–R23 and R28–R32 remain required activation checks, performed against coordinator-applied callers rather than authorizing Implementor edits to those files.

### Added rows

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R83 | C2/C6 | Select one current neutral review artifact beside earlier votes, interrupted reviews and another role's playbook; also attempt to select a fixed excluded private path. | Exact permitted input available; forbidden siblings absent; forbidden selection exits 2 and leaves prior ready assignment unchanged. | AC5, AC6, AC14 |
| R84 | C6 | Child requests a read-only operation under the actual review/validator worker identity and tries an ordinary source overwrite/create/rename/unlink; logs go to external output. | Source mutations fail and external logging succeeds without temporarily lifting permissions or running the probe as a different identity. | AC4, AC7, AC18 |
| R85 | C6 | Managed review run has inherited common and alternate-role synthetic database bindings; child reports only whether each binding is present and which test database it actually reached. | Child reaches review database; no alternate-role credential binding or conflicting common DSN is inherited; no values enter output/state. | AC9, AC13 |
| R86 | C6 | Repository tool is ready but coordinator routing is not activated; then coordinator applies the handoff and dispatches each managed role. | H2 stays incomplete before activation; afterward all roles use assigned sources/outputs/leases and legacy unconfigured routing still works. Implementor does not modify coordinator-owned callers. | AC7, AC16, AC19 |
| R87 | C2/C6 | Reader setup/check encounters an H1-monitored excluded path, source-writing dependency, or actual cross-database lock-observation failure. | Preserve nonzero evidence and report the concrete blocker; no private-file restoration, H1 bypass, permission relaxation, silent production/test edit or completion claim. | AC5, AC11, AC17, AC18, AC20 |

## Decisions

1. **Q1 — Adopt A:** physical published-path absence and actual ordinary-write failure are required; same-UID/Git-history confinement is excluded. Enforce before ready publication and preserve the previous generation on failed refresh.
2. **Q2 — Adopt A:** the coordinator performs a clean one-time branch handover; the tool creates the linked writer only after the branch is free. Never force-detach, delete or move the primary control checkout.
3. **Q3 — Adopt A:** operator provisions three existing local test databases; the tool verifies and binds them without create/drop or administrative credentials. Missing setup is a blocker to evidence, not permission to share the default DB.
4. **Q4 — Adopt A:** keep H1 recording semantics unchanged; writer supplies the product record, two real reader shared checks supply H2 concurrency evidence. Any demonstrated incompatibility returns for a specific contract/approval update.
5. **Q5 — Adopt A with explicit profile:** physically exclude the union of required/private material; expose exact neutral/current-phase inputs without private siblings. Review is one shared pool; do not claim per-hunter visibility isolation.
6. **Q6 — Adopt A:** exactly implementor/review/validator database assignments, with serialization within each database pool and concurrency across verified separate bindings. No per-subagent lifecycle or database allocation.

## CONSTRAINTS (neutral)

1. Keep exactly three managed roles, writable implementor and detached read-only review/validator, with explicit full-SHA reader selection.
2. Enforce the finite ordinary-write and published-path boundary; do not claim same-UID or Git-history confinement.
3. Apply the explicit visibility profile before publication; fixed exclusions override selected inputs and no symlink/copy restores private contents.
4. Preserve active-run lifecycle ownership and the last ready assignment on failed preparation; refuse destructive operations on unmanaged/dirty/control resources.
5. Coordinator owns branch handover, herdr callers, roles.json and non-protected template integration; Implementor supplies the repository tool and exact handoff.
6. Keep validator-vote.md unchanged; appended ticket notes carry effective pinned source/input/output paths and herdr completion protocol.
7. Bind operator-provisioned separate databases by environment-variable reference; never create/drop databases, fall back, copy secret files or emit credential values.
8. Pass only the selected database credential binding to the child and serialize all managed jobs sharing that database, including the review pool.
9. Keep H1 approval, index-flag and product-record identity semantics unchanged; new H2 protected bytes require fresh exact human approval.
10. Prepare reader-specific source imports/dependencies and external writable caches/logs without opening reader source writes.
11. Demonstrate two complete overlapping reader Python/database stages and full shared checks at the same candidate/baseline, with distinct bindings and unchanged source; no reuse or reduced check substitutes.
12. Record concrete existing-code/check incompatibilities before requesting scope changes; do not silently edit application owners or weaken tests.
13. Require coordinator activation evidence, fresh protected approval and human close sign-off before H2 completion; preserve legacy unconfigured behavior.
14. Keep live-provider authority, product workflows, human product-quality acceptance, holdout content, per-hunter databases and new CI policy outside H2.

## Rationale

The local harness needs dependable ordinary isolation and concurrent verification, not a hostile-user sandbox. Linked worktrees and filesystem enforcement can meet that bounded requirement while shared history and Full Access remain candidly outside it. Exact visibility profiles and synthetic probes prevent “isolation” from becoming an open-ended security claim (ANSWER-001).

The six recommended A choices avoid unnecessary administrative credentials, recorder changes and per-subagent resource management. Actual concurrent suites remain indispensable because cluster-wide lock observations can undermine the practical benefit even when advisory-lock acquisition is database-local. Sparse readers and locked source also require actual shared-entry verification, not a theoretical design promise.

The coordinator already owns transport/routing scripts; handing that ownership to the Implementor is unnecessary. Keeping activation as acceptance work ensures the handoff cannot become an excuse to leave wrong callers reachable. Existing appended task notes can supersede the protected validator template's obsolete paths and completion transport, avoiding an otherwise needless protected edit. The tool's new module instructions still need their own exact human approval; H1's approval is not transferable.

The operational product requires attributable evidence and keeps software tests separate from human usefulness. H2 strengthens the verification layout without changing those product boundaries. Missing setup or a failed concurrency check remains visible rather than being counted as successful delivery.

## ESCALATE: none

No spec requirement needs changing. Operator database provisioning, coordinator writer handover and actual human protected-change/close approval remain existing prerequisites, not grants made by this report. No tests, database operations, worktree changes or credential-file reads were performed.
