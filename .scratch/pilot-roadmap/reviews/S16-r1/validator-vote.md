# S16 review round 1: Validator vote (blind third voter)

role: validator · generation: fec4a1f95a1b4c2ab500afd500960f9a · dispatch_id: S16-r1-validate

## Activation

```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/fec4a1f95a1b4c2ab500afd500960f9a/tree
$ git rev-parse HEAD
b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d
$ git branch --show-current
(empty output: detached HEAD)
```

HEAD equals the pinned SHA. The product files equal `7b91a852`.

## How I reproduced

- **C1:** my own Node probe, which imports the real `schedule-form.mjs` reducer: `node /private/tmp/claude-501/s/359560652920/scratchpad/s16/c1-probe.mjs` (exit 0).
- **C2 to C7:** my own pytest probe `/private/tmp/claude-501/s/359560652920/scratchpad/s16/test_validator_probe.py`. It uses the public owners, the real `ReviewApp` API router and real PostgreSQL. I ran it once through the managed wrapper:
  `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed validator -- uv run --locked python -B -m pytest -p no:cacheprovider -p conftest -c pyproject.toml -q -s <probe>`
  - Managed run: `validator-20261219220047-74166`.
  - Result: `6 passed, 1 warning in 3.55s`.
- I did not rerun the full suite. I did not open any hunter probe script or log.

---

## C1: recovery reads (loadCurrent, keepMine) bypass the older-read guard. Vote: REAL, BLOCKER

**Evidence.** The code path is `schedule-form.mjs`:
- `resolveRead` lines 238–261 calls `apply(next, event.seq, read)` and ignores its `false` result.
- `loadCurrent` then copies the rejected read into `edited` and `base_version` (lines 240–244).
- `keepMine` takes `allowed_actions` and `version` from the rejected read and sends DC1 (lines 250–261).
- `startRead(…, null)` (the freshness read, `discovery.mjs:644`) leaves `waiting` unchanged, so a recovery read (`discovery.mjs:158`) and a timer read are in flight together.

My probe ran this sequence:
1. A dirty form (cap 55, base 1) gets a save conflict at v2.
2. The user chooses the recovery action, which starts read seq 1.
3. The timer starts read seq 2.
4. The seq 2 read (v3, live, no `configure_schedule`) is applied first.
5. The seq 1 read (v2) arrives last.

```
{"choice":"loadCurrent","recoverySeq":1,"timerSeq":2,"before":{"stored":3,"base":1,"edited":55,"last_read_seq":2,"dirty":true,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"save","current_version":2,"read":"pending"}},"after":{"stored":3,"base":2,"edited":60,"last_read_seq":2,"dirty":false,"allowed":["change_activation","tick_schedule"],"conflict":null},"effects":[]}
{"choice":"keepMine",...,"after":{"stored":3,"base":2,"edited":55,"last_read_seq":2,"dirty":true,"allowed":["change_activation","tick_schedule"],"conflict":null},"effects":[{"kind":"command","command":"save","requestId":"r2","body":{"request_id":"r2","expected_head":2,"payload":{...,"daily_allowance":55,...}}}]}
```

**What fails.** The keepMine path sends DC1 although the newest applied `allowed` lacks `configure_schedule`. The loadCurrent path moves the base back to the older version 2.

**Test gap.** `tests/client/schedule-form-check.mjs:99` exempts `resolving === 'loadCurrent' | 'keepMine'` from the older-read check. Line 152 checks R9 against `event.read.allowed_actions` and not against the applied permission. So E79 cannot see this.

**Severity: BLOCKER.** AC11 fails on real input:
- R1: "`loaded` with a sequence number below `last_read_seq` changes nothing".
- R6: "An older DR1 response never replaces a newer one".
- R9: when `allowed` loses `configure_schedule`, "`save` and `keepMine` send nothing".
- E79: "R1–R9 … hold in every reached state".

The input is real: another tab writes (as in E90) and two DR1 responses arrive out of order (as in E58). No database is tampered. The server head check refuses the stale DC1 (409 conflict), so no row is written. The defect is in the client state model that AC11 makes binding.

The `reload` and `checkSaved` branches follow R3 and R4 as written, so I do not count them as instances.

**Correction instruction (one class; layers: reducer `resolveRead` and checker `schedule-form-check.mjs`).**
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

## C2: an owner-valid document above 262,144 bytes reads as unreadable but every command accepts it. Vote: PRODUCT DECISION (severity if reading A is chosen: BLOCKER)

**Evidence.** This is my own repro. The owner `configure` saves the E12 biggest document (10 keywords, 499×U+0001 fillers), with schedule zone UTC and the clock at 00:00Z:

```
PROBE {"c":"C2","step":"DR1","document":{"state":"unreadable","code":"schedule_value_unreadable"},"mode":"offline","allowed":["configure_schedule","change_activation","tick_schedule"]}
PROBE {"c":"C2","step":"DC3","status":200,"body":{"status":"acknowledged","version":1,"mode":"offline","created_occurrence_ids":[],...,"no_occurrence_reason":"before_daily_at"}}
PROBE {"c":"C2","step":"DC2 offline","status":409,"body":{...,"reason":"schedule_activation_unchanged"}}
PROBE {"c":"C2","step":"DC1","status":200,"body":{"status":"saved","version":2,"mode":"offline",...}}
```

`document_readable` (`__init__.py:143`) is `_validate` only, and `_command` (:314) and `tick` (:473) use it. So the behaviour the hunters describe is real. Whether it is a defect depends on how the contract is read:

- **Reading A (the hunters).**
  - The size rule makes the current document "unreadable" for every purpose.
  - Then AC4 ("`schedule_state_unreadable` (current version, document … unreadable)") and AC14 ("DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409") require refusal. DC2 `offline` is also refused, because AC14 accepts it only "with only the mode unreadable".
  - Consequence: from D1 the operator can never replace such a schedule; only the trusted Python `configure` can.
- **Reading B (the code).**
  - The size rule is a read-projection bound. The definition says "a stored document above the document bound **in DR1 or DR2**", and S16-Q4 says it "reads as unreadable".
  - AC4 gives the owner tick an explicit test: it refuses "when the current document fails `_validate`".
  - So commands use `_validate`, and DC1 can replace the oversized document. The cost is that DC2 `live` or DC3 can act on a document that the screen cannot show.

The contract text leans towards reading B, but the two binding sentences (AC4 and AC14) can be read either way. The choice is product intent: lock-out versus acting on an unseen document.

**Severity if reading A is chosen:** BLOCKER. The AC14 sentence "DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409" would fail on real input. The trusted owner `configure` produces this document (contract E12).

**Correction instruction (only if reading A is accepted).**
- **Behaviour to reach.** `document_readable` (`src/smi_tasks/schedules/__init__.py:143`) also returns False when `document_bytes(document) > DOCUMENT_BYTES`. Both callers, `_command` (`damaged`, :314) and `tick` (:473), then refuse DC1, DC2 (both directions), DC3 and the runtime tick with `schedule_state_unreadable` before any write. `document_view` is unaffected, because it measures before it calls `document_readable`.
- **Failing regression test first.** In `tests/test_discovery_damage.py`, add `test_e12_an_owner_valid_document_above_the_bound_refuses_every_command`.
  - Input: owner `configure` of the E12 biggest document at version 0.
  - Expected: DR1 `current.document` == UNREADABLE, then `commands_refuse(owner, tasks.db)` (an existing helper: every call raises `schedule_state_unreadable`, `tables` unchanged).
- **Scope limits.**
  - Keep the parser bound, `configure`, DR1/DR2 and the E12 row unchanged.
  - Record the recovery path (trusted Python `configure`) in `docs/local-review.md`.

---

## C3: `authority_view` returns malformed authority objects unchanged in DR1 and DR2. Vote: REAL, MINOR

**Evidence.** This is my own repro: owner `configure`, then SQL on `route_authority`.

```
PROBE {"c":"C3","stored":"{}","mode":{"state":"unreadable",...},"dr1_authority":{},"dr2_authority":{},"allowed":["change_activation"]}
PROBE {"c":"C3","stored":"{\"route\": \"\"}","mode":{"state":"unreadable",...},"dr1_authority":{"route":""},"dr2_authority":{"route":""},...}
PROBE {"c":"C3","stored":"{\"other\": 1}","mode":{"state":"unreadable",...},"dr1_authority":{"other":1},"dr2_authority":{"other":1},...}
PROBE {"c":"C3","stored":"[]",...,"dr1_authority":{"state":"unreadable","code":"schedule_value_unreadable"},"dr2_authority":{"state":"unreadable",...}}
```

The cause is `authority_view` (`__init__.py:152`): it returns any bounded dict as stored.

**Severity: MINOR.** Two contract sentences fail:
- The definition of the D1 unreadable value covers "a `route_authority` whose mode is `unreadable`".
- AC14 says "the damaged field reads as the D1 unreadable value … `route_authority` (mode `unreadable` …)".

The input is synthetic only. No owner path writes `{}`, `{"route":""}` or an object without `route`.

**Correction instruction.**
- **Behaviour to reach.** `authority_view` returns `unreadable()` for every non-null value whose `configuration_mode(...)` is `'unreadable'`. A live authority object stays unchanged. DR1 `current.route_authority` and DR2 `route_authority` take this value through `_version` (:416).
  - I checked the consumers. `read()` computes `live_activation` from the raw row (:389), and `_live_authority` reads `route_authority` only for mode `live`. Neither changes.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_e24_e87_a_route_authority_of_unreadable_mode_reads_unreadable_in_dr1_and_dr2`.
  - Input: SQL sets `route_authority` to `{}`, `{"route": ""}` and `{"other": 1}` in turn.
  - Expected: DR1 `current.route_authority` == UNREADABLE and DR2 `/schedules/configurations/1` `route_authority` == UNREADABLE.
- **Scope limits.** Keep `configuration_mode`, `allowed_actions`, the duplicate receipt mode (G1/E105) and the E87 owner-tick rule (refused occurrences with `live_schedule_route_configuration_changed`) unchanged.

---

## C4: the tick dereferences a missing current configuration. Vote: REAL, MINOR

**Evidence.** This is my own repro: owner `configure` v1, then SQL `UPDATE keyword_schedules SET current_version=2`.

```
PROBE {"c":"C4","step":"DC3","status":503,"body":{"code":"unavailable","phase":"command","retry_kind":"unknown-external-response","next_action":"inspect","reason":null}}
PROBE {"c":"C4","step":"runtime tick","error":"TypeError","text":"'NoneType' object is not subscriptable"}
PROBE {"c":"C4","step":"DC1 control","status":409,"body":{...,"reason":"schedule_state_unreadable"}}
```

`tick` (`__init__.py:463–468`) indexes `configuration['document']` without a row check, while `_command` treats `current is None` as damaged.

**Severity: MINOR.** Two AC4 sentences fail:
- "DC3: mode `unreadable` or an unreadable current state is 409 `schedule_state_unreadable`".
- "The owner `tick` refuses with `schedule_state_unreadable` before any write". A missing current version is an unreadable current version, as the AC4 command list says.

The input is synthetic only: SQL corruption of the pointer.

**Correction instruction.**
- **Behaviour to reach.** In `ScheduledDiscovery.tick`, when the configuration row of `current_version` is None, raise `EvidenceError(SCHEDULE_STATE_UNREADABLE)` inside the lock and before `configure_day` or the `last_tick_at` update. This applies to both DC3 (`readable_mode=True`) and the runtime tick.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_ac4_dc3_and_the_runtime_tick_refuse_a_current_version_without_a_row`.
  - Input: `configure` v1, then SQL `current_version=2`.
  - Expected: DC3 409 `conflict` with reason `schedule_state_unreadable`, `owner.tick(WORKER)` raises `EvidenceError('schedule_state_unreadable')`, and `tables(db)` is unchanged.
- **Scope limits.** Make no other tick change. The DR1 version/`current.version` mismatch is non-binding.

---

## C5: `docs/local-review.md` promises a `duplicate` replay for DC3. Vote: REAL, MINOR

**Evidence.** In `docs/local-review.md`:
- Line 420 reads "`POST /api/v1/schedules/tick` (DC3) | `{}` | `acknowledged` or `duplicate`".
- Line 422 reads "An exact replay of a request ID returns `duplicate` with the saved version", with no qualification.

The code always answers `acknowledged` (`schedule_reads.py:301–306`). My own repro (the same request ID sent twice):

```
PROBE {"c":"C5","send":1,"status":200,"receipt_status":"acknowledged","created":1,"reason":null}
PROBE {"c":"C5","send":2,"status":200,"receipt_status":"acknowledged","created":0,"reason":"already_created_today"}
```

**Severity: MINOR (doc drift on a real path).**
- The contract Definitions say: "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored".
- AC4 says DC3 "returns `acknowledged`".
- The doc misstates this.

**Correction instruction.**
- **Behaviour to reach.**
  - The DC3 row lists only `acknowledged`.
  - The replay sentence names DC1 and DC2.
  - Add one sentence for DC3: its `request_id` is required and not stored. A retry is idempotent by day and keyword and returns `acknowledged` with no new occurrence (`already_created_today` on the same day).
- **Failing test first.** In `tests/test_discovery_docs.py`, add `test_d1_docs_dc3_receipt_is_acknowledged_only`.
  - Input: the DC3 table line of `docs/local-review.md`.
  - Expected: the line does not contain `duplicate`, and the replay sentence contains `DC1` and `DC2`.
- **Scope limits.** Change docs only. Keep every AC16 required substring. Keep the DC3 behaviour.

---

## C6: the allowance fallback accepts a configuration cap above 100,000. Vote: REAL, MINOR

**Evidence.** This is my own repro. `configure` creates one day row. I delete it with SQL to reach the fallback, then set the document cap with SQL.

```
PROBE {"c":"C6","stored":"100001","document_cap":{"state":"unreadable",...},"limit":"100001","remaining":"100001"}
PROBE {"c":"C6","stored":"100000000000","document_cap":{"state":"unreadable",...},"limit":"10000000000000000000","remaining":"10000000000000000000"}
PROBE {"c":"C6","stored":"-5",...,"limit":"{'state': 'unreadabl","remaining":"{'state': 'unreadabl"}
```

The second line is `10**400`, cut by my probe to 20 characters. `allowance.py:137` checks only `type(stored) is int and stored > 0`. Its own docstring (lines 97–98) promises unreadable for "a damaged cap of the configuration".

**Severity: MINOR.**
- AC14 says "`keyword_schedule_configurations.document` (each field of it that `_validate` refuses)".
- The contract's Interfaces section says "`allowance`: `read` returns the unreadable value for damaged stored values".
- The input is synthetic only: SQL on the document. E27, the day-row `allowance_limit`, is not affected.

**Correction instruction.**
- **Behaviour to reach.** In the no-day-row fallback, `limit` is `stored` only when it passes the owner `daily_allowance` rule (an int from 1 to 100,000, `_count(value, 1, 100_000)` in `__init__.py`). Otherwise it is `unreadable()`, and `remaining` is then `unreadable()`.
  - Do not import `__init__` from `allowance.py`: `__init__` imports `allowance` (line 15), so that import would be a cycle. Put the shared bound or predicate in `stored.py` or in a module constant. Where it goes is non-binding.
- **Failing test first.** In `tests/test_discovery_damage.py`, add `test_ac14_the_allowance_fallback_reads_an_out_of_range_configuration_cap_as_unreadable`.
  - Input: `configure`, SQL `DELETE FROM scheduled_post_days`, then document `daily_allowance` set to 100001 and to `10**400`.
  - Expected: DR1 `allowance.limit` == UNREADABLE and `remaining` == UNREADABLE. Control: 100000 reads 100000.
- **Scope limits.** Keep the day-row path (E27), `admit` and `configure_day` unchanged. Keep the `enforcement` line exactly once (`tests/test_task_parity.py` 460–552).

---

## C7: `src/smi_runtime/AGENTS.md:15` says `health` adds `instance_count`. Vote: REAL, MINOR

**Evidence.**
- The doc says: "`RuntimeStore.health` … adds `instance_count` … beside the newest 20 instances".
- In the code, `health()` returns only `instances`, `maintenance` and `next_due` (`store.py:158`). `instance_count()` is a separate method (`store.py:160`).
- My own repro: `PROBE {"c":"C7","health_keys":["instances","maintenance","next_due"],"instance_count":0}`.
- The same text reaches `src/smi_runtime/CLAUDE.md` through its symlink.

**Severity: MINOR (doc drift).** AC2 says "`instance_count` (new owner read `RuntimeStore.instance_count()` …) … The keys of `RuntimeStore.health` do not change", and the owner instruction misstates this.

**Correction instruction.**
- **Behaviour to reach.** Line 15 says that `health` reads stored times as text and keeps its keys. A separate read, `RuntimeStore.instance_count()`, counts every instance of the workspace, and DR3 adds that count beside the newest 20 instances.
  - Keep the substring `instance_count`, which `tests/test_discovery_docs.py:38` requires.
  - The file is protected, so the change is a PROTECTED_CHANGE that needs owner approval.
- **Failing test first.** In `tests/test_discovery_docs.py`, add `test_runtime_owner_doc_names_instance_count_as_its_own_read`.
  - Input: the text of `src/smi_runtime/AGENTS.md`.
  - Expected: it contains `RuntimeStore.instance_count()` and does not contain "`RuntimeStore.health` reads stored times as text, so a damaged value reads as unreadable instead of failing, and adds `instance_count`".
- **Scope limits.** Change docs only.

---

## Root causes

- C1 is one class with two instances (`loadCurrent`, `keepMine`) plus the checker exemption. It has one instruction.
- C3, C4 and C6 all fall under AC14/AC4 damage handling, but each has a different code point and a different fix (`authority_view`, the `tick` row check, the allowance fallback). They have no single shared root cause.
- C5 and C7 are independent doc drifts.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"PRODUCT DECISION","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
