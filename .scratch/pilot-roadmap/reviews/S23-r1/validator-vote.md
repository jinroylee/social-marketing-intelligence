# S23 round 1: validator vote

Head `7d12af4d838cee81545fb285be1fec9cc9b26167` (detached; `git branch --show-current` prints an empty line). Tree clean before and after.

| Candidate | Vote | Severity | Own reproduction | Input |
| --- | --- | --- | --- | --- |
| C1 | REAL | MAJOR | yes | real |
| C2 | REAL | MINOR | yes | synthetic |
| C3 | REAL | MINOR | yes | synthetic |
| C4 | REAL | MINOR | yes | rare; the long window history was built with SQL |

The four candidates have four different root causes. Each has its own correction instruction.

Evidence run: managed run `validator-20261227043219-68157`, 11 probes passed. The probes print facts and assert no expected product value. They use the real owners, PostgreSQL and simulated X HTTPS. SQL changes stored rows only where stated. `src/smi_monitoring/engagement/` holds no file at `1ca76ac7` or at `4daf748f`, so C1 to C3 are new in S23. The C4 engagement step is also new in S23.

**Trial of the C1 and C2 instructions.** I patched the two behaviours at run time, outside the tree, and ran the S23 test files that they reach. The trial wrapped `stored_definition` as `store.py` sees it, so it also touched `_newest`; the C2 instruction is narrower.

- Run `validator-20261227043315-68954`: 216 passed, 75 errors, no failed assertion. The errors are lost database connections (`psycopg.OperationalError`, port 6543, the known limit in `S23-decided.md`). `test_s23_engagement_limits.py`, `_statistic.py`, `_storage.py` and `_method.py` passed completely.
- Run `validator-20261227043631-70729`: the files with errors again, `test_s23_m1_routes.py` and my C1 to C3 probes: 98 passed, no error.
- With the patches, each C1 case lists both codes and each damaged C2 case has a null comparison. No contract row in these files conflicts with C1 or C2.
- I did not try corrections for C3 or C4, and I did not run the proposed regression tests.

## C1: REAL, MAJOR

**Severity reason.** AC3 fails: "The result is `not_assessable` with the sorted, distinct list of each limitation that applies", with "`metric_value_missing` (Q6): policy `withhold` and `missing` > 0 in the window". The input is reachable: an ordinary offline import through `RecentMonitoring.poll`, with no SQL. The outcome `not_assessable` is correct; the stored and shown reason list is incomplete.

**Reproduction.** Policy `withhold`. The window has one post with only `repost_count`, one post with a null `metric_measured_at`, and three measured posts (likes 15, 20, 22).

```text
C1 V1         detection  not_assessable  ["measurement_time_unknown"]
C1 LIVE_PAGE  detection  not_assessable  ["measurement_time_unknown"]
C1 V1         baseline   not_assessable  ["measurement_time_unknown"]
C1 LIVE_PAGE  baseline   not_assessable  ["measurement_time_unknown"]
control: missing value only                      ["metric_value_missing"]
control: unknown time only                       ["measurement_time_unknown"]
second trigger: one lost body + one missing      ["source_support_unavailable"]
```

**Cause.** `src/smi_monitoring/engagement/method.py:267` puts the missing-value rule and the sample-minimum rule under one guard. The guard has two triggers: `measurement_time_unknown` and `source_support_unavailable`. The candidate names only the first. The second hides the same code when a different member has no body at assess time (I removed that body with SQL).

No contract row needs this suppression for `metric_value_missing`. In E25, E26, E37, E39 and E132 the policy is `exclude` or `missing` is 0.

### Correction instruction C1

- **Behaviour (binding: AC3, S23-Q6, `docs/monitoring.md` line 410).** `window_limitations` adds `metric_value_missing` when the policy is `withhold` and `sample.missing` > 0, whatever other limitation the window has. This covers both guard triggers, both windows and both versions.
- **Keep.** `engagement_sample_below_minimum` stays under its guard. E39 needs exactly `["collection_incomplete","measurement_time_unknown"]` with a sample of 0, and E37 needs exactly `["source_support_unavailable"]`. The contract does not settle a window with some unknown times and a known sample below the minimum; do not change that case in this correction.
- **Failing test first.** `tests/test_s23_engagement_statistic.py::test_e28_a_missing_value_is_listed_beside_an_unknown_time`, for V1 and LIVE_PAGE and for detection and baseline.
  - Input: definition D with `missing_value_policy='withhold'`; the affected window holds `Post(n, None, metrics={'repost_count': 4})`, `Post(n+1, 10, measured=False)` and likes 15, 20, 22; the other window is the fixture F window.
  - Expected: `not_assessable`, `['measurement_time_unknown', 'metric_value_missing']`.
  - Second case: one member with no body and one member with no `like_count`. Expected: `['metric_value_missing', 'source_support_unavailable']`.
- **Scope limits.** Change only the guard in `window_limitations` and its comment. Do not change `window_sample`, the input digest, the reads after lost support (S23-G20) or the volume owner.

## C2: REAL, MINOR

**Severity reason.** AC6 fails: "A stored method document, limitations list or definition that cannot be read ... gives the unreadable marker in its own key and a null comparison." The input is synthetic: no producer writes these values, so MINOR is the maximum.

**Reproduction.** Fixture F, MC7, then one field of the stored method changed with SQL. All reads gave HTTP 200.

```text
name / significance / uncertainty = false, null, [], {}, "unknown-code", or absent (18 cases):
    the leaf is unreadable, comparison 3 -> 15 stays, support "available",
    notification "Synthetic sample engagement threshold crossed: median likes 3 -> 15. ..."
the same fields = a 5,000-digit integer:  whole document unreadable, comparison null
control: definition false or absent:      definition unreadable, comparison null
control: version false or absent:         method_version_unsupported, comparison null
```

**Requirement check.** AC4 defines the pinned method document as `name`, `version`, `definition`, `significance` and `uncertainty`. MR8 itself refuses the damaged leaf. Spec section "Failure and recovery" also says "Method invalidity and current-policy loss remove derived comparison values."

**Counter-reading.** One can read "method document" in AC6 as only the whole document. The installed volume MR8 also keeps its comparison when I damage these three fields. The three fields do not change the calculated numbers. I vote REAL because AC6 and the spec both point to a null comparison, and no engagement row allows a comparison beside an unreadable method field.

### Correction instruction C2

- **Behaviour (binding: AC4, AC6).** When the stored `name`, `significance` or `uncertainty` is not the value of AC4 (`METHOD_NAME`, `SIGNIFICANCE`, `UNCERTAINTY` in `engagement/method.py`), `EngagementAlerts._read` returns `comparison` null. MR8 keeps the unreadable marker in that leaf. The read stays 200, and the stored outcome and limitations stay.
- **As E65 does (binding by analogy with an unreadable definition).** Add no computed limitation, and leave `current_support` to the window support. The notification then has the AC7 sentence for a null comparison.
- **Where.** The decision belongs in the `_read` gate of `engagement/store.py`. Do not put it inside `stored_definition`: `smi_review/monitoring_reads.py` calls that function with only `{'definition': value}`, and `_newest` uses it for the S23-G21 rule, which compares only the definition.
- **Failing test first.** `tests/test_s23_m1_routes.py::test_e64_an_unreadable_method_field_withholds_the_comparison`.
  - Input: fixture F saved through MC7; for each of the three fields, `jsonb_set` with `false`, `null`, `[]`, `{}` and `"unknown-code"`, and the field removed.
  - Expected for each: MR8 200; `method_document.<field>` is the unreadable marker; the other fields keep their values; `comparison` is null; `outcome` is `significant_change`; the `evidence` statement is `counts_unavailable`; the notification has the support-lost sentence.
  - Control: the unchanged document gives baseline 3 and detection 15.
- **Scope limits.** Engagement owner only. Do not change the volume or controversy reads (AC15), the MR8 readers or any code list. Refusing extra keys in the document is non-binding.

## C3: REAL, MINOR

**Severity reason.** AC7 fails on the damaged row: "`notifications(actor)` gives the newest 100". Catalog C3.7 requires for a damaged stored time that "the public read returns" and "nothing raises at the driver decode". The input is synthetic: no producer writes these times, so MINOR is the maximum.

**Reproduction.** One real alert, then `monitoring_engagement_alerts.created_at` changed with SQL. `/inbox` was read through the real `ReviewApp` server.

```text
control                             notifications: 1 entry         /inbox 200
created_at=10000-01-01T00:00:00Z    DataError timestamp too large  /inbox 503
created_at=0001-01-01T00:00+05:00   DataError timestamp too small  /inbox 503
created_at=9999-12-31T23:59:59-05   DataError timestamp too large  /inbox 503
created_at=infinity                 DataError timestamp too large  /inbox 503
control: assessment recorded_at with the same four values          /inbox 200
sibling: volume notifications, damaged alert and assessment times  created_at "<unreadable stored json>"
```

The effect is wider than the engagement list: the whole inbox page fails, with its task completions and the volume and semantic alerts.

**Cause.** `src/smi_monitoring/engagement/store.py:382` fetches `l.created_at` with the ordinary cursor. The two sibling owners fetch only the ID there and take the time from their tolerant read.

### Correction instruction C3

- **Behaviour.** `EngagementAlerts.notifications` returns every entry when a stored `created_at` cannot be held by Python, with the unreadable text in that entry's `created_at` only. `/inbox` gives 200 with the engagement entry and its link.
- **How (non-binding).** Fetch the rows with `marked_cursor`, already imported in this file. `iso` returns `DAMAGED` unchanged and the inbox page would print the word `DAMAGED`, so pass the value through `as_text` of `smi_ingestion.stored_json`. That gives the text that the volume notifications show.
- **Failing test first.** `tests/test_s23_app_routes.py::test_ac7_a_damaged_alert_time_keeps_the_inbox`.
  - Input: fixture F assessed; `UPDATE monitoring_engagement_alerts SET created_at=...` with the four values above.
  - Expected for each: `notifications(OPERATOR)` has one entry, with `created_at` equal to `smi_ingestion.stored_json.UNREADABLE` and its `alert_id`, `href`, `message` and `current_support` unchanged; `/inbox` gives 200 and contains "X engagement alert".
  - Control: an undamaged time keeps its ISO text.
- **Scope limits.** Keep the order (`created_at` descending, then ID), the limit of 100, `created_at` as the time source and the empty result without tables. Do not change `inbox_views.py` or the volume and semantic owners.

## C4: REAL, MINOR

**Severity reason.** The deadline count rule fails at a page boundary. S09 contract AC5 says for the window step: "A candidate window not reached before `max_seconds` ... count as waiting". Catalog C2.8 says "a deadline at a page boundary still counts the unread candidates". S23 AC8 is the "S09 extension" of that step. The input is rare but possible: it needs at least 1,000 collected windows (about 42 days of one hourly topic) and a tick that uses its time budget.

**Reproduction, stronger than the candidate.** `VOLUME_PAGE` stays 1,000 and the monotonic clock is real. A simulated X reply takes 1.2 s in a tick with `max_seconds` 1. The pair comes from the runtime; SQL adds older collected windows, with a skipped cadence between them.

```text
997 older windows (the pair is on page 1):
    slow ticks 1 and 2: state waiting, waiting 1       normal tick: attempted 1
1,000 older windows (the pair is on page 2):
    slow ticks 1 and 2: state healthy, waiting 0, no assessment row
    normal tick: attempted 1, one assessment, one alert
```

The same unassessed pair is reported or hidden only by its page position. The work is late, not lost: the first tick with time left assesses it. It stays hidden for as long as each tick uses its budget first.

**Limits of the finding.** The S23 contract has no row for this case, and its AC8 does not repeat the S09 count rule. The volume step has the same return at its page boundary; that instance is pre-existing and outside this ticket.

### Correction instruction C4

- **Behaviour (binding: S09 AC5 count rule, extended by S23 AC8).** When the deadline has passed at the end of a page and `page['next']` is not null, an unassessed pair on a later page counts in `waiting`. With no attempt in that tick, the component state is then `waiting`, not `healthy`. No `assess` call starts after the deadline.
- **How (non-binding).** Continue the page walk after the deadline with reads only, and add each page's pending pairs to `waiting`. A fixed count of 1 for an unread page is simpler, but it reports work when the later pages hold only assessed pairs. Resuming from a saved cursor in the next tick is not required.
- **Failing test first.** `tests/test_s23_engagement_runtime.py::test_ac8_a_deadline_at_a_page_boundary_counts_the_unread_pair`.
  - Input: `smi_runtime.runtime.VOLUME_PAGE` patched to 2; three collected windows, 60 minutes apart; the pair (window 2, window 1) already assessed under its runtime request ID; an injected monotonic clock that passes the deadline during `engagement.requested` of page 1.
  - Expected: `attempted` 0, `waiting` 1, state `waiting`, and no new assessment row. The next tick with time left gives `attempted` 1 and the assessment of window 3.
  - Control: with all three windows on one page, the same deadline also gives `waiting` 1.
- **Scope limits.** Change only `LocalRuntime._engagement`. S23 AC8 says "The volume step does not change", so do not change `_volume`; the coordinator can record its instance separately. Do not change `CALL_RULES`, the reason codes, `VOLUME_PAGE` or `RecentPolling.collected_windows`.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
