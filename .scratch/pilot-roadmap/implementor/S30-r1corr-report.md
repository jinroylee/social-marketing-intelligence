# S30 correction round 1 report

Goal: correct each accepted finding of S30 round 1 (C1 to C9) and the open item E179 at its root, and each other instance of the same class.

- Start: `cb3c0b9a`. Code head: `17962545`. The commit of this report changes only `.scratch`.
- All ten items are corrected. No existing test outside the S30 test files changed. No schema, route, reason code or catalog text changed.

## Findings

| ID | Test commit | Fix commit | Fails before the fix | Instances corrected |
|---|---|---|---|---|
| E179 | `f286b789` | `67eeaa04` | 1 test (503 in round 1 of 20) | 1 locker |
| C1 | `a8db7d00` | `a43c2c1c` | 1 test | 2 paths of the screen |
| C2 | `c201e1c9` | `29699bde` | 1 test | 3 receipts (plan, note, export) |
| C3 | `cbc5845c` | `66aabc03` | 12 cases | 5 loaders |
| C4 | `89e709c7` | `6d4ae621` | 23 cases | body, attribution, 2 counts |
| C5 | `7bf33353` | `ec426707` | 1 test | 1 of 3 reasons |
| C6 | `24a9cba3` | `6c20381f` | 1 test | 64 leaves |
| C7 | `d7b6d0bd` | `46374ec6` | 6 cases | 4 codes |
| C8 | `44049491` | `9ba24ebf` | 2 cases | 2 documents |
| C9 | `766f1fcc` | `a41a561f` | 1 test | 2 documents |

`4668a27f` adds the screen checker for C1 and C2. `17962545` names it in the contract and the client instructions.

### E179: deadlock of concurrent P1 reads

- Cause: `KnowledgeQueries.read` locked the claims of a saved query one publication at a time, in member order. The other lockers use one statement sorted by ID. The old E179 test used one publication, so it could not show the conflict.
- Fix: when a result has more than one publication, `read` first locks all its claims in ID order.
- Class check: `search` already locks all nominated claims in one sorted statement, and LR3 reads each shortlist in its own transaction. `read` was the only locker with no fixed order.
- Test: two LR3, one LC2 and one LR5 at a barrier, 20 rounds, no 503. Before: `DeadlockDetected`, 503 in round 1.

### C1 and C2: reads and receipts on the screen

- C1 cause: the screen had its own record of the newest read, and the reducer had another. A read below the receipt floor changed the screen. Fix: the screen asks the reducer. Both `answer` and `onShow` use this rule.
- C2 cause: a refresh joined an older pending read of the first page, so the receipt got no read of its own. Fix: when the refresh starts no read, the screen refreshes again after the older read.
- Before: `read 2 is below the floor`; `plan first focus: one more read of the first page 2 !== 3`.
- Oracle: `tests/client/learning-screen-check.mjs` runs the real screen in each order of 10 events to depth 4 (2,213 runs). Its oracle uses only the events and the rule text of R4 and R5. The mutations SM1, SM2 (C1) and SM3 (C2) are all found.

### C3: a finite time outside the years 1 to 9999

- Cause: SQL excluded only infinite times. The driver raised for the other ones.
- Fix: `stored_json.readable_time` gives the one SQL guard, with the same rule as the graph owner.
- Instances: `measurement_plan_revisions.recorded_at` (LR2), `decision_note_revisions.recorded_at` (LR3), `operational_review_packets.exported_at` (LR4; LR5 and the CLI) and `operational_review_records.recorded_at`.
- Before: `503 == 200` for each of the three finite values. The two infinite values and the control at the year 9998 passed before and pass now.
- Statements: contract "Tolerant fetch rule", E24, E33, E86, E87, `docs/planning.md`, `docs/evaluation.md` and two `AGENTS.md` files.

### C4: a stored review that no producer writes

- Cause: `_body` checked only a part of the shape, and the attribution had no check.
- Fix: a body is readable only in the full shape that `records.validate` writes, with each reviewed member one time and no foreign member. Each attribution key has its own check and its own marker. `reviewed_item_count` and `denominators.submitted` use one rule.
- Before: 503 or a wrong value. After: 200 with the marker, and `translation_assisted` is never `recorded` from such a body.
- Controls: a valid partial review stays `pending`, and a valid full review stays `recorded` and reads back unchanged.
- The read has no new length limit. `records.py`, `sources.py` and `schema.sql` did not change.

### C5: the third e3 reason

- Cause: the checker never sent `planning_reference_mismatch` to a note command, so a reducer without that reason passed.
- Fix: the checker sends it. Before: `the checker found no broken rule`. After: that defect is found.

### C6: a stored value that is not a string

- Cause: the ID and text leaves showed any value. Fix: they show only a string; another value shows the unreadable text.
- The test reads each of the 64 leaves of these kinds in EN and KO. Before: `en campaign.campaign_id 999`.

### C7: catalog refusals

- Cause: the owner matched only the prefix `invalid_catalog`.
- Fix: one named set adds `unsupported_catalog_version`, `duplicate_catalog_reference`, `catalog_brand_not_found` and `invalid_product_specificity`. With the prefix, it covers each code of `Catalog.from_document`.
- LC1 gives 409 `learning_state_unreadable` and writes no row. A refusal that is not of the catalog keeps its code.

### C8 and C9: documents

- C8: ADR 0027 and `docs/user-guide.md` name the four cut texts. `docs/evaluation.md` and the contract were correct. A new test proves that `ambiguity` is not cut; it passed before, because the code was correct.
- C9: step 7 of the guide now says to copy the text, discard, let the screen read again, write the text again and save. **Found by the class check:** `docs/local-review.md` did not say that a kept draft keeps its old head.
- The client test of the recovery passed before the fix, because the code was correct. It proves both the old advice (head 0 again) and the new advice (head 1).
- My first C9 docs test had a wrong last pattern (`save` matched "saved"). It failed before the fix for the right reason, and I corrected the pattern in the fix commit. The corrected test also fails on the old guide.

## Lessons applied

IMPLEM-014 (each statement of a corrected fact), IMPLEM-019 (sibling clauses), IMPLEM-021 (one rule for one fact), IMPLEM-022 (expected values from literals or the rule text).

## Checks at the code head

| Check | Result |
|---|---|
| All `tests/test_s30_*.py` with the existing test files of the contract and the files of the changed owners | 755 passed, 0 failed, 0 errors (run `implementor-20261225220439-89694`) |
| Node stage, `tests/client/*.test.mjs` | 853 passed, 0 failed, 0 cancelled, 0 skipped, exit 0, 2,297 s |
| S30 form checker, default profile | 459,482 states and 2,117,254 transitions to depth 8, exhausted true, no broken rule; each of the 32 mutations and the new C5 defect is found |
| S30 screen checker, default depth 4 | 2,213 runs, no broken rule; each of the 3 mutations is found |
| ruff and mypy on the changed Python files, import contracts (11 kept), `tools/check_client.mjs`, `tools/check_docs.py` | pass |
| `tools/check.py --static` | exit 1 at the guard: `PROTECTED_CHANGE` for `src/smi_review/static/client/AGENTS.md`. The later stages did not run there; I ran them alone |
| Recorder `S30-r1corr` | runs at the commit of this report; the result file gives the record and the exit code |

The full pytest suite did not run, as the ticket says.
