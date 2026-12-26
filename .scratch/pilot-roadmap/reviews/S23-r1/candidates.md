# S23 round 1 candidates

Head: `7d12af4d838cee81545fb285be1fec9cc9b26167`. Recorder range base: `4daf748fb05e375a93d1c20d00dddacedb2e85ce`. Required pre-existing check base: `1ca76ac785fa34728de4768471ac0b3a241f5586`.

Four candidates after merging S23-R1-L1-2 with S23-R1-L2-1. Proposed severity totals: MAJOR 1, MINOR 3, BLOCKER 0. No reported engagement instance exists at the required baseline; C4 documents an older analogous volume failure separately. The plan-gate questions are contract gaps, not implementation candidates. Votes are kept separately.

# C1

Lenses: L1
Tag: spec-intent / composition-order
Proposed severity: MAJOR
PRE-EXISTING: no (reported S23 engagement instance).
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_monitoring/engagement/method.py` exits 128: the path does not exist at the requested ticket baseline.
Decided-list check: no matching decided finding; no new-evidence exception needed.

# S23-R1-L1-1 — An unknown-time capture suppresses a separate known missing-metric limitation

- Class: `spec-intent` / C2 composition-order; severity: **MAJOR**.
- Location: `src/smi_monitoring/engagement/method.py:267` (the guarded `metric_value_missing` insertion at lines 268–269).
- Input: **real**. Both windows are created by `RecentMonitoring.poll` from documented offline fixture JSON. No SQL tampering is used. Definition D uses `missing_value_policy="withhold"`. Detection has three measured in-band posts with likes 15, 20, 22; a fourth measured in-band post has only `repost_count`; a fifth has likes 10 and null `metric_measured_at`. Baseline is fixture F's five measured posts.
- Expected: contract AC3 requires the sorted distinct list of **each** applicable limitation. `measurement_time_unknown` applies to the fifth capture, and `metric_value_missing` applies because the fourth capture produces `missing=1` under `withhold`. Expected limitations are `["measurement_time_unknown", "metric_value_missing"]`. This is also stated independently by `docs/monitoring.md:400` and `:410`, and S23-Q6 says any missing value in the band gives `metric_value_missing`.
- Actual: the guard skips the missing-value rule whenever any capture has an unknown time. The persisted/read assessment lists only `measurement_time_unknown`, even though its known sample has exactly three members and its known missing count is one. Fixing only the unknown-time capture would reveal another readiness refusal that the first assessment failed to report.
- Reproduction: focused failing test `l1_method_probe.py::test_unknown_capture_does_not_mask_a_known_missing_metric` in this OUT directory, using the real producer and public `EngagementAlerts.assess`. Command run:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q --rootdir=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l1-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l1_method_probe.py
```

Literal relevant output (managed run `review-20261227041341-41639`):

```text
{"input": "real offline poll fixture", "limitations": ["measurement_time_unknown"], "missing": 1, "outcome": "not_assessable", "sample": 3, "unknown_time": true}
E       AssertionError: assert ['measurement_time_unknown'] == ['measurement...alue_missing']
E         Right contains one more item: 'metric_value_missing'
```

- Every instance found: the single shared `window_limitations` guard applies to either baseline or detection and both engagement versions; it is reached by initial assessment evaluation, current assessment reads and history window evaluation. The reported failure is the omitted `metric_value_missing` when another capture has an unknown time; it does not claim that an entirely unknown sample must add the sample-minimum code (E39 fixes that separate expected list).
- Decided-list overlap: none. E25 and E28 test unknown time and a known missing metric separately; E39 concerns an entirely unknown-time live pair. This probe combines independent known missing evidence and one unknown-time capture in the same otherwise complete real window.


# C2

Lenses: L1, L2
Tag: hostile-input / spec-intent
Proposed severity: MINOR
PRE-EXISTING: no (reported S23 engagement instance).
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_monitoring/engagement/store.py` exits 128: the path does not exist at the requested ticket baseline.
Decided-list check: no matching decided finding; no new-evidence exception needed.

# S23-R1-L1-2 — Unreadable pinned method fields leave the derived comparison active

- Class: `spec-intent` / C3 hostile-input stored-value read; severity: **MINOR** (synthetic-only input).
- Location: `src/smi_monitoring/engagement/store.py:240`; related incomplete validation is `src/smi_monitoring/engagement/method.py:119` (`stored_version`) and `:125` (`stored_definition`).
- Input: **synthetic**. A real assessment is produced from fixture F through MC7, then SQL changes one pinned method field to the boolean `false`. No documented producer writes this damaged field.
- Expected: AC6: “A stored method document, limitations list or definition that cannot be read ... gives the unreadable marker in its own key and a null comparison.” The pinned method document of AC4 fixes the fields `name`, `significance` and `uncertainty`. Each supplied boolean is refused by its MR8 reader and therefore makes that method field unreadable; the comparison must be null.
- Actual: MR8 correctly marks the damaged method leaf unreadable but retains both medians, their increase/ratio and the comparison label. The owner checks only version and definition before reevaluation, so it cannot withhold when another required method field is unreadable.
- Reproduction: `l1_method_probe.py::test_method_damage_withholds_comparison[name]`, `[significance]`, `[uncertainty]` in OUT. Each calls real `RecentMonitoring.poll`, MC7 and MR8 over PostgreSQL; only the intervening corruption is synthetic. Command run:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q -k method_damage --rootdir=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l1-method-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l1_method_probe.py
```

Literal relevant output (managed run `review-20261227041457-43074`; leading pytest progress `F` omitted between printed JSON records):

```text
{"baseline_value": 3, "comparison_present": true, "detection_value": 15, "field": "name", "http": 200, "method_field": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
{"baseline_value": 3, "comparison_present": true, "detection_value": 15, "field": "significance", "http": 200, "method_field": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
{"baseline_value": 3, "comparison_present": true, "detection_value": 15, "field": "uncertainty", "http": 200, "method_field": {"code": "monitoring_value_unreadable", "state": "unreadable"}}
E       AssertionError: assert {'statistic': 'median', 'metric': 'like_count', 'unit': 'likes', 'age_basis': 'measured', ...} is None
3 failed, 1 deselected, 2 warnings in 2.30s
```

- Every instance found: all three required method fields that `stored_version` / `stored_definition` ignore: `name`, `significance`, `uncertainty`. Their common `_read` gate supplies the assessment public read, duplicate assessment returns, notifications and the MR8 projection. The reproduction independently tests each of the three fields, not only one representative.
- Decided-list overlap: none. E64 damages the whole method document or its version; E65/E154 damage the definition. They do not cover these other three required pinned fields.





- Class: `hostile-input` (C3.7).
- Severity: MINOR (synthetic-only input cap).
- Location: `src/smi_monitoring/engagement/store.py:240`; projection confirms damage at `src/smi_review/monitoring_reads.py:416`.
- Expected: S23 contract AC6: “A stored method document, limitations list or definition that cannot be read ... gives the unreadable marker in its own key and a null comparison.” Spec §Failure also says method invalidity removes derived comparison values.
- Actual: the owner validates the version and definition, then evaluates even when the pinned method's `name`, `significance` or `uncertainty` is unreadable. MR8 marks the damaged method leaf but still returns baseline and detection median values. In particular a damaged significance policy remains accompanied by a current numerical engagement comparison.
- Input label: **synthetic corruption, real PostgreSQL execution and real MR8 route**. The fixture and initial assessment are created through `RecentMonitoring.poll` and `EngagementAlerts.assess`; SQL then tampers that produced assessment. No documented producer emits the invalid method fields.
- All reproduced instances: each of `method.name`, `method.significance`, and `method.uncertainty`, with each value JSON `null`, `[]`, `{}`, and `"unknown-code"` (12 cases). Each gives HTTP 200, the unreadable marker at that leaf, and a non-null comparison. The shared `_read` branch is also the implementation used by owner assessment reads, saved-request/pair replies, assessment pages, alert reads, newest assessments and notifications.
- Reproduction: the probe restores the original produced method, executes `UPDATE monitoring_engagement_assessments SET method=jsonb_set(method,ARRAY[%s],%s::jsonb)` with the field/value above, and calls `ApiRouter` via the existing `M1._send('GET', '/assessments/engagement/' + identity)` helper.

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l2_probe.py
```

Literal output (one complete representative line; all 12 are retained in the run log):

```text
method.significance=[] {"status": 200, "error": null, "method": {"name": "matched_age_native_engagement", "version": "matched-age-engagement-live-page-v1", "definition": {"platform": "x", "metric": "like_count", "unit": "likes", "statistic": "median", "reference_age_seconds": 3600, "age_tolerance_seconds": 900, "indexing_delay_seconds": 600, "minimum_sample_posts": 3, "minimum_increase": 5, "minimum_ratio": 2, "missing_value_policy": "exclude"}, "significance": {"state": "unreadable", "code": "monitoring_value_unreadable"}, "uncertainty": "sample_not_population"}, "comparison": {"baseline": 3, "detection": 15}}
```


# C3

Lenses: L2
Tag: hostile-input
Proposed severity: MINOR
PRE-EXISTING: no (reported S23 engagement instance).
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_monitoring/engagement/store.py` exits 128: the path does not exist at the requested ticket baseline.
Decided-list check: no matching decided finding; no new-evidence exception needed.

- Class: `hostile-input` (C3.7).
- Severity: MINOR (synthetic-only input cap).
- Location: `src/smi_monitoring/engagement/store.py:382` (ordinary cursor fetching `l.created_at`); public inbox caller `src/smi_review/app.py:246`.
- Expected: the public read must survive damaged stored values (review request scope (e), catalog C3.7). S23 contract AC7 defines `notifications(actor)` as a retained-notification read; AC11 requires damaged displayed values to show unreadable text. The shared `marked_cursor` already supports unreadable PostgreSQL timestamps, as used by the assessment reader.
- Actual: the notification query uses `connection.execute` rather than the tolerant cursor. A PostgreSQL-valid timestamp outside Python's range raises `psycopg.DataError` during `fetchall`, before an unreadable value can reach the read boundary. The new public notification read does not return its list; `/inbox` invokes that same read unconditionally.
- Input label: **synthetic corruption, real PostgreSQL execution and real public `EngagementAlerts.notifications` path**. An ordinary produced alert is changed with SQL. No documented engagement producer writes these timestamp values.
- All reproduced instances: `monitoring_engagement_alerts.created_at` set to `10000-01-01T00:00:00Z`, `0001-01-01T00:00:00+05:00`, `9999-12-31T23:59:59-05:00`, or `infinity`. The assessment `recorded_at` controls with the same four values successfully returned MR8 and paged MR7, including following their emitted cursors; this failure is specific to the notification query's additional stored-time fetch.
- Reproduction: run the same probe command above. It first creates an engagement alert through the real owner, executes `UPDATE monitoring_engagement_alerts SET created_at=%s::timestamptz`, and calls `m1.engagement.notifications(OPERATOR)`.

Literal output:

```text
notifications created_at=10000-01-01T00:00:00Z DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
notifications created_at=0001-01-01T00:00:00+05:00 DataError timestamp too small (before year 1): '0001-12-31 19:00:00+00 BC'
notifications created_at=9999-12-31T23:59:59-05:00 DataError timestamp too large (after year 10K): '10000-01-01 04:59:59+00'
notifications created_at=infinity DataError timestamp too large (after year 10K): 'infinity'
```


# C4

Lenses: L3
Tag: composition-order
Proposed severity: MINOR
PRE-EXISTING: no (reported S23 engagement instance).
Baseline check: `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_runtime/runtime.py` contains no engagement component or `_engagement` path. It contains the analogous `_volume` page/deadline return. That older volume instance is PRE-EXISTING and outside this candidate; the reported engagement instance is new in S23.
Decided-list check: no matching decided finding; no new-evidence exception needed.

# S23-R1-L3-1

- Class: `composition-order`
- Severity: MINOR (synthetic boundary instrumentation only)
- Location: `src/smi_runtime/runtime.py:525`–`527`; the page cursor also resets at `:490` on every invocation.
- Expected: contract AC8 requires the engagement step to walk collected windows and call `assess` for each unrequested pair; harness edge-case catalog C2.8 explicitly requires that an owner-read page not hide the wanted item and that a deadline at a page boundary still count unread candidates as waiting. A next-page unassessed pair must not disappear from the component's outstanding-work indication. A bounded walk must permit later pairs to advance across ticks.
- Actual: when all pairs in the current page are already requested and the deadline expires during the `requested` read, `pending` is empty. The code takes the page-boundary return with `waiting == 0`, even though `page['next']` names further windows. It reports `healthy` with zero attempted/waiting work. The next tick starts at `after=None`, so repeated expiry while reading that prefix repeatedly hides the later pair.
- Reproduction classification: **synthetic**, hence MINOR at most. The three windows, polling occurrences and the saved first engagement assessment are produced by real public owners through the installed `Live` test helper with simulated HTTPS. The probe reduces the production `VOLUME_PAGE` constant from 1,000 to 2, and advances the injected monotonic clock by two seconds after the real `engagement.requested` read. This is a reduced boundary proof, not a reproduction at the production 1,000-window bound or a measurement of production query latency.

Reproduction file: `/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/test_l3_page_probe.py`.

Exact command (exclusive database slot granted by the parent before launch and released after exit):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/l3-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/f2eccdf01d2148a8961053bbac574375/dispatches/S23-r1-review/test_l3_page_probe.py
```

Literal relevant output (managed run `review-20261227041234-40052`):

```text
tick 1 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
tick 2 {'state': 'healthy', 'attempted': 0, 'waiting': 0, 'failed': 0}
third_window_pair_still_unassessed True
>       assert result['waiting'] >= 1
E       assert 0 >= 1
1 failed, 4 warnings in 7.19s
```

All known instances and base limits:

- The new engagement path is `src/smi_runtime/runtime.py:490,525–527`.
- The volume template at `src/smi_runtime/runtime.py:478–480` has the same return pattern. `git show 03400ef7e483d04f492b765ee41441cfb0e66faf:src/smi_runtime/runtime.py` confirms that this volume behavior already exists at the ticket base. `git diff 4daf748fb05e375a93d1c20d00dddacedb2e85ce HEAD -- src/smi_runtime/runtime.py` confirms that volume is unchanged and engagement newly copies the pattern. The candidate concerns the new engagement method only; it makes no claim that S23 regressed volume.
- No stronger production-bound reproduction or new evidence about any decided point is claimed.
