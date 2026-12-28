# S29 correction round 1 — summary

Code head: `b6640b6efb437e55b7013f9e34ca0902ea38b85a`. Before: `eb0ccc42` (`69483280` with its report). Guard base: `c9907d36`.

| ID | Commits (test, fix) | Files |
|---|---|---|
| S29-R1-C1 | `5569cd96`, `70abd77d` | `src/smi_review/static/client/inbox.mjs`, `tests/client/inbox-screen.test.mjs` |
| S29-R1-C2 | `fa5ca4b2`, `3b35a5ff` | `src/smi_notifications/store.py`, `src/smi_notifications/contracts.py`, `tests/test_s29_commands.py` |
| S29-R1-C3 | `358f211a`, `b6640b6e` | `docs/monitoring.md`, `tests/test_s29_docs.py` |

## What changed

- C1: The inspector entry has a new number `applied`. The function `applyInspector` applies the body and the 404 of the freshness read, and the body and the 404 of the receipt read. A read with a number below `applied` or below `floor` changes nothing. The end of a lease and a withheld answer clear the inspector as before.
- C2: The three predicates of a saved receipt check the form of each leaf: the status, the IDs, the times, the version, the number, the state and the message ID. `contracts.is_message_id` is new. A receipt that a predicate refuses gives the installed answer from the current rows. The rebuild, the request digest, the schema and the codes did not change.
- C3: Two sentences of `docs/monitoring.md` (lines 439 and 564) say that the inbox N1 lists the alerts by time in its one list. The two labels did not change.

## Tests

- New: 4 in `tests/client/inbox-screen.test.mjs`; 3 functions with 7 cases in `tests/test_s29_commands.py`; 2 in `tests/test_s29_docs.py`.
- No existing test line changed. No file of the guard list changed.
