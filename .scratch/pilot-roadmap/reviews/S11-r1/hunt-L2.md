# S11 review round 1: lens L2 (hostile input) hunt

Reviewer: fresh L2 hunter. Range: `8ca1200..5781c1e` (src, tests, tools, docs, pyproject.toml, implementation-roadmap). Tree HEAD `f8bd834`.
All probes are in `OUT/scratch-L2/` and ran through the managed wrapper (`--managed review`) from the tree cwd. The `test_*.py` probes ran with
`uv run --locked python -m pytest -q -s -c pyproject.toml --rootdir . -p no:cacheprovider <probe>`. They import the repository's own test helpers on real PostgreSQL.

Summary: 4 findings: 1 MAJOR, 3 MINOR.

---

## S11-RK-L2-1: a valid publication time with an extreme UTC offset makes the policy-ordered collectors raise `OverflowError`, and the task stays non-terminal

- **Class tag:** hostile-input (C3.3/C3.5, an out-of-range value in a source record). text-unicode: no.
- **Severity:** MAJOR. The input is REAL. It comes from an untrusted provider response on the live route, or from an operator-written corpus through the documented `[offline].manifest` path. The result is a worker exception and a task that never ends, not a wrong ordering. The same input without a policy ends normally. If voters consider the value too rare for MAJOR, the floor is MINOR.
- **Location:**
  - `src/smi_ingestion/adapters/selection.py:92`: `published = item.published_at.astimezone(UTC)` in `rank_inputs`, with no guard.
  - Caller `src/smi_ingestion/adapters/keyword_fixture.py:155` (via `_ranked_coverage`, line 179).
  - Caller `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:204` (via `_ranked_coverage`, line 220).
  - `src/smi_ingestion/runner.py:226` catches only `(EvidenceError, OSError, ValueError, KeyError, TypeError)`. `OverflowError` is an `ArithmeticError`, not a `ValueError`, so it propagates out of `OfflineTaskWorker.run_one`.
- **Expected:**
  - AC7/AC8 and S11-G21: an unassessable candidate records the rank inputs that are present and is ordered after the known candidates.
  - R29/R30: hostile record values give "no collector exception".
  - S11 §Failure and recovery: "Partial/malformed/out-of-scope returns keep request/cost history with no invented usable facts".
  - The installed behaviour without a policy is a terminal `discovery_selection_unassessable` outcome. A pinned policy must not turn this input into a crash.
- **Actual:**
  - `parse_time` accepts `0001-01-01T00:00:00+14:00`, `9999-12-31T23:59:59-14:00` and `0001-01-01T00:00:00+23:59`. These are valid ISO 8601 values, and `+14:00` is a real zone offset.
  - When the collector converts the time to UTC for `rank_inputs`, the result is outside `datetime`'s range and Python raises `OverflowError`.
  - On the offline route this happens for any `unassessable` record that has such a `published_at` (for example, no caption). On the live route it happens for a returned record that has such a `create_time` and no `description` (selection `unassessable`).
  - Each later `run_one` raises again. The task stays `ingesting` (offline) or `collecting`/`waiting` (live) with `outcome` None.
- **Reproduction 1 (collector, no DB):** `p1_overflow.py`. It runs a two-record corpus: record a is matched, record b has no caption and the hostile `published_at`.
  ```
  0001-01-01T00:00:00+14:00 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  0001-01-01T00:00:00+14:00 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  9999-12-31T23:59:59-14:00 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  9999-12-31T23:59:59-14:00 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  0001-01-01T00:00:00+23:59 no policy -> [[(1, 'matched')], [(2, 'unassessable')], 'complete']
  0001-01-01T00:00:00+23:59 policy    -> [[(1, 'matched')], 'OverflowError: date value out of range']
  OverflowError is ValueError? False
  ```
- **Reproduction 2 (real worker and PostgreSQL, offline):** `test_p1_worker.py`. It uses the standard fixture plus `record('r9', '0001-01-01T00:00:00+14:00', 7, caption=None)`, with `max_records=100`, and runs the worker twice.
  ```
  without run 1 -> completed partial_update discovery_selection_unassessable
  without run 2 -> completed partial_update discovery_selection_unassessable
  with run 1 -> RAISED OverflowError date value out of range | task status ingesting outcome None selection recorded
  with run 2 -> RAISED OverflowError date value out of range | task status ingesting outcome None selection recorded
  ```
- **Reproduction 3 (real worker, live route, simulated HTTP with the `http_boundary` helper):** `test_p2_live.py`. It uses `post(description=None, create_time='0001-01-01T00:00:00+14:00')`.
  ```
  without run 1 -> failed failure discovery_selection_unassessable http requests 1
  without run 2 -> failed failure discovery_selection_unassessable http requests 1
  with run 1 -> RAISED OverflowError date value out of range | status collecting outcome None http requests 1
  with run 2 -> waiting None None http requests 1
  ```
  On the live route the paid snapshot has already been downloaded when the exception occurs.
- **All instances found:**
  - `rank_inputs` is the only unguarded UTC conversion in the range. It is called from both collectors (lines above).
  - `bucket()` uses `.timestamp()`. That does not overflow for aware datetimes.
  - `_rank_projection` in `support/reader.py:450` already catches `OverflowError`.
  - With a proposal window at the edge of the calendar (accepted by `validate_keyword_scope`, which bounds only the width), a `matched` known candidate reaches the same line.
- **Not on the decided list.** KL1 is about >4300-digit numbers in stored coverage at read time. This finding is a collector exception at write time on a valid timestamp.

---

## S11-RK-L2-2: the recency bucket is not `floor(epoch seconds / width)` for times before 1970 with fractional seconds, or for far-future times with microseconds

- **Class tag:** hostile-input (C3.3, boundary arithmetic).
- **Severity:** MINOR. The input is SYNTHETIC: no realistic TikTok post predates 1970 or is dated year 9999. A proposal window and corpus that produce it are accepted by the documented paths.
- **Location:** `src/smi_ingestion/adapters/selection.py:67`: `return int(published_at.timestamp()) // (days * 86400)`.
- **Expected:** AC7 says the sort key is `floor(published_at_epoch_seconds / (recency_bucket_days × 86400))`. `docs/tasks.md:225` says the same. AC8 says `rank_inputs.recency_bucket` records that bucket.
- **Actual:**
  - `int()` truncates toward zero, so a negative non-integer timestamp is rounded up before the floor division.
  - `.timestamp()` is a float, so year-9999 microseconds round up to the next second.
  - Either way the bucket is one too high, and this can change the order between two known candidates.
- **Reproduction:** `p4_bucket.py`. It calls the real `bucket` and `rank`.
  ```
  1969-12-31T23:59:59.500000Z code bucket 0 exact floor -1
  1969-12-31T00:00:00Z code bucket -1 exact floor -1
  9999-12-31T23:59:59.999999Z code bucket 2932897 exact floor 2932896
  2026-10-30T23:59:59.999999Z code bucket 20756 exact floor 20756
  rank order (code): [1, 2] (contract: [2, 1])
  ```
  In the `rank` case:
  - Candidate 1 is `1969-12-31T23:59:59.5Z` with views 10. Its contract bucket is -1.
  - Candidate 2 is `1970-01-01T00:00:00Z` with views 5. Its contract bucket is 0.
  - The code puts both in bucket 0 and ranks 1 first by engagement. The contract ranks 2 first by the newer bucket.
- **All instances found:** this one line, used by `rank` (`_known_key`) and `rank_inputs`. Exact integer arithmetic would avoid it, for example `(published_at - EPOCH) // timedelta(days=days)`.

---

## S11-RK-L2-3: the rank-inputs read changes values the collector wrote (a negative `recency_bucket`, `engagement.value` above 10**18) to null

- **Class tag:** hostile-input (C3.3, large and boundary integers; write and read ranges disagree).
- **Severity:** MINOR. The input is SYNTHETIC: a pre-1970 publication time, or a views/play count above 10**18.
- **Location:**
  - `src/smi_ingestion/support/reader.py:455` keeps `recency_bucket` only when `0 <= bucket <= 10 ** 9`.
  - `src/smi_ingestion/support/reader.py:458` keeps `engagement` only when `0 <= value <= 10 ** 18`.
  - The writer is `selection.count` (`selection.py:62`). It accepts any non-negative int, and `bucket` can be negative.
- **Expected:**
  - AC8: `rank_inputs.recency_bucket` is `int | null` and `engagement` is `{"metric", "value": int} | null`, recorded as present.
  - The rank-inputs read returns the recorded rank inputs. S11-GATE-P4 makes a member null only when it "cannot be decoded or read". These values were written by the collector itself, decode normally, and are well under the 4300-digit limit.
- **Actual:**
  - The read returns `recency_bucket: null` and `engagement: null` for values the collector stored.
  - The read keeps `unknowns: []`, so the projection reports engagement as null while it also claims that no input is unknown.
- **Reproduction:** `p4_bucket.py`. It writes with the real `rank_inputs` and reads with the real `_rank_projection`, which `IngestedEvidence.rank_inputs` applies to each row.
  ```
  written: {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': -214, 'engagement': {'metric': 'synthetic.views.v1', 'value': 10000000000000000000}, 'trend': 'unknown_no_supported_baseline', 'unknowns': []}
  read projection: {'published_at': '1969-06-01T00:00:00+00:00', 'recency_bucket': None, 'engagement': None, 'trend': 'unknown_no_supported_baseline', 'unknowns': []}
  ```
- **All instances found:** the two range checks above. `published_at` and `unknowns` keep the written values.
- **Not on the decided list.** GATE-P4 covers tampered or undecodable members. This finding is about untampered rows.

---

## S11-RK-L2-4: a scalar stored live `route_authority` makes the schedule tick raise `TypeError` where the base commit refused the occurrence

- **Class tag:** hostile-input (C3.7, a tampered stored value of the wrong type: number or boolean).
- **Severity:** MINOR. The input is SYNTHETIC: an SQL tamper of `keyword_schedule_configurations.route_authority`.
- **Location:**
  - `src/smi_tasks/store.py:233`: `{key: value for key, value in configuration.items() if key in recorded or key not in (...)}`. `recorded = context['route_authority']`.
  - The `isinstance(recorded, dict)` guard at line 223 protects only the legacy branch.
- **Expected:**
  - Class (e) of this review and the R32/R35 pattern: a hostile stored value gives the row's outcome, never an exception.
  - AC10 and the base commit: a recorded authority that differs from the current one is refused with `live_schedule_route_configuration_changed` and recorded as a refused occurrence. At base 8ca1200, `store.py:219` is `if manifest['adapter'] != LIVE_ROUTE or authority != context['route_authority']: raise EvidenceError(...)`. That line handles any JSON value.
- **Actual:**
  - For a number, boolean or float, `key in recorded` raises `TypeError`.
  - `ScheduledDiscovery.tick` catches only `EvidenceError` around `submit_scheduled` (`schedules/__init__.py:233`). The whole tick transaction aborts: no occurrence is recorded and `last_tick_at` does not advance.
  - Strings, lists and objects still give the refusal.
- **Reproduction:** `test_p5_schedule.py`. It activates live after S11 with the policy, applies `UPDATE keyword_schedule_configurations SET route_authority=<value>::jsonb`, and runs `owner.tick(WORKER)`.
  ```
  5 -> RAISED TypeError argument of type 'int' is not iterable
  true -> RAISED TypeError argument of type 'bool' is not iterable
  1.5 -> RAISED TypeError argument of type 'float' is not iterable
  "text" -> [('refused', 'live_schedule_route_configuration_changed')]
  [1] -> [('refused', 'live_schedule_route_configuration_changed')]
  {"a": 1} -> [('refused', 'live_schedule_route_configuration_changed')]
  ```
- **All instances found:**
  - `store.py:233` is the only one.
  - The worker's rebuild (`worker.py:321-324`, `key in recorded`) has the same shape. It is not reachable, because the execution digest check at `worker.py:313` refuses a tampered scope first, and admission cannot store a scalar authority.

---

## Probes that found nothing (for the record)

- **API route IDs** (`test_p6_api.py`, composed app router). Each probe gives the expected result:
  - `%20` suffix, trailing `/`, `//`, `%66ixture-json`, `#x` fragment, U+2011 hyphen, full-width `ｆｉｘｔｕｒｅ-json`, dotless `ı`, `FIXTURE-JSON`, `;x=1` and `?%ff` give 400.
  - A 64-char unknown ID and `-` give 404. A 65-char ID gives 400.
  - The empty segment gives the router 404.
  - These targets also return 200: `fixture-json\n`, because `urlsplit` strips the newline, and a list read with an empty `#`. Both are pre-existing router behaviour for every route, and the newline cannot reach the router through an HTTP request line, so they are not S11 findings.
- **TOML configuration** (`p3_config.py`, `PilotConfig.load` on real files):
  - Arrays nested 100 to 400 deep in each `[offline.selection]` key and in `[sources].capability_registry` give `invalid_selection_policy` and `capability_registry_mismatch`. At depth 500, tomllib itself gives `configuration_unreadable`.
  - A 4301-digit `recency_bucket_days` in a file gives `configuration_unreadable`. That is the installed reader error, and `tests/test_selection_policy.py:63` tests it. A 4300-digit value gives `invalid_selection_policy`.
  - A 4301-digit `capability_registry` gives `configuration_unreadable`.
- **Text matching (C1):** S11 changes no caption or query matching. The diff lines that contain `casefold` are the installed match, with only the window parse moved. Route IDs are exact ASCII; the case, NFC and full-width cases are covered above.
- **Tolerant stored-JSON reads:** pins, policies, checkpoint members, rank-input members and `close_selection` are already covered for lists, objects, 5000-deep arrays and the C3.7 values by `tests/test_source_selection_gatefix2.py`. Reading the code of `_selection`, `run_selection`, `_rank_projection`, `close_selection` and `_capability_refusal` found no new reachable crash.
