/** S16 settings form reducer (AC11): the integer rule, the field round trip, the rules R1-R9, the all-orders checker at its default
 * budget and one mutation for each rule that the checker must find. */
import assert from 'node:assert/strict';
import test from 'node:test';

import * as form from '../../src/smi_review/static/client/schedule-form.mjs';
import {ALPHABET, BUDGET, checkForm} from './schedule-form-check.mjs';

const {initialForm, reduceForm, parseInteger, formDocument, canonical, isDirty, fieldErrors} = form;
const D0 = {timezone: 'Asia/Seoul', daily_at: '09:00', lookback_days: 7, daily_allowance: 50,
  keywords: [{key: 'sunscreen', query: 'sunscreen review', subject_ids: ['product:sunscreen']}]};
const DEFAULTS = {timezone: 'UTC', daily_at: '09:00', lookback_days: 7, daily_allowance: 50, keywords: []};
const read = (version, document = D0, allowed = ['configure_schedule', 'change_activation', 'tick_schedule']) => ({version, mode: 'offline',
  defaults: DEFAULTS, current: version === 0 ? null : {version, document}, allowed_actions: allowed});
const run = (state, ...events) => {
  const effects = [];
  for (const event of events) {
    const out = reduceForm(state, event);
    state = out.state;
    effects.push(...out.effects);
  }
  return {state, effects};
};

test('parseInteger accepts only plain ASCII decimal digits inside the bounds', () => {
  for (const [text, value] of [['1', 1], ['30', 30], ['0', 0]]) assert.deepEqual(parseInteger(text, 0, 30), {value});
  for (const text of ['', ' 1', '1 ', '+1', '-1', '01', '1e1', '0x10', '50.0', '١٢', '１', '31', '99999999999999999999', '1_0']) {
    assert.deepEqual(parseInteger(text, 0, 30), {error: 'discovery.form.integerRequired'}, text);
  }
});

test('the canonical text sorts object keys and keeps list order', () => {
  assert.equal(canonical({b: [2, 1], a: {d: 1, c: null}}), '{"a":{"c":null,"d":1},"b":[2,1]}');
  assert.notEqual(canonical({k: [1, 2]}), canonical({k: [2, 1]}));
});

test('an unconfigured schedule starts from the defaults and is not dirty', () => {
  const state = initialForm(read(0, null, ['configure_schedule']));
  assert.deepEqual(state.edited, DEFAULTS);
  assert.equal(isDirty(state), false);
  assert.equal('dirty' in state, false);
  assert.deepEqual(formDocument(state), DEFAULTS);
});

test('an integer field keeps the typed text and blocks the save while it has an error', () => {
  const {state, effects} = run(initialForm(read(1)), {type: 'edit', field: 'lookback_days', value: '1e1'}, {type: 'save', requestId: 'a'});
  assert.equal(form.fieldText(state, 'lookback_days'), '1e1');
  assert.deepEqual(fieldErrors(state), {lookback_days: 'discovery.form.integerRequired'});
  assert.equal(formDocument(state), null);
  assert.deepEqual(effects, []);
  assert.equal(state.notice, 'discovery.form.fieldErrors');
});

test('a subject field keeps a stored line break until it is edited, then splits at U+000A without empty lines', () => {
  const stored = {...D0, keywords: [{key: 'k', query: 'q', subject_ids: ['a\nb', 'c']}]};
  let {state} = run(initialForm(read(1, stored)), {type: 'edit', field: 'timezone', value: 'Asia/Seoul'});
  assert.deepEqual(state.edited.keywords[0].subject_ids, ['a\nb', 'c']);
  ({state} = run(state, {type: 'edit', field: 'keywords', index: 0, part: 'subject_ids', value: 'x\n\ny \n'}));
  assert.deepEqual(state.edited.keywords[0].subject_ids, ['x', 'y ']);
});

test('the add control stops at ten keywords and remove takes one row', () => {
  let state = initialForm(read(1, {...D0, keywords: []}));
  for (let index = 0; index < 12; index++) state = reduceForm(state, {type: 'addKeyword'}).state;
  assert.equal(state.edited.keywords.length, 10);
  state = reduceForm(state, {type: 'removeKeyword', index: 3}).state;
  assert.equal(state.edited.keywords.length, 9);
});

test('R1 and R6: an older read changes nothing and a dirty form keeps its edits and base', () => {
  let {state, effects} = run(initialForm(read(1)), {type: 'readStarted'}, {type: 'readStarted'});
  assert.deepEqual(effects, [{kind: 'read', seq: 1}, {kind: 'read', seq: 2}]);
  ({state} = run(state, {type: 'loaded', seq: 2, read: read(2, {...D0, daily_allowance: 9})}, {type: 'loaded', seq: 1, read: read(1)}));
  assert.equal(state.stored.version, 2);
  assert.equal(state.edited.daily_allowance, 9);
  // A later-started read that the owner served earlier (a lower version) changes nothing either.
  ({state} = run(state, {type: 'readStarted'}, {type: 'loaded', seq: 3, read: read(1)}));
  assert.equal(state.stored.version, 2);
  ({state} = run(state, {type: 'edit', field: 'daily_allowance', value: '11'}, {type: 'readStarted'},
    {type: 'loaded', seq: 4, read: read(3, {...D0, daily_allowance: 12})}));
  assert.deepEqual([state.edited.daily_allowance, state.base_version, state.stored.version, isDirty(state)], [11, 2, 3, true]);
});

test('R2 and R3: one command at a time; an unknown result offers only the check and the exact resend', () => {
  let {state, effects} = run(initialForm(read(1)), {type: 'save', requestId: 'a'}, {type: 'tick', requestId: 'b'}, {type: 'uncertain'});
  assert.equal(effects.length, 1);
  const first = effects[0];
  assert.deepEqual(first.body, {request_id: 'a', expected_head: 1, payload: D0});
  ({state, effects} = run(state, {type: 'tick', requestId: 'c'}, {type: 'save', requestId: 'd'}));
  assert.deepEqual(effects.map(e => [e.requestId, e.body]), [['a', first.body]]);
  ({state, effects} = run(state, {type: 'uncertain'}, {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'e'}));
  assert.deepEqual(effects, []);
  ({state, effects} = run(state, {type: 'checkSaved'}));
  assert.deepEqual(effects, [{kind: 'read', seq: 1}]);
  ({state} = run(state, {type: 'readFailed', seq: 1}));
  assert.deepEqual([state.check, state.uncertain.request_id], ['failed', 'a']);
  ({state, effects} = run(state, {type: 'checkSaved'}, {type: 'loaded', seq: 2, read: read(1)}));
  assert.equal(state.uncertain, null);
  // After the check, a save of the earlier document resends that request; a changed document gets the new ID.
  ({effects} = run(state, {type: 'edit', field: 'daily_allowance', value: '50'}, {type: 'save', requestId: 'f'}));
  assert.deepEqual(effects.map(e => e.requestId), ['a']);
  ({effects} = run(state, {type: 'save', requestId: 'g'}));
  assert.deepEqual(effects.map(e => [e.requestId, e.body.payload.daily_allowance]), [['g', 9]]);
});

test('E74: after a failed check, a save of the same document resends its request; a later changed save gets a new ID', () => {
  let {state, effects} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'uncertain'}, {type: 'checkSaved'}, {type: 'readFailed', seq: 1});
  const first = effects[0];
  assert.equal(state.check, 'failed');
  ({state, effects} = run(state, {type: 'save', requestId: 'b'}));
  assert.deepEqual(effects, [{...first}]);
  ({state, effects} = run(state, {type: 'duplicate', receipt: {status: 'duplicate', version: 2, mode: 'offline'}},
    {type: 'edit', field: 'daily_allowance', value: '10'}, {type: 'save', requestId: 'c'}));
  const commands = effects.filter(e => e.kind === 'command');
  assert.deepEqual(commands.map(e => [e.requestId, e.body.request_id, e.body.payload.daily_allowance]), [['c', 'c', 10]]);
});

test('E77: while a save is in flight, activate, tick and a second save send nothing', () => {
  const {effects} = run(initialForm(read(1)), {type: 'save', requestId: 'a'}, {type: 'activate', requestId: 'b'},
    {type: 'tick', requestId: 'c'}, {type: 'save', requestId: 'd'});
  assert.deepEqual(effects.filter(e => e.kind === 'command').map(e => e.requestId), ['a']);
});

test('R4 and R5: a save conflict keeps the edits; keep mine saves them at the version of its read with a new ID', () => {
  let {state} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'conflict', currentVersion: 2});
  assert.deepEqual(state.conflict, {kind: 'save', current_version: 2, read: 'idle'});
  assert.equal(state.edited.daily_allowance, 9);
  let effects;
  ({state, effects} = run(state, {type: 'keepMine', requestId: 'b'}));
  assert.deepEqual(effects, [{kind: 'read', seq: 1}]);
  ({state, effects} = run(state, {type: 'readFailed', seq: 1}));
  assert.deepEqual([state.conflict.read, effects], ['failed', []]);
  ({state, effects} = run(state, {type: 'keepMine', requestId: 'c'}, {type: 'loaded', seq: 2, read: read(2, {...D0, daily_allowance: 3})}));
  assert.deepEqual(effects.at(-1).body, {request_id: 'c', expected_head: 2, payload: {...D0, daily_allowance: 9}});
  assert.equal(state.conflict, null);
});

test('E90, R5: keep mine while the schedule is live keeps the conflict and sends nothing; the deactivation read releases it', () => {
  const LIVE = ['change_activation'];
  // The literal row: a timer read at version 4 (live) blocks the save, and the edits stay.
  let {state, effects} = run(initialForm(read(3)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'readStarted'},
    {type: 'loaded', seq: 1, read: read(4, D0, LIVE)}, {type: 'save', requestId: 'a'});
  assert.deepEqual([effects.filter(e => e.kind === 'command'), state.notice, state.edited.daily_allowance, state.base_version],
    [[], 'discovery.form.liveBlocksSave', 9, 3]);
  // The save was sent before tab A read version 4: its conflict, then keep mine while live.
  ({state} = run(initialForm(read(3)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'conflict', currentVersion: 4}));
  for (const [requestId, seq] of [['b', 1], ['c', 2]]) {
    ({state, effects} = run(state, {type: 'keepMine', requestId}, {type: 'loaded', seq, read: read(4, D0, LIVE)}));
    assert.deepEqual(effects, [{kind: 'read', seq}]);
    assert.deepEqual([state.conflict?.kind, state.conflict?.read, state.conflict?.current_version], ['save', 'idle', 4]);
    assert.deepEqual([state.notice, state.edited.daily_allowance, state.base_version], ['discovery.form.liveBlocksSave', 9, 3]);
  }
  // Another tab deactivates (version 5); the timer read allows the save: the conflict ends and the base is the read version.
  ({state, effects} = run(state, {type: 'readStarted'}, {type: 'loaded', seq: 3, read: read(5)}));
  assert.deepEqual([state.conflict, state.base_version, state.edited.daily_allowance, state.notice], [null, 5, 9, null]);
  assert.deepEqual(effects, [{kind: 'read', seq: 3}]);
  ({effects} = run(state, {type: 'save', requestId: 'd'}));
  assert.deepEqual(effects.at(-1).body, {request_id: 'd', expected_head: 5, payload: {...D0, daily_allowance: 9}});
});

test('E90: without a keep-mine choice a later read that allows the save keeps the conflict and the base', () => {
  let {state} = run(initialForm(read(3)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'conflict', currentVersion: 4}, {type: 'readStarted'}, {type: 'loaded', seq: 1, read: read(5)});
  assert.deepEqual([state.conflict?.kind, state.base_version], ['save', 3]);
  // An activation sent during the save conflict keeps the conflict: the edits are still not released.
  ({state} = run(state, {type: 'activate', requestId: 'b'}));
  assert.deepEqual([state.in_flight?.kind, state.conflict?.kind], ['activate', 'save']);
});

/** The budget of the E90 case: every order of these events, to the depth of the full row (keep mine, the deactivation read, the save). */
export const E90_BUDGET = Object.freeze({depth: 10, editEqual: 0, activate: 0, deactivate: 0, tick: 0, loadCurrent: 0, checkSaved: 0, resend: 0,
  reload: 0, lostResponse: 0, lostRequest: 0, bSave: 0, readFailed: 0, keepMine: 2, timerRead: 2, save: 2});

test('E90: the checker finds no broken rule in every order of the keep-mine events to depth 10', {timeout: 3_600_000}, () => {
  const out = checkForm(form, E90_BUDGET);
  console.log(`schedule-form-check E90: ${out.states} states`);
  assert.deepEqual(out.violations, {});
  for (const name of ['keepMine', 'bActivate', 'bDeactivate', 'timerRead', 'save', 'conflict', 'loaded']) assert.ok(out.seen.includes(name), name);
});

const ALL = ['configure_schedule', 'change_activation', 'tick_schedule'];
const LIVE = ['change_activation', 'tick_schedule'];
const CAP60 = {...D0, daily_allowance: 60};

test('R1, R6, R9: an older recovery read never replaces the newest applied read', () => {
  const start = (choice, requestId) => run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '55'},
    {type: 'save', requestId: 'r1'}, {type: 'conflict', currentVersion: 2}, {type: choice, requestId}, {type: 'readStarted'},
    {type: 'loaded', seq: 2, read: read(3, CAP60, LIVE)}, {type: 'loaded', seq: 1, read: read(2, CAP60, ALL)});
  const keep = start('keepMine', 'r2');
  assert.deepEqual(keep.effects.filter(e => e.kind === 'command').map(e => e.requestId), ['r1']);
  assert.deepEqual([keep.state.conflict?.kind, keep.state.notice, keep.state.edited.daily_allowance, keep.state.stored.version],
    ['save', 'discovery.form.liveBlocksSave', 55, 3]);
  assert.notEqual(keep.state.base_version, 2);
  const load = start('loadCurrent');
  assert.deepEqual([load.state.base_version, load.state.edited, load.state.stored.version, load.state.conflict], [3, CAP60, 3, null]);
});

/** Every recovery read against a newer timer read, in both orders. The recovery read is seq 1 at version 2 (cap 60, all actions); the
 * timer read is seq 2 at version 3 (cap 60, the actions of the row). `expected` holds literal values: the save heads sent after the
 * first command, the conflict kind, the edited cap, the base and the stored version. */
const RECOVERY_ROWS = [
  // [purpose, actions of the newer read, order, expected]
  ['keepMine', ALL, 'timer first', {heads: [3], conflict: null, cap: 55, base: 3, stored: 3}],
  ['keepMine', LIVE, 'timer first', {heads: [], conflict: 'save', cap: 55, base: 1, stored: 3}],
  ['keepMine', ALL, 'recovery first', {heads: [2], conflict: null, cap: 55, base: 2, stored: 3}],
  ['keepMine', LIVE, 'recovery first', {heads: [2], conflict: null, cap: 55, base: 2, stored: 3}],
  ['loadCurrent', ALL, 'timer first', {heads: [], conflict: null, cap: 60, base: 3, stored: 3}],
  ['loadCurrent', LIVE, 'timer first', {heads: [], conflict: null, cap: 60, base: 3, stored: 3}],
  ['loadCurrent', ALL, 'recovery first', {heads: [], conflict: null, cap: 60, base: 3, stored: 3}],
  ['loadCurrent', LIVE, 'recovery first', {heads: [], conflict: null, cap: 60, base: 3, stored: 3}],
  ['reload', ALL, 'timer first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['reload', LIVE, 'timer first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['reload', ALL, 'recovery first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['reload', LIVE, 'recovery first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['checkSaved', ALL, 'timer first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['checkSaved', LIVE, 'timer first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['checkSaved', ALL, 'recovery first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
  ['checkSaved', LIVE, 'recovery first', {heads: [], conflict: null, cap: 55, base: 1, stored: 3}],
];

for (const [purpose, actions, order, expected] of RECOVERY_ROWS) {
  test(`S16-R1-C1: ${purpose}, a newer read with ${actions.length === 3 ? 'all actions' : 'live actions'}, ${order}`, () => {
    const opening = purpose === 'reload' ? [{type: 'tick', requestId: 'r1'}, {type: 'conflict', currentVersion: 2}]
      : purpose === 'checkSaved' ? [{type: 'save', requestId: 'r1'}, {type: 'uncertain'}] : [{type: 'save', requestId: 'r1'}, {type: 'conflict', currentVersion: 2}];
    const {state} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '55'}, ...opening,
      {type: purpose, requestId: 'r2'}, {type: 'readStarted'});
    const timer = {type: 'loaded', seq: 2, read: read(3, CAP60, actions)};
    const recovery = document => ({type: 'loaded', seq: 1, read: read(document === CAP60 ? 2 : 0, document, document === CAP60 ? ALL : [])});
    const deliver = document => (order === 'timer first' ? run(state, timer, recovery(document)) : run(state, recovery(document), timer));
    const out = deliver(CAP60);
    assert.deepEqual({heads: out.effects.filter(e => e.kind === 'command').map(e => e.body.expected_head), conflict: out.state.conflict?.kind ?? null,
      cap: out.state.edited.daily_allowance, base: out.state.base_version, stored: out.state.stored.version}, expected);
    if (order === 'timer first') {
      // A rejected read: another older read (another document, version and actions) gives the same state and effects.
      const twin = deliver({...D0, daily_allowance: 77_777});
      assert.deepEqual([twin.state, twin.effects], [out.state, out.effects]);
    }
  });
}

/** The budget of the recovery rules: a conflict, one recovery, a change in tab B and one timer read, in every order to depth 8. */
const C1_BUDGET = Object.freeze({depth: 8, editEqual: 0, editDifferent: 0, activate: 0, deactivate: 0, tick: 0, checkSaved: 0, resend: 0, reload: 0,
  lostResponse: 0, lostRequest: 0, readFailed: 0, bDeactivate: 0, save: 1, keepMine: 1, loadCurrent: 1, timerRead: 1, firstOnly: true});

/** The two recovery rules of S16-R1-C1, each with one mutation: the code before the fix took both values from the rejected read. */
const RECOVERY_MUTANTS = {
  'load current takes the rejected read': (state, event) => {
    const out = reduceForm(state, event);
    if (event.type !== 'loaded' || state.waiting?.purpose !== 'loadCurrent' || state.waiting.seq !== event.seq) return out;
    return {...out, state: {...out.state, edited: event.read.current?.document ?? event.read.defaults, base_version: event.read.version}};
  },
  'keep mine saves at the rejected read': (state, event) => {
    const out = reduceForm(state, event);
    if (event.type !== 'loaded' || state.waiting?.purpose !== 'keepMine' || state.waiting.seq !== event.seq) return out;
    const effects = out.effects.map(e => (e.kind === 'command' ? {...e, body: {...e.body, expected_head: event.read.version}} : e));
    return {...out, effects};
  },
};

for (const [rule, mutant] of Object.entries(RECOVERY_MUTANTS)) {
  test(`S16-R1-C1: the checker finds the mutation: ${rule}`, () => {
    const out = checkForm({...form, reduceForm: mutant}, C1_BUDGET);
    assert.notDeepEqual(out.violations, {}, rule);
    console.log(`${rule}: ${Object.keys(out.violations).join('; ')}`);
  });
}

test('S16-R1-C1: the checker finds no broken rule in every order of the recovery events to depth 8', {timeout: 3_600_000}, () => {
  const out = checkForm(form, {...C1_BUDGET, firstOnly: false});
  console.log(`schedule-form-check S16-R1-C1: ${out.states} states`);
  assert.deepEqual(out.violations, {});
});

test('R4: load current takes the document of its read; another command offers one reload', () => {
  let {state} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'conflict', currentVersion: 2}, {type: 'loadCurrent'}, {type: 'loaded', seq: 1, read: read(2, {...D0, daily_allowance: 3})});
  assert.deepEqual([state.edited.daily_allowance, state.base_version, state.conflict, isDirty(state)], [3, 2, null, false]);
  ({state} = run(state, {type: 'edit', field: 'daily_allowance', value: '8'}, {type: 'tick', requestId: 'b'}, {type: 'conflict', currentVersion: 3}));
  const keep = run(state, {type: 'keepMine', requestId: 'c'});
  assert.deepEqual(keep.effects, []);
  ({state} = run(state, {type: 'reload'}, {type: 'loaded', seq: 2, read: read(3)}));
  assert.deepEqual([state.conflict, state.edited.daily_allowance], [null, 8]);
});

test('E75, R7: a receipt ends the command at its version and keeps an edit made during it', () => {
  let {state, effects} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'},
    {type: 'edit', field: 'daily_allowance', value: '10'}, {type: 'accepted', receipt: {status: 'saved', version: 2, mode: 'offline'}});
  assert.deepEqual([state.in_flight, state.base_version, state.edited.daily_allowance], [null, 2, 10]);
  assert.deepEqual(effects.at(-1), {kind: 'read', seq: 1});
  ({state} = run(state, {type: 'loaded', seq: 1, read: read(2, {...D0, daily_allowance: 9})}));
  assert.equal(isDirty(state), true);
});

test('R8: locale, withhold and navigation change no form field', () => {
  const {state} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '9'}, {type: 'save', requestId: 'a'});
  const after = run(state, {type: 'withheld'}, {type: 'navigated'}).state;
  assert.equal(after, state);
  const localized = run(state, {type: 'localeChanged', locale: 'ko'}).state;
  assert.deepEqual({...localized, locale: 'en'}, {...state});
});

test('R9: without configure_schedule a save and keep mine send nothing and show the live block', () => {
  let {state, effects} = run(initialForm(read(1, D0, ['change_activation', 'tick_schedule'])), {type: 'edit', field: 'daily_allowance', value: '9'},
    {type: 'save', requestId: 'a'});
  assert.deepEqual([effects, state.notice, state.edited.daily_allowance], [[], 'discovery.form.liveBlocksSave', 9]);
  ({state, effects} = run(state, {type: 'readStarted'}, {type: 'loaded', seq: 1, read: read(2)}, {type: 'save', requestId: 'b'}));
  assert.deepEqual(effects.at(-1).body.payload.daily_allowance, 9);
});

test('E79: the checker finds no broken rule in every order of the default budget and sees each event', {timeout: 3_600_000}, () => {
  assert.equal(BUDGET.depth, 8);
  const out = checkForm(form);
  console.log(`schedule-form-check: ${out.states} states`);
  assert.deepEqual(out.violations, {});
  assert.ok(out.states > 100_000);
  assert.deepEqual(ALPHABET.filter(name => !out.seen.includes(name)), []);
});

/** One mutation for each rule: the checker must find each one. */
const MUTANTS = {
  R1: (state, event) => (event.type === 'loaded' ? reduceForm({...state, edited: state.stored.document}, event) : reduceForm(state, event)),
  R2: (state, event) => reduceForm(event.type === 'save' ? {...state, in_flight: null} : state, event),
  R3: (state, event) => reduceForm(event.type === 'save' ? {...state, uncertain: null} : state, event),
  R4: (state, event) => {
    const out = reduceForm(state, event);
    return event.type === 'conflict' ? {...out, state: {...out.state, edited: state.stored.document}} : out;
  },
  R5: (state, event) => {
    const out = reduceForm(state, event);
    const effects = out.effects.map(e => (e.kind === 'command' && event.type === 'loaded' ? {...e, body: {...e.body, expected_head: state.base_version}} : e));
    return {...out, effects};
  },
  R6: (state, event) => reduceForm(event.type === 'loaded' ? {...state, last_read_seq: 0, stored: {...state.stored, version: 0}} : state, event),
  R7: (state, event) => {
    const out = reduceForm(state, event);
    return event.type === 'accepted' ? {...out, state: {...out.state, base_version: state.base_version}} : out;
  },
  R8: (state, event) => {
    const out = reduceForm(state, event);
    return event.type === 'localeChanged' ? {...out, state: {...out.state, edited: state.stored.document}} : out;
  },
  R9: (state, event) => reduceForm(event.type === 'save' ? {...state, allowed: [...state.allowed, 'configure_schedule']} : state, event),
  dirty: (state, event) => {
    const out = reduceForm(state, event);
    return {...out, state: {...out.state, dirty: isDirty(out.state)}};
  },
};

for (const [rule, mutant] of Object.entries(MUTANTS)) {
  test(`E79: the checker finds the mutation of ${rule}`, () => {
    const out = checkForm({...form, reduceForm: mutant}, {depth: 6, firstOnly: true});
    assert.notDeepEqual(out.violations, {}, rule);
  });
}

/** The two keep-mine rules of decision S16-gatefix 3, each with one mutation (the first is the defect before the fix). */
const KEEP_MUTANTS = {
  'keep mine drops the conflict when it sends nothing': (state, event) => {
    const out = reduceForm(state, event);
    const resolves = event.type === 'loaded' && state.waiting?.purpose === 'keepMine' && state.waiting.seq === event.seq;
    return resolves && !out.effects.some(e => e.kind === 'command') ? {...out, state: {...out.state, conflict: null}} : out;
  },
  'the release keeps the old base': (state, event) => {
    const out = reduceForm(state, event);
    const released = event.type === 'loaded' && state.conflict !== null && out.state.conflict === null && state.waiting?.seq !== event.seq;
    return released ? {...out, state: {...out.state, base_version: state.base_version}} : out;
  },
};

for (const [rule, mutant] of Object.entries(KEEP_MUTANTS)) {
  test(`E90: the checker finds the mutation: ${rule}`, () => {
    const out = checkForm({...form, reduceForm: mutant}, {...E90_BUDGET, firstOnly: true});
    assert.notDeepEqual(out.violations, {}, rule);
    console.log(`${rule}: ${Object.keys(out.violations).join('; ')}`);
  });
}

// S16-R2-C2 and C3: edits and resend while a save is in flight, uncertain or between its receipt and the next DR1 read.

const commands = effects => effects.filter(e => e.kind === 'command');
const readSeq = effects => effects.filter(e => e.kind === 'read').at(-1).seq;
const CAP55 = {...D0, daily_allowance: 55};

for (const [order, opening] of [
  ['the edit after the unknown result', [{type: 'save', requestId: 'r1'}, {type: 'uncertain'}, {type: 'edit', field: 'daily_allowance', value: '55'}]],
  ['the edit while the save is in flight', [{type: 'save', requestId: 'r1'}, {type: 'edit', field: 'daily_allowance', value: '55'}, {type: 'uncertain'}]],
]) {
  test(`R3, E108: an explicit resend after an edit sends the retained command and keeps the edit (${order})`, () => {
    const first = run(initialForm(read(1)), opening[0]);
    const r1 = commands(first.effects)[0];
    assert.deepEqual(r1.body, {request_id: 'r1', expected_head: 1, payload: D0});
    let {state, effects} = run(first.state, ...opening.slice(1), {type: 'resend'});
    assert.deepEqual(commands(effects), [{kind: 'command', command: 'save', requestId: 'r1', body: r1.body}]);
    assert.deepEqual([state.uncertain, state.in_flight?.request_id, state.edited.daily_allowance], [null, 'r1', 55]);
    ({state, effects} = run(state, {type: 'accepted', receipt: {status: 'saved', version: 2}}));
    ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, D0)}));
    assert.deepEqual([isDirty(state), state.edited.daily_allowance, state.base_version], [true, 55, 2]);
  });
}

test('R3: the resend of every command kind sends the retained command, whatever the form document is', () => {
  for (const kind of ['save', 'activate', 'deactivate', 'tick']) {
    const sent = run(initialForm(read(1)), {type: kind, requestId: 'r1'});
    const retained = commands(sent.effects)[0];
    const {state, effects} = run(sent.state, {type: 'uncertain'}, {type: 'edit', field: 'lookback_days', value: '9'}, {type: 'resend'});
    assert.deepEqual(commands(effects), [retained], kind);
    assert.deepEqual([state.in_flight?.request_id, state.edited.lookback_days], ['r1', 9], kind);
  }
});

test('R9: the resend of an unknown save without configure_schedule sends nothing and shows the live block', () => {
  const {state, effects} = run(initialForm(read(1)), {type: 'save', requestId: 'r1'}, {type: 'uncertain'},
    {type: 'edit', field: 'daily_allowance', value: '55'}, {type: 'readStarted'}, {type: 'loaded', seq: 1, read: read(2, D0, LIVE)}, {type: 'resend'});
  assert.deepEqual(commands(effects).map(e => e.requestId), ['r1']);
  assert.deepEqual([state.notice, state.uncertain?.request_id, state.in_flight], ['discovery.form.liveBlocksSave', 'r1', null]);
});

for (const status of ['accepted', 'duplicate']) {
  test(`E75, R7: an edit back to the stored value during a save stays after the next DR1 read (${status})`, () => {
    let {state, effects} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '55'}, {type: 'save', requestId: 'r1'},
      {type: 'edit', field: 'daily_allowance', value: '50'}, {type: status, receipt: {status: status === 'accepted' ? 'saved' : 'duplicate', version: 2}});
    ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, CAP55)}));
    assert.deepEqual([state.edited.daily_allowance, form.fieldText(state, 'daily_allowance'), isDirty(state), state.base_version], [50, '50', true, 2]);
  });
}

test('E75, R7: an edit back to the stored value stays after a DR1 read while the save is in flight', () => {
  const {state} = run(initialForm(read(1)), {type: 'edit', field: 'daily_allowance', value: '55'}, {type: 'save', requestId: 'r1'},
    {type: 'edit', field: 'daily_allowance', value: '50'}, {type: 'readStarted'}, {type: 'loaded', seq: 1, read: read(2, CAP55)});
  assert.deepEqual([state.edited.daily_allowance, form.fieldText(state, 'daily_allowance'), isDirty(state), state.base_version, state.in_flight?.request_id],
    [50, '50', true, 1, 'r1']);
});

const K2 = {key: 'k2', query: 'q2', subject_ids: ['s2']};
const EMPTY = {key: '', query: '', subject_ids: []};
const keywordEdit = (part, value) => ({type: 'edit', field: 'keywords', index: 0, part, value});
/** Each document field and row change: [name, stored document, the edit before the save, the edit back after the save]. */
const REVERT_ROWS = [
  ['timezone', D0, {type: 'edit', field: 'timezone', value: 'UTC'}, {type: 'edit', field: 'timezone', value: 'Asia/Seoul'}],
  ['daily_at', D0, {type: 'edit', field: 'daily_at', value: '10:00'}, {type: 'edit', field: 'daily_at', value: '09:00'}],
  ['lookback_days', D0, {type: 'edit', field: 'lookback_days', value: '8'}, {type: 'edit', field: 'lookback_days', value: '7'}],
  ['daily_allowance', D0, {type: 'edit', field: 'daily_allowance', value: '55'}, {type: 'edit', field: 'daily_allowance', value: '50'}],
  ['keyword key', D0, keywordEdit('key', 'b'), keywordEdit('key', 'sunscreen')],
  ['keyword query', D0, keywordEdit('query', 'changed'), keywordEdit('query', 'sunscreen review')],
  ['keyword subject_ids', D0, keywordEdit('subject_ids', 'brand:b'), keywordEdit('subject_ids', 'product:sunscreen')],
  ['a removed row', D0, {type: 'addKeyword'}, {type: 'removeKeyword', index: 1}],
  ['an added row', {...D0, keywords: [...D0.keywords, EMPTY]}, {type: 'removeKeyword', index: 1}, {type: 'addKeyword'}],
];

for (const [name, stored, change, back] of REVERT_ROWS) {
  test(`S16-R2-C3: ${name} changed back during a save stays after the read of the saved version`, () => {
    const {state: sent, effects: sentEffects} = run(initialForm(read(1, stored)), change, {type: 'save', requestId: 'r1'});
    const saved = commands(sentEffects)[0].body.payload;
    assert.notDeepEqual(saved, stored);
    let {state, effects} = run(sent, back, {type: 'accepted', receipt: {status: 'saved', version: 2}});
    assert.deepEqual(state.edited, stored);
    ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, saved)}));
    assert.deepEqual([state.edited, isDirty(state), state.base_version], [stored, true, 2]);
  });
}

test('R7: an edit that equals the saved version is clean after its read, and a later read takes a newer version', () => {
  let {state, effects} = run(initialForm(read(1)), {type: 'save', requestId: 'r1'}, {type: 'edit', field: 'daily_allowance', value: '55'},
    {type: 'accepted', receipt: {status: 'saved', version: 2}});
  ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, CAP55)}));
  assert.deepEqual([isDirty(state), state.base_version], [false, 2]);
  ({state} = run(state, {type: 'readStarted'}, {type: 'loaded', seq: 2, read: read(3, CAP60)}));
  assert.deepEqual([state.edited.daily_allowance, isDirty(state)], [60, false]);
});

/** The positive rules of S16-R2-C2 (R3) and S16-R2-C3 (R7), each with one mutation that the checker must find at the default alphabet. */
const ROUND2_MUTANTS = {
  'R3: the resend is inert': (state, event) => (event.type === 'resend' ? {state, effects: []} : reduceForm(state, event)),
  'R7: a read forgets the edit made after the send': (state, event) => reduceForm(event.type === 'loaded' ? {...state, edited_since_send: null} : state, event),
};

for (const [rule, mutant] of Object.entries(ROUND2_MUTANTS)) {
  test(`S16-R2: the checker finds the mutation: ${rule}`, () => {
    const out = checkForm({...form, reduceForm: mutant}, {depth: 6, firstOnly: true});
    assert.ok(Object.keys(out.violations).some(text => text.startsWith(rule.slice(0, 3))), JSON.stringify(out.violations));
    console.log(`${rule}: ${Object.keys(out.violations).join('; ')}`);
  });
}


// S16-R3-C1: the end of the fact "edited since the send" and the base after a receipt (R1, R6, R7).

const receipt = (status, version) => ({type: status, receipt: {status: status === 'accepted' ? 'saved' : 'duplicate', version}});
const editCap = value => ({type: 'edit', field: 'daily_allowance', value});

for (const kind of ['tick', 'activate', 'deactivate', 'save']) {
  test(`R7, S16-R2-C3: an edit after the receipt stays when another command starts before the post-receipt read (${kind})`, () => {
    let {state, effects} = run(initialForm(read(1)), editCap('55'), {type: 'save', requestId: 'r1'}, receipt('accepted', 2));
    const seq = readSeq(effects);
    ({state, effects} = run(state, editCap('50'), {type: kind, requestId: 'r2'}));
    assert.deepEqual(commands(effects).map(e => e.requestId), ['r2']);
    ({state} = run(state, {type: 'loaded', seq, read: read(2, CAP55)}));
    assert.deepEqual([state.edited.daily_allowance, isDirty(state), state.base_version], [50, true, 2]);
  });
}

for (const [name, outcome] of [['a conflict', {type: 'conflict', currentVersion: 3}], ['a refusal', {type: 'refused', reason: 'schedule_request_conflict'}]]) {
  test(`R7, S16-R2-C3: ${name} of the second command does not end the edit fact of the first receipt`, () => {
    let {state, effects} = run(initialForm(read(1)), editCap('55'), {type: 'save', requestId: 'r1'}, receipt('accepted', 2));
    const seq = readSeq(effects);
    ({state} = run(state, editCap('50'), {type: 'save', requestId: 'r2'}, outcome, {type: 'loaded', seq, read: read(2, CAP55)}));
    assert.deepEqual([state.edited.daily_allowance, isDirty(state), state.base_version], [50, true, 2]);
  });
}

test('R7, S16-R2-C3: after a failed post-receipt read, an edit stays through the next command, its receipt and its read', () => {
  let {state, effects} = run(initialForm(read(1)), editCap('55'), {type: 'save', requestId: 'r1'}, receipt('accepted', 2));
  ({state, effects} = run(state, {type: 'readFailed', seq: readSeq(effects)}, editCap('50'), {type: 'tick', requestId: 'r2'},
    {type: 'accepted', receipt: {status: 'acknowledged', version: 2}}));
  ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, CAP55)}));
  assert.deepEqual([state.edited.daily_allowance, isDirty(state), state.base_version], [50, true, 2]);
});

for (const [name, opening] of [
  ['accepted', [editCap('55'), {type: 'save', requestId: 'r1'}, {type: 'readStarted'}, editCap('50'), receipt('accepted', 2)]],
  ['duplicate', [editCap('55'), {type: 'save', requestId: 'r1'}, {type: 'readStarted'}, editCap('50'), receipt('duplicate', 2)]],
  ['exact resend after an unknown result', [editCap('55'), {type: 'save', requestId: 'r1'}, {type: 'readStarted'}, editCap('50'),
    {type: 'uncertain'}, {type: 'resend'}, receipt('duplicate', 2)]],
]) {
  test(`R7, R6: a read that started before the receipt neither ends the edit fact nor lowers the base (${name})`, () => {
    let {state, effects} = run(initialForm(read(1)), ...opening);
    assert.deepEqual(effects.filter(e => e.kind === 'read').map(e => e.seq), [1, 2]);
    ({state} = run(state, {type: 'loaded', seq: 1, read: read(1, D0)}));
    assert.equal(state.base_version, 2);
    ({state} = run(state, {type: 'loaded', seq: 2, read: read(2, CAP55)}));
    assert.deepEqual([state.base_version, state.edited.daily_allowance, isDirty(state)], [2, 50, true]);
  });
}

/** The two rules of S16-R3-C1, each with one mutation that the checker must find at the default alphabet. */
const ROUND3_MUTANTS = {
  'send resets the fact': ['R7', (state, event) => {
    const out = reduceForm(state, event);
    return out.effects.some(e => e.kind === 'command') && state.edited_since_send === true ? {...out, state: {...out.state, edited_since_send: false}} : out;
  }],
  'a stale read ends the fact or lowers the base': ['R6', (state, event) => reduceForm(event.type === 'loaded' ? {...state, receipt: null} : state, event)],
};

for (const [rule, [prefix, mutant]] of Object.entries(ROUND3_MUTANTS)) {
  test(`S16-R3-C1: the checker finds the mutation: ${rule}`, () => {
    const out = checkForm({...form, reduceForm: mutant}, {depth: 6, firstOnly: true});
    assert.ok(Object.keys(out.violations).some(text => text.startsWith(prefix)), JSON.stringify(out.violations));
    console.log(`${rule}: ${Object.keys(out.violations).join('; ')}`);
  });
}

for (const recovery of ['keepMine', 'loadCurrent']) {
  test(`R5, R6: a ${recovery} read below the version of a later receipt counts as a failed read (S16-R3-C1)`, () => {
    // A save conflict (tab B saved v2), a tick while the conflict stays, the recovery read (v2), tab B activates (v3), the tick receipt v3.
    let {state, effects} = run(initialForm(read(1)), editCap('55'), {type: 'save', requestId: 'r1'}, {type: 'conflict', currentVersion: 2},
      {type: 'tick', requestId: 'r2'}, {type: recovery, requestId: 'r3'});
    const seq = readSeq(effects);
    ({state, effects} = run(state, {type: 'accepted', receipt: {status: 'acknowledged', version: 3}},
      {type: 'loaded', seq, read: read(2, D0)}));
    assert.deepEqual(commands(effects), []);
    assert.deepEqual([state.conflict?.kind, state.conflict?.read, state.edited.daily_allowance, state.base_version, state.stored.version],
      ['save', 'failed', 55, 3, 1]);
  });
}

/** The recovery rule of S16-R3-C1 with one mutation, in a budget of the events of its path. */
const RECOVERY_FLOOR_BUDGET = Object.freeze({depth: 8, editEqual: 0, editDifferent: 0, activate: 0, deactivate: 0, loadCurrent: 0, checkSaved: 0,
  resend: 0, reload: 0, lostResponse: 0, lostRequest: 0, readFailed: 0, row: 0, timerRead: 0, bDeactivate: 0, save: 1, firstOnly: true});

test('S16-R3-C1: the checker finds the mutation: a recovery read ignores the receipt version', () => {
  const mutant = (state, event) => reduceForm(event.type === 'loaded' && state.waiting?.seq === event.seq ? {...state, receipt: null} : state, event);
  const out = checkForm({...form, reduceForm: mutant}, RECOVERY_FLOOR_BUDGET);
  assert.ok(Object.keys(out.violations).some(text => text.startsWith('R5, R6') || text.startsWith('R6')), JSON.stringify(out.violations));
  console.log(`a recovery read ignores the receipt version: ${Object.keys(out.violations).join('; ')}`);
  assert.deepEqual(checkForm(form, {...RECOVERY_FLOOR_BUDGET, firstOnly: false}).violations, {});
});


// S16-R4-C4: a control is offered and handled only in the states that R1-R9 allow (`offers`, AC11 R2-R5, R9, S16-G4).

const CONTROLS = ['checkSaved', 'resend', 'save', 'activate', 'deactivate', 'tick', 'loadCurrent', 'keepMine', 'reload', 'addKeyword', 'removeKeyword'];
const offered = state => CONTROLS.filter(name => form.offers(state)[name] === true);
const UNREADABLE = {state: 'unreadable', code: 'schedule_value_unreadable'};
const ROWS = count => Array.from({length: count}, (_, index) => ({key: `k${index}`, query: `q${index}`, subject_ids: []}));
const COMMANDS = ['save', 'activate', 'deactivate', 'tick'];
const EDITS = ['addKeyword', 'removeKeyword'];
/** A save conflict with the edit 55 (tab B saved version 2), then `kind` in flight; `lost` makes its result unknown. */
const conflictThen = (kind, lost) => run(initialForm(read(1)), editCap('55'), {type: 'save', requestId: 'r1'}, {type: 'conflict', currentVersion: 2},
  ...(kind ? [{type: kind, requestId: 'r2'}] : []), ...(lost ? [{type: 'uncertain'}] : []));

const OFFER_ROWS = [
  ['no command open, every action allowed', () => initialForm(read(1)), [...COMMANDS, ...EDITS]],
  ['a save in flight', () => run(initialForm(read(1)), {type: 'save', requestId: 'r1'}).state, EDITS],
  ['a save result unknown', () => run(initialForm(read(1)), {type: 'save', requestId: 'r1'}, {type: 'uncertain'}).state, ['checkSaved', 'resend', ...EDITS]],
  ['a check read open', () => run(initialForm(read(1)), {type: 'save', requestId: 'r1'}, {type: 'uncertain'}, {type: 'checkSaved'}).state,
    ['resend', ...EDITS]],
  ['a save conflict', () => conflictThen(null, false).state, [...COMMANDS, 'loadCurrent', 'keepMine', ...EDITS]],
  ['a save conflict with its read open', () => run(conflictThen(null, false).state, {type: 'loadCurrent'}).state, EDITS],
  ['a save conflict and an activation in flight (R4, R5 unchanged)', () => conflictThen('activate', false).state, ['loadCurrent', 'keepMine', ...EDITS]],
  ['a save conflict and an unknown activation (C4)', () => conflictThen('activate', true).state, ['checkSaved', 'resend', ...EDITS]],
  ['a save conflict and an unknown deactivation (C4)', () => conflictThen('deactivate', true).state, ['checkSaved', 'resend', ...EDITS]],
  ['a save conflict and an unknown tick (C4)', () => conflictThen('tick', true).state, ['checkSaved', 'resend', ...EDITS]],
  ['an activation conflict', () => run(initialForm(read(1)), {type: 'activate', requestId: 'r1'}, {type: 'conflict', currentVersion: 2}).state,
    [...COMMANDS, 'reload', ...EDITS]],
  ['live mode (no configure_schedule)', () => initialForm(read(3, D0, LIVE)), ['activate', 'deactivate', 'tick', ...EDITS]],
  ['version 0', () => initialForm(read(0, D0, ['configure_schedule'])), ['save', 'addKeyword']],
  ['no operator (no allowed action)', () => initialForm(read(1, D0, [])), EDITS],
  ['unreadable mode (only change_activation)', () => initialForm(read(1, D0, ['change_activation'])), ['activate', 'deactivate', ...EDITS]],
  ['an unreadable keyword list', () => initialForm(read(1, {...D0, keywords: UNREADABLE})), COMMANDS],
  ['ten keywords', () => initialForm(read(1, {...D0, keywords: ROWS(10)})), [...COMMANDS, 'removeKeyword']],
];

for (const [name, make, expected] of OFFER_ROWS) {
  test(`S16-R4-C4: offers in the state "${name}"`, () => {
    assert.deepEqual(offered(make()), expected);
  });
}

test('S16-R4-C4: in every state of the table, a control that is not offered starts nothing and changes no field', () => {
  const event = (name, index) => (name === 'removeKeyword' ? {type: name, index} : {type: name, requestId: `x-${name}`});
  for (const [name, make] of OFFER_ROWS) {
    const state = make();
    for (const control of CONTROLS.filter(item => !form.offers(state)[item])) {
      for (const index of control === 'removeKeyword' ? [0, -1] : [0]) {
        const out = reduceForm(state, event(control, index));
        // R3: a save or command event with the retained command is the exact resend; that is the only send that is not offered.
        const resend = state.uncertain !== null && commands(out.effects).every(e => e.requestId === state.uncertain.request_id);
        if (resend && out.effects.length > 0) continue;
        assert.deepEqual(out.effects, [], `${name}: ${control}`);
        const {notice: _a, ...after} = out.state;
        const {notice: _b, ...before} = state;
        assert.equal(canonical(after), canonical(before), `${name}: ${control}`);
      }
    }
  }
});

for (const kind of ['activate', 'deactivate', 'tick']) {
  test(`S16-R4-C4: after a save conflict, an unknown ${kind} result ignores load current and keep mine; the check shows them again`, () => {
    let {state, effects} = conflictThen(kind, true);
    assert.deepEqual(commands(effects).map(e => e.requestId), ['r1', 'r2']);
    for (const recovery of ['loadCurrent', 'keepMine']) {
      const out = reduceForm(state, {type: recovery, requestId: 'r3'});
      assert.deepEqual(out.effects, [], recovery);
      assert.equal(canonical(out.state), canonical(state), recovery);
    }
    ({state, effects} = run(state, {type: 'checkSaved'}));
    ({state} = run(state, {type: 'loaded', seq: readSeq(effects), read: read(2, D0)}));
    assert.equal(state.uncertain, null);
    assert.deepEqual([state.conflict?.kind, state.edited.daily_allowance], ['save', 55]);
    assert.deepEqual(offered(state).filter(name => name === 'loadCurrent' || name === 'keepMine'), ['loadCurrent', 'keepMine']);
  });
}

test('S16-R4-C4: an unknown result also ignores reload of a command conflict', () => {
  const {state} = run(initialForm(read(1)), {type: 'tick', requestId: 'r1'}, {type: 'uncertain'});
  const blocked = {...state, conflict: {kind: 'activate', current_version: 2, read: 'idle'}};
  const out = reduceForm(blocked, {type: 'reload'});
  assert.deepEqual(out.effects, []);
  assert.equal(canonical(out.state), canonical(blocked));
});

for (const recovery of ['loadCurrent', 'keepMine']) {
  test(`S16-R4-C4: a ${recovery} read that resolves after the command result became unknown keeps the edits and the conflict`, () => {
    let {state, effects} = run(conflictThen('activate', false).state, {type: recovery, requestId: 'r3'});
    const seq = readSeq(effects);
    ({state, effects} = run(state, {type: 'uncertain'}, {type: 'loaded', seq, read: read(2, D0)}));
    assert.deepEqual(commands(effects), []);
    assert.deepEqual([state.uncertain?.kind, state.conflict?.kind, state.conflict?.read === 'pending', state.edited.daily_allowance],
      ['activate', 'save', false, 55]);
    assert.deepEqual(offered(state), ['checkSaved', 'resend', ...EDITS]);
  });
}

/** One mutation for each new checker assertion of S16-R4-C4. A mutation of `offers` changes what the screen shows; the reducer guards stay. */
const offersWith = change => ({...form, offers: state => ({...form.offers(state), ...change(state)})});
/** The reducer without the C4 guard: `kinds` events while a result is not known act as if it were known; the unknown command stays. */
const unguarded = test_ => (state, event) => {
  if (state.uncertain === null || !test_(state, event)) return reduceForm(state, event);
  const out = reduceForm({...state, uncertain: null}, event);
  return {...out, state: {...out.state, uncertain: state.uncertain}};
};
const RECOVERY_UNKNOWN_BUDGET = Object.freeze({depth: 8, editEqual: 0, deactivate: 0, tick: 0, keepMine: 0, checkSaved: 0, resend: 0, reload: 0,
  lostRequest: 0, bActivate: 0, bDeactivate: 0, timerRead: 0, readFailed: 0, row: 0, save: 1, firstOnly: true});
const ROUND4_MUTANTS = {
  'load current is offered while a result is not known': ['R3: a control other than', offersWith(s => ({loadCurrent: s.conflict?.kind === 'save' && s.conflict.read !== 'pending'}))],
  'the resend is not offered': ['R3: the check or the resend is not offered', offersWith(() => ({resend: false}))],
  'the check is offered while its read is open': ['R3: the check or the resend is offered with no', offersWith(s => ({checkSaved: s.uncertain !== null}))],
  'save is offered while a command is in flight': ['R2: a command is offered', offersWith(s => ({save: s.uncertain === null && s.allowed.includes('configure_schedule')}))],
  'reload is offered for a save conflict': ['R4: a recovery is offered that does not match', offersWith(s => ({reload: s.conflict !== null && s.uncertain === null}))],
  'keep mine is offered while its read is open': ['R4, R5: the recovery of a conflict', offersWith(s => ({keepMine: s.conflict?.kind === 'save' && s.uncertain === null}))],
  'save is offered without configure_schedule': ['R9: a command is offered without', offersWith(s => ({save: s.in_flight === null && s.uncertain === null && s.waiting === null}))],
  'tick is never offered': ['R2, R9: a command with its allowed action is not offered', offersWith(() => ({tick: false}))],
  'remove is offered with no row': ['AC11: a row control does not match', offersWith(() => ({removeKeyword: true}))],
  'the reducer acts on load current and keep mine while a result is not known': ['R2, R3: a control that is not offered',
    {...form, reduceForm: unguarded((state, event) => event.type === 'loadCurrent' || event.type === 'keepMine')}],
};

for (const [rule, [prefix, module]] of Object.entries(ROUND4_MUTANTS)) {
  test(`S16-R4-C4: the checker finds the mutation: ${rule}`, () => {
    const out = checkForm(module, {depth: 6, firstOnly: true});
    assert.ok(Object.keys(out.violations).some(text => text.startsWith(prefix)), JSON.stringify(out.violations));
    console.log(`${rule}: ${Object.keys(out.violations).join('; ')}`);
  });
}

test('S16-R4-C4: the checker finds the mutation: a load current read resolves the conflict while a result is not known', () => {
  const mutant = unguarded((state, event) => event.type === 'loaded' && state.waiting?.seq === event.seq && state.waiting.purpose === 'loadCurrent');
  const out = checkForm({...form, reduceForm: mutant}, RECOVERY_UNKNOWN_BUDGET);
  assert.ok(Object.keys(out.violations).some(text => text.startsWith('R3: a recovery read resolved')), JSON.stringify(out.violations));
  console.log(`a load current read resolves the conflict while a result is not known: ${Object.keys(out.violations).join('; ')}`);
  assert.deepEqual(checkForm(form, {...RECOVERY_UNKNOWN_BUDGET, firstOnly: false}).violations, {});
});
