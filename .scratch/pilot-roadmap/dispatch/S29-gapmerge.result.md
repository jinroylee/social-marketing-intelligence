DONE
S29-gapmerge. The S29 contract holds each constraint line and each of the 52 gaps. No product choice is open. One approval item for the implement ticket is below.

Writer: implementor, branch integration/pilot-roadmap. Nothing merged, nothing pushed.
Base of this ticket: f1de998f227be67e6be4da1cbb10491cf337282f. Head: 9a0db91cce97f4fae9897016197c10d2c1228e8c (one chore(scratch) commit, git status clean).
Contract: .scratch/pilot-roadmap/contracts/S29-contract.md. Notes: .scratch/pilot-roadmap/implementor/S29-plan-notes.md, section 10 "Gap merge".

## Counts

- ACs: 22 (no change in number).
- Edge rows: 238 (168 before). 70 new rows, E169 to E238. 22 old rows changed.
- Gaps: G1 to G52 each named in at least one row (checked by a script).
- Parity rows: 34. Existing-test entries: 28 (T1 to T28, 19 before), plus a table of checks that stay without a change.

## Files modified (scratch only)

- contracts/S29-contract.md, implementor/S29-plan-notes.md
- Copied from coord, no change: reviews/S29-constraints.md, reviews/S29-contract-gaps.md, answers/S29-gate-a, -b and -c-ans-decisions.md

## Rules that I wrote where the gap file left the form open

Please look at these; each one is in the notes with its cause.
- The five-owner cursor has one text form, and an owner refuses a position that names no event. A forged cursor thus gives 400.
- Each owner exception in `sync` gives `owner_unavailable`.
- A `cancelled` delivery whose attempts were purged cannot be sent again, because the proof that no attempt was dispatched is gone.
- NR3 `reason` also names a block reason in `not_activated`, `disabled` and `configuration_changed`. The new control row C10 then hides "activate".
- "Send again" for a `cancelled` delivery is on /inbox/{id}, not in the list of the channel panel.
- A credential value that is empty or not valid stops the startup, as installed now. The state `blocked` applies when `credential_env` is absent.
- `fixture` on routes.email stays accepted with no effect.
- The rule for an older runtime instance (G19) applies to the component `notifications` only, so that tests/test_runtime_health.py:211-217 stays unchanged.

## Needs approval before the S29 implementation (not a contract question)

T27 `tests/test_s23_engagement_docs.py` (component list, table count, two phrases) and T28 `tests/test_s27_docs.py:77` (table count) must change by the S29 addition. S29-Q0 and S29-D1 do not list them. S24 can add more tests of this kind.
Recommendation: extend S29-D1 to T27, T28 and the table-count and component-list tests that S24 adds.

## Limits

- No test, no database command and no product code change. All code facts come from reading my head and coord e768dc74.
- S23 and S24 are not in my tree. The contract requires an implement base with S23, S24 and S27, and make_legacy.py runs there.
- Line numbers and counts of the test table must be measured again at that base.
- A person who knows Korean must check the new KO texts in AC16.
