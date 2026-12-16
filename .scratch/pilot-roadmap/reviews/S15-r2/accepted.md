# S15 round 2 accepted findings (reviews/S15-r2/)

Tally: `python3 tools/tally.py reviews/S15-r2` (2 Claude-voter votes of the fallback lead and 1 Validator vote for each candidate). No Answerer decision. Harness v2.1 section 4.2: round 2 corrects only accepted MAJOR and BLOCKER findings. Every accepted MINOR finding is a known issue (reviews/S15-known-issues.md). Binding lines: reviews/S15-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | BLOCKER | fix (class with C6) |
| C2 | MAJOR | MAJOR | fix |
| C3 | MAJOR | MAJOR | fix |
| C4 | MINOR | MINOR | known issue |
| C5 | MINOR | MINOR | known issue |
| C6 | MINOR | MINOR | fix with the C1 class (same root cause) |
| C7 | MINOR | MINOR | known issue |

Series rule (v2.1 4.2): rounds 1 and 2 accepted draft-state findings in `composer.mjs` and `conversations.mjs` (round 1 C1 and C2; round 2 C1, C3 and C6). The correction must change the method, not add one more variant. See implementor/S15-stepback.md.

## Validator correction instructions

### C1
**CORRECTION INSTRUCTION (class C1 + C6: the composer takes the server draft state from a send receipt).**
- Behaviour, binding (AC4, AC14, S15-G18, E93):
  1. After an accepted or duplicate send, no automatic or leave save may replace a stored draft that this tab did not write or read.
  2. When the stored draft is another non-empty text, the normal conflict flow shows with its two actions, and the server text stays until the person selects one.
  3. When the send emptied the draft, the next text saves as now, with no conflict (E90).
  4. The round 1 C2 result stays: after a resend with an older version, the sent text of this tab does not stay as the draft.
- Layers: `sendAccepted`, `logLoaded`, `draftDue`, `threadLeave`/`pageLeave` and `canSave` in `composer.mjs`; `sendTurn` and the CR2 `show` in `conversations.mjs`. `show` already dispatches `logLoaded` with the CR2 draft, and `sendTurn` already refreshes CR2 after the receipt.
- Non-binding way (trialled): after `sendAccepted` on the branch `body.draftVersion === state.version`, hold saves until a `logLoaded` confirms the draft. Empty draft text: take its version and save a newer text. Non-empty draft text: go to the conflict state.
  - Hazard 1: `freshness.refresh` returns a read that is already in flight, so the CR2 result can be older than the receipt. Ignore a draft version below the receipt version and read again.
  - Hazard 2: typing is possible between the receipt and the CR2 result. Keep the `due` or `leaving` intent for that time.
  - Hazard 3: after `close()` no CR2 read runs, so a text typed in that short time is not saved. If this way is selected, record that as a known limit. Do not save blindly there.
- A change of the receipt (for example `draft_version` null when the draft did not change) is another way, but it changes a pinned server result. It needs a coordinator decision.
- Failing tests to commit first:
  - `tests/client/conversations.test.mjs`, `E93: a send does not let the next save replace a draft that another tab stored`. Input: the thread loads with an empty draft at version 0; the stub server then holds `long unsent note of tab B` at version 1 (second case: version 2; third case: the first CC2 is lost before the server, B saves, Enter again); send `question of A`; type `n`; tick 1,000 ms. Expected: the server text is still the text of tab B, the conflict message and both actions show, and the box holds `n`. Control with no save in B: one CC5 `n` at version 1 and no message.
  - `tests/client/composer.test.mjs`, `AC14: after sendAccepted a different stored draft gives the conflict state`. Input: `input 'q'`, `send r1`, `sendAccepted {draftVersion: 1}`, `input 'n'`, `logLoaded {head: 1, draft: {state: 'saved', version: 1, text: 'B'}}`, `draftDue`. Expected: no `saveDraft` effect, `conflicted` true. Control with an `empty` draft: one `saveDraft` of `n` with `expectedVersion` 1.
  - The C6 test below.
- Scope limits: client only, plus the `composer.mjs` paragraph of `src/smi_review/static/client/AGENTS.md` and the draft bullet of `docs/local-review.md`. No change of `Conversations.send`, of the receipt or of the request digest. No new poll and no browser storage. Keep the round 1 C1 and C2 tests green.

### C2
**CORRECTION INSTRUCTION (C2).**
- Behaviour, binding (AC13, E75, AC15 for the link of the old page): when a shown answer reaches its final state, the gap, the enrichment link and the journeys on the screen agree with AR3 for that final answer, without a page load. This applies to the log turn and to the standalone answer page. The rule "there is no other polling" stays: use only the CR2 and CR4 reads that the screen already makes as the trigger.
- Behaviour for a later withdrawal, when the turn state becomes `unavailable`: AR3 then gives `published_support_unavailable`, so a new AR3 read at that state change is consistent with AC12 and AC13. No row states it. I mark it as non-binding, but the same trigger covers it.
- Non-binding way (trialled): read AR3 when the pair (answer ID, turn state) changes and the state is final; on the standalone page, when `status` or `usable` of CR4 changes. Make sure that an older AR3 response cannot replace a newer one. My trial does not handle that order.
- Failing tests to commit first, in `tests/client/conversations.test.mjs`:
  - `AC13: the gap shows when an answer that was in progress ends`. Input: CR2 gives turn T1 `preparing` with `answer_id` A, then `partial`; AR3 gives gap null while the turn is `preparing`, then `missing_published_information`; tick 3,000 ms. Expected: the gap text of that code and one `[data-link="enrichment"]`. After 60,000 ms more, no further AR3 read.
  - `AC13: the standalone answer shows the gap when the answer ends`. Input: CR4 `in_progress`, then `empty`, with the same AR3 change; two revalidations. Expected: the same gap text and link.
  - Control: a turn that is final at the first read makes exactly one AR3 read.
- Scope limits: `conversations.mjs` (`turnView`, `research`, `openAnswer`) and its docstring "One read for each answer". No change of AR3, of `_gap` or of CR2. S15-H1 stays: no task status text and no generated prose.

### C3
**CORRECTION INSTRUCTION (C3).**
- Behaviour, binding (AC13, AC14, S15-G20): a page leave (`pagehide`, hidden, a link that leaves the screen, `close()`) applies to every thread that the page holds in memory. A thread with a save or a send in flight then makes its follow-up save with `keepalive: true`. At most one save is in flight for each thread. A thread with no changed text sends nothing (E94).
- Layer: `pageLeave` in `conversations.mjs`. The reducer already changes `leaving` from `thread` to `page`, so `composer.mjs` needs no change.
- Non-binding way (trialled): dispatch `pageLeave` to each entry of `memory`.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC14: a page leave reaches a thread that is not active`. Input: for each of the four leave kinds, with a held CC5 (`older`, then `newest` typed) and with a held CC2 that ends `uncertain`; select thread C2 before the leave; then release the request. Expected: the last CC5 of thread C holds the newest text with `keepalive` true, and never two in flight. Controls: a thread switch alone keeps `keepalive` false; an untouched second thread sends no CC5.
- Scope limits: client only. The known limit of a page that the browser destroys stays as it is.

### C6 (fixed with the C1 class)
**CORRECTION INSTRUCTION (C6).** Use the class instruction of C1, with these additions:
- Behaviour: when the resend is accepted or `duplicate` and CR2 shows an empty stored draft, no different draft exists. The conflict message and state end, and automatic saves start again. When CR2 shows a non-empty different draft, the conflict stays (S15-G18).
- Non-binding: also avoid the false message before the resend, for example by a CR2 read before the conflict text shows while a send outcome is unknown. My trial does not do this.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `E89: a conflict that the same lost send caused ends with its duplicate receipt`. Input: the server accepts CC2 and the response is lost; tick 1,000 ms (the CC5 gets 409); Enter again (`duplicate`); CR2 gives an empty draft at version 1; type `next note`; tick 1,000 ms. Expected: one turn, no conflict message after the receipt, and one CC5 `next note` at version 1. Control: another tab stored `B` after the send, so the conflict stays and the server text stays `B`.
- Scope limits: as for C1. Do not remove the save after a failed send, because AC13 needs it.

