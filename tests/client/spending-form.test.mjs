/** S26 AC16 and AC17: the scope form reducer against its model, one mutation for each rule and each fact end, and named journeys. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, checkSpending} from './spending-form-check.mjs';
import * as form from '../../src/smi_review/static/client/spending-form.mjs';

// A mutant loads from a `data:` URL, so its one relative import names the registry module by its file URL.
const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/spending-form.mjs', import.meta.url), 'utf8')
  .replace("from './registry.mjs'", `from '${REGISTRY}'`);
const {reduceSpending, initialSpending, offers, controlRow, spendingRead, definitionGone, CHANGED_READ} = form;

test('AC17, E86, E92: the default profile explores each order of events to depth 8 with no broken rule', () => {
  const report = checkSpending(form);
  assert.deepEqual(report.violations, {});
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.equal(ALPHABET.length, 21);
  assert.equal(report.depth, 8);
  assert.equal(report.exhausted, true);
  assert.ok(report.states > 1_000 && report.states <= 2_000_000, String(report.states));
});

const keep = (state, event) => `const r = succeeded(state, event); return {...r, state: {...r.state, in_flight: state.in_flight}};`;

/** `[ID, rule or fact end, old text, new text]`: M01-M10 break R1-R10, M11-M25 drop the fact ends e1-e15. */
const MUTATIONS = [
  ['M01', 'R1', 'if (!Number.isInteger(seq) || seq < state.last_read) return SAME;', 'if (!Number.isInteger(seq)) return SAME;'],
  ['M02', 'R2', 'last_read: seq, failed: false});', 'last_read: seq, failed: false, selected: null});'],
  ['M03', 'R3', "  if (state.in_flight !== null) return 'C1';\n", ''],
  ['M04', 'R4', "effects: [{kind: 'command', requestId: request_id, body}]", "effects: [{kind: 'command', requestId: request_id, body: {...body, request_id: request_id + '-again'}}]"],
  ['M05', 'R5', 'settled(state, {refusal: {reason, code}})', 'settled(state, {refusal: {reason, code}, selected: null})'],
  ['M06', 'R6', "effects: [{kind: 'read', seq}]};", 'effects: []};'],
  ['M07', 'R7', 'return SAME;  // R7', 'return state.selected === null ? SAME : {state: put(state, {selected: null})};  // R7'],
  ['M08', 'R8', 'if (state.in_flight === null || event.requestId !== state.in_flight.request_id) return SAME;', 'if (state.in_flight === null) return SAME;'],
  ['M09', 'R9', "C9: [], C10: ['select']});", 'C9: [], C10: []});'],
  ['M10', 'R10', 'return {state: put(state, {selected, conflict: null, refusal: null})};',
    "return {state: put(state, {selected, conflict: null, refusal: null}), effects: [{kind: 'command', requestId: 'again', body: null}]};"],
  ['M11', 'e1', 'selected: {definition, definition_digest: row.digest}, conflict: null', 'selected: state.selected ?? {definition, definition_digest: row.digest}, conflict: null'],
  ['M12', 'e2', 'put(state, {selected: null, conflict: null, refusal: null})', 'put(state, {conflict: null, refusal: null})'],
  ['M13', 'e3', '{...state.selected, definition_digest: row.digest}', 'state.selected'],
  ['M14', 'e4', 'accepted: succeeded,', `accepted: (state, event) => { ${keep()} },`],
  ['M15', 'e5', 'unchanged: succeeded,', `unchanged: (state, event) => { ${keep()} },`],
  ['M16', 'e6', 'duplicate: succeeded,', `duplicate: (state, event) => { ${keep()} },`],
  ['M17', 'e7', 'settled(state, {refusal: {reason, code}})', 'settled(state, {refusal: {reason, code}, in_flight: state.in_flight})'],
  ['M18', 'e8', 'current_digest: currentDigest}, refusal: null})', 'current_digest: currentDigest}, refusal: null, in_flight: state.in_flight})'],
  ['M19', 'e9', 'put(state, {in_flight: null, uncertain: state.in_flight})', 'put(state, {uncertain: state.in_flight})'],
  ['M20', 'e10', 'put(state, {in_flight: null, uncertain: null, ...changes})', 'put(state, {in_flight: null, ...changes})'],
  ['M21', 'e11', 'discardUncertain: state => ({state: put(state, {uncertain: null})}),', 'discardUncertain: state => ({state: put(state, {})}),'],
  ['M22', 'e12', 'definition_digest: row.digest}, conflict: null, refusal: null})};', 'definition_digest: row.digest}, refusal: null})};'],
  ['M23', 'e13', 'put(state, {selected: null, conflict: null, refusal: null})', 'put(state, {selected: null, refusal: null})'],
  ['M24', 'e14', 'put(state, {selected, conflict: null, refusal: null})', 'put(state, {selected, refusal: null})'],
  ['M25', 'e15', 'if (state.receipt !== null && seq >= state.receipt.read_floor) next.receipt = null;', ''],
];

test('AC17: each of the 25 mutations fails the checker', async () => {
  assert.deepEqual(MUTATIONS.map(([id]) => id), Array.from({length: 25}, (_, i) => `M${String(i + 1).padStart(2, '0')}`));
  for (const [id, rule, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${id} ${rule}: the text to change occurs one time`);
    const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, to)).toString('base64'));
    const report = checkSpending(mutated, {firstOnly: true});
    assert.equal(Object.keys(report.violations).length, 1, `${id} ${rule}: the checker found no broken rule`);
    if (process.env.S26_SHOW_MUTATIONS) console.log(id, rule, report.paths);
  }
});

// Named journeys. `tab` keeps the state and the effects of one tab; a read uses the SR1 data shape.

const DIGEST_A = 'a'.repeat(64), DIGEST_A2 = 'c'.repeat(64), DIGEST_B = 'b'.repeat(64);

function sr1({alpha = DIGEST_A, alphaState = 'not_configured', operator = true} = {}) {
  const row = (definition, digest, state) => ({definition, definition_digest: digest, state, can_configure: operator && state === 'not_configured'});
  return spendingRead({definitions: [row('alpha', alpha, alphaState), row('beta', DIGEST_B, 'not_configured')], spending_operator: operator});
}

function tab() {
  const t = {state: initialSpending(), effects: []};
  t.send = (type, more = {}) => {
    const {state, effects} = reduceSpending(t.state, {type, ...more});
    t.state = state;
    t.effects = effects;
    return effects;
  };
  t.load = (read, seq) => {
    if (seq === undefined) t.send('readStarted');
    return t.send('loaded', {seq: seq ?? t.state.next_seq, read});
  };
  t.on = () => Object.entries(offers(t.state)).filter(([, on]) => on).map(([name]) => name);
  return t;
}

test('AC16: before the first read and without the role, no control is offered', () => {
  const t = tab();
  assert.equal(controlRow(t.state), 'C3');
  t.send('readStarted');
  t.send('readFailed', {seq: 1});
  assert.equal(t.state.failed, true);
  assert.deepEqual(t.on(), []);
  t.load(sr1({operator: false}));
  assert.equal(controlRow(t.state), 'C4');
  assert.deepEqual(t.on(), []);
});

test('AC16 R5, R6: submit sends the body once; a receipt starts exactly one SR1 read and the receipt ends at that read', () => {
  const t = tab();
  t.load(sr1());
  assert.deepEqual(t.on(), ['select']);
  t.send('select', {definition: 'alpha'});
  assert.deepEqual(t.on(), ['select', 'clearSelection', 'submit']);
  assert.deepEqual(t.send('submit', {requestId: 'req-1'}),
    [{kind: 'command', requestId: 'req-1', body: {request_id: 'req-1', payload: {definition: 'alpha', definition_digest: DIGEST_A}}}]);
  assert.deepEqual(t.on(), []);
  assert.deepEqual(t.send('accepted', {requestId: 'req-1'}), [{kind: 'read', seq: 2}]);
  assert.deepEqual(t.state.receipt, {status: 'configured', read_floor: 2});
  t.load(sr1({alphaState: 'configured'}), 2);
  assert.equal(t.state.receipt, null);
  assert.equal(controlRow(t.state), 'C8');
});

test('AC16 R4, R8, e10: an uncertain result keeps the request; resend sends it unchanged; a late result changes nothing', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  t.send('submit', {requestId: 'req-1'});
  t.send('uncertain', {requestId: 'req-1'});
  assert.deepEqual(t.on(), ['resend', 'discardUncertain']);
  const [again] = t.send('resend');
  assert.equal(again.requestId, 'req-1');
  assert.deepEqual(again.body, {request_id: 'req-1', payload: {definition: 'alpha', definition_digest: DIGEST_A}});
  const before = t.state;
  assert.deepEqual(t.send('accepted', {requestId: 'req-0'}), []);
  assert.equal(t.state, before);
  t.send('duplicate', {requestId: 'req-1'});
  assert.equal(t.state.uncertain, null);
  assert.equal(t.state.receipt.status, 'duplicate');
});

test('AC16 R5, R10: a changed digest keeps the selection; acceptCurrent takes the newest read and sends nothing', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  t.send('submit', {requestId: 'req-1'});
  t.send('conflict', {requestId: 'req-1', reason: 'cost_definition_changed', currentDigest: DIGEST_A2});
  assert.deepEqual(t.state.selected, {definition: 'alpha', definition_digest: DIGEST_A});
  assert.deepEqual(t.on(), ['select', 'clearSelection', 'acceptCurrent']);
  t.load(sr1({alpha: DIGEST_A2}));
  assert.deepEqual(t.send('acceptCurrent'), []);
  assert.deepEqual(t.state.selected, {definition: 'alpha', definition_digest: DIGEST_A2});
  const [command] = t.send('submit', {requestId: 'req-2'});
  assert.equal(command.body.payload.definition_digest, DIGEST_A2);
});

test('AC16 F5: an applied read with another digest of the selected definition starts the conflict with CHANGED_READ', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  t.load(sr1({alpha: DIGEST_A2}));
  assert.deepEqual(t.state.conflict, {reason: CHANGED_READ, current_digest: DIGEST_A2});
  assert.equal(controlRow(t.state), 'C5');
  t.send('refused', {requestId: 'none', reason: 'invalid_spending_payload'});
  assert.equal(t.state.refusal, null);
});

test('AC16 R1, R2: an older read changes nothing; a read without the selected definition shows it gone and offers no submit', () => {
  const t = tab();
  t.send('readStarted');
  t.load(sr1());
  t.send('select', {definition: 'beta'});
  const before = t.state;
  t.send('loaded', {seq: 1, read: sr1({operator: false})});
  assert.equal(t.state, before);
  t.load({definitions: [{definition: 'alpha', digest: DIGEST_A, state: 'not_configured', can_configure: true}], allowed: true});
  assert.equal(definitionGone(t.state), true);
  assert.equal(offers(t.state).submit, false);
});

test('AC16: spendingRead takes no digest or authority from an unreadable value', () => {
  const marker = {state: 'unreadable', code: 'cost_value_unreadable'};
  assert.deepEqual(spendingRead({definitions: [{definition: 'alpha', definition_digest: marker, state: marker, can_configure: marker}], spending_operator: marker}),
    {definitions: [{definition: 'alpha', digest: null, state: null, can_configure: false}], allowed: false});
  assert.deepEqual(spendingRead(marker), {definitions: [], allowed: false});
});

test('E87: tab B configured alpha; tab A submits alpha, gets unchanged with its own request ID, keeps F2 and starts one read', () => {
  const a = tab();
  a.load(sr1());
  a.send('select', {definition: 'alpha'});
  const [command] = a.send('submit', {requestId: 'tab-a-1'});
  assert.equal(command.requestId, 'tab-a-1');
  assert.deepEqual(a.send('unchanged', {requestId: 'tab-a-1'}), [{kind: 'read', seq: 2}]);
  assert.deepEqual(a.state.selected, {definition: 'alpha', definition_digest: DIGEST_A});
  assert.equal(a.state.receipt.status, 'unchanged');
});

test('E88: two tabs with two definitions each keep their own receipt, ended by their own read floor', () => {
  const a = tab(), b = tab();
  for (const [t, definition, id] of [[a, 'alpha', 'a-1'], [b, 'beta', 'b-1']]) {
    t.load(sr1());
    t.send('select', {definition});
    t.send('submit', {requestId: id});
    t.send('accepted', {requestId: id});
  }
  b.load(sr1(), 2);
  assert.equal(b.state.receipt, null);
  assert.deepEqual(a.state.receipt, {status: 'configured', read_floor: 2});
  assert.deepEqual([a.state.selected.definition, b.state.selected.definition], ['alpha', 'beta']);
});

test('E89, E148: the file changes while a result is not known; resend keeps the request and the digest change shows in row C2', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  const [first] = t.send('submit', {requestId: 'req-1'});
  t.send('uncertain', {requestId: 'req-1'});
  t.load(sr1({alpha: DIGEST_A2}));
  assert.equal(controlRow(t.state), 'C2');
  assert.deepEqual(t.on(), ['resend', 'discardUncertain']);
  assert.deepEqual(t.state.conflict, {reason: CHANGED_READ, current_digest: DIGEST_A2});
  const [again] = t.send('resend');
  assert.deepEqual(again, first);
  t.send('conflict', {requestId: 'req-1', reason: 'cost_definition_changed', currentDigest: DIGEST_A2});
  assert.equal(t.state.uncertain, null);
  assert.equal(controlRow(t.state), 'C5');
});

test('E90: a read sent before the receipt and answered after it keeps F6; the next read ends it', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  t.send('readStarted');
  const early = t.state.next_seq;
  t.send('submit', {requestId: 'req-1'});
  const [read] = t.send('accepted', {requestId: 'req-1'});
  t.send('loaded', {seq: early, read: sr1()});
  assert.deepEqual(t.state.receipt, {status: 'configured', read_floor: read.seq});
  t.send('loaded', {seq: read.seq, read: sr1({alphaState: 'configured'})});
  assert.equal(t.state.receipt, null);
});

test('E91: a late accepted for a discarded request ID changes nothing', () => {
  const t = tab();
  t.load(sr1());
  t.send('select', {definition: 'alpha'});
  t.send('submit', {requestId: 'req-1'});
  t.send('uncertain', {requestId: 'req-1'});
  t.send('discardUncertain');
  const before = t.state;
  assert.deepEqual(t.send('accepted', {requestId: 'req-1'}), []);
  assert.equal(t.state, before);
});

test('E149: no role, no definition to configure, before the first read and after a failed first read: rows C4, C9, C3, C3', () => {
  const rows = [];
  const none = tab();
  none.load(sr1({operator: false}));
  rows.push(controlRow(none.state));
  const empty = tab();
  empty.load(spendingRead({definitions: [], spending_operator: true}));
  rows.push(controlRow(empty.state));
  const fresh = tab();
  rows.push(controlRow(fresh.state));
  fresh.send('readStarted');
  fresh.send('readFailed', {seq: 1});
  rows.push(controlRow(fresh.state));
  assert.deepEqual(rows, ['C4', 'C9', 'C3', 'C3']);
  for (const t of [none, empty, fresh]) assert.deepEqual(t.on(), []);
});
