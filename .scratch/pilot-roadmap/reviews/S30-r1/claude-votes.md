# S30 round 1 blind votes

Eighteen fresh voters, two per candidate, with no inherited context and at most three active at once. Each voter received only its candidate and authorized inputs. Each reports an independent reproduction. Candidate text contains no votes.

| Candidate | claude-1 | claude-2 | Tally severity |
|---|---|---|---|
| C1 | REAL / MAJOR | REAL / MAJOR | MAJOR |
| C2 | REAL / BLOCKER | REAL / BLOCKER | BLOCKER |
| C3 | REAL / MINOR | REAL / MINOR | MINOR |
| C4 | REAL / MINOR | REAL / MINOR | MINOR |
| C5 | REAL / MINOR | REAL / MINOR | MINOR |
| C6 | REAL / MINOR | REAL / MINOR | MINOR |
| C7 | REAL / MINOR | REAL / MINOR | MINOR |
| C8 | REAL / MINOR | REAL / MINOR | MINOR |
| C9 | REAL / MINOR | REAL / MINOR | MINOR |


## C1 — claude-1

Vote: REAL
Severity: MAJOR
own_repro=true

Evidence:
- At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, AC16 R5 says a below-F6 LR1 read “changes no fact except its own end”; E102 fixes the pre-receipt-read ordering. No approved decision exempts the displayed campaign context.
- `learning-form.mjs:396–398` rejects the below-floor load, but `learning.mjs:559` (receipt answer) and `:635` (freshness onShow) independently replace `main.data` using `shownSeq` alone.
- My independent probe uses the real screen/API/freshness modules, deferred network responses and the unmodified real `campaign`/`campaignAfter` recordings. No revision 77 or malformed response is needed.
- Sequence A: initial LR1 #1; focus starts #2; plan receipt starts #3; answer #2 while #3 remains pending. Sequence B: plan receipt starts #2; note receipt starts #3; answer #2 while #3 remains pending.
- Both expose the recorded packet count 1 while the reducer still offers direct export rather than confirmation; the floor read subsequently restores consistency. These are ordinary saves and delayed HTTP reads, not synthetic-only input.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C1-claude-1.mjs`
- Literal output (exit 0):
```text
focus-before-receipt: LR1 reads=3; before old={"countShown":false,"submit":true,"confirm":false}
focus-before-receipt: after below-floor LR1={"countShown":true,"submit":true,"confirm":false}
focus-before-receipt: after floor LR1={"countShown":true,"submit":false,"confirm":true}
first-receipt-before-second: LR1 reads=3; before old={"countShown":false,"submit":true,"confirm":false}
first-receipt-before-second: after below-floor LR1={"countShown":true,"submit":true,"confirm":false}
first-receipt-before-second: after floor LR1={"countShown":true,"submit":false,"confirm":true}
```
- Focused existing check `node --test tests/client/learning.test.mjs`: literal totals `ℹ tests 22`, `ℹ pass 22`, `ℹ fail 0`; its E152 covers an older response after a newer response has already applied, not these pending-floor races.

## C1 — claude-2

Vote: REAL
Severity: MAJOR
own_repro=true

Evidence (independent):
- Contract AC16 R5: an LR1 read below F6.read "changes no fact except its own end"; E102 keeps base_head unchanged and F6 pending. No constraint or decided item exempts screen context.
- At pinned head 5a4926289d25aba42ea1095c5722dd386df0a47f, learning-form.mjs:397 rejects the answer, but learning.mjs:559 and :635 update main.data using shownSeq alone. The receipt floor is absent from both display gates.
- Independent probe uses the real screen/API/freshness modules and unchanged committed campaign/campaignAfter response bodies. Ordinary focus plus a plan receipt, and plan plus note receipts, each leave LR1 #3 pending while LR1 #2 resolves. No database or live provider was used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C1-claude-2.mjs`
```text
focus: LR1 #3 pending; LR1 #2 changes visible text = true
focus: removed = []
focus: added = ["Exported packets: 1"]
receipt: LR1 #3 pending; LR1 #2 changes visible text = true
receipt: removed = []
receipt: added = ["Exported packets: 1"]
```
- This is reachable through normal delayed HTTP answers and another tab's saved changes, rather than synthetic-only input. It demonstrably changes visible campaign context while the reducer retains its previous context; the same main.data feeds brief, shortlist rows, counts and plan defaults.
- `node --test tests/client/learning.test.mjs`: literal summary `tests 22`, `pass 22`, `fail 0`. E152 covers a response after a newer read has applied, leaving this pending-floor ordering uncovered.
- Baseline check: `git cat-file -e e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:src/smi_review/static/client/learning.mjs` exits 128: the file is absent at the ticket base. This is S30's new screen.

## C2 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro=true

At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, contract AC16 R4 requires exactly one new LR1 and first-page LR2/LR3/LR4 read per receipt; AC19 expressly permits receipt reads outside freshness keys. E124 and E195 reinforce the request counts. This acceptance criterion fails.
`learning.mjs:587` refreshes the existing first-page handle; `freshness.mjs:77-78` returns the already pending request without starting or queuing a receipt read. `learning-form.mjs:350-365` clears the successful draft and emits the receipt effects for all three form kinds, including duplicate receipts.
The timing is reachable through the documented timer and save/export controls: a pre-save database read may remain in flight when a later command finishes. The real screen/API/freshness harness uses committed producer recordings; the added valid next revision/packet models a normal command. No damaged or unreachable input is required. LR1 remains unaffected by this defect.
Independent probe defers the second history GET after a timer tick, submits a command, releases the old result, and then fires focus as a recovery control. It reproduces all three lists. A subsequent focus retrieves and displays the saved item, proving the omitted receipt request is the cause.
Command (exit 0):
`node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/voter-C2-claude-1-probe.mjs`
Literal output:
```text
{"kind":"plan","readsBeforeReceipt":2,"readsAfterReceipt":2,"readsAfterOldResponse":2,"savedVisible":false}
{"kind":"plan","readsAfterRecoveryFocus":3,"savedVisible":true}
{"kind":"note","readsBeforeReceipt":2,"readsAfterReceipt":2,"readsAfterOldResponse":2,"savedVisible":false}
{"kind":"note","readsAfterRecoveryFocus":3,"savedVisible":true}
{"kind":"export","readsBeforeReceipt":2,"readsAfterReceipt":2,"readsAfterOldResponse":2,"savedVisible":false}
{"kind":"export","readsAfterRecoveryFocus":3,"savedVisible":true}
```
The learning screen is absent at ticket base `e55f11b819a1cb3c94ef3bdf931d0ca009f772c8` (`git show` exits 128), so the defect is new in S30. G41 governs dropping later pages and does not exempt the first-page receipt read. No database or live-provider call was used.

## C2 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro=true

Evidence:
- At pinned HEAD `5a4926289d25aba42ea1095c5722dd386df0a47f`, `learning.mjs:587` routes each receipt history read through the existing first-page handle; `freshness.mjs:77–78` returns its pending promise without starting or queuing another read.
- Contract AC16 R4 requires exactly one new LR1 and corresponding first-page LR2/LR3/campaign-filtered LR4 read after a receipt; AC19 exempts these receipt reads from freshness keys. E124/E195 confirm the request-count obligation. G41 permits dropping later pages, not skipping the first-page request.
- Independent probe uses the real screen/API/freshness/reducer and committed PostgreSQL recording. It starts from empty histories, submits the recorded first plan/note values, and offers their recorded first saved rows; a deferred focus response returns the earlier empty snapshot. The command payload and expected head are asserted. This is reachable user save/export plus network timing, not synthetic-only input.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c2-claude-2-probe.mjs` (exit 0). Literal output:
```text
{"kind":"plan","preReceiptReadPending":false,"receiptContextGets":1,"receiptHistoryGets":1,"savedVisibleAfterReceipt":true,"savedVisibleAfterLaterFocus":true}
{"kind":"plan","preReceiptReadPending":true,"receiptContextGets":1,"receiptHistoryGets":0,"savedVisibleAfterReceipt":false,"savedVisibleAfterLaterFocus":true}
{"kind":"note","preReceiptReadPending":false,"receiptContextGets":1,"receiptHistoryGets":1,"savedVisibleAfterReceipt":true,"savedVisibleAfterLaterFocus":true}
{"kind":"note","preReceiptReadPending":true,"receiptContextGets":1,"receiptHistoryGets":0,"savedVisibleAfterReceipt":false,"savedVisibleAfterLaterFocus":true}
{"kind":"export","preReceiptReadPending":false,"receiptContextGets":1,"receiptHistoryGets":1,"savedVisibleAfterReceipt":true,"savedVisibleAfterLaterFocus":true}
{"kind":"export","preReceiptReadPending":true,"receiptContextGets":1,"receiptHistoryGets":0,"savedVisibleAfterReceipt":false,"savedVisibleAfterLaterFocus":true}
```
- All three common-effect callers fail; without a pending read each positive control passes. A later focus recovers the row, but the promised receipt refresh never ran. The binding acceptance criterion AC16 fails, supporting BLOCKER under REVIEW.md. No database or live provider was used.
- New in S30: `git diff --name-status e55f11b819a1cb3c94ef3bdf931d0ca009f772c8 871a9ea4 -- src/smi_review/static/client/learning.mjs` outputs `A\tsrc/smi_review/static/client/learning.mjs`.

## C3 — claude-1

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence (independent):
- AC11 requires damaged time leaves to return their marker with HTTP 200, forbids damaged-value 503s, and requires LC3 replay over damaged packet columns to return 200 `duplicate`; AC12 also covers exact replay after unreadable state. Catalog C3.7 explicitly includes year 10000, 1 BC and UTC overflow/underflow.
- At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, `src/smi_campaigns/planning/store.py:279,309` and `src/smi_review/quality/store.py:30,32,392` pass finite PostgreSQL times through the driver decoder. `_saved` at quality/store.py:176 uses the same packet selection before it can return a duplicate receipt.
- Own probe uses real owner-produced plan, note, packet and review rows, then SQL changes only one time column at a time. These damaged timestamps are synthetic input; MINOR follows REVIEW.md's synthetic-input ceiling. Baseline `git show` confirms raw time decoding pre-existed; S30's new routes and tolerant-read/replay guarantees still fail.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/test_c3_claude1_probe.py`
- Literal output excerpt (full run: `runs/review-20261225195648-36926/stdout.log`, exit 0):
```text
LR2 '10000-01-01 00:00:00+00' finite=True => 503 unavailable
LR2 '0001-01-01 00:00:00+00 BC' finite=True => 503 unavailable
LR2 '9999-12-31 23:59:59-05' finite=True => 503 unavailable
LR2 '0001-01-01 00:00:00+05' finite=True => 503 unavailable
LR3 '10000-01-01 00:00:00+00' finite=True => 503 unavailable
LR4 '10000-01-01 00:00:00+00' finite=True => 503 unavailable
LR5-packet '10000-01-01 00:00:00+00' finite=True => 503 unavailable
LR5-record '10000-01-01 00:00:00+00' finite=True => 503 unavailable
infinity controls: all five reads returned 200 with marker at time leaf
LC3 exact replay => 503 unavailable
owner.read => DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
1 passed, 2 warnings in 3.44s
```
- The same run independently reproduced all four finite timestamp values on each of the five read cases (20 failures total); infinity controls isolate the incomplete finite-time guard. The passing test asserts observations, not contract correctness.

## C3 — claude-2

Vote: REAL
Severity: MINOR
own_repro=true

Evidence (independent):
- Head verified as `5a4926289d25aba42ea1095c5722dd386df0a47f`; C3 concerns S30's new tolerant reads and replay promise, although raw-time failures predate S30.
- AC11 requires damaged values to give leaf markers and HTTP 200, never 503; LC3 damaged-column replay must give 200 `duplicate`; QO4 also covers owner/CLI reads. Catalog C3.7 explicitly includes year 10000 and 1 BC.
- `src/smi_campaigns/planning/store.py:279,309`, `src/smi_review/quality/store.py:30,32,391` return finite times through the driver; `isfinite` does not bound them to Python datetime's range.
- Independent probe: `probe-C3-claude-2.py` in this directory first saves plans, notes, packets and records through real owners/routes, then changes each of the four time columns independently to `10000-01-01 00:00:00+00` and restores it.
- Command (source cwd): `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/tmp-C3-claude-2 /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C3-claude-2.py`
- Literal output:
```text
LR2: status=503 code=unavailable reason=None
LR3: status=503 code=unavailable reason=None
LR4: status=503 code=unavailable reason=None
LR5: status=503 code=unavailable reason=None
LC3-exact-replay: status=503 code=unavailable reason=None
quality-owner-read: DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
LR5-record: status=503 code=unavailable reason=None
1 passed, 2 warnings in 2.21s
```
- This is an observation probe: runner success confirms execution, while the literal statuses violate AC11. Managed run: `review-20261225195722-37608`.
- Synthetic SQL damage only; no documented producer writes year 10000. MINOR follows REVIEW.md's synthetic-input ceiling. No binding decision exempts these stored-time cases.

## C4 — claude-1

Vote: REAL
Severity: MINOR
own_repro=true

Evidence (independent; 23 lines):
- At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, AC11/QO4 require damaged body/attribution markers and HTTP 200; AC10 forbids recorded coverage for an uncovered item; E86 forbids deriving submitted from a damaged list. No binding decision exempts these cases.
- Locations: `src/smi_review/quality/store.py:64`, `:255`, `:260`; `src/smi_review/learning_reads.py:359`, `:380`. Missing keys pass `_body` because `.get()` treats them as null; `assessment` indexes them. Body membership and attribution leaf shapes are not validated; `_record` counts any list.
- Independent probe `probe-C4-claude-1.py` creates a real recommendation packet and valid review through public owners, then restores originals before each isolated SQL mutation. Inputs causing the defects are synthetic SQL damage only, so REVIEW.md caps severity at MINOR. The observation test passing means the probe ran, not that the contract held.
- Command (exclusive slot granted; managed run `review-20261225200016-41463`): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/cache-C4-claude-1 UV_PROJECT_ENVIRONMENT=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/venv-C4-claude-1 uv run --locked pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/tmp-C4-claude-1 /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C4-claude-1.py`
- Literal output (all claimed subcases reproduced; source `git status --short` remained empty):
```text
CONTROL status 200 selected 2 quality recorded
MISSING marketer_usefulness status 503 reason None
MISSING material-error correction status 503 reason None
BODY translation status 200 value 999
BODY translator status 200 value 7
BODY ambiguity status 200 value []
BODY error status 200 value {}
BODY item_id status 200 value null
DUPLICATE status 200 quality recorded countable 2 distinct_items 1
ATTR reviewer status 200 value [] submitted 2
ATTR reviewed_at status 200 value 100 submitted 2
ATTR method_version status 200 value {} submitted 2
ATTR translators status 200 value 7 submitted 2
ATTR reviewed_item_ids status 200 value 1 submitted {"code": "learning_value_unreadable", "state": "unreadable"}
1 passed, 2 warnings in 5.20s
```
- The behavior predates S30 in owner reads, but S30 explicitly installs the tolerant owner/CLI contract and new LR5 route; that existing behavior does not refute the newly binding requirement.

## C4 — claude-2

Vote: REAL
Severity: MINOR
own_repro=true

Evidence (independent):
- Binding AC11 requires damaged record attribution/body to give marker leaves and HTTP 200, expressly forbidding 503 for damaged values; QO4 also covers the CLI. AC10 forbids `recorded` for an uncovered member; AC9 defines selected-member counts.
- At `src/smi_review/quality/store.py:64`, missing usefulness/correction is confused with valid null; `:260` passes the accepted body to `assessment`, whose direct indexing raises. `:255` accepts attribution dictionaries without checking their leaves. `src/smi_review/learning_reads.py:359` counts any list, even `[null]`, as reviewed IDs.
- Independent probe: `c4_claude2_probe.py` in this directory. It uses real ingestion/publication/recommendation/export/record owners, confirms a healthy two-member packet first, then restores the original body/attribution before every SQL-damage case. No live provider or product edit. The damage itself is synthetic, so severity is MINOR under REVIEW.md.
- Command (from the pinned review tree): `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c4_claude2_probe.py`
- Literal output:
```text
missing usefulness: {"countable": null, "quality": null, "reason": null, "reviewed_item_count": null, "reviewer": null, "status": 503, "submitted": null, "translation": null}
missing correction: {"countable": null, "quality": null, "reason": null, "reviewed_item_count": null, "reviewer": null, "status": 503, "submitted": null, "translation": null}
translation wrong type: {"countable": 2, "quality": "recorded", "reason": null, "reviewed_item_count": 2, "reviewer": "operator", "status": 200, "submitted": 2, "translation": 999}
duplicate member: {"countable": 2, "quality": "recorded", "reason": null, "reviewed_item_count": 2, "reviewer": "operator", "status": 200, "submitted": 2, "translation": "Synthetic translation, not verified truth."}
reviewer wrong type: {"countable": 2, "quality": "recorded", "reason": null, "reviewed_item_count": 2, "reviewer": [], "status": 200, "submitted": 2, "translation": "Synthetic translation, not verified truth."}
reviewed ids wrong type: {"countable": 2, "quality": "recorded", "reason": null, "reviewed_item_count": 1, "reviewer": "operator", "status": 200, "submitted": {"code": "learning_value_unreadable", "state": "unreadable"}, "translation": "Synthetic translation, not verified truth."}
1 passed, 2 warnings in 2.27s
```
- This is an observation probe: its passing runner means all observations completed, not that the contract passed. Managed run `review-20261225195905-40337` reports source SHA `5a4926289d25aba42ea1095c5722dd386df0a47f`. Final `git status --short` was empty.
- Base `_read` already accepted raw body/attribution (confirmed with `git show e55f11b819a1cb3c94ef3bdf931d0ca009f772c8:src/smi_review/quality/store.py`); S30 adds the binding tolerant-marker requirement and its incomplete validation. No cited S30 decision allows the result. Remaining wrong-type fields share the same unchecked body/attribution pass-through; I independently exercised the six cases above.

## C5 — claude-1

# C5 — claude-1

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
- AC16 F1/e3 names `planning_reference_mismatch`; AC17 invokes C6.13, whose binding rule requires each named event reason in the checker alphabet with a named mutation each.
- At the pinned review head, `tests/client/learning-form-check.mjs:86` handles notes with version/support conflicts only; `:421` injects only payload/shortlist refusals. The mapping loop at `:470` calls `learningEvent`, without dispatching its answers to the reducer.
- Independent probe removes only `planning_reference_mismatch` from `NOTE_CLEARING_REASONS` in memory, instruments all in-flight note refusal dispatches, and runs the default checker. Source files remain untouched.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C5-claude-1.mjs`
- Literal output:
```text
{"states":452246,"transitions":2085944,"depth":8,"exhausted":true,"violations":{}}
planning_reference_mismatch dispatched to in-flight note: 0
other e3 reasons dispatched: {"decision_note_support_unavailable":1106,"shortlist_not_found":8302}
direct original: {"text":null,"choice":"33333333-3333-4333-8333-333333333332"}
direct mutant: {"text":"Independent copied note","choice":null}
```
- The mutant is synthetic input, so MINOR is the maximum. This proves the claimed checker gap, not a current production clearing failure; the original reducer and E101 already clear this reason correctly.
- Scope: this e3 reason on note conflict/refusal answers. No approved constraint exempts its checker coverage.

## C5 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC16 F1/e3 names `planning_reference_mismatch` among note-text clearing reasons; AC17 requires an oracle for AC16 facts and rules. C6.13 explicitly requires the checker alphabet to hold each named event reason, with a named mutation each.
- At `tests/client/learning-form-check.mjs:86`, note-owner answers include version conflict and support unavailability only; `:421` injects only payload and missing-shortlist refusals. The `:470` table checks event mapping without dispatching to a form.
- Independently removed only `planning_reference_mismatch` from the reducer's clearing list in memory and monitored every dispatched, applicable note refusal/conflict in the default checker.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C5-claude-2.mjs`
```text
{"states":452246,"transitions":2085944,"depth":8,"exhausted":true,"violations":{}}
note answer reasons dispatched: decision_note_support_unavailable, decision_note_version_conflict, invalid_learning_payload, shortlist_not_found
current note draft after planning_reference_mismatch: null
mutant note draft after planning_reference_mismatch: {"shortlist_id":"33333333-3333-4333-8333-333333333332","text":"Independent copied note sentinel"}
```
- Control: `node --test --test-name-pattern='E101' tests/client/learning-form.test.mjs` exited 0: `ℹ tests 1`, `ℹ pass 1`, `ℹ fail 0`.
- The missing reason is therefore a demonstrated checker coverage gap, not a current reducer failure. The mutant is synthetic input, so MINOR applies under REVIEW.md. No reviewed source file was changed; no database or provider was used.

## C6 — claude-1

Vote: REAL
Severity: MINOR
own_repro=true

Evidence:
- AC15 requires catalog text for a wrong type; E129 explicitly applies this to every schema leaf. Text/ID fields have string wire types, distinct from count/version fields. No approved decision exempts numeric values.
- At the pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, `learning-display.mjs:42,44` defines ID, TEXT and FACT using DATA. The shared DATA branch (`catalogs.mjs:8869`) accepts every finite number and converts it with `String(value)`; it never consults the `id`/`text` leaf annotation.
- My independent recursive probe checks all 64 text/ID schema leaves in both locales, plus valid-string and wrong-object controls. The callable renderer is covered directly by AC15/E129. This is synthetic wrong-type input, so MINOR under REVIEW.md; I did not verify or rely on the candidate's separate LR5 database claim.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C6-claude-1.mjs`
- Literal output (exit 0):
```text
en: numeric wrong-type failures=64/64; valid string controls=64/64; wrong object controls=64/64
en campaign.campaign_id: input=999 actual="999" expected="This stored value cannot be read."
en packet.review_items[].translation: input=999 actual="999" expected="This stored value cannot be read."
en plan.document.objective: input=999 actual="999" expected="This stored value cannot be read."
ko: numeric wrong-type failures=64/64; valid string controls=64/64; wrong object controls=64/64
ko campaign.campaign_id: input=999 actual="999" expected="저장된 값을 읽을 수 없습니다."
ko packet.review_items[].translation: input=999 actual="999" expected="저장된 값을 읽을 수 없습니다."
ko plan.document.objective: input=999 actual="999" expected="저장된 값을 읽을 수 없습니다."
```

## C6 — claude-2

Vote: REAL
Severity: MINOR
own_repro=true

Evidence:
- At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, `learning-display.mjs:42,44` declares ID, TEXT and FACT using DATA; the `createDisplay` DATA branch accepts finite numbers.
- AC15 requires a catalog text for a wrong type; E129 applies that obligation to every schema leaf. Numeric JSON is a wrong type for the schema's text and ID leaves.
- My independent recursive probe covers all text/ID leaves, rather than relying on the candidate's script. It confirms all 64 accept `999`, including `packet.review_items[].translation`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C6-claude-2.mjs`
- Literal output:
```text
en: numeric accepted at 64/64 text/ID leaves
en campaign.campaign_id: number="999"; object="This stored value cannot be read."
en packet.review_items[].translation: number="999"; object="This stored value cannot be read."
ko: numeric accepted at 64/64 text/ID leaves
ko campaign.campaign_id: number="999"; object="저장된 값을 읽을 수 없습니다."
ko packet.review_items[].translation: number="999"; object="저장된 값을 읽을 수 없습니다."
```
- This directly reaches the public display interface with synthetic input. I did not reproduce the claimed database-to-LR5 path; MINOR follows REVIEW.md's synthetic-input ceiling. No database command or full-suite rerun was used.

## C7 — claude-1

Vote: REAL
Severity: MINOR
own_repro=true

Evidence:
- At pinned review head `5a4926289d25aba42ea1095c5722dd386df0a47f`, `src/smi_campaigns/planning/store.py:154–157` only translates `knowledge_catalog_not_found` and `invalid_catalog*` EvidenceErrors.
- `Catalog.from_document` (`src/smi_knowledge/catalog.py:31,48,51`) rejects the three claimed mutations with `unsupported_catalog_version`, `duplicate_catalog_reference`, and `catalog_brand_not_found`.
- Binding AC6 requires a catalog document the owner cannot read to produce 409 `learning_state_unreadable` and no write; AC11 repeats this rule. PO2 explicitly installs this translation for damaged catalog documents, so its pre-existing failure is covered by S30.
- Independently created `c7_claude1_probe.py` in OUT. It uses `s30_support.build` (real producers), changes one stored catalog defect at a time through real PostgreSQL, sends fresh valid LC1 requests at head 0 through the real router, and counts plan rows after each refusal.
- Command (exclusive database slot granted; managed wrapper):
`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c7_claude1_probe.py`
- Literal output:
```text
invalid_entries_control: http=409 code=conflict reason=learning_state_unreadable plan_rows=0
unsupported_version: http=503 code=unavailable reason=None plan_rows=0
duplicate_brand: http=503 code=unavailable reason=None plan_rows=0
unknown_brand: http=503 code=unavailable reason=None plan_rows=0
restored_control: http=200 status=proposed
1 passed, 1 warning in 1.64s
```
- The observation test passed because it checks the no-write invariant; the printed statuses establish the contract violation. The three bad states require SQL corruption and are synthetic, so MINOR is the maximum under REVIEW.md. No data loss was observed.

## C7 — claude-2

Vote: **REAL**
Severity: **MINOR**
own_repro: **true**

Evidence:
- Contract AC6 and AC11 require LC1 over an unreadable stored catalog to return 409 `learning_state_unreadable`, with no row; PO2 requires the owner refusal `planning_state_unreadable`.
- At `src/smi_campaigns/planning/store.py:154`, only missing catalogs and `invalid_catalog*` errors are translated. The three named validation failures escape this new PO2 boundary.
- I independently created a campaign/shortlist through `s30_support.current`, changed only the stored producer-created catalog, and called both public `save_plan` and real LC1 at head 0. Restoring the catalog succeeds.
- The corrupt catalog states require direct SQL in this reproduction; severity is MINOR under REVIEW.md's synthetic-input rule. Baseline `save_plan` also propagated these failures, but the S30 PO2/LC1 contract explicitly requires their new translation.
- Probe: `probe-C7-claude-2.py` beside this vote; successful managed run: `review-20261225200614-48788`, pinned source `5a4926289d25aba42ea1095c5722dd386df0a47f`.
- Command (from the source cwd):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/uv-cache-claude-2 uv run --no-project --python /opt/miniconda3/bin/python3.13 --with pytest --with 'psycopg[binary]' python -m pytest -q -s -p no:cacheprovider /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C7-claude-2.py
```
Literal observation output:
```text
invalid_shape owner=planning_state_unreadable http=409 reason=learning_state_unreadable plans=0
unsupported_version owner=unsupported_catalog_version http=503 reason=None plans=0
duplicate_brand owner=duplicate_catalog_reference http=503 reason=None plans=0
unknown_product_brand owner=catalog_brand_not_found http=503 reason=None plans=0
restored_catalog http=200
1 passed, 1 warning in 1.31s
```

## C8 — claude-1

# C8 — claude-1

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
- At pinned HEAD `5a4926289d25aba42ea1095c5722dd386df0a47f`, ADR 0027:29 says “A text above 2,000 code points is cut”; `docs/user-guide.md:1301` repeats that unrestricted claim.
- AC9 and `docs/evaluation.md:166` name only `original_text`, `translation`, `error`, and `correction`; AC23 requires the documents to state installed behavior. The implementation follows AC9, but these two documents overstate its scope.
- `learning_reads.py:365-366,382` forwards record method, translator fields, and ambiguity unchanged. `quality/records.py:20,36,49,54-56` admits the probe's lengths.
- Input is real: the documented CLI/Python record path accepts these fields. `OperationalReviews.record` uses this validator and a 262,144-byte body limit (`store.py:310-311`); the probe review is only 22,459 bytes even with ASCII escaping. No database or live provider was used.
- Independent command (source cwd):
```sh
PATH="$PATH:/opt/miniconda3/bin" UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c8-claude-1-uv-cache PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src uv run --no-project --with 'psycopg[binary]>=3.2,<4' python /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c8-claude-1-probe.py
```
- Literal probe output (exit 0):
```text
record_validator=accepted
review_json_bytes=22459
cut_lengths={'translation': 2000, 'error': 2000, 'correction': 2000}
original_text_length=2000
ambiguity_length=2001
record_method_length=2001
translator_method_length=2001
truncated_fields=['review_items[0].correction', 'review_items[0].error', 'review_items[0].translation', 'sources[0].texts[0].original_text']
```
- This is MINOR under REVIEW.md's explicit doc-drift severity. Naming the four cut fields in both documents resolves the claim; no product-intent decision is needed.

## C8 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, ADR 0027:29 and `docs/user-guide.md:1301` claim that a preview text above 2,000 code points is cut and its path listed.
- AC9 and `docs/evaluation.md:166` restrict that cut to `original_text`, `translation`, `error`, and `correction`; AC23 requires the documentation to state installed behavior.
- `packet_data` forwards ambiguity at `src/smi_review/learning_reads.py:383` and attribution method at :367 unchanged. The implementation follows AC9, but the two broader documentation claims are inaccurate.
- Independent probe: `c8-claude-2-probe.py` in this output directory builds a record through the real `records.template` and `records.validate`, then calls real `packet_data`. This uses no database or provider.
- Real reachable input: the documented CLI/Python record operation permits these 2,001-code-point fields (`quality/records.py:20,49,54-56`); `OperationalReviews.record` calls the same validator (:310), with a 262,144-byte submission limit (:311). No packet or record schema damage is needed.
- Command (source cwd): `PATH="$PATH:/opt/miniconda3/bin" UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c8-claude-2-uv-cache PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src uv run --no-project --with 'psycopg[binary]>=3.2,<4' python /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c8-claude-2-probe.py`
- Literal output (after dependency installation notices):
```text
validator_accepted=True
translation_codepoints=2000
ambiguity_codepoints=2001
record_method_codepoints=2001
translator_method_codepoints=2001
truncated_fields=['review_items[0].translation']
```
- MINOR under REVIEW.md: documentation drift that misstates behavior. Both cited overstatements are new in the reviewed S30 diff.

## C9 — claude-1

# C9 — REAL, MINOR

Voter: claude-1. own_repro=true.

Evidence:
- `docs/user-guide.md:1095` tells a user whose draft survives a conflict to read current history and save again; it omits the draft reset needed for a successful retry.
- AC23 requires this guide to state installed behavior. AC16 F7/E103 deliberately retain the original head while a draft exists; S30-decided explicitly accepts repeated conflicts until discard. This vote concerns the new guide instruction, not that accepted reducer behavior.
- At the pinned head `5a4926289d25aba42ea1095c5722dd386df0a47f`, `learning-form.mjs:302,306` submits `f.base_head`; `:387` retains it after a current LR1 read when a draft exists. Owner checks at `planning/store.py:134,186` reject that stale head.
- Independently exercised the mounted screen, real API client and freshness controller with recorded real response shapes and a stub owner head check. Both ordinary two-tab paths conflict again after reading current history. Discard, refresh and recreate succeeds. No database or provider call was made.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/c9-claude-1-probe.mjs`

Literal output:
```text
{"kind":"plan","refreshed_heads":[0,1,1,2],"submitted_heads":[0,0,1],"replies":["measurement_plan_version_conflict","measurement_plan_version_conflict","proposed"],"retained_before_discard":"My independent draft"}
{"kind":"note","refreshed_heads":[0,1,1,2],"submitted_heads":[0,0,1],"replies":["decision_note_version_conflict","decision_note_version_conflict","recorded"],"retained_before_discard":"My independent draft"}
```

The ticket-range diff adds this instruction. Its plan and note coverage is one documentation defect; MINOR follows REVIEW.md's explicit doc-drift severity. The successful control demonstrates the missing recovery steps.

## C9 — claude-2

# C9 — claude-2

Vote: **REAL**. Severity: **MINOR**. Class: `doc-drift`. `own_repro=true`.

Evidence:
- `docs/user-guide.md:1095` newly instructs: “Read the current history, then save again” after a conflict, while saying the draft stays.
- AC23 requires that guide to state installed behavior; AC16 F7 fixes the head while a draft exists. E103 and the decided-list known limit explicitly accept that behavior. This vote concerns the new recovery instruction, not the accepted reducer rule.
- `learning-form.mjs:387` preserves the draft's old head on applied reads; command bodies at `:301` and `:306` reuse it. Planning owner checks at `store.py:134` and `:186` therefore reject another new request at the same stale head.
- I independently mounted the real screen, reducer, API client and freshness controller using the committed DOM/transport harness and recorded response shapes. After an ordinary second-tab head advance, I submitted, revalidated on focus, visited `/learning`, returned through Back and submitted again. Both forms retained their draft and submitted the stale head again with a different request ID.
- Positive control: discard, revalidate, recreate the draft and submit uses the current head. Response transport and DOM are stubs; no database or real browser was run. The input sequence is a normal supported user path.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/42a0b1e82aee4eecaea955bcf12e1716/dispatches/S30-r1-review/probe-C9-claude-2.mjs`
- Literal output:
```text
{"kind":"plan","read_heads":[2,3,3,3,4],"submitted_heads":[2,2,3],"unique_requests":3,"retained":"My preserved proposal","outcomes":["version_conflict","version_conflict","proposed"]}
{"kind":"note","read_heads":[2,3,3,3,4],"submitted_heads":[2,2,3],"unique_requests":3,"retained":"My preserved proposal","outcomes":["version_conflict","version_conflict","recorded"]}
```
- All claimed guide instances: step 7 covers plan and note conflicts. The parity-prescribed catalog messages are excluded. MINOR follows REVIEW.md's explicit doc-drift category.

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
