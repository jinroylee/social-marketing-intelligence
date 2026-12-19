# S16-r1fix report (correction round 1)

Start: fast-forward to `dd67d873` (coord/pilot-roadmap). Final code head of the full run: `7ecf4df3`. Recorded head: `d315d9f9` (one test-only commit after the full run; see "Guard"). Ticket base for the guard: `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`.

## Per finding

### C1: recovery reads bypass the older-read guard (BLOCKER)

- Test commit `ba27576f`, fix commit `6124db33`.
- Before the fix:
  - The Validator row `R1, R6, R9: an older recovery read never replaces the newest applied read` failed.
  - 4 of the 16 table rows failed (keepMine and loadCurrent, newer read first, all and live actions).
  - The recovery budget (depth 8) found 26 states with "R1: a value of a rejected older DR1 read reached the form". Shortest path: `save > bSaveEqual > apply > conflict > keepMine > timerRead > serve > serve > loaded > loaded`.
- After the fix: all of these pass.
  - The recovery budget explores 1,210 states with no broken rule.
  - The default budget (E79) explores 1,573,463 states with no broken rule.
  - The two new mutations (load current takes the rejected read; keep mine saves at the rejected read) are each found.
- Fix: `resolveRead` resolves load current and keep mine against `next.stored` and `next.allowed`, the newest applied read (option A). When keep mine cannot send, the save conflict stays with `keep: true` and the live block shows, and `release` ends it.
- Instances found by the class check (plan notes 8.1): `loadCurrent` (document and base) and `keepMine` (head, actions, conflict version). `reload` and `check` take no value from the read; the table proves both.
- Checker: the exemption at the older-read rule is removed. A new rule sends each rejected read again with other values and requires the same result. R5 (keep-mine head) and R9 (actions) use the newest applied read, and a new R4 rule requires that load current takes the newest applied read.
- Reviewer probes rerun on the fixed reducer (copies with the import path of this worktree):
  - `L1-reducer-probe`: load current base 4; keep mine sends nothing and keeps the conflict.
  - `L2-reducer`: keep mine saves at head 4; after a newer live read, it sends nothing.
  - `L3-recovery-order`: load current base 3; keep mine (live) sends nothing.

### C2: an oversized current document is executable (BLOCKER, rule S16-R1-C2)

- Test commit `2a3ad317`, fix commit `501f7c2d`.
- Before the fix: `test_e12_an_owner_valid_document_above_the_bound_refuses_every_command` failed, because DC1 saved over the 929,856-byte E12 document.
- After the fix: it passes for the E12 document and for an exact 262,145-byte document (IMPLEM-015). The control, an exact 262,144-byte document, reads and reaches the next rule (`schedule_activation_unchanged`).
- Fix: `document_readable` also returns False above `DOCUMENT_BYTES`. The measure runs after `_validate`, so it never encodes a damaged value.
- Instances (all callers of `document_readable`):
  - `_command` (DC1, DC2 both directions) and `tick` (DC3, runtime): now refuse.
  - `document_view`: measures before it calls the predicate; no change.
- The fix commit also changed the test reset to one `TRUNCATE` (a foreign-key order error in the test setup).

### C3: a malformed route authority object reads raw (rule S16-R1-C3)

- Test commit `9a11527e`, fix commit `281ad55d`.
- Before the fix: 16 of 16 cases failed (4 objects × DR1, DR2, owner read and owner DR2).
- After the fix: all pass. 167 tests of the damage, owner and API files pass.
- Fix: `authority_view` shows a value only when `configuration_mode` is `live`.
- Instances: `{}`, `{"route": ""}`, an object without `route`, `{"route": 5}`. The one caller is `_version` (DR1, DR2, owner reads). `_live_authority` reads only mode `live` and `live_activation` reads the raw row, so neither changes.

### C4: tick on a head with no version row (rule S16-R1-C4)

- Test commit `e770219e`, fix commit `906af0eb`.
- Before the fix: DC3 answered 503 `unavailable`.
- After the fix: DC3 answers 409 `schedule_state_unreadable`, and both owner tick modes raise it, with no row written (heads 2 and 123).
- Fix: `tick` raises inside the lock, before `configure_day` and the `last_tick_at` update.
- Instances (all callers of `tick`): DC3 and the runtime (`smi_runtime` maps the code since the gatefix). `_command` already had the guard.

### C5: DC3 duplicate claim in the docs

- Test commit `5cb83e3b`, fix commit `05637346`.
- Before the fix: the DC3 row said "`acknowledged` or `duplicate`".
- After the fix:
  - The DC3 row lists only `acknowledged`.
  - The replay sentence names DC1 and DC2.
  - A new sentence says that DC3 requires its `request_id`, does not store it, and that a retry is idempotent by day and keyword.
- The fix commit also changed my own new test so that it searches for the replay sentence without its first word.
- Instances: a grep of every document and AGENTS.md found only the two in `docs/local-review.md` (other "replay" hits are about missed days).

### C6: allowance fallback above 100,000 (rule S16-R1-C6)

- Test commit `968ca925`, fix commit `5833ba8b`.
- Before the fix: 100,001 read as the limit.
- After the fix:
  - 100,001, 10**400 and 0 read as unreadable in `limit` and `remaining` (DR1 and the owner read).
  - Every command refuses with `schedule_state_unreadable`.
  - The controls 100,000 and 1 read as stored.
- Fix: one rule `stored.allowance_valid` (1 to 100,000), used by `field_valid` and the fallback (IMPLEM-023). There is no import cycle.
- Instances (every reader of a stored daily allowance):
  - The fallback: fixed.
  - `field_valid`: same rule.
  - `configure_day`: runs only after `document_readable`.
  - The day-row `allowance_limit` (E27): unchanged.
  - `admit` (known limit) and the DC1 parser (a fresh body).
- `tests/test_task_parity.py` passes: the `enforcement` line stays once.

### C7: runtime owner instruction for `instance_count`

- Test commit `8043c40d`, fix commit `7ecf4df3`.
- Before the fix: the file said that `health` adds `instance_count`.
- After the fix: `health` keeps its keys, and `RuntimeStore.instance_count()` is the separate read.
- Instances: only `src/smi_runtime/AGENTS.md` (and its `CLAUDE.md` symlink). The DR3 row of `docs/local-review.md` is correct.
- Protected file: the exact change for the sign-off pack is line 15. Old text: "…and adds `instance_count` (every instance of the workspace) beside the newest 20 instances." New text: "…and keeps its keys (`instances`, `maintenance`, `next_due`). A separate read, `RuntimeStore.instance_count()`, counts every instance of the workspace; DR3 adds that count as `instance_count` beside the newest 20 instances."

## Files

- Code: `src/smi_review/static/client/schedule-form.mjs`, `src/smi_tasks/schedules/__init__.py`, `allowance.py`, `stored.py`.
- Tests (all are S16 files, new at the ticket base): `tests/client/schedule-form-check.mjs`, `tests/client/schedule-form.test.mjs`, `tests/test_discovery_damage.py`, `tests/test_discovery_docs.py`.
- Docs:
  - `docs/local-review.md`.
  - Protected instruction files: `src/smi_review/static/client/AGENTS.md`, `src/smi_tasks/schedules/AGENTS.md`, `src/smi_runtime/AGENTS.md`.
- Scratch: `.scratch/pilot-roadmap/contracts/S16-contract.md` (the AC4 and AC14 rules, rows E12, E24 and E87, the unreadable-value definition), the plan notes (section 8), this report, the summary.
- No other existing-test edit. The S16-Q10 lines and the line 340–341 import are unchanged.

## Guard and record

- Recorder at the final code head `7ecf4df3` (record `7ecf4df3194b-1797693345793679000-8dfaba79637a4c7e93feb18496fcf9d4.json`):
  - The guard also reported 2 BROAD_EXCEPT_ADDED. They are the `except BaseException` collect-then-fail loops of my gatefix test file.
  - Commit `d315d9f9` replaces them with the closed tuple `CASE_FAILURES`. The assertions are unchanged, and the damage file passes (12 passed).
- Final record at `d315d9f9`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/d315d9f96783-1797693450336046000-559f613a725449ef9cbb2e171f6c87f7.json`.
  - Label S16-r1fix, exit code 1, CHECK_FAILED at the guard, `valid` true.
  - Diagnostics: PROTECTED_CHANGE 7 (five AGENTS.md files and the two `tools/*.toml` files), ASSERTION_CHANGE 24 and TEST_CHANGE 5. The test diagnostics are all in the four S16-Q10 files: `test_schedules.py` 13, `test_live_schedules.py` 9, `test_schedule_allowance.py` 4, `test_decisions_commands.py` 3.

## Checks

| Check | Result |
|---|---|
| Full serial managed pytest at `7ecf4df3` (run `implementor-20261219221942-1163`) | 6,820 passed, 0 failed (1:55:47) |
| Node stage at `6124db33` (no client file changed after it) | 331 passed, 0 failed |
| `tests/test_discovery_damage.py` at `d315d9f9` | 12 passed |
| ruff (changed Python files) | pass |
| mypy (`__init__.py`, `allowance.py`, `stored.py`) | no issues |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py`, `node tools/check_client.mjs` | pass |

## Lessons applied

- IMPLEM-001: the reviewer reducer probes were rerun, and each refusal added inside the shared owner lists its callers.
- IMPLEM-011: step-back note 8.1; the checker change came first.
- IMPLEM-014: docs and AGENTS.md change in each fix commit.
- IMPLEM-015: 262,145 and 100,001 are each one above the bound.
- IMPLEM-017: one failing mutation for each new checker rule.
- IMPLEM-019: the sibling paths, which are every command and both tick modes.
- IMPLEM-022: the expected values are literals, and the encoded size is restated independently.
- IMPLEM-023: one predicate each, `configuration_mode` for the authority view and `allowance_valid` for the allowance.
