# S15 round 1 Claude-voter votes

Votes of C1 to C3: fresh Codex voter subagents of the review lead (files votes/C*-claude-*.md in the review dispatch); votes of C4 to C6: fresh Claude voters of the fallback lead (S15-r1-vote).

## C1 claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true
AC14 requires the newest draft text to win and thread/page leave to save immediately; AC13 requires changed text to be saved on pagehide, hidden visibility and navigation. S15-A01 requires persisted drafts after navigation/restart.
At composer.mjs:198–202, an active save makes canSave false, so leave cancels the newer timer without setting due. draftSaved at :163–168 consequently sends nothing; conversations.mjs:216 additionally ignores completion after close.
Independent probe uses the production mounted screen, reducer, API and freshness with repository element/clock helpers and a delayed valid CC5 response; its server storage is simulated, with no PostgreSQL or browser claim. Ordinary typing and leave actions make this real reachable input, not synthetic input.
Sequence: type alpha; advance 1000 ms to start save; type beta; advance 100 ms; leave; release alpha response; advance 5000 ms; fresh mount from CR2. Control without leave persists beta.
Command: node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-voters/C1-claude-1/leave-race.mjs
Literal output (exit 0):
```text
stay-control: outgoing=[{"text":"draft alpha","keepalive":false},{"text":"draft beta 최신","keepalive":false}] stored="draft beta 최신"
stay-control: fresh_mount_text="draft beta 최신"
thread-switch: outgoing=[{"text":"draft alpha","keepalive":false}] stored="draft alpha"
thread-switch: fresh_mount_text="draft alpha"
pagehide: outgoing=[{"text":"draft alpha","keepalive":false}] stored="draft alpha"
pagehide: fresh_mount_text="draft alpha"
hidden: outgoing=[{"text":"draft alpha","keepalive":false}] stored="draft alpha"
hidden: fresh_mount_text="draft alpha"
navigation: outgoing=[{"text":"draft alpha","keepalive":false}] stored="draft alpha"
navigation: fresh_mount_text="draft alpha"
close: outgoing=[{"text":"draft alpha","keepalive":false}] stored="draft alpha"
close: fresh_mount_text="draft alpha"
```
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C1 claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Binding requirement: AC14 says “the newest text wins” and threadLeave/pageLeave “save at once”; AC13 requires a keepalive save when leaving with changed text. S15-A01 requires correct drafts across navigation/restart. Losing the newer draft violates that acceptance criterion and is data loss under REVIEW.md.
At composer.mjs:78–79 and :198–202, saving prevents a leave save but leave still cancels the scheduled timer; it does not set due. At :163–168 the older completion then produces no follow-up save. conversations.mjs:216 additionally discards the completion after close.
Input is real: normal typing, an ordinary pending CC5 response, further typing, then a documented leave action. Only transport timing is injected; no impossible state or malformed stored data is used.
Independent probe imports the production screen, reducer, API and freshness modules, with repository element/clock helpers and stubbed HTTP. It types “alpha draft”, advances 1,000 ms to start CC5, types “beta latest 초안”, leaves, releases CC5, advances 5,000 ms, and mounts a fresh screen against the saved text.
No database command or provider call was run. The fresh read is stubbed, so this establishes actual client emission/recovery behavior, not a PostgreSQL or browser claim.
Command (exit 0):
`node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-voters/C1-claude-2/probe.mjs`
Literal output:
```text
{"leave":"thread","saves":[{"text":"alpha draft","keepalive":false}],"reopened":"alpha draft"}
{"leave":"pagehide","saves":[{"text":"alpha draft","keepalive":false}],"reopened":"alpha draft"}
{"leave":"hidden","saves":[{"text":"alpha draft","keepalive":false}],"reopened":"alpha draft"}
{"leave":"link","saves":[{"text":"alpha draft","keepalive":false}],"reopened":"alpha draft"}
{"leave":"close","saves":[{"text":"alpha draft","keepalive":false}],"reopened":"alpha draft"}
```
All five paths share the same reducer failure. The one-save-in-flight rule does not authorize discarding the newest text; thread switching reproduces the loss even after the older save completes and the page remains open.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C2 claude-1

Vote: REAL
Severity: MAJOR
own_repro: true

AC14 requires a send to wait for an in-flight draft save and use its new version; E90 also requires the sent text not to reopen as a draft.
`composer.mjs:98–103` sends an exact retry before checking `state.saving`. `sendFailed` schedules autosave through `unlocked` (`:115–118,153–155`).
My independent probe starts with a valid empty CR2 draft (version 0, head 0), then uses input, Enter, uncertain sendFailed, draftDue, Enter and draftSaved events. It does not manufacture an internal reducer state.
These events are reachable from the mounted screen: Enter and Send call this reducer (`conversations.mjs:405–411`); failed transport dispatches sendFailed and draft responses dispatch draftSaved (`:205,218`).
Command: `node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-voters/C2-claude-1/retry-save.mjs`
Literal output (relevant lines):
```text
{"scenario":"fresh send","saveInFlight":true,"sendsBeforeDraftSaved":0,"waiting":true,"retryMatchesOriginal":null}
send versions: [1]
unknown-send schedules autosave: true
{"scenario":"uncertain retry","saveInFlight":true,"sendsBeforeDraftSaved":1,"waiting":false,"retryMatchesOriginal":true}
send versions: [0]
AC14 expected sends before draftSaved=0; actual=1
AssertionError [ERR_ASSERTION]: an exact retry must wait for the draft save in flight
1 !== 0
```
This directly reproduces the missing wait, with a fresh-send control. The retry also retains draft version 0 after save version 1.
The persistence consequence follows from the real owner: `store.py:346–352` clears only a matching version; `composer.mjs:142–148` nevertheless clears the local text and marks its saved text empty on acceptance. I did not rerun PostgreSQL or independently reproduce restart persistence.
The input is real: ordinary user Enter events and supported asynchronous transport outcomes, with no tampered stored values. The wrong draft version affects the documented send/draft path; MAJOR.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C2 claude-2

Vote: REAL
Severity: MAJOR
own_repro: true

AC14 requires a send to wait for an in-flight draft save; E90 also requires the sent text not to return as a draft after restart. Exact retry identity does not waive either rule.
At `src/smi_review/static/client/composer.mjs:98`, exact retry calls `sendNow` before the save-in-flight check at line 103. `sendFailed` schedules the overlapping automatic save. Enter and the Send button both reach this branch through `trySend`.
My independent probe uses actual reducer events: input, Enter, uncertain send failure, draft timer, Enter. The first request is lost before delivery; the draft save commits while its response is delayed. These are reachable transport/timer outcomes of the documented screen, with no tampered or synthetic rows.
Probe directory: `probes-voters/C2-claude-2/` beside this vote's parent directory.
Command: `node probes-voters/C2-claude-2/retry-save.mjs` (from the review OUT directory).
Literal output:
```text
save_in_flight_at_retry=true
retry_emitted_before_draftSaved=true
same_request_and_body=true
save_expected_version=0; retry_draft_version=0
local_after_sendAccepted_and_draftSaved=""
```
I replayed those independently generated save/retry effects through actual K1 routes in `test_retry_save.py`, then created a fresh app and read CR2. The managed review wrapper run `review-20261215171407-79047` exited 0 (one test), logged in my probe directory's `database.log`.
Literal output:
```text
retry-while-saving={"local": "", "reopened_draft": "Can you explain the shade range?", "retry_before_draftSaved": true, "retry_draft_version": 0, "turn_count": 1}
```
The owner correctly preserves version 1 under AC4; the client sends version 0 and clears its local text, leaving the sent question as the persisted draft. This is a wrong result on a reachable covered input, so MAJOR.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C3 claude-1

Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- Contract AC5 fixes included/omitted membership at acceptance; preparation changes included members to cancelled when cancelled, fixes answer IDs, and hashes remaining included items. `docs/knowledge.md:415–417` states the same sequence. No binding decision permits another omission pass.
- `src/smi_assistant/conversations/store.py:400–406` reruns `select_context` with newly resolved answer IDs and overwrites disposition. This common preparation path affects any uncancelled accepted context whose increased item bytes cross the stored allowance.
- Independent probe at pinned HEAD ad5dd2d9168dff3f1cd5dd7cdae7e17542cbc51b used max_context_bytes=60, accepted questions `Aster` and `What about pricing?`, then prepared first and second. It used CC1–CC3/CR3, real PostgreSQL and the installed simulated answer owner, with no SQL tampering or owner replacement. These are documented caller inputs, not synthetic-only input.
- Probe: `probes-voters/C3-claude-1/test_context_fix.py`; full own log: `probes-voters/C3-claude-1/pytest.log`. Managed run review-20261215171303-77883 exited 1. Reproduction command:
```sh
P=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-voters/C3-claude-1
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR="$P/uv-cache" PYTHONPATH=src:tests uv run --locked --no-sync pytest -q -s -p no:cacheprovider --basetemp="$P/pytest-tmp" "$P/test_context_fix.py"
```
Literal own output:
```text
before={"digest": null, "max_bytes": 60, "max_turns": 10, "members": [{"answer_id": null, "disposition": "included", "input": "Aster", "item_bytes": 49, "ordinal": 1, "position": 1, "reason": null, "turn_id": "21d24774-5280-4788-9f41-96e1faa80ff5"}], "older_omitted_count": 0}
prepare_statuses=[200, 200]
after={"digest": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "max_bytes": 60, "max_turns": 10, "members": [{"answer_id": "0fa95aba-c6bc-4c49-8ad8-639003c94ff3", "disposition": "omitted", "input": "Aster", "item_bytes": 83, "ordinal": 1, "position": 1, "reason": "context_byte_limit", "turn_id": "21d24774-5280-4788-9f41-96e1faa80ff5"}], "older_omitted_count": 0}
E       AssertionError: assert 'omitted' == 'included'
1 failed, 2 warnings in 1.30s
```
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C3 claude-2

Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- AC5 selects and records dispositions at acceptance. At preparation it specifies cancelling newly cancelled included members, fixing included answer IDs, and digesting remaining included items; it does not authorize another byte-selection pass.
- `src/smi_assistant/conversations/store.py:400` reruns `select_context` after fetching current answer IDs, then overwrites the stored disposition at lines 404–406.
- Independent probe: `probes-voters/C3-claude-2/test_preparation_order.py`; full literal output: `probes-voters/C3-claude-2/test-output.log`.
- Ran through the required managed review wrapper: run `review-20261215171334-78491`, pinned HEAD ad5dd2d9168dff3f1cd5dd7cdae7e17542cbc51b.
- Probe uses public CC1–CC3/CR3, real PostgreSQL, fixture model, no SQL tampering; bound 64 is valid configuration. Both turns are accepted before either is prepared.
- Literal output:
```text
accepted {"prior_first": true, "disposition": "included", "bytes": 55, "answer_id": null}
prepared {"bytes": 89, "disposition": "omitted", "has_answer_id": true, "model_has_context": false, "prior_first": true, "reason": "context_byte_limit", "statuses": [200, 200]}
accepted {"prior_first": false, "disposition": "included", "bytes": 55, "answer_id": null}
prepared {"bytes": 55, "disposition": "included", "has_answer_id": false, "model_has_context": true, "prior_first": false, "reason": null, "statuses": [200]}
E       AssertionError: assert ['omitted', 'included'] == ['included', 'included']
1 failed, 2 warnings in 2.09s
```
- Preparing the prior answer first silently removes already included human context from the actual follow-up model input. Reversing preparation order retains it. This is a wrong result on a documented reachable path, not synthetic input.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

# S15 round 1: Claude votes for C4, C5 and C6

Two fresh blind voters per candidate. Each section is the voter's own `vote.md`, unchanged except that heading levels are lowered and its jsonl line is moved to the final block.

## C4, voter claude-1

### C4 vote (claude-1): REAL, MINOR

Own probe: `OUT/db_run.sh env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=<vote dir>/tmp <vote dir>/test_probe.py` (12 passed; observational; run review-20261215171953-93261; log `probe.log`). Rows come from the public K1 routes, SQL changes one time. Literal lines (shortened with `...`):
```
ANSWER question_removed_at 2026-01-01 00:00+00 [200, 200, 200] ok | no exception            (control, CR2/CR3/CR4)
ANSWER recorded_at infinity [503, 503, 503] ... DataError: timestamp too large (after year 10K): 'infinity' at smi_assistant/store.py:208
ANSWER finished_at infinity [503, 503, 503] ... smi_assistant/store.py:208
ANSWER question_removed_at infinity [503, 503, 503] ... smi_assistant/store.py:208          (all three also with 10000-01-01)
PRIOR cancelled_at None CR2 200 CR3 200 ... send (200, 'ok') prepare second (200, 'ok')     (control)
PRIOR cancelled_at infinity CR2 200 CR3 200 {'state': 'unreadable', 'code': 'k1_value_unreadable'}
  send (503, {'code': 'unavailable', ...}) prepare second (503, {'code': 'unavailable', ...}) rows unchanged True model calls 0
  send owner DataError ... conversations/store.py:330 ; prepare owner DataError ... conversations/store.py:394   (same for 10000-01-01)
```
Requirement (S15-contract.md):
- :57 K1 unreadable value is `{state: "unreadable", ...}` for "a time that the reader cannot convert (`infinity`, year 10000)"; it is not limited to conversation tables.
- :33 an answer that the reader cannot read ("a K1 unreadable value") is turn state `unavailable`; AC8 (:101 ff.) "CR3 answers 200 for each turn state". So CR2/CR3 503 contradicts the text. CR4 uses the same answer projection, which includes `recorded_at` and `finished_at`.
- :266 (E108) SQL on the new tables, CR1-CR3, CC2, CC5: "never 503". `conversations/AGENTS.md` also says that readers check stored times.
Cause: `marked_loads` guards only JSON; `SELECT *` decodes the times in the driver; `_answer` catches only `EvidenceError`. `send` and `_fix_context` select `cancelled_at` without `_times`.
Limits of the claim:
- Input is synthetic (confirmed): the writers use `now()` only. MINOR is the maximum. The failure is closed: no row change, no model call.
- PRE-EXISTING tag: correct as "partly". The baseline 0c17ac1c store.py:159,191 has the same `SELECT *` and `isoformat`. The 503 of the new CR2/CR3/CR4, `question_removed_at` and both `cancelled_at` selects are new in S15.
- The command half is weaker: :57 names 409 only for `head` and draft `version`, and E108 does not list `cancelled_at`. Its basis is "never 503" on the new tables. The read half is enough for REAL.
- Not in S15-decided.md. E26 tests only JSON fields of the answer; `test_conversation_unreadable.py` has no answer time and no prior-turn `cancelled_at`.

## C4, voter claude-2

### C4 vote by claude-2: REAL, MINOR

Input: **synthetic** (agreed). The product writes these columns only with `now()` or the schema default; only SQL tampering gives `infinity` or year 10000. MINOR is therefore the maximum (REVIEW.md).

Requirement (OUT/inputs/S15-contract.md):
- :57 "K1 unreadable value ... for ... a time that the reader cannot convert (`infinity`, year 10000)".
- :33 an answer that the reader cannot read, "a K1 unreadable value" included, is turn state `unavailable`. AC8: "CR3 answers 200 for each turn state".
- :266 (E108, conversation tables): "reads 200 with the K1 unreadable value at each damaged field ... never 503". :184 (E26, answer JSON): "no exception at the driver, loader or projection".

Own probe: `OUT/db_run.sh env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=<V>/tmp <V>/test_probe.py` (V = OUT/votes/C4-claude-2; full log `probe.log`; 3 passed, observational). Literal output, shortened to one value for each column; year 10000 gave the same statuses:
```
CONTROL [CR2, CR3 healthy sibling, CR3, CR4] [200, 200, 200, 200]
recorded_at infinity [(503, 'unavailable', None, 'same-read'), 200, (503, 'unavailable', None, 'same-read'), (503, 'unavailable', None, 'same-read')]
  owner DataError timestamp too large (after year 10K): 'infinity'
finished_at infinity [(503, ...), 200, (503, ...), (503, ...)]          (same DataError)
question_removed_at infinity [(503, ...), 200, (503, ...), (503, ...)]  (same DataError)
cancelled_at infinity CR2 200 CR3 {'state': 'unreadable', 'code': 'k1_value_unreadable'}
prepare damaged turn itself (409, 'conflict', 'conversation_state_unreadable', 'operator-reconciliation')
send after (503, 'unavailable', None, 'unknown-external-response')
prepare dependent (503, 'unavailable', None, 'unknown-external-response')
rows unchanged True model calls 0
```
Cause: `smi_assistant/store.py:208` `SELECT *` guards JSON only; `_answer` (conversations/store.py:493) catches only `EvidenceError`. `send` (:329) and `_fix_context` (:392) select raw `cancelled_at`. One damaged answer makes the whole CR2 log 503.
PRE-EXISTING: partly, as the candidate says. The baseline 0c17ac1c has the unguarded `SELECT *` with `recorded_at`/`finished_at` (store.py:159, :191). `question_removed_at`, CR2-CR4 and both context loaders are new in S15.
Limits: the `send`/`prepare` part is weaker. The contract names 409 only for a damaged `head` or draft `version`, and E108 does not name `cancelled_at`; the read part alone carries the vote. `question_removed_at` with a live turn is doubly synthetic, because removal also deletes the turn; CR4 still applies. No S15-decided.md entry covers this.

## C5, voter claude-1

### C5 vote (claude-1): REAL, MINOR

1. Requirement: S15-contract.md:114 (AC10): "With `limit` N (1–10,000) it removes at most N conversations, N drafts and N orphan answers in one call"; "`answers` counts the answers whose question this call removed (those of the removed conversations and the orphan answers)". So N bounds only the orphan part of `answers`.
2. Documents at the head: docs/development.md:448 "`answers` counts the answers whose question this run removed. `--limit N` (1–10,000) bounds each of the three counts." src/smi_assistant/conversations/store.py:219 "`limit` (1–10,000) bounds each count."
3. Code: store.py:236 adds every turn answer of a removed conversation to `answers` with no bound; only the orphan query has `LIMIT N`. The code agrees with AC10; the two texts do not.
4. Own probe: two threads with two answered turns each, made through the K1 routes; SQL moves only `expires_at` to 1 s in the past. Command:
   `OUT/db_run.sh env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=<V>/tmp <V>/test_probe.py` (run review-20261215171922-91099)
```text
OWNER limit=1 call 1: {'conversations': 1, 'drafts': 0, 'answers': 2}
OWNER limit=1 call 2: {'conversations': 1, 'drafts': 0, 'answers': 2}
OWNER limit=1 call 3: {'conversations': 0, 'drafts': 0, 'answers': 0}
CLI --limit 1: {'answers': 2, 'conversations': 1, 'drafts': 0, 'status': 'expired'}
2 passed, 4 warnings in 4.37s
```
5. Input is real: a thread with two or more answered turns is the normal use, and the shipped CLI shows the mismatch. SQL only represents elapsed time.
6. PRE-EXISTING "no" is correct: at 0c17ac1c, store.py does not exist and development.md has 0 hits for `expire-conversations`. S15-decided.md does not list it.
7. Instances: `git grep` in src, tests, tools and docs found only these two sentences.
8. Severity: MINOR under REVIEW.md ("doc drift that misstates behaviour"). No wrong deletion occurs. The correction is to the text, not the code.

## C5, voter claude-2

### C5 — vote of claude-2

Vote: **REAL**. Severity: **MINOR** (doc drift that misstates behaviour; the code follows the contract).

Evidence
- Document text: `docs/development.md:448` says "`--limit N` (1–10,000) bounds each of the three counts." `src/smi_assistant/conversations/store.py:219` says "``limit`` (1–10,000) bounds each count."
- The same paragraph defines `answers` as "the answers whose question this run removed", so a reader cannot take it as orphan answers only.
- Contract AC10 (`OUT/inputs/S15-contract.md:114`): "With `limit` N (1–10,000) it removes at most N conversations, N drafts and N orphan answers in one call"; "`answers` counts the answers whose question this call removed (those of the removed conversations and the orphan answers)". The bound applies to orphan answers, not to the `answers` count.
- Code: the LIMIT is on the conversation, draft and orphan selections (`store.py:228`, `:242`, `:255`). `:236` adds all answers of each removed conversation, with no bound.
- Own probe `test_probe.py`: two expired conversations (2 and 3 answered turns) through the real CLI, and one with 2 turns through the owner. Command: `OUT/db_run.sh env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=<vote dir>/tmp <vote dir>/test_probe.py` (run review-20261215171913-90558):
```
CLI --limit 1 -> {'answers': 2, 'conversations': 1, 'drafts': 0, 'status': 'expired'}
CLI --limit 1 -> {'answers': 3, 'conversations': 1, 'drafts': 0, 'status': 'expired'}
CLI --limit 1 -> {'answers': 0, 'conversations': 0, 'drafts': 0, 'status': 'expired'}
OWNER expire(limit=1) -> {'conversations': 1, 'drafts': 0, 'answers': 2}
2 passed, 4 warnings in 3.45s
```
- Input: real. Any conversation with more than N answered turns is enough; SQL only moved the stored expiry date, as the suite's own rows do.
- Not PRE-EXISTING: at 0c17ac1c, `docs/development.md` has no `expire-conversations` and `store.py` does not exist.
- Not decided: the one expiry line of `S15-decided.md` (line 10) is about when expiry runs, not the limit.
- Instances: `git grep -nE "bounds each|each of the three counts" -- src docs` gives only these two places. The correction is text only; the behaviour must stay.

## C6, voter claude-1

### Vote on C6 (claude-1)

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour, REVIEW.md:31). Tag `doc-drift` is right (catalog C4.1, C4.3).

Evidence
1. ADR text at the head, `docs/adr/0024-governed-literal-retrieval.md:35-37`: "The immutable query scope pins these items: - logical runs"; line 14 also says "immutable query manifests". The ADR has no S15 exception (grep for S15/delet/expir/remov finds only unrelated lines), and `git diff 0c17ac1c 0c57794b -- docs/adr` is empty.
2. Code: `src/smi_knowledge/queries/store.py:173-187` updates the saved `query_scope`, setting `logical_terms` to `[]`. `src/smi_assistant/store.py:171` calls it. `logical_terms` holds the logical runs (`queries/scope.py:86`).
3. Own probe, K1 routes plus the public `KnowledgeQueries.read`, no stored-value tamper (one SELECT to find the result ID). So the input is real:
   `OUT/db_run.sh env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=<V>/tmp <V>/test_probe.py` (run review-20261215171947-92748)
       DELETE 200 {"status": "deleted", ...}
       CHANGED KEYS ['logical_terms']
       logical_terms BEFORE ['aster', 'say', 'skincare'] AFTER []
       1 passed, 2 warnings in 1.18s
4. Requirement: S15-G2 and contract AC10 (S15-contract.md:113) require the removal, so the code is right and the ADR text is behind. Catalog C4.1: "Each changed public behaviour -> the doc/ADR/AGENTS.md that states it, and the new text". C4.3: a sentence that states an old rule "carries the exception". `docs/agents/domain.md:5`: "If a change has a material conflict with an accepted ADR, flag the conflict."
5. The ticket treated the same wording as drift elsewhere: contract E31 (S15-contract.md:189) lists `docs/knowledge.md` 334 "one immutable compiled query scope" and `queries/AGENTS.md` 3, and both now have "with one exception". The ADR was not listed.
6. PRE-EXISTING "no" is right: the sentence is at the base, but the base `queries/store.py` has 0 matches for `remove_question_words`. S15 made the sentence false.
7. Decided list: it decides the removal (G2) and does not decide to leave the ADR as it is.

Counter-arguments checked
- AC17 (S15-contract.md:153) does not list ADR 0024, so no AC17 item fails by name. REVIEW.md lists ADRs that "state behaviour the code no longer has" as a finding, so this does not refute the candidate. It supports MINOR, not MAJOR.
- The candidate's quote of S15-G2 is right. Its instance list is incomplete: `docs/data-model.md:2119` ("The immutable `knowledge_query_results.query_scope` JSON") and `:2117` ("the same immutable scope") have the same wording without the exception. That file does state the removal at `:1618`.

Not run: full suite. My first probe run (review-20261215171932-91689) failed at collection because of a wrong import in my probe; I corrected the probe and ran it again.

## C6, voter claude-2

### C6 vote (claude-2): REAL, MINOR

1. Doc text at HEAD: `docs/adr/0024-governed-literal-retrieval.md:35-37` "The immutable query scope pins these items: - logical runs ...", no exception. The ADR is "accepted" (:3), and `docs/knowledge.md:254` links it as the current contract.
2. Code at HEAD: `src/smi_knowledge/queries/store.py:186-187` sets `query_scope.logical_terms` to `[]`; `src/smi_assistant/store.py:171` calls it on deletion and expiry.
3. Own probe `votes/C6-claude-2/test_probe.py`, run through `db_run.sh` (run `review-20261215172036-94761`, exit 0, `1 passed`). Real input: one typed question, then a confirmed K1 deletion; public reads only, no SQL tamper:
```
BEFORE logical_terms= ['after', 'cushion', 'jiyeon', 'rash']
DELETE deleted
AFTER logical_terms= []
CHANGED scope keys= ['logical_terms']
MANIFEST same= True configuration digest same= True
DIGEST present= True members= 0
```
   So the pinned logical runs change. `scope_digest` stays. The manifest was empty in this probe, so it proves nothing about membership; the UPDATE at store.py:186 writes only `query_scope`, so ADR:14 "immutable query manifests" is still true by code reading.
4. Requirement: catalog C4.1 (each changed public behaviour -> the doc/ADR/AGENTS.md that states it) and C4.3 (an old-rule sentence carries the exception); REVIEW.md lists "Docs, ADRs, AGENTS.md or ERD that state behaviour the code no longer has"; root AGENTS.md asks for doc alignment on persistence changes. S15-G2 (`S15-constraints.md:16`) requires the removal itself, so the code is right and the document is wrong.
5. The same claim was corrected elsewhere in this range (contract E31): `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md:3` now say "with one exception". The ADR was not.
6. PRE-EXISTING "no" is correct: the sentence is at 0c17ac1c, but `remove_question_words` is absent there (0 matches), and `docs/adr` has no change in the range.
7. Against: contract AC17 does not name ADR 0024 in its update list. That list does not exempt it, because AC17 cites catalog C4. No decided point or known limit covers it.
8. Correction to the candidate: its "all direct instances" is incomplete. `docs/data-model.md` "The immutable `knowledge_query_results.query_scope` JSON pins ..." (line 2119) is the same class. It is weaker, because data-model.md:1618 states the removal in the same file.
9. MINOR: doc drift that misstates behaviour; no wrong runtime result.

## Votes
```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
