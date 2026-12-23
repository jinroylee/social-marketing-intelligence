# S18 retro notes (Retrospector, 2026-12-23)

Inputs read: `retro/S18-ledger-rows.jsonl` (40 finding rows, 10 incident rows) and `S18-ledger-counts.md`; `contracts/S18-contract.md` (rows AC5, AC7, AC10, E-rows, P-rows); `implementor/S18-plan-notes.md`, `S18-stepback.md`, `S18-r1fix-report.md`, `S18-r3fix-report.md`; `answers/S18-*`; `reviews/S18-contract-gaps.md`, `S18-constraints.md`; `reviews/S18-r1` to `S18-r3` (accepted, candidates, hunts, parts of the votes, `parity-vote.md`); the holdout gate classifications 1 to 3 and `gate-1-fixes.md`; the playbooks, the catalog, the backlog and `protected-change-requests.md`. I did not read holdout test bodies or product tests.

Deltas: `retro/S18-deltas.jsonl` (14 lines: 8 update, 6 add, 0 retire). The dry run of `tools/playbook_merge.py` accepted all 14 lines.

- The roles implementor, gate-examiner and holdout-author hold 20 active lessons. They got updates only (4, 3, 1). This is the 4th ticket in a row at the cap. The owner decision on which lessons to retire is open since S11.
- Adds: hunter-L1 (7 to 9), hunter-L3 (8 to 9), review_lead (12 to 13), validator (7 to 8), answerer (12 to 13).
- Word counts: all 6 adds are 35 words or less. The 8 updates replace long lessons and keep their old content. Four are above 35 words: IMPLEM-011 (132, was 127), GATEEX-015 (95, was 77), GATEEX-018 (92, was 79), HOLDOU-019 (89, was 65). Shorten or split them at the next checkpoint.
- Limit of the evidence: the 87 holdout defects of gate 1, the 4 of gate 2 and the 2 of gate 3 have no ledger rows. The holdout-author delta cites the two product rows that no holdout case reached (R1-C3, R2-C3). See backlog line B5.

## 1. First catch of each accepted MAJOR or BLOCKER (3 BLOCKER, 7 MAJOR)

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R1-C1 (BLOCKER) collapse or filters during a replay leaves the replay entry open | gate | No contract row or gap has `collapse` or `filters` while a replay runs. Gaps 12 and 15 name a late page and a policy page only (`S18-contract-gaps.md`). The checker had both events but no "a replay can end" oracle (`S18-plan-notes.md`, "C1 class"). |
| R1-C2 (BLOCKER) a page answered before a policy removal adds the removed IDs back | implementor (checker) | R9 says "every membership at once". The checker world already held the late and lost answers, but the R9 oracle looked only at the target page (`S18-r1/accepted.md` C2: "the model world already has this interleaving"). Gap 12 covers only the late page of the same target. |
| R1-C3 (BLOCKER) arrow keys do nothing on a list row | gate | AC10 and S18-G35 say "canvas or a list row". E83 and E130 give canvas focus only. The holdout cases `e83` and `ac10_enter` use canvas names (`gate-1-classification.md` G15), so no test fired a key from a row. |
| R2-C1 (MAJOR; Validator MINOR) an ordinary page does not shorten the display lease | gate | S18-G14 and AC7 give the lease to the replay envelope. Gap 14 asks about the replay only. The spec sentence "each response's deadline" had no row for Expand, Load more, Retry and Reload (`S18-r2/candidates.md` C1). The checker has no lease (`S18-stepback.md`). |
| R2-C2 (MAJOR) the root of an open branch stays hidden after recovery | gate | S18-G10 keeps the root visible. R9 clears every value. E105 covers a collapse only; no row says what a root does when F9 ends. The R10 oracle compared memberships that never hold a root (`S18-stepback.md`, C2). |
| R2-C3 (MAJOR; PARTIAL of R1-C3) Enter on a list action button selects the row | implementor (class check of the R1-C3 fix) | The round 1 class check says "Enter, e, c and p already act on rows" and tests the row, not the buttons inside it (`S18-plan-notes.md`, "C3 class"). Gate and holdout had the same blind spot as R1-C3. |
| R2-C4 (MAJOR) a branch with one neighbour says "no relationships" | implementor (fixtures) | E89 says client stubs copy real route output. The checker world, the parity world and one screen test put the root in the membership, which the real route never does. The screen tests could not fail (`S18-stepback.md`, C4). |
| R3-C1 (MAJOR; Validator MINOR) policy pages are not in the replay envelope | implementor (checker) | R10 says "one entry for each applied page". The R10 oracle copied the reducer's exemption for the two policy statuses; S18-G14 has no such exemption (`S18-stepback.md`, "After round 3", item 1). S16-R3-C1 gave the same cause. |
| R3-C6 (MAJOR, Validator parity V1) label functions keep governed values in memory | hunter | R9 says "clears every governed value". Only the Validator parity check ("2 Secrecy") looked at memory. No hunt probe and no test checks a reference to a detached element (`parity-vote.md` V1). |
| R3-C7 (MAJOR, Validator parity V2) reached entities listed under "Entity matches" | gate | P31 and P71 put matches and reached entities in one list. No row names a heading that fits both (`parity-vote.md` V2). The hunters left retired-page parity to the Validator (`S18-r3/hunt-L1.md`), and the parity check ran after round 3. |

Result: gate 5 (R1-C1, R1-C3, R2-C1, R2-C2, R3-C7), implementor 4 (R1-C2, R2-C3, R2-C4, R3-C1), hunter 1 (R3-C6), holdout test 0. Hunters found 8 of the 10 in the round after the fault: L1 and L3 found R1-C1 and R1-C2, L1 found R1-C3, R2-C1, R2-C2, R2-C3 and R3-C1, L2 found R2-C4. The Validator parity check found R3-C6 and R3-C7, which existed since the first screen commit.

R1-C8 (MINOR) escaped from gate defect S18-H0-G3 (the fix covered a null value, not a missing key). It is not in the table.

## 2. What worked

- The plan gate and the gap examination settled 41 gaps before code. The holdout gates found 3 product defects and 12 contract gap rows before review round 1, and all 15 were fixed in round 0.
- The step-back note before round 2 and after round 3 changed the method. After round 2 it listed each fact from the contract text. After round 3 it added "an oracle names the rule line of each exemption" and "references in memory are render sites".
- The default checker profile stayed at 166 to 284 seconds (the S16 cost lesson held; `S18-ledger-counts.md`).
- The Claude fallback lead continued rounds 1 and 2 with no lost cycle. Round 3 ran on the Codex lead.
- The parity check (2 fresh voters plus the Validator) found two real MAJOR findings and a weakened-test finding (P6).

## 3. What failed

- **The reducer and the checker produced new findings in every round.** R1-C1, R1-C2, R2-C2 and R3-C1 are one family: an oracle that looks at one target, one event or one status. The fix covered the named instance, and the next round found a sibling (R1-C3 to R2-C3; R2-C1 to R3-C1). IMPLEM-011 already said "list each exemption with its rule", and the exemption was copied again (R3-C1). The new text adds a no-stuck oracle, a never-returns oracle and a world that answers every producer status.
- **Gate rows for event pairs missed the long operation.** A replay is a long operation with many entries. No gate row paired it with collapse, filters, a late sibling page or a policy page (R1-C1, R1-C2, R3-C1).
- **Key rules had no focus-place matrix.** Two rounds (R1-C3, R2-C3) came from one clause: "canvas or a list row".
- **One decision settled the replay and not the other reads.** S18-G14 set the lease and the envelope for replay pages. The ordinary pages (R2-C1) and the policy pages (R3-C1) came later. S18-G10 kept the root and did not say what happens when F9 ends (R2-C2).
- **Stubs copied the model.** Three test files put the root in the membership (R2-C4). The E89 row existed.
- **Parity ran last.** Both parity MAJOR findings were in the first screen commit. Three review rounds did not see them, because the hunters leave parity to the Validator. Same shape as S15-P1.
- **The gate: 93 of 121 failures were holdout defects** (77 percent; S16 had 115 of 123). Groups G14 to G39 (selectors, unscoped helpers, animation without a tick, a stub too large, a stub without the echoed `generation`, key order of a URL). HOLDOU-007 and HOLDOU-019 already named most of these classes; the text did not stop them. A smoke gate does (see PROTECTED CHANGE REQUEST 4).
- **Six contract gap groups were conflicts**: G4, G11, G12 and K1 (two rows or rules that disagree) and G9 and G10 (a row against the shared router order). The examiner had C8.5 and GATEEX-018 and did not list the pairs.
- **A correction instruction named a decision that did not exist** (R2-C2) and left a choice open (R2-C1, "if the coordinator reads R8 as F4"). The Implementor stopped twice and asked.

## 4. Incidents

1. Mac reboot 2026-12-21 in the plan phase: Docker down, role terminals empty (S18 incident row 1). Further citation for the post-reboot preflight line.
2. The first plan ticket stopped at `git merge --ff-only` (the Implementor branch held a commit that coord did not hold). The gap merge stopped the same way after decision S18-Q10 (rows 2 and 4). Same incident twice in S18; no earlier ticket. Backlog line B7.
3. Codex usage limit in rounds 1 and 2 (rows 7 and 8). Claude continuation tickets `S18-r1-cont` and `S18-r2-cont`. Round 3 ran on the Codex lead.
4. A stray `git checkout` of a holdout fixer was blocked by the permission classifier (row 5; the source is the coordinator brief only). Other tickets had classifier incidents (S13 round 4, S17 round 2), but they are different actions. No proposal.
5. Holdout author needed 3 gate runs after gate 1 (row 6). Second ticket with this incident (S16). Further citation for S16 request 6.
6. R2fix questions Q1 and Q2 (rows 9 and 10). One cause: the instruction. Backlog line B6.

## 5. Promotion proposals

### (a) New or changed catalog rows (classes in 2 or more tickets)

- **C6.12 (view freshness), add at the end:** "For a lease or envelope that a view builds from several reads, one row per read kind (first page, more, retry, reload, replay) and per status (ok, empty, policy page, error): the page that ends earliest sets the lease, and no page makes it longer. Row: an ordinary page with an earlier deadline than the lease; a policy page in a replay. (S18-R2-C1, S18-R3-C1; class tickets S14, S15, S18)"
- **C6.13 (client reducer), add three rows at the end:** "(a) An event that removes or replaces a target while a long operation (a replay) is open: the operation ends with no stuck entry (S18-R1-C1). (b) An answer to a read sent before a removal, from a sibling target or from a buffer: it adds no removed ID (S18-R1-C2). (c) A value kept beyond its source (a root after a collapse): one row per hide and restore state (withhold, recovery, policy removal) (S18-R2-C2). Add S18-R1-C1, S18-R1-C2, S18-R2-C2, S18-R3-C1 and S18-H0-G1 to the citations; the checker world sends every producer status with members (S18-H0-G1)." Class tickets: S15, S16, S18.
- **C8.1 (hand-installed fixtures), add:** "A client stub copies the list shapes of the real route as well as the keys. Row: does a branch membership hold its root? One recorded real response feeds the checker, the parity world and the screen tests. (S18-R2-C4; same class S13-R2-C7, S16-R3-C6)"
- **C6.9 (request order), add:** "The order text of a route row matches the shared router order (envelope keys, CSRF token, body length, parse) before the writer rule. Each row that names a status for a route says which check wins. (S18-H0-G9, S18-H0-G10; class tickets S12, S14, S18)"
- **Hold (one ticket, S18 only; merge after a second ticket):** C6.14 "a key rule has one row per focus place (canvas, node, list row, a button in a row, a text field) and per key" (S18-R1-C3, S18-R2-C3); C6.15 "after a clear of governed values, no reference in screen memory holds one (label closures, listeners)" (S18-R3-C6); C6.11 addition "each count, empty notice and heading has a row where the data makes it false (one neighbour, reached items, a cut with no cursor)" (S18-R2-C4, S18-R3-C7, S18-P4).

### (b) Backlog lines (tools; for `harness/backlog.md`, NOT tickets)

- B1. S18 retro, tool, 2nd ticket (extends the S16 checker-lint line): each oracle exemption cites a contract rule ID, and the lint fails an oracle that skips a status the reducer branches on. (S18-R3-C1, S16-R3-C1)
- B2. S18 retro, tool: a table-driven key test helper: each key from each focusable element kind in a screen (canvas, node, list row, a button in a row, a field), with a control that the descendant keeps its own action. (S18-R1-C3, S18-R2-C3)
- B3. S18 retro, tool: a retained-reference helper for screen tests: it keeps a reference to each governed element, clears the region, fires locale, timer and focus events and fails on any write; plus a lint that only mount-time elements register label functions. (S18-R3-C6)
- B4. S18 retro, tool: a stub-shape test that compares each client stub (list shapes, root in membership, echoed `generation`) with one recorded real route response. (S18-R2-C4; S16-R3-C6, S13-R2-C7)
- B5. S18 retro, extends the S16 ledger-rows line (2nd ticket): ledger rows for holdout-gate defect groups (S18: G14 to G39, H1 to H4 and 2 gate 3 failures, 93 of 121 failures, no rows). Until then no holdout-author delta can cite a defect.
- B6. S18 retro, tool: the `accepted.md` builder warns when a correction instruction cites an Answerer decision with no file in `answers/` or contains "if the coordinator" (S18-R2-C2, S18-R2-C1; incidents S18-R2FIX Q1, Q2).
- B7. S18 retro, tool, incident twice in one ticket: the dispatch of a plan or merge ticket checks `git merge-base --is-ancestor <implementor head> coord` before the ticket and reports the commits that coord does not hold (S18-PLAN, S18-GAPMERGE fast-forward failures).
- B8. S18 retro, further citation for the S10 post-reboot PREFLIGHT-ELIGIBLE line (7 tickets now: S10, H2, H3, S14, S16, S17, S18): a Mac reboot on 2026-12-21 stopped Docker and emptied the role terminals in the S18 plan phase. The line is eligible for the preflight. (S18 MAC REBOOT ON 2026-12-21)
- B9. S18 retro, further citation for the S12 "Quota preflight" extension: the Codex usage limit stopped the lead in S18 rounds 1 and 2. Codex stopped 2 of 3 rounds. (S18 CODEX REVIEW LEAD STOPPED BY THE USAGE LIMIT IN ROUND 1 and ROUND 2)
- B10. S18 retro, further citation for the S16 interpreter and checker budget lines: none needed; the default checker profile stayed at 166 to 284 seconds.

### (c) Preflight proposals (same incident in 2 or more tickets)

- Post-reboot check (B8): already eligible; S18 is the 7th ticket. No new line.
- Holdout smoke gate (S16 and S18, the same incident "most gate-1 failures are holdout defects"): this is a protected-tool change, so it is PROTECTED CHANGE REQUEST 4 below, not a preflight line.

## 6. PROTECTED CHANGE REQUESTS (propose only; I changed no protected file)

1. **Validator template (extends S16 request 2):** a correction instruction never names an Answerer decision that has no file, and never leaves a binding behaviour open ("if the coordinator reads R8 as F4"). It marks the finding PRODUCT DECISION with options, so the review lead writes the card before the correction ticket. (S18-R2-C2, S18-R2-C1; HUNTER and VALIDA playbook adds carry it until the template changes.)
2. **`harness-v2.1.md` section 4.2 or the parity step (new):** on a ticket that retires pages, run the focused Validator parity check in round 1, beside the hunts, and vote its findings on the same path as hunter candidates. In S18 both parity MAJOR findings (S18-R3-C6, S18-R3-C7) were in the first screen commit, and three rounds with four hunters did not report them, because the hunters leave parity to the Validator. S15-P1 had the same timing.
3. **Lenses L1 and L3 (replay check required before approval):** L1 adds the probes "fire each key from each focusable descendant of a container (nested button, link, field)" (S18-R1-C3, S18-R2-C3) and "for each count, empty notice or heading, feed data that makes the claim false" (S18-R2-C4, S18-R3-C7, S18-P4). L3 adds "keep a reference to each shown governed element, clear, fire locale, timer and focus events, report any write" (S18-R3-C6) and "list each status the producer can answer and report each one that the checker world never sends with members" (S18-H0-G1, S18-R1-C2). The playbook adds HUNTER-008, 009 (L1) and HUNTER-009 (L3) carry the first three until the lenses change.
4. **Holdout tests and tools (further citation for S16 request 6):** the smoke gate before gate 1 (0 setup, teardown or selector errors) is needed again. S18 gate 1 had 87 holdout defects in 110 failures, and 93 of 121 over three gates. Add to the smoke check: every selector helper is scoped to the contract-named element and matches names exactly, every fake clock advances past an animation before a read, and every stub copies a real route response with its echoed keys. (S18 gate-1 groups G14 to G37)
5. **`harness-v2.1.md` section 4.3 and `tools/tally.py` (further citation for S13 request 8 and S14 request 6):** S18-R2-C1 and S18-R3-C1 had tally MAJOR and Validator MINOR; the tally severity bound both. Make the text and the tool agree.
6. **`harness-v2.1.md` section 4.5 (further citation for S13 request 6, S14 request 5, S15 request 6, S16 request 5):** the standing Claude fallback. In S18, Codex stopped 2 of 3 rounds (usage limit); each time the coordinator moved on by hand.

## 7. Retro summary

1. 40 finding rows: 39 accepted or decided, 1 rejected. Round 0: 3 product defects and 12 gap rows. Rounds 1 to 3: BLOCKER 3, MAJOR 7, MINOR 10 (+1 rejected). Parity check: MINOR 4. Fixed 15, known issues 5, rejected 1 in rounds 1 to 3.
2. Main cause: a reducer and a checker with oracles that look at one target, one event or one status, plus a contract that did not pair a long operation (replay) with the events that interrupt it.
3. Main costs: three rounds of MAJOR and BLOCKER findings in one module family, two parity MAJOR findings found after round 3, 93 holdout defects, Codex stopping 2 of 3 rounds, one Mac reboot.
4. 14 deltas (8 update, 6 add); promotion proposals are in section 5; PROTECTED CHANGE REQUESTS are in section 6.
