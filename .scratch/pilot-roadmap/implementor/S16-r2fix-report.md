# S16-r2fix report (round 2 corrections)

Inputs: `reviews/S16-r2/accepted.md` (C1 BLOCKER, C2 and C3 MAJOR; C4 to C8 are known issues and are not touched). Step-back note: `.scratch/pilot-roadmap/implementor/S16-stepback.md` (commit `84f21fd1`, before the first fix).

## Commits

| Finding | Test commit | Fix commit |
|---|---|---|
| C1 | `59bab723` | `6cb903ba` |
| C2 | `6ac496ff` | `3b5a1eab` |
| C3 | `dd9cf6d8` | `4fc773fc` |

Final code head: `4fc773fc`.

## C1: decoder depth

Root cause: `marked_loads` turned a decoder refusal into one `DAMAGED` value for the whole stored text. The C decoder refuses at about 9,938 levels on 3.12.12 and 3.13.9 and at about 57,745 on 3.14.9 (bisected; `sys.setrecursionlimit` does not change it). So a field nested 10,000 deep made the whole document unreadable on 3.12 and 3.13 and only the field on 3.14.

Fix: `stored.bounded_loads` (the one decoder of stored schedule jsonb). An iterative scan changes each container that opens deeper than `DECODE_DEPTH` (`2 * MAX_DEPTH` = 64) into `NaN`, and then `marked_loads` decodes the text (`NaN` is `DAMAGED`). Each reader applies `stored.bounded` to a stored value or to one field of it, so a container below depth 64 was already unreadable: the result of every depth that decoded before is unchanged. `marked_loads`, `document_view`, `document_readable` and `stored.bounded` stay the single predicates.

Instances (every decode of the schedule tables):
- The five cursors with `set_json_loads`: `_command`, `read`, `read_configuration` and `read_occurrence` in `__init__.py`; `ScheduledPostAllowance.read` in `allowance.py`.
- The two direct decodes of `tick` (`document`, `route_authority`).
- Kept, with their recorded reasons: the two plain loads `require_occurrence` and `ScheduledPostAllowance.admit` (the `EXEMPT` list of the structural test).

Tests:
- `field_cases()`: the depths 10,000 and 16,000 of each `DOCUMENT_KEYS` member now expect only that field unreadable; the `'whole'` branch is removed (the oversized whole-document rows stay in their own test). PostgreSQL refuses jsonb deeper than about 16,371 levels at the default `max_stack_depth` (probed), so 16,000 is the deepest stored row.
- Pure loader test: depths 65, 10,000, 100,000 and 400,000 (above the 3.14 limit) damage only the deep field; strings with brackets and escapes stay; depth 64 stays intact; bytes input; the number rule of `marked_loads` stays; scan time for 400,000 is less than four times the time for 200,000.
- Structural: the scan requires `bounded_loads` at each cursor; at `59bab723` it finds the six cursor executes of `__init__.py` and the one of `allowance.py`. No module of the package other than `stored.py` names `marked_loads`.

Failing then passing (managed wrapper, `tests/test_discovery_damage.py`):
- Before the fix, 3.12.12: `1 failed, 11 passed`; 10 collected cases (5 fields × depths 10,000 and 16,000) with `KeyError` (the whole document was unreadable).
- Before the fix, 3.14.9: the changed test passes (3.14 decodes 16,000).
- After the fix: 3.12.12 `15 passed` (run `implementor-20261220012131-21334`), 3.14.9 `15 passed` (run `implementor-20261220012205-22701`), 3.13.9 `15 passed` (run `implementor-20261220012238-23077`). The 3.13 and 3.14 runs use separate environments under the scratchpad (`UV_PROJECT_ENVIRONMENT`, `uv run --locked --python`).
- The reviewer depth probe (`verify-depth-oracle.py`, with `bounded_loads` in place of `marked_loads`) gives `field_unreadable=True other_fields_preserved=True` for each field on 3.12.12, 3.13.9 and 3.14.9.
- Schedule test files on 3.12 after the fix (damage, docs, owner, API, parity, rows, live schedules, allowance, schedules): 260 passed.

Docs: `docs/local-review.md` (same result at any depth on each supported Python version), `src/smi_tasks/schedules/AGENTS.md` (the loader rule), the contract row E24.

## C2 and C3: one class in the form reducer

Root cause: the reducer inferred a user action from text. `resend` compared the form document with the retained payload (C2), and `apply()` took a read when `edited` equalled the old stored document (C3).

### C2

Fix: `command(..., resend = true)` for the `resend` event: it sends the command of `uncertain` with its request ID and body without a document comparison and keeps the edits. A `save` event while a result is not known still resends only the same document (E108). The R9 gate and the guard on a pending recovery read stay.

Instances: `save`, `activate`, `deactivate` and `tick` (only `save` had the document comparison); the edit before and after the unknown result.

Tests: `R3, E108: an explicit resend after an edit sends the retained command and keeps the edit` (both orders, then the receipt and the read: dirty, cap 55, base 2); every command kind; R9 with a live read. Checker: the positive R3 oracle; mutation "the resend is inert".

Failing then passing: before the fix 4 failed (the 3 C2 tests and the default-budget checker; depth 6 path `save > editDifferent > lostRequest > resend`), 52 passed. After the fix 56 passed, default budget 1,573,463 states, no broken rule. The reviewer probe `verify-explicit-resend.mjs` now shows the resend command `r1` with cap 50 and `editedCap` 55.

### C3

Fix: the state fact `edited_since_send` (null outside a command; false at the send of a new command; true after an edit, an added row or a removed row while the command is in flight, unknown or between its receipt and the first applied DR1 read). An exact resend keeps it; a refusal, a conflict and the first read applied with no command in flight or unknown end it. While it is true, `apply()` replaces the edits only when they equal the document of the read. The rule applies to every command kind (the optional part of the instruction), because one fact is simpler than a fact per kind.

Instances: `timezone`, `daily_at`, `lookback_days`, `daily_allowance`, keyword `key`, `query` and `subject_ids`, a removed row and an added row; the `accepted` and `duplicate` receipts; a timer read while the save is in flight.

Tests: `E75, R7: an edit back to the stored value during a save stays after the next DR1 read` (accepted, duplicate); the in-flight read case (base stays 1 before the receipt); `REVERT_ROWS` (9 rows); a control (an edit equal to the saved version is clean, and a later read takes a newer version). Checker: the model fact `phase` from the events (not from the reducer field), the R7 oracle at each applied read, and the mutation "a read forgets the edit made after the send".

Failing then passing: before the fix 13 failed (12 C3 tests and the default-budget checker; depth 6 path `save > editEqual > timerRead > bSaveDifferent > serve > loaded`), 57 passed. After the fix 70 passed; default budget 2,052,837 states, E90 budget 88,053 states, C1 budget 1,233 states, no broken rule; each of the 16 mutations fails the checker. The reviewer probes `revert-during-save.mjs` (every field, both receipts, the timer case) and `screen-probes.mjs` (the real `mountDiscovery` screen: "after receipt and DR1" value 50) now keep the edit.

Docs: `docs/local-review.md` (the resend sentence and the edit-during-a-command bullet), `src/smi_review/static/client/AGENTS.md` (`resend`, `edited_since_send`).

## Checks

| Check | Result |
|---|---|
| Full serial managed pytest at `4fc773fc` | 6,823 passed, 0 failed, 1 warning (unknown config option `cache_dir`), 1:58:51 (run `implementor-20261220022006-93702`) |
| Node stage (`node --test tests/client/*.test.mjs`) at `4fc773fc` | 350 passed, 0 failed |
| ruff (changed Python files) | pass |
| mypy (`__init__.py`, `allowance.py`, `stored.py`) | no issues |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py`, `node tools/check_client.mjs` | pass (1,946 keys) |

## Guard and record

Recorder at `4fc773fc` (`check_record.py --base b1220cd785d158629ebc7ef236ce2ce43a1cfae5 --label S16-r2fix`, managed run `implementor-20261220041910-28885`): exit 1 at the guard (`valid: true`, `source_unchanged: true`).

Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4fc773fc53c2-1797707952924299000-831dfb55d2864bd1b5ddb787ed097277.json`.

Diagnostics (only the expected set):
- PROTECTED_CHANGE 7: `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_runtime/AGENTS.md`, `src/smi_tasks/schedules/AGENTS.md`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml`.
- TEST_CHANGE 5 and ASSERTION_CHANGE 24: the S16-Q10 list in `tests/test_decisions_commands.py`, `tests/test_live_schedules.py`, `tests/test_schedule_allowance.py` and `tests/test_schedules.py`.

## Scope

- Changed product files: `src/smi_tasks/schedules/stored.py`, `__init__.py`, `allowance.py`; `src/smi_review/static/client/schedule-form.mjs`.
- Changed test files (all new in S16): `tests/test_discovery_damage.py`, `tests/client/schedule-form.test.mjs`, `tests/client/schedule-form-check.mjs`.
- Docs: `docs/local-review.md`; protected instruction files `src/smi_tasks/schedules/AGENTS.md` and `src/smi_review/static/client/AGENTS.md` (already in the S16 protected list); the contract row E24.
- No existing-test edit outside the S16 files. The S16-Q10 lines and the line 340–341 import are unchanged. C4 to C8 are not touched.

## Lessons applied

- IMPLEM-001: every reviewer reproduction of C1 to C3 was run again on the fixed code.
- IMPLEM-004: the scan is iterative; a doubled depth stays in linear time.
- IMPLEM-011: step-back note first; the user action is a state fact, and the checker models it from events.
- IMPLEM-014: docs and AGENTS.md change in each fix commit.
- IMPLEM-015: depth 64 against 65, and the stored depth near the PostgreSQL limit.
- IMPLEM-017: one failing mutation for each new oracle; the default budget holds every event of the class.
- IMPLEM-022: expected values are literals; the scan mutation uses the code at `59bab723`.
