DONE
head SHA: f26d46475a8d5bc9f5448ddc11c7ccc7e9b25db8 (branch integration/pilot-roadmap-b, base 0ede0fbc, not pushed)
outcome: each decision is in the contract, with the answers to the questions 1 to 3 (A, A, B). No decision is wrong at the code.
report path: .scratch/pilot-roadmap/contracts/D1-contract.md
files modified: .scratch/pilot-roadmap/contracts/D1-contract.md (one chore(scratch) commit)
counts: 5 AC, 41 rows (E1 to E41; E38 to E41 are new), 8 document rows
lane: standard. No decision makes a change of SQL, an AGENTS.md file or another protected file necessary.

## Decision → AC or row

| Decision | Place in the contract |
| --- | --- |
| Q1 | AC1, E5 |
| Q2 | AC2, E12, E20, E21 |
| Q3 | AC3, E23 to E25, documents rows for sections 12.2 and 14, Out of scope |
| Q4 | AC4, E27 to E29 |
| Q5 | AC4, E35, Out of scope |
| Lane | Lane line and Status line |
| G1 | AC4, E31; a time that cannot be read (option B): AC4, E41 |
| G2 | AC2, definition "Simulated keyword route", E38 |
| G3 | E33 (EN and KO) |
| G4 | E30, E32 |
| G5 | E34 |
| G6 | E6 |
| G7 | AC2, E39, documents row for section 4.4 |
| G8 | AC1, E7 |
| G9 | E22 |
| G10 | AC4, E40 (option A: the installed fields, EN and KO) |
| G11 | AC4, E30, E36 |
| G12 | Definition "Screens", E3 (option A) |
| Two readings | AC1, AC3, AC4 (index of the line), E13, E14, E25 |
| Documents | Documents row for section 24, and the sentence below the table |

## Existing tests that change

None. The list of the installed tests that reach the change is complete with the tests of section 4 of the gaps.

## Other corrections

- Risk flags: L1 now also changes `catalogs.mjs` and `docs/user-guide.md`. The line "Shared files with L1" has them.
- Two line references to `tests/client/discovery.test.mjs` are corrected (272 and 197).

## Checks

All runs used a scratch copy (S28 merged, with the D1 trial change), not this branch.

- E41, option B: an instance with a time that cannot be read has its own line, and the shared line has the count 2. This is measured in EN and KO, also when this instance is between two others.
- `tests/client/discovery.test.mjs` passes with the trial change, after the change to option B (43 passed, probes included).
- The outputs of E6, E14, E22, E25, E30 to E34 and E38 to E40 are measured.
- E3: the read of the addresses from the code found 39 addresses. The trial used an unknown UUID for each ID, and saved records for the campaign, publication and packet addresses only. No address gave 503.
- E36: the EN and KO texts are measured in separate screens. The change of the locale on one screen was not run.
- The first part of the ticket ran 200 Python tests in 9 files that reach the change. They passed. Only the screen module of the trial changed after that run.
- Not run: the full suite and `tools/check.py`. No product code, test or tool changed.
