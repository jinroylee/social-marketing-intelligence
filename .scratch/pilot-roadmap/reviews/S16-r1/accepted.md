# S16 round 1 accepted findings (reviews/S16-r1/)

Tally: `python3 tools/tally.py reviews/S16-r1` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex lead wrote the hunts, the merge and the votes for C1 and C2 claude-1; a Claude fallback lead ran the other 11 votes). Answerer decisions: answers/S16-r1-ans-decisions.md (cards in reviews/S16-r1-cards.md). Round 1 sends every accepted finding to the Implementor. Binding lines: reviews/S16-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | BLOCKER | BLOCKER | fix |
| C2 | BLOCKER | BLOCKER (if reading A) | fix; decided (a) |
| C3 | MINOR | MINOR | fix; decided (a) |
| C4 | MINOR | MINOR | fix; decided (a) |
| C5 | MINOR | MINOR | fix |
| C6 | MINOR | MINOR | fix; decided (a) |
| C7 | MINOR | MINOR | fix |

Answerer RULE lines (binding):
- S16-R1-C2: Save, live activation and tick treat a current document above 262,144 encoded bytes as unreadable state, refuse with `schedule_state_unreadable` and write nothing.
- S16-R1-C3: A stored authority that is an empty object, has no route key or has an empty route shows as the "unreadable" value in the authority field of every schedule read.
- S16-R1-C4: When the schedule head points to a version that has no row, the tick from the screen and from the runtime refuses with `schedule_state_unreadable` and writes nothing.
- S16-R1-C6: A stored daily allowance outside 1 to 100,000 reads as unreadable, and save, activation and tick treat it as unreadable state.

## Validator correction instructions

Every instruction line of C2, C3, C4 and C6 is marked `consistent` with the Answerer rule or `superseded` by it. C1, C5 and C7 have no Answerer decision. The own reproductions of the Validator are in reviews/S16-r1/validator-vote.md.

### C1 — The recovery reads bypass the older-read guard: REAL, BLOCKER

**CORRECTION INSTRUCTION (C1).**
- **Behaviour to reach (binding: AC11 R1, R6, R9; E58; E79).**
  - When a recovery `loaded` event is older than the last applied read (`apply` returns false), the following do not change: `stored`, `allowed`, `last_read_seq`.
  - No document, version or `allowed_actions` of that rejected read reaches `edited`, `base_version` or a command body.
  - `keepMine` sends DC1 only when the newest applied `next.allowed` holds `configure_schedule`. If it does not, the save conflict stays with `keep: true` and `discovery.form.liveBlocksSave` shows. The existing `release` path then ends it (decided E90).
- **Non-binding choices.**
  - Option A: resolve the recovery against the newest applied read. `loadCurrent` sets `edited = next.stored.document` and `base_version = next.stored.version`. `keepMine` uses `next.stored.version` as `expected_head`.
  - Option B: start one new recovery read.
  - Applying the same guard to the `reload` branch is also optional.
- **Failing regression test to commit first.** In `tests/client/schedule-form.test.mjs`, add `R1, R6, R9: an older recovery read never replaces the newest applied read`.
  - Input: `initialForm` at v1 (cap 50, all three actions), then `edit daily_allowance '55'`, `save r1`, `conflict {currentVersion: 2}`, `loadCurrent` (or `keepMine {requestId: 'r2'}`) with read seq 1, `readStarted` with seq 2, `loaded` seq 2 (v3, cap 60, `[change_activation, tick_schedule]`), then `loaded` seq 1 (v2, cap 60, all three actions).
  - Expected for keepMine: no `command` effect, `conflict.kind === 'save'` kept, notice `discovery.form.liveBlocksSave`, `edited.daily_allowance === 55`, `base_version !== 2`, `stored.version === 3`.
  - Expected for loadCurrent: `base_version !== 2`. With option A, `base_version === 3` and `edited` equals the v3 document.
- **Checker change.** In `schedule-form-check.mjs`, remove the loadCurrent and keepMine exemption at line 99 for an older read. Check R9 at line 152 against `before.allowed` when `event.seq < before.last_read_seq`.
- **Scope limits.**
  - Change only `resolveRead` (and the checker).
  - Keep the `apply` rule, the E90 `release` rule, the event alphabet and every server code unchanged.
  - The checker must still run at its default budget, and the E79 mutation tests must still fail on their mutations.

---


### C2 — An oversized current document is unreadable to the read but executable to every command: decided (a), BLOCKER

**CORRECTION INSTRUCTION (C2).** Every line is consistent with the Answerer rule S16-R1-C2.
- The Answerer decision (a) is consistent with reading A of the Validator: `document_readable` also returns False above the byte bound, and every command (DC1, DC2 both directions, DC3 and the runtime tick) refuses with `schedule_state_unreadable` before any write (rule S16-R1-C2). No separate recovery path for DC1 (option (b) was rejected).
- **Behaviour to reach.** `document_readable` (`src/smi_tasks/schedules/__init__.py:143`) also returns False when `document_bytes(document) > DOCUMENT_BYTES`. Both callers, `_command` (`damaged`, :314) and `tick` (:473), then refuse DC1, DC2 (both directions), DC3 and the runtime tick with `schedule_state_unreadable` before any write. `document_view` is unaffected, because it measures before it calls `document_readable`.
- **Failing regression test first.** In `tests/test_discovery_damage.py`, add `test_e12_an_owner_valid_document_above_the_bound_refuses_every_command`.
  - Input: owner `configure` of the E12 biggest document at version 0.
  - Expected: DR1 `current.document` == UNREADABLE, then `commands_refuse(owner, tasks.db)` (an existing helper: every call raises `schedule_state_unreadable`, `tables` unchanged).
- **Scope limits.**
  - Keep the parser bound, `configure`, DR1/DR2 and the E12 row unchanged.
  - Record the recovery path (trusted Python `configure`) in `docs/local-review.md`.

---


### C3 — A malformed route authority object reads as raw data in DR1 and DR2: REAL, MINOR; decided (a)

**CORRECTION INSTRUCTION (C3).** Every line is consistent with the Answerer rule S16-R1-C3.
- consistent with rule S16-R1-C3: every schedule read shows the malformed authority as the unreadable value.
- **Behaviour to reach.** `authority_view` returns `unreadable()` for every non-null value whose `configuration_mode(...)` is `'unreadable'`. A live authority object stays unchanged. DR1 `current.route_authority` and DR2 `route_authority` take this value through `_version` (:416).
  - I checked the consumers. `read()` computes `live_activation` from the raw row (:389), and `_live_authority` reads `route_authority` only for mode `live`. Neither changes.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_e24_e87_a_route_authority_of_unreadable_mode_reads_unreadable_in_dr1_and_dr2`.
  - Input: SQL sets `route_authority` to `{}`, `{"route": ""}` and `{"other": 1}` in turn.
  - Expected: DR1 `current.route_authority` == UNREADABLE and DR2 `/schedules/configurations/1` `route_authority` == UNREADABLE.
- **Scope limits.** Keep `configuration_mode`, `allowed_actions`, the duplicate receipt mode (G1/E105) and the E87 owner-tick rule (refused occurrences with `live_schedule_route_configuration_changed`) unchanged.

---


### C4 — The tick on a current version without a row: REAL, MINOR; decided (a)

**CORRECTION INSTRUCTION (C4).** Every line is consistent with the Answerer rule S16-R1-C4.
- consistent with rule S16-R1-C4: the screen tick and the runtime tick refuse with `schedule_state_unreadable` and write nothing.
- **Behaviour to reach.** In `ScheduledDiscovery.tick`, when the configuration row of `current_version` is None, raise `EvidenceError(SCHEDULE_STATE_UNREADABLE)` inside the lock and before `configure_day` or the `last_tick_at` update. This applies to both DC3 (`readable_mode=True`) and the runtime tick.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_ac4_dc3_and_the_runtime_tick_refuse_a_current_version_without_a_row`.
  - Input: `configure` v1, then SQL `current_version=2`.
  - Expected: DC3 409 `conflict` with reason `schedule_state_unreadable`, `owner.tick(WORKER)` raises `EvidenceError('schedule_state_unreadable')`, and `tables(db)` is unchanged.
- **Scope limits.** Make no other tick change. The DR1 version/`current.version` mismatch is non-binding.

---


### C5 — docs/local-review.md promises a duplicate replay for DC3: REAL, MINOR

**CORRECTION INSTRUCTION (C5).**
- **Behaviour to reach.**
  - The DC3 row lists only `acknowledged`.
  - The replay sentence names DC1 and DC2.
  - Add one sentence for DC3: its `request_id` is required and not stored. A retry is idempotent by day and keyword and returns `acknowledged` with no new occurrence (`already_created_today` on the same day).
- **Failing test first.** In `tests/test_discovery_docs.py`, add `test_d1_docs_dc3_receipt_is_acknowledged_only`.
  - Input: the DC3 table line of `docs/local-review.md`.
  - Expected: the line does not contain `duplicate`, and the replay sentence contains `DC1` and `DC2`.
- **Scope limits.** Change docs only. Keep every AC16 required substring. Keep the DC3 behaviour.

---


### C6 — The allowance fallback accepts a cap above 100,000: REAL, MINOR; decided (a)

**CORRECTION INSTRUCTION (C6).** Every line is consistent with the Answerer rule S16-R1-C6.
- consistent with rule S16-R1-C6, which is wider than the Validator text and binding: a stored allowance outside 1 to 100,000 reads as unreadable AND the save, activation and tick treat it as unreadable state (they refuse with `schedule_state_unreadable`); the Validator lines below are consistent with this and are extended by it.
- **Behaviour to reach.** In the no-day-row fallback, `limit` is `stored` only when it passes the owner `daily_allowance` rule (an int from 1 to 100,000, `_count(value, 1, 100_000)` in `__init__.py`). Otherwise it is `unreadable()`, and `remaining` is then `unreadable()`.
  - Do not import `__init__` from `allowance.py`: `__init__` imports `allowance` (line 15), so that import would be a cycle. Put the shared bound or predicate in `stored.py` or in a module constant. Where it goes is non-binding.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_ac14_the_allowance_fallback_reads_an_out_of_range_configuration_cap_as_unreadable`.
  - Input: `configure`, SQL `DELETE FROM scheduled_post_days`, then document `daily_allowance` set to 100001 and to `10**400`.
  - Expected: DR1 `allowance.limit` == UNREADABLE and `remaining` == UNREADABLE. Control: 100000 reads 100000.
- **Scope limits.** Keep the day-row path (E27), `admit` and `configure_day` unchanged. Keep the `enforcement` line exactly once (`tests/test_task_parity.py` 460–552).

---


### C7 — src/smi_runtime/AGENTS.md puts instance_count on health: REAL, MINOR

**CORRECTION INSTRUCTION (C7).**
- **Behaviour to reach.** Line 15 says that `health` reads stored times as text and keeps its keys. A separate read, `RuntimeStore.instance_count()`, counts every instance of the workspace, and DR3 adds that count beside the newest 20 instances.
  - Keep the substring `instance_count`, which `tests/test_discovery_docs.py:38` requires.
  - The file is protected, so the change is a PROTECTED_CHANGE that needs owner approval.
- **Failing test first.** In `tests/test_discovery_docs.py`, add `test_runtime_owner_doc_names_instance_count_as_its_own_read`.
  - Input: the text of `src/smi_runtime/AGENTS.md`.
  - Expected: it contains `RuntimeStore.instance_count()` and does not contain "`RuntimeStore.health` reads stored times as text, so a damaged value reads as unreadable instead of failing, and adds `instance_count`".
- **Scope limits.** Change docs only.

---


## Notes for the Implementor
- C1 and the checker: the Validator names the checker exemption at `tests/client/schedule-form-check.mjs` near line 99 as the place that hides the defect; fix the class (every recovery read against every event order), and make the checker check the rule instead of exempting it. Do not weaken the checker.
- C7 touches `src/smi_runtime/AGENTS.md` (a protected file): list the exact change for the sign-off pack.
