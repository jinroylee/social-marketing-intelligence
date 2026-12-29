DONE
head SHA: 925dbe61895f7ded7fe39e1e4739cdeeffcc5eea (branch integration/pilot-roadmap-b, base 04e68705, not pushed)
outcome: each decision is in the contract. No decision is wrong at the code.
report path: .scratch/pilot-roadmap/contracts/L1-contract.md
files modified: .scratch/pilot-roadmap/contracts/L1-contract.md (one chore(scratch) commit)
counts: 7 AC (AC7 is new), 44 rows (E1 to E44; E37 to E44 are new), 16 document rows

## Decision → AC or row

| Decision | Place in the contract |
| --- | --- |
| Q1 | AC4 (one list of fields), Out of scope |
| Q2 | AC1, E4 |
| Q3 | AC1, E8 |
| Q4 | AC1, E10 |
| Q5 | AC1, E12, E13 |
| Q6 | AC4, E27, E28 |
| Q7 | AC5, E29, E33, documents row `docs/costs.md`, risk flag "Not known" |
| Q8 | AC5, E29, E30, E32, E34; AC6 (no promise of a number of requests) |
| Q9 | Risk flag "Counts" |
| C1 | AC3, risk flag "Privacy" |
| G1 | E22 (two cases) |
| G2 | E36 |
| G3 | AC2, E37 |
| G4 | AC2, E19, E38 |
| G5 | E39 |
| G6 | AC5, E31, E40 |
| G7 | E41 (E21 has no approved target) |
| G8 | AC7, E42, Interfaces touched |
| G9 | E17 |
| G10 | E26 (two cases) |
| G11 | E43, and E44 as the near miss |
| G12 | Table "Documents", E35. The ADR row is removed |
| Two readings | AC5, E31, E33; AC2; E21 and the definition "v1 state"; AC4; documents cited by text |
| Documents (six rows) | Table "Documents", AC6 |

## Two inputs that the coordinator must know

- E43 (G11): the post must be known from an earlier accounting day, and another post must use the allowance. If the same post used it on the same day, the installed disposition is `deduplicated_posts`. Task A must also have its snapshot before the allowance is used. Without a snapshot, the installed worker sends no request (E44).
- After AC7, `profile_username` and `nickname` have the same text in each catalog. The decision causes this. It is a risk flag.

## Existing tests and protected files that change

| File | Edit |
| --- | --- |
| `tests/test_live_discovery.py` | helper `post()` (`account_id`, display name); one conflict value; one key v1 → v2; four waits 10 s → 30 s |
| `tests/test_live_schedules.py` | two waits 10 s → 30 s |
| `tests/test_s27_checkpoints.py` | helper `pending()` and `test_e141_…`: 20 s → 30 s |
| `tests/test_s27_reads.py` (S28 text) | `test_e220_…`: 20 s → 30 s |
| `tests/test_s27_avoidance.py` | helper `broad()`: `account_id=handle` |
| `tests/test_s27_plans.py` | `test_e163_…`: `account_id='other'` |
| `tests/fixtures/s28/plans.json` | eight plans: `bounds.bytes` of step 2, 1048351 → 1048319 |
| `tests/test_source_namespaces.py` | helper `batches()`: `account_id`, label v2 |
| `tests/test_source_capability_receipts.py` | `account_id` |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | the handle rule |

G8 and G6 add no file to this list. No test, fixture or recorded value has the four old texts. No installed test sends `Retry-After` with a `ready` reply.

## Shared files

- S28: `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`, `src/smi_review/static/client/catalogs.mjs`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/costs.md`, `docs/data-model.md`, `docs/user-guide.md`, `tests/test_s27_reads.py`, `tests/fixtures/s28/plans.json`.
- M2 part B: `src/smi_review/static/client/catalogs.mjs`, `docs/source-integrations.md`, `docs/costs.md`, `docs/user-guide.md`.

## Checks

All runs used a scratch copy (S28 merged, with the L1 trial change), not this branch.

- Probes through the managed wrapper confirm the outputs of E17, E19, E21, E22, E26 (second case), E31, E37 to E41 and E43. E33 was measured in the L1 plan ticket.
- E31 was measured for the 202 of the start, `running` and the 202 of the download. `starting` uses the same branch as `running`.
- E42: the publication and the catalog texts were checked. The two screens were not rendered with this row.
- E44: the task was `waiting` with no request. The probe did not print the reason. The reason is from the worker code and `tests/test_live_schedules.py`.
- Python tests with the trial edits: 141 passed (live discovery, live schedules, source selection live, S27 checkpoints, capability receipts) and 125 passed (S27 legacy, graph parity, conversation display, client foundation, S30 client display).
- 14 client test files that use the catalogs passed.
- Each literal old text of the documents occurs one time in its file on the S28 branch (`79efeaa4`).
- Not run: the full suite and `tools/check.py`. No product code, test or tool changed.
