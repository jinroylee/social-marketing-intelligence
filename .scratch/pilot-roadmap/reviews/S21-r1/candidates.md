# S21 round 1 candidates

Review head: `6bb85528747f1508ab888d6d723736630841a583`; S21 product comparison: `747f505bb0b7d0706a203d44afdca66a5838e9c7..e4289bc4`.

Eight merged candidates: 1 BLOCKER, 0 MAJOR, 7 MINOR. Primary tags: test-gap 2; spec-intent 1; hostile-input 2; doc-drift 3. PRE-EXISTING: 0. Baseline evidence: `baseline-checks.md` (each named path checked with `git show` at the ticket base). No votes are included here.

Merge: S21-R1-L1-1 and S21-R1-L3-1 describe the same omitted checker event and are merged as C1. C2 is the independent output requirement, not the event omission. All retained findings are S21 scope; none is a report on closed S26/S30 code. C1, C3, C4 and C8 state the new evidence against the related decided behavior in their text; they do not dispute those decisions. No decided-only or out-of-scope finding was retained. Plan-gate observations are not implementation candidates.

The verbatim primary hunter evidence below is retained per candidate, including reproduction commands and literal outputs. Duplicate C1 corroboration is in L3-checker-probe.mjs/L3-checker-original.log; it reports the same surviving mutant and does not add another instance.

## C1 — Checker omits the unavailable lease-end event

- Lenses: L1, L3
- Tag: test-gap
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: Checker file absent at base; new S21 checker.

- Class: `spec-intent`, `test-gap`.
- Severity: MINOR (synthetic mutation probe; current reducer handles the event correctly).
- Location: `tests/client/monitoring-history-check.mjs:32` (event generation at line 165; mutation list at `tests/client/monitoring-history.test.mjs:41`).
- Expected: AC16 requires a positive oracle and a named mutation for each HF start/end and failure rule. S21-GF2 explicitly makes `ended {key, reason: "unavailable"}` an interface event that clears the entry, enters failure, and offers retry, alongside the other three end reasons.
- Actual: the checker generates only `expired`, `withheld`, and `invalid_metadata` lease ends. `lost` emits `failed`, which has different behavior with a shown page. The default checker accepts a reducer that ignores every `ended/unavailable` event, leaving the page shown and no retry. The named generic lease-end mutation does not close this missing event case.
- New evidence relative to the decided list: this does not dispute GF2 or GF4 and does not claim the current reducer is wrong. It demonstrates that a reducer violating GF2 passes the full default AC16 checker.
- Reproduction input: the checker/mutation probe is synthetic; the omitted reducer event is documented by GF2 and produced by the screen's freshness adapter. Artifact: `L1-checker-probe.mjs` imports the real checker and changes only the beginning of `ended(state, {reason})` to return unchanged when `reason === UNAVAILABLE`.
- Command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L1-checker-probe.mjs
```

- Literal output:

```jsonl
{"mutation":"ignore ended unavailable","states":146654,"transitions":1414250,"depth":9,"exhausted":true,"violations":{},"unavailableInAlphabet":false,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
{"name":"original","pageCleared":true,"failure":"unavailable","retry":true}
{"name":"mutant","pageCleared":false,"failure":null,"retry":false}
```

- All instances found: the missing `unavailable` entry in `REASONS`/`ALPHABET`, the `REASONS`-only end generation, and the absence of an unavailable-specific named mutation are one coverage gap. No other omitted lease-end reason was found.

## C2 — Checker writes aggregate controls rather than controls per reached state

- Lenses: L3
- Tag: test-gap
- Proposed severity: BLOCKER
- PRE-EXISTING: no
- Baseline check: Checker file absent at base; new S21 checker.

- Class: `behaviour-change` (C6.13; required per-state control evidence).
- Severity: BLOCKER under REVIEW.md's acceptance-criterion rule: the explicit AC16 output requirement is absent. This finding concerns required verification evidence; no incorrect production control was demonstrated.
- Location: `tests/client/monitoring-history-check.mjs:194`, `:220`, `:252`.
- Expected: AC16's last bullet says the run writes “the controls offered per reached state.” C6.13 and request scope (d) explicitly require an offered-controls table per state.
- Actual: the run increments one global counter per control and outputs that aggregate. It retains and writes no association from any reached state to its offered booleans, row keys, or point keys. The output therefore cannot supply the required state/control table. This is not a request for extra diagnostics: the missing artifact is expressly required by AC16.
- Input: real, the committed checker's documented default CLI invocation, with no mutation.
- All instances found: `inspect` collapses each state's controls into counts; `done` returns those counts only; the CLI serializes that same aggregate; `monitoring-history.test.mjs:24` and `:30` print/check aggregate counts rather than the required per-state table.
- Reproduction:

```sh
node tests/client/monitoring-history-check.mjs
```

Literal complete stdout (also retained in `L3-checker-original.log`):

```json
{"states":146654,"transitions":1414250,"depth":9,"exhausted":true,"seconds":10.893195625,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
```

## C3 — Later import at the cursor clock can refuse the cursor

- Lenses: L1
- Tag: spec-intent
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: Base snapshot.py has no history_frontier method or its import-time predicate.

- Class: `spec-intent`, `behaviour-change`.
- Severity: MINOR (rare boundary involving an unchanged trusted owner clock).
- Location: `src/smi_monitoring/recent/snapshot.py:175`.
- Expected: AC3 and S21-G11 require that a new window or policy does not refuse an existing cursor; a policy change/withdrawal of evidence already covered by the cursor must still refuse it. `docs/monitoring.md:63` permits a trusted UTC clock, and AC1 uses that owner's clock as read authority without requiring a distinct timestamp for each operation.
- Actual: `history_frontier` decides whether an import predates the cursor solely with `imported_at <= read_time`. A window imported after the cursor was returned, at the same trusted clock value, enters the old cursor's covered set. If that new older window names a new policy, its additional context changes the digest and the cursor is refused. No old policy or capture changes in the reproduction.
- New evidence relative to the decided list: this is the equal-time boundary of G11. E138 advances the clock before the new policy and import; that positive case passes but cannot exercise this boundary. The frontier definition's timestamp predicate cannot distinguish the later operation when both timestamps are equal.
- Reproduction input: real, through the installed public owners and their documented injected clock; no SQL tampering. `L1_frontier_probe.py` builds H1 using the real producers, obtains the `limit=3` cursor, creates policy `other-x`, configures the topic to use it, and imports a new offline window ending 04:00 while the clock remains 13:30. The old page's rows are unchanged; following its cursor should return them.
- Command (serial grant held; managed run `review-20261225144924-86719`):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/src:/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/tests PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -c /Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/pyproject.toml --rootdir=/Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L1-tmp -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L1_frontier_probe.py
```

- Literal relevant output (`L1-frontier-wrapper.log` preserves the full output):

```text
cursor clock: 2026-10-28T13:30:00+00:00
import clock: 2026-10-28T13:30:00+00:00
follow: 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': 'invalid_monitoring_cursor'}
>       assert status == 200
E       assert 400 == 200
1 failed, 1 warning in 2.07s
```

The warning was `PytestConfigWarning: Unknown config option: cache_dir` because the probe disables the cache plugin; the test was collected and executed. The database grant was released after the command.

- All instances found: the `history_frontier` import-time predicate is the one S21 implementation instance. Both the cursor-producing digest and the later verification use it via `MonitoringHistory._digest`.

Additional focused verification:

```sh
node --test --test-name-pattern='E02|E06|E08|E15|E21|E79|E78|E84|E92|E96|E98|E161|E163|E164|E18' tests/client/monitoring-history-screen.test.mjs
```

Literal summary: `tests 16`, `pass 16`, `fail 0`, `skipped 0`. Full output: `L1-screen-tests.log`. The eleven authorized existing-test edits were compared to their base lines; no removed assertion beyond the explicitly replaced selector assertion was found, and that replacement asserts the exact enabled selector set and unchanged form/commands. No full suite or live provider call was run. An attempted non-database system-Python import check failed with `ModuleNotFoundError: No module named 'psycopg'`; the database reproduction used the managed role environment's bare `python` instead. Source `git status --short` was empty after probes.

## C4 — Invalid individual series point leaves callback SQL writes committed

- Lenses: L2
- Tag: hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: History owner store.py absent at base.

- Class: `hostile-input` (C3.7, C6.4).
- Severity: MINOR (synthetic-only).
- Location: `src/smi_monitoring/history/store.py:331`; the point is rejected later at `:314`.
- Input provenance: synthetic. H1 is made by the real owners. The probe registers an intentionally faulty series through the documented `MonitoringHistory.register` interface; no currently installed series makes this write.
- Expected: contract AC1 says the read "writes nothing except the reconciliation and purge that the owner reads of S20 already do." AC7 requires invalid registered points to become `point_unreadable`; its failure boundary uses a savepoint so nothing is written. The invalid point may be withheld while other points remain, but a failed point must not leave an unrelated topic mutation.
- Actual: `_called` commits its savepoint once the outer mapping and its keys are valid. `_points` validates each individual point after that savepoint has ended. A callback that updates the topic and returns `{window_id: []}` yields HTTP 200 with `point_unreadable`, and the topic update commits.
- Instances: every per-point rejection in `valid_point` at `store.py:314` happens after this same savepoint has ended: missing/extra point keys, wrong types, invalid numbers/counts/support/IDs/comparison, and each other rejected individual point. The outer non-dict and foreign-window-key failures at `:333` are checked inside the savepoint and do roll back. This probe establishes the individual-point branch with a list point.
- New evidence relative to the decided list: none of the decided findings permits writes from an invalid individual point. G20/E152 covers a raise, non-dict result, and foreign keys; this result is a dict with correct window keys and invalid point values.

Reproduction file: `L2-probes.py::test_bad_individual_point_write` in this directory. Its callback executes `UPDATE monitoring_topics SET topic_key='changed-by-series'`, then returns a list instead of a point for each page window. The schema is isolated by the real `stack` fixture and dropped afterward.

Permitted reproduction command (parent granted the serial DB slot):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/src:/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/tests python -B -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L2-pytesttmp-permitted /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L2-probes.py -s -q
```

Literal relevant output, run `review-20261225145009-87691`, role environment Python 3.14:

```text
.BAD_POINT_WRITE HTTP 200 point reasons ['point_unreadable'] stored topic_key changed-by-series
>       assert topic_key=='cushion', 'a failed registered point must leave no write'
E       AssertionError: a failed registered point must leave no write
E       assert 'changed-by-series' == 'cushion'
E         
E         - cushion
E         + changed-by-series
FAILED ../../../../outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L2-probes.py::test_bad_individual_point_write
1 failed, 7 passed, 2 warnings in 10.40s
```

Full permitted output: `/Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/runs/review-20261225145009-87691/stdout.log`.

## C5 — Unknown row status still draws a numeric point

- Lenses: L2
- Tag: hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: History client reducer absent at base.

- Class: `hostile-input` (C5.2, C5.6).
- Severity: MINOR (synthetic-only).
- Location: `src/smi_review/static/client/monitoring-history.mjs:164` (`valueOf` at `:132` checks point value/bound independently of row status).
- Input provenance: synthetic. The probe changes only `status` in one row of the recorded real H1 response. The installed MR10 owner emits a closed status set; this malformed response is not currently produced by a documented server path.
- Expected: contract E66 names `status: future_status` among damaged/unknown values and requires "the unknown-code or unreadable text; no exception; no number drawn." AC11 also requires a total display for unknown codes and wrong types.
- Actual: the status text becomes `Unrecognized value`, but the row keeps `number: 3`, marker `value`, value text `3 posts`, and a numeric marker at y=139.2. Thus the unknown status has its fallback text while its quantitative point continues to be drawn.
- Instances: unknown string, object, list and null status values all keep the numeric point in the shared `chartRows` result (`L2-chart.mjs`). Chart, summary, table and accessible names all consume that shared result. The committed E66 test checks the status text after also making the interval start unreadable; it does not assert that an isolated bad status removes the number.
- Decided-list overlap: none.

Reproduction:

```sh
node --test /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L2-status.test.mjs
```

Literal output excerpt:

```text
unknown status: {"number":3,"marker":"value","y":139.2}
✖ S21 E66: unknown status never draws a number (2.914833ms)
ℹ tests 1
ℹ suites 0
ℹ pass 0
ℹ fail 1
  AssertionError [ERR_ASSERTION]: Expected values to be strictly equal:
  
  3 !== null
```

Additional real-module probe:

```sh
node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L2-chart.mjs
```

Literal output:

```text
CHART numeric boundary cases=10, all <=6 ticks and finite point coordinates
STATUS "future_status" drawn value 3 status text Unrecognized value
STATUS {} drawn value 3 status text The stored value cannot be read
STATUS [] drawn value 3 status text The stored value cannot be read
STATUS null drawn value 3 status text The stored value cannot be read
```

## C6 — Live-lease failure documentation omits the 400 exception

- Lenses: L3
- Tag: doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: Exact failure-retention sentence absent from base local-review.md.

- Class: `doc-drift` (C4.1/C4.8; prose misstates the newly installed failure behavior).
- Severity: MINOR.
- Location: `docs/local-review.md:666`.
- Expected: AC13 FR1–FR3 and E79/E165 require a current-key 400 to end the shown entry even while its lease is live. FR1 clears the cursor and starts a newest-page read; FR2 switches the metric to posts; FR3 shows failure with retry. Only FR4 preserves a leased entry. The documentation should state this distinction.
- Actual: the new removal paragraph says “A failed read while the lease is live removes nothing.” On the real documented stale-cursor path, a 400 removes all governed values immediately and displays the restart notice while the newest read is pending.
- Input: real path covered by E79 and producible by a policy change invalidating a history cursor. The probe uses the existing recorded real MR10 page envelopes, the real API/freshness/screen modules, and the existing stub transport to deliver the documented 400, then holds the automatic newest read. It makes no source mutation.
- All instances found: this unqualified failure-retention sentence at `docs/local-review.md:666`. The reducer header and client AGENTS.md accurately describe the narrower `failed` event and are not instances.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L3-doc-probe.mjs
```

Literal output:

```jsonl
{"before":"cursor read refused","pageRows":2,"leaseAvailable":true}
{"after":"400 with live lease","pageIsNull":true,"notice":true,"valueElements":0,"newestReadStarted":true}
```

## C7 — Registration documentation includes a field the validator rejects

- Lenses: L4
- Tag: doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: No read_points interface or registered-point section at base monitoring.md.

- Class: `doc-drift` (C4.1, public interface).
- Severity: MINOR.
- Location: `docs/monitoring.md:456`, `docs/monitoring.md:464`; implementation: `src/smi_monitoring/history/store.py:50`, `src/smi_monitoring/history/store.py:139`, `src/smi_monitoring/history/store.py:321`.
- Expected: AC17 requires the installed owner documentation to describe its interface. The approved contract, Definitions **Registered point**, explicitly says that `read_points` returns the keys of `point` **without `method_version`**, which the history owner adds from the registration. The docs must distinguish this callback input from the MR10 output.
- Actual: line 456 defines a point with `method_version`; line 464 then says `read_points` returns `{window_id: point}` with no exception. A callback that follows that stated shape has its otherwise valid point replaced by `point_unreadable`: `valid_point` requires exact equality with `_POINT_KEYS`, which excludes `method_version`. The public validator docstring at line 138 directs callers to these same docs. Removing that one field admits the point.
- Input classification: real/documented caller path. The probe constructs a point that a callback registered through the documented `register(..., unit='percent')` interface can return; no SQL damage or impossible stored state is involved.
- Reproduction (run from the pinned source directory, serial managed-role grant obtained and released):

```text
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L4-registration-probe.py
```

Literal child output (managed review run `review-20261225145227-89389`, exit 0):

```text
docs point with method_version: False
registered point without method_version: True
```

The probe is under OUT as `L4-registration-probe.py`. It calls the actual validator and does no database query. Every instance found: the point definition and callback return-shape sentence above form this one documentation mismatch. No decided finding covers this documentation shape.

## C8 — Client instructions omit the permitted outer panel marker

- Lenses: L4
- Tag: doc-drift
- Proposed severity: MINOR
- PRE-EXISTING: no
- Baseline check: The S21 panel data-attribute instruction is absent from base client AGENTS.md.

- Class: `doc-drift` (C4.1, C4.8).
- Severity: MINOR.
- Location: `src/smi_review/static/client/AGENTS.md:33`; implementation: `src/smi_review/static/client/monitoring-history-view.mjs:113`.
- Expected: binding S21-GF6b permits `data-monitoring-panel` on the outer history panel beside the `data-value` exception; AC17 requires the local instructions to describe installed behavior.
- Actual: the new S21 instruction says, “Each data attribute in the panel starts with `data-history`, except `data-value`.” The panel constructor emits `data-monitoring-panel="stream"`, so the installed normal panel contradicts that instruction. The sentence needs the additional GF6b exception.
- New evidence relative to the decided list: this does **not** dispute GF6b or report the marker as a product defect. GF6b is the expected behavior. The new evidence is that the S21 sentence in the protected client instructions was not brought into agreement with that decision.
- Input classification: real. The probe mounts the actual M1/history modules using the checked-in recorded real H1 response.
- Reproduction:

```text
node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/L4-doc-probe.mjs
```

Literal output (exit 0):

```text
outer panel data attributes: ["data-monitoring-panel"]
before refused read: {"rows":8,"lease":true}
after refused read: {"rows":0,"lease":false}
```

Every instance found in the reviewed product instructions: `src/smi_review/static/client/AGENTS.md:33`, also visible through its `CLAUDE.md` relative symlink to `AGENTS.md`. The code is correct under GF6b.
