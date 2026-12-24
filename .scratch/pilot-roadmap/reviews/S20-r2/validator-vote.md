# S20 review round 2 — Validator vote (blind third voter)

role: validator · generation: a5971d0e569f4652a3a839a605972260 · dispatch_id: S20-r2-validate

## Activation check

```text
$ pwd
/Users/makinarocks/smi-h2/sources/validator/a5971d0e569f4652a3a839a605972260/tree
$ git rev-parse HEAD
78a2896298f8fbad4c5041079fffa9a65a5b27eb        (= pinned SHA)
$ git branch --show-current
                                                (empty: detached HEAD)
```

Inputs read: candidates.md, S20-spec.md, S20-contract.md (AC13, AC14, AC16, Definitions, item 637 risk table), S20-constraints.md, S20-decided.md, S20-check-record.json, harness REVIEW.md and templates/voter.md. I opened no vote, hunt, candidate-C*, result, implementor, answers, issues, dispatch, ledger or holdout file. I read two hunter probe files that candidates.md names (`l1-closed-key.mjs` and `test_l4_polling_missing.py`) only to see their setup, and then wrote my own probes. No full suite was rerun.

Own probes (scratchpad, outside the tree): `/private/tmp/claude-501/s/408060573084/scratchpad/s20v/c1.mjs`, `/private/tmp/claude-501/s/408060573084/scratchpad/s20v/client/c2-orig.mjs`, `/private/tmp/claude-501/s/408060573084/scratchpad/s20v/client/c2-abort.mjs` (with `/private/tmp/claude-501/s/408060573084/scratchpad/s20v/client/harness-abort.mjs`), `/private/tmp/claude-501/s/408060573084/scratchpad/s20v/db/test_validator_c4_c5.py` (run through `dbtest_lock.sh --managed validator`).

Votes: REAL 5 (C1 MAJOR; C3, C4, C5, C7 MINOR) · NOT REAL 2 (C2, C6) · PRODUCT DECISION 0. No two candidates share a root cause.

---

## C1 — Topic keys `constructor` and `__proto__` collide with inherited client state

**Vote: REAL · Severity: MAJOR · own_repro: true**

Evidence:
- `monitoring-form.mjs:88` `initialMonitoring()` gives `topics: {}`. `:150` `draftOf` copies with `{...state.topics}`, which is again a plain object. `:122`, `:152`, `:153` and `:385` read `state.topics[topic]`. For `constructor` the lookup gives `Object.prototype.constructor`, and for `__proto__` it gives `Object.prototype`, never `undefined`. `apply` (`:186`, the conflict test at `:191`) then runs `form.conflict.kind` on that inherited value.
- Server side: `recent/store.py:123` and `monitoring_reads.py:97` accept `[a-z0-9_-]{1,80}`. Python dicts have no prototype, so MC1 and MR2 accept both keys.
- Own reducer probe (`c1.mjs`: `openTopic`, then `loaded` seq 1 with a valid `topicRead`):
```text
cushion-control own true stored.version 1 offers.edit true
constructor TypeError: Cannot read properties of undefined (reading 'kind')
__proto__ TypeError: Cannot read properties of undefined (reading 'kind')
tostring own true stored.version 1 offers.edit true
```
- The screen path fails at the same place. `monitoring.mjs:734` `state?.allowed.includes(...)` gets the inherited function or object, and `.allowed` is undefined. These are the only lowercase `Object.prototype` names that the grammar admits: `valueOf`, `toString` and the other members have capitals.

Severity sentence: Contract Definitions "**Topic key**: `[a-z0-9_-]{1,80}`" and AC14 "one state for each topic key and one for the new topic" fail. A saved topic with an admitted key cannot be read into the form or operated in M1. The input is REAL: an ordinary MC1 save produces it with no tampering. `constructor` is an ordinary English word and a real brand name, so it is a reachable topic key and not a rare one. That makes this MAJOR ("wrong result on a reachable input the contract covers").

**CORRECTION INSTRUCTION (class: every topic-keyed dictionary of the reducer state; covers C1 only)**
- Behaviour to reach (binding: Definitions "Topic key", AC14): for every key that matches `[a-z0-9_-]{1,80}`, `state.topics[key]` is `undefined` until the reducer creates a state for that key, and is an own property afterwards. `loaded`, `offers`, every control event and the screen sync work for `constructor` and `__proto__` exactly as they do for `cushion-control`. A state for `__proto__` never changes the prototype of `topics`.
- Layers: (1) `initialMonitoring` in `src/smi_review/static/client/monitoring-form.mjs` builds `topics` with no prototype. (2) `draftOf` copies it and keeps no prototype (for example `Object.assign(Object.create(null), state.topics)`). A spread copy brings `Object.prototype` back, so it must not be used. (3) The `monitoring.mjs` reads `form.topics[topic]` at `:536`, `:629`, `:651`, `:734`, `:769`, `:792`, `:804`, `:891` and `:1145` then stay correct with no change. Non-binding: use a null-prototype object instead of a `Map`. `tests/client/monitoring-form-check.mjs` (`:336`, `:343`, `:377`, `:407`) uses `Object.keys(state.topics)`, which works with a null-prototype object and not with a `Map`.
- Failing regression tests to commit first:
  - `tests/client/monitoring-form.test.mjs` (new in the range, so editable): test `inherited topic keys have their own form state`. For each of `constructor` and `__proto__`: start from `initialMonitoring()`, send `openTopic`, then `loaded` with `seq: 1` and a `topicRead` of version 1. Expected: no throw; `Object.hasOwn(state.topics, key)` is true; `state.topics[key].stored.version === 1`; `offers(state, key).edit === true`; `Object.getPrototypeOf(state.topics)` is unchanged by the `__proto__` state; and a state of a second key `cushion` added afterwards is unaffected.
  - `tests/client/monitoring.test.mjs`: test `the topic view mounts and loads for the key constructor`. Use `setup({path: '/monitoring/topics/constructor'})` with a `/monitoring/topics/constructor` route made from `recorded('topic', d => { d.topic_key = 'constructor'; })`. Expected: no throw after `settle()`; the settings form shows the recorded query; the `save` control follows `offers`.
- Scope limits: client modules only. No server, catalog, contract or checker-rule change. No other reducer behaviour changes. The checker default profile must still pass with an unchanged depth and state bound.

---

## C2 — A late MR1/MR2 freshness read for a closed key still changes the retained form

**Vote: NOT REAL · Severity: — · own_repro: true**

Evidence: the hunter's harness produces the effect, but the production client does not. When a key closes, `sync()` (`monitoring.mjs:525`) calls `entry.view.close()`, which calls `clear('closed')` (`freshness.mjs:163-165`). `clear` aborts every pending read controller (`freshness.mjs:40`). That controller's signal is the `signal` that `openRead` passes to `api.read` (`freshness.mjs:81-86`). `api.request` (`api.mjs:138-175`) forwards the abort to `fetch`. On abort it returns the synthesized `unavailable` error, so `answerRead` sends `readFailed`, not `loaded`. Production uses `globalThis.fetch` (`api.mjs:114`; `shell.mjs:9`), which rejects on abort. The fake `fetch` in `tests/client/monitoring-harness.mjs:73-87` ignores `init.signal`, and only that fake lets the late body arrive.

Own reproduction: the same scenario as the hunter (the scratchpad copy `c2-orig.mjs`), then a copy of the harness whose held fetch rejects when its signal aborts, as a browser `fetch` does (`c2-abort.mjs`):
```text
== original harness (fetch ignores abort), validator tree
closed view: /monitoring/topics after version: 2 after query: late after close
closed MR1 after: late defaults after close
== abort-aware fetch
closed view: /monitoring/topics before version: 1 before query: cushion
closed view: /monitoring/topics after version: 1 after query: cushion
closed MR1 before: cushion
closed MR1 after: cushion
```
AC13 "A late response for a closed or replaced key changes nothing" holds on the real transport. The input that makes it fail (a fetch that delivers a body after abort) is only the test double, so it is synthetic.

**CORRECTION INSTRUCTION (only if accepted; non-binding hardening, because no binding row fails on real input)**
- Behaviour: in `openRead`'s `read` (`monitoring.mjs:547-558`), after `await api.read(...)`, if `!current()`, do not dispatch `loaded` for that `seq`. Send `readFailed` for it instead, so that a pending F7 check ends as AC14/GF4 requires (as `failed`). `topicData` does not change.
- Regression test: `tests/client/monitoring.test.mjs`, test `a late MR2 body after the key closed changes nothing even when the transport ignores abort`. Use the harness `hold('/monitoring/topics/cushion')`, give the route version 2, tick the revalidation, navigate to `/monitoring/topics`, then resolve the hold. Expected: `screen.state.topics.cushion.stored.version === 1` and the edited query is unchanged. Repeat for MR1 with the key `monitoring-topics`.
- Scope: `monitoring.mjs` `openRead` only. No reducer or freshness change.

---

## C3 — Contract AC16 still says "the 54 reasons"

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence:
```text
$ git grep -n -E '5[34] (reasons|codes)|the 54' -- .scratch/pilot-roadmap/contracts/S20-contract.md docs src tests
.scratch/pilot-roadmap/contracts/S20-contract.md:82:  ... 53 codes, S20-R1-C12
.scratch/pilot-roadmap/contracts/S20-contract.md:278: ... blockers, the 54 reasons, the text codes, ...
.scratch/pilot-roadmap/contracts/S20-contract.md:352: | E52 | ... 53 reasons ...
docs/local-review.md:580: ... `M1_REASONS` (53 codes) ...
src/smi_review/AGENTS.md:58: ... `M1_REASONS` (53 codes) ...
```
`M1_REASONS` is at `monitoring_reads.py:81`. The round 1 C12 decision (b) required 53 "in the contract and every repeated count". One count in the contract stayed at 54, so the contract contradicts itself (`:82` against `:278`).

Severity sentence: this is doc drift in the binding contract text. AC16 says "the 54 reasons", but Definitions `:82` says "53 codes" and the code has 53. The text is real and tracked, with no runtime effect, so it is MINOR. Note: the file is under `.scratch/`, outside the product diff, so the correction is a coordinator contract edit and not an Implementor change.

**CORRECTION INSTRUCTION**
- Behaviour: `.scratch/pilot-roadmap/contracts/S20-contract.md:278` (AC16) says "the 53 reasons". No other text changes.
- Regression check (not a product test, because the file is in `.scratch`): `git grep -n -E '54 (reasons|codes)|the 54' -- .scratch/pilot-roadmap/contracts/S20-contract.md docs src tests` gives no line.
- Scope: one word in the contract. No code, test, doc or catalog change.

---

## C4 — With the polling tables missing, MR2 shows `monitoring_state_unreadable` and MC2 answers 503 with reason null

**Vote: REAL · Severity: MINOR · own_repro: true**

Evidence: `polling/store.py:212-214` returns `'activation_blockers': None` when `_installed` is false. `monitoring_reads.py:786` maps `None` to `[STATE_UNREADABLE]`. Own probe (`test_validator_c4_c5.py::test_c4_missing_polling_tables`, managed wrapper):
```text
C4 BEFORE blockers [] activate offered True
C4 AFTER state not_activated blockers ['monitoring_state_unreadable'] activations [] activate offered False
C4 MC2 503 unavailable None
2 passed
```
Expected, by contract Definitions "Activation blockers": "the ordered list of codes that MC2 returns now". MC2 returns no reason here. `monitoring_state_unreadable` is the code for settings or an enabled activation that cannot be read, and here both are readable. `src/smi_monitoring/polling/AGENTS.md` says that `topic_view` gives "empty values when the polling schema is not installed". `docs/local-review.md:717` documents the state ("If the optional polling tables are missing, the panel shows no activated history"). The schema is additive: `polling/store.py:62-67` `migrate`, and `docs/monitoring.md:432` says `MonitoringStore.migrate` installs it. I found no `migrate()` call in `src/smi_review`, so an older local database that has not been migrated again reaches this state. `activate_topic` is correctly hidden, so the only wrong result is the false unreadable-state blocker and its text.

Severity sentence: the Definitions meaning of `monitoring_state_unreadable` ("settings or an activation that cannot be read") fails on a documented older-database state. That state is reachable but rare, so this is MINOR.

**CORRECTION INSTRUCTION**
- Behaviour (binding): with the polling schema absent, MR2 `activation_blockers` does not contain `monitoring_state_unreadable`, and `activate_topic` stays hidden (S20-G11-G13: hide an action that always refuses). `polling_state` stays `not_activated`, and the lists stay empty with counts 0. Non-binding: which value MR2 then gives is not settled by the contract. Option (a): a new M1 reason (for example `monitoring_polling_unavailable`) with EN and KO text, as the first blocker and as the MC2 reason. Option (b): keep `[]` and gate `activate_topic` on schema presence in `_topic_actions`. Either needs an Answerer decision first.
- Regression test (new file, for example `tests/test_s20_r2_polling_schema.py`): `test_mr2_without_polling_schema_claims_no_unreadable_state`. Input: the `live_topic` fixture through `s20_support.M1`, then drop `monitoring_poll_occurrences` and `monitoring_poll_activations` (state of an unmigrated older database; name the producer in a comment per GF5). Expected: MR2 200; `'monitoring_state_unreadable' not in activation_blockers`; `activate_topic` not in `allowed_actions`; `activations == []` and `activation_count == 0`. The MC2 expectation follows the Answerer option.
- Scope: `PollingStore.topic_view` and/or `MonitoringReads` MR2 projection and `_topic_actions`. No schema change. The CLI and Python callers of `RecentPolling` do not change.

---

## C5 — MC2 activation replay decodes an unused damaged configuration before the duplicate lookup

**Vote: REAL · Severity: MINOR · own_repro: true** (PRE-EXISTING: yes, the baseline queries are at `polling/store.py:58` and `:63`)

Evidence: `polling/store.py:86` and `:94` run `SELECT * FROM monitoring_poll_activations ...` and then read only `request_digest` and `id`. The JSON loader decodes `configuration` as part of that select. Python refuses an integer of more than 4,300 digits, and the error becomes 503. Own probe (`test_c5_replay_after_damaged_configuration`; the configuration is changed by SQL on the activation ID from the receipt):
```text
C5 REPLAY CLEAN 200 duplicate
C5 REPLAY DAMAGED 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
C5 MR2 DAMAGED 200 reactivation_required
```
Severity sentence: the AC4 MC2 order ("the saved request (`duplicate`, …)" before current state) fails for an equal replay. No producer writes a 5,000-digit configuration (`activate` writes the fixed `CONFIGURATION`), so the input is SYNTHETIC and the severity is MINOR at most.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC4 MC2 order, E75 replay identity): an equal MC2 replay returns 200 `duplicate` with the stored activation ID whatever the stored `configuration` holds. A changed body with the same request ID still gives 409 `monitoring_poll_activation_conflict`.
- Change: the two replay lookups in `RecentPolling.activate` (`src/smi_monitoring/polling/store.py:86` and `:94`) select only `id, request_digest`.
- Regression test (new file, for example `tests/test_s20_r2_replay.py`): `test_mc2_equal_replay_ignores_damaged_configuration`. Input: `M1(live_topic(...))`; MC2 with request ID R, `first_window_end` `2026-10-28T11:00:00+00:00`, `confirmed` true, head 1; then `set_stored(db, 'monitoring_poll_activations', 'configuration', '9' * 5000, {'id': activation_id})` (producer named per GF5); then the same MC2 again. Expected: 200, `status` `duplicate`, the same `activation_id`. Then MC2 with R and another `first_window_end`: 409 `monitoring_poll_activation_conflict`.
- Scope: those two queries only. No schema change and no change for CLI or Python callers. MINOR and pre-existing, so under the round 2 rule this becomes a known issue unless the coordinator decides otherwise.

---

## C6 — `docs/monitoring.md:149` "The topic view shows the latest 100 windows … Older windows reopen by ID."

**Vote: NOT REAL · Severity: — · own_repro: true**

Evidence: the sentence sits in "Reopen and lifecycle", whose subject is the Python operations `list_topics`, `read_topic`, `read_window`, `timeline` and `read_observation`. In that paragraph "the topic view" is the `read_topic` result, and the sentence is accurate for it. `src/smi_monitoring/recent/store.py:202-213` has the docstring "Reopen configuration history and the latest one hundred source-free windows". It selects all revisions and `... ORDER BY window_end DESC LIMIT 100` windows. `read_window(id, actor)` reopens older windows by ID. The sentence is unchanged context in `git diff cda051a8 HEAD -- docs/monitoring.md`. Its round 1 twin (`docs/user-guide.md:880`) was user-facing and named "Topic pages", the retired English page. This sentence names a Python result. REVIEW.md counts doc drift only when it "states behaviour the code no longer has", and `read_topic` still has this behaviour. The shared term "topic view" with `:430` ("the topic view of M1") is a wording matter, not a misstatement.

**CORRECTION INSTRUCTION (only if accepted; non-binding wording)**
- `docs/monitoring.md:149`: replace "The topic view shows the latest 100 windows and all bounded topic revisions." with "`read_topic` returns the latest 100 windows and all bounded topic revisions." Keep "Older windows reopen by ID." If the docs freshness test reads this text, keep it passing. No code or test change.

---

## C7 — Registry literals that the "one spelling" rule forbids

**Vote: REAL (part 1 only) · Severity: MINOR · own_repro: true**

Evidence (own `ast` scan of the `semantic/` and `alerts/` owner directories for string literals equal to a constant of their own new registry, `codes.py` excluded):
```text
src/smi_monitoring/semantic/store.py 320 'collection_saturated'
src/smi_monitoring/semantic/method.py 68 'incomplete'
```
- Part 1 is REAL. `semantic/store.py:320` spells `'collection_saturated'` although the module imports `from . import codes` (`:24`) and `codes.COLLECTION_SATURATED` exists (`semantic/codes.py:24`). Two documents require the constant: contract AC16 ("The owners import their codes from them") and `docs/development.md` ("Emitters raise, return and store the constants"; "One spelling: in an owner module … no string literal is equal to a code of its registry"), which lists the controversy registry. The `method.py:68` `'incomplete'` is a sample-class value with another meaning (`live_page_sample` result), not the registry code `INCOMPLETE`. It is not a violation, but under the documented rule it needs an exceptions entry or a different spelling.
- Part 2 is not a finding: `tests/h3_registry_scan.py` covers only the five H3 registries. The contract allows only the `:80` consumer edit there (risk table `:637`), so no binding row requires a new check.
- Part 3 is not a finding: `monitoring_reads.py` is a consumer of `polling` (contract `:637`), not of `recent`. `docs/development.md` says "A literal that is equal to a code of another owner's registry is outside the rule for that file". The `_FIXTURE_CODES` risk is about a future change and has no reproduction.

Severity sentence: AC16 "The owners import their codes from them" fails at one site. The text is real, with no runtime difference (the literal equals the constant), so this is MINOR: doc and rule drift.

**CORRECTION INSTRUCTION**
- Behaviour (binding: AC16, `docs/development.md` One spelling): `src/smi_monitoring/semantic/store.py:320` uses `codes.COLLECTION_SATURATED`, and no other literal in `src/smi_monitoring/semantic/` or `src/smi_monitoring/alerts/` equals a code of its own registry, except listed different-meaning literals. Non-binding: rename the `'incomplete'` sample-class value or give it a `tools/registry_literal_exceptions.toml` entry with its reason; the agreement test must stay green.
- Regression test (new file, for example `tests/test_s20_r2_registry_literals.py`): `test_new_registry_owners_spell_no_code_literal`. Use an `ast` walk of every `.py` under `src/smi_monitoring/semantic` and `src/smi_monitoring/alerts`, `codes.py` excluded, against the string constants of `smi_monitoring.semantic.codes` and `smi_monitoring.alerts.codes`. Expected: the found set equals the explicit exception set (`{('src/smi_monitoring/semantic/method.py', 'incomplete')}` unless renamed); today it also holds `semantic/store.py` `'collection_saturated'`, so the test fails first.
- Scope: one expression in `semantic/store.py`, plus the optional exceptions entry. No edit to the protected `tests/h3_registry_scan.py` beyond its approved entry. No change to registry values.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"NOT REAL","severity":"","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
