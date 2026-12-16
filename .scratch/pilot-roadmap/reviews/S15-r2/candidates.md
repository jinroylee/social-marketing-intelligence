# S15 round 2 — merged candidates

Review head 86a5c8de3c1a6cfcdf0aa7c3b894f0eeffc7dc1b. Baseline 0c17ac1c4cef7995c941dc4943cdbb42b757868c. This file holds no votes.
Sources: verify-r1.md (round 1 items: C1, C2, C3, C5, C6 FIXED; C4 PARTIAL), hunt-L1.md (1 finding), hunt-L2.md (1), hunt-L3.md (4), hunt-L4.md (NO CANDIDATES). Merged: none; the seven findings have different causes. Dropped as decided: none.
The "proposed severity" is the proposal of the source, limited by REVIEW.md. Candidate IDs here are of round 2; "round 1 C<n>" names an accepted finding of round 1.

| ID | Source | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|
| C1 | S15-R2-L3-2 (L3) | MAJOR | REAL | no |
| C2 | S15-R2-L3-1 (L3) | MAJOR | REAL | no |
| C3 | S15-R2-L1-1 (L1) | MAJOR | REAL | no |
| C4 | S15-R2-verify-r1-1 (verify step) | MINOR | SYNTHETIC | partly |
| C5 | S15-R2-L2-1 (L2) | MINOR | SYNTHETIC | no |
| C6 | S15-R2-L3-3 (L3) | MINOR | REAL | no |
| C7 | S15-R2-L3-4 (L3) | MINOR | REAL | no |

## C1 — An accepted first send makes the composer treat the server draft as empty; a draft saved by another tab is then overwritten without a conflict

- Lens/source: S15-R2-L3-2 (L3)
- Class tag: composition-order
- Proposed severity: MAJOR
- PRE-EXISTING: no (composer.mjs does not exist at the baseline)
- Location: `src/smi_review/static/client/composer.mjs`, case `sendAccepted` (the branch `state.sending?.body.draftVersion === state.version` sets `version` from the receipt and `saved: ''`); case `logLoaded` ignores the CR2 draft when no conflict action is open.
- Expected: AC4 (a send whose `draft_version` is not the current version does not change the draft); AC14 and S15-G18 / E93 (a different stored draft gives `conversation.draft.conflict` with two actions); accepted round 1 C2, point 3 of its non-binding way (a draft version that another tab changed "gives the normal conflict flow and overwrites nothing").
- Actual: the client compares the sent version with its own known version. Tab A sends with version 0 while tab B's saved draft is at server version 1. The server keeps B's draft and the receipt returns version 1. A records version 1 as an empty draft. A's next automatic save carries expected version 1, is accepted, and replaces B's text. No conflict is shown.
- Input: REAL (user path: one conversation open in two tabs; type in B and wait 1 s; send in A; type in A).
- Reproduction (real HTTP and PostgreSQL, simulated model): `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3_http_probe.py`
```
tabs server draft after the save of B {"state":"saved","version":1,"text":"long unsent note of tab B",...}
tabs server draft after the send of A (AC4: does not change) {"state":"saved","version":1,"text":"long unsent note of tab B",...}
tabs composer of A {"text":"","conflicted":false,"version":1,"saved":""}
tabs server draft after one key in A {"state":"saved","version":2,"text":"n",...}
tabs requests of A {"sends":[["6fd6d441",0,{"input":"question of tab A","draft_version":0},200,"accepted"]],"drafts":[[1,"n",200,null]],"message":null}
```
  Reducer alone: `node /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3-reducer.mjs` ends with `draftDue [{"kind":"saveDraft","text":"n","expectedVersion":1,"keepalive":false}]`.
- Instances: this one branch. By reading only (not run): an exact resend whose body carries the version that the client knows takes the same branch. The other branch (the round 1 C2 correction) saves at the known version.

## C2 — The screen reads AR3 one time per answer, usually while the answer is in progress, so the knowledge gap and the enrichment link do not show when the answer ends

- Lens/source: S15-R2-L3-1 (L3)
- Class tag: composition-order, behaviour-change
- Proposed severity: MAJOR
- PRE-EXISTING: no (the baseline answer page rendered `enrichment_views.answer_actions` from the current context on each GET, after a synchronous ask)
- Location: `src/smi_review/static/client/conversations.mjs` `turnView.update` (about 552-557, the `researched` set), `openAnswer` (about 713 and 727, `researchedOnce`), `research` (about 283).
- Expected: AC13 "For a turn with an answer, the screen reads AR3 ... and shows the gap with the S14 display codes"; row E75 (a `complete` turn whose answer has gap `missing_published_information` shows the gap); `docs/local-review.md` (about 440, 724).
- Actual: CR2 gives `answer_id` as soon as the `in_progress` answer row exists. The screen reads AR3 then (gap null), marks the answer as read and does not read AR3 again. After the answer ends, the turn shows "Knowledge gap: None" without the enrichment link until a page load.
- Input: REAL (user path: send a question, the model answers after some seconds; E88 uses 12 s).
- Reproduction (real HTTP and PostgreSQL, simulated model with a 5.5 s delay): `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3_gap_probe.py`
```
gap open tab at about 4 s {"state":"preparing","gap":"Knowledge gap: None","link":false,"ar3":1}
gap open tab at about 8 s {"state":"partial","gap":"Knowledge gap: None","link":false,"ar3":1}
gap open tab at about 25 s {"state":"partial","gap":"Knowledge gap: None","link":false,"ar3":1}
gap after a page load {"state":"partial","gap":"Knowledge gap: Published information is old","link":true,"ar3":1}
during the model call (answer status, CR2 state, CR2 answer_id set, AR3 gap): [('in_progress', 'preparing', True, None)]
```
- Instances: (a) a log turn (real HTTP); (b) the standalone answer page opened during the preparation; (c) a complete turn whose source is withdrawn later. (b) and (c) ran with stub responses only: `node --test --test-reporter=spec /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3-client.mjs` (P1c, P1b).
- Fact: the code comment of `research` says "One read for each answer". When CR2 first shows the turn after the answer ended, the result is correct.

## C3 — A page leave does not reach a thread that is not active, so its deferred draft save goes without `keepalive`

- Lens/source: S15-R2-L1-1 (L1)
- Class tag: spec-intent, behaviour-change; remaining instance of accepted round 1 C1
- Proposed severity: MAJOR
- PRE-EXISTING: no (the client module does not exist at the baseline)
- Location: `src/smi_review/static/client/conversations.mjs`, `pageLeave` (about 173) dispatches only to `active`; `close()` (about 781) uses the same function; consumers `sendTurn` and `saveDraft`.
- Expected: AC13 (page-leave saves with `keepalive: true`); AC14 ("A leave during a save in flight or a send keeps its intent: when that request ends, one save of the newest text goes at once (`keepalive` after a page leave)"); accepted round 1 C1, layer 3 ("The follow-up save after a page leave must use `keepalive: true` (AC13)").
- Actual: thread A has a draft save (CC5) or a send (CC2) in flight and newer text. The user selects thread B; A records the intent `thread`. Then the page leave goes only to B. When A's request ends, its follow-up save goes with `keepalive: false`.
- Input: REAL user events (type in A, select B within the request time, leave the page). The probe uses the in-tree stub transport and shows the request flag; it does not show a browser that drops the request or an actual loss of data.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/probe-L1-inactive.mjs` (first run from the sibling directory S15-r2-review)
```jsonl
{"leave":"pagehide","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"hidden","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"link","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"close","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"pending":"send","leave":"pagehide","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"hidden","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"link","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"close","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
```
- Instances: the four leave kinds (`pagehide`, hidden, link click, `close()`), each with a save and with an uncertain send in flight (8 cases).
- Relation to the known limit: the known limit is a page that the browser destroys before a script can run. Here the script runs and sends the save.

## C4 — Damaged stored values in the query, publication and evidence rows still make the K1 reads answer 503

- Lens/source: S15-R2-verify-r1-1 (verify step)
- Class tag: hostile-input (C3.7); PARTIAL of accepted round 1 C4
- Proposed severity: MINOR
- PRE-EXISTING: partly: the loaders are unchanged from the baseline (`KnowledgeAssistant.read` already called them there); the K1 reads CR2, CR3 and CR4 that reach them are new in the ticket
- Location: `src/smi_assistant/store.py` `read` (the marked loaders are on the answer cursor only; `KnowledgeQueries.read`/`statuses` use the plain connection); `src/smi_knowledge/queries/store.py:139,144,160`; `src/smi_knowledge/publications/store.py:198`; `src/smi_ingestion/support/reader.py:352,373-377`.
- Expected: contract definition "K1 unreadable value", AC8, rows E26 and E108 ("never 503"), catalog C3.7.
- Actual: one damaged stored value in these tables makes CR2, CR3 and CR4 answer 503 `unavailable`, reason null.
- Input: SYNTHETIC (SQL damage only).
- Reproduction: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/verify_r1_probe.py` (full matrix: `/Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/verify-r1-probe-full.log`; `[CR2, CR3, CR4]`, each `[status, code, reason]`)
```text
C4_TIME knowledge_answers recorded_at infinity [[200, None, None], [200, None, None], [200, None, None]]
C4_TIME knowledge_query_results queried_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME knowledge_publications published_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME source_observations captured_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME derivations created_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON knowledge_query_results coverage integer5000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON knowledge_query_members versions depth10000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON source_observations policy depth10000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
```
- Instances: `knowledge_query_results` (`queried_at`, `query_scope`, `coverage`, `unknowns`); `knowledge_query_members.versions`; `knowledge_publications` (`published_at`, `coverage`); `source_observations` (`captured_at`, `source_as_of`, `ingested_at`, `policy`, `coverage`); `derivations.created_at`.

## C5 — With a damaged `question_removed_at`, deletion and expiry succeed but keep the question and the visible query words

- Lens/source: S15-R2-L2-1 (L2)
- Class tag: hostile-input (C3.7); new effect of the round 1 C4 correction
- Proposed severity: MINOR
- PRE-EXISTING: no (`remove_question` and `question_removed_at` do not exist at the baseline)
- Location: `src/smi_assistant/store.py` `remove_question` (about 182-189: `question_removed_at IS NOT NULL AS removed`, then `return False`); callers `src/smi_assistant/conversations/store.py` `_remove` (about 267) and the orphan selection in `expire` (about 255).
- Expected: AC10, S15-Q4, S15-G2 and row E79 (after deletion or expiry, `query_scope.text` is `""`, `logical_terms` is `[]`, and the saved-query page holds none of the question words). Round 1 C4: a non-null damaged `question_removed_at` is a removed question in the reads.
- Actual: a non-null damaged time on an answer whose question is still stored skips the removal. CC6 answers `deleted` (or `expire` counts the conversation), the turns go, and `knowledge_answers.question` and the query words stay. `GET /knowledge/results/{id}` shows the words. A later orphan sweep does not select the row.
- Input: SYNTHETIC (SQL sets `question_removed_at = 'infinity'` on a question that was not removed; no product path writes that).
- Reproduction: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/l2-probes/test_l2.py -k removed_time_both_paths`
```text
operation delete 200 deleted
residue delete question 'Jiyeon rash after cushion' logical_terms ['after', 'cushion', 'jiyeon', 'rash'] legacy-page 200 visible_words ['jiyeon', 'rash', 'cushion']
orphan-sweep {'conversations': 0, 'drafts': 0, 'answers': 0} question-kept True
.operation expire {'conversations': 1, 'drafts': 0, 'answers': 0}
residue expire question 'Jiyeon rash after cushion' logical_terms ['after', 'cushion', 'jiyeon', 'rash'] legacy-page 200 visible_words ['jiyeon', 'rash', 'cushion']
orphan-sweep {'conversations': 0, 'drafts': 0, 'answers': 0} question-kept True
```
- Instances: CC6 deletion; expiry (a conversation command or the CLI). By reading: the cleanup after `ask` when the turn is gone uses the same function.

## C6 — After an accepted send whose response is lost, the automatic draft save gets a conflict caused by the same send, and saves stay stopped after the resend succeeds

- Lens/source: S15-R2-L3-3 (L3)
- Class tag: composition-order
- Proposed severity: MINOR
- PRE-EXISTING: no (composer.mjs does not exist at the baseline)
- Location: `src/smi_review/static/client/composer.mjs`, `unlocked` and case `sendFailed` (schedule a save with the old draft version), case `draftConflict`, case `sendAccepted` (keeps `conflicted`).
- Expected: rows E89 and E90 (accepted send, lost response, Enter again gives one turn; "no conflict"); AC14 and S15-G18 (the conflict state and its text are for a different stored draft).
- Actual: the accepted send already increased the server draft version, so the save 1 s later gets 409 `conversation_draft_conflict`. The screen says "A different draft was stored in another window". The resend gives `duplicate` and an empty box, but the conflict state stays. The next typed text is not saved, also not on a leave, until the person selects one of the two actions.
- Input: REAL (path E89: one lost CC2 response, and more than 1 s before the second Enter).
- Reproduction (real HTTP and PostgreSQL): `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3_http_probe.py`
```
lost before the second Enter {"message":"A different draft was stored in another window. ...","box":"question one"}
lost after the duplicate receipt {"message":"A different draft ...","conflicted":true,"box":"","server":{"state":"empty","version":1,"text":"",...}}
lost next note after 2.5 s and a page leave {"server":{"state":"empty","version":1,"text":"",...},"sends":[[...,"accepted"],[...,"duplicate"]],"drafts":[[0,"question one",409,"conversation_draft_conflict"]]}
```
- Instances: this one sequence. Control: Enter again before the automatic save gives no conflict.
- Fact: AC14 also says that automatic saves stop after a conflict until one of the two actions; the message and both actions are visible.

## C7 — When the cursor conversation of the shown rail page is removed, the rail keeps old rows with no error until a page load

- Lens/source: S15-R2-L3-4 (L3)
- Class tag: composition-order
- Proposed severity: MINOR
- PRE-EXISTING: no (there is no rail at the baseline)
- Location: `src/smi_review/static/client/conversations.mjs` `openRail` (about 309-392) and the `rail?.refresh()` after a thread is cleared (about 692).
- Expected: AC13 (the rail shows CR1); rows E21 and E82 (CR1 answers 400 `invalid_conversation_cursor` for a deleted or expired cursor conversation).
- Actual: "More conversations" reads `?cursor=<last conversation of page 1>`. After that conversation is removed, each refresh of the rail gets 400. The rail keeps the old rows, shows no error and gives no control to go to the first page.
- Input: REAL user path (more conversations than one page; open the last one of page 1, select "More conversations", delete the open one). The probe ran the real client with a stub that gives the E21 response; the real server was not run.
- Reproduction: `node --test --test-reporter=spec /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3-client.mjs` (P4)
```
P4 page 2 {"rows":["SecondDraft: Draft storedLast "],"error":null,"next":false}
P4 after the deletion {"rows":["SecondDraft: Draft storedLast "],"error":null,"next":false}
P4 60 s later {..., "error":null,"next":false,"reads":["/conversations?cursor=c0000000-...-000000000001", (4 times)]}
```
- Instances: deletion in this tab (run); deletion in another tab and expiry of the cursor conversation (by reading).
