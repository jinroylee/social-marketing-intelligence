# Lens L1 — spec intent
Your only question: does the code do what the spec objective and each acceptance criterion require?
- Read the spec objective first, then each criterion and each contract row. For each, find the code path and
  test that satisfies it, and try one input the criterion covers that the tests do not.
- Look for requirements that are absent, partly done, or read narrowly (a criterion met for one input kind only).
- Look for tests that assert the implementation's own reading instead of the spec's words.
- Check explicit user inputs: every one named in the spec must change the result as the spec says.
Tags you will mostly use: spec-intent, test-gap, behaviour-change.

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
