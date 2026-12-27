/** S22 AC11: the command and selection reducer, one test for each row E76-E89, E150 and E151 at the reducer level. */
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {ERROR, RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {CONTROLS, MAX_SELECTED, ROW_CONTROLS, alertTarget, initialInvestigation, investigationEvent, offerRow, offers, reduceInvestigation,
  targetKind, targetState, windowTarget} from '../../src/smi_review/static/client/investigation-form.mjs';
import {RECORDED} from './monitoring-values.mjs';

const uuid = (group, n) => `00000000-0000-4000-${group}-${String(n).padStart(12, '0')}`;
const capture = n => uuid('a000', n);
const request = n => uuid('8000', n);
const W = windowTarget(uuid('b000', 1)), W2 = windowTarget(uuid('b000', 2)), A = alertTarget('volume', uuid('c000', 1));
const AVAILABLE = RECORDED.window.data.members.find(member => member.state === 'available');
const WITHDRAWN = RECORDED.windowLost.data.members.find(member => member.state === 'source_withdrawn');
const member = (n, gone = false) => (gone ? {...WITHDRAWN, observation_id: capture(n)} : {...AVAILABLE, observation_id: capture(n)});
const page = (ns, gone = []) => ({...RECORDED.window.data, members: ns.map(n => member(n, gone.includes(n))), member_count: ns.length});
const freeze = value => {
  if (value !== null && typeof value === 'object' && !Object.isFrozen(value)) { Object.freeze(value); Object.values(value).forEach(freeze); }
  return value;
};

/** A screen of the reducer: it keeps the state, records every effect, starts reads as the screen does and freezes each state. */
function screen() {
  const s = {state: freeze(initialInvestigation()), effects: []};
  s.send = event => {
    const out = reduceInvestigation(s.state, event);
    s.state = freeze(out.state);
    s.effects.push(...out.effects);
    if (out.effects.some(effect => effect.kind === 'open')) s.send({type: 'leave'});
    return out;
  };
  s.start = (target, key) => { s.send({type: 'readStarted', target, key}); return s.state.next_seq; };
  s.load = (target, key, data, allowed = [], seq = s.start(target, key)) => s.send({type: 'loaded', target, key, seq, data, allowed});
  s.openWindow = (target = W, ns = [1, 2, 3]) => {
    s.send({type: 'open', target});
    s.load(target, 'members', page(ns));
    s.load(target, 'promotions', {promotions: []}, ['promote_captures']);
  };
  s.openAlert = (target = A) => {
    s.send({type: 'open', target});
    s.load(target, 'investigations', {investigations: []}, ['investigate_alert']);
  };
  s.t = (target = W) => targetState(s.state, target);
  s.take = () => s.effects.splice(0);
  return s;
}

test('E76: an MR5 page that started before a capture was removed and answers after the page that removed it changes nothing', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  const older = s.start(W, 'members');
  s.load(W, 'members', page([1, 2, 3], [1]));
  assert.deepEqual(s.t().selected, []);
  assert.deepEqual(s.t().removed, [capture(1)]);
  const before = s.state;
  const out = s.send({type: 'loaded', target: W, key: 'members', seq: older, data: page([1, 2, 3]), allowed: []});
  assert.equal(out.state, before);
  assert.deepEqual(out.effects, []);
  assert.deepEqual(s.t().shown, [capture(2), capture(3)]);
});

test('E77: 20 selected IDs over two member pages; a 21st select is ignored and the 20 IDs stay in selection order', () => {
  const s = screen();
  const first = Array.from({length: 10}, (_, i) => i + 1), second = Array.from({length: 11}, (_, i) => i + 11);
  s.openWindow(W, first);
  for (const n of first) s.send({type: 'select', target: W, id: capture(n)});
  s.send({type: 'pageOpened', target: W});
  assert.equal(offers(s.state, W).select, false);
  s.load(W, 'members', page(second));
  for (const n of second.slice(0, 10)) s.send({type: 'select', target: W, id: capture(n)});
  assert.equal(offerRow(s.state, W), 5);
  const before = s.state;
  const out = s.send({type: 'select', target: W, id: capture(21)});
  assert.equal(out.state, before);
  assert.equal(MAX_SELECTED, 20);
  assert.deepEqual(s.t().selected, [...first, ...second.slice(0, 10)].map(capture));
});

test('E78: select A, select B, unselect A, select A; promote sends [B, A]', () => {
  const s = screen();
  s.openWindow();
  for (const [type, n] of [['select', 1], ['select', 2], ['unselect', 1], ['select', 1]]) s.send({type, target: W, id: capture(n)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  assert.deepEqual(s.take(), [{kind: 'command', target: W, command: 'promote', requestId: request(1),
    body: {request_id: request(1), payload: {observation_ids: [capture(2), capture(1)]}}}]);
});

test('E79: promote two times before the answer gives one command', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  const before = s.state;
  const out = s.send({type: 'promote', target: W, requestId: request(2)});
  assert.equal(out.state, before);
  assert.equal(s.take().filter(effect => effect.kind === 'command').length, 1);
  assert.equal(s.t().in_flight.request_id, request(1));
});

test('E80: a lost answer, then resend, and the server saved the first one: the same request ID and body, duplicate, one open', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  const [sent] = s.take();
  s.send({type: 'uncertain', target: W, requestId: request(1)});
  assert.deepEqual(offers(s.state, W), Object.fromEntries(CONTROLS.map(name => [name, ['resend', 'discardUncertain'].includes(name)])));
  s.take();
  s.send({type: 'resend', target: W});
  const [again] = s.take();
  assert.deepEqual(again, sent);
  s.send({type: 'duplicate', target: W, requestId: request(1), id: uuid('9000', 1)});
  s.send({type: 'duplicate', target: W, requestId: request(1), id: uuid('9000', 1)});
  const effects = s.take();
  assert.deepEqual(effects.filter(effect => effect.kind === 'open'), [{kind: 'open', target: W, view: 'promotion', id: uuid('9000', 1), synthetic: false}]);
  assert.equal(effects.filter(effect => effect.kind === 'result').length, 1);
  assert.equal(s.state.open, null);
});

test('E81: a lost answer, leave the window view and return: resend and discardUncertain show, the pending body stays, the selection is empty', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  s.send({type: 'uncertain', target: W, requestId: request(1)});
  s.send({type: 'leave'});
  s.openWindow();
  assert.equal(offerRow(s.state, W), 2);
  assert.deepEqual(s.t().uncertain.body, {request_id: request(1), payload: {observation_ids: [capture(1)]}});
  assert.deepEqual(s.t().selected, []);
});

test('E82: promote in window A, open window B, the answer of A comes: no view opens, the result names A, the selection of B stays', () => {
  const s = screen();
  s.openWindow(W);
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  s.openWindow(W2);
  s.send({type: 'select', target: W2, id: capture(2)});
  s.take();
  const b = s.t(W2);
  s.send({type: 'accepted', target: W, requestId: request(1), id: uuid('9000', 1)});
  assert.deepEqual(s.take(), [{kind: 'result', target: W, command: 'promote', status: 'accepted', reason: null, id: uuid('9000', 1)}]);
  assert.equal(s.t(W2), b);
  assert.equal(s.state.open, W2);
  assert.equal(s.t(W).in_flight, null);
});

test('E83: accepted then a late uncertain result, and uncertain, resend, accepted: one result each, and F5 does not start again', () => {
  const s = screen();
  s.openAlert();
  s.send({type: 'investigate', target: A, requestId: request(1)});
  s.send({type: 'accepted', target: A, requestId: request(1), id: uuid('9000', 1)});
  s.openAlert();
  s.take();
  const before = s.state;
  assert.equal(s.send({type: 'uncertain', target: A, requestId: request(1)}).state, before);
  assert.equal(s.t(A).uncertain, null);
  s.send({type: 'investigate', target: A, requestId: request(2)});
  s.send({type: 'uncertain', target: A, requestId: request(2)});
  s.send({type: 'resend', target: A});
  s.send({type: 'accepted', target: A, requestId: request(2), id: uuid('9000', 2)});
  s.send({type: 'uncertain', target: A, requestId: request(2)});
  assert.deepEqual(s.take().filter(effect => effect.kind === 'result').map(effect => effect.status), ['uncertain', 'accepted']);
  assert.equal(s.t(A).uncertain, null);
  assert.equal(s.t(A).in_flight, null);
});

test('E84: a language change while F4 holds, while F5 holds and with 3 selected IDs changes no fact and sends nothing', () => {
  const s = screen();
  s.openWindow();
  for (const n of [1, 2, 3]) s.send({type: 'select', target: W, id: capture(n)});
  const probe = () => {
    for (const locale of ['ko', 'en']) {
      const before = s.state;
      const out = s.send({type: 'localeChanged', locale});
      assert.equal(out.state, before);
      assert.deepEqual(out.effects, []);
    }
  };
  probe();
  s.send({type: 'promote', target: W, requestId: request(1)});
  probe();
  s.send({type: 'uncertain', target: W, requestId: request(1)});
  probe();
});

test('E85: the MR5 lease ends with 3 selected IDs, then the next read shows all three: the IDs stay and promote comes back', () => {
  const s = screen();
  s.openWindow();
  for (const n of [1, 2, 3]) s.send({type: 'select', target: W, id: capture(n)});
  s.send({type: 'expired', target: W, key: 'members'});
  assert.deepEqual(s.t().selected, [1, 2, 3].map(capture));
  assert.equal(offers(s.state, W).promote, false);
  assert.equal(offerRow(s.state, W), 6);
  s.load(W, 'members', page([1, 2, 3]));
  assert.deepEqual(s.t().selected, [1, 2, 3].map(capture));
  assert.equal(offers(s.state, W).promote, true);
});

test('E85, R10: a withheld read keeps each F2 ID and removes only the controls that need F7 or F8', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'withheld', target: W, key: 'promotions'});
  assert.deepEqual(s.t().selected, [capture(1)]);
  assert.deepEqual(ROW_CONTROLS[offerRow(s.state, W) - 1], ['unselect', 'clear']);
  s.openAlert();
  s.send({type: 'withheld', target: A, key: 'investigations'});
  assert.equal(offers(s.state, A).investigate, false);
});

test('E86: discardUncertain with 2 selected IDs, then promote: a new request ID and the same IDs', () => {
  const s = screen();
  s.openWindow();
  for (const n of [1, 2]) s.send({type: 'select', target: W, id: capture(n)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  s.send({type: 'uncertain', target: W, requestId: request(1)});
  s.take();
  const out = s.send({type: 'discardUncertain', target: W});
  assert.deepEqual(out.effects, []);
  assert.deepEqual(s.t().selected, [1, 2].map(capture));
  s.send({type: 'promote', target: W, requestId: request(2)});
  assert.deepEqual(s.take(), [{kind: 'command', target: W, command: 'promote', requestId: request(2),
    body: {request_id: request(2), payload: {observation_ids: [1, 2].map(capture)}}}]);
});

test('E87, R12: the state holds IDs, codes, flags and numbers only, also after a page with source text', () => {
  const s = screen();
  s.openWindow();
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'promote', target: W, requestId: request(1)});
  s.send({type: 'refused', target: W, requestId: request(1), reason: 'monitoring_state_unreadable', code: ERROR.CONFLICT});
  const text = JSON.stringify(s.state);
  assert.ok(!text.includes(AVAILABLE.body.text));
  for (const value of text.match(/"[^"]*"/g)) assert.match(JSON.parse(value), /^(?:(?:window:|alert:(?:volume|controversy):)?[0-9a-f-]{36}|[a-z][a-z0-9_]*)$/);
});

test('E88: an uncertain IC1, the alert loses support, resend: the saved request gives duplicate and an unsaved one gives F6', () => {
  for (const saved of [true, false]) {
    const s = screen();
    s.openAlert();
    s.send({type: 'setSynthetic', target: A, value: true});
    s.send({type: 'investigate', target: A, requestId: request(1)});
    s.send({type: 'uncertain', target: A, requestId: request(1)});
    s.load(A, 'investigations', {investigations: []}, []);
    assert.equal(offers(s.state, A).resend, true);
    s.take();
    s.send({type: 'resend', target: A});
    assert.deepEqual(s.take()[0].body, {request_id: request(1), payload: {include_synthetic: true}});
    if (saved) {
      s.send({type: 'duplicate', target: A, requestId: request(1), id: uuid('9000', 1)});
      assert.deepEqual(s.take().map(effect => effect.kind), ['result', 'open']);
    } else {
      s.send({type: 'refused', target: A, requestId: request(1), ...investigationEvent({error: {code: ERROR.CONFLICT, reason: 'alert_context_support_unavailable'}})});
      assert.deepEqual(s.t(A).refusal, {reason: 'alert_context_support_unavailable', code: ERROR.CONFLICT});
      assert.equal(offerRow(s.state, A), 9);
    }
  }
});

test('E89: each row of the offer table gives exactly its controls, the first matching row applies', () => {
  const rows = {};
  const s = screen();
  const seen = () => { for (const target of [W, A]) rows[offerRow(s.state, target)] = offers(s.state, target); };
  s.send({type: 'open', target: W}); seen();  // row 7, row 9
  s.load(W, 'promotions', {promotions: []}, ['promote_captures']);
  s.load(W, 'members', page(Array.from({length: 21}, (_, i) => i + 1))); seen();  // row 3
  s.send({type: 'select', target: W, id: capture(1)}); seen();  // row 4
  for (let n = 2; n <= 20; n += 1) s.send({type: 'select', target: W, id: capture(n)});
  seen();  // row 5
  s.send({type: 'expired', target: W, key: 'members'}); seen();  // row 6
  s.send({type: 'clear', target: W});
  s.openAlert(); seen();  // row 8
  s.send({type: 'investigate', target: A, requestId: request(1)}); seen();  // row 1
  s.send({type: 'uncertain', target: A, requestId: request(1)}); seen();  // row 2
  assert.deepEqual(Object.keys(rows).map(Number).sort((a, b) => a - b), [1, 2, 3, 4, 5, 6, 7, 8, 9]);
  for (const [row, flags] of Object.entries(rows)) {
    assert.deepEqual(CONTROLS.filter(name => flags[name]), CONTROLS.filter(name => ROW_CONTROLS[row - 1].includes(name)), `row ${row}`);
  }
  assert.deepEqual(ROW_CONTROLS, [[], ['resend', 'discardUncertain'], ['select'], ['select', 'unselect', 'clear', 'promote'],
    ['unselect', 'clear', 'promote'], ['unselect', 'clear'], [], ['setSynthetic', 'investigate'], []]);
});

test('E150: an uncertain IC1 with synthetic inputs and an uncertain IC2 with 3 IDs keep their bodies after leave and return', () => {
  const s = screen();
  s.openAlert();
  s.send({type: 'setSynthetic', target: A, value: true});
  s.send({type: 'investigate', target: A, requestId: request(1)});
  s.send({type: 'uncertain', target: A, requestId: request(1)});
  s.openWindow();
  for (const n of [3, 1, 2]) s.send({type: 'select', target: W, id: capture(n)});
  s.send({type: 'promote', target: W, requestId: request(2)});
  s.send({type: 'uncertain', target: W, requestId: request(2)});
  s.send({type: 'leave'});
  s.openAlert();
  assert.equal(s.t(A).synthetic, false);
  assert.deepEqual(s.t(A).uncertain.body, {request_id: request(1), payload: {include_synthetic: true}});
  s.take();
  s.send({type: 'resend', target: A});
  assert.deepEqual(s.take(), [{kind: 'command', target: A, command: 'investigate', requestId: request(1),
    body: {request_id: request(1), payload: {include_synthetic: true}}}]);
  s.openWindow();
  assert.deepEqual(s.t().selected, []);
  assert.deepEqual(s.t().uncertain.body.payload.observation_ids, [3, 1, 2].map(capture));
  s.take();
  s.send({type: 'resend', target: W});
  assert.deepEqual(s.take(), [{kind: 'command', target: W, command: 'promote', requestId: request(2),
    body: {request_id: request(2), payload: {observation_ids: [3, 1, 2].map(capture)}}}]);
});

test('E151: X selected on page 1 and Y on page 2; X is withdrawn and page 2 loads again; promote sends X and Y; the answer ends F2', () => {
  const s = screen();
  s.openWindow(W, [1, 2]);
  s.send({type: 'select', target: W, id: capture(1)});
  s.send({type: 'pageOpened', target: W});
  s.load(W, 'members', page([3, 4]));
  s.send({type: 'select', target: W, id: capture(3)});
  s.load(W, 'members', page([3, 4]));
  assert.deepEqual(s.t().selected, [capture(1), capture(3)]);
  s.send({type: 'promote', target: W, requestId: request(1)});
  assert.deepEqual(s.t().in_flight.body.payload.observation_ids, [capture(1), capture(3)]);
  s.send({type: 'accepted', target: W, requestId: request(1), id: uuid('9000', 1)});
  assert.deepEqual(targetState(s.state, W).selected, []);
});

test('R2: an applied page that shows a selected ID as not promotable removes it to F9; select, clear and a command end F9', () => {
  const s = screen();
  s.openWindow(W, [1, 2]);
  for (const n of [1, 2]) s.send({type: 'select', target: W, id: capture(n)});
  s.load(W, 'members', page([1, 2], [1]));
  assert.deepEqual(s.t().selected, [capture(2)]);
  assert.deepEqual(s.t().removed, [capture(1)]);
  assert.deepEqual(s.t().shown, [capture(2)]);
  s.send({type: 'clear', target: W});
  assert.deepEqual(s.t().removed, []);
});

test('unknown events, foreign targets and inherited keys give the same state object and no effect', () => {
  const s = screen();
  s.openWindow();
  const before = s.state;
  for (const event of [null, 7, 'open', {}, {type: 'nothing', target: W}, {type: 'select', target: '__proto__', id: capture(1)},
    {type: 'open', target: 'window:NOT-A-UUID'}, {type: 'loaded', target: W, key: 'constructor', seq: 1}, {type: 'toString', target: W},
    {type: 'select', target: W, id: capture(9)}, {type: 'setSynthetic', target: A, value: 'yes'}, {type: 'accepted', target: W, requestId: request(5)},
    {type: 'promote', target: W, requestId: ''}, {type: 'readStarted', target: 'alert:other:x', key: 'members'}]) {
    const out = reduceInvestigation(before, event);
    assert.equal(out.state, before, JSON.stringify(event));
    assert.deepEqual(out.effects, []);
  }
  assert.deepEqual(offers(before, '__proto__'), Object.fromEntries(CONTROLS.map(name => [name, false])));
  assert.equal(targetKind(alertTarget('controversy', uuid('c000', 2))), 'alert');
  assert.equal(targetKind('alert:volume:00000000-0000-4000-C000-000000000001'), null);
});

test('S24 AC14: the target key grammar accepts alert:semantic_shift with a canonical UUID and nothing near it', () => {
  const id = uuid('c000', 3);
  assert.equal(alertTarget('semantic_shift', id), `alert:semantic_shift:${id}`);
  assert.equal(targetKind(alertTarget('semantic_shift', id)), 'alert');
  for (const near of [`alert:semantic_shift:${id.toUpperCase()}`, `alert:semantic-shift:${id}`, `alert:semantic_shiftx:${id}`, `alert:shift:${id}`,
    `alert:semantic_shift:${id} `, `alert:semantic_shift:${id.replaceAll('-', '')}`, 'alert:semantic_shift:x']) assert.equal(targetKind(near), null, near);
  const s = screen();
  const target = alertTarget('semantic_shift', id);
  const {state, effects} = reduceInvestigation(s.state, {type: 'open', target});
  assert.equal(state.open, target);
  assert.deepEqual(effects, []);
  assert.deepEqual(offers(state, target), Object.fromEntries(CONTROLS.map(name => [name, false])));
});

test('investigationEvent maps each IC1 and IC2 answer to its reducer event', () => {
  assert.deepEqual(investigationEvent({kind: 'command', data: {status: 'recorded', investigation_id: uuid('9000', 1)}}), {type: 'accepted', id: uuid('9000', 1)});
  assert.deepEqual(investigationEvent({kind: 'command', data: {status: 'duplicate', promotion_id: uuid('9000', 2)}}), {type: 'duplicate', id: uuid('9000', 2)});
  assert.deepEqual(investigationEvent({kind: 'command', data: {status: 'recorded'}}), {type: 'uncertain'});
  assert.deepEqual(investigationEvent({error: {code: ERROR.INVALID_REQUEST, reason: 'invalid_promotion_selection'}}),
    {type: 'refused', reason: 'invalid_promotion_selection', code: ERROR.INVALID_REQUEST});
  assert.deepEqual(investigationEvent({error: {code: ERROR.NOT_FOUND, reason: null}}), {type: 'refused', reason: null, code: ERROR.NOT_FOUND});
  assert.deepEqual(investigationEvent({error: {code: ERROR.UNAVAILABLE, retry_kind: RETRY.UNKNOWN_EXTERNAL_RESPONSE}}), {type: 'uncertain'});
  assert.deepEqual(investigationEvent({error: {code: ERROR.UNAVAILABLE}}), {type: 'uncertain'});
  assert.deepEqual(investigationEvent({error: {code: ERROR.RESPONSE_TOO_LARGE}}), {type: 'uncertain'});
  assert.deepEqual(investigationEvent(null), {type: 'uncertain'});
});
