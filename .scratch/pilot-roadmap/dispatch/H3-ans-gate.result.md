DONE

Task: H3-ans-gate — plan gate for the H3 contract (docs freshness and code registries).
Outcome: succeeded. VERDICT: APPROVED WITH CHANGES.
Head SHA (control checkout, unchanged by me): fd7a736f36534c125309b3bd1cdf009d49b92f85. Contract baseline: fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6.
Report: .scratch/pilot-roadmap/answers/H3-plan-gate.md (new file; nothing committed).

## Counts

- Definition changes: 5 (checked documents, repository listing, resolution corpus, new "Crossing set", new "Dropped / Masked").
- AC changes: 11 (AC3, AC4 twice, AC6, AC7, AC8, AC10, AC11, AC12, AC13, AC15, AC16). ACs added: 1 (AC17). ACs removed: 0.
- Rows changed: 2 (R52, R90). Rows added: 10 (R91–R100). Rows removed: 0.
- Decisions: 10 (Q1–Q10).
- Neutral constraints: 22.
- Escalations: 0.

## Decisions in one line each

- Q1 — (b): the contract's covered table; excluded crossing sets recorded as follow-ups; exact code lists in the contract appendix before review.
- Q2 — (a): interpretation statuses and campaign coverage reasons stay excluded; no drop or `KeyError` is documented as a fallback.
- Q3 — (a): a test alone does not make a set crossing.
- Q4 — (a): the four shared codes live in the recent registry.
- Q5 — (a): one generated `registry.mjs`, deterministic, with an equality test that writes nothing into the source tree.
- Q6 — (a) with one change: `examples/**/README.md` is also checked.
- Q7 — (a): the freshness tool, the allowlist, the literal-exception file and the generator become H1-protected paths (new AC17).
- Q8 — (a), bounded: a keyword is checked only where the parameter set can be read by the closed rule.
- Q9 — (a): HTML comment markers; a malformed marker fails the agreement test.
- Q10 — (a): each Appendix B drift item is a follow-up issue; H3 changes only document lists.

## Changes I made that the Implementor did not ask about

- Repository listing: paths resolve against the Git index, not only files present in the working tree. `docs/development.md` and ADR 0024 name paths that the H2 reader projection excludes, so the proposed rule would pass in the writer and fail in every managed reader run (R91, R90).
- Class order: the documented `Name.member/member` symbol form was unreachable because any span with `/` was classed as a path (R92).
- Name resolution also accepts imported names and eight language literals (`None`, `null`, `true` and the like) (R93).
- Allowlist entries get a closed `category`; an entry never covers a mention that the document presents as existing. The real-tree failure list is recorded before entries are written, and more than 80 entries comes back as a question (lesson ANSWER-003).
- A closed consumer table is required; AC13 referred to "a listed consumer" with no list.
- The timing test uses CPU time, a minimum of three runs and a ratio of 3, so that it holds while a second suite runs.

## For the product owner at the H3 sign-off (not escalations)

- Registry scope is staged. The task-failure and HTML-error vocabularies, interpretation statuses and campaign coverage reasons get no registry in H3 and need a follow-up ticket. This relies on the ticket sentence "the contract lists the sets it covers and the sets it leaves out, with the reason for each".
- Four new H1-protected paths, including the allowlist. Later tickets that add an allowlist entry will need exact approval for that file.

## Coordinator actions that follow

- File follow-up issues for the excluded crossing sets and the eight Appendix B drift items after the Implementor's report lists them.
- The ticket's words "or a test" are read as in the new "Crossing set" definition; annotate the ticket if you keep it in step with the contract.

## Files modified

- .scratch/pilot-roadmap/answers/H3-plan-gate.md (new)
- .scratch/pilot-roadmap/dispatch/H3-ans-gate.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool or docs file edited. No `.env` or credential file opened. No `orca` command run. Nothing committed.
