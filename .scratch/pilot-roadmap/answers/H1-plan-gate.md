# H1 plan gate

## VERDICT: APPROVED WITH CHANGES

Reviewed H1, harness v2, the contract and six questions, POPOSAL.md, operational functional requirements, earlier Answerer boundaries and the empty Answerer playbook (zero lessons). This approves contract intent, not protected changes or human sign-off. All six H1 requirements remain required; application behavior and actual human quality acceptance remain unchanged.

## Contract changes

Append the following text to the named ACs; retain their existing requirements. Six AC amendments, eight added edge-case rows, zero removals.

- **AC2 addition:** “Existing executable test code includes imports, decorators, module/class setup, fixtures and helpers, not only test-function bodies. Changes to these existing structures require approval; formatting-only changes with identical parsed structure and unchanged suppression comments do not. Additive ordinary tests must not replace, shadow or disable existing tests or assertion bindings. Unsupported monitored syntax fails closed with INPUT_INVALID.”
- **AC4 addition:** “The protected map also includes the harness's holdout tests, replay/, lenses/, REVIEW.md, Validator prompt and section 4 of harness-v2.md. Their concrete repository paths are documented and tested; future holdout roots are explicitly registered before use. Protecting all of harness-v2.md is permitted. Gate-affecting pytest configuration is protected even when embedded in pyproject.toml; unrelated settings need not be protected.”
- **AC5 addition:** “Use an immutable approval reference independently approved by the human product owner at checkpoint/sign-off, with manual provenance verification recorded outside the candidate and supplied by the coordinator. No signing infrastructure is required. Agents may write requests only; neither the coordinator nor the Answerer grants approval. A caller-supplied reference is not itself proof of authority: the trusted approval context must bind that exact reference to the actual human decision and be independent of candidate-controlled files/options. Missing context, replacement references, pending requests and revoked approvals authorize nothing. Exact human approval may cover any listed rule, without changing a product requirement. H1 bootstrap uses this same procedure: pending protected changes fail the guard; sign-off supplies exact approval before a green full record and completion. No bootstrap bypass or approval inferred from this plan exists.”
- **AC7 addition:** “The two scratch exceptions cover output artifacts only, never executable check inputs or approval authority. Matching reuse requires the full SHA, resolved base, full-run command/mode, guard/record schema and effective trusted approval context to agree. Recheck current cleanliness, approval validity and artifact integrity before reuse. A valid failed record is reusable failure and preserves its nonzero result; it is never green success.”
- **AC10 addition:** “The recorded command neutralizes inherited PYTEST_ADDOPTS rather than selectively stripping only -x; the child still uses approved repository pytest configuration. Collection errors must not stop other collectable tests from running, unless execution is interrupted or cannot proceed; record collection errors explicitly. No subset command or interrupted run qualifies as a successful full record.”
- **AC11 addition:** “Serialize default attempts by execution identity, including base and approval context, and recheck for matching evidence after acquiring the lock. A changed identity must not reuse a same-SHA record. A crashed/interrupted attempt must not leave a permanent lock or a reusable success. Approval revocation invalidates reuse without deleting historical evidence. No agent may hand-author or edit check-result artifacts to claim success.”

Paste these rows after R51, using the existing table columns:

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
| --- | --- | --- | --- | --- |
| R52 | C5 registry-drift | Modify each documented holdout/replay/lens/REVIEW/Validator path or harness-v2 section 4 without approval. | Exit 1, PROTECTED_CHANGE for each; pending approval request does not authorize it. | AC4, AC5 |
| R53 | C2 composition-order | Candidate adds an exact-looking approval and supplies its own reference; then repeat with the same scope in an independently human-approved immutable reference and trusted context. | First exit 1, APPROVAL_INVALID; second exit 0; changing one approved content digest or replacing the trusted reference restores refusal. | AC5 |
| R54 | C6 behaviour-change | Human approval covers exactly one added executable skip; repeat with approval only for a different path/rule, then with the approval revoked. | Exact approved case exit 0; other cases exit 1 with SUPPRESSION_ADDED; no wildcard authority. | AC3, AC5 |
| R55 | C6 behaviour-change | Alter an existing test helper/import/decorator to bypass an assertion; separately add a duplicate test name that replaces an existing test; separately reformat unchanged syntax. | Unapproved executable changes/replacement exit 1, TEST_CHANGE; formatting-only case exit 0. | AC2 |
| R56 | C2 composition-order | Existing valid success for SHA S/base B/context A; request S with another base or revoked/replaced approval context. | No reuse as success; changed valid execution identity requires its own check, and invalid approval fails the guard. Historical record unchanged. | AC5, AC7, AC11 |
| R57 | C6 behaviour-change | Inherited PYTEST_ADDOPTS is '-k one_case --maxfail=1'; suite has two failing test nodes. Separately include a collection error and one collectable failing node. | Both failures run/count in the first case; collection error and collectable failure both appear/count in the second; full-run exit nonzero. | AC9, AC10 |
| R58 | C6 behaviour-change | A matching valid failed record exists; request default reuse. Separately terminate an in-flight recording process, then request explicit rerun. | Failed record returns its nonzero result without a child; terminated attempt cannot be success or block the explicit new immutable attempt permanently. | AC7, AC9, AC11 |
| R59 | C2 composition-order | H1 protected patch has only an agent-written request and this plan verdict; subsequently the human signs off its exact scope through the trusted approval procedure. | Before sign-off: guard exit 1, PROTECTED_CHANGE, no green full record; afterward: covered violations cleared, remaining full checks still required. | AC4, AC5, AC6 |

## Decisions

1. **Approve with constraints:** use conservative structural review of existing executable Python/Node tests. Exact human waivers may authorize listed rules; agents cannot waive failures or use a waiver to change requirements. Ordinary additive tests and harmless formatting remain possible.
2. **Approve the immutable-reference/manual-provenance option:** the coordinator relays an actual human checkpoint decision, never creates authority. Pin the reference and provenance outside the candidate; no signature/key infrastructure, self-attestation or H1 bootstrap exemption.
3. **Approve existing preflight exceptions:** permit only non-input artifacts under the two named scratch roots; reject tracked dirt and other nonignored untracked files. Record the actual executed SHA, never a later handoff SHA.
4. **Approve prerequisite short-circuiting:** preserve not_run/null and truthful interrupted/unparseable states; do not aggregate unrelated prerequisite stages. A started pytest run must enumerate collectable failures without first-failure or inherited selection limits.
5. **Approve the proposed interface and bounds:** retain full flags, CLI/env/fallback base precedence, schema 1, diagnostics and 8 MiB/32 MiB/depth-64 limits. Include harness-protected surfaces and gate-affecting settings; stream logs without those input caps.
6. **Approve default reuse and explicit rerun:** reuse only validated evidence for the complete execution identity and propagate failed results. Serialize concurrent defaults; retain immutable attempts; corrupt evidence requires explicit recovery, not silent replacement.

## CONSTRAINTS (neutral)

1. Only an actual human product-owner checkpoint/sign-off grants approval; agents may author requests only.
2. Approval binds exact ticket, base, paths, rules and before/after digests to independently verified human provenance; candidate content and caller assertions cannot establish trust.
3. Pending, revoked, mismatched or missing approval cannot authorize a violation; H1 has no bootstrap bypass.
4. Protect all H1 and harness-v2 protected surfaces, including the guard, recorder, approval mechanism and gate-affecting configuration.
5. Inspect executable Python and Node test structures and real suppression comments; do not execute inspected code or treat quoted fixtures as executable suppressions.
6. Preserve test behavior unless explicitly approved; unsupported inspection inputs fail closed; ordinary additions cannot replace existing tests or bindings.
7. Keep the chosen comparison window and resolved base in diagnostics and records; never substitute another baseline to clear violations.
8. Record only clean committed inputs, with the two output-only scratch exceptions; preserve the actual executed SHA and invalidate changed source identity.
9. A full recorded run uses no inherited pytest subset/early-stop options and reports all collectable failures, collection errors and actual stage states.
10. Reuse requires matching execution identity, valid current approval, clean inputs and verified immutable artifacts; reusable failure stays failure.
11. Serialize matching default attempts, retain explicit reruns separately, and recover interrupted attempts without inventing counts or success.
12. Keep secret files and environment values out of inspection output and records; emit no source excerpts and preserve complete sanitized execution evidence.
13. H1 completion requires human protected-change sign-off and a valid green full record; this Answerer verdict supplies neither.
14. Keep application interfaces, product requirements, live-provider authority and human product-quality acceptance outside H1.

## Rationale

Conservative structural review satisfies the guard's objective without pretending to decide semantic equivalence. Exact human waivers permit legitimate repairs while preserving the owner's exclusive authority; a waiver cannot silently remove a product requirement. Existing S01 permission to repair clock fixtures is not an H1 approval for a new patch.

The local pilot needs a reviewable trust boundary, not new key-management infrastructure. Manual provenance against an immutable human-approved reference is sufficient within the supervised local harness; it is not cryptographic protection against an administrator controlling both the checkout and trusted invocation. H1's protected-file bootstrap must remain visibly pending until the already-required human checkpoint; a failed guard is evidence, not grounds to bypass it.

Output exceptions prevent recording from dirtying its own source identity. Base and approval context change what was verified even for the same SHA, so SHA-only reuse is unsound. Keeping prerequisite short-circuiting limits scope while removing pytest early stops makes the required full-run evidence truthful. Harness-protected paths already exist in the governing rules and are not a new product feature.

## ESCALATE: none

No spec requirement needs to change. Actual protected-file approval remains the existing human checkpoint/sign-off obligation, not authority delegated to this Answerer.
