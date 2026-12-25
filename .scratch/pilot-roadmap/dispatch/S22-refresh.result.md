DONE

Ticket: S22-refresh (contract only). Writer: implementor2. Branch `integration/pilot-roadmap-b` in /Users/makinarocks/smi-b. Not pushed.

Head: 0722f612 (the start was 53b63288 after `git merge --ff-only coord/pilot-roadmap`).

Files changed (one commit, chore(scratch)):
- .scratch/pilot-roadmap/contracts/S22-contract.md (44 lines added, 27 removed)
- .scratch/pilot-roadmap/implementor/S22-refresh-notes.md (new: item, old text, new text, evidence file:line, Questions)

No product code and no tests changed. `tools/check_docs.py` passed.

Changed contract sections:
- Status: refreshed against 53b63288 (S18 to S21, S26, S30 installed), plus the line "base: set by the coordinator at implement time." (D01)
- Definitions, "Readable capture": `window_readable` already refuses damaged member times (D04)
- AC1: the S20 r1 MR8 result for a damaged controversy capture time (D07)
- AC4: IR2 tests the windows for damage before it takes the alert state as lost support, so the state is `unreadable`, not `withheld` (D07)
- AC10: no second read after a receipt opens a view (R13, `receiptRead`/`openedSeq`, `(effect, effects)`) (D16)
- AC16: `docs/local-review.md:771` and `docs/user-guide.md:880` must be rewritten; the pinned guide phrases stay (D14; the report said line 646)
- Edge rows E36 (98 tables), E37, E93; the parity header "Legacy render at the S22 base" (D13)
- Interfaces touched: recent owner, a new "Reads that give text" bullet (D05, D06), alert owners (the D07 claim is removed), context owner, promotion owner caller rule (D15), composition (`HistoryReads`, `BUNDLED_ASSETS`)
- Out of scope: the S21 history chart files
- Risk flags: 98 tables; flag 1 and flag 3 rewritten with the facts at 53b63288; the "Semantic owner" flag is removed; "Overlap" becomes "Shared files of S21, S26 and S30"
- Existing tests: E64 union (`S22_ROUTES`), `STATIC_FILES` (39 + 3), the governed-call scan 9 → 10 at :485-489, new entries 19 to 21 (S22-Q2c) with the count line 21, entry 18 16 → 22, and the "without change" table (53 reasons, 98 tables, entry 19 excluded)

Where the code differs from the drift report (details in the notes):
- D03 "no drift" is no longer true: route count 16, governed scan 9, tables 98.
- D11: the digits promotion must come before the time damage, because S22-G6 refuses every selection of a damaged window.

Questions (not decided; contract text marks it as refresh question Q1):
- Q1: does the damaged-window predicate compose `window_readable(recorded_window(window))`? That predicate also refuses damaged window-row times, `coverage.collection_status` and a whole unreadable document. A: compose (one rule with the volume owner `alerts/store.py:269` and history `history/store.py:288`). B: keep the narrower contract definition. Recommendation: A.

For the coordinator, outside this ticket: the holdout constants and lists (`s22B_support.py` HASH_BASE/CONTRACT_BASE, UNCHANGED/ALLOWED_PY, `s22B_parity.py:679`) need the same base and entries 19 to 21.

Report: /Users/makinarocks/smi-b/.scratch/pilot-roadmap/implementor/S22-refresh-notes.md
