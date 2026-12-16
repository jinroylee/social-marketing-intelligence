# S15 round 2 — votes

Two blind voters for each candidate of candidates.md: fresh agents, no inherited context, each with its own probe directory. Each vote below is the full text of the voter file.

## C1 — claude-1

### Vote C1 — claude-1

- vote: REAL
- severity: MAJOR (silent loss of a saved but unsent draft; it needs the same thread open in two tabs; no AC4 sentence fails at the send itself)
- own_repro: true (input: real user path)

## Evidence
1. Real screen, HTTP and PostgreSQL: `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C1-claude-1/test_c1.py` (run review-20261216085231-54501, 2 passed; the probe prints and does not assert):
```
send B draft [1,{"text":"B note 1 and 2"}] 200 saved draft_version 2
send A turns [0,{"input":"question of A","draft_version":0}] 200 accepted draft_version 2
send draft after the send of A ["saved",2,"B note 1 and 2"]
send A draft [2,{"text":"A next"}] 200 saved draft_version 3
send final draft ["saved",3,"A next"] message A null message B null
control A draft [0,{"text":"A next"}] 409 conversation_draft_conflict draft_version null
control final draft ["saved",2,"B note 1 and 2"] message A A different draft was stored in another window. Automatic saves stopped. ...
```
   The only difference from the control is the send in A. Tab B is still open in both modes.
2. Reducer with an own AC4/AC9 server model: `node OUT/probes/C1-claude-1/reducer.mjs` (cwd = tree): with 1 or 3 saves of B the save of A is accepted at v1 / v3, `conflicted` false; without a send: `CC5 v0 conflict`.
3. Cause: `composer.mjs` `sendAccepted` tests `sending.body.draftVersion === state.version`. A first send always carries the known version, so the test cannot show that the server draft moved. It takes the version of B with `saved: ''`. `logLoaded` then ignores the CR2 draft that holds the text of B.

## Refutation attempts
- Requirement: AC4 "Otherwise the draft does not change" holds at the send. AC9 and AC14 (`draftConflict`, S15-G18) need a conflict when the stored draft changed; checklist item 6 of `docs/client-review-checklist.md` (two tabs, different text) expects the conflict text. The comment in this case also says that a draft that another tab changed "gives a conflict and is not overwritten".
- Known limit or decided: no. The only draft limits are the page destruction during a save and the replay of a save.
- "The newest text wins" (AC14) is about the saves of one composer; the control shows that two tabs conflict.
- The text of B stays in the box of an open tab B, but it is lost when B was closed or left before.
- Note for the correction: when B saved exactly one time, the receipt version equals sent + 1, as in a normal send. The receipt version alone cannot separate the two cases.

## C1 — claude-2

vote: REAL
severity: MAJOR
own_repro: true

evidence:
Command: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 <repo>/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/C1-claude-2/test_two_tabs.py
(own probe: one review-head reducer per tab, real K1 routes and PostgreSQL; run review-20261216085722-62861, 5 passed. The assertions are light; the printed output is the evidence. The screen itself was read, not run.)
  control_no_send: A conflicted: True message: conflict requests: [('CC5','next thought of A',0,409,'conversation_draft_conflict')]; a new tab loads: 'note of tab B'
  send: server draft before A types: 1 'note of tab B' | A knows: version 1 saved '' | after A types: 2 'next thought of A'
        A conflicted: False message: None requests: [('CC2',0,200,1), ('CC5','next thought of A',1,200,None)]; a new tab loads: 'next thought of A'
  send_version_gap (B saved two times): A knows: version 2 saved ''; CC5 at 2 is 200; B's text is replaced
  lost_send_then_exact_resend: same result (CC5 at 1 is 200), so the instance that the candidate gives by reading only is confirmed
Cause: composer.mjs sendAccepted compares the sent version with the version that the CLIENT knows, not the server's. store.py send keeps a draft at another version and returns that version. logLoaded then ignores the CR2 draft (no conflict action open).
Refutation attempts:
- Requirement: AC4 "Otherwise the draft does not change" holds on the server. AC9 conversation_draft_conflict (expected_version != version), AC14 draftConflict with two actions, S15-G18 and docs/local-review.md:697 (expected_head is "the draft version that the client read") are defeated: A never read version 1 as a draft. The control shows the required flow without the send.
- AC14 has no sentence for this exact branch; its only special case is a body with an older version than the client knows. This does not permit the overwrite. The r1 C2 text on another tab is non-binding and supports the same intent.
- Reachable: the head does not move when B only saves a draft, so A's CC2 is accepted. Two tabs of one thread are contract paths (E92, E106). Ordinary typing is sufficient.
- Not decided and not a known limit in S15-decided.md or S15-constraints.md.
Severity: saved human text is replaced with no conflict. Not BLOCKER: B keeps its text in memory while it stays open, and the draft change needs two tabs. Not MINOR: real input, and the conflict rule covers it.

## C2 — claude-1

### Vote: C2 (claude-1)
vote: REAL
severity: MAJOR
own_repro: true

evidence:
- Requirement: contract AC13 (line 130) "For a turn with an answer, the screen reads AR3 ... and shows the gap with the S14 display codes"; E75; docs/local-review.md 440 (the human follows "Propose bounded enrichment" from the turn) and 724. E88 names a 12 s answer and 3,000 ms CR2 polling as a supported path.
- Code: conversations.mjs 553-556 and 727. `research` runs one time per answer ID; no call on a state change, freshness revalidation or the final poll. CR2 gives answer_id while the answer row is `in_progress`.
- Own probe (real HTTP, PostgreSQL, real screen module, simulated model): probes/C2-claude-1/test_own_gap.py + screen.mjs.
  Command: dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C2-claude-1/test_own_gap.py  -> 3 passed (run review-20261216085419-57963)
  [1.0s] open tab {"state":"partial","status":"succeeded","gap":"Knowledge gap: Published information is old","link":true}
  [5.0s] open tab {"state":"partial","status":"succeeded","gap":"Knowledge gap: None","link":false}
  [5.0s] trace [{"at":22,"CR2":[]},{"at":108,"CR2":[["accepted",false]]},{"at":3133,"CR2":[["preparing",true]]},{"at":3161,"AR3gap":null},{"at":5338,"CR2":[["partial",true]]}]
  [5.0s] fresh page load {"state":"partial","status":"succeeded","gap":"Knowledge gap: Published information is old","link":true}
- Refutation attempts: (1) fast answers (0 s, 1 s) are correct, so the defect needs a CR2 read during the model call. The first poll comes at 3 s, so an answer longer than about 3 s causes it; that is normal user input, not synthetic. (2) The contract text "Only the reads of this AC ... there is no other polling" limits the polling, not a second AR3 read when the state becomes final. (3) No entry in S15-decided.md or the round 1 accepted list covers it. (4) The E75 test mounts a turn that is already complete, and the E88 test has answer_id null during `preparing`, so no test shows it.
- Baseline: the old page rendered answer_actions from the current context at each GET; not a baseline defect.
- Instances: hunter's stub probe P1c (answer page opened in progress) and P1b (source withdrawn later) run again by me: both keep "None" with one AR3 read. P1b is weaker (a later change of a final answer).
- Severity: wrong fact ("Knowledge gap: None") and a missing follow-up link on a reachable input that the contract covers. Not BLOCKER: fast answers are correct, a page load repairs it, no stored data is wrong.

## C2 — claude-2

### Vote C2 — claude-2
- vote: REAL
- severity: MAJOR
- own_repro: true
- Requirement: contract AC13 "For a turn with an answer, the screen reads AR3 ... and shows the gap with the S14 display codes"; row E75 (`complete` turn with a gap shows the gap); `docs/local-review.md` ("The screen reads AR3 for each turn with an answer and shows the gap"). No decided item, constraint or known limit permits a stale gap.
- Code: `conversations.mjs:552-557` reads AR3 only when `answer_id` first appears (`researched`); `:727` has `researchedOnce`. CR2 gives `answer_id` for the `in_progress` row; `AssistantEnrichment._gap` returns None unless the status is `empty` or `succeeded`. The turn state change refreshes only CR3.
- Own probe: `/Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/C2-claude-2/` (`screen.mjs`, `probe_c2.py`, `run.sh`; output `run.log`): real client modules, real timers, loopback HTTP, PostgreSQL, simulated model. Command: `bash run.sh` (dbtest_lock.sh --managed review -- ... pytest probe_c2.py), 1 passed. Output shortened to the key fields:
```
MODEL DELAY 1 s  (control)
  log, first answer_id     state partial    gap "Published information is old" link true  ar3 [2115 ms: stale_published_information]
MODEL DELAY 6 s
  log, first answer_id     state preparing  gap "None" link false ar3 [3900 ms: null]
  answer page, opened now                   gap "None" link false ar3 [4058 ms: null]
  log, at the end (15 s)   state partial    gap "None" link false ar3 [3900 ms: null]
  answer page, at the end                   gap "None" link false ar3 [4058 ms: null]
  log, after focus         state partial    gap "None" link false ar3 [3900 ms: null]
  log, after page load     state partial    gap "Published information is old" link true
```
- Refutation tries: an `empty` answer (no model call) and a 1 s model are correct (`run1-empty-answer.log`, control above); a focus revalidation does not repair the 6 s case; a page load does.
- Reach: real. The 3,000 ms poll reads CR2 during each model call that is longer than about 3 s; E88 itself uses 12 s. The final screen states a false fact ("Knowledge gap: None") and hides the enrichment link.
- Not BLOCKER: no data loss, and a page load shows the correct gap.
- Instances (a) log turn and (b) standalone answer page reproduced. Instance (c) (source withdrawn later) not run; this vote does not depend on it.

## C3 — claude-1

### Vote C3 — claude-1
- vote: REAL
- severity: MAJOR (PARTIAL of an accepted MAJOR; see the severity line)
- own_repro: true

## Evidence
- Command: `node OUT/probes/C3-claude-1/probe.mjs` (log: `probe.log`; 16 cases; `harness.mjs` is the in-tree `setup()` of the client test, with only import paths and an export line changed). Each case runs with and without the switch to thread B. Link-click pairs, literal:
```
{"pending":"save","leave":"link","switched":false,"saves":[{"text":"first","head":3,"keepalive":false},{"text":"first and newest","head":4,"keepalive":true}],"newestSurvivesUnload":true}
{"pending":"save","leave":"link","switched":true,"saves":[{"text":"first","head":3,"keepalive":false},{"text":"first and newest","head":4,"keepalive":false}],"newestSurvivesUnload":false}
{"pending":"send","leave":"link","switched":false,"saves":[{"text":"question text","head":3,"keepalive":true}],"newestSurvivesUnload":true}
{"pending":"send","leave":"link","switched":true,"saves":[{"text":"question text","head":3,"keepalive":false}],"newestSurvivesUnload":false}
```
- `pagehide`, hidden and `close()` give the same pairs: all 8 switched cases have `keepalive` false, all 8 controls have true. `newestSurvivesUnload` is only derived from the flag; no real browser was run, so an actual loss is not shown.
- Cause: `conversations.mjs:173` `pageLeave` dispatches only to `active`; `leaveThread()` sets `active = null`, so thread A keeps `leaving: 'thread'`. The reducer already changes `'thread'` to `'page'` on a later `pageLeave`, but the screen never sends that event to A.
- Requirement: AC14 "A leave during a save in flight or a send keeps its intent: when that request ends, one save of the newest text goes at once (`keepalive` after a page leave)". The page leave occurs while A's request is in flight, and the save goes after it. Client `AGENTS.md` says the same, "also after `close()`". Neither text limits this to the open thread.
- Refutation attempts: (1) Known limit: it covers only a page that is destroyed before a script runs; here the script runs and starts the save. (2) Not decided elsewhere: S15-decided.md has no line for a thread that is not open. (3) Test gap: the in-tree AC13 test has a `thread` case and page-leave cases, but no case with both. (4) Reachable: type in A, click B during the request, then click `/tasks`; only user events and a slow reply are necessary.
- Severity: the input is real but the window is short (one request time), which alone suggests MINOR. The REVIEW.md partial-correction rule applies: C1 of round 1 was accepted (Validator MAJOR, tally BLOCKER), its instruction layer 3 requires `keepalive: true` for this follow-up save, and the same sentence still fails on real input. Thus MAJOR.

## C3 — claude-2

### Vote C3 — claude-2
- vote: REAL
- severity: MAJOR (by the partial-correction rule; see the last two evidence points)
- own_repro: true

## Evidence
- Requirement: S15-contract.md:142 (AC14) "A leave during a save in flight or a send keeps its intent: when that request ends, one save of the newest text goes at once (`keepalive` after a page leave)". It has no exception for a thread that is not open. Accepted r1 C1, layer 3: "The follow-up save after a page leave must use `keepalive: true` (AC13)".
- Cause: `pageLeave` in `conversations.mjs` dispatches only to `active`; `leaveThread` sets `active = null`, and `active` becomes thread B only after its CR2 read. The reducer supports the step (`leaving: type === 'pageLeave' || state.leaving === 'page' ? 'page' : 'thread'`), but the screen never gives that event to thread A.
- Own probe (own fake `api` object, real `mountConversations`, not the candidate's fetch stub; the `node` run shows request flags only, no real browser):
  `node OUT/probes/C3-claude-2/probe.mjs <tree> <tree>/src/smi_review/static/client` (output `head.log`)
  control, A open:  `{"name":"control-active","pending":"save","order":"leave","leave":"pagehide",...,"followUp":[{"thread":"A","cmd":"draft","text":"v1 v2","head":4,"keepalive":true}]}`
  A not open:       `{"name":"inactive-A","pending":"save","order":"switch>leave","leave":"pagehide",...,"followUp":[{"thread":"A","cmd":"draft","text":"v1 v2","head":4,"keepalive":false}]}`
  A not open, send: `{"name":"inactive-A","pending":"send","order":"switch>leave","leave":"pagehide",...,"followUp":[{"thread":"A","cmd":"draft","text":"v1","head":3,"keepalive":false}]}`
  The results for `hidden`, `link` and `close` are the same (8 of 8 cases false; 8 of 8 controls true). `leave>switch` gives true, so only the order switch, then leave fails. It also fails while B still loads (`B-still-loading`: false).
- Counterfactual: in a copy in my probe directory, `pageLeave` dispatches to every `memory` entry. All inactive cases then give `keepalive: true`, and switch-only stays false (`patched.log`). The cause is confirmed.
- Refutation attempts: not the known limit (that limit is "no script runs after the response"; here the script runs and sends the CC5). Not decided elsewhere in S15-decided.md or S15-constraints.md. The input is real: three ordinary user events in one request time (the client timeout is 10 s).
- Limits: the newest text IS sent; only the flag is wrong. No data loss is shown. Loss needs the page to go away after A's response and before the follow-up ends. On that basis alone, the scale gives MINOR (rare reachable input).
- Severity: REVIEW.md says that an accepted MAJOR that is only partly corrected keeps MAJOR when the rest of the class fails the same binding sentence on real input. C1 (tally BLOCKER, Validator MAJOR) named this keepalive point as layer 3, and the same AC14 sentence fails here. Thus MAJOR.

## C4 — claude-1

### Vote on C4 (claude-1)
- vote: REAL
- severity: MINOR (synthetic input only: SQL damage)
- own_repro: true

## Evidence
- Command: `PATH=... PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C4-claude-1/probe_c4.py` (1 passed; output in `OUT/probes/C4-claude-1/stdout.log`). One conversation, two `complete` turns; one value damaged, read, restored.
```text
knowledge_answers recorded_at infinity        CR2 200, CR3 200, CR4 200  OWNER None   (round 1 fix, control)
knowledge_query_results queried_at 2026-01-01 CR2 200, CR3 200, CR4 200  OWNER None   (readable control)
knowledge_query_results queried_at infinity   CR2 (503,'unavailable',None) CR3 503 CR4 503, CR3 of turn 2 200  DataError at smi_knowledge/queries/store.py:139
knowledge_query_results unknowns [5000 digits] CR2/CR3/CR4 503  ValueError at smi_knowledge/queries/store.py:139
knowledge_query_members versions +key 5000 digits CR2/CR3/CR4 503  ValueError at smi_knowledge/queries/store.py:144
knowledge_publications published_at year 10000 CR2/CR3/CR4 503  DataError at smi_knowledge/publications/store.py:198
source_observations captured_at infinity      CR2/CR3/CR4 503  DataError at smi_ingestion/support/reader.py:377
source_observations policy +key 5000 digits   CR2/CR3/CR4 503  ValueError at smi_ingestion/support/reader.py:355
derivations created_at infinity               CR2/CR3/CR4 503  DataError at smi_ingestion/support/reader.py:377
RESTORED (200,) ['complete', 'complete']
```
- Requirement. Definition "K1 unreadable value": "for a stored value ... a time that the reader cannot convert"; it names no table. Turn state `unavailable` includes "an answer that the reader cannot read (... a K1 unreadable value)". AC8: "CR3 answers 200 for each turn state".
- Refutation tried: the E26 input is "SQL on a turn answer" and the E108 input is "SQL on the new tables", so neither row lists these tables. This fails: E26 cites catalog C3.7, which says "Cover every loader on the read path, including existing owner loaders that decode in the database driver" and "the producers that the read reaches through an owner".
- Not decided and not a known limit in S15-decided.md. The round 1 C4 correction covered `knowledge_answers` and `cancelled_at` only. One damaged query row of turn 1 also makes the full CR2 log 503, so the readable turn 2 is not in the log.
- Correction to the candidate: the `depth10000` rows for `versions` and `policy` replaced the full object. With all other keys kept and one added key at depth 10,000, all three reads are 200. The failure there comes from the missing keys, not from the depth. The 5,000-digit and time instances stand.

## C4 — claude-2

### Vote C4 — claude-2

Vote: REAL. Severity: MINOR (SYNTHETIC: only SQL damage produces it). Own reproduction: yes.

Probe: `OUT/probes/C4-claude-2/probe_c4.py` (output `stdout.log`), through `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s`: `1 passed`. Values shortened; the owner error is from a direct `KnowledgeAssistant.read`:
```text
CONTROL                                         CR1 200 CR2 200 CR3 200 CR4 200
knowledge_answers.recorded_at=infinity          CR1 200 CR2 200 CR3 200 CR4 200
knowledge_query_results.queried_at=infinity     CR1 200 CR2/CR3/CR4 (503,'unavailable',None)  psycopg.DataError: timestamp too large
knowledge_query_results.coverage|unknowns|query_scope, 5000 digits   CR2/CR3/CR4 503  ValueError: Exceeds the limit (4300 digits)
knowledge_query_members.versions, 5000 digits   CR2/CR3/CR4 503  ValueError
knowledge_publications.published_at=infinity | coverage 5000 digits  CR2/CR3/CR4 503  DataError | ValueError
source_observations.captured_at|source_as_of=infinity | coverage 5000 digits  CR2/CR3/CR4 503  DataError | ValueError
derivations.created_at=infinity                 CR2/CR3/CR4 503  psycopg.DataError
RESTORED                                        CR1 200 CR2 200 CR3 200 CR4 200
```
One damaged row under one answer makes the whole CR2 log 503; CR3 of a healthy turn of that conversation stays 200.
Refutation tried:
- E26 damages "a turn answer" and E108 "the new tables"; "never 503" is only in E108 for K1 reads. These rows do not name the query, publication or evidence tables. But the definition "K1 unreadable value" is general ("a stored value ... a time that the reader cannot convert"), the turn state `unavailable` includes "an answer that the reader cannot read (..., a K1 unreadable value)", AC8 says "CR3 answers 200 for each turn state", and `docs/local-review.md:683` states the rule with no table limit. `Conversations._answer` catches only `EvidenceError`, so this state is not reached.
- Not decided and not a known limit: S15-decided.md, S15-constraints.md and "Out of scope" do not name it. The round 1 C4 instruction covered `knowledge_answers` and `cancelled_at` only.
- The loaders are from the baseline, but the CR2-CR4 routes and their contract are new in S15.
Limits: `coverage` with `1e400` or depth 10,000 gave 200 in my run, so not each damage type fails. My `policy` case replaced the full document (KeyError 'context_id'), so it does not confirm the depth case of the candidate.

## C5 — claude-1

### C5 — vote claude-1

- vote: REAL
- severity: MINOR (synthetic input only; no product path writes a non-null `question_removed_at` with a stored question: one UPDATE sets both)
- own_repro: true

Evidence
- Probe: `OUT/probes/C5-claude-1/test_c5_vote.py`, output `run.log`, run `review-20261216085521-59306`: `10 passed`.
  Command: `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C5-claude-1/test_c5_vote.py`
```text
VOTE delete stamp=None out=(200, 'deleted') turns=0 question='' text='' terms=[] page=200 words=[] CR4=(None, 'removed')
VOTE delete stamp=infinity out=(200, 'deleted') turns=0 question='Jiyeon rash after cushion' text='' terms=['after', 'cushion', 'jiyeon', 'rash'] page=200 words=['jiyeon', 'rash', 'cushion'] CR4=(None, 'removed') sweep={'conversations': 0, 'drafts': 0, 'answers': 0}
VOTE expire stamp=infinity out={'conversations': 1, 'drafts': 0, 'answers': 0} turns=0 question='Jiyeon rash after cushion' text='' terms=['after', 'cushion', 'jiyeon', 'rash'] page=200 words=['jiyeon', 'rash', 'cushion'] CR4=(None, 'removed') sweep={... 0, 0, 0}
VOTE delete stamp=2026-01-01 00:00+00 out=(200, 'deleted') turns=0 question='Jiyeon rash after cushion' ... words=['jiyeon', 'rash', 'cushion']
```
  Same result for `-infinity` and year 10000, on both paths.
- Requirement: S15-Q4 "Deletion or expiry removes ... the question text of each turn answer"; S15-G2; AC10 (a delete "removes each turn answer question"); E79 (the page holds none of the words).
- Refutation tried, "already decided": the binding C4 line ("a non-null damaged time is a removed question: `question` null, `question_state` `removed`") is under Layer 1, `KnowledgeAssistant.read`. It decides the read result. It does not say that a deletion can keep the text. "A second call changes nothing" (AC10) is about a question that a first call removed; here no removal ran. `src/smi_assistant/AGENTS.md` does document "`remove_question` reads only whether it is null", but that text does not state the residue and does not override AC10.
- Refutation tried, "unreachable": the input is SQL only. The contract covers SQL-damaged single columns (C3.7, E26, E108), and the tree's own test `test_e108_a_damaged_question_removal_time_still_deletes` uses this exact input and asserts only `deleted`. So it is a synthetic finding, MINOR at most.
- Corrections to the candidate: (1) the cause is any non-null time, also a readable one (row 2026-01-01), so damage is not necessary. The readable-time skip was already in round 1 (`0c57794b`, `if row['question_removed_at'] is not None: return False`). New since the correction: an undecodable time now gives `deleted` in place of a driver error (by reading, not run at `0c57794b`). (2) `query_scope.text` is `''` before and after; only `question` and `logical_terms` keep words.

## C5 — claude-2

### Vote C5 — claude-2

- vote: REAL
- severity: MINOR (synthetic input only: no product path writes a non-null `question_removed_at` while the question is stored)
- own_repro: true

## Evidence
Command: `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C5-claude-2/test_c5.py` -> `17 passed` (run `review-20261216085938-66751`). Cases: marker null / `2026-01-01` / `infinity` / year 10000 x CC6 / expire x head code / `remove_question` of 0c57794b.
```text
== head delete marker=None      CC6 200 deleted | after question '' terms [] page (200, [])          <- control
== head delete marker=infinity  CC6 200 deleted | after question 'Jiyeon rash after cushion' terms ['after','cushion','jiyeon','rash'] page (200, ['jiyeon','rash','cushion']) cr4 (200, None, 'removed') turns 0 | sweep answers 0
== head expire marker=infinity  expire {'conversations': 1, 'drafts': 0, 'answers': 0} | after: same question, terms and page words, turns 0 | sweep answers 0
== round1 delete marker=infinity CC6 503 'unavailable' | question kept, turns 1     (round1 expire: raises DataError)
== head and round1 marker=2026-01-01: 200 deleted, question, terms and page words kept
```
(Year 10000 gives the same result as `infinity`.)
- AC10: an accepted delete "removes each turn answer question"; E79: the page holds none of the words, "the same after expiry". Head answers `deleted` and keeps all of them. The turns are gone and the orphan sweep skips the row, so no later command can repair it.
- New effect: the round 1 change replaced a failure that kept the conversation (503 / DataError) with a success that keeps the words.

Refutations tried:
1. "Already decided." The C4 instruction (Layer 1, `KnowledgeAssistant.read`) defines a damaged non-null time as a removed question for the read result only. It does not name `remove_question`. `docs/knowledge.md` and `AGENTS.md` ("reads only whether it is null") are text of the same correction, not a decision that deletion may keep the words.
2. "A second call changes nothing" (AC10). No first call occurred here. After a real first call the words are gone (`first True`, `second False`, question '', terms []), so a removal that checks the text also keeps this rule.
3. "Unreachable." Correct for product paths, so MINOR at most. One-field SQL damage of a stored time is the class of E108 and of the accepted C4.
Limits of the claim: a false but readable time gives the same result, also before round 1, so the cause is trust in the marker, not only the damage. `test_e108_a_damaged_question_removal_time_still_deletes` asserts only the status `deleted`, not the words.

## C6 — claude-1

### Vote C6 — claude-1

- vote: REAL
- severity: MINOR (real input)
- own_repro: true
- evidence:
  - Own probe `probes/C6-claude-1/c6_probe.py` + `drive.mjs` (real screen, HTTP, PostgreSQL; own text and controls). Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s OUT/probes/C6-claude-1/c6_probe.py` -> `1 passed` (it prints, it asserts nothing); output in `probes/C6-claude-1/stdout.log`. One window only:
```
[reply] after Enter again: {"box":"","conflicted":true,"msg":"A different draft was stored in another window. Automatic saves stopped. Keep yo","server":{"head":1,"turns":1,"draft":["empty",1,""]}}
[reply] next note + 1.6 s + pagehide: {"box":"next note","conflicted":true,...,"server":{...,"draft":["empty",1,""]}}
    CC2 a6e8 v=0 "only window question" -> 200 accepted v1 / reply of CC2 lost
    CC5 2f86 v=0 "only window question" -> 409 conversation_draft_conflict
    CC2 a6e8 v=0 "only window question" -> 200 duplicate v1
```
  - Same result with an earlier saved draft (`prior`, v1 -> v2). Controls without a conflict: request lost before the server, Enter again after 300 ms, no loss.
  - Recovery works: "Keep my text" and "Load the stored draft" each clear the state; the next note is then saved.
  - Cause: `unlocked` schedules a CC5 at the old version after `sendFailed` uncertain; `sendAccepted` sets the new version and `saved: ''` but keeps `conflicted`. The duplicate receipt gives the version, and no other draft exists.
  - Refutation tried: (1) S15-G18/AC14 say that a draft conflict stops saves until an action. The code obeys this for the 409, but the conflict is the client's own send, and the message text is false: no other window and no different draft. (2) "No conflict" is in row E90 only, for a save in flight before the send, so E90 does not directly cover this sequence. (3) The stated E89 result (same ID and body, `duplicate`, one turn) holds. (4) It is not in S15-decided.md; the round 1 C2 correction covered a save that succeeds. These points lower the severity; they do not refute the false message and the stopped AC14 save ("one save 1,000 ms after the last input"; leave saves at once).
  - MINOR: rare path (the server commits, the response is lost, more than 1 s passes); turn and stored data are correct; the stop is visible and one click recovers it. The next note is lost only if the person ignores the message and leaves.

## C6 — claude-2

### Vote C6 — claude-2
vote: REAL
severity: MINOR
own_repro: true

Evidence
- Own client probe (real screen, transport and reducer; stub with the version rules of store.py `send`/`save_draft`; the first CC2 commits, then fetch throws): `node --test OUT/probes/C6-claude-2/c6.test.mjs` (log `c6-node.log`). `msg` is the conflict text, cut here:
  A wait 1.2 s:   {"box":"question one","msg":"A different draft was stored in another window...","keep":true,"server":["",1],"turns":1,"cc5":[[0,"question one"]]}
  A resend:       {"box":"","msg":"A different draft ...","keep":true,"server":["",1],"turns":1}
  A note+2.5s+pagehide: {"box":"my next note","msg":"A different draft ...","server":["",1],"cc5":[[0,"question one"]]}  (no new CC5)
  A keep mine:    {"box":"my next note","msg":null,"server":["my next note",2]}
- Controls without a conflict: B resend at once; C first CC2 not accepted; D text already saved before Enter. In each, the next note is saved.
- Own database probe (`dbtest_lock.sh --managed review`, `OUT/probes/C6-claude-2/test_c6_owner.py`, 1 passed):
  CC2 accepted: 200 accepted draft_version 1 / CC5: 409 conversation_draft_conflict expected_head 0 current_head 1 / CC2 resend: 200 duplicate draft_version 1 / CR2 draft empty, version 1, turns 1
- Cause: `sendFailed uncertain` -> `unlocked` schedules a CC5 at the old version. `sendAccepted` sets the known version and `saved: ''`, but keeps `conflicted`.
- Refutation tried: (1) E90 does not cover this order (its save is before the send), so its "no conflict" is not a direct citation. (2) E89 outputs all hold: same request ID and body, `duplicate`, one turn. (3) AC14 says that a conflict stops saves until an action. But AC14/S15-G18 is for a stored draft that differs; here no other window wrote, so the message is false and the AC14 save (1,000 ms, and on a leave) does not run for the next text. (4) Not in S15-decided.md as decided or a known limit; r1 C2 handled only the not-accepted first send.
- Input: real (lost response of an accepted CC2, Enter less than 1 s after the last input, resend after more than 1 s).
- Severity: MINOR. The input is rare (the response of an accepted send is lost), no expected value of E89 fails, and no stored text is lost. The warning and both actions are visible, and one click on "Keep my text" saves the new text. Text is lost only if the person ignores the visible warning and leaves. Not a partial correction of r1 C2: its three binding points hold here.

## C7 — claude-1

### C7 - claude-1

- vote: REAL
- severity: MINOR
- own_repro: true (real client modules with my own stateful stub; the server half with the real route)

## Evidence
Command: `node OUT/probes/C7-claude-1/rail.mjs` (23 conversations, page size 20, cursor = #4; log `rail.log`)
```
A page 2:                   rows=3,2,1 error=null next=false reads=first->200,cursor=4->200
A deleted #4 (own tab):     rows=3,2,1 error=null next=false reads=cursor=4->400
A 60 s + focus:             rows=3,2,1 error=null next=false reads=cursor=4->400 (5 times)
A then deleted #2 (shown):  rows=3,2,1 error=null next=false reads=cursor=4->400
B control, deleted #5 (not the cursor), then #2: rows=3,1 reads=cursor=4->200
C other tab removes #4, #3: rows=3,2,1 error=null reads=cursor=4->400,cursor=4->400
```
Server half: `pytest tests/test_conversation_reads.py::test_e12_e21_e28_cr1_pages_newest_first_and_refuses_a_removed_cursor` -> `1 passed`:
the real route gives 400 `invalid_conversation_cursor` for the deleted `next_cursor`.
- Cause: `openRail.open(cursor)` fixes the cursor in the view (conversations.mjs 362-389). `freshness.mjs` does not call `withhold` for an error after a source-free show, so `lastError` never shows. `clearThread` calls `rail.refresh()`, which reads the same dead cursor.
- Requirement: AC13 "It shows the rail (CR1)"; AC3/E73 "CR1 omits it". In case A the title of deleted #2 stays in the rail for all later refreshes; control B shows that the same deletion normally removes the row.
- Refutation tried: E21 and E82 fix only the server answer, not a client recovery, but the stale rail still differs from CR1. Keeping content on a transient error is shared freshness design; this error is permanent. The text "Open the list again." exists in the catalog for this reason and never shows. No S15 constraint, decided point or known limit covers it.
- Why MINOR: real input, but rare (more than 20 conversations, page 2 open, exactly the cursor row removed). Display only; no stored data is wrong, and a page load corrects it.

## C7 — claude-2

vote: REAL
severity: MINOR
own_repro: true
evidence:
- Requirement: AC13 "It shows the rail (CR1)"; CR1 = the `active`, unexpired conversations of the actor; E21/E82: a removed cursor gives 400. S15-decided.md and the constraints do not list this as a known limit.
- Cause: `conversations.mjs` `openRail.open(cursor)` binds the view to one cursor for its life; `rail.refresh()` repeats that cursor. `freshness.mjs` on an error: `if (!sourceFree && ...) clear(...)`, so a failed refresh of a shown source-free view does not call `withhold`; `lastError` is set but never shown.
- Own probe (real client, stateful CR1 stub: 23 conversations, page 20, 400 for a removed cursor): `node --test --test-reporter=spec OUT/probes/C7-claude-2/probe.mjs` (output.txt)
  A page 2 {"rows":["title 3","title 2","title 1"],"next":false,"railReads":1,...}
  A after deletion of the cursor {"rows":["title 3","title 2","title 1"],"next":false,"railReads":2,...}
  A after deletion of title 2 {"rows":["title 3","title 2","title 1"],"next":false,"railReads":3,...}
  A thread text: This conversation is gone. Its owner chose to delete it. | live false
  A 60 s later {"rows":["title 3","title 2","title 1"],...,"railReads":5,...}
  B control, cursor alive, after deletion of title 2 {"rows":["title 3","title 1"],...}
  C cursor removed before the first page 2 read: "The request could not be accepted. ... The page position is not correct. Open the list again."
- A is a wrong result, not only a missing message: the rail still shows the title and link of a conversation that the user deleted. B shows the correct result with a live cursor. C shows that the client has the error text but drops it on a refresh.
- Server side: managed run of `tests/test_conversation_reads.py -k e12_e21` -> "1 passed, 28 deselected"; the real CR1 gives 400 `invalid_conversation_cursor` for a deleted cursor, so the stub is faithful.
- Refutation tried: directly after the cursor deletion alone, the page 2 rows are still correct rows; the wrong rows need one more change (a deletion or a changed item). A page load recovers; no data is lost.
- Input: real user path, but rare (more than 20 conversations, page 2 shown, and exactly the last row of page 1 is removed). So MINOR, not MAJOR.

## Lead note on evidence (not a vote)

C4: claude-1 shows that the `depth10000` examples for `versions` and `policy` fail because the probe replaced the full object, not because of the depth (one added key at depth 10,000 reads 200). claude-2 could not confirm the depth case. The time and 5,000-digit instances stand.

C5: both voters show that any non-null `question_removed_at` on a kept question gives the same residue, also a readable time, and that the readable-time case was already there before the round 1 correction. New after that correction: an undecodable time now ends in success instead of an error. `query_scope.text` is empty before and after; the words stay in `question` and `logical_terms`.

C1: claude-2 ran the exact-resend instance that candidates.md gives by reading only; it is confirmed.

C3: both voters base MAJOR on the partial-correction rule of REVIEW.md (accepted round 1 C1, layer 3). Both say that the scale without that rule gives MINOR, and that no loss of data was shown.

```jsonl
{"candidate": "C1", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C1", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
```
