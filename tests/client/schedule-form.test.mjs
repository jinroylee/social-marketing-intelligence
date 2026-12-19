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
