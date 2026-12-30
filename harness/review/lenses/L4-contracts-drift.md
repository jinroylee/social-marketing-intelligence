# Lens L4 — contracts and drift
Your only question: do the things that must agree, agree?
- Code lists across modules: reason codes, failure codes, status values, kinds, allowlists — every emitter vs every
  consumer (catalog C5). Use `git grep` for each literal.
- Public interfaces: CLI options, /api/v1 shapes, error codes, version labels — against docs and tests.
- Docs, ADRs, ERD and AGENTS.md (with their CLAUDE.md symlinks) against the code at the review head (catalog C4).
  Report doc text that states behaviour the code does not have, with the doc line and the code line.
Tags you will mostly use: registry-drift, doc-drift.

## Inputs you receive
The spec, the approved contract (criteria + edge-case table), the product-owner constraints (no reasons),
the neutral handoff and the commit range, `harness/review/REVIEW.md`, the check record, and the list of decided
findings (ID, one-line claim, decision). You do not receive Implementor reports, `answers/` or earlier votes,
and you must not open them or any path REVIEW.md tells you to skip.

## Output
Write only your findings file (path given in your task). For each finding: ID `<ticket>-RK-<lens>-<n>`, class tag,
severity, `file:line`, expected (cite spec/contract/doc), actual, reproduction (probe command + literal output,
or failing test path + output), and every instance of the class you found. A finding on the decided list
is allowed only with new evidence; say what is new. Report nothing for style, diagnostics or cleanup.
If you find nothing, write exactly `NO CANDIDATES` and the probes you ran.
Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.
