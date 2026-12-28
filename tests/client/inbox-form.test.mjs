/** S29 AC17 and AC18: the N1 reducer against its model, one mutation for each rule and each fact end, and named journeys. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, checkInbox} from './inbox-form-check.mjs';
import * as form from '../../src/smi_review/static/client/inbox-form.mjs';

// A mutant loads from a `data:` URL, so its one relative import names the registry module by its file URL.
const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/inbox-form.mjs', import.meta.url), 'utf8').replace("from './registry.mjs'", `from '${REGISTRY}'`);
const {GAPS, controlRows, focusPlaces, inboxEvent, initialInbox, offered, offers, reduceInbox} = form;

/** The counts of the default profile over the final reducer and model. A change of one of them sets both again from an exhausted run. */
const STATES = 382_039, TRANSITIONS = 1_177_275;

test('AC18, E142: the default profile explores each order of events to depth 7 with no broken rule', () => {
  const report = checkInbox(form);
  assert.deepEqual(report.violations, {});
  assert.equal(ALPHABET.length, 25);
  assert.deepEqual(report.seen, [...ALPHABET].sort());
  assert.deepEqual([report.depth, report.exhausted], [7, true]);
  assert.ok(report.states > 1_000 && report.states <= 2_000_000);
  assert.deepEqual([report.states, report.transitions], [STATES, TRANSITIONS]);
  assert.deepEqual(report.rules, Array.from({length: 10}, (_, i) => `R${i + 1}`));
  assert.deepEqual(report.controls, {C1: [], C2: ['resend', 'discardUncertain'], C3: [], C4: ['markRead', 'markUnread'], C5: ['activate'], C6: ['disable'],
    C7: ['reissue'], C8: [], C9: [], C10: []});
});

const keepF3 = call => `(state, event) => { const r = ${call}; return {...r, state: {...r.state, in_flight: state.in_flight}}; }`;
const REFUSED = 'refused: (state, event) => ({state: settled(state, {notice: noticeOf(state, event)})}),';
const CONFLICT = 'return {state: settled(reads.state, {notice: noticeOf(state, event)}), effects: reads.effects};';
const SEND = 'put(state, {in_flight: sent, notice: null, receipt: null})';
const DISMISS = 'put(state, {notice: null, receipt: null})';

/** `[ID, rule or fact end, old text, new text]`: M01-M10 break R1-R10, M11-M25 drop the fact ends e1-e15. */
const MUTATIONS = [
  ['M01', 'R1', 'if (seq < Math.max(state.last_items_read[page] ?? 0, state.floor.items)) return SAME;', ''],
  ['M02', 'R2', "  if (state.in_flight !== null) return ['C1'];\n", ''],
  ['M03', 'R3', 'send(state, state.uncertain)', "send(state, {...state.uncertain, body: {...state.uncertain.body, request_id: 'another'}})"],
  ['M04', 'R4', REFUSED, 'refused: state => ({state: settled(state, {notice: null})}),'],
  ['M05', 'R5', ", {kind: 'read', read: 'channel', seq: channel}]", ']'],
  ['M06', 'R6', 'return SAME;  // R6: localeChanged', 'return state.notice === null ? SAME : {state: put(state, {notice: null})};  // R6: localeChanged'],
  ['M07', 'R7', 'if (state.in_flight === null || event.requestId !== state.in_flight.request_id) return SAME;', 'if (state.in_flight === null) return SAME;'],
  ['M08', 'R8', 'put(state, {channel: null, channel_gap: reason})', 'put(state, {channel: null, channel_gap: reason, uncertain: null})'],
  ['M09', 'R9', 'expected_version: state.channel.version', 'expected_version: 0'],
  ['M10', 'R10', "resend: on('C2'), discardUncertain: on('C2')", 'resend: false, discardUncertain: false'],
  ['M11', 'e1', 'items: {pages: [...open.slice(0, page), data, ...later]}', 'items: state.items ?? {pages: [data]}'],
  ['M12', 'e2', ': {items: null, items_gap: reason}', ': {items_gap: reason}'],
  ['M13', 'e3', 'put(state, {channel: data,', 'put(state, {channel: state.channel ?? data,'],
  ['M14', 'e4', 'put(state, {channel: null, channel_gap: reason})', 'put(state, {channel_gap: reason})'],
  ['M15', 'e5', 'accepted: succeeded,', `accepted: ${keepF3('succeeded(state, event)')},`],
  ['M16', 'e6', 'duplicate: succeeded,', `duplicate: ${keepF3('succeeded(state, event)')},`],
  ['M17', 'e7', REFUSED, 'refused: (state, event) => ({state: settled(state, {notice: noticeOf(state, event), in_flight: state.in_flight})}),'],
  ['M18', 'e8', CONFLICT, CONFLICT.replace('noticeOf(state, event)}', 'noticeOf(state, event), in_flight: state.in_flight}')],
  ['M19', 'e9', 'put(state, {in_flight: null, uncertain: state.in_flight})', 'put(state, {uncertain: state.in_flight})'],
  ['M20', 'e10', 'put(state, {in_flight: null, uncertain: null, ...changes})', 'put(state, {in_flight: null, ...changes})'],
  ['M21', 'e11', '{state: put(state, {uncertain: null})}', '{state: put(state, {})}'],
  ['M22', 'e12', SEND, 'put(state, {in_flight: sent, receipt: null})'],
  ['M23', 'e13', DISMISS, 'put(state, {receipt: null})'],
  ['M24', 'e14', SEND, 'put(state, {in_flight: sent, notice: null})'],
  ['M25', 'e15', DISMISS, 'put(state, {notice: null})'],
];

/** The first broken rule of each mutation: the fact or the row that the mutation ends wrongly, and the event that shows it. */
const F1 = 'F1 (R1, R8, e1, e2)', F2 = 'F2 (R1, R8, e3, e4)', F3 = 'F3 (R2, R3, R7, e5-e9)', F4 = 'F4 (R3, e10, e11)', F5 = 'F5 (R4, e12, e13)', F6 = 'F6 (e14, e15)';
const after = (fact, event) => `${fact} differs after ${event}`;
const BROKEN = {
  M01: after('F7 (R1)', 'itemsLoaded(older)'), M02: 'the control table: C4 instead of C1', M03: after(F3, 'resend'), M04: after(F5, 'refused'),
  M05: 'R5: the effects differ after accepted', M06: 'R6: localeChanged changed the state', M07: after(F3, 'lateResult'), M08: after(F4, 'channelWithheld'),
  M09: after(F3, 'disable'), M10: 'the control table: resend is offered for [] and not for [] in C2', M11: after(F1, 'itemsLoaded(newer)'),
  M12: after(F1, 'itemsWithheld'), M13: after(F2, 'channelLoaded(newer)'), M14: after(F2, 'channelWithheld'), M15: after(F3, 'accepted'),
  M16: after(F3, 'duplicate'), M17: after(F3, 'refused'), M18: after(F3, 'conflict'), M19: after(F3, 'uncertain'), M20: after(F4, 'accepted'),
  M21: after(F4, 'discardUncertain'), M22: after(F5, 'markRead(a)'), M23: after(F5, 'dismissNotice'), M24: after(F6, 'markRead(a)'), M25: after(F6, 'dismissNotice'),
};

test('AC18, E143: each of the 25 mutations breaks its own rule', async () => {
  assert.deepEqual(MUTATIONS.map(([id]) => id), Array.from({length: 25}, (_, i) => `M${String(i + 1).padStart(2, '0')}`));
  for (const [id, rule, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${id} ${rule}: the text to change occurs one time`);
    const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, () => to)).toString('base64'));
    const report = checkInbox(mutated, {firstOnly: true});
    assert.deepEqual(Object.keys(report.violations), [BROKEN[id]], `${id} ${rule}`);
  }
});

// Named journeys.

const DIGEST = 'a'.repeat(64), OTHER = 'b'.repeat(64);
const item = (event_id, state = 'unread') => ({event_id, attention: {state, changed_at: null}});
const page = (ids, next_cursor = null) => ({items: ids.map(id => (typeof id === 'string' ? item(id) : id)), next_cursor});
const channel = (more = {}) => ({state: 'active', reason: null, configuration_digest: DIGEST, version: 1, notification_operator: true, attention_needed: [], ...more});

function tab({items = page(['a', 'b']), nr3 = channel()} = {}) {
  const t = {state: initialInbox(), effects: []};
  t.send = (type, more = {}) => {
    const {state, effects} = reduceInbox(t.state, {type, ...more});
    t.state = state;
    t.effects = effects;
    return effects;
  };
  t.items = (data, at = 0) => { t.send('readStarted'); t.send('itemsLoaded', {seq: t.state.next_seq, page: at, data}); };
  t.channel = data => { t.send('readStarted'); t.send('channelLoaded', {seq: t.state.next_seq, data}); };
  if (items) t.items(items);
  if (nr3) t.channel(nr3);
  return t;
}
const shown = t => form.shownItems(t.state).map(row => row.event_id);

test('AC17: no control before the first read; a failed first read has its own reason', () => {
  const t = tab({items: null, nr3: null});
  assert.deepEqual(controlRows(t.state), ['C3']);
  t.send('readFailed', {read: 'items'});
  assert.deepEqual([t.state.items_gap, t.state.channel_gap], [GAPS.FAILED, GAPS.LOADING]);
  t.items(page(['a']));
  assert.deepEqual([controlRows(t.state), t.state.items_gap], [['C4'], null]);
  t.send('readFailed', {read: 'items'});
  assert.deepEqual([shown(t), t.state.items_gap], [['a'], null]);
});

const COMMANDS = [['markRead', 'a', {state: 'read'}], ['activate', null, {action: 'activate', configuration_digest: DIGEST, expected_version: 1}],
  ['disable', null, {action: 'disable', configuration_digest: DIGEST, expected_version: 1}], ['reissue', 'd', {}]];

test('E145: an uncertain NC1, NC2 or NC3 keeps its request; resend sends the same bytes and its result ends F4', () => {
  for (const [command, target, payload] of COMMANDS) {
    const nr3 = command === 'activate' ? channel({state: 'configuration_changed'}) : channel({attention_needed: [{delivery_id: 'd', can_reissue: true}]});
    const t = tab({nr3});
    const [first] = t.send('submit', {command, target, requestId: 'r1'});
    assert.deepEqual(first, {kind: 'command', command, target, requestId: 'r1', body: {request_id: 'r1', payload}});
    assert.deepEqual(t.send('uncertain', {requestId: 'r1'}), []);
    assert.equal(offered(t.state, command, target), false);
    t.items(page([item('a', 'read')]));  // a read does not end F4
    const [again] = t.send('resend');
    assert.equal(JSON.stringify(again), JSON.stringify(first));
    assert.equal(JSON.stringify(again.body), JSON.stringify({request_id: 'r1', payload}));
    assert.deepEqual(t.send('duplicate', {requestId: 'r1', status: 'duplicate'}).map(effect => effect.read), ['items', 'channel']);
    assert.deepEqual([t.state.uncertain, t.state.receipt.command, t.state.receipt.status], [null, command, 'duplicate']);
  }
});

test('E146: a read that started before the command changes nothing after its result, also after the notice left', () => {
  const t = tab();
  t.send('readStarted');
  const old = t.state.next_seq;
  t.send('submit', {command: 'markRead', target: 'a', requestId: 'r1'});
  const [reads] = t.send('accepted', {requestId: 'r1', status: 'recorded'});
  t.send('dismissNotice');
  const before = t.state;
  t.send('itemsLoaded', {seq: old, page: 0, data: page(['a', 'b'])});
  assert.equal(t.state, before);
  t.send('itemsLoaded', {seq: reads.seq, page: 0, data: page([item('a', 'read'), 'b'])});
  t.send('itemsLoaded', {seq: old, page: 0, data: page(['a', 'b'])});
  assert.deepEqual(offers(t.state).markUnread, ['a']);
});

test('E148: a changed configuration gives the reason and one NR3 read; the next activation has the new digest and a new ID', () => {
  const t = tab({nr3: channel({state: 'configuration_changed'})});
  t.send('submit', {command: 'activate', requestId: 'r1'});
  const effects = t.send('conflict', {requestId: 'r1', reason: 'channel_configuration_changed', code: 'conflict'});
  assert.deepEqual(t.state.notice, {command: 'activate', target: null, reason: 'channel_configuration_changed', code: 'conflict'});
  const reads = effects.filter(effect => effect.read === 'channel');
  assert.equal(reads.length, 1);
  t.send('channelLoaded', {seq: reads[0].seq, data: channel({state: 'configuration_changed', configuration_digest: OTHER, version: 2})});
  const [next] = t.send('submit', {command: 'activate', requestId: 'r2'});
  assert.deepEqual(next.body, {request_id: 'r2', payload: {action: 'activate', configuration_digest: OTHER, expected_version: 2}});
  assert.equal(t.state.notice, null);
});

test('AC17: the table rows for each channel state, reason and role', () => {
  const rows = more => controlRows(tab({items: null, nr3: channel(more)}).state);
  assert.deepEqual(rows({state: 'not_activated'}), ['C5']);
  assert.deepEqual(rows({state: 'disabled'}), ['C5']);
  assert.deepEqual(rows({state: 'configuration_changed'}), ['C5', 'C6']);
  assert.deepEqual(rows({state: 'configuration_changed', reason: 'channel_route_disabled'}), ['C6', 'C10']);
  assert.deepEqual(rows({state: 'blocked', reason: 'channel_credential_missing'}), ['C6', 'C10']);
  assert.deepEqual(rows({state: 'not_activated', reason: 'notification_storage_uninstalled'}), ['C10']);
  assert.deepEqual(rows({state: 'not_configured', reason: 'notification_storage_uninstalled'}), ['C9']);
  assert.deepEqual(rows({}), ['C6', 'C7']);
  assert.deepEqual(rows({notification_operator: false}), ['C8']);
});

test('AC17: a delivery of NR2 and of NR3 is offered one time, and only in an active channel', () => {
  const event = {item: item('a'), deliveries: [{delivery_id: 'd', can_reissue: true}, {delivery_id: 'x', can_reissue: false}]};
  const t = tab({items: event, nr3: channel({attention_needed: [{delivery_id: 'd', can_reissue: true}, {delivery_id: 'e', can_reissue: true}]})});
  assert.deepEqual([offers(t.state).reissue, offers(t.state).markRead, offers(t.state).loadMore], [['d', 'e'], ['a'], false]);
  t.channel(channel({state: 'blocked', reason: 'channel_route_disabled'}));
  assert.deepEqual(offers(t.state).reissue, []);
});

test('AC19: a page is replaced in its place; another end of a page removes the later pages; a withheld page keeps the earlier ones', () => {
  const t = tab({items: page(['a', 'b'], 'c1')});
  t.items(page(['c', 'd'], 'c2'), 1);
  t.items(page(['e']), 2);
  assert.deepEqual([shown(t), offers(t.state).loadMore], [['a', 'b', 'c', 'd', 'e'], false]);
  t.items(page([item('a', 'read'), 'b'], 'c1'));
  assert.deepEqual([shown(t), offers(t.state).markUnread], [['a', 'b', 'c', 'd', 'e'], ['a']]);
  t.send('itemsWithheld', {page: 2});
  assert.deepEqual([shown(t), offers(t.state).loadMore], [['a', 'b', 'c', 'd'], true]);
  t.items(page(['new', 'a'], 'c1b'));
  assert.deepEqual(shown(t), ['new', 'a']);
  t.items(page(['late']), 2);  // the page before it is gone
  assert.deepEqual(shown(t), ['new', 'a']);
  t.send('itemsWithheld', {page: 0});
  assert.deepEqual([t.state.items, t.state.items_gap], [null, GAPS.WITHHELD]);
});

test('AC17: each HTTP answer gives its event', () => {
  const error = (code, reason = null) => ({kind: 'error', error: {code, reason}});
  for (const status of ['recorded', 'unchanged']) assert.deepEqual(inboxEvent({kind: 'command', data: {status}}), {type: 'accepted', status});
  assert.deepEqual(inboxEvent({kind: 'command', data: {status: 'duplicate'}}), {type: 'duplicate', status: 'duplicate'});
  assert.deepEqual(inboxEvent(error('conflict', 'channel_not_active')), {type: 'conflict', reason: 'channel_not_active', code: 'conflict'});
  for (const code of ['invalid_request', 'csrf_required', 'not_found']) assert.deepEqual(inboxEvent(error(code)), {type: 'refused', reason: null, code});
  // A 503 with a reason is an answer of the owner: the command had no effect.
  for (const [code, reason] of [['configuration_required', 'notification_operator_required'], ['unavailable', 'notification_storage_uninstalled']]) {
    assert.deepEqual(inboxEvent(error(code, reason)), {type: 'refused', reason, code});
  }
  for (const answer of [error('unavailable'), error('response_too_large'), error('new_code'), {kind: 'command', data: {status: 'new'}}, {kind: 'command', data: {status: 'toString'}},
    error('configuration_required'), {}, null, undefined]) assert.deepEqual(inboxEvent(answer), {type: 'uncertain'});
});

test('AC17: the focus places of each control', () => {
  const last = [{place: 'notice'}, {place: 'channelHeading'}, {place: 'screenHeading'}];
  assert.deepEqual(focusPlaces({control: 'markRead', target: 'a'}), [{control: 'markRead', target: 'a'}, {control: 'markUnread', target: 'a'}, ...last]);
  assert.deepEqual(focusPlaces({control: 'disable'}), [{control: 'disable', target: null}, {control: 'activate', target: null}, ...last]);
  assert.deepEqual(focusPlaces({control: 'reissue', target: 'd'}, {sent: true})[0], {place: 'notice'});
  assert.deepEqual(focusPlaces({control: 'reissue', target: 'd'})[0], {control: 'reissue', target: 'd'});
  assert.deepEqual(focusPlaces({control: 'discardUncertain'})[1], {place: 'channelHeading'});
  assert.deepEqual(focusPlaces({control: 'dismissNotice'})[1], {place: 'screenHeading'});
});

test('AC17: an unknown event, an unknown command and an unknown target change nothing', () => {
  const t = tab();
  const before = t.state;
  for (const [type, more] of [['toString', {}], ['submit', {command: 'force', target: null, requestId: 'r'}], ['submit', {command: 'markRead', target: 'z', requestId: 'r'}],
    ['submit', {command: 'activate', target: null, requestId: 'r'}], ['resend', {}], ['accepted', {requestId: 'r', status: 'recorded'}]]) {
    assert.deepEqual(t.send(type, more), []);
    assert.equal(t.state, before, type);
  }
});
