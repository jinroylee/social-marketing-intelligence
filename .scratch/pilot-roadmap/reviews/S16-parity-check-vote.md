# S16 parity check: validator vote

- role: validator
- generation: 83d1d722c3d34ec2a50ee5505532fd2f
- dispatch_id: S16-parity-check
- Step 0: `pwd` = /Users/makinarocks/smi-h2/sources/validator/83d1d722c3d34ec2a50ee5505532fd2f/tree; `git rev-parse HEAD` = 0b1e4925f3b3f6b772daab64cfce48deee7e410a; `git branch --show-current` = (empty, detached HEAD).
- Scope: `git diff b1220cd785d158629ebc7ef236ce2ce43a1cfae5 4fc773fc -- src tests docs`. Product code under review: 4fc773fc.

## Result

No BLOCKER and no MAJOR. Two MINOR findings.

| Severity | Count |
|---|---|
| BLOCKER | 0 |
| MAJOR | 0 |
| MINOR | 2 |

## Findings

### V1 (MINOR, new in S16): in the unreadable-mode state, D1 shows two activation notes that contradict each other

- Where: `src/smi_review/static/client/discovery.mjs:356-357` picks `discovery.activation.offlineNote` ("Live activation is disabled.") for each mode that is not `live`, so the D1 unreadable value also gets it. `discovery.mjs:337-338` shows `discovery.form.liveBlocksSave` ("Settings cannot be saved while live activation is active. Deactivate first.") when `allowed_actions` does not hold `configure_schedule` and the version is 1 or more. That is also true for mode `unreadable` (`schedule_reads.py:247-252`).
- Reproduction: the real `mountDiscovery` over the stub DR1 `schedule({version: 2, mode: <D1 unreadable value>, live_authority: {state: 'unreadable'}})` with `allowed_actions: ['change_activation']`. Script: `/private/tmp/claude-501/s/061469082662/scratchpad/unreadable-mode.mjs`. Output:
  - EN: mode "Stored value cannot be read"; note `[data-discovery-activation-note="offline"]` "Live activation is disabled."; save slot "Settings cannot be saved while live activation is active. Deactivate first. Your edits are kept."; the action offered is `deactivate`.
  - KO: the same contradiction ("라이브 활성화가 꺼져 있습니다." and "라이브 활성화 중에는 설정을 저장할 수 없습니다. …").
- Why it matters: one screen says that live activation is both disabled and active. The base page said "Live activation is disabled." for `{}` and `[]` (`schedule_views.py:10-12` at b1220cd7, `bool(route_authority)`), but it had no second note that contradicted it. The actions offered are correct (only DC2 `offline`, as AC4 and E24 require).
- Severity: MINOR. This state needs hand-edited stored data (E24, E87 tamper rows). The contract (AC8, P04) does not name the note for mode `unreadable`.
- Correction instruction (non-binding beyond AC8 "each shown value equals its read"): for mode `unreadable`, show neither `discovery.activation.liveNote` nor `discovery.activation.offlineNote`, and do not show `discovery.form.liveBlocksSave` (or show a catalog note for the unreadable mode in EN and KO). Regression test first in `tests/client/discovery.test.mjs`: name `unreadable mode shows no live or offline activation claim`; input: the stub DR1 above with `allowed_actions: ['change_activation']`; expected: no `[data-discovery-activation-note="offline"]` and no `[data-discovery-live-blocks-save]`, the mode value equals `discovery.value.unreadable`, the only command action is `deactivate`. Scope: `discovery.mjs` render only. No server, reducer or catalog-key removal.

### V2 (MINOR, new in S16; test only): one base assertion of `tests/test_schedule_allowance.py` lost its `/schedules` case without a DR1 replacement

- Where: base `tests/test_schedule_allowance.py:46-53` ran `assert 'Atomic new-post allowance enforcement is not installed' not in page` (and `status == 200`) for `/schedules` and for `/tasks/{id}`. At 4fc773fc (`tests/test_schedule_allowance.py:47-55`), the `/schedules` case is removed from the loop. The new DR1 line asserts only `used`, `remaining` and `counts.limit_excluded_posts`.
- Rule: the contract Risk flag for these lines maps the `/schedules` case to "DR1 `allowance.used` 1, `remaining` 0, `counts.limit_excluded_posts`; the fewer-records text moves to the D1 catalog". It names no replacement for the enforcement guard. S16-Q10 says "weaken no assertion".
- Impact: low. The removed text never existed in `src` at base (`git grep` finds it only in this test), and `tests/test_schedules.py:127` asserts DR1 `allowance.enforcement == 'atomic_unique_new_posts'`. The loop also keeps a dead branch `if path == '/schedules'` (`tests/test_schedule_allowance.py:50`).
- Correction instruction: add `assert allowance['enforcement'] == 'atomic_unique_new_posts'` after line 48 of `tests/test_schedule_allowance.py`. This is an existing-test line outside the Risk flags list, so it needs an owner decision or a QUESTION under S16-Q10b first. No product change.

## Checks with no finding

### 1. Parity (AC13, P01-P31, E61-E64)

I compared each item of `schedule_views.py` and of the two POST handlers at b1220cd7 (`app.py:196-199`, `273-274`, `403-418`) and the five fixtures with D1 (`discovery.mjs`, `catalogs.mjs` EN and KO, DR1 to DR3, DC1 to DC3):

- Headings, notes and labels: h1 or mode (P02), live and offline notes (P03, P04), independent note (P05), allowance notes (P06, P11), cadence, day boundary, fixed time zone, tick note and missed days (P07), allowance heading and fields (P09, P10, P12; the raw JSON is dropped by decision), form labels (P13), record note (P15), keyword help (P16), keyword label and rows (P17), save button (P18), tick button (P19), operator note (P20), version and last tick with "None" (P21), occurrence row with task link, status and outcome or "Pending" (P22), history (P23; versions older than the newest 20 and the raw JSON are dropped by decision).
- Empty states: P24, P25, P26 and `discovery.history.empty`.
- Recovery and errors: P08, P27 (edits kept, `loadCurrent`, `keepMine`); P28 (422 dropped by decision); P30 (CSRF header, `expected_head`); P31 (receipt, then one DR1 read).
- Error notice of the conflict fixture: the "Action needs attention" heading and the raw code `<small>` are replaced by the reason text (P08). The link "Open campaign workspace" (`/`) is still present as the `/` entries of `src/smi_review/static/client/navigation.json`.
- Mode in the save: dropped by decision (S16-Q1, P14). DC2 with confirmation replaces it.
- Stored form values in configured states: shown (`discovery.mjs:282-283`; `tests/client/discovery.test.mjs:136`).
- States: unconfigured, offline, live, no operator and conflict are covered by the five parity tests in EN and KO. Unreadable: see V1.
- Managed run `validator-20261220042745-45439`: `tests/test_discovery_parity.py` and `tests/test_discovery_retirement.py`, 11 passed. `node tools/check_client.mjs`: 1,946 keys in EN/KO, passed. `tests/client/discovery-display.test.mjs`: 8 passed.
- Not completed by me: `tests/client/discovery.test.mjs` and `schedule-form.test.mjs` did not finish within my 300 s and 600 s time limits, and I stopped them. The check record of 4fc773fc (Node 350 passed) covers them.
- One parity test for each retired page: `tests/test_discovery_parity.py` has five tests, one for each fixture state, including the error page of a refused save.

### 2. Secrecy and access

- DR1 and DR2 add no `request_id` or `request_digest` (`schedules/__init__.py` `_version`). Receipts hold no keyword text (`schedule_reads.py:183-188`).
- `route_authority` shows only for mode `live` (`authority_view`). Its `manifest_path` is a server path, but the contract puts `route_authority` in DR1 `current` and DR2, and the base page also showed it in its history JSON. Not a new exposure.
- Readiness prerequisites show environment variable names only (the existing S11 read, unchanged).
- Reads write nothing: the owner `read` is `READ ONLY` (`schedules/__init__.py:376`); `read_configuration`, `RuntimeStore.health` and `instance_count` are selects only; `scheduled_live_authority` reads the manifest file and writes nothing.
- Forbidden actions are not offered:
  - save while live: no `configure_schedule` (`schedule_reads.py:247`; `discovery.mjs:335`);
  - tick without an operator or at version 0: `tick_schedule` needs an operator and version 1 or more;
  - activation at version 0: not offered;
  - mode `unreadable`: only `change_activation`, and the screen offers only `deactivate`.
  - The server refuses each of these on its own (AC4).
- Owner DDL (`src/smi_tasks/schedules/schema.sql`): two nullable columns (`ADD COLUMN IF NOT EXISTS`) and the partial unique index `keyword_schedule_configuration_request ON (workspace_id, request_id) WHERE request_id IS NOT NULL`. This matches AC5. No new table.

### 3. Existing tests

Only four pre-S16 test files changed, and no test file was deleted (`git diff --name-status`). I checked each changed line:

- `tests/test_decisions_commands.py:405-406, 416-417`: `S16_ROUTES` added to the count and the union, as the Risk flag says. Lines 418-419 are unchanged.
- `tests/test_schedules.py:104-147`: each page-text, form-POST and status assertion maps to the DR1 field, DC1, DC3, 400 or 503 that the Risk flag names. The owner assertions (`owner.read(...)['version'] == 0`, `tasks.list(HUMAN) == []`, the task count, `schedule-offline-v1`) stay.
- `tests/test_live_schedules.py:68-100`: as the Risk flag says. `requests == []` and the task count stay.
- `tests/test_schedule_allowance.py:39-49` (see V2), `340-341` (import only, S16-Q10 and gatefix 4c), `356-359` (`used` 0 and `remaining` 1 in DR1): as the Risk flag says.
