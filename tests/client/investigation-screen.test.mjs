/** S22 AC9, AC10, AC11 (screen), AC13 and AC14: the four M2 views in the M1 shell, with the recorded M2 answers. */
import assert from 'node:assert/strict';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {event} from './graph-dom.mjs';
import {ADDRESS, IDS, M2, PATHS, changed, copy, member, mountedM2, receipts, refusal, setupM2, withheld} from './investigation-harness.mjs';
import {LOST, failure} from './monitoring-harness.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const UNREADABLE = Object.freeze({state: 'unreadable', code: 'monitoring_value_unreadable'});
const WINDOW = `window:${IDS.window}`, ALERT = `alert:volume:${IDS.alert}`;
const target = (m, name = WINDOW) => m.m2().state.form.targets[name];
const selected = m => target(m)?.selected ?? [];
const focusedKey = m => m.document.activeElement?.getAttribute('data-key') ?? null;
const focused = (m, node, message = 'focus') => assert.ok(node !== null && node !== undefined && m.document.activeElement === node,
  `${message}: ${m.document.activeElement?.tagName} ${JSON.stringify(m.document.activeElement?.attributes)}`);
const click = async (m, key) => { m.press(m.keyed(key)); await m.settle(); };
const m2Keys = m => m.enabled().filter(key => !key.startsWith('window-'));
const select = key => `select-${key}`;
const tick = async (m, ms) => { await m.time.tick(ms); await m.settle(); };
const noteOf = (m, name) => m.one(`[data-monitoring-note="${name}"]`);
const keysWith = (m, prefix) => m.all('[data-key]').map(node => node.getAttribute('data-key')).filter(key => key.startsWith(prefix));
const pageOf = (envelope, members, next = null) => changed(envelope, data => Object.assign(data, {members, member_count: members.length, next_cursor: next}));

test('AC10, E116: the window view shows one MR5 page with a checkbox for each promotable capture of an operator, and one IR3 page', async () => {
  const m = await mountedM2();
  assert.deepEqual(m.calls, [`GET ${PATHS.promotions}`, `GET ${PATHS.members}`]);
  assert.equal(m.within(m.panel('promotion-window'), '[data-capture-id]').length, 4);
  assert.deepEqual(m.enabled(), IDS.members.map(select));
  assert.equal(m.keyed(select(IDS.members[0])).parentNode.textContent, 'X post 10 · 2026-10-28 11:30:00 (UTC)');
  assert.equal(m.keyed(`promotion-${IDS.promotion}`).getAttribute('href'), ADDRESS.promotion);
  assert.equal(m.keyed('promote').disabled, true);
  assert.equal(m.document.title, `${EN.t('promotion.title.window')} · Social Marketing Intelligence`);
  const reader = await mountedM2({server: {[PATHS.promotions]: changed(M2.IR3, data => { data.monitoring_operator = false; }, [])}});
  assert.deepEqual([reader.all('[type="checkbox"]').length, reader.keyed('promote'), reader.keyed('clear')], [0, null, null]);
  assert.equal(noteOf(reader, 'operator').textContent, EN.t('monitoring.operatorRequired'));
  assert.equal(reader.within(reader.panel('promotion-window'), '[data-capture-id]').length, 4);
  assert.ok(reader.keyed(`promotion-${IDS.promotion}`));
});

test('E45, E152: the client uses the MR5 state and has no second permission rule; IR4 shows each item state', async () => {
  const page = changed(M2.MR5, data => {
    Object.assign(data.members[1], {state: 'permission_denied', body: null});
    data.members[2].body = UNREADABLE;
  });
  const m = await mountedM2({server: {[PATHS.members]: page}});
  assert.deepEqual(m.enabled(), [select(IDS.members[0]), select(IDS.members[3])]);
  const unreadable = m.one(`[data-capture-id="${IDS.members[2]}"]`);
  assert.equal(m.within(unreadable, '[data-capture-text]')[0].textContent, EN.t('monitoring.value.unreadable'));
  assert.equal(m.within(m.one(`[data-capture-id="${IDS.members[1]}"]`), '[data-capture-text]').length, 0);
  assert.deepEqual(selected(m), []);
  const publication = 'bbbbbbbb-0000-4000-8000-000000000001', run = 'bbbbbbbb-0000-4000-8000-000000000002', observation = 'bbbbbbbb-0000-4000-8000-000000000003';
  const result = changed(M2.IR4, data => Object.assign(data, {status: 'partial', item_count: 2, items: [
    {monitoring_observation_id: IDS.members[0], state: 'published', run_id: run, observation_id: observation, publication_id: publication},
    {monitoring_observation_id: IDS.members[1], state: 'source_unavailable', run_id: null, observation_id: null, publication_id: null}]}));
  const r = await mountedM2({path: ADDRESS.promotion, server: {[PATHS.promotion]: result}});
  const items = r.all('[data-promotion-item]');
  assert.ok(items[0].textContent.includes(EN.t('promotion.itemState.published')) && items[1].textContent.includes(EN.t('promotion.itemState.source_unavailable')));
  assert.deepEqual(keysWith(r, 'publication-'), [`publication-${publication}`]);
  assert.equal(r.keyed(`publication-${publication}`).getAttribute('href'), `/knowledge/publications/${publication}?include_synthetic=yes`);
  assert.equal(r.within(items[1], 'a').length, 1, 'only the capture link');
  // IC2 with the unreadable capture is refused by the server: the reason shows, the selection stays.
  const refused = await mountedM2({server: {[PATHS.members]: page}, command: () => refusal('conflict', 'monitoring_state_unreadable', RETRY.OPERATOR_RECONCILIATION)});
  await click(refused, select(IDS.members[0]));
  await click(refused, 'promote');
  assert.ok(refused.one('[data-monitoring-refusal]').textContent.includes(EN.t('investigation.reason.monitoring_state_unreadable')));
  assert.equal(refused.one('[data-monitoring-refusal]').getAttribute('data-value'), 'monitoring_state_unreadable');
  assert.deepEqual(selected(refused), [IDS.members[0]]);
});

test('E89: each row of the offer table enables exactly its controls with real elements', async () => {
  const m = await mountedM2();
  const [a, b] = IDS.members;
  assert.deepEqual(m.enabled(), IDS.members.map(select), 'row 3');
  await click(m, select(a));
  assert.deepEqual(m.enabled().sort(), [...IDS.members.map(select), `remove-${a}`, 'clear', 'promote'].sort(), 'row 4');
  const held = m.hold(PATHS.promotions);
  m.server.command = () => LOST;
  await click(m, 'promote');
  assert.deepEqual(m.enabled(), [], 'row 1');
  assert.equal(m.keyed('promote').getAttribute('aria-disabled'), 'true');
  held.resolve();
  await m.settle();
  assert.deepEqual(m.enabled().sort(), ['discard', 'resend'], 'row 2');
  await click(m, 'discard');
  await click(m, select(b));
  m.server.routes[PATHS.promotions] = withheld(M2.IR3);
  await m.revalidate();
  assert.deepEqual(m.enabled().sort(), [select(a), select(b), `remove-${a}`, `remove-${b}`, 'clear', 'retry'].sort(), 'row 6 (the checked boxes unselect), and the retry of IR3');
  await click(m, 'clear');
  assert.deepEqual(m.enabled(), ['retry'], 'row 7: no M2 control; only the retry of the withheld IR3');
  const alert = await mountedM2({path: ADDRESS.alert});
  assert.deepEqual(m2Keys(alert), ['synthetic', 'investigate'], 'row 8');
  const lost = await mountedM2({path: ADDRESS.alert, server: {[PATHS.investigations]: changed(M2.IR1, data => { data.alert.current_support = 'unavailable'; }, [])}});
  assert.deepEqual(m2Keys(lost), [], 'row 9');
  assert.equal(noteOf(lost, 'support').textContent, EN.t('investigation.reason.alert_context_support_unavailable'));
});

test('E77: 20 selected IDs over two member pages; a 21st select is ignored and the text states the limit', async () => {
  const first = Array.from({length: 12}, (_, index) => member(index)), second = Array.from({length: 9}, (_, index) => member(20 + index));
  const m = await mountedM2({server: {[PATHS.members]: pageOf(M2.MR5, first, 'p2'), [`${PATHS.members}?cursor=p2`]: pageOf(M2.MR5, second)}});
  for (const item of first) await click(m, select(item.observation_id));
  await click(m, 'next-members');
  focused(m, m.one('[data-list-heading="members"]'), 'a page button moves the focus to the list heading');
  for (const item of second.slice(0, 8)) await click(m, select(item.observation_id));
  const order = [...first, ...second.slice(0, 8)].map(item => item.observation_id);
  assert.deepEqual(selected(m), order);
  const last = m.keyed(select(second[8].observation_id));
  assert.equal(last.disabled, true);
  last.dispatchEvent(event('click', {button: 0}));
  await m.settle();
  assert.deepEqual(selected(m), order);
  assert.equal(noteOf(m, 'limit-reached').textContent, EN.t('promotion.form.limitReached'));
  assert.ok(m.enabled().includes('promote'));
});

test('E69: a withdrawn selected capture leaves the document and the selection; F9 names it; the other ID stays', async () => {
  const m = await mountedM2(), [a, b] = IDS.members;
  await click(m, select(a));
  await click(m, select(b));
  m.server.routes[PATHS.members] = changed(M2.MR5, data => Object.assign(data.members[0], {state: 'permission_denied', body: null}));
  await m.revalidate();
  assert.equal(m.within(m.one(`[data-capture-id="${a}"]`), '[data-capture-text]').length, 0);
  assert.deepEqual(selected(m), [b]);
  assert.equal(noteOf(m, 'removed').textContent, EN.t('promotion.form.removed'));
  assert.deepEqual(m.all('[data-promotion-removed] li').map(node => node.textContent), [a]);
  assert.ok(m.keyed(`remove-${b}`) && !m.keyed(`remove-${a}`));
});

test('E115, AC10: an IC2 receipt opens the promotion view with one history entry and one IR4 read; Back reads the window again with an empty selection', async () => {
  const m = await mountedM2(), [a, b] = IDS.members, entries = m.place.history.entries;
  await click(m, select(a));
  await click(m, select(b));
  await click(m, 'promote');
  assert.deepEqual(m.commands.map(item => [item.path, item.body.payload]), [[PATHS.promotions, {observation_ids: [a, b]}]]);
  assert.deepEqual([entries.length, m.place.pathname, m.gets(PATHS.promotion)], [2, ADDRESS.promotion, 1]);
  focused(m, m.one('[data-view-heading]'), 'the heading of the new view');
  assert.equal(m.live().textContent, EN.t('monitoring.result.forTopic', {topic: IDS.window, text: EN.t('promotion.result.recorded', {id: IDS.promotion})}));
  await m.back();
  assert.deepEqual([m.place.pathname, m.gets(PATHS.members), selected(m)], [ADDRESS.window, 2, []]);
  assert.deepEqual(keysWith(m, 'remove-'), []);
});

test('AC10: an IC1 receipt opens the investigation view with its synthetic parameter, one history entry and one IR2 read', async () => {
  const synthetic = changed(M2.IR2, data => { data.include_synthetic = true; });
  const m = await mountedM2({path: ADDRESS.alert, server: {[`${PATHS.record}?synthetic=true`]: synthetic},
    command: () => changed(M2.IC1, data => { data.include_synthetic = true; })});
  await click(m, 'synthetic');
  focused(m, m.keyed('synthetic'), 'the synthetic checkbox keeps the focus');
  assert.equal(m.keyed('synthetic').checked, true);
  await click(m, 'investigate');
  assert.deepEqual(m.commands.map(item => [item.path, item.body.payload]), [[PATHS.investigations, {include_synthetic: true}]]);
  assert.deepEqual([m.place.history.entries.length, m.place.pathname + m.place.search, m.gets(`${PATHS.record}?synthetic=true`), m.gets(PATHS.record)],
    [2, `${ADDRESS.investigation}?include_synthetic=yes`, 1, 0]);
  assert.equal(noteOf(m, 'synthetic').textContent, EN.t('investigation.syntheticEnabled'));
  focused(m, m.one('[data-view-heading]'), 'the heading of the new view');
});

test('E150: an uncertain command keeps its pending body beside resend after leave and return; resend sends the same request ID and body', async () => {
  const m = await mountedM2({path: ADDRESS.alert, command: () => LOST});
  await click(m, 'synthetic');
  await click(m, 'investigate');
  await click(m, `investigation-${M2.IR1.data.investigations[0].investigation_id}`);
  assert.equal(m.place.pathname, `/monitoring/alert-investigations/${M2.IR1.data.investigations[0].investigation_id}`);
  await m.back();
  assert.equal(m.one('[data-pending-body]').textContent, EN.t('investigation.form.pendingSynthetic'));
  assert.equal(m.keyed('synthetic').checked, false);
  assert.deepEqual(m2Keys(m).sort(), ['discard', 'resend']);
  await click(m, 'resend');
  assert.deepEqual(m.commands[1].body, m.commands[0].body);
  assert.deepEqual(m.commands[0].body.payload, {include_synthetic: true});

  const w = await mountedM2({command: () => LOST}), three = IDS.members.slice(0, 3);
  for (const id of three) await click(w, select(id));
  await click(w, 'promote');
  await click(w, `promotion-${IDS.promotion}`);
  await w.back();
  assert.equal(w.one('[data-pending-body]').textContent, EN.t('promotion.form.pending', {count: 3}));
  assert.deepEqual(w.all('[data-pending-ids] li').map(node => node.textContent), three);
  assert.deepEqual(selected(w), []);
  await click(w, 'resend');
  focused(w, w.keyed('resend'), 'resend keeps the focus');
  assert.deepEqual(w.commands.map(item => item.body), [w.commands[0].body, w.commands[0].body]);
});

test('E108, E144: only one exact include_synthetic=yes sends synthetic=true; another form shows the reason and the link; the other views send no synthetic key', async () => {
  const server = {[PATHS.record]: refusal('conflict', 'synthetic_evidence_excluded'), [`${PATHS.record}?synthetic=true`]: changed(M2.IR2, data => { data.include_synthetic = true; })};
  for (const search of ['?include_synthetic=yes', '?include_synthetic=true', '?include_synthetic=1', '?include_synthetic=', '?include_synthetic=yes&include_synthetic=yes']) {
    const m = await mountedM2({path: `${ADDRESS.investigation}${search}`, server});
    const reads = m.calls.filter(call => call.includes('alert-investigations'));
    if (search === '?include_synthetic=yes') {
      assert.deepEqual(reads, [`GET ${PATHS.record}?synthetic=true`], search);
      assert.ok(noteOf(m, 'synthetic'));
    } else {
      assert.deepEqual(reads, [`GET ${PATHS.record}`], search);
      assert.equal(m.one('[data-monitoring-reason]').textContent, EN.t('investigation.reason.synthetic_evidence_excluded'));
      assert.equal(m.one('[data-monitoring-link="synthetic-record"]').getAttribute('href'), `${ADDRESS.investigation}?include_synthetic=yes`);
    }
  }
  for (const view of ['window', 'alert', 'promotion']) {
    const m = await mountedM2({path: `${ADDRESS[view]}?include_synthetic=yes`});
    assert.deepEqual(m.calls.filter(call => call.includes('synthetic')), [], view);
  }
  const rows = changed(M2.IR1, data => { data.investigations[0].include_synthetic = true; });
  const a = await mountedM2({path: ADDRESS.alert, server: {[PATHS.investigations]: rows}});
  assert.equal(a.keyed(`investigation-${IDS.investigation}`).getAttribute('href'), `${ADDRESS.investigation}?include_synthetic=yes`);
});

/** IR2 after the owner withdrew its one KB source: the explanation is withheld and the member is source-free (AC4). */
function withdrawn() {
  return changed(M2.IR2, data => {
    Object.assign(data, {explanation_state: 'withheld', explanation: null});
    const kept = data.knowledge.members[0];
    data.knowledge.members = [{observation_id: kept.observation_id, publication_id: kept.publication_id, derivation_id: kept.derivation_id,
      availability: 'unavailable', support_status: 'current', freshness: {state: 'unknown', reason: null}, unknowns: ['context_support_unavailable'], unknown_count: 1}];
    Object.assign(data.knowledge, {assertions: [], assertion_count: 0, metrics: [], metric_count: 0, claims: [], claim_count: 0});
  });
}

test('E68: a withdrawn KB source removes the member values and the explanation; the withheld text and the IDs show; no page load', async () => {
  const m = await mountedM2({path: ADDRESS.investigation}), kept = M2.IR2.data.knowledge.members[0];
  assert.ok(m.one('[data-monitoring-field="finding"]') && m.within(m.panel('investigation-knowledge'), '[data-monitoring-link="source"]').length === 1);
  m.server.routes[PATHS.record] = withdrawn();
  await m.revalidate();
  assert.equal(m.one('[data-monitoring-field="finding"]'), null);
  assert.equal(noteOf(m, 'withheld').textContent, EN.t('investigation.explanation.withheld'));
  const node = m.one(`[data-knowledge-member="${kept.observation_id}"]`);
  assert.ok(node.textContent.includes(kept.observation_id) && node.textContent.includes(EN.t('investigation.member.unavailable')));
  assert.equal(m.within(node, '[data-monitoring-link="source"]').length + m.within(node, '[data-monitoring-note="no-source"]').length, 0);
  assert.ok(!m.visible().includes(kept.source_reference));
  assert.equal(m.place.history.entries.length, 1);
});

test('E70, E72: the alert view loses support and then shows a new row of a second tab; the saved rows stay', async () => {
  const m = await mountedM2({path: ADDRESS.alert});
  m.server.routes[PATHS.investigations] = changed(M2.IR1, data => { data.alert.current_support = 'unavailable'; data.alert.usable = false; }, []);
  await m.revalidate();
  assert.deepEqual(m2Keys(m), []);
  assert.equal(noteOf(m, 'support').textContent, EN.t('investigation.reason.alert_context_support_unavailable'));
  assert.ok(m.keyed(`investigation-${IDS.investigation}`));
  const second = 'cccccccc-0000-4000-8000-000000000001';
  m.server.routes[PATHS.investigations] = changed(M2.IR1, data => {
    data.investigations.unshift({...data.investigations[0], investigation_id: second});
    data.investigation_count = 2;
  });
  await m.revalidate();
  assert.deepEqual(keysWith(m, 'investigation-'), [`investigation-${second}`, `investigation-${IDS.investigation}`]);
  assert.equal(m.live().textContent, '', 'a read announces nothing');
});

test('E147: the IR1 lease of an alert view with 3 rows ends after a failed read; the topic wording and the support leave, investigate is not offered, the rows and the count stay', async () => {
  const wording = 'cushion spring sale wording', rows = ['cccccccc-0000-4000-8000-000000000011', 'cccccccc-0000-4000-8000-000000000012', IDS.investigation];
  const three = changed(M2.IR1, data => {
    data.alert.query = wording;
    data.investigations = rows.map(id => ({...data.investigations[0], investigation_id: id}));
    data.investigation_count = 3;
  });
  const m = await mountedM2({path: ADDRESS.alert, server: {[PATHS.investigations]: three}});
  const alert = () => m.panel('investigation-alert');
  assert.ok(alert().textContent.includes(wording));
  assert.equal(m.within(alert(), '[data-monitoring-field="current_support"]').length, 1);
  assert.ok(m2Keys(m).includes('investigate'));
  m.server.routes[PATHS.investigations] = failure('unavailable');
  await tick(m, 15_000);
  assert.ok(alert().textContent.includes(wording), 'a failed reload keeps the values to the end of the lease');
  await tick(m, 15_000);
  assert.equal(m.document.body.textContent.includes(wording), false, 'the topic wording leaves the document');
  assert.equal(m.within(alert(), '[data-monitoring-field="current_support"]').length, 0, 'the IR1 support value leaves the document');
  assert.equal(m.all('[data-monitoring-field="query"]').length, 0);
  // The MR8 evidence panel shows its own support value under its own lease (E73), which this test does not end.
  const evidence = m.within(m.panel('investigation-evidence'), '[data-monitoring-field="current_support"]');
  assert.deepEqual([m.all('[data-monitoring-field="current_support"]').length, evidence.length], [1, 1]);
  assert.equal(m2Keys(m).includes('investigate'), false);
  assert.equal(target(m, ALERT).allowed, false);
  assert.deepEqual(keysWith(m, 'investigation-'), rows.map(id => `investigation-${id}`));
  const count = m.one('[data-monitoring-field="investigation_count"]');
  assert.ok(count !== null && count.textContent.includes('3'), 'the count stays');
});

test('E71: the promotion view keeps the original result after the original is withdrawn, with the note about current support', async () => {
  const m = await mountedM2({path: ADDRESS.promotion}), before = m.panel('promotion-record').textContent;
  m.server.routes[PATHS.members] = withheld(M2.MR5);
  await m.revalidate();
  assert.equal(m.panel('promotion-record').textContent, before);
  assert.equal(noteOf(m, 'history').textContent, EN.t('promotion.record.historyNote'));
  assert.equal(m.keyed(`item-${M2.IR4.data.items[0].monitoring_observation_id}`).getAttribute('href'), `/monitoring/observations/${M2.IR4.data.items[0].monitoring_observation_id}`);
});

test('E73: the MR8 lease and the IR2 lease end each at its own time', async () => {
  const m = await mountedM2({path: ADDRESS.investigation});
  const evidence = () => m.within(m.panel('investigation-evidence'), '[data-monitoring-title="assessment"]').length;
  const knowledge = () => m.within(m.panel('investigation-knowledge'), '[data-knowledge-member]').length;
  assert.deepEqual([evidence(), knowledge()], [1, 1]);
  m.server.routes[PATHS.assessment] = failure('unavailable');
  await tick(m, 15_000);  // IR2 reads again (its lease now ends at 45 s); MR8 fails and keeps its lease to 30 s
  assert.deepEqual([evidence(), knowledge()], [1, 1]);
  m.server.routes[PATHS.record] = failure('unavailable');
  await tick(m, 15_000);
  assert.deepEqual([evidence(), knowledge()], [0, 1], 'at 30 s only the MR8 values leave');
  await tick(m, 15_000);
  assert.deepEqual([evidence(), knowledge()], [0, 0], 'at 45 s the IR2 values leave');
  assert.ok(m.panel('investigation-record').textContent.includes(IDS.investigation));
});

test('E74: each status of IR1, IR2, IR3 and MR5 shows its state text; retry reads again; a failed reload does not make the lease longer', async () => {
  const reads = [['alert', PATHS.investigations, M2.IR1, 'investigation-alert'], ['investigation', PATHS.record, M2.IR2, 'investigation-record'],
    ['window', PATHS.promotions, M2.IR3, 'promotion-list'], ['window', PATHS.members, M2.MR5, 'promotion-window']];
  const statuses = [[envelope => withheld(envelope), 'monitoring.view.withheld'], [() => failure('not_found'), 'monitoring.notFound'],
    [() => failure('configuration_required', RETRY.CONFIGURATION_REQUIRED, 'configure'), 'monitoring.view.configuration'],
    [() => failure('unavailable'), 'monitoring.view.unavailable']];
  for (const [view, path, envelope, name] of reads) {
    for (const [status, key] of statuses) {
      const m = await mountedM2({path: ADDRESS[view], server: {[path]: status(envelope)}});
      assert.equal(m.within(m.panel(name), '[data-monitoring-state]')[0]?.textContent, EN.t(key), `${path} ${key}`);
      if (key !== 'monitoring.view.unavailable') continue;
      m.server.routes[path] = copy(envelope);
      m.press(m.within(m.panel(name), '[data-key="retry"]')[0]);
      await m.settle();
      assert.equal(m.within(m.panel(name), '[data-monitoring-state]').length, 0, `${path}: retry`);
    }
  }
  // First page, next page and first page again of IR1 and IR3.
  const next = changed(M2.IR1, data => { data.next_cursor = 'c2'; }), other = 'dddddddd-0000-4000-8000-000000000001';
  const a = await mountedM2({path: ADDRESS.alert, server: {[PATHS.investigations]: next,
    [`${PATHS.investigations}?cursor=c2`]: changed(M2.IR1, data => { data.investigations[0].investigation_id = other; })}});
  await click(a, 'next-investigations');
  focused(a, a.one('[data-list-heading="investigations"]'));
  assert.ok(a.keyed(`investigation-${other}`));
  await click(a, 'first-investigations');
  assert.ok(a.keyed(`investigation-${IDS.investigation}`));
  // A failed reload of IR3 keeps its values to the end of its lease; then the rows and the count stay without the leased values (S22-G13).
  const w = await mountedM2();
  w.server.routes[PATHS.promotions] = failure('unavailable');
  await tick(w, 15_000);
  assert.equal(w.within(w.panel('promotion-list'), '[data-monitoring-state]').length, 0);
  await tick(w, 15_000);
  assert.equal(w.within(w.panel('promotion-list'), '[data-monitoring-state]')[0].textContent, EN.t('monitoring.view.expired'));
  assert.ok(w.keyed(`promotion-${IDS.promotion}`));
  assert.equal(target(w).allowed, false);
});

test('E117: a window with zero captures, an alert with zero investigations and a window with zero promotions show one empty text each', async () => {
  const w = await mountedM2({server: {[PATHS.members]: pageOf(M2.MR5, []), [PATHS.promotions]: changed(M2.IR3, data => Object.assign(data, {promotions: [], promotion_count: 0}))}});
  assert.equal(noteOf(w, 'no-members').textContent, EN.t('monitoring.window.noMembers'));
  assert.equal(noteOf(w, 'no-promotions').textContent, EN.t('promotion.list.empty'));
  assert.equal(noteOf(w, 'empty').textContent, EN.t('promotion.form.empty'));
  const a = await mountedM2({path: ADDRESS.alert, server: {[PATHS.investigations]: changed(M2.IR1, data => Object.assign(data, {investigations: [], investigation_count: 0}))}});
  assert.equal(noteOf(a, 'no-investigations').textContent, EN.t('investigation.list.empty'));
});

test('E75: a withheld IR2, a language change, a rebuild and a focus event leave no withheld string in state, label functions or document', async () => {
  const m = await mountedM2({path: ADDRESS.investigation}), knowledge = M2.IR2.data.knowledge;
  // The source values of IR2 under the lease of the knowledge members, the assertions and the claims (AC9) that no other read of the view holds.
  const others = JSON.stringify([M2.MR8, M2.IR1]);
  const secrets = [...knowledge.members.flatMap(item => [item.source_reference, item.mapper_key, item.provider]), ...knowledge.assertions.map(item => item.value),
    ...knowledge.claims.map(item => item.span_text)].filter(value => typeof value === 'string' && value.length > 3 && !others.includes(value));
  const present = () => [m.root, m.inspector].flatMap(root => [...root.descendants()]).flatMap(node => [node.ownText, ...Object.values(node.attributes)]);
  assert.ok(secrets.length >= 1 && secrets.every(value => present().some(item => item.includes(value))), 'the probe has strings to find');
  m.server.routes[PATHS.record] = withheld(M2.IR2);
  await m.revalidate();
  assert.equal(m.within(m.panel('investigation-record'), '[data-monitoring-state]')[0].textContent, EN.t('monitoring.view.withheld'));
  m.translator.set('ko');
  await m.revalidate();
  m.events.dispatchEvent(new Event('focus'));
  await m.settle();
  const found = [];
  const visit = (value, seen = new Set()) => {
    if (value === null || seen.has(value)) return;
    if (typeof value === 'string') { found.push(value); return; }
    if (typeof value === 'function') { found.push(value(EN), value(KO)); return; }
    if (typeof value !== 'object') return;
    seen.add(value);
    for (const key of Object.keys(value)) visit(value[key], seen);
  };
  visit(m.m2().state);
  for (const root of [m.root, m.inspector]) for (const node of root.descendants()) found.push(node.ownText, ...Object.values(node.attributes));
  for (const secret of secrets) assert.ok(!found.some(item => typeof item === 'string' && item.includes(secret)), `withheld string: ${secret}`);
  assert.ok(m.panel('investigation-record').textContent.includes(IDS.investigation), 'the record ID stays');
});

test('E118, E119: each line of the focus table', async () => {
  const m = await mountedM2(), [a, b, c] = IDS.members;
  await click(m, select(a));
  focused(m, m.keyed(select(a)), 'checkbox: focus stays');
  await click(m, select(b));
  await click(m, select(c));
  await click(m, `remove-${c}`);
  focused(m, m.keyed(`remove-${b}`), 'remove the last: the ID before');
  await click(m, select(c));
  await click(m, `remove-${b}`);
  focused(m, m.keyed(`remove-${c}`), 'remove the middle: the next ID');
  await click(m, `remove-${c}`);
  await click(m, `remove-${a}`);
  focused(m, m.one('[data-list-heading="selected"]'), 'remove the only ID: the list heading');
  await click(m, select(a));
  await click(m, 'clear');
  focused(m, m.one('[data-list-heading="selected"]'), 'clear: the list heading');
  await click(m, select(a));
  m.server.command = () => LOST;
  const held = m.hold(PATHS.promotions);
  await click(m, 'promote');
  focused(m, m.keyed('promote'), 'promote: focus stays while the command is open');
  held.resolve();
  await m.settle();
  const again = m.hold(PATHS.promotions);
  await click(m, 'resend');
  focused(m, m.keyed('resend'), 'resend: focus stays');
  again.resolve();
  await m.settle();
  await click(m, 'discard');
  focused(m, m.one('[data-monitoring-panel="promotion-form"] [data-form-heading]') ?? m.within(m.panel('promotion-form'), '[data-form-heading]')[0], 'discard: the form heading');
  await click(m, `promotion-${IDS.promotion}`);
  focused(m, m.one('[data-view-heading]'), 'a row link: the view heading');
});

test('E120: the focused promote button keeps the focus when the lease ends, has aria-disabled="true" and sends nothing', async () => {
  const m = await mountedM2();
  await click(m, select(IDS.members[0]));
  m.keyed('promote').focus();
  m.server.routes[PATHS.promotions] = failure('unavailable');
  await tick(m, 15_000);
  await tick(m, 15_000);
  const button = m.keyed('promote');
  focused(m, button, 'the promote button keeps the focus');
  assert.deepEqual([button.getAttribute('aria-disabled'), button.disabled], ['true', false]);
  button.dispatchEvent(event('click', {button: 0}));
  await m.settle();
  assert.deepEqual(m.commands, []);
});

test('E121: a revalidation with equal data keeps the focus on a checkbox, a Remove button and a row link; the live region does not change', async () => {
  const m = await mountedM2(), [a] = IDS.members;
  await click(m, select(a));
  for (const key of [select(a), `remove-${a}`, `promotion-${IDS.promotion}`]) {
    m.keyed(key).focus();
    await m.revalidate();
    assert.equal(focusedKey(m), key);
    assert.equal(m.live().textContent, '');
  }
});

test('E122: the M2 views in KO with one record of each state show no English catalog text, and source text stays unchanged', async () => {
  const english = Object.entries(catalogs.en).filter(([key, value]) => /^(investigation|promotion|monitoring)\./.test(key) && value.length >= 12
    && value !== catalogs.ko[key] && !/^[{]/.test(value)).map(([, value]) => value);
  const withdrawnPage = changed(M2.MR5, data => Object.assign(data.members[1], {state: 'permission_denied', body: null}));
  for (const [view, server] of [['window', {[PATHS.members]: withdrawnPage}], ['alert', {}], ['investigation', {}], ['investigation', {[PATHS.record]: withdrawn()}], ['promotion', {}]]) {
    const m = await mountedM2({path: ADDRESS[view], locale: 'ko', server}), visible = m.visible();
    for (const value of english) assert.ok(!visible.includes(value), `${view}: ${value}`);
    if (view === 'window') assert.ok(visible.includes(M2.MR5.data.members[0].body.text), 'source text unchanged');
  }
});

test('E149: the investigation view shows the EN and KO text of the CJK diagnostic and the gap', async () => {
  const cjk = changed(M2.IR2, data => {
    data.gaps = ['existing_kb_context_missing'];
    Object.assign(data.knowledge, {members: [], member_count: 0, unknowns: [...data.knowledge.unknowns.filter(code => code !== 'insufficient_single_character_cjk'), 'insufficient_single_character_cjk']});
    data.knowledge.coverage.diagnostics = ['insufficient_single_character_cjk'];
  });
  for (const tr of [EN, KO]) {
    const m = await mountedM2({path: ADDRESS.investigation, locale: tr.locale, server: {[PATHS.record]: cjk}}), visible = m.visible();
    assert.ok(visible.includes(tr.t('investigation.gap.existing_kb_context_missing')), tr.locale);
    assert.ok(visible.includes(tr.t('investigation.unknown.insufficient_single_character_cjk')), tr.locale);
    assert.ok(visible.includes(tr.t('investigation.members.empty')), tr.locale);
    assert.equal(m.all('[data-knowledge-unknowns] li').filter(node => node.textContent === tr.t('investigation.unknown.insufficient_single_character_cjk')).length, 1);
  }
});

test('E43: an unknown item state shows the unknown text; the code is only in data-value', async () => {
  const m = await mountedM2({path: ADDRESS.promotion, server: {[PATHS.promotion]: changed(M2.IR4, data => { data.items[0].state = 'zz_state'; })}});
  assert.ok(!m.visible().includes('zz_state') && m.visible().includes(EN.t('monitoring.value.unknown')));
  assert.equal(m.all('[data-value="zz_state"]').length, 1);
});

test('E87, R12: the screen state holds IDs, codes, flags and numbers only, never a source value', async () => {
  const m = await mountedM2();
  await click(m, select(IDS.members[0]));
  await click(m, select(IDS.members[1]));
  const form = JSON.stringify(m.m2().state.form);
  for (const item of M2.MR5.data.members) {
    assert.ok(!form.includes(item.body.text) && !form.includes(item.source_reference), 'a source value in the reducer state');
  }
});

test('AC10: a malformed ID shows the not-found text and sends no read', async () => {
  for (const path of ['/monitoring/windows/not-a-uuid', `/monitoring/alerts/${IDS.alert.toUpperCase()}`, '/monitoring/semantic-alerts/x',
    '/monitoring/alert-investigations/', `/monitoring/promotions/${IDS.promotion}/extra`, '/monitoring/windows']) {
    const m = await mountedM2({path});
    assert.deepEqual(m.calls.filter(call => /windows|alerts|alert-investigations|promotions/.test(call)), [], path);
    assert.equal(m.one('[data-monitoring-state]').textContent, EN.t('monitoring.notFound'), path);
  }
});

test('AC10: the window view and the inspector use one MR5 key, and the alert view and the inspector use one MR8 key', async () => {
  const w = await mountedM2({path: `${ADDRESS.window}?window=${IDS.window}`});
  assert.equal(w.gets(PATHS.members), 1);
  assert.equal(w.inspector.querySelector('[data-monitoring-title]')?.getAttribute('data-monitoring-title'), 'window');
  const a = await mountedM2({path: `${ADDRESS.alert}?assessment=volume:${IDS.assessment}`});
  assert.equal(a.gets(PATHS.assessment), 1);
  assert.equal(a.inspector.querySelector('[data-monitoring-title]')?.getAttribute('data-monitoring-title'), 'assessment');
  // A dependency button selects its window in the inspector on the investigation address.
  const i = await mountedM2({path: ADDRESS.investigation});
  await click(i, `dependency-${IDS.window}`);
  assert.deepEqual([i.place.pathname, i.place.search], [ADDRESS.investigation, `?window=${IDS.window}`]);
  assert.equal(i.gets(PATHS.members), 1);
});

test('AC10: the KO alert view keeps the source wording of the alert and labels the alert method', async () => {
  const m = setupM2({path: ADDRESS.alert, locale: 'ko'});
  await m.settle();
  assert.ok(m.visible().includes(KO.t('investigation.form.note', {query: M2.IR1.data.alert.query})));
  assert.ok(m.visible().includes(KO.t('investigation.method.volume')));
  assert.equal(receipts('/other').kind, 'error');
});
