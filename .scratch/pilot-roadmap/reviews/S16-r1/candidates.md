# S16 review round 1 — merged candidates

Baseline: `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`; S16 code head: `7b91a8525e000b1b5d15b267eb20f26ebcfd82fa`; pinned HEAD: `b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d`.

Seven merged candidates; three tagged PRE-EXISTING. No votes are included. Contributor severity assessments are omitted. Each baseline check used `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>` for the named path.

## C1

- Lens(es): L1, L2, L3
- Tag: behaviour-change; spec-intent; test-gap
- Proposed severity: BLOCKER
- File:line: `src/smi_review/static/client/schedule-form.mjs:238`
- Input: real
- PRE-EXISTING: NO
- Baseline check: The reducer module and recovery branches do not exist at baseline. git show of this path exits 128: fatal: path exists on disk, but not in b1220cd785d158629ebc7ef236ce2ce43a1cfae5.
- Decided-list check: E90 is decided, but the new evidence is a rejected older recovery read arriving after a newer applied live read; the decided case was sequential blocked/permitted reads.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L1-1

- Class: `spec-intent`, `behaviour-change` (C5.5/C6.12), `test-gap`.
- Location: `src/smi_review/static/client/schedule-form.mjs:238` and `:248`.
- Expected: AC11 R1 says a `loaded` response below `last_read_seq` changes nothing; R6 says an older DR1 response never replaces a newer one; R9 says `keepMine` sends nothing after the newest read loses `configure_schedule`. E58 covers responses arriving out of order, and E90 covers another tab activating live.
- Actual: `resolveRead` ignores the false return from `apply`. A late `loadCurrent` response installs its older document and base even though a newer timer read has already been applied. A late `keepMine` response uses that older response's actions/version to send DC1, even when the latest applied read shows live activation and disallows saving. The form ends with stored version 4 but base version 2. These are two instances of the same missing stale-result guard. `reload` also clears its conflict after an ignored old result; `checkSaved` also clears uncertainty before `apply` rejects the old result.
- Reachability: real. After A's save conflicts at v2, a conflict-resolution DR1 can be delayed while B saves v3 and activates v4, and the freshness timer reads v4. `discovery.mjs:166` performs conflict reads directly through `api.read`, so they can overlap the freshness DR1 at `discovery.mjs:637`. No invented database state or hostile body is required.
- Test gap: `tests/client/schedule-form-check.mjs:99` explicitly exempts `loadCurrent` and `keepMine` from its older-response check and checks only stored/actions/sequence, not overwritten edited/base values. The R5 command checks also compare the sent head/actions to the stale event rather than the newest applied read.
- New evidence relative to the decided E90 fix: that fix handles sequential blocked keep-mine/release reads. This reproduction delivers the earlier conflict-resolution response **after** the newer live read.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L1-reducer-probe.mjs` (exit 0; full output `L1-reducer-output.log`). The script invokes the real exported reducer, with a dirty allowance 55, save conflict at v2, conflict read sequence 1, newer v4 live read sequence 2, then the v2 response:

```json
{"choice":"loadCurrent","before":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":{"kind":"save","current_version":2,"read":"pending"}},"after":{"stored":4,"base":2,"edited":60,"last_read_seq":2,"conflict":null},"effects":[]}
{"choice":"keepMine","before":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":{"kind":"save","current_version":2,"read":"pending"}},"after":{"stored":4,"base":2,"edited":55,"last_read_seq":2,"conflict":null},"effects":[{"kind":"command","command":"save","requestId":"r2","body":{"request_id":"r2","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":55,"keywords":[]}}}]}
{"choice":"reload","before":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":{"kind":"activate","current_version":2,"read":"pending"}},"after":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":null},"effects":[]}
{"choice":"checkSaved","before":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":null,"uncertain":"save"},"after":{"stored":4,"base":1,"edited":55,"last_read_seq":2,"conflict":null},"effects":[]}
```

## S16-R1-L2-2 — Recovery reads bypass stale-response protection

- Class: **hostile-input** (out-of-order response input; C6.12).
- Locations: `src/smi_review/static/client/schedule-form.mjs:238`–`:261` (`resolveRead`, loadCurrent and keepMine branches).
- Expected: AC11 R1/R6 and E58 require an older DR1 response to change nothing and never replace a newer read. R5 requires recovery to use the applied current read, and R9 forbids a save when the newest allowed actions lack `configure_schedule`.
- Actual: both recovery branches ignore the false result of `apply`. Load current replaces the editor and base with an older response while keeping the newer `stored` value. Keep mine sends DC1 with the older head, and even sends after a newer live-state read removed the configure action.
- Reachability: **real event order**. A user with a save conflict requests recovery; the normal freshness timer/focus read starts afterward and answers first. The recovery response arrives last. The probe uses the real exported reducer, with owner-valid documents and versions.
- Reproduction: `node "$OUT/L2-reducer.mjs"`. Literal output:

```text
loadCurrent recovery read [{"kind":"read","seq":1}]
loadCurrent timer read [{"kind":"read","seq":2}]
loadCurrent before old response {"stored":4,"base":1,"edited":8}
loadCurrent after old response {"stored":4,"base":3,"edited":20,"effects":[]}
keepMine recovery read [{"kind":"read","seq":1}]
keepMine timer read [{"kind":"read","seq":2}]
keepMine before old response {"stored":4,"base":1,"edited":8}
keepMine after old response {"stored":4,"base":3,"edited":8,"effects":[{"kind":"command","command":"save","requestId":"00000000-0000-4000-8000-000000000002","body":{"request_id":"00000000-0000-4000-8000-000000000002","expected_head":3,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":8,"daily_allowance":50,"keywords":[]}}}]}
keepMine newer live read then older offline read {"stored":4,"allowed":["change_activation","tick_schedule"],"effects":[{"kind":"command","command":"save","requestId":"00000000-0000-4000-8000-000000000002","body":{"request_id":"00000000-0000-4000-8000-000000000002","expected_head":3,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":8,"daily_allowance":50,"keywords":[]}}}]}
```

All affected instances found are loadCurrent's unconditional editor/base replacement and keepMine's use of the stale read's version/actions. This differs from decided E90: that decision covered a successfully applied blocking read followed by a successfully applied permissive read; here `apply` explicitly rejects the late response.

## S16-R1-L3-1

- Class: `behaviour-change` (C6.12; stale recovery reads compose incorrectly with the freshness read).
- Locations: `src/smi_review/static/client/schedule-form.mjs:239` and `:251`; consumer `src/smi_review/static/client/discovery.mjs:158`.
- Expected: Contract AC11 R1 says a `loaded` event below `last_read_seq` changes nothing; R6 and E58 say an older DR1 response never replaces a newer response. R9/E90 say that after a live read removes `configure_schedule`, `keepMine` sends nothing and keeps the edits. These apply to the reducer's documented recovery-read events as well as timer reads.
- Actual: `resolveRead` ignores the false result from `apply` in both recovery branches. `loadCurrent` then copies the rejected old response into `edited` and `base_version`. `keepMine` takes `allowed_actions` and `version` from that rejected response and sends DC1 even if the already-applied newer response removed `configure_schedule`. The screen can show current version 3 while its form has cap 65/base 2 from an older version; the keep-mine path can send a save with `expected_head: 2` while its current `allowed` contains no configure action.
- Input is real: a human edits a schedule, gets a conflict, and clicks Load current or Keep my edits. `discovery.mjs:158` performs this as a direct DR1 read, while the independently open shared freshness key can start its normal timer/focus read. A second tab saving or activating between the two reads produces the two version snapshots. Network response order can deliver the later freshness response first. No malformed stored state, SQL tampering, or synthetic-only input is needed.
- Decided list: this is new evidence, not the decided E90 case. E90 covers a blocked keep-mine read followed by a later read that permits saving; this reproduction covers an older recovery response arriving after a newer response and bypassing its stale-response guard.
- Reproduction:

  ```sh
  node /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L3-recovery-order.mjs
  ```

  Literal output:

  ```text
  {"purpose":"loadCurrent","recoverySeq":2,"newerSeq":3,"before":{"stored":3,"base":1,"edited":60,"allowed":["configure_schedule","change_activation","tick_schedule"]},"after":{"stored":3,"base":2,"edited":65,"allowed":["configure_schedule","change_activation","tick_schedule"]},"effects":[]}
  {"purpose":"keepMine","recoverySeq":2,"newerSeq":3,"before":{"stored":3,"base":1,"edited":60,"allowed":["change_activation","tick_schedule"]},"after":{"stored":3,"base":2,"edited":60,"allowed":["change_activation","tick_schedule"]},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":60,"keywords":[]}}}]}
  ```

- Every confirmed instance of this class: (1) `loadCurrent`, lines 239–245, overwrites edited document and base using a rejected response; (2) `keepMine`, lines 251–261, uses rejected permissions/head and can issue DC1. The checker also fails to enforce the same rule for these paths: `tests/client/schedule-form-check.mjs:99` explicitly excludes `loadCurrent` and `keepMine` from its older-read assertion; line 152 checks permission against `event.read.allowed_actions` instead of the current applied permission. The focused installed tests pass despite the reproduction:

  ```text
  node --test --test-name-pattern='R1 and R6|R5' tests/client/schedule-form.test.mjs
  ✔ R1 and R6: an older read changes nothing and a dirty form keeps its edits and base
  ✔ R4 and R5: a save conflict keeps the edits; keep mine saves them at the version of its read with a new ID
  ✔ E90, R5: keep mine while the schedule is live keeps the conflict and sends nothing; the deactivation read releases it
  ✔ E79: the checker finds the mutation of R5
  ℹ tests 4
  ℹ pass 4
  ℹ fail 0
  ```

Review probes: inspected the full-range diff inventory, changed owner/adapter/client code, existing-test edits, affected docs, and baseline schedule/route callers; searched ticket/legacy/live-save prose and repeated bounds; read the staged shared-check/full-suite records. Ran the recovery-order probe and the focused reducer tests above. No database command or full-suite rerun was performed. No additional confirmed candidate from the composition/regression/doc-prose checks.

## C2

- Lens(es): L1, L2
- Tag: spec-intent; hostile-input; behaviour-change
- Proposed severity: BLOCKER
- File:line: `src/smi_tasks/schedules/__init__.py:143`
- Input: real
- PRE-EXISTING: NO
- Baseline check: git show of the baseline schedule owner shows retained configure/tick accept large owner-valid documents. Baseline has neither document_view/document_readable nor D1 commands or the 262,144-byte unreadable policy. The new defect is disagreement between the new unreadable projection and new command current-state gate. The legacy producer remains valid by contract E12.
- Decided-list check: Known damaged-value fixes cover fields rejected by _validate and nesting. New evidence is an owner-valid document rejected only by the separately specified byte bound.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L1-2

- Class: `spec-intent`, `behaviour-change` (C2.4/C5.5).
- Location: `src/smi_tasks/schedules/__init__.py:143`, used by `:313` and `:473`.
- Expected: Definitions mark a stored document above 262,144 encoded bytes unreadable. AC14 requires DC1, DC2 live and DC3 on unreadable current state to return 409 `schedule_state_unreadable` and write nothing. E12 explicitly admits the real pre-S16 owner-maximum document through the unchanged `configure` interface and requires it to read unreadable. Q4/Q7 and AC4 also require the runtime tick to refuse unreadable state before writing.
- Actual: `document_view` marks this document unreadable, but `document_readable` only calls `_validate`, which has no document-byte bound. Consequently DC1 accepts a replacement, DC2 live activates the unreadable document, and DC3/runtime tick create ten occurrences from it. This affects both `_command` uses (save and activation) and both `tick` modes (D1 `readable_mode=True` and runtime default).
- Reachability: real, owner-produced. The unchanged documented `ScheduledDiscovery.configure` accepts ten keywords whose 500-code-point literal queries and thirty unique 500-code-point subjects use U+0001; the complete document is 928,846 encoded bytes. This uses the same producer and limits as contract E12; no SQL tampering is involved.
- New evidence relative to known damaged-value corrections: all fields here pass owner validation. The mismatch is the document-size unreadability rule, which the command-side current-state predicate omits.
- Reproduction: the managed command below, exit 0. The full script is `L1-db-probe.py`; full literal stdout is `L1-db-output.log`. Its first four cases separately create owner-produced oversized documents, read DR1, then call DC1, DC2 live, DC3 or the runtime tick. DC2 uses the existing simulated live-route fixture, snapshots its local manifest only, and performs no provider call.

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L1-db-probe.py
```

Literal relevant output (managed run `review-20261219213736-41809`):

```json
{"probe": "save.before", "encoded_bytes": 928846, "read_status": 200, "document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"probe": "save.after", "http_status": 200, "kind": "command", "result": {"status": "saved", "version": 2, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null}
{"probe": "activate.before", "encoded_bytes": 928846, "read_status": 200, "document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"probe": "activate.after", "http_status": 200, "kind": "command", "result": {"status": "activated", "version": 2, "mode": "live", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null}
{"probe": "tick.before", "encoded_bytes": 928846, "read_status": 200, "document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"probe": "tick.after", "http_status": 200, "kind": "command", "result": {"status": "acknowledged", "version": 1, "mode": "offline", "created_occurrence_ids": ["39e06eb5-eb39-43c6-a1d0-3c9dbedf0e3c", "14afcfdf-746c-4d1c-a121-536fae7dab49", "07adf806-37fc-4f74-afa5-af59eb30f059", "9eba6c82-df06-4e0d-b6a8-270a8ebb1738", "b6a34270-a62a-49f4-9f66-393721f1e6c4", "5e2ff8f7-3b45-4f5c-8964-833a385210ca", "98319985-0b08-4078-b781-468fd40f2624", "93e7da0f-46d3-42a6-8b4b-3dbfe3bec0e3", "f04efe30-1971-4813-ba20-ffd7f2442b77", "6a8a3b7c-89f5-4ca5-a265-5339bf97c79c"], "missed_days_not_replayed": 0, "no_occurrence_reason": null}, "error": null}
{"probe": "runtime_tick.before", "encoded_bytes": 928846, "read_status": 200, "document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"probe": "runtime_tick.after", "created": 10}
```

## S16-R1-L2-1 — An oversized current document is unreadable to the read but executable to every command

- Class: **hostile-input** (C3.6; also C5.5).
- Locations: `src/smi_tasks/schedules/__init__.py:143` (`document_readable`), callers at `:313` (`_command`) and `:473` (`tick`).
- Expected: S16-Q4 and contract AC14 require an oversized stored document to read as unreadable. AC14 then requires DC1, DC2 live and DC3 on unreadable current state to return 409 `schedule_state_unreadable` and write no row; DC2 offline is exempt only when *only the mode* is unreadable. AC4 puts this refusal before current-mode checks. E12 explicitly admits oversized historical documents through the unchanged owner `configure`.
- Actual: `document_view` enforces the byte bound, but `document_readable` only calls `_validate`, which has no byte bound. DC1 saves a new version, DC2 activates/deactivates it, and DC3 creates occurrences using the same document DR1 cannot show. A DC2 offline request on the initially offline oversized document instead returns `schedule_activation_unchanged`, also skipping the required unreadable-state refusal.
- Reachability: **real input**. The probe uses the documented retained `configure` owner, not SQL or a mock, to save four valid keyword entries with 30 distinct 499/500-code-point control-text subject IDs each. Its document is 359,404 encoded bytes; every individual owner field is valid. No provider is called.
- Reproduction: run the managed command above with `-k 'oversized_current or oversized_activation'`. Literal observed output (UUIDs shortened only in the explanatory line below; all literal receipts are in the logs):

```text
VALID_LEGACY_DOCUMENT_BYTES 359404
OVERSIZED_DR1 200 {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
OVERSIZED_DC2 409 {"code": "conflict", "phase": "command", "retry_kind": "new-human-request", "next_action": "new-request", "reason": "schedule_activation_unchanged"}
OVERSIZED_DC1 200 {"status": "saved", "version": 2, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_DC2_LIVE 200 {"status": "activated", "version": 2, "mode": "live", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_DC2_OFFLINE 200 {"status": "deactivated", "version": 3, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_VERSIONS [{'n': 3}]
```

`OVERSIZED_DC3` in `L2-probe.log` is HTTP 200 `acknowledged` with four actual created occurrence UUIDs. All instances found: DC1, both DC2 directions, D1 DC3, and their shared owner `tick`/state-readability predicate. These cases are new evidence beyond the decided damaged-document fixes: the document passes `_validate` and exceeds only the separately required byte bound.

## C3

- Lens(es): L1
- Tag: hostile-input; spec-intent; PRE-EXISTING
- Proposed severity: MINOR
- File:line: `src/smi_tasks/schedules/__init__.py:156`
- Input: synthetic only (SQL tamper)
- PRE-EXISTING: YES
- Baseline check: git show of the baseline schedule owner shows read versions project route_authority directly from the stored column, unchanged. The same raw malformed-object exposure predates S16; D1 routes and the unreadable-field policy are new.
- Decided-list check: G1/E87 decide mode/actions/replay semantics. New evidence concerns the separately required route_authority field projection in DR1/DR2; the mode marker is correct.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L1-3

- Class: `spec-intent` (C3.7/C5.5).
- Location: `src/smi_tasks/schedules/__init__.py:156` (`authority_view`), consumed by `_version` at `:416` for DR1 and DR2.
- Expected: The definition of the D1 unreadable value includes “a `route_authority` whose mode is `unreadable`.” AC14/E24 require each damaged field to be that marker. The mode predicate explicitly classifies `{}`, an object without `route`, and `{"route":""}` as unreadable.
- Actual: bounded dictionaries are returned unchanged. DR1 `current.route_authority`, DR2 `route_authority`, and the schedule owner's configuration reads expose those malformed objects even though their corresponding mode is the unreadable marker. Lists and scalars correctly become the marker. All malformed-object instances found are the empty object, a missing route key, and an empty route string; a non-string route value takes the same branch.
- New evidence: E87/decided G1 concern mode/actions and duplicate receipts, which correctly use the marker. This finding is the separately specified damaged **authority field** in DR1/DR2.
- Reproduction: the exact managed command of L1-2, `authority` case. This case first uses `configure`, then explicitly SQL-updates only `route_authority`. Literal output:

```json
{"probe": "authority", "stored": {}, "dr1_status": 200, "dr1_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr1_authority": {}, "dr2_status": 200, "dr2_authority": {}}
{"probe": "authority", "stored": [], "dr1_status": 200, "dr1_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr1_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr2_status": 200, "dr2_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"probe": "authority", "stored": {"route": ""}, "dr1_status": 200, "dr1_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr1_authority": {"route": ""}, "dr2_status": 200, "dr2_authority": {"route": ""}}
{"probe": "authority", "stored": {"other": "value"}, "dr1_status": 200, "dr1_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr1_authority": {"other": "value"}, "dr2_status": 200, "dr2_authority": {"other": "value"}}
{"probe": "authority", "stored": 5, "dr1_status": 200, "dr1_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr1_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr2_status": 200, "dr2_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}}
```

## C4

- Lens(es): L1, L2
- Tag: hostile-input; spec-intent; PRE-EXISTING
- Proposed severity: MINOR
- File:line: `src/smi_tasks/schedules/__init__.py:468`
- Input: synthetic only (SQL tamper)
- PRE-EXISTING: YES
- Baseline check: git show of baseline tick shows it fetches the referenced configuration and immediately dereferences configuration[recorded_at] without a missing-row guard. The missing-current-pointer crash is pre-existing, though D1 is new.
- Decided-list check: No decided point covers a current_version pointer whose referenced configuration is absent.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L1-4

- Class: `spec-intent`, `hostile-input` (C3.7).
- Location: `src/smi_tasks/schedules/__init__.py:468`.
- Expected: AC4 names an unreadable current version as `schedule_state_unreadable` before head/command rules; AC14 requires DC3 on unreadable current state to return 409 with that reason. Runtime tick should also return the owner refusal code instead of an unrelated exception.
- Actual: `tick` dereferences `configuration['document']` without checking whether the row named by `keyword_schedules.current_version` exists. A damaged head pointing to no version returns 503 `unavailable` with retry `unknown-external-response`; the direct/runtime tick raises `TypeError`. `_command` already handles the equivalent missing-current state as unreadable. This affects D1 tick and the runtime caller of the same method, for any missing referenced configuration version.
- Reproduction: exact managed command of L1-2, `missing_current` case: public `configure` creates v1, SQL sets only `keyword_schedules.current_version=2`, then DC3. Literal output:

```json
{"probe": "missing_current", "http_status": 503, "error": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
```

## S16-R1-L2-4 — DC3 crashes when the stored current-version pointer has no configuration

- Class: **hostile-input** (C3.7).
- Location: `src/smi_tasks/schedules/__init__.py:468`.
- Expected: AC4 explicitly requires 409 `schedule_state_unreadable` for an unreadable current version/state before any write. The DC1/DC2 implementation already treats a missing `current` configuration this way at line 313.
- Actual: tick indexes `configuration['document']` immediately after `fetchone()` with no missing-row check, raising instead of producing the named owner refusal. The API returns 503 with an uncertain-result retry. DR1 concurrently presents `version` 123 and `current.version` 1 as though both described the current configuration.
- Reachability: **synthetic SQL corruption**. Save version 1 normally, execute `UPDATE keyword_schedules SET current_version=123`, then call real DR1/DC3.
- Reproduction: managed command with `-k missing_current`. Literal output:

```text
MISSING_CURRENT_DC3 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
```

`L2-probe.log` also records the DR1 200 body beginning with `version: 123` and `current.version: 1`. The shared owner tick is affected for both D1 and runtime callers; the D1/DC2 owner path has the missing-row guard.

## C5

- Lens(es): L1, L4
- Tag: doc-drift
- Proposed severity: MINOR
- File:line: `docs/local-review.md:420`
- Input: real
- PRE-EXISTING: NO
- Baseline check: git show of baseline docs/local-review.md lines 390-410 describes the legacy POST and day/keyword tick idempotence. D1 DC3 duplicate receipt promise and unqualified saved-request paragraph are new.
- Decided-list check: No decided point allows this DC3 replay overclaim. The candidate requests corrected docs, not changed DC3 semantics.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L1-5

- Class: `doc-drift` (C4.3/C4.8).
- Location: `docs/local-review.md:420` and `:422`.
- Expected: Contract Definitions “Request identity” explicitly says DC3 is idempotent by day/keyword, its request ID is required and **not stored**. AC4 says DC3 returns `acknowledged`; only DC1/DC2 use the saved-request identity and duplicate receipt. Operational docs must state that distinction.
- Actual: the new D1 command table says DC3 returns `acknowledged` **or `duplicate`**, and the following unqualified paragraph says an exact replay of a request ID returns `duplicate` with the saved version and a changed body is a request conflict. DC3 always returns `acknowledged`, reads the current schedule, and does not replay a saved result. A retry on another day can acknowledge that day's new occurrences. These are the two instances of the new D1 replay overclaim found in product documentation; the code conforms to the approved DC3 rule.
- Reachability: real, ordinary D1 command retry; no SQL or malformed values.
- Reproduction: exact managed command of L1-2, `tick_replay` case. Public `configure` creates a normal schedule and the client sends precisely the same canonical request ID and empty payload twice. Literal output:

```json
{"probe": "tick_replay", "first_http_status": 200, "first_status": "acknowledged", "second_http_status": 200, "second_status": "acknowledged", "second_reason": "already_created_today"}
```

## S16-R1-L4-1 — D1 documentation promises request replay semantics that DC3 does not implement

- Class: `doc-drift` (C4.1, C4.8).
- Location: `docs/local-review.md:420`; second instance `docs/local-review.md:422`.
- Expected: the DC3 row documents `acknowledged or duplicate`, and the following paragraph says an exact replay of a request ID returns `duplicate` with its saved version. AC16/C4 requires the installed interface documentation to agree with the implementation. The approved contract instead explicitly distinguishes DC3: Definitions → Request identity says its ID is required but not stored, and AC4 says DC3 returns `acknowledged`. The documentation needs that exception.
- Actual: `src/smi_review/schedule_reads.py:301–306` ignores the parsed command/request ID when calling the owner and always emits `acknowledged`. Repeating the identical successful DC3 body on the same day returns a new receipt with zero created IDs and `already_created_today`, rather than the original receipt or `duplicate`. A consumer following the newly documented replay contract cannot identify this as the documented duplicate result.
- Input classification: real. This uses the documented `/api/v1/schedules/configuration` and `/api/v1/schedules/tick` APIs, an ordinary configured keyword, the same canonical UUID, and real PostgreSQL; there is no damaged or manually installed row.
- Reproduction: `L4-docs-probe.py::test_l4_dc3_replay_documentation`, using `ReviewApp`'s real API router and the existing `scheduled` fixture. Run command (after obtaining the exclusive DB slot):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L4-pytest -q -s /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L4-docs-probe.py
```

Literal output, managed run `review-20261219214028-44338`:

```text
DC3 first: 200 acknowledged 1
DC3 exact replay: 200 acknowledged already_created_today
E       assert 'acknowledged' == 'duplicate'
```

- All instances found: the DC3 receipt-status cell at line 420 and the unqualified replay sentence at line 422. The DC1/DC2 replay statements in `docs/data-model.md:1562` and `src/smi_tasks/schedules/AGENTS.md:15` are correctly scoped to configuration writes and are not instances.
- Decided-list relationship: this is new documentation evidence, not a request to change the approved DC3 idempotency behavior.

## C6

- Lens(es): L2
- Tag: hostile-input; PRE-EXISTING
- Proposed severity: MINOR
- File:line: `src/smi_tasks/schedules/allowance.py:137`
- Input: synthetic only (SQL tamper)
- PRE-EXISTING: YES
- Baseline check: git show of baseline allowance.py shows fallback allowance_limit taken directly from configuration.document.daily_allowance, with remaining derived from it. Positive out-of-range document caps already flowed into limit/remaining. S16 adds partial validation but retains this behavior.
- Decided-list check: E27 intentionally allows a large day-row allowance_limit. This is the configuration-document fallback with its distinct 1-100,000 bound, not E27.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L2-3 — The allowance fallback trusts an invalid cap from the configuration document

- Class: **hostile-input** (C3.7).
- Location: `src/smi_tasks/schedules/allowance.py:137`.
- Expected: AC14/S16-Q7 require each damaged decoded field to read unreadable. The schedule document cap is 1–100,000; the allowance read's docstring explicitly promises unreadable for a damaged configuration cap. This is the fallback from `keyword_schedule_configurations.document`, not E27's intentionally unrestricted positive SQL `scheduled_post_days.allowance_limit`.
- Actual: when no current-day allowance row exists, every positive Python integer is accepted from `document.daily_allowance`, including 100,001 and `10**400`. The same DR1 body marks the current document's cap unreadable but presents that damaged cap as an actual limit and remaining allowance. Negative, text and list controls are correctly unreadable.
- Reachability: **synthetic stored-value tamper**, within the mandated SQL corruption tests. A missing day row normally occurs on a later day before the first tick/save; the probe deletes the existing day row to enter this real fallback path, then tampers the document with SQL and reads the real D1 API.
- Reproduction: managed command with `-k fallback_huge`. Literal excerpt from `L2-probe2.log`:

```text
FALLBACK_CAP 100001 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} allowance.limit= 100001 remaining= 100001
FALLBACK_CAP -1000000000000 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} allowance.limit= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} remaining= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
```

The log also contains the complete 401-digit positive `10**400` in both `allowance.limit` and `remaining`. All instances found: this fallback's limit and its derived remaining value, via both `ScheduledPostAllowance.read` and DR1.

## C7

- Lens(es): L4
- Tag: doc-drift
- Proposed severity: MINOR
- File:line: `src/smi_runtime/AGENTS.md:15`
- Input: real
- PRE-EXISTING: NO
- Baseline check: git show of baseline src/smi_runtime/AGENTS.md has no claim that health adds instance_count. The mistaken public-port description is a new S16 paragraph.
- Decided-list check: No decided finding permits this owner-interface documentation mismatch. The expected guard result is not reported.

Expected, actual, all instances, and verbatim reproduction evidence follow.

## S16-R1-L4-2 — Runtime owner instructions assign the new count to the wrong public read

- Class: `doc-drift` (C4.1).
- Location: `src/smi_runtime/AGENTS.md:15` (also reached through the relative `CLAUDE.md -> AGENTS.md` symlink).
- Expected: the new instructions say `RuntimeStore.health` "adds `instance_count` ... beside ... instances". AC16/C4 requires owner-interface instructions to describe the actual interface. Approved AC2 explicitly preserves the three `health()` keys and assigns the count to the separate new `RuntimeStore.instance_count()` read.
- Actual: `src/smi_runtime/store.py:134–137,158` returns only `instances`, `maintenance`, and `next_due`, including for a workspace without runtime tables. `instance_count()` is a separate method at lines 160–165. The D1 adapter joins these two reads at `src/smi_review/schedule_reads.py:283–287`; the count is not part of the health owner's projection. Following the owner instruction and accessing `RuntimeStore.health(now)['instance_count']` raises `KeyError`.
- Input classification: real. An ordinary migrated empty workspace is explicitly supported by AC2/E44; no tampering is involved.
- Reproduction: `L4-docs-probe.py::test_l4_runtime_health_count_documentation`, in the same managed command/run above. Literal output:

```text
RuntimeStore.health keys: ['instances', 'maintenance', 'next_due']
RuntimeStore.instance_count(): 0
E       assert 'instance_count' in {'instances': [], 'maintenance': None, 'next_due': None}
2 failed, 1 warning in 1.21s
```

- All instances found: this incorrect owner-interface claim occurs in `src/smi_runtime/AGENTS.md:15` and its same-source `CLAUDE.md` symlink. The D1 API table at `docs/local-review.md:402` correctly places the count on DR3, so it is not another instance.
- Decided-list relationship: no decided finding claims this documentation mismatch. The expected guard result is not reported.
