# S15 step-back note before round 3

Ticket: S15-stepback. Code head `3f7c1f6b` (worktree head `16cce90d`). No product code changed.
Inputs: `reviews/S15-r2/accepted.md`, `candidates.md` and `validator-vote.md` at `coord/pilot-roadmap` `50ddbae2`, and `reviews/S15-r1/accepted.md`.
Lessons applied: IMPLEM-001, 010, 011, 015, 017, 019, 022, 023. Catalog classes: C2, C6.10, C8.

## Recommendation

Change the method. The composer must write to the stored draft only with a draft version and text that it observed together (a CR2 read or its own CC5 receipt), never with a version from a send receipt. One function makes this check for every save and every send. A bounded checker of all event orders becomes a committed test. C2 and C3 get one shared reader and one page-wide leave. Cost: one correction round and one review round.

## 1. What the open findings have in common

Round 3 must fix C1, C2, C3 and C6. C4, C5 and C7 are known issues and are not in this plan.

| Finding | What the client assumes | When that is false |
| --- | --- | --- |
| r1 C2, r2 C1, r2 C6 | A send receipt tells what the stored draft is | Another tab saved, or the response of the same send was lost |
| r1 C1, r2 C3 | A leave concerns the active thread at the time of the event | A request is in flight, or it belongs to a thread that is not active |
| r2 C2 | One AR3 read for an answer ID is sufficient | The answer is `in_progress` at that read |

In each case the client keeps a conclusion from one event and does not check it again when the state behind it changes. The draft findings (first two rows) are the series of the v2.1 rule: the same class in the same two files in two rounds. C2 has the same shape but a separate cause.

**One more loss path, which no round lists.** After a send, the next **send** also carries the guessed version. The server then empties the draft of tab B in the CC2 transaction (`src/smi_assistant/conversations/store.py:354`). Steps: A sends while B has a saved draft; A types a second question and presses Enter. The server text is then `""`, and A shows no conflict. I reproduced this on the real screen module with a stub server (probe `P-NEW`). A correction that only holds the saves does not stop it.

## 2. Can the current approach satisfy the contract?

**No, for the draft state.** AC14, S15-G18 and E93 require a different result for two cases that give the same receipt:

| | Server before the send of A (`draft_version` 0) | Receipt | Stored draft after | Correct next step |
| --- | --- | --- | --- | --- |
| Case 1 | version 0, empty | `draft_version` 1 | empty | save at version 1 |
| Case 2 | version 1, text of tab B | `draft_version` 1 | text of tab B | show the conflict |

No rule that reads only the receipt can separate these cases. Thus one more branch in `sendAccepted` cannot close the class. Round 1 added such a branch.

The evidence is a checker (Appendix A). It runs the real reducer against a model server, a second tab and a lossy network, and explores every order of the events in a budget. Default budget: 2 inputs, 2 sends, 1 save of tab B, 1 lost request or response, 1 thread switch, 1 page leave and 1 CR2 poll.

| Violations (number of states) | Current code | Replacement |
| --- | --- | --- |
| A save replaces the text of tab B | 3,536 | 0 |
| A send empties the text of tab B | 432 | 0 |
| The sent text stays as the stored draft (thread not active) | 56 | 0 |
| A false conflict stays after the receipt of the send (C6) | 291 | 0 |
| States explored | 163,758 | 4,227,106 |

Two more budgets (a conflict choice; two saves of tab B) give the same result: the current code loses the text of tab B in 697 and 699 states, the replacement in 0. With a conflict choice, 6 states of the replacement still show an old result (section 3.5). The C6 count comes from a copy of the checker with one more flag (was there a receipt after the 409).

**C2 and C3:** the contract can be satisfied with small changes, but not with one more guard at each site. Each needs one shared function that all its sites call.

## 3. The different approach

### 3.1 Design

**A. Observed pair (C1, C6, the new send path).** `version` and `saved` are one fact: the stored draft that this tab observed.

| Source | Is it an observation? |
| --- | --- |
| CR2 read (first load, `logLoaded`) | Yes |
| CC5 receipt of this tab (`draftSaved`) | Yes: the server stored this text at this version |
| CC2 receipt (`sendAccepted`) | Only when its version equals the observed version. If not, it gives only the lowest version that a later CR2 read must have (`floor`) |
| CC5 409 (`draftConflict`) | No |

Rules:
1. While `floor` is set, no save starts, and a send carries `draft_version: null`. The API accepts null already (`conversation_reads.py:216`), and the server then does not change the draft.
2. One function (`flush`) is the only way to a save for the timer and for each leave. With an observed pair it saves. Without one it keeps the intent and asks for one CR2 read.
3. The first CR2 draft at `floor` or above decides. Empty text, the text just sent, or the text of a save with no known result: take the pair, end a conflict of the same send (C6), and make the waiting save. Any other text: the conflict state, and nothing is written.
4. The server compares versions, so a save with an old observed pair gets a 409. Old data can cause a false message but not a loss.

**B. Own CR2 read for a draft decision.** `readLog` gets `direct: true` when a save or a conflict choice waits. The screen then makes its own CR2 read, also for a thread that is not active and after `close()`. Today that effect is dropped for such a thread. The normal path adds no read: the CR2 refresh after the receipt gives the answer. This is not a poll.

**C. Page leave (C3).** `pageLeave` goes to every entry of `memory`. `threadLeave` stays on one thread.

**D. One research reader (C2).** `researchView(part)` replaces the two one-time guards (`researched` and `researchedOnce`). It reads AR3 when the answer ID or the state changes (for CR4: `status` and `usable`), and it ignores a response that is older than the newest request. CR2 and CR4 stay the only triggers. It also closes one more instance: a turn that leaves the log and comes back has an empty research part today.

### 3.2 Files

| File | Change |
| --- | --- |
| `src/smi_review/static/client/composer.mjs` | A (sketch: 52 lines added, 25 removed) |
| `src/smi_review/static/client/conversations.mjs` | B, C, D (sketch: 25 added, 8 removed) |
| `tests/client/composer.test.mjs`, `tests/client/conversations.test.mjs` | New tests (S15 files) |
| `tests/client/composer-check.mjs` (new) | The checker, used by `composer.test.mjs` |
| `src/smi_review/static/client/AGENTS.md`, `docs/local-review.md` | The composer paragraph, the draft bullet and the AR3 sentence |
| `.scratch/pilot-roadmap/contracts/S15-contract.md` | AC13 (leave, AR3 read), AC14 (send version, draft saves, `logLoaded`), new rows |

No change of a server module, a receipt, a schema, a catalog text or an existing (pre-S15) test.

### 3.3 Migration of existing behaviour

- There is no stored client state, so no data migration is necessary.
- Kept: the events and effects of AC14, the 1,000 ms delay, the exact resend, the round 1 C1 and C2 results, and the immediate conflict message on a 409 (S15-G18).
- Changed: (1) the first save after a send waits for the CR2 result; (2) a second send before that result carries `draft_version: null`; (3) an answer that was in progress gets a second AR3 read.
- The sketch passes every existing client test that the unpatched copy passes (211 of 215). The other 4 fail on both copies, because the scratch copy does not hold the files that they read.

### 3.4 Test plan

Each failing test is committed before its fix.

1. `composer-check.mjs` in `composer.test.mjs`: no loss of the text of tab B, no sent text left as the draft, and no false conflict after a receipt. The budget without a lost response takes less than 1 s on the current code and finds both loss paths (147 and 23 states). The larger budgets run one time before handoff, and the report gives their counts.
2. The Validator tests of C1 (three cases and the control), C2 (log, standalone and control), C3 (four leaves, with a save and with a send, and the controls) and C6 (with and without tab B).
3. Three added tests: the next send does not empty the draft of tab B; an older AR3 response does not replace a newer one; a turn that comes back shows its research part.
4. One structural test: no save effect starts while `floor` is set, for each event type in each reachable state of the checker.
5. The round 1 tests stay as they are. Then Node, the static checks, the recorder and one full serial suite.

I ran items 2 and 3 as 13 scratch probes on the real screen module with a stub server. Current code: 2 passed (a control and the late-note case), 11 failed with the reported symptoms. Replacement: 13 passed. I did not run a real browser or the real server.

### 3.5 What stays open

| Case | Result | Plan |
| --- | --- | --- |
| A CC5 response is lost, then the next save gets a 409 | The conflict message shows, but no other tab wrote. No loss | Known issue: S15-G18 stops saves on each conflict with no exception |
| A CC2 response is lost, then a changed text is sent or saved | Same | Same |
| The CR2 read for a waiting save fails | The text stays in the box until the next CR2 read | Known limit, no loss while the page is open |
| The browser destroys the page before that read ends | The text typed after the receipt is not saved | Extends the recorded known limit (Validator hazard 3) |
| A conflict choice uses a CR2 read that started before the click (6 states) | An old text or a false conflict shows; the next save gets a 409. No loss | Fix in round 3: the choice accepts only its own read. The sketch does not do this yet, so this fix is not tested |
| The CR2 read for a conflict choice fails | The choice waits for the next CR2 read, as today | No change |

Design limit found in the trial: a second CR2 read for an old result must have a limit of one for each receipt. Without it, a server that always answers below `floor` (a static stub, a restored database) causes an endless loop.

### 3.6 Cost in rounds

One correction round and one review round (round 3). The full suite takes about 1 h 45 min of that round (the last run took 1:43:17). One more patch of the current method is smaller, but section 2 shows that it cannot close the class, so I expect a further round after it.

## 4. Recommendation and items for the coordinator

Use the approach of section 3 for C1, C2, C3 and C6 in one correction ticket. Include the new send path in the C1 class: the cause is the same and the result is also a lost text.

Items to settle in that ticket, each with my default:
1. **Contract text.** AC14 says that a send "uses the new draft version". Default: add "or null while the stored draft is not known".
2. **Holdout tests.** A reducer-only test that goes `sendAccepted`, `input`, `draftDue` and expects a save with no `logLoaded` between them asserts the false premise. Default: the holdout owner checks for such a row before the gate. I did not look at the holdout tests.
3. **False conflict with no receipt** (the first two rows of 3.5). Default: known issue. A correction needs an Answerer decision on S15-G18.

## Appendix A: the checker

Run: `node check.mjs <composer.mjs> [--lost 0 --polls 0 --pages 0 | --acts 1 --pages 0 --polls 0 | --bsaves 2 --leaves 0 --pages 0]`.

```js
// Exhaustive bounded check of a composer reducer against a model server and a second tab.
// node check.mjs <composer.mjs> [--lost N] : explores every order of the events in the budget.
import {pathToFileURL} from 'node:url';
const {initialComposer, reduceComposer} = await import(pathToFileURL(process.argv[2]).href);
const arg = (name, def) => { const i = process.argv.indexOf(name); return i < 0 ? def : Number(process.argv[i + 1]); };
const BUDGET = {input: arg('--inputs', 2), send: arg('--sends', 2), b: arg('--bsaves', 1), lost: arg('--lost', 1), leave: arg('--leaves', 1), page: arg('--pages', 1), poll: arg('--polls', 1), act: arg('--acts', 0)};
const clone = value => JSON.parse(JSON.stringify(value));
const draftOf = s => ({state: s.text === '' ? 'empty' : 'saved', version: s.v, text: s.text});
const start = () => ({st: initialComposer({state: 'empty', version: 0, text: ''}, 0), timer: false, active: true, net: [], n: 0,
  s: {v: 0, text: '', by: null, head: 0, reqs: {}}, ok: -1, left: {...BUDGET}, loss: null, lostSave: false, foreignEver: false, reads: 0});
function apply(w, event) {
  const was = w.st.resolving ?? null;
  const {state, effects} = reduceComposer(w.st, event);
  w.st = clone(state);
  if (event.type === 'logLoaded' && was) w.ok = event.draft.version; // the person chose, after this CR2 value
  for (const e of effects) {
    if (e.kind === 'schedule') w.timer = true;
    else if (e.kind === 'cancelSchedule') w.timer = false;
    else if (e.kind === 'send') w.net.push({k: 'cc2', id: e.requestId, body: clone(e.body), done: null});
    else if (e.kind === 'saveDraft') w.net.push({k: 'cc5', text: e.text, v: e.expectedVersion, done: null});
    else if (e.kind === 'readLog') { if (e.direct) { w.reads++; w.net.push({k: 'cr2', direct: true, done: null}); } else viewRead(w); }
  }
}
function viewRead(w) { if (w.active && !w.net.some(r => r.k === 'cr2' && !r.direct)) w.net.push({k: 'cr2', direct: false, done: null}); }
function commit(w, r) {
  const s = w.s;
  const destroys = how => { if (s.by === 'B' && s.text !== '' && w.ok !== s.v) w.loss = `${how} replaced the text of tab B`; };
  if (r.k === 'cr2') r.done = {head: s.head, draft: draftOf(s)};
  else if (r.k === 'cc5') {
    if (r.v !== s.v) r.done = {conflict: true};
    else { destroys('a CC5'); s.v++; s.text = r.text; s.by = 'A'; r.done = {version: s.v}; }
  } else if (s.reqs[r.id]) r.done = {draftVersion: s.v};
  else if (r.body.expectedHead !== s.head) r.done = {headConflict: true};
  else {
    s.reqs[r.id] = true; s.head++;
    if (r.body.draftVersion !== null && r.body.draftVersion === s.v) { destroys('a CC2'); s.v++; s.text = ''; s.by = null; }
    r.done = {draftVersion: s.v};
  }
}
function respond(w, i, lost) {
  const [r] = w.net.splice(i, 1);
  if (r.k === 'cr2') { if (!lost && (r.direct || w.active)) apply(w, {type: 'logLoaded', ...r.done}); return; }
  if (lost) { if (r.k === 'cc5') { w.lostSave = true; apply(w, {type: 'draftFailed', outcome: 'uncertain'}); } else apply(w, {type: 'sendFailed', outcome: 'uncertain'}); return; }
  if (r.k === 'cc5') apply(w, r.done.conflict ? {type: 'draftConflict'} : {type: 'draftSaved', version: r.done.version});
  else if (r.done.headConflict) apply(w, {type: 'sendConflict'});
  else { apply(w, {type: 'sendAccepted', draftVersion: r.done.draftVersion}); viewRead(w); }
}
function moves(w) {
  const out = [], add = (name, fn) => out.push([name, fn]);
  const use = (key, name, fn) => { if (w.left[key] > 0) add(name, x => { x.left[key]--; fn(x); }); };
  if (w.active) {
    use('input', 'A types', x => apply(x, {type: 'input', text: 'a' + (++x.n)}));
    if (w.st.text !== '' && !w.st.locked) use('send', 'A sends', x => apply(x, {type: 'send', requestId: 'r' + (++x.n)}));
    use('leave', 'A selects another thread', x => { apply(x, {type: 'threadLeave'}); x.active = false; x.net = x.net.filter(r => r.k !== 'cr2' || r.direct); });
    use('poll', 'CR2 poll starts', viewRead);
    if (w.st.conflicted && w.st.resolving === null) { use('act', 'A keeps mine', x => apply(x, {type: 'conflictKeepMine'})); use('act', 'A loads saved', x => apply(x, {type: 'conflictLoadSaved'})); }
  } else add('A reopens the thread', x => { x.active = true; viewRead(x); });
  use('page', 'page leave', x => apply(x, {type: 'pageLeave'}));
  use('b', 'B saves', x => { x.s.v++; x.s.text = 'B' + x.left.b; x.s.by = 'B'; x.foreignEver = true; });
  if (w.timer) add('1,000 ms pass', x => { x.timer = false; apply(x, {type: 'draftDue'}); });
  w.net.forEach((r, i) => {
    const label = r.k.toUpperCase() + (r.k === 'cc5' ? ` '${r.text}'@${r.v}` : r.k === 'cc2' ? ` '${r.body.input}' draft_version ${r.body.draftVersion}` : '');
    if (r.done === null) { add(`server runs ${label}`, x => commit(x, x.net[i])); if (r.k !== 'cr2') use('lost', `${label} never arrives`, x => { respond(x, i, true); }); }
    else { add(`reply of ${label}`, x => respond(x, i, false)); use('lost', `reply of ${label} is lost`, x => respond(x, i, true)); }
  });
  return out;
}
const RULES = {
  loss: w => w.loss,
  falseConflict: w => quiet(w) && w.st.conflicted && (w.st.floor ?? null) === null && !w.foreignEver && !w.st.retry ? `a conflict shows and no other tab wrote (${w.lostSave ? 'after a lost CC5 reply' : 'no CC5 was lost'})` : null,
  foreignNotShown: w => quiet(w) && !w.active && w.st.text === '' && !w.st.conflicted && w.s.by === 'A' && w.s.text !== '' ? 'another thread is open and the sent text stays the stored draft' : null,
  proof: w => quiet(w) && (w.st.floor ?? null) !== null && w.st.text !== w.st.saved ? 'the save waits for the next CR2 read' : null,
  unsaved: w => quiet(w) && w.active && !w.st.conflicted && (w.st.floor ?? null) === null && !w.lostSave && !w.st.retry && w.s.by !== 'B' && w.st.text !== w.s.text ? 'the box text is not the stored draft' : null,
  stuck: w => quiet(w) && (w.st.locked || w.st.saving || w.st.resolving !== null) ? 'the composer waits for nothing' : null,
};
const quiet = w => w.net.length === 0 && !w.timer;
const seen = new Map(), queue = [start()], first = {}, counts = {};
seen.set(JSON.stringify(queue[0]), null);
let edges = 0;
for (let head = 0; head < queue.length; head++) {
  const w = queue[head], key = JSON.stringify(w);
  queue[head] = null;
  let bad = false;
  for (const [rule, test] of Object.entries(RULES)) { const text = test(w); if (text) { bad = true; const k = `${rule}: ${text}`; counts[k] = (counts[k] ?? 0) + 1; first[k] ??= key; } }
  if (w.loss) continue;
  for (const [name, fn] of moves(w)) {
    const next = clone(w); fn(next); edges++;
    const k = JSON.stringify(next);
    if (!seen.has(k)) { seen.set(k, [key, name]); queue.push(next); }
  }
}
console.log(JSON.stringify({budget: BUDGET, states: seen.size, steps: edges, violations: counts}));
for (const [rule, key] of Object.entries(first)) {
  const path = []; for (let k = key; seen.get(k); k = seen.get(k)[0]) path.unshift(seen.get(k)[1]);
  console.log(`\n${rule}\n  shortest: ${path.join(' > ')}`);
}
```

## Appendix B: the trial replacement

A feasibility sketch on a scratch copy, not a reviewed correction.

```diff
--- a/composer.mjs
+++ b/composer.mjs
@@ -60,6 +60,7 @@
 const SCHEDULE = Object.freeze({kind: 'schedule', delayMs: DRAFT_DELAY_MS});
 const CANCEL = Object.freeze({kind: 'cancelSchedule'});
 const READ = Object.freeze({kind: 'readLog'});
+const PROVE = Object.freeze({kind: 'readLog', direct: true});
 const CONSUME = Object.freeze({kind: 'consumeKey'});
 
 /** The server draft text of a CR2 draft: the text of a `saved` draft, else the empty text. */
@@ -73,12 +74,25 @@
   const text = draftText(draft);
   return freeze({text, saved: text, version: plain(draft) ? version(draft.version) : null, head: version(head), composing: false,
     locked: false, message: plain(draft) && draft.state === 'expired' ? 'expired' : tooLong(text) ? 'tooLong' : null, conflicted: false,
-    resolving: null, saving: null, due: false, leaving: null, waiting: null, sending: null, retry: null});
+    resolving: null, saving: null, due: false, leaving: null, waiting: null, sending: null, retry: null,
+    floor: null, again: false, sent: null, attempt: null});
 }
 
 const result = (state, effects = []) => ({state: freeze(state), effects: Object.freeze(effects)});
-const canSave = state => !state.conflicted && !state.saving && !state.locked && state.resolving === null && !tooLong(state.text)
-  && state.text !== state.saved;
+/** An unsaved text that no request and no open choice holds back. While `floor` is set, the stored draft is not known yet. */
+const unsaved = state => (!state.conflicted || state.floor !== null) && !state.saving && !state.locked && state.resolving === null
+  && !tooLong(state.text) && (state.text !== state.saved || (state.floor !== null && state.attempt !== null));
+const canSave = state => unsaved(state) && state.floor === null;
+/** The one way to a save: with an observed pair it starts the save; without one it keeps the intent and asks for a CR2 read. */
+function flush(state, effects, mode) {
+  if (!unsaved(state)) return result(state, effects);
+  if (state.floor !== null) {
+    const leaving = mode === 'timer' ? state.leaving : mode === 'page' || state.leaving === 'page' ? 'page' : 'thread';
+    return result({...state, due: true, leaving}, [...effects, PROVE]);
+  }
+  const started = save(state, mode === 'page');
+  return result(started.state, [...effects, started.effect]);
+}
 /** Start one save of the current text. */
 function save(state, keepalive = false) {
   return {state: {...state, saving: Object.freeze({text: state.text}), due: false, leaving: null},
@@ -89,7 +103,7 @@
   return result({...state, sending: command, waiting: null, retry: null}, [CANCEL, Object.freeze({kind: 'send', ...command})]);
 }
 const command = (requestId, input, state) => Object.freeze({requestId,
-  body: Object.freeze({input, expectedHead: state.head, draftVersion: state.version})});
+  body: Object.freeze({input, expectedHead: state.head, draftVersion: state.floor === null ? state.version : null})});
 
 /** One send attempt of the current text (the Enter key or the send button). */
 function trySend(state, requestId, extra = []) {
@@ -116,14 +130,12 @@
 }
 /** The save that a leave asked for during a save or a send, now that it can go; else `fallback`. */
 function leaveSave(state, effects, fallback) {
-  if (!state.leaving || !canSave(state)) return fallback;
-  const started = save(state, state.leaving === 'page');
-  return result(started.state, [...effects, started.effect]);
+  return state.leaving && unsaved(state) ? flush(state, effects, state.leaving) : fallback;
 }
 /** After a send ends without clearing the text: unlock, then save at once after a leave, else schedule a save of an unsaved text. */
 const unlocked = (state, effects = []) => {
   const next = {...state, locked: false, sending: null};
-  return leaveSave(next, effects, result(next, canSave(next) ? [...effects, SCHEDULE] : effects));
+  return leaveSave(next, effects, result(next, unsaved(next) ? [...effects, SCHEDULE] : effects));
 };
 
 /** Apply one event. Unknown events and events that do not apply change nothing. */
@@ -136,7 +148,7 @@
       const text = event.text;
       const message = tooLong(text) ? 'tooLong' : state.conflicted ? ERROR.CONFLICT : null;
       const next = {...state, text, message};
-      if (state.conflicted || state.resolving !== null) return result(next);
+      if ((state.conflicted && state.floor === null) || state.resolving !== null) return result(next);
       if (tooLong(text) || text === state.saved) return result({...next, due: false}, [CANCEL]);
       return result(next, [SCHEDULE]);
     }
@@ -153,11 +165,13 @@
       if (!state.locked) return result(state);
       const draftVersion = version(event.draftVersion);
       const next = {...state, locked: false, sending: null, retry: null, text: '', leaving: null, message: state.conflicted ? ERROR.CONFLICT : null};
-      if (draftVersion === null) return result(next, [CANCEL]);
       // The server empties the draft in the same transaction when the send carried the current draft version. An exact resend can
       // carry an older version (a save ended after its first try): then the server kept the saved text, and one save empties it
       // at the known version, so a draft that another tab changed gives a conflict and is not overwritten.
-      if (state.sending?.body.draftVersion === state.version) return result({...next, version: draftVersion, saved: ''}, [CANCEL]);
+      if (draftVersion === null || draftVersion !== state.version || state.floor !== null) {
+        const held = {...next, version: draftVersion ?? state.version, saved: '', floor: draftVersion ?? 0, again: false, sent: state.sending?.body.input ?? null};
+        return state.leaving ? flush(held, [CANCEL], state.leaving) : result(held, [CANCEL]);
+      }
       if (!canSave(next)) return result(next, [CANCEL]);
       const started = save(next, state.leaving === 'page');
       return result(started.state, [CANCEL, started.effect]);
@@ -169,15 +183,13 @@
       if (!state.locked) return result(state);
       return unlocked({...state, retry: event.outcome === 'uncertain' ? state.sending : null});
     case 'draftDue': {
-      if (state.conflicted || state.locked || tooLong(state.text) || state.resolving !== null) return result(state);
+      if ((state.conflicted && state.floor === null) || state.locked || tooLong(state.text) || state.resolving !== null) return result(state);
       if (state.saving) return result({...state, due: true});
-      if (state.text === state.saved) return result(state);
-      const started = save(state);
-      return result(started.state, [started.effect]);
+      return flush(state, [], 'timer');
     }
     case 'draftSaved': {
       if (!state.saving) return result(state);
-      const saved = {...state, saved: state.saving.text, saving: null, version: version(event.version) ?? state.version};
+      const saved = {...state, saved: state.saving.text, saving: null, attempt: null, version: version(event.version) ?? state.version};
       if (saved.waiting) return release(saved);
       if ((saved.due || saved.leaving) && canSave(saved)) {
         const started = save(saved, saved.leaving === 'page');
@@ -193,7 +205,7 @@
     case 'draftFailed': {
       if (!state.saving) return result(state);
       // No automatic retry of the failed text; a leave during the save still saves a newer text.
-      const failed = {...state, saving: null, due: false};
+      const failed = {...state, saving: null, due: false, attempt: state.saving.text};
       if (failed.waiting) return release(failed);
       if (failed.text === state.saving.text) return result({...failed, leaving: null});
       return leaveSave(failed, [], result({...failed, leaving: null}));
@@ -201,13 +213,31 @@
     case 'conflictKeepMine':
     case 'conflictLoadSaved':
       if (!state.conflicted || state.resolving !== null) return result(state);
-      return result({...state, resolving: type === 'conflictKeepMine' ? 'keepMine' : 'loadSaved'}, [READ]);
+      return result({...state, resolving: type === 'conflictKeepMine' ? 'keepMine' : 'loadSaved'}, [PROVE]);
     case 'logLoaded': {
       const head = version(event.head) ?? state.head;
       const next = {...state, head};
-      if (next.resolving === null) return result(next);
       const draft = plain(event.draft) ? event.draft : null;
-      const server = {...next, saved: draftText(draft), version: draft ? version(draft.version) : null, conflicted: false, resolving: null};
+      const seen = draft ? version(draft.version) : null;
+      // This CR2 value is older than the receipt: read again one time (a read that starts now is not older), then wait for the next CR2 read.
+      if (next.floor !== null && seen !== null && seen < next.floor) {
+        const wanted = (next.due || next.leaving !== null || next.resolving !== null) && !next.again;
+        return result({...next, again: next.again || wanted}, wanted ? [PROVE] : []);
+      }
+      if (next.resolving === null) {
+        const text = draftText(draft);
+        if (next.floor === null || seen === null) return result(next);
+        if (text !== '' && ![next.sent, next.attempt, next.text].includes(text)) {
+          return result({...next, version: null, saved: '', floor: null, due: false, leaving: null, conflicted: true,
+            message: tooLong(next.text) ? 'tooLong' : ERROR.CONFLICT}, [CANCEL]);
+        }
+        const known = {...next, version: seen, saved: text, floor: null, attempt: null, conflicted: false,
+          message: next.message === ERROR.CONFLICT ? null : next.message};
+        if (next.due || next.leaving || next.text === '') return flush({...known, due: false}, [], next.leaving ?? 'timer');
+        return result(known);
+      }
+      const server = {...next, saved: draftText(draft), version: draft ? version(draft.version) : null, conflicted: false, resolving: null,
+        floor: null, attempt: null};
       if (next.resolving === 'loadSaved') {
         const text = server.saved;
         return result({...server, text, message: tooLong(text) ? 'tooLong' : null}, [CANCEL]);
@@ -219,12 +249,9 @@
     }
     case 'threadLeave':
     case 'pageLeave': {
-      if (canSave(state)) {
-        const started = save(state, type === 'pageLeave');
-        return result(started.state, [CANCEL, started.effect]);
-      }
+      if (unsaved(state)) return flush(state, [CANCEL], type === 'pageLeave' ? 'page' : 'thread');
       // A save or a send in flight: keep the intent; the end of that request saves the newest text.
-      const holds = (state.saving || state.locked) && !state.conflicted && state.resolving === null && !tooLong(state.text);
+      const holds = (state.saving || state.locked) && (!state.conflicted || state.floor !== null) && state.resolving === null && !tooLong(state.text);
       if (!holds) return result(state, [CANCEL]);
       return result({...state, leaving: type === 'pageLeave' || state.leaving === 'page' ? 'page' : 'thread', due: false}, [CANCEL]);
     }
--- a/conversations.mjs
+++ b/conversations.mjs
@@ -159,7 +159,7 @@
   }
   /** After `close()` only the requests of a leave go (a save, or a send that waited for it): no timer, no read, no DOM. */
   function perform(entry, effect) {
-    if (closed && effect.kind !== 'saveDraft' && effect.kind !== 'send') return;
+    if (closed && effect.kind !== 'saveDraft' && effect.kind !== 'send' && !effect.direct) return;
     if (effect.kind === 'schedule') {
       if (entry.timer !== null) timers.clear(entry.timer);
       entry.timer = timers.set(() => { entry.timer = null; if (!closed) dispatch(entry, {type: 'draftDue'}); }, effect.delayMs);
@@ -168,9 +168,15 @@
       entry.timer = null;
     } else if (effect.kind === 'send') sendTurn(entry, effect);
     else if (effect.kind === 'saveDraft') saveDraft(entry, effect);
+    else if (effect.kind === 'readLog' && effect.direct) readDraft(entry);
     else if (effect.kind === 'readLog' && thread?.id === entry.id) thread.view.refresh('explicit');
   }
-  const pageLeave = () => { if (active && !closed) dispatch(active, {type: 'pageLeave'}); };
+  const pageLeave = () => { if (!closed) for (const entry of [...memory.values()]) dispatch(entry, {type: 'pageLeave'}); };
+  async function readDraft(entry) {
+    const response = await api.read(`/conversations/${entry.id}`);
+    if (memory.get(entry.id) !== entry || response.kind !== 'read' || !plain(response.data) || !plain(response.data.draft)) return;
+    dispatch(entry, {type: 'logLoaded', head: response.data.head, draft: response.data.draft});
+  }
 
   async function sendTurn(entry, {requestId, body}) {
     let handle = entry.handles.get(requestId);
@@ -280,9 +286,19 @@
   /** The AR3 research status of one answer (S14 display): the gap and, for each journey, only its approval state, the journey
    * review link and the task screen link when the journey has a task ID (S15-H1: no task status, no generated prose). One read
    * for each answer. */
-  async function research(part, answerId, synthetic) {
+  function researchView(part) {
+    let shown = null, token = 0;
+    return (answerId, synthetic, state) => {
+      const key = [answerId, ...[state].flat()].join('|');
+      if (key === shown) return;
+      shown = key;
+      const mine = ++token;
+      research(part, answerId, synthetic, () => mine === token);
+    };
+  }
+  async function research(part, answerId, synthetic, current) {
     const response = await api.read(`/answers/${answerId}/enrichments?synthetic=${synthetic}`);
-    if (closed) return;
+    if (closed || !current()) return;
     part.clear();
     if (response.kind !== 'read' || !plain(response.data)) { part.add(part.text('p', L.researchUnavailable, {'data-research-state': UNAVAILABLE})); return; }
     const data = response.data, CONTEXT = RESEARCH_DISPLAY.enrichments;
@@ -459,7 +475,6 @@
     if (composer) { composer.reset(); part.add(composer.part.mount); }
     part.add(status.mount);
     const turnViews = new Map();
-    const researched = new Set();
     let pollTimer = null, lastError = null, data = null, shownOnce = false;
     const self = {id, view: null, pages: 1, synthetic: false, cleared: false,
       showReceipt(receipt) {
@@ -513,6 +528,7 @@
       });
       links.add(inspect);
       let state, answerId = null, shownSources = false;
+      const readResearch = researchView(study);
       // CR3 of this turn through its own freshness view; the findings exist only between `show` and `withhold`.
       const freshView = freshness.open({key: `turn-answer:${turnId}`,
         read: ({signal}) => api.read(`/conversation-turns/${turnId}`, {signal}),
@@ -553,8 +569,8 @@
             answerId = turn.answer_id;
             const query = self.synthetic ? '?include_synthetic=yes' : '';
             links.add(leaveLink(links, L.answerLink, `/knowledge/answers/${answerId}${query}`, 'answer'));
-            if (!researched.has(answerId)) { researched.add(answerId); research(study, answerId, self.synthetic); }
           }
+          if (answerId !== null) readResearch(answerId, self.synthetic, turn.state);
         },
         close() { freshView.close(); logPart.release(view); }};
     }
@@ -710,7 +726,8 @@
     const links = part.part('nav', {'data-answer-links': ''});
     ui.add(ui.text('h2', L.answerPage), part.mount);
     part.add(body.mount, links.mount, study.mount);
-    let lastError = null, researchedOnce = false;
+    let lastError = null;
+    const readResearch = researchView(study);
     const view = freshness.open({key: `answer:${id}`,
       read: async ({signal}) => {
         const response = await api.read(`/answers/${id}?synthetic=${synthetic}`, {signal});
@@ -724,7 +741,7 @@
         const turn = plain(value) && plain(value.turn) ? value.turn : null;
         if (turn && uuid(turn.conversation_id)) links.add(leaveLink(links, L.conversationLink, `/knowledge/conversations/${turn.conversation_id}`, 'conversation'));
         links.add(leaveLink(links, L.questionsLink, '/knowledge/questions', 'questions'));
-        if (!researchedOnce) { researchedOnce = true; research(study, id, synthetic); }
+        readResearch(id, synthetic, plain(value) ? [value.status ?? null, value.usable ?? null] : null);
       },
       withhold: outcome => {
         body.clear();
```
