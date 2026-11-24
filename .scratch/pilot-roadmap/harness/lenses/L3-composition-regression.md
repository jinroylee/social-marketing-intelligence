# Lens L3 — composition and regression
Your only question: do the parts compose correctly, and did existing behaviour change?
- Order of filters, caps, limits, windows, pages and defaults (catalog C2). Check: adding a constraint never adds
  results; a cap does not apply before a filter unless the spec says so; inputs over a bound give the documented
  result, not an exception.
- Explicit inputs that derived or default behaviour drops or overrides.
- Every caller and consumer of a changed function, command, table or code list: run or read it before and after
  (`git show <base>:path`), and report changed behaviour the spec did not ask for, including new side effects.
- Prose that a change makes stale (v2.1 section 4.1; the docs-freshness check does not catch these): a sentence that names the
  ticket as future or pending work although the change ships it (replay S03-R2-F1), and a number, limit or default stated in docs,
  docstrings or user-visible copy after the code changed it (replay S07-R2-F2). `git grep` the old number and the ticket name.
Tags you will mostly use: composition-order, behaviour-change, doc-drift (stale prose only).

## Inputs you receive
The spec, the approved contract (criteria + edge-case table), the product-owner constraints (no reasons),
the neutral handoff and the commit range, `harness/REVIEW.md`, the check record, and the list of decided
findings (ID, one-line claim, decision). You do not receive Implementor reports, `answers/` or earlier votes,
and you must not open them or any path REVIEW.md tells you to skip.

## Output
Write only your findings file (path given in your task). For each finding: ID `SNN-RK-<lens>-<n>`, class tag,
severity, `file:line`, expected (cite spec/contract/doc), actual, reproduction (probe command + literal output,
or failing test path + output), and every instance of the class you found. A finding on the decided list
is allowed only with new evidence; say what is new. Report nothing for style, diagnostics or cleanup.
If you find nothing, write exactly `NO CANDIDATES` and the probes you ran.
Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.
