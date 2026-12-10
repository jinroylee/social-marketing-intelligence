# S13 round 5 hunt, lens L2 (hostile input)

Scope: correction range `2ba4b00..7cc96c9` (product change: `src/smi_review/task_reads.py` TR4 `request_time`; docstring in
`src/smi_tasks/lineage/current.py`; new tests for R4-C1, C3, C7 to C10), plus the round 4 classes on `4499aa6..7cc96c9`.
Probes are in `OUT/work/hunt-L2/` (OUT = this dispatch directory). Database probes ran through the managed wrapper.

Two candidates, both MINOR.

## S13-R5-L2-1: the R4-C9 walk still misses a raw `events[].outcome`, and it exempts `failed` and `failure` everywhere

- Class tag: text-unicode / test strength (round 4 C9 class: the R3-C1 Node walk is weaker than the binding method).
- Severity: **MINOR**. No product instance at HEAD: T1 does not render `events[].outcome` or `events[].status`. The failing input is a mutated copy, so the input is synthetic.
- Input: the event values are real. A completed task's events carry `outcome` `usable_update`, and a failed task's events carry `status` `failed` and `outcome` `failure`. They reach T1 only through the mutation, so the reproduction is synthetic.
- At base 4499aa6: not applicable, because the test is new in round 5.
- Location: `tests/client/tasks.test.mjs:629-695`, which has `CODE_UNION`, `CODE_WORDS`, `codeTokens` and the test `R4-C9: ...`. The fixture `event` is at `tests/client/tasks.test.mjs:61`.
- Expected: CORRECTION INSTRUCTION C9+C10 layer 1 in `S13-r4-accepted.md` requires that no element `ownText` token equals any code of the `TASK_DISPLAY` maps, "plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`)". The test must fail on M3, "a timeline row that also shows `events[].status` raw".
- Actual, two gaps:
  1. The walk builds screens only from `TASK_DISPLAY` code leaves. `events[].status` and `events[].outcome` are not leaves, so they render only with their fixture values: `status: 'collecting'` and `outcome: null` (line 61). A render site that shows `event.outcome` raw never shows a code in the walk. The check holds the outcome codes in `CODE_UNION`, but the walk never feeds one to the screen.
  2. `CODE_WORDS` exempts a token globally. The exemption is not limited to the catalog text that holds the word. So a raw `failed` (event or run status), `failure` (outcome), `partial`, `pending`, `published`, `available` or `unknown` is never reported, wherever it appears. The instruction allowed exemptions with a reason (non-binding), but these exemptions also hide the wire values of the `NOT_SHOWN` keys that the instruction names.
- Reproduction (mutation M5 on a copy, never the tree): `OUT/work/hunt-L2/m5/` holds a copy of `src/smi_review/static/client` and `tests/client`. In `tasks.mjs` `eventRow`, M5 adds this line:
  `if (event.outcome !== null && event.outcome !== undefined) row.append(rows.text('span', () => String(event.outcome), {}));`
  The static guard of `tests/test_task_parity.py:577` searches for `taskValue`, `taskText(`, `taskCodeText` and `JSON.stringify`. It does not find M5.
  ```
  $ cd OUT/work/hunt-L2/m5 && node --test tests/client/tasks.test.mjs
  ℹ tests 23
  ℹ pass 23
  ℹ fail 0
  ```
  The appended probe test renders real-shaped events with M5 (output in `OUT/work/hunt-L2/probe-m5.out`):
  ```
  ✔ R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code
  M5 outcome=usable_update: raw rows=["<SPAN> \"usable_update\""] codeTokens=["usable_update in <SPAN> \"usable_update\""]
  M5 outcome=failure: raw rows=["<SPAN> \"failure\""] codeTokens=[]
  ```
  The raw code appears on screen and the R4-C9 test still passes. When the probe gives `codeTokens` the `usable_update` screen, it reports the code, so gap 1 is the cause there. On the `failure` screen it reports nothing, so gap 2 is the cause there.
- Instances of the class: `events[].outcome`, which is never fed. `events[].status` is fed only as `collecting`; with a raw `failed` it is also missed (gap 2). The 16 global `CODE_WORDS` exemptions apply in the same way to every code leaf.

## S13-R5-L2-2: a stored `source_observations.policy` of a wrong type, or with an unparseable `expires_at`, makes TR4 answer 503 (PRE-EXISTING)

- Class tag: hostile-input (a stored value is untrusted).
- Severity: **MINOR**. The input is a synthetic SQL tamper of an ingestion owner row. The defect is PRE-EXISTING.
- Input: synthetic (SQL tamper). No documented producer writes these policy values.
- At base 4499aa6: present. `smi_ingestion` has no change in `4499aa6..7cc96c9`. At base, `TaskLineage.read` (`src/smi_tasks/lineage/__init__.py:76`) already called `IngestedEvidence.run_lineage`, which the retired lineage page used.
- Location: `src/smi_ingestion/support/reader.py:113` (`policy = policy_from_json(row['policy'])`, a strict decode). Through `TaskLineage.read`, `src/smi_tasks/lineage/__init__.py:79`, and `src/smi_tasks/lineage/current.py:99`, TR4 gets the exception.
- Expected: S13-G20 says that the task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty. The same TR4 composition calls `IngestedEvidence.validity`, which uses the tolerant `readable_policy` (`src/smi_ingestion/evidence.py:65`, "an unreadable policy denies every purpose"). That call would count the item in `support_restricted`.
- Actual: TR4 gives 503 `unavailable` with `retry_kind` `same-read`.
- What is new compared with the decided R2-C1 and R4-C4 (both "stored value gives 503", known issues): this is a different table and column, `source_observations.policy`, and the trigger is a wrong type or an unparseable text, not an out-of-range timestamp. Also, in one TR4 read, the owner's validity port accepts the value as unreadable, but the lineage read of the same owner raises on it.
- Reproduction: `OUT/work/hunt-L2/test_probe_tr4_tamper.py` and `OUT/work/hunt-L2/test_probe_policy_trace.py`. The command, from the tree:
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q -s <probe>`
  These are the output lines (the full output is in the `probe-*.out` files):
  ```
  expires_garbage   {"http": 503, "state": "source_free", ... "error": {"code": "unavailable", ... "retry_kind": "same-read"}}
  expires_naive ('2099-01-01T00:00:00')          -> http 503
  expires_number (1e308), expires_object         -> http 503
  expires_fullwidth_digits ('２０９９-01-01T...') -> http 503
  policy_string ('"x"'), policy_array ('[]'), policy_null ('null'), policy_deep (depth 5000) -> http 503
  expires_garbage TaskLineage.read: ValueError: Invalid isoformat string: 'not a time' | smi_ingestion/evidence.py:43 _instant <- smi_ingestion/evidence.py:60 policy_from_json <- smi_ingestion/support/reader.py:113 run_lineage <- smi_tasks/lineage/__init__.py:79 read
  policy_string TaskLineage.read: TypeError: string indices must be integers, not 'str' | smi_ingestion/evidence.py:56 policy_from_json <- smi_ingestion/support/reader.py:113 run_lineage <- smi_tasks/lineage/__init__.py:79 read
  can_display_string TaskLineage.read: ok
  ```
- Instances: every non-string or unparseable `expires_at`, a naive `expires_at`, and a policy that is not an object. A flag of the wrong type (`can_display: "yes"`) does not cause this failure.

## Probes with no candidate (R4-C1 class, the changed `lineage_read`)

From `OUT/work/hunt-L2/probe-tr4-tamper.out`: one F13 task published by `run`, then TR4 over loopback.
- These tampered `expires_at` values each gave 200 `governed` with `stages`: `now()+120s`, `9999-12-31T23:59:59+00:00`, `9999-12-31T23:59:59-14:00` (UTC overflow), `0001-01-01T00:00:00+14:00` and `2000-01-01T00:00:00+00:00`. With the overflow, 0001 and past values, `support_restricted` was 1. There was no 503, and the new `request_time` line raised nothing.
- These router clock shifts each gave 200 `governed` with the owner `checked_at`: −1 day (the database clock leads), +1 day and +400 s. When the router clock is ahead, `display_valid_until` is before the router clock. This is the documented S10 rule (`docs/local-review.md:740`, the request time comes from the owner transaction), and the client lease check limits it. It is not a candidate.
- R4-C10 writer sets: `git grep` of `ingestion_runs` and `source_observations` status writers (`evidence.finish`, `evidence.mark`, `SET status=`) found no writer outside the sets that the `ast` read derives.
- The C1 class on the full range: in S13 src, the only new comparison of a clock with a stored time is the TR4 envelope. TR1 to TR3 are source-free, and `status.py` compares no clock.
