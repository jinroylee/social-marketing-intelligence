# S20 round 2 accepted findings (reviews/S20-r2/)

Tally: `python3 tools/tally.py reviews/S20-r2` (2 Claude-voter votes and 1 Validator vote for each of 7 candidates; the Claude fallback lead wrote the merge and ran the votes after the Codex lead stopped at a content notice).

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MAJOR | fix |
| C3 | MINOR | MINOR | known issue (round 2 corrects only MAJOR and BLOCKER) |
| C4 | MINOR | MINOR | known issue |
| C5 | MINOR | MINOR | known issue |
| C7 | MINOR | MINOR | known issue |
| C2, C6 | - | - | rejected (NOT REAL) |

No Answerer decision exists for round 2.

Coordinator decisions (binding):
- Gate residual (not a review finding): in tests/test_s20_monitoring_reads.py, `test_e102_e103_e150_lower_bounds_and_saturated_baselines` indexes `data['limitations']` (about line 296: `assert data['limitations'] == limitations and ...`, where `limitations` is a loop variable) without a literal list or a `len(...)` check. Add an exact length assertion for each indexed list in that function (for example `assert len(data['limitations']) == len(limitations)`), so that the committed holdout rule E94 passes. This is your own S20 test file.
- Protected file edit approved by the coordinator under the owner's delegation: change `src/smi_runtime/AGENTS.md` line 11 as you proposed in the round 1 correction report ("takes the alert detect refusals from `smi_monitoring.alerts.codes`, and names the schedule refusals that have no owner registry."). It is listed in the sign-off pack as a PROTECTED_CHANGE.
- This correction is focused: no full serial pytest. Run the touched test files, all tests/test_s20_*.py through the managed wrapper, all client Node tests, check_client, the checker, ruff, mypy, import contracts, check_docs and the recorder with the label S20-r2corr.

## Validator correction instructions

### C1 — Topic keys `constructor` and `__proto__` collide with inherited client state

**CORRECTION INSTRUCTION (class: every topic-keyed dictionary of the reducer state; covers C1 only)**
- Behaviour to reach (binding: Definitions "Topic key", AC14): for every key that matches `[a-z0-9_-]{1,80}`, `state.topics[key]` is `undefined` until the reducer creates a state for that key, and is an own property afterwards. `loaded`, `offers`, every control event and the screen sync work for `constructor` and `__proto__` exactly as they do for `cushion-control`. A state for `__proto__` never changes the prototype of `topics`.
- Layers: (1) `initialMonitoring` in `src/smi_review/static/client/monitoring-form.mjs` builds `topics` with no prototype. (2) `draftOf` copies it and keeps no prototype (for example `Object.assign(Object.create(null), state.topics)`). A spread copy brings `Object.prototype` back, so it must not be used. (3) The `monitoring.mjs` reads `form.topics[topic]` at `:536`, `:629`, `:651`, `:734`, `:769`, `:792`, `:804`, `:891` and `:1145` then stay correct with no change. Non-binding: use a null-prototype object instead of a `Map`. `tests/client/monitoring-form-check.mjs` (`:336`, `:343`, `:377`, `:407`) uses `Object.keys(state.topics)`, which works with a null-prototype object and not with a `Map`.
- Failing regression tests to commit first:
  - `tests/client/monitoring-form.test.mjs` (new in the range, so editable): test `inherited topic keys have their own form state`. For each of `constructor` and `__proto__`: start from `initialMonitoring()`, send `openTopic`, then `loaded` with `seq: 1` and a `topicRead` of version 1. Expected: no throw; `Object.hasOwn(state.topics, key)` is true; `state.topics[key].stored.version === 1`; `offers(state, key).edit === true`; `Object.getPrototypeOf(state.topics)` is unchanged by the `__proto__` state; and a state of a second key `cushion` added afterwards is unaffected.
  - `tests/client/monitoring.test.mjs`: test `the topic view mounts and loads for the key constructor`. Use `setup({path: '/monitoring/topics/constructor'})` with a `/monitoring/topics/constructor` route made from `recorded('topic', d => { d.topic_key = 'constructor'; })`. Expected: no throw after `settle()`; the settings form shows the recorded query; the `save` control follows `offers`.
- Scope limits: client modules only. No server, catalog, contract or checker-rule change. No other reducer behaviour changes. The checker default profile must still pass with an unchanged depth and state bound.

---
