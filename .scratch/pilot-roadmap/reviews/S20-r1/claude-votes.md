# S20 review round 1 — blind votes (claude voters)

Two fresh, independent general-purpose voter subagents per candidate (claude-1, claude-2). Each received only voter-input/C<n>.md (the candidate text without proposed severity), the staged inputs, REVIEW.md and harness/templates/voter.md. Voters did not see each other's votes, candidates.md or the hunt files. Each vote below is the voter's own file (votes/C<n>-claude-<k>.md), copied verbatim.

---

## C1 — claude-1

# Vote C1 (voter claude-1): REAL, MINOR

Requirement: AC11 says "`interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval". Contract row E20 asserts the server state where the uncertain attempt of `next_window_end` is older than the newest 100 (`attempts` 100, `attempt_count` 105, `attempts_truncated` true, `polling_state` `interval_blocked`). AC1 gives MR2 no other field for the blocking attempt.
Code: src/smi_review/static/client/monitoring.mjs `pollingNodes` (about lines 818-821) looks up the blocking attempt only in `data.attempts` (`items(data.attempts).find(row => row.window_end === open?.next_window_end)`), and adds nothing when there is no match. store.py `topic_view` reads attempts `ORDER BY o.window_end DESC LIMIT 100`.
Own reproduction (own_repro=true): voter-probes/C1-claude-1/c1.test.mjs. It uses the recorded `topicActive` MR2 body. In the truncated case the list has 100 attempts later than `next_window_end`, with `attempt_count` 105 and `attempts_truncated` true, which is the E20 shape. The probe reads `panel('polling-state')` with the same selectors as the existing AC11 test.
$ node --test .../voter-probes/C1-claude-1/c1.test.mjs
truncated=false polling_state=interval_blocked attempts=3 steps="The next interval already has an attempt, and it is not repeated. Pause the topic, then activate a later interval." panel attempt state="Result not known" panel cost link=/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf
truncated=true polling_state=interval_blocked attempts=100 steps="The next interval already has an attempt, and it is not repeated. Pause the topic, then activate a later interval." panel attempt state=NONE panel cost link=NONE
Result: in the E20 state the steps still show, but the polling panel has no attempt state and no `/costs/<operation_id>` link. So AC11 is not met for that state.
Reachability and severity: the input is real, not synthetic. The contract (E20) names this server state. MC2 and the CLI also accept a past, unattempted `first_window_end` (E100 refuses only attempted ends). So the state happens after an activation has collected 100 or more intervals, the operator pauses, and then activates again at an earlier boundary through MC2 or the CLI, and that attempt becomes uncertain. M1 itself offers only `suggested_first_window_end`, which is after now and so later than every due attempt. Through M1 the blocking attempt is always the newest. The path is therefore rare but reachable, which is MINOR on the REVIEW.md scale ("wrong result on a rare reachable input"). It is not MAJOR because the usual path shows both values. It is not BLOCKER because no data is lost and the steps still show.
Note: a full fix may need a contract field in MR2 (for example the blocking attempt) or a client read. This may be partly a contract gap, as the hunter says.
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C1 — claude-2

# Vote C1 (voter claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- Requirement: contract AC11: "`interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval." Contract E20 names the server state: the uncertain attempt of `next_window_end` older than the newest 100, `attempts_truncated` true, `polling_state` `interval_blocked`.
- Code: monitoring.mjs `pollingNodes` (lines 818-821) looks for the blocking attempt only in `items(data.attempts)`; store.py `topic_view` (line 215) returns attempts `ORDER BY o.window_end DESC LIMIT 100`. MR2 (AC1) has no other field that holds the blocking attempt. So in the E20 state the screen cannot show it.
- Own probe (voter-probes/C1-claude-2/blocked-truncated.test.mjs; the recorded `topicActive` MR2 body, which is already `interval_blocked`; truncated case removes the attempt of the enabled `next_window_end` and sets `attempt_count` 105, `attempts_truncated` true, as E20 asserts at the server):
```
$ node --test blocked-truncated.test.mjs
truncated=false steps="The next interval already has an attempt, and it is not repeated. Pause the topic, then activate a later interval." stateValue="Result not known" costLink=/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf
truncated=true steps="The next interval already has an attempt, and it is not repeated. Pause the topic, then activate a later interval." stateValue=null costLink=null
```
  The polling-state panel loses the attempt state and the cost link; only the steps remain.
- Reachability: not only by hand-made SQL. `activate` / `_activation_refusals` and `prepare_collection_in_transaction` (src/smi_monitoring/recent/store.py:215) refuse only an attempted end, capacity and the route time limits; nothing refuses a first end earlier than existing attempts. Real path: 100+ attempts, pause, activate an earlier never-attempted boundary inside the recent limit, provider response unknown -> `uncertain` -> `interval_blocked` with the attempt outside the newest 100.
- Why MINOR: rare operator sequence; the state and the correct steps still show, no wrong action is offered, and the attempt list shows its truncation note. The liability record still exists at `/costs/<id>` but the screen gives no link to it in this state. The fix needs either an MR2 field for the blocking attempt (contract gap in AC1) or a client change; either way AC11 as written is not met in a contract-named state.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C2 — claude-1

# C2 vote by claude-1

Vote: REAL
Severity: MAJOR

Evidence (own reproduction at review head 40e2890d):
- Probe: OUT/voter-probes/C2-claude-1/c2-reads.test.mjs. It uses tests/client/monitoring-harness.mjs, starts on /monitoring/topics, types key `lip-tint` and query `lip tint`, clicks save, and counts `GET /monitoring/topics/lip-tint` after the save. Receipt status is `configured` (accepted) and then `duplicate`.
- Command: `node --test c2-reads.test.mjs`. Literal output:
  configured path /monitoring/topics/lip-tint MR2 count 2 ["POST /monitoring/topics/lip-tint/revisions","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint/windows",...]
  duplicate path /monitoring/topics/lip-tint MR2 count 2 [same sequence]
  saved MR2 count 1   (save of the existing topic `cushion`)
- Cause in the code: `receipt()` (monitoring-form.mjs:236-244) calls `saved()`. For NEW_TOPIC, `saved()` pushes the `open` effect (lines 229-232). Then `receipt()` calls `step.read(target)`, which is the receipt MR2 read. In monitoring.mjs:605, `open` calls `go()`, which runs `route()`/`sync()`. `wanted()` (line 500ff) adds the key `monitoring-topic:lip-tint`, and `openRead` calls `refresh('explicit')`, which makes a second MR2 read.
- Requirement: contract AC14 R13: "Each `accepted` or `duplicate` starts exactly one MR2 read of that topic." AC13: the receipt read "is the revalidation of the key `monitoring-topic:<key>` ... This read is the only exception". The only documented two-read case is `openExisting` (AC13 bullet 4, R14, S20-GF2: "the recovery read, and the navigation revalidation read"). That exception needed an explicit gate decision, and no similar exception exists for the new-topic save that the AC14 new-topic-state rule makes open the topic view. P92 says "R13 reads the new revision", so the single receipt read is the read that the newly opened view must use.
- The two rules can both hold: the receipt read can serve as the revalidation of the newly opened key, as AC13 says it is. So this is not a spec conflict. It is an implementation gap in how the reducer's `read` and `open` effects combine in monitoring.mjs. The checker asserts R13 only on the pure reducer, which emits one `read`, so it does not see the second read.
- The input is reachable and not synthetic: this is the main journey to create a topic, with the recorded `configured` answer. The existing test "AC14: a new topic opens its topic view with one history entry" counts only history entries, not MR2 reads.
- Severity: I give MAJOR because the contract explicitly counts these reads, and a covered, common, reachable input gives a different count. The user-visible impact is small: one extra source-free GET, and the displayed data is correct because the newest applied read wins. A lead who reads "wrong result" as user-visible data could reasonably lower this to MINOR.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}


---

## C2 — claude-2

# Vote C2 (claude-2): REAL, MAJOR

Requirement:
- AC14 R13 (contract l.244): "Each `accepted` or `duplicate` starts exactly one MR2 read of that topic."
- AC13 (l.212): that receipt read "is the revalidation of the key `monitoring-topic:<key>` ... This read is the only exception." The only two-read case written down is `openExisting` (l.213, R14, S20-GF2). E143: "MC1 `accepted`, no timer ... one MR2 read after each `accepted` or `duplicate`". P92: a new-topic success opens the topic page and "R13 reads the new revision" (one read).
Code at the review head: `receipt()` (monitoring-form.mjs:236-244) calls `saved()`, which pushes `{kind:'open', topic:key}` (l.229-232), and then calls `step.read(target)`, which pushes a `read` effect. In monitoring.mjs the `open` effect (l.605) calls `go()`, so `sync()`/`wanted()` opens the new freshness key `monitoring-topic:<key>` and `openRead` calls `refresh('explicit')`. That is a second MR2 GET. The receipt read does not take the place of the navigation revalidation of that key.
My own probe (OUT/voter-probes/C2-claude-2/c2.test.mjs, the real harness tests/client/monitoring-harness.mjs, recorded `configured` and `topicNew` bodies):
$ node --test c2.test.mjs
NEW TOPIC: MR2 reads of serum = 2
NEW TOPIC calls: ["POST /monitoring/topics/serum/revisions","GET /monitoring/topics/serum","GET /monitoring/topics/serum","GET /monitoring/topics/serum/windows",...]
SAVED TOPIC: MR2 reads of cushion = 1
Reachability: this is the main journey (type a key and a query in the topics view, then save; the answer is `configured`), with recorded real bodies, so the input is not synthetic. A `duplicate` receipt on the new-topic state takes the same `receipt` -> `saved` path.
Severity: MAJOR. On a reachable input that the contract covers (R13, E143), the screen makes two MR2 reads where the contract says exactly one. The screen shows correct data, and the extra read is redundant, but no exemption covers it (the GF2 exemption names only `openExisting`). By the letter of the scale, an AC14 rule fails, so a BLOCKER tag is arguable. I chose MAJOR because the reducer emits one read and the second read comes from the navigation revalidation.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}


---

## C3 — claude-1

# Vote C3 (claude-1): PRODUCT DECISION, severity MINOR

Facts confirmed at 40e2890d (own probe, voter-probes/C3-claude-1/probe.py, renders recent_views.window and checks the route):
```
$ UV_PROJECT_ENVIRONMENT=<probe>/.venv uv run --locked python <probe>/probe.py
links: [('/monitoring/topics/cushion', '← Topic'), ('/monitoring/assessments', 'Assess volume')]
/monitoring/assessments -> M1 shell: True
```
- The window() line is unchanged since the base (`git diff cda051a8 HEAD -- src/smi_review/recent_views.py` shows it only as context). Its target changed: the base app.py:245 sent it to alert_views.index (the volume form). Now app.py:224 serves the M1 shell, and E148 (tests/client/monitoring.test.mjs:573-588) shows that view has no form and its topic-forms link is `/monitoring/topics` when no topic is selected. The form is still reachable in 2 more steps (topic-forms, then the topic). No data is lost.

Why this is not REAL against a written requirement:
- G23/AC11 apply to the M1 views ("These forms ... exist only in the topic view"; "Each history view has no form"). The implementation meets both.
- P106 is in the parity map for the retired pages W and C ("Pages: ... W = volume assessment, ... C = controversy assessment"). The kept window page is outside that map, and AC18 lists `recent_views.window` as "Kept".
- docs/local-review.md:646, updated in S20, states this behaviour: "The topic view of M1 and the window page link to `/monitoring/assessments`." So the code and the docs agree.
- S20-Q9 / AC10 say the kept alert pages' "other text does not change", and those pages embed window().

The two readings:
- A: Kept pages stay as they are until S22 (Q2 keep, Q9 freeze, docs line 646). The "Assess volume" link to the history view, which then links to the topic forms, is the intended path. No change.
- B: G23 decision A and the P106 note "the volume form is in that topic view" mean that every "Assess volume" entry point should open the topic view. Then the kept window link should go to `/monitoring/topics/{topic_key}` (or at least `/monitoring/assessments?topic=<key>`). This also changes the two embedded alert pages, which needs a Q9 exception.
If B is chosen, the stale label is a real UX regression on real pages, but only MINOR: the form stays reachable and nothing is lost.

{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}


---

## C3 — claude-2

# C3 vote — claude-2

Vote: NOT REAL
Severity: MINOR (field only; no defect against the contract)

Evidence (static probes at head 40e2890d, run by me):
1. The link is unchanged from the base and still resolves to a 200 page:
   $ git show cda051a8...:src/smi_review/recent_views.py | grep -c 'href="/monitoring/assessments">Assess volume'  -> 2
   $ grep -c 'href="/monitoring/assessments">Assess volume' src/smi_review/recent_views.py                          -> 1
   app.py:56 MONITORING_ADDRESS serves /monitoring/assessments as the M1 shell; monitoring.mjs:1031 gives that view the
   `topic-forms` link "Open the topic view to start an assessment" -> /monitoring/topics. Not a dead end; the volume form
   stays reachable (history -> topic forms -> topic).
2. The cited requirements do not cover the kept window page:
   - P106 is a row of the Parity map, whose header says "Pages: ... W = volume assessment, ... C = controversy assessment"
     — the RETIRED assessment pages. It names the M1 place for their embedded window ("the link monitoring.window.topicLink;
     the volume form is in that topic view"), i.e. the M1 assessment view. It says nothing about `recent_views.window` on
     the kept English pages, which are not in the parity map.
   - S20-G23 / AC11 ("These forms ... exist only in the topic view"; "Each history view has no form") constrain M1 views;
     both hold at head (E148).
   - S20-Q2 / contract line 123 keep `GET /monitoring/windows/{id}` and the two alert pages "until S22"; AC10 (S20-Q9) says
     the kept alert pages' "other text does not change". Changing the shared `window()` link would change both alert pages,
     against Q9.
   - docs/local-review.md:646 states "The topic view of M1 and the window page link to `/monitoring/assessments`" — doc and
     code agree, so there is no drift.
3. The "retirement must not drop a recovery step" lesson (edge-case catalog item 11 / S15 contract) is a parity-test
   checklist item for retired pages; S20 met it for W/C via P106 in M1. The kept page's link text "Assess volume" is now
   slightly loose (its target is a history view that links onward to the forms), which is a copy improvement for S22's
   retirement of these pages, not a contract violation.

{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## C4 — claude-1

# C4 vote — claude-1
Vote: REAL. Severity: MINOR (synthetic input only: SQL-written `infinity` member time / 5,000-digit integer; no producer writes them).

Requirement: contract "M1 unreadable value ... a time that the reader cannot convert"; AC7 "Each M1 read answers 200 when one stored JSON document, number or time on its path is damaged"; E38 "no 503 and no exception". Kept window page (S20-Q2) at base `cda051a8` `_window_json_loads`: an oversized integer "stays as its digit text, so a window read cannot fail at the decode"; contract Risk flags: "Each other change is behind a new argument or a new method."
Code (head 40e2890d): `semantic/method.py:context` copies member `captured_at/published_at/imported_at` (now `DAMAGED` via `documents.iso`) into the input; `documents.window_readable` checks only the window's own times and bodies, so `semantic/store.py:_read` calls `fingerprint(context(recorded))` -> `json.dumps` TypeError -> 503. Kept page `recent_views.window` json.dumps the `acquisition` dict, which now holds `DAMAGED` instead of digit text.

Own probe (OUT/voter-probes/C4-claude-1/test_c4_voter.py; rows made by save_live_window and MC6 via s20_support.M1, one value changed by SQL):
PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env UV_PROJECT_ENVIRONMENT=$P/.venv PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -q -s -p no:cacheprovider -p conftest --rootdir $P $P/test_c4_voter.py
```
BEFORE 200
MR8 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
MR7 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
MR5-window 200
OWNER-TRACE when serializing dict item 'observations'
.elapsed_seconds type _Damaged
PAGE RAISES TypeError Object of type _Damaged is not JSON serializable
2 passed, 2 warnings in 1.98s
```
(Instance A: one member `captured_at='infinity'` -> MR8 and the whole MR7 controversy page 503 while MR5 answers 200. Instance B: `acquisition.elapsed_seconds` = 5,000 digits -> `read_window` gives `_Damaged`, kept window page raises TypeError; at the base it was digit text and the page rendered.)
Both instances reproduce as claimed; both need SQL-made values, so MINOR per the synthetic-input rule.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C4 — claude-2

# C4 vote (claude-2)
Vote: REAL
Severity: MINOR (input is SYNTHETIC: values written with SQL, no producer writes them; the REVIEW rule caps this at MINOR)

Evidence:
- Requirement: contract AC7 says "Each M1 read answers 200 when one stored JSON document, number or time on its path is damaged, and the damaged field is the M1 unreadable value". The definition of the M1 unreadable value includes "a time that the reader cannot convert". E38 says "no 503 and no exception". S20-Q2 keeps the window page, and the contract Risk flags say "Each other change is behind a new argument or a new method". At the base, `_window_json_loads` (S19 R2-C1) kept an oversized integer as digit text "so a window read cannot fail at the decode".
- Cause (read at the head): semantic/store.py `_read` calls `fingerprint(context(recorded))`. `context` (semantic/method.py) copies the member `captured_at`/`published_at`/`imported_at`. `window_readable` (recent/documents.py:45-54) checks only the window times, so a DAMAGED member time gets to json.dumps. The kept page recent_views.window calls json.dumps on `acquisition`, which now holds DAMAGED where the base kept the digit text.
- My own probe: voter-probes/C4-claude-2/test_c4_vote.py, run as `dbtest_lock.sh --managed review -- env UV_PROJECT_ENVIRONMENT=<probe>/.venv PYTHONPATH=tests uv run --locked pytest -q -s -p no:cacheprovider -p conftest <probe>/test_c4_vote.py`. Literal output:
```
VOTER captured_at infinity windows 200 None
VOTER captured_at infinity captures 200 None
VOTER captured_at infinity assessments 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
VOTER captured_at infinity assessments?method=controversy 503 {'code': 'unavailable', ... 'reason': None}
(the same 200/200/503/503 for captured_at -infinity, published_at infinity and published_at -infinity)
VOTER elapsed_seconds DAMAGED
VOTER PAGE RAISES TypeError Object of type _Damaged is not JSON serializable
5 passed, 2 warnings in 3.74s
```
- Instance A: MR8 for one assessment and the whole MR7 controversy page answer 503. MR5 and MR6 of the same rows answer 200. This breaks AC7/E38 for a damaged time.
- Instance B: the window that S19 R2-C1 made readable (5,000-digit `elapsed_seconds`) now raises TypeError when `recent_views.window` renders it, at the same call that app.py:238 makes. This is a regression on a kept page.
- Both instances are reachable only after a database row is edited by hand, so they are MINOR.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C5 — claude-1

# Vote C5 — claude-1

Vote: REAL
Severity: MINOR (documentation drift; the code behaves as the contract says, but a user-facing document gives wrong numbers for the browser)

Evidence:
- Contract AC17: "`docs/user-guide.md` ... state[s] the installed S20 behavior". AC18 removes `recent_views.topic` (the topic page with its capture timeline). MR3/MR4: `limit` 1–100, default 25, with cursor paging. E18: all 130 windows can be reached by following MR3.
- docs/user-guide.md:880, in §16.4, which describes the browser ("Window, detail and timeline pages ..."), still holds the base sentence of the retired page: a 50-capture timeline default and "Topic pages show the latest 100 windows". In the M1 topic view, windows and captures come in pages of 25, and every window can be reached through `next_cursor`. docs/local-review.md:639 says 25, so the two docs disagree.
- Own probe: voter-probes/C5-claude-1/probe.sh (the review head, read-only):
```
== user-guide stale sentence
docs/user-guide.md:880:The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows.
== local-review M1 capture page
docs/local-review.md:639:The capture list shows one page of 25 captures
== base topic page source
68:Latest 100 windows
== head recent_views.topic present?
0
== MR3/MR4 default
559:    key, limit, before = _topic_path(captures), _limited(query, 100), query.get('cursor')
568:    key, limit = _topic_path(captures), _limited(query, 100)
== E18 test (130 windows reachable)
147:    assert sizes == [50, 50, 30] and len({row['window_id'] for row in items}) == 130
```
  `_limited` uses `query.get('limit', '25')` (monitoring_reads.py:516).
- A softer reading: "timeline default 50 / bound 100" is still true of the Python `timeline(key, actor, limit=50)` owner call (docs/monitoring.md:149, user-guide §16.2). But the sentence says "pages", and the page it described no longer exists. "Topic pages show the latest 100 windows" is wrong for the M1 topic view either way. S20 changed user-guide.md in other places (hunks at 785, 800 and 895), so AC17 covers this file.
- Why MINOR: this is wrong wording in the docs only. No data is lost and no behavior is wrong.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C5 — claude-2

# Vote C5 — claude-2
Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; the input is the real tracked doc text, not synthetic)

Evidence:
- Requirement: AC17 bullet: "`docs/user-guide.md` ... state the installed S20 behavior". AC18/S20-Q2 retire the topic page
  (`recent_views.topic` removed). Parity row P26 drops the legacy "Latest 100 windows" text: "each window is reachable by
  pages, so the 100 text is dropped". Contract Definitions: MR3/MR4 `limit` (1-100, default 25) with `cursor`.
- S20 changed the browser sentences around it (16.1, 16.2, 17, 19 now say "topic view" / "M1 screen") but left
  16.4 line 880 as it was at base. The line still describes the retired legacy topic page with its capture timeline.
- Own probe: OUT/voter-probes/C5-claude-2/probe.sh. Literal output:
  --- head doc line 880 (topic/timeline sentence)
  HEAD:docs/user-guide.md:880:The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows. Exact older IDs reopen older windows.
  --- base doc same line
  cda051a85a061f876919d46fe15d09f1b7a24448:docs/user-guide.md:1
  --- legacy GET topic page in app.py: base vs head
  3
  0
  --- M1 page size
  516:    raw = query.get('limit', '25')
  --- client pages windows/captures
  506:        .set(`monitoring-windows:${topic}:${windows}`, paged(`/monitoring/topics/${topic}/windows`, windows))
  507:        .set(`monitoring-captures:${topic}:${captures}`, paged(`/monitoring/topics/${topic}/captures`, captures))
  --- local-review
  639:The capture list shows one page of 25 captures, and **Next** opens the next page. ...
- So the M1 topic view pages windows and captures 25 at a time and reaches every window with the cursor. It does not show
  "the latest 100 windows", and docs/local-review.md:639 (25) disagrees with user-guide.md:880 (50).
- Caveat: "The timeline default is 50" is still true of the Python owner call `timeline(key, actor, *, limit=50, offset=0)`
  (src/smi_monitoring/recent/store.py:407). But in this paragraph it sits beside "Window, detail and timeline pages" and
  "Topic pages", so it reads as browser behaviour. "Topic pages show the latest 100 windows" is wrong whichever way you read it.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C6 — claude-1

# C6 vote — claude-1
Vote: REAL
Severity: MINOR (doc/instruction drift only; the composed behaviour, lock through the caller's commit, is unchanged)
own_repro: true

Evidence (run in the review tree at 40e2890d):
- `git grep -n read_window_in_transaction -- src docs` at head: callers in src are only promotion/store.py:51 and recent/store.py:390 (read_window). The prose still names it: alerts/AGENTS.md:7 "Consume `RecentMonitoring.require_operator` and `read_window_in_transaction` on the same local connection as assessment/request/alert writes"; recent/AGENTS.md:11; docs/monitoring.md:249 "`RecentMonitoring.read_window_in_transaction(...)` is the concrete local composition interface ... The lock stays until the dependent assessment or alert commits."
- Same grep at base cda051a8: alerts/store.py:189 and semantic/store.py:63 called `self.recent.read_window_in_transaction(...)`. So S20 introduced the drift (not PRE-EXISTING).
- `git grep -n -E "recent\.(snapshot|read_window|moment)" -- src/smi_monitoring/alerts src/smi_monitoring/semantic` at head: alerts/store.py:257,344,373,380,390 and semantic/store.py:72,142,255,284,291 all use `self.recent.snapshot(connection)`.
- recent/store.py:187-193 docstring: snapshot "is the public port of the workspace lock for the polling, alert and semantic owners"; recent/AGENTS.md:17 (added by S20) calls it "the one public read view for callers that compose ... another owner's read". The head docs therefore give two contradictory composition interfaces for the alert and semantic owners.
- Requirements: CLAUDE.md "When changing architecture, persistence, module interfaces ... update the corresponding architecture description ... in the same change"; contract AC17 "the instruction files of Interfaces touched state the installed S20 behavior". S20 edited alerts/AGENTS.md (diff stat +2/-2) and docs/monitoring.md but left these sentences.
- Severity rationale: the snapshot takes `pg_advisory_xact_lock` (recent/store.py:73) in the caller's transaction, so the stated invariant (lock kept through the dependent commit, no external I/O) still holds; only the named interface is stale. A future editor following alerts/AGENTS.md would pick the wrong port, but no runtime behaviour differs. MINOR.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C6 — claude-2

# C6 vote — claude-2
Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; input is real: the tracked docs vs the code at the review head)

Evidence (own_repro=true; run at head 40e2890d in the review tree):
$ git grep -n read_window_in_transaction -- src docs
  docs/monitoring.md:151, docs/monitoring.md:249 ("`RecentMonitoring.read_window_in_transaction(...)` is the concrete local composition interface ... The lock stays until the dependent assessment or alert commits.")
  src/smi_monitoring/alerts/AGENTS.md:7 ("Consume `RecentMonitoring.require_operator` and `read_window_in_transaction` on the same local connection as assessment/request/alert writes.")
  src/smi_monitoring/promotion/store.py:51   (the only remaining caller)
  src/smi_monitoring/recent/AGENTS.md:11, src/smi_monitoring/recent/store.py:390,392
$ git grep -n read_window_in_transaction cda051a8 -- src   (base)
  ... src/smi_monitoring/alerts/store.py:189 and src/smi_monitoring/semantic/store.py:63 called it
$ grep -n "recent\.snapshot\|moment.window" src/smi_monitoring/{alerts,semantic}/store.py
  alerts/store.py:214,257,344,373,380,390; semantic/store.py:72,142,143,217,255,284,291,301 -> all use self.recent.snapshot(connection)/moment.window(...)
recent/store.py:187-193 `snapshot` docstring: "This is the public port of the workspace lock for the polling, alert and semantic owners."
git log cda051a8..da3067a4: edc63697 moved alerts/semantic to the snapshot port; de40650b ("docs: S20 states ... owner ports") and adf55e63 edited alerts/AGENTS.md and docs/monitoring.md but left line 7 / line 249 unchanged.

Requirement: contract AC17 (line 284) "... the instruction files of Interfaces touched state the installed S20 behavior"; CLAUDE.md: interface changes update the instruction file/doc in the same change. alerts/ is in the contract's touched instruction-file list (line 602).

Assessment: alerts/AGENTS.md:7 now names the wrong composition interface for the alert owner (its own last paragraph already says "inside a caller-owned recent snapshot", so the file is internally inconsistent). docs/monitoring.md:249 still presents read_window_in_transaction as "the" concrete local composition interface in the quantitative-alert section, which no longer matches the alert owner. recent/AGENTS.md:11 is weaker: its sentence about read_window_in_transaction stays true for promotion, and line 17 adds snapshot, so that part is only imprecise. The lock-through-commit behaviour is preserved by snapshot (it runs in the caller's connection), so the misstatement is the interface name, not the safety property -> MINOR, not MAJOR.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C7 — claude-1

# C7 vote — claude-1

Vote: REAL
Severity: MINOR (doc drift; no wrong result)

Evidence (own_repro=true; probe: voter-probes/C7-claude-1/probe.py, run with
`UV_PROJECT_ENVIRONMENT=<probe>/.venv uv run --locked python <probe>/probe.py` at head 40e2890d):
```
runtime imports alerts.codes: False
alert detect refusals subset of VOLUME_CODES: True
VOLUME_CODES not in STORED_REASONS: ['invalid_volume_threshold', 'monitoring_alert_not_found', 'unsupported_volume_method_version']
DETECTION_REQUEST_CONFLICT True ... MONITORING_ASSESSMENT_NOT_FOUND True   (all six values equal)
```
- `git show cda051a8:src/smi_monitoring/alerts/codes.py` -> "exists on disk, but not in 'cda051a8...'": S20 adds the registry
  (contract AC16: "New registries: `smi_monitoring/alerts/codes.py` (... `VOLUME_CODES`) ... The owners import their codes from them").
- At head, src/smi_runtime/codes.py:109 still says "(the alert owner has no registry module)." and src/smi_runtime/AGENTS.md:11
  still says STORED_REASONS "names the alert detect refusals ... that have no owner registry". Both statements are now false,
  and the same AGENTS.md says "`STORED_REASONS` takes owner codes from owner-exported constants". `git diff --stat cda051a8 40e2890d -- src/smi_runtime` is empty: S20 did not touch them.
- Why MINOR, not MAJOR: the six duplicated literals equal the alerts registry values, so STORED_REASONS, tick results and health
  behave the same; the check record shows no registry diagnostic. It is doc/comment drift in an instruction file (REVIEW.md:
  "MINOR: ... doc drift that misstates behaviour").
- Scope note for the lead: `src/smi_runtime/` is not in the contract "Interfaces touched", and S20-Q8 / decided list allow only
  six AGENTS.md files ("Nothing else existing changes"); src/smi_runtime/AGENTS.md is not one of them. A fix in S20 needs an owner
  decision at sign-off, or it goes to a follow-up ticket. This affects where the fix goes, not whether the drift exists.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C7 — claude-2

# C7 vote: claude-2

Vote: REAL
Severity: MINOR (REVIEW.md line 18 counts "AGENTS.md ... that state behaviour the code no longer has" as a finding, and line 31 puts doc drift that misstates behaviour at MINOR. The text is real tree text, not synthetic input. Runtime behaviour does not change.)

Evidence (own reproduction at head 40e2890d; probe: voter-probes/C7-claude-2/probe.py):
- `git show cda051a8:src/smi_monitoring/alerts/codes.py` gives "fatal: path ... exists on disk, but not in 'cda051a8...'". S20 added this file (contract AC16: "New registries: `smi_monitoring/alerts/codes.py` (`VOLUME_OUTCOMES`, `VOLUME_LIMITATIONS`, `VOLUME_CODES`) ... The owners import their codes from them").
- `git log cda051a8..da3067a4 -- src/smi_runtime` is empty, so S20 did not change the runtime package.
- src/smi_runtime/codes.py:109 says "# QuantitativeAlerts.detect refusal codes (the alert owner has no registry module)." Line 95 says "These owners have no registry module" over `VOLUME_THRESHOLD_UNCONFIGURED`, which is now in `alerts.codes` too.
- src/smi_runtime/AGENTS.md:11 says: "... names the alert detect refusals and schedule refusals that have no owner registry". The same paragraph gives the rules "Do not write a registered code as a literal elsewhere" and "`STORED_REASONS` takes owner codes from owner-exported constants".
- The runtime registry imports only cost, wait, polling, recent and tasks codes. It does not import `smi_monitoring.alerts.codes`.
- Probe command: `UV_PROJECT_ENVIRONMENT=<probe>/.venv uv run --locked python probe.py`. Output:
    runtime ALERT_DETECT_REFUSAL_CODES <= VOLUME_CODES: True
    VOLUME_CODES not in STORED_REASONS: ['invalid_volume_threshold', 'monitoring_alert_not_found', 'unsupported_volume_method_version']
    runtime imports alerts.codes: False
  The values are equal now, so nothing breaks at runtime. But the runtime keeps its own literal copies of codes that an owner registry now exports. That goes against its own AGENTS.md rule, and both texts now state something false.

Scope note (this does not change the vote): src/smi_runtime is not in the contract's "Interfaces touched". S20-Q8 and the decided list say "Nothing else existing changes", and smi_runtime/AGENTS.md is not one of the six AGENTS.md files S20 may edit. So the drift is real, but fixing it in S20 needs an owner decision (widen the S20-Q8 list) or a follow-up ticket. CLAUDE.md ("When changing ... module interfaces ... update the corresponding ... description ... in the same change") points to fixing it now.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C8 — claude-1

# C8 vote — claude-1

Vote: NOT REAL (the text is stale, but no requirement asks for it to change, and the binding constraints forbid the change; it is the same class as the decided known limit)
Severity: MINOR (field required; not a defect against the contract)

Evidence:
- Probe at head 40e2890d: `git grep -n "W02 is open" -- tests` ->
  tests/test_s19_live_semantic.py:4, tests/test_s19_live_volume.py:3, tests/test_s19_r1_proofs.py:3,
  tests/test_s20_enablement.py:95 (the stale-phrase regex). So the hunter's text claim is true.
- The contract's stale-text check does not cover tests/. E50: "`git grep` of `not enabled`, `W02 is open`, ... in `docs/`, `src/` and `implementation-roadmap/`".
  tests/test_s20_enablement.py:95-100 uses the same roots: `for root in ('docs', 'src', 'implementation-roadmap')`.
- AC9/S20-Q1 is about which method version the compositions select, not about test docstrings. That behaviour is correct (test_r69 at head asserts LIVE versions).
- S20-Q8 (constraints): "S20 may edit the six AGENTS.md files and the 21 existing test entries exactly as the contract lists them".
  The decided list says: "Nothing else existing changes". S20-GF3 / AC9: the enablement commit "edits no other existing test".
  The approved entries are at function level. For test_s19_live_volume.py they are `::test_r69_no_source_construction_passes_method_version`,
  `::test_r69_review_application_constructs_v1_owners_and_rejects_method_version_fields` and `::test_r86_installed_views_render_a_live_page_assessment`.
  The module docstring is not in the list. The contract lists tests/test_s19_live_semantic.py under "Expected without change".
  "A needed edit of an existing test that is not in this table is a new owner question."
- `git show adf55e63 -- tests/test_s19_live_volume.py` edits only the listed functions, so the module docstring stays as it was.
  The reason is the one the decided list gives for test_s19_r1_proofs.py ("not in the approved edit list").
  These two files are the same case. Editing the file elsewhere does not make the docstring approved.
- Result: the stale docstrings follow from the binding Q8/GF3 limit. They are not a deviation from the spec or the contract.
  The orchestrator could fold them into the existing known-limit line (three files, not one), or the owner could add them to the sign-off edit list.
  Neither of those is a correction that this contract requires.

{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## C8 — claude-2

# C8 vote — claude-2

Vote: NOT REAL
Severity: MINOR (field required; no finding)

Evidence:
- Text exists (my run at head 40e2890d): `git grep -n "W02 is open" -- tests` ->
  tests/test_s19_live_semantic.py:4, tests/test_s19_live_volume.py:3, tests/test_s19_r1_proofs.py:3,
  tests/test_s20_enablement.py:95 (the stale-text regex itself). So the docstrings are stale prose, but no
  requirement asks S20 to change them, and the binding rules forbid it:
- Contract E50 (the stale-text sweep row) scopes the `W02 is open` grep to `docs/`, `src/` and
  `implementation-roadmap/` only; tests/ is outside it. tests/test_s20_enablement.py:93-99 checks exactly that scope.
- S20-Q8: "S20 may edit the six AGENTS.md files and the 21 existing test entries exactly as the contract lists them".
  S20-GF3: the enablement commit "edits no other existing test". The Risk flags table lists test FUNCTIONS
  (e.g. `test_s19_live_volume.py::test_r69_...`, `test_s19_r1_proofs.py::test_r69_semantic_...`), not module docstrings.
  Changing these docstrings would itself break Q8/GF3.
- The hunter's "new evidence" does not distinguish these from the decided known limit. `git show --stat adf55e63` shows
  the enablement commit edited BOTH tests/test_s19_live_volume.py (36 lines) and tests/test_s19_r1_proofs.py (25 lines);
  the decided limit ("module docstring of tests/test_s19_r1_proofs.py still says W02 is open (not in the approved edit
  list)") is the identical situation. test_s19_live_semantic.py was not touched by adf55e63 at all
  (`git log cda051a8..40e2890d -- tests/test_s19_live_semantic.py` lists only 89e554d3, the page-retirement commit).
  These are further instances of an already decided class, not new evidence.
- AC9 itself (compositions select the live-page versions) holds; the cited requirement is about product behaviour, and
  REVIEW.md's doc-drift class names "Docs, ADRs, AGENTS.md or ERD", not test module docstrings.
- If raised at all, it belongs with the decided known limit for the owner at sign-off (Q8), not as a review finding.

{"candidate":"C8","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## C9 — claude-1

# C9 vote — claude-1

Vote: REAL
Severity: MINOR (documentation drift; the same sentence gives the exact paths, so a reader can still reach the screen)

Evidence (own probe: OUT/voter-probes/C9-claude-1/probe.sh, output in output.txt):
```
== doc line
794:Open **Recent X**, `/monitoring/topics` or `/monitoring/topics/cushion` (the [M1 screen](...)). ...
== nav entry
45-      "id": "monitoring",
46-      "href": "/monitoring/topics",
47:      "label_key": "nav.monitoring",
48-      "fallback": "Market monitoring",
== label
435:    'nav.monitoring': 'Market monitoring',
== page title
226:            return self.page('Market monitoring', views.monitoring_shell(...),
== any nav label 'Recent X'
0
```
- The contract row P01 sets "navigation label `nav.monitoring`", and the contract (line 284) requires `docs/user-guide.md` to "state the installed S20 behavior". The bold **Recent X** looks like a UI control to open, but the navigation entry for `/monitoring/topics` is "Market monitoring" (Korean "시장 모니터링"), and so is the page title. No navigation entry is labelled "Recent X". The nearest UI text is the heading "Recent X monitoring topics" (`monitoring.topics.title`), which is not something you open.
- Baseline: `git show cda051a8:docs/user-guide.md` line 794 already said "Open **Recent X**", and the base `nav.monitoring` was already "Market monitoring". The doc error itself is PRE-EXISTING. S20 rewrote this line (diff: added the M1 link and the **Save topic revision** step) and left the wrong label in place, so it is in the scope of the S20 docs requirement.
- Small inaccuracy in the candidate text: `views.monitoring_shell` is a Python view function (src/smi_review/views.py:174), not a catalog key. The page title comes from app.py:226, 'Market monitoring'. This does not change the finding.
- The same wording is also in docs/local-review.md:631 ("**Recent X** opens `/monitoring/topics`"). The fix should change both.

{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C9 — claude-2

# Vote C9 — claude-2

Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour")

Evidence (own probes at review head 40e2890d, read-only git/grep):
- `sed -n 794p docs/user-guide.md` ->
  `Open **Recent X**, `/monitoring/topics` or `/monitoring/topics/cushion` (the [M1 screen](local-review.md#monitoring-workspace-and-the-m1-screen)). Enter the settings and select **Save topic revision**. ...`
  The bold "**Recent X**" is used the same way as the UI control "**Save topic revision**", so it reads as a UI label.
- `sed -n 44,53p src/smi_review/static/client/navigation.json` -> `"id": "monitoring", "href": "/monitoring/topics", "label_key": "nav.monitoring", "fallback": "Market monitoring"`
- `grep -n "nav.monitoring" src/smi_review/static/client/catalogs.mjs` -> `435: 'nav.monitoring': 'Market monitoring',` and `3764: 'nav.monitoring': '시장 모니터링',`
- `src/smi_review/app.py:226: return self.page('Market monitoring', views.monitoring_shell(...))` -> the M1 shell page title is also "Market monitoring".
- `git grep -n "Recent X"` over src/smi_review Python/mjs outside catalogs: only legacy recent_views/app window titles ("Recent X window"); no navigation entry or link named "Recent X". The M1 heading is "Recent X monitoring topics" (monitoring.topics.title), not "Recent X".
- Contract line 284: "`docs/user-guide.md` ... state the installed S20 behavior." Contract P01: navigation label `nav.monitoring`.
- S20 diff (`git diff cda051a8..da3067a4 -- docs/user-guide.md`) rewrote line 794 and kept "Open **Recent X**"; so the drift is inside the S20 change even though the base line had the same wording (base navigation.json fallback was already "Market monitoring"). PRE-EXISTING in origin, re-authored by S20.
- Same wording also exists in docs/local-review.md:631 ("**Recent X** opens `/monitoring/topics`, the [M1 screen]..."), also edited by S20; the fix should cover both.

Impact: a reader looks for a "Recent X" navigation entry that does not exist; the paths given beside it still work, so harm is small.

{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C10 — claude-1

# C10 vote — claude-1
Vote: REAL
Severity: MINOR (documentation drift only; the code follows the contract, and no runtime behaviour is wrong)

Evidence:
- Contract §M1 reasons (S20-contract.md:88): "The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to `recent_x_fixture_unavailable`. Then another code that ends in `not_found` is 404 ... `invalid_` is 400 with reason null ..." AC17 requires docs/local-review.md to "state the installed S20 behavior".
- docs/local-review.md:588 (new S20 "M1 reasons" section) gives only the fallback: "Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null." The MC4 bullet (:570) also does not state the mapping. `git grep recent_x_fixture_unavailable -- docs` finds only the list entry at :586. So for MC4 with an invalid fixture file (an `invalid_recent_x_*` code, not in the listed codes), the doc tells the reader 400 with reason null.
- Code (src/smi_review/monitoring_reads.py:106-110 `_FIXTURE_CODES`, :934-938 `collect`) maps these codes to 503 `configuration_required` with reason `recent_x_fixture_unavailable`, as the contract says.
- Own probe (pure Python, no database; stub owner `poll` raises the owner code, real `MonitoringReads.collect`):
  `UV_PROJECT_ENVIRONMENT=<probe>/.venv uv run --locked python OUT/voter-probes/C10-claude-1/probe.py`
  invalid_recent_x_fixture -> {'status': 503, 'code': 'configuration_required', 'detail': {'reason': 'recent_x_fixture_unavailable'}}
  invalid_recent_x_record -> {'status': 503, 'code': 'configuration_required', 'detail': {'reason': 'recent_x_fixture_unavailable'}}
  invalid_recent_x_source_time -> {'status': 503, 'code': 'configuration_required', 'detail': {'reason': 'recent_x_fixture_unavailable'}}
- Reachable with real input: the documented `--recent-x-fixture` startup with a malformed file, then MC4 (contract E66). The doc and the code differ for this input.
- Why MINOR: the error is in documentation; the API answer is correct and the 503 reason is listed in the doc. A developer who trusts :588 expects the wrong status for MC4 file errors. The fix is one sentence in docs/local-review.md.

{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C10 — claude-2

# Vote C10 (claude-2)

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md "MINOR: ... or doc drift that misstates behaviour")

Evidence:
- Contract §M1 reasons (S20-contract.md:88): "The listed codes map first. MC4 maps `recent_x_route_unavailable`,
  `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to
  `recent_x_fixture_unavailable`. Then another code that ends in `not_found` is 404 ..., another code that starts
  with `invalid_` is 400 with reason null ..."
- docs/local-review.md:588 (added in S20, range cda051a8..da3067a4) keeps only the fallback: "Another owner code that
  ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null.
  Every other failure is 503 `unavailable` with reason null." The MC4 step of the contract is absent; the MC4 bullet
  (:570) and the 503 list (:586) do not say which failures become `recent_x_fixture_unavailable`. `grep -n
  fixture_unavailable docs/*.md` finds only the 503 list line. So the doc tells a reader that a bad fixture (owner code
  `invalid_recent_x_fixture`, `invalid_recent_x_text`, `invalid_recent_x_source_time`, ...) answers 400 null, and
  `recent_x_file_limit` answers 503 `unavailable` null; the 400 list (:585) also names `invalid_recent_x_time` /
  `recent_x_timezone_required`, which MC4 maps to the fixture reason when they come from the file.
- Code: src/smi_review/monitoring_reads.py:106-110 `_FIXTURE_CODES` and `collect()` (:936-938) convert those codes to
  `EvidenceError(FIXTURE_UNAVAILABLE)` -> 503 `configuration_required`, reason `recent_x_fixture_unavailable`.
- Own reproduction (real path: `--recent-x-fixture <file>` then MC4), focused test via the managed wrapper:
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q
   "tests/test_s20_monitoring_commands.py::test_e66_e152_each_refusal_of_the_local_file_is_one_reason"`
  Output: `10 passed, 1 warning in 3.89s` — cases not_json, list, coverage, bytes, records, text, no_zone, time,
  future_capture each assert (503, 'configuration_required', 'recent_x_fixture_unavailable'), not the 400/null the doc
  rule gives.
- Input is real (documented startup with an operator-chosen fixture file). Impact is documentation only; behaviour
  matches the contract, so MINOR.

{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C11 — claude-1

# C11 vote (claude-1)

Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; real doc text in the tree, not synthetic input)

Evidence (own probe: voter-probes/C11-claude-1/probe.sh, run at review head 40e2890d):
```
--- doc
537:... Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`, ...
--- doc MR4 row
530:| `GET /api/v1/monitoring/topics/{topic_key}/captures` (MR4) | One page of retained captures. Query keys `cursor` and `limit` (1–100, default 25). Governed |
--- base has sentence?
0
--- code MR4 data
            data = {'topic_key': topic['topic_key'], 'captures': [capture_data(record) for record in records],
                    'next_cursor': str(following) if following < moment.capture_count(topic) else None}
--- count keys in captures()
0
--- client schema
115:  captures: record({topic_key: DATA, captures: list(CAPTURE), next_cursor: DATA}),
```
- Contract AC2 (S20-contract.md:139): "MR4 `data`: `topic_key`, `captures`, `next_cursor`." No count key. MR3 has `window_count`, MR5 `member_count`, MR7 `assessment_count`.
- The doc table (line 530) itself gives MR4 a `limit` query key, so the plain reading of line 537 includes MR4 and is false for it.
- The sentence is new in the S20 range (absent at base cda051a8), so it is not PRE-EXISTING. Not in S20-decided.md.
- The code and the contract agree; only the doc is wrong. Fix is a doc edit (e.g. "MR3, MR5 and MR7 give their count"). No runtime impact, so MINOR.

{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C11 — claude-2

# C11 vote by claude-2

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md "MINOR: ... doc drift that misstates behaviour")
own_repro: true

Evidence:
- Doc (docs/local-review.md:537, added in the S20 range, commit de40650b): "Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`".
- The same doc table (MR4 row) gives MR4 a limit: "One page of retained captures. Query keys `cursor` and `limit` (1–100, default 25). Governed". So the sentence covers MR4 when read literally.
- Contract AC2 (line 139) fixes the shape: "MR4 `data`: `topic_key`, `captures`, `next_cursor`." No count. AC8 asks for a count only on the capped lists (MR1, MR2, MR8, MR9). So the code is correct and the doc is wrong.
- Probe: voter-probes/C11-claude-2/probe.py (AST scan of the paged reads in src/smi_review/monitoring_reads.py plus the doc text).
  Command: python3 -I .../voter-probes/C11-claude-2/probe.py <tree>
  Output:
    windows ['next_cursor', 'window_count']
    captures ['next_cursor']
    window ['next_cursor']        (member_count comes from window_data, line 340, spread into the reply)
    assessments ['assessment_count', 'next_cursor']
    Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`, so each saved record stays reachable through the pages.
- Client schema (src/smi_review/static/client/monitoring-display.mjs:114): `captures: record({topic_key: DATA, captures: list(CAPTURE), next_cursor: DATA})`. This also has no count.
- So MR3 (window_count), MR5 (member_count) and MR7 (assessment_count) give a count, and MR4 does not.
- Another reading: "list with a limit" means only the capped lists (AC8). With that reading the sentence is true. But the paragraph puts the sentence next to the paged reads, and the table describes MR4 with a `limit` query key, so a developer reads it as a promise of a count for MR4. The impact is documentation only, so the severity is MINOR.

{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

## C12 — claude-1

# C12 vote (claude-1)
Vote: NOT REAL
Severity: MINOR (field required; no wrong result found)

Evidence:
- The fact holds: no M1 route can make `invalid_recent_x_policy`. Its only emitters are store.py:42 (a `source_policy_id` that is not a string) and set_policy store.py:79-81, and no M1 route calls set_policy.
- But the route does what the contract requires. Contract §Errors rule 4 (S20-contract.md:93): "a missing or extra key, or a value of the wrong JSON type, is `invalid_monitoring_request` (MC1: `invalid_monitoring_topic`)". A `source_policy_id` that is not a string is a value of the wrong JSON type, so `invalid_monitoring_topic` is the specified answer. The candidate's suggested fix (leave the type check to the owner) would break this rule.
- The 54-code list (contract :86) names `invalid_recent_x_policy` word for word. M1_REASONS equals that list, with 54 entries.
- E55 asks for "one emitter" for each code. `invalid_recent_x_policy` has one owner emitter (store.py:42, `settings_refusal`), and nothing emits it twice. E55 does not ask for the code to be reachable through an M1 route. The candidate adds that reading, and that reading conflicts with rule 4.
- So the implementation breaks no requirement. What remains is a tension inside the contract: its list holds a code that rule 4 makes unreachable. The lead can raise that as a SPEC CONFLICT or a contract cleanup. It is not an implementation defect, and no user sees a wrong result.
Own probe: voter-probes/C12-claude-1/probe.py
  UV_PROJECT_ENVIRONMENT=<probe dir>/.venv uv run --locked python <probe dir>/probe.py
  7 parser -> ApiFault ('invalid_request',) {'code': 'invalid_request', 'status': 400, ..., 'detail': {'reason': 'invalid_monitoring_topic'}}
  None parser -> ApiFault ... {'reason': 'invalid_monitoring_topic'}
  True parser -> ApiFault ... {'reason': 'invalid_monitoring_topic'}
  ['p'] parser -> ApiFault ... {'reason': 'invalid_monitoring_topic'}
  {'k': 1} parser -> ApiFault ... {'reason': 'invalid_monitoring_topic'}
  'offline-x\x00' parser -> accepted; owner settings_refusal: None
  in M1_REASONS: True 54
  git grep INVALID_RECENT_X_POLICY|invalid_recent_x_policy -- src: only codes.py, store.py:42, store.py:79-81, monitoring_reads.py:72, catalogs.mjs
{"candidate":"C12","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## C12 — claude-2

# Vote C12 (claude-2): NOT REAL
Severity: MINOR (field required; no wrong result found)

Evidence:
- I confirm the facts: no M1 route can emit `invalid_recent_x_policy`. But the contract requires exactly this behaviour, so the code does not differ from the contract.
- Contract, Request rules, item 4 (S20-contract.md:93): "Payload shape: a missing or extra key, or a value of the wrong JSON type, is `invalid_monitoring_request` (MC1: `invalid_monitoring_topic`)." A non-string `source_policy_id` is a wrong JSON type, so `invalid_monitoring_topic` is the required reason. The parser's `_exact(payload, SETTING_TYPES, 'invalid_monitoring_topic')` does this.
- Contract S20-contract.md:86 lists `invalid_recent_x_policy` by name among the 20 `invalid_request` reasons. `INVALID_REASONS` in monitoring_reads.py:68-75 copies that list. It is a closed list of the reasons M1 is allowed to give, so it is an upper bound. A listed code that M1 never gives does not make any response wrong.
- E55 "one emitter": the code has exactly one emitter, `settings_refusal` at src/smi_monitoring/recent/store.py:42, and `RecentMonitoring.configure` calls it (store.py:126). E124 uses "emitter" in the same sense, as the place in the code that raises the reason. E55 does not say "reachable from an M1 route". So the row is met as written.
- At most this is contract tidiness: the list could drop a code that the contract's own rule 4 makes unreachable. That is a change to the contract text, not a fault in the product.
- Own reproduction (no database): OUT/voter-probes/C12-claude-2/probe.py, run as
  `UV_PROJECT_ENVIRONMENT=<probe>/.venv uv run --locked python <probe>/probe.py`
```
in M1_REASONS: True count 54
   owner settings_refusal: None            <- 'offline-x' accepted by the parser
5 parser -> ApiFault {'code': 'invalid_request', 'status': 400, 'retry_kind': 'new-human-request', 'detail': {'reason': 'invalid_monitoring_topic'}}
   owner settings_refusal: invalid_recent_x_policy
None parser -> ApiFault {... 'detail': {'reason': 'invalid_monitoring_topic'}}
['x'] parser -> ApiFault {... 'detail': {'reason': 'invalid_monitoring_topic'}}
True parser -> ApiFault {... 'detail': {'reason': 'invalid_monitoring_topic'}}
```
  So the parser returns `invalid_monitoring_topic` for a wrong type, which item 4 requires.
- `git grep invalid_recent_x_policy -- src` finds only store.py:42, store.py:79-81 (`set_policy`, which no M1 route calls), the INVALID_REASONS entry and the catalog keys. This agrees with the hunter.

{"candidate":"C12","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}


```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
