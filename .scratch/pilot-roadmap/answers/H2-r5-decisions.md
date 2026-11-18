# H2 round 5 — intent decision

Counts: one item decided, in scope; one added contract row and one neutral constraint; zero escalations. This is an intent decision, not a correctness vote or authorization for another correction round.

## C3 — DECISION: in scope; precedence applies to both shipped H2 CLIs

Round-4 constraint 35 applies to `tools/accept_role_worktrees.py` as well as `tools/manage_role_worktrees.py`. The acceptance CLI must check presence and syntax of both `--base` and `--sha` before layout/filesystem/repository access: each must satisfy the existing full lowercase 40-hex format. Missing or malformed values exit 2 with a fixed diagnostic regardless of missing/unreadable/host-unsupported layout; do not echo supplied values.

Acceptance may retain its existing JSON envelope (`status: acceptance_incomplete`, `reason: invalid_input`, `code: 2`) for post-parser syntax refusals; parser-level missing-value errors may retain the sanitized parser diagnostic. With valid argument syntax, resource-dependent checks keep their current outcomes: unavailable layout/commit exits 1, and a resolved non-commit object exits 2. No check launch, database connection, acceptance evidence artifact or layout mutation occurs for these argument errors.

This makes R135's examples explicit for the second entry point; it does not narrow or reverse the round-4 obligation. It requires no general argument-validation framework or new revision grammar.

### Contract row (ready to paste)

| R137 | C3 | Invoke acceptance CLI with missing or malformed --base or --sha (HEAD, abbreviated/non-hex/option-looking values), paired with missing, unreadable or ENAMETOOLONG layout; separately supply two valid lowercase 40-hex values. | Missing/malformed revision arguments exit 2 with a fixed sanitized diagnostic before layout/filesystem/repository access, with no value echo, database/check launch, evidence creation or mutation. Acceptance may retain acceptance_incomplete/invalid_input/code=2 for post-parser refusals. Valid syntax proceeds to existing resource checks: operational unavailability exits 1 and resolved non-commit object exits 2. | AC15, R13, R24, R132, R135 |

### CONSTRAINT (neutral)

Apply layout-independent revision argument validation before layout access in both H2 CLI entry points, including acceptance's `--base` and `--sha`; retain the existing syntax and resource-dependent outcomes.

### Rationale

The round-4 rule described the input boundary, not a special privilege of the lifecycle CLI. Acceptance is another shipped consumer of the same full-revision contract and already participates in the shared exit-code rules. A malformed revision can be identified without setup, so neither a missing layout nor an unsupported layout path should change its classification. Preserving the acceptance envelope avoids unrelated interface churn.

## CONSTRAINTS (neutral; addition ready to paste)

37. Constraint 35 covers both `manage_role_worktrees.py` and `accept_role_worktrees.py`. Acceptance validates required `--base` and `--sha` against the existing lowercase 40-hex syntax before layout/filesystem/repository access; missing/malformed values exit 2 without value echo, mutation, evidence artifacts, database connection or check launch. Preserve sanitized parser diagnostics and permit the existing acceptance_incomplete envelope with invalid_input/code=2. Resource-dependent outcomes after valid syntax remain unchanged.

## ESCALATE: none

No spec requirement changes. No tests, application edits, lifecycle operations or credential-file reads were performed. Further correction scheduling and final disposition remain with the coordinator and human sign-off process.
