# S29 review round 1: validator votes

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/7e7e4b96897c40869610486dfc1852f7/tree; `git rev-parse HEAD` = eb0ccc426f1789825433c91b6fb30974e28b76d6 (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

The three candidates have three different root causes. No instruction is shared.

| Candidate | Vote | Severity | Own reproduction |
| --- | --- | --- | --- |
| C1 | REAL | MAJOR | yes |
| C2 | REAL | MINOR | yes |
| C3 | REAL | MINOR | yes |

## C1: REAL, MAJOR

**Cause.** `src/smi_review/static/client/inbox.mjs:532-536` (`rereadInspector`). The callback writes `shown.data` with no comparison of its number `seq`. `entry.floor` stops an older freshness read (line 606), but nothing stops an older receipt read. The list and the page `/inbox/{id}` do not have this defect: `itemsLoaded` of `inbox-form.mjs` applies R1.

**Own reproduction.** I wrote node probes over `setupInbox` and the recorded envelopes. Only the time of one answer is controlled.

Probe 1: open the item beside the list, wait 12 s, mark it read, withdraw, let the 15 s timer revalidate, then release the older receipt read. That read is pending for 3 s on the stub clock (the API client limit is 10 s).
```text
inspector read pending 3 s; [publication, offer] links after withdrawal [ 0, 0 ] after older receipt read [ 1, 1 ]
event page read pending 3 s; [publication, offer] links after withdrawal [ 0, 0 ] after older receipt read [ 0, 0 ]
```
Probe 2: no withdrawal. `markRead`, then `markUnread`; the receipt read of the first command answers last.
```text
B offered [list, inspector] before release: [ 'markRead', 'markRead' ] after older read: [ 'markRead', '' ] commands 2 reads 3
```
After this the inspector shows the old state "read" while the list shows "unread", and the inspector offers no attention control. In another probe with server times on the envelopes, the restored link was still there 14 s later. The next revalidation (15 s interval) removed it.

`node --test tests/client/inbox-screen.test.mjs`: 32 pass, 0 fail. Thus no installed test covers this order.

**Severity.** MAJOR, because a covered, reachable input gives a wrong result. AC19 says "After a withdrawal, the next successful revalidation removes each publication link, alert fact and offer link that needed the support", and E150 names the three views. The input is real: two reads of one event overlap, and Probe 2 needs only two clicks. I do not vote BLOCKER: the usual E150 order passes, the state corrects itself at the next successful revalidation, and the restored values are links and historical values, not source text.

**Correction instruction**
- Behaviour: an answer of an inspector read changes nothing when a read with a higher number was already applied to the inspector, or when its number is below the floor of the last receipt. This applies to each path that writes the inspector values: the `show` callback in `openInspector`, and the success and `not_found` callbacks in `rereadInspector`. Basis: AC19 (the sentence above and the row "NR2 (page or inspector)"), E150, and R1 of AC17, whose rule the inspector must follow outside the reducer.
- A receipt read with the newest number must still replace the inspector values (R5).
- First commit, failing test in `tests/client/inbox-screen.test.mjs`: `E150 an older receipt read does not bring back withdrawn values in the inspector`.
  - Input: `RECORDED.inbox`; NR2 answers `RECORDED.event_task_completion`, then the same body held by a gate (use the `held` option of `setupInbox`), then `RECORDED.eventWithdrawn`. Click `showBeside`, click `markRead`, dispatch `focus`, settle, release the gate, settle.
  - Expected: the inspector has 0 links that start with `/knowledge/publications/` and 0 links that start with `/?view=offer`, before and after the release.
- Second test in the same commit: `an older receipt read does not replace the attention of a newer one in the inspector`.
  - Input: `markRead`, then `markUnread`; the receipt read of the first command is held and released last.
  - Expected: the inspector offers `markUnread` for no item and `markRead` for this item, as the list does.
- Scope: `src/smi_review/static/client/inbox.mjs` and its test. Do not change `inbox-form.mjs`, the model checker constants, `freshness.mjs` or the server. S29-D9(5) (the reducer floor and page numbers) stays.
- Non-binding: one helper that holds the newest applied number in the inspector entry and that the three callbacks share.
- Non-binding note, not a candidate: `reread` checks the lease only before its read. I saw values return after a lease end and after a 404, but only with a read pending for longer than the 10 s client limit or with a 404 that the product does not give for an existing event. I do not claim a reachable failure there.

## C2: REAL, MINOR

**Cause.** `src/smi_notifications/store.py:692-712`. The three predicates check the key set and JSON types. They do not check the value of a text or the sign of an integer. `_duplicate` (line 356) then returns the damaged receipt.

**Own reproduction.** Managed run `validator-20261228172629-27350`, 1 passed (the probe prints and does not assert the verdict). The probe sends NC1, NC3 and NC2 through the API, damages one leaf of the saved receipt by SQL, and repeats the equal request. It used four values for each leaf: `zz`, `-1`, a text of 1,100,000 characters, and an object.
```text
LEAF NC1 event_id text DAMAGE RETURNED              LEAF NC1 event_id 1.1MB HTTP 503 unavailable
LEAF NC1 attention.changed_at text DAMAGE RETURNED  LEAF NC1 attention.changed_at 1.1MB HTTP 503 unavailable
LEAF NC3 delivery_id text DAMAGE RETURNED           LEAF NC3 delivery_id 1.1MB HTTP 503 unavailable
LEAF NC3 original_id text DAMAGE RETURNED           LEAF NC3 original_id 1.1MB HTTP 503 unavailable
LEAF NC3 message_id text DAMAGE RETURNED            LEAF NC3 message_id 1.1MB HTTP 503 unavailable
LEAF NC3 number negative DAMAGE RETURNED
LEAF NC2 version negative DAMAGE RETURNED
LEAF NC2 frontier_at text DAMAGE RETURNED           LEAF NC2 frontier_at 1.1MB HTTP 503 unavailable
```
Each other leaf and value was rebuilt correctly, the closed `state` sets included.

**Severity.** MINOR, because the input is only synthetic. The failing row is AC14: "When the saved receipt of an equal repeated request cannot be read, the answer is `duplicate` with a receipt from the current rows"; E208 adds "never 503". The only writer of `notification_requests.receipt` is `Notifications._record`, and it writes none of these values.

**Correction instruction**
- Behaviour: a saved receipt is returned only when each leaf has a form that its command writes. Otherwise the answer is the existing rebuild from the current rows, with status 200 and no write. Basis: AC14, E208, S29-G-Q6. Layers: `_time_or_marker`, `_attention_receipt`, `_channel_receipt`, `_reissue_receipt`.
  - `event_id`, `delivery_id`, `original_id`: a canonical lowercase UUID text (`canonical_uuid` gives the same text).
  - `changed_at`, `frontier_at`: a UTC time text of the form that `shown_time` writes, or the unreadable marker. Null stays accepted as it is now.
  - `version`: an integer from 1 to `MAX_VERSION` + 1. `number`: an integer from 1; `max_reissues` allows at most 10.
  - `message_id`: the form that `contracts.message_id` writes, with a bounded length.
- A valid saved receipt must stay unchanged also after the state changed (E95, AC14 "also after the state changed"). Do not compare a saved `state`, `version`, `number` or time with the current rows.
- First commit, failing test in `tests/test_s29_commands.py`: `test_e208_a_damaged_leaf_of_a_receipt`, with the fixture `uncertain` and the helper `paths`.
  - Input: for each command, save its receipt, then put each value of the table above into its leaf by SQL (one leaf at a time), and repeat the equal request.
  - Expected: 200, `{**receipt, 'status': 'duplicate'}`, and equal `table_texts` of `NOTIFICATION_TABLES` before and after.
  - Keep the three existing E208 inputs, and keep a control that an undamaged receipt of an older state returns as saved.
- Scope: the predicates in `store.py` and the test. No schema change, no new reason code, no change of `_saved`, the request digest or the rebuild rule.
- Non-binding: the exact regular expression and length limit of `message_id`; a check that `event_id` equals the target of the request.

## C3: REAL, MINOR

**Cause.** `docs/monitoring.md:439` says the inbox lists engagement notifications "after the volume and the semantic notifications". `docs/monitoring.md:564` says it lists semantic shift notifications "after the engagement notifications". The code merges all owners by time: `src/smi_review/inbox_reads.py:224-228`.

**Own evidence.**
- The recorded NR1 body from the real producers has engagement before controversy and volume:
```text
task_completion@2026-10-28T09:00:00+00:00 | engagement@2026-10-28T07:30:11+00:00 | controversy@2026-10-28T07:30:11+00:00 | volume@2026-10-28T07:30:11+00:00 | semantic_shift@2026-10-28T07:30:11+00:00
```
- E108 and E109 of `tests/test_s29_reads.py` and the E233 tests pass (managed run `validator-20261228172710-31725`, 3 passed). So the total order by time is the tested behaviour, and E233 does not find these two lines.
- At the base, `src/smi_review/app.py:259-260` joined volume, controversy, engagement and shift in that order. The sentences were correct there; S29 made them wrong. S29 changed the two equal sentences of `docs/local-review.md` and not these.
- My search over the tracked files without `.scratch` found no other instance.

**Severity.** MINOR: "doc drift that misstates behaviour". The failing requirement is AC13, "newest `created_at` first ... then owner event ID descending, then the order of the definition list", and AC21, which lists `docs/monitoring.md` as a changed document. The input is real: each reader of the guide sees the two sentences.

**Correction instruction**
- Behaviour: the two sentences say that the inbox N1 lists these alerts by time in its one list. Keep the labels "X engagement alert" and "Semantic shift X alert". The sentences at `docs/local-review.md` for the same two methods are a correct model. Basis: AC13, AC21.
- First commit, failing test in `tests/test_s29_docs.py`: `test_no_active_document_states_an_inbox_order_by_method`.
  - Input: each sentence of `docs/monitoring.md` and of the six files that `test_e233_each_inbox_line_describes_n1_or_an_owner_method` reads.
  - Expected: no match of the pattern that this test already uses (`after the (?:volume|semantic|engagement)[^.]*notifications`). At the review head it matches the two lines of `docs/monitoring.md`.
- Scope: the two sentences and the test. `notifications(actor)` keeps its bound of 100 and its text. No code change and no other document. Do not make the existing E233 assertions weaker.
- Non-binding: apply the pattern to all active documents of AC21 in place of the seven files.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
