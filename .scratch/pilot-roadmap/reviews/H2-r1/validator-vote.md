# H2 round 1 — independent validator vote

Review head: `908266c45ef528f72b269cf7d19d0ef41c5b386e`; range `b662c7a..908266c`, excluding scratch changes. Current checkout HEAD at validation: `32ea8a35267b957c55f2731b5a74ac3d04524a77`; `git diff 908266c -- . ':!.scratch'` was empty. Product bytes therefore match the pinned review head.

Outcome: validation succeeded. **17 REAL, 3 NOT REAL, 1 PRODUCT DECISION.** REAL severities: 6 BLOCKER, 4 MAJOR, 7 MINOR. Several candidates are narrowed below; these counts are votes, not independent correction work items.

Read the task, spec, contract including AC1–20/R01–125, neutral constraints/handoff/decided list, candidates, REVIEW.md, voter brief, validator lessons and script-written check record. The record is valid, exit 1, unchanged source, with Python/Node not_run because the expected protected approval guard stopped first. No full-suite rerun, real database connection, real layout activation, real holdout access, private handoff/vote read or trust-store write was performed. Missing provisioning/activation/approval/paired-run evidence is not a finding.

Independent reproduction commands: `uv run --locked python -u /tmp/h2_validator_probe.py` and `uv run --locked python -u /tmp/h2_validator_followup.py`. These standalone probe files use public test fixture constructors, temporary repositories, synthetic marker content and controlled process/connection ports. They do not invoke PostgreSQL. C3 redirects test ROOT to synthetic public content before executing either test, so it never opens the isolated handoff. Literal relevant output appears under each candidate. All probes completed after correcting temporary-fixture path/branch setup; no product files were edited.

Correction instructions below are conditional on acceptance. Commit the specified failing regression first; include every supported spelling and sibling boundary named, following VALIDA-001. These are instructions, not fixes performed by this read-only validator.

## C1 — REAL (BLOCKER)

Location: `tools/role_worktrees/projection.py:30-35,74-76`.

Contract judgment: Q3 limits secret-name exclusion to readers; Q17/R111 permits a holdout-free full writer.

Own evidence: `C1 REFUSED 1 excluded_revision path=None` on the real 908266c tree, using Git metadata only.

CORRECTION INSTRUCTION: Allow tracked writer files outside the historical holdout roots without importing external secrets. Commit first `test_writer_secret_named_tracked_paths`: synthetic tracked .env.example, nested .ENV.local, credentials.json/auth.json and both key names; writer create/status/run/remove succeed, readers omit them; both historical holdout spellings still refuse. Scope: writer projection and its lifecycle callers, no real secret reads or H1 changes.

## C2 — REAL (BLOCKER)

Location: `tools/role_worktrees/projection.py:117-131`.

Contract judgment: AC6/N6 retain safe public commit links; R79 prohibits unsafe destinations, not every directory link.

Own evidence: `C2 REFUSED 2 unsafe_link path=None` for a synthetic public `.claude/skills/x -> ../../.agents/skills/x` with tracked SKILL.md.

CORRECTION INSTRUCTION: Publish safe in-domain directory links with commit bytes preserved. Commit first `test_reader_public_directory_symlink`: both readers accept the synthetic directory link and resolve its public file; file links, chains, cycles, absent targets, private targets and escaping targets remain covered. Scope: Git-metadata link resolution, no host/private content traversal or copied replacement content.

## C3 — REAL (BLOCKER)

Location: `tests/test_role_worktrees.py:311; tests/test_role_worktrees_entry.py:14-15`.

Contract judgment: AC5 excludes implementor inputs while AC11/AC19 require default tests to work in readers.

Own evidence: Both actual test functions, with ROOT redirected to a synthetic public-only repository, raised `FileNotFoundError`; each missing filename was `.scratch/pilot-roadmap/implementor/H2-integration-handoff.md`. The unit read precedes every one of its 18 row branches.

CORRECTION INSTRUCTION: Make all ordinary tests independent of excluded private artifacts. Commit first `test_default_h2_tests_without_private_handoff`: a synthetic public-only source executes all 18 cases and the entry test successfully, with no private path reads. Scope: public synthetic test contracts/fixtures; retain assertions and full collection, no private-file restoration, suite filtering, existing protected edits or actual handoff access.

## C4 — REAL (BLOCKER)

Location: `tools/role_worktrees/runtime.py:45-47`.

Contract judgment: AC1/AC18 require the production dependency preparation port to work.

Own evidence: Real npm 11.6.2 with copied tracked package manifests: `exit 1`; `Exit prior to config file resolving`; `double-loading config "/dev/null" as "global", previously loaded as "user"`.

CORRECTION INSTRUCTION: Use supported isolated npm configuration. Commit first `test_runtime_npm_config_isolation`: exercise real npm config resolution with distinct empty synthetic user/global config locations, plus a controlled Runtime prepare verifying dependency failures still refuse. Expect no double-load error and no ambient credential-config reads. Scope: Node dependency preparation only; preserve locked install, ignored scripts, frozen dependencies and external caches.

## C5 — REAL (MINOR)

Location: `tools/role_worktrees/projection.py:97-118; docs/adr/0024-governed-literal-retrieval.md:75`.

Contract judgment: R87/G2 require a concrete blocker report; Docs prerequisites explicitly require refusing missing/excluded targets. The existing ADR link is pre-existing.

Own evidence: Both roles: `REFUSED 1 missing_document_target path=None`. The required refusal is correct; the missing concrete conflict is the accepted defect.

CORRECTION INSTRUCTION: Report the public source document and safe conflicting path/class while keeping the reader unpublished. Commit first `test_excluded_doc_target_reports_conflict`: synthetic durable doc links to a fixed-excluded synthetic target; exit 1 identifies the document/conflict without opening target bytes. Cover missing and excluded targets and both readers. Scope: diagnostics only; moving/replacing the pre-existing evidence link requires a separately agreed documentation decision, never broaden visibility.

## C6 — REAL (BLOCKER)

Location: `tools/role_worktrees/layout.py:176-182`.

Contract judgment: Q17/R111 require refusal before checkout and no tracked historical holdout in the writer.

Own evidence: `C6 REFUSED 1 excluded_revision path=None moved True entry True` after refreshing a clean synthetic writer to a descendant containing a synthetic historical holdout entry.

CORRECTION INSTRUCTION: Validate the requested writer snapshot before branch, checkout or ownership mutation. Commit first `test_writer_refresh_excluded_target_preserves_ready_state`: for both historical roots, refused descendant leaves HEAD, branch, source entries and record at A; status/remove remain usable. Add all snapshot-refusal controls, including normalization collision and unsupported entry type, and permitted tracked secret-name controls from C1. Scope: writer refresh ordering; never read holdout contents or discard commits.

## C7 — NOT REAL (N/A)

Location: `tools/role_worktrees/layout.py:52-63,173-174,198`.

Contract judgment: Q5 and constraint 18 explicitly require refusing profile/configuration drift; they allow coordinator restoration before retirement.

Own evidence: Changed label: status/remove both `REFUSED 1 drift`; restoring the declared label made removal return `OK {'role': 'review', 'present': False}`. Thus the claimed inability to retire is not established.

CORRECTION INSTRUCTION: No correctness change is justified. If accepted as a new product requirement, first commit `test_explicit_profile_reconfigure`: coordinator-approved input/label/env changes atomically produce a new ready generation while retaining evidence and refusing source drift. Cover required/optional/external inputs and every role. Scope and semantics need an explicit reconfiguration decision; do not silently repair drift or weaken Q5.

## C8 — NOT REAL (N/A)

Location: `tools/role_worktrees/layout.py:76-94,195-197`.

Contract judgment: R34 promises no mutation for import/help/status; it does not extend that promise to run/remove on an explicitly configured layout. AC1/R64 protect unmanaged paths from destructive operations, not all initialization.

Own evidence: Run on absent: `REFUSED 1 absent`, root `0o755 -> 0o555`; subsequent absent removal returned `OK {'role': 'review', 'present': False}`. The claim that absent remove refuses contradicts actual behavior and R63.

CORRECTION INSTRUCTION: No fix follows from the cited requirements. If a new no-initialization-on-absent policy is accepted, first commit `test_absent_run_and_remove_preserve_uninitialized_layout`: valid layout, no role; run exits 1 and remove exits 0 with bytes/modes/entries unchanged. Cover all roles and preserve status/help guarantees. Scope: admission ordering only, retaining atomic lifecycle exclusion.

## C9 — PRODUCT DECISION (MINOR)

Location: `tools/role_worktrees/routing.py:15-18; tools/role_worktrees/execution.py:53-54`.

Contract judgment: Q14 permits unique dispatch/run IDs but does not require the same ID or define a relationship between worker completion and command execution.

Own evidence: Writing the synthetic routing request then running with that same ID gave `REFUSED 1 run_id_used`. Reading A: one dispatch and managed run share a directory; reading B: dispatch ID and each command run ID are distinct namespaces/identities.

CORRECTION INSTRUCTION: Choose the ID relation first. Then commit `test_dispatch_and_managed_run_composition`: write request, execute command according to the chosen relation, write matched completion, preserve old evidence, and reject duplicate command runs. Cover every role and refreshed generations. Scope: output namespace contract/routing/execution/docs and coordinator handoff; do not overwrite retained evidence.

## C10 — REAL (MINOR)

Location: `docs/development.md:284-322; tools/role_worktrees/AGENTS.md`.

Contract judgment: AC16 and R17/R75/R98 require role routing, the installed wrapper and review-pool/concurrent database policy plus recovery guidance.

Own evidence: Own doc inspection: `--run-id=False`, `review_lead=False`, `leases/<role>=False`. `run --` appears in interface prose, but the H2 section lacks the executable wrapper example, role-terminal/path map and explicit review-pool concurrency boundary.

CORRECTION INSTRUCTION: Document actual commands, generation/run paths, role-to-terminal mapping, shared-review lease versus distinct-role concurrency, and safe stale/drift recovery. Commit first an independent documentation-contract check for the required facts and examples, rejecting a synthetic document missing the mapping or concurrency policy. Cover all roles and lifecycle/run/acceptance interfaces. Scope: durable docs/module instructions; exact protected instruction changes require human approval, no coordinator activation claim.

## C11 — REAL (MINOR)

Location: `tests/test_role_worktrees.py:309-324`.

Contract judgment: REVIEW.md explicitly includes tests that merely assert the implementation interpretation; R73-R77 require concrete documentation policies. This overlaps C10 in impact.

Own evidence: With synthetic handoff keywords and docs containing only `H2`, actual `test_legacy_and_handoff_contracts(f,'R73')` returned `OK None`; the documentation behavior named by the row was absent. No real private handoff was read.

CORRECTION INSTRUCTION: Replace misleading documentation row attestations with checks against their actual contracts, consolidated with C10. Commit first a mutation control where synthetic docs omit commands/mapping/shared-pool policy and the check fails; complete valid prose passes. Cover R17/R73-R77 and all supported command/role spellings without exact English sentence matching. Scope: meaningful controlled documentation checks, no requirement for exhaustive prose tests or weakening existing assertions.

## C12 — NOT REAL (N/A)

Location: `tools/role_worktrees/acceptance.py:72-87; tools/role_worktrees/database.py:80-114`.

Contract judgment: AC10/R69 require actual positive and negative lock controls; Q21 requires acceptance using production ports. No cited clause requires a separate acquisitions-array field in evidence.

Own evidence: Independent controlled `database.distinct` produced `[True, True, True, False]` and returned `None`. Production helper calls distinct before emitting ready; managed acceptance cannot launch children through that port unless those controls pass. Evidence initializer lacks a dedicated array, as claimed, but that alone is extra logging.

CORRECTION INSTRUCTION: No correction required. If explicit lock attestation is newly requested, first commit `test_acceptance_retains_lock_probe_attestation`: controlled successful controls appear in non-secret evidence; alias/negative-control failure prevents child launch and complete=true. Cover all three bindings and both reader invocations. Scope: evidence protocol only; never replace actual connection probes with labels or expose DSNs.

## C13 — REAL (MAJOR)

Location: `tools/role_worktrees/projection.py:99-118`.

Contract judgment: AC6 Docs prerequisites concern actual local document links, not inline/fenced code examples or malformed fragments of valid links.

Own evidence: Own synthetic projections refused title-bearing links, balanced-parenthesis destinations and both inline/fenced code examples with `REFUSED 1 missing_document_target`; `[x](b.md)` control returned `OK 13`. Case/NFD equivalence, root-relative links and invalid source encoding are not independently accepted as defects here.

CORRECTION INSTRUCTION: Resolve real Markdown local destinations accurately. Commit first `test_doc_links_markdown_semantics`: title, balanced parentheses, escaped/angle/percent-encoded and reference links resolve their pinned public target; inline/fenced examples are ignored; genuine missing/excluded targets still refuse. Cover sibling durable-doc roots and both readers. Scope: local parsing/resolution, no network access, private restoration or blanket case/Unicode rewriting of Git paths.

## C14 — REAL (BLOCKER)

Location: `tools/role_worktrees/model.py:99-100,154,163,191`.

Contract judgment: AC7/AC8/Q13 reject actual overlap with any registered checkout; filesystem aliases must not bypass placement checks.

Own evidence: On this filesystem: `alias exists True samefile True overlap False`; uppercase alias of the synthetic control checkout was accepted as the holdout root: `C14 holdout alias accepted OK True`. No holdout directory was created/read.

CORRECTION INSTRUCTION: Compare actual filesystem identities/ancestry including existing ancestor aliases before accepting placement. Commit first `test_layout_rejects_filesystem_alias_overlap`: samefile case alias is rejected for holdout/control, holdout/layout, layout/control and external-input/control; valid distinct paths remain accepted. Include normalization aliases where the host supports them and symlink controls. Scope: path containment only, preserve literal Git names and allow safely nonexistent reserved roots.

## C15 — REAL (MAJOR)

Location: `tools/role_worktrees/model.py:171-178; tools/role_worktrees/layout.py:105-109`.

Contract judgment: R101 and CLI secrecy require credential-looking metadata to exit 2 before persistence/output.

Own evidence: Synthetic optional password marker accepted and echoed: `C15 optional echoed True`; required marker: `REFUSED 1 missing_input path=None`. No real credentials were used.

CORRECTION INSTRUCTION: Reject credential-looking metadata at all relevant input boundaries with fixed exit 2 before mutation. Commit first `test_credential_metadata_never_echoed`: required/optional/external inputs and echoed terminal metadata contain synthetic tokens; reject sanitized with no state/output mutation. Cover URI/keyword spellings plus safe ordinary path and terminal-string controls. Scope: finite metadata validation, not secret-content scanning; coordinate common recognition rules with C16.

## C16 — REAL (MINOR)

Location: `tools/role_worktrees/execution.py:43; tools/role_worktrees/model.py:82-90`.

Contract judgment: R101 covers credential-looking extra argv, before launch.

Own evidence: PGPASSWORD, DB_PASSWORD, mixed-case PostgreSQL URI and driver URI each proceeded to `REFUSED 1 absent`; a pytest node ID containing `password=1` instead gave `REFUSED 2 invalid_input`. Thus obvious tokens bypass screening. The test-ID false positive needs a chosen ambiguity policy.

CORRECTION INSTRUCTION: Recognize finite obvious credential forms consistently at argv and metadata boundaries. Commit first `test_credential_token_spellings`: synthetic PG/DB password assignments, URI scheme case and supported driver variants all exit 2 before admission; documented safe arguments remain accepted. Include sibling absolute/input validators and a deliberate policy test for pytest node IDs. Scope: bounded token recognition, no arbitrary secret scanner, argv echo or child launch.

## C17 — REAL (MAJOR)

Location: `tools/role_worktrees/cli.py:46`.

Contract judgment: REVIEW.md forbids silently replacing explicit user input; run ID validation rejects empty strings.

Own evidence: Patched only the run port to capture its argument: explicit `--run-id ''` yielded `C17 code 0 generated True` and a generated 32-character ID.

CORRECTION INSTRUCTION: Default only when the flag is omitted; reject explicit empty IDs before mutation. Commit first `test_cli_explicit_empty_run_id`: empty exits 2 and never calls run; omitted produces a valid generated ID; valid supplied IDs survive exactly; invalid/oversize/control forms refuse. Scope: CLI defaulting, preserving routing/run validation and all sibling explicit-value semantics.

## C18 — REAL (MINOR)

Location: `tools/role_worktrees/model.py:82-96; tools/role_worktrees/cli.py:53-57`.

Contract judgment: AC15/Q11 classify malformed Unicode metadata as input exit 2 without traceback or mutation.

Own evidence: Own CLI calls for repo, holdout, roles_file and external input each returned `1 {"origin":"tool","status":"unavailable","code":1}`. Direct absolute path validation raised `UnicodeEncodeError`.

CORRECTION INSTRUCTION: Reject unencodable Unicode metadata at its boundary with sanitized exit 2. Commit first `test_metadata_lone_surrogates_exit_two`: each path field plus selected/terminal strings gets lone high/low surrogate inputs; no raw exceptions or mutation; valid CJK/accent/emoji controls pass. Scope: bounded metadata validation and consistent CLI classification, preserve operational ENAMETOOLONG exit 1.

## C19 — REAL (MINOR)

Location: `tools/role_worktrees/model.py:51-56`.

Contract judgment: Q12 and bounded metadata handling require regular non-symlink input and prompt invalid-input refusal.

Own evidence: Own subprocess on a synthetic FIFO layout.json: `C19 TIMEOUT 2s`; subprocess was killed/reaped by timeout. open blocks before the regular-file fstat check.

CORRECTION INSTRUCTION: Open metadata without blocking on special files and validate the opened descriptor. Commit first `test_metadata_fifo_refused_promptly`: synthetic FIFO for layout/state/roles returns input exit 2 within a bounded subprocess timeout, with no writer or mutation. Cover directories, symlinks and ordinary bounded files through the same helper. Scope: metadata read port; retain no-follow and size/depth controls.

## C20 — REAL (MAJOR)

Location: `tools/role_worktrees/projection.py:38; tools/role_worktrees/model.py:193-197`.

Contract judgment: G2 says earlier votes override selection; R83 requires forbidden sibling selection to fail. Explicit selection is reachable configuration, not authorization to override blindness.

Own evidence: Synthetic selected `reviews/old/votes/C1-claude-1.md`: `C20 excluded False published True`. No actual vote file was opened.

CORRECTION INSTRUCTION: Exclude recognized vote directories/artifacts regardless of explicit selection. Commit first `test_earlier_vote_selection_refused`: synthetic votes/ nested file, vote-validator.md and canonical basenames in both reader profiles give exit 2 and preserve prior ready generation; neutral selected handoffs remain supported. Cover normalized role-root spellings and aliases under the finite agreed vote naming convention. Scope: review-artifact profile only; do not ban public generic voter templates or unrelated neutral files.

## C21 — REAL (MINOR)

Location: `tools/role_worktrees/layout.py:100-110; tools/role_worktrees/cli.py:34-35`.

Contract judgment: Interfaces touched explicitly requires lifecycle status schema version 1. Q9 requires origin distinction, not necessarily a field literally called status.

Own evidence: `C21 schema MISSING absent {'role': 'validator', 'present': False}` from real controlled lifecycle; successful managed child had origin=child and no status. Accept the schema omission; reject the assertion that every child result requires a status key.

CORRECTION INSTRUCTION: Emit schema_version=1 consistently for lifecycle status, including absent CLI/Layout responses and create/refresh/remove outputs as applicable. Commit first `test_lifecycle_response_schema`: all role/operation present/absent responses have supported version, stable identity and documented fields; actual child/signal results retain distinct origin and mapped exit. Scope: response schema/callers/tests, not gratuitous duplicate child status fields or altered H1 semantics.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"NOT REAL","severity":"N/A","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C14","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C15","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C16","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C17","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C18","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C19","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C20","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C21","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
