# S17 retro notes (Retrospector, 2026-12-07)

Inputs read: `reviews/S17-known-issues.md`, `reviews/S17-r1/accepted.md`, `reviews/S17-r2/accepted.md`, `reviews/S17-r3/candidates.md` and `verify-r2.md`, tallies of r1 to r3, `implementor/S17-{plan-notes,gf1-report,r1-fix-report,r2-fix-report}.md`, `reviews/S17-gate-cards.md`, `reviews/S17-contract-gaps.md`, `orchestration-state.md` (gate and incident lines), the playbooks, the catalog and the backlog.

Deltas: `harness/retro/S17-deltas.jsonl` (12 lines: 9 update, 3 add; no retire).

**Precondition for `playbook_merge.py`:** every evidence ID must exist in `harness/ledger.jsonl`. The ledger has no S17 rows yet. Merge the S17 ledger extract first (IDs used: S17-R1-C2, C4, C5, C6; S17-R2-C1, C2; S17-R3-C1, C3, C4, C5). The gate defects GF1 to GF4 are not finding IDs, so they appear in the `reason` text and not in `evidence`; if the extract adds an incident row for them, the coordinator may add that ID to the IMPLEM-015 line.

**Playbook cap:** implementor.jsonl and gate-examiner.jsonl each hold 20 active lessons, so an add would be rejected. S17 used updates only for these roles. The owner still needs to decide which lessons to retire (open since S11).

## Lessons touched, by S17 teaching

| S17 teaching | Lessons | Why update and not add |
|---|---|---|
| (1) Stored page state without upper bounds (GF1: holdout gate found 3 product defects, unit tests found none) | IMPLEM-015 (update) | IMPLEM-015 already covers each untrusted boundary with literals; the new sentence adds the bound and the one-above test. Class check in GF1 found 10 fields with no bound. GATEEX-007 and HOLDOU-005 already cover the catalog C3 literals at gate and holdout; they did not ask for a bound per field. |
| (2) Response size class accepted in three consecutive rounds (R1-C5 repeated and unavailable IDs, R2-C1 omitted_oversize, R3-C1 captured_from and captured_to echo) | IMPLEM-011, IMPLEM-020, GATEEX-019, VALIDA-004, REVIEW-004 (update); HOLDOU new, HUNTER-L2 new | The R2 step-back note fixed the ID lists and named "the non-ID lists" as remaining risk without listing them; R3 found one. REVIEW-004 had a three-findings threshold, but this class gave one finding per round. The gate gap G07 checked one oversize item only. |
| (3) Restart page reported zero limits (R1-C2); a no-item page with a cursor had no defined status (R3-C4) | IMPLEM-023 (update); HOLDOU new | IMPLEM-023 already says "one shared predicate for two reads"; the same rule applies to the envelope of every status path (the fix used one function, `_Page._limits`). |
| (4) Stale holdout test and stale contract row found only at the holdout gate: E11, E12 x2, E33 at gate 1 (holdout side; contract row E33 stale after constraint S17-E12 = GF4), E21 at gate 3 (holdout expected 88 after decision R1-C6) | none (backlog line plus catalog row C8.5) | The cause is a handoff step (decision to contract to holdout), not a role skill. The S11 incident "holdout tests outdated by an Answerer decision" now has a second ticket, so it is PREFLIGHT-ELIGIBLE (backlog). |
| (5) Docs drift: table count 88 against 92 (R1-C6, pre-existing, and contract row E21 held 88); 100-member bound sentences after a page projection of 1,000 (R3-C5) | IMPLEM-014, GATEEX-013 (update) | Both lessons already target docs sentences; they did not say "git grep the number". Catalog C4.2 already says to list each limit docs repeat; add row C4.6 for the search method. |

Other S17 observations, no lesson:
- Stored-shape class in three rounds (R1-C4, R2-C2, R3-C3), all MINOR and synthetic SQL tamper: IMPLEM-015 now cites them. A schema-based check (key set, types, bounds) in place of per-field guards would end the class; recorded as a tool idea below.
- R3-C2 (byte stop reports `truncated` false) was rejected 3 to 0; R3-C6 was an Answerer decision. No lesson.
- First-catch note: the class in (2) was reproduced by hunters in rounds 1 and 2, but round-3 hunt-L3 wrote "no page can exceed 1,048,576 bytes" and only the verify step found the counterexample. This supports the L2 echo probe (hunter-L2 add).

## (a) Backlog proposals (one line each, for `harness/backlog.md`)

- S17 retro, tool (2 tickets, S11 close and S17 round 1): `wait_role.sh` exit 7 and `preflight.py codex_status` must ignore a Codex `/status` panel ("100% left", no "OpenAI Codex" header); read the quota from the newest `~/.codex/sessions` jsonl or search the `Permissions:` line without the header.
- S17 retro, tool: add a documented `agents.py review-lead --switch codex|claude` command that kills the old terminal, runs `ensure`, edits and commits `roles.json` (S17 switched the review lead by hand at least four times: round 1 to Claude at the Codex 5h limit, back to Codex, round 2 to Claude after the content notice, round 3 to Claude again after a content notice in the hunt).
- S17 retro, PREFLIGHT-ELIGIBLE (3 tickets, extends the S11 content-notice line): the waiter alerts at once on "This content can't be shown" (S17 round 2 vote step twice; round 3 hunt) and does not wait for the 40 minutes.
- S17 retro, PREFLIGHT-ELIGIBLE (2 tickets, S11 and S17; extends the S11 stale-value line): after an Answerer decision or contract row edit, `holdout_check.py --stale <old literal>` lists each holdout assertion that holds the old value before the gate reruns (S17 E21 88 to 92; E33 `alpha-handle` after S17-E12).
- S17 retro, tool: a test helper that builds the worst response of a capped route (every list at its cap, the longest accepted echo value) and asserts the byte limit at each bound, so a new route cannot add a growing field unseen (S17-R1-C5, S17-R2-C1, S17-R3-C1).
- S17 retro, tool: `tally.py` or the `accepted.md` builder prints a warning when a finding names the same file region or class tag as an accepted finding of an earlier round, so the review lead asks for the method change (REVIEW-004).
- S17 retro, tool idea: a stored-JSON schema validator for the page state (key set, types, bounds) used by `page()` and generated for the tamper tests, in place of per-field guards (S17-R1-C4, S17-R2-C2, S17-R3-C3, GF1).
- S17 retro, playbook cap (2nd ticket): implementor.jsonl and gate-examiner.jsonl are at 20 active lessons; S17 used updates only. Decide at checkpoint 20 which lessons to retire.

## (b) New rows for `harness/edge-case-catalog.md` (existing class numbering)

Merge by the orchestrator. Rows 2 to 4 below come from one ticket (S17) only; the catalog rule asks for two tickets, so mark them "S17 only" when merging, or hold until a second ticket shows the class.

- C2.10 (response-size, S17-R1-C5, S17-R2-C1, S17-R3-C1): For a response with a hard byte cap (the API's 1,048,576 bytes), list every field that grows with stored or requested data (ID lists, nested items, echoed request or scope values). One budget covers the whole response, each cut list reports its full count and a truncated flag, and the worst page (every list full, the longest echoed value, one near-cap item) is tested through the real route at the smallest, default and largest admitted bound with HTTP 200 as the expected result.
- C3.10 (S17-R3-C1): A request or scope value that the public parser accepts and the response echoes is tested with the longest accepted spelling (a timestamp with 300,000 fractional digits parses). Expected: the echo is the normalized or bounded value, or the named error comes before any work.
- C3.11 (state bounds, S17 gate fix GF1): For each stored or client-chosen state the code reads back (cursor state: counts, queue depth, position, list length, ordinal), one row per field with the value one above its bound, a 4,300-digit value and a negative value. Expected: the named error (`invalid_graph_cursor`), no row written, no other exception.
- C6.6 (status paths, S17-R1-C2, S17-R3-C4): Each status path of one result (ok, empty, restart_required, refused) reports the same envelope keys and the limits of a normal page, with counts 0 and reached false where nothing was read; one row per status path and per item and cursor combination (no item with a cursor).
- C4.6 (S17-R1-C6, S17-R3-C5): Each number the ticket adds, moves or quotes in a contract row (installed-table count, member bound, cap) is searched with git grep in every doc and planning file; each hit shows the new value or states which bound it names.
- C8.5 (S17 gate fix GF4, holdout gate defects E11, E12, E33, E21): After an Answerer decision or constraint changes a value or a meaning (a count, who is an item), each contract row oracle and each holdout assertion that states the old value is listed and amended before the next gate; a row whose expected cell contradicts a binding constraint line is a gap.

## (c) Protected-change requests (for `harness/retro/protected-change-requests.md`, section "S17")

Protected files: REVIEW.md, section 4 of harness-v2 and harness-v2.1, the Validator template, the lenses. None of the lessons above needs a protected file; the playbook holds them. These are optional requests for the owner at checkpoint 20:

1. `REVIEW.md` severity of a partial correction: state which severity opens the rule, the tally severity or the Validator severity. In S17 the original (R2-C1) had tally MINOR and Validator MAJOR, its residual (R3-C1) failed the same binding sentence (AC9, HTTP 200 at every byte limit) on real input, and the round-3 verify step said the rule "could retain MAJOR" and left the decision open. Also decide in harness-v2.1 sections 4.2 and 4.4 whether a round-3 residual of a class corrected in rounds 1 and 2 goes to the Implementor when it is a real-input failure of a binding AC sentence, even at MINOR (S17-R3-C1 closed as a known issue with an open owner decision).
2. Validator template: for a response-size class, the correction instruction requires one budget over every field that grows with stored or requested data and a worst-page test, not a cap for the named list (S17-R1-C5, S17-R2-C1, S17-R3-C1). The same sentence is in VALIDA-004 as a playbook lesson; the template change makes it binding.
3. Lens L2 (replay check required before approval): add the probe "for each capped response, echo-field probe with the longest accepted request or scope value at the largest page" (S17-R3-C1; the hunter-L2 playbook add carries it until the lens changes).

## (d) Retro summary (6 lines)

1. S17 closed after 3 review rounds with only MINOR findings open (R2-C2, R3-C1, C3, C4, C5, C6 decision); the gate caught 3 product defects and one stale contract row before review.
2. The main cost was one class (response size under a 1 MiB cap) accepted once in each of three rounds, each time as a new growing field: ID lists, omitted_oversize, then echoed timestamps.
3. The R2 step-back note named the remaining risk but did not list the fields, and REVIEW-004 needed three findings per round, so no method change came; both lessons are updated.
4. The gate gap list checked one oversize item only (G07) and no stored-state bound per field; the holdout gate found the bound defects (GF1) and 5 holdout-side defects (E11, E12 x2, E33, E21), so the gate and holdout lessons gain the byte-cap and status-path rows.
5. Docs drift cost two fixes (table count 92; 1,000-member projection bound): the sentences were found by git grep of the number, which no lesson said to do.
6. 12 deltas: 9 updates (implementor 5, gate-examiner 2, validator 1, review_lead 1) and 3 adds (holdout-author 2, hunter-L2 1); playbook cap blocks implementor and gate-examiner adds; 8 backlog lines, 6 catalog rows and 3 optional protected requests proposed.
