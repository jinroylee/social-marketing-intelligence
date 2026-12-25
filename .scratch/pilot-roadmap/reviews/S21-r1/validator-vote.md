# S21 round 1: Validator vote (blind third voter)

role: validator · generation: e9b9c803ebf94d08a660fcbc4b3c6b2a · dispatch_id: S21-r1-validate · model: claude-opus-5-5

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/e9b9c803ebf94d08a660fcbc4b3c6b2a/tree`; `git rev-parse HEAD` = `6bb85528747f1508ab888d6d723736630841a583` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

Own probes are in `OUT/probes/`: `v-c1.mjs`, `check-with-unavailable.mjs` (a copy of the committed checker with one line changed), `v-c5.mjs` and `v_db_probe.py`. The database probe ran one time through the managed wrapper: run `validator-20261225152023-9659`, exit 0, `5 passed`. The log is at `/Users/makinarocks/smi-h2/outputs/validator/e9b9c803ebf94d08a660fcbc4b3c6b2a/runs/validator-20261225152023-9659/stdout.log`. I did not rerun the full suite. The source tree was not changed.

Summary: REAL 5 (C1, C5, C6, C7, C8; each MINOR), NOT REAL 1 (C4), PRODUCT DECISION 2 (C2, C3; each MINOR if accepted).

---

## C1: The checker leaves out the `ended {reason: "unavailable"}` event. **REAL, MINOR**

Evidence (own_repro=true): `REASONS` at `tests/client/monitoring-history-check.mjs:32` is `['expired', 'withheld', 'invalid_metadata']`. Line 165 makes the `ended` events only from `REASONS`. The screen does send this event: `monitoring-history-view.mjs:128-130` (`withhold`) dispatches `ended` with reason `unavailable` when `error` is set. S21-GF2 makes `unavailable` one of the four lease-end reasons. My probe `v-c1.mjs` wraps the real reducer so that `ended`/`unavailable` returns the same state:

```text
{"name":"committed checker, mutant","states":146654,"exhausted":true,"violations":{},"path":null}
{"name":"checker+unavailable, real","states":146654,"exhausted":true,"violations":{},"path":null}
{"name":"checker+unavailable, mutant","states":122,"exhausted":false,"violations":{"HF4 page entry: unavailable":1},"path":["openA","answer","unavailable"]}
```

The committed checker accepts a reducer that ignores the event. When `unavailable` is added to `REASONS`, the real reducer still passes and the checker finds the mutant. The oracle `expected` (`case 'ended'`) already handles any non-null reason, so no oracle change is necessary.

Severity: AC16 requires that "Each rule has one positive oracle and one named mutation that the checker finds" for "each start and each end of HF1 to HF8". The HF4 end through GF2's `unavailable` reason has neither. No product result is wrong, and the failing case is a synthetic mutation, so the rating is MINOR (a verification gap, not a wrong output).

CORRECTION INSTRUCTION:
- Behaviour: the AC16 checker sends `ended {key, reason: 'unavailable'}` in each reached state with a page, the same as the other three reasons (S21-GF2, AC16 bullet 2). Change `REASONS` at `tests/client/monitoring-history-check.mjs:32` to `['expired', 'withheld', 'invalid_metadata', 'unavailable']`. `ALPHABET` then gets `unavailable` through `...REASONS`, and the existing assertion that every `ALPHABET` name is seen covers it.
- Failing test to commit first: add an entry to `MUTATIONS` in `tests/client/monitoring-history.test.mjs` (the format is `[name, rule, old, new]`): `['HF4 lease ended unavailable', 'HF4', 'ended(state, {reason}) {', 'ended(state, {reason}) { if (reason === UNAVAILABLE) return step(state);']`. Expected: the checker names `HF4 page entry: unavailable`. This entry fails against the current checker, which reports no violation.
- Scope: test files only (the checker and its mutation list). Do not change the reducer, the oracle rules or the depth. If the default state count changes, update only the literal counts in the docs and tests that state it. Non-binding: an extra screen-level test of the `withhold` path with an error.

## C2: The checker writes aggregate control counts, not the controls per reached state. **PRODUCT DECISION** (MINOR at most if accepted; see below)

Evidence (own_repro=true): `node tests/client/monitoring-history-check.mjs` gives exit 0 and prints:

```json
{"states":146654,"transitions":1414250,"depth":9,"exhausted":true,"seconds":9.315231542,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
```

`inspect` (line 192-194) counts, for each control, the reached states that offer it. `compare` (line 125-127) checks `offers` against the AC13 table in every reached state, and `inspect` fires each control that is not offered. So the check of each state is present, and only the written form is in question.

Two readings of AC16 bullet 3, "The run writes ... the controls offered per reached state":
- (A) The output must list the set of offered controls for each reached state, or for each class of state. The S22 contract uses this form ("Reached state of the target | Controls offered"). Under (A) the output is missing.
- (B) The output must summarize the per-state control check. A count of the reached states that offer each control is such a summary, and catalog C6.13 ("a table of the controls offered per reached state, with each event that is not offered fired and ignored") is met by the check in each state. Under (B) the output is correct. The earlier checkers (`monitoring-form-check.mjs`, `spending-form-check.mjs`) also write no per-state listing.

The contract, the constraints and GF4 do not say which form. Severity if (A) is accepted: no behaviour of the product or the checker is wrong, and the check in each state runs. In my opinion BLOCKER is too high, because the missing part is a printed report and the AC's verification itself passes. If the tally reads the AC literally as failed, the tally decides.

CORRECTION INSTRUCTION (if accepted under reading A):
- Behaviour: in `checkHistory`, `inspect` also records each distinct offered-control set of a reached state, with the number of reached states that have it. `done` returns this as a new key (for example `controlTable`). The CLI block at the end of the file prints it. The exact key name and format are non-binding. Keep `controls` for the existing assertions.
- Failing test to commit first: in `tests/client/monitoring-history.test.mjs`, test `AC16: the run writes the controls offered per reached state`. Input: `checkHistory(history)`. Expected: `report.controlTable` exists; the sum of its state counts equals `report.states`; each entry agrees with the AC13 `offers` rule (`retry` only with the failure state, `older` only with a shown `next_cursor`, and so on).
- Scope: `tests/client/monitoring-history-check.mjs` and its test only. No reducer change and no change to the exploration.

## C3: A later import at the same clock value as the cursor read refuses the cursor. **PRODUCT DECISION** (MINOR if accepted)

Evidence (own_repro=true, DB run `validator-20261225152023-9659`). I copied E138 but did not advance the clock. Then I ran a control with +1 µs:

```text
C3 cursor read time 1793194200000000 clock 2026-10-28 13:30:00+00:00
C3 import clock 2026-10-28 13:30:00+00:00
C3 follow cursor (no clock advance): 400 invalid_monitoring_cursor
C3 control (+1 us): rows equal H1 rows 4-6: True
```

`history_frontier` (`recent/snapshot.py:175`) uses `imported_at <= read_time`. This is the literal text of the contract definition **History frontier**: "an import time not later than the read time of the cursor". The code therefore follows its binding definition. AC3 bullet 2 (S21-G11) says "A new window ... or policy does not refuse the cursor". At an equal timestamp the two sentences conflict. A strict `<` would fix this case, but it would break the other half of G11: a window imported in the same microsecond before the read, and later withdrawn, would then not refuse the cursor. A timestamp alone cannot tell the two cases apart.

Readings:
- (A) The definition governs. Equal-clock imports are covered, and this is an accepted limit of timestamp resolution. With the default clock, the case needs two operations in the same microsecond.
- (B) AC3 governs. The frontier needs an order key that is finer than the clock, for example an import sequence or a read time that is strictly later than every import.

Reachability: real through the documented injected "trusted UTC clock" (`docs/monitoring.md:62`) when it is fixed or coarse. With the system clock the case is very rare. If (B) is accepted the rating is MINOR: a wrong result on a rare reachable input.

CORRECTION INSTRUCTION (if accepted under reading B):
- Behaviour: a window imported after a cursor's read never enters that cursor's covered set, also at an equal clock value. A window that existed at the read stays covered, so its withdrawal still refuses the cursor (AC3, G11, E139, E140). The mechanism is non-binding. For example, the cursor can bind the greatest import order key that was visible at the read. The contract definition **History frontier** must change in the same step, because it currently says "not later than".
- Failing test to commit first: `tests/test_s21_history_read.py::test_e138_same_clock_later_import_keeps_the_cursor`. Input: E138 without the two `clock.advance` calls (H1 `limit=3`; `set_policy` `other-x` with `can_display` false; `configure` the topic; `offline` window 04:00). Expected: 200, and the rows equal `full[3:6]`. Also keep a control: a withdrawal of a covered capture at the same clock value still gives 400 `invalid_monitoring_cursor`.
- Scope: `history_frontier`, the cursor in `history/store.py`, the contract definition and `docs/monitoring.md` "Page position". No schema change unless the owner approves one.

## C4: An invalid individual series point leaves the callback's SQL write committed. **NOT REAL**

Evidence (own_repro=true, same DB run):

```text
C4 invalid point (list): points ['point_unreadable']; topic keys after read ['changed-by-series']
C4 valid point: points ['value']; topic keys after read ['changed-by-series']
```

The hunter's observation reproduces. But the cited requirement does not say what the candidate claims:
- AC7 bullet 3 and S21-G20 limit the rollback to "a series that raises an exception, that returns a value that is not a dict, or that returns a key that is not one of the given IDs": "The history owner calls a series in a savepoint and rolls it back after a failure, so nothing is written." These three failure kinds roll back. E152 tests them, including a write followed by a list.
- AC7 last bullet handles an invalid point as a separate rule: "If not, it becomes `value` null with `point_unreadable`. The other points stay." It requires no rollback.
- My control shows that the write also commits when the series returns valid points, which the contract permits (rollback only "after a failure"). So the commit is not caused by the invalid point. A series that writes is outside the registration contract ("does no external I/O"). AC1's "writes nothing" describes the owner's read, not a faulty registered callback.

Synthetic input: no installed series writes. If the owner wants every series write rolled back, that is a new requirement (for example, always roll back the series savepoint), not a correction.

CORRECTION INSTRUCTION (only if the tally accepts it): roll back the series savepoint when any point of its result fails `valid_point`, and keep the other valid points (AC7 last bullet). Failing test: `tests/test_s21_history_points.py::test_e152_a_write_with_an_invalid_point_rolls_back`. Input: a series that runs `UPDATE monitoring_topics SET topic_key='changed'` and returns `{window: [] for window in window_ids}`. Expected: 200, each point `point_unreadable`, and `digest(filled.db)` unchanged. Scope: `MonitoringHistory._called`/`_points` in `src/smi_monitoring/history/store.py`. Beyond the binding text: the case of a write with valid points.

## C5: An unknown row status still draws a numeric point. **REAL, MINOR**

Evidence (own_repro=true, `v-c5.mjs`, recorded H1 page, row 1 `partial`, value 2; only `status` changed):

```text
{"status":"future_status","number":2,"marker":"lower","y":156.8,"statusText":"Unrecognized value","valueText":"at least 2 posts"}
{"status":7,"number":2,"marker":"lower","y":156.8,"statusText":"The stored value cannot be read","valueText":"at least 2 posts"}
{"status":{},"number":2,...}  {"status":null,"number":2,...}
```

E66 names `status` `future_status` among its inputs and expects "the unknown-code or unreadable text; no exception; no number drawn". `valueOf` (`monitoring-history.mjs:132`) never reads `row.status`, and `markerOf` (`:149`) gives a value marker. The committed E66 test sets `interval_start: 5` together with the status, so the number goes away for another reason. Synthetic input: MR10 sends only the closed status set. The rating is MINOR: a synthetic-only input fails contract row E66.

CORRECTION INSTRUCTION:
- Behaviour: in `chartRows`, a row whose `status` is not a known `HISTORY_MAPS` status code gives `number` null and the `none` marker. Its status shows the unknown-code or unreadable text, and its value text is a reason or unreadable text, never "at least N" or a number (E66, AC11). The chart, the summary, the table and the accessible names follow through the shared `chartRows` result (AC10 bullet 2).
- Failing test to commit first: in `tests/client/monitoring-history.test.mjs`, test `E66: an unknown status alone draws no number`. Input: `page('page')`; set `intervals[1].status` to each of `'future_status'`, `7`, `{}`, `null`, `[]` and change nothing else. Expected: `chartRows(data)[1].number === null`, the marker is `'none'`, the `chartLayout` point is at y 208, the status text is `Unrecognized value` for the string and the unreadable text for the others, and no value element holds "2".
- Scope: `valueOf`/`chartRows` in `src/smi_review/static/client/monitoring-history.mjs` only. Known statuses keep their behaviour.

## C6: The live-lease failure sentence in the docs leaves out the 400 case. **REAL, MINOR**

Evidence (own_repro=true, using the committed test as the probe): `docs/local-review.md:666` says "A failed read while the lease is live removes nothing." The committed test `E79, E80, E165, FR1 to FR3` (`tests/client/monitoring-history-screen.test.mjs:150`) passes (`✔ ... 159.4ms`). In it, a live page that gets a 400 for `posts` ends with `[2, 'unavailable', 0, 1]` (no values, retry offered) and `lease.available === false`. AC13 FR1 to FR3 and E79/E165 say that a 400 of the current key ends the entry with or without a lease. Only FR4 keeps it. The next bullet ("Restart") covers FR1 only. FR2 and FR3 (a refused `posts` read showing failure) are not stated, and the sentence plainly includes them. Severity: MINOR, documentation drift that misstates behaviour on a real path.

CORRECTION INSTRUCTION:
- Behaviour: the Removal bullet of `docs/local-review.md` says that a read that fails without a 400 (FR4) removes nothing while the lease is live. It also says that a 400 of the shown page ends it at once: with a cursor the panel restarts at the newest page; with another metric it goes to `posts`; for `posts` with no cursor it shows the failure state with a retry (AC13 FR1 to FR4).
- Failing test to commit first: in `tests/test_s21_docs.py`, test `test_local_review_states_the_failure_rules`. Input: the text of `docs/local-review.md`. Expected: the sentence "A failed read while the lease is live removes nothing." does not occur, and the section names the 400 rule and the FR4 rule. Keep the S20 sentences that `tests/test_s20_docs.py` checks (S21-D2).
- Scope: documentation and its doc test only. No code change.

## C7: The registration docs include a field that the validator refuses. **REAL, MINOR**

Evidence (own_repro=true, same DB run; the validator check uses no database):

```text
C7 point with method_version valid: False
C7 point without method_version valid: True
```

`docs/monitoring.md:456` defines "A point" with `method_version`. Line 464 says that `read_points` "returns `{window_id: point}`". `valid_point` (`history/store.py:139`) requires `set(point) == _POINT_KEYS` (line 50, without `method_version`), and its docstring points to these docs. The contract definition **Registered point** says: "exactly the keys of `point` without `method_version`. The history owner adds `method_version`". A caller that follows the docs gets `point_unreadable`. AC17 requires the documents to "describe the installed behavior". Severity: MINOR, documentation drift on a documented caller path.

CORRECTION INSTRUCTION:
- Behaviour: "Registration of a series" in `docs/monitoring.md` says that `read_points` returns, for each window, the point keys without `method_version`, and that the history owner adds `method_version` from the registration (contract Definitions, Registered point; AC7).
- Failing test to commit first: in `tests/test_s21_docs.py`, test `test_registration_point_has_no_method_version`. Input: the "### Registration of a series" section of `docs/monitoring.md`. Expected: it says that the returned point has no `method_version` (or it lists the ten keys of `_POINT_KEYS`), and the history owner adds it. Optionally, check that `valid_point` refuses a point with `method_version`, to pin the rule.
- Scope: documentation, its doc test and, if necessary, the `valid_point` docstring. No behaviour change. Keep the exact headings in `MONITORING_HEADINGS` (S21-D4).

## C8: The client instructions leave out the permitted outer panel marker. **REAL, MINOR**

Evidence (own_repro=true, code reading): `src/smi_review/static/client/AGENTS.md:33` (also reached through the `CLAUDE.md -> AGENTS.md` symlink) says "Each data attribute in the panel starts with `data-history`, except `data-value`". `monitoring-history-view.mjs:113` builds `create('section', {'data-monitoring-panel': 'stream'}, ...)`. S21-GF6b allows this marker. The candidate does not dispute GF6b. The protected instruction contradicts the installed panel that GF6b approved. Severity: MINOR, documentation drift in local instructions (AC17: "the named `AGENTS.md` files describe the installed behavior").

CORRECTION INSTRUCTION:
- Behaviour: the S21 paragraph of the client `AGENTS.md` names both exceptions: `data-value` (S21-GF6) and the shared S20 marker `data-monitoring-panel` on the outer element of the panel (S21-GF6b).
- Failing test to commit first: in `tests/test_s21_docs.py`, test `test_client_agents_names_the_panel_marker`. Input: `src/smi_review/static/client/AGENTS.md`. Expected: the S21 data-attribute sentence names `data-monitoring-panel` as an allowed exception beside `data-value`.
- Scope: this one sentence of a protected file (needs owner approval at sign-off under S21-Q5). Edit `AGENTS.md` only, and keep the `CLAUDE.md` symlink. No code change.

## Root causes

There is no shared root cause between candidates. C6, C7 and C8 are separate documentation sentences. C1 and C2 both concern the AC16 checker, but they are separate gaps: the event alphabet and the output form.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
