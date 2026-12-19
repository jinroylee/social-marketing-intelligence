# S16 round 3 — Claude voter votes
Two fresh blind voters per candidate (claude-1, claude-2), each started as an independent subagent with the candidate text from `vote-inputs/Cn.md` (no proposed severity, no hunter severity notes), the staged inputs and `.scratch/pilot-roadmap/harness/templates/voter.md` as brief. Each voter's own file is in `votes/Cn-claude-k.md`; their text follows verbatim.

---

## C1 — claude-1

# Vote C1 (voter claude-1)

Vote: REAL. Severity: MAJOR (the C3 correction is PARTIAL; REVIEW.md partial-correction rule applies). own_repro=true.

Evidence:
- Binding: S16-r2-accepted.md C3 scope "an edit made after a save was sent, while it is in flight, uncertain, or between its
  accepted/duplicate receipt and the first DR1 read applied after that receipt. A DR1 read never replaces such an edit, whether it
  is the read after the receipt or a timer, focus or shared read" and "R7 sets base_version to the receipt version"; contract
  line 122 (R7): "an edit made during the command stays".
- Cause at head 4fc773fc: `send()` (schedule-form.mjs:128) sets edited_since_send=false for any new command; `apply()` (:139)
  accepts a read with version >= stored.version (stored is still v1 after the receipt), ends the fact (:144) and resets
  base_version to the read version (:152). discovery.mjs:331 leaves the buttons enabled while the post-receipt read is pending
  (waiting is null for that read), so instance A is reachable from the UI; B needs a timer/focus read served before the commit.
- Own probe: node scratch-vote-C1-claude-1/probe.mjs (stored v1 cap 50; full output in probe.out):
  --- A tick
    accepted              {"cap":55,"dirty":true,"base":2,"stored":1,"ess":false} read:1
    edit                  {"cap":50,"dirty":false,"base":2,"stored":1,"ess":true}
    tick                  {"cap":50,"dirty":false,"base":2,"stored":1,"ess":false} command:r2
    loaded seq1 v2 cap55  {"cap":55,"dirty":false,"base":2,"stored":2,"ess":false}
  --- A activate: same final cap 55, and the activate body carries head1 (stale expected_head)
  --- B accepted
    accepted              {"cap":50,"dirty":false,"base":2,"stored":1,"ess":true} read:2
    loaded seq1 v1 cap50  {"cap":50,"dirty":false,"base":1,"stored":1,"ess":null}
    save                  {"cap":50,"dirty":false,"base":1,"stored":1,"ess":false} command:r2 head1
  --- B then post-receipt read
    loaded seq2 v2 cap55  {"cap":55,"dirty":false,"base":2,"stored":2,"ess":null}
- So the edit made after the send (50) is replaced by the post-receipt read (55), and in B base_version regresses 2 -> 1 against
  "R7 sets base_version to the receipt version". Inputs are real event orders (UI clicks; concurrent reads on a threaded server),
  not synthetic. Instance A's literal wording fits the binding scope exactly; B is arguable on "first read applied after the
  receipt" but the stale v1 read is older than the receipt, and the base regression is a direct contract miss.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C1 — claude-2

# Vote C1 — claude-2

Vote: REAL
Severity: MAJOR (PARTIAL of accepted MAJOR S16-R2-C3; real input; REVIEW.md "Severity of a partial correction")
own_repro: true

Evidence (own probe: scratch-vote-C1-claude-2/probe.mjs, output in probe.out; real reducer at product head 4fc773fc):
- Binding: S16-r2-accepted.md C3: scope includes an edit made "between its `accepted` or `duplicate` receipt and the first DR1 read
  applied after that receipt"; "A DR1 read never replaces such an edit, whether it is the read after the receipt or ..."; "R7 sets
  `base_version` to the receipt version". Contract AC11 R7: "an edit made during the command stays".
- Instance A (edit after receipt, then tick before the receipt read; same for activate/deactivate/save):
  accepted v2                      {"cap":55,"dirty":true,"base":2,"stored_v":1,"in_flight":null,"ess":false} ["read:1"]
  edit back to 50 (after receipt)  {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"ess":true} []
  tick r2                          {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":"r2","ess":false} ["command:r2"]
  receipt read seq1 v2 cap55       {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":"r2","ess":false} []
  -> the 50 is replaced by 55 and the form is clean. Cause: send() sets edited_since_send=false (schedule-form.mjs:128), then apply()
  takes the `unchanged` branch (edited 50 == old stored 50). Reachable from the UI: discovery.mjs:331 `busy` excludes the receipt read
  (startRead purpose null leaves `waiting` null), so the command buttons are enabled.
- Instance B (stale timer read served before commit, delivered after the receipt; accepted and duplicate alike):
  accepted v2                      {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"ess":true} ["read:2"]
  timer read seq1 v1 cap50         {"cap":50,"dirty":false,"base":1,"stored_v":1,"in_flight":null,"ess":null} []
  receipt read seq2 v2 cap55       {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":null,"ess":null} []
  -> base_version regresses 2 -> 1 (against "R7 sets base_version to the receipt version"), the fact ends, and the receipt read
  replaces the in-flight edit. apply() (:139) never compares the read version with the receipt version. Timing-dependent but real
  (ThreadingHTTPServer; reads numbered at start, delivered on arrival).
- Control (same as B, reads in order): final {"cap":50,"dirty":true,"base":2,"stored_v":2} — the fix works only on the narrow path.
Note: instance A is user-driven (no server race), so it alone carries MAJOR on real input.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 — claude-1

# Vote C2 (voter claude-1)

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- Code at 4fc773fc: freshness `show` (discovery.mjs:652) calls `adopt(seq, read)`; `adopt` (:124) is true for every newer read with `read.version >= schedule.version`, so an unchanged DR1 body is adopted; `renderSchedule` (:182) always calls `renderForm`, whose `p.fill(...)` -> `replaceChildren` (:94-95) builds every control again. The `formChanged` guard (:153-156, "the typed text and the caret stay") is applied only in `dispatch`, not on this path. discovery.mjs has no focus, selection or composition handling to restore the control.
- Own probe (variant of the hunter's, real mountDiscovery/createFreshness/createApi, KO, default 15 s interval, server document unchanged): scratch-vote-C2-claude-1/probe.mjs
  ```
  clean form, after 1 revalidation: allowance input found = true  same element = false  DR1 reads = 2
  after typing: same element = true  edited query = "선크림 리뷰 ㅊ"  DR1 reads = 2
  after revalidation: DR1 reads = 3  same element = false  old element still in the tree = false  query inputs in the tree = 1  new value = "선크림 리뷰 ㅊ"
  edit on the new element: same element = true
  after a focus revalidation: DR1 reads = 4  same element = false  value = "선크림 리뷰 추"  dirty edited = "선크림 리뷰 추"
  ```
  The hunter's probe (scratch-L2/p3-revalidation-rebuilds-input.mjs) gives its stated output verbatim.
- Effect in a browser: removing the focused element moves focus to the body (HTML focus fix-up), and an open IME composition ends with the node. So every 15 s (default `revalidation_interval_seconds = 15`, api/contracts.py:47) and on each window focus, the field the operator types in loses focus; the next keystrokes reach no field. The reducer value stays, but the operator's continuing input is not kept. The browser part is inferred from standard DOM behaviour, not observed.
- Requirement: spec §Failure and recovery "Stale edits conflict and preserve input"; AC11 (edits stay across timer/focus reads, R1/R8); the module's own stated rule at discovery.mjs:153 (edit keeps typed text and caret); client AGENTS.md S15 precedent (composer text, caret, IME composition stay across reads). The contract does not name focus or caret for D1 explicitly, but a control that is replaced on a routine read during typing defeats "preserve input" on the default path.
- Real, not synthetic: default settings, unchanged server document, ordinary typing (including Korean IME). Not an acceptance-criterion failure and no data loss in stored state, so MAJOR rather than BLOCKER.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 — claude-2

# Vote C2 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Code (tree 0b1e4925): freshness `show` (discovery.mjs:652) calls `adopt(seq, read)`, which is true for every newer read whose version is >= the shown one (:124), also for an unchanged body; `renderSchedule` then calls `renderForm` unconditionally (:182-184), and `renderForm` makes new input/select/textarea elements and `p.fill(...)` -> `node.replaceChildren` (:323, :95). Only the `dispatch` edit path keeps the elements (`formChanged` guard, :153-156, whose own docstring states the intent "the typed text and the caret stay").
- Own probe: node OUT/scratch-vote-C2-claude-2/probe.mjs (real mountDiscovery, createFreshness, createApi; tests/client/dom.mjs stub; EN; unchanged DR1 body; 15 s interval):
  clean form, revalidation 1: DR1 reads = 2 | daily_allowance same element = false | query same element = false
  after edit (control): same element = true | dirty edited = 7
  after 2nd keystroke: same element = true | edited = 75
  dirty form, revalidation 2: DR1 reads = 3 | same element = false | old element attached = false | new value = "75" | edited kept = 75
- The hunter probe scratch-L2/p3-revalidation-rebuilds-input.mjs also reproduces verbatim (same element = false, value kept).
- Reachable on the real path: the default timer revalidation (every 15 s) while the operator types; no synthetic input.
- Consequence in a browser: removing the focused element runs the DOM focus fixup (focus goes to the body), so the next keystrokes until the operator clicks again go nowhere, and an open IME composition (KO) is ended. This is inferred from the replaced node; the test DOM stub has no focus model, so I did not observe it.

Why MINOR, not MAJOR: the binding sentences (spec §Failure "preserve input"; AC11 R1/R7 "edits stay") cover the form values, and the values stay (edited kept = 75, new value "75"). Caret, focus and IME continuity are stated only in the module's own docstring (:153) and the S15 composer precedent, not in the S16 contract; the loss is inferred, not observed. It is still a real difference from the documented intent of the module on a frequent real path, so REAL.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-1

# Vote C3 — claude-1

Vote: REAL
Severity: MINOR (synthetic input only)
own_repro: true

Evidence:
- Code at head: `worker.py:76` stops only on `allowance is None or allowance['remaining'] == 0`. `allowance.py:118-143` (head) gives `remaining = unreadable()` (a dict) when the no-day-row fallback has a cap outside 1-100,000 or an unreadable `accounting_timezone`. A dict is never `== 0`, so the gate passes. At b1220cd7 a cap <= 0 gave `remaining == 0` (gate stops) and a bad zone raised in `ZoneInfo(...)` before any POST. worker.py is unchanged in the range, so this is a behaviour change from the allowance.py edit.
- After the POST, `admit` with no day row calls `configure_day` with the same document: a cap <= 0 violates the schema CHECK, a bad zone raises in `ZoneInfo`. So the paid POST is made and its records are then refused, against docs/tasks.md:584 ("no HTTP and no cost commitment for that request") and the fail-closed intent of rule S16-R1-C6 (unreadable cap = unreadable state for commands).
- Own probe: scratch-vote-C3-claude-1/test_c3_vote.py, managed run review-20261220051519-69037 (source 0b1e4925), verbatim:
  ```
  VOTE-C3 rows of scheduled_post_days after save: 1
  VOTE-C3 no day row, cap 0: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, cap -5: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, cap "50": remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, zone Mars/Base: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 day row with cap 0 refused by schema: CheckViolation new row for relation "scheduled_post_days" violates check constraint "scheduled_post_days_allowance_limit_check"
  1 passed, 4 warnings in 1.24s
  ```
  (`gate_stops` is the verbatim worker.py:76 condition over the head `read(..., connection=c)`.)
- Reachability: synthetic only. Save, activation and tick all call `configure_day` (schedules/__init__.py:259, 365, 486), so a day row exists in normal use (first output line), and the save/tick refuse an out-of-range cap. To reach the fallback you must delete the day row and hand-edit the stored document or zone. Per REVIEW.md this caps it at MINOR.

jsonl: {"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-2

# Vote C3 — claude-2

Vote: REAL
Severity: MINOR (synthetic only: needs a hand-deleted `scheduled_post_days` row plus a tampered cap or zone)
own_repro: true

Evidence
- `src/smi_tasks/worker.py:76` stops a new scheduled live POST only on `allowance is None or allowance['remaining'] == 0`. At head `allowance.py:141` gives `remaining = unreadable()` (a dict) whenever the fallback limit is not an int, and `:118-122` gives an unreadable limit for an unreadable zone. A dict never equals 0, so the gate passes and the paid POST proceeds.
- Base b1220cd7: fallback cap 0/-5 gave `remaining == 0` (gate stops); unreadable zone raised in `ZoneInfo(...)` (task fails, no POST). Head is fail-open on the same input. (Base also let cap 100001 through, so that sub-case is not a regression.)
- Contract rule S16-R1-C6 / AC14 make an out-of-range cap and an unreadable zone "unreadable state" that save, activation and tick refuse; `docs/tasks.md:584` makes the worker reopen the allowance before every new scheduled POST. Passing an unreadable allowance as "not exhausted" is outside that intent.
- Reachability: with a day row present the gate reads the column `allowance_limit integer NOT NULL CHECK (allowance_limit > 0)` (schema.sql:50), always an int; my control shows it. save/tick always write the day row via `configure_day`, and no code deletes day rows (`git grep scheduled_post_days -- src`). So only tampered/legacy data reaches the fallback: synthetic.

Own reproduction: scratch-vote-C3-claude-2/test_vote_c3_probe.py, managed run review-20261220051626-70692 (source_sha 0b1e4925):
```
VOTE-C3 control (day row from save): limit=50 remaining=50 gate_stops=False
VOTE-C3 no day row, cap 0: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, cap 100001: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, cap "50": remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, zone Mars/Base: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
1 passed, 3 warnings in 1.24s
```
(gate_stops is the literal predicate of worker.py:76.)

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-1

# C4 vote — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract "D1 request errors": "The checks run in this order and only the first failure is returned ... 8. DC1 `timezone`: `invalid_keyword_schedule_timezone`. 9. Then the owner order of AC4." AC4: "After the request errors of the definitions, ... check, in this order: authority; the saved request; ...". The "Accounting time zones" definition makes membership the DC1 timezone rule ("`save_settings` (DC1) at version 0 accepts only a member"; the only exception is a zone equal to the stored one).
- Code at product head 4fc773fc: step 8 in `src/smi_review/schedule_reads.py:160-161` checks only `readable_zone(...)` (ZoneInfo loads). Membership (`ACCOUNTING_TIMEZONE_SET`) is checked in `src/smi_tasks/schedules/__init__.py:310-312`, after `require_schedule_operator` (:287) and the saved-request lookup (:300-305). The docstring at :285 states this order ("authority, the saved request, the timezone"), which is not the contract order.
- Own probe (scratch-vote-C4-claude-1/probe.py, default reviewer without the operator role, db=None, macOS host):
  'Factory'     member=False -> owner HTTP 503 schedule_operator_authority_required
  'posixrules'  member=False -> parser HTTP 400 invalid_keyword_schedule_timezone
  'utc'         member=False -> owner HTTP 503 schedule_operator_authority_required
  'asia/seoul'  member=False -> owner HTTP 503 schedule_operator_authority_required
  'Mars/Base'   member=False -> parser HTTP 400 invalid_keyword_schedule_timezone
  'UTC'         member=True  -> owner HTTP 503 schedule_operator_authority_required
  So a non-member that ZoneInfo loads gets 503 instead of the step-8 400. On Linux, `ZoneInfo('utc')` fails, so the same body gets 400 there: the first code depends on the platform (S16-G5 "same on every platform").
- Reused request ID: by code reading (:300-305 before :310), a non-member zone with a reused ID gives 409 `schedule_request_conflict`; I rely on the hunter's DB probe for the literal output (not rerun).
- Why MINOR: the request is refused in every order and nothing is written; only the first refusal code differs, for a non-operator or a reused ID with a hand-made body (the client select offers only members). The accepted set itself is closed and platform-independent (the owner membership check runs before any write for an operator). Note: the stored-zone exception needs stored state, but the owner could read it before authority; it does not make the step-8 order unimplementable.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-2

# Vote C4 — claude-2

Vote: PRODUCT DECISION
Severity (if ruled real): MINOR
own_repro: true

Evidence:
- Code at 4fc773fc: parser step 8 (`src/smi_review/schedule_reads.py:160`) refuses only names `ZoneInfo` cannot load; membership in `ACCOUNTING_TIMEZONES` is checked in `_command` (`src/smi_tasks/schedules/__init__.py:310-312`) after `require_schedule_operator` (:287) and the saved-request lookup (:300-305). Docstring :285 states this order on purpose.
- Own probe (copy of scratch-L4/probe_tz_owner_order.py plus a membership print, in scratch-vote-C4-claude-2/, db=None, macOS):
  'Factory'     -> HTTP 503 reason schedule_operator_authority_required
  'utc'         -> HTTP 503 reason schedule_operator_authority_required
  'asia/seoul'  -> HTTP 503 reason schedule_operator_authority_required
  'Mars/Base'   -> HTTP 400 reason invalid_keyword_schedule_timezone (parser)
  platform darwin members 597
  'Factory' member=False readable_zone=True; 'utc' member=False readable_zone=True; 'asia/seoul' member=False readable_zone=True
  I did not rerun the DB probe for the reused-request-ID case; the code path (saved lookup before the membership test) confirms it.
- So the described behaviour is accurate. But the contract cannot be met literally:
  - "D1 request errors" puts step 8 (DC1 `timezone`) before step 9 (owner order: authority, then the saved request).
  - The same contract (Accounting time zones, S16-G5) says "A DC1 whose `timezone` equals the stored accounting timezone is accepted also when the stored name is not a member". So the membership refusal depends on stored state.
  - AC4 says the owner takes the lock and checks "authority; the saved request; ..." in that order. To read the stored zone before authority, the code would have to break that order.
  - For an operator with a fresh request ID, the result is the same on every platform (E103 holds: `utc`, `asia/seoul`, `Factory` -> 400; the accepted set is the exact 597). Only the first code of a request that fails two checks changes (503/409 instead of 400). No write happens in either case.
- Reading A: step 8 includes the exact membership test, which comes before authority and the saved request. This needs a read of the stored zone before authority, or a narrower stored-zone exception. Under this reading, C4 is REAL MINOR.
- Reading B: step 8 is the stateless check (the zone loads). Membership depends on state through the contract's own exception, so it belongs to the owner rules after authority and the saved request. Under this reading, the code is correct. The macOS/Linux difference affects only the code of a request that is already refused.
- The spec and the constraints do not choose between A and B (S16-G2 lists only the validation order, not where authority goes), so a product decision is needed.

{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C5 — claude-1

# Vote C5 — claude-1

Vote: NOT REAL
Severity: MINOR (if the lead overrules me, it can be no higher: it is a wording issue in docs, not a misstatement of behaviour)

Evidence (probe at tree 0b1e4925, product head 4fc773fc; literal output in scratch-vote-C5-claude-1/probe.txt):
- REVIEW.md counts doc drift only when the doc "state[s] behaviour the code no longer has". None of the three lines does that.
- tasks.md:398 "must explicitly select live execution and save its exact route authority, as a later section describes".
  This is what DC2 does. `change_activation` docstring (src/smi_tasks/schedules/__init__.py:273): "DC2: save the current
  document again with the live route authority". Lines 333-340: `route_authority = self._live_authority()`, then
  `_insert(... route_authority ...)` writes a new version. The operator selects live explicitly (DC2 `live` with a
  confirmation), and that command saves the route authority. The sentence does not say that the DC1 settings save
  selects the mode. The "later section" it points to (tasks.md:603) says that DC2 records the activation and that DC1
  never changes the mode. The trusted Python `configure(..., live=True)` (line 217, unchanged per the contract) also
  still selects live and saves the authority in one call. So the sentence is true for both paths.
- tasks.md:394 "The HTTP schedule views and task views render them ...". "Them" means the daily_allowance and the
  task counts. The D1 screen at `/schedules` is still an HTTP view of the schedule, and it renders the allowance
  (discovery.mjs:182 `renderAllowance();`, :434). "Views" is a generic noun here, not the module name `schedule_views.py`.
  The behaviour it describes (bounded limits and honest outcomes, with no promised fill) is unchanged.
- user-guide.md:730 "schedule configuration is protected by `expected_version` and has no `request_id` parameter".
  It comes right after the Python `schedules.configure(..., expected_version=0)` example and before "Later, use
  `schedules.read(human)["version"]`". It describes that Python call, which has no request_id (line 217). The contract
  says "The owner `configure` does not change". The candidate concedes that the line is true for this example. The
  D1 save request_id is documented in docs/local-review.md, the doc that AC16 names for DC1.
- None of the lines contains an AC16 removed phrase, and E34/E37 do not list them.

The candidate shows wording that predates S16. It does not show a doc that misstates what the code does now.

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-2

# Vote C5 — claude-2

Vote: NOT REAL
Severity: MINOR (would be at most doc-drift MINOR if accepted; I find no misstatement)

Evidence (own probes at tree 0b1e4925 / product 4fc773fc):
- tasks.md:394 "The HTTP schedule views and task views render them together with independent hard limits and honest outcomes with fewer records."
  The D1 screen is still an HTTP-served schedule view at `/schedules` and renders exactly this. `src/smi_review/static/client/discovery.mjs:434-446`
  `renderAllowance()` shows `schedule.allowance` fields plus `discovery.allowance.notThroughput`, `.fewerRecords`, `.independent`;
  DR1 also carries `route_basis.limits`. The sentence does not name `schedule_views.py` or any retired route; it stays true.
- tasks.md:398 "The operator must explicitly select live execution and save its exact route authority, as a later section describes."
  This matches DC2: the operator selects the confirmation and Activate live, and the owner saves a new version with the
  live route authority. The owner docstring at `src/smi_tasks/schedules/__init__.py:272-273` says
  "DC2: save the current document again with the live route authority". Contract AC4 uses the same word: "DC2 `live` saves the
  current document with the live route authority". The "later section" it points to (tasks.md:603) now describes DC2 and says
  "A settings save (DC1, save_settings) never changes the mode". Nothing claims that the settings save selects live.
- user-guide.md:730 "schedule configuration is protected by `expected_version` and has no `request_id` parameter".
  It follows the trusted Python `schedules.configure(...)` example, and `configure` still has no `request_id`:
  `src/smi_tasks/schedules/__init__.py:217 def configure(self, document, actor, *, expected_version: int, live: bool = False)`.
  Contract: "The owner `configure` does not change". The same section, line 710, describes the D1 steps separately.
  The sentence is accurate for the API it documents.
- AC16 / E34 / E37 list the stale phrases to change: tasks.md 396 and 603, and user-guide 82, 710 and 732. The diff b1220cd7..4fc773fc
  changed all of them. Lines 394, 398 and 730 are not in those lists, and they do not state behaviour that the code no longer has (REVIEW.md:18).
- At most, the wording at 398 ("select ... and save") could be clearer. That is a style issue, not drift that misstates behaviour.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-1

# Vote C6 — claude-1

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- Requirement: contract AC13 parity P23: "DR2 detail with each document and authority value as a labelled field" (only raw JSON and versions >20 are recorded drops). docs/data-model.md:1581: `supplementation_policy` "is part of ... the recorded schedule route authority".
- Producer (head 4fc773fc): `OfflineRoute.discovery_authority()` adds `supplementation_policy` when `[offline.supplementation]` is set (src/smi_tasks/contracts.py:39-40); settings.py:339 passes the policy; schedules/__init__.py:238,348 record this authority on DC2 `live`. `[offline.supplementation]` is a documented pilot option (docs/development.md:345), so the input is real, not synthetic.
- Consumer: `ROUTE_AUTHORITY` in catalogs.mjs:6015 has no `supplementation_policy`; `case 'record'` (catalogs.mjs:4537-4541) keeps only schema keys, with no unknown marker.
- Own probe 1 (scratch-vote-C6-claude-1/probe.mjs, `discoveryDisplay` with the real schemas, authority with and without the key):
    DR2 identical text with and without supplementation_policy: true
    DR1 current identical text with and without supplementation_policy: true
- Own probe 2 (Python, real OfflineRoute with SupplementationPolicy(), hunter's live manifest, no DB):
    ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
    True
- So a live version pinned with a supplementation policy shows in DR2 and DR1 exactly as one without it; the retired page showed it (raw JSON). That is a silent drop not recorded in P23.
- Severity: wrong result on a reachable, documented configuration that P23 covers -> MAJOR (REVIEW.md scale). The `discovery_policy` instance alone is synthetic (settings never sets it) and would be MINOR at most.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C6 — claude-2

# Vote C6 — claude-2

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence (head 0b1e4925, product 4fc773fc):
- Producer: `OfflineRoute.discovery_authority()` (src/smi_tasks/contracts.py:48-53) spreads `discovery_configuration`, which adds
  `supplementation_policy` when `self.supplementation` is set (:38-39). `settings.py:331-339` builds that from the documented
  `[offline.supplementation]` table (docs/development.md:342,345); DC2 `live` records it (schedules/__init__.py:238,348). Real input.
- Display: `ROUTE_AUTHORITY` (catalogs.mjs:6015-6017) has no `supplementation_policy` key; `createDisplay` `case 'record'`
  (catalogs.mjs:4537-4541) keeps only schema keys, so the extra key vanishes with no unknown/unreadable marker.
  `renderDetail` (discovery.mjs:537-538) shows DR2 `route_authority` only through this schema; DR1 `current.route_authority` likewise.
- Requirement: contract AC13 P23 "DR2 detail with each document and authority value as a labelled field"; the recorded drops
  for P23 are only the raw JSON block and versions older than 20. docs/data-model.md:1581 says the supplementation policy is
  "part of ... the recorded schedule route authority". The retired page showed it (whole JSON).
- My probe (scratch-vote-C6-claude-2/producer.py with the real owner class, then display.mjs on its JSON output):
  ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
  DR2 | text: Route: Live TikTok keyword search; Route version: live-v1; Manifest hash: 48575b5d...; Manifest path: .../manifest.json; Hard limits: (Maximum requests: 10; Maximum pages: 10; Maximum records: 10; Maximum bytes: 1048576); Capability pin: (Registry version: source-capabilities-v1; Route: Live TikTok keyword search; Entry digest: b616c9b3...); Input identity: (Response SHA-256: None; Provider: brightdata; Format version: tiktok-posts-2026-10-23)
  DR2 | supplementation shown: false
  DR1 current | supplementation shown: false
- Severity: a wrong (incomplete) result on a reachable, documented configuration (live activation with [offline.supplementation])
  that the contract's P23 row covers -> MAJOR per REVIEW.md. Impact is display-only (no wrong command or data); a reader who
  weighs that should not go above MAJOR. The `discovery_policy` instance is synthetic (settings.py:339 never sets it) -> MINOR at most.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C7 — claude-1

# Vote C7 — claude-1

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md:31)
own_repro: true

Evidence:
- Own run at tree 0b1e4925 (venv in my scratch dir, nothing written in the tree):
  `UV_PROJECT_ENVIRONMENT=<scratch>/venv uv run --locked --offline python probe_live_authority.py live-manifest-noprocess.json`
  ```
  scheduled_live_authority -> None
  submit_scheduled policy gate passes -> False
  ```
- Reachable on a real operator path, not only via the probe:
  - `OfflineRoute.snapshot` (contracts.py:99-111) accepts a live manifest with `can_process: false` (it checks only that it is a bool).
  - DC2 `live` -> `ScheduledDiscovery._live_authority` (schedules/__init__.py:342-351) -> `route.discovery_authority()` records it; it has no policy gate.
  - DR1 `_live_authority` (schedule_reads.py:255-262) -> `scheduled_live_authority` -> only `_scheduled_route` -> None -> `{state: current, reason: null}`.
  - Each tick: `submit_scheduled` (store.py:290-292) raises `source_policy_disallows_discovery`; tick (schedules/__init__.py:513-517) records the occurrence `refused` with that code.
- The texts that are wrong:
  - store.py:229 docstring: "None when the next tick admits it, else its refusal code". The next tick does not admit it.
  - schedule_reads.py:256 docstring also says "`out_of_date` (with the refusal code of the next tick)" (same drift).
  - Contract E42: "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day". Not equal here.
- Why MINOR and not MAJOR: the contract's own definition "Live authority state" (S16-G7) says None "when the recorded authority equals the authority that `submit_scheduled` builds now" and lists the codes (`live_discovery_disabled`, `offline_task_route_unconfigured`, `live_schedule_route_configuration_changed`, route snapshot codes). `source_policy_disallows_discovery` is not in it. So the DR1 value matches the definition; only the docstrings and E42 overclaim. The refusal is still visible in DR1 `occurrences[].reason`.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-2

# Vote C7 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `src/smi_tasks/store.py:229` docstring: "None when the next tick admits it, else its refusal code". The body runs only `_scheduled_route(route_authority, True)`; `submit_scheduled` then applies the policy gate at `store.py:289-291` (`source_policy_disallows_discovery`), which `scheduled_live_authority` never checks. DR1 `_live_authority` (`src/smi_review/schedule_reads.py:261-262`, docstring "with the refusal code of the next tick") maps None to `current`.
- Reachable without synthetic data: `OfflineRoute.snapshot()` (`contracts.py:86+`) accepts a live manifest whose `policy.can_process` is boolean `false`, and DC2 `live` (`schedules/__init__.py:333-351`, `_live_authority`) records it with no policy check.
- Own end-to-end probe at the review head through the owner APIs and the managed review database (`scratch-vote-C7-claude-2/test_c7_vote.py`; `dbtest_lock.sh --managed review`, run review-20261220051929-75537): live manifest with `can_process: false`, `save_settings`, DC2 live, then `scheduled_live_authority` and the owner tick:
  ```
  DC2 live -> {'status': 'activated', 'version': 2, 'mode': 'live'}
  scheduled_live_authority -> None
  tick occurrences -> [('refused', 'source_policy_disallows_discovery')]
  scheduled_live_authority after tick -> None
  ```
  So DR1 shows `live_authority {state: current, reason: null}` while each tick refuses each occurrence.
- Requirement: contract E42 requires "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day". The contract definition "Live authority state" (line 21) is narrower: it compares the recorded authority and lists only the codes `live_discovery_disabled`, `offline_task_route_unconfigured`, `live_schedule_route_configuration_changed` or a route snapshot code. The code matches that definition. The docstring at store.py:229 (and the DR1 docstring) and E42 claim more than the code does. That is doc/contract drift.
- Severity MINOR: this is a wrong docstring and an E42 overclaim. The operator still sees the refusal reason on each occurrence row. The trigger is an operator manifest that disallows processing. No data is damaged and no wrong admission happens.
- Small related drift (not part of this claim): contract line 328 says `submit_scheduled` calls `scheduled_live_authority`. It calls `_scheduled_route`.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 — claude-1

# Vote C8 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract definitions (S16-contract.md:19): "Keyword limit: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client." DR1 carries `keyword_limit` (contract line 59).
- My probe at product head 4fc773fc (saved in scratch-vote-C8-claude-1/probe.txt):
  src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(t => t.t('discovery.form.addKeyword'), 'addKeyword', ...
  src/smi_review/static/client/discovery.mjs:437:    const allowance = at(D.schedule, schedule, 'defaults', 'daily_allowance'), limit = at(D.schedule, schedule, 'keyword_limit');
  src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  src/smi_tasks/schedules/__init__.py:29:KEYWORD_LIMIT = 10
  src/smi_review/schedule_reads.py:231: 'keyword_limit': KEYWORD_LIMIT
- So the client reads DR1 `keyword_limit` only for the allowance note; the add-control gate (render) and the `addKeyword` reducer guard use a copied literal 10. The contract's stated single source of truth does not hold for the client gate.
- Both files are new in the range (schedule-form.mjs absent at b1220cd7), so not PRE-EXISTING.
- Observable behaviour today is identical, because the owner constant is 10. A difference appears only if KEYWORD_LIMIT changes, which no file or documented user path produces now: synthetic per REVIEW.md 4.3, so MINOR at most. It is contract drift (copied literal), not a wrong result for any current input.

jsonl: {"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 — claude-2

# C8 vote — claude-2

Vote: REAL
Severity: MINOR (synthetic: no observable difference while `KEYWORD_LIMIT` is 10; it shows only if the owner constant changes)
own_repro: true

Evidence:
- Contract, definitions (S16-contract.md:19): "**Keyword limit**: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client."
- The server side follows it: `schedule_reads.py:156` uses `KEYWORD_LIMIT` and `:231` sends `'keyword_limit': KEYWORD_LIMIT` in DR1.
- The client reads DR1 `keyword_limit` only for the allowance note text; the add control and the reducer guard use a copied literal 10. Own probe (scratch-vote-C8-claude-2/grep.txt):
  ```
  $ git grep -n "keyword_limit\|keywordLimit\|length < 10" 4fc773fc -- src/smi_review/static/client/discovery.mjs src/smi_review/static/client/schedule-form.mjs
  4fc773fc:src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(t => t.t('discovery.form.addKeyword'), 'addKeyword', ...
  4fc773fc:src/smi_review/static/client/discovery.mjs:437:    const allowance = at(D.schedule, schedule, 'defaults', 'daily_allowance'), limit = at(D.schedule, schedule, 'keyword_limit');
  4fc773fc:src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  ```
- Not pre-existing: `schedule-form.mjs` does not exist at baseline b1220cd7 (`fatal: path ... exists on disk, but not in 'b1220cd7...'`); it was added in 65ba6282 within the range.
- Not in S16-decided.md, known issues or r1/r2 accepted lists.
- Why MINOR: AC6 ("the client shows no add control at 10 rows and sends no eleventh keyword") holds today because both values are 10, so no user-visible wrong result exists on any real input. The deviation is a contract/registry drift (a second source of truth for the limit) that becomes a wrong result only if the owner constant changes. REVIEW.md: a finding that reproduces only on synthetic input is MINOR at most.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 — claude-1

# C9 vote (voter claude-1)

Vote: NOT REAL
Severity: MINOR (if counted at all; no behaviour differs from a reachable requirement)

Evidence:
- The candidate reads E24 "control 5,000 ... the controls read" as "a document field nested 5,000 deep reads as its value". No depth bound can give that result: every document field has an owner rule that refuses a nested list (AC14: "each field of it that `_validate` refuses" reads as the D1 unreadable value). `document_view` (src/smi_tasks/schedules/__init__.py:131-139) also makes a document with an extra key unreadable as a whole.
- Own probe: scratch-vote-C9-claude-1/probe_c9.py. It runs `document_view(stored.bounded_loads(...))` with the real bound and with the bound removed (MAX_DEPTH=1,000,000, DECODE_DEPTH=2,000,000):
  ```
  MAX_DEPTH=32 field=timezone depth=5000 -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} others_normal=True
  ... (daily_at, lookback_days, daily_allowance, keywords: the same)
  MAX_DEPTH=1000000 field=timezone depth=5000 -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} others_normal=True
  ... (daily_at, lookback_days, daily_allowance, keywords: the same)
  extra key -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
  ```
  So the result at depth 5,000 does not depend on MAX_DEPTH = 32. The hunter's probe uses `daily_allowance`, an integer field, so its output cannot tell the depth bound apart from the type rule.
- The only reading of "the control reads" that the contract can satisfy: DR1/DR2 answer 200, only that field is unreadable, and the other fields read normally. This is the C1 distinction: below the decoder limit the read was per field, and above it the read failed as a whole. The code meets that reading (others_normal=True above; test_discovery_damage.py field_cases has 5,000 as a per-field case).
- "control 5,000" is in the contract since c99d9799, before the baseline b1220cd7. Round 2 (6cb903ba) only added the 3.12/3.13/3.14 parenthetical. So "rewritten in round 2" is not accurate for this text.
- A test written from E24 that expects a 5,000-deep list to read as a value would also contradict AC14 and docs/local-review.md:404. Its existence is speculative, not a reachable product behaviour.

{"candidate":"C9","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C9 — claude-2

# Vote C9 (voter claude-2)

Vote: NOT REAL
Severity: MINOR (the format needs a value; I find no defect to rate)
own_repro: true (probes in scratch-vote-C9-claude-2/)

Evidence:
- The read itself reproduces at head 4fc773fc (probe.py, `document_view(bounded_loads(...))`, Python 3.13.9):
  `depth=31/32/33/5000/10000: daily_allowance -> {'state': 'unreadable', ...} | lookback_days -> 7`.
  So depth 31, which is inside MAX_DEPTH, is also unreadable. MAX_DEPTH does not cause the result.
- The result does not come from the depth bound. Every document field has a fixed shape, and `document_view` requires
  `set(document) == set(DOCUMENT_KEYS)`, so a document has no free key. No document field can hold a nested list and
  pass the owner rule (`field_valid`, `readable_zone`). Counterfactual probe_nobound.py: I set `stored.MAX_DEPTH = 100_000`
  and `DECODE_DEPTH = 200_000`, then put nested(5000) in each field:
    `timezone/daily_at/lookback_days/daily_allowance/keywords=nested(5000) -> {'state': 'unreadable', ...}`
    `keywords[0].subject_ids=nested(5000) -> keywords {'state': 'unreadable', ...}`
    `control (no nesting) -> True`
  With any bound, a depth-5,000 document value is a wrong-type value, and D1 says that reads as unreadable (contract
  line 50: "a stored value of a wrong type ... a stored document that `_validate` refuses (each failing document field)").
  The same row E24 also says "each damaged field the D1 unreadable value".
- So no implementation can make a document field nested 5,000 deep "read". If "control 5,000 ... the controls read"
  meant that, it would contradict D1 and E24 itself. The consistent reading is that the control checks that a depth
  under the decoder limit gives the same per-field result (only that field is unreadable, and the other fields read).
  The code does that (`lookback_days -> 7`). docs/local-review.md:404 also matches the code.
- The phrase "control 5,000" has been in the E24 row since the first contract commit c99d9799, before baseline b1220cd7.
  Round 2 (6cb903ba) only added the parenthesised note. The finding's "PRE-EXISTING: no" is therefore doubtful for that text.
- The most this finding shows is unclear wording in a harness contract row. The product's behaviour does not differ
  from the spec, the contract or the docs on any reachable input.

{"candidate":"C9","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## Votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
