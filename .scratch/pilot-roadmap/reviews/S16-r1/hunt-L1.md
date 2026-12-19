# S16 round 1 — L1 spec-intent findings

Reviewed the pinned source at `b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d`, product range `b1220cd785d158629ebc7ef236ce2ce43a1cfae5..7b91a8525e000b1b5d15b267eb20f26ebcfd82fa`, against every selected neutral input, AC1–AC16, E01–E114, P01–P31 and Q/G/L constraints. Source was not edited. The staged full-suite/check evidence was read; neither full check nor full suite was rerun.

## S16-R1-L1-1

- Class: `spec-intent`, `behaviour-change` (C5.5/C6.12), `test-gap`.
- Severity: BLOCKER — AC11 R6/R9 fail on ordinary asynchronous reads.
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

## S16-R1-L1-2

- Class: `spec-intent`, `behaviour-change` (C2.4/C5.5).
- Severity: BLOCKER — AC14's refusal of commands over unreadable current state fails, including live activation and task creation.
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

## S16-R1-L1-3

- Class: `spec-intent` (C3.7/C5.5).
- Severity: MINOR — SQL-only synthetic input.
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

## S16-R1-L1-4

- Class: `spec-intent`, `hostile-input` (C3.7).
- Severity: MINOR — SQL-only synthetic input.
- Location: `src/smi_tasks/schedules/__init__.py:468`.
- Expected: AC4 names an unreadable current version as `schedule_state_unreadable` before head/command rules; AC14 requires DC3 on unreadable current state to return 409 with that reason. Runtime tick should also return the owner refusal code instead of an unrelated exception.
- Actual: `tick` dereferences `configuration['document']` without checking whether the row named by `keyword_schedules.current_version` exists. A damaged head pointing to no version returns 503 `unavailable` with retry `unknown-external-response`; the direct/runtime tick raises `TypeError`. `_command` already handles the equivalent missing-current state as unreadable. This affects D1 tick and the runtime caller of the same method, for any missing referenced configuration version.
- Reproduction: exact managed command of L1-2, `missing_current` case: public `configure` creates v1, SQL sets only `keyword_schedules.current_version=2`, then DC3. Literal output:

```json
{"probe": "missing_current", "http_status": 503, "error": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
```

## S16-R1-L1-5

- Class: `doc-drift` (C4.3/C4.8).
- Severity: MINOR.
- Location: `docs/local-review.md:420` and `:422`.
- Expected: Contract Definitions “Request identity” explicitly says DC3 is idempotent by day/keyword, its request ID is required and **not stored**. AC4 says DC3 returns `acknowledged`; only DC1/DC2 use the saved-request identity and duplicate receipt. Operational docs must state that distinction.
- Actual: the new D1 command table says DC3 returns `acknowledged` **or `duplicate`**, and the following unqualified paragraph says an exact replay of a request ID returns `duplicate` with the saved version and a changed body is a request conflict. DC3 always returns `acknowledged`, reads the current schedule, and does not replay a saved result. A retry on another day can acknowledge that day's new occurrences. These are the two instances of the new D1 replay overclaim found in product documentation; the code conforms to the approved DC3 rule.
- Reachability: real, ordinary D1 command retry; no SQL or malformed values.
- Reproduction: exact managed command of L1-2, `tick_replay` case. Public `configure` creates a normal schedule and the client sends precisely the same canonical request ID and empty payload twice. Literal output:

```json
{"probe": "tick_replay", "first_http_status": 200, "first_status": "acknowledged", "second_http_status": 200, "second_status": "acknowledged", "second_reason": "already_created_today"}
```

## Probe record

- `L1-reducer-probe.mjs`: real exported reducer, delayed conflict-resolution reads versus a newer timer read; exit 0, repeated with the same output in `L1-reducer-output.log`.
- `L1-db-probe.py`: seven isolated real PostgreSQL fixture schemas, created and dropped through the managed review wrapper; exit 0. Run ID `review-20261219213736-41809`, full stdout copied to `L1-db-output.log`. Exclusive DB slot was requested, granted, and released to the lead after completion.
- No live provider call, source edit, full check or full-suite rerun.
