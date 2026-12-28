# S29 round 1 blind votes

Two independent fresh voters assessed each frozen candidate without access to other votes or hunter reports. All six independently reproduced their assigned candidate. The paired results agree: C1 REAL/BLOCKER; C2 REAL/MINOR; C3 REAL/MINOR.

## C1 / claude-1

# C1 — claude-1

Vote: **REAL**. Severity: **BLOCKER**. `own_repro=true`.

Evidence:
- Reviewed pinned head `eb0ccc426f1789825433c91b6fb30974e28b76d6`; the inbox module is new in the scoped range.
- AC19/E150 explicitly includes the inspector and requires withdrawn publication and offer links to disappear on successful revalidation. S29-A07 and catalog C6.12/C6.13(d) also bind: an older answer must not replace a newer one.
- At `src/smi_review/static/client/inbox.mjs:535`, the receipt read overwrites `shown.data` without checking its read number; `reread` applies it at line 519. The normal inspector path at lines 605–606 only compares against the receipt floor.
- Independent probe uses the real client/freshness/workspace/reducer and recorded producer responses. It opens the task inspector, explicitly sends again (NC3), holds its receipt-triggered NR2 response (`eventReissued`), applies withdrawn NR2 via the 15-second timer, then releases that older response. These are documented user/runtime paths; only response scheduling is controlled. No DB or external call.
- The delayed response is the recorded post-reissue state, so command state and the later withdrawn state are coherent; no invented response shape is needed.
- Command: `node vote-C1-claude-1/timer-race.mjs` from this OUT directory. Exit 0. Literal output:
```text
initial inspector {"publications":1,"offers":1}
after timer revalidation {"publications":0,"offers":0}
after pending receipt answer {"publications":1,"offers":1}
NR2 reads 3
older answer preserved newest view false
```
- Reproduction artifacts: `vote-C1-claude-1/timer-race.mjs` and `timer-race.out`. This proves actual rendered withdrawn links return, rather than merely a counter mismatch.
- S29-D9(5) governs reducer page indices and retained floors; it does not permit stale inspector replacement. AC19 fails on real reachable input, giving BLOCKER under REVIEW.md.

## C1 / claude-2

# C1 — claude-2

Vote: **REAL**
Severity: **BLOCKER**
own_repro: **true**

Evidence:
- At pinned head `eb0ccc426f1789825433c91b6fb30974e28b76d6`, my independent probe uses timer revalidation rather than the candidate's focus sequence.
- AC19/E150 and S29-A07 require withdrawal removal in the inspector; catalog C6.12 and C6.13(d) prohibit an older response replacing newer shown values.
- The documented path is reachable: open `showBeside`, mark read, hold its receipt-triggered NR2, withdraw support, run the 15-second timer, then complete the earlier NR2. Recorded real-owner envelopes supply the bodies; only response completion order is controlled.
- `src/smi_review/static/client/inbox.mjs:535` applies receipt-read data without checking its sequence against the newer inspector read. The freshness path at line 606 checks the receipt floor but records no newest-applied inspector sequence.
- S29-D9(5) settles reducer/page sequence storage and receipt floors; it does not exempt the inspector from the older-response rule.
- Probe: `PYTHONDONTWRITEBYTECODE=1 node /Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/vote-C1-claude-2/timer-order.mjs` (exit 1; no database or network).
- Literal output, also saved in `vote-C1-claude-2/timer-order.output.txt`:
```text
opened: {"publications":1,"offers":1}
after newer timer NR2: {"publications":0,"offers":0}
after older receipt NR2: {"publications":1,"offers":1}
detail GETs: 3
AC19 no restoration: FAIL
```
- BLOCKER follows REVIEW.md because this reachable response order fails the explicit freshness acceptance criterion.

## C2 / claude-1

# C2 — claude-1

Vote: **REAL**. Severity: **MINOR**. own_repro=true.

AC14 and S29-G-Q6 require rebuilding an unreadable saved receipt from current rows on exact replay; AC14 also prohibits addresses in receipts. The damaged leaves are synthetic SQL input, so the REVIEW.md severity cap is MINOR.
At `src/smi_notifications/store.py:356`, the saved receipt is trusted when the shallow validators pass. Lines 692–709 accept arbitrary time/identity strings and negative versions/reissue numbers. This is new in the reviewed range.
I independently created a completed task through its producer, produced an uncertain delivery with ScriptedTransport, submitted NC1/NC3/NC2 through the real command routes, changed only each real request row's receipt, then replayed its unchanged request ID, payload and target. I did not read or run the hunter's probe.
Probe: `vote-C2-claude-1/test_saved_receipt_leaves.py::test_three_public_replays`.
Command (from the pinned source cwd):
```sh
PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -m pytest -s -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/vote-C2-claude-1/pytest /Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/vote-C2-claude-1/test_saved_receipt_leaves.py
```
Literal output, managed run `review-20261228171029-26833` at `eb0ccc426f1789825433c91b6fb30974e28b76d6`:
```text
NC1 200 {"attention": {"changed_at": "invalid-time", "state": "read"}, "event_id": "leaked@example.invalid", "status": "duplicate"}
NC1_LONG_TIME 503 {"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"}
NC3 200 {"delivery_id": "leaked@example.invalid", "message_id": "leaked@example.invalid", "number": -1, "original_id": "invalid-uuid", "status": "duplicate"}
NC2 200 {"frontier_at": "invalid-time", "state": "disabled", "status": "duplicate", "version": -1}
1 passed, 2 warnings in 3.96s
```
The 1,100,000-character NC1 timestamp returned 503 while its current attention row remained intact. The other replays returned the malformed saved leaves, rather than current-row fallback receipts. This tests failure of the decided fallback, without challenging the decision.

## C2 / claude-2

# C2 — claude-2

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
1. AC14 and binding S29-G-Q6 require an exact replay with an unreadable saved receipt to return `duplicate` rebuilt from current rows; AC14 also forbids an address in any receipt.
2. At pinned head `eb0ccc426f1789825433c91b6fb30974e28b76d6`, `src/smi_notifications/store.py:356` trusts the predicates at lines 692–710. They accept arbitrary time/identity strings and negative version/reissue integers.
3. Independent probe: `vote-C2-claude-2/test_receipt_replay.py::test_saved_receipt_leaf_damage`. A real finished task, Notifications sync, ScriptedTransport uncertain delivery and actual loopback HTTP commands produce the claims before SQL changes only their saved receipts.
4. Command (from the pinned source cwd):
```sh
PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/vote-C2-claude-2/pytest /Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/vote-C2-claude-2/test_receipt_replay.py
```
5. Literal output, managed run `review-20261228171309-43205`:
```text
NC1 leaf-damage 200 {"attention": {"changed_at": "broken-time", "state": "read"}, "event_id": "leaked@example.invalid", "status": "duplicate"}
NC1 whole-receipt-control 200 rebuilt_from_current_rows=true
NC2 leaf-damage 200 {"frontier_at": "broken-time", "state": "disabled", "status": "duplicate", "version": -2}
NC2 whole-receipt-control 200 rebuilt_from_current_rows=true
NC3 leaf-damage 200 {"delivery_id": "leaked@example.invalid", "message_id": "leaked@example.invalid", "number": -2, "original_id": "broken-identity", "status": "duplicate"}
NC3 whole-receipt-control 200 rebuilt_from_current_rows=true
NC1 oversized-time 503 {"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"}
1 passed, 2 warnings in 4.73s
```
6. All three leaf-damage cases and the oversized case assert byte-equivalent notification-table contents before and after replay. The oversized timestamp is 1,100,000 characters. Full output is `vote-C2-claude-2/probe-output.txt`.
7. Input realism: synthetic stored-value tampering; no documented producer emits these invalid leaves. The REVIEW.md synthetic-input cap therefore limits severity to MINOR. This confirms failure to implement G-Q6 rather than disputing that decision.

## C3 / claude-1

# C3 — REAL, MINOR

Voter: `claude-1`. `own_repro=true`. `pre_existing=false`. Input realism: real checked-in producer recording.

Evidence:
- AC13 requires one merge by newest event time, then event ID, then owner-kind order. AC21 includes `docs/monitoring.md`; catalog C4.1/C4.4 requires updating active descriptions of replaced behavior.
- `docs/monitoring.md:439` and `:564` still promise fixed engagement-after-volume/controversy and shift-after-engagement groups. Neither sentence identifies historical behavior.
- Head `src/smi_review/inbox_reads.py:224-228` globally sorts all five owner pages. `inbox.mjs:398-400` renders the resulting item sequence without regrouping. A newer semantic-shift event can therefore precede engagement too.
- Independent command: `node vote-C3-claude-1/reproduce.mjs` (artifact path relative to OUT). It mounts the actual N1 module through `setupInbox` over unchanged `RECORDED.inbox`, whose real-producer provenance is documented and implemented in `tests/test_s29_client_values.py:37-61`.
```text
Real N1 rendered order: task_completion > engagement > controversy > volume > semantic_shift
Engagement follows both volume and controversy: false
docs/monitoring.md:439: The inbox lists these notifications after the volume and the semantic notifications, with the label "X engagement alert".
docs/monitoring.md:564: The inbox lists these notifications after the engagement notifications, with the label "Semantic shift X alert".
```
- Independent base command: `PYTHONDONTWRITEBYTECODE=1 python vote-C3-claude-1/base_probe.py`. It evaluates the actual base branch's concatenation with inert owner results and reads only tracked base files.
```text
Ticket-base alert group order: volume > controversy > engagement > semantic_shift
Ticket-base grouped-order sentences: 2
```
- The prose existed at `c9907d36`, but correctly matched its grouped inbox implementation (`app.py:256-261`); S29 introduces the mismatch. This is new doc drift, not a pre-existing defect.
- MINOR follows REVIEW.md's explicit doc-drift severity. No database, source write, provider call or full-suite rerun was needed. No staged decision permits these ordering claims.

## C3 / claude-2

Vote: REAL
Severity: MINOR
own_repro: true
pre_existing: false

Evidence:
- AC13 requires NR1 to merge all five owners by newest time, then ID, then kind; AC21 includes updating `docs/monitoring.md`. C4.1/C4.4 cover retained descriptions of retired behavior.
- `docs/monitoring.md:439` still promises engagement after volume and semantic notifications; line 564 still promises semantic-shift after engagement. Neither sentence is qualified as legacy behavior.
- Independently executed the shipped `InboxReads._merge`, `Merge` and position helpers over references reconstructed from the checked-in recorded producer items, then a valid later semantic-shift reference. No database was used.
- Ran: `PYTHONDONTWRITEBYTECODE=1 python3 vote-C3-claude-2/probe.py` from OUT. Literal output:
```text
HEAD merge over recorded producer items: task_completion, engagement, controversy, volume, semantic_shift
All five owners available: True
BASE alert order: volume, controversy, engagement, semantic_shift
HEAD engagement after volume: False
HEAD semantic_shift after engagement: True
HEAD with a later shift event: semantic_shift, task_completion, engagement, controversy, volume
HEAD later semantic_shift after engagement: False
docs/monitoring.md:439: The inbox lists these notifications after the volume and the semantic notifications, with the label "X engagement alert".
docs/monitoring.md:564: The inbox lists these notifications after the engagement notifications, with the label "Semantic shift X alert".
```
- Base check independently evaluated the actual alert-list expression in `ReviewApp._get` at `c9907d36`; it agrees with both retained promises. S29 replaces that grouping, so this mismatch is introduced in the reviewed range despite the prose being unchanged.
- Limit: imports lack psycopg in the available Python; the probe executes selected, unmodified production AST definitions rather than a complete NR1 request. The recorded case is real producer output; the later-shift case alters only a legitimate event time/position. No transport or full suite ran.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
