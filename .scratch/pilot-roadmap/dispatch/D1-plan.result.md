DONE
head SHA: d00aa9886afbd815926498d24d36748aae94437f (branch integration/pilot-roadmap-b, not pushed)
outcome: The D1 contract and the plan notes are written. The five questions have recommendations, and the contract uses the recommended answers. No product code, test or tool changed.
report path: .scratch/pilot-roadmap/implementor/D1-plan-notes.md
files modified: .scratch/pilot-roadmap/contracts/D1-contract.md, .scratch/pilot-roadmap/implementor/D1-plan-notes.md
counts: 5 acceptance criteria, 37 edge-case rows, 0 existing tests that change. Lane: standard.

facts:
- F1 (review tables): reproduced, with one correction. The pages answer 200; their reads answer 503 `unavailable`. 2 of 114 tables are absent after `smi-ingest migrate`.
- F2 (`incompatible_route_mode`): reproduced. It occurs only for an enabled simulated keyword route, not for a provider route.
- F3 (corpus dates): reproduced. A 7-day schedule gives 1 post on 2026-10-04 and 0 posts on 2026-12-29. The guide already says that no match can be correct, but it gives no path to a result.
- F4 (label and repeated line): reproduced in EN and KO.

questions:
- D1-Q1: Which 503 answers must the setup remove? Recommended: those of absent tables. The conversation reads keep `configuration_required`, because storage is off by default.
- D1-Q2: Does the command of fact 2 work, or refuse with a hint? Recommended: it works. The simulated keyword route is off for that one invocation, and the check in `compose` stays.
- D1-Q3: Which walkthrough shows a result on each date? Recommended: the proposal walkthrough of guide section 12, documents only. The `/schedules` path itself then still gives no post at later dates. If R3 means that path, R3 conflicts with "no new feature", and the owner must decide.
- D1-Q4: How does a day-bound line state its zone? Recommended: the label has no zone and the value names it. The literal text of R4 (zone in the label) needs an edit of a protected test.
- D1-Q5: Where do stopped instances share a line? Recommended: in the activation panel only. The health panel keeps one block for each instance.

shared files:
- S28: catalogs.mjs, docs/user-guide.md, docs/tasks.md, docs/local-review.md
- M2 part B: catalogs.mjs, docs/user-guide.md, docs/local-review.md
- L1: docs/tasks.md
- Build order: after S28, M2 part B and L1.

checks (trial change in a scratch copy at 74027cf0, without S28, M2 part B and L1):
- Selected Python tests passed: 121 (with probes) and 64.
- Client tests: 42 of 48 files passed. Six files did not finish in the time limit and have no result: schedule-form, graph-state, monitoring-form, investigation-form-shift, learning-form, learning-screen.
- Not run: the full suite, tools/check.py, and the rows that section 4 of the notes names.
