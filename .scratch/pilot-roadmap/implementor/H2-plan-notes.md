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


## Plan-gate merge, 2026-11-17

The authoritative [gate](../answers/H2-plan-gate.md) is APPROVED WITH CHANGES. All six questions above are resolved as A with the gate's refinements. The earlier proposal/alternatives remain historical notes, not open questions or edit permissions. Entry HEAD for this merge is 8e9897c76e8e2a408a12bab222cd6f760995c68b. This task changes only the contract, this appended note and its completion file. No product code, tests, tools, databases, worktrees, secret files or environment values were touched/read by this merge.

The twenty ACs remain. They now reference six binding shared clauses G1–G6 containing the gate amendment wording once per group. The original 82 row IDs remain stable: R19, R70 and R72 are replaced with the exact approved cells; R83–R87 are added verbatim. R73–R77 describe accurate documentation semantics and identifiers without exact English sentence matching. R20–R23 and R28–R32 are explicitly coordinator-applied activation checks, not instructions for Implementor edits.

| Decision | Applied change |
| --- | --- |
| Q1 / Decision 1 | AC4/AC14 reference G1. Actual-worker ordinary writes must fail, including rename/unlink through writable parents. Source-root replacement is lifecycle-controlled, leases cover child processes, failed preparation preserves the ready generation, and managed runs cannot lift permissions. Shared Git objects, deliberate chmod, alternate control-checkout access and hostile same-UID administration remain outside the guarantee. R84 adds the actual-identity/external-log check. |
| Q2 / Decision 2 | AC2 and G3 retain the coordinator's one-time clean branch handover. The tool only creates the writer once its branch is free and never force-detaches/moves/deletes the primary checkout. Handover readiness is explicit in the integration handoff. |
| Q3 / Decision 3 | AC9/AC10/AC12/AC13 reference G4. Three existing operator-provisioned local databases are required; there is no tool DDL/admin credential/default fallback. The child receives only its selected binding after inherited common/alternate bindings are removed. Same-binding jobs serialize, including the whole review pool. R85 tests inherited bindings without printing values. |
| Q4 / Decision 4 | AC11/AC17/AC18 reference G5. H1 flags, approval and record identities remain unchanged. The clean full writer/control checkout produces the product record; specifically scheduled actual reader checks use identical explicit ticket baseline/candidate and prepared role environments. Their Python/database stages must overlap; full logs/events, IDs, timings, identities, labels and hashes are retained. R70 fixes the paired-proof requirement; R87 makes concrete incompatibilities visible rather than authorizing SQL/test/H1 workarounds. |
| Q5 / Decision 5 | AC5/AC6 reference G2. The versioned profile default-denies pilot-roadmap material except selected neutral inputs/named public roots. Fixed exclusions win; artifacts are exact selected files without siblings, replacement links or copies. Review-pool lessons are limited to that pool; validator gets validator lessons. Per-hunter blindness remains dispatch input control. Synthetic sentinels are mandatory. R83 adds the selection/forbidden-sibling case. |
| Q6 / Decision 6 | G4 and AC12 retain exactly three assignments, with one shared database lease for the whole review pool and concurrency only across verified separate bindings. The old global lock is not universally disabled; the coordinator integrates the managed lease and preserves legacy unconfigured serialization. |

The integration ownership clarification is applied throughout AC7/AC16/AC19, G3, the interface list and risk flags. The Implementor supplies the new repository CLI/module/tests/docs and an exact handoff: commands, schema fields, role/source/input/output paths, lease/credential-reference interface, activation/rollback, and setup readiness. The coordinator alone changes branch placement, herdr routing, `.scratch/pilot-roadmap/tools/`, roles.json and non-protected templates. The handoff is not completion: actual coordinator activation checks remain required. validator-vote.md is byte-for-byte unchanged; appended ticket notes supersede its old paths/result text and preserve the review instructions. This removes the previously planned protected template edit. Only the new module AGENTS.md and relative CLAUDE.md symlink remain planned protected bytes needing exact H2 approval.

Constraint coverage: 1 → AC1–AC3/AC16; 2 → G1; 3 → G2/R83; 4 → G1/AC14; 5–6 → G3/R19/R86; 7–8 → G4/R85; 9 → G5/G6/R72; 10 → G5/AC18/R84; 11 → G5/R70; 12 → G5/R87; 13 → G3/G6/R86; 14 → G6/Out of scope. All six decisions and all fourteen constraints are applied. No requirement was removed and no new product-owner question was introduced.

G6 requires coordinator activation plus both full reader checks before completion, fresh exact protected approval before green full evidence, and human H2 close sign-off. Setup, handover and approval readiness stay visible blockers. No shared check was run for this planning-only merge. Document validation checks the AC/row references, exact replaced/added rows, copied gate paragraphs, coordinator ownership and unchanged protected template.


## Round-0 gap-decision merge, 2026-11-17

The authoritative [round-0 decisions](../answers/H2-r0-decisions.md) resolve all 21 intent decisions, ten testability groups and thirty gap rows without waiving plan-gate constraints 1–14. This merge also applies constraints 15–25 from the coordinator-owned constraint file. Entry HEAD is f7c4838d6892a55a281e36d99b8fd64176bbd5d5. This is the finalized planning contract, not authorization to implement or install protected approval.

All three neutral sections are copied into the contract verbatim: the Q1–Q21 binding rules, N1–N10 intended verification, and five operational bullet paragraphs. The Rationale is not copied there. AC references are explicit and earlier wording is reconciled for accepted writer revisions, fail-fast leases, child exit origins, finite visibility and separately provisioned acceptance. R88–R117 are the exact thirty prescribed row lines. No original required row is removed. Earlier R03/R51/R58 now state the supported holdout-free writer domain and monitored-exclusion refusal, R35 states the explicit matching branch-tip SHA, R65 rules out uncertain-orphan automatic retry, and the earlier exit row distinguishes normal child exits from signals. These reconcile older examples with the new binding interpretations.

| Intent decision | Application |
| --- | --- |
| Q1 | AC5–AC6/AC17/G2 and visibility now include all public H1-monitored inputs, while fixed conflicts refuse before content access; R88 covers the conflict. |
| Q2 | AC5/AC15 now specify NFC plus casefold comparison only and collision refusal; R90 and supplemental C1 catalog fixtures preserve literal Git data. |
| Q3 | Reader secret-name/component exclusions use the finite H1 set and descendants; writer secret handling is not broadened; R91 covers directories and extra finite names. |
| Q4 | AC3–AC4/AC14–AC15 record ownership/profile/leases externally with schema 1; no source marker or untracked artifact; R95 checks declared source/index state. |
| Q5 | status/run/refresh validate ready identity and refuse drift without silent repair; R96 covers changed HEAD/index/profile/permissions. |
| Q6 | Role admission is one fail-fast lifecycle/run lock with ownership established before release; R97 covers competing starts and idempotent sequential create. |
| Q7 | Uncertain stale/orphan leases block conflicting operations pending coordinator process-group recovery, without PID/age reclamation; R98 retains state/evidence. |
| Q8 | Database-lease contention exits 1 promptly with no second child or queue; R99 distinguishes other database pools. |
| Q9 | Run status labels refusal/launch/child/signal origins, preserves normal 0–255 exits and maps signals to 128+N; CLI never echoes argv; R100 and the earlier exit-code row are consistent. |
| Q10 | AC9–AC10/AC13/AC15 copy exact metadata-name/label rules, explicit local DSN fields/key allowlist, environment scrubbing and null PGPASSFILE behavior; R102–R103 cover refusals and no fallback. |
| Q11 | AC15 copies byte-before-decode, container depth, strict JSON and resource-error behavior; R104–R105 cover exact accepted/refused boundaries. |
| Q12 | AC15–AC16 retain the current five-key herdr format, require a regular non-symlink map, and distinguish absent exit 1 from malformed exit 2; R106 covers the finite schema. |
| Q13 | AC7–AC8/AC14 require an explicit reserved external holdout path and disjoint source/control/state/input/output/cache roots; R107 accepts a safe nonexistent reserved root without reading/creating it. |
| Q14 | AC7/AC16 retain generation/dispatch-specific outputs and completion identities, so old results cannot settle a new dispatch; coordinator owns routing; R108 covers refresh and same-SHA reuse. |
| Q15 | AC3/AC6 refuse missing selected required pinned inputs, admit exact declared external slots and reject fixed exclusions without substitution; R109 covers absence. |
| Q16 | G2/AC5–AC6 include generic templates and exact authorized playbook lists with declared required/optional availability; R110 keeps authored private material excluded. |
| Q17 | AC2/AC8/AC17 restrict writers to holdout-free revisions rather than sparse extraction/migration; R111 preserves full H1 recording and reader conflict refusal. |
| Q18 | AC2/AC14–AC15 require an explicit matching full SHA and a free existing integration branch, without implicit branch creation/reset or handover approval flags; R112 covers each refusal. |
| Q19 | AC2/AC14 refuse tracked/untracked/ignored writer dirt and in-progress Git operations, without reading/removing incidental files or deleting stashes/refs; R113 preserves the stash-only control. |
| Q20 | AC4/AC14 require actual worker-identity write failures; unsupported root/mount enforcement is exit 1/not-ready, not a warning or weaker probe; R115 covers unavailable enforcement. |
| Q21 | AC10–AC11/AC19–AC20 separate controlled default unit coverage from mandatory explicitly provisioned acceptance, without skips/extra CI databases/test DDL; R116 requires actual passing real evidence. |

| Testability group | Application |
| --- | --- |
| N1 | Actual worker-identity ordinary probes and controlled unavailable-enforcement fixtures; mode bits/different UID are insufficient. |
| N2 | Scheduled real acceptance uses actual framed Python-stage overlap, retains every attempt and reschedules missing evidence explicitly; no deterministic speed promise or check modification. |
| N3 | Unit setup/approvals are controlled fixtures; actual database/grant readiness is mandatory for green acceptance. |
| N4 | Open spies/canaries, explicit finite connection parameters, PG scrubbing and null password-file suppression test no fallback without opening actual credentials; arbitrary malicious child access remains outside the local boundary. |
| N5 | Holdout verification uses path metadata and synthetic spies, not actual authored tests; live setup reserves/excludes the root only. |
| N6 | Published included files/links/executable bits match the requested commit, with reader write bits removed; successful generation B and failed-refresh A preservation are tested. |
| N7 | Coordinator handover stays a documented procedure, not an agent-authored approval bit; free existing branch/tip checks are observable. |
| N8 | The shared review binding determines one lease for every admitted pool job; deliberate unmanaged bypass remains outside the finite boundary. |
| N9 | Ordinary new tests remain in unchanged shared-check/writer-recorder collection; the separate acceptance driver must actually pass with real provisioning. |
| N10 | Human grants and close sign-off remain actual external authority; synthetic approval and plan intent never substitute. |

Operational text is applied exactly for required durable-document targets, per-worktree Git settings and the one permitted safe worktreeConfig capability transition, external nested-runner caches with a cache-only pytest option, fixed sanitized parser/launch/connection diagnostics, and full bounded-state validation before mutation. H1 source, sanitizer, recorder identity and approval rules remain unchanged. Coordinator routing ownership and the protected Validator template remain unchanged.

The explicit NFC/casefold decision and R90 make catalog class C1 applicable. The obsolete C1-not-applicable line is removed. R118–R125 supply its eight required catalog fixture classes using public literal filenames and the same bounded normalization/collision policy. These are coverage cases, not a new linguistic detector, NFKC transform, private-category inference or product requirement. The final count is 20 ACs and 125 rows: original R01–R87, exact gap rows R88–R117, and eight C1 catalog rows. The generic role identifiers and existing test suite semantics are not expanded.

Constraint coverage for additions: 15 → Q1/Q15–Q16 and Docs prerequisites; 16 → Q2–Q3/Q16; 17 → Q13/Q17; 18 → Q4–Q5 and State safety; 19 → Q6–Q8; 20 → Q9–Q12 and CLI secrecy; 21 → Q14–Q15; 22 → Git isolation/R94; 23 → Q20 and Caches/R114–R115; 24 → Q21/N3/N9/R116; 25 → retained G3/G6/N7/N10 and unchanged interface/risk ownership. Earlier constraints 1–14 remain binding through G1–G6 and the previous merge map.

All decisions and testability groups are applied; none is deferred or unapplied. No new question or unavoidable SPEC CONFLICT is established by this text merge. No product code, test, tools/, database, worktree, real secret/holdout content or environment value was changed/read by this task. Only document consistency and exact-copy/numbering/reference checks are performed. Implementation and actual provisioned acceptance remain future work under the coordinator’s next task.
