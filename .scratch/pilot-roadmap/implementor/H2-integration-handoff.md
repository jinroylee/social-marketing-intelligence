# H2 coordinator integration handoff

The coordinator owns branch handover, .scratch/pilot-roadmap/tools/, roles.json and non-protected harness templates. This interface supplies routing facts and controlled fixtures. Actual activation and provisioned acceptance remain required; this document is not activation evidence. validator-vote.md stays unchanged. Appended ticket notes supersede its old repository/input/output/completion paths and preserve its review instructions.

Use the CLI from the control checkout:

```sh
uv run --locked python tools/manage_role_worktrees.py status --layout /absolute/external/layout --role review
uv run --locked python tools/manage_role_worktrees.py create --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python tools/manage_role_worktrees.py refresh --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python tools/manage_role_worktrees.py remove --layout /absolute/external/layout --role review
uv run --locked python tools/manage_role_worktrees.py run --layout /absolute/external/layout --role review --run-id UNIQUE_DISPATCH_ID -- COMMAND ARGUMENTS
```

The implementor branch must already exist at the explicit SHA and be free. Only the coordinator performs the clean handover; the tool never force-detaches the control checkout. The operator provisions three existing local PostgreSQL databases and supplies three distinct credential environment-variable names. No DSN appears in a command, file, ticket, status or log. See docs/development.md for layout.json's exact fields.

Status returns schema_version=1, role, present/ready, actual source SHA, generation, paths (source, generation, environment, outputs), a non-secret label and the unchanged role terminal record. Status also emits profile, exact required/optional/external inputs, credential_env and the active lease path. Database readiness remains not_checked until managed execution. External schema-1 ready state also contains profile version/source signature/dependency signature/config hash and actual worker UID, plus the credential-reference name. The normal review role maps to roles.json review_lead, not a new terminal key. Orchestrator and answerer remain control roles.

For a unique dispatch ID, tools.role_worktrees.routing.handoff(status, dispatch_id) returns the exact request.txt and result.md paths under paths.outputs/dispatches/dispatch_id, alongside generation/dispatch identity and pinned source. render.py must place the request there and append the effective source/input/output path overrides and herdr completion protocol. dispatch.sh sends that exact request; wait.sh waits for that exact generation/dispatch result. Old results remain retained and cannot settle a new generation. routing.matches(route, completion) validates the role/generation/dispatch identity in a completion object before the coordinator accepts it; a filename alone is insufficient. preflight.py checks the selected role/source and external binding readiness. dbtest_lock.sh must route activated managed database jobs through the managed run wrapper; preserve legacy global serialization only for unconfigured jobs. All jobs sharing the review binding retain one lease.

Activation checks: dispatch implementor, review and validator using their assigned sources, external outputs and leases; verify exact request/result agreement, selected source SHA, unchanged terminal identities, and legacy behavior without layout activation. These edits and their evidence are coordinator-owned. Controlled tests exercise the emitted route data; they do not claim these callers have been changed.

Refresh/remove refuse an active or stale lease. For recovery, the coordinator preserves its external .active.json and outputs, verifies every listed process group is stopped (including surviving descendants/helper), and only then explicitly removes that role's stale active lease. PID disappearance or elapsed age alone is insufficient. A database_starting record with no recorded group is uncertain, not idle: identify and verify any in-flight helper has stopped before recovery; an empty list alone proves nothing. Never clear another role's lease or sweep locks globally.

Rollback: stop/verify all managed groups, retain outputs, remove only clean managed worktrees with the public remove operation, and restore legacy routing in coordinator-owned callers. Operator databases, holdout root, Git branch refs and shared stash remain intact. No real holdout directory is created or read.

After exact human approval for the two new module instruction paths, operator provisioning and coordinator activation, invoke the separate mandatory acceptance driver:

```sh
uv run --locked python tools/accept_role_worktrees.py --layout /absolute/external/layout --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA
```

It starts two actual full reader checks, retains logs/events and child IDs, requires observed concurrent pytest processes in open Python stages, rederives counts, hashes artifacts and verifies source afterward. No --static, subset, guard bypass, baseline substitution or REUSED record qualifies. Missing setup or missing overlap is incomplete evidence; retain the attempted output and reschedule explicitly. The clean full writer then runs the unchanged product recorder. Human H2 close sign-off remains separate.

Execution uses paths.outputs/runs/run_id for stdout.log, result.json and events.jsonl. Dispatch uses paths.outputs/dispatches/dispatch_id for request.txt and result.md. Equal identifier strings across these namespaces are valid; duplicate run IDs in one generation still refuse. result.json records command execution and never completes a worker dispatch. A dispatch can cite several run results; render/dispatch/wait must continue using its explicit generation/dispatch completion identity. Update all coordinator-owned consumers to these namespaces during activation.

Direct managed result.json retains lock_probe receipts for normal, signal and launch-failure results. Lost-helper and post-run-drift refusals carry the observed receipt on Refused, retain recovery ownership and have no direct result.json; acceptance still retains those receipts even when incomplete. Each identifies attempt/requesting role, non-secret binding references/labels, observation ID/time, three concurrent same-key successes, fourth-review refusal and probe cleanup. Missing, failed or mismatched receipts keep acceptance incomplete; do not treat child success or a unit fixture as the probe receipt.


Round-2 caller facts. Returned and persisted normal exits have status child; signal results have status signal, preserving origin, child codes and 128+signal. Host ENAMETOOLONG is exit 1 unsupported_path, including acceptance_incomplete with that reason. Absent-role refresh exits 1 absent without layout mutation. Unsupported Git path/document encodings refuse before publication; the document diagnostic names its tracked source document without content.

Review-artifact selections now use the binding R133 grammar. Under .scratch/pilot-roadmap/reviews/, NFC/casefold each component and split on ASCII hyphen, underscore and dot; exact vote/votes/voter/voters tokens are excluded at every depth. Rename neutral-artifact declarations that use reserved tokens to neutral names before creating a new generation using the documented old-configuration retirement workflow. Never relabel or copy actual private vote content into neutral/external inputs. Public voter templates/replay outside the review-artifact root remain eligible. Coordinator-owned callers, roles and templates are unchanged by this dispatch.


Round-3 caller facts. Writer create/refresh/status refuse tracked holdout links under supported host aliases and tracked chains using filesystem/Git metadata without reading holdout contents. ENAMETOOLONG remains exit 1 unsupported_path for composed metadata, generations and run outputs as well as explicit paths. Generation-creation failures reseal source parents; readiness refuses compromised ancestor placement. Literal bracketed test/profile names retain the same exemption across ASCII, CJK and accented/normalized scripts; credential grammar and --no-password remain unchanged.

Every tracked candidate pathname must be strict UTF-8, including hidden and fixed-excluded entries for every role. Unsupported names refuse before checkout/publication; excluded blobs remain unread. A rejected new revision leaves an older supported assignment usable under its own revision. No caller or transport format changes are required by these corrections; activation remains coordinator-owned.


Round-4 caller facts. Pure operation/argument errors now return exit 2 before layout access, including missing/malformed SHA, empty command and existing-detector credential tokens. Valid syntax retains resource-dependent outcomes. Unicode-attached credentials remain screened while literal bracketed IDs are preserved. Writer host symlinks are traversed before later parent components; unrelated inaccessible/looping/long targets retain compatibility, while NUL link targets refuse 2 unsafe_link.

External status returns 1 busy during same-role lifecycle preparation, publication and cleanup; retry rather than treating this as idle drift. It holds a coherent read-only view, remains artifact-free and permits stable managed-run inspection. Stale/uncertain ownership retains recovery refusal. No status schema or caller namespace changes are added. Every already-observed receipt survives post-readiness refusals, including output setup; acceptance retains the same receipt on nonzero evidence and remains incomplete. No receipt is fabricated for pre-observation failures. Coordinator-owned tools/roles/templates remain unchanged.
