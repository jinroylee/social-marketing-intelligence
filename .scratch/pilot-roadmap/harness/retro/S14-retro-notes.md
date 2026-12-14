# S14 retro notes (Retrospector, 2026-12-14)

Inputs read: the S14 rows of `harness/ledger.jsonl` and `retro/S14-ledger-counts.md`; `contracts/S14-contract.md`; `implementor/S14-plan-notes.md`, `S14-gatefix-report.md`, `S14-gatefix2-report.md`, `S14-r1-report.md`, `S14-r1fix-report.md`; `answers/S14-*.md` and the S14 lines of `answers/OWNER-2026-12-09-s12-signoff.md`; `reviews/S14-r1/accepted.md` and `candidates.md`, parts of `claude-votes.md`; `reviews/S14-r2/validator-vote.md`, `verify-r1.md`, `hunt-L2.md`, `hunt-L4.md`; `reviews/S14-known-issues.md`, `S14-parity-check-vote.md`, `S14-contract-gaps.md`, `S14-constraints.md`, `S14-decided.md`, the gate and round cards, the round summaries; `~/smi-h2-holdout-reserved/S14/gate-1-classification.md` and `gate-2-classification.md`; the playbooks, the catalog, the backlog and `protected-change-requests.md`. I did not read the holdout test bodies or the S14 tests.

Deltas: `harness/retro/S14-deltas.jsonl` (21 lines: 18 update, 3 add; no retire).

A dry run of `tools/playbook_merge.py` accepted all 21 lines. Then the merge ran from the repository root: `python3 .scratch/pilot-roadmap/tools/playbook_merge.py .scratch/pilot-roadmap/harness/retro/S14-deltas.jsonl --ticket S14`. No line was rejected.

**Playbook cap:** implementor.jsonl and gate-examiner.jsonl hold 20 active lessons, so S14 uses updates only for these roles. The adds go to holdout-author (18 to 20 active, now at the cap) and review_lead (9 to 10).

**Word limit:** the 3 adds are at most 35 words. Most of the 18 updates are longer (34 to 67 words), because each update keeps the content of the existing lesson and adds the S14 part.

## 1. First catch of each accepted MAJOR or BLOCKER

| Finding | Had to find it first | Why it did not (artifact) |
|---|---|---|
| R1-C1 (MAJOR by tally; Validator MINOR) | contract | The G5 merge put the target check as a `request_records` read before the owner call (AC11), outside the owner lock. E69 is sequential only (`S14-plan-notes.md` decision merge). |
| R1-C2 (MAJOR) | implementor | The client stub held `scope_version: 1` and string finding values (`tests/client/research.test.mjs:47`). The owner writes a string and an account object. E55 asked for real producers for Python fixtures only. |
| R1-C3 (MAJOR) | contract | AC14 says "open A1 views revalidate"; only row E62 (the inspector) tests it. No row per view. |
| R1-C5 (BLOCKER by tally, ANSWERER; corrected) | contract | AC14 forbids a raw code, but `purpose` is a data leaf and the owner template holds the gap code. The client stub used human prose. This was a plan-gate question that nobody asked. |
| R1-C11 (MAJOR) | implementor | The new projection used the S13 status grammar `_identifier` for `route_version`; admission accepts any non-blank text up to 100. E28 and E72 test damaged values only. |

Result: 3 of 5 had to be found at the plan gate or in the contract (C1, C3, C5) and 2 by the Implementor (C2, C11). Round 1 hunters found all five. No BLOCKER by the Validator was accepted.

### 1a. What worked

- The plan gate (8 questions) and the gap examination (8 gaps, G1 to G8) settled the synthetic choice, the tool name bound and the parity scope before the code.
- Two review rounds only. Round 2 had 5 findings, all MINOR, so no step-back was necessary.
- Each correction had a failing test commit before the fix commit. The IMPLEM-001 rerun of the review probe found a second defect in the first C1 fix (`9572607`).
- The C2 correction added a test that renders real owner output through the client display (`tests/test_research_r1_display.py`).
- The verify step found the three partial corrections (R2-C1, R2-C2, R2-C3).
- The coordinator did not accept pane text as an approval, and asked the owner.

### 1b. What failed

- **Check order.** One rule, "compare the saved request before the current state", failed four times: holdout gate 1 (E65), holdout gate 2 (`submit_approved`), R1-C4 and R2-C1. The gate fix step-back listed tool `enrichment.submit` as correct, and it was not (`S14-gatefix-report.md`).
- **Stored-value predicate.** `intact` copied part of the admission rules and was wrong both ways: too narrow (C11) and too broad (C9, then R2-C3).
- **Invented stubs.** Client stubs with invented values hid C2 and C5.
- **A fix in a shared owner.** The first C1 fix refused every caller and broke the S12 recommend path. The full run caught it.
- **A scoped-out sibling.** The class D instruction left out the raw-time siblings. They are now the known issue R2-C2.
- **Retired page parity.** The parity check found 4 new items that the AC14 parity tests do not cover (lost retry action, wrong state label, dropped synthetic suffix, lost link).

### 1c. Process slips

1. The approved existing-test list was too short five times (S14-Q5b, Q5c, Q6, Q7, Q8b), after the S13 lesson on the same subject.
2. Holdout gate 1 had 19 HOLDOUT_DEFECT cases, 3 PRODUCT_DEFECT cases and 2 CONTRACT_AMBIGUITY cases. Gate 2 found 2 product defects. Gate 3 passed 811 tests.
3. The first full run took 11 h 6 min because the Mac slept on battery. The Implementor report gave another cause.
4. The Hypothesis example database failed E31 in both full runs.
5. The Codex content notice stopped the review lead in both rounds.
6. A Codex update changed the `/status` screen, and the preflight could not read the permission.
7. The round 1 L2 and L3 hunters were silent for more than 15 minutes.
8. One reboot at the start of the plan phase.
9. No full run is at the final code head `cf7247f` (the full run is at `e6ec91a`, then a targeted run of 47 files).

## 2. Lessons touched, by S14 teaching

| S14 teaching | Lessons | Why update and not add |
|---|---|---|
| (1) A check before the owner write has no lock (R1-C1) | IMPLEM-010, IMPLEM-001, HOLDOU-009 (update) | These ask for checks before changes, correction reruns and lock seams; none named an adapter preflight or the other callers of an owner. |
| (2) The saved request comes before the current state (R1-C4, R2-C1) | IMPLEM-019, GATEEX-015, HOLDOU-015 (update) | HOLDOU-015 already tests changed bodies; it now does so while a later refusal is true. |
| (3) Stubs and leaves take real owner values and types (R1-C2, C5) | IMPLEM-022, GATEEX-016, HOLDOU-018 (update) | All three already ask for real producers or keys; they did not name types or text templates. |
| (4) A read predicate calls the admission rules (R1-C9, C11, R2-C3) | IMPLEM-023, GATEEX-018, VALIDA-005 (update); holdout-author add (HOLDOU-020) | The lessons on one shared predicate and on two checks of one bound fit; no holdout lesson keeps an unusual valid value approvable. |
| (5) A behaviour of every view needs a row per view (R1-C3) | IMPLEM-017, GATEEX-012 (update); holdout-author add (HOLDOU-019) | The existing lessons ask for rows per call site; no holdout lesson covers view behaviour. |
| (6) Docs and checklist after a split (R1-C6, R2-C4, C5) | IMPLEM-014, IMPLEM-007, VALIDA-003 (update) | They already cover docs; they now name flow words and deferred checklist steps. |
| (7) An instruction that leaves out a sibling (R2-C2) | VALIDA-001 (update); review_lead add (REVIEW-010) | No review_lead lesson tells hunters to probe an excluded sibling. |

No hunter lesson changes: the round 1 hunters found each accepted class.

## 3. Promotion proposals

### 3a. Backlog lines (written to `harness/backlog.md`)

13 S14 lines, then one header line "S14 known issues" with 10 sub-lines (5 known issues, 4 parity check items, 1 race outside S14). Preflight proposals are for repeated incidents only: the content notice, the Codex screen read, the contract lint, the holdout self-check and the post-reboot check. An incident that occurred one time is a backlog line only.

### 3b. Catalog rows (written to `harness/edge-case-catalog.md`, inline in their classes)

- C2.11 (new; S12, S14): a paged read accepts every cursor that it returns. This is the S12 row that was on hold.
- C6.9 (new; S12, S14): request replay order. This is the S12 row that was on hold as C6.7.
- C6.10 (new; S09, S14): check then write, two concurrent callers.
- C6.11 (new; S13, S14 parity checks): retired page parity lists actions, links, states and recovery.
- Updated: C3.7, C4.4, C4.5, C4.7, C5.5 (S13 and S14), C5.6, C8.6 (now confirmed by a second ticket).

## 4. PROTECTED CHANGE REQUESTS (written to `harness/retro/protected-change-requests.md`, section "S14")

1. Plan gate: get the Risk flags from a test run of a stub change.
2. Sign-off: the AGENTS.md changes, the coordinator-only test edits (Q6, Q7, Q8b) and the missing full run at the final head.
3. Validator template: admission validators, and no scoped-out sibling.
4. `conftest.py`: Hypothesis `database=None`.
5. `harness-v2.1.md` 4.5: standing Claude fallback on the content notice.
6. `harness-v2.1.md` 4.3 against `tools/tally.py`: one severity rule.

## 5. Retro summary

1. S14 closed with known issues after 2 review rounds. 16 findings were raised: 15 accepted and 1 product decision. 11 are corrected (round 1) and 5 are MINOR known issues (round 2). The parity check added 4 open MINOR items; the fifth goes to sign-off preparation.
2. Of 5 MAJOR or BLOCKER findings, 3 had to be found in the contract and 2 by the Implementor.
3. The main repeated causes were the check order of request commands, a read predicate that did not equal admission, and client stubs with invented values.
4. The main process cost was the short existing-test list (five decisions) and the holdout first pass.
5. 21 deltas merged with no rejection; 4 new catalog rows and 7 updated rows; 6 protected change requests.
