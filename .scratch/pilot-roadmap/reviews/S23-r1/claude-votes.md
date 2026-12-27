# S23 round 1 blind votes

Each voter was a fresh independent agent with no inherited context. Each saw only its candidate and approved neutral inputs. Database commands were serialized by the parent through the managed review wrapper.

## C1 — claude-1

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- Review HEAD: `7d12af4d838cee81545fb285be1fec9cc9b26167`; `git status --short` returned no output after the probe.
- AC3 requires the sorted distinct list of **each** applicable limitation; Q6 requires `metric_value_missing` for any in-band missing value under `withhold`. Neither makes this contingent on every other capture having a known time.
- `src/smi_monitoring/engagement/method.py:267` skips the known missing-value rule at lines 268–269 whenever an unrelated capture sets `measurement_time_unknown`.
- My independent probe uses existing `Engagement.window` to collect actual offline fixture JSON through `RecentMonitoring.poll`, then public `EngagementAlerts.assess` and a fresh owner read. No SQL mutation; this is a documented reachable producer path, not synthetic-only input.
- Baseline likes: 2,3,4,5,6. Detection: three measured likes 11,19,31; one measured capture with only `repost_count=7`; one separate likes=9 capture with no measurement time. Policy is `withhold`, minimum sample 3.
- Probe: `vote-C1-claude-1/test_independent_c1.py`; run through the required managed wrapper with `uv run --locked python -B -m pytest -p no:cacheprovider -s -q`, OUT rootdir/basetemp. Managed run `review-20261227042001-48298`, exit 1.
- Literal output:
```text
{"assess_limitations": ["measurement_time_unknown"], "known_missing": 1, "known_sample": 3, "outcome": "not_assessable", "read_limitations": ["measurement_time_unknown"], "unknown_time": true, "version": "matched-age-engagement-v1"}
F{"assess_limitations": ["measurement_time_unknown"], "known_missing": 1, "known_sample": 3, "outcome": "not_assessable", "read_limitations": ["measurement_time_unknown"], "unknown_time": true, "version": "matched-age-engagement-live-page-v1"}
E       AssertionError: assert ['measurement_time_unknown'] == ['measurement...alue_missing']
E         Right contains one more item: 'metric_value_missing'
2 failed, 1 warning in 1.47s
```
- Expected for both versions: `["measurement_time_unknown", "metric_value_missing"]`. The known sample meets its minimum; the reproduction makes no claim about reporting sample-minimum limitations for wholly unknown samples (E39).
- One shared guard affects either window; `store.py:187`, `:241`, `:329` use it through initial evaluation, current reads, and window/history results. This is a wrong readiness result on covered reachable input, hence MAJOR.

## C1 — claude-2

Vote: REAL
Severity: MAJOR
own_repro: true

AC3 requires “the sorted, distinct list of each limitation that applies”; its `metric_value_missing` rule is policy `withhold` and `missing` > 0. Binding S23-Q6 says any missing value in the band gives that code. Neither condition exempts windows with a separate unknown-time capture.
At `src/smi_monitoring/engagement/method.py:267–269`, an unknown time skips the known missing-value rule. The shared helper affects both versions, either window, initial assessment, current reads and history evaluation.
My independent probe uses `RecentMonitoring.poll` through the tracked offline fixture builder, then public `EngagementAlerts.assess` and `assessment`; SQL only reads the persisted limitation list. Thus this is real documented input, with no tampering. The minimum sample remains satisfied (3), avoiding the separate E39 unknown-sample case.
The missing-only and unknown-only controls return their respective expected codes. Combining them omits `metric_value_missing` identically in storage, the command response and the subsequent read under V1 and LIVE_PAGE.
The path is absent at required baseline `1ca76ac785fa34728de4768471ac0b3a241f5586` (git show exit 128) and added in the review range. No matching decided exemption applies.

Probe: `vote-C1-claude-2/test_c1_independent.py::test_each_independent_limitation_survives_composition`.
Command (cwd pinned review tree):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q --rootdir=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C1-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C1-claude-2/pytest-tmp-retry /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C1-claude-2/test_c1_independent.py
```
Literal output (managed run `review-20261227042154-50984`, exit 1; full output in `vote-C1-claude-2/pytest-output.log`):
```text
{"assess": ["measurement_time_unknown"], "case": "combined", "missing": 1, "outcome": "not_assessable", "read": ["measurement_time_unknown"], "sample": 3, "stored": ["measurement_time_unknown"], "unknown_time": true, "version": "matched-age-engagement-v1"}
{"assess": ["measurement_time_unknown"], "case": "combined", "missing": 1, "outcome": "not_assessable", "read": ["measurement_time_unknown"], "sample": 3, "stored": ["measurement_time_unknown"], "unknown_time": true, "version": "matched-age-engagement-live-page-v1"}
E         {'combined': ['measurement_time_unknown']} != {'combined': ['measurement_time_unknown', 'metric_value_missing']}
2 failed, 1 warning in 1.69s
```
The first attempt failed in my fixture setup with `recent_x_capture_conflict` because I reused capture IDs across control windows; `repro.log` preserves it. The corrected retry gives each window distinct IDs. Source `git status --short` remains empty.

## C2 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

AC4 pins method.name, significance and uncertainty to fixed codes. AC6 requires an unreadable stored method to yield its unreadable marker and a null comparison; S23 §Failure independently requires method invalidity to remove derived comparison values. These required fields are unreadable when set to false, as MR8 itself confirms.
At src/smi_monitoring/engagement/store.py:240, evaluation depends on the stored version and definition, but omits validity of those other three fields. MR8 marks each corrupted field unreadable while serving its current numerical comparison.
My probe independently creates fixture F through RecentMonitoring.poll and the assessment through MC7, restores the produced method before separately corrupting each leaf, then reads each through MR8. Only the SQL corruption is synthetic, so MINOR is the severity cap. This module is absent at required baseline 1ca76ac785fa34728de4768471ac0b3a241f5586; this is an S23 instance.
Probe: vote-C2-claude-1/probe.py; literal output retained in vote-C2-claude-1/probe-stdout.log. Managed run review-20261227042033-49138, pinned head 7d12af4d838cee81545fb285be1fec9cc9b26167.
Command (from source cwd):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q --rootdir=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-1/tmp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-1/probe.py
```
Literal output:
```text
{"baseline": 3, "comparison_is_null": false, "detection": 15, "field": "name", "status": 200, "unreadable": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
{"baseline": 3, "comparison_is_null": false, "detection": 15, "field": "significance", "status": 200, "unreadable": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
{"baseline": 3, "comparison_is_null": false, "detection": 15, "field": "uncertainty", "status": 200, "unreadable": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
E       AssertionError: AC6 requires a null comparison for unreadable pinned method fields
1 failed, 2 warnings in 1.57s
```

## C2 — claude-2

Vote: REAL
Severity: MINOR
Own reproduction: true
AC4 pins method.name, significance and uncertainty; AC6 requires an unreadable stored method to yield a null comparison. S23 §Failure also removes derived comparison values on method invalidity.
At pinned HEAD 7d12af4d838cee81545fb285be1fec9cc9b26167, store.py:240 evaluates after checking only stored_version and stored_definition (method.py:119,125). MR8's monitoring_reads.py:416 independently marks the other pinned leaves unreadable.
My independent probe creates fixture F through RecentMonitoring.poll, creates the assessment through MC7, then corrupts exactly one produced method leaf through SQL and reads MR8 through ApiRouter.
All three leaves × five values (false, null, [], {}, "unknown-code") reproduce: HTTP 200, leaf unreadable, comparison still present with baseline 3 and detection 15. The undamaged control has a readable comparison.
This is synthetic corruption: no documented producer writes these damaged leaves. MINOR is the applicable severity cap. The new engagement module is absent at preexisting-check base 1ca76ac785fa34728de4768471ac0b3a241f5586; no decided point permits this behavior.
Probe: vote-C2-claude-2/test_independent_method.py; complete literal output: vote-C2-claude-2/pytest-output.log; managed run review-20261227042253-52906.
Command: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c /dev/null -p no:cacheprovider -s -q --rootdir=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-2/tmp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C2-claude-2/test_independent_method.py
Literal representative output:
```text
{"control": "valid_method", "comparison_present": true}
{"baseline": 3, "comparison_present": true, "damage": false, "detection": 15, "field": "name", "method_leaf": {"code": "monitoring_value_unreadable", "state": "unreadable"}, "status": 200}
{"baseline": 3, "comparison_present": true, "damage": [], "detection": 15, "field": "significance", "method_leaf": {"code": "monitoring_value_unreadable", "state": "unreadable"}, "status": 200}
{"baseline": 3, "comparison_present": true, "damage": "unknown-code", "detection": 15, "field": "uncertainty", "method_leaf": {"code": "monitoring_value_unreadable", "state": "unreadable"}, "status": 200}
E       AssertionError: AC6 requires null comparison for unreadable pinned method leaves: 15 cases retained it
1 failed, 2 warnings in 1.85s
```
Source git status remained clean; database slot released after command exit.

## C3 — claude-1

# C3 — REAL / MINOR

- Own reproduction: true, at pinned HEAD `7d12af4d838cee81545fb285be1fec9cc9b26167`.
- Requirement: catalog C3.7 requires stored-value reads to return without driver decode exceptions; AC7 requires retained notifications and AC11 requires damaged displayed values to show unreadable text.
- `src/smi_monitoring/engagement/store.py:382` fetches `l.created_at` through the ordinary connection cursor, which cannot decode these PostgreSQL-valid values. `/inbox` calls this read unconditionally at `src/smi_review/app.py:246`.
- My probe creates fixture windows through RecentMonitoring and an alert through EngagementAlerts.assess, verifies the normal notification, then changes only the produced alert's timestamp using SQL.
- Input is synthetic corruption: no documented producer writes these timestamps. MINOR applies under REVIEW.md's synthetic-input cap.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C3-claude-1/probe.py`
- Exit 0; source SHA matched; isolated schema dropped; source `git status --porcelain` remained empty. This engagement store is absent at preexisting-check base `1ca76ac785fa34728de4768471ac0b3a241f5586`.
- Full own artifacts: `vote-C3-claude-1/probe.py`, `vote-C3-claude-1/probe-output.txt`; managed run `review-20261227042332-54327`.

Literal output:
```text
produced alert: significant_change; normal notifications=1
notifications created_at=10000-01-01T00:00:00Z: DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
notifications created_at=0001-01-01T00:00:00+05:00: DataError: timestamp too small (before year 1): '0001-12-31 19:00:00+00 BC'
notifications created_at=9999-12-31T23:59:59-05:00: DataError: timestamp too large (after year 10K): '10000-01-01 04:59:59+00'
notifications created_at=infinity: DataError: timestamp too large (after year 10K): 'infinity'
cleanup: isolated schema dropped
```

## C3 — claude-2

# C3 — REAL / MINOR

- Own reproduction: true, at pinned HEAD `7d12af4d838cee81545fb285be1fec9cc9b26167`.
- C3.7 explicitly requires the public read to return on out-of-range stored timestamps, including driver decoding; AC7 exposes `notifications(actor)` and `/inbox` consumes it.
- `src/smi_monitoring/engagement/store.py:382` fetches `l.created_at` with an ordinary cursor; `/inbox` calls this reader at `src/smi_review/app.py:246`.
- Independent probe uses real `RecentMonitoring.poll` windows and `EngagementAlerts.assess` to create one significant alert, then SQL changes only its `created_at`.
- Synthetic-only corruption: no documented engagement producer emits these times; MINOR cap applies. No matching exemption in the decided points.
- All four claimed variants reproduced. Literal output:
```text
control: owner-produced alert; notifications=1
created_at=10000-01-01T00:00:00Z: DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
created_at=0001-01-01T00:00:00+05:00: DataError: timestamp too small (before year 1): '0001-12-31 19:00:00+00 BC'
created_at=9999-12-31T23:59:59-05:00: DataError: timestamp too large (after year 10K): '10000-01-01 04:59:59+00'
created_at=infinity: DataError: timestamp too large (after year 10K): 'infinity'
recovery: restored timestamp; notifications=1
1 passed, 1 warning in 1.26s
```
- Probe, exact command and full output: `vote-C3-claude-2/{test_c3_probe.py,command.txt,repro.log}`. Managed run `review-20261227042430-55729`, exit 0; test asserts all four observed failures.
- New S23 path: absent at preexisting-check base `1ca76ac785fa34728de4768471ac0b3a241f5586`; added in the review range. Source `git status --short` remains empty.

## C4 — claude-1

# C4 — REAL, MINOR

At pinned HEAD `7d12af4d838cee81545fb285be1fec9cc9b26167`, I independently reproduced C4.
AC8 requires assessment of unrequested collected pairs; edge-case catalog C2.8 explicitly requires unread candidates to count as waiting at a page-boundary deadline.
`src/smi_runtime/runtime.py:490` resets traversal each invocation; lines 525–527 return on an expired deadline without accounting for the non-null next cursor.
Own reproduction: `vote-C4-claude-1/test_page_boundary.py`; full literal output: `vote-C4-claude-1/pytest-output.log`.
The probe creates three windows through real polling with simulated HTTPS and saves the first pair through real `engagement.assess`.
It changes `VOLUME_PAGE` to 2 and advances the injected monotonic clock by 2 seconds after the real `requested` read; this is synthetic boundary instrumentation, hence MINOR at most.
Command (parent granted exclusive DB slot):
`PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C4-claude-1/basetemp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/vote-C4-claude-1/test_page_boundary.py`
Managed run `review-20261227042524-56951`, literal output:
```text
expired_tick 1 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
expired_tick 2 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
visited_pages [(None, 2, True), (None, 2, True)]
third_pair_unassessed True
restored_budget {'state': 'healthy', 'attempted': 1, 'waiting': 0, 'failed': 0}
E       AssertionError: Unread next-page pair must count as waiting
1 failed, 4 warnings in 2.19s
```
Restoring the read budget in the same runtime provides a positive control: the hidden pair is reachable and assessed exactly once.
The analogous volume behavior predates this ticket (confirmed at preexisting-check base); diff base to HEAD adds the engagement instance. No other candidate is judged here.
Source `git status --short` stayed empty; DB slot released after command exit.

## C4 — claude-2

Vote: REAL
Severity: MINOR
Own reproduction: true

Evidence:
- AC8 requires the engagement page walk and assessment of each unrequested pair; catalog C2.8 expressly requires unread candidates to count as waiting at a page-boundary deadline.
- At pinned HEAD, `src/smi_runtime/runtime.py:525–527` returns on expiry with a non-null next cursor but never counts that unread page. `:490` resets the cursor next invocation.
- My probe uses real `RecentPolling`/`EngagementAlerts` owners and simulated HTTPS, saving three windows and the first pair through public operations.
- Synthetic instrumentation: `VOLUME_PAGE=2`; advance injected monotonic time by two seconds immediately after the real `requested` read; use admitted one-second tick bounds.
- The first page contains two windows and a next cursor. Its sole pair is already requested; the next page contains the unrequested third-window pair.
- Reproduction: `vote-C4-claude-2/test_boundary.py`; literal output retained in `vote-C4-claude-2/probe.log`.
- Ran via the managed review DB wrapper with `uv run --locked python -B -m pytest -q -s -p no:cacheprovider`, external probe and external basetemp, under the parent-granted exclusive DB slot.
- Managed run: `review-20261227042551-57596`; exit 0, `1 passed, 4 warnings in 2.15s`.
```text
boundary_tick 1 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
boundary_tick 2 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
page_starts [None, None]
later_pair_still_unrequested True
without_deadline_expiry {'state': 'healthy', 'attempted': 1, 'waiting': 0, 'failed': 0}
```
- Recovery control proves the hidden pair is assessable: remove timing instrumentation and the same runtime assesses it. This does not establish production query latency or production-bound starvation; MINOR is appropriate.
- The diff adds this engagement instance. The analogous volume return is already present at check base `1ca76ac7` and is excluded from this vote. Source git status remains clean.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
