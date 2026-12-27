QUESTION
S24-plan (contract and plan notes). The two files are complete. 16 questions are open for the Answerer or the coordinator.

Writer: implementor, branch integration/pilot-roadmap. Nothing merged, nothing pushed. No product code, test or tools/ change. No test was run for this plan, and no provider was called.
Head: 4e1fd3027f19a5752535dc59ecb6999ec661068b (git status clean). Commit "chore(scratch): S24 contract and plan notes".

Files:
- .scratch/pilot-roadmap/contracts/S24-contract.md (neutral contract; it states the recommended option of each question)
- .scratch/pilot-roadmap/implementor/S24-plan-notes.md (reasons, options, S19 to S23 interfaces, files shared with S23)

Counts: 18 ACs, 113 edge-case rows, 13 entries of existing tests that change, 16 questions (S24-Q0 to S24-Q15).
Lane: full (size L, migration, public /api/v1 change, protected AGENTS.md files). Expected product diff: about 2,300 to 3,200 lines without tests (estimate).

Routes and screen: S24 adds MC8 POST /api/v1/monitoring/assessments/semantic_shift, the method semantic_shift in MR7, MR8, IR1 and IC1, two M1 shell addresses, one M2 shell address and the series coded_negative_share. It retires nothing, so no parity rows apply. It adds no runtime component.

Questions (recommendation in brackets):
- S24-Q0 Edit the 13 existing-test entries and the seven AGENTS.md pairs as listed? [A: yes, approved at sign-off]
- S24-Q1 Coding vocabulary. [A: negative, positive, neutral, ambiguous, unresolved]
- S24-Q2 Denominator of the share. [A: resolved posts only, with a configured maximum of unresolved posts]
- S24-Q3 Change rule and direction. [A: both directions, one configured minimum in percentage points]
- S24-Q4 One model call for both windows, or one for each window. [A: one call, blind to the window]
- S24-Q5 Prompt and output schema. [A: offsets and exact quote; the quote is checked and not stored]
- S24-Q6 Language mix. [A: the model codes a language from a closed set; a configured maximum difference]
- S24-Q7 Independent validator. [A: a separate deterministic function that cannot be absent]
- S24-Q8 Saturated detection window. [A: not assessable, as a saturated baseline]
- S24-Q9 No baseline. [A: one call gives a snapshot with no change claim]
- S24-Q10 Runtime component. [A: none; a test proves zero automatic model calls]
- S24-Q11 M2 investigation of a shift alert. [A: add a third kind; it changes one installed CHECK]
- S24-Q12 Error codes. [A: reuse the installed semantic codes with general texts; add one code]
- S24-Q13 A pair that the budget blocked. [A: keep the installed rule: no second try for the same pair and configuration. The notes state the cost of this for the marketer]
- S24-Q14 Which assessments make the history point. [A: only those with the window as detection window]
- S24-Q15 ADR and evaluation cases. [A: one additive ADR; the case design in docs/evaluation.md; no evaluation run]

For the coordinator, about S23:
- S24 must start after S23 is merged. Both change the same M1 adapter, client files, catalogs, settings and test pins (notes section 5).
- The S23 contract does not list three existing-test pins that I found: tests/test_graph_pages.py:1836 (98 installed tables; S23 adds three), tests/test_s20_monitoring_limits.py:203 (22 /monitoring/ routes) and tests/test_s20_docs.py:317-324 with TABLES of tests/s20_support.py (a closed set of monitoring tables). I read these tests and did not run them.
