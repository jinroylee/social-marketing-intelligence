# H2 plan notes

Produce one controlled worktree and one test database for each execution role, with pinned read-only review/validator source and no private planning or holdout files in those views. This task writes only the proposed contract, these notes and its completion result. No tests, database operations, worktree creation, tool changes or provider calls were performed.

Entry HEAD is `0a4304de49f28e4d12163a291ae7d536bc3a14a1` on integration/pilot-roadmap. The [contract](../contracts/H2-contract.md) is proposed, not approved. It follows the recommendations below so every row has a concrete expected result. A changed product decision requires updating the affected ACs/rows before implementation.

## Grounding

- H2’s six numbered requirements are the direct scope. Its objective is unchanged. POPOSAL.md §1 and docs/functional-requirements.md’s evaluation/delivery boundaries provide product context; H2 cites no application endpoint or product-data change.
- `tests/conftest.py:19–21` selects SMI_TEST_DATABASE_URL once per test process. Stack fixtures create independent schemas but connect to that database. `tools/check.py:23–34` preflights the same setting. No fixture rewrite is needed to route a process to another database.
- `src/smi_tasks/execution.py:18–29` observes pg_locks by key/PID without a database predicate. Several concurrent tests also poll pg_locks using fixed keys. Distinct databases solve advisory-lock ownership contention, but the existing diagnostic queries may still observe another database’s locks. The implementation must test the actual concurrent suites; a passing isolated lock probe alone is insufficient. If existing tests require a database predicate correction, report the exact evidence and obtain a contract/guard-approval update rather than silently changing them.
- `tools/h1/git_inputs.py:82–117` forces monitored flagged files into the working snapshot. `tools/h1/recording.py:39–61` refuses every assume-unchanged/skip-worktree flag, including sparse flags on excluded private paths. Its execution identity at lines 185–188 contains SHA/base/trust/command/mode/schema/sanitation, not role or database. Two same-SHA role recorder invocations can serialize and reuse one attempt. Reuse cannot demonstrate H2’s two actual concurrent suites.
- The H1 recorder publishes under the main Git repository’s record directory, not the linked reader source. H2 must retain that existing behavior unless the owner approves a separate change.
- `tools/check_docs.py` checks durable docs, all product tables and AGENTS/CLAUDE pairs. A reader needs the same product source, tools, tests and durable docs, plus prepared dependencies whose imports resolve to that reader’s source. A shared editable environment pointing at the writer would invalidate pinned-reader evidence. Use an external per-role project environment rather than a writable .venv link inside the frozen source tree; any source/dependency links must stay within a read-only permitted domain.
- `harness/roles.json` currently maps implementor to t1j, review_lead to t1d and validator to t1h. Orchestrator t1c and answerer t1g remain control roles. H2’s review role includes its lead, hunters and voters; it is not an extra worktree/database for every subagent.
- Current herdr `render.py`, `dispatch.sh`, `wait.sh` and `preflight.py` assume the main repository and an internal dispatch result directory. Reader trees exclude dispatch and cannot write source. These callers must agree on external request/result locations and the role source path. `validator-vote.md` also hardcodes the main repository and internal output and is protected. Merely documenting a new path would leave a reachable old caller wrong.
- `dbtest_lock.sh` currently serializes all callers through one global directory. Under H2 it needs role/database-scoped behavior while preserving the unconfigured legacy path.
- No real holdout files are currently tracked at either historical holdout root. Future holdouts belong outside every worktree. This task did not inspect any holdout content, secret file or environment value.

## Design choices and sequence

Use a thin CLI over a focused tools/role_worktrees package. Keep the existing unversioned terminal map unchanged; version only the new external layout state. Separate immutable role/profile facts, lifecycle permission work, and process/database binding. Keep the existing role-to-herdr map read-only; keep generated non-secret layout state outside all source trees. Do not add another orchestration state machine or replace herdr.

Use linked worktrees with fixed roles and detached readers. Initialize reader sparse rules before checkout, then prepare dependencies/caches, verify the view, and enforce permissions before publishing it. Publish only a complete role assignment. Refresh/remove hold a lifecycle lease and refuse active managed runs; failures preserve the last ready assignment. A controller may temporarily lift its own managed permissions only while no worker uses that tree. A plain chmod guard is a protection against ordinary writes, not a claim of same-UID confinement.

Use existing explicitly named role credential bindings. The tool passes a selected value privately to SMI_TEST_DATABASE_URL, never to an argument or a committed file. Compare real database behavior, including a same-key advisory-lock probe across all three roles and a same-database negative control. Do not use URL spelling or schema names as the database-isolation proof.

Prefer keeping H1 flag/refusal/record identity rules unchanged. Keep the writer full and clean, read its product check record as before, and collect direct shared-check evidence in external role output paths for H2’s paired proof. Do not count a REUSED attempt as another role’s run. If external holdout-policy registration or a required sparse-reader operation needs an H1 policy change, stop for the specific Q4 scope update first.

Implementation order after the plan gate:

1. Freeze the role/CLI/profile/external-state contract and the writer handover. Add controlled layout, exclusion and ordinary write-failure tests before wiring real lifecycle operations.
2. Add credential binding and real separate-database probes. Keep every unmanaged resource unchanged on refusal. Run existing H1 reproductions and controls through the shared entry point, not only direct pytest.
3. Integrate herdr request/result routing and per-database leases. Preserve unconfigured legacy callers. Update the module instructions and development docs in the same implementation.
4. Prepare an exact approval request for the new H2 protected bytes. Only the human installs it. Pending approval is an honest refusal, not permission to weaken the guard or narrow the comparison to avoid H2 changes.
5. After that checkpoint, run the specifically scheduled H2 review/validator pair on real separate databases to completion. This validation pair is the H2 requirement-5 proof; it does not lift the general pre-H2 concurrency hold for unrelated work. Retain both complete raw logs, stage/count evidence, source SHA, overlap times, lock probe and source-permission checks. Then run the normal writer product recorder and present the human close evidence.

The two full checks have a local observed baseline of about 21–23 minutes individually, with CI at 30 minutes. No new speed budget is proposed. Both checks must finish; overlap alone does not establish success. No full checks are run during this planning task.

## Questions for the product owner

### Q1. What isolation boundary must H2 enforce?

- Option A: published-tree absence and ordinary read-only writes under the normal worker identity; shared Git history and deliberate same-UID permission changes remain outside the guarantee.
- Option B: prevent workers from recovering excluded Git objects, changing permissions or accessing another role’s source through alternate paths, using separate OS identities or an equivalent stronger boundary.
- Recommendation: A, stated explicitly. Git worktrees share history and the current agents have Full Access. If B is required, the permission/runtime design and test surface must change before implementation. This is a scope question, not a claim that chmod provides B. Affects AC4–AC8 and AC14.

### Q2. How should the existing writer branch move into the managed layout?

- Option A: the coordinator performs a one-time clean branch handover, freeing integration/pilot-roadmap for a new managed implementor linked worktree while retaining a separate control checkout.
- Option B: register the existing primary checkout as the writer and restrict create/remove to other managed worktrees; the primary writer cannot be removed like a linked worktree.
- Recommendation: A. It satisfies create/refresh/remove for all three managed roles and keeps primary-checkout deletion outside the tool. The tool must refuse a busy branch and must never force-detach the current coordinator checkout. B needs an explicit exception to the all-role lifecycle wording. Affects AC1–AC3, AC14 and AC16.

### Q3. Who owns test database creation and deletion?

- Option A: the operator provisions three existing databases and supplies environment-variable references; the tool verifies/runs them and never creates/drops databases.
- Option B: the tool provisions and removes databases using a separate externally supplied administrative credential and explicit ownership rules.
- Recommendation: A for H2. The spec requires distinct databases, not automatic DDL. It avoids accidental deletion and administrative-secret handling. Missing bindings refuse without falling back to the current common test DB. B needs added provisioning, partial-failure and cleanup rows plus a DDL risk flag. Affects AC9–AC10 and AC13–AC14.

### Q4. Must the H1 product recorder operate directly in sparse reader worktrees?

- Option A: preserve H1’s flag policy and identity; record from the clean full writer and use two actual reader shared-check runs for the paired proof.
- Option B: explicitly extend H1 to support a bounded role-profile sparse view and identify role/database-specific executions without authorizing arbitrary skip flags or reusing one role’s run for another.
- Recommendation: A for this ticket. B is a protected H1 contract/implementation change, not a new flag to bypass refusal. If B is selected, amend the risk list and regression coverage before coding. External holdout-root policy changes must likewise be named explicitly. Affects AC11 and AC17–AC20.

### Q5. Is the physical visibility profile the spec’s minimum list or the full current review isolation list?

- Option A: exclude the union of H2’s minimum paths and COMMON.md’s earlier-vote/interrupted-review/other-role-playbook exclusions; explicitly expose needed neutral and phase-specific inputs through the pinned view or external input paths.
- Option B: enforce only H2’s enumerated minimum paths physically, leaving the other read restrictions instructional.
- Recommendation: A. The contract proposes exact exclusions and positive required inputs, without granting a new include rule authority to restore an excluded sibling. Current-phase candidates needed by voters can be delivered outside the read-only tree; they must not make all earlier votes visible. Affects AC5–AC7 and AC16.

### Q6. Does one review database cover the whole review pool?

- Option A: exactly three database assignments, one each for implementor, review and validator; preserve serialization inside the review pool while distinct roles run concurrently.
- Option B: give each hunter/voter a separate worktree/database assignment and permit intra-review database concurrency too.
- Recommendation: A, matching requirement 1’s grouped review role. The current global database lock becomes database-scoped, not universally disabled. B expands the managed role model and needs additional lifecycle/cleanup/capacity rows. Affects AC9–AC12 and AC16.

## Testability and scope checks

No unavoidable SPEC CONFLICT is established for the six proposed choices. They are not yet binding decisions. Stronger requirements under Q1, a primary-writer lifecycle exception under Q2, or new H1 semantics under Q4 require an explicit contract update. Do not implement through a special-case test or an unapproved protected edit.

The database-wide pg_locks diagnostic issue is an observed code-reading risk, not a reproduced defect or permission to edit application SQL/tests in H2. The actual concurrent shared checks must establish whether it is reachable. If a pre-existing existing caller prevents requirement 5 and correction lies outside the approved scope, return the exact conflict/evidence to the owner instead of weakening the suite.

Apply IMPLEM-001 by rerunning every retained H1 reproduction/control after shared lifecycle/guard integration. Apply IMPLEM-002 by inventorying all existing role keys and legacy caller branches before changing their predicate. Apply IMPLEM-003 by exercising new self-tests through tools/check.py and the product recorder. IMPLEM-004 applies if the implementation introduces/changes a recursive parser; input depth is bounded and must have bounded-depth probes. IMPLEM-005 shapes separate overwrite/create/rename/unlink and per-role rows. IMPLEM-006 is not permission to expand APIs; the CLI has a finite explicit command/argument surface.

Laziness Protocol shapes preserving H1 and production SQL until an explicit decision or reproduction requires a change. Test Behavior, Not Implementation shapes path absence, actual worker write failures and real database-lock evidence. Prove It Works shapes two real complete overlapping shared checks rather than recycled evidence.
