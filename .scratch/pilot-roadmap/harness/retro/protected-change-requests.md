# Protected change requests (APPLIED 2026-12-02 at checkpoint 10: themes A, B, C; the rest stay pending for checkpoint 20)

Owner decision D2 (answers/OWNER-2026-12-02-checkpoint-10.md): approved A (REVIEW.md severity of a partial correction), B (Validator template: one-boundary method for failure-path and sibling classes) and C (Lens L2: stored-value tamper and first-save failure; replay check in harness/replay-runs/RESULT-2026-12-02-L2.md: PASS). Theme D (section 4.4 step-back note) and all single-ticket requests below are still pending for checkpoint 20.

# Pending PROTECTED CHANGE REQUESTS (the product owner decides at a checkpoint)

Protected: the lenses, `REVIEW.md`, section 4 of `harness-v2.md`, the Validator template (`templates/validator-vote.md`), the holdout tests, `tools/check.py`.
Before the owner approves a change to a lens or REVIEW.md, the hunters run on `harness/replay/` three times; a changed lens must not find fewer replay defects.
No request below has been applied. Source of each: the ticket's Retrospector summary (cited finding ids are in `harness/ledger.jsonl`).

## H1 (4 requests)
Summarized in `reviews/H1-signoff-pack.md` line 17 (lenses L2 and L3, the Validator template and one more). The full text was in the H1 Retrospector's report, which is not stored
separately; reconstruct it from `harness/retro/H1-deltas.jsonl` (the lessons that cite the same finding ids) if the owner asks.

## H2 (6 requests, Retrospector 2026-11-20)
1. Lens L1: run the documented invocation once from the control checkout (no database) and report the differences from the controlled tests.
2. Lens L4: when a correction changes one entry point, check that all sibling entry points apply the same rule.
3. `REVIEW.md`: a defect that shows only in a real launch or the real caller environment is a valid finding; stub-only test coverage is a test-gap.
4. `harness-v2.md` section 4.4: run a focused hunt on the corrections of acceptance findings before the next real acceptance attempt.
5. `harness-v2.md` section 4.3: while the Validator runs on the Claude family, the tally records "same-family". An ACCEPT then needs at least one REAL vote with its own
   reproduction that runs the real code path.
6. Validator template (different content from H1's request): mark any suggestion beyond the binding decisions as non-binding.

## S19 (4 requests, Retrospector 2026-11-20)
1. `harness-v2.md` section 4.4: when one class is accepted in two consecutive rounds, the Implementor writes the whole-class step-back note before the next round, not only after round 3
   (S19-R1-C1, S19-R2-C1, S19-R3-C1).
2. Lens L2: treat stored database values as untrusted input and probe them through the real read path with SQL tamper, not only pure functions (S19-R2-C1, S19-R3-C1).
3. Validator template: a correction for a hostile-input finding names the whole catalog class and every layer of the read path; a scope line that limits it to one file or field must
   cite the decision that allows it (S19-R1-C1, S19-R2-C1).
4. `REVIEW.md`: a sentence or instance that an accepted correction instruction explicitly excludes counts as decided in later rounds, unless there is new evidence
   (S19-R3-C3, S19-R3-C4, S19-R3-C5, S19-R3-C6).

Overlap note: H2 request 6 and S19 request 3 both change the Validator template; H2 request 4 and S19 request 1 both change section 4.4. The owner may want to merge each pair.

## H3 (4 requests, Retrospector 2026-11-24)
1. `REVIEW.md` tally rule: record the Validator's severity next to the voters' most common severity; when they differ by two levels, or the input does not occur in the real tree, list the finding as "BLOCKER by tally, validator MAJOR/MINOR" (H3-R4-C3, H3-R5-C1, H3-R5-C2, H3-R6-C1, H3-R6-C2).
2. Lens L4: add a probe: when a test helper reads a grammar that the checked tool also reads, or two checks share flags, probe inputs on which the two readers must differ (H3-R1-C11, H3-R2-C1, H3-R6-C2).
3. Validator template: for a class of three or more siblings, the correction instruction names the step-back method (real parser or total boundary) instead of the next variant (H3-R3-C1, H3-R4-C2, H3-R5-C1).
4. Holdout support: generalise `link_tool_parser` (added to the H3 holdout support on 2026-11-24) so every ticket's copies receive declared untracked tool dependencies (H3 holdout incident).

## S09 (6 requests, Retrospector 2026-11-25)
1. Lens L4: add a probe for each call boundary that classifies exceptions, with one exception outside the listed kinds (RecursionError from a 20,000-deep JSON body) at every declared site. (S09-R3-C3, S09-R2-C1)
2. Lens L3: add a probe that raises a second exception from a finally or cleanup path after a first stage exception, and compares state and retries. (S09-R3-C2)
3. `REVIEW.md` candidate origin tags: a further instance of an accepted class carries the root finding ID; UNFIXED-ACCEPTED only when the exact reproduction still fails. (S09-R2-C1, S09-R3-C2, S09-R3-C3)
4. `REVIEW.md` tally rule: the ticket severity is the lowest REAL severity, shown beside the tally severity (matches H3 request 1 and the tally.py backlog line). (S09-R1-C1, C2, C3, C6)
5. Validator template: a correction instruction for a class accepted in an earlier round names the one-boundary method and marks per-site mechanisms non-binding (extends H3 request 3). (S09-R1-C4, S09-R2-C1)
6. Holdout tests (next ticket with exception rules): for each AC clause that says a raised exception counts as failed, assert the component count, the tick count and `last_successful_tick_at`. (S09-R2-C1, S09-R1-C4)

## H5 (5 requests, Retrospector 2026-11-25)
1. Lens L3: add a probe: run each documented user command in a clean copy and compare git status including ignored files. (H5-R1-C8, H5-R2-C2)
2. Lens L1: add a probe: run each new gate or threshold stage on the ticket's own range and report the figure beside the threshold. (H5-R1-C1, H5-R2-C3)
3. `tally.py` and `REVIEW.md`: for ANSWERER (PRODUCT DECISION) outcomes the tally severity prints '-'; print the Validator's severity so the ledger needs no soft judgement. (H5-R1-C7, H5-R2-C4)
4. H5's own protected files, follow-up ticket with owner sign-off: `tools/check.py:44` (the types stage should fail on a nonzero mypy exit, not only on a text pattern; H5-R2-C1, H5-R1-C4) and `pyproject.toml:230` (coverage source should include new unimported directories; H5-R2-C3).
5. `tools/check_record.py` and `tools/h1/recording.py`: a record is always serial; add a `--parallel` pass-through only after the test PostgreSQL runs natively (H5-R2-C4, product decision).

## S10 (1 request, Retrospector 2026-11-27)
1. `REVIEW.md` verify step: FIXED for a value derived per item needs one probe on the real producer's multi-entity shape (for example several posts in one observation), not only a one-entity fixture. (S10-R2-C1; verify-r1.md marked S10-R1-C1 FIXED after a one-post probe)

## S11 (4 requests, Retrospector 2026-12-01)
1. Lens L2: at each new failure boundary, probe a real filesystem OSError at the first save (payload root replaced by a file) and wrong-type source fields (S11-R1-C2, S11-R2-C1).
2. Lens L3: for each new stored key that a reader takes from a fixed place, run each installed feature that wraps or rewrites that state together with the new feature (S11-R1-C4, H5-R1-C7).
3. Validator template: for a failure-path class, the total boundary over every exception kind is binding, not a non-binding mechanism (S11-R1-C2 -> S11-R2-C1, S09-R2-C1).
4. `REVIEW.md` section 4.3: a verifier PARTIAL of an accepted MAJOR keeps that severity when the remaining instance fails the same binding sentence on real input; being rare does not lower it (S11-R2-C1).

## S17 (3 requests, Retrospector 2026-12-07)
1. `REVIEW.md` severity of a partial correction: state which severity opens the rule, the tally severity or the Validator severity. In S17 the original (R2-C1) had tally MINOR and Validator MAJOR, its residual (R3-C1) failed the same binding sentence (AC9, HTTP 200 at every byte limit) on real input, and the round-3 verify step said the rule "could retain MAJOR" and left the decision open. Also decide in harness-v2.1 sections 4.2 and 4.4 whether a round-3 residual of a class corrected in rounds 1 and 2 goes to the Implementor when it is a real-input failure of a binding AC sentence, even at MINOR (S17-R3-C1 closed as a known issue with an open owner decision).
2. Validator template: for a response-size class, the correction instruction requires one budget over every field that grows with stored or requested data and a worst-page test, not a cap for the named list (S17-R1-C5, S17-R2-C1, S17-R3-C1). The same sentence is in VALIDA-004 as a playbook lesson; the template change makes it binding.
3. Lens L2 (replay check required before approval): add the probe "for each capped response, echo-field probe with the longest accepted request or scope value at the largest page" (S17-R3-C1; the hunter-L2 playbook add carries it until the lens changes).

## S12 (4 requests, Retrospector 2026-12-08)
1. `harness-v2.1.md` section 4.2: when an accepted MINOR finding in round 2 or later is one layer of the binding method for an accepted MAJOR of the same class, it is corrected with the MAJOR, not recorded as a known issue. In S12 the round 2 method had a write layer (date bound, S12-R2-C1) and a page layer; the MINOR rule removed the write layer, and round 3 (S12-R3-C2) and round 4 (S12-R4-C1) found the same gap again.
2. `harness-v2.1.md` section 4.2: state what "accepted findings are open after round 2" means for the step-back note. In S12, MAJOR findings S12-R2-C2 and S12-R2-C3 were open after review round 2, but the note came after round 3, when four MAJOR findings of the same class were open (S12-R3-C1, C2, C4, C5) and a fourth round was necessary. This is further evidence for the pending theme D (S19 request 1).
3. Validator template (extends S17 request 2): for a response-size class, the correction instruction requires one reply budget over every route of the module, registered at one point with a structural test, and sizes the worst input in reply bytes (U+0001 text, repeated set members, values sent two times). (S12-R2-C2, S12-R3-C2, S12-R3-C3, S12-R3-C9)
4. Lens L3: for each correction that gives a value a new shape (an unreadable marker in place of a list, a moved key), feed the new shape to every consumer, client renderers included, and report each exception. (S12-R4-C2; the verify step found it, no hunter did)

## S13 (8 requests, Retrospector 2026-12-10)
1. Contract Risk flags (plan gate; `harness-v2.1.md` section 2 and the gate-examiner brief): the Risk flags list each existing test that pins a value the ticket changes: the installed-table count, the API route count and route set, a code set, the visible text of a code that a screen now shows as catalog text, and a module list that a test helper copies (catalog C4.7). The owner approves the whole list once at the plan gate. In S13 the Risk flags listed only the `git grep -n /tasks -- tests` hits, and the owner had to answer five approval rounds for existing-test lines (S13-Q3, Q3b, Q3c, Q3d, Q3e), plus one line that the coordinator allowed alone (`tests/test_graph_pages.py:1265`). (S13 incident CONTRACT RISK FLAGS MISSED EXISTING TESTS; S13-R2-C12, S13-R3-C1)
2. Guard (`tools/check.py`, protected): decide whether the guard allows a route-call-only edit of an existing test without per-line approval. A route-call-only edit changes only the URL path of a call to a retired route, and keeps every assertion. The proposal: the guard reports such a line as ROUTE_CALL_CHANGE, and one owner approval per retired route (named in the contract) covers all of its lines. Assertion and literal changes keep the per-line approval. S13 had 29 TEST_CHANGE and 16 ASSERTION_CHANGE lines in 16 existing test files.
3. Sign-off pack, AGENTS.md: the S13 diff changes 5 AGENTS.md files (`src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_tasks/AGENTS.md`, `src/smi_tasks/lineage/AGENTS.md`; the CLAUDE.md symlinks are unchanged). The guard reports them as PROTECTED_CHANGE. The owner approves or rejects them at the S13 sign-off, together with the coordinator-only line `tests/test_graph_pages.py:1265` ('all 92 installed tables' to 'all 93 installed tables'). If the owner rejects that line, the docs phrase and its test cannot both hold.
4. `harness-v2.1.md` section 4.2 (extends S12 request 2 and theme D): make the step-back trigger mechanical. When an accepted MAJOR finding is open after round 2, the round close writes the step-back ticket before any correction ticket; the coordinator may skip it only with a recorded reason. Also add: an accepted MAJOR that is one instance of a rule for every item (AC11 "Every text uses `task.*` catalog keys") opens the step-back at once, even in round 1 or 2. In S13 the note was skipped after round 2 (R2-C7, C10, C12 open) and came after round 3; rounds 4 and 5 followed. (S13 incident STEP-BACK NOTE SKIPPED AFTER ROUND 2; S13-R2-C12, S13-R3-C1)
5. Validator template (extends S12 request 3 and S17 request 2): for a display class (an AC that routes every text through catalog keys), the correction instruction requires one display schema and one total display function under every render site, a walk test over every code of every owner set in each locale, and a schema-against-writer test. It does not list sites and does not let other coded sites stay raw as non-binding. The R2-C12 and R3-C1 instructions named sites one by one (R3-C1: 7 sites, the others non-binding); the step-back counted 16. (S13-R2-C12, S13-R3-C1, S13-R4-C9, S13-R4-C10)
6. `harness-v2.1.md` section 4.5: give a standing rule for the review lead when the Codex quota is below the preflight limit (S13 round 3: 5h 20 percent, weekly 7 percent left) or when the content notice stops it two times in one ticket: the coordinator moves the review lead to the Claude fallback and records it, with no owner question. In S13 the content notice stopped the Codex lead in rounds 1 and 2, the quota was below the limit at round 3, the classifier denied the `roles.json` edit, and the owner had to answer S13-Q4 and S13-Q4b. Codex stays first when the quota is back. (S13 incidents CODEX CONTENT NOTICE DURING THE VOTES, CODEX CONTENT NOTICE AT THE START OF THE HUNT, CODEX QUOTA BELOW THE PREFLIGHT LIMIT)
7. Lenses L1 and L3 (replay check required before approval): L1 adds the probe "render each screen with real producer data in each locale, KO included, and report each element text that equals or holds a code" (S13-R2-C12: round 1 did not see it). L3 adds the probe "for each comparison of an owner time with the process clock, run the read with the process clock 10 ms and 1 s behind the database clock" (S13-R4-C1: a one-off failure in round 3, found in round 4). The hunter-L1 and hunter-L3 playbook adds carry them until the lenses change.
8. `harness-v2.1.md` section 4.3 and `tools/tally.py`: the two severity rules disagree. Section 4.3 says "If the REAL votes do not agree about severity, use the lower severity". `tools/tally.py` uses the most common severity among the REAL votes, and the lower one only on a tie. In S13 round 2, C10 and C12 had two MAJOR votes and the Validator's MINOR; the tally gave MAJOR and both went to correction, while the ledger rows record severity MINOR and ticket severity MAJOR. Decide which rule binds, and make the text and the tool agree. (S13-R2-C10, S13-R2-C12)
## S14 (6 requests, Retrospector 2026-12-14)
1. Plan gate, test impact (`harness-v2.1.md` section 2 and the Implementor plan ticket; extends S13 request 1): the Risk flags come from a test run, not only from `git grep`. The Implementor changes the owner signature and check order as a throwaway stub, runs the test files that import or call the changed owners, and lists each failing line. The owner approves that list once. In S14 the approved list was too short five times (S14-Q5b and Q5c by the owner; Q6, Q7 and Q8b by the coordinator), and each one stopped a role. (S14 incident CONTRACT APPROVED TEST-LINE LIST TOO SHORT)
2. Sign-off pack: the owner approves or rejects (a) the protected AGENTS.md changes and the new `src/smi_review/tools/AGENTS.md` and `CLAUDE.md` pair, and (b) the existing-test edits that the coordinator decided under the delegation: S14-Q6 (`tests/test_task_callers.py:569`, `tests/test_task_reads_http.py:485-487`), S14-Q7 (`tests/test_tasks.py:476`) and S14-Q8b (`tests/test_campaign_coverage.py:285`). The pack also states that no full run is at the final code head `cf7247f`: the full run at `e6ec91a` had 3 failures, and a targeted run of 47 files passed after their fixes.
3. Validator template (extends S13 request 5): (a) when a correction says "accepted exactly when admission accepts", it binds a call to each admission validator and does not list a field subset; (b) it does not leave out a sibling that its own behaviour sentence covers. (S14-R2-C2, S14-R2-C3, S14-R1-C9, S14-R1-C11)
4. `conftest.py` or `pyproject.toml`: one Hypothesis profile with `database=None` for the whole suite, so that no run writes `.hypothesis` in the repository. (S14 incident HYPOTHESIS EXAMPLE DATABASE FAILED THE E31 REPOSITORY CHECK)
5. `harness-v2.1.md` section 4.5 (further citation for S13 request 6): a standing rule for the Claude fallback when the content notice stops the Codex review lead. In S14 it stopped the lead before the votes in both rounds. (S14 incidents CODEX CONTENT NOTICE BEFORE THE VOTES)
6. `harness-v2.1.md` section 4.3 and `tools/tally.py` (further citation for S13 request 8): for S14-R1-C1 the Validator said MINOR and the tally gave MAJOR, and for S14-R1-C5 the tally gave BLOCKER and the Validator MAJOR. Make the text and the tool agree. (S14-R1-C1, S14-R1-C5)
