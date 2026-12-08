# S12 retro notes (Retrospector, 2026-12-08)

Inputs read: `harness/retro/S12-ledger-extract.jsonl` and `.notes.md`, `contracts/S12-contract.md` (AC2, AC5, AC8, rows E13 to E15, E30, E46, E69, E78, E83, E84), `reviews/S12-gate-cards.md`, `reviews/S12-contract-gaps.md`, `answers/S12-*.md`, `reviews/S12-r{1,2,3}/accepted.md`, `reviews/S12-r4/accepted.md` and `verify-r3.md`, `reviews/S12-known-issues.md`, `implementor/S12-stepback.md`, `implementor/S12-r2fix-report.md`, `harness/harness-v2.1.md` section 4, `templates/review-lead-round.md`, the playbooks, the catalog, the backlog and `protected-change-requests.md`.

Deltas: `harness/retro/S12-deltas.jsonl` (13 lines: 10 update, 3 add; no retire).

**Precondition for `tools/playbook_merge.py`:** the ledger already holds the 41 S12 rows. I checked (read-only script, not the merge) that every evidence ID of the 13 lines is in `harness/ledger.jsonl`, that each `update` names a lesson that exists in its role file, and that each line has the keys the tool reads (`op`, `role`, `lesson_id`, `text`, `evidence`, `reason`). H2-R1-C18 is an older ledger ID (same class as S12-R3-C6).

**Playbook cap:** implementor.jsonl and gate-examiner.jsonl hold 20 active lessons, so S12 uses updates only for these roles (third ticket in sequence). The adds go to holdout-author (14 to 16 active) and answerer (9 to 10).

**Word limit:** the 3 adds are at most 35 words. 9 of the 10 updates are longer (36 to 54 words), because each update keeps the content of the existing lesson and adds the S12 part (as the S17 updates did). The orchestrator can shorten them at the checkpoint.

## 1. First catch of each accepted MAJOR or BLOCKER

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R1-C1 (MAJOR) | holdout test | AC2 bullet 3 and the GF1 sentence (contract AC2) state the rule, but no E row or holdout case replays R4 with a changed `expected_head`; holdout gate 5 passed 511/511. |
| R1-C2 (BLOCKER by tally, ANSWERER) | contract | The GF1 sentence "one request ID names one command" lists R7 as a conflict holder, but R7 saves no request record; the gate fix did not check R7 storage (answers/S12-r1-ans-decisions.md). |
| R1-C3 (BLOCKER by tally, ANSWERER, pre-existing) | gate | AC5 "the read writes nothing" contradicts the installed owner purge on read; catalog C6.2 asks for this row, and contract-gaps.md has no such gap. |
| R1-C8 (MAJOR) | gate | S12-G2 (answers/S12-r0-ans-decisions.md) gave "criteria one time, pages" to the comparison read only; E13 sized R14 without the AC8 criteria bounds. |
| R1-C9 (MAJOR) | gate | AC3 maps "every reason that ends in not_found" to 404 and also requires a closed list; no row sent an owner `*_not_found` code outside the list (GATEEX-014 not applied to a pattern rule). |
| R2-C2 (MAJOR, PARTIAL of R1-C8) | gate | G2, E15 and E69 size the worst input with 4-byte emoji; U+0001 costs 6 bytes after JSON escape. The round 1 C8 test (reviews/S12-r1/accepted.md) also used emoji. |
| R2-C3 (MAJOR, PARTIAL of R1-C8) | gate | The "largest valid input" of S12-G2 and E69 leaves out a selected additive interpretation (20 generated criteria of up to 500 code points). |
| R3-C1 (MAJOR, PARTIAL of R2-C2) | contract | AC1 R6 did not refuse repeated `support_ids` or gap codes; the round 2 instruction bounds the page, not one item (reviews/S12-r2/accepted.md). |
| R3-C2 (MAJOR) | gate | S12-Q3 asks for a total bound on the exact brief read, but E15 proves it with emoji only (730,221 bytes); R9 sends the criteria two times. |
| R3-C4 (MAJOR) | gate | S12-Q4 keeps the S10 overview unbounded, and no row runs the S12 screens after two worst briefs (E15 has one version). |
| R3-C5 (MAJOR) | gate | S12-Q1 keeps the frozen comparison and opens it in the new screen, but G2 and E14 set the cursor domain 0 to 99; no feature-pair row (GATEEX-015). |

Result: 8 of 11 had to be found at the plan gate. The main cause is one sizing method: the worst input was a fixture in 4-byte emoji, measured for the named read only. Hunters and voters did their part: every class was found by a hunt or a verify step in the next round.

## 2. Lessons touched, by S12 teaching

| S12 teaching | Lessons | Why update and not add |
|---|---|---|
| (1) Write bounds count code points, the reply cap counts bytes. U+0001 (6 bytes), repeated set members and values sent two times broke 1 MiB (R2-C2, R2-C3, R3-C1, R3-C2) | IMPLEM-020, GATEEX-019, HOLDOU-013, HUNTER-006 (L2) (update) | All four lessons already hold the response-size class from S17; they did not say how to size the worst input. |
| (2) Each correction covered the named reads only: R13 and R14 in round 2, then R9, R10, R15 and the R14 item in round 3 (R3-C2, R3-C3, R3-C9) | IMPLEM-011, VALIDA-004 (update); answerer add | The round 2 instruction did name a method (two layers), but for R13 and R14 only. The S12 step-back note solved it with one registration point and a structural test. The answerer add is new: S12-G2 itself named one read. |
| (3) A correction gave a value a new shape: client renderers crashed on the unreadable marker (R4-C2), gate 4 found `data.criteria` dropped by the C8 correction, and the step-back claimed known issue R2-C1 closed (R4-C1) | IMPLEM-001 (update) | IMPLEM-001 already reruns earlier reproductions; it now also reruns closed known issues and each consumer of a new shape. |
| (4) Request identity: R4 replay with a changed head (R1-C1), R7 without a claim (R1-C2), refused R8 keeps its claim (R4-C3) | holdout-author add | No playbook lesson covers request IDs. S12 only, so no catalog row yet (see 4b). |
| (5) Readers narrower than producers: cursor 0 to 99 against frozen positions (R3-C5); screens read heads from the unbounded S10 detail (R3-C4) | GATEEX-011 (update) | GATEEX-011 already asks for owner caps; it now asks for the producer's largest cursor and the new data through older reads. |
| (6) Closed code lists: a suffix rule forwards a code outside REASONS (R1-C9); a new unreadable code has no client text (R3-C11) | GATEEX-014 (update) | GATEEX-014 already round-trips owner codes; it now includes pattern rules and the client text. |
| (7) Text that PostgreSQL cannot store: U+0000 and lone surrogates (R3-C6, also R3-C8 and H2-R1-C18) | holdout-author add | No lesson; the class is in two tickets, so a catalog row is proposed (4b). |
| (8) Contract amendment left a contradicting bullet (R2-C7); E78 kept the old cursor bound; gate 7 found E46 against E84 | ANSWER-005 (update) | ANSWER-005 already asks for a row per changed sentence; it now asks to list each other bullet and row with the old rule. |

Other S12 observations, no lesson:
- R1-C3 and R3-C10 were product decisions; the Answerer kept the installed behaviour. No lesson.
- Known issues R2-C4, R2-C5, R4-C4 (stored-value tamper) repeat the C3.7 class; the catalog and HUNTER-004 (L2) already cover it. The S17 backlog line "stored-JSON schema validator" gets these citations.
- R2-C6 (client splits product IDs) and R3-C8 (model text that cannot be stored) are single findings.

## 3. Promotion proposals

### 3a. Backlog lines (one line each, for `harness/backlog.md`)

- S12 retro, PREFLIGHT-ELIGIBLE (3 instances in S12, plus S17 round 1, S09 round 3, H3): the Codex usage limit stopped the review lead in S12 rounds 1, 3 and 4. Extend the "Quota preflight" line: before a review round, read the Codex remaining window and reset time; when the window is below the round estimate, start the round on the Claude fallback at once. (S12 CODEX USAGE LIMIT rows, rounds 1, 3, 4; S17 CODEX 5-HOUR USAGE LIMIT)
- S12 retro, PREFLIGHT-ELIGIBLE (2 tickets: S09 REVIEWER CONCURRENCY LIMIT QUESTION, S12 CODEX REVIEW LEAD BLOCKED: THREE CHILD AGENT SLOTS): change `templates/review-lead-round.md` step 1 ("AT THE SAME TIME") to two waves (L1 and L2, then L3 and L4), at most 3 child agents at a time; the ticket render refuses a review ticket that asks for more. (The template is not protected.)
- S12 retro, further citation for the S17 `agents.py review-lead --switch` tool line: S12 switched the review lead 4 times (commits 10c27ab, e4e1853, ef8fc3f, dad706f).
- S12 retro, further citation for the S17 content-notice PREFLIGHT-ELIGIBLE line: S12 round 2 merge step (CODEX CONTENT NOTICE AT THE MERGE STEP).
- S12 retro, incident once: a fallback review lead keeps each completed artifact of the previous lead (hunt files, verify file) and reruns only the missing steps. Rounds 1, 2 and 4 did this; round 3 moved the Codex notes unread to prev-lead-notes/ and ran the verify step and four hunts again.
- S12 retro, further citation (3 tickets now: S11, S17, S12) for the S17 PREFLIGHT-ELIGIBLE stale-literal line: contract row E78 kept cursor 100 as a bad bound after amendment 47ed054 (S12 E78 incident).
- S12 retro, incident once: contract lint before the holdout gate: flag a row whose rule forbids for all tests what another row prescribes (E46 "no hand-inserted row" against E84 "SQL copies"; gate 7 self-check failure).
- S12 retro, tool: a reply-budget property test as a shared helper for every route table: enumerate the routes, generate admitted command sequences in costly text (U+0001, `"`, emoji), repeated set members and the largest history, and assert every page is HTTP 200 and at most 1,048,576 bytes (S12 has `tests/test_decisions_reply_budget.py`; extends the S17 worst-response line). (S12-R2-C2, S12-R3-C1, S12-R3-C2, S12-R3-C3, S12-R3-C9)
- S12 retro, tool: a client test that sends each unreadable marker shape the server can emit (object, list, whole `data`) and each closed code to every renderer and asserts no exception and no "undefined" text. (S12-R4-C2, S12-R3-C11)
- S12 retro, extends the S10 "registry round-trip" line: include codes that a pattern rule forwards (`*_not_found`). (S12-R1-C9)
- S12 retro, playbook cap (3rd ticket: S11, S17, S12): implementor.jsonl and gate-examiner.jsonl are at 20 active lessons. Decide at checkpoint 20 which lessons to retire or merge (candidates: IMPLEM-003, IMPLEM-009 and GATEEX-001 to GATEEX-006 cite only harness tickets H1, H2 and H5).

### 3b. Catalog rows for `harness/edge-case-catalog.md`

- C2.10: S12 is the second ticket, so remove "(S17 only ...)". Add the S12 IDs (S12-R1-C8, S12-R2-C2, S12-R2-C3, S12-R3-C1, S12-R3-C2, S12-R3-C3, S12-R3-C9) and this sentence: "Size the worst input in reply bytes: text in U+0001 (6 bytes per code point after the JSON escape), repeated members of set lists, and each value that the response sends more than one time. Apply the budget to every read that carries the field, sibling reads included, through one registration point."
- C3.10: S12 is the second ticket (S12-R2-C1, S12-R4-C1: R1 admits a publication date of about 1,039,785 decimal places). Remove "(S17 only ...)".
- C3.12 (new; H2-R1-C18, S12-R3-C6, S12-R3-C8): "Each text field that the code stores, from a command or from a provider, gets U+0000 and a lone surrogate. Expected: a command gives 400 with its named reason before any write; provider output gets the documented failure state; never 503 and never a row left in progress."
- C8.5: S12 is the second ticket (S12-R2-C7, the E78 incident, the gate 7 incident). Add: "Also list each pair of rows whose expected cells conflict (a rule for all tests against a row that prescribes SQL copies)."
- C5.1: add the IDs S12-R1-C9 and S12-R3-C11 and the words "including codes forwarded by a pattern rule (suffix `not_found`) and each client text in each language".
- C6.7 (new, S12 only; hold until a second ticket): "Each command with a request ID: the same ID with each body field changed (the expected head included) gives the named conflict; the same ID on each other command gives the conflict of the command sent; a refused command keeps no claim and no history row." (S12-R1-C1, S12-R1-C2, S12-R4-C3)
- C2.11 (new, S12 only; hold): "Each paged read accepts every `next_cursor` it returns, for each producer path, kept legacy paths included (a frozen comparison of more than 100 candidates)." (S12-R3-C5)

## 4. PROTECTED CHANGE REQUESTS (for `harness/retro/protected-change-requests.md`, section "S12")

- PROTECTED CHANGE REQUEST 1, `harness-v2.1.md` section 4.2: when an accepted MINOR finding in round 2 or later is one layer of the binding method for an accepted MAJOR of the same class, it is corrected with the MAJOR, not recorded as a known issue. In S12 the round 2 method had a write layer (date bound, S12-R2-C1) and a page layer; the MINOR rule removed the write layer, and round 3 (S12-R3-C2) and round 4 (S12-R4-C1) found the same gap again.
- PROTECTED CHANGE REQUEST 2, `harness-v2.1.md` section 4.2: state what "accepted findings are open after round 2" means for the step-back note. In S12, MAJOR findings S12-R2-C2 and S12-R2-C3 were open after review round 2, but the note came after round 3, when four MAJOR findings of the same class were open (S12-R3-C1, C2, C4, C5) and a fourth round was necessary. This is further evidence for the pending theme D (S19 request 1).
- PROTECTED CHANGE REQUEST 3, Validator template (extends S17 request 2): for a response-size class, the correction instruction requires one reply budget over every route of the module, registered at one point with a structural test, and sizes the worst input in reply bytes (U+0001 text, repeated set members, values sent two times). (S12-R2-C2, S12-R3-C2, S12-R3-C3, S12-R3-C9)
- PROTECTED CHANGE REQUEST 4, Lens L3: for each correction that gives a value a new shape (an unreadable marker in place of a list, a moved key), feed the new shape to every consumer, client renderers included, and report each exception. (S12-R4-C2; the verify step found it, no hunter did)

## 5. Retro summary

1. S12 closed with known issues after 4 review rounds (one extra round after the step-back note); 32 findings were accepted or decided, 11 MAJOR or BLOCKER, and no MAJOR or BLOCKER stayed open.
2. The main cost was one class in all four rounds: a reply above 1,048,576 bytes, or an admitted bound that a later step cannot keep (R1-C8, R2-C2, R2-C3, R3-C1, R3-C2, R3-C3, R3-C5, R3-C9, R4-C1).
3. 8 of 11 MAJOR or BLOCKER findings had to be found at the plan gate: the worst input was an emoji fixture, sized for the named read only. The gate, holdout, implementor, hunter and validator lessons now size in reply bytes and over every route.
4. The step-back note (one reply budget, one registration point, a property test) closed the class by construction; round 4 found only MINOR findings, two of them made by the correction (R4-C1, R4-C2).
5. The review lead moved to the Claude fallback in all 4 rounds (3 Codex usage limits, 1 content notice) and round 1 was blocked by the three-child-agent limit; both reach the preflight threshold.
6. 13 deltas (10 update, 3 add), 11 backlog lines, 7 catalog changes and 4 protected change requests.
