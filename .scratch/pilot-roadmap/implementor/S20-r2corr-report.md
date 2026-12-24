# S20 correction round 2 report

Goal: correct the MAJOR finding C1 of review round 2, the E94 gate residual and one sentence in `src/smi_runtime/AGENTS.md`, with no other behaviour change.

- Ticket base: `cda051a85a061f876919d46fe15d09f1b7a24448`. Start of this ticket: `49c259eb`. Code, test and docs head: `bb0b95d26110`. The commit of this report changes only `.scratch`.
- Nothing was pushed. The full pytest suite was not run. C3, C4, C5 and C7 are known issues and did not change.
- Lessons applied: IMPLEM-001, 011, 014, 017, 019, 022.

## Commits

| Item | Commit | Result |
|---|---|---|
| C1, regression | `646fff23` | 4 new Node tests, all 4 failed |
| C1, correction | `05176133` | the 4 tests pass |
| E94 gate residual | `afb02ac6` | one length assertion |
| `src/smi_runtime/AGENTS.md:11` | `bb0b95d2` | the approved sentence |

## C1: cause and correction

- Cause: the form reducer kept the topic states in a plain object. A plain object inherits a value for `constructor` and for `__proto__`. The key grammar admits these two names.
- Correction, in `src/smi_review/static/client/monitoring-form.mjs`: `copyTopics` makes a copy with no prototype. `initialMonitoring` and `draftOf` use it. A state for `__proto__` is an ordinary own property.
- Both layers are necessary. With the spread copy back in `draftOf` only, the 4 new tests fail.

## C1: search of the class

I read each object of the three M1 client modules that uses a key at run time.

| Instance | Key | Result |
|---|---|---|
| `initialMonitoring`, `topics` | topic key | corrected |
| `draftOf`, copy of `topics` | topic key | corrected |
| The reads of `form.topics[...]` in `monitoring.mjs`, and `Object.entries(form.topics)` at page unload | topic key | correct after the correction; no change |
| `topicData`, `acted`, `results`, `cursors`, `resources`, `handles` in `monitoring.mjs` | topic key, capture key, freshness key, request ID | `Map`; no change |
| The read list of `wanted` and the view list of `freshness.mjs` | freshness key | `Map`; no change |
| `METHODS`, `VIEW_TEXT`, `STATE_STEPS` and the code maps of the display | query value or stored code | `Object.hasOwn` is before the lookup; no change |
| The text and layout tables of `monitoring.mjs` | fixed names of the module | no key from a user; no change |

The grammar `[a-z0-9_-]{1,80}` admits exactly two names of `Object.prototype`. The first new test calculates this set and compares it with the two names.

## C1: tests

- `tests/client/monitoring-form.test.mjs`:
  - `inherited topic keys have their own form state`: the test of the correction instruction.
  - `a topic with an inherited key is created, saved, activated and paused as each other topic`: new topic, save, unknown result, proof, activation, pause and leave. It has the control key `cushion-control`.
- `tests/client/monitoring.test.mjs`: `the topic view mounts and loads for the key constructor`, and the same test for `__proto__`. The save goes to the path of the key with the correct expected head.
- **One line of an earlier S20 test changed.** In the test `S20-GF4, R1: a read of a control that arrives after a newer read …`, the expected `topics` now also has no prototype. The strict comparison includes the prototype, so the correction makes this change necessary. The accepted file says that this test file is editable. The file does not exist at the ticket base, and the assertion is as strict as before.

## Gate residual and AGENTS.md

- `test_e102_e103_e150_lower_bounds_and_saturated_baselines` now asserts `len(data['limitations']) == len(limitations)`. This is the only list that the function indexes.
- The AGENTS.md sentence has the approved words. I put a comma before "takes", because the sentence is one list of clauses.

## Verification

| Check | Result |
|---|---|
| All `tests/test_s20_*.py`, managed wrapper | 620 passed, 0 failed |
| All client Node tests | 668 passed, 0 failed, 0 skipped |
| `node tools/check_client.mjs` | pass, 3,326 keys in EN and KO |
| Model checker, default profile | 780,207 states, 2,604,869 transitions, depth 8, exhausted, no violation |
| ruff on `src`, `tests` and `tools` | pass |
| mypy on the 26 Python source files that differ from the ticket base | pass; this round changed no Python source file |
| Import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `tools/check.py --static` | exit 1 at the guard: 1 PROTECTED_CHANGE for `src/smi_runtime/AGENTS.md`; the later stages did not run |
| Recorder `S20-r2corr` at `bb0b95d26110` | exit 1 at the guard, `valid` true; stages `node` and `python` not run |

- After the run of the 620 tests, only the comma in `src/smi_runtime/AGENTS.md` changed. The tests of the documents, the registries and the reads ran again after it: 142 passed.
- The recorder has 87 findings: 54 ASSERTION_CHANGE, 25 TEST_CHANGE and 8 PROTECTED_CHANGE. They are the 86 findings of `S20-r1corr` and `src/smi_runtime/AGENTS.md`.
- Record: `bb0b95d26110-1798127613771788000-f7a7eaf0df1d47f0ace979dc3c0927e7.json`. The result file names the record at the final head.

## Limits

- No real browser was run. The screen tests use the element stub and recorded real responses.
- I did not read or run the probe files of the reviewer. The new tests use the same inputs as the finding.
