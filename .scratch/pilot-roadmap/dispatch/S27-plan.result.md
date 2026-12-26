QUESTION

S27 plan: the contract and the plan notes are written and committed. 17 questions wait for decisions. No implementation started.

- Head: c6da9222d3c34a06daa562a0cc26ec0012c23907 on integration/pilot-roadmap (not pushed; tree clean).
- Contract: .scratch/pilot-roadmap/contracts/S27-contract.md
- Notes: .scratch/pilot-roadmap/implementor/S27-plan-notes.md
- Files modified: these two only. No product code, test or tools/ change.
- Counts: 18 ACs, 154 edge rows (E1 to E154), 7 parity rows (P1 to P7), 13 entries of existing tests (T1 to T13), 17 questions (S27-Q0 to S27-Q16).
- Lane: full. Risk flags: three additive tables; one TR2 member replaced (`supplementation` by `plan`); AGENTS.md files. No new route, screen or client reducer. No page, route or form retires; one T1 section is replaced and has the parity rows.
- D6: S11-R2-C1 is AC15 (E134 to E138). S11-R2-C3 is AC16 (E138 to E143). E138 tests both together: with only the first fix, a process stop can lead to a second paid request.

Questions (options and reasons are in section 2 of the notes; the contract holds each recommended option):

- Q0 Approve T1 to T13 and the AGENTS.md changes (nine files, one new pair). Recommended: yes.
- Q1 Storage. Recommended: three task-owned tables (plans, steps, decisions).
- Q2 The `supplementation` member. Recommended: replace it with `plan`; old documents read as `legacy`.
- Q3 Information value. Recommended: the installed operator points and minimum; no new threshold.
- Q4 Stop classes. Recommended: an eighth class `source_failed` for a known source failure, and the map of AC4.
- Q5 Supported field with a stale or unknown capture time. Recommended: fill only; no paid refresh, and never shown as fresh.
- Q6 Avoidance identity across routes. Recommended: exact platform, namespace, kind, native ID and field.
- Q7 Expansion rules. Recommended: none in S27; other scope needs a successor approval.
- Q8 Agent proposal of steps. Recommended: the Python method `check_steps` only; no new agent tool.
- Q9 `OSError` at the detail payload save. Recommended: the broad evidence publishes as `partial_update`.
- Q10 Old tasks and tasks in progress. Recommended: no backfill; import the saved decision at the next run.
- Q11 Maintenance. Recommended: a fourth stage with its own bound (4 x max_items); no DDL.
- Q12 CLI. Recommended: `reconcile-knowledge --task-runs [--limit N]`.
- Q13 Pipeline view. Recommended: a section of T1 from TR2; no new route.
- Q14 Plan revisions. Recommended: one plan with revision 1 for each task.
- Q15 Base. Recommended: start after S23 and S24 are installed (table count 107).
- Q16 Two installed results beside a detail step (an empty live reply; a failed broad record). Recommended: correct both in S27.

Not verified:

- No test and no database command ran for this plan. A script checked only the form of the contract (row numbers, columns, AC and row references).
- The test list comes from git grep and reading. A full run can show another pin.
- Q9 and Q16 describe installed behaviour inferred from the code. The first implementation steps must run these cases at the base.

One read outside my inputs was attempted: the S11 round 2 Validator vote file on coord, for more detail on D6. The permission check refused it. I saw no content and did not try again.

Still open from S24-gapmerge: Q1 (S24-G16 against the simulated pilot) and Q2 (approval of S24 T14 to T17).
