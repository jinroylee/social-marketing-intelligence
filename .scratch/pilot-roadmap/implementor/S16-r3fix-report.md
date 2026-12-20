# S16-r3fix report (round 3 corrections)

Inputs: `reviews/S16-r3/accepted.md` (C1 MAJOR, a partial correction of S16-R2-C3; C6 MAJOR). C2, C3, C4, C7 and C8 are known issues and are not touched. Step-back note: the section "Round 3" of `.scratch/pilot-roadmap/implementor/S16-stepback.md` (commit `7042a239`, before the first fix).

## Commits

| Finding | Test commits | Fix commit |
|---|---|---|
| C1 | `3bf1b87e`, `cd1fff3c` (and `2e0c487b`, checker memory) | `dc14cae7` |
| C6 | `e73223ec` | `5dff5ab3` |

Final code head: `5dff5ab3`. Final test head: `2e0c487b`.

C1 has two test commits. The checker run of the default budget on the first fix found one more instance of the class (a recovery read below a receipt version, below). Its failing tests went into `cd1fff3c` before the fix commit.

## C1: the end of the fact "edited since the send" and the base after a receipt

Root cause: the fact had the wrong end points. `send` wrote `false` at each new command, so a command sent after a receipt deleted the fact before the read of the receipt. `apply()` ended the fact at the first applied read with no command open, also when that read started before the receipt. Such a read also moved `base_version` back below the receipt version. The checker model copied these end points from the reducer, so its default budget passed.

Fix (`schedule-form.mjs`):
- `send` writes `false` only when the fact is null (`??=`). Another command and an exact resend keep the fact. The `resend` parameter of `send` is removed, because the rule no longer needs it.
- New state `receipt` (`{seq, version}` or null): the sequence number of the DR1 read that the last `accepted` or `duplicate` receipt starts, and the highest receipt version (a tick receipt with no version keeps the earlier version).
- `apply()` ends the fact and `receipt` only at an applied read with `seq >= receipt.seq` (or with no receipt) while no command is in flight or uncertain.
- R6: `apply()` rejects a read whose version is below `receipt.version` as an older read. Such a read changes no field, so the base stays at the receipt version.
- `conflict` and `refused` end the fact only while no receipt read is open. With no receipt they end it as before (the instruction leaves that case to the lead).
- A recovery read (`loadCurrent`, `keepMine`) whose newest applied read is still below the receipt version counts as a failed read: the conflict and its actions stay (R5), and no save goes at the older base.

Checker (`schedule-form-check.mjs`):
- The model fact `phase` follows the R7 text, from the events:
  - It starts at a command send when no phase is open.
  - An edit, an added row or a removed row sets `edited`.
  - A receipt records the sequence number of its read and its version.
  - It ends at a conflict or a refusal with no receipt read open, and at an applied read with `seq >= receipt.seq` while no command is open.
- New oracles:
  - "R6, R7: a DR1 read set the base below the receipt version".
  - "R5, R6: a recovery below the receipt version did not count as a failed read".
  - A read below the receipt version is an older read, so the S16-R1-C1 twin check also covers it.
- Alphabet: `addKeyword` and `removeKeyword` (budget `row` 1). The default depth 8 and the counts of the other events stay.
- State store: the queue holds each state as an exact copy of its compressed bytes outside the JavaScript heap, a budget is a short string, and a path step is two numbers. Without this, the default budget ran out of the 4 GB Node heap. The state counts are equal at depth 5 (31,981 and 52,533 states before and after the change).
- `2e0c487b`: the output of `deflateRawSync` is a view of a 16 KiB chunk, so each stored state kept 16 KiB. Measured at depth 6 (268,499 states): peak resident memory 1,755 MB before the copy and 455 MB after it. The Node stage before this commit had a peak resident memory of 17.3 GB.

Instances found by the class checks:
- A: an edit after the receipt, then `tick`, `activate`, `deactivate` or `save` before the post-receipt read.
- A after `readFailed` of the post-receipt read, then a tick, its receipt and its read.
- A with a `conflict` or a `refused` of the second command.
- B: a read that started before the receipt arrives after it (`accepted`, `duplicate`, and an exact resend after `uncertain`). The base does not go back from 2 to 1.
- Found by the default-budget checker on the first fix: a `keepMine` or `loadCurrent` read that started before a tick receipt, with tab B activation between. The base went below the receipt version (path `save > bSaveEqual > apply > conflict > tick > keepMine > serve > bActivate > apply > accepted > loaded`).
- Every document field: the S16-R2-C3 `REVERT_ROWS` tests (9 rows) pass, and the checker now has the row events.

Tests (`tests/client/schedule-form.test.mjs`):
- `R7, S16-R2-C3: an edit after the receipt stays when another command starts before the post-receipt read`: `tick`, `activate`, `deactivate`, `save`.
- `R7, S16-R2-C3: a conflict / a refusal of the second command does not end the edit fact of the first receipt`.
- `R7, S16-R2-C3: after a failed post-receipt read, an edit stays through the next command, its receipt and its read`.
- `R7, R6: a read that started before the receipt neither ends the edit fact nor lowers the base`: accepted, duplicate, exact resend after an unknown result.
- `R5, R6: a keepMine / loadCurrent read below the version of a later receipt counts as a failed read (S16-R3-C1)`.
- Mutations:
  - "send resets the fact": the checker fails with R7.
  - "a stale read ends the fact or lowers the base": the checker fails with R6.
  - "a recovery read ignores the receipt version": the checker fails with R6. Its budget is the events of the path, and the fixed reducer passes that budget.

Failing then passing:
- At `3bf1b87e` (head reducer): `tests 12, pass 1, fail 11` for the new tests; each of the 10 behaviour tests failed, and the mutation "send resets the fact" found R6 first.
- At `cd1fff3c` with the head reducer: `tests 82, pass 68, fail 14` (all three full checker runs skipped).
- After `dc14cae7`: `tests 82, pass 82` (the same skip). The three full checker runs are in the Node stage below.
- Default budget, final checker, head reducer (`dc14cae7^` reducer with the `cd1fff3c` checker plus the recovery oracle): 6,989,994 states, 2,181 s.
  - Instance A: "R7: a DR1 read replaced an edit made after the send" at depth 6: `editDifferent > save > editEqual > apply > accepted > save > serve > loaded`.
  - Instance B: "R6: an older DR1 result replaced a newer one": `save > timerRead > serve > apply > accepted > loaded` (the read that started before the receipt).
- Default budget on the first fix (before the recovery rule): 5,853,016 states, 1,915 s, default heap; only the recovery path above broke a rule.

Reviewer reproductions run again on the fixed reducer (IMPLEM-001):
- `probe-r7-stale-read.mjs` (L1): accepted and duplicate end at cap 50, dirty, base 2. The read at seq 1 (v1) changes nothing.
- `p1-stale-read-after-receipt.mjs` (L2): `FINAL edited.daily_allowance = 50 dirty = true`.
- `c2c3_probe.mjs` (verify-r2):
  - Instance A with `tick`, `activate`, `deactivate` and `save`, and after `readFailed`: cap 50, dirty, base 2.
  - Instance B: base stays 2, the final value is cap 50, dirty.
  - The C2 resend rows stay OK.
  - The conflict and refusal case with no receipt (left to the lead) is unchanged.

Docs: `docs/local-review.md` (the edit-during-a-command bullet), `src/smi_review/static/client/AGENTS.md` (`edited_since_send`, `receipt`, the checker facts and the alphabet).

Scope note: the instruction said "keep the event alphabet" and "change only `send`, `apply` and the `accepted`/`duplicate` branch". The request of the dispatch said "add the missing events to the alphabet and keep the default budget": I added `addKeyword` and `removeKeyword` and kept the depth and the other counts. The reducer change also touches the `conflict` and `refused` branches (end of the fact while a receipt read is open) and `resolveRead` (a recovery below the receipt version). The binding rules 2 and 5 need these changes. `release` (E90), the R3 resend and the E74, E75, E77 and E107 tests are unchanged and pass.

## C6: route authority keys that the D1 display schema lacked

Root cause: the display schema `ROUTE_AUTHORITY` listed the keys of one route configuration. The owner writes two more keys when a policy is configured (`OfflineRoute.discovery_configuration`: `supplementation_policy`, `discovery_policy`). `createDisplay` shows only schema keys, so the screen dropped them with no marker.

Fix (`catalogs.mjs`):
- `ROUTE_AUTHORITY` (DR2 `route_authority` and DR1 `current.route_authority`) gets:
  - `supplementation_policy`: `version`, `field`, `route`, `max_capture_age_seconds`, `expected_information_value`, `minimum_information_value`.
  - `discovery_policy`: `max_capture_age_seconds`, `processing_revision`.
- Two finite code maps with the unknown fallback:
  - `DISCOVERY_SUPPLEMENTATION_FIELD_TEXT` (`nickname`).
  - `DISCOVERY_SUPPLEMENTATION_ROUTE_TEXT` (`brightdata-tiktok-profile`).
  - Both are in `DISCOVERY_MAP_PREFIXES`.
- Seven `discovery.field.*` labels and the two map texts in EN and KO. The KO terms are the same as the S14 research labels.

Instances found by the class check: `git grep` of the producer (`src/smi_tasks/contracts.py`, `discovery_configuration` and `discovery_authority`) gives the keys `route`, `route_version`, `manifest_hash`, `manifest_path`, `limits`, `discovery_context`, `discovery_policy`, `supplementation_policy`, `capability` and `selection_policy`. Only `supplementation_policy` (real, through `[offline.supplementation]`) and `discovery_policy` (synthetic: `settings.py` never sets it) were missing. The nested keys of `limits` (`RunLimits`), `capability`, `selection_policy` and `discovery_context` were already in the schema.

Tests:
- `tests/test_discovery_display.py::test_s16_r3_c6_every_key_of_a_recorded_live_route_authority_shows_as_a_labelled_field`:
  - The route has every optional policy (supplementation, discovery, selection). DC2 `live` runs on PostgreSQL, then DR1 and DR2.
  - The recorded authority keys equal `route.discovery_authority()` (10 keys).
  - The key tree of the producer has no path that the schema of DR2 or of DR1 `current` lacks.
  - The schema keys of the two policies equal the dataclass fields.
  - The EN and KO texts hold the labelled policy fields, with no code token and no unknown or unreadable value.
- `owner_sets()` has the two new maps (E41). `tests/client/discovery-display-values.mjs` reports the schema key tree. `CODE_LEAVES` of `tests/client/discovery-display.test.mjs` has the four new code leaves.

Failing then passing:
- At `e73223ec` (head catalogs): pytest `2 failed, 4 passed` (`_missing(...) == []` fails with `discovery_policy`, `supplementation_policy`; E41 lacks the two maps), run `implementor-20261220063208-56538`. Node: `E41: the schema has leaves ...` failed, `pass 7, fail 1`.
- After `5dff5ab3`: pytest `6 passed` (run `implementor-20261220060236-22364`, on the same code before the commit). Node display and screen tests: `pass 34, fail 0`. `node tools/check_client.mjs`: 1,955 keys.

Docs: `docs/local-review.md` (the route authority sentence after the parity paragraph), `src/smi_review/static/client/AGENTS.md` (`ROUTE_AUTHORITY` and the key-tree test).

Known limit (not changed): the display engine labels by key name. So `version` inside the supplementation policy shows the label of `version` ("Configuration version"), as `selection_policy.version` already does.

## Checks

| Check | Result |
|---|---|
| Full serial managed pytest at `2e0c487b` | 6,822 passed, 2 failed, 1 error, 9,226 s (run `implementor-20261220072745-21916`). The failures are not in S16 code. `test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts` got HTTP 503 and its teardown got `psycopg.OperationalError: … server closed the connection unexpectedly` (port 6543). `test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart` had a tick race after SIGSTOP (`last_tick_at` of the third instance was None). No file that this dispatch changed is used by these tests. A managed run of only these two tests at the same head gave 2 passed in 289 s (run `implementor-20261220100203-94910`). Both passed in the S16-r2fix full run |
| Node stage (`node --test tests/client/*.test.mjs`) at `2e0c487b` | 365 passed, 0 failed, 2,082 s, peak resident memory 4.69 GB. Default budget 5,853,016 states, E90 711,949, S16-R1-C1 5,567, each with no broken rule |
| ruff (`src tests tools`, the scope of the shared check) | pass |
| mypy (`tests/test_discovery_display.py`, the one changed Python file) | 4 errors; the same 4 are in the file at `3bf1b87e` (typing of `ast` nodes and of a `re` match), none on a changed line |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |

## Guard and record

- Recorder run `implementor-20261220100659-759` at `2e0c487b` (`--base b1220cd785d158629ebc7ef236ce2ce43a1cfae5 --label S16-r3fix`): exit 1 at the guard, `valid: true`, `source_unchanged: true`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2e0c487b13ee-1797728822737245000-d9527cb8731e4fdd9c900e47e576b0a2.json`.
- Diagnostics (only the expected ones):
  - PROTECTED_CHANGE 7: `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_runtime/AGENTS.md`, `src/smi_tasks/schedules/AGENTS.md`, `tools/docs_freshness_allowlist.toml` and `tools/registry_literal_exceptions.toml`.
  - TEST_CHANGE 5 and ASSERTION_CHANGE 24, all in the S16-Q10 list (`test_decisions_commands.py`, `test_live_schedules.py`, `test_schedule_allowance.py` and `test_schedules.py`).

## Scope

- Product files: `src/smi_review/static/client/schedule-form.mjs`, `src/smi_review/static/client/catalogs.mjs`. No server or owner change.
- Test files (all S16 files): `tests/client/schedule-form-check.mjs`, `tests/client/schedule-form.test.mjs`, `tests/client/discovery-display.test.mjs`, `tests/client/discovery-display-values.mjs`, `tests/test_discovery_display.py`.
- Docs: `docs/local-review.md`; the protected instruction file `src/smi_review/static/client/AGENTS.md` (already in the S16 protected list).
- No existing-test edit outside the S16 files. The S16-Q10 lines and the line 340–341 import are unchanged.

## Lessons applied

- IMPLEM-001: every C1 reproduction of the reviewers was run again on the fixed reducer.
- IMPLEM-011: the step-back section came first. The end points of the fact come from R7 in the reducer and in the model, and the checker was run at the default budget before the fix commit.
- IMPLEM-014: the docs and AGENTS.md sentences changed in each fix commit.
- IMPLEM-017: each new oracle has one mutation that the checker fails on. The default budget holds every edit event that can follow a receipt.
- IMPLEM-022: the expected texts and key lists are literals; the owner keys come from real owner output (`discovery_authority()` and the dataclass fields).
- IMPLEM-023: DR1 `current` and DR2 use one schema (`ROUTE_AUTHORITY`), and the test checks both.
