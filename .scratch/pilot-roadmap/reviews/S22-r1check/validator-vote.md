# S22 round 1 corrections: focused Validator check

Step 0: pwd `/Users/makinarocks/smi-h2/sources/validator/eb03c0fca1ea4a6ab903cfd6ff208689/tree`; HEAD `f8a7f65420aba2b6024828bc4b263fef7c95add8`; `git branch --show-current` is empty (detached).
Range checked: `a5e01948..65f60f36` (S22 files). `src/smi_monitoring` and the S22 tests are the same at `65f60f36` and at the head.

Outcome: 4 findings, all MINOR (each needs a damaged stored value that no product path writes). No BLOCKER, no MAJOR. All four are remainders of the accepted classes. The faulty code of each was there before the correction; I found no new defect that the correction adds.

## V1 (MINOR, remainder of D2 and of the policy part of C1): a KB policy with a wrong-typed value is not treated as damage
- Rule: S22-R1D2 (a new IC1 that meets a KB row with a damaged stored policy: 409 `monitoring_state_unreadable`, no row); AC4 (`unreadable`, the other keys stay); contract definition of "damaged" (a form that its owner does not write).
- Where: `src/smi_monitoring/context/store.py:190` (search) and `:230` (`_knowledge`). Both rely on `policy_from_json` (`src/smi_ingestion/evidence.py:53`), which checks no type. `_knowledge_owners` (`src/smi_review/investigation_reads.py:448`) then uses the strict `readable_policy`, gets `readable: false` and withholds the full answer.
- Reproduction (`probes/test_probe_b.py::test_kb_policy`, UTC), `source_observations.policy` of the pinned member with one changed value:
  `can_display` `"yes"` or `1`; `can_process` `"no"`; `context_id` `5` or `{}`; `revoked` `""` or `{}`; `expires_at` `"9999-12-31T23:59:59-05:00"`.
  Each: `IC1 (200, 'source_free', 'recorded')`, `IR2 (200, 'withheld', None)`: a row is saved, and IR2 gives an empty withheld answer with no `explanation_state` in place of `unreadable` with the marker. No KB value is shown.
  Controls that are correct (409 and `unreadable`): `garbage`, a naive time, `infinity`, `5`, `{}` for `expires_at`; `{}`, `[]`, `null`, `"x"` for the full policy.
- Correction: after the search in `save` and in `_knowledge`, treat a pinned member with `readable: false` from `KnowledgeQueries.member_support` as damage (IC1 `StateUnreadable`, IR2 `DAMAGED`). Failing test first: IC1 and IR2 with `can_display` `"yes"` and with `expires_at` `"9999-12-31T23:59:59-05:00"`; expected 409 with no row, and 200 `unreadable` with the flag false. (The method is a suggestion; the behaviour binds.)

## V2 (MINOR, remainder of the policy part of C1): a damaged policy of a promoted copy gives 503 for the full recent workspace
- Rule: AC8 (a damaged stored value never gives 500 or 503); AC6 (a damaged publication of a selected capture gives 409; an exact replay gives `duplicate`); IR1 to IR4 and MR5 stay 200.
- Where: `src/smi_ingestion/dependencies.py:80` casts `(o.policy->>'expires_at')::timestamptz` and `(o.policy->>'revoked')::boolean`. `RecentSnapshot.__init__` calls it (`src/smi_monitoring/recent/snapshot.py:50`), outside each new `except`, so the `psycopg.DataError` leaves as 503.
- Reproduction: `expires_at` `"garbage"`, `5` or `{}`, or `revoked` `""` or `{}`, in the policy of one promoted copy.
  `test_promoted_policy`: `IC2 (503, None) IR3 (503, None) IR4 (200, ...) MR5 (503, None)`.
  `probes/test_probe_c.py::test_promoted_policy_beside_alert` (a KB row bound through `SourceDependencies.bind`): IR1, IR2, IR3, MR5 and IC1 are all `(503, None)`; before the damage all are 200.
  `test_promotion_replay`: the exact replay of a saved IC2 gives 503, retry kind `unknown-external-response`, not `duplicate`.
- Correction: make the dependency reconcile skip a policy that `readable_policy` refuses (no cast error, no purge), so that reads stay 200, IC2 of that capture gives 409 and a replay gives `duplicate`. Failing test first: a promoted copy with `expires_at` `"garbage"`; IR3 and MR5 200, IC2 409 `monitoring_state_unreadable`, replay `duplicate`. The file belongs to ingestion: run its tests also.

## V3 (MINOR, remainder of C1): a finite time near the limits, with a session time zone that is not UTC
- Rule: E131 and E135 name exactly `9999-12-31T23:59:59-05:00`; IR1 to IR4 stay 200; IC1 and IC2 give 409.
- Where: `_MarkedTimestamptzLoader` (`src/smi_ingestion/stored_json.py:145`) accepts a time that Python holds in the session zone but cannot convert to UTC. `instant()` then refuses it with `invalid_recent_x_time` (`src/smi_monitoring/alerts/store.py:65-66`; the promotion `_publish`), and `m2_fault` makes that 400.
- Reproduction (`SET TIME ZONE` on each connection; `test_kb_and_window`, `test_fresh_promotion`; `America/New_York` with the value above, `Asia/Seoul` with `0001-01-01T03:00:00+09:00`; the two zones agree):
  `monitoring_windows.window_start`: `IR1 (400, None)`, `IR2 (400, None)`, `IC1 (400, None)`.
  `recent_x_observations.captured_at`: a first IC2 of the capture gives `(400, None)`, not 409.
  `published_at`, `metric_measured_at`, `imported_at`, `window_start`, `window_end`: a first IC2 gives `recorded`, not 409.
  New York, `retain_until`: IR1, IR2 and MR5 are 200 but fully withheld.
  In UTC every stored time column is correct. The six KB time columns that I tried in these two zones give no error.
  This is the class of S30 known issue 1, but not its `AT TIME ZONE` form: S22 does not use `readable_time`.
- Correction: the marked loader also gives `DAMAGED` for a time that does not convert to UTC. Failing test first: a connection with `America/New_York`, `window_start` and `captured_at` as above; IR1 and IR2 200 (`unreadable`, no flag), IC1 and IC2 409, no row.

## V4 (MINOR, class rule of C3 "every place that decides damaged versus lost"): two damaged forms still count as loss and store the flag
- Rule: AC4 and S22-R1D1 (damage alone is `unreadable`, no flag); definitions "Damaged window" (a damaged topic configuration) and "Readable capture" (`body` is null after a purge).
- Where: `window_readable` checks only that the configuration keys exist (`src/smi_monitoring/recent/documents.py:54`); `capture_readable` accepts each null body (`:99`). `window_damaged` is then false and `_alert_lost` (`src/smi_monitoring/context/store.py:130`) uses `current_support`.
- Reproduction (`test_config`, `test_damage_alone_and_loss`):
  (a) topic `query` `5`, `null` or `{"a":[{"b":1}]}`. Controversy: `IR2 withheld`, flag True, `IC1 (409, 'alert_context_support_unavailable')`. Volume: `IR2 shown`, `IC1 (400, None)`. Expected for both: `unreadable`, flag False, IC1 409 `monitoring_state_unreadable`.
  (b) a capture `body` with the JSON value `null` and no `purged_reason`: `IR2 withheld`, flag True, for both methods. The flag is permanent, so a repair does not bring the explanation back.
- Correction: `window_damaged` also refuses a configuration whose `query` is not text, and a null body with no stored purge reason while the policy permits the purpose. Failing test first: (a) and (b) for both methods, with the flag false and `shown` after the repair. Keep the installed results for a purged or denied body.

## Checked and correct
- C1 in UTC: I set every `timestamptz` column that has rows in the test schema to `infinity` and to `9999-12-31T23:59:59-05:00` (`test_probe_times.py`). IR1 to IR4 and MR5 are 200, IC1 and IC2 are 200 or 409 `monitoring_state_unreadable`, the flag stays false, and IR2 is `shown` after the repair. Not covered in the alert case: `window_end` (a unique key stops the update of both windows); it is covered in the promotion case.
- KB JSON columns with 5,000 digits, `5` and depth 10,000 (`test_probe_d.py`): no 500 or 503. `knowledge_runs.support` with 5,000 digits and with `5` was not possible (a check constraint).
- Only `psycopg.DataError` is caught. A terminated connection, a statement timeout, a missing table and a deadlock error in the KB call of IC1 and of IR2 each give 503 (`test_faults`). I did not run these faults for IC2; its `except` list is the same by reading.
- C2: source policy reference as a number, boolean, null, 5,000 digits, `1e400`, depth 10,000, a text of 200,000 characters, nested values, an unknown name and an empty text, for both methods: reads 200, IR2 `unreadable`, IC1 and IC2 409, flag False.
- C3: withdrawal, and a policy that denies display or process or is expired, beside a damaged capture give `withheld`, a null explanation and the flag, for both methods. A damaged policy, capture time, `acquisition`, `missing_fields`, `native_id`, and `body` `5` or `{}` alone give `unreadable` and no flag.
- C4: `docs/local-review.md` (both sections), `docs/monitoring.md`, `docs/knowledge.md` and the AGENTS.md files agree with `investigation.mjs` on what the screen keeps. The damage sentences of `docs/monitoring.md`, `docs/local-review.md` and the context AGENTS.md become fully true when V1 to V4 are corrected.
- Tests: the range changes only S22 test files; the only removed lines are three import lines. No existing test changed.
- Revert check in scratch copies (`probes/mut.sh`): C1 27 of 27 new tests fail, C2 12 of 12, C3 4 of 4, D2 3 of 3, C4 1 of 1.
- Head: `tests/test_s22_owners.py`, `test_s22_lost_support.py`, `test_s22_commands.py` 171 passed; `test_s22_reads.py`, `test_s22_docs.py` 118 passed. Client M2 tests: 112 passed.

## Notes (not findings)
- IC2 in the volume alert fixture gives 503 also with no damage (the fixture clock). I did not use IC2 results of that fixture as evidence.
- A damaged `retain_until` in the past makes the installed recent reconcile remove the body with a stored reason; IR2 then gives `withheld`. This agrees with S22-R1D1.
- `reviews/S30-known-issues.md` is not in the worktree files; I read it with `git show HEAD:`.
- Not run: the full suite (as the ticket says), ruff, mypy and the document check.
