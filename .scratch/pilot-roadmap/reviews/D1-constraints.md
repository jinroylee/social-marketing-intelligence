# D1 constraints (they win over the contract)

Decided by the coordinator on 2026-12-29 with the recommended option of the plan author. Each one is listed in the sign-off pack.

- **D1-Q1**: the setup removes the 503 answers of absent tables. The three conversation reads keep `configuration_required`.
- **D1-Q2**: the command works. The simulated keyword route is off for that one invocation; the check in `compose` stays.
- **D1-Q3**: documents only. Requirement R3 means Walkthrough W (guide sections 12.1 and 12.2). Section 14 states the empty result of a schedule and sends the reader to section 12. No tool that makes other dates.
- **D1-Q4**: the label has no zone; the value names it. Requirement R4 is met by the line, not by the label alone.
- **D1-Q5**: only the activation panel groups stopped instances. The health panel keeps one block for each instance.
- **Lane**: standard (Answerer, answers/L1-D1-lanes-ans-decisions.md). It becomes full if D1 changes SQL, an `AGENTS.md` file or another protected file.

## Gap decisions (reviews/D1-contract-gaps.md; 12 gaps, all accepted)

- **D1-G1**: the shared line shows the NEWEST "last recorded" time of its instances, not the time of the first one. E31 gets times where the two rules differ (start 09:00 with record 18:00; start 12:00 with record 12:00: the line shows 18:00).
- **D1-G2**: the rule of AC2 uses the resolved mode and not the text of the file. Add the row: `enabled = true` with no `mode` key gives `accepted`.
- **D1-G3**: E33, second case: the unreadable text `Stored value cannot be read` and its KO text.
- **D1-G4**: E32 uses reachable orders: stopped-on, stopped-off, stopped-on (two lines, the first with the count 2); stopped-on, stale, stopped-on (two lines).
- **D1-G5**: E34: DR3 gives no answer for longer than the bound while the other reads continue.
- **D1-G6**: E6 names the input: the sample is published with its caption interpretations, and the shortlist has one selected candidate at least.
- **D1-G7**: add the row: one request ID first with no file, then with Config S, gives `task_request_conflict`, exit 1 (installed). Guide 4.4 tells the reader to use a new request ID.
- **D1-G8**: AC1 has the limit of E7: D1 adds only the review tables to what the installed command does.
- **D1-G9**: E22: status `waiting`, reason `live_operation_authorization_required`, `resumable` true, exit 0, no HTTP request.
- **D1-G10**: the count is the number in the list of the reply. Add the row with 25 stopped instances: the line says 20, and the health panel keeps its installed text of the shown and total count.
- **D1-G11**: the count text is EN `{count} stopped instances in this list` and KO `이 목록의 중지된 인스턴스 {count}개`. It is at the end of the line. A line for one instance has no count text.
- **D1-G12**: "Screens" is each registered page route, with a valid ID where the route has one. The test reads the route table and does not hold a closed list.
- **Two readings (section 3)**: `data-discovery-switch` holds the index of the line. E13, second case: a new workspace. E14: three request IDs. AC3: "the first publication of this post in the workspace". E25: `daily_at` before the clock of the case. AC1: "a database that exists" has the meaning of G8.
- **Documents (section 4)**: add guide section 24 (the override sentence gets the exception). `docs/development.md` and `src/smi_review/configuration/AGENTS.md` do not change: their rule stays true, and the exception is in `docs/tasks.md` and in the guide. The contract says so.

## Answers to the gapmerge questions (dispatch/D1-gapmerge.question-1.md)

- **D1-G12 (changed)**: option A. The test reads the page addresses from their sources in the code (the method `_get`, the two patterns, the four address tables). An address with no sample fails the test. No product code changes for this.
- **D1-G10 (changed)**: option A. The health panel does not change: with 20 of 25 instances it shows `Instance count: 25` and `More instances exist: Yes`, and the KO texts.
- **D1-G1 (added)**: option B. A stopped instance with a "last recorded" time that cannot be read keeps its own line with the installed text, and the count of the shared line does not include it. This is the same rule as for an unreadable state or switch value.

## Round 1

- **D1-r1-C1** (Answerer, a): D1 does not change for simultaneous first runs of `smi-ingest migrate`, and the backlog gets one item for one lock around the full setup command.
