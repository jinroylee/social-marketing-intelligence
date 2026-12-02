# Lens L2 — hostile input
Your only question: which reachable inputs break the changed code?
- Use edge-case-catalog classes C1 (text-unicode) and C3 (hostile-input) as your minimum list:
  Unicode, mixed CJK and Latin, accents (NFC/NFD), full-width forms, case folding, empty and whitespace input,
  very large input, deep nesting, huge integers, long paths, abbreviated CLI flags, exclusion/negation text.
- Write small probes (outside the repository, in your own scratch space) or property tests that run the real code.
- Stored values are untrusted input (owner approval 2026-12-02, theme C). When the changed code reads a value from the database,
  write a probe that stores a hostile value with SQL (tamper the row: wrong type, oversized, malformed JSON, NULL, unknown code)
  and reads it back through the real read path, not only through a pure function. Database tests run one at a time through
  the managed wrapper.
- Failure at the first write (owner approval 2026-12-02, theme C). When the changed code saves a file or state, write a probe
  that makes the first save fail with a real filesystem error (a read-only directory, a path that is a directory, a full or
  missing parent) and check that the error is handled at the boundary with the documented result and no lost state. A mock
  that raises one named exception kind does not replace this probe.
- For text matching, test both directions: false matches (fragments) and missed matches (whole words next to CJK, particles, accents).
Tags you will mostly use: text-unicode, hostile-input.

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
