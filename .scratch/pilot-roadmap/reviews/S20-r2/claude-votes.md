# S20 review round 2 — blind votes (Claude fallback review lead)

Two fresh, independent voter subagents per candidate (claude-1, claude-2), each with only its own candidate text (OUT/candidate-texts/Cn.md), the inputs and harness/templates/voter.md as brief. No voter saw another vote or the hunt files. Each vote file is kept in OUT/votes/; voter probes are in OUT/probes-votes/. Review head 78a2896298f8fbad4c5041079fffa9a65a5b27eb.

---

# Vote C1 (voter claude-1)

Vote: REAL. Severity: MAJOR. own_repro: true (client reducer and screen mount, both probes run by me). For the server side (MC1 saves the key, MR2 reads it back) I rely on the code and the hunter's managed-DB run. I did not run the DB probe again.

Evidence
- Contract Definitions: "Topic key: `[a-z0-9_-]{1,80}`". The server uses `re.fullmatch(r'[a-z0-9_-]{1,80}', key)` (src/smi_monitoring/recent/store.py:123) and `_TOPIC_KEY.fullmatch` (src/smi_review/monitoring_reads.py:538, 619). It has no reserved-name guard, so it accepts `constructor` and `__proto__`. The new-topic form check (monitoring-form.mjs:47, 117) and the route parser (monitoring.mjs:23, 42) use the same grammar, so a marketer can type either key and open it. This is real input through the documented user path, not synthetic input.
- AC14 requires "one state for each topic key". `initialMonitoring()` returns `topics: {}` (monitoring-form.mjs:88). `reduceMonitoring`, `draftOf().get` and `offers` index it as `state.topics[topic]`, with no own-property check. `apply()` sees an inherited value, not `undefined`, so `?? blank(topic)` never runs. Then `untouched()` reads `.kind` of `undefined` (`form.in_flight` is missing).
- My own probe, probes-votes/C1-claude-1/reducer_probe.mjs (the reducer only: openTopic, readStarted, then `loaded` with a valid `topicRead` result):
```
INHERITED_ADMITTED ["constructor","__proto__"]
FAIL constructor TypeError: Cannot read properties of undefined (reading 'kind')
  pre-read lookup constructor function
FAIL __proto__ TypeError: Cannot read properties of undefined (reading 'kind')
  pre-read lookup __proto__ object
LOADED cushion-control version 1 offers.save false edit true
  pre-read lookup cushion-control undefined
```
- Screen mount (I ran the hunter's l2_real_client.mjs; it fed real MR2 bodies to the repository DOM harness):
```
MOUNT __proto__ TypeError: Cannot read properties of undefined (reading 'includes')
    at Object.update (.../monitoring.mjs:736:37)  at renderTopic (monitoring.mjs:1083) ...
MOUNT constructor TypeError: ... (reading 'includes')
```
- Effect: after a successful MC1, the topic view for these keys throws on the first read and on render. The saved topic cannot be viewed or operated in M1 (AC11, AC14). The control key works.
- Severity: MAJOR, because the screen gives a wrong result (an exception, so the view cannot be used) on an input that the contract grammar explicitly admits and that the normal UI path can reach. You could argue for MINOR ("rare reachable input"), but the failure is total for the topic. The repository also already treats prototype-name keys as a hostile class it must handle (tests/client/h3-registry.test.mjs:31, decisions-catalog.test.mjs:63). For these reasons I keep MAJOR.


---

# C1 — vote by claude-2

Vote: **REAL**. Severity: **MINOR**. own_repro=true.

Requirement: the contract Definitions give the topic key as `[a-z0-9_-]{1,80}`, and AC14 says `monitoring-form.mjs` keeps "one state for each topic key". The keys `constructor` and `__proto__` match that pattern. The server saves them and reads them back. But the reducer stores forms in a plain `{}` (`monitoring-form.mjs:88`), and its lookups (`:122`, `:152-153`, `:385`) return inherited `Object.prototype` members for these keys. As a result, `apply()` reads `form.conflict.kind` on a value that is not a form, and it throws.

Own reproduction (the probes are under `probes-votes/C1-claude-2/`):
1. `test_c1_server_keys.py`, run through `dbtest_lock.sh --managed review`. These are real MC1 and MR2 calls on the managed PostgreSQL:
```
C2 MC1 constructor 200 configured
C2 MR2 constructor 200 constructor 1 ['configure_topic', 'activate_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
C2 MC1 __proto__ 200 configured
C2 MR2 __proto__ 200 __proto__ 1 [...same...]
C2 MC1 tostring 200 configured   (control)
1 passed
```
2. `real_bodies_probe.mjs`. It feeds those real MR2 envelopes through `topicRead` and then the events `openTopic`, `readStarted` and `loaded`:
```
REAL constructor THROW TypeError: Cannot read properties of undefined (reading 'kind')
REAL __proto__ THROW TypeError: Cannot read properties of undefined (reading 'kind')
REAL tostring loaded version 1 protoPolluted= false
```
3. `reducer_probe.mjs` (a synthetic read) gives the same result: `cushion-control`, `tostring` and `valueof` load, and `constructor` and `__proto__` throw.
4. I also ran the hunter's `l2_real_client.mjs` as a secondary check. Its mount step gives `MOUNT __proto__ TypeError ... (reading 'includes')` and the same error for `constructor`. This is from `monitoring.mjs:736`, `state?.allowed.includes`.

Reachability: real. A marketer can type either key in the new-topic form, and MC1 accepts it. After that, the topic view of that topic cannot load or be operated, so AC11 and AC14 fail for these keys.

Why MINOR and not MAJOR: REVIEW.md gives MINOR for "wrong result on a rare reachable input". Only two keys in the admitted grammar are affected (the hunter's enumeration and my probe agree), and they are unlikely topic names. No data is lost and other topics still work. If the tally reads "covered by the contract grammar" as enough, MAJOR is defensible, but I vote MINOR.


---

# Vote: C2 (voter claude-1)

**Vote: NOT REAL** (the claimed effect cannot be reached with a real fetch; if the lead counts it anyway, MINOR at most, because it reproduces only with a synthetic transport)

Evidence (own reproduction at the review head, own_repro=true):
- Closing a key aborts its read. `sync()` calls `entry.view.close()`. In `freshness.mjs`, `close()` calls `clear('closed')`, which runs `entry.controller.abort()` for each pending read (freshness.mjs:40, :165). `openRead` passes that signal to `api.read(path, {signal})`. `api.request` forwards it to `fetch` (api.mjs:141-155). A browser fetch with an aborted signal rejects, also while the body is read (`consume` -> reader.read rejects). `api.request` then returns the UNAVAILABLE error envelope at close time. `answerRead` sends only `readFailed`, which changes only F7 `check` (monitoring-form.mjs:371-374). F1 and F2 do not change.
- The hunter's reproduction works only because the stub `fetch` in `tests/client/monitoring-harness.mjs:75-89` ignores `init.signal`. It waits on `held.promise` and then returns a 200 body after the abort. A real fetch never does this.
- My probes are in probes-votes/C2-claude-1/. probe.mjs (MR2) and probe-mr1.mjs (MR1) use the hunter's sequence. They run against (a) the in-tree harness and (b) harness-abort.mjs. File (b) is a copy of the harness with one change: the held fetch rejects with AbortError when its signal is aborted, as a browser fetch does.
```
monitoring-harness.mjs MR2 after late answer: stored 2 edited.query V2-LATE last_read 4 aborted "n/a"
harness-abort.mjs      MR2 after late answer: stored 1 edited.query cushion last_read 2 aborted ["/monitoring/topics/cushion"]
monitoring-harness.mjs MR1 after: MR1-LATE aborted "n/a"
harness-abort.mjs      MR1 after: cushion aborted ["/monitoring/topics"]
```
- Race window: the late answer could only apply if the response body were fully read before the navigation. The steps from the last chunk to `answerRead` run only as microtasks, so a click or `popstate` task cannot come between them. That response is then not late.
- What remains is a defensive gap: `answerRead` is not guarded by `current()` (monitoring.mjs:555-556). Only a transport that ignores AbortSignal reaches it. The cited AC13 bullet ("A late response for a closed or replaced key changes nothing") holds in the product.


---

# C2 vote: claude-2

**Vote: REAL. Severity: MINOR. own_repro: true.**

Requirement: contract AC13, last bullet: "A late response for a closed or replaced key changes nothing." The keys listed in AC13 include `monitoring-topics` and `monitoring-topic:<key>`. The bullet has no qualifier.
Code at the review head: `monitoring.mjs` `openRead.read` checks only `closed` (the whole mount) and then calls `answerRead(topic, seq, response)`. The guard `current()` applies only in `show` and `withhold`. So a held MR1/MR2 answer reaches the reducer (`loaded`) and `topicData` after its key closed.

My own probe (OUT/probes-votes/C2-claude-2/probe.mjs, real-client harness, recorded envelopes). Steps: open topic `cushion`; a second writer gives revision 2; the 15 s timer starts MR2 and the probe holds it; navigate to the topic list (this closes `monitoring-topic:cushion`); release the held answer; then go back to the topic with the navigation read held. Literal output:
```
A open: /monitoring/topics/cushion stored.version 1 edited.query cushion last_read 2
B closed: /monitoring/topics stored.version 1 edited.query cushion last_read 2
C late answered: /monitoring/topics stored.version 2 edited.query rev2 from second writer last_read 4
   GET calls after nav: GET /monitoring/snapshots
D returned (nav read held): /monitoring/topics/cushion query field value: rev2 from second writer
E nav read applied: stored.version 2 query field value: rev2 from second writer
```
The hunter's probe also reproduces with the same numbers (OUT/probes-votes/C2-claude-2/hunter-probe.log), and the MR1/new-topic case too (`cushion` -> `late defaults after close`).

The answer for the closed key changed F1, F2 and F8 and the retained MR2 body. When the marketer goes back, the form shows the late value before the navigation read applies. The existing E86 test covers only window reads (MR5).

Why the severity is MINOR and not higher:
- R1 (sequence vs `last_read`) still drops older answers. A late answer is applied only when it is the newest read that started. So it never moves the form back to older data. In this sequence it shows the same revision that the return navigation read then confirms.
- A dirty F2 is kept by R2. No command is sent. No governed value is involved.
- There is a possible counter-reading: the per-topic form state is screen memory that R9 updates "also when topic B is open". I do not think this makes it a product decision. The AC13 bullet is explicit, and the code lets this read through only by accident: `current()` exists and is used in `show`/`withhold`, but not before `answerRead`.


---

# Vote C3 — claude-1

**Vote: REAL. Severity: MINOR. own_repro=true.**

The contract at review HEAD 78a28962 contradicts itself: AC16 still says "54 reasons". The code, the catalogs, the docs and the tests all use 53. The Answerer's C12 decision (b) set the count to 53 everywhere, and correction instruction C12 says to change the contract too: "the contract (AC8 or wherever the 54 reasons are counted)". One instance was left out. The finding affects only the document; nothing at runtime changes, so MINOR.

Evidence (probes in probes-votes/C3-claude-1/: grep.log, count.log):
```
$ git grep -n -E '5[34] (reasons|codes)|the 5[34]\b' HEAD -- .scratch/pilot-roadmap/contracts/S20-contract.md docs src tests tools
S20-contract.md:82:  ... `M1_REASONS` ...; 53 codes, S20-R1-C12):
S20-contract.md:278: ... stalled reasons, blockers, the 54 reasons, the text codes, ...   (AC16)
S20-contract.md:352: | E52 | C4.6 | Numbers in the changed docs: 97 tables, 53 reasons, ...
docs/local-review.md:580: ... `M1_REASONS` (53 codes) or null.
src/smi_review/AGENTS.md:58: ... `M1_REASONS` (53 codes) or null ...
$ node -e (count catalog keys starting with monitoring.reason.)
catalogs en 53
catalogs ko 53
$ git grep 'len(M1_REASONS)' HEAD -- tests
tests/test_s20_client_display.py:104: ... == 53
tests/test_s20_docs.py:130: ... len(M1_REASONS) == 53
tests/test_s20_monitoring_routes.py:100: ... == 53
```
Two limits on this probe:
- I could not import `M1_REASONS` in Python. uv cannot create a .venv in the read-only worktree, and the system python has no psycopg. I relied on the three test assertions and on the catalog counts instead.
- The tracked HEAD contract has amendments that the inputs copy does not have. In inputs/S20-contract.md, E52 still says 54. At HEAD only AC16:278 is left. This is the only stale instance in src, tests, docs, tools and the contract.

PRE-EXISTING: no. At the baseline, 54 was correct; decision C12 made this line stale.


---

# Vote C3 — claude-2

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence (worktree at 78a28962; log: probes-votes/C3-claude-2/probe.log):
- `git grep -n -E '5[34] (reasons|codes)|the 54' -- .scratch/pilot-roadmap/contracts/S20-contract.md docs src tests`:
  - `S20-contract.md:82: ... 53 codes, S20-R1-C12):`
  - `S20-contract.md:278: ... stalled reasons, blockers, the 54 reasons, the text codes, ...` (AC16)
  - `S20-contract.md:352: | E52 | ... 53 reasons, 15 routes ...`
  - `docs/local-review.md:580: ... M1_REASONS (53 codes) or null.`
  - `src/smi_review/AGENTS.md:58: ... M1_REASONS (53 codes) ...`
- Catalog keys: `git grep -c "monitoring\.reason\." -- '*catalogs.mjs'` -> 106 (53 EN + 53 KO).
- Tests assert 53: tests/test_s20_client_display.py:104, tests/test_s20_docs.py:130, tests/test_s20_monitoring_routes.py:100.
- Requirement: S20-r1-accepted.md:30 "C12 (Answerer decision b) changes the number of M1 reasons from 54 to 53 in the contract ...";
  :118 "the contract (AC8 or wherever the 54 reasons are counted)"; S20-decided.md:16 "The count of M1 reasons is now 53 everywhere."
- The C12 correction commit 0ca8463e updated :82 and E52 but left AC16 :278 at 54, so the contract is internally
  inconsistent with itself and with the decided rule.

Severity: doc drift in a tracked contract that misstates a count; no runtime effect (code, catalogs, docs and tests
all agree on 53). Real text, not synthetic input. MINOR per REVIEW.md:31.


---

# C4 vote: claude-1

**Vote: REAL. Severity: MINOR. own_repro: true.**

## Evidence

1. Code at the review head. `PollingStore.topic_view` (`src/smi_monitoring/polling/store.py:212-214`) returns `'activation_blockers': None` when `_installed` is false. `MonitoringReads.topic` (`src/smi_review/monitoring_reads.py:786`) maps `None` to `[STATE_UNREADABLE]`. The docstring at store.py:209 says `None` means "the current settings or the enabled activation cannot be read". Neither is true here.
2. Requirements that this breaks:
   - Contract, "Activation blockers": "The first code equals the MC2 reason".
   - `monitoring_state_unreadable` is reserved for settings or an activation that cannot be read (contract line 173).
   - `polling/AGENTS.md`: `topic_view` gives "empty values when the polling schema is not installed".
   - `docs/local-review.md:717`: "If the optional polling tables are missing, the panel shows no activated history".
3. My own probe (`probes-votes/C4-claude-1/t/test_c4_claude1.py`, log `run.log`; managed wrapper, review DB). It drops the two tables separately (no CASCADE) and then uses the suggested end from the control read:
```text
CONTROL blockers [] suggested 2026-10-28T11:00:00+00:00
regclass {'t': None}
MR2 state not_activated activations [] count 0
MR2 suggested_first_window_end None
MR2 activation_blockers ['monitoring_state_unreadable']
MR2 allowed_actions ['configure_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
MC2 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} {}
1 passed
```
   M1 shows `monitoring.blocker.monitoring_state_unreadable`, "The stored settings or the stored activation cannot be read." (catalogs.mjs:2505). The MC2 reason is null, so the first blocker does not equal it.
4. Reachability and severity:
   - The state is documented, and the code handles it on purpose (the `_installed` branches, AGENTS.md, local-review.md). It is a supported path, not an invented one.
   - In practice it occurs only in a database that was migrated after the recent schema (4aa3535e, 2026-10-28 01:00) and before the polling schema (94a0e334, 2026-10-28 14:17), and that was never migrated again. `smi-ingest migrate` installs the polling schema (`MonitoringStore.migrate` calls `RecentPolling.migrate`).
   - I made the state with DROP TABLE, so this reproduction uses a synthetic state.
   - The path fails closed: `activate_topic` is not offered and MC2 writes nothing. The harm is a wrong diagnostic text, plus a blocker/MC2 reason mismatch that breaks a contract invariant. That is MINOR.


---

# C4 vote — claude-2

Vote: REAL. Severity: MINOR. own_repro=true.

Evidence:
- Own probe `probes-votes/C4-claude-2/t/test_c4_claude2.py` (polling tables RENAMED, not dropped; control read first), managed wrapper run review-20261224230202-49917, log `probes-votes/C4-claude-2/run.log`:
```
CONTROL blockers [] suggested 2026-10-28T11:00:00+00:00 state not_activated
ABSENT state not_activated blockers ['monitoring_state_unreadable'] suggested None
ABSENT activations [] 0 attempts 0
ABSENT actions ['configure_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
ABSENT MC2 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
ABSENT MR3 200
1 passed
```
- Differs from: contract "Activation blockers" ("the ordered list of codes that MC2 returns now ... The first code equals the MC2 reason"; E59) — MC2 has reason null, MR2's first blocker is `monitoring_state_unreadable`. `polling/store.py:209` docstring says blockers are `None` only when settings or the enabled activation cannot be read; `store.py:212-214` also returns `None` for a missing schema, and `monitoring_reads.py:786` turns it into the unreadable code, so M1 tells the user stored state is unreadable when nothing stored is damaged. `polling/AGENTS.md` promises "empty values when the polling schema is not installed".
- Reachability: the missing-schema state is a designed, documented path (`_installed`, already in the baseline `cda051a8` polling store lines 93/122/145; `docs/local-review.md:717` "If the optional polling tables are missing ... older local databases stay preserved"). A real DB in that state exists: recent (4aa3535e, 01:00), alerts (2132df92, 01:36) and semantic (bd1c085f, 07:53) schemas predate the polling schema (94a0e334, 14:17, same day) and none changed since, so a database migrated in that window serves MR2 today without polling tables. The window is narrow and `smi-ingest migrate` fixes it, hence rare.
- Impact bounded: no write, `activate_topic` correctly not offered, panel shows no history as documented; only the stated reason (and the MC2 503 with null reason) is wrong. MINOR.
- Note for the fix: the contract names no code for "schema not installed"; `[]` would offer `activate_topic` that then 503s, so the remedy needs a choice (e.g. no blocker text / a distinct prerequisite), but the current output is wrong against the docstring and E59 either way.


---

# C5 vote — claude-1

**Vote: REAL. Severity: MINOR** (the input is synthetic: SQL replaced the owner-written `configuration`, so MINOR is the cap). own_repro=true.

Requirement: contract AC4 MC2 order is "operator role; `first_window_end` as a time; the saved request (`duplicate`, or `monitoring_poll_activation_conflict`); topic; readable settings ...". AC7 says that MC2 for an activation whose `configuration` cannot be read is 409 `monitoring_state_unreadable`. "M1 unreadable value" names "an integer of more than 4,300 digits" as a damage class, and E38 lists the activation `configuration` as one of the C3.7 targets. Under either reading the answer must be `duplicate`/`conflict`, or 409 `monitoring_state_unreadable`. The route gives neither: it answers 503 with reason null and retry `unknown-external-response`, which tells the client that the command may have written.

Cause: `RecentPolling.activate` (`src/smi_monitoring/polling/store.py:86`, `:94`) runs `SELECT *` on a plain cursor. The JSON loader decodes `configuration` before the code reads `request_digest`/`id`, and raises ValueError. That error is not in OWNER_REFUSALS, so `command_call` passes it on to the router as 503. Other activation reads use `marked_cursor`.

Own probe (OUT/probes-votes/C5-claude-1/c5_vote_probe.py, log run1.log; run through dbtest_lock.sh --managed review). Equal MC2 replay, then the same request ID with a different body, then MR2, then a direct owner call:
```
REPLAY control_list 200 {"status": "duplicate", ... "activation_id": "24c29a3c-..."}
CONFLICT control_list 409 {... "reason": "monitoring_poll_activation_conflict"}
REPLAY control_4300 200 {"status": "duplicate", ...}
REPLAY huge_5000 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
CONFLICT huge_5000 503 {"code": "unavailable", ... "reason": null}
MR2 huge_5000 200 reactivation_required null
OWNER huge_5000 ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; ...
REPLAY deep 200 {"status": "duplicate", ...}
1 passed, 2 warnings in 1.42s
```
Scope: only the integer of more than 4,300 digits triggers it. The 4,300-digit control, `[]` and 10,000-deep nesting all replay as `duplicate`. The conflict path is also affected: the same ID with another body gives 503, not `monitoring_poll_activation_conflict`. MR2 on the same row stays 200. PRE-EXISTING: both `SELECT *` replay queries are at baseline cda051a8 (`store.py:58`, `:63`). The MC2 browser route that reaches them is new in the range.


---

# C5 vote — claude-2

**Vote: REAL. Severity: MINOR** (the stored value is synthetic, written by SQL; no documented producer writes it; PRE-EXISTING query shape, the M1 MC2 route that reaches it is new). own_repro=true.

## Evidence
Own probe: `probes-votes/C5-claude-2/c5_probe.py` (log `run1.log`), run through dbtest_lock.sh --managed review at 78a28962. It runs MC2 with a fixed request_id, damages `monitoring_poll_activations.configuration` by SQL (`set_stored`), then replays the same body and request_id. Controls: a new request_id, a replay after MC3 pause (E75), and MR2.

```
C5 readable     replay= 200 duplicate      | new-id 409 monitoring_poll_already_active | paused-replay 200 duplicate | MR2 200
C5 []           replay= 200 duplicate      | new-id 409 monitoring_state_unreadable  | paused-replay 200 duplicate | MR2 200
C5 1000…(5000d) replay= 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
                                           | new-id 409 monitoring_state_unreadable  | paused-replay 503 (same body) | MR2 200
C5 [*5000…      replay= 200 duplicate      | new-id 409 monitoring_state_unreadable  | paused-replay 200 duplicate | MR2 200
C5 1e400        replay= 200 duplicate      | new-id 409 monitoring_state_unreadable  | paused-replay 200 duplicate | MR2 200
5 passed, 2 warnings in 2.54s
```

Cause: `src/smi_monitoring/polling/store.py:86` and `:94` use `SELECT *` with the default JSON loader. Python's 4,300-digit int limit raises while the row is decoded, before the code reads `request_digest`/`id`. Other paths use `marked_cursor` (`_enabled`, :128), so a new request_id gets the specified 409.

Requirements it breaks: contract AC4 MC2 order puts "the saved request (`duplicate`, …)" right after the time check. E75 requires `duplicate` for an equal replay after a pause. AC7 says an unreadable activation `configuration` gives MC2 409 `monitoring_state_unreadable` and that the command writes nothing. Under either reading, 503 `unknown-external-response` is not a specified answer. It also tells the operator the command "may have written" when it wrote nothing. The fault is only in the over-limit-integer class: list, deep and non-finite values replay correctly. The same digits value is a C3.7 value in E38, and on this row a new request_id handles it correctly.

Severity: MINOR. It needs a synthetic SQL corruption. The effect is a wrong 503 on an idempotent replay, with no write and no paid call.


---

# C6 vote, voter claude-1

**Vote: NOT REAL** (the severity field is MINOR only because the schema needs a value; if others accept the finding, MINOR is the ceiling: it is prose with no behaviour effect)

## Evidence (own probe: probes-votes/C6-claude-1/probe.txt)
1. The sentence is in the paragraph that describes the Python reopen operations. It is not about the browser. It was written in 4aa3535e together with `read_topic`: "`list_topics(actor)`, `read_topic(key, actor)`, `read_window(id, actor)`, `timeline(...)` and `read_observation(id, actor)` reopen ... The topic view shows the latest 100 windows and all bounded topic revisions; older windows reopen by ID. Timeline pages contain 1–100 distinct captures ..." Each sentence there describes the result of one listed operation: topic view = `read_topic`, "reopen by ID" = `read_window(id)`, timeline pages = `timeline()`.
2. At the baseline cda051a8 the phrase "topic view" occurs only at docs/monitoring.md:149 in docs/ and src/. The browser page was then called the "topic page" (see the old :430 "the topic page"). So the term did not come from the retired English page.
3. At HEAD the sentence is still exactly true for `read_topic` (src/smi_monitoring/recent/store.py:202-213): all revisions `ORDER BY version` with no limit, and windows `ORDER BY window_end DESC LIMIT 100`. `read_window(id)` reopens any older window. `read_topic` is still a live interface (polling/store.py:174).
4. Round 1 drew this same line on purpose. In the C5 correction instruction (S20-r1-accepted.md:67), the Scope says "docs/user-guide.md only ... `docs/monitoring.md:168` (Python `timeline()`) stays." The "Timeline pages contain 1–100" sentence is the twin of :149 in the same paragraph and describes the Python owner. Round 1 kept it as correct Python prose. The user-guide sentence that C5 fixed ("Topic pages show the latest 100 windows") was about the browser.
5. AC17 asks docs to "state the installed S20 behavior". The installed `read_topic` behaviour has not changed, so this sentence still meets AC17. AC2/MR3 paging is about the M1 HTTP read. The sentence does not claim anything about MR3. Where the doc means the browser it says so ("the topic view of M1", :430; "The M1 screen shows topic, window and capture views", :183).

## Residual
The plain words "The topic view" next to "topic view of M1" can be read in two ways. A wording nit (for example "`read_topic` returns ...") would remove that. But the statement is not false for what it describes, and the hunter's reading (M1 view) goes against the paragraph's subject and round 1's scope decision.


---

# Vote C6 — claude-2

Vote: **NOT REAL**. Severity: MINOR, recorded only because the field is required. If others count it, it is wording polish at most.

Evidence (own probe at HEAD 78a28962; full output in `probes-votes/C6-claude-2/probe.txt`):

- `docs/monitoring.md:149` is in "Reopen and lifecycle". The paragraph names the Python operations `list_topics`, `read_topic`, `read_window`, `timeline` and `read_observation`. Its next sentences follow those operations in order: "Window reads ... at most 100 observations" refers to `read_window`, "The topic view shows the latest 100 windows and all bounded topic revisions" refers to `read_topic`, and "Older windows reopen by ID" refers to `read_window(id)`.
- That `read_topic` behaviour is still installed:
  `HEAD:src/smi_monitoring/recent/store.py-203: """Reopen configuration history and the latest one hundred source-free windows."""`
  `-209: revisions = ... monitoring_topic_revisions WHERE topic_id=%s ORDER BY version` (all revisions)
  `-210: ... monitoring_windows WHERE topic_id=%s ORDER BY window_end DESC LIMIT 100`
  So every clause of the sentence is true of the operation the paragraph documents.
- `git grep -n read_topic HEAD -- src/smi_review` gives no output. M1 does not use `read_topic`. The sentence therefore does not describe M1, and the S20 change did not make it false.
- The round 1 C5 twin is different. `docs/user-guide.md:880` said "Topic pages show the latest 100 windows", which names the browser pages directly. The retired page (`cda051a8:src/smi_review/recent_views.py:68` "Latest 100 windows") rendered `read_topic` output. Retiring the page made the user-guide sentence false. It did not change what `read_topic` returns. The C5 correction was also limited to the user guide: "Scope: docs/user-guide.md only ... `docs/monitoring.md:168` (Python `timeline()`) stays". The same Python-scoped reading applies to this paragraph.
- The ambiguity is real but small. Since S20, the same document also uses "topic view" for the M1 screen (`:183` "shows topic, window and capture views", `:430` "the topic view of M1"). `:430` adds "of M1", which shows that the bare term here does not have to mean M1. A clearer wording ("`read_topic` returns ...") would be harmless polish. It is not a gap between the documented behaviour and the installed behaviour. AC2 and AC17 do not require this Python paragraph to describe MR3 paging.

Reproduction: static `git grep` and `git show` at the review head. No DB test was needed, because the claim concerns doc text against SQL that is visible in the code.


---

# C7 vote: claude-1

**Vote: REAL. Severity: MINOR. own_repro=true** (independent `ast` probe; I did not run the hunter's probes)

Evidence:
- Rule: `docs/development.md` "Reason-code registries" lists the new controversy registry (`src/smi_monitoring/semantic/codes.py`, sets STATUSES/OUTCOMES/REASONS/LIMITATIONS/CODES). "Emitters raise, return and store the constants." "One spelling": "In an owner module (the registry directory and every directory below it), no string literal is equal to a code of its registry." Contract AC16 (`S20-contract.md:277`): "The owners import their codes from them."
- Probe `probes-votes/C7-claude-1/owner_literals.py` (all listed sets of each new registry; docstrings excluded; log `owner_literals-allsets.log`):
```
controversy: src/smi_monitoring/semantic/method.py:68: 'incomplete'
controversy: src/smi_monitoring/semantic/store.py:320: 'collection_saturated'
```
  `'collection_saturated'` is `codes.COLLECTION_SATURATED` (in CONTROVERSY_LIMITATIONS and CONTROVERSY_REASONS, not in CONTROVERSY_CODES). `method.py:68 'incomplete'` is a sample class with another meaning (not counted). No alerts-owner literal equals a volume code.
- Baseline `git show cda051a8:src/smi_monitoring/semantic/store.py`: the same literal is at `:147` and `:222`; `semantic/codes.py` does not exist at baseline. The range converted `:147` to `codes.COLLECTION_SATURATED` (now `store.py:203`) but left `:222` (now `:320`). So the violation of the new rule is introduced by the range (the rule only applies once the registry exists).
- Part (2) is true (`tests/h3_registry_scan.py` OWNERS/MODULES list only api/wait/cost/recent/polling), but the contract's approved test-change list (`:639`) asks only for the polling consumer swap, and the docs do not say a check enforces the new registries. It explains why (1) was not caught; on its own it is not a contract violation.
- Part (3) does not violate the doc rule as written: `monitoring_reads.py` is named in the consumer table for `polling` only (contract `:639`), and the doc says "A literal that is equal to a code of another owner's registry is outside the rule for that file." I checked that `_FIXTURE_CODES` and `_FIXTURE_TIME` cover today every `codes.*` that `recent/route.py` raises (INVALID_RECENT_X_{CAPTURE_ID,COVERAGE,FIXTURE,METRICS,NATIVE_ID,RECORD,TEXT,TIME}, RECENT_X_FILE_LIMIT, RECENT_X_FILE_RECORD_LIMIT, RECENT_X_TIMEZONE_REQUIRED, plus RECENT_X_FIXTURE_UNAVAILABLE itself). So the MC4 mapping is correct today; the hand copy is only a risk if the code changes later.
- Effect: the literal equals the constant, so no response changes. This is real drift between source and the documented rule and contract (the code is in the product, not synthetic). Because nothing a user sees changes, it is MINOR.


---

# Vote C7 — claude-2

**Vote: REAL. Severity: MINOR. own_repro=true**

Evidence. I wrote my own `ast` probe at the review head: `probes-votes/C7-claude-2/probe.py`, log in `probe.log`. It takes the union of all `frozenset` sets in each new registry, scans every non-`codes.py` file under the owner directory, and scans `src/smi_review/monitoring_reads.py` against `RECENT_X_CODES`.

```text
volume codes: 35 True
controversy codes: 118 True
  src/smi_monitoring/semantic/method.py:68: 'incomplete'          (a live_page_sample value, not the status; another meaning)
  src/smi_monitoring/semantic/store.py:320: 'collection_saturated'
  monitoring_reads.py:104 ... :661  (19 literals equal to RECENT_X_CODES)
monitoring_reads recent-literal count 19
```

- (1) Confirmed. `semantic/store.py:320`, `... if 'collection_saturated' in assessment['limitations'] ...`, uses a literal although `codes.COLLECTION_SATURATED` exists in `CONTROVERSY_LIMITATIONS`/`CONTROVERSY_REASONS` and the module already does `from . import codes`. The S20 contract AC16 (`:275`) says "The owners import their codes from them." The range also adds to `docs/development.md:511-512` the controversy registry as a covered registry. "One spelling" (`:517`) says: "In an owner module ... no string literal is equal to a code of its registry." The same literal is at baseline `semantic/store.py:222`. But the baseline had no semantic registry, so the violation starts in this range.
- (2) Confirmed. `tests/h3_registry_scan.py` `OWNERS`/`MODULES` still list only api, wait, cost, recent and polling. In the range, `git grep` in tests finds `alerts.codes` only in `tests/test_s20_registries.py`, and that test checks only `smi_runtime/codes.py`. No test applies the one-spelling rule to the alerts or semantic owner directories. So the docs list these two registries as covered, but no check enforces the rule for them.
- (3) Partly confirmed. `monitoring_reads.py` imports `recent_codes` and also holds 19 hand-copied recent codes (`_FIXTURE_TIME`, `_FIXTURE_CODES`, `not_found('monitoring_topic_not_found')`, ...). The one-spelling rule covers only the consumer files that the contract table names, and the table names `monitoring_reads.py` only for polling. So this part is drift against the "constants, not literals" guidance in `development.md:503`, not a strict rule breach. The 503 outcome described for MC4 is only a possible future change. It does not happen today.
- Severity. Today each literal equals its constant, so no response changes. The finding is doc/contract drift in a real tree file (not synthetic input). Under REVIEW.md:31 that is MINOR.


---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
