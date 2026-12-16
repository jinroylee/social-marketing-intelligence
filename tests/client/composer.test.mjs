import test from 'node:test';
import assert from 'node:assert/strict';
import {BLANK_CODE_POINTS, DRAFT_DELAY_MS, MAX_TEXT_BYTES, blankCodePoints, initialComposer, isBlank, reduceComposer,
  utf8Bytes} from '../../src/smi_review/static/client/composer.mjs';
import {checkComposer} from './composer-check.mjs';

/** Apply events in order; return the final state and every effect with the index of its event. */
function run(state, ...events) {
  const effects = [];
  for (const [index, event] of events.entries()) {
    const result = reduceComposer(state, event);
    state = result.state;
    for (const effect of result.effects) effects.push({...effect, at: index});
  }
  return {state, effects};
}
const kinds = effects => effects.map(effect => effect.kind);
const sends = effects => effects.filter(effect => effect.kind === 'send');
const saves = effects => effects.filter(effect => effect.kind === 'saveDraft');
const start = (text = '', version = 3, head = 2) => initialComposer({state: text ? 'saved' : 'empty', version, text, saved_at: null, expires_at: null}, head);
const enter = (requestId, changes = {}) => ({type: 'keydown', key: 'Enter', shiftKey: false, isComposing: false, keyCode: 13, requestId, ...changes});

test('BLANK_CODE_POINTS: the frozen contract list; isBlank and utf8Bytes', () => {
  assert.ok(Object.isFrozen(BLANK_CODE_POINTS) && BLANK_CODE_POINTS.every(range => Object.isFrozen(range)));
  const points = blankCodePoints();
  assert.deepEqual(points, [0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x85, 0xA0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003,
    0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200A, 0x200B, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF]);
  assert.deepEqual(points, [...points].sort((a, b) => a - b));
  for (const point of points) assert.ok(isBlank(String.fromCodePoint(point)), point.toString(16));
  assert.ok(isBlank('') && isBlank(' \t\u3000\u200B\uFEFF') && isBlank(42));
  assert.ok(!isBlank('a') && !isBlank(' \u00ADx') && !isBlank('\u200C'));
  assert.equal(utf8Bytes('a'), 1);
  assert.equal(utf8Bytes('한'), 3);
  assert.equal(utf8Bytes('😀'), 4);
  assert.equal(MAX_TEXT_BYTES, 4000);
  assert.equal(DRAFT_DELAY_MS, 1000);
});

test('initialComposer: the loaded draft is the saved text; an expired draft shows its message; no draft is empty', () => {
  const state = start('Kept', 7, 4);
  assert.equal(state.text, 'Kept');
  assert.equal(state.saved, 'Kept');
  assert.equal(state.version, 7);
  assert.equal(state.head, 4);
  assert.equal(state.message, null);
  assert.ok(Object.isFrozen(state));
  assert.equal(initialComposer({state: 'expired', version: 2, text: null}, 1).message, 'expired');
  assert.equal(initialComposer().text, '');
  assert.equal(initialComposer().version, null);
});

test('E70 IME: Enter with isComposing, keyCode 229 or an open composition never sends; compositionend then Enter sends', () => {
  const typed = run(start(), {type: 'input', text: '안녕'}).state;
  for (const event of [enter('r1', {isComposing: true}), enter('r1', {keyCode: 229})]) {
    const {state, effects} = run(typed, event);
    assert.deepEqual(sends(effects), []);
    assert.equal(state.locked, false);
    assert.ok(!kinds(effects).includes('consumeKey'));
  }
  const composing = run(typed, {type: 'compositionstart'}, enter('r1'));
  assert.deepEqual(sends(composing.effects), []);
  const ended = run(composing.state, {type: 'compositionend'}, enter('r2'));
  assert.equal(sends(ended.effects).length, 1);
  assert.equal(sends(ended.effects)[0].requestId, 'r2');
  assert.equal(sends(ended.effects)[0].body.input, '안녕');
  assert.ok(kinds(ended.effects).includes('consumeKey'));
  assert.equal(ended.state.locked, true);
});

test('E70: Shift+Enter is a newline and sends nothing; a multi-line text sends exactly', () => {
  const text = 'line one\nline two\n\n  indented';
  const shifted = run(start(), {type: 'input', text}, enter('r1', {shiftKey: true}));
  assert.deepEqual(sends(shifted.effects), []);
  assert.ok(!kinds(shifted.effects).includes('consumeKey'));
  const sent = run(shifted.state, enter('r2'));
  assert.deepEqual(sends(sent.effects)[0].body, {input: text, expectedHead: 2, draftVersion: 3});
  // Another key does nothing.
  assert.deepEqual(run(start('x'), {type: 'keydown', key: 'a', requestId: 'r3'}).effects, []);
});

test('E97 and E96: blank text (E97) and text over 4,000 bytes (E96) do not send; too long shows tooLong and saves nothing', () => {
  for (const text of ['', '   ', '\u3000\n\t', '\uFEFF', '\u0085', '\u001C', '\u200B']) {
    const {state, effects} = run(start(), {type: 'input', text}, enter('r1'), {type: 'send', requestId: 'r2'});
    assert.deepEqual(sends(effects), [], JSON.stringify(text));
    assert.equal(state.locked, false);
  }
  const long = '한'.repeat(1334); // 4,002 bytes
  assert.ok(utf8Bytes(long) > MAX_TEXT_BYTES);
  const {state, effects} = run(start(), {type: 'input', text: long}, {type: 'draftDue'}, enter('r1'), {type: 'pageLeave'});
  assert.deepEqual(sends(effects), []);
  assert.deepEqual(saves(effects), []);
  assert.equal(state.message, 'tooLong');
  assert.equal(state.text, long);
  // E97: `a` plus U+FEFF is not blank, so it sends.
  assert.equal(sends(run(start(), {type: 'input', text: 'a\uFEFF'}, enter('r9')).effects)[0].body.input, 'a\uFEFF');
  const exact = 'a'.repeat(4000);
  assert.equal(sends(run(start(), {type: 'input', text: exact}, enter('r1')).effects).length, 1);
  // Shorter again: the message goes away.
  assert.equal(run(state, {type: 'input', text: 'short'}).state.message, null);
});

test('E91: a send locks the box until the receipt; a second Enter does nothing; input while locked is refused', () => {
  const sent = run(start(), {type: 'input', text: 'Question'}, enter('r1'));
  assert.equal(sent.state.locked, true);
  const again = run(sent.state, enter('r2'), {type: 'send', requestId: 'r3'}, {type: 'input', text: 'changed'});
  assert.deepEqual(sends(again.effects), []);
  assert.equal(again.state.text, 'Question');
  const accepted = run(again.state, {type: 'sendAccepted', draftVersion: 4});
  assert.equal(accepted.state.locked, false);
  assert.equal(accepted.state.text, '');
  assert.equal(accepted.state.version, 4);
  assert.equal(accepted.state.saved, '');
  // A receipt without a draft version keeps the version.
  assert.equal(run(sent.state, {type: 'sendAccepted', draftVersion: null}).state.version, 3);
  // Preparation is not a composer event: after the receipt the box takes input again.
  assert.equal(run(accepted.state, {type: 'input', text: 'next'}).state.text, 'next');
});

test('E89: an unknown outcome keeps the request ID and body for the same text; a changed text gets a new request ID', () => {
  const sent = run(start(), {type: 'input', text: 'Question'}, enter('r1'));
  const first = sends(sent.effects)[0];
  const failed = run(sent.state, {type: 'sendFailed', outcome: 'uncertain'});
  assert.equal(failed.state.locked, false);
  assert.equal(failed.state.text, 'Question');
  const resend = run(failed.state, enter('r2'));
  assert.deepEqual(sends(resend.effects)[0], {...first, at: 0});
  assert.equal(sends(resend.effects)[0].requestId, 'r1');
  const changed = run(failed.state, {type: 'input', text: 'Question!'}, enter('r3'));
  assert.equal(sends(changed.effects)[0].requestId, 'r3');
  assert.equal(sends(changed.effects)[0].body.input, 'Question!');
  // A refusal keeps no retry.
  const refused = run(sent.state, {type: 'sendFailed', outcome: 'refused'}, enter('r4'));
  assert.equal(sends(refused.effects)[0].requestId, 'r4');
});

test('E92: a head conflict unlocks, keeps the text, reads the log and the next send uses the new head', () => {
  const sent = run(start('', 3, 3), {type: 'input', text: 'B question'}, enter('r1'));
  assert.equal(sends(sent.effects)[0].body.expectedHead, 3);
  const conflict = run(sent.state, {type: 'sendConflict'});
  assert.ok(kinds(conflict.effects).includes('readLog'));
  assert.equal(conflict.state.locked, false);
  assert.equal(conflict.state.text, 'B question');
  const loaded = run(conflict.state, {type: 'logLoaded', head: 4, draft: {state: 'saved', version: 3, text: 'other'}});
  assert.equal(loaded.state.text, 'B question');
  const again = run(loaded.state, enter('r2'));
  assert.equal(sends(again.effects)[0].body.expectedHead, 4);
  assert.equal(sends(again.effects)[0].requestId, 'r2');
});

test('E90: a send cancels the scheduled save; a send during a save waits and uses the new draft version', () => {
  const typed = run(start(), {type: 'input', text: 'Question'});
  assert.deepEqual(kinds(typed.effects), ['schedule']);
  const sent = run(typed.state, enter('r1'));
  assert.ok(kinds(sent.effects).includes('cancelSchedule'));
  assert.equal(sends(sent.effects).length, 1);
  const saving = run(typed.state, {type: 'draftDue'});
  assert.deepEqual(saves(saving.effects).map(({text, expectedVersion, keepalive}) => ({text, expectedVersion, keepalive})),
    [{text: 'Question', expectedVersion: 3, keepalive: false}]);
  const waiting = run(saving.state, enter('r2'));
  assert.deepEqual(sends(waiting.effects), []);
  assert.equal(waiting.state.locked, true);
  const saved = run(waiting.state, {type: 'draftSaved', version: 4});
  assert.equal(sends(saved.effects).length, 1);
  assert.deepEqual(sends(saved.effects)[0].body, {input: 'Question', expectedHead: 2, draftVersion: 4});
  assert.equal(sends(saved.effects)[0].requestId, 'r2');
  // A failed save releases the waiting send with the known version.
  const failed = run(waiting.state, {type: 'draftFailed'});
  assert.equal(sends(failed.effects)[0].body.draftVersion, 3);
});

test('E71 and E94: one save after the last input, one save in flight, the newest text wins; no save of an unchanged text (E94)', () => {
  const a = run(start('Saved'), {type: 'input', text: 'a'}, {type: 'input', text: 'ab'});
  assert.deepEqual(a.effects.map(effect => [effect.kind, effect.delayMs]), [['schedule', 1000], ['schedule', 1000]]);
  const first = run(a.state, {type: 'draftDue'});
  assert.equal(saves(first.effects)[0].text, 'ab');
  const during = run(first.state, {type: 'input', text: 'abc'}, {type: 'draftDue'});
  assert.deepEqual(saves(during.effects), []);
  const done = run(during.state, {type: 'draftSaved', version: 4});
  assert.deepEqual(saves(done.effects).map(effect => [effect.text, effect.expectedVersion]), [['abc', 4]]);
  // The same text as the saved text: no save, the scheduled save is cancelled.
  const back = run(start('Saved'), {type: 'input', text: 'Saved!'}, {type: 'input', text: 'Saved'}, {type: 'draftDue'});
  assert.deepEqual(saves(back.effects), []);
  assert.deepEqual(kinds(back.effects), ['schedule', 'cancelSchedule']);
  assert.deepEqual(saves(run(start('Saved'), {type: 'pageLeave'}, {type: 'threadLeave'}).effects), []);
});

test('E95: threadLeave and pageLeave save at once; pageLeave uses keepalive; none runs during a save or a conflict', () => {
  const typed = run(start(), {type: 'input', text: 'Leave me'}).state;
  assert.deepEqual(saves(run(typed, {type: 'threadLeave'}).effects).map(effect => effect.keepalive), [false]);
  assert.deepEqual(saves(run(typed, {type: 'pageLeave'}).effects).map(effect => effect.keepalive), [true]);
  const inFlight = run(typed, {type: 'draftDue'}).state;
  assert.deepEqual(saves(run(inFlight, {type: 'pageLeave'}).effects), []);
  const conflicted = run(inFlight, {type: 'draftConflict'}).state;
  assert.deepEqual(saves(run(conflicted, {type: 'pageLeave'}).effects), []);
});

test('E93: a draft conflict stops saves; keep mine reads the log and saves the local text with the server version', () => {
  const inFlight = run(start('', 3), {type: 'input', text: 'Mine'}, {type: 'draftDue'}).state;
  const conflict = run(inFlight, {type: 'draftConflict'});
  assert.equal(conflict.state.message, 'conflict');
  assert.equal(conflict.state.conflicted, true);
  const typed = run(conflict.state, {type: 'input', text: 'Mine 2'}, {type: 'draftDue'});
  assert.deepEqual(kinds(typed.effects), []);
  const keep = run(typed.state, {type: 'conflictKeepMine'});
  assert.deepEqual(kinds(keep.effects), ['readLog']);
  const loaded = run(keep.state, {type: 'logLoaded', head: 2, draft: {state: 'saved', version: 6, text: 'Theirs'}});
  assert.deepEqual(saves(loaded.effects).map(effect => [effect.text, effect.expectedVersion]), [['Mine 2', 6]]);
  assert.equal(loaded.state.text, 'Mine 2');
  assert.equal(loaded.state.message, null);
  // Automatic saves restart after the action.
  const restarted = run(loaded.state, {type: 'draftSaved', version: 7}, {type: 'input', text: 'Mine 3'});
  assert.deepEqual(kinds(restarted.effects), ['schedule']);
});

test('E93: load saved reads the log and replaces the local text with the server text', () => {
  const conflicted = run(start('', 3), {type: 'input', text: 'Mine'}, {type: 'draftDue'}, {type: 'draftConflict'}).state;
  const load = run(conflicted, {type: 'conflictLoadSaved'});
  assert.deepEqual(kinds(load.effects), ['readLog']);
  const loaded = run(load.state, {type: 'logLoaded', head: 2, draft: {state: 'saved', version: 6, text: 'Theirs'}});
  assert.deepEqual(saves(loaded.effects), []);
  assert.equal(loaded.state.text, 'Theirs');
  assert.equal(loaded.state.saved, 'Theirs');
  assert.equal(loaded.state.version, 6);
  assert.equal(loaded.state.conflicted, false);
  assert.deepEqual(kinds(run(loaded.state, {type: 'input', text: 'Theirs+'}).effects), ['schedule']);
  // Before the conflict, the actions do nothing.
  assert.deepEqual(run(start(), {type: 'conflictKeepMine'}, {type: 'conflictLoadSaved'}).effects, []);
});

test('the reducer is pure: no request ID of its own, frozen state, unknown events change nothing', () => {
  const state = start('x');
  assert.deepEqual(run(state, {type: 'send'}).effects, []);
  assert.equal(run(state, {type: 'send'}).state.locked, false);
  for (const event of [null, {}, {type: 'future'}, 'send']) assert.deepEqual(reduceComposer(state, event).state, state);
  const sent = run(state, {type: 'send', requestId: 'r1'});
  assert.ok(Object.isFrozen(sent.state));
  assert.equal(sends(sent.effects)[0].requestId, 'r1');
  assert.ok(Object.isFrozen(sends(sent.effects)[0].body));
});

const saveFields = effects => saves(effects).map(({text, expectedVersion, keepalive}) => ({text, expectedVersion, keepalive}));

test('AC14: a leave during a draft save saves the newest text after draftSaved', () => {
  for (const [leave, keepalive] of [['threadLeave', false], ['pageLeave', true]]) {
    const inFlight = run(start(), {type: 'input', text: 'a'}, {type: 'draftDue'}, {type: 'input', text: 'ab'}).state;
    const left = run(inFlight, {type: leave});
    assert.deepEqual(saves(left.effects), [], leave);
    const done = run(left.state, {type: 'draftSaved', version: 4});
    assert.deepEqual(saveFields(done.effects), [{text: 'ab', expectedVersion: 4, keepalive}], leave);
    // Controls: no newer text gives no second save; a conflict gives no save.
    const same = run(start(), {type: 'input', text: 'a'}, {type: 'draftDue'}, {type: leave}, {type: 'draftSaved', version: 4});
    assert.deepEqual(saves(same.effects).map(effect => effect.text), ['a'], leave);
    assert.deepEqual(saves(run(left.state, {type: 'draftConflict'}).effects), [], leave);
  }
});

test('E89 and E90: an exact resend waits for the draft save in flight and keeps its body', () => {
  const sent = run(start(), {type: 'input', text: 'q'}, {type: 'send', requestId: 'r1'});
  const first = sends(sent.effects)[0];
  const waiting = run(sent.state, {type: 'sendFailed', outcome: 'uncertain'}, {type: 'draftDue'}, {type: 'send', requestId: 'r2'});
  assert.deepEqual(sends(waiting.effects), []);
  assert.equal(waiting.state.locked, true);
  const released = run(waiting.state, {type: 'draftSaved', version: 4});
  assert.deepEqual(sends(released.effects).map(({requestId, body}) => ({requestId, body})), [{requestId: 'r1', body: first.body}]);
  // The resend carried draft version 3, so the server kept the saved draft: the receipt empties it with one CC5 at version 4.
  const accepted = run(released.state, {type: 'sendAccepted', draftVersion: 4});
  assert.equal(accepted.state.text, '');
  assert.equal(accepted.state.locked, false);
  assert.deepEqual(saveFields(accepted.effects), [{text: '', expectedVersion: 4, keepalive: false}]);
  // Control: a resend before any save carries the current version; the server emptied the draft, so no CC5.
  const direct = run(sent.state, {type: 'sendFailed', outcome: 'uncertain'}, {type: 'send', requestId: 'r2'}, {type: 'sendAccepted', draftVersion: 4});
  assert.deepEqual(saves(direct.effects), []);
  assert.equal(direct.state.saved, '');
  assert.equal(direct.state.version, 4);
});

/** Run `steps` against a draft and turn server that follows AC4 and AC9, and check the one-request rules at each effect. A step is a
 * composer event or a server step: `saveDone` (a CC5 at the stored version saves, else it is a draft conflict), `saveFail`,
 * `sendDone` (a CC2 empties the draft only when it carries the stored draft version; a known request ID must have the same body),
 * `sendLost` (the CC2 did not reach the server: an unknown outcome) and `otherTab` (another tab saves the draft). */
function simulate(steps) {
  const server = {text: '', version: 3, turns: new Map()};
  let state = start('', 3, 2), save = null, send = null;
  const saved = [], sent = [];
  const apply = event => {
    const out = reduceComposer(state, event);
    state = out.state;
    for (const effect of out.effects) {
      if (effect.kind === 'saveDraft') {
        assert.equal(save, null, 'a second CC5 while one is in flight');
        assert.equal(send, null, 'a CC5 while a CC2 is in flight');
        save = effect;
        saved.push(effect);
      } else if (effect.kind === 'send') {
        assert.equal(save, null, 'a CC2 while a CC5 is in flight');
        assert.equal(send, null, 'a second CC2 in flight');
        send = effect;
        sent.push(effect);
      }
    }
  };
  for (const step of steps) {
    if (typeof step === 'object') apply(step);
    else if (step === 'otherTab') { server.text = 'other tab'; server.version += 1; }
    else if (step === 'saveDone' || step === 'saveFail') {
      assert.ok(save, `${step} without a CC5 in flight`);
      const effect = save;
      save = null;
      if (step === 'saveFail') apply({type: 'draftFailed'});
      else if (effect.expectedVersion !== server.version) apply({type: 'draftConflict'});
      else { server.text = effect.text; server.version += 1; apply({type: 'draftSaved', version: server.version}); }
    } else {
      assert.ok(send, `${step} without a CC2 in flight`);
      const effect = send;
      send = null;
      if (step === 'sendLost') { apply({type: 'sendFailed', outcome: 'uncertain'}); continue; }
      const prior = server.turns.get(effect.requestId);
      if (prior) assert.deepEqual(prior, effect.body, 'an exact resend keeps its body');
      else {
        server.turns.set(effect.requestId, effect.body);
        if (effect.body.draftVersion === server.version) { server.text = ''; server.version += 1; }
      }
      apply({type: 'sendAccepted', draftVersion: server.version});
    }
  }
  return {state, server, saved, sent, idle: save === null && send === null};
}

const I = text => ({type: 'input', text}), DUE = {type: 'draftDue'}, TL = {type: 'threadLeave'}, PL = {type: 'pageLeave'};
const SEND = requestId => ({type: 'send', requestId});
/** Each pair of a save in flight, a leave, a send, an exact retry, a draft conflict and a failed save; `saves` lists [text, keepalive]. */
const PAIRS = [
  {name: 'save in flight, thread leave', steps: [I('a'), DUE, I('ab'), TL, 'saveDone', 'saveDone'], saves: [['a', false], ['ab', false]], server: 'ab', box: 'ab'},
  {name: 'save in flight, page leave', steps: [I('a'), DUE, I('ab'), PL, 'saveDone', 'saveDone'], saves: [['a', false], ['ab', true]], server: 'ab', box: 'ab'},
  {name: 'save in flight, leave with the text in flight', steps: [I('a'), DUE, PL, 'saveDone'], saves: [['a', false]], server: 'a', box: 'a'},
  {name: 'save in flight, two leaves', steps: [I('a'), DUE, I('ab'), TL, I('abc'), PL, 'saveDone', 'saveDone'], saves: [['a', false], ['abc', true]],
    server: 'abc', box: 'abc'},
  {name: 'save in flight, leave, too long text', steps: [I('a'), DUE, I('x'.repeat(4001)), PL, 'saveDone'], saves: [['a', false]], server: 'a',
    box: 'x'.repeat(4001)},
  {name: 'save in flight, leave, conflict', steps: [I('a'), DUE, I('ab'), PL, 'otherTab', 'saveDone'], saves: [['a', false]], server: 'other tab',
    box: 'ab', conflicted: true},
  {name: 'conflict, then leave', steps: [I('a'), DUE, 'otherTab', 'saveDone', I('ab'), PL], saves: [['a', false]], server: 'other tab', box: 'ab',
    conflicted: true},
  {name: 'save in flight, leave, failed save', steps: [I('a'), DUE, I('ab'), PL, 'saveFail', 'saveDone'], saves: [['a', false], ['ab', true]],
    server: 'ab', box: 'ab'},
  {name: 'save in flight, leave with the text in flight, failed save (no retry)', steps: [I('a'), DUE, PL, 'saveFail'], saves: [['a', false]],
    server: '', box: 'a'},
  {name: 'save in flight, timer, failed save (the next input saves)', steps: [I('a'), DUE, I('ab'), DUE, 'saveFail'], saves: [['a', false]],
    server: '', box: 'ab'},
  {name: 'save in flight, send', steps: [I('q'), DUE, SEND('r1'), 'saveDone', 'sendDone'], saves: [['q', false]], sends: ['r1'], server: '',
    box: '', turns: 1},
  {name: 'save in flight, send, leave, send lost', steps: [I('q'), DUE, SEND('r1'), PL, 'saveDone', 'sendLost'], saves: [['q', false]],
    sends: ['r1'], server: 'q', box: 'q'},
  {name: 'send in flight, leave, send lost', steps: [I('q'), SEND('r1'), PL, 'sendLost', 'saveDone'], saves: [['q', true]], sends: ['r1'],
    server: 'q', box: 'q'},
  {name: 'send in flight, leave, send accepted', steps: [I('q'), SEND('r1'), PL, 'sendDone'], saves: [], sends: ['r1'], server: '', box: '', turns: 1},
  {name: 'retry, save in flight', steps: [I('q'), SEND('r1'), 'sendLost', DUE, SEND('r2'), 'saveDone', 'sendDone', 'saveDone'],
    saves: [['q', false], ['', false]], sends: ['r1', 'r1'], server: '', box: '', turns: 1},
  {name: 'retry after the save finished', steps: [I('q'), SEND('r1'), 'sendLost', DUE, 'saveDone', SEND('r2'), 'sendDone', 'saveDone'],
    saves: [['q', false], ['', false]], sends: ['r1', 'r1'], server: '', box: '', turns: 1},
  {name: 'retry before any save', steps: [I('q'), SEND('r1'), 'sendLost', SEND('r2'), 'sendDone'], saves: [], sends: ['r1', 'r1'], server: '',
    box: '', turns: 1},
  {name: 'retry, save in flight, leave', steps: [I('q'), SEND('r1'), 'sendLost', DUE, SEND('r2'), PL, 'saveDone', 'sendDone', 'saveDone'],
    saves: [['q', false], ['', true]], sends: ['r1', 'r1'], server: '', box: '', turns: 1},
  {name: 'retry, save in flight, failed save', steps: [I('q'), SEND('r1'), 'sendLost', DUE, SEND('r2'), 'saveFail', 'sendDone'],
    saves: [['q', false]], sends: ['r1', 'r1'], server: '', box: '', turns: 1},
  {name: 'retry, save in flight, conflict', steps: [I('q'), SEND('r1'), 'sendLost', DUE, SEND('r2'), 'otherTab', 'saveDone', 'sendDone'],
    saves: [['q', false]], sends: ['r1', 'r1'], server: 'other tab', box: '', turns: 1, conflicted: true},
];

test('AC13, AC14, E89 and E90: each pair of a save in flight, a leave, a send, a retry, a conflict and a failed save', () => {
  for (const row of PAIRS) {
    const out = simulate(row.steps);
    assert.ok(out.idle, `${row.name}: a request is still in flight`);
    assert.deepEqual(out.saved.map(effect => [effect.text, effect.keepalive]), row.saves, row.name);
    assert.deepEqual(out.sent.map(effect => effect.requestId), row.sends ?? [], row.name);
    assert.equal(new Set(out.sent.map(effect => JSON.stringify(effect.body))).size, Math.min(out.sent.length, 1), `${row.name}: one body`);
    assert.equal(out.server.text, row.server, row.name);
    assert.equal(out.server.turns.size, row.turns ?? 0, row.name);
    assert.equal(out.state.text, row.box, row.name);
    assert.equal(out.state.locked, false, row.name);
    assert.equal(out.state.conflicted, row.conflicted ?? false, row.name);
  }
});

test('AC14: after sendAccepted a different stored draft gives the conflict state', () => {
  const accepted = run(start('', 0, 0), {type: 'input', text: 'q'}, {type: 'send', requestId: 'r1'}, {type: 'sendAccepted', draftVersion: 1},
    {type: 'input', text: 'n'}).state;
  const other = run(accepted, {type: 'logLoaded', head: 1, draft: {state: 'saved', version: 1, text: 'B'}}, {type: 'draftDue'});
  assert.deepEqual(saves(other.effects), []);
  assert.equal(other.state.conflicted, true);
  assert.equal(other.state.message, 'conflict');
  assert.equal(other.state.text, 'n');
  // Control: the send emptied the draft.
  const empty = run(accepted, {type: 'logLoaded', head: 1, draft: {state: 'empty', version: 1, text: ''}}, {type: 'draftDue'});
  assert.deepEqual(saveFields(empty.effects), [{text: 'n', expectedVersion: 1, keepalive: false}]);
  assert.equal(empty.state.conflicted, false);
});

test('AC14: a send before the stored draft is known carries no draft version', () => {
  const second = run(start('', 0, 0), {type: 'input', text: 'q'}, {type: 'send', requestId: 'r1'}, {type: 'sendAccepted', draftVersion: 1},
    {type: 'input', text: 'q2'}, {type: 'send', requestId: 'r2'});
  assert.deepEqual(sends(second.effects).map(effect => effect.body.draftVersion), [0, null]);
});

/** The violations of the checker for `budget`; each budget explores more than `states` states, so an empty check fails. */
function violations(budget, states) {
  const out = checkComposer({initialComposer, reduceComposer}, budget);
  assert.ok(out.states > states, `only ${out.states} states`);
  return Object.fromEntries(Object.entries(out.violations).map(([rule, count]) => [rule, `${count}: ${out.paths[rule].join(' > ')}`]));
}

test('AC14 and S15-G18: no order of the events writes over the text of another tab or names a version that this tab did not observe', () => {
  assert.deepEqual(violations({lost: 0, pages: 0, polls: 0}, 3000), {});
});

test('E89: with one lost request or response, a receipt ends a conflict of the same send, and the sent text is not the draft', () => {
  assert.deepEqual(violations({bsaves: 0, pages: 0, polls: 0}, 5000), {});
});

test('AC14: a conflict choice uses only the CR2 read that it started', () => {
  for (const type of ['conflictKeepMine', 'conflictLoadSaved']) {
    const chosen = run(start('', 3), {type: 'input', text: 'Mine'}, {type: 'draftDue'}, {type: 'draftConflict'}, {type});
    const [effect] = chosen.effects.filter(item => item.kind === 'readLog');
    assert.ok(Number.isInteger(effect.read), type);
    // Any other CR2 read (`read` null, or the number of an older read) does not answer the choice.
    const old = {head: 2, draft: {state: 'saved', version: 4, text: 'Old'}};
    const waiting = run(chosen.state, {type: 'logLoaded', ...old, read: null}, {type: 'logLoaded', ...old, read: effect.read - 1});
    assert.deepEqual(waiting.effects, [], type);
    assert.equal(waiting.state.text, 'Mine', type);
    assert.equal(waiting.state.conflicted, true, type);
    const loaded = run(waiting.state, {type: 'logLoaded', head: 2, draft: {state: 'saved', version: 6, text: 'Theirs'}, read: effect.read});
    assert.equal(loaded.state.conflicted, false, type);
    assert.equal(loaded.state.text, type === 'conflictKeepMine' ? 'Mine' : 'Theirs', type);
    // A read that fails gives the two actions back.
    const failed = run(waiting.state, {type: 'logFailed', read: effect.read}).state;
    assert.deepEqual([failed.conflicted, failed.resolving, failed.message], [true, null, 'conflict'], type);
  }
});

test('E93: load the stored draft together with a send starts no save of its own', () => {
  const choice = type => ({type}), send = {type: 'send', requestId: 'r1'}, accepted = {type: 'sendAccepted', draftVersion: 1};
  const loaded = {type: 'logLoaded', head: 1, draft: {state: 'saved', version: 1, text: 'Theirs'}, read: 1};
  const conflict = run(start('', 0, 1), {type: 'input', text: 'Mine'}, {type: 'draftDue'}, {type: 'draftConflict'}).state;
  const quiet = [{type: 'draftDue'}, {type: 'threadLeave'}, {type: 'pageLeave'}];
  for (const [name, results] of [['CR2 first', [loaded, accepted]], ['CC2 first', [accepted, loaded]]]) {
    for (const sendFirst of [false, true]) {
      const order = type => sendFirst ? [send, choice(type)] : [choice(type), send], label = `${name}, send first: ${sendFirst}`;
      const load = run(conflict, ...order('conflictLoadSaved'), ...results);
      assert.equal(sends(load.effects).length, 1, label);
      assert.deepEqual(saves(run(load.state, ...quiet).effects.concat(load.effects)), [], label);
      assert.deepEqual([load.state.text, load.state.locked, load.state.conflicted], ['Theirs', false, false], label);
      // The person types after the load: the next save replaces the loaded text.
      const typed = run(load.state, {type: 'input', text: 'Theirs and mine'}, {type: 'draftDue'});
      assert.deepEqual(saveFields(typed.effects), [{text: 'Theirs and mine', expectedVersion: 1, keepalive: false}], label);
      // Control, "keep mine": the sent text is not the draft, so one save empties the stored draft.
      const keep = run(conflict, ...order('conflictKeepMine'), ...results);
      assert.deepEqual(saveFields(keep.effects), [{text: '', expectedVersion: 1, keepalive: false}], label);
    }
  }
});

test('E93: a draft loaded during a send stays when it equals the sent text', () => {
  const send = {type: 'send', requestId: 'r1'}, accepted = {type: 'sendAccepted', draftVersion: 1};
  const loaded = {type: 'logLoaded', head: 1, draft: {state: 'saved', version: 1, text: 'Mine'}, read: 1};
  const conflict = run(start('', 0, 1), {type: 'input', text: 'Mine'}, {type: 'draftDue'}, {type: 'draftConflict'}).state;
  for (const sendFirst of [false, true]) for (const [name, results] of [['CR2 first', [loaded, accepted]], ['CC2 first', [accepted, loaded]]]) {
    const label = `${name}, send first: ${sendFirst}`, choice = {type: 'conflictLoadSaved'};
    const load = run(conflict, ...(sendFirst ? [send, choice] : [choice, send]), ...results);
    assert.deepEqual(saves(load.effects), [], label);
    assert.deepEqual([load.state.text, load.state.locked, load.state.conflicted], ['Mine', false, false], label);
    assert.deepEqual(saves(run(load.state, {type: 'draftDue'}, {type: 'threadLeave'}, {type: 'pageLeave'}).effects), [], label);
    // The load belongs to one send: the next send of the same text empties the box and the draft that it names.
    const next = run(load.state, {type: 'send', requestId: 'r2'}, {type: 'sendAccepted', draftVersion: 2});
    assert.deepEqual(sends(next.effects).map(effect => effect.body.draftVersion), [1], label);
    assert.equal(next.state.text, '', label);
  }
  // The send fails after the load: its exact resend is a new decision of the person, so its receipt empties the sent text (S15 r1 C2).
  const failed = run(conflict, {type: 'conflictLoadSaved'}, send, loaded, {type: 'sendFailed', outcome: 'uncertain'});
  assert.deepEqual([failed.state.text, saves(failed.effects)], ['Mine', []]);
  const resent = run(failed.state, {type: 'send', requestId: 'r2'}, accepted);
  assert.equal(sends(resent.effects)[0].requestId, 'r1');
  assert.deepEqual(saveFields(resent.effects), [{text: '', expectedVersion: 1, keepalive: false}]);
});

test('AC14: no order of the events with a conflict choice loses a text or lets the composer wait for nothing', () => {
  assert.deepEqual(violations({leaves: 0, pages: 0, polls: 0, acts: 1}, 6000), {});
  assert.deepEqual(violations({lost: 0, leaves: 0, pages: 0, acts: 1}, 5000), {});
});

test('AC14: a late CR2 read does not move the head back', () => {
  const state = run(start('', 3, 2), {type: 'logLoaded', head: 4, draft: null, read: null}, {type: 'logLoaded', head: 3, draft: null, read: 1},
    {type: 'input', text: 'q'}, {type: 'send', requestId: 'r1'});
  assert.equal(sends(state.effects)[0].body.expectedHead, 4);
});

test('AC14: one receipt causes at most one extra CR2 read, also when each CR2 value is older than the receipt', () => {
  const old = {type: 'logLoaded', head: 1, draft: {state: 'saved', version: 0, text: 'old'}};
  const accepted = run(start('', 0, 0), {type: 'input', text: 'q'}, {type: 'send', requestId: 'r1'}, {type: 'sendAccepted', draftVersion: 5});
  // No text waits: no extra read.
  assert.deepEqual(run(accepted.state, {...old, read: null}, {type: 'threadLeave'}, {type: 'pageLeave'}).effects.filter(item => item.kind === 'readLog'), []);
  const typed = run(accepted.state, {type: 'input', text: 'n'}, {type: 'draftDue'});
  const reads = effects => effects.filter(item => item.kind === 'readLog').length;
  assert.equal(reads(typed.effects), 1);
  const later = run(typed.state, {...old, read: 1}, {...old, read: null}, {type: 'input', text: 'n2'}, {type: 'draftDue'}, {type: 'threadLeave'},
    {type: 'pageLeave'}, {type: 'logFailed', read: 1}, {...old, read: null});
  assert.equal(reads(later.effects), 0);
  assert.deepEqual(saves(later.effects), []);
  // The text still waits: the next CR2 read at the receipt version saves it, with the intent of the page leave.
  const proved = run(later.state, {type: 'logLoaded', head: 1, draft: {state: 'empty', version: 5, text: ''}, read: null});
  assert.deepEqual(saveFields(proved.effects), [{text: 'n2', expectedVersion: 5, keepalive: true}]);
});
