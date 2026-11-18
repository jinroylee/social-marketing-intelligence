# H2 constraints (neutral; from the plan gate, answers/H2-plan-gate.md)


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

## Additions from the gap decisions (answers/H2-r0-decisions.md)

15. Include public H1-monitored and docs-required tracked inputs, with fixed exclusions overriding them; refuse conflicting revisions before publication.
16. Use the fixed normalized name/path exclusion rules and exact per-role lesson profile; do not scan secret contents or infer arbitrary private-file categories.
17. Require holdout-free managed-writer revisions and external holdout placement; preserve H1's full-writer/sparse-reader recorder policy.
18. Store lifecycle/lease/profile state externally; validate source/index/permissions before use and refuse drift without automatic repair.
19. Use fail-fast atomic lifecycle/run admission and database leases; uncertain stale/orphan ownership requires coordinator recovery after stopped-process verification.
20. Apply the exact input, exit-status, connection-key and environment rules above; print no rejected values or credential-bearing exceptions.
21. Keep outputs generation/dispatch-specific and retain old evidence; missing required pinned inputs block publication.
22. Preserve other worktrees' effective Git configuration and index state; allow only the safe explicit worktreeConfig capability transition described above.
23. Put all reader caches externally without filtering the suite, changing H1 or lifting source permissions; fail readiness where ordinary write protection cannot be enforced.
24. Keep ordinary new tests in the default shared check with controlled fixtures; execute real provisioned DB/overlap acceptance separately and require actual passing evidence.
25. Preserve coordinator integration ownership, existing human approval gates and product boundaries; no automatic database, holdout or credential provisioning is authorized.

26. Correct ADR 0024's private artifact link as in R126; preserve benchmark facts/limitations, fixed exclusions and docs checks. Missing/excluded document targets report the source document and repository-relative target without target contents.
27. Reconfiguration uses idle validated removal under the old configuration, then new configuration and a new generation. Premature edits require restoring the old configuration; outputs are retained, and active/stale leases block retirement.
28. Absent-role run exits 1 absent and remove exits 0 absent; neither initializes nor mutates layout directories, permissions, state or outputs.
29. Dispatch artifacts use `outputs/<role>/<generation>/dispatches/<dispatch_id>/`; execution artifacts use `outputs/<role>/<generation>/runs/<run_id>/`. Equal IDs across namespaces are valid; duplicate run IDs remain refused. Execution results do not constitute worker completion. All callers and coordinator handoff consumers use these paths.
30. Successful acceptance retains actual same-key lock acquisition and cleanup results tied to its bindings/attempt: three simultaneous role acquisitions true and fourth review acquisition false. Missing, failed or mismatched receipt makes acceptance incomplete/nonzero; no credentials are recorded.
31. Extend R128/constraint 28 to refresh: with otherwise-valid input, absent-role refresh exits 1 absent and does not initialize or mutate layout directories, locks, permissions, state or outputs.
32. Preserve R10's operational exit 1 for host ENAMETOOLONG on otherwise-valid absolute paths across all consumers. Report fixed reason unsupported_path; acceptance may wrap it in acceptance_incomplete. Syntax/policy-invalid paths remain exit 2 invalid_input. Do not echo rejected path values or introduce guessed portable length limits.
33. Under `.scratch/pilot-roadmap/reviews/`, NFC/casefold each path component and split on ASCII hyphen, underscore and dot. Any exact token vote, votes, voter or voters makes the path fixed-excluded, overriding selection with exit 2 excluded_selection. Apply this at every depth to files/directories; preserve other exclusions and default-deny selection. Public templates/replay outside that root are unaffected. No content classifier is required; coordinator-selected neutral/external inputs must not contain relabeled/copied private votes.
34. Require strict UTF-8 for every tracked pathname in the candidate Git tree, including hidden and fixed-excluded entries, for all roles. Unsupported names refuse with exit 1 unsupported_git_path before checkout/publication; do not echo their bytes or read excluded blobs. Document the whole-tree boundary and cover visible/hidden/excluded synthetic cases. Failed refresh preserves the previous ready assignment, whose status/run validation uses its own supported revision.
35. Validate layout-independent operation/argument syntax and required values before layout/filesystem/repository access. Empty run commands, existing-detector credential-looking command tokens, missing create/refresh SHA and malformed/non-full-hex/option-looking SHA exit 2 with a fixed diagnostic regardless of layout availability; no argument values are echoed. Resource-dependent checks retain existing outcomes after syntax succeeds.
36. External status during same-role lifecycle contention fails fast with exit 1 busy, not drift or ready=true. Coordinate the complete readiness observation with lifecycle admission without initializing or mutating filesystem artifacts. After successful lifecycle completion validate the new generation; after completed rollback validate the retained generation. Preserve actual idle-drift and stale-ownership recovery refusals, other-role independence and ordinary stable status during managed runs. Do not relax ancestor permission checks or deadlock internal lifecycle responses.
37. Constraint 35 covers both `manage_role_worktrees.py` and `accept_role_worktrees.py`. Acceptance validates required `--base` and `--sha` against the existing lowercase 40-hex syntax before layout/filesystem/repository access; missing/malformed values exit 2 without value echo, mutation, evidence artifacts, database connection or check launch. Preserve sanitized parser diagnostics and permit the existing acceptance_incomplete envelope with invalid_input/code=2. Resource-dependent outcomes after valid syntax remain unchanged.
