# D1 sign-off pack (2026-12-29)

## 1. Result

- The code of D1 is complete and reviewed at head `59c0d3a8`. No finding needs a correction.
- **D1 is closed (2026-12-30).** The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- D1 changes no protected file and no existing test. It needs no file approval.
- You pre-approved the sign-offs on 2026-12-24.

## 2. What D1 corrects

The demo run of 2026-12-29 on a new local database found these defects:

| Before | After |
| --- | --- |
| After the setup, some screens did not work, because two review tables were absent. You needed a second command. | `smi-ingest migrate` makes all tables. |
| `submit-campaign-task` with an offline manifest failed when the configuration file enabled the simulated keyword route. | The command works. The simulated route is off for this one command only. A route to a real provider keeps each of its gates. |
| The guide did not say why a schedule over the example data finds no posts. | The guide gives the expected result, and names the example that gives a result on each date. |
| `/schedules` showed two time zones in one line. | The label names no zone. The value names its zone. |
| `/schedules` repeated the same line for each stopped instance. | Stopped instances with the same switch value share one line with their number and the newest recorded time. |

## 3. What you must look at

### 3.1 The new texts on `/schedules`

| EN | KO |
| --- | --- |
| Day start | 하루 시작 |
| Day end | 하루 끝 |
| `{count}` stopped instances in this list | 이 목록의 중지된 인스턴스 `{count}`개 |

### 3.2 Known limits

- When two people run the first setup at exactly the same moment, one of the two commands can fail with `database_error`. No data is lost, and one repeat works. The version before D1 had the same behaviour on an empty database. The backlog has an item for a lock (decision D1-r1-C1).
- The number of stopped instances counts only the instances in the list. The list shows 20 at most.
- The health panel keeps one block for each instance.
- The other items of the demo list (layout, separators, long lists) are not part of D1. They need a separate interface ticket.

## 4. Review and test evidence

| Evidence | Head | Result |
| --- | --- | --- |
| Review round 1 (Codex Sol, three examiners) | `59c0d3a8` | 1 candidate, not a defect of D1: two votes "product decision", Validator "not real". The Answerer decided: no change. |
| Hidden acceptance tests | `59c0d3a8` | Browser 17 of 17, Python 41 of 41, at the first run |
| Selected Python tests | `59c0d3a8` | 4,342 of 4,342 passed on Python 3.13, with no lost connection |
| Selected browser-code tests | `59c0d3a8` | 643 of 643 passed |
| Changed-line coverage | `59c0d3a8` | 100 % of the 4 changed Python lines. No tool measures the browser code; 12 new browser tests check it. |

The review also named two test cases that would be good to add (two stopped instances with the switch off, and a newer reply that changes the list). The contract gives the result for both, and no defect is known. They are in the backlog.

## 5. Closed
- The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- Closure: `reviews/GROUP-1-closure-note.md`.
